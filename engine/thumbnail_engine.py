"""High-Contrast A/B/C Thumbnail Engine (1280x720, max 3 bold words per hook).

Generates 3 distinct visual angles for YouTube A/B testing and automatic
growth_mutator.py swapping if CTR falls below 5%:
- thumb_A.png: Split Scale Contrast (Signal Amber + Electric Cyan comparison bars)
- thumb_B.png: Crimson Anomaly Spotlight (High-urgency redline framing + stark white)
- thumb_C.png: Minimalist Vox Data Card (Ultra-clean Bloomberg telemetry stat shock)
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

from core.config import get_logger, load_brand_config
from engine.hud_renderer import fit_font, get_font
from engine.media_fetcher import MediaFetcher

logger = get_logger("thumbnail_engine")


def _hex(h: str) -> Tuple[int, int, int]:
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def _enforce_max_three_words(lines: List[str]) -> List[str]:
    """Keep thumbnail headlines ultra-punchy (<=4 words across 2 lines, never clipping mid-thought)."""
    clean_lines = [ln.strip().upper() for ln in lines if ln and ln.strip()]
    if len(clean_lines) == 2 and sum(len(l.split()) for l in clean_lines) <= 4:
        return clean_lines
    joined = " ".join(clean_lines).strip()
    tokens = joined.split()
    filler = {"A", "AN", "THE", "OF", "TO", "IN", "ON", "VS"}
    while len(tokens) > 4:
        dropped = False
        for idx, tok in enumerate(tokens):
            if tok.upper() in filler:
                tokens.pop(idx)
                dropped = True
                break
        if not dropped:
            tokens.pop()
    if len(tokens) <= 1:
        return [tokens[0].upper()] if tokens else ["SCALE SHOCK"]
    if len(tokens) == 2:
        return [tokens[0].upper(), tokens[1].upper()]
    if len(tokens) == 3:
        return [f"{tokens[0]} {tokens[1]}".upper(), tokens[2].upper()]
    return [f"{tokens[0]} {tokens[1]}".upper(), f"{tokens[2]} {tokens[3]}".upper()]


def _draw_stroked_text(
    draw: ImageDraw.ImageDraw,
    pos: Tuple[int, int],
    text: str,
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    fill: Tuple[int, int, int, int],
    stroke_fill: Tuple[int, int, int, int] = (5, 7, 12, 255),
    stroke_width: int = 10,
) -> None:
    x, y = pos
    # Drop shadow
    draw.text((x + 6, y + 8), text, font=font, fill=(0, 0, 0, 195), stroke_width=stroke_width, stroke_fill=(0, 0, 0, 195))
    # Crisp main letters
    draw.text((x, y), text, font=font, fill=fill, stroke_width=stroke_width, stroke_fill=stroke_fill)


def _prepare_bg_photo(photo_path: Path, w: int = 1280, h: int = 720, tint: Tuple[int, int, int] = (0, 229, 255)) -> Image.Image:
    img = Image.open(photo_path).convert("RGB").resize((w, h), Image.Resampling.LANCZOS)
    img = ImageEnhance.Contrast(img).enhance(1.18)
    img = ImageEnhance.Color(img).enhance(1.22)
    img = ImageEnhance.Brightness(img).enhance(0.92)
    arr = np.asarray(img, dtype=np.float32)

    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = xx / max(w - 1, 1)
    ny = yy / max(h - 1, 1)
    # Soft directional scrim ONLY behind left headline so right 60% of real photo pops brightly!
    scrim = np.clip(0.30 + 0.70 * np.clip(nx * 1.45, 0.0, 1.0) ** 0.9, 0.30, 1.0)[:, :, None]
    glow = np.exp(-(((nx - 0.80) ** 2) / 0.18 + ((ny - 0.45) ** 2) / 0.24)) * 0.16
    tint_arr = np.array(tint, dtype=np.float32)

    out = arr * scrim
    for c in range(3):
        out[:, :, c] = np.clip(out[:, :, c] + tint_arr[c] * glow, 0, 255)
    return Image.fromarray(out.astype(np.uint8), mode="RGB").convert("RGBA")


def generate_ab_thumbnails(
    topic: Dict[str, Any],
    out_dir: Path,
    media_cache_dir: Path,
) -> List[str]:
    """Render 3 distinct high-contrast 1280x720 A/B/C thumbnails."""
    brand = load_brand_config()
    palette = brand["palette"]
    cyan = _hex(palette["accent_cyan"])
    amber = _hex(palette["accent_amber"])
    crimson = _hex(palette["accent_crimson"])
    white = _hex(palette["text_primary"])
    obsidian = _hex(palette["bg_obsidian"])

    w, h = 1280, 720
    out_dir.mkdir(parents=True, exist_ok=True)
    fetcher = MediaFetcher(media_cache_dir)
    queries = topic.get("visual_queries", [topic["primary_keyword"]])

    raw_hooks = topic.get(
        "thumbnail_hooks",
        [
            [topic["shock_hook_stat"]],
            ["HIDDEN", "SYSTEM"],
            ["1,000X", "GAP"],
        ],
    )
    hooks = [_enforce_max_three_words(h_lines) for h_lines in raw_hooks[:3]]
    while len(hooks) < 3:
        hooks.append(["SCALE", "SHOCK"])

    facts = topic.get("key_facts", [])
    left_stat = facts[0]["value"] if len(facts) > 0 else "1X"
    right_stat = facts[1]["value"] if len(facts) > 1 else "1,000X"

    saved_paths: List[str] = []

    # --- VARIANT A: FULL-BLEED CINEMA SHOCK (High-CTR Bright Real Photo + Giant Left Hook + Floating Stat Pill) ---
    bg_a_path = fetcher.fetch_photo_plate(queries[0], (w, h), variant_index=0)
    canvas_a = _prepare_bg_photo(bg_a_path, w, h, tint=amber)
    ov_a = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    da = ImageDraw.Draw(ov_a)

    # Top-left urgency badge
    badge_f = get_font("mono", 28)
    badge_txt = "10 HIDDEN REALITIES" if topic.get("is_mega_documentary") else "VERIFIED REALITY"
    bbb = da.textbbox((0, 0), badge_txt, font=badge_f)
    bw = (bbb[2] - bbb[0]) + 44
    da.rounded_rectangle([58, 56, 58 + bw, 112], radius=12, fill=(*crimson, 245))
    da.text((80, 69 - bbb[1]), badge_txt, font=badge_f, fill=(*white, 255))

    # Giant left-side max-3-word hook (massive readability on mobile home feed!)
    y_txt = 152
    for idx, line in enumerate(hooks[0]):
        col = white if idx == 0 else amber
        f_huge = fit_font(da, line, "headline", max_size=152, max_width=700, min_size=78)
        _draw_stroked_text(da, (58, y_txt), line, f_huge, (*col, 255), stroke_width=14)
        y_txt += 168

    # Floating glass stat pill bottom-left (complete single stat — NEVER clipped mid-number!)
    stat_pill_txt = (
        f"10 CHAPTERS  ·  {right_stat}"
        if topic.get("is_mega_documentary")
        else f"{right_stat}"
    ).upper()
    sp_f = fit_font(da, stat_pill_txt, "headline", max_size=40, max_width=640, min_size=24)
    sbb = da.textbbox((0, 0), stat_pill_txt, font=sp_f)
    spw = (sbb[2] - sbb[0]) + 56
    da.rounded_rectangle(
        [58, 575, 58 + spw, 652],
        radius=16,
        fill=(8, 12, 22, 224),
        outline=(*cyan, 245),
        width=4,
    )
    da.text((86, 594 - sbb[1]), stat_pill_txt, font=sp_f, fill=(*cyan, 255))

    canvas_a.alpha_composite(ov_a)
    path_a = out_dir / "thumbnail_A_scale_contrast.png"
    canvas_a.convert("RGB").save(path_a, format="PNG", optimize=True)
    saved_paths.append(str(path_a))

    # --- VARIANT B: FULL-BLEED CRIMSON SPOTLIGHT (Second Real Scene + Bold Center-Left Shock) ---
    bg_b_path = fetcher.fetch_photo_plate(queries[min(1, len(queries) - 1)], (w, h), variant_index=1)
    canvas_b = _prepare_bg_photo(bg_b_path, w, h, tint=crimson)
    ov_b = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    db = ImageDraw.Draw(ov_b)

    # Subtle glowing frame border only (zero dark boxes hiding the photograph!)
    db.rectangle([14, 14, w - 14, h - 14], outline=(*amber, 235), width=6)

    y_txt = 148
    for idx, line in enumerate(hooks[1]):
        col = amber if idx == 0 else white
        f_b = fit_font(db, line, "headline", max_size=156, max_width=760, min_size=80)
        _draw_stroked_text(db, (64, y_txt), line, f_b, (*col, 255), stroke_width=14)
        y_txt += 172

    # High-contrast bottom-right focal stat badge (clean floating glass circle)
    rcx, rcy = 1075, 530
    db.ellipse([rcx - 134, rcy - 134, rcx + 134, rcy + 134], fill=(8, 12, 22, 215), outline=(*crimson, 250), width=7)
    stat_text = right_stat.upper()
    rf = fit_font(db, stat_text, "headline", max_size=48, max_width=210, min_size=24)
    rb = db.textbbox((0, 0), stat_text, font=rf)
    _draw_stroked_text(
        db,
        (rcx - (rb[2] - rb[0]) // 2, rcy - (rb[3] - rb[1]) // 2 - 4),
        stat_text,
        rf,
        (*amber, 255),
        stroke_width=6,
    )

    canvas_b.alpha_composite(ov_b)
    path_b = out_dir / "thumbnail_B_crimson_anomaly.png"
    canvas_b.convert("RGB").save(path_b, format="PNG", optimize=True)
    saved_paths.append(str(path_b))

    # --- VARIANT C: MINIMALIST VOX DATA (Clean Cyan Editorial Shock) ---
    canvas_c = Image.new("RGBA", (w, h), (*obsidian, 255))
    ov_c = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dc = ImageDraw.Draw(ov_c)

    # Editorial grid
    for gx in range(0, w, 64):
        dc.line([(gx, 0), (gx, h)], fill=(30, 45, 72, 95), width=1)
    for gy in range(0, h, 64):
        dc.line([(0, gy), (w, gy)], fill=(30, 45, 72, 95), width=1)

    # Top glowing electric cyan bar
    dc.rectangle([0, 0, w, 16], fill=(*cyan, 255))

    # Huge centered typography + sleek horizontal ratio gauge below
    y_txt = 96
    for idx, line in enumerate(hooks[2]):
        col = cyan if idx == 0 else white
        f_vox = fit_font(dc, line, "headline", max_size=158, max_width=w - 160, min_size=82)
        bb = dc.textbbox((0, 0), line, font=f_vox)
        lw = bb[2] - bb[0]
        _draw_stroked_text(dc, ((w - lw) // 2, y_txt), line, f_vox, (*col, 255), stroke_width=12)
        y_txt += 172

    # High-contrast bottom data comparison gauge
    dc.rounded_rectangle([120, 495, w - 120, 625], radius=18, fill=(14, 21, 36, 240), outline=(*cyan, 220), width=4)
    dc.rounded_rectangle([144, 520, 235, 600], radius=10, fill=(*cyan, 255))
    dc.rounded_rectangle([258, 520, w - 144, 600], radius=10, fill=(*amber, 255))
    cmp_txt = f"{left_stat}   VS   {right_stat}"
    cmp_f = fit_font(dc, cmp_txt, "headline", max_size=54, max_width=(w - 144 - 258 - 40), min_size=28)
    cb = dc.textbbox((0, 0), cmp_txt, font=cmp_f)
    bar_cx = (258 + (w - 144)) // 2
    dc.text((bar_cx - (cb[2] - cb[0]) // 2, 533), cmp_txt, font=cmp_f, fill=(*obsidian, 255))

    canvas_c.alpha_composite(ov_c)
    path_c = out_dir / "thumbnail_C_vox_data.png"
    canvas_c.convert("RGB").save(path_c, format="PNG", optimize=True)
    saved_paths.append(str(path_c))

    logger.info("Rendered 3 A/B/C high-contrast thumbnails (1280x720) in %s", out_dir.name)
    return saved_paths
