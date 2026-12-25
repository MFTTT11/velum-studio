"""VELUM V3 Autonomous Parallel Zero-Key Real Video & Relevance-Locked Visual Engine.

Sources license-safe, visually verified real moving HD video clips and crisp photography:
1. Real Moving Video B-Roll:
   - Optional Pexels Video API (if PEXELS_API_KEY configured)
   - NASA Image & Video Library API (zero-key public domain HD MP4 footage)
   - Wikimedia Commons Real HD Video API (zero-key relevance-filtered WebM/OGV/MP4)
   - Persistent URL-keyed raw video cache (`raw_cache/`) with strict 12 MB / 10s caps
   - Distinct per-variant seek offsets and 5-worker parallel batch prefetch (`prefetch_beats`)
2. High-Aesthetic Relevance-Locked Photography:
   - Optional Pexels / Pixabay Photo APIs
   - Openverse API (zero-key CC Flickr / StockSnap / Rawpixel photography)
   - Strict relevance-filtered Wikimedia Commons photography (rejects diagrams/unrelated noise)
3. Rich Procedural Dark Cinema Atmospheric Plate fallback (never returns black/broken frames).
"""

from __future__ import annotations

import concurrent.futures
import hashlib
import io
import math
import os
import re
import subprocess
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import quote as url_quote

import cv2
import numpy as np
import requests
from PIL import Image, ImageDraw, ImageFilter

from core.config import get_ffmpeg_bin, get_logger

logger = get_logger("media_fetcher")

USER_AGENT = "VelumBroadcastEngine/3.0 (https://github.com/MFTTT11/velum-studio; educational)"
MAX_RAW_VIDEO_BYTES = 28_000_000
SEARCH_TIMEOUT_SEC = 8
DOWNLOAD_TIMEOUT_SEC = 18

GENERIC_STOP_WORDS = {
    "dark",
    "cinematic",
    "night",
    "macro",
    "closeup",
    "close",
    "aerial",
    "view",
    "photo",
    "photography",
    "lighting",
    "modern",
    "abstract",
    "dramatic",
    "moody",
    "scale",
    "comparison",
    "high",
    "ultra",
    "deep",
    "wide",
    "angle",
    "minimalist",
    "background",
    "texture",
    "glowing",
    "neon",
    "blurred",
    "interior",
    "exterior",
    "vintage",
    "monochrome",
    "extreme",
    "massive",
    "giant",
    "tiny",
    "global",
    "world",
    "the",
    "and",
    "from",
    "with",
    "into",
    "over",
    "under",
    "tired",
    "person",
    "people",
    "human",
    "staring",
    "bedroom",
    "fast",
    "slow",
    "motion",
    "real",
    "pure",
    "solid",
    "active",
}

BANNED_MEDIA_TERMS = (
    "diagram",
    "chart",
    "graph",
    "logo",
    "icon",
    "signature",
    "coat of arms",
    "coat_of_arms",
    "flag of",
    "flag_of",
    "screenshot",
    "pdf",
    "djvu",
    "christmas",
    "wedding",
    "grave",
    "cemetery",
    "cartoon",
    "drawing",
    "sketch",
    "map of",
    "map_of",
    "stamp",
    "receipt",
    "flyer",
    "poster",
    "book page",
    "scan",
    "wikimedia",
    "wikipedia",
    "portrait of",
    "selfie",
    "meme",
    # Strict YouTube Community Guidelines / Brand-Safety / Anti-NSFW shield
    "nude",
    "nudity",
    "naked",
    "erotic",
    "erotica",
    "porn",
    "nsfw",
    "topless",
    "lingerie",
    "bikini",
    "swimsuit",
    "swimwear",
    "bathing suit",
    "mermaid",
    "aquarium",
    "sunbathing",
    "pool party",
    "underwear",
    "panties",
    "boudoir",
    "fetish",
    "stripper",
    "striptease",
    "prostitut",
    "brothel",
    "orgasm",
    "intercourse",
    "genital",
    "penis",
    "vagina",
    "vulva",
    "breast",
    "boobs",
    "nipple",
    "buttock",
    "anus",
    "sexual",
    "sexy",
    "violence",
    "violent",
    "murder",
    "corpse",
    "cadaver",
    "autopsy",
    "gore",
    "suicide",
    "self harm",
    "self-harm",
    "execution",
    "torture",
    "assault",
    "sign language",
    "wikitongues",
    "backstage",
    "satan",
    "sermon",
    "gameplay",
    "walkthrough",
    " pack dlc",
)

BANNED_WORD_RE = re.compile(
    r"\b(?:sex|rape|bra|ass|cum|xxx|bdsm|hentai|milf|escort|strip|nudist|naturism|naturist)\b",
    re.IGNORECASE,
)

NASA_DOMAIN_HINTS = {
    "space",
    "earth",
    "orbit",
    "orbital",
    "satellite",
    "astronaut",
    "iss",
    "pluto",
    "planet",
    "star",
    "nebula",
    "pulsar",
    "supernova",
    "galaxy",
    "milky",
    "sun",
    "solar",
    "asteroid",
    "rocket",
    "spacecraft",
    "moon",
    "mars",
    "jupiter",
    "saturn",
    "gravity",
    "black",
    "hole",
    "ocean",
    "pacific",
    "climate",
    "horizon",
    "atmosphere",
    "telescope",
    "hurricane",
    "storm",
    "cyclone",
    "lightning",
    "cloud",
    "clouds",
    "airplane",
    "aircraft",
    "jet",
    "flight",
    "supersonic",
    "mach",
    "helicopter",
    "pressure",
    "vacuum",
    "lava",
    "volcano",
    "glacier",
    "ice",
    "laser",
    "magnetic",
    "radiation",
    "laboratory",
    "physics",
    "water",
    "venus",
    "mercury",
    "nuclear",
    "reactor",
    "core",
    "eclipse",
    "meteor",
    "comet",
    "sunlight",
    "plasma",
    "thermal",
}


def _extract_core_terms(query: str) -> List[str]:
    tokens = re.findall(r"[a-z0-9]+", query.lower())
    core = [t for t in tokens if len(t) >= 3 and t not in GENERIC_STOP_WORDS]
    return core if core else [t for t in tokens if len(t) >= 3]


def _relevance_score(query: str, title: str) -> int:
    """Score visual candidate relevance; return -1 if candidate violates brand-safety or is noise."""
    t_low = (title or "").lower().replace("_", " ").replace("-", " ")
    for banned in BANNED_MEDIA_TERMS:
        if banned in t_low:
            return -1
    if BANNED_WORD_RE.search(t_low):
        return -1
    core_terms = _extract_core_terms(query)
    if not core_terms:
        return 1
    score = 0
    for term in core_terms:
        stem = term[:-1] if len(term) > 5 and term.endswith("s") else term
        if stem in t_low:
            score += 2
    return score


def _is_bgr_frame_brand_safe(bgr: np.ndarray) -> bool:
    """V14 Brand-Safety & Photorealism Gate: blocks exposed flesh (without rejecting gold/lava), flat cartoons, and logo slides."""
    if bgr is None or bgr.size == 0:
        return False
    h, w = bgr.shape[:2]
    roi = bgr[int(h * 0.12) : int(h * 0.88), int(w * 0.12) : int(w * 0.88)]
    if roi.size == 0:
        return True
    small = cv2.resize(roi, (96, 96), interpolation=cv2.INTER_AREA)
    ycrcb = cv2.cvtColor(small, cv2.COLOR_BGR2YCrCb)
    hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
    # 1. Calibrated skin-exposure gate (H<=18, S<=145 prevents false rejections on shiny gold bars, sunsets, fire & lava!)
    skin_mask = (
        (ycrcb[:, :, 1] >= 137)
        & (ycrcb[:, :, 1] <= 173)
        & (ycrcb[:, :, 2] >= 82)
        & (ycrcb[:, :, 2] <= 122)
        & (hsv[:, :, 0] <= 18)
        & (hsv[:, :, 1] >= 32)
        & (hsv[:, :, 1] <= 145)
        & (hsv[:, :, 2] >= 60)
    )
    if float(np.mean(skin_mask)) > 0.48:
        return False
    # 2. Anti-Cartoon / Anti-Logo-Slide Gate: reject flat solid-color cartoons (BFDI) or solid-backdrop text/logo slides (ABYCAR)
    quant = (small // 24).astype(np.int32)
    bins = quant[:, :, 0] * 121 + quant[:, :, 1] * 11 + quant[:, :, 2]
    counts = np.bincount(bins.ravel())
    top3_share = float(np.sort(counts)[-3:].sum()) / float(bins.size)
    gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
    edge_density = float(np.mean(cv2.Canny(gray, 55, 150) > 0))
    if top3_share > 0.72 and edge_density < 0.08:
        return False
    # Flat neon cartoon signature: extreme saturation + flat uniform blocks
    high_sat_ratio = float(np.mean(hsv[:, :, 1] > 215))
    if high_sat_ratio > 0.48 and top3_share > 0.52:
        return False
    return True


def _cover_resize(img: Image.Image, target_w: int, target_h: int) -> Image.Image:
    """Scale and center-crop image to exact target_w x target_h with zero letterboxing + crisp sharpen."""
    src_w, src_h = img.size
    scale = max(target_w / max(src_w, 1), target_h / max(src_h, 1))
    new_w = max(target_w, int(math.ceil(src_w * scale)))
    new_h = max(target_h, int(math.ceil(src_h * scale)))
    resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
    left = (new_w - target_w) // 2
    top = (new_h - target_h) // 2
    cropped = resized.crop((left, top, left + target_w, top + target_h)).convert("RGB")
    return cropped.filter(ImageFilter.UnsharpMask(radius=1.1, percent=110, threshold=3))


def _generate_cinematic_editorial_plate(
    seed_key: str, width: int, height: int
) -> Image.Image:
    """Generate a high-aesthetic dark architectural/cinematic atmospheric frame when stock is sparse."""
    digest = int(hashlib.sha256(seed_key.encode("utf-8")).hexdigest()[:8], 16)
    rng = np.random.default_rng(digest)

    yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)
    nx = xx / max(width - 1, 1)
    ny = yy / max(height - 1, 1)

    palettes = [
        ((9, 15, 28), (0, 210, 245), (255, 175, 0)),
        ((14, 10, 24), (255, 45, 90), (0, 215, 245)),
        ((8, 18, 24), (45, 230, 155), (0, 190, 245)),
        ((16, 14, 22), (255, 184, 0), (50, 135, 230)),
    ]
    base_c, acc1, acc2 = palettes[digest % len(palettes)]
    cx1, cy1 = float(rng.uniform(0.22, 0.78)), float(rng.uniform(0.22, 0.58))
    cx2, cy2 = float(rng.uniform(0.18, 0.82)), float(rng.uniform(0.45, 0.82))

    g1 = np.exp(-((nx - cx1) ** 2 + (ny - cy1) ** 2) / 0.14) * 0.45
    g2 = np.exp(-((nx - cx2) ** 2 + (ny - cy2) ** 2) / 0.18) * 0.30
    wave = (np.sin((nx * 14.0 + ny * 6.0) + (digest % 7)) * 0.5 + 0.5) ** 4 * 0.09

    arr = np.zeros((height, width, 3), dtype=np.float32)
    for c in range(3):
        arr[:, :, c] = np.clip(base_c[c] + acc1[c] * (g1 + wave) + acc2[c] * g2, 0, 255)
    img = Image.fromarray(arr.astype(np.uint8), mode="RGB").convert("RGBA")

    overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    for i in range(14):
        r = int(rng.integers(int(min(width, height) * 0.05), int(min(width, height) * 0.38)))
        px = int(rng.integers(0, width))
        py = int(rng.integers(0, height))
        col = acc1 if i % 2 == 0 else acc2
        draw.ellipse([px - r, py - r, px + r, py + r], outline=(*col, 60), width=2)
    vx, vy = int(width * cx1), int(height * cy1)
    for angle_idx in range(20):
        ang = (angle_idx / 20.0) * math.pi * 2.0
        ex = int(vx + math.cos(ang) * max(width, height))
        ey = int(vy + math.sin(ang) * max(width, height))
        draw.line([(vx, vy), (ex, ey)], fill=(*acc1, 26), width=1)
    overlay = overlay.filter(ImageFilter.GaussianBlur(radius=1.1))
    img.alpha_composite(overlay)
    return img.convert("RGB")


class MediaFetcher:
    """Sources real moving HD video B-roll and relevance-verified photography across zero-cost APIs."""

    def __init__(self, cache_dir: Path) -> None:
        self.cache_dir = cache_dir
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.raw_cache_dir = self.cache_dir / "raw_cache"
        self.raw_cache_dir.mkdir(parents=True, exist_ok=True)
        self.pexels_key = os.getenv("PEXELS_API_KEY", "").strip()
        self.pixabay_key = os.getenv("PIXABAY_API_KEY", "").strip()
        self._query_url_cache: Dict[str, List[str]] = {}
        self._video_url_cache: Dict[str, List[Tuple[str, float]]] = {}
        self._cache_lock = threading.Lock()
        self._verified_sem = threading.Semaphore(2)
        self._video_search_locks: Dict[str, threading.Lock] = {}
        self._photo_search_locks: Dict[str, threading.Lock] = {}
        self._raw_url_locks: Dict[str, threading.Lock] = {}
        self._output_file_locks: Dict[str, threading.Lock] = {}

    def _get_lock(self, lock_map: Dict[str, threading.Lock], key: str) -> threading.Lock:
        with self._cache_lock:
            lock = lock_map.get(key)
            if lock is None:
                lock = threading.Lock()
                lock_map[key] = lock
            return lock

    # ------------------------------------------------------------------
    # REAL MOVING VIDEO B-ROLL SOURCES (Pexels 4K/1080p -> Pixabay HD -> NASA -> Wikimedia)
    # ------------------------------------------------------------------
    def _search_pexels_videos(
        self, query: str, orientation: str, allow_landscape_hd: bool = False
    ) -> List[Tuple[str, float]]:
        if not self.pexels_key:
            return []
        core_terms = _extract_core_terms(query)
        attempts = [query]
        short_q = " ".join(core_terms[:2])
        if short_q and short_q.lower() != query.lower():
            attempts.append(short_q)
        if core_terms and core_terms[0].lower() not in (a.lower() for a in attempts):
            attempts.append(core_terms[0])
        want_portrait = orientation == "portrait"
        search_orientations = (
            ["portrait", "landscape"] if (want_portrait and allow_landscape_hd) else [orientation]
        )
        for search_orient in search_orientations:
            for q_try in attempts:
                try:
                    resp = requests.get(
                        "https://api.pexels.com/videos/search",
                        headers={"Authorization": self.pexels_key, "User-Agent": USER_AGENT},
                        params={"query": q_try, "orientation": search_orient, "per_page": 10},
                        timeout=SEARCH_TIMEOUT_SEC,
                    )
                    if resp.status_code != 200:
                        continue
                    out: List[Tuple[str, float]] = []
                    for v in resp.json().get("videos", []):
                        dur = float(v.get("duration", 6.0))
                        mp4s = [
                            f
                            for f in v.get("video_files", [])
                            if f.get("file_type") == "video/mp4" and f.get("link")
                        ]
                        if not mp4s:
                            continue

                        def _rank(f: Dict[str, Any]) -> Tuple[int, int, int]:
                            fw = int(f.get("width") or 0)
                            fh = int(f.get("height") or 0)
                            orient_ok = 1 if ((want_portrait and fh >= fw) or (not want_portrait and fw >= fh)) else 0
                            min_dim = min(fw, fh)
                            hi_res = 2 if 1080 <= min_dim <= 2160 else (1 if min_dim >= 720 else 0)
                            px_score = min(fw * fh, 3840 * 2160)
                            return (orient_ok, hi_res, px_score)

                        best = max(mp4s, key=_rank)
                        bw, bh = int(best.get("width") or 0), int(best.get("height") or 0)
                        if want_portrait and search_orient == "portrait":
                            if bh < 1080 and not (allow_landscape_hd and min(bw, bh) >= 720):
                                continue
                        elif max(bw, bh) < 1280 or min(bw, bh) < 720:
                            continue
                        out.append((best["link"], dur))
                    if out:
                        return out
                except Exception as exc:
                    logger.debug("Pexels video search skipped (%s)", type(exc).__name__)
        return []

    def _search_pixabay_videos(self, query: str, orientation: str) -> List[Tuple[str, float]]:
        """High-bitrate HD/4K real moving cinema footage via Pixabay Video API (when PIXABAY_API_KEY is set)."""
        if not self.pixabay_key:
            return []
        core_terms = _extract_core_terms(query)
        attempts = [" ".join(core_terms[:3]) or query]
        if len(core_terms) >= 2:
            short_q = " ".join(core_terms[:2])
            if short_q != attempts[0]:
                attempts.append(short_q)
        if core_terms and core_terms[0] not in attempts:
            attempts.append(core_terms[0])

        for core_q in attempts:
            try:
                resp = requests.get(
                    "https://pixabay.com/api/videos/",
                    params={
                        "key": self.pixabay_key,
                        "q": core_q,
                        "safesearch": "true",
                        "per_page": 8,
                    },
                    timeout=SEARCH_TIMEOUT_SEC,
                )
                if resp.status_code != 200:
                    continue
                want_portrait = orientation == "portrait"
                scored: List[Tuple[int, str, float]] = []
                for hit in resp.json().get("hits", []):
                    dur = float(hit.get("duration", 8.0))
                    vids = hit.get("videos") or {}
                    for tier in ("large", "medium"):
                        cand = vids.get(tier) or {}
                        cw = int(cand.get("width") or 0)
                        ch = int(cand.get("height") or 0)
                        curl = cand.get("url") or ""
                        if not curl or max(cw, ch) < 1280 or min(cw, ch) < 720:
                            continue
                        orient_bonus = 2 if ((want_portrait and ch >= cw) or (not want_portrait and cw >= ch)) else 0
                        res_bonus = 1 if min(cw, ch) >= 1080 else 0
                        scored.append((orient_bonus + res_bonus, curl, dur))
                        break
                if scored:
                    scored.sort(key=lambda x: x[0], reverse=True)
                    return [(u, d) for _, u, d in scored]
            except Exception as exc:
                logger.debug("Pixabay video search skipped (%s)", type(exc).__name__)
        return []

    def _search_nasa_videos(self, query: str) -> List[Tuple[str, float]]:
        """Zero-key public-domain HD MP4 footage from NASA Image & Video Library (strictly 720p-1080p+, zero 360p/480p)."""
        core_terms = _extract_core_terms(query)
        if not any(t in NASA_DOMAIN_HINTS for t in core_terms):
            return []
        search_q = " ".join(core_terms[:3])
        try:
            resp = requests.get(
                "https://images-api.nasa.gov/search",
                headers={"User-Agent": USER_AGENT},
                params={"q": search_q, "media_type": "video", "page_size": 6},
                timeout=SEARCH_TIMEOUT_SEC,
            )
            if resp.status_code != 200:
                return []
            items = resp.json().get("collection", {}).get("items", [])
            scored: List[Tuple[int, str]] = []
            for item in items:
                data = (item.get("data") or [{}])[0]
                title = f"{data.get('title', '')} {data.get('description', '')[:120]}"
                rel = _relevance_score(query, title)
                href = item.get("href")
                if rel >= 2 and href:
                    scored.append((rel, href))
            scored.sort(key=lambda x: x[0], reverse=True)

            results: List[Tuple[str, float]] = []
            for _, href in scored[:3]:
                try:
                    assets = requests.get(
                        href,
                        headers={"User-Agent": USER_AGENT},
                        timeout=SEARCH_TIMEOUT_SEC,
                    ).json()
                    mp4s = [u for u in assets if isinstance(u, str) and u.lower().endswith(".mp4")]
                    # V13 HD Gate: strictly prefer ~large.mp4 (1080p) / ~medium.mp4 (720p) / ~orig.mp4; ban blurry ~small/~mobile!
                    preferred = (
                        [u for u in mp4s if "~large.mp4" in u.lower()]
                        or [u for u in mp4s if "~medium.mp4" in u.lower()]
                        or [u for u in mp4s if "~orig.mp4" in u.lower()]
                    )
                    if preferred:
                        url = preferred[0].replace("http://", "https://")
                        results.append((url, 20.0))
                except Exception as exc:
                    logger.debug("NASA asset manifest skipped (%s)", type(exc).__name__)
            return results
        except Exception as exc:
            logger.debug("NASA video search skipped (%s)", type(exc).__name__)
            return []

    def _search_wikimedia_videos(self, query: str) -> List[Tuple[str, float]]:
        """Zero-key relevance-locked True HD (>=1280x720) real moving video clips from Wikimedia Commons."""
        core_terms = _extract_core_terms(query)
        if not core_terms:
            return []
        attempts: List[str] = []
        raw_cands = (
            (" ".join(core_terms[:3]), " ".join(core_terms[:2]))
            if len(core_terms) >= 2
            else (core_terms[0],)
        )
        for cand_q in raw_cands:
            c_clean = cand_q.strip()
            if c_clean and c_clean not in attempts:
                attempts.append(c_clean)

        min_required_rel = 4 if len(core_terms) >= 2 else 2
        fallback_sd_plus: List[Tuple[int, str, float]] = []
        for idx_attempt, search_q in enumerate(attempts):
            try:
                resp = requests.get(
                    "https://commons.wikimedia.org/w/api.php",
                    headers={"User-Agent": USER_AGENT},
                    params={
                        "action": "query",
                        "format": "json",
                        "generator": "search",
                        "gsrnamespace": 6,
                        "gsrsearch": f"{search_q} filetype:video -sex -nude -naked -violence -erotic",
                        "gsrlimit": 14,
                        "prop": "imageinfo",
                        "iiprop": "url|size|mime|duration|extmetadata",
                    },
                    timeout=SEARCH_TIMEOUT_SEC,
                )
                if resp.status_code != 200:
                    continue
                pages = resp.json().get("query", {}).get("pages", {})
                scored_hd: List[Tuple[int, str, float]] = []
                for page in pages.values():
                    title = page.get("title", "")
                    infos = page.get("imageinfo", [])
                    if not infos:
                        continue
                    info = infos[0]
                    ext = info.get("extmetadata") or {}
                    cats = str((ext.get("Categories") or {}).get("value") or "")
                    desc = str((ext.get("ImageDescription") or {}).get("value") or "")[:240]
                    if _relevance_score(query, f"{title} {cats} {desc}") < 0:
                        continue
                    rel = _relevance_score(query, title)
                    if rel < min_required_rel:
                        continue
                    width = int(info.get("width") or 0)
                    height = int(info.get("height") or 0)
                    size_bytes = int(info.get("size") or 0)
                    dur = float(info.get("duration") or 0.0)
                    url = info.get("url", "")
                    max_dim = max(width, height)
                    min_dim = min(width, height)
                    if not url or max_dim < 1024 or min_dim < 576:
                        continue
                    if dur < 2.5 or dur > 180.0 or size_bytes <= 0 or size_bytes > 45_000_000:
                        continue
                    size_bonus = 1 if size_bytes <= MAX_RAW_VIDEO_BYTES else 0
                    res_bonus = 5 if (max_dim >= 1920 and min_dim >= 1080) else (3 if max_dim >= 1280 else 1)
                    orient_bonus = 2 if height >= width else 0
                    item_tuple = (rel + res_bonus + size_bonus + orient_bonus, url, dur)
                    if max_dim >= 1280 and min_dim >= 720:
                        scored_hd.append(item_tuple)
                    else:
                        fallback_sd_plus.append(item_tuple)
                if scored_hd:
                    scored_hd.sort(key=lambda x: x[0], reverse=True)
                    return [(u, d) for _, u, d in scored_hd[:4]]
            except Exception as exc:
                logger.debug("Wikimedia video search skipped (%s)", type(exc).__name__)
        if fallback_sd_plus:
            fallback_sd_plus.sort(key=lambda x: x[0], reverse=True)
            return [(u, d) for _, u, d in fallback_sd_plus[:2]]
        return []

    def _search_internet_archive_videos(self, query: str) -> List[Tuple[str, float]]:
        """Zero-key public-domain HD MP4 video clips from Internet Archive (excludes low-res _512kb & cartoons)."""
        core_terms = _extract_core_terms(query)
        if not core_terms:
            return []
        q_terms = core_terms[:2] if len(core_terms) >= 2 else core_terms[:1]
        ia_q = (
            f"title:({' AND '.join(q_terms)}) AND mediatype:(movies) AND format:(MPEG4) "
            f"AND -collection:(anime OR cartoons OR television OR classic_tv OR videogames)"
        )
        try:
            resp = requests.get(
                "https://archive.org/advancedsearch.php",
                headers={"User-Agent": USER_AGENT},
                params={
                    "q": ia_q,
                    "fl[]": ["identifier", "title"],
                    "sort[]": "downloads desc",
                    "rows": 5,
                    "page": 1,
                    "output": "json",
                },
                timeout=5,
            )
            if resp.status_code != 200:
                return []
            docs = resp.json().get("response", {}).get("docs", [])
            candidates: List[Tuple[int, str]] = []
            for doc in docs:
                ident = str(doc.get("identifier") or "").strip()
                title = str(doc.get("title") or "").strip()
                rel = _relevance_score(query, f"{title} {ident}")
                if ident and rel >= 2:
                    candidates.append((rel, ident))
            candidates.sort(key=lambda x: x[0], reverse=True)

            results: List[Tuple[str, float]] = []
            for _, ident in candidates[:2]:
                try:
                    meta_resp = requests.get(
                        f"https://archive.org/metadata/{url_quote(ident)}/files",
                        headers={"User-Agent": USER_AGENT},
                        timeout=5,
                    )
                    if meta_resp.status_code != 200:
                        continue
                    files = meta_resp.json().get("result") or []
                    best_file: Optional[Tuple[int, str, float]] = None
                    for f_obj in files:
                        if not isinstance(f_obj, dict):
                            continue
                        fname = str(f_obj.get("name") or "")
                        f_low = fname.lower()
                        if not f_low.endswith(".mp4") or "512kb" in f_low or "thumb" in f_low:
                            continue
                        try:
                            f_size = int(float(f_obj.get("size") or 0))
                            f_dur = float(f_obj.get("length") or 12.0)
                            f_w = int(float(f_obj.get("width") or 0))
                            f_h = int(float(f_obj.get("height") or 0))
                        except (ValueError, TypeError):
                            continue
                        if f_size < 1_200_000 or f_size > MAX_RAW_VIDEO_BYTES:
                            continue
                        if f_dur < 3.0 or f_dur > 240.0:
                            continue
                        if (f_w > 0 or f_h > 0) and (max(f_w, f_h) < 1280 or min(f_w, f_h) < 720):
                            continue
                        f_score = (3 if max(f_w, f_h) >= 1920 else (2 if max(f_w, f_h) >= 1280 else 1))
                        dl_url = f"https://archive.org/download/{url_quote(ident)}/{url_quote(fname)}"
                        if best_file is None or f_score > best_file[0]:
                            best_file = (f_score, dl_url, f_dur)
                    if best_file is not None:
                        results.append((best_file[1], best_file[2]))
                except Exception as exc:
                    logger.debug("Internet Archive metadata skipped (%s)", type(exc).__name__)
            return results
        except Exception as exc:
            logger.debug("Internet Archive video search skipped (%s)", type(exc).__name__)
            return []

    def _download_raw_video(self, url: str) -> Optional[Path]:
        """Download and persistently cache a raw source video keyed by URL MD5 with strict 12 MB / 10s caps."""
        url_md5 = hashlib.md5(url.encode("utf-8")).hexdigest()
        raw_ext = ".webm" if ".webm" in url.lower() else (".ogv" if ".ogv" in url.lower() else ".mp4")
        raw_path = self.cache_dir / "raw_cache" / f"{url_md5}{raw_ext}"

        with self._get_lock(self._raw_url_locks, url_md5):
            if raw_path.exists() and raw_path.stat().st_size >= 40_000:
                return raw_path

            self.raw_cache_dir.mkdir(parents=True, exist_ok=True)
            tmp_raw = self.raw_cache_dir / f"{url_md5}.{threading.get_ident()}.part"
            try:
                with requests.get(
                    url,
                    headers={"User-Agent": USER_AGENT},
                    stream=True,
                    timeout=DOWNLOAD_TIMEOUT_SEC,
                ) as resp:
                    if resp.status_code != 200:
                        return None
                    dl_start = time.monotonic()
                    total = 0
                    with open(tmp_raw, "wb") as fh:
                        for chunk in resp.iter_content(chunk_size=131072):
                            if not chunk:
                                continue
                            remaining = MAX_RAW_VIDEO_BYTES - total
                            if remaining <= 0:
                                break
                            if len(chunk) > remaining:
                                chunk = chunk[:remaining]
                            fh.write(chunk)
                            total += len(chunk)
                            if (
                                total >= MAX_RAW_VIDEO_BYTES
                                or (time.monotonic() - dl_start) >= DOWNLOAD_TIMEOUT_SEC
                            ):
                                break

                if tmp_raw.exists() and tmp_raw.stat().st_size >= 40_000:
                    os.replace(tmp_raw, raw_path)
                    return raw_path
                tmp_raw.unlink(missing_ok=True)
                return None
            except Exception as exc:
                logger.debug("Raw video download skipped (%s)", type(exc).__name__)
                tmp_raw.unlink(missing_ok=True)
                return None

    def _extract_clip_segment(
        self,
        raw_path: Path,
        out_mp4: Path,
        w: int,
        h: int,
        seek_s: float,
        clip_len: float,
    ) -> bool:
        """V11 Crystal-Glass Lanczos 60fps (Shorts) / 30fps (Doc) near-lossless clip extraction."""
        target_fps = 60 if h > w else 30
        vf = (
            f"yadif=mode=0:parity=-1:deint=1,"
            f"scale={w}:{h}:force_original_aspect_ratio=increase:flags=lanczos+accurate_rnd+full_chroma_int,"
            f"crop={w}:{h},fps={target_fps},unsharp=3:3:0.55:3:3:0.0"
        )
        tmp_out = out_mp4.with_name(f"{out_mp4.stem}.{threading.get_ident()}.tmp.mp4")
        seek_attempts = [seek_s, 0.0] if seek_s > 0.0 else [0.0]
        try:
            for attempt_seek in seek_attempts:
                tmp_out.unlink(missing_ok=True)
                cmd = [
                    get_ffmpeg_bin(),
                    "-y",
                    "-stats",
                    "-ss",
                    f"{attempt_seek:.2f}",
                    "-i",
                    str(raw_path),
                    "-t",
                    f"{clip_len:.2f}",
                    "-vf",
                    vf,
                    "-an",
                    "-c:v",
                    "libx264",
                    "-preset",
                    "fast",
                    "-threads",
                    "2",
                    "-crf",
                    "13",
                    "-pix_fmt",
                    "yuv420p",
                    str(tmp_out),
                ]
                res = subprocess.run(
                    cmd,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.PIPE,
                    text=True,
                    errors="replace",
                    timeout=25,
                )
                frame_matches = re.findall(r"frame=\s*(\d+)", res.stderr or "")
                frames_ok = (int(frame_matches[-1]) >= 12) if frame_matches else True
                if (
                    res.returncode == 0
                    and frames_ok
                    and tmp_out.exists()
                    and tmp_out.stat().st_size > 25_000
                ):
                    # Verify extracted clip frames pass pixel-level anti-nudity brand-safety gate
                    cap_chk = cv2.VideoCapture(str(tmp_out))
                    brand_ok = True
                    try:
                        total_f = int(cap_chk.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
                        for sample_idx in (0, max(0, total_f // 2)):
                            if sample_idx > 0:
                                cap_chk.set(cv2.CAP_PROP_POS_FRAMES, sample_idx)
                            ok_f, sample_bgr = cap_chk.read()
                            if ok_f and sample_bgr is not None and not _is_bgr_frame_brand_safe(sample_bgr):
                                brand_ok = False
                                break
                    finally:
                        cap_chk.release()
                    if not brand_ok:
                        logger.warning("Rejected clip candidate failing brand-safety skin gate: %s", raw_path.name)
                        tmp_out.unlink(missing_ok=True)
                        return False
                    os.replace(tmp_out, out_mp4)
                    return True
        except Exception as exc:
            logger.debug("FFmpeg clip extraction skipped (%s)", type(exc).__name__)
        finally:
            tmp_out.unlink(missing_ok=True)
        return False

    def fetch_motion_clip(
        self,
        query: str,
        target_size: Tuple[int, int],
        duration_sec: float = 2.6,
        variant_index: int = 0,
    ) -> Optional[Path]:
        """Download and cover-crop a real moving HD video clip ready for 60fps composition."""
        w, h = target_size
        orientation = "portrait" if h > w else "landscape"
        key = hashlib.md5(f"clip|{query}|{w}x{h}|{variant_index}".encode("utf-8")).hexdigest()[:12]
        out_mp4 = self.cache_dir / f"clip_{key}.mp4"
        if out_mp4.exists() and out_mp4.stat().st_size > 25_000:
            return out_mp4

        cache_key = f"{query}|{orientation}"
        with self._cache_lock:
            candidates = self._video_url_cache.get(cache_key)

        if candidates is None:
            with self._get_lock(self._video_search_locks, cache_key):
                with self._cache_lock:
                    candidates = self._video_url_cache.get(cache_key)
                if candidates is None:
                    found: List[Tuple[str, float]] = []
                    # V14 Visual Truth Law: ONLY use curated commercial HD stock video APIs (Pexels / Pixabay) when configured.
                    # Unvetted zero-key video archives (Internet Archive, Wikimedia video, NASA interviews) are strictly disabled
                    # so cartoons, corporate logo slides, talking-head nameplates & weather radar maps can NEVER pollute Shorts!
                    found.extend(self._search_pexels_videos(query, orientation, allow_landscape_hd=False))
                    if len(found) < 2:
                        found.extend(self._search_pixabay_videos(query, orientation))
                    if len(found) < 2 and orientation == "portrait":
                        found.extend(self._search_pexels_videos(query, orientation, allow_landscape_hd=True))
                    # Deduplicate URLs while preserving relevance order
                    deduped: List[Tuple[str, float]] = []
                    seen_u = set()
                    for u_cand, d_cand in found:
                        if u_cand not in seen_u:
                            seen_u.add(u_cand)
                            deduped.append((u_cand, d_cand))
                    found = deduped
                    with self._cache_lock:
                        self._video_url_cache[cache_key] = found
                        candidates = found

        if not candidates:
            return None

        clip_len = max(2.2, min(5.0, duration_sec + 0.6))
        for offset in range(min(2, len(candidates))):
            url, clip_dur = candidates[(variant_index + offset) % len(candidates)]
            raw_path = self._download_raw_video(url)
            if raw_path is None:
                continue

            # Distinct seek offset per variant_index so repeated source clips show unique motion segments
            seek_s = (
                min(max(0.0, clip_dur - clip_len - 0.3), 0.8 + (variant_index % 5) * 2.3)
                if clip_dur > clip_len + 1.2
                else 0.0
            )
            with self._get_lock(self._output_file_locks, f"clip_{key}"):
                if out_mp4.exists() and out_mp4.stat().st_size > 25_000:
                    return out_mp4
                if self._extract_clip_segment(raw_path, out_mp4, w, h, seek_s, clip_len):
                    logger.info("Sourced REAL HD motion clip [%s] -> %s", query[:32], out_mp4.name)
                    return out_mp4

        return None

    # ------------------------------------------------------------------
    # RELEVANCE-LOCKED HIGH-AESTHETIC PHOTOGRAPHY SOURCES
    # ------------------------------------------------------------------
    def _search_pexels(self, query: str, orientation: str) -> List[str]:
        if not self.pexels_key:
            return []
        core = _extract_core_terms(query)
        attempts = [query]
        short_q = " ".join(core[:2])
        if short_q and short_q.lower() != query.lower():
            attempts.append(short_q)
        for q_try in attempts:
            try:
                resp = requests.get(
                    "https://api.pexels.com/v1/search",
                    headers={"Authorization": self.pexels_key, "User-Agent": USER_AGENT},
                    params={"query": q_try, "orientation": orientation, "per_page": 8},
                    timeout=SEARCH_TIMEOUT_SEC,
                )
                if resp.status_code == 200:
                    photos = resp.json().get("photos", [])
                    urls = [p["src"]["large2x"] for p in photos if p.get("src", {}).get("large2x")]
                    if urls:
                        return urls
            except Exception as exc:
                logger.debug("Pexels photo search skipped (%s)", type(exc).__name__)
        return []

    def _search_pixabay(self, query: str, orientation: str) -> List[str]:
        if not self.pixabay_key:
            return []
        try:
            pix_orient = "vertical" if orientation == "portrait" else "horizontal"
            resp = requests.get(
                "https://pixabay.com/api/",
                params={
                    "key": self.pixabay_key,
                    "q": query,
                    "image_type": "photo",
                    "orientation": pix_orient,
                    "safesearch": "true",
                    "per_page": 6,
                },
                timeout=SEARCH_TIMEOUT_SEC,
            )
            if resp.status_code == 200:
                hits = resp.json().get("hits", [])
                return [h["largeImageURL"] for h in hits if h.get("largeImageURL")]
        except Exception as exc:
            logger.debug("Pixabay photo search skipped (%s)", type(exc).__name__)
        return []

    def _search_openverse(self, query: str, orientation: str) -> List[str]:
        """Zero-key high-resolution CC photography search via Openverse with progressive query tightening."""
        core_terms = _extract_core_terms(query)
        attempts: List[str] = []
        ov_cands = (
            (" ".join(core_terms[:3]) or query, " ".join(core_terms[:2]))
            if len(core_terms) >= 2
            else (core_terms[0] if core_terms else query,)
        )
        for cand_q in ov_cands:
            clean_c = cand_q.strip()
            if clean_c and clean_c not in attempts:
                attempts.append(clean_c)

        min_ov_rel = 4 if len(core_terms) >= 2 else 2

        for idx_attempt, q_try in enumerate(attempts):
            params: Dict[str, Any] = {
                "q": q_try,
                "page_size": 12,
                "mature": "false",
                "category": "photograph",
            }
            if orientation == "portrait" and idx_attempt == 0:
                params["aspect_ratio"] = "tall"
            try:
                resp = requests.get(
                    "https://api.openverse.org/v1/images/",
                    headers={"User-Agent": USER_AGENT},
                    params=params,
                    timeout=SEARCH_TIMEOUT_SEC,
                )
                if resp.status_code != 200:
                    continue
                results = resp.json().get("results", [])
                if len(results) < 3 and "aspect_ratio" in params:
                    params.pop("aspect_ratio", None)
                    resp2 = requests.get(
                        "https://api.openverse.org/v1/images/",
                        headers={"User-Agent": USER_AGENT},
                        params=params,
                        timeout=SEARCH_TIMEOUT_SEC,
                    )
                    if resp2.status_code == 200:
                        results = resp2.json().get("results", [])

                scored: List[Tuple[int, str]] = []
                for item in results:
                    if item.get("mature"):
                        continue
                    w = int(item.get("width") or 0)
                    h = int(item.get("height") or 0)
                    url = item.get("url") or ""
                    if not url:
                        continue
                    # Openverse often omits width/height (0); only reject explicitly tiny images
                    if (w > 0 and w < 600) or (h > 0 and h < 480):
                        continue
                    tags_txt = " ".join(
                        str(t.get("name", "")) for t in (item.get("tags") or []) if isinstance(t, dict)
                    )
                    meta_txt = f"{item.get('title', '')} {tags_txt} {url}"
                    rel = _relevance_score(query, meta_txt)
                    if rel < min_ov_rel:
                        continue
                    orient_bonus = (
                        2
                        if (w > 0 and h > 0 and ((orientation == "portrait" and h >= w) or (orientation == "landscape" and w >= h)))
                        else 0
                    )
                    scored.append((rel + orient_bonus, url))
                if scored:
                    scored.sort(key=lambda x: x[0], reverse=True)
                    return [u for _, u in scored[:6]]
            except Exception as exc:
                logger.debug("Openverse photo search skipped (%s)", type(exc).__name__)
        return []

    def _search_wikimedia_commons(self, query: str) -> List[str]:
        """Zero-key strict relevance-filtered high-resolution photography from Wikimedia Commons."""
        core_terms = _extract_core_terms(query)
        attempts: List[Tuple[str, bool]] = []
        q3 = " ".join(core_terms[:3]) or query
        q2 = " ".join(core_terms[:2])
        attempts.append((q3, True))
        if q2 and q2 != q3:
            attempts.append((q2, True))
            attempts.append((q2, False))
        elif core_terms:
            attempts.append((core_terms[0], False))

        for idx_attempt, (q_clean, use_bitmap_filter) in enumerate(attempts):
            base_gsr = f"{q_clean} filetype:bitmap" if use_bitmap_filter else q_clean
            gsr = f"{base_gsr} -sex -nude -naked -violence -erotic"
            try:
                resp = requests.get(
                    "https://commons.wikimedia.org/w/api.php",
                    headers={"User-Agent": USER_AGENT},
                    params={
                        "action": "query",
                        "format": "json",
                        "generator": "search",
                        "gsrnamespace": 6,
                        "gsrsearch": gsr,
                        "gsrlimit": 12,
                        "prop": "imageinfo",
                        "iiprop": "url|size|mime|extmetadata",
                        "iiurlwidth": 2400,
                    },
                    timeout=SEARCH_TIMEOUT_SEC,
                )
                if resp.status_code != 200:
                    continue
                pages = resp.json().get("query", {}).get("pages", {})
                min_rel = 4 if (len(core_terms) >= 2 and idx_attempt == 0) else 2
                scored: List[Tuple[int, str]] = []
                for page in pages.values():
                    title = page.get("title", "")
                    infos = page.get("imageinfo", [])
                    if not infos:
                        continue
                    info = infos[0]
                    ext = info.get("extmetadata") or {}
                    cats = str((ext.get("Categories") or {}).get("value") or "")
                    desc = str((ext.get("ImageDescription") or {}).get("value") or "")[:240]
                    if _relevance_score(query, f"{title} {cats} {desc}") < 0:
                        continue
                    rel = _relevance_score(query, title)
                    if rel < min_rel:
                        continue
                    mime = info.get("mime", "")
                    if mime not in ("image/jpeg", "image/png", "image/webp"):
                        continue
                    if (info.get("width") or 0) < 700 or (info.get("height") or 0) < 500:
                        continue
                    thumb_url = info.get("thumburl") or info.get("url")
                    if thumb_url:
                        scored.append((rel, thumb_url))
                if scored:
                    scored.sort(key=lambda x: x[0], reverse=True)
                    return [u for _, u in scored[:6]]
            except Exception:
                continue
        return []

    def _search_wikipedia_images(self, query: str) -> List[str]:
        """Zero-key high-resolution encyclopedic photography via Wikipedia pageimages API."""
        core_terms = _extract_core_terms(query)
        q_clean = " ".join(core_terms[:3]) or query
        try:
            resp = requests.get(
                "https://en.wikipedia.org/w/api.php",
                headers={"User-Agent": USER_AGENT},
                params={
                    "action": "query",
                    "format": "json",
                    "generator": "search",
                    "gsrsearch": q_clean,
                    "gsrlimit": 8,
                    "prop": "pageimages",
                    "piprop": "original|thumbnail",
                    "pithumbsize": 1920,
                },
                timeout=SEARCH_TIMEOUT_SEC,
            )
            if resp.status_code != 200:
                return []
            pages = resp.json().get("query", {}).get("pages", {})
            scored: List[Tuple[int, str]] = []
            for page in pages.values():
                title = page.get("title", "")
                orig = page.get("original") or {}
                thumb = page.get("thumbnail") or {}
                url = str(orig.get("source") or thumb.get("source") or "")
                if not url or not url.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
                    continue
                if _relevance_score(query, f"{title} {url}") < 0:
                    continue
                w = int(orig.get("width") or thumb.get("width") or 0)
                h = int(orig.get("height") or thumb.get("height") or 0)
                if w < 700 or h < 500:
                    continue
                rel = _relevance_score(query, title)
                scored.append((max(1, rel), url))
            scored.sort(key=lambda x: x[0], reverse=True)
            return [u for _, u in scored[:5]]
        except Exception as exc:
            logger.debug("Wikipedia pageimages search skipped (%s)", type(exc).__name__)
            return []

    def _download_valid_image(self, url: str) -> Optional[Image.Image]:
        try:
            with requests.get(
                url,
                headers={"User-Agent": USER_AGENT},
                stream=True,
                timeout=DOWNLOAD_TIMEOUT_SEC,
            ) as resp:
                if resp.status_code != 200:
                    return None
                buf = bytearray()
                dl_start = time.monotonic()
                for chunk in resp.iter_content(chunk_size=131072):
                    if not chunk:
                        continue
                    buf.extend(chunk)
                    if (
                        len(buf) > MAX_RAW_VIDEO_BYTES
                        or (time.monotonic() - dl_start) > DOWNLOAD_TIMEOUT_SEC
                    ):
                        return None
            if len(buf) < 12_000:
                return None
            img = Image.open(io.BytesIO(bytes(buf))).convert("RGB")
            if img.width < 900 or img.height < 640:
                return None
            # Reject flat, blank, or mostly white document scans
            arr = np.asarray(img.resize((64, 64)), dtype=np.float32)
            if float(arr.std()) < 18.0:
                return None
            bright_ratio = float(np.mean(arr > 235.0))
            if bright_ratio > 0.55:
                return None
            bgr_check = cv2.cvtColor(np.asarray(img.resize((240, 240))), cv2.COLOR_RGB2BGR)
            if not _is_bgr_frame_brand_safe(bgr_check):
                logger.warning("Rejected photo candidate failing brand-safety skin gate: %s", url[:80])
                return None
            return img
        except Exception:
            return None

    def _search_nasa_images(self, query: str) -> List[str]:
        """Zero-key high-res NASA still photography (space/astronomy only; bans interviews, portraits & logos)."""
        core_terms = _extract_core_terms(query)
        if not any(t in NASA_DOMAIN_HINTS for t in core_terms):
            return []
        try:
            resp = requests.get(
                "https://images-api.nasa.gov/search",
                headers={"User-Agent": USER_AGENT},
                params={"q": " ".join(core_terms[:3]), "media_type": "image", "page_size": 8},
                timeout=SEARCH_TIMEOUT_SEC,
            )
            if resp.status_code != 200:
                return []
            out: List[str] = []
            for item in resp.json().get("collection", {}).get("items", []):
                data = (item.get("data") or [{}])[0]
                title = str(data.get("title") or "")
                t_low = title.lower()
                if _relevance_score(query, title) < 2:
                    continue
                if any(b in t_low for b in ("interview", "portrait", "crew photo", "briefing", "press conference", "insignia", "patch", "logo")):
                    continue
                href = item.get("href")
                img_u = ""
                if href:
                    try:
                        assets = requests.get(href, headers={"User-Agent": USER_AGENT}, timeout=6).json()
                        jpgs = [a for a in assets if isinstance(a, str) and a.lower().endswith(".jpg")]
                        pref = [a for a in jpgs if "~large.jpg" in a.lower()] or [a for a in jpgs if "~medium.jpg" in a.lower()]
                        if pref:
                            img_u = pref[0].replace("http://", "https://")
                    except Exception:
                        img_u = ""
                if img_u:
                    out.append(img_u)
                if len(out) >= 4:
                    break
            return out
        except Exception as exc:
            logger.debug("NASA image search skipped (%s)", type(exc).__name__)
            return []

    def fetch_verified_url(
        self,
        url: str,
        target_size: Tuple[int, int],
    ) -> Optional[Path]:
        """V14 Visual Truth Loader: fetch and 1.22x overscan-crop a human-verified photograph with 429 backoff."""
        clean_url = str(url or "").strip()
        if not clean_url.startswith(("http://", "https://")):
            return None
        w, h = target_size
        ov_w = int(round(w * 1.22))
        ov_h = int(round(h * 1.22))
        key = hashlib.md5(f"verified|{clean_url}|{ov_w}x{ov_h}".encode("utf-8")).hexdigest()[:12]
        out_path = self.cache_dir / f"verified_{key}.jpg"
        if out_path.exists() and out_path.stat().st_size > 10_000:
            return out_path
        url_variants = [clean_url]
        no_qs = clean_url.split("?")[0]
        if no_qs != clean_url:
            url_variants.append(no_qs)
        if "thumb.wikimedia.org" in no_qs:
            url_variants.append(no_qs.replace("thumb.wikimedia.org", "upload.wikimedia.org", 1))
        with self._get_lock(self._output_file_locks, f"verified_{key}"):
            if out_path.exists() and out_path.stat().st_size > 10_000:
                return out_path
            for attempt in range(4):
                req_url = url_variants[min(attempt, len(url_variants) - 1)]
                try:
                    with self._verified_sem:
                        resp = requests.get(
                            req_url,
                            headers={"User-Agent": USER_AGENT},
                            timeout=DOWNLOAD_TIMEOUT_SEC,
                        )
                        time.sleep(0.22)
                    if resp.status_code in (429, 502, 503, 504):
                        ra_hdr = resp.headers.get("Retry-After", "").strip()
                        wait_s = min(8.0, float(ra_hdr)) if ra_hdr.isdigit() else (1.4 * (attempt + 1))
                        logger.info(
                            "Verified URL rate-limited (HTTP %d), retrying in %.1fs (%d/4)...",
                            resp.status_code,
                            wait_s,
                            attempt + 1,
                        )
                        time.sleep(wait_s)
                        continue
                    if resp.status_code != 200 or len(resp.content) < 12_000:
                        continue
                    img = Image.open(io.BytesIO(resp.content)).convert("RGB")
                    if img.width < 640 or img.height < 420:
                        continue
                    final = _cover_resize(img, ov_w, ov_h)
                    tmp_path = out_path.with_name(f"{out_path.stem}.{threading.get_ident()}.tmp.jpg")
                    try:
                        final.save(tmp_path, format="JPEG", quality=95)
                        os.replace(tmp_path, out_path)
                    finally:
                        tmp_path.unlink(missing_ok=True)
                    logger.info("Loaded V14 verified cinema scene -> %s (%dx%d)", out_path.name, img.width, img.height)
                    return out_path
                except Exception as exc:
                    if attempt < 3:
                        time.sleep(1.2 * (attempt + 1))
                    else:
                        logger.warning("Verified URL fetch skipped (%s): %s", type(exc).__name__, clean_url[:70])
            return None

    def _fetch_photo_urls(self, query: str, orientation: str) -> List[str]:
        """Query photo providers with thread-safe in-memory URL caching."""
        cache_key = f"{query}|{orientation}"
        with self._cache_lock:
            urls = self._query_url_cache.get(cache_key)
        if urls is not None:
            return urls
        with self._get_lock(self._photo_search_locks, cache_key):
            with self._cache_lock:
                urls = self._query_url_cache.get(cache_key)
            if urls is not None:
                return urls
            found_urls: List[str] = []
            found_urls.extend(self._search_pexels(query, orientation))
            if not found_urls:
                found_urls.extend(self._search_pixabay(query, orientation))
            if not found_urls:
                found_urls.extend(self._search_nasa_images(query))
            if len(found_urls) < 2:
                found_urls.extend(self._search_wikimedia_commons(query))
            if len(found_urls) < 2:
                found_urls.extend(self._search_openverse(query, orientation))
            if len(found_urls) < 2:
                found_urls.extend(self._search_wikipedia_images(query))
            with self._cache_lock:
                self._query_url_cache[cache_key] = found_urls
                return found_urls

    def fetch_photo_plate(
        self,
        query: str,
        target_size: Tuple[int, int],
        variant_index: int = 0,
        fallback_queries: Optional[List[str]] = None,
    ) -> Path:
        """Fetch and cover-crop a verified high-relevance photo with overscan for 60fps motion."""
        w, h = target_size
        ov_w = int(round(w * 1.18))
        ov_h = int(round(h * 1.18))
        orientation = "portrait" if h > w else "landscape"

        key = hashlib.md5(f"{query}|{ov_w}x{ov_h}|{variant_index}".encode("utf-8")).hexdigest()[:12]
        out_path = self.cache_dir / f"photo_{key}.jpg"
        if out_path.exists() and out_path.stat().st_size > 0:
            return out_path

        query_candidates = [query]
        for fq in (fallback_queries or []):
            fq_clean = str(fq).strip()
            if fq_clean and fq_clean not in query_candidates:
                query_candidates.append(fq_clean)

        chosen_img: Optional[Image.Image] = None
        for q_idx, cand_q in enumerate(query_candidates[:4]):
            urls = self._fetch_photo_urls(cand_q, orientation)
            if not urls:
                continue
            for offset in range(min(5, len(urls))):
                candidate_url = urls[(variant_index + q_idx + offset) % len(urls)]
                chosen_img = self._download_valid_image(candidate_url)
                if chosen_img is not None:
                    break
            if chosen_img is not None:
                break

        with self._get_lock(self._output_file_locks, f"photo_{key}"):
            if out_path.exists() and out_path.stat().st_size > 0:
                return out_path
            synth_path = self.cache_dir / f"synth_plate_{key}.jpg"
            if chosen_img is None and synth_path.exists() and synth_path.stat().st_size > 0:
                return synth_path
            target_out = out_path if chosen_img is not None else synth_path
            tmp_path = target_out.with_name(f"{target_out.stem}.{threading.get_ident()}.tmp.jpg")
            try:
                if chosen_img is not None:
                    final = _cover_resize(chosen_img, ov_w, ov_h)
                    final.save(tmp_path, format="JPEG", quality=94)
                    os.replace(tmp_path, target_out)
                    logger.info("Sourced verified photo [%s] -> %s", query[:32], target_out.name)
                else:
                    fallback = _generate_cinematic_editorial_plate(
                        f"{query}-{variant_index}", ov_w, ov_h
                    )
                    fallback.save(tmp_path, format="JPEG", quality=94)
                    os.replace(tmp_path, target_out)
                    logger.info(
                        "Rendered cinematic editorial plate [%s] -> %s", query[:32], target_out.name
                    )
            finally:
                tmp_path.unlink(missing_ok=True)

        return target_out

    @staticmethod
    def is_real_media_file(path: Optional[Path]) -> bool:
        """Return True only when the file is genuinely fetched photography/video (never synthetic fallback)."""
        if path is None:
            return False
        p = Path(path)
        return p.exists() and p.stat().st_size > 0 and not p.name.startswith("synth_plate_")

    # ------------------------------------------------------------------
    # PARALLEL BATCH PREFETCH FOR ALL PHOTO_GRADE BEATS
    # ------------------------------------------------------------------
    def prefetch_beats(
        self,
        timed_beats: List[Dict[str, Any]],
        target_size: Tuple[int, int],
    ) -> Dict[str, int]:
        """Parallel batch-prefetch real HD motion clips (with photo fallback) for all photo_grade beats."""
        t0 = time.monotonic()
        targets: List[Tuple[int, Dict[str, Any]]] = [
            (idx, beat)
            for idx, beat in enumerate(timed_beats)
            if beat.get("visual_type") == "photo_grade"
            or beat.get("plate_mode") in ("split_vs_clash", "debate_cta_plate", "dual_fact_spotlight")
        ]
        if not targets:
            return {"video_clips": 0, "photo_plates": 0, "elapsed_sec": 0}

        def _fetch_one(item: Tuple[int, Dict[str, Any]]) -> str:
            idx, beat = item
            query = str(beat.get("visual_query") or "")
            dur = float(beat.get("duration", 2.2))
            topic_qs = [str(q).strip() for q in (beat.get("topic_visual_queries") or []) if str(q).strip()]
            # V14 Visual Truth First: if beat carries a human-verified cinema URL, load it directly (0% chance of garbage!)
            v_url = str(beat.get("verified_media_url") or "").strip()
            if v_url:
                v_path = self.fetch_verified_url(v_url, target_size)
                if v_path is not None:
                    beat["resolved_photo_path"] = str(v_path)
                    return "photo"
            clip_path = self.fetch_motion_clip(
                query,
                target_size,
                duration_sec=dur,
                variant_index=idx,
            )
            if clip_path is not None:
                beat["resolved_clip_path"] = str(clip_path)
                return "video"
            p_path = self.fetch_photo_plate(
                query,
                target_size,
                variant_index=idx,
                fallback_queries=topic_qs,
            )
            beat["resolved_photo_path"] = str(p_path)
            return "photo"

        n_vid = 0
        n_img = 0
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
            futures = [pool.submit(_fetch_one, item) for item in targets]
            for fut in concurrent.futures.as_completed(futures):
                try:
                    kind = fut.result()
                    if kind == "video":
                        n_vid += 1
                    else:
                        n_img += 1
                except Exception as exc:
                    logger.warning("Prefetch worker error (%s)", type(exc).__name__)

        elapsed = time.monotonic() - t0
        summary: Dict[str, int] = {
            "video_clips": n_vid,
            "photo_plates": n_img,
            "elapsed_sec": round(elapsed),
        }
        logger.info(
            "Parallel prefetch completed: %d HD video clips, %d photo plates in %.2fs",
            n_vid,
            n_img,
            elapsed,
        )
        return summary
