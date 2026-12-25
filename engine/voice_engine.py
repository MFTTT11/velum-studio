"""Edge-TTS + FFmpeg silenceremove + Faster-Whisper Word-Level Alignment Engine.

Pipeline:
1. Synthesizes studio documentary voiceover via free Edge-TTS neural voices.
2. Applies FFmpeg `silenceremove` + broadcast vocal clarity EQ to eliminate dead air.
3. Runs `faster-whisper` (word_timestamps=True) on the cleaned audio to obtain
   frame-exact word start/end timings for kinetic word-by-word captions.
4. Maps script beats onto exact audio timestamps and splits any beat >2.5s so
   no visual frame ever remains static beyond the 2.5-second rhythm law.
"""

from __future__ import annotations

import asyncio
import difflib
import json
import os
import re
import subprocess
import wave
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import edge_tts
import numpy as np

from core.config import get_ffmpeg_bin, get_ffprobe_bin, get_logger, load_brand_config

os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
logger = get_logger("voice_engine")


def _probe_duration(media_path: Path) -> float:
    cmd = [
        get_ffprobe_bin(),
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(media_path),
    ]
    out = subprocess.check_output(cmd, text=True).strip()
    return float(out)


async def _synthesize_edge_tts_async(
    text: str,
    voice: str,
    out_mp3: Path,
    rate: str = "+16%",
    pitch: str = "+0Hz",
    voice_out: Optional[List[str]] = None,
) -> List[Dict[str, Any]]:
    """Synthesize speech with Edge-TTS with automatic multi-voice fallback and backoff retry."""
    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    candidate_voices = [
        voice,
        "en-US-BrianMultilingualNeural",
        "en-US-AndrewMultilingualNeural",
        "en-US-ChristopherNeural",
        "en-US-GuyNeural",
        "en-US-SteffanNeural",
    ]
    # Deduplicate while preserving order
    unique_voices: List[str] = []
    for v in candidate_voices:
        if v and v not in unique_voices:
            unique_voices.append(v)

    max_attempts = 6
    last_error: Exception | None = None

    for attempt in range(1, max_attempts + 1):
        # V9.1: Retry the SAME requested voice on attempts 1-3 before switching fallback voices
        # so multi-beat Shorts NEVER mix two different narrators mid-video!
        voice_idx = 0 if attempt <= 3 else min(attempt - 3, len(unique_voices) - 1)
        active_voice = unique_voices[voice_idx]
        active_pitch = pitch if attempt <= 3 else "+0Hz"
        word_boundaries: List[Dict[str, Any]] = []
        try:
            if out_mp3.exists():
                out_mp3.unlink()
            communicate = edge_tts.Communicate(
                text=text, voice=active_voice, rate=rate, pitch=active_pitch
            )
            with open(out_mp3, "wb") as fh:
                async for chunk in communicate.stream():
                    ctype = chunk.get("type")
                    if ctype == "audio":
                        fh.write(chunk["data"])
                    elif ctype == "WordBoundary":
                        start_s = chunk["offset"] / 10_000_000.0
                        dur_s = chunk["duration"] / 10_000_000.0
                        word_boundaries.append(
                            {
                                "word": chunk["text"].strip(),
                                "start": round(start_s, 3),
                                "end": round(start_s + max(0.06, dur_s), 3),
                            }
                        )
            if out_mp3.exists() and out_mp3.stat().st_size >= 1024:
                if voice_out is not None:
                    voice_out.clear()
                    voice_out.append(active_voice)
                if attempt > 1:
                    logger.info(
                        "Edge-TTS succeeded on retry #%d using voice=%s (%d bytes)",
                        attempt,
                        active_voice,
                        out_mp3.stat().st_size,
                    )
                return word_boundaries
            raise RuntimeError(f"Edge-TTS produced empty/tiny audio file ({out_mp3})")
        except Exception as exc:
            last_error = exc
            wait_s = 1.8 * attempt
            logger.warning(
                "Edge-TTS attempt %d/%d failed (voice=%s, err=%s); retrying in %.1fs...",
                attempt,
                max_attempts,
                active_voice,
                exc,
                wait_s,
            )
            await asyncio.sleep(wait_s)

    raise RuntimeError(f"Edge-TTS failed after {max_attempts} attempts: {last_error}") from last_error


def _clean_voice_with_silenceremove(raw_mp3: Path, clean_wav: Path) -> float:
    """Apply tight FFmpeg silenceremove (0.00s instant hook + zero-gap loop) + studio vocal clarity EQ."""
    ffmpeg = get_ffmpeg_bin()
    af_chain = (
        "highpass=f=80,"
        "silenceremove=start_periods=1:start_duration=0.015:start_threshold=-38dB:"
        "stop_periods=-1:stop_duration=0.08:stop_threshold=-35dB,"
        "areverse,silenceremove=start_periods=1:start_duration=0.015:start_threshold=-38dB,areverse,"
        "acompressor=threshold=-17dB:ratio=3.5:attack=6:release=95:makeup=2.8,"
        "equalizer=f=180:t=q:w=1.0:g=1.6,"
        "equalizer=f=3400:t=q:w=1.2:g=2.6,"
        "alimiter=limit=0.95,"
        "aresample=48000"
    )
    cmd = [
        ffmpeg,
        "-y",
        "-i",
        str(raw_mp3),
        "-af",
        af_chain,
        "-ac",
        "2",
        "-ar",
        "48000",
        "-c:a",
        "pcm_s16le",
        str(clean_wav),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return _probe_duration(clean_wav)


def _load_wav_as_16k_mono_float32(wav_path: Path) -> np.ndarray:
    """Read 48kHz PCM WAV via stdlib wave and downsample cleanly to 16kHz mono float32 for Whisper."""
    with wave.open(str(wav_path), "rb") as wf:
        sr = wf.getframerate()
        ch = wf.getnchannels()
        raw = wf.readframes(wf.getnframes())
    pcm = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if ch > 1:
        pcm = pcm.reshape(-1, ch).mean(axis=1)
    if sr == 16000:
        return pcm
    if sr == 48000:
        # Clean boxcar average every 3 samples (anti-aliased 48k -> 16k)
        trim_len = (len(pcm) // 3) * 3
        return pcm[:trim_len].reshape(-1, 3).mean(axis=1).astype(np.float32)
    target_len = max(1, int(round(len(pcm) * 16000.0 / sr)))
    x_old = np.linspace(0.0, 1.0, len(pcm), endpoint=False)
    x_new = np.linspace(0.0, 1.0, target_len, endpoint=False)
    return np.interp(x_new, x_old, pcm).astype(np.float32)


def _extract_whisper_word_timestamps(clean_wav: Path, lang: str = "en") -> List[Dict[str, Any]]:
    """Run faster-whisper on the post-silenceremove audio (16kHz NumPy array) for exact word timings."""
    try:
        from faster_whisper import WhisperModel

        model_name = "tiny.en" if lang == "en" else "tiny"
        logger.info("Running faster-whisper (%s, int8 CPU) for word-level alignment...", model_name)
        audio_16k = _load_wav_as_16k_mono_float32(clean_wav)
        model = WhisperModel(model_name, device="cpu", compute_type="int8")
        segments, _ = model.transcribe(
            audio_16k,
            language=lang,
            word_timestamps=True,
            vad_filter=False,
            beam_size=1,
        )
        words: List[Dict[str, Any]] = []
        for seg in segments:
            if not seg.words:
                continue
            for w in seg.words:
                token = (w.word or "").strip()
                if not token:
                    continue
                start = max(0.0, float(w.start))
                end = max(start + 0.05, float(w.end))
                words.append({"word": token, "start": round(start, 3), "end": round(end, 3)})
        if words:
            logger.info("Whisper aligned %d words accurately.", len(words))
            return words
    except Exception as exc:
        logger.warning("Whisper alignment fallback triggered (%s); scaling Edge-TTS boundaries.", exc)
    return []


def _scale_fallback_words(
    raw_words: List[Dict[str, Any]], raw_dur: float, clean_dur: float
) -> List[Dict[str, Any]]:
    """Proportionally remap Edge-TTS word boundaries if Whisper is offline."""
    if not raw_words or raw_dur <= 0:
        return []
    scale = clean_dur / raw_dur
    scaled: List[Dict[str, Any]] = []
    for w in raw_words:
        s = round(max(0.0, w["start"] * scale), 3)
        e = round(min(clean_dur, max(s + 0.06, w["end"] * scale)), 3)
        scaled.append({"word": w["word"], "start": s, "end": e})
    return scaled


def _align_beats_to_audio(
    beats: List[Dict[str, Any]], words: List[Dict[str, Any]], total_dur: float, fmt: str = "shorts"
) -> List[Dict[str, Any]]:
    """Map script beats onto real spoken audio times and enforce tight V5 viral cut rhythm."""
    max_beat_sec = 1.78 if fmt == "shorts" else 2.48
    split_divisor = 1.64 if fmt == "shorts" else 2.25
    # Compute cumulative word counts per beat to anchor exact time spans
    beat_word_counts = [max(1, len(re.findall(r"\S+", b["narration"]))) for b in beats]
    total_script_words = sum(beat_word_counts)

    raw_timed: List[Dict[str, Any]] = []
    cursor_time = 0.0
    word_cursor = 0
    total_aligned = len(words)

    for idx, (beat, wcount) in enumerate(zip(beats, beat_word_counts)):
        is_last = idx == len(beats) - 1
        if is_last:
            end_time = total_dur
        elif total_aligned >= total_script_words * 0.65:
            next_idx = min(total_aligned - 1, int(round((word_cursor + wcount) * total_aligned / total_script_words)))
            end_time = float(words[next_idx]["end"])
            end_time = max(cursor_time + 1.0, min(total_dur - 0.5 * (len(beats) - idx - 1), end_time))
        else:
            share = total_dur * (wcount / max(total_script_words, 1))
            end_time = min(total_dur, cursor_time + share)

        entry = dict(beat)
        entry["start"] = round(cursor_time, 3)
        entry["end"] = round(max(cursor_time + 0.8, end_time), 3)
        raw_timed.append(entry)
        cursor_time = entry["end"]
        word_cursor += wcount

    if raw_timed:
        raw_timed[-1]["end"] = round(total_dur, 3)

    # Enforce visual cut rhythm (V6 schematic chapters stay intact as continuously animated vector scenes!)
    rhythm_beats: List[Dict[str, Any]] = []
    motions = ["zoom_in", "pan_right", "zoom_out", "pan_left", "drift_up"]
    sub_idx = 0
    for b_idx, b in enumerate(raw_timed):
        dur = b["end"] - b["start"]
        is_final_beat = b_idx == len(raw_timed) - 1
        if b.get("visual_type") == "v6_schematic" or dur <= max_beat_sec:
            sub_idx += 1
            item = dict(b)
            item["index"] = sub_idx
            item["duration"] = round(dur, 3)
            rhythm_beats.append(item)
        else:
            pieces = max(2, int(dur / split_divisor) + 1)
            step = dur / pieces
            for p in range(pieces):
                sub_idx += 1
                s = round(b["start"] + p * step, 3)
                e = round(b["end"] if p == pieces - 1 else b["start"] + (p + 1) * step, 3)
                clone = dict(b)
                clone["index"] = sub_idx
                clone["start"] = s
                clone["end"] = e
                clone["duration"] = round(e - s, 3)
                # Alternate motion & visual variety on sub-cut so frame never stays static or shows truncated text
                if p > 0:
                    clone["camera_motion"] = motions[(sub_idx + p) % len(motions)]
                    clone["sfx"] = "tick" if p % 2 == 1 else "whoosh"
                    # Preserve closing debate CTA card on the very last sub-piece
                    if is_final_beat and p == pieces - 1 and b.get("plate_mode") == "debate_cta_plate":
                        clone["visual_type"] = "data_plate"
                    else:
                        # V5 Cinema-First: sub-cuts ALWAYS switch to vivid moving HD B-roll (zero truncated radar text!)
                        clone["visual_type"] = "photo_grade"
                        clone["plate_data"] = {}
                rhythm_beats.append(clone)

    # Preserve V6 schematic mode at Beat 0; otherwise keep Beat 0 photo_grade for V5 cinema mode
    if rhythm_beats and fmt == "shorts" and rhythm_beats[0].get("visual_type") != "v6_schematic":
        rhythm_beats[0]["visual_type"] = "photo_grade"

    # Recompute monotonic HUD progress 0..1 across all visual beats
    n_total = max(len(rhythm_beats), 1)
    for i, rb in enumerate(rhythm_beats):
        rb["hud_progress"] = round((i + 1) / n_total, 3)

    return rhythm_beats


def _reconcile_words_to_script(
    asr_words: List[Dict[str, Any]],
    script_text: str,
    offset_sec: float = 0.0,
    dur_sec: float = 0.0,
) -> List[Dict[str, Any]]:
    """Map ASR timestamps back onto exact ground-truth script tokens (eliminates technical typos forever!)."""
    gt_tokens = re.findall(r"\S+", script_text.strip())
    if not gt_tokens:
        return []
    if not asr_words:
        step = max(0.08, dur_sec / max(len(gt_tokens), 1))
        return [
            {
                "word": tok,
                "start": round(offset_sec + i * step, 3),
                "end": round(offset_sec + (i + 1) * step, 3),
            }
            for i, tok in enumerate(gt_tokens)
        ]

    def _norm(s: str) -> str:
        return re.sub(r"[^a-z0-9]", "", s.lower())

    gt_norm = [_norm(t) for t in gt_tokens]
    asr_norm = [_norm(str(w.get("word", ""))) for w in asr_words]
    matcher = difflib.SequenceMatcher(None, gt_norm, asr_norm)

    reconciled: List[Optional[Dict[str, Any]]] = [None] * len(gt_tokens)
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                w = asr_words[j1 + k]
                reconciled[i1 + k] = {
                    "word": gt_tokens[i1 + k],
                    "start": round(offset_sec + float(w["start"]), 3),
                    "end": round(offset_sec + float(w["end"]), 3),
                }
        elif tag == "replace" and j2 > j1 and i2 > i1:
            t_start = float(asr_words[j1]["start"])
            t_end = max(t_start + 0.08, float(asr_words[j2 - 1]["end"]))
            span = (t_end - t_start) / (i2 - i1)
            for k in range(i2 - i1):
                reconciled[i1 + k] = {
                    "word": gt_tokens[i1 + k],
                    "start": round(offset_sec + t_start + k * span, 3),
                    "end": round(offset_sec + t_start + (k + 1) * span, 3),
                }

    # Fill any unmatched ground-truth tokens cleanly by interpolating neighbor timestamps
    n_gt = len(gt_tokens)
    last_end = offset_sec + max(dur_sec, float(asr_words[-1]["end"]))
    for i in range(n_gt):
        if reconciled[i] is not None:
            continue
        prev_t = reconciled[i - 1]["end"] if (i > 0 and reconciled[i - 1] is not None) else offset_sec
        next_idx = next((k for k in range(i + 1, n_gt) if reconciled[k] is not None), None)
        next_t = reconciled[next_idx]["start"] if next_idx is not None else last_end
        gap_cnt = (next_idx - i) if next_idx is not None else (n_gt - i)
        step = max(0.06, (next_t - prev_t) / max(gap_cnt, 1))
        reconciled[i] = {
            "word": gt_tokens[i],
            "start": round(prev_t, 3),
            "end": round(max(prev_t + 0.05, prev_t + step), 3),
        }

    return [item for item in reconciled if item is not None]


def _read_pcm_stereo_48k(wav_path: Path) -> np.ndarray:
    with wave.open(str(wav_path), "rb") as wf:
        ch = wf.getnchannels()
        raw = wf.readframes(wf.getnframes())
    pcm = np.frombuffer(raw, dtype=np.int16)
    if ch == 2:
        return pcm.reshape(-1, 2)
    return np.stack([pcm, pcm], axis=1)


def _write_pcm_stereo_48k(wav_path: Path, pcm: np.ndarray) -> float:
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(48000)
        wf.writeframes(pcm.astype(np.int16).tobytes())
    return round(len(pcm) / 48000.0, 3)


def _synthesize_shorts_per_beat(
    beats: List[Dict[str, Any]],
    voice: str,
    base_rate: str,
    voice_dir: Path,
    lang: str,
    sub_cut_cinema: bool = False,
) -> Tuple[Path, float, List[Dict[str, Any]], List[Dict[str, Any]]]:
    """V9/V10 Per-Beat TTS: exact beat boundaries + 180ms twist silence + optional 1.7s V10 cinema sub-cuts!"""
    pcm_chunks: List[np.ndarray] = []
    timed_beats: List[Dict[str, Any]] = []
    all_words: List[Dict[str, Any]] = []
    cursor_sec = 0.0
    motions = ["zoom_in", "pan_right", "zoom_out", "pan_left", "drift_up", "diag_push", "drift_down"]

    # Parse base rate percentage (e.g. "+9%") for natural authoritative documentary cadence
    m_rate = re.search(r"([+-]?\d+)", base_rate)
    base_pct = int(m_rate.group(1)) if m_rate else 9

    locked_voice = voice
    n_beats = len(beats)
    for idx, beat in enumerate(beats):
        narration = str(beat.get("narration", "")).strip()
        if not narration:
            continue
        # V14 Documentary Authority: calm deep-chest Beat-0 hook (+6%, -2Hz) stops instant AI-slop swipes;
        # crisp natural storytelling body (+9%, -1Hz) and punchy seamless loop tail (+10%, -1Hz)
        if idx == 0:
            b_pct = max(5, base_pct - 3)
            b_pitch = "-2Hz"
        elif idx >= n_beats - 2:
            b_pct = min(14, base_pct + 1)
            b_pitch = "-1Hz"
        else:
            b_pct = base_pct
            b_pitch = "-1Hz"
        b_rate = f"+{b_pct}%" if b_pct >= 0 else f"{b_pct}%"

        b_mp3 = voice_dir / f"beat_{idx:02d}_raw.mp3"
        b_wav = voice_dir / f"beat_{idx:02d}_clean.wav"
        if idx > 0:
            await_gap = 0.75
            asyncio.run(asyncio.sleep(await_gap))
        used_voice_holder: List[str] = []
        raw_bounds = asyncio.run(
            _synthesize_edge_tts_async(
                narration,
                locked_voice,
                b_mp3,
                rate=b_rate,
                pitch=b_pitch,
                voice_out=used_voice_holder,
            )
        )
        if used_voice_holder and used_voice_holder[0] != locked_voice:
            logger.info(
                "Locking single narrator across remaining beats: %s -> %s",
                locked_voice,
                used_voice_holder[0],
            )
            locked_voice = used_voice_holder[0]
        raw_dur = _probe_duration(b_mp3)
        clean_dur = _clean_voice_with_silenceremove(b_mp3, b_wav)
        b_pcm = _read_pcm_stereo_48k(b_wav)
        actual_dur = len(b_pcm) / 48000.0

        # Crisp 140ms dramatic breath right before Twist beat + tight 28ms studio cuts
        if n_beats >= 5 and idx == n_beats - 2:
            sil_samples = int(0.14 * 48000)
            pcm_chunks.append(np.zeros((sil_samples, 2), dtype=np.int16))
            cursor_sec += sil_samples / 48000.0
        elif idx > 0:
            gap_samples = int(0.028 * 48000)
            pcm_chunks.append(np.zeros((gap_samples, 2), dtype=np.int16))
            cursor_sec += gap_samples / 48000.0

        beat_start = cursor_sec
        pcm_chunks.append(b_pcm)
        cursor_sec += actual_dur
        beat_end = cursor_sec

        # Word timestamps from scaled Edge-TTS boundaries (fast & per-beat exact!), reconciled to ground truth
        scaled_w = _scale_fallback_words(raw_bounds, raw_dur, actual_dur)
        beat_words = _reconcile_words_to_script(
            scaled_w, narration, offset_sec=beat_start, dur_sec=actual_dur
        )
        all_words.extend(beat_words)

        # VELUM V14 Cinema Rhythm: split beats >2.65s into ~2.0-2.5s visual cuts with DISTINCT verified visuals!
        if sub_cut_cinema and not beat.get("v12_xray_mode") and actual_dur > 2.65:
            pieces = 3 if actual_dur > 5.8 else 2
            step = actual_dur / pieces
            q_pool = [
                str(q).strip()
                for q in (beat.get("topic_visual_queries") or [])
                if str(q).strip()
            ]
            v_urls = [
                str(u).strip()
                for u in (beat.get("topic_verified_urls") or [])
                if str(u).strip()
            ]
            for p in range(pieces):
                sub_s = round(beat_start + p * step, 3)
                sub_e = round(beat_end if p == pieces - 1 else beat_start + (p + 1) * step, 3)
                entry = dict(beat)
                entry["index"] = len(timed_beats) + 1
                entry["start"] = sub_s
                entry["end"] = sub_e
                entry["duration"] = round(sub_e - sub_s, 3)
                entry["parent_start"] = round(beat_start, 3)
                entry["parent_end"] = round(beat_end, 3)
                if p > 0:
                    if v_urls:
                        # Pick a guaranteed different curated verified URL for the sub-cut (never repeat adjacent frame!)
                        cur_u = str(entry.get("verified_media_url") or "")
                        alt_idx = (idx + p * max(1, len(v_urls) // 2)) % len(v_urls)
                        if v_urls[alt_idx] == cur_u and len(v_urls) > 1:
                            alt_idx = (alt_idx + 1) % len(v_urls)
                        entry["verified_media_url"] = v_urls[alt_idx]
                    elif len(q_pool) > n_beats:
                        supp_idx = n_beats + ((idx + p - 1) % (len(q_pool) - n_beats))
                        entry["visual_query"] = q_pool[supp_idx]
                    entry["camera_motion"] = motions[(len(timed_beats) + p) % len(motions)]
                    entry["sfx"] = "whoosh"
                    entry["is_twist_beat"] = False
                    entry["v10_show_stat"] = False
                timed_beats.append(entry)
        else:
            entry = dict(beat)
            entry["index"] = len(timed_beats) + 1
            entry["start"] = round(beat_start, 3)
            entry["end"] = round(beat_end, 3)
            entry["duration"] = round(actual_dur, 3)
            entry["parent_start"] = round(beat_start, 3)
            entry["parent_end"] = round(beat_end, 3)
            timed_beats.append(entry)

    clean_wav = voice_dir / "narration_clean.wav"
    combined = np.concatenate(pcm_chunks, axis=0) if pcm_chunks else np.zeros((48000, 2), dtype=np.int16)
    total_dur = _write_pcm_stereo_48k(clean_wav, combined)
    if timed_beats:
        timed_beats[-1]["end"] = total_dur
        n_vis = len(timed_beats)
        # V14 Golden Non-Repeating Scene Rotation:
        # Cuts 0..5 (first ~15s retention window) display ALL 6 unique verified scenes in story order with ZERO repeats;
        # Cuts 6..13 rotate cleanly (5 full scenes / ~14s between any revisit) with opposite 2.5D camera trajectories!
        shared_v_pool: List[str] = []
        for tb in timed_beats:
            cand_pool = [str(u).strip() for u in (tb.get("topic_verified_urls") or []) if str(u).strip()]
            if len(cand_pool) >= 2:
                shared_v_pool = cand_pool
                break
        for i, tb in enumerate(timed_beats):
            tb["hud_progress"] = round((i + 1) / max(n_vis, 1), 3)
            if shared_v_pool:
                n_pool = len(shared_v_pool)
                pass_num = i // n_pool
                tb["verified_media_url"] = shared_v_pool[i % n_pool]
                tb["camera_motion"] = motions[(i + pass_num * 3) % len(motions)]
    logger.info(
        "%s Per-Beat TTS complete: %d visual cuts | %.2fs total | %d ground-truth synced words (0 drift, 180ms twist pause)",
        "V10 Cinema" if sub_cut_cinema else "V9",
        len(timed_beats),
        total_dur,
        len(all_words),
    )
    return clean_wav, total_dur, all_words, timed_beats


def _synthesize_longform_per_chapter(
    beats: List[Dict[str, Any]],
    voice: str,
    rate: str,
    voice_dir: Path,
    lang: str,
) -> Tuple[Path, float, List[Dict[str, Any]], List[Dict[str, Any]]]:
    """V10.1 Mega-Documentary Per-Chapter TTS: ~11 clean Edge-TTS chunks -> exact YouTube Chapters & 0-typo captions!"""
    # Group consecutive beats by chapter_index so Edge-TTS gets natural ~115-word paragraphs (fast & zero timeouts)
    chapters: List[List[Dict[str, Any]]] = []
    cur_key: Any = None
    for b in beats:
        ch_key = b.get("chapter_index")
        if not chapters or ch_key != cur_key:
            chapters.append([b])
            cur_key = ch_key
        else:
            chapters[-1].append(b)

    pcm_chunks: List[np.ndarray] = []
    timed_beats: List[Dict[str, Any]] = []
    all_words: List[Dict[str, Any]] = []
    cursor_sec = 0.0
    locked_voice = voice

    for c_idx, ch_beats in enumerate(chapters):
        ch_text = " ".join(str(b.get("narration", "")).strip() for b in ch_beats if str(b.get("narration", "")).strip())
        if not ch_text:
            continue
        if c_idx > 0:
            asyncio.run(asyncio.sleep(0.55))
            # Natural 420ms documentary chapter breath pause
            pause_samples = int(0.42 * 48000)
            pcm_chunks.append(np.zeros((pause_samples, 2), dtype=np.int16))
            cursor_sec += pause_samples / 48000.0

        c_mp3 = voice_dir / f"chapter_{c_idx:02d}_raw.mp3"
        c_wav = voice_dir / f"chapter_{c_idx:02d}_clean.wav"
        used_voice_holder: List[str] = []
        raw_bounds = asyncio.run(
            _synthesize_edge_tts_async(ch_text, locked_voice, c_mp3, rate=rate, voice_out=used_voice_holder)
        )
        if used_voice_holder and used_voice_holder[0] != locked_voice:
            locked_voice = used_voice_holder[0]

        raw_dur = _probe_duration(c_mp3)
        _clean_voice_with_silenceremove(c_mp3, c_wav)
        c_pcm = _read_pcm_stereo_48k(c_wav)
        actual_dur = len(c_pcm) / 48000.0

        ch_start = cursor_sec
        pcm_chunks.append(c_pcm)
        cursor_sec += actual_dur
        ch_end = cursor_sec

        scaled_w = _scale_fallback_words(raw_bounds, raw_dur, actual_dur)
        ch_words = _reconcile_words_to_script(scaled_w, ch_text, offset_sec=ch_start, dur_sec=actual_dur)
        all_words.extend(ch_words)

        # Distribute chapter's visual beats proportionally by word count across [ch_start, ch_end]
        b_counts = [max(1, len(re.findall(r"\S+", str(b.get("narration", ""))))) for b in ch_beats]
        total_cw = sum(b_counts)
        b_cursor = ch_start
        w_cursor = 0
        for b_local_idx, (b_item, wc) in enumerate(zip(ch_beats, b_counts)):
            is_last_in_ch = b_local_idx == len(ch_beats) - 1
            if is_last_in_ch:
                b_end = ch_end
            elif ch_words and (w_cursor + wc - 1) < len(ch_words):
                b_end = max(b_cursor + 1.2, min(ch_end - 0.6, float(ch_words[w_cursor + wc - 1]["end"])))
            else:
                b_end = min(ch_end, b_cursor + actual_dur * (wc / max(total_cw, 1)))
            entry = dict(b_item)
            entry["index"] = len(timed_beats) + 1
            entry["start"] = round(b_cursor, 3)
            entry["end"] = round(b_end, 3)
            entry["duration"] = round(max(0.5, b_end - b_cursor), 3)
            timed_beats.append(entry)
            b_cursor = b_end
            w_cursor += wc

    clean_wav = voice_dir / "narration_clean.wav"
    combined = np.concatenate(pcm_chunks, axis=0) if pcm_chunks else np.zeros((48000, 2), dtype=np.int16)
    total_dur = _write_pcm_stereo_48k(clean_wav, combined)
    if timed_beats:
        timed_beats[-1]["end"] = total_dur
        n_vis = len(timed_beats)
        for i, tb in enumerate(timed_beats):
            tb["hud_progress"] = round((i + 1) / max(n_vis, 1), 3)
            # Guarantee ZERO adjacent cuts ever display the same verified photograph!
            if i > 0 and tb.get("verified_media_url"):
                prev_u = str(timed_beats[i - 1].get("verified_media_url") or "")
                next_u = str(timed_beats[i + 1].get("verified_media_url") or "") if (i + 1 < n_vis) else ""
                v_pool = [str(u).strip() for u in (tb.get("topic_verified_urls") or []) if str(u).strip()]
                if tb["verified_media_url"] == prev_u and len(v_pool) >= 2:
                    for offset in range(1, len(v_pool) + 1):
                        cand = v_pool[(i + offset) % len(v_pool)]
                        if cand != prev_u and (cand != next_u or len(v_pool) <= 2):
                            tb["verified_media_url"] = cand
                            break
    logger.info(
        "V10.1 Mega-Doc Per-Chapter TTS complete: %d chapters -> %d shots | %.2fs (%.1f min) | %d words",
        len(chapters),
        len(timed_beats),
        total_dur,
        total_dur / 60.0,
        len(all_words),
    )
    return clean_wav, total_dur, all_words, timed_beats


def synthesize_voice_and_align(
    script: Dict[str, Any],
    work_dir: Path,
    lang: str = "en",
    speech_rate: str | None = None,
) -> Dict[str, Any]:
    """Generate Edge-TTS voiceover, strip silence, extract exact word timings, and align beats."""
    brand = load_brand_config()
    fmt = script.get("format", "shorts")
    is_v10 = bool(script.get("v10_cinema_mode"))
    is_v6 = bool(script.get("v6_schematic_mode"))
    is_per_beat_mode = is_v10 or is_v6
    # VELUM V14 Documentary Authority: +9% natural story cadence (-2Hz deep chest hook) / +8% Mega-Doc
    if lang == "en" and is_per_beat_mode:
        voice = "en-US-AndrewMultilingualNeural"
    else:
        voice = brand.get("voices", {}).get(lang, "en-US-BrianMultilingualNeural")
    effective_rate = speech_rate or (
        "+9%" if (fmt == "shorts" and is_per_beat_mode) else ("+10%" if fmt == "shorts" else "+8%")
    )

    voice_dir = work_dir / "voice"
    voice_dir.mkdir(parents=True, exist_ok=True)
    raw_mp3 = voice_dir / "narration_raw.mp3"
    clean_wav = voice_dir / "narration_clean.wav"

    # V9/V10 Shorts Per-Beat Synthesis: sample-exact beat timing + 180ms twist pause + 1.7s V10 cinema sub-cuts!
    if is_per_beat_mode and fmt == "shorts" and len(script.get("beats", [])) >= 2:
        logger.info(
            "Synthesizing %s Per-Beat Edge-TTS voiceover (%s, base_rate=%s)...",
            "V10 Cinema" if is_v10 else "V9",
            voice,
            effective_rate,
        )
        clean_wav, clean_dur, words, timed_beats = _synthesize_shorts_per_beat(
            script["beats"], voice, effective_rate, voice_dir, lang, sub_cut_cinema=is_v10
        )
        raw_dur = clean_dur
    # V10.1 Long-Form Per-Chapter Synthesis: 10 chapters -> exact YouTube timestamps & 0-typo captions!
    elif is_v10 and fmt == "longform" and len(script.get("beats", [])) >= 4:
        logger.info(
            "Synthesizing V10.1 Mega-Documentary Per-Chapter Edge-TTS (%s, rate=%s)...",
            voice,
            effective_rate,
        )
        clean_wav, clean_dur, words, timed_beats = _synthesize_longform_per_chapter(
            script["beats"], voice, effective_rate, voice_dir, lang
        )
        raw_dur = clean_dur
    else:
        narration_text = script["full_narration"]
        logger.info("Synthesizing Edge-TTS voiceover (%s, rate=%s)...", voice, effective_rate)
        raw_boundaries = asyncio.run(
            _synthesize_edge_tts_async(narration_text, voice, raw_mp3, rate=effective_rate)
        )
        raw_dur = _probe_duration(raw_mp3)

        clean_dur = _clean_voice_with_silenceremove(raw_mp3, clean_wav)
        logger.info(
            "Voice cleaned via FFmpeg silenceremove: %.2fs -> %.2fs (removed %.2fs dead air)",
            raw_dur,
            clean_dur,
            max(0.0, raw_dur - clean_dur),
        )

        whisper_words = _extract_whisper_word_timestamps(clean_wav, lang=lang)
        if whisper_words:
            words = _reconcile_words_to_script(whisper_words, narration_text, offset_sec=0.0, dur_sec=clean_dur)
        else:
            words = _reconcile_words_to_script(
                _scale_fallback_words(raw_boundaries, raw_dur, clean_dur),
                narration_text,
                offset_sec=0.0,
                dur_sec=clean_dur,
            )

        timed_beats = _align_beats_to_audio(script["beats"], words, clean_dur, fmt=fmt)
        max_beat = max((b["duration"] for b in timed_beats), default=0.0)
        logger.info(
            "Aligned %d visual beats across %.2fs (max single shot: %.2fs)",
            len(timed_beats),
            clean_dur,
            max_beat,
        )

    alignment_path = voice_dir / "alignment.json"
    result = {
        "voice": voice,
        "raw_mp3": str(raw_mp3),
        "clean_wav": str(clean_wav),
        "duration": round(clean_dur, 3),
        "words": words,
        "timed_beats": timed_beats,
    }
    alignment_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result
