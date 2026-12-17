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


def _draw_vector_check(
    draw: ImageDraw.ImageDraw,
    cx: int,
    cy: int,
    color: Tuple[int, int, int, int],
    width: int = 3,
) -> None:
    """Crisp cross-platform vector checkmark (zero Unicode font tofu risk on Linux CI)."""
    draw.line([(cx - 7, cy), (cx - 2, cy + 6), (cx + 8, cy - 6)], fill=color, width=width)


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
    is_xray_beat: bool = False,
    poll_option_a: str = "",
    poll_option_b: str = "",
    subscribe_phase: float = -1.0,
    show_poll_card: Optional[bool] = None,
) -> Image.Image:
    """Render V12 Crystal-Glass HUD, Climax Subscribe Click & A/B Poll overlays onto 4K footage."""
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

    pulse = 0.5 + 0.5 * math.sin(time_sec * math.tau * 1.5)

    # 0. Landscape 16:9 Mega-Documentary Chapter Pill (top-left sleek glass badge, never blocks subject!)
    if not is_vertical and chapter_badge and time_sec > 2.25:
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

    # 1. 0.0-2.25s Giant Frame-0 100% Opaque Shock Hook (stops scrolling thumb in <0.3s!)
    hook_dur = 2.25
    if time_sec <= hook_dur and hook_title:
        fade_out = 1.0 if time_sec < (hook_dur - 0.26) else max(0.0, (hook_dur - time_sec) / 0.26)
        a_h = int(255 * fade_out)

        if is_vertical:
            brand_tag = "@VELUMDISPATCH  //  VERIFIED PHYSICS"
            bf = _v10_font("mono", 20)
            bbb = draw.textbbox((0, 0), brand_tag, font=bf)
            bw = (bbb[2] - bbb[0]) + 46
            bx0 = cx_top - bw // 2
            by0 = 174
            draw.rounded_rectangle(
                [bx0, by0, bx0 + bw, by0 + 38],
                radius=19,
                fill=(*DARK_GLASS, int(205 * fade_out)),
                outline=(*CYAN, int(220 * fade_out)),
                width=2,
            )
            draw.ellipse([bx0 + 14, by0 + 13, bx0 + 26, by0 + 25], fill=(*CYAN, a_h))
            draw.text((bx0 + 34, by0 + 9 - bbb[1]), brand_tag, font=bf, fill=(*WHITE, a_h))

        l1, l2 = _split_two_lines(hook_title)
        top_max_w = (w - 104) if is_vertical else (safe_w - 20)
        f1 = _fit_v10_font(draw, l1, "headline", 108 if is_vertical else 84, top_max_w, min_size=54)
        y_cur = 234 if is_vertical else 140
        y_cur = _draw_stroked_centered(draw, l1, cx_top, y_cur, f1, (*WHITE, a_h), stroke_w=11)
        if l2:
            f2 = _fit_v10_font(draw, l2, "headline", 108 if is_vertical else 84, top_max_w, min_size=54)
            y_cur = _draw_stroked_centered(draw, l2, cx_top, y_cur + 14, f2, (*accent, a_h), stroke_w=11)
        if hook_sub:
            sf = _fit_v10_font(draw, hook_sub.upper(), "mono", 26, top_max_w - 40, min_size=18)
            sbb = draw.textbbox((0, 0), hook_sub.upper(), font=sf)
            pw = (sbb[2] - sbb[0]) + 46
            px0 = cx_top - pw // 2
            py0 = y_cur + 24
            draw.rounded_rectangle(
                [px0, py0, px0 + pw, py0 + 44],
                radius=11,
                fill=(*DARK_GLASS, int(210 * fade_out)),
                outline=(*accent, int(240 * fade_out)),
                width=2,
            )
            draw.text((px0 + 23, py0 + 10 - sbb[1]), hook_sub.upper(), font=sf, fill=(*WHITE, a_h))

    # 1.5 Persistent Top-Left @VelumDispatch Micro-Identity Pill (after Frame-0 hook clears on Shorts)
    if is_vertical and time_sec > hook_dur:
        id_txt = "@VelumDispatch  //  LIVE 60FPS X-RAY" if is_xray_beat else "@VelumDispatch"
        id_col = CYAN if is_xray_beat else accent
        id_f = _v10_font("mono", 20)
        ibb = draw.textbbox((0, 0), id_txt, font=id_f)
        iw = (ibb[2] - ibb[0]) + 46
        ix0, iy0 = safe_left + 8, 66
        draw.rounded_rectangle(
            [ix0, iy0, ix0 + iw, iy0 + 38],
            radius=19,
            fill=(*DARK_GLASS, 196),
            outline=(*id_col, 215),
            width=2,
        )
        draw.ellipse([ix0 + 14, iy0 + 13, ix0 + 26, iy0 + 25], fill=(*id_col, int(205 + 50 * pulse)))
        draw.text((ix0 + 34, iy0 + 9 - ibb[1]), id_txt, font=id_f, fill=(*WHITE, 248))

    # 2. Floating Frosted-Glass Stat Pill on non-X-Ray numeric beats (after hook clears)
    if show_stat_pill and stat_metric and time_sec > hook_dur and not is_xray_beat:
        e_in = _ease_out(min(1.0, beat_local_t * 3.8))
        slide_y = int(round((1.0 - e_in) * 18.0))
        rolled_val = _roll_stat(stat_metric.upper(), beat_local_t * 2.1)
        val_f = _fit_v10_font(draw, rolled_val, "headline", 68 if is_vertical else 54, safe_w - 110, min_size=36)
        lbl_txt = (stat_label or "").upper()[:30]
        lbl_f = _v10_font("mono", 22 if is_vertical else 20)

        vbb = draw.textbbox((0, 0), rolled_val, font=val_f)
        lbb = draw.textbbox((0, 0), lbl_txt, font=lbl_f) if lbl_txt else (0, 0, 0, 0)
        card_w = min(safe_w - 24, max(vbb[2] - vbb[0], lbb[2] - lbb[0]) + 84)
        card_h = (vbb[3] - vbb[1]) + (38 if lbl_txt else 0) + 42
        x0 = safe_left + 8
        y0 = (124 if is_vertical else 95) + slide_y

        draw.rounded_rectangle(
            [x0, y0, x0 + card_w, y0 + card_h],
            radius=18,
            fill=(*DARK_GLASS, int(192 * e_in)),
            outline=(*accent, int(220 * e_in)),
            width=2,
        )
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

    # 3A. V12 Tactile Climax Subscribe Micro-Interaction (fires across Climax Beat -> 0 swipe-away!)
    use_sub_card = is_vertical and (not is_xray_beat) and (
        (0.0 <= subscribe_phase <= 1.0)
        or (subscribe_phase < -0.5 and show_poll_card is None and 0.54 <= global_progress < 0.77)
    )
    use_poll_card = is_vertical and (not is_xray_beat) and (not use_sub_card) and (
        bool(show_poll_card) if show_poll_card is not None else (global_progress >= 0.77)
    )
    if use_sub_card:
        sub_p = subscribe_phase if subscribe_phase >= 0.0 else ((global_progress - 0.54) / 0.23)
        sub_in = _ease_out(min(1.0, sub_p * 4.5))
        clicked = sub_p >= 0.48
        slide_up = int(round((1.0 - sub_in) * 22.0))

        card_w = 700
        card_h = 76
        sx0 = max(safe_left, cx - card_w // 2)
        sy0 = 1126 + slide_up

        draw.rounded_rectangle(
            [sx0, sy0, sx0 + card_w, sy0 + card_h],
            radius=38,
            fill=(*DARK_GLASS, int(234 * sub_in)),
            outline=(*(MINT if clicked else CORAL), int(238 * sub_in)),
            width=3,
        )
        # Left channel avatar badge + handle
        av_cx, av_cy = sx0 + 40, sy0 + card_h // 2
        draw.ellipse([av_cx - 22, av_cy - 22, av_cx + 22, av_cy + 22], fill=(16, 28, 46, int(250 * sub_in)), outline=(*CYAN, int(245 * sub_in)), width=2)
        vf = _v10_font("headline", 22)
        vbb = draw.textbbox((0, 0), "V", font=vf)
        draw.text((av_cx - (vbb[2] - vbb[0]) // 2, av_cy - (vbb[3] - vbb[1]) // 2 - vbb[1]), "V", font=vf, fill=(*CYAN, int(255 * sub_in)))

        hf = _v10_font("headline", 24)
        sf_sub = _v10_font("mono", 15)
        draw.text((sx0 + 74, sy0 + 14), "@VelumDispatch", font=hf, fill=(*WHITE, int(255 * sub_in)))
        draw.text((sx0 + 74, sy0 + 45), "NEW 60FPS X-RAY DAILY", font=sf_sub, fill=(*MUTED, int(235 * sub_in)))

        # Right interactive SUBSCRIBE -> SUBSCRIBED button
        btn_w, btn_h = 228, 50
        press_inset = 3 if (0.32 <= sub_p <= 0.43) else 0
        bx0 = sx0 + card_w - btn_w - 14 + press_inset
        by0 = sy0 + (card_h - btn_h) // 2 + press_inset
        bx1 = sx0 + card_w - 14 - press_inset
        by1 = sy0 + (card_h + btn_h) // 2 - press_inset
        btn_col = MINT if clicked else (235, 38, 62)
        draw.rounded_rectangle(
            [bx0, by0, bx1, by1],
            radius=25,
            fill=(*btn_col, int(248 * sub_in)),
            outline=(*WHITE, int(215 * sub_in)),
            width=2,
        )
        bf_btn = _v10_font("headline", 23)
        if not clicked:
            bt_txt = "SUBSCRIBE"
            bt_bb = draw.textbbox((0, 0), bt_txt, font=bf_btn)
            draw.text(
                ((bx0 + bx1 - (bt_bb[2] - bt_bb[0])) // 2, (by0 + by1 - (bt_bb[3] - bt_bb[1])) // 2 - bt_bb[1]),
                bt_txt,
                font=bf_btn,
                fill=(*WHITE, int(255 * sub_in)),
            )
            # Gliding vector cursor arrow approaching button
            cur_t = _ease_out(min(1.0, sub_p / 0.34))
            px = int(bx1 + 30 - cur_t * 68)
            py = int(by1 + 26 - cur_t * 34)
            cursor_pts = [(px, py), (px + 4, py + 22), (px + 11, py + 15), (px + 19, py + 17)]
            draw.polygon(cursor_pts, fill=(*WHITE, 250), outline=(6, 10, 18, 255))
        else:
            bt_txt = "SUBSCRIBED"
            bt_bb = draw.textbbox((0, 0), bt_txt, font=bf_btn)
            tw_b = (bt_bb[2] - bt_bb[0]) + 26
            tx_start = (bx0 + bx1 - tw_b) // 2
            _draw_vector_check(draw, tx_start + 8, (by0 + by1) // 2, (*DARK_GLASS, 255), width=4)
            draw.text(
                (tx_start + 24, (by0 + by1 - (bt_bb[3] - bt_bb[1])) // 2 - bt_bb[1]),
                bt_txt,
                font=bf_btn,
                fill=(*DARK_GLASS, int(255 * sub_in)),
            )
            # Click shockwave ring expanding out from button
            ring_p = min(1.0, (sub_p - 0.34) / 0.36)
            if ring_p < 1.0:
                pad_r = int(4 + 26 * _ease_out(ring_p))
                ring_a = int(220 * (1.0 - ring_p))
                draw.rounded_rectangle(
                    [bx0 - pad_r, by0 - pad_r, bx1 + pad_r, by1 + pad_r],
                    radius=25 + pad_r,
                    outline=(*MINT, ring_a),
                    width=3,
                )

    # 3B. V12 High-Contrast Binary A vs B Comment-War Poll Card (1-letter tap = 5x comments + extra loops!)
    elif use_poll_card:
        opt_a = re.sub(r"\s+", " ", (poll_option_a or "").strip()).upper()[:18]
        opt_b = re.sub(r"\s+", " ", (poll_option_b or "").strip()).upper()[:18]
        if opt_a and opt_b:
            pw = min(safe_w - 16, 816)
            ph = 104
            px0 = max(safe_left, cx - pw // 2)
            py0 = 1106
            draw.rounded_rectangle(
                [px0, py0, px0 + pw, py0 + ph],
                radius=22,
                fill=(*DARK_GLASS, 232),
                outline=(*CYAN, int(195 + 55 * pulse)),
                width=3,
            )
            hdr_txt = "COMMENT YOUR PICK  (A OR B)"
            hf_p = _v10_font("mono", 18)
            hbb = draw.textbbox((0, 0), hdr_txt, font=hf_p)
            draw.text((cx - (hbb[2] - hbb[0]) // 2, py0 + 10 - hbb[1]), hdr_txt, font=hf_p, fill=(*AMBER, 250))

            gap = 16
            pill_w = (pw - 36 - gap) // 2
            pill_y0 = py0 + 40
            pill_y1 = py0 + ph - 12
            for idx_opt, (letter, label_opt, o_col, ox0) in enumerate(
                (
                    ("A", opt_a, CORAL, px0 + 18),
                    ("B", opt_b, CYAN, px0 + 18 + pill_w + gap),
                )
            ):
                draw.rounded_rectangle(
                    [ox0, pill_y0, ox0 + pill_w, pill_y1],
                    radius=14,
                    fill=(o_col[0], o_col[1], o_col[2], 48),
                    outline=(*o_col, 240),
                    width=2,
                )
                full_opt = f"{letter}: {label_opt}"
                of = _fit_v10_font(draw, full_opt, "headline", 25, pill_w - 24, min_size=17)
                obb = draw.textbbox((0, 0), full_opt, font=of)
                draw.text(
                    (ox0 + (pill_w - (obb[2] - obb[0])) // 2, (pill_y0 + pill_y1 - (obb[3] - obb[1])) // 2 - obb[1]),
                    full_opt,
                    font=of,
                    fill=(*WHITE, 255),
                )
        else:
            raw_debate = re.sub(r"\s*-+>\s*", " · ", debate_prompt.strip()).upper() if debate_prompt else ""
            if len(raw_debate) > 38:
                raw_debate = raw_debate[:38].rsplit(" ", 1)[0].rstrip(" ·,:;-")
            cta_txt = raw_debate or "WOULD YOU SURVIVE? · COMMENT"
            pill_col = CYAN if global_progress >= 0.88 else CORAL
            cta_f = _fit_v10_font(draw, cta_txt, "headline", 30, safe_w - 84, min_size=20)
            cbb = draw.textbbox((0, 0), cta_txt, font=cta_f)
            cw = (cbb[2] - cbb[0]) + 64
            cx0 = max(safe_left, cx - cw // 2)
            cy0 = 1144
            draw.rounded_rectangle(
                [cx0, cy0, cx0 + cw, cy0 + 58],
                radius=29,
                fill=(*DARK_GLASS, 224),
                outline=(*pill_col, int(200 + 55 * pulse)),
                width=3,
            )
            draw.ellipse([cx0 + 20, cy0 + 22, cx0 + 34, cy0 + 36], fill=(*pill_col, int(205 + 50 * pulse)))
            draw.text((cx0 + 46, cy0 + 14 - cbb[1]), cta_txt, font=cta_f, fill=(*WHITE, 255))

    # 4. Ultra-minimal 6px glowing hairline progress bar at very bottom edge
    bar_h = 6 if is_vertical else 5
    prog_w = max(8, int(w * max(0.0, min(1.0, global_progress))))
    draw.rectangle([0, h - bar_h, w, h], fill=(255, 255, 255, 36))
    draw.rectangle([0, h - bar_h, prog_w, h], fill=(*accent, 245))

    return img
