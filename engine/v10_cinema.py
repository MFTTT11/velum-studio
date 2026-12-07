"""VELUM V10 — Full-Screen Broadcast Cinema & Floating Glass Overlay Engine.

Designed to break the 1,500-view Shorts ceiling with zero opaque slide boxes:
- 100% edge-to-edge real moving HD video (1.6-2.0s rapid visual cuts)
- Subtle top/bottom gradient vignette keeping center subject 100% bright & vivid
- Frame-0 100% opaque giant 2-line opening shock hook (stops the scrolling thumb in <0.4s)
- Floating frosted-glass Apple/Vox stat callout pills strictly inside mobile safe-zone (x:56..895)
- Climax-moment (+72%) subscribe micro-pill & final comment-loop spark
- Ultra-minimal 4px glowing hairline progress bar at bottom edge (zero PowerPoint chrome!)
"""

from __future__ import annotations

import math
import re
from functools import lru_cache
from typing import Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from core.config import resolve_font

CYAN = (34, 211, 238)
AMBER = (245, 180, 24)
CORAL = (244, 63, 94)
MINT = (16, 185, 129)
WHITE = (248, 250, 252)
MUTED = (198, 210, 226)
DARK_GLASS = (8, 13, 22)


@lru_cache(maxsize=48)
def _v10_font(role: str, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    path = resolve_font(role)
    if path:
        try:
            return ImageFont.truetype(path, size=size)
        except OSError:
            return ImageFont.load_default()
    return ImageFont.load_default()


def _fit_v10_font(
    draw: ImageDraw.ImageDraw,
    text: str,
    role: str,
    max_size: int,
    max_width: int,
    min_size: int = 34,
) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    size = max_size
    while size > min_size:
        f = _v10_font(role, size)
        bb = draw.textbbox((0, 0), text, font=f)
        if (bb[2] - bb[0]) <= max_width:
            return f
        size = max(min_size, int(size * 0.90))
    return _v10_font(role, min_size)


def _ease_out(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def _roll_stat(raw: str, progress: float) -> str:
    p = max(0.20, min(1.0, _ease_out(progress)))
    if p >= 0.98:
        return raw

    def _rep(m: re.Match[str]) -> str:
        tok = m.group(0)
        has_comma = "," in tok
        has_dot = "." in tok
        clean = tok.replace(",", "")
        try:
            val = float(clean)
        except ValueError:
            return tok
        if not has_dot and not has_comma and 1800 <= val <= 2100:
            return tok
        cur = val * p
        if has_dot:
            dec = len(clean.split(".")[1])
            return f"{cur:,.{dec}f}" if has_comma else f"{cur:.{dec}f}"
        iv = max(1 if val >= 1 else 0, int(round(cur)))
        return f"{iv:,}" if has_comma else str(iv)

    return re.sub(r"\d[\d,]*(?:\.\d+)?", _rep, raw, count=1)


@lru_cache(maxsize=4)
def _cinema_scrim_rgba(w: int, h: int) -> np.ndarray:
    """V11 Crystal-Glass Scrim: whisper-thin top/bottom edge contrast keeping center 70% 100% raw glass!"""
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)
    top_a = np.clip((0.18 - yy) / 0.18, 0.0, 1.0) ** 1.8 * 105.0
    bot_a = np.clip((yy - 0.72) / 0.28, 0.0, 1.0) ** 1.7 * 140.0
    alpha = np.clip(np.maximum(top_a, bot_a), 0.0, 165.0).astype(np.uint8)
    out = np.zeros((h, w, 4), dtype=np.uint8)
    out[:, :, 0] = 4
    out[:, :, 1] = 8
    out[:, :, 2] = 16
    out[:, :, 3] = alpha[:, None]
    return out


def _draw_stroked_centered(
    draw: ImageDraw.ImageDraw,
    text: str,
    cx: int,
    y: int,
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    fill: Tuple[int, int, int, int],
    stroke_w: int = 8,
) -> int:
    bb = draw.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    x = cx - tw // 2
    ty = y - bb[1]
    draw.text(
        (x + 4, ty + 6),
        text,
        font=font,
        fill=(0, 0, 0, 210),
        stroke_width=stroke_w,
        stroke_fill=(0, 0, 0, 210),
    )
    draw.text(
        (x, ty),
        text,
        font=font,
        fill=fill,
        stroke_width=stroke_w,
        stroke_fill=(6, 10, 18, 255),
    )
    return y + th


def _split_two_lines(text: str) -> Tuple[str, str]:
    words = text.strip().upper().split()
    if len(words) <= 2:
        return (" ".join(words), "")
    mid = (len(words) + 1) // 2
    return (" ".join(words[:mid]), " ".join(words[mid:]))


def render_v10_cinema_overlay(
    size: Tuple[int, int],
    global_progress: float,
    time_sec: float,
    total_duration: float,
    hook_title: str,
    hook_sub: str,
    stat_metric: str = "",
    stat_label: str = "",
    beat_local_t: float = 1.0,
    show_stat_pill: bool = False,
    accent_name: str = "amber",
    chapter_badge: str = "",
    debate_prompt: str = "",
) -> Image.Image:
    """Render minimal floating Apple/Vox glass overlays directly onto full-screen real footage."""
    w, h = size
    is_vertical = h > w
    accent = {"cyan": CYAN, "amber": AMBER, "coral": CORAL, "mint": MINT}.get(accent_name, AMBER)

    # Start from cached soft cinema scrim (center 100% transparent!)
    rgba = _cinema_scrim_rgba(w, h).copy()
    img = Image.fromarray(rgba, mode="RGBA")
    draw = ImageDraw.Draw(img, "RGBA")

    # Mobile safe center: top half (y<800) has zero right-side YT buttons -> true center w//2;
    # lower half (y>=950) keeps pills left of Shorts right-side action stack (x>910)
    safe_left = 56
    safe_right = 900 if is_vertical else (w - 80)
    safe_w = safe_right - safe_left
    cx_top = w // 2
    cx = (safe_left + safe_right) // 2 if is_vertical else (w // 2)

    pulse = 0.5 + 0.5 * math.sin(time_sec * math.tau * 1.4)

    # 0. Landscape 16:9 Mega-Documentary Chapter Pill (top-left sleek glass badge, never blocks subject!)
    if not is_vertical and chapter_badge and time_sec > 2.35:
        cb_txt = chapter_badge.upper()[:46]
        cb_f = _v10_font("mono", 22)
        cbb = draw.textbbox((0, 0), cb_txt, font=cb_f)
        cb_w = (cbb[2] - cbb[0]) + 46
        draw.rounded_rectangle(
            [48, 36, 48 + cb_w, 80],
            radius=12,
            fill=(*DARK_GLASS, 192),
            outline=(*accent, 210),
            width=2,
        )
        draw.ellipse([64, 52, 74, 62], fill=(*accent, 245))
        draw.text((84, 46 - cbb[1]), cb_txt, font=cb_f, fill=(*WHITE, 248))

    # 1. 0.0-2.35s Giant Frame-0 100% Opaque Shock Hook (stops scrolling thumb immediately!)
    hook_dur = 2.35
    if time_sec <= hook_dur and hook_title:
        # Frame 0 is 100% opaque; smooth fade out only in final 0.28s
        fade_out = 1.0 if time_sec < (hook_dur - 0.28) else max(0.0, (hook_dur - time_sec) / 0.28)
        a_h = int(255 * fade_out)
        l1, l2 = _split_two_lines(hook_title)
        top_max_w = (w - 112) if is_vertical else (safe_w - 20)
        f1 = _fit_v10_font(draw, l1, "headline", 104 if is_vertical else 84, top_max_w, min_size=52)
        y_cur = 250 if is_vertical else 140
        y_cur = _draw_stroked_centered(draw, l1, cx_top, y_cur, f1, (*WHITE, a_h), stroke_w=10)
        if l2:
            f2 = _fit_v10_font(draw, l2, "headline", 104 if is_vertical else 84, top_max_w, min_size=52)
            y_cur = _draw_stroked_centered(draw, l2, cx_top, y_cur + 16, f2, (*accent, a_h), stroke_w=10)
        if hook_sub:
            sf = _fit_v10_font(draw, hook_sub.upper(), "mono", 26, top_max_w - 40, min_size=18)
            sbb = draw.textbbox((0, 0), hook_sub.upper(), font=sf)
            pw = (sbb[2] - sbb[0]) + 44
            px0 = cx_top - pw // 2
            py0 = y_cur + 26
            draw.rounded_rectangle(
                [px0, py0, px0 + pw, py0 + 44],
                radius=10,
                fill=(*DARK_GLASS, int(195 * fade_out)),
                outline=(*accent, int(235 * fade_out)),
                width=2,
            )
            draw.text((px0 + 22, py0 + 10 - sbb[1]), hook_sub.upper(), font=sf, fill=(*WHITE, a_h))

    # 2. Floating Frosted-Glass Stat Pill on key numeric beats (after hook clears)
    elif show_stat_pill and stat_metric and time_sec > hook_dur:
        e_in = _ease_out(min(1.0, beat_local_t * 3.8))
        slide_y = int(round((1.0 - e_in) * 20.0))
        rolled_val = _roll_stat(stat_metric.upper(), beat_local_t * 2.1)
        val_f = _fit_v10_font(draw, rolled_val, "headline", 68 if is_vertical else 54, safe_w - 110, min_size=36)
        lbl_txt = (stat_label or "").upper()[:30]
        lbl_f = _v10_font("mono", 22 if is_vertical else 20)

        vbb = draw.textbbox((0, 0), rolled_val, font=val_f)
        lbb = draw.textbbox((0, 0), lbl_txt, font=lbl_f) if lbl_txt else (0, 0, 0, 0)
        card_w = min(safe_w - 24, max(vbb[2] - vbb[0], lbb[2] - lbb[0]) + 84)
        card_h = (vbb[3] - vbb[1]) + (38 if lbl_txt else 0) + 42
        x0 = safe_left + 8
        y0 = (225 if is_vertical else 95) + slide_y

        draw.rounded_rectangle(
            [x0, y0, x0 + card_w, y0 + card_h],
            radius=18,
            fill=(*DARK_GLASS, int(188 * e_in)),
            outline=(*accent, int(215 * e_in)),
            width=2,
        )
        # Left glowing accent stripe
        draw.rounded_rectangle(
            [x0 + 12, y0 + 14, x0 + 20, y0 + card_h - 14],
            radius=4,
            fill=(*accent, int(250 * e_in)),
        )
        ty = y0 + 18
        if lbl_txt:
            draw.text((x0 + 38, ty - lbb[1]), lbl_txt, font=lbl_f, fill=(*MUTED, int(235 * e_in)))
            ty += 34
        draw.text((x0 + 38, ty - vbb[1]), rolled_val, font=val_f, fill=(*WHITE, int(255 * e_in)))

    # 3. 74%+ V11 Polarizing Comment-War Pill (bold mobile-readable debate trigger -> drives real comments!)
    if is_vertical and global_progress >= 0.74:
        raw_debate = re.sub(r"\s*-+>\s*", " · ", debate_prompt.strip()).upper() if debate_prompt else ""
        if len(raw_debate) > 38:
            raw_debate = raw_debate[:38].rsplit(" ", 1)[0].rstrip(" ·,:;-")
        cta_txt = raw_debate or "WOULD YOU SURVIVE? · COMMENT"
        pill_col = CYAN if global_progress >= 0.88 else CORAL
        cta_f = _fit_v10_font(draw, cta_txt, "headline", 30, safe_w - 84, min_size=20)
        cbb = draw.textbbox((0, 0), cta_txt, font=cta_f)
        cw = (cbb[2] - cbb[0]) + 64
        cx0 = max(safe_left, cx - cw // 2)
        cy0 = 1228
        draw.rounded_rectangle(
            [cx0, cy0, cx0 + cw, cy0 + 58],
            radius=29,
            fill=(*DARK_GLASS, 224),
            outline=(*pill_col, int(200 + 55 * pulse)),
            width=3,
        )
        draw.ellipse([cx0 + 20, cy0 + 22, cx0 + 34, cy0 + 36], fill=(*pill_col, int(205 + 50 * pulse)))
        draw.text((cx0 + 46, cy0 + 14 - cbb[1]), cta_txt, font=cta_f, fill=(*WHITE, 255))

    # 4. Ultra-minimal 4px glowing hairline progress bar at very bottom edge
    bar_h = 6 if is_vertical else 5
    prog_w = max(8, int(w * max(0.0, min(1.0, global_progress))))
    draw.rectangle([0, h - bar_h, w, h], fill=(255, 255, 255, 36))
    draw.rectangle([0, h - bar_h, prog_w, h], fill=(*accent, 245))

    return img
