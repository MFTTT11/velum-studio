"""Broadcast-Grade 4K Shorts / 1080p Long-Form 60fps Cinematic Video Compositor (FFmpeg + OpenCV + LibASS).

Features:
- Fast internal 60fps subpixel Ken Burns zoom/pan at 1080x1920 / 1920x1080 (zero zoompan integer jitter)
- True 4K Vertical (2160x3840 @ 60fps) Lanczos + Unsharp final master for Shorts to force YouTube VP9/AV1
- Parallel beat media prefetching with alternating graded footage & animated Netflix/Vox data plates (<=2.5s cuts)
- 0-2.1s high-contrast Shock Hook explosion + sub-bass/whoosh audio punch
- Live Telemetry HUD overlay (progress rail, live metrics, open-loop retention badge, watermark)
- Dark Netflix/Vox cinematic color grading (teal-obsidian shadow LUT + vignette)
- Word-by-word kinetic scaling ASS captions synchronized to Whisper timestamps
- 3-stem cinema audio: cleaned narration + auto-ducked tension bed (`sidechaincompress`)
  + sample-accurate beat-synced SFX track, mastered via FFmpeg `loudnorm` (-14 LUFS)
"""

from __future__ import annotations

import gc
import math
import re
import subprocess
import wave
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np
from PIL import Image, ImageDraw

from core.config import get_ffmpeg_bin, get_logger, load_brand_config, resolve_font
from engine.hud_renderer import render_data_plate, render_hud_overlay
from engine.media_fetcher import MediaFetcher
from engine.schematic_engine import (
    prepare_v6_chapter_context,
    render_v6_schematic_frame,
    render_v6_stream_frame_bgr,
)
from engine.sfx_music_engine import SAMPLE_RATE, generate_audio_pack
from engine.v10_cinema import render_v10_cinema_overlay
from engine.v7_mechanisms import V7_MECHANISM_RENDERERS

logger = get_logger("video_composer")


def _build_grade_luts() -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """V11 Crystal-Glass OLED HDR LUTs: pure deep blacks (0->0), sparkling highlights (1->1), zero gray haze."""
    x = np.arange(256, dtype=np.float32) / 255.0
    # True anchor-locked cinema S-curve (0.0 stays 0.0, 1.0 stays 1.0 -> razor-sharp HDR contrast!)
    scurve = np.clip(x * x * (3.0 - 2.0 * x) * 0.36 + x * 0.64, 0.0, 1.0)
    curve_lut = np.clip(np.rint(scurve * 255.0), 0, 255).astype(np.uint8)

    # Gentle adaptive shadow recovery ONLY for genuinely dark night/space footage (keeps deep blacks clean!)
    lifted = np.clip(x**0.84, 0.0, 1.0)
    lifted_scurve = np.clip(lifted * lifted * (3.0 - 2.0 * lifted) * 0.30 + lifted * 0.70, 0.0, 1.0)
    dark_lift_lut = np.clip(np.rint(lifted_scurve * 255.0), 0, 255).astype(np.uint8)

    # Subtle modern Sony/Apple cinema split-tone (clean cool shadows + crisp warm highlights, never muddy)
    luma = np.arange(256, dtype=np.float32) / 255.0
    shadow_w = np.clip((0.42 - luma) / 0.42, 0.0, 1.0) * np.clip(luma / 0.08, 0.0, 1.0)
    high_w = np.clip((luma - 0.56) / 0.44, 0.0, 1.0) * np.clip((1.0 - luma) / 0.06, 0.0, 1.0)
    split_lut = np.stack(
        [
            np.rint((shadow_w * 0.026 - high_w * 0.012) * 255.0),  # B
            np.rint((shadow_w * 0.010 + high_w * 0.008) * 255.0),  # G
            np.rint((-shadow_w * 0.010 + high_w * 0.026) * 255.0),  # R
        ],
        axis=1,
    ).astype(np.int16)
    return curve_lut, dark_lift_lut, split_lut


_GRADE_CURVE_LUT, _DARK_LIFT_LUT, _SPLIT_TONE_LUT = _build_grade_luts()


@lru_cache(maxsize=8)
def _get_vignette_mask_u16(h: int, w: int) -> np.ndarray:
    """Precompute whisper-light Q8 edge vignette (0.88..1.0 so center & skies stay 100% luminous glass)."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = (xx / max(w - 1, 1) - 0.5) * 2.0
    ny = (yy / max(h - 1, 1) - 0.5) * 2.0
    dist2 = nx * nx + ny * ny
    vig = np.clip(1.0 - 0.10 * (dist2**1.35), 0.88, 1.0)[:, :, None]
    return np.rint(vig * 256.0).astype(np.uint16)


def _apply_cinematic_grade(bgr: np.ndarray) -> np.ndarray:
    """V11 Crystal-Glass HDR Cinema Grade: pure OLED blacks, luminous highlights & micro-clarity pop."""
    sample_mean = float(bgr[::16, ::16].mean())
    lut = _DARK_LIFT_LUT if sample_mean < 52.0 else _GRADE_CURVE_LUT
    base = cv2.LUT(bgr, lut)
    gray = cv2.cvtColor(base, cv2.COLOR_BGR2GRAY)
    toned = np.clip(base.astype(np.int16) + _SPLIT_TONE_LUT[gray], 0, 255).astype(np.uint16)
    h, w = bgr.shape[:2]
    graded = ((toned * _get_vignette_mask_u16(h, w)) >> 8).astype(np.uint8)
    # Local micro-clarity unsharp mask (Lightroom Clarity pop — turns soft HD into glass-sharp 4K!)
    blur = cv2.GaussianBlur(graded, (0, 0), sigmaX=1.05)
    return cv2.addWeighted(graded, 1.32, blur, -0.32, 0.0)


def _extract_hero_bg_pil(
    spec: Dict[str, Any], fetcher: MediaFetcher, size: Tuple[int, int]
) -> Optional[Image.Image]:
    """Load a vibrant real HD background frame behind Frame-0 Thumbnail Cover / Closing Debate CTA."""
    w, h = size
    clip_path = spec.get("hero_clip_path")
    if clip_path is not None and Path(clip_path).exists():
        cap = cv2.VideoCapture(str(clip_path))
        try:
            ok, f_bgr = cap.read()
            if ok and f_bgr is not None:
                if f_bgr.shape[1] != w or f_bgr.shape[0] != h:
                    f_bgr = cv2.resize(f_bgr, (w, h), interpolation=cv2.INTER_LINEAR)
                graded = _apply_cinematic_grade(f_bgr)
                return Image.fromarray(cv2.cvtColor(graded, cv2.COLOR_BGR2RGB))
        finally:
            cap.release()
    photo_path = spec.get("hero_photo_path")
    if photo_path is None and spec.get("query"):
        photo_path = fetcher.fetch_photo_plate(spec["query"], size, variant_index=int(spec.get("idx", 0)))
    if photo_path is not None and Path(photo_path).exists():
        pil_img = Image.open(photo_path).convert("RGB")
        if pil_img.size != (w, h):
            pil_img = pil_img.resize((w, h), Image.Resampling.LANCZOS)
        graded = _apply_cinematic_grade(cv2.cvtColor(np.asarray(pil_img), cv2.COLOR_RGB2BGR))
        return Image.fromarray(cv2.cvtColor(graded, cv2.COLOR_BGR2RGB))
    return None


def _load_beat_visual(
    spec: Dict[str, Any],
    fetcher: MediaFetcher,
    size: Tuple[int, int],
) -> Dict[str, Any]:
    """Materialize a single beat's graded frames on demand so peak RAM stays under ~450 MB."""
    w, h = size
    if spec["kind"] == "v6_schematic":
        # VELUM V9: Load REAL motion video frames OR verified real photo for Ch1 Reality->X-Ray Hook (never synthetic blobs!)
        real_pil: Optional[Image.Image] = None
        real_motion_frames: List[Image.Image] = []
        clip_path = spec.get("real_clip_path")
        if clip_path is not None and Path(clip_path).exists():
            cap = cv2.VideoCapture(str(clip_path))
            try:
                while len(real_motion_frames) < 72:
                    ok, f_bgr = cap.read()
                    if not ok or f_bgr is None:
                        break
                    if f_bgr.shape[1] != w or f_bgr.shape[0] != h:
                        f_bgr = cv2.resize(f_bgr, (w, h), interpolation=cv2.INTER_LINEAR)
                    graded_bgr = _apply_cinematic_grade(f_bgr)
                    real_motion_frames.append(Image.fromarray(cv2.cvtColor(graded_bgr, cv2.COLOR_BGR2RGB)))
            finally:
                cap.release()
            if len(real_motion_frames) >= 12:
                real_pil = real_motion_frames[0]
            else:
                real_motion_frames = []

        if real_pil is None:
            rb_path = spec.get("real_backdrop_path")
            if rb_path is not None and MediaFetcher.is_real_media_file(Path(rb_path)):
                try:
                    p_img = Image.open(rb_path).convert("RGB")
                    if p_img.size != (w, h):
                        p_img = p_img.resize((w, h), Image.Resampling.LANCZOS)
                    graded_bgr = _apply_cinematic_grade(cv2.cvtColor(np.asarray(p_img), cv2.COLOR_RGB2BGR))
                    real_pil = Image.fromarray(cv2.cvtColor(graded_bgr, cv2.COLOR_BGR2RGB))
                except Exception as exc:
                    logger.debug("V9 real backdrop skipped for chapter %s (%s)", spec.get("chapter_num"), type(exc).__name__)

        ch_num = int(spec.get("chapter_num", 1))
        tot_ch = int(spec.get("total_chapters", 6))
        ctx = prepare_v6_chapter_context(
            schematic_mode=spec.get("schematic_mode", "step_sequence_blueprint"),
            schematic_data=spec.get("schematic_data", {}),
            size=size,
            chapter_num=ch_num,
            total_chapters=tot_ch,
            chapter_tag=str(spec.get("chapter_tag", "MECHANISM")),
            headline_line1=str(spec.get("headline_line1", "HIDDEN SCALE")),
            headline_line2=str(spec.get("headline_line2", "EXPOSED")),
            accent_word=str(spec.get("accent_word", "")),
            episode_num=int(spec.get("episode_num", 9)),
            source_credit=str(spec.get("source_credit", "VELUM ARCHIVE")),
            real_backdrop_rgb=real_pil,
            real_motion_frames=real_motion_frames if real_motion_frames else None,
            hook_reality_mode=(ch_num == 1 and (real_pil is not None or bool(real_motion_frames))),
            show_subscribe_cta=(ch_num >= max(2, tot_ch - 1)),
        )
        return {"kind": "v6_schematic_stream", "ctx": ctx}

    if spec["kind"] == "photo_grade":
        clip_path = spec.get("clip_path")
        max_frames = int(spec.get("max_frames", 72))
        clip_frames: List[np.ndarray] = []
        if clip_path is not None:
            cap = cv2.VideoCapture(str(clip_path))
            try:
                while len(clip_frames) < max_frames:
                    ok, f_bgr = cap.read()
                    if not ok or f_bgr is None:
                        break
                    if f_bgr.shape[1] != w or f_bgr.shape[0] != h:
                        f_bgr = cv2.resize(f_bgr, (w, h), interpolation=cv2.INTER_CUBIC)
                    clip_frames.append(_apply_cinematic_grade(f_bgr))
            finally:
                cap.release()
        if len(clip_frames) >= 12:
            return {"kind": "video", "frames": clip_frames}
        photo_path = spec.get("photo_path") or fetcher.fetch_photo_plate(
            spec["query"],
            size,
            variant_index=int(spec["idx"]),
            fallback_queries=spec.get("fallback_queries"),
        )
        pil_photo = Image.open(photo_path).convert("RGB")
        raw_bgr = cv2.cvtColor(np.asarray(pil_photo), cv2.COLOR_RGB2BGR)
        return {"kind": "photo", "image": _apply_cinematic_grade(raw_bgr)}

    anim_frames: List[np.ndarray] = []
    steps = 28
    plate_mode = spec.get("plate_mode", "metric_hero")
    plate_data = spec.get("plate_data", {})
    hero_bg = (
        _extract_hero_bg_pil(spec, fetcher, size)
        if plate_mode in ("split_vs_clash", "debate_cta_plate", "dual_fact_spotlight")
        else None
    )
    for s in range(steps):
        phase_t = s / max(steps - 1, 1)
        anim_t = min(1.0, phase_t * 1.42)
        pil_plate = render_data_plate(
            plate_mode,
            plate_data,
            size,
            anim_t=anim_t,
            phase_t=phase_t,
            bg_image=hero_bg,
        )
        anim_frames.append(cv2.cvtColor(np.asarray(pil_plate), cv2.COLOR_RGB2BGR))
    return {"kind": "plate", "frames": anim_frames}


def _ken_burns_frame(
    src_bgr: np.ndarray,
    out_w: int,
    out_h: int,
    progress: float,
    motion: str,
    global_t_sec: float = 0.0,
    beat_idx: int = 0,
) -> np.ndarray:
    """V14 2.5D Organic Cinema Camera: cubic speed-ramp zoom/pan + subtle handheld breathing drift at 60fps."""
    sh, sw = src_bgr.shape[:2]
    t = max(0.0, min(1.0, progress))
    # Speed-ramp curve: snappy magnetic push on beat entry, buttery documentary glide through body
    fast_entry = 1.0 - (1.0 - t) ** 2.4
    smooth_t = 0.55 * fast_entry + 0.45 * (t * t * (3.0 - 2.0 * t))

    min_scale = max(out_w / sw, out_h / sh)
    if motion == "zoom_in":
        scale = min_scale * (1.03 + 0.17 * smooth_t)
        dx_frac, dy_frac = 0.0, 0.0
    elif motion == "zoom_out":
        scale = min_scale * (1.20 - 0.16 * smooth_t)
        dx_frac, dy_frac = 0.0, 0.0
    elif motion == "pan_right":
        scale = min_scale * (1.15 + 0.04 * smooth_t)
        dx_frac = -0.065 + 0.13 * smooth_t
        dy_frac = 0.0
    elif motion == "pan_left":
        scale = min_scale * (1.15 + 0.04 * smooth_t)
        dx_frac = 0.065 - 0.13 * smooth_t
        dy_frac = 0.0
    elif motion == "drift_down":
        scale = min_scale * (1.07 + 0.10 * smooth_t)
        dx_frac = 0.0
        dy_frac = -0.055 + 0.11 * smooth_t
    elif motion == "diag_push":
        scale = min_scale * (1.05 + 0.15 * smooth_t)
        dx_frac = -0.045 + 0.09 * smooth_t
        dy_frac = 0.04 - 0.08 * smooth_t
    else:  # drift_up
        scale = min_scale * (1.06 + 0.11 * smooth_t)
        dx_frac = 0.0
        dy_frac = 0.055 - 0.11 * smooth_t

    # Subtle handheld documentary breathing drift (prevents stiff slideshow robotics!)
    drift_x = 0.0045 * math.sin(global_t_sec * 1.85 + beat_idx * 1.7)
    drift_y = 0.0038 * math.cos(global_t_sec * 1.45 + beat_idx * 2.3)

    cx = sw * 0.5 + sw * (dx_frac + drift_x)
    cy = sh * 0.5 + sh * (dy_frac + drift_y)

    # Clamp center so transformed image ALWAYS covers 100% of out_w x out_h
    half_w_in_src = (out_w * 0.5) / scale
    half_h_in_src = (out_h * 0.5) / scale
    cx = max(half_w_in_src + 1.0, min(sw - half_w_in_src - 1.0, cx))
    cy = max(half_h_in_src + 1.0, min(sh - half_h_in_src - 1.0, cy))

    tx = out_w * 0.5 - cx * scale
    ty = out_h * 0.5 - cy * scale
    mat = np.array([[scale, 0.0, tx], [0.0, scale, ty]], dtype=np.float32)

    return cv2.warpAffine(
        src_bgr,
        mat,
        (out_w, out_h),
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_REFLECT_101,
    )


def _prepare_hud_blend_cache(hud_rgba: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Precompute active row indices and premultiplied BGR for ultra-fast contiguous compositing."""
    alpha = hud_rgba[:, :, 3]
    active_rows = np.flatnonzero(alpha.any(axis=1))
    a16 = alpha[active_rows, :, None].astype(np.uint16)
    inv_a16 = 255 - a16
    fg_premult = hud_rgba[active_rows][:, :, [2, 1, 0]].astype(np.uint16) * a16
    return active_rows, inv_a16, fg_premult


def _apply_hud_blend_fast(
    base_bgr: np.ndarray, active_rows: np.ndarray, inv_a16: np.ndarray, fg_premult: np.ndarray
) -> np.ndarray:
    """Blend HUD onto active rows via contiguous NumPy ops (~3x faster than 2D boolean masking)."""
    if len(active_rows) == 0:
        return base_bgr
    out = base_bgr.copy()
    bg = out[active_rows].astype(np.uint16)
    out[active_rows] = ((bg * inv_a16 + fg_premult) >> 8).astype(np.uint8)
    return out


def _render_v12_xray_rgba(
    size: Tuple[int, int],
    box: Tuple[int, int, int, int],
    mech_key: str,
    mech_data: Dict[str, Any],
    accent_name: str,
    local_t: float,
) -> np.ndarray:
    """Render live 60fps bespoke physics simulation inside a glowing rounded X-Ray viewport."""
    w, h = size
    vx0, vy0, vx1, vy1 = box
    accent_rgb = {
        "cyan": (34, 211, 238),
        "amber": (245, 180, 24),
        "coral": (244, 63, 94),
        "mint": (16, 185, 129),
    }.get(accent_name, (34, 211, 238))
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay, "RGBA")
    # Glowing double-line X-Ray glass frame + corner calibration brackets
    draw.rounded_rectangle(
        [vx0, vy0, vx1, vy1],
        radius=26,
        fill=(6, 11, 20, 44),
        outline=(34, 211, 238, 225),
        width=3,
    )
    renderer_fn = V7_MECHANISM_RENDERERS.get(mech_key) or V7_MECHANISM_RENDERERS.get("mech_universal_xray")
    if renderer_fn is not None:
        anim_t = min(1.0, local_t * 1.95)
        renderer_fn(draw, (vx0 + 10, vy0 + 12, vx1 - 10, vy1 - 8), mech_data, anim_t, local_t, accent_rgb)
    return np.asarray(overlay, dtype=np.uint8)


def _composite_v12_xray_viewport(
    frame_bgr: np.ndarray,
    xray_rgba: np.ndarray,
    box: Tuple[int, int, int, int],
    local_frame: int,
) -> np.ndarray:
    """Peel real 4K footage open via a glowing cyan laser beam into a frosted-glass X-Ray physics window."""
    h, w = frame_bgr.shape[:2]
    vx0, vy0, vx1, vy1 = box
    peel_frames = 16
    if local_frame < peel_frames:
        raw_p = (local_frame + 1) / float(peel_frames)
        eased_p = 1.0 - (1.0 - raw_p) ** 3
        wipe_y = max(vy0 + 8, min(vy1, int(round(vy0 + (vy1 - vy0) * eased_p))))
    else:
        wipe_y = vy1

    out = frame_bgr.copy()
    roi = out[vy0:wipe_y, vx0:vx1]
    rh, rw = roi.shape[:2]
    if rh >= 8 and rw >= 8:
        small = cv2.resize(roi, (max(4, rw // 4), max(4, rh // 4)), interpolation=cv2.INTER_AREA)
        blurred = cv2.GaussianBlur(small, (7, 7), 1.8)
        frosted = cv2.resize(blurred, (rw, rh), interpolation=cv2.INTER_LINEAR)
        # Keep 22% real footage color glow shimmering through 78% deep obsidian glass
        glass_bgr = np.clip(
            frosted.astype(np.float32) * 0.22 + np.array([22.0, 13.0, 8.0], dtype=np.float32) * 0.78,
            0,
            255,
        ).astype(np.uint8)
        ov_slice = xray_rgba[vy0:wipe_y, vx0:vx1]
        a16 = ov_slice[:, :, 3:4].astype(np.uint16)
        fg_bgr = ov_slice[:, :, [2, 1, 0]].astype(np.uint16)
        out[vy0:wipe_y, vx0:vx1] = ((glass_bgr.astype(np.uint16) * (255 - a16) + fg_bgr * a16) >> 8).astype(np.uint8)

    # Glowing electric cyan X-Ray laser peel bar during the opening 0.27s sweep!
    if local_frame < peel_frames:
        b0, b1 = max(0, wipe_y - 9), min(h, wipe_y + 9)
        out[b0:b1, vx0:vx1] = np.clip(
            out[b0:b1, vx0:vx1].astype(np.float32) * 0.30
            + np.array([238.0, 211.0, 34.0], dtype=np.float32) * 0.70,
            0,
            255,
        ).astype(np.uint8)
        c0, c1 = max(0, wipe_y - 2), min(h, wipe_y + 2)
        out[c0:c1, vx0:vx1] = (255, 252, 238)
    return out


def _format_ass_time(sec: float) -> str:
    sec = max(0.0, sec)
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = int(sec % 60)
    cs = int(round((sec - math.floor(sec)) * 100))
    if cs >= 100:
        cs = 99
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def _escape_ass_text(text: str) -> str:
    return text.replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}")


def build_kinetic_ass_subtitles(
    words: List[Dict[str, Any]],
    out_ass_path: Path,
    size: Tuple[int, int],
    editorial_v6: bool = False,
) -> Path:
    """Generate Whisper-synced captions (V6 clean editorial style or kinetic Shorts pop)."""
    w, h = size
    is_vertical = h > w

    # Resolve crisp bold font family name for libass across Windows and Ubuntu Linux
    font_path = resolve_font("headline" if (is_vertical or not editorial_v6) else "body").lower()
    if "bahnschrift" in font_path:
        font_name = "Bahnschrift"
    elif "robotocondensed" in font_path:
        font_name = "Roboto Condensed"
    elif "roboto" in font_path:
        font_name = "Roboto"
    elif "liberationsansnarrow" in font_path:
        font_name = "Liberation Sans Narrow"
    elif "liberationsans" in font_path:
        font_name = "Liberation Sans"
    elif "impact" in font_path:
        font_name = "Impact"
    elif "arial" in font_path:
        font_name = "Arial"
    else:
        font_name = "DejaVu Sans"

    if editorial_v6 and is_vertical:
        font_size = 78
        margin_v = 540
        margin_l = 64
        margin_r = 165
        outline_w = 6
        shadow_w = 3
        spacing = 0.8
    elif editorial_v6 and not is_vertical:
        font_size = 54
        margin_v = 68
        margin_l = 140
        margin_r = 140
        outline_w = 4
        shadow_w = 3
        spacing = 0.6
    else:
        font_size = 88 if is_vertical else 68
        margin_v = 470 if is_vertical else 78
        margin_l = 58 if is_vertical else 120
        margin_r = 165 if is_vertical else 120
        outline_w = 8
        shadow_w = 4
        spacing = 1.2

    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {w}
PlayResY: {h}
ScaledBorderAndShadow: yes
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Kinetic,{font_name},{font_size},&H00FAF7F5,&H000B9EF5,&H00070C14,&H88070C14,-1,0,0,0,100,100,{spacing},0,1,{outline_w},{shadow_w},2,{margin_l},{margin_r},{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    # Fuse split Whisper numeric/currency tokens ("$1" + ".2" -> "$1.2", "99" + "%" -> "99%")
    merged_words: List[Dict[str, Any]] = []
    for raw_w in words:
        tok = str(raw_w.get("word", "")).strip()
        if not tok:
            continue
        if merged_words and (
            tok.startswith((".", ",", "%", "'", "’"))
            or (re.match(r"^\d", tok) and merged_words[-1]["word"].endswith(("$", ".", ",")))
            or tok.lower() in ("ms", "km", "°c", "°f")
        ):
            merged_words[-1]["word"] = merged_words[-1]["word"] + tok
            merged_words[-1]["end"] = max(float(merged_words[-1]["end"]), float(raw_w["end"]))
        else:
            merged_words.append(dict(raw_w, word=tok))

    # Group words cleanly (V13 eye-level 2-word dopamine pops on Shorts; 5-word cinema documentary lines on 16:9)
    if editorial_v6 and is_vertical:
        max_words_grp = 2
        max_chars_grp = 16
    elif editorial_v6 and not is_vertical:
        max_words_grp = 5
        max_chars_grp = 38
    else:
        max_words_grp = 2 if is_vertical else 3
        max_chars_grp = 15 if is_vertical else 22
    groups: List[List[Dict[str, Any]]] = []
    cur: List[Dict[str, Any]] = []
    for word_item in merged_words:
        token = word_item["word"].strip()
        if not token:
            continue
        cur.append(word_item)
        cur_chars = sum(len(x["word"]) for x in cur) + max(0, len(cur) - 1)
        ends_sentence = token.endswith((".", "!", "?", "—", ":"))
        if len(cur) >= max_words_grp or cur_chars >= max_chars_grp or ends_sentence:
            groups.append(cur)
            cur = []
    if cur:
        groups.append(cur)

    lines: List[str] = [header]
    for grp_idx, grp in enumerate(groups):
        next_grp_start = (
            float(groups[grp_idx + 1][0]["start"])
            if (grp_idx + 1 < len(groups) and groups[grp_idx + 1])
            else None
        )
        for active_idx, active_w in enumerate(grp):
            start = float(active_w["start"])
            if active_idx + 1 < len(grp):
                end = max(start + 0.07, float(grp[active_idx + 1]["start"]))
            else:
                raw_end = max(start + 0.12, float(active_w["end"]))
                # V11.1 Zero-Blink Caption Bridge: close micro-gaps (<=0.26s) between beats so captions never flash empty!
                if next_grp_start is not None and 0.0 < (next_grp_start - raw_end) <= 0.26:
                    end = next_grp_start
                else:
                    end = raw_end

            parts: List[str] = []
            for j, w_obj in enumerate(grp):
                raw_word = w_obj["word"] if editorial_v6 else w_obj["word"].upper()
                raw_txt = _escape_ass_text(raw_word)
                is_numeric = bool(re.search(r"\d|\$|%", raw_txt))
                if j == active_idx:
                    if editorial_v6:
                        hi_col = "&H00EED322&" if is_numeric else "&H000B9EF5&"
                        parts.append(
                            f"{{\\rKinetic\\fs{font_size}\\c{hi_col}\\fscx110\\fscy110\\t(0,65,\\fscx100\\fscy100)}}{raw_txt}{{\\rKinetic}}"
                        )
                    else:
                        hi_col = "&H00FFE500&" if is_numeric else "&H0000B8FF&"
                        parts.append(
                            f"{{\\rKinetic\\fs{font_size}\\c{hi_col}\\fscx122\\fscy122\\t(0,85,\\fscx100\\fscy100)}}{raw_txt}{{\\rKinetic}}"
                        )
                else:
                    parts.append(
                        f"{{\\rKinetic\\fs{font_size}\\c&H00FAF7F5&\\alpha&H12&}}{raw_txt}{{\\rKinetic}}"
                    )

            dialogue = (
                f"Dialogue: 0,{_format_ass_time(start)},{_format_ass_time(end)},"
                f"Kinetic,,0,0,0,,{' '.join(parts)}\n"
            )
            lines.append(dialogue)

    out_ass_path.write_text("".join(lines), encoding="utf-8")
    logger.info("Generated %s ASS subtitle track (%d words -> %s)", "editorial V6" if editorial_v6 else "kinetic", len(words), out_ass_path.name)
    return out_ass_path


def _read_stereo_wav(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as wf:
        frames = wf.readframes(wf.getnframes())
        arr = np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32767.0
        channels = wf.getnchannels()
        if channels == 2:
            return arr.reshape(-1, 2)
        return np.stack([arr, arr], axis=1)


def _build_sfx_stem(
    timed_beats: List[Dict[str, Any]],
    sfx_assets: Dict[str, Path],
    total_duration: float,
    out_wav: Path,
) -> Path:
    """Place every beat transition SFX at sample-exact millisecond timestamps on a clean stereo stem."""
    total_samples = int(math.ceil((total_duration + 0.4) * SAMPLE_RATE))
    stem = np.zeros((total_samples, 2), dtype=np.float32)

    loaded_cache: Dict[str, np.ndarray] = {}
    sfx_gains = {
        "sub_boom": 0.60,
        "whoosh": 0.36,
        "tick": 0.24,
        "sonar": 0.32,
        "glitch": 0.34,
        "riser": 0.36,
        "xray_scan": 0.88,
    }

    # Always fire sub_boom + subtle whoosh right at 0.00s for the 0-2s Shock Hook!
    events: List[Tuple[float, str, float]] = [(0.0, "sub_boom", 0.65), (0.04, "whoosh", 0.30)]
    sub_beats = [b for b in timed_beats if b.get("v12_subscribe_beat")]
    if sub_beats and "tick" in sfx_assets:
        sb0 = float(sub_beats[0].get("parent_start", sub_beats[0]["start"]))
        sb1 = float(sub_beats[-1].get("parent_end", sub_beats[-1]["end"]))
        click_ts = sb0 + max(0.35, (sb1 - sb0) * 0.36)
        events.append((round(click_ts, 3), "tick", 0.24))
    elif total_duration <= 60.0 and "tick" in sfx_assets:
        events.append((round(total_duration * 0.618, 3), "tick", 0.22))
    for idx, beat in enumerate(timed_beats):
        sfx_name = beat.get("sfx", "none")
        if idx == 0 or sfx_name == "none" or sfx_name not in sfx_assets:
            continue
        ts = max(0.0, float(beat["start"]) - (0.08 if sfx_name == "whoosh" else 0.0))
        events.append((ts, sfx_name, sfx_gains.get(sfx_name, 0.30)))

    for ts, name, gain in events:
        if name not in loaded_cache:
            loaded_cache[name] = _read_stereo_wav(sfx_assets[name])
        clip = loaded_cache[name] * gain
        start_idx = int(ts * SAMPLE_RATE)
        end_idx = min(total_samples, start_idx + len(clip))
        if end_idx > start_idx:
            stem[start_idx:end_idx] += clip[: end_idx - start_idx]

    # Soft clip safety
    peak = float(np.max(np.abs(stem)))
    if peak > 0.92:
        stem *= 0.92 / peak

    pcm = np.clip(stem * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm.tobytes())
    return out_wav


def _mix_master_cinema_audio(
    narration_wav: Path,
    tension_bed_wav: Path,
    sfx_stem_wav: Path,
    out_audio_wav: Path,
    total_duration: float,
    target_lufs: float = -14.0,
    twist_drop_sec: Optional[float] = None,
) -> Path:
    """Mix voice + auto-ducked tension bed (+ V7 0.22s Twist Silence Shock) + SFX at -14 LUFS."""
    ffmpeg = get_ffmpeg_bin()
    # V7 Dramatic Silence Shock: dip music bed to near-zero for 220ms right before THE TWIST drops!
    bed_mute_filter = ""
    if twist_drop_sec is not None and 4.0 < twist_drop_sec < (total_duration - 2.0):
        t0 = max(0.0, twist_drop_sec - 0.22)
        t1 = twist_drop_sec
        bed_mute_filter = f",volume=enable='between(t,{t0:.3f},{t1:.3f})':volume=0.03"

    # Auto-ducking: narration triggers sidechaincompress on tension bed so music dips when speaking
    filter_complex = (
        "[0:a]asplit=2[voice_main][voice_sc];"
        "[1:a]volume=0.26[bed_lvl];"
        f"[bed_lvl][voice_sc]sidechaincompress=threshold=0.018:ratio=7.5:attack=15:release=320:makeup=1{bed_mute_filter}[bed_ducked];"
        "[2:a]volume=0.85[sfx_lvl];"
        "[voice_main][bed_ducked][sfx_lvl]amix=inputs=3:duration=first:normalize=0,"
        f"loudnorm=I={target_lufs:.1f}:TP=-1.5:LRA=8,"
        "alimiter=limit=0.84:attack=2:release=50:level=disabled,"
        f"atrim=0:{total_duration:.3f},asetpts=PTS-STARTPTS[aout]"
    )
    cmd = [
        ffmpeg,
        "-y",
        "-i",
        str(narration_wav),
        "-i",
        str(tension_bed_wav),
        "-i",
        str(sfx_stem_wav),
        "-filter_complex",
        filter_complex,
        "-map",
        "[aout]",
        "-ar",
        "48000",
        "-ac",
        "2",
        "-c:a",
        "pcm_s16le",
        str(out_audio_wav),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    logger.info("Mixed auto-ducked 3-stem cinema audio mastered to %.1f LUFS", target_lufs)
    return out_audio_wav


def compose_cinematic_video(
    script: Dict[str, Any],
    voice_data: Dict[str, Any],
    output_mp4: Path,
    work_dir: Path,
    target_lufs: float = -14.0,
) -> Dict[str, Any]:
    """Compose the 4K Shorts (2160x3840) / 1080p Long-form 60fps cinematic MP4 with HUD, captions & audio."""
    fmt = script["format"]
    # V10.1.1 Speed Architecture: Shorts render 1080x1920 -> 4K 2160x3840 @ 60fps;
    # 8-10 min Long-Form Mega Docs render 1280x720 -> crisp 1920x1080 Lanczos+Unsharp @ 30fps (5x faster!)
    size = (1080, 1920) if fmt == "shorts" else (1280, 720)
    w, h = size
    out_w, out_h = (2160, 3840) if fmt == "shorts" else (1920, 1080)
    fps = 60 if fmt == "shorts" else 30
    total_dur = float(voice_data["duration"])
    timed_beats = voice_data["timed_beats"]
    words = voice_data["words"]

    logger.info(
        "Composing %s cinematic video (render %dx%d -> master %dx%d @ %dfps, %.2fs, %d beats)...",
        fmt,
        w,
        h,
        out_w,
        out_h,
        fps,
        total_dur,
        len(timed_beats),
    )

    # 1. Generate royalty-free SFX & duration-matched tension underscore (+ V8 X-Ray Scan & Twist Silence Shock)
    is_v10 = bool(script.get("v10_cinema_mode"))
    is_v6 = bool(script.get("v6_schematic_mode"))
    sfx_assets = generate_audio_pack(work_dir, total_dur)
    twist_drop_sec: Optional[float] = None
    if is_v6 and len(timed_beats) >= 2:
        timed_beats[1]["sfx"] = "xray_scan"
    twist_beat = next((b for b in timed_beats if b.get("is_twist_beat")), None)
    if twist_beat is not None:
        twist_drop_sec = float(twist_beat.get("start", 0.0))
        twist_beat["sfx"] = "sub_boom"
    elif len(timed_beats) >= 5:
        twist_drop_sec = float(timed_beats[-2].get("start", 0.0))
        timed_beats[-2]["sfx"] = "sub_boom"
    sfx_stem = _build_sfx_stem(
        timed_beats, sfx_assets, total_dur, work_dir / "audio_assets" / "sfx_stem.wav"
    )
    master_wav = _mix_master_cinema_audio(
        Path(voice_data["clean_wav"]),
        sfx_assets["tension_bed"],
        sfx_stem,
        work_dir / "audio_assets" / "master_mix.wav",
        total_dur,
        target_lufs=target_lufs,
        twist_drop_sec=twist_drop_sec,
    )

    ep_num = int(script.get("episode_num", 9))

    # 2. Generate ground-truth synced 3-word popping editorial ASS subtitle file
    ass_path = build_kinetic_ass_subtitles(
        words, work_dir / "kinetic_captions.ass", size, editorial_v6=(is_v6 or is_v10)
    )

    # 3. Prefetch & resolve lightweight beat asset descriptors (frames load 1 beat at a time to prevent OOM)
    fetcher = MediaFetcher(work_dir / "media_cache")
    if not is_v6 and hasattr(fetcher, "prefetch_beats"):
        prefetch_summary = fetcher.prefetch_beats(timed_beats, size)
        logger.info("Parallel media prefetch complete: %s", prefetch_summary)
    beat_specs: List[Dict[str, Any]] = []
    for idx, beat in enumerate(timed_beats):
        beat_dur = max(0.1, float(beat.get("end", 0.0)) - float(beat.get("start", 0.0)))
        if beat_dur <= 0.11:
            beat_dur = float(beat.get("duration", 2.2))
        if beat.get("visual_type") == "v6_schematic":
            real_clip_path = None
            real_backdrop_path = None
            # V9 Hybrid Reality Hook (Ch 1: real moving video clip -> verified photo fallback) & Ch 4 atmospheric reset
            if idx in (0, 3):
                vq = str(beat.get("visual_query") or script.get("primary_keyword") or "").strip()
                if vq:
                    try:
                        if idx == 0:
                            real_clip_path = fetcher.fetch_motion_clip(vq, size, duration_sec=beat_dur, variant_index=0)
                        if real_clip_path is None:
                            cand_photo = fetcher.fetch_photo_plate(vq, size, variant_index=idx)
                            if MediaFetcher.is_real_media_file(cand_photo):
                                real_backdrop_path = cand_photo
                    except Exception as exc:
                        logger.debug("V9 real media fetch skipped at beat %d (%s)", idx, type(exc).__name__)
            beat_specs.append(
                {
                    "kind": "v6_schematic",
                    "idx": idx,
                    "schematic_mode": beat.get("schematic_mode", "step_sequence_blueprint"),
                    "schematic_data": beat.get("schematic_data", {}),
                    "chapter_num": int(beat.get("chapter_num", idx + 1)),
                    "total_chapters": int(beat.get("total_chapters", len(timed_beats))),
                    "chapter_tag": str(beat.get("chapter_tag", "MECHANISM")),
                    "headline_line1": str(beat.get("headline_line1", "HIDDEN SCALE")),
                    "headline_line2": str(beat.get("headline_line2", "EXPOSED")),
                    "accent_word": str(beat.get("accent_word", "")),
                    "episode_num": ep_num,
                    "source_credit": str(beat.get("source_credit", "VELUM ARCHIVE")),
                    "real_clip_path": real_clip_path,
                    "real_backdrop_path": real_backdrop_path,
                }
            )
            continue
        if beat["visual_type"] == "photo_grade":
            resolved_photo = beat.get("resolved_photo_path")
            photo_path = Path(resolved_photo) if resolved_photo and Path(resolved_photo).exists() else None
            resolved_clip = beat.get("resolved_clip_path")
            clip_path = Path(resolved_clip) if resolved_clip and Path(resolved_clip).exists() else None
            v_url = str(beat.get("verified_media_url") or "").strip()
            if photo_path is None and v_url:
                photo_path = fetcher.fetch_verified_url(v_url, size)
            if clip_path is None and photo_path is None:
                clip_path = fetcher.fetch_motion_clip(
                    beat["visual_query"],
                    size,
                    duration_sec=beat_dur,
                    variant_index=idx,
                )
            fallback_qs = beat.get("topic_visual_queries")
            if clip_path is None and photo_path is None:
                photo_path = fetcher.fetch_photo_plate(
                    beat["visual_query"],
                    size,
                    variant_index=idx,
                    fallback_queries=fallback_qs,
                )
            beat_specs.append(
                {
                    "kind": "photo_grade",
                    "idx": idx,
                    "query": beat["visual_query"],
                    "fallback_queries": fallback_qs,
                    "clip_path": clip_path,
                    "photo_path": photo_path,
                    "max_frames": (
                        max(24, min(160, int(math.ceil(beat_dur * 60.0)) + 6))
                        if fmt == "shorts"
                        else max(18, min(60, int(math.ceil(beat_dur * 14.0)) + 4))
                    ),
                }
            )
        else:
            p_mode = beat.get("plate_mode", "metric_hero")
            hero_clip_path = None
            hero_photo_path = None
            if p_mode in ("split_vs_clash", "debate_cta_plate", "dual_fact_spotlight"):
                hero_clip_path = fetcher.fetch_motion_clip(
                    beat["visual_query"],
                    size,
                    duration_sec=beat_dur,
                    variant_index=idx,
                )
                if hero_clip_path is None:
                    hero_photo_path = fetcher.fetch_photo_plate(
                        beat["visual_query"],
                        size,
                        variant_index=idx,
                        fallback_queries=beat.get("topic_visual_queries"),
                    )
            beat_specs.append(
                {
                    "kind": "plate",
                    "idx": idx,
                    "query": beat["visual_query"],
                    "plate_mode": p_mode,
                    "plate_data": beat.get("plate_data", {}),
                    "hero_clip_path": hero_clip_path,
                    "hero_photo_path": hero_photo_path,
                }
            )

    # 4. Stream 60fps frames directly into FFmpeg (zero temp uncompressed disk bloat!)
    raw_video_mp4 = work_dir / "visual_track_60fps.mp4"
    ffmpeg = get_ffmpeg_bin()
    pipe_cmd = [
        ffmpeg,
        "-y",
        "-f",
        "rawvideo",
        "-vcodec",
        "rawvideo",
        "-pix_fmt",
        "bgr24",
        "-s",
        f"{w}x{h}",
        "-r",
        str(fps),
        "-i",
        "-",
        "-c:v",
        "libx264",
        "-preset",
        "superfast" if fmt == "shorts" else "ultrafast",
        "-crf",
        "10" if fmt == "shorts" else "14",
        "-pix_fmt",
        "yuv420p",
        str(raw_video_mp4),
    ]

    pipe_log_path = work_dir / "ffmpeg_pipe.log"
    pipe_log_fh = open(pipe_log_path, "wb")
    proc = subprocess.Popen(
        pipe_cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=pipe_log_fh,
    )

    total_frames = max(1, int(round(total_dur * fps)))
    hook_text = script["hook_stat_text"]
    hook_sub = script.get("hook_subtext", "VELUM ARCHIVE TELEMETRY")
    hook_window = 1.85

    beat_cursor = 0
    active_beat_idx = -1
    active_vis: Optional[Dict[str, Any]] = None
    cached_hud_blend: Optional[Tuple[np.ndarray, np.ndarray, np.ndarray]] = None
    cached_sch_bgr: Optional[np.ndarray] = None
    cached_xray_rgba: Optional[np.ndarray] = None
    prev_beat_last_frame: Optional[np.ndarray] = None
    transition_frames = 4  # Snappy 66ms whip-zoom impact cut for b-roll
    sch_transition_frames = 10  # Silky 166ms cubic-eased chapter crossfade for V7.2 schematics
    # Native 60.0 FPS vector streaming for Shorts (<=65s), fluid 30.0 FPS for long-form documentaries
    sch_render_stride = 1 if total_dur <= 65.0 else 2

    assert proc.stdin is not None
    try:
        for frame_idx in range(total_frames):
            t_sec = frame_idx / fps
            global_prog = t_sec / max(total_dur, 0.001)

            while (
                beat_cursor + 1 < len(timed_beats)
                and t_sec >= float(timed_beats[beat_cursor]["end"])
            ):
                beat_cursor += 1

            beat = timed_beats[beat_cursor]
            b_start = float(beat["start"])
            b_dur = max(0.1, float(beat["end"]) - b_start)
            local_t = max(0.0, min(1.0, (t_sec - b_start) / b_dur))
            local_frame = int(round((t_sec - b_start) * fps))

            if beat_cursor != active_beat_idx or active_vis is None:
                active_vis = None
                cached_sch_bgr = None
                cached_xray_rgba = None
                active_vis = _load_beat_visual(beat_specs[beat_cursor], fetcher, size)
                active_beat_idx = beat_cursor

            vis = active_vis
            if vis["kind"] == "v6_schematic_stream":
                # VELUM V7.2: True fluid 60fps (Shorts) / 30fps (Long-form) live vector streaming!
                if local_frame % sch_render_stride == 0 or cached_sch_bgr is None:
                    anim_t = min(1.0, local_t * 2.35)
                    cached_sch_bgr = render_v6_stream_frame_bgr(
                        ctx=vis["ctx"],
                        anim_t=anim_t,
                        phase_t=local_t,
                        global_t_sec=t_sec,
                        local_t=local_t,
                    )
                frame_bgr = cached_sch_bgr
                # VELUM V8 Signature X-Ray Laser Wipe (Ch 1 Reality -> Ch 2 60fps CAD reveal!)
                if beat_cursor == 1 and local_frame < 14 and prev_beat_last_frame is not None:
                    raw_w = (local_frame + 1) / 15.0
                    wipe_p = 1.0 - (1.0 - raw_w) ** 3
                    wipe_y = max(4, min(h - 4, int(round(h * wipe_p))))
                    composed = prev_beat_last_frame.copy()
                    composed[:wipe_y, :, :] = frame_bgr[:wipe_y, :, :]
                    # Glowing cyan laser peel bar (BGR: 238, 211, 34) with bright white core
                    b0, b1 = max(0, wipe_y - 10), min(h, wipe_y + 10)
                    composed[b0:b1, :, :] = np.clip(
                        composed[b0:b1, :, :].astype(np.float32) * 0.35
                        + np.array([238.0, 211.0, 34.0], dtype=np.float32) * 0.65,
                        0,
                        255,
                    ).astype(np.uint8)
                    composed[max(0, wipe_y - 2):min(h, wipe_y + 2), :, :] = (255, 252, 235)
                    frame_bgr = composed
                # Silky 10-frame (166ms) cubic-eased crossfade between subsequent schematic chapters
                elif beat_cursor > 0 and local_frame < sch_transition_frames and prev_beat_last_frame is not None:
                    raw_cf = (local_frame + 1) / float(sch_transition_frames + 1)
                    alpha_cf = 1.0 - (1.0 - raw_cf) ** 3
                    frame_bgr = cv2.addWeighted(frame_bgr, alpha_cf, prev_beat_last_frame, 1.0 - alpha_cf, 0.0)
                if beat_cursor + 1 < len(timed_beats):
                    next_start = float(timed_beats[beat_cursor + 1]["start"])
                    if abs((t_sec + 1.0 / fps) - next_start) < (1.2 / fps):
                        prev_beat_last_frame = frame_bgr.copy()
                proc.stdin.write(frame_bgr.tobytes())
                continue
            elif vis["kind"] == "v6_schematic":
                s_frames = vis["frames"]
                s_pos = local_t * (len(s_frames) - 1)
                frame_bgr = s_frames[min(len(s_frames) - 1, int(round(s_pos)))]
                if beat_cursor > 0 and local_frame < transition_frames and prev_beat_last_frame is not None:
                    alpha_cf = (local_frame + 1) / float(transition_frames + 1)
                    frame_bgr = cv2.addWeighted(frame_bgr, alpha_cf, prev_beat_last_frame, 1.0 - alpha_cf, 0.0)
                if beat_cursor + 1 < len(timed_beats):
                    next_start = float(timed_beats[beat_cursor + 1]["start"])
                    if abs((t_sec + 1.0 / fps) - next_start) < (1.2 / fps):
                        prev_beat_last_frame = frame_bgr.copy()
                proc.stdin.write(frame_bgr.tobytes())
                continue
            elif vis["kind"] == "video":
                v_frames = vis["frames"]
                vf_pos = local_t * (len(v_frames) - 1)
                vf_idx = min(len(v_frames) - 1, int(vf_pos))
                base_v = v_frames[vf_idx]
                if fmt == "shorts":
                    # Crisp cubic subpixel cinema push-in (zero bilinear blur!)
                    v_scale = 1.005 + 0.045 * local_t
                    v_tx = (w * (1.0 - v_scale)) * 0.5
                    v_ty = (h * (1.0 - v_scale)) * 0.5
                    v_mat = np.array([[v_scale, 0.0, v_tx], [0.0, v_scale, v_ty]], dtype=np.float32)
                    frame_bgr = cv2.warpAffine(
                        base_v, v_mat, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101
                    )
                else:
                    frame_bgr = base_v
            elif vis["kind"] == "photo":
                frame_bgr = _ken_burns_frame(
                    vis["image"],
                    w,
                    h,
                    local_t,
                    beat.get("camera_motion", "zoom_in"),
                    global_t_sec=t_sec,
                    beat_idx=beat_cursor,
                )
            else:
                plates = vis["frames"]
                # Crisp nearest keyframe lookup prevents double-exposed ghosting on rolling numeric counters
                f_pos = local_t * (len(plates) - 1)
                idx_nearest = min(len(plates) - 1, int(round(f_pos)))
                base_plate = plates[idx_nearest]
                # Smooth 1.00 -> 1.04 continuous camera push so every pixel breathes at 60fps
                scale = 1.0 + 0.04 * local_t
                tx = (w * (1.0 - scale)) * 0.5
                ty = (h * (1.0 - scale)) * 0.5
                mat = np.array([[scale, 0.0, tx], [0.0, scale, ty]], dtype=np.float32)
                frame_bgr = cv2.warpAffine(
                    base_plate, mat, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101
                )

            # Frame-0 cold-scroll optical whip-in (1.10x -> 1.00x in 0.36s grabs peripheral vision on muted feed!)
            if fmt == "shorts" and beat_cursor == 0 and frame_idx < 22:
                whip_decay = (1.0 - frame_idx / 22.0) ** 3
                w_scale = 1.0 + 0.10 * whip_decay
                w_tx = (w * (1.0 - w_scale)) * 0.5
                w_ty = (h * (1.0 - w_scale)) * 0.5
                w_mat = np.array([[w_scale, 0.0, w_tx], [0.0, w_scale, w_ty]], dtype=np.float32)
                frame_bgr = cv2.warpAffine(
                    frame_bgr, w_mat, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101
                )

            # Snappy whip-zoom impact cut + optical flash-cut on beat transitions (stronger punch on Story Twist!)
            if beat_cursor > 0 and local_frame < transition_frames:
                punch_decay = 1.0 - (local_frame / float(transition_frames))
                is_twist = bool(beat.get("is_twist_beat"))
                p_scale = 1.0 + (0.095 if is_twist else 0.06) * punch_decay
                p_tx = (w * (1.0 - p_scale)) * 0.5
                p_ty = (h * (1.0 - p_scale)) * 0.5
                p_mat = np.array([[p_scale, 0.0, p_tx], [0.0, p_scale, p_ty]], dtype=np.float32)
                frame_bgr = cv2.warpAffine(
                    frame_bgr, p_mat, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101
                )
                if prev_beat_last_frame is not None and local_frame < 2:
                    blend_a = 0.62 + 0.25 * local_frame
                    flash_boost = (32.0 if is_twist else 16.0) * punch_decay
                    frame_bgr = cv2.addWeighted(
                        frame_bgr, blend_a, prev_beat_last_frame, 1.0 - blend_a, flash_boost
                    )

            # VELUM V12 Live Frosted-Glass X-Ray Cutaway Window (peels real 4K footage open into 60fps physics!)
            is_xray_beat = bool(beat.get("v12_xray_mode", False)) and fmt == "shorts"
            if is_xray_beat:
                xray_box = (56, 132, 1024, 1030)
                if local_frame % 2 == 0 or cached_xray_rgba is None:
                    cached_xray_rgba = _render_v12_xray_rgba(
                        size=size,
                        box=xray_box,
                        mech_key=str(beat.get("v12_mech_key") or "mech_universal_xray"),
                        mech_data=beat.get("v12_mech_data") or {},
                        accent_name=str(beat.get("v10_accent", "cyan")),
                        local_t=local_t,
                    )
                frame_bgr = _composite_v12_xray_viewport(frame_bgr, cached_xray_rgba, xray_box, local_frame)

            if beat_cursor + 1 < len(timed_beats):
                next_start = float(timed_beats[beat_cursor + 1]["start"])
                if abs((t_sec + 1.0 / fps) - next_start) < (1.2 / fps):
                    prev_beat_last_frame = frame_bgr.copy()

            # Refresh live overlay (Shorts: 20fps every 3 frames for silky Subscribe/Poll motion)
            if fmt == "shorts":
                need_hud = (frame_idx % 3 == 0) or (local_frame == 0) or (cached_hud_blend is None)
            else:
                need_hud = (
                    (local_frame == 0)
                    or (cached_hud_blend is None)
                    or (local_frame < 16 and local_frame % 4 == 0)
                    or (frame_idx % 10 == 0)
                )
            if need_hud:
                if is_v10:
                    sub_phase = -1.0
                    if beat.get("v12_subscribe_beat"):
                        p_s = float(beat.get("parent_start", b_start))
                        p_e = float(beat.get("parent_end", b_start + b_dur))
                        sub_phase = max(0.0, min(1.0, (t_sec - p_s) / max(0.4, p_e - p_s)))
                    show_poll = bool(beat.get("v12_poll_beat", False)) if ("v12_poll_beat" in beat) else None
                    hud_pil = render_v10_cinema_overlay(
                        size=size,
                        global_progress=global_prog,
                        time_sec=t_sec,
                        total_duration=total_dur,
                        hook_title=hook_text,
                        hook_sub=hook_sub,
                        stat_metric=str(beat.get("v10_stat_metric", "")),
                        stat_label=str(beat.get("v10_stat_label", "")),
                        beat_local_t=local_t,
                        show_stat_pill=bool(beat.get("v10_show_stat", False)),
                        accent_name=str(beat.get("v10_accent", "amber")),
                        chapter_badge=str(beat.get("v10_chapter_badge", "")),
                        debate_prompt=str(beat.get("v11_debate_prompt", "")),
                        is_xray_beat=is_xray_beat,
                        poll_option_a=str(beat.get("v12_option_a", "")),
                        poll_option_b=str(beat.get("v12_option_b", "")),
                        subscribe_phase=sub_phase,
                        show_poll_card=show_poll,
                    )
                else:
                    in_hook = t_sec <= hook_window
                    hud_pil = render_hud_overlay(
                        size=size,
                        global_progress=global_prog,
                        hud_tag=beat["hud_tag"],
                        hud_metric=beat["hud_metric"],
                        hud_delta=beat["hud_delta"],
                        time_sec=t_sec,
                        shock_hook_text=hook_text if in_hook else None,
                        shock_hook_sub=hook_sub if in_hook else None,
                        shock_progress=(t_sec / hook_window) if in_hook else -1.0,
                        total_duration=total_dur,
                    )
                cached_hud_blend = _prepare_hud_blend_cache(np.asarray(hud_pil, dtype=np.uint8))

            composited = _apply_hud_blend_fast(frame_bgr, *cached_hud_blend)
            proc.stdin.write(composited.tobytes())
            if fmt != "shorts" and frame_idx > 0 and frame_idx % 3000 == 0:
                logger.info(
                    "Long-form stream progress: %d/%d frames (%.0f%%)...",
                    frame_idx,
                    total_frames,
                    (frame_idx * 100.0) / max(total_frames, 1),
                )
    finally:
        proc.stdin.close()
        ret = proc.wait()
        pipe_log_fh.close()

    stderr_out = pipe_log_path.read_text(encoding="utf-8", errors="ignore") if pipe_log_path.exists() else ""
    if ret != 0:
        raise RuntimeError(f"FFmpeg rawvideo encode failed (code={ret}): {stderr_out[-600:]}")

    # Release all decoded beat frames, HUD masks & transition buffers before spawning 4K libx264
    active_vis = None
    vis = None
    prev_beat_last_frame = None
    cached_hud_blend = None
    beat_specs.clear()
    gc.collect()

    # 5. V9 Sharpness Order: Upscale 1080p -> 4K Lanczos FIRST, then rasterize razor-sharp vector ASS captions at native 4K!
    output_mp4.parent.mkdir(parents=True, exist_ok=True)
    if fmt == "shorts":
        vf_filter = (
            "scale=2160:3840:flags=lanczos+accurate_rnd+full_chroma_int,"
            "unsharp=5:5:0.75:5:5:0.0,"
            "eq=contrast=1.06:saturation=1.15,"
            f"ass={ass_path.name}"
        )
        crf_val = "16"
        x264_preset = "medium"
        bitrate_guard = [
            "-x264-params",
            "aq-mode=3:aq-strength=0.9:deblock=-1,-1",
            "-maxrate",
            "55M",
            "-bufsize",
            "110M",
            "-threads",
            "4",
        ]
    else:
        vf_filter = (
            "scale=1920:1080:flags=lanczos,"
            "unsharp=3:3:0.45:3:3:0.0,"
            "eq=contrast=1.04:saturation=1.08,"
            f"ass={ass_path.name}"
        )
        crf_val = "20"
        x264_preset = "veryfast"
        bitrate_guard = ["-maxrate", "16M", "-bufsize", "32M", "-threads", "4"]

    final_cmd = [
        ffmpeg,
        "-y",
        "-i",
        str(raw_video_mp4.resolve()),
        "-i",
        str(master_wav.resolve()),
        "-vf",
        vf_filter,
        "-c:v",
        "libx264",
        "-preset",
        x264_preset,
        "-crf",
        crf_val,
        *bitrate_guard,
        "-profile:v",
        "high",
        "-pix_fmt",
        "yuv420p",
        "-r",
        str(fps),
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-ar",
        "48000",
        "-ac",
        "2",
        "-shortest",
        "-movflags",
        "+faststart",
        str(output_mp4.resolve()),
    ]
    res = subprocess.run(
        final_cmd,
        cwd=str(work_dir),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
    )
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg final mux/ASS burn failed: {res.stderr[-700:]}")

    logger.info(
        "Final cinematic MP4 rendered (%dx%d @ %dfps): %s (%.2f MB)",
        out_w,
        out_h,
        fps,
        output_mp4.name,
        output_mp4.stat().st_size / 1e6,
    )
    return {
        "video_path": str(output_mp4),
        "width": out_w,
        "height": out_h,
        "fps": fps,
        "duration": total_dur,
        "beat_count": len(timed_beats),
        "ass_path": str(ass_path),
    }
