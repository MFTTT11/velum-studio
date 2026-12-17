"""VELUM V7 — Bespoke Physically-Animated 2D CAD/Vector Mechanism Renderers.

Ten unmistakable, physically-moving engineering & physics silhouettes built in pure Python
(Pillow + NumPy, zero paid AI video APIs, zero external stock mismatches):
1. mech_elevator_brake  (snapping cable, spinning governor, steel wedges slamming onto rails)
2. mech_sr71_blackbird  (SR-71 wireframe, runway fuel drips -> Mach 3.2 315C sealed panels)
3. mech_train_wheel_cone(tapered conical wheels on I-beam rails self-steering on a curve)
4. mech_airplane_window (3-pane fuselage window, 1.5mm bleed hole, outer crack vs middle shield)
5. mech_volcano_eruption(crater cutaway, falling bundle piercing lava crust -> steam eruption)
6. mech_bridge_teeth    (interlocking steel expansion fingers closing as deck heats -10C->+45C)
7. mech_nuclear_sub     (submarine CAD profile: 25yr reactor, O2 electrolysis, 90-day food limit)
8. mech_diver_oxygen    (scuba diver descending past 6m O2 toxicity barrier + 1.6 ATM alarm)
9. mech_cargo_ship      (container ship hull cutaway in waves: hollow air volume vs buoyancy)
10. mech_spacesuit_layers(astronaut CAD torso in vacuum + magnified 14-layer restraint mesh)
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Tuple

from PIL import ImageDraw

from engine.schematic_engine import (
    AMBER,
    BG_TOP,
    CORAL,
    CYAN,
    GRID_DIM,
    MINT,
    MUTED,
    SURFACE,
    WHITE,
    _clean_lbl,
    _draw_arrow,
    _draw_centered,
    _draw_dashed_ellipse,
    _draw_dashed_line,
    _draw_meter_bar,
    _draw_stage_strip,
    _ease_out,
    _fit_font,
    _font,
    _roll_number,
)


def _mech_elevator_brake(
    draw: ImageDraw.ImageDraw,
    box: Tuple[int, int, int, int],
    data: Dict[str, Any],
    anim_t: float,
    phase_t: float,
    accent: Tuple[int, int, int],
) -> None:
    """Elevator cab in shaft, snapping cable, overspeed governor wheel, wedge brakes clamping rails."""
    x0, y0, x1, y1 = box
    cx = (x0 + x1) // 2
    eased = _ease_out(anim_t)
    mono = _font("mono", 20)

    stages = data.get("stages") or ["CABLE SNAP", "GOVERNOR", "WEDGE LOCK"]
    _draw_stage_strip(draw, x0 + 20, y0 + 14, (x1 - x0) - 40, stages, anim_t, accent)

    shaft_top = y0 + 108
    shaft_bot = y1 - 165
    rail_l = cx - 155
    rail_r = cx + 155

    # Twin steel guide rails + wall brackets
    for rx in (rail_l, rail_r):
        draw.rectangle([rx - 10, shaft_top, rx + 10, shaft_bot], fill=(24, 38, 56, 235), outline=(*CYAN, 185), width=2)
        for by in range(shaft_top + 28, shaft_bot - 16, 68):
            side = -24 if rx == rail_l else 24
            draw.line([(rx, by), (rx + side, by)], fill=(*GRID_DIM, 220), width=4)

    # Progressive V7.1 mechanical story stage (Ch1 intact cables -> Ch3 snap & overspeed -> Ch5/6 locked!)
    stage = int(data.get("scene_stage", 0))
    if stage == 1:
        overspeed = False
        snapped = False
        locked = False
        drop_t = 0.0
        clamp_t = 0.0
    elif stage in (2, 3, 4):
        overspeed = phase_t > 0.15
        snapped = phase_t > 0.12
        locked = False
        drop_t = min(0.85, max(0.0, (phase_t - 0.12) / 0.72))
        clamp_t = min(0.45, max(0.0, (phase_t - 0.55) / 0.45))
    elif stage >= 5:
        overspeed = True
        snapped = True
        locked = phase_t >= 0.18
        drop_t = 1.0
        clamp_t = _ease_out(min(1.0, phase_t / 0.28))
    else:
        overspeed = phase_t > 0.32
        snapped = phase_t >= 0.20
        locked = phase_t >= 0.52
        drop_t = min(1.0, max(0.0, (phase_t - 0.18) / 0.34))
        clamp_t = _ease_out(min(1.0, max(0.0, (phase_t - 0.38) / 0.22)))

    # Overhead governor pulley wheel (turns crimson when overspeed triggers)
    pulley_y = shaft_top + 38
    pulley_r = 34
    p_col = CORAL if overspeed else CYAN
    draw.ellipse([cx - pulley_r, pulley_y - pulley_r, cx + pulley_r, pulley_y + pulley_r], fill=(*SURFACE, 240), outline=(*p_col, 245), width=4)
    for sp in range(6):
        ang = sp * (math.tau / 6.0) + phase_t * (14.0 if overspeed else 4.0)
        draw.line([(cx, pulley_y), (cx + math.cos(ang) * (pulley_r - 4), pulley_y + math.sin(ang) * (pulley_r - 4))], fill=(*p_col, 210), width=2)
    draw.text((rail_r + 22, pulley_y - 14), "GOVERNOR WHEEL", font=mono, fill=(*p_col, 240))

    cab_y = int(shaft_top + 135 + 88 * _ease_out(drop_t))
    cab_w, cab_h = 230, 210
    cab_l, cab_r = cx - cab_w // 2, cx + cab_w // 2

    # Steel hoist cables (8 intact ropes in Ch1, physically snapped with sparks in Ch3/Ch5!)
    if not snapped:
        for co in (-14, -5, 5, 14):
            draw.line([(cx + co, pulley_y + pulley_r), (cx + co, cab_y)], fill=(*CYAN, 220), width=2)
        draw.text((rail_r + 22, pulley_y + 52), "8X STEEL ROPES", font=mono, fill=(*CYAN, 240))
    else:
        snap_y = pulley_y + pulley_r + 36
        draw.line([(cx, pulley_y + pulley_r), (cx - 12, snap_y)], fill=(*CORAL, 235), width=4)
        draw.line([(cx + 14, snap_y + 30), (cx, cab_y)], fill=(*CORAL, 210), width=4)
        for k in range(6):
            sa = k * (math.tau / 6.0) + phase_t * 6.0
            sr = 12 + int(16 * ((phase_t * 3.0) % 1.0))
            draw.line([(cx, snap_y + 14), (cx + math.cos(sa) * sr, snap_y + 14 + math.sin(sa) * sr)], fill=(*AMBER, 245), width=3)
        draw.text((rail_r + 22, snap_y - 2), "CABLE SEVERED", font=mono, fill=(*CORAL, 250))

    # Detailed elevator cab wireframe + split doors + glowing safety frame
    cab_col = MINT if locked else (CORAL if snapped else CYAN)
    draw.rounded_rectangle([cab_l, cab_y, cab_r, cab_y + cab_h], radius=12, fill=(14, 26, 42, 240), outline=(*cab_col, 245), width=4)
    draw.rectangle([cab_l + 24, cab_y + 24, cab_r - 24, cab_y + cab_h - 14], outline=(*cab_col, 150), width=2)
    draw.line([(cx, cab_y + 24), (cx, cab_y + cab_h - 14)], fill=(*cab_col, 195), width=2)
    draw.rounded_rectangle([cx - 54, cab_y + 38, cx + 54, cab_y + 68], radius=6, fill=(*SURFACE, 255), outline=(*AMBER, 220), width=2)
    led_txt = "LOCKED" if locked else ("OVERSPEED" if snapped else "NORMAL")
    _draw_centered(draw, led_txt, cx, cab_y + 44, _font("mono", 17), (*(MINT if locked else (CORAL if snapped else CYAN)), 255))

    # Spring-loaded triangular steel wedge clamps underneath cab slamming into rails!
    wedge_y = cab_y + cab_h - 24
    for side in (-1, 1):
        wx_inner = cx + side * int(cab_w // 2 - 22 + clamp_t * 28)
        wx_rail = rail_l + 11 if side == -1 else rail_r - 11
        w_col = MINT if locked else AMBER
        pts = [
            (wx_inner, wedge_y - 18),
            (wx_rail if locked else (wx_inner + side * 20), wedge_y + 24),
            (wx_inner, wedge_y + 32),
        ]
        draw.polygon(pts, fill=(w_col[0], w_col[1], w_col[2], 145), outline=(*w_col, 255))
        if locked:
            # Clamp engagement glow sparks
            _draw_dashed_ellipse(draw, wx_rail, wedge_y + 18, 28, 28, (*MINT, 210), width=2, segments=12, phase=phase_t)

    # Callout annotation pointing right at wedge brake
    if locked:
        _draw_arrow(draw, (x1 - 36, wedge_y + 10), (rail_r + 22, wedge_y + 14), (*MINT, 240), width=3, head_len=12)
        draw.text((rail_r + 36, wedge_y - 26), "STEEL WEDGES", font=mono, fill=(*MINT, 250))
        draw.text((rail_r + 36, wedge_y - 2), "CLAMP RAIL", font=mono, fill=(*WHITE, 225))
    else:
        _draw_arrow(draw, (cx, cab_y + cab_h + 10), (cx, cab_y + cab_h + 52), (*CORAL, 235), width=4, head_len=14)

    bar_w = (x1 - x0 - 90) // 2
    _draw_meter_bar(draw, x0 + 25, y1 - 125, bar_w, 16, str(data.get("metric_label", "CABLE SAFETY")), _roll_number(str(data.get("metric_value", "8X RATED")), anim_t), 0.92 * eased, CYAN)
    _draw_meter_bar(draw, x0 + 65 + bar_w, y1 - 125, bar_w, 16, str(data.get("sub_label", "BRAKE STOP")), _roll_number(str(data.get("sub_value", "0.12 SEC")), anim_t), (0.96 if locked else 0.45) * eased, MINT if locked else AMBER)


def _mech_sr71_blackbird(
    draw: ImageDraw.ImageDraw,
    box: Tuple[int, int, int, int],
    data: Dict[str, Any],
    anim_t: float,
    phase_t: float,
    accent: Tuple[int, int, int],
) -> None:
    """Unmistakable SR-71 Blackbird CAD wireframe: cold fuel drips -> Mach 3.2 315C sealed panels."""
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) // 2, y0 + 375
    eased = _ease_out(anim_t)
    mono = _font("mono", 20)

    stages = data.get("stages") or ["COLD GAP", "MACH 3.2", "HEAT SEAL"]
    _draw_stage_strip(draw, x0 + 20, y0 + 14, (x1 - x0) - 40, stages, anim_t, accent)

    stage = int(data.get("scene_stage", 0))
    hot_phase = (stage >= 3) if stage > 0 else (phase_t > 0.48)
    skin_col = CORAL if hot_phase else CYAN

    # Supersonic Mach shock cone V-lines streaming from needle nose (x=cx, y=cy-240)
    nose_y = cy - 235
    if hot_phase:
        for k in range(3):
            spread = 230 + k * 55
            alpha = 180 - k * 45
            _draw_dashed_line(draw, (cx, nose_y - 18), (cx - spread, cy + 210), (*AMBER, alpha), width=3, dash=16, gap=10)
            _draw_dashed_line(draw, (cx, nose_y - 18), (cx + spread, cy + 210), (*AMBER, alpha), width=3, dash=16, gap=10)

    # Top-down SR-71 Blackbird CAD silhouette polygon (symmetric blended chine + delta wings)
    right_half = [
        (0, -235), (14, -185), (34, -135), (42, -75), (34, -20),
        (78, 35), (185, 130), (225, 175), (185, 195), (122, 180),
        (108, 205), (72, 205), (60, 170), (24, 185), (14, 215), (0, 215),
    ]
    poly = [(cx + dx, cy + dy) for dx, dy in right_half] + [(cx - dx, cy + dy) for dx, dy in reversed(right_half[:-1])]
    fill_a = 65 if hot_phase else 42
    draw.polygon(poly, fill=(skin_col[0], skin_col[1], skin_col[2], fill_a), outline=(*skin_col, 250))
    draw.line(poly + [poly[0]], fill=(*skin_col, 250), width=3)

    # Twin J58 cylindrical engine nacelles + intake spikes
    for side in (-1, 1):
        nx = cx + side * 90
        draw.rounded_rectangle([nx - 22, cy + 12, nx + 22, cy + 198], radius=10, fill=(*SURFACE, 240), outline=(*skin_col, 245), width=3)
        # Intake spike cone
        draw.polygon([(nx, cy - 24), (nx - 14, cy + 14), (nx + 14, cy + 14)], fill=(*AMBER, 220))
        # Afterburner shock diamonds during Mach 3.2
        if hot_phase:
            flame_len = 52 + int(18 * math.sin(phase_t * 28.0))
            draw.polygon([(nx - 15, cy + 198), (nx + 15, cy + 198), (nx, cy + 198 + flame_len)], fill=(*AMBER, 225))
            draw.polygon([(nx - 8, cy + 198), (nx + 8, cy + 198), (nx, cy + 198 + int(flame_len * 0.65))], fill=(*WHITE, 240))

    # Glowing cockpit canopy
    draw.polygon([(cx, cy - 165), (cx + 14, cy - 125), (cx, cy - 96), (cx - 14, cy - 125)], fill=(*CYAN, 180), outline=(*WHITE, 230))

    # Animated titanium skin expansion seams (open & dripping fuel cold -> sealed tight hot!)
    gap_w = 2 if hot_phase else 7
    for seam_y in (cy + 58, cy + 115):
        draw.line([(cx - 125, seam_y), (cx + 125, seam_y)], fill=(*(MINT if hot_phase else AMBER), 240), width=gap_w)

    if not hot_phase:
        # Dripping JP-7 amber fuel droplets falling off wing joints
        for d in range(5):
            drop_t = (phase_t * 2.4 + d * 0.2) % 1.0
            dx = cx - 120 + d * 60
            dy = cy + 125 + drop_t * 105
            draw.ellipse([dx - 5, dy - 7, dx + 5, dy + 7], fill=(*AMBER, int(255 * (1.0 - drop_t))))
        _draw_centered(draw, "COLD RUNWAY // TITANIUM GAPS OPEN", cx, cy + 235, mono, (*AMBER, 245))
    else:
        _draw_centered(draw, "MACH 3.2 // 315°C THERMAL SEAL LOCKED", cx, cy + 276, mono, (*MINT, 250))

    bar_w = (x1 - x0 - 90) // 2
    _draw_meter_bar(draw, x0 + 25, y1 - 125, bar_w, 16, str(data.get("metric_label", "TOP SPEED")), _roll_number(str(data.get("metric_value", "MACH 3.2")), anim_t), (0.95 if hot_phase else 0.12) * eased, AMBER)
    _draw_meter_bar(draw, x0 + 65 + bar_w, y1 - 125, bar_w, 16, str(data.get("sub_label", "SKIN TEMP")), _roll_number(str(data.get("sub_value", "315 °C")), anim_t), (0.92 if hot_phase else 0.15) * eased, CORAL if hot_phase else CYAN)


def _mech_train_wheel_cone(
    draw: ImageDraw.ImageDraw,
    box: Tuple[int, int, int, int],
    data: Dict[str, Any],
    anim_t: float,
    phase_t: float,
    accent: Tuple[int, int, int],
) -> None:
    """Front cross-section of tapered conical train wheels on steel I-beam rails self-steering."""
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) // 2, y0 + 380
    eased = _ease_out(anim_t)
    mono = _font("mono", 20)

    stages = data.get("stages") or ["CURVE SHIFT", "CONE RADIUS", "AUTO-CENTER"]
    _draw_stage_strip(draw, x0 + 20, y0 + 14, (x1 - x0) - 40, stages, anim_t, accent)

    # Wooden/concrete sleeper beam & twin steel I-beam rails
    rail_y = cy + 120
    draw.rectangle([x0 + 65, rail_y + 52, x1 - 65, rail_y + 82], fill=(20, 32, 48, 220), outline=(*GRID_DIM, 200), width=2)
    rail_lx, rail_rx = cx - 220, cx + 220
    for rx in (rail_lx, rail_rx):
        # I-beam rail profile
        draw.rectangle([rx - 26, rail_y, rx + 26, rail_y + 14], fill=(*MUTED, 230), outline=(*WHITE, 210), width=2)
        draw.rectangle([rx - 10, rail_y + 14, rx + 10, rail_y + 42], fill=(*MUTED, 200))
        draw.rectangle([rx - 30, rail_y + 42, rx + 30, rail_y + 52], fill=(*MUTED, 230))

    # V9 progressive stage-locked steering (Ch 1-2 neutral axle -> Ch 3-4 curve shift -> Ch 5-6 active self-steering!)
    stage = int(data.get("scene_stage", 0))
    if stage in (1, 2):
        shift_x = int(8 * math.sin(phase_t * math.tau) * eased)
    elif stage in (3, 4):
        shift_x = int(38 * _ease_out(min(1.0, phase_t * 1.4)))
    else:
        shift_x = int(38 * math.sin(phase_t * math.tau * 1.35) * eased)
    axle_y = cy + 12

    # Solid rigid steel axle connecting both wheels
    draw.rectangle([rail_lx - 85 + shift_x, axle_y - 16, rail_rx + 85 + shift_x, axle_y + 16], fill=(*SURFACE, 245), outline=(*CYAN, 235), width=3)

    # Left & Right CONICAL tapered wheels (visibly wider inner radius, smaller outer radius!)
    for side, base_rx in ((-1, rail_lx), (1, rail_rx)):
        wx = base_rx + shift_x
        col = AMBER if (side == 1 and shift_x > 8) or (side == -1 and shift_x < -8) else CYAN
        if side == -1:
            # Left wheel: flange on right (inside), cone tapers downward toward outside-left
            pts = [(wx + 52, axle_y - 122), (wx + 36, axle_y - 122), (wx - 58, axle_y - 82), (wx - 58, axle_y + 82), (wx + 36, axle_y + 114), (wx + 52, axle_y + 114)]
        else:
            # Right wheel: flange on left (inside), cone tapers downward toward outside-right
            pts = [(wx - 52, axle_y - 122), (wx - 36, axle_y - 122), (wx + 58, axle_y - 82), (wx + 58, axle_y + 82), (wx - 36, axle_y + 114), (wx - 52, axle_y + 114)]
        draw.polygon(pts, fill=(col[0], col[1], col[2], 62), outline=(*col, 250))
        draw.line(pts + [pts[0]], fill=(*col, 250), width=4)
        # Contact highlight dot on rail top
        draw.ellipse([base_rx - 10, rail_y - 10, base_rx + 10, rail_y + 10], fill=(*col, 255), outline=(*WHITE, 255), width=2)

    # Dynamic radius callouts showing R_OUTER > R_INNER (centered on moving axle cleanly inside wheel gap)
    _draw_centered(draw, "RIGID SOLID AXLE", cx + shift_x, axle_y - 52, mono, (*WHITE, 235))
    lbl_l = "SMALL RADIUS" if shift_x >= 0 else "LARGE RADIUS (FASTER)"
    lbl_r = "LARGE RADIUS (FASTER)" if shift_x >= 0 else "SMALL RADIUS"
    _draw_centered(draw, lbl_l, rail_lx, rail_y + 100, mono, (*(AMBER if shift_x < 0 else CYAN), 245))
    _draw_centered(draw, lbl_r, rail_rx, rail_y + 100, mono, (*(AMBER if shift_x >= 0 else CYAN), 245))

    # Self-steering corrective vector arrow above axle
    if abs(shift_x) > 5:
        _draw_arrow(draw, (cx + shift_x * 2, axle_y - 95), (cx - shift_x * 2, axle_y - 95), (*MINT, 245), width=5, head_len=16)
        _draw_centered(draw, "SELF-STEERING FORCE", cx, axle_y - 130, mono, (*MINT, 250))

    bar_w = (x1 - x0 - 90) // 2
    _draw_meter_bar(draw, x0 + 25, y1 - 125, bar_w, 16, str(data.get("metric_label", "CONE SLOPE")), _roll_number(str(data.get("metric_value", "1 : 20")), anim_t), 0.78 * eased, CYAN)
    _draw_meter_bar(draw, x0 + 65 + bar_w, y1 - 125, bar_w, 16, str(data.get("sub_label", "TURNING SYSTEM")), _roll_number(str(data.get("sub_value", "PURE GEOMETRY")), anim_t), 0.94 * eased, AMBER)


def _mech_airplane_window(
    draw: ImageDraw.ImageDraw,
    box: Tuple[int, int, int, int],
    data: Dict[str, Any],
    anim_t: float,
    phase_t: float,
    accent: Tuple[int, int, int],
) -> None:
    """Curved aircraft fuselage window cutaway: 3 panes, 1.5mm bleed hole, outer crack vs middle shield."""
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) // 2, y0 + 385
    eased = _ease_out(anim_t)
    mono = _font("mono", 20)

    stages = data.get("stages") or ["CABIN AIR", "1.5MM VALVE", "FAIL-SAFE"]
    _draw_stage_strip(draw, x0 + 20, y0 + 14, (x1 - x0) - 40, stages, anim_t, accent)

    stage = int(data.get("scene_stage", 0))
    crack_phase = (stage >= 5) if stage > 0 else (phase_t > 0.52)
    top_y, bot_y = y0 + 145, y1 - 210
    p_outer, p_mid, p_inner = cx - 195, cx, cx + 195

    # Curved aircraft fuselage wall caps top & bottom
    for cap_y in (top_y - 26, bot_y):
        draw.rounded_rectangle([p_outer - 50, cap_y, p_inner + 50, cap_y + 26], radius=8, fill=(28, 42, 62, 235), outline=(*MUTED, 185), width=2)

    # Labels left (OUTSIDE -56C) and right (CABIN 1 ATM)
    draw.text((x0 + 24, cy - 35), "OUTSIDE", font=mono, fill=(*CORAL, 240))
    draw.text((x0 + 24, cy - 8), "-56°C", font=_font("headline", 28), fill=(*CORAL, 255))
    draw.text((x1 - 145, cy - 35), "CABIN", font=mono, fill=(*CYAN, 240))
    draw.text((x1 - 145, cy - 8), "PRESSURE", font=mono, fill=(*WHITE, 220))

    # Pane 1 (Outer thick structural acrylic) — flashes crack lines during fail-safe test!
    o_col = CORAL if crack_phase else AMBER
    draw.rounded_rectangle([p_outer - 22, top_y, p_outer + 22, bot_y], radius=8, fill=(o_col[0], o_col[1], o_col[2], 62), outline=(*o_col, 250), width=4)
    if crack_phase:
        draw.line([(p_outer - 20, cy - 55), (p_outer + 12, cy - 15), (p_outer - 14, cy + 25), (p_outer + 20, cy + 65)], fill=(*WHITE, 250), width=4)
        _draw_centered(draw, "OUTER CRACKED", p_outer, bot_y + 34, mono, (*CORAL, 255))
    else:
        _draw_centered(draw, "OUTER PANE", p_outer, bot_y + 34, mono, (*AMBER, 240))

    # Pane 2 (Middle emergency fail-safe shield WITH glowing 1.5mm bleed hole!)
    m_col = MINT if crack_phase else CYAN
    draw.rounded_rectangle([p_mid - 16, top_y, p_mid + 16, bot_y], radius=6, fill=(m_col[0], m_col[1], m_col[2], 58), outline=(*m_col, 250), width=4)
    hole_y = bot_y - 68
    draw.rectangle([p_mid - 18, hole_y - 9, p_mid + 18, hole_y + 9], fill=(*BG_TOP, 255))
    hr = 16 + int(5 * math.sin(phase_t * math.tau * 3))
    draw.ellipse([p_mid - hr, hole_y - hr, p_mid + hr, hole_y + hr], outline=(*AMBER, 250), width=3)
    _draw_centered(draw, "1.5MM BLEED HOLE", p_mid, bot_y + 34, mono, (*AMBER, 255))

    # Pane 3 (Inner thin passenger scratch guard)
    draw.rounded_rectangle([p_inner - 9, top_y, p_inner + 9, bot_y], radius=4, fill=(*MUTED, 55), outline=(*MUTED, 215), width=2)
    _draw_centered(draw, "SCRATCH GUARD", p_inner, bot_y + 34, mono, (*MUTED, 225))

    # Animated cabin air pressure arrows routing right -> left through bleed hole onto outer pane!
    for k in range(3):
        t_flow = (phase_t * 1.5 + k * 0.33) % 1.0
        fx = p_inner - 24 - t_flow * (p_inner - p_outer - 75)
        fy = hole_y if abs(fx - p_mid) < 60 else (cy - 30 + k * 35)
        _draw_arrow(draw, (fx + 42, fy), (fx, fy), (*CYAN, 235), width=3, head_len=11)

    if crack_phase:
        _draw_centered(draw, "MIDDLE SHIELD HOLDS 100% PRESSURE", cx, top_y - 54, mono, (*MINT, 255))

    bar_w = (x1 - x0 - 90) // 2
    _draw_meter_bar(draw, x0 + 25, y1 - 125, bar_w, 16, str(data.get("metric_label", "BLEED HOLE")), _roll_number(str(data.get("metric_value", "1.5 MM")), anim_t), 0.85 * eased, AMBER)
    _draw_meter_bar(draw, x0 + 65 + bar_w, y1 - 125, bar_w, 16, str(data.get("sub_label", "FAIL-SAFE")), _roll_number(str(data.get("sub_value", "3 PANES")), anim_t), 0.96 * eased, MINT)


def _mech_volcano_eruption(
    draw: ImageDraw.ImageDraw,
    box: Tuple[int, int, int, int],
    data: Dict[str, Any],
    anim_t: float,
    phase_t: float,
    accent: Tuple[int, int, int],
) -> None:
    """Volcanic crater cross-section: 30kg bundle breaks lava crust -> steam chain eruption!"""
    x0, y0, x1, y1 = box
    cx = (x0 + x1) // 2
    eased = _ease_out(anim_t)
    mono = _font("mono", 20)

    stages = data.get("stages") or ["DROP 30KG", "CRUST BREAK", "STEAM BLAST"]
    _draw_stage_strip(draw, x0 + 20, y0 + 14, (x1 - x0) - 40, stages, anim_t, accent)

    base_y = y1 - 175
    rim_y = y0 + 265
    lava_y = rim_y + 110

    # Volcanic cone cutaway slopes (left & right basalt rock walls)
    left_rock = [(x0 + 40, base_y), (cx - 210, rim_y), (cx - 145, rim_y), (cx - 125, base_y)]
    right_rock = [(x1 - 40, base_y), (cx + 210, rim_y), (cx + 145, rim_y), (cx + 125, base_y)]
    draw.polygon(left_rock, fill=(22, 28, 38, 240), outline=(*MUTED, 200))
    draw.polygon(right_rock, fill=(22, 28, 38, 240), outline=(*MUTED, 200))

    # Glowing subterranean magma pool + dark cooled surface crust
    draw.polygon([(cx - 132, lava_y), (cx + 132, lava_y), (cx + 125, base_y), (cx - 125, base_y)], fill=(210, 58, 24, 155), outline=(*CORAL, 245))
    draw.line([(cx - 135, lava_y), (cx + 135, lava_y)], fill=(*AMBER, 255), width=6)

    stage = int(data.get("scene_stage", 0))
    if stage in (1, 2):
        erupt = False
        drop_t = min(0.88, phase_t * 0.95)
    elif stage == 3:
        erupt = False
        drop_t = min(1.0, 0.35 + phase_t * 0.65)
    elif stage == 4:
        erupt = phase_t >= 0.25
        drop_t = min(1.0, phase_t / 0.25)
    elif stage >= 5:
        erupt = True
        drop_t = 1.0
    else:
        erupt = phase_t >= 0.42
        drop_t = min(1.0, phase_t / 0.42)
    if not erupt:
        # Falling 30kg waste bundle dropping toward crust
        by = int(y0 + 125 + drop_t * (lava_y - y0 - 145))
        draw.rounded_rectangle([cx - 24, by - 18, cx + 24, by + 18], radius=6, fill=(*CYAN, 180), outline=(*WHITE, 245), width=3)
        _draw_arrow(draw, (cx, by - 45), (cx, by - 22), (*CYAN, 235), width=3, head_len=10)
        draw.text((cx + 36, by - 12), "30 KG WATER/TRASH", font=mono, fill=(*CYAN, 245))
    else:
        # Instant 1,100C steam flash bubble + violent upward magma chain eruption (V9: zero negative-bt freeze!)
        if stage >= 5:
            bt = min(1.0, 0.22 + phase_t * 0.78)
        elif stage == 4:
            bt = min(1.0, max(0.0, (phase_t - 0.25) / 0.75))
        else:
            bt = min(1.0, max(0.0, (phase_t - 0.42) / 0.58))
        bub_r = int(26 + 62 * _ease_out(bt))
        draw.ellipse([cx - bub_r, lava_y - bub_r // 2, cx + bub_r, lava_y + bub_r], fill=(*WHITE, int(190 * (1.0 - 0.4 * bt))), outline=(*CYAN, 255), width=4)
        # Rising magma plume & projectiles
        for k in range(9):
            ang = -math.pi * 0.5 + (k - 4) * 0.16
            dist = (80 + 195 * _ease_out(bt)) * (0.75 + 0.25 * (k % 3))
            px = cx + math.cos(ang) * dist
            py = lava_y + math.sin(ang) * dist
            col = AMBER if k % 2 == 0 else CORAL
            draw.line([(cx, lava_y - 10), (px, py)], fill=(*col, 225), width=4)
            draw.ellipse([px - 8, py - 8, px + 8, py + 8], fill=(*col, 255))
        _draw_centered(draw, "1,600X STEAM FLASH EXPLOSION", cx, y0 + 115, mono, (*CORAL, 255))

    _draw_centered(draw, "1,100°C MAGMA LAKE", cx, base_y - 42, _font("headline", 28), (*WHITE, 245))

    bar_w = (x1 - x0 - 90) // 2
    _draw_meter_bar(draw, x0 + 25, y1 - 125, bar_w, 16, str(data.get("metric_label", "LAVA TEMP")), _roll_number(str(data.get("metric_value", "1,100 °C")), anim_t), 0.90 * eased, CORAL)
    _draw_meter_bar(draw, x0 + 65 + bar_w, y1 - 125, bar_w, 16, str(data.get("sub_label", "STEAM EXPANSION")), _roll_number(str(data.get("sub_value", "1,600X")), anim_t), (0.95 if erupt else 0.20) * eased, AMBER)


def _mech_bridge_teeth(
    draw: ImageDraw.ImageDraw,
    box: Tuple[int, int, int, int],
    data: Dict[str, Any],
    anim_t: float,
    phase_t: float,
    accent: Tuple[int, int, int],
) -> None:
    """Interlocking steel bridge expansion finger joint closing dynamically as temperature rises."""
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) // 2, y0 + 380
    eased = _ease_out(anim_t)
    mono = _font("mono", 20)

    stages = data.get("stages") or ["HEAT +45°C", "STEEL EXPANDS", "TEETH MESH"]
    _draw_stage_strip(draw, x0 + 20, y0 + 14, (x1 - x0) - 40, stages, anim_t, accent)

    stage = int(data.get("scene_stage", 0))
    if stage == 1:
        heat_t = 0.08 + 0.14 * phase_t
    elif stage >= 5:
        heat_t = 0.85 + 0.14 * math.sin(phase_t * math.pi)
    else:
        heat_t = 0.5 + 0.5 * math.sin(phase_t * math.tau - math.pi * 0.5)
    gap_half = int(68 - 44 * heat_t)
    deck_top, deck_bot = cy - 120, cy + 120
    deck_col = CORAL if heat_t > 0.65 else CYAN

    # Left & Right bridge roadway slabs
    draw.rectangle([x0 + 40, deck_top, cx - gap_half, deck_bot], fill=(22, 34, 52, 235), outline=(*deck_col, 240), width=3)
    draw.rectangle([cx + gap_half, deck_top, x1 - 40, deck_bot], fill=(22, 34, 52, 235), outline=(*deck_col, 240), width=3)

    # Interlocking steel comb/finger teeth meshing smoothly across the expansion gap!
    n_teeth = 6
    tooth_h = (deck_bot - deck_top - 24) // (n_teeth * 2)
    tooth_len = 86
    for i in range(n_teeth):
        ty_l = deck_top + 14 + (i * 2) * tooth_h
        ty_r = deck_top + 14 + (i * 2 + 1) * tooth_h
        # Left slab finger pointing right
        draw.polygon([
            (cx - gap_half, ty_l),
            (cx - gap_half + tooth_len, ty_l + 4),
            (cx - gap_half + tooth_len, ty_l + tooth_h - 4),
            (cx - gap_half, ty_l + tooth_h),
        ], fill=(*AMBER, 195), outline=(*WHITE, 230))
        # Right slab finger pointing left
        draw.polygon([
            (cx + gap_half, ty_r),
            (cx + gap_half - tooth_len, ty_r + 4),
            (cx + gap_half - tooth_len, ty_r + tooth_h - 4),
            (cx + gap_half, ty_r + tooth_h),
        ], fill=(*CYAN, 195), outline=(*WHITE, 230))

    # Expansion force arrows pushing inward
    _draw_arrow(draw, (x0 + 80, cy), (cx - gap_half - 24, cy), (*deck_col, 245), width=5, head_len=15)
    _draw_arrow(draw, (x1 - 80, cy), (cx + gap_half + 24, cy), (*deck_col, 245), width=5, head_len=15)

    temp_c = int(round(-10 + 55 * heat_t))
    status_txt = f"DECK TEMP: {temp_c:+d}°C  //  {'SUMMER EXPANSION' if heat_t > 0.5 else 'WINTER CONTRACTION'}"
    _draw_centered(draw, status_txt, cx, deck_top - 48, mono, (*deck_col, 250))
    _draw_centered(draw, "INTERLOCKING STEEL FINGERS PREVENT BUCKLING", cx, deck_bot + 26, mono, (*MINT, 240))

    bar_w = (x1 - x0 - 90) // 2
    _draw_meter_bar(draw, x0 + 25, y1 - 125, bar_w, 16, str(data.get("metric_label", "LENGTH SWING")), _roll_number(str(data.get("metric_value", "40 CM")), anim_t), 0.30 + 0.65 * heat_t, AMBER)
    _draw_meter_bar(draw, x0 + 65 + bar_w, y1 - 125, bar_w, 16, str(data.get("sub_label", "THERMAL STRESS")), _roll_number(str(data.get("sub_value", "ABSORBED")), anim_t), 0.90 * eased, MINT)


def _mech_nuclear_sub(
    draw: ImageDraw.ImageDraw,
    box: Tuple[int, int, int, int],
    data: Dict[str, Any],
    anim_t: float,
    phase_t: float,
    accent: Tuple[int, int, int],
) -> None:
    """Nuclear submarine CAD profile: 25yr reactor, infinite O2 electrolysis, 90-day food limit."""
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) // 2, y0 + 385
    eased = _ease_out(anim_t)
    mono = _font("mono", 19)

    stages = data.get("stages") or ["FUEL 25 YRS", "O2 INFINITE", "FOOD 90D"]
    _draw_stage_strip(draw, x0 + 20, y0 + 14, (x1 - x0) - 40, stages, anim_t, accent)

    # Teardrop submarine CAD hull outline
    hull_l, hull_r = x0 + 85, x1 - 75
    hull_h = 84
    draw.rounded_rectangle([hull_l, cy - hull_h, hull_r, cy + hull_h], radius=hull_h, fill=(14, 28, 46, 235), outline=(*CYAN, 245), width=4)
    # Conning tower / sail + periscope
    sail_x = cx + 90
    draw.polygon([(sail_x - 52, cy - hull_h), (sail_x - 36, cy - hull_h - 84), (sail_x + 42, cy - hull_h - 84), (sail_x + 56, cy - hull_h)], fill=(18, 34, 54, 245), outline=(*CYAN, 245))
    draw.line([(sail_x + 6, cy - hull_h - 84), (sail_x + 6, cy - hull_h - 122), (sail_x + 28, cy - hull_h - 122)], fill=(*WHITE, 235), width=4)

    # Spinning stern propeller + cavitation bubble wake on left!
    prop_x = hull_l - 12
    blade_h = int(52 * abs(math.cos(phase_t * math.tau * 4.0)) + 16)
    draw.line([(prop_x, cy - blade_h), (prop_x, cy + blade_h)], fill=(*AMBER, 250), width=7)
    for b in range(6):
        bt = (phase_t * 1.8 + b * 0.16) % 1.0
        bx = prop_x - 12 - bt * 58
        by = cy + int(math.sin(b * 2.1 + phase_t * 8) * 26)
        draw.ellipse([bx - 5, by - 5, bx + 5, by + 5], outline=(*CYAN, int(210 * (1.0 - bt))), width=2)

    # 3 Internal CAD Sub-Compartments with V9 chapter spotlighting (Ch 2 Reactor -> Ch 3-4 O2 -> Ch 5-6 Food Alarm!)
    stage = int(data.get("scene_stage", 0))
    hi_reactor = stage in (0, 1, 2)
    hi_o2 = stage in (0, 3, 4)
    hi_food = stage in (0, 5, 6)

    # 1. Reactor Core (left-mid, pulsing cyan)
    rx = cx - 185
    rp = (28 if hi_reactor else 22) + int((7 if hi_reactor else 2) * math.sin(phase_t * math.tau * 3))
    draw.ellipse([rx - rp, cy - rp, rx + rp, cy + rp], fill=(*CYAN, 90 if hi_reactor else 30), outline=(*CYAN, 255 if hi_reactor else 130), width=4 if hi_reactor else 2)
    _draw_centered(draw, "NUCLEAR", rx, cy - 10, _font("mono", 16), (*WHITE, 255 if hi_reactor else 160))
    draw.line([(rx, cy + hull_h), (rx, cy + hull_h + 44)], fill=(*CYAN, 230 if hi_reactor else 110), width=3 if hi_reactor else 2)
    _draw_centered(draw, "25 YR FUEL", rx, cy + hull_h + 50, mono, (*CYAN, 255 if hi_reactor else 140))

    # 2. Seawater Electrolysis (center, mint oxygen bubbles)
    ex = cx - 10
    draw.rounded_rectangle([ex - 54, cy - 38, ex + 54, cy + 38], radius=10, fill=(*MINT, 75 if hi_o2 else 22), outline=(*MINT, 255 if hi_o2 else 120), width=4 if hi_o2 else 2)
    _draw_centered(draw, "H2O -> O2", ex, cy - 10, _font("mono", 17), (*MINT, 255 if hi_o2 else 150))
    draw.line([(ex, cy + hull_h), (ex, cy + hull_h + 44)], fill=(*MINT, 230 if hi_o2 else 110), width=3 if hi_o2 else 2)
    _draw_centered(draw, "UNLIMITED AIR", ex, cy + hull_h + 50, mono, (*MINT, 255 if hi_o2 else 140))

    # 3. Food Storage Bay (front-right, flashing coral bottleneck on climax!)
    fx = cx + 185
    pulse_f = 0.5 + 0.5 * math.sin(phase_t * math.tau * 4.0)
    draw.rounded_rectangle([fx - 64, cy - 42, fx + 64, cy + 42], radius=10, fill=(*CORAL, int((85 + 65 * pulse_f) if hi_food else 25)), outline=(*CORAL, 255 if hi_food else 120), width=5 if hi_food else 2)
    _draw_centered(draw, "FOOD BAY", fx, cy - 12, _font("mono", 17), (*WHITE, 255 if hi_food else 150))
    draw.line([(fx, cy + hull_h), (fx, cy + hull_h + 44)], fill=(*CORAL, 250 if hi_food else 110), width=4 if hi_food else 2)
    _draw_centered(draw, "90-DAY LIMIT!", fx, cy + hull_h + 50, mono, (*CORAL, 255 if hi_food else 140))

    bar_w = (x1 - x0 - 90) // 2
    _draw_meter_bar(draw, x0 + 25, y1 - 125, bar_w, 16, str(data.get("metric_label", "REACTOR LIFE")), _roll_number(str(data.get("metric_value", "25 YEARS")), anim_t), 0.96 * eased, CYAN)
    _draw_meter_bar(draw, x0 + 65 + bar_w, y1 - 125, bar_w, 16, str(data.get("sub_label", "REAL LIMIT")), _roll_number(str(data.get("sub_value", "90 DAYS FOOD")), anim_t), 0.22 * eased, CORAL)


def _mech_diver_oxygen(
    draw: ImageDraw.ImageDraw,
    box: Tuple[int, int, int, int],
    data: Dict[str, Any],
    anim_t: float,
    phase_t: float,
    accent: Tuple[int, int, int],
) -> None:
    """Scuba diver descending past the 6m pure-oxygen toxicity ceiling (1.6 ATM partial pressure)."""
    x0, y0, x1, y1 = box
    cx = (x0 + x1) // 2
    eased = _ease_out(anim_t)
    mono = _font("mono", 20)

    stages = data.get("stages") or ["100% O2 TANK", "6M DEPTH", "1.6 ATM TOXIC"]
    _draw_stage_strip(draw, x0 + 20, y0 + 14, (x1 - x0) - 40, stages, anim_t, accent)

    top_y, bot_y = y0 + 125, y1 - 185
    # Left calibrated depth gauge (0m -> 6m RED LINE -> 20m)
    ax = x0 + 110
    draw.line([(ax, top_y), (ax, bot_y)], fill=(*CYAN, 210), width=3)
    toxic_y = top_y + int((bot_y - top_y) * 0.44)
    _draw_dashed_line(draw, (ax - 18, toxic_y), (x1 - 45, toxic_y), (*CORAL, 235), width=3, dash=14, gap=8)
    draw.text((ax + 20, top_y - 10), "0 M  (1.0 ATM · SAFE)", font=mono, fill=(*MINT, 240))
    draw.text((x1 - 310, toxic_y - 32), "6 M  PURE O2 TOXIC LIMIT", font=mono, fill=(*CORAL, 255))
    draw.text((ax + 20, bot_y - 12), "20 M (3.0 ATM · SEIZURE)", font=mono, fill=(*CORAL, 230))

    # Animated scuba diver wireframe descending smoothly by chapter stage (Ch 2 safe -> Ch 4 crosses 6m -> Ch 5-6 toxic!)
    stage = int(data.get("scene_stage", 0))
    if stage in (1, 2):
        depth_frac = 0.12 + 0.20 * phase_t
    elif stage == 3:
        depth_frac = 0.28 + 0.20 * phase_t
    elif stage == 4:
        depth_frac = 0.42 + 0.30 * phase_t
    elif stage >= 5:
        depth_frac = 0.72 + 0.22 * phase_t
    else:
        depth_frac = eased
    dy = int(top_y + 52 + (bot_y - top_y - 115) * max(0.0, min(1.0, depth_frac)))
    dx = cx + 30
    danger = dy >= toxic_y
    d_col = CORAL if danger else CYAN

    # Helmet / mask
    draw.ellipse([dx + 68, dy - 26, dx + 114, dy + 20], fill=(*SURFACE, 245), outline=(*d_col, 250), width=4)
    # Torso & pressurized O2 tank on back
    draw.rounded_rectangle([dx - 54, dy - 18, dx + 68, dy + 24], radius=16, fill=(d_col[0], d_col[1], d_col[2], 65), outline=(*d_col, 250), width=3)
    draw.rounded_rectangle([dx - 38, dy - 42, dx + 42, dy - 20], radius=10, fill=(*AMBER, 165), outline=(*WHITE, 235), width=2)
    draw.text((dx - 24, dy - 40), "100% O2", font=_font("mono", 15), fill=(*BG_TOP, 255))
    # Fins
    draw.polygon([(dx - 54, dy - 8), (dx - 118, dy - 24), (dx - 118, dy - 2)], fill=(*d_col, 160))
    draw.polygon([(dx - 54, dy + 12), (dx - 118, dy + 4), (dx - 118, dy + 28)], fill=(*d_col, 160))

    # Exhaled bubbles rising smoothly from regulator
    for b in range(5):
        bt = (phase_t * 1.6 + b * 0.2) % 1.0
        bx = dx + 108 + int(math.sin(bt * 8 + b) * 14)
        by = dy - 28 - bt * 110
        if by > top_y:
            draw.ellipse([bx - 6, by - 6, bx + 6, by + 6], outline=(*CYAN, int(230 * (1.0 - bt))), width=2)

    if danger:
        _draw_dashed_ellipse(draw, dx + 91, dy - 3, 44, 44, (*CORAL, 240), width=3, segments=16, phase=phase_t)

    bar_w = (x1 - x0 - 90) // 2
    _draw_meter_bar(draw, x0 + 25, y1 - 125, bar_w, 16, str(data.get("metric_label", "O2 PARTIAL PRESSURE")), _roll_number(str(data.get("metric_value", "1.6 ATM")), anim_t), (0.94 if danger else 0.45) * eased, CORAL if danger else CYAN)
    _draw_meter_bar(draw, x0 + 65 + bar_w, y1 - 125, bar_w, 16, str(data.get("sub_label", "SAFE CEILING")), _roll_number(str(data.get("sub_value", "6 METERS")), anim_t), 0.65 * eased, AMBER)


def _mech_cargo_ship(
    draw: ImageDraw.ImageDraw,
    box: Tuple[int, int, int, int],
    data: Dict[str, Any],
    anim_t: float,
    phase_t: float,
    accent: Tuple[int, int, int],
) -> None:
    """250,000-ton steel ship cross-section in waves showing hollow air cavity vs upward buoyancy."""
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) // 2, y0 + 395
    eased = _ease_out(anim_t)
    mono = _font("mono", 20)

    stages = data.get("stages") or ["250K TONS", "HOLLOW AIR", "BUOYANCY"]
    _draw_stage_strip(draw, x0 + 20, y0 + 14, (x1 - x0) - 40, stages, anim_t, accent)

    water_y = cy + 16
    bob = int(6 * math.sin(phase_t * math.tau * 1.5))

    # Animated ocean surface waves & submerged translucent cyan water zone
    draw.rectangle([x0 + 30, water_y, x1 - 30, y1 - 170], fill=(10, 48, 72, 130))
    wave_pts = [(wx, water_y + int(7 * math.sin((wx - x0) * 0.025 + phase_t * math.tau * 2))) for wx in range(x0 + 30, x1 - 24, 16)]
    draw.line(wave_pts, fill=(*CYAN, 240), width=4)

    # Massive steel V-hull cross-section with visible HOLLOW AIR CAVITY inside!
    hull_pts = [
        (cx - 210, cy - 35 + bob),
        (cx + 210, cy - 35 + bob),
        (cx + 175, cy + 125 + bob),
        (cx - 175, cy + 125 + bob),
    ]
    draw.polygon(hull_pts, fill=(22, 34, 52, 245), outline=(*WHITE, 245))
    draw.line(hull_pts + [hull_pts[0]], fill=(*WHITE, 245), width=4)
    # Inner hollow air chamber (dotted cyan zone — explains Archimedes low average density!)
    inner_pts = [
        (cx - 178, cy - 12 + bob),
        (cx + 178, cy - 12 + bob),
        (cx + 148, cy + 102 + bob),
        (cx - 148, cy + 102 + bob),
    ]
    stage = int(data.get("scene_stage", 0))
    # Inner hollow air chamber glows brighter on Ch 3-6 as buoyancy physics is revealed!
    air_alpha = 20 if stage in (1, 2) else int(48 + 26 * (0.5 + 0.5 * math.sin(phase_t * math.tau * 2.5)))
    draw.polygon(inner_pts, fill=(*CYAN, air_alpha), outline=(*CYAN, 235 if stage >= 3 else 130))
    _draw_centered(draw, "85% HOLLOW AIR CAVITY", cx, cy + 32 + bob, _font("headline", 28), (*CYAN, 255 if stage >= 3 else 160))

    # Stacked colorful shipping containers on top deck
    cols_c = [CORAL, AMBER, MINT, CYAN]
    for row in range(3):
        for c_i in range(6):
            bx = cx - 186 + c_i * 62
            by = cy - 35 + bob - (row + 1) * 34
            cc = cols_c[(row + c_i) % len(cols_c)]
            draw.rectangle([bx + 2, by + 2, bx + 58, by + 32], fill=(cc[0], cc[1], cc[2], 145), outline=(*cc, 250), width=2)

    # Downward Gravity Force arrow vs 4 huge Upward Buoyancy Force arrows!
    _draw_arrow(draw, (cx, y0 + 115), (cx, cy - 146 + bob), (*CORAL, 250), width=6, head_len=16)
    _draw_centered(draw, "GRAVITY: 250,000 T", cx, y0 + 88, mono, (*CORAL, 255))
    for ux in (cx - 140, cx - 48, cx + 48, cx + 140):
        _draw_arrow(draw, (ux, y1 - 180), (ux, cy + 138 + bob), (*MINT, 245), width=5, head_len=15)
    _draw_centered(draw, "UPWARD DISPLACED WATER BUOYANCY", cx, y1 - 172, mono, (*MINT, 255))

    bar_w = (x1 - x0 - 90) // 2
    _draw_meter_bar(draw, x0 + 25, y1 - 125, bar_w, 16, str(data.get("metric_label", "STEEL DENSITY")), _roll_number(str(data.get("metric_value", "7.8 G/CM3")), anim_t), 0.92 * eased, CORAL)
    _draw_meter_bar(draw, x0 + 65 + bar_w, y1 - 125, bar_w, 16, str(data.get("sub_label", "SHIP AVG DENSITY")), _roll_number(str(data.get("sub_value", "0.5 G/CM3")), anim_t), 0.34 * eased, MINT)


def _mech_spacesuit_layers(
    draw: ImageDraw.ImageDraw,
    box: Tuple[int, int, int, int],
    data: Dict[str, Any],
    anim_t: float,
    phase_t: float,
    accent: Tuple[int, int, int],
) -> None:
    """Astronaut helmet & torso in vacuum + magnified 14-layer pressure restraint weave."""
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) // 2, y0 + 385
    eased = _ease_out(anim_t)
    mono = _font("mono", 20)

    stages = data.get("stages") or ["0.0 ATM VACUUM", "0.3 ATM INSIDE", "MESH LOCK"]
    _draw_stage_strip(draw, x0 + 20, y0 + 14, (x1 - x0) - 40, stages, anim_t, accent)

    # Left: Astronaut helmet & torso CAD wireframe silhouette
    ax = x0 + 235
    # Helmet dome + reflective gold visor
    draw.ellipse([ax - 74, cy - 175, ax + 74, cy - 27], fill=(16, 28, 44, 240), outline=(*WHITE, 245), width=4)
    draw.ellipse([ax - 52, cy - 148, ax + 52, cy - 58], fill=(*AMBER, 130), outline=(*AMBER, 255), width=3)
    # Torso hard upper shell
    draw.rounded_rectangle([ax - 95, cy - 24, ax + 95, cy + 168], radius=38, fill=(18, 32, 50, 235), outline=(*CYAN, 245), width=4)
    # Chest DCM control module
    draw.rounded_rectangle([ax - 44, cy + 16, ax + 44, cy + 84], radius=10, fill=(*SURFACE, 255), outline=(*AMBER, 225), width=2)
    _draw_centered(draw, "0.3 ATM", ax, cy + 40, _font("mono", 18), (*AMBER, 255))

    stage = int(data.get("scene_stage", 0))
    # Outward pressure arrows swell in Ch 2-3 before Dacron mesh locks shape in Ch 4-6!
    arrow_push = (18 if stage in (1, 2, 3) else 6)
    for ang_d in (-150, 150, -30, 30):
        ang = math.radians(ang_d)
        r0 = 104
        r1 = 132 + int(arrow_push * math.sin(phase_t * math.tau * 2.5))
        _draw_arrow(draw, (ax + math.cos(ang) * r0, cy + 60 + math.sin(ang) * r0), (ax + math.cos(ang) * r1, cy + 60 + math.sin(ang) * r1), (*(CORAL if stage <= 3 else MINT), 235), width=4, head_len=12)

    # Right: Magnified 14-layer cross-section lens showing restraint mesh!
    lx = x1 - 245
    lr = 165
    _draw_dashed_line(draw, (ax + 78, cy + 10), (lx - lr, cy), (*CYAN, 210), width=3, dash=10, gap=6)
    draw.ellipse([lx - lr, cy - lr, lx + lr, cy + lr], fill=(*SURFACE, 245), outline=(*CYAN, 250), width=4)

    # 4 nested curved pressure/restraint arcs inside lens
    layer_specs = [
        ("URETHANE BLADDER", AMBER, 44),
        ("DACRON RESTRAINT", MINT, 82),
        ("THERMAL FOIL x7", CYAN, 118),
        ("KEVLAR OUTER", WHITE, 148),
    ]
    for lname, lcol, rad in layer_specs:
        draw.arc([lx - rad, cy - rad, lx + rad, cy + rad], start=205, end=335, fill=(*lcol, 245), width=8)
    _draw_centered(draw, "14 LAYERS", lx, cy + 32, _font("headline", 38), (*WHITE, 255))
    _draw_centered(draw, "RESTRAINT MESH", lx, cy + 82, mono, (*MINT, 250))

    bar_w = (x1 - x0 - 90) // 2
    _draw_meter_bar(draw, x0 + 25, y1 - 125, bar_w, 16, str(data.get("metric_label", "SUIT LAYERS")), _roll_number(str(data.get("metric_value", "14 LAYERS")), anim_t), 0.92 * eased, CYAN)
    _draw_meter_bar(draw, x0 + 65 + bar_w, y1 - 125, bar_w, 16, str(data.get("sub_label", "SUIT PRESSURE")), _roll_number(str(data.get("sub_value", "0.3 ATM")), anim_t), 0.72 * eased, MINT)


def _mech_dam_arch(
    draw: ImageDraw.ImageDraw,
    box: Tuple[int, int, int, int],
    data: Dict[str, Any],
    anim_t: float,
    phase_t: float,
    accent: Tuple[int, int, int],
) -> None:
    """Top-down arch dam CAD wedged between canyon walls: reservoir thrust routes into bedrock."""
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) // 2, y0 + 405
    eased = _ease_out(anim_t)
    mono = _font("mono", 20)

    stages = data.get("stages") or ["22 ATM THRUST", "ARCH CURVE", "ROCK LOCK"]
    _draw_stage_strip(draw, x0 + 20, y0 + 14, (x1 - x0) - 40, stages, anim_t, accent)

    stage = int(data.get("scene_stage", 0))
    # Left & Right solid granite canyon walls
    wall_l = [(x0 + 30, y0 + 115), (x0 + 175, y0 + 150), (x0 + 190, y1 - 185), (x0 + 30, y1 - 165)]
    wall_r = [(x1 - 30, y0 + 115), (x1 - 175, y0 + 150), (x1 - 190, y1 - 185), (x1 - 30, y1 - 165)]
    draw.polygon(wall_l, fill=(26, 36, 52, 235), outline=(*MUTED, 210))
    draw.polygon(wall_r, fill=(26, 36, 52, 235), outline=(*MUTED, 210))
    _draw_centered(draw, "GRANITE", x0 + 102, cy + 5, _font("mono", 17), (*MUTED, 235))
    _draw_centered(draw, "GRANITE", x1 - 102, cy + 5, _font("mono", 17), (*MUTED, 235))

    # Reservoir water body pressing down from top toward convex arch
    draw.rectangle([x0 + 182, y0 + 125, x1 - 182, cy - 18], fill=(12, 56, 86, 130))
    _draw_centered(draw, "RESERVOIR (22 ATM BASE)", cx, y0 + 155, mono, (*CYAN, 245))

    # Curved concrete arch bowing UPSTREAM toward the water!
    arch_rect_outer = [x0 + 145, cy - 82, x1 - 145, cy + 275]
    arch_rect_inner = [x0 + 175, cy - 34, x1 - 175, cy + 315]
    draw.arc(arch_rect_outer, start=205, end=335, fill=(*WHITE, 245), width=26)
    draw.arc(arch_rect_inner, start=208, end=332, fill=(*AMBER, 225), width=6)

    # Animated water thrust arrows pushing down -> redirected sideways into rock abutments!
    pulse_off = int(14 * ((phase_t * 2.2) % 1.0))
    for ax in (cx - 110, cx, cx + 110):
        _draw_arrow(draw, (ax, y0 + 195 + pulse_off), (ax, cy - 92 + pulse_off), (*CORAL, 245), width=5, head_len=14)

    show_compression = (stage >= 3) if stage > 0 else (phase_t > 0.35)
    if show_compression:
        for side in (-1, 1):
            # Curved compression path along arch wings into solid rock!
            p_start = (cx + side * 42, cy - 66)
            p_mid = (cx + side * 165, cy - 28)
            p_wall = (cx + side * 245, cy + 20)
            _draw_arrow(draw, p_start, p_mid, (*MINT, 250), width=5, head_len=14)
            _draw_arrow(draw, p_mid, p_wall, (*MINT, 250), width=5, head_len=14)
        _draw_centered(draw, "COMPRESSION SQUEEZE INTO CANYON ROCK", cx, cy + 92, mono, (*MINT, 250))
    else:
        _draw_centered(draw, "200M THICK BASE VS 14M CREST", cx, cy + 92, mono, (*AMBER, 245))

    bar_w = (x1 - x0 - 90) // 2
    _draw_meter_bar(draw, x0 + 25, y1 - 125, bar_w, 16, str(data.get("metric_label", "BASE THICKNESS")), _roll_number(str(data.get("metric_value", "200 METERS")), anim_t), 0.94 * eased, AMBER)
    _draw_meter_bar(draw, x0 + 65 + bar_w, y1 - 125, bar_w, 16, str(data.get("sub_label", "CREST WIDTH")), _roll_number(str(data.get("sub_value", "14 METERS")), anim_t), 0.25 * eased, CYAN)


def _mech_bulletproof_glass(
    draw: ImageDraw.ImageDraw,
    box: Tuple[int, int, int, int],
    data: Dict[str, Any],
    anim_t: float,
    phase_t: float,
    accent: Tuple[int, int, int],
) -> None:
    """Multi-layer glass + polycarbonate laminate absorbing 850 m/s round via radial energy cone."""
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) // 2, y0 + 385
    eased = _ease_out(anim_t)
    mono = _font("mono", 19)

    stages = data.get("stages") or ["850 M/S IMPACT", "GLASS SHATTERS", "PLASTIC CATCH"]
    _draw_stage_strip(draw, x0 + 20, y0 + 14, (x1 - x0) - 40, stages, anim_t, accent)

    top_y, bot_y = y0 + 135, y1 - 210
    # 4 vertical laminated layers: Outer Glass -> Urethane Bond -> Polycarbonate Core -> Spall Shield
    layers_cfg = [
        (cx - 145, 34, "GLASS", CORAL, 55),
        (cx - 65, 20, "BOND", AMBER, 48),
        (cx + 35, 68, "PLASTIC", CYAN, 70),
        (cx + 145, 26, "SHIELD", MINT, 55),
    ]
    stage = int(data.get("scene_stage", 0))
    if stage in (1, 2):
        impact_t = 0.0
        fly_t = min(0.95, phase_t * 1.1)
    elif stage >= 3:
        impact_t = _ease_out(min(1.0, (phase_t + (0.25 if stage >= 5 else 0.0))))
        fly_t = 1.0
    else:
        fly_t = min(1.0, phase_t / 0.35)
        impact_t = _ease_out(max(0.0, (phase_t - 0.35) / 0.65))

    for lx, lw, lbl, col, alpha in layers_cfg:
        draw.rounded_rectangle([lx - lw // 2, top_y, lx + lw // 2, bot_y], radius=6, fill=(col[0], col[1], col[2], alpha), outline=(*col, 245), width=3)
        _draw_centered(draw, lbl, lx, bot_y + 28, _font("mono", 17), (*col, 240))

    # Incoming projectile -> blunts on outer glass & pushes flexible polycarbonate bow!
    outer_x = cx - 162
    if fly_t < 1.0:
        bx = int(x0 + 42 + fly_t * (outer_x - (x0 + 42)))
        draw.polygon([(bx - 36, cy - 8), (bx - 8, cy - 8), (bx + 12, cy), (bx - 8, cy + 8), (bx - 36, cy + 8)], fill=(*AMBER, 255), outline=(*WHITE, 250))
        _draw_dashed_line(draw, (x0 + 32, cy), (bx - 42, cy), (*CORAL, 190), width=2, dash=8, gap=6)
    else:
        # Shatter crack web in outer glass + radial kinetic dispersion cone into polycarbonate!
        for ang_d in (-52, -26, 0, 26, 52):
            ang = math.radians(ang_d)
            cone_len = 65 + int(155 * impact_t)
            px = outer_x + 18 + math.cos(ang) * cone_len
            py = cy + math.sin(ang) * cone_len * 0.85
            _draw_arrow(draw, (outer_x + 14, cy), (px, py), (*CYAN, 235), width=3, head_len=10)
        # Flattened mushroomed slug stopped inside polycarbonate!
        slug_x = int(outer_x + 36 + 64 * impact_t)
        draw.ellipse([slug_x - 10, cy - 16, slug_x + 12, cy + 16], fill=(*AMBER, 255), outline=(*WHITE, 255), width=2)
        _draw_centered(draw, "ENERGY SPREAD OVER 14X AREA", cx, top_y - 38, mono, (*MINT, 255))

    bar_w = (x1 - x0 - 90) // 2
    _draw_meter_bar(draw, x0 + 25, y1 - 125, bar_w, 16, str(data.get("metric_label", "BULLET SPEED")), _roll_number(str(data.get("metric_value", "850 M/S")), anim_t), 0.90 * eased, CORAL)
    _draw_meter_bar(draw, x0 + 65 + bar_w, y1 - 125, bar_w, 16, str(data.get("sub_label", "POLYCARBONATE")), _roll_number(str(data.get("sub_value", "FLEX ABSORB")), anim_t), (0.96 if fly_t >= 1.0 else 0.45) * eased, MINT)


def _mech_helicopter_autorotation(
    draw: ImageDraw.ImageDraw,
    box: Tuple[int, int, int, int],
    data: Dict[str, Any],
    anim_t: float,
    phase_t: float,
    accent: Tuple[int, int, int],
) -> None:
    """Helicopter autorotation: engine off, freewheel clutch decouples, rising air spins rotor."""
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) // 2, y0 + 385
    eased = _ease_out(anim_t)
    mono = _font("mono", 20)

    stages = data.get("stages") or ["ENGINE OFF", "CLUTCH FREE", "AIR SPINS ROTOR"]
    _draw_stage_strip(draw, x0 + 20, y0 + 14, (x1 - x0) - 40, stages, anim_t, accent)

    stage = int(data.get("scene_stage", 0))
    flare = (stage >= 5) if stage > 0 else (phase_t > 0.65)
    bob_y = int(18 * (1.0 - phase_t)) if flare else int(10 * math.sin(phase_t * math.tau))
    hy = cy - 10 + bob_y

    # Upward rushing airflow arrows spinning the rotor blades from below!
    for idx_a, ax in enumerate((cx - 210, cx - 105, cx + 105, cx + 210)):
        flow_t = (phase_t * 2.0 + idx_a * 0.25) % 1.0
        ay0 = y1 - 185 - int(flow_t * 90)
        ay1 = ay0 - 110
        _draw_arrow(draw, (ax, ay0), (ax, ay1), (*(MINT if flare else CYAN), 235), width=4, head_len=14)
    _draw_centered(draw, "RISING AIRFLOW SPINS BLADES", cx, y1 - 178, mono, (*(MINT if flare else CYAN), 250))

    # Helicopter fuselage CAD profile + tail boom + skids
    draw.rounded_rectangle([cx - 105, hy - 35, cx + 125, hy + 68], radius=46, fill=(18, 32, 50, 240), outline=(*CYAN, 245), width=4)
    # Cockpit bubble
    draw.arc([cx - 100, hy - 30, cx - 15, hy + 48], start=105, end=270, fill=(*AMBER, 240), width=4)
    # Tail boom & rotor
    draw.polygon([(cx + 122, hy - 8), (cx + 285, hy - 22), (cx + 285, hy - 6), (cx + 122, hy + 18)], fill=(18, 32, 50, 235), outline=(*CYAN, 235))
    draw.ellipse([cx + 272, hy - 36, cx + 302, hy - 6], outline=(*MUTED, 220), width=3)
    # Landing skids
    draw.line([(cx - 75, hy + 88), (cx + 95, hy + 88)], fill=(*WHITE, 235), width=5)
    draw.line([(cx - 45, hy + 68), (cx - 55, hy + 88)], fill=(*WHITE, 215), width=4)
    draw.line([(cx + 55, hy + 68), (cx + 65, hy + 88)], fill=(*WHITE, 215), width=4)

    # Dead engine core vs decoupled freewheeling rotor mast
    draw.rounded_rectangle([cx - 32, hy - 58, cx + 58, hy - 32], radius=6, fill=(*CORAL, 140), outline=(*CORAL, 250), width=2)
    _draw_centered(draw, "0 RPM ENG", cx + 13, hy - 53, _font("mono", 14), (*WHITE, 250))

    # Spinning overhead rotor disc
    mast_y = hy - 86
    draw.line([(cx + 10, hy - 58), (cx + 10, mast_y)], fill=(*MINT, 250), width=6)
    blade_span = int(265 * (0.45 + 0.55 * abs(math.cos(phase_t * math.tau * 5.0))))
    draw.line([(cx + 10 - blade_span, mast_y), (cx + 10 + blade_span, mast_y)], fill=(*MINT, 255), width=7)
    _draw_dashed_ellipse(draw, cx + 10, mast_y, 265, 22, (*MINT, 195), width=2, segments=20, phase=phase_t * 2.5)
    _draw_centered(draw, "AUTOROTATION FLARE: SAFE LANDING" if flare else "FREEWHEEL CLUTCH DECOUPLED", cx, y0 + 105, mono, (*(MINT if flare else AMBER), 250))

    bar_w = (x1 - x0 - 90) // 2
    _draw_meter_bar(draw, x0 + 25, y1 - 125, bar_w, 16, str(data.get("metric_label", "ENGINE POWER")), _roll_number(str(data.get("metric_value", "0% FUEL")), anim_t), 0.08 * eased, CORAL)
    _draw_meter_bar(draw, x0 + 65 + bar_w, y1 - 125, bar_w, 16, str(data.get("sub_label", "ROTOR LIFT")), _roll_number(str(data.get("sub_value", "100% STORED")), anim_t), 0.94 * eased, MINT)


def _mech_golf_dimples(
    draw: ImageDraw.ImageDraw,
    box: Tuple[int, int, int, int],
    data: Dict[str, Any],
    anim_t: float,
    phase_t: float,
    accent: Tuple[int, int, int],
) -> None:
    """Split airflow comparison: smooth ball (early separation, 2x drag wake) vs 336 dimples (2x distance)."""
    x0, y0, x1, y1 = box
    cx = (x0 + x1) // 2
    eased = _ease_out(anim_t)
    mono = _font("mono", 19)

    stages = data.get("stages") or ["SMOOTH = 2X DRAG", "336 DIMPLES", "2X CARRY"]
    _draw_stage_strip(draw, x0 + 20, y0 + 14, (x1 - x0) - 40, stages, anim_t, accent)

    top_cy = y0 + 235
    bot_cy = y0 + 490
    bx = x0 + 230
    r = 66

    # Divider hairline
    draw.line([(x0 + 40, (top_cy + bot_cy) // 2 + 8), (x1 - 40, (top_cy + bot_cy) // 2 + 8)], fill=(*GRID_DIM, 210), width=2)

    # TOP: Smooth sphere -> early flow separation + giant turbulent drag wake!
    draw.ellipse([bx - r, top_cy - r, bx + r, top_cy + r], fill=(22, 34, 52, 235), outline=(*CORAL, 245), width=4)
    _draw_centered(draw, "SMOOTH", bx, top_cy - 10, mono, (*CORAL, 250))
    for s_side in (-1, 1):
        pts_sep = [
            (bx - 125, top_cy + s_side * 22),
            (bx - 60, top_cy + s_side * 54),
            (bx - 5, top_cy + s_side * 84),
            (bx + 145, top_cy + s_side * 100),
        ]
        draw.line(pts_sep, fill=(*CORAL, 235), width=4)
    # Swirling low-pressure wake vortices behind smooth ball (placed cleanly below label)
    for k in range(4):
        vt = (phase_t * 2.0 + k * 0.25) % 1.0
        vx = bx + r + 34 + int(vt * 165)
        vy = top_cy + 26 + int(math.sin(k * 2.0 + vt * 8.0) * 32)
        draw.ellipse([vx - 14, vy - 14, vx + 14, vy + 14], outline=(*CORAL, int(230 * (1.0 - vt))), width=3)
    draw.text((bx + r + 32, top_cy - 76), "GIANT LOW-PRESSURE WAKE", font=mono, fill=(*CORAL, 250))

    # BOTTOM: 336 Dimples -> boundary layer clings tightly, tiny wake, 2x distance!
    draw.ellipse([bx - r, bot_cy - r, bx + r, bot_cy + r], fill=(16, 36, 52, 240), outline=(*MINT, 250), width=4)
    for dy_o in (-34, 0, 34):
        for dx_o in (-34, 0, 34):
            if dx_o * dx_o + dy_o * dy_o <= (r - 18) ** 2:
                draw.ellipse([bx + dx_o - 7, bot_cy + dy_o - 7, bx + dx_o + 7, bot_cy + dy_o + 7], outline=(*CYAN, 210), width=2)
    for s_side in (-1, 1):
        pts_cling = [
            (bx - 135, bot_cy + s_side * 22),
            (bx - 60, bot_cy + s_side * 66),
            (bx + 42, bot_cy + s_side * 58),
            (bx + 130, bot_cy + s_side * 24),
            (bx + 240, bot_cy + s_side * 22),
        ]
        draw.line(pts_cling, fill=(*MINT, 245), width=4)
    _draw_arrow(draw, (bx + r + 28, bot_cy), (bx + r + 150, bot_cy), (*MINT, 250), width=5, head_len=14)
    draw.text((bx + r + 164, bot_cy - 12), "50% LESS DRAG!", font=mono, fill=(*MINT, 255))

    bar_w = (x1 - x0 - 90) // 2
    _draw_meter_bar(draw, x0 + 25, y1 - 125, bar_w, 16, str(data.get("metric_label", "SMOOTH CARRY")), _roll_number(str(data.get("metric_value", "130 YARDS")), anim_t), 0.48 * eased, CORAL)
    _draw_meter_bar(draw, x0 + 65 + bar_w, y1 - 125, bar_w, 16, str(data.get("sub_label", "336 DIMPLES")), _roll_number(str(data.get("sub_value", "260+ YARDS")), anim_t), 0.96 * eased, MINT)


def _mech_crumple_zone(
    draw: ImageDraw.ImageDraw,
    box: Tuple[int, int, int, int],
    data: Dict[str, Any],
    anim_t: float,
    phase_t: float,
    accent: Tuple[int, int, int],
) -> None:
    """Side-profile car chassis impact: accordion crumple rail stretches collision time 0.02s -> 0.12s (-80% G)."""
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) // 2, y0 + 365
    eased = _ease_out(anim_t)
    mono = _font("mono", 19)

    stages = data.get("stages") or ["60 KM/H HIT", "METAL FOLDS 6X", "CAGE INTACT"]
    _draw_stage_strip(draw, x0 + 20, y0 + 14, (x1 - x0) - 40, stages, anim_t, accent)

    stage = int(data.get("scene_stage", 0))
    if stage in (1, 2):
        crush = 0.08 * phase_t
    elif stage in (3, 4):
        crush = _ease_out(phase_t) * 0.68
    elif stage >= 5:
        crush = 0.68 + 0.25 * _ease_out(phase_t)
    else:
        crush = _ease_out(phase_t) * 0.88

    # Solid concrete crash barrier on right
    wall_x = x1 - 115
    draw.rectangle([wall_x, cy - 145, wall_x + 48, cy + 95], fill=(32, 42, 56, 245), outline=(*CORAL, 245), width=4)
    _draw_centered(draw, "BARRIER", wall_x + 24, cy - 172, _font("mono", 16), (*CORAL, 240))

    # Rigid steel passenger safety cell (NEVER crushes!)
    cage_r = wall_x - int(195 - 105 * crush)
    cage_l = cage_r - 230
    draw.polygon([(cage_l, cy + 55), (cage_l + 32, cy - 75), (cage_r - 45, cy - 75), (cage_r, cy + 55)], fill=(16, 42, 44, 235), outline=(*MINT, 255))
    draw.line([(cage_l, cy + 55), (cage_l + 32, cy - 75), (cage_r - 45, cy - 75), (cage_r, cy + 55), (cage_l, cy + 55)], fill=(*MINT, 255), width=4)
    _draw_centered(draw, "RIGID SAFETY CAGE", (cage_l + cage_r) // 2, cy - 18, mono, (*MINT, 255))

    # Accordion front crumple zone rails compressing smoothly against barrier!
    n_folds = 5
    zone_len = max(38, wall_x - cage_r)
    step_x = zone_len / n_folds
    pts_top = [(cage_r, cy - 16)]
    pts_bot = [(cage_r, cy + 44)]
    for i in range(1, n_folds + 1):
        fx = cage_r + i * step_x
        zig = (12 + int(22 * crush)) * (1 if i % 2 == 1 else -1)
        pts_top.append((fx, cy - 16 + zig * 0.5))
        pts_bot.append((fx, cy + 44 - zig * 0.5))
    z_col = CORAL if crush > 0.5 else AMBER
    draw.line(pts_top, fill=(*z_col, 250), width=5)
    draw.line(pts_bot, fill=(*z_col, 250), width=5)

    # Wheels
    for wx in (cage_l + 55, cage_r - 20):
        draw.ellipse([wx - 32, cy + 32, wx + 32, cy + 96], fill=(*SURFACE, 250), outline=(*WHITE, 235), width=4)

    _draw_centered(draw, "STOPPING TIME STRETCHED 0.02S -> 0.12S (-80% G-FORCE)", cx, cy + 132, mono, (*AMBER, 250))

    bar_w = (x1 - x0 - 90) // 2
    _draw_meter_bar(draw, x0 + 25, y1 - 125, bar_w, 16, str(data.get("metric_label", "RIGID FRAME")), _roll_number(str(data.get("metric_value", "85 G SPIKE")), anim_t), 0.92 * eased, CORAL)
    _draw_meter_bar(draw, x0 + 65 + bar_w, y1 - 125, bar_w, 16, str(data.get("sub_label", "CRUMPLE ZONE")), _roll_number(str(data.get("sub_value", "17 G SAFE")), anim_t), 0.26 * eased, MINT)


def _mech_siphon_trap(
    draw: ImageDraw.ImageDraw,
    box: Tuple[int, int, int, int],
    data: Dict[str, Any],
    anim_t: float,
    phase_t: float,
    accent: Tuple[int, int, int],
) -> None:
    """Translucent S-bend trap cutaway: 5cm water plug blocks sewer gas, flush triggers gravity siphon."""
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) // 2, y0 + 385
    eased = _ease_out(anim_t)
    mono = _font("mono", 19)

    stages = data.get("stages") or ["5CM WATER LOCK", "SEWER BLOCKED", "SIPHON PULL"]
    _draw_stage_strip(draw, x0 + 20, y0 + 14, (x1 - x0) - 40, stages, anim_t, accent)

    stage = int(data.get("scene_stage", 0))
    siphon_active = (stage >= 4) if stage > 0 else (phase_t > 0.45)

    # S-bend pipe centerline from Bowl (left) -> U-valley -> Crest -> Vertical Sewer Drop (right)
    pipe_pts = [
        (x0 + 145, cy - 110),
        (x0 + 145, cy + 55),
        (cx - 55, cy + 120),
        (cx + 55, cy - 38),
        (cx + 165, cy - 38),
        (cx + 185, cy + 165),
    ]
    # Outer glass pipe wall + inner dark bore
    draw.line(pipe_pts, fill=(*WHITE, 235), width=66, joint="curve")
    draw.line(pipe_pts, fill=(14, 24, 38, 255), width=52, joint="curve")

    # Permanent 5cm cyan water airlock filling the U-valley (or roaring over the crest during flush!)
    if not siphon_active:
        seal_pts = [
            (x0 + 145, cy + 20),
            (x0 + 145, cy + 55),
            (cx - 55, cy + 120),
            (cx + 18, cy + 24),
        ]
        draw.line(seal_pts, fill=(*CYAN, 215), width=46, joint="curve")
        # Rising coral sewer gas bubbles stopped dead by the water seal!
        for g in range(3):
            gt = (phase_t * 1.8 + g * 0.33) % 1.0
            gx = cx + 178 + (g - 1) * 14
            gy = cy + 145 - int(gt * 140)
            draw.ellipse([gx - 7, gy - 7, gx + 7, gy + 7], outline=(*CORAL, 235), width=2)
        _draw_centered(draw, "TOXIC SEWER GAS BLOCKED", cx + 165, cy + 185, mono, (*CORAL, 245))
        _draw_centered(draw, "5 CM WATER AIRLOCK", cx - 55, cy + 165, mono, (*CYAN, 250))
    else:
        draw.line(pipe_pts, fill=(*MINT, 225), width=46, joint="curve")
        # Flowing siphon arrows pulling water over crest & down sewer drop!
        _draw_arrow(draw, (cx - 45, cy + 75), (cx + 48, cy - 32), (*WHITE, 250), width=4, head_len=12)
        _draw_arrow(draw, (cx + 180, cy - 10), (cx + 185, cy + 135), (*MINT, 255), width=5, head_len=14)
        _draw_centered(draw, "GRAVITY SIPHON PULLS BOWL EMPTY", cx, cy - 135, mono, (*MINT, 255))

    bar_w = (x1 - x0 - 90) // 2
    _draw_meter_bar(draw, x0 + 25, y1 - 125, bar_w, 16, str(data.get("metric_label", "WATER SEAL")), _roll_number(str(data.get("metric_value", "5 CM PLUG")), anim_t), 0.85 * eased, CYAN)
    _draw_meter_bar(draw, x0 + 65 + bar_w, y1 - 125, bar_w, 16, str(data.get("sub_label", "MOVING PARTS")), _roll_number(str(data.get("sub_value", "ZERO PARTS")), anim_t), 0.96 * eased, MINT)


def _mech_microwave_faraday(
    draw: ImageDraw.ImageDraw,
    box: Tuple[int, int, int, int],
    data: Dict[str, Any],
    anim_t: float,
    phase_t: float,
    accent: Tuple[int, int, int],
) -> None:
    """Faraday mesh door: 12.2 cm microwave waves bounce back while 500 nm light passes straight out."""
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) // 2, y0 + 385
    eased = _ease_out(anim_t)
    mono = _font("mono", 19)

    stages = data.get("stages") or ["12.2 CM WAVE", "1 MM MESH", "LIGHT PASSES"]
    _draw_stage_strip(draw, x0 + 20, y0 + 14, (x1 - x0) - 40, stages, anim_t, accent)

    # Vertical perforated metal Faraday screen
    mesh_x = cx + 25
    mesh_top, mesh_bot = y0 + 135, y1 - 205
    draw.rectangle([mesh_x - 10, mesh_top, mesh_x + 10, mesh_bot], fill=(22, 34, 52, 240), outline=(*CYAN, 235), width=2)
    for hy in range(mesh_top + 22, mesh_bot - 16, 42):
        draw.rectangle([mesh_x - 11, hy - 7, mesh_x + 11, hy + 7], fill=(8, 13, 22, 255), outline=(*MINT, 210), width=1)
    _draw_centered(draw, "1 MM METAL HOLES", mesh_x, mesh_bot + 26, _font("mono", 17), (*CYAN, 245))

    # Giant 12.2 cm microwave sinusoid bouncing back inside chamber
    wave_start_x = x0 + 48
    wave_end_x = mesh_x - 22
    pts_mw: List[Tuple[int, int]] = []
    for i in range(44):
        u = i / 43.0
        wx = int(wave_start_x + u * (wave_end_x - wave_start_x))
        wy = int(cy - 68 + math.sin(u * math.tau * 2.2 - phase_t * math.tau * 2.0) * 62)
        pts_mw.append((wx, wy))
    draw.line(pts_mw, fill=(*CORAL, 245), width=5)
    _draw_arrow(draw, (mesh_x - 28, cy - 128), (wave_start_x + 40, cy - 128), (*CORAL, 245), width=3, head_len=12)
    _draw_centered(draw, "12.2 CM WAVE REFLECTED", (wave_start_x + mesh_x) // 2, cy - 165, mono, (*CORAL, 250))

    # Tiny 500 nm visible light rays slipping cleanly through 1 mm holes
    for r_idx, ry in enumerate((cy + 28, cy + 70, cy + 112)):
        shift = int(((phase_t * 2.2 + r_idx * 0.3) % 1.0) * 60)
        _draw_arrow(draw, (x0 + 60, ry), (x1 - 55, ry), (*AMBER, 240), width=3, head_len=11)
        draw.ellipse([mesh_x + 35 + shift, ry - 5, mesh_x + 47 + shift, ry + 5], fill=(*WHITE, 255))
    _draw_centered(draw, "500 NM LIGHT PASSES", (mesh_x + x1) // 2, cy + 148, mono, (*AMBER, 250))

    bar_w = (x1 - x0 - 90) // 2
    _draw_meter_bar(draw, x0 + 25, y1 - 125, bar_w, 16, str(data.get("metric_label", "MICROWAVE")), _roll_number(str(data.get("metric_value", "12.2 CM")), anim_t), 0.94 * eased, CORAL)
    _draw_meter_bar(draw, x0 + 65 + bar_w, y1 - 125, bar_w, 16, str(data.get("sub_label", "SHIELD BLOCK")), _roll_number(str(data.get("sub_value", "99.9% SAFE")), anim_t), 0.98 * eased, MINT)


def _mech_induction_eddy(
    draw: ImageDraw.ImageDraw,
    box: Tuple[int, int, int, int],
    data: Dict[str, Any],
    anim_t: float,
    phase_t: float,
    accent: Tuple[int, int, int],
) -> None:
    """24 kHz copper coil under cool glass inducing glowing eddy currents directly in iron pan base."""
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) // 2, y0 + 385
    eased = _ease_out(anim_t)
    mono = _font("mono", 19)

    stages = data.get("stages") or ["24 KHZ COIL", "COOL GLASS", "EDDY HEAT"]
    _draw_stage_strip(draw, x0 + 20, y0 + 14, (x1 - x0) - 40, stages, anim_t, accent)

    # Iron pot with boiling water above cool glass plate
    pot_l, pot_r = cx - 155, cx + 155
    pot_top, pot_bot = cy - 140, cy + 28
    glass_y = pot_bot + 16
    draw.rounded_rectangle([pot_l, pot_top, pot_r, pot_bot], radius=10, fill=(22, 36, 56, 235), outline=(*WHITE, 230), width=4)
    # Boiling water waves & bubbles
    draw.rectangle([pot_l + 6, cy - 82, pot_r - 6, pot_bot - 14], fill=(16, 78, 122, 165))
    for b in range(6):
        bt = (phase_t * 2.4 + b * 0.17) % 1.0
        bx = pot_l + 38 + b * 46
        by = pot_bot - 22 - int(bt * 72)
        draw.ellipse([bx - 7, by - 7, bx + 7, by + 7], outline=(*CYAN, 245), width=2)
    # Glowing hot iron bottom slab
    draw.rectangle([pot_l + 4, pot_bot - 14, pot_r - 4, pot_bot], fill=(*CORAL, 240))
    _draw_centered(draw, "EDDY CURRENTS HEAT IRON DIRECTLY", cx, pot_top - 34, mono, (*AMBER, 250))

    # Cool ceramic glass surface
    draw.rounded_rectangle([cx - 230, glass_y, cx + 230, glass_y + 24], radius=6, fill=(28, 48, 72, 235), outline=(*CYAN, 245), width=2)

    # Copper induction coils underneath + oscillating magnetic flux loops
    coil_y = glass_y + 78
    for ox in (-130, -65, 0, 65, 130):
        draw.ellipse([cx + ox - 20, coil_y - 16, cx + ox + 20, coil_y + 16], outline=(*AMBER, 245), width=4)
        _draw_dashed_ellipse(draw, cx + ox, glass_y - 8, 28, 40, (*MINT, 210), width=2, segments=10, phase=phase_t * 3.0)
    _draw_centered(draw, "CERAMIC GLASS STAYS COOL", cx, glass_y + 3, _font("mono", 15), (*WHITE, 250))
    _draw_centered(draw, "24,000 HZ COPPER COIL", cx, coil_y + 34, mono, (*AMBER, 245))

    bar_w = (x1 - x0 - 90) // 2
    _draw_meter_bar(draw, x0 + 25, y1 - 125, bar_w, 16, str(data.get("metric_label", "MAGNETIC FLIPS")), _roll_number(str(data.get("metric_value", "24,000 / SEC")), anim_t), 0.92 * eased, AMBER)
    _draw_meter_bar(draw, x0 + 65 + bar_w, y1 - 125, bar_w, 16, str(data.get("sub_label", "EFFICIENCY")), _roll_number(str(data.get("sub_value", "85% DIRECT")), anim_t), 0.85 * eased, MINT)


def _mech_noise_cancel_wave(
    draw: ImageDraw.ImageDraw,
    box: Tuple[int, int, int, int],
    data: Dict[str, Any],
    anim_t: float,
    phase_t: float,
    accent: Tuple[int, int, int],
) -> None:
    """Ambient noise wave + 180-degree inverted anti-noise wave canceling to flat silence line."""
    x0, y0, x1, y1 = box
    cx = (x0 + x1) // 2
    eased = _ease_out(anim_t)
    mono = _font("mono", 18)

    stages = data.get("stages") or ["MIC SAMPLES", "180° INVERT", "ZERO WAVE"]
    _draw_stage_strip(draw, x0 + 20, y0 + 14, (x1 - x0) - 40, stages, anim_t, accent)

    wl, wr = x0 + 55, x1 - 55
    y_top = y0 + 195
    y_mid = y0 + 350
    y_bot = y0 + 505

    for row_y, lbl, col in ((y_top, "OUTSIDE ENGINE NOISE (+WAVE)", CORAL), (y_mid, "180° INVERTED ANTI-NOISE (-WAVE)", CYAN), (y_bot, "SUMMED INSIDE EAR = SILENCE", MINT)):
        draw.line([(wl, row_y), (wr, row_y)], fill=(*GRID_DIM, 200), width=2)
        draw.text((wl, row_y - 68), lbl, font=mono, fill=(*col, 245))

    pts_pos: List[Tuple[int, int]] = []
    pts_neg: List[Tuple[int, int]] = []
    pts_sum: List[Tuple[int, int]] = []
    for i in range(60):
        u = i / 59.0
        px = int(wl + u * (wr - wl))
        val = math.sin(u * math.tau * 3.0 - phase_t * math.tau * 2.0) * 42.0
        pts_pos.append((px, int(y_top - val)))
        pts_neg.append((px, int(y_mid + val)))
        # Residual cancels cleanly as wave travels into cancel zone
        res_amp = max(0.04, 1.0 - eased) * val
        pts_sum.append((px, int(y_bot - res_amp)))
    draw.line(pts_pos, fill=(*CORAL, 245), width=4)
    draw.line(pts_neg, fill=(*CYAN, 245), width=4)
    draw.line(pts_sum, fill=(*MINT, 255), width=5)

    bar_w = (x1 - x0 - 90) // 2
    _draw_meter_bar(draw, x0 + 25, y1 - 125, bar_w, 16, str(data.get("metric_label", "PHASE SHIFT")), _roll_number(str(data.get("metric_value", "180 DEG")), anim_t), 0.90 * eased, CYAN)
    _draw_meter_bar(draw, x0 + 65 + bar_w, y1 - 125, bar_w, 16, str(data.get("sub_label", "NOISE DROP")), _roll_number(str(data.get("sub_value", "-30 DB")), anim_t), 0.94 * eased, MINT)


def _mech_thermos_vacuum(
    draw: ImageDraw.ImageDraw,
    box: Tuple[int, int, int, int],
    data: Dict[str, Any],
    anim_t: float,
    phase_t: float,
    accent: Tuple[int, int, int],
) -> None:
    """Double-wall vacuum flask cross-section blocking conduction, convection & IR radiation."""
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) // 2, y0 + 385
    eased = _ease_out(anim_t)
    mono = _font("mono", 18)

    stages = data.get("stages") or ["VACUUM GAP", "MIRROR COAT", "TRIPLE LOCK"]
    _draw_stage_strip(draw, x0 + 20, y0 + 14, (x1 - x0) - 40, stages, anim_t, accent)

    # Outer steel wall + vacuum gap + inner mirrored chamber
    draw.rounded_rectangle([cx - 170, y0 + 130, cx + 170, y1 - 195], radius=28, fill=(18, 28, 44, 240), outline=(*CYAN, 235), width=4)
    draw.rounded_rectangle([cx - 122, y0 + 158, cx + 122, y1 - 225], radius=20, fill=(28, 42, 66, 245), outline=(*WHITE, 245), width=3)
    draw.rounded_rectangle([cx - 102, y0 + 210, cx + 102, y1 - 245], radius=14, fill=(215, 78, 46, 175))
    _draw_centered(draw, "95% IR MIRROR", cx, y0 + 174, _font("mono", 16), (*WHITE, 250))
    _draw_centered(draw, "VACUUM GAP", cx, y1 - 216, _font("mono", 16), (*CYAN, 250))

    # Bouncing infrared radiation rays trapped inside mirrored inner wall
    for idx_r, ry in enumerate((cy - 40, cy + 25)):
        pulse_x = int(78 * abs(math.sin(phase_t * math.tau + idx_r)))
        _draw_arrow(draw, (cx - pulse_x, ry), (cx + 92, ry - 18), (*AMBER, 245), width=3, head_len=10)
        _draw_arrow(draw, (cx + 92, ry - 18), (cx - 92, ry + 12), (*AMBER, 245), width=3, head_len=10)
    _draw_centered(draw, "NO AIR = ZERO CONDUCTION", cx, y0 + 102, mono, (*MINT, 250))

    bar_w = (x1 - x0 - 90) // 2
    _draw_meter_bar(draw, x0 + 25, y1 - 125, bar_w, 16, str(data.get("metric_label", "IR REFLECTED")), _roll_number(str(data.get("metric_value", "95% MIRROR")), anim_t), 0.95 * eased, AMBER)
    _draw_meter_bar(draw, x0 + 65 + bar_w, y1 - 125, bar_w, 16, str(data.get("sub_label", "HEAT MODES")), _roll_number(str(data.get("sub_value", "3 BLOCKED")), anim_t), 0.96 * eased, MINT)


def _mech_tesla_valve(
    draw: ImageDraw.ImageDraw,
    box: Tuple[int, int, int, int],
    data: Dict[str, Any],
    anim_t: float,
    phase_t: float,
    accent: Tuple[int, int, int],
) -> None:
    """Tesla valvular conduit: forward flow glides smooth vs reverse flow crashing into side loops."""
    x0, y0, x1, y1 = box
    cx = (x0 + x1) // 2
    eased = _ease_out(anim_t)
    mono = _font("mono", 18)

    stages = data.get("stages") or ["NO MOVING PARTS", "FORWARD GLIDE", "REVERSE CRASH"]
    _draw_stage_strip(draw, x0 + 20, y0 + 14, (x1 - x0) - 40, stages, anim_t, accent)

    pl, pr = x0 + 55, x1 - 55
    y_fwd = y0 + 245
    y_rev = y0 + 445

    # Forward channel (smooth laminar glide left -> right)
    draw.rounded_rectangle([pl, y_fwd - 34, pr, y_fwd + 34], radius=14, fill=(14, 28, 44, 235), outline=(*MINT, 235), width=3)
    for k in range(3):
        lx = int(pl + 80 + k * 145)
        draw.arc([lx - 45, y_fwd - 75, lx + 45, y_fwd + 5], start=180, end=360, fill=(*CYAN, 185), width=4)
    p_x = int(pl + 35 + ((phase_t * 1.4) % 1.0) * (pr - pl - 90))
    _draw_arrow(draw, (p_x, y_fwd), (min(pr - 18, p_x + 75), y_fwd), (*MINT, 255), width=5, head_len=14)
    draw.text((pl, y_fwd - 102), "FORWARD FLOW: STRAIGHT GLIDE (1X)", font=mono, fill=(*MINT, 250))

    # Reverse channel (right -> left colliding vortex loops)
    draw.rounded_rectangle([pl, y_rev - 34, pr, y_rev + 34], radius=14, fill=(28, 18, 28, 235), outline=(*CORAL, 235), width=3)
    for k in range(3):
        lx = int(pl + 80 + k * 145)
        draw.arc([lx - 45, y_rev - 75, lx + 45, y_rev + 5], start=180, end=360, fill=(*CORAL, 235), width=5)
        _draw_dashed_ellipse(draw, lx, y_rev, 24, 24, (*AMBER, 235), width=3, segments=8, phase=phase_t * 3.0)
    _draw_arrow(draw, (pr - 32, y_rev), (pr - 125, y_rev), (*CORAL, 255), width=5, head_len=14)
    draw.text((pl, y_rev - 102), "REVERSE FLOW: SELF-COLLIDING VORTICES (40X DRAG)", font=mono, fill=(*CORAL, 250))

    bar_w = (x1 - x0 - 90) // 2
    _draw_meter_bar(draw, x0 + 25, y1 - 125, bar_w, 16, str(data.get("metric_label", "MOVING PARTS")), _roll_number(str(data.get("metric_value", "0 PARTS")), anim_t), 0.98 * eased, MINT)
    _draw_meter_bar(draw, x0 + 65 + bar_w, y1 - 125, bar_w, 16, str(data.get("sub_label", "REVERSE DRAG")), _roll_number(str(data.get("sub_value", "40X BLOCK")), anim_t), 0.90 * eased, CORAL)


def _mech_ice_nanolayer(
    draw: ImageDraw.ImageDraw,
    box: Tuple[int, int, int, int],
    data: Dict[str, Any],
    anim_t: float,
    phase_t: float,
    accent: Tuple[int, int, int],
) -> None:
    """Ice crystal lattice topped by 2 nm quasi-liquid molecular roller layer under skate blade."""
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) // 2, y0 + 385
    eased = _ease_out(anim_t)
    mono = _font("mono", 18)

    stages = data.get("stages") or ["PRESSURE MYTH", "2 NM SKIN", "-30°C GLIDE"]
    _draw_stage_strip(draw, x0 + 20, y0 + 14, (x1 - x0) - 40, stages, anim_t, accent)

    ice_top = cy + 20
    ice_bot = y1 - 195
    # Rigid crystalline ice lattice below
    draw.rectangle([x0 + 45, ice_top + 28, x1 - 45, ice_bot], fill=(14, 34, 62, 235), outline=(*CYAN, 200), width=3)
    for row in range(3):
        for col in range(9):
            gx = x0 + 85 + col * 86
            gy = ice_top + 60 + row * 48
            draw.ellipse([gx - 10, gy - 10, gx + 10, gy + 10], fill=(*CYAN, 160), outline=(*WHITE, 200), width=2)
    _draw_centered(draw, "LOCKED CRYSTAL LATTICE (-30°C)", cx, ice_bot - 30, _font("mono", 16), (*MUTED, 240))

    # 2 nm unbonded quasi-liquid surface molecules rolling like ball bearings
    draw.rectangle([x0 + 45, ice_top, x1 - 45, ice_top + 28], fill=(34, 211, 238, 120), outline=(*MINT, 245), width=2)
    for k in range(11):
        shift = int(((phase_t * 2.5 + k * 0.09) % 1.0) * 40)
        mx = x0 + 70 + k * 74 + shift - 20
        draw.ellipse([mx - 8, ice_top + 6, mx + 8, ice_top + 22], fill=(*MINT, 250), outline=(*WHITE, 255), width=2)
    _draw_centered(draw, "2 NM QUASI-LIQUID MOLECULAR SKIN", cx, ice_top - 32, mono, (*MINT, 255))

    # Gliding steel skate blade skimming on top of nanolayer
    skate_x = int(cx - 120 + 240 * ((phase_t * 0.9) % 1.0))
    draw.rounded_rectangle([skate_x - 110, ice_top - 68, skate_x + 110, ice_top - 42], radius=8, fill=(*WHITE, 235), outline=(*AMBER, 255), width=3)
    _draw_arrow(draw, (skate_x - 75, ice_top - 96), (skate_x + 85, ice_top - 96), (*AMBER, 250), width=4, head_len=12)
    _draw_centered(draw, "STEEL BLADE (0.005 FRICTION)", skate_x, ice_top - 126, _font("mono", 16), (*AMBER, 250))

    bar_w = (x1 - x0 - 90) // 2
    _draw_meter_bar(draw, x0 + 25, y1 - 125, bar_w, 16, str(data.get("metric_label", "LIQUID SKIN")), _roll_number(str(data.get("metric_value", "2 NM FILM")), anim_t), 0.92 * eased, CYAN)
    _draw_meter_bar(draw, x0 + 65 + bar_w, y1 - 125, bar_w, 16, str(data.get("sub_label", "PRESSURE MELT")), _roll_number(str(data.get("sub_value", "ONLY 0.01°C")), anim_t), 0.14 * eased, CORAL)


def _mech_quicksand_buoyancy(
    draw: ImageDraw.ImageDraw,
    box: Tuple[int, int, int, int],
    data: Dict[str, Any],
    anim_t: float,
    phase_t: float,
    accent: Tuple[int, int, int],
) -> None:
    """Human body (1.0 g/cm3) floating waist-deep in 2.0 g/cm3 quicksand vs 100kN vacuum suction."""
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) // 2, y0 + 385
    eased = _ease_out(anim_t)
    mono = _font("mono", 18)

    stages = data.get("stages") or ["2X DENSER CLAY", "WAIST FLOAT", "WIGGLE ESCAPE"]
    _draw_stage_strip(draw, x0 + 20, y0 + 14, (x1 - x0) - 40, stages, anim_t, accent)

    sand_y = cy - 10
    sand_bot = y1 - 190
    # Dense 2.0 g/cm3 saturated clay-sand basin
    draw.rounded_rectangle([x0 + 48, sand_y, x1 - 48, sand_bot], radius=16, fill=(78, 56, 34, 210), outline=(*AMBER, 240), width=3)
    draw.line([(x0 + 48, sand_y), (x1 - 48, sand_y)], fill=(*AMBER, 255), width=4)
    draw.text((x0 + 68, sand_y + 18), "QUICKSAND: 2.0 G/CM³", font=mono, fill=(*AMBER, 250))

    # Human CAD silhouette locked safely at waist equilibrium (50% submerged, impossible to sink under!)
    bob = int(6 * math.sin(phase_t * math.tau))
    head_y = sand_y - 126 + bob
    draw.ellipse([cx - 26, head_y - 26, cx + 26, head_y + 26], fill=(18, 36, 58, 245), outline=(*MINT, 255), width=4)
    # Upper torso + arms above surface
    draw.rounded_rectangle([cx - 42, head_y + 32, cx + 42, sand_y + 12], radius=14, fill=(18, 36, 58, 245), outline=(*MINT, 255), width=4)
    draw.line([(cx - 42, head_y + 52), (cx - 108, sand_y - 6)], fill=(*MINT, 245), width=7)
    draw.line([(cx + 42, head_y + 52), (cx + 108, sand_y - 6)], fill=(*MINT, 245), width=7)
    _draw_centered(draw, "HUMAN: 1.0 G/CM³ (FLOATS AT WAIST!)", cx, head_y - 62, mono, (*MINT, 255))

    # Submerged legs + cyan liquefaction wiggle wave vs red downward vacuum suction
    wiggle = int(12 * math.sin(phase_t * math.tau * 3.0))
    draw.rounded_rectangle([cx - 34 + wiggle, sand_y + 12, cx - 8 + wiggle, sand_y + 132], radius=8, fill=(22, 42, 66, 220), outline=(*CYAN, 245), width=3)
    draw.rounded_rectangle([cx + 8 - wiggle, sand_y + 12, cx + 34 - wiggle, sand_y + 132], radius=8, fill=(22, 42, 66, 220), outline=(*CYAN, 245), width=3)
    _draw_dashed_ellipse(draw, cx, sand_y + 84, 76, 46, (*CYAN, 230), width=2, segments=14, phase=phase_t * 2.5)

    # Upward buoyancy arrows vs downward vacuum suction callout
    for bx_off in (-185, 185):
        _draw_arrow(draw, (cx + bx_off, sand_y + 148), (cx + bx_off, sand_y + 54), (*MINT, 245), width=4, head_len=13)
    _draw_arrow(draw, (cx, sand_y + 142), (cx, sand_y + 196), (*CORAL, 245), width=4, head_len=12)
    _draw_centered(draw, "100,000 N VACUUM SUCTION IF PULLED FAST", cx, sand_bot - 36, _font("mono", 16), (*CORAL, 250))

    bar_w = (x1 - x0 - 90) // 2
    _draw_meter_bar(draw, x0 + 25, y1 - 125, bar_w, 16, str(data.get("metric_label", "CLAY DENSITY")), _roll_number(str(data.get("metric_value", "2.0 G/CM3")), anim_t), 0.94 * eased, AMBER)
    _draw_meter_bar(draw, x0 + 65 + bar_w, y1 - 125, bar_w, 16, str(data.get("sub_label", "HUMAN BODY")), _roll_number(str(data.get("sub_value", "1.0 FLOATS")), anim_t), 0.50 * eased, MINT)


def _mech_abyss_cannonball(
    draw: ImageDraw.ImageDraw,
    box: Tuple[int, int, int, int],
    data: Dict[str, Any],
    anim_t: float,
    phase_t: float,
    accent: Tuple[int, int, int],
) -> None:
    """10 kg solid steel ball falling 10,984m down Mariana Trench for 36 minutes under 1,086 ATM."""
    x0, y0, x1, y1 = box
    cx = (x0 + x1) // 2
    eased = _ease_out(anim_t)
    mono = _font("mono", 18)

    stages = data.get("stages") or ["5 M/S DRAG", "10,984M DROP", "36 MIN FALL"]
    _draw_stage_strip(draw, x0 + 20, y0 + 14, (x1 - x0) - 40, stages, anim_t, accent)

    top_y, bot_y = y0 + 125, y1 - 195
    col_l, col_r = cx - 150, cx + 150
    draw.rounded_rectangle([col_l, top_y, col_r, bot_y], radius=16, fill=(8, 22, 44, 235), outline=(*CYAN, 230), width=3)

    # Calibrated depth milestones along abyss shaft
    milestones = [
        (0.05, "0M SURFACE", CYAN),
        (0.36, "3,800M TITANIC", AMBER),
        (0.78, "8,849M EVEREST", MINT),
        (0.96, "10,984M BOTTOM", CORAL),
    ]
    for frac, m_lbl, m_col in milestones:
        my = int(top_y + frac * (bot_y - top_y))
        _draw_dashed_line(draw, (col_l + 10, my), (col_r - 10, my), (*m_col, 175), width=2, dash=10, gap=8)
        draw.text((col_r + 18, my - 10), m_lbl, font=_font("mono", 16), fill=(*m_col, 245))

    # Plunging 10kg steel sphere + wake trail + radial crushing pressure arrows
    fall_p = min(0.94, 0.12 + 0.82 * ((phase_t * 0.95) % 1.0))
    ball_y = int(top_y + fall_p * (bot_y - top_y))
    _draw_dashed_line(draw, (cx, top_y + 18), (cx, max(top_y + 20, ball_y - 30)), (*WHITE, 190), width=3, dash=8, gap=6)
    draw.ellipse([cx - 26, ball_y - 26, cx + 26, ball_y + 26], fill=(180, 198, 218, 255), outline=(*WHITE, 255), width=3)
    _draw_arrow(draw, (col_l + 24, ball_y), (cx - 34, ball_y), (*CORAL, 245), width=4, head_len=11)
    _draw_arrow(draw, (col_r - 24, ball_y), (cx + 34, ball_y), (*CORAL, 245), width=4, head_len=11)
    draw.text((x0 + 42, ball_y - 10), f"{int(fall_p * 36)} MIN", font=_font("headline", 24), fill=(*AMBER, 255))

    bar_w = (x1 - x0 - 90) // 2
    _draw_meter_bar(draw, x0 + 25, y1 - 125, bar_w, 16, str(data.get("metric_label", "FALL TIME")), _roll_number(str(data.get("metric_value", "36 MINUTES")), anim_t), 0.92 * eased, AMBER)
    _draw_meter_bar(draw, x0 + 65 + bar_w, y1 - 125, bar_w, 16, str(data.get("sub_label", "ABYSS CRUSH")), _roll_number(str(data.get("sub_value", "1,086 ATM")), anim_t), 0.96 * eased, CORAL)


def _mech_powerline_bird(
    draw: ImageDraw.ImageDraw,
    box: Tuple[int, int, int, int],
    data: Dict[str, Any],
    anim_t: float,
    phase_t: float,
    accent: Tuple[int, int, int],
) -> None:
    """100,000V power line: both bird feet at 100kV (0V difference -> zero shock) vs grounded arc."""
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) // 2, y0 + 385
    eased = _ease_out(anim_t)
    mono = _font("mono", 18)

    stages = data.get("stages") or ["100,000 VOLTS", "0V GAP FEET", "CURRENT BYPASS"]
    _draw_stage_strip(draw, x0 + 20, y0 + 14, (x1 - x0) - 40, stages, anim_t, accent)

    wire_y = cy + 28
    # Glowing 100,000V transmission cable + rushing electron pulses bypassing bird
    draw.line([(x0 + 48, wire_y), (x1 - 48, wire_y)], fill=(*AMBER, 250), width=10)
    for k in range(6):
        px = int(x0 + 60 + (((phase_t * 1.8 + k * 0.16) % 1.0) * (x1 - x0 - 120)))
        draw.ellipse([px - 9, wire_y - 9, px + 9, wire_y + 9], fill=(*WHITE, 255), outline=(*CYAN, 255), width=2)
    _draw_centered(draw, "100,000V CURRENT RUSHES STRAIGHT THROUGH WIRE", cx, wire_y + 42, mono, (*AMBER, 250))

    # Bird silhouette perched with both feet on same 100kV wire (Delta V = 0 Volts!)
    bx = cx - 40
    draw.ellipse([bx - 42, wire_y - 128, bx + 42, wire_y - 54], fill=(18, 36, 56, 245), outline=(*MINT, 255), width=4)
    draw.ellipse([bx + 22, wire_y - 160, bx + 66, wire_y - 116], fill=(18, 36, 56, 245), outline=(*MINT, 255), width=4)
    draw.polygon([(bx + 66, wire_y - 142), (bx + 90, wire_y - 134), (bx + 66, wire_y - 126)], fill=(*AMBER, 255))
    # Twin legs touching wire
    draw.line([(bx - 16, wire_y - 54), (bx - 16, wire_y - 4)], fill=(*MINT, 255), width=4)
    draw.line([(bx + 18, wire_y - 54), (bx + 18, wire_y - 4)], fill=(*MINT, 255), width=4)
    _draw_centered(draw, "FOOT A = 100KV  |  FOOT B = 100KV  (0V DIFF = SAFE!)", cx, y0 + 132, mono, (*MINT, 255))

    # Grounded steel pole danger zone at bottom-right
    pole_x = x1 - 115
    draw.rectangle([pole_x - 14, wire_y + 85, pole_x + 14, y1 - 185], fill=(34, 48, 66, 240), outline=(*CORAL, 235), width=3)
    _draw_dashed_line(draw, (pole_x, wire_y + 8), (pole_x, wire_y + 82), (*CORAL, 245), width=3, dash=8, gap=6)
    _draw_centered(draw, "TOUCH GROUND (0V) = 100KV ARC", cx, y1 - 180, _font("mono", 17), (*CORAL, 250))

    bar_w = (x1 - x0 - 90) // 2
    _draw_meter_bar(draw, x0 + 25, y1 - 125, bar_w, 16, str(data.get("metric_label", "LINE VOLTAGE")), _roll_number(str(data.get("metric_value", "100,000 V")), anim_t), 0.96 * eased, AMBER)
    _draw_meter_bar(draw, x0 + 65 + bar_w, y1 - 125, bar_w, 16, str(data.get("sub_label", "FOOT VOLTAGE GAP")), _roll_number(str(data.get("sub_value", "0 VOLTS")), anim_t), 0.06 * eased, MINT)


def _mech_paper_moon_fold(
    draw: ImageDraw.ImageDraw,
    box: Tuple[int, int, int, int],
    data: Dict[str, Any],
    anim_t: float,
    phase_t: float,
    accent: Tuple[int, int, int],
) -> None:
    """0.1 mm paper folded 42 times shooting up an exponential rocket curve past the 384,400 km Moon."""
    x0, y0, x1, y1 = box
    cx = (x0 + x1) // 2
    eased = _ease_out(anim_t)
    mono = _font("mono", 18)

    stages = data.get("stages") or ["0.1 MM SHEET", "2^42 DOUBLING", "439,800 KM MOON"]
    _draw_stage_strip(draw, x0 + 20, y0 + 14, (x1 - x0) - 40, stages, anim_t, accent)

    gx0, gy0 = x0 + 75, y0 + 145
    gx1, gy1 = x1 - 75, y1 - 205
    draw.line([(gx0, gy1), (gx1, gy1)], fill=(*GRID_DIM, 230), width=3)
    draw.line([(gx0, gy0), (gx0, gy1)], fill=(*GRID_DIM, 230), width=3)

    # Moon orbital target sphere top-right
    moon_x, moon_y = gx1 - 48, gy0 + 42
    draw.ellipse([moon_x - 36, moon_y - 36, moon_x + 36, moon_y + 36], fill=(210, 220, 236, 235), outline=(*CYAN, 255), width=3)
    draw.text((gx0 + 24, gy0 + 14), "42 FOLDS = 439,800 KM (PAST MOON!)", font=mono, fill=(*MINT, 255))

    # Exponential curve 2^x climbing silently until fold 35 then exploding vertically to Moon!
    pts: List[Tuple[int, int]] = []
    max_i = max(4, int(48 * min(1.0, 0.25 + 0.75 * eased)))
    for i in range(max_i + 1):
        u = i / 48.0
        px = int(gx0 + u * (gx1 - gx0 - 30))
        py = int(gy1 - (u ** 5.2) * (gy1 - (moon_y + 10)))
        pts.append((px, py))
    if len(pts) >= 2:
        draw.line(pts, fill=(*AMBER, 250), width=6)
        tip_x, tip_y = pts[-1]
        draw.ellipse([tip_x - 9, tip_y - 9, tip_x + 9, tip_y + 9], fill=(*WHITE, 255), outline=(*AMBER, 255), width=3)

    # Milestone callout badges (offset cleanly left of rising curve)
    for u_m, lbl_m, col_m, dx_m, dy_m in (
        (0.24, "10X: 10 CM", CYAN, -38, -32),
        (0.55, "23X: 1 KM", AMBER, -76, -28),
        (0.76, "30X: SPACE", CORAL, -112, -16),
    ):
        mx = int(gx0 + u_m * (gx1 - gx0 - 30))
        my = int(gy1 - (u_m ** 5.2) * (gy1 - (moon_y + 10)))
        draw.ellipse([mx - 6, my - 6, mx + 6, my + 6], fill=(*col_m, 255))
        draw.text((mx + dx_m, my + dy_m), lbl_m, font=_font("mono", 15), fill=(*col_m, 245))

    bar_w = (x1 - x0 - 90) // 2
    _draw_meter_bar(draw, x0 + 25, y1 - 125, bar_w, 16, str(data.get("metric_label", "42 FOLDS")), _roll_number(str(data.get("metric_value", "439,800 KM")), anim_t), 0.98 * eased, MINT)
    _draw_meter_bar(draw, x0 + 65 + bar_w, y1 - 125, bar_w, 16, str(data.get("sub_label", "MOON DISTANCE")), _roll_number(str(data.get("sub_value", "384,400 KM")), anim_t), 0.86 * eased, CYAN)


def _mech_coin_blackhole(
    draw: ImageDraw.ImageDraw,
    box: Tuple[int, int, int, int],
    data: Dict[str, Any],
    anim_t: float,
    phase_t: float,
    accent: Tuple[int, int, int],
) -> None:
    """18mm coin-sized Schwarzschild black hole carrying 1.0 Earth Mass and warping spacetime grid."""
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) // 2, y0 + 375
    eased = _ease_out(anim_t)
    mono = _font("mono", 18)

    stages = data.get("stages") or ["18 MM COIN SIZE", "1 EARTH MASS", "TIDAL COLLAPSE"]
    _draw_stage_strip(draw, x0 + 20, y0 + 14, (x1 - x0) - 40, stages, anim_t, accent)

    # Warped spacetime gravity funnel lines curving inward toward singularity
    for g in range(-4, 5):
        gx_top = cx + g * 88
        pts_v = [
            (gx_top, y0 + 135),
            (cx + int(g * 28), cy),
            (gx_top, y1 - 200),
        ]
        draw.line(pts_v, fill=(*GRID_DIM, 195), width=2)
    for r_ring, col_r in ((165, CYAN), (112, AMBER), (64, CORAL)):
        _draw_dashed_ellipse(draw, cx, cy, r_ring, int(r_ring * 0.56), (*col_r, 230), width=3, segments=18, phase=phase_t * 3.2)

    # Pitch-black 18mm event horizon core + glowing photon ring
    draw.ellipse([cx - 34, cy - 34, cx + 34, cy + 34], fill=(2, 4, 8, 255), outline=(*AMBER, 255), width=5)
    draw.ellipse([cx - 42, cy - 42, cx + 42, cy + 42], outline=(*WHITE, 220), width=2)
    _draw_centered(draw, "18 MM PENNY WIDTH = ENTIRE EARTH MASS!", cx, y0 + 108, mono, (*AMBER, 255))
    _draw_centered(draw, "6 SEXTILLION TONS CRUSHED INTO 1 COIN", cx, y1 - 182, _font("mono", 17), (*CORAL, 250))

    bar_w = (x1 - x0 - 90) // 2
    _draw_meter_bar(draw, x0 + 25, y1 - 125, bar_w, 16, str(data.get("metric_label", "HORIZON WIDTH")), _roll_number(str(data.get("metric_value", "18 MM COIN")), anim_t), 0.18 * eased, CYAN)
    _draw_meter_bar(draw, x0 + 65 + bar_w, y1 - 125, bar_w, 16, str(data.get("sub_label", "GRAVITY MASS")), _roll_number(str(data.get("sub_value", "1 EARTH MASS")), anim_t), 0.98 * eased, CORAL)


def _mech_waterjet_mach3(
    draw: ImageDraw.ImageDraw,
    box: Tuple[int, int, int, int],
    data: Dict[str, Any],
    anim_t: float,
    phase_t: float,
    accent: Tuple[int, int, int],
) -> None:
    """6,200 ATM ruby orifice accelerating water + garnet stream to Mach 3 slicing 20cm solid titanium."""
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) // 2, y0 + 385
    eased = _ease_out(anim_t)
    mono = _font("mono", 18)

    stages = data.get("stages") or ["6,200 ATM PUMP", "0.1 MM RUBY", "MACH 3 CUT"]
    _draw_stage_strip(draw, x0 + 20, y0 + 14, (x1 - x0) - 40, stages, anim_t, accent)

    # Top tapered tungsten/ruby nozzle head
    noz_top = y0 + 125
    noz_tip = cy - 45
    draw.polygon(
        [(cx - 75, noz_top), (cx + 75, noz_top), (cx + 22, noz_tip), (cx - 22, noz_tip)],
        fill=(24, 38, 58, 245),
        outline=(*CYAN, 245),
    )
    # 0.1 mm glowing crimson ruby jewel orifice
    draw.ellipse([cx - 14, noz_tip - 18, cx + 14, noz_tip + 4], fill=(*CORAL, 255), outline=(*WHITE, 250), width=2)
    draw.text((cx + 88, noz_top + 28), "6,200 ATM (90,000 PSI)", font=mono, fill=(*CYAN, 250))
    draw.text((cx + 42, noz_tip - 22), "0.1 MM RUBY JEWEL", font=_font("mono", 16), fill=(*CORAL, 250))

    # 20 cm solid titanium block being sliced cleanly in two!
    blk_top, blk_bot = cy + 32, y1 - 200
    draw.rounded_rectangle([x0 + 75, blk_top, cx - 10, blk_bot], radius=8, fill=(44, 58, 76, 240), outline=(*WHITE, 225), width=3)
    draw.rounded_rectangle([cx + 10, blk_top, x1 - 75, blk_bot], radius=8, fill=(44, 58, 76, 240), outline=(*WHITE, 225), width=3)
    _draw_centered(draw, "20 CM SOLID TITANIUM SLAB", cx, blk_bot + 16, _font("mono", 17), (*MUTED, 245))

    # Razor-thin Mach 3 (1,000 m/s) supersonic water + garnet laser beam piercing kerf!
    jet_end = int(noz_tip + (blk_bot + 8 - noz_tip) * min(1.0, 0.35 + 0.65 * eased))
    draw.line([(cx, noz_tip), (cx, jet_end)], fill=(*CYAN, 255), width=9)
    draw.line([(cx, noz_tip), (cx, jet_end)], fill=(*WHITE, 255), width=3)
    for sp in range(5):
        sy = int(noz_tip + 18 + (((phase_t * 3.0 + sp * 0.2) % 1.0) * max(20, jet_end - noz_tip - 20)))
        draw.ellipse([cx - 5, sy - 5, cx + 5, sy + 5], fill=(*AMBER, 255))

    bar_w = (x1 - x0 - 90) // 2
    _draw_meter_bar(draw, x0 + 25, y1 - 125, bar_w, 16, str(data.get("metric_label", "JET VELOCITY")), _roll_number(str(data.get("metric_value", "1,000 M/S")), anim_t), 0.96 * eased, CYAN)
    _draw_meter_bar(draw, x0 + 65 + bar_w, y1 - 125, bar_w, 16, str(data.get("sub_label", "PRESSURE")), _roll_number(str(data.get("sub_value", "6,200 ATM")), anim_t), 0.94 * eased, AMBER)


def _mech_sleep_brain(
    draw: ImageDraw.ImageDraw,
    box: Tuple[int, int, int, int],
    data: Dict[str, Any],
    anim_t: float,
    phase_t: float,
    accent: Tuple[int, int, int],
) -> None:
    """72-hour sleep deprivation neural telemetry: cortical waste build-up & 10s microsleep blackouts."""
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) // 2, y0 + 365
    eased = _ease_out(anim_t)
    mono = _font("mono", 18)

    stages = data.get("stages") or ["24H IMPAIRED", "48H MICROSLEEP", "72H HALLUCINATE"]
    _draw_stage_strip(draw, x0 + 20, y0 + 14, (x1 - x0) - 40, stages, anim_t, accent)

    # Stylized brain cortex silhouette + glowing neural firing nodes
    draw.ellipse([cx - 175, cy - 155, cx + 175, cy + 85], fill=(16, 28, 46, 235), outline=(*CYAN, 235), width=3)
    draw.ellipse([cx - 135, cy - 125, cx + 15, cy + 45], outline=(*GRID_DIM, 200), width=2)
    draw.ellipse([cx - 15, cy - 125, cx + 135, cy + 45], outline=(*GRID_DIM, 200), width=2)
    for k in range(7):
        ang = phase_t * math.tau + k * 0.9
        nx = cx + int(math.cos(ang) * (55 + (k % 3) * 36))
        ny = cy - 35 + int(math.sin(ang * 1.2) * (40 + (k % 2) * 28))
        ncol = CORAL if k % 2 == 0 else AMBER
        draw.ellipse([nx - 9, ny - 9, nx + 9, ny + 9], fill=(*ncol, 240), outline=(*WHITE, 230), width=2)

    _draw_centered(draw, "NEURAL TOXIN ACCUMULATION (72 HOURS)", cx, cy - 190, mono, (*AMBER, 250))

    # EEG microsleep drop trace across bottom of cortex
    wl, wr = x0 + 60, x1 - 60
    wave_y = cy + 142
    draw.line([(wl, wave_y), (wr, wave_y)], fill=(*GRID_DIM, 200), width=2)
    pts: List[Tuple[int, int]] = []
    for i in range(64):
        u = i / 63.0
        px = int(wl + u * (wr - wl))
        is_drop = 0.52 <= u <= 0.72
        amp = 8.0 if is_drop else 28.0
        py = int(wave_y + math.sin(u * math.tau * 7.0 - phase_t * math.tau * 2.5) * amp)
        pts.append((px, py))
    draw.line(pts, fill=(*CORAL, 245), width=4)
    _draw_centered(draw, "10-SEC MICROSLEEP BLACKOUTS AT 48H+", cx, wave_y + 34, _font("mono", 17), (*CORAL, 250))

    bar_w = (x1 - x0 - 90) // 2
    _draw_meter_bar(draw, x0 + 25, y1 - 125, bar_w, 16, str(data.get("metric_label", "24H REFLEX")), _roll_number(str(data.get("metric_value", "0.10% BAC")), anim_t), 0.78 * eased, AMBER)
    _draw_meter_bar(draw, x0 + 65 + bar_w, y1 - 125, bar_w, 16, str(data.get("sub_label", "72H LIMIT")), _roll_number(str(data.get("sub_value", "HALLUCINATE")), anim_t), 0.96 * eased, CORAL)


def _mech_f1_blink_race(
    draw: ImageDraw.ImageDraw,
    box: Tuple[int, int, int, int],
    data: Dict[str, Any],
    anim_t: float,
    phase_t: float,
    accent: Tuple[int, int, int],
) -> None:
    """360 km/h F1 car covering 30 meters completely blind during one 0.3s human eye blink vs 6G corner."""
    x0, y0, x1, y1 = box
    cx = (x0 + x1) // 2
    eased = _ease_out(anim_t)
    mono = _font("mono", 18)

    stages = data.get("stages") or ["0.3S BLINK", "30M BLIND", "6G CORNERING"]
    _draw_stage_strip(draw, x0 + 20, y0 + 14, (x1 - x0) - 40, stages, anim_t, accent)

    track_l, track_r = x0 + 55, x1 - 55
    ty_f1 = y0 + 255
    ty_ch = y0 + 445

    # F1 blind-distance lane during 0.3s eye blink
    draw.rounded_rectangle([track_l, ty_f1 - 38, track_r, ty_f1 + 38], radius=12, fill=(18, 28, 46, 235), outline=(*CORAL, 235), width=3)
    prog_f1 = (phase_t * 1.45) % 1.0
    car_x = int(track_l + 60 + prog_f1 * (track_r - track_l - 135))
    draw.rounded_rectangle([track_l + 20, ty_f1 - 24, car_x, ty_f1 + 24], radius=6, fill=(244, 63, 94, 95))
    draw.polygon([(car_x - 36, ty_f1 - 16), (car_x + 36, ty_f1 - 5), (car_x + 36, ty_f1 + 5), (car_x - 36, ty_f1 + 16)], fill=(*CORAL, 255), outline=(*WHITE, 250))
    draw.text((track_l, ty_f1 - 74), "F1 CAR @ 360 KM/H: 30 METERS PER BLINK", font=mono, fill=(*CORAL, 250))

    # Cheetah / Highway car reference lane
    draw.rounded_rectangle([track_l, ty_ch - 34, track_r, ty_ch + 34], radius=12, fill=(16, 30, 46, 235), outline=(*CYAN, 225), width=3)
    ch_x = int(track_l + 40 + prog_f1 * 0.32 * (track_r - track_l - 135))
    draw.rounded_rectangle([ch_x - 24, ty_ch - 14, ch_x + 24, ty_ch + 14], radius=8, fill=(*CYAN, 250), outline=(*WHITE, 250), width=2)
    draw.text((track_l, ty_ch - 70), "CHEETAH @ 112 KM/H: 9 METERS PER BLINK", font=mono, fill=(*CYAN, 245))

    _draw_centered(draw, "CORNER LOAD: 6 G-FORCE + 140 KG BRAKE PEDAL", cx, ty_ch + 74, _font("mono", 17), (*AMBER, 250))

    bar_w = (x1 - x0 - 90) // 2
    _draw_meter_bar(draw, x0 + 25, y1 - 125, bar_w, 16, str(data.get("metric_label", "BLIND / BLINK")), _roll_number(str(data.get("metric_value", "30 METERS")), anim_t), 0.94 * eased, CORAL)
    _draw_meter_bar(draw, x0 + 65 + bar_w, y1 - 125, bar_w, 16, str(data.get("sub_label", "G-FORCE LOAD")), _roll_number(str(data.get("sub_value", "6 G-FORCE")), anim_t), 0.88 * eased, AMBER)


def _mech_earth_core_gold(
    draw: ImageDraw.ImageDraw,
    box: Tuple[int, int, int, int],
    data: Dict[str, Any],
    anim_t: float,
    phase_t: float,
    accent: Tuple[int, int, int],
) -> None:
    """Earth cross-section: 99% heavy gold sunk 2,900km into core vs 50cm knee-deep surface shell."""
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) // 2, y0 + 365
    eased = _ease_out(anim_t)
    mono = _font("mono", 18)

    stages = data.get("stages") or ["99% IN CORE", "2,900 KM DEEP", "50 CM SHELL"]
    _draw_stage_strip(draw, x0 + 20, y0 + 14, (x1 - x0) - 40, stages, anim_t, accent)

    # Concentric Earth cutaway: crust -> mantle -> molten outer core -> gold-rich inner core
    draw.ellipse([cx - 210, cy - 210, cx + 210, cy + 210], fill=(14, 42, 74, 240), outline=(*CYAN, 235), width=4)
    draw.ellipse([cx - 165, cy - 165, cx + 165, cy + 165], fill=(92, 34, 28, 230), outline=(*CORAL, 220), width=3)
    pulse_r = int(84 + 6 * math.sin(phase_t * math.tau * 1.5))
    draw.ellipse([cx - pulse_r, cy - pulse_r, cx + pulse_r, cy + pulse_r], fill=(245, 180, 24, 235), outline=(*WHITE, 250), width=4)

    _draw_centered(draw, "99% OF GOLD", cx, cy - 20, _font("headline", 18), (8, 12, 20, 255))
    _draw_centered(draw, "2,900 KM DEEP", cx, cy + 6, _font("mono", 15), (8, 12, 20, 255))

    # Surface gold ring highlight
    _draw_dashed_ellipse(draw, cx, cy, 224, 224, (*AMBER, 245), width=4, segments=22, phase=phase_t * 1.8)
    _draw_centered(draw, "ENOUGH TO COAT EARTH IN A 50 CM KNEE-DEEP SHELL", cx, cy + 244, _font("mono", 16), (*AMBER, 250))

    bar_w = (x1 - x0 - 90) // 2
    _draw_meter_bar(draw, x0 + 25, y1 - 125, bar_w, 16, str(data.get("metric_label", "GOLD IN CORE")), _roll_number(str(data.get("metric_value", "99% OF EARTH")), anim_t), 0.99 * eased, AMBER)
    _draw_meter_bar(draw, x0 + 65 + bar_w, y1 - 125, bar_w, 16, str(data.get("sub_label", "SURFACE LAYER")), _roll_number(str(data.get("sub_value", "50 CM DEEP")), anim_t), 0.65 * eased, CYAN)


def _mech_water_bullet_drag(
    draw: ImageDraw.ImageDraw,
    box: Tuple[int, int, int, int],
    data: Dict[str, Any],
    anim_t: float,
    phase_t: float,
    accent: Tuple[int, int, int],
) -> None:
    """850 m/s rifle bullet entering 1,000x denser water: cavitation wall shattering round in 1.2 meters."""
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) // 2, y0 + 365
    eased = _ease_out(anim_t)
    mono = _font("mono", 18)

    stages = data.get("stages") or ["850 M/S AIR", "1,000X DENSER", "1.2 M STOP"]
    _draw_stage_strip(draw, x0 + 20, y0 + 14, (x1 - x0) - 40, stages, anim_t, accent)

    water_x = x0 + 280
    tank_top, tank_bot = y0 + 135, y1 - 195
    draw.rectangle([x0 + 50, tank_top, water_x, tank_bot], fill=(12, 20, 34, 210), outline=(*GRID_DIM, 200), width=2)
    draw.rectangle([water_x, tank_top, x1 - 50, tank_bot], fill=(10, 52, 92, 230), outline=(*CYAN, 240), width=3)
    draw.line([(water_x, tank_top), (water_x, tank_bot)], fill=(*CYAN, 255), width=4)
    draw.text((x0 + 75, tank_top + 18), "AIR (1X)", font=mono, fill=(*MUTED, 240))
    draw.text((water_x + 22, tank_top + 18), "WATER (1,000X DENSER)", font=mono, fill=(*CYAN, 250))

    # Bullet trajectory & exponential hydrodynamic drag brake + cavitation shock cone
    stop_x = water_x + 260
    bullet_p = min(1.0, (phase_t * 1.15) % 1.0)
    bx = int(x0 + 85 + _ease_out(bullet_p) * (stop_x - (x0 + 85)))
    draw.line([(x0 + 80, cy), (bx, cy)], fill=(*AMBER, 220), width=4)
    if bx >= water_x:
        cav_r = max(14, int(52 * (1.0 - (bx - water_x) / max(1, stop_x - water_x))))
        draw.polygon([(bx + 18, cy), (water_x + 8, cy - cav_r), (water_x + 8, cy + cav_r)], outline=(*WHITE, 220), width=2)
        for sp in range(5):
            ang = -0.8 + sp * 0.4
            draw.line([(bx, cy), (bx + int(math.cos(ang) * 32), cy + int(math.sin(ang) * 32))], fill=(*CORAL, 240), width=2)
    draw.polygon([(bx - 22, cy - 8), (bx + 8, cy - 8), (bx + 24, cy), (bx + 8, cy + 8), (bx - 22, cy + 8)], fill=(*AMBER, 255), outline=(*WHITE, 250))
    _draw_line_y = cy + 86
    _draw_dashed_line(draw, (stop_x, tank_top + 55), (stop_x, tank_bot - 25), (*CORAL, 235), width=3, dash=10, gap=6)
    draw.text((stop_x + 14, _draw_line_y), "SHATTERS AT 1.2 M", font=_font("mono", 16), fill=(*CORAL, 255))

    bar_w = (x1 - x0 - 90) // 2
    _draw_meter_bar(draw, x0 + 25, y1 - 125, bar_w, 16, str(data.get("metric_label", "STOP DISTANCE")), _roll_number(str(data.get("metric_value", "1.2 METERS")), anim_t), 0.18 * eased, CORAL)
    _draw_meter_bar(draw, x0 + 65 + bar_w, y1 - 125, bar_w, 16, str(data.get("sub_label", "WATER DENSITY")), _roll_number(str(data.get("sub_value", "1,000X AIR")), anim_t), 0.96 * eased, CYAN)


def _mech_acoustic_resonance(
    draw: ImageDraw.ImageDraw,
    box: Tuple[int, int, int, int],
    data: Dict[str, Any],
    anim_t: float,
    phase_t: float,
    accent: Tuple[int, int, int],
) -> None:
    """556 Hz standing acoustic wave pushing crystal glass walls past elastic strain limit."""
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) // 2, y0 + 365
    eased = _ease_out(anim_t)
    mono = _font("mono", 18)

    stages = data.get("stages") or ["556 HZ TONE", "WALL FLEXES", "SHATTERS"]
    _draw_stage_strip(draw, x0 + 20, y0 + 14, (x1 - x0) - 40, stages, anim_t, accent)

    # Left speaker cone emitting continuous 556 Hz acoustic pressure rings
    spk_x = x0 + 125
    draw.polygon([(spk_x - 42, cy - 65), (spk_x + 12, cy - 95), (spk_x + 12, cy + 95), (spk_x - 42, cy + 65)], fill=(22, 36, 56, 240), outline=(*CYAN, 245), width=3)
    draw.text((spk_x - 52, cy + 110), "556 HZ", font=_font("headline", 22), fill=(*CYAN, 255))
    for w_idx in range(4):
        arc_r = int(55 + (((phase_t * 2.2 + w_idx * 0.25) % 1.0) * 240))
        draw.arc([spk_x - arc_r // 3, cy - arc_r, spk_x + arc_r, cy + arc_r], start=-42, end=42, fill=(*CYAN, 220), width=4)

    # Right wine crystal goblet flexing violently at resonant mode
    gx = x1 - 245
    flex = int(18 * math.sin(phase_t * math.tau * 5.0) * min(1.0, 0.35 + 0.65 * eased))
    bowl_top, bowl_bot = cy - 135, cy + 25
    pts_bowl = [
        (gx - 92 - flex, bowl_top),
        (gx - 78 - flex // 2, cy - 25),
        (gx - 12, bowl_bot),
        (gx + 12, bowl_bot),
        (gx + 78 + flex // 2, cy - 25),
        (gx + 92 + flex, bowl_top),
    ]
    draw.line(pts_bowl, fill=(*WHITE, 250), width=5)
    draw.line([(gx, bowl_bot), (gx, bowl_bot + 115)], fill=(*WHITE, 240), width=6)
    draw.line([(gx - 68, bowl_bot + 115), (gx + 68, bowl_bot + 115)], fill=(*WHITE, 240), width=6)
    if eased > 0.65:
        draw.line([(gx + 40, bowl_top + 18), (gx + 12, cy - 35), (gx + 48, cy - 10)], fill=(*CORAL, 255), width=4)
    _draw_centered(draw, "CRYSTAL WALL FLEXES PAST STRAIN LIMIT", cx, y1 - 180, _font("mono", 17), (*CORAL, 250))

    bar_w = (x1 - x0 - 90) // 2
    _draw_meter_bar(draw, x0 + 25, y1 - 125, bar_w, 16, str(data.get("metric_label", "RESONANCE")), _roll_number(str(data.get("metric_value", "556 HZ")), anim_t), 0.94 * eased, CYAN)
    _draw_meter_bar(draw, x0 + 65 + bar_w, y1 - 125, bar_w, 16, str(data.get("sub_label", "LOUDNESS")), _roll_number(str(data.get("sub_value", "105 DB")), anim_t), 0.92 * eased, CORAL)


def _mech_periscope_prisms(
    draw: ImageDraw.ImageDraw,
    box: Tuple[int, int, int, int],
    data: Dict[str, Any],
    anim_t: float,
    phase_t: float,
    accent: Tuple[int, int, int],
) -> None:
    """Submarine periscope: 45-degree twin prisms bending sunlight past watertight hull pressure."""
    x0, y0, x1, y1 = box
    cx = (x0 + x1) // 2
    eased = _ease_out(anim_t)
    mono = _font("mono", 18)

    stages = data.get("stages") or ["45° TOP PRISM", "OPTICAL TUBE", "WATERTIGHT EYE"]
    _draw_stage_strip(draw, x0 + 20, y0 + 14, (x1 - x0) - 40, stages, anim_t, accent)

    surf_y = y0 + 215
    draw.rectangle([x0 + 50, surf_y, x1 - 50, y1 - 195], fill=(8, 36, 68, 220), outline=(*CYAN, 180), width=2)
    draw.line([(x0 + 50, surf_y), (x1 - 50, surf_y)], fill=(*CYAN, 250), width=3)
    draw.text((x0 + 70, surf_y + 14), "OCEAN SURFACE (SEALED HULL BELOW)", font=_font("mono", 16), fill=(*CYAN, 240))

    # Vertical periscope optical mast
    tube_l, tube_r = cx - 34, cx + 34
    top_y, bot_y = y0 + 115, y1 - 225
    draw.rectangle([tube_l, top_y, tube_r, bot_y], fill=(22, 34, 54, 245), outline=(*WHITE, 235), width=3)
    # Top & bottom 45-degree optical prisms
    draw.polygon([(tube_l + 6, top_y + 8), (tube_r - 6, top_y + 8), (tube_r - 6, top_y + 62)], fill=(*CYAN, 210), outline=(*WHITE, 255))
    draw.polygon([(tube_l + 6, bot_y - 62), (tube_l + 6, bot_y - 8), (tube_r - 6, bot_y - 8)], fill=(*CYAN, 210), outline=(*WHITE, 255))

    # Animated light beam bouncing 90 deg down mast and 90 deg to viewer eye
    ray_pts = [(x0 + 80, top_y + 34), (cx, top_y + 34), (cx, bot_y - 34), (x1 - 115, bot_y - 34)]
    draw.line(ray_pts, fill=(*AMBER, 250), width=5)
    pulse_u = (phase_t * 1.5) % 1.0
    if pulse_u < 0.30:
        u = pulse_u / 0.30
        px, py = int((x0 + 80) + u * (cx - (x0 + 80))), top_y + 34
    elif pulse_u < 0.72:
        u = (pulse_u - 0.30) / 0.42
        px, py = cx, int((top_y + 34) + u * ((bot_y - 34) - (top_y + 34)))
    else:
        u = (pulse_u - 0.72) / 0.28
        px, py = int(cx + u * ((x1 - 115) - cx)), bot_y - 34
    draw.ellipse([px - 9, py - 9, px + 9, py + 9], fill=(*WHITE, 255), outline=(*AMBER, 255), width=2)

    draw.text((x0 + 75, top_y + 2), "HORIZON LIGHT", font=_font("mono", 16), fill=(*AMBER, 250))
    draw.text((cx + 56, top_y + 22), "45° PRISM #1", font=_font("mono", 16), fill=(*CYAN, 250))
    draw.text((cx + 56, bot_y - 68), "45° PRISM #2", font=_font("mono", 16), fill=(*CYAN, 250))

    bar_w = (x1 - x0 - 90) // 2
    _draw_meter_bar(draw, x0 + 25, y1 - 125, bar_w, 16, str(data.get("metric_label", "PRISM ANGLE")), _roll_number(str(data.get("metric_value", "45 DEGREES")), anim_t), 0.90 * eased, CYAN)
    _draw_meter_bar(draw, x0 + 65 + bar_w, y1 - 125, bar_w, 16, str(data.get("sub_label", "MAST LENGTH")), _roll_number(str(data.get("sub_value", "18 METERS")), anim_t), 0.85 * eased, AMBER)


def _mech_parachute_drag(
    draw: ImageDraw.ImageDraw,
    box: Tuple[int, int, int, int],
    data: Dict[str, Any],
    anim_t: float,
    phase_t: float,
    accent: Tuple[int, int, int],
) -> None:
    """200 km/h terminal freefall vs 10x canopy area deceleration down to safe 18 km/h landing."""
    x0, y0, x1, y1 = box
    cx = (x0 + x1) // 2
    eased = _ease_out(anim_t)
    mono = _font("mono", 18)

    stages = data.get("stages") or ["200 KM/H DROP", "10X CANOPY", "18 KM/H LAND"]
    _draw_stage_strip(draw, x0 + 20, y0 + 14, (x1 - x0) - 40, stages, anim_t, accent)

    # Left column: closed freefall (200 km/h); Right column: open canopy (18 km/h)
    lx = (x0 + cx) // 2
    rx = (cx + x1) // 2
    draw.line([(cx, y0 + 115), (cx, y1 - 185)], fill=(*GRID_DIM, 180), width=2)

    # Left freefall
    dy_l = int(y0 + 185 + ((phase_t * 2.1) % 1.0) * 260)
    draw.ellipse([lx - 18, dy_l - 18, lx + 18, dy_l + 18], fill=(*CORAL, 240), outline=(*WHITE, 250), width=2)
    _draw_arrow(draw, (lx, dy_l + 28), (lx, dy_l + 110), (*CORAL, 250), width=5, head_len=14)
    _draw_centered(draw, "FREEFALL: 200 KM/H", lx, y0 + 125, mono, (*CORAL, 250))

    # Right open canopy (10x air drag upward arrows)
    bob_r = int(8 * math.sin(phase_t * math.tau))
    cy_r = y0 + 355 + bob_r
    draw.chord([rx - 140, cy_r - 115, rx + 140, cy_r + 55], start=180, end=360, fill=(16, 185, 129, 175), outline=(*MINT, 255), width=4)
    for sx in (-110, -45, 45, 110):
        draw.line([(rx + sx, cy_r - 30), (rx, cy_r + 95)], fill=(*MUTED, 215), width=2)
    draw.ellipse([rx - 16, cy_r + 92, rx + 16, cy_r + 124], fill=(*MINT, 250), outline=(*WHITE, 255), width=2)
    _draw_arrow(draw, (rx, cy_r - 130), (rx, cy_r - 182), (*MINT, 250), width=5, head_len=14)
    _draw_centered(draw, "OPEN CANOPY: 18 KM/H", rx, y0 + 120, mono, (*MINT, 250))

    _draw_centered(draw, "10X SURFACE AREA EXPANSION = 4G AIR BRAKE", cx, y1 - 180, _font("mono", 17), (*AMBER, 250))

    bar_w = (x1 - x0 - 90) // 2
    _draw_meter_bar(draw, x0 + 25, y1 - 125, bar_w, 16, str(data.get("metric_label", "FREEFALL SPEED")), _roll_number(str(data.get("metric_value", "200 KM/H")), anim_t), 0.95 * eased, CORAL)
    _draw_meter_bar(draw, x0 + 65 + bar_w, y1 - 125, bar_w, 16, str(data.get("sub_label", "LANDING SPEED")), _roll_number(str(data.get("sub_value", "18 KM/H")), anim_t), 0.14 * eased, MINT)


def _mech_universal_xray(
    draw: ImageDraw.ImageDraw,
    box: Tuple[int, int, int, int],
    data: Dict[str, Any],
    anim_t: float,
    phase_t: float,
    accent: Tuple[int, int, int],
) -> None:
    """Universal V12 X-Ray Telemetry Radar & Scale Comparator for general science/money/mind topics."""
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) // 2, y0 + 365
    eased = _ease_out(anim_t)
    mono = _font("mono", 18)

    stages = data.get("stages") or ["BASELINE", "HIDDEN SCALE", "VERIFIED LIMIT"]
    _draw_stage_strip(draw, x0 + 20, y0 + 14, (x1 - x0) - 40, stages, anim_t, accent)

    # Rotating concentric X-Ray telemetry rings + sweeping radar vector
    for r_ring, col_r in ((158, CYAN), (108, accent), (58, MINT)):
        _draw_dashed_ellipse(draw, cx, cy, r_ring, r_ring, (*col_r, 215), width=3, segments=16, phase=phase_t * 2.4)
    ang = phase_t * math.tau * 1.5
    draw.line([(cx, cy), (cx + int(math.cos(ang) * 155), cy + int(math.sin(ang) * 155))], fill=(*WHITE, 240), width=3)
    draw.ellipse([cx - 14, cy - 14, cx + 14, cy + 14], fill=(*accent, 255), outline=(*WHITE, 255), width=2)

    m_val = _roll_number(str(data.get("metric_value", "1,000X")), anim_t)
    s_val = _roll_number(str(data.get("sub_value", "VERIFIED")), anim_t)
    _draw_centered(draw, str(data.get("metric_label", "PRIMARY BENCHMARK")).upper(), cx, cy + 182, mono, (*MUTED, 240))
    _draw_centered(draw, m_val, cx, cy + 212, _fit_font(draw, m_val, "headline", 54, x1 - x0 - 80, min_size=30), (*WHITE, 255))

    bar_w = (x1 - x0 - 90) // 2
    _draw_meter_bar(draw, x0 + 25, y1 - 125, bar_w, 16, str(data.get("metric_label", "KEY METRIC")), m_val, 0.92 * eased, accent)
    _draw_meter_bar(draw, x0 + 65 + bar_w, y1 - 125, bar_w, 16, str(data.get("sub_label", "SCALE LIMIT")), s_val, 0.88 * eased, MINT)


V7_MECHANISM_RENDERERS = {
    "mech_elevator_brake": _mech_elevator_brake,
    "mech_sr71_blackbird": _mech_sr71_blackbird,
    "mech_train_wheel_cone": _mech_train_wheel_cone,
    "mech_airplane_window": _mech_airplane_window,
    "mech_volcano_eruption": _mech_volcano_eruption,
    "mech_bridge_teeth": _mech_bridge_teeth,
    "mech_nuclear_sub": _mech_nuclear_sub,
    "mech_diver_oxygen": _mech_diver_oxygen,
    "mech_cargo_ship": _mech_cargo_ship,
    "mech_spacesuit_layers": _mech_spacesuit_layers,
    "mech_dam_arch": _mech_dam_arch,
    "mech_bulletproof_glass": _mech_bulletproof_glass,
    "mech_helicopter_autorotation": _mech_helicopter_autorotation,
    "mech_golf_dimples": _mech_golf_dimples,
    "mech_crumple_zone": _mech_crumple_zone,
    "mech_siphon_trap": _mech_siphon_trap,
    "mech_microwave_faraday": _mech_microwave_faraday,
    "mech_induction_eddy": _mech_induction_eddy,
    "mech_noise_cancel_wave": _mech_noise_cancel_wave,
    "mech_thermos_vacuum": _mech_thermos_vacuum,
    "mech_tesla_valve": _mech_tesla_valve,
    "mech_ice_nanolayer": _mech_ice_nanolayer,
    "mech_quicksand_buoyancy": _mech_quicksand_buoyancy,
    "mech_abyss_cannonball": _mech_abyss_cannonball,
    "mech_powerline_bird": _mech_powerline_bird,
    "mech_paper_moon_fold": _mech_paper_moon_fold,
    "mech_coin_blackhole": _mech_coin_blackhole,
    "mech_waterjet_mach3": _mech_waterjet_mach3,
    "mech_sleep_brain": _mech_sleep_brain,
    "mech_f1_blink_race": _mech_f1_blink_race,
    "mech_earth_core_gold": _mech_earth_core_gold,
    "mech_water_bullet_drag": _mech_water_bullet_drag,
    "mech_acoustic_resonance": _mech_acoustic_resonance,
    "mech_periscope_prisms": _mech_periscope_prisms,
    "mech_parachute_drag": _mech_parachute_drag,
    "mech_universal_xray": _mech_universal_xray,
}
