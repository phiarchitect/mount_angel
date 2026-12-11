"""Native 2560x1440 QHD architectural monograph graphics & motion-frame renderer.

Renders crisp Fira Sans / FiraCode typography, Ken Burns plates, animated horizontal
Before/After & Photo-Match split wipes, chronological git-history time-lapse overlays,
and custom technical infographics (IngeTrazo MCP Bridge, Cascade Azimuth Compass,
Animated Beat-to-Bar Musical Score Timeline, Animated GPU Chip Benchmarks, Fabrica Loop).
"""

from __future__ import annotations

import math
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 2560, 1440

# Architectural monograph color palette
BG_DARK = (13, 16, 22)
PANEL_BG = (20, 25, 34)
BORDER_SUB = (46, 56, 72)
TEXT_MAIN = (242, 237, 228)
TEXT_MUTED = (168, 178, 192)
ACCENT_GOLD = (232, 184, 112)
ACCENT_TERRA = (204, 108, 76)
ACCENT_CYAN = (104, 188, 224)
ACCENT_GREEN = (122, 196, 138)

FONT_SANS_BOLD = "/usr/share/fonts/opentype/fira/FiraSans-Bold.otf"
FONT_SANS_SEMI = "/usr/share/fonts/opentype/fira/FiraSans-SemiBold.otf"
FONT_SANS_MED = "/usr/share/fonts/opentype/fira/FiraSans-Medium.otf"
FONT_SANS_REG = "/usr/share/fonts/opentype/fira/FiraSans-Regular.otf"
FONT_MONO_BOLD = "/home/phi/.local/share/fonts/FiraCodeNerdFont-Bold.ttf"
FONT_MONO_MED = "/home/phi/.local/share/fonts/FiraCodeNerdFont-Medium.ttf"


@lru_cache(maxsize=64)
def get_font(path: str, size: int) -> ImageFont.FreeTypeFont:
    p = Path(path)
    if not p.exists():
        return ImageFont.load_default()
    return ImageFont.truetype(str(p), size)


def smoothstep(e0: float, e1: float, x: float) -> float:
    t = max(0.0, min(1.0, (x - e0) / max(1e-6, e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


@lru_cache(maxsize=96)
def load_image_rgb(path_str: str) -> Image.Image:
    return Image.open(path_str).convert("RGB")


def fit_image_canvas(
    img: Image.Image,
    target_w: int = W,
    target_h: int = H,
    *,
    mode: str = "cover",
    zoom: float = 1.0,
    pan: tuple[float, float] = (0.0, 0.0),
    bg: tuple[int, int, int] = BG_DARK,
) -> Image.Image:
    """Fit `img` cleanly into `(target_w, target_h)` via `cover` (full-bleed) or `contain`."""
    iw, ih = img.size
    if mode == "cover":
        scale = max(target_w / iw, target_h / ih) * zoom
        nw, nh = max(target_w, round(iw * scale)), max(target_h, round(ih * scale))
        resized = img.resize((nw, nh), Image.Resampling.LANCZOS)
        max_dx = max(0, nw - target_w)
        max_dy = max(0, nh - target_h)
        cx = int(max_dx * (0.5 + 0.5 * max(-1.0, min(1.0, pan[0]))))
        cy = int(max_dy * (0.5 + 0.5 * max(-1.0, min(1.0, pan[1]))))
        return resized.crop((cx, cy, cx + target_w, cy + target_h))

    # Contain mode with refined matte padding
    pad_x, pad_y = int(target_w * 0.04), int(target_h * 0.09)
    avail_w = target_w - 2 * pad_x
    avail_h = target_h - 2 * pad_y
    scale = min(avail_w / iw, avail_h / ih) * zoom
    nw, nh = max(1, round(iw * scale)), max(1, round(ih * scale))
    resized = img.resize((nw, nh), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", (target_w, target_h), bg)
    ox = (target_w - nw) // 2 + int(pan[0] * pad_x * 0.4)
    oy = (target_h - nh) // 2 - int(target_h * 0.015) + int(pan[1] * pad_y * 0.4)
    # Subtle drop border
    draw = ImageDraw.Draw(canvas)
    draw.rectangle((ox - 3, oy - 3, ox + nw + 2, oy + nh + 2), outline=BORDER_SUB, width=3)
    canvas.paste(resized, (ox, oy))
    return canvas


def _draw_pill(
    draw: ImageDraw.ImageDraw,
    xy: tuple[int, int],
    text: str,
    font: ImageFont.FreeTypeFont,
    *,
    fill: tuple[int, int, int, int],
    text_color: tuple[int, int, int, int],
    outline: tuple[int, int, int, int] | None = None,
    pad_x: int = 22,
    pad_y: int = 11,
    anchor_right: bool = False,
) -> tuple[int, int, int, int]:
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x, y = xy
    if anchor_right:
        x = x - (tw + 2 * pad_x)
    rect = (x, y, x + tw + 2 * pad_x, y + th + 2 * pad_y)
    draw.rounded_rectangle(rect, radius=10, fill=fill, outline=outline, width=2 if outline else 0)
    draw.text((x + pad_x, y + pad_y - bbox[1]), text, font=font, fill=text_color)
    return rect


def build_chrome_overlay(
    act_badge: str,
    title: str,
    subtitle: str = "",
    *,
    tag_pill: str | None = None,
    progress: tuple[int, int, str] | None = None,
) -> Image.Image:
    """Create a transparent 2560x1440 RGBA architectural HUD overlay for plates & live video clips."""
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    # Subtle bottom gradient band so typography reads razor-sharp without muddying the frame
    arr = np.zeros((H, W, 4), dtype=np.uint8)
    band_h = 220
    y_grad = np.linspace(0.0, 1.0, band_h, dtype=np.float32) ** 1.4
    alpha_band = (y_grad * 198.0).astype(np.uint8)
    arr[H - band_h :, :, 0] = 10
    arr[H - band_h :, :, 1] = 13
    arr[H - band_h :, :, 2] = 18
    arr[H - band_h :, :, 3] = alpha_band[:, None]
    # Soft top subtle band
    top_h = 110
    t_grad = np.linspace(1.0, 0.0, top_h, dtype=np.float32) ** 1.6
    arr[:top_h, :, 0] = 10
    arr[:top_h, :, 1] = 13
    arr[:top_h, :, 2] = 18
    arr[:top_h, :, 3] = (t_grad * 130.0).astype(np.uint8)[:, None]
    ov = Image.fromarray(arr, mode="RGBA")
    draw = ImageDraw.Draw(ov)

    f_badge = get_font(FONT_MONO_BOLD, 24)
    f_title = get_font(FONT_SANS_SEMI, 42)
    f_sub = get_font(FONT_MONO_MED, 24)
    f_tag = get_font(FONT_MONO_BOLD, 28)

    if act_badge:
        _draw_pill(
            draw,
            (54, 42),
            act_badge.upper(),
            f_badge,
            fill=(15, 20, 28, 210),
            text_color=(*ACCENT_GOLD, 255),
            outline=(*ACCENT_GOLD, 160),
            pad_x=18,
            pad_y=9,
        )

    if tag_pill:
        _draw_pill(
            draw,
            (W - 54, 42),
            tag_pill,
            f_tag,
            fill=(15, 20, 28, 224),
            text_color=(*TEXT_MAIN, 255),
            outline=(*ACCENT_CYAN, 190),
            pad_x=22,
            pad_y=10,
            anchor_right=True,
        )

    # Bottom-left architectural caption block with subtle gold accent bar
    if title or subtitle:
        bar_y0 = H - 146 if subtitle else H - 108
        draw.rectangle((54, bar_y0, 61, H - 48), fill=(*ACCENT_GOLD, 245))
        if title:
            draw.text((80, bar_y0 - 4), title, font=f_title, fill=(*TEXT_MAIN, 255))
        if subtitle:
            draw.text((80, H - 84), subtitle, font=f_sub, fill=(*TEXT_MUTED, 240))

    # Optional bottom-right step progression bar (for git time-lapses & H-column passes)
    if progress is not None:
        step_i, step_n, step_lbl = progress
        bar_w = 420
        bx0 = W - 54 - bar_w
        by0 = H - 72
        draw.text((bx0, by0 - 36), step_lbl, font=f_sub, fill=(*ACCENT_GOLD, 250))
        draw.rounded_rectangle((bx0, by0, bx0 + bar_w, by0 + 14), radius=7, fill=(40, 48, 62, 210))
        fill_w = max(14, int(bar_w * (step_i + 1) / max(1, step_n)))
        draw.rounded_rectangle((bx0, by0, bx0 + fill_w, by0 + 14), radius=7, fill=(*ACCENT_GOLD, 245))

    return ov


def composite_rgba(base_rgb: Image.Image, overlay_rgba: Image.Image) -> Image.Image:
    return Image.alpha_composite(base_rgb.convert("RGBA"), overlay_rgba).convert("RGB")


def make_plate_frame(
    img_path: Path,
    act_badge: str,
    title: str,
    subtitle: str = "",
    *,
    fit: str = "cover",
    zoom: float = 1.0,
    pan: tuple[float, float] = (0.0, 0.0),
    tag_pill: str | None = None,
    progress: tuple[int, int, str] | None = None,
) -> Image.Image:
    base = fit_image_canvas(load_image_rgb(str(img_path)), W, H, mode=fit, zoom=zoom, pan=pan)
    ov = build_chrome_overlay(act_badge, title, subtitle, tag_pill=tag_pill, progress=progress)
    return composite_rgba(base, ov)


def make_split_pair_frame(
    left_path: Path,
    right_path: Path,
    left_label: str,
    right_label: str,
    act_badge: str,
    title: str,
    subtitle: str = "",
    *,
    zoom: float = 1.0,
) -> Image.Image:
    canvas = Image.new("RGB", (W, H), BG_DARK)
    pad_x, top_y, bot_y, gap = 64, 128, 178, 36
    card_w = (W - 2 * pad_x - gap) // 2
    card_h = H - top_y - bot_y

    l_img = fit_image_canvas(load_image_rgb(str(left_path)), card_w, card_h, mode="cover", zoom=zoom)
    r_img = fit_image_canvas(load_image_rgb(str(right_path)), card_w, card_h, mode="cover", zoom=zoom)

    lx, rx = pad_x, pad_x + card_w + gap
    canvas.paste(l_img, (lx, top_y))
    canvas.paste(r_img, (rx, top_y))

    ov = build_chrome_overlay(act_badge, title, subtitle)
    draw = ImageDraw.Draw(ov)
    draw.rectangle((lx, top_y, lx + card_w, top_y + card_h), outline=(*BORDER_SUB, 220), width=3)
    draw.rectangle((rx, top_y, rx + card_w, top_y + card_h), outline=(*ACCENT_GOLD, 200), width=3)

    f_lbl = get_font(FONT_MONO_BOLD, 24)
    _draw_pill(draw, (lx + 18, top_y + 18), left_label, f_lbl, fill=(14, 18, 26, 220), text_color=(*TEXT_MAIN, 255))
    _draw_pill(
        draw,
        (rx + 18, top_y + 18),
        right_label,
        f_lbl,
        fill=(14, 18, 26, 220),
        text_color=(*ACCENT_GOLD, 255),
        outline=(*ACCENT_GOLD, 160),
    )
    return composite_rgba(canvas, ov)


def render_wipe_frame_np(
    left_arr: np.ndarray,
    right_arr: np.ndarray,
    t_norm: float,
    left_label: str,
    right_label: str,
    overlay_rgba: Image.Image,
) -> np.ndarray:
    """Render one animated horizontal split-wipe frame (returns uint8 HxWx3)."""
    # Smooth cinematic sweep: start 0.14 -> sweep to 0.88 -> settle at 0.50 (or right reveal)
    if t_norm < 0.65:
        u = smoothstep(0.05, 0.62, t_norm)
        split_f = 0.12 + 0.78 * u
    else:
        u = smoothstep(0.68, 0.96, t_norm)
        split_f = 0.90 - 0.36 * u
    split_x = max(4, min(W - 4, int(W * split_f)))

    frame = right_arr.copy()
    frame[:, :split_x, :] = left_arr[:, :split_x, :]
    # Gleaming warm gold wipe divider bar (4 px)
    frame[:, max(0, split_x - 2) : min(W, split_x + 2), 0] = ACCENT_GOLD[0]
    frame[:, max(0, split_x - 2) : min(W, split_x + 2), 1] = ACCENT_GOLD[1]
    frame[:, max(0, split_x - 2) : min(W, split_x + 2), 2] = ACCENT_GOLD[2]

    im = Image.fromarray(frame, mode="RGB").convert("RGBA")
    im = Image.alpha_composite(im, overlay_rgba)
    draw = ImageDraw.Draw(im)
    f_lbl = get_font(FONT_MONO_BOLD, 26)
    if split_x > 280:
        _draw_pill(
            draw,
            (54, 114),
            left_label,
            f_lbl,
            fill=(14, 18, 26, 222),
            text_color=(*TEXT_MAIN, 255),
            outline=(*BORDER_SUB, 200),
        )
    if W - split_x > 280:
        _draw_pill(
            draw,
            (W - 54, 114),
            right_label,
            f_lbl,
            fill=(14, 18, 26, 222),
            text_color=(*ACCENT_GOLD, 255),
            outline=(*ACCENT_GOLD, 180),
            anchor_right=True,
        )
    return np.asarray(im.convert("RGB"), dtype=np.uint8)


def make_title_card_frame(
    bg_path: Path,
    kicker: str,
    headline: str,
    subline: str,
    *,
    dim: float = 0.34,
    zoom: float = 1.02,
    credits_lines: list[str] | None = None,
) -> Image.Image:
    base = fit_image_canvas(load_image_rgb(str(bg_path)), W, H, mode="cover", zoom=zoom)
    arr = (np.asarray(base, dtype=np.float32) * dim).astype(np.uint8)
    im = Image.fromarray(arr, mode="RGB").convert("RGBA")
    draw = ImageDraw.Draw(im)

    f_kick = get_font(FONT_MONO_BOLD, 28)
    f_head = get_font(FONT_SANS_BOLD, 74)
    f_sub = get_font(FONT_SANS_REG, 36)
    f_cred = get_font(FONT_MONO_MED, 25)

    cx = W // 2
    y_k = 440 if not credits_lines else 310
    draw.text((cx, y_k), kicker.upper(), font=f_kick, fill=(*ACCENT_GOLD, 255), anchor="mm")
    draw.rectangle((cx - 120, y_k + 34, cx + 120, y_k + 38), fill=(*ACCENT_GOLD, 210))

    # Wrap headline cleanly on `\n`
    lines = headline.split("\n")
    y_h = y_k + 120
    for ln in lines:
        draw.text((cx, y_h), ln, font=f_head, fill=(*TEXT_MAIN, 255), anchor="mm")
        y_h += 92

    if subline:
        y_s = y_h + 30
        for sln in subline.split("\n"):
            draw.text((cx, y_s), sln, font=f_sub, fill=(*TEXT_MUTED, 250), anchor="mm")
            y_s += 50

    if credits_lines:
        y_c = y_h + 130
        for cln in credits_lines:
            draw.text((cx, y_c), cln, font=f_cred, fill=(*ACCENT_GOLD, 235), anchor="mm")
            y_c += 46

    return im.convert("RGB")


# =============================================================================
# CUSTOM TECHNICAL INFOGRAPHICS (LIVE ANIMATED AT 30 FPS)
# =============================================================================


def render_mcp_bridge_frame(stage1_path: Path, stage3_path: Path, t_norm: float) -> Image.Image:
    """IngeTrazo Live MCP Bridge architecture & watertight loop diagram."""
    canvas = Image.new("RGB", (W, H), BG_DARK)
    draw = ImageDraw.Draw(canvas)

    f_h = get_font(FONT_SANS_BOLD, 48)
    f_m = get_font(FONT_MONO_BOLD, 26)
    f_s = get_font(FONT_SANS_REG, 27)
    f_code = get_font(FONT_MONO_MED, 23)

    # Top title
    draw.text((70, 128), "Live Parametric CAD Loop — The IngeTrazo MCP Bridge", font=f_h, fill=TEXT_MAIN)
    draw.text(
        (70, 192),
        "Code builds geometry inside the live BIM viewport, verifies unpaired == 0 solids, and captures locked-camera proofs.",
        font=f_s,
        fill=TEXT_MUTED,
    )

    # 4 connected pipeline boxes across upper-middle band
    nodes = [
        ("1. PARAMETRIC PYTHON", "ingetrazo_3d/components/*.py", "WP #3A–#10 · 8 Capas layers", ACCENT_GOLD),
        ("2. INGETRAZO MCP BRIDGE", "run_python() · query_model()", "screenshot() · undo / redo", ACCENT_CYAN),
        ("3. WATERTIGHT SOLID GATE", "core.solids.solid_report()", "open == 0 · unpaired == 0", ACCENT_GREEN),
        ("4. DUAL SCENE GRAPH", ".igz BIM + WebGL2 + Cycles", "Single source of truth", ACCENT_TERRA),
    ]
    bx0, by0, bw, bh, gap = 70, 272, 560, 224, 58
    active_idx = int(t_norm * 4.0) % 4
    for i, (ntitle, ncode, nsub, col) in enumerate(nodes):
        x0 = bx0 + i * (bw + gap)
        is_hi = i == active_idx
        draw.rounded_rectangle(
            (x0, by0, x0 + bw, by0 + bh),
            radius=16,
            fill=(26, 33, 46) if is_hi else PANEL_BG,
            outline=col if is_hi else BORDER_SUB,
            width=4 if is_hi else 2,
        )
        draw.rectangle((x0 + 24, by0 + 26, x0 + 34, by0 + 60), fill=col)
        draw.text((x0 + 50, by0 + 28), ntitle, font=f_m, fill=col)
        draw.text((x0 + 26, by0 + 96), ncode, font=f_code, fill=TEXT_MAIN)
        draw.text((x0 + 26, by0 + 150), nsub, font=f_s, fill=TEXT_MUTED)
        if i < len(nodes) - 1:
            ax0, ax1, ay = x0 + bw + 8, x0 + bw + gap - 10, by0 + bh // 2
            draw.line((ax0, ay, ax1, ay), fill=ACCENT_GOLD, width=5)
            draw.polygon([(ax1, ay), (ax1 - 16, ay - 11), (ax1 - 16, ay + 11)], fill=ACCENT_GOLD)

    # Bottom half: Live MCP console snippet (left) + Stage 1 & Stage 3 cutaway renders (right)
    tx0, ty0, tw, th = 70, 548, 860, 680
    draw.rounded_rectangle((tx0, ty0, tx0 + tw, ty0 + th), radius=16, fill=(14, 18, 25), outline=BORDER_SUB, width=2)
    draw.text((tx0 + 28, ty0 + 24), "MCP SESSION · ingetrazo (live viewport)", font=f_m, fill=ACCENT_CYAN)
    code_lines = [
        "> call_mcp_tool('ingetrazo', 'run_python', {",
        "    'code': 'build_ingetrazo_library.rebuild()'",
        "  })",
        "  [ok] 8 layers · 115 instanced components",
        "",
        "> call_mcp_tool('ingetrazo', 'query_model', {",
        "    'audit': 'solids'",
        "  })",
        "  [PASS] Level_1_Base       unpaired=0",
        "  [PASS] Level_3_Reading    unpaired=0",
        "  [PASS] Roof_DaylightScoop unpaired=0",
        "  [PASS] Campus_Buildings   shared_tangent=0",
        "",
        "> call_mcp_tool('ingetrazo', 'screenshot', {",
        "    'preset': 'section_aa_red_poche'",
        "  })",
        "  [ok] Saved locked camera proof -> verify",
    ]
    cy = ty0 + 82
    for ln in code_lines:
        col = ACCENT_GREEN if "[PASS]" in ln or "[ok]" in ln else (ACCENT_GOLD if ln.startswith(">") else TEXT_MAIN)
        draw.text((tx0 + 28, cy), ln, font=f_code, fill=col)
        cy += 34

    # Right side: Stage 1 -> Stage 3 real IngeTrazo cutaway snapshots
    im1 = fit_image_canvas(load_image_rgb(str(stage1_path)), 720, 680, mode="cover")
    im3 = fit_image_canvas(load_image_rgb(str(stage3_path)), 720, 680, mode="cover")
    canvas.paste(im1, (980, 548))
    canvas.paste(im3, (1740, 548))
    draw.rectangle((980, 548, 1700, 1228), outline=BORDER_SUB, width=3)
    draw.rectangle((1740, 548, 2460, 1228), outline=ACCENT_GOLD, width=3)

    ov = build_chrome_overlay(
        "ACT II · ITERATING IN CODE",
        "IngeTrazo MCP Bridge — Executable Architecture",
        "Direct Python execution, topological solid verification (unpaired == 0), and locked camera sweeps",
        tag_pill="MCP · LIVE BIM",
    )
    od = ImageDraw.Draw(ov)
    _draw_pill(od, (998, 566), "EARLY STRUCTURAL SHELL", f_m, fill=(14, 18, 26, 220), text_color=(*TEXT_MAIN, 255))
    _draw_pill(od, (1758, 566), "FULL WATERTIGHT ENCLOSURE", f_m, fill=(14, 18, 26, 220), text_color=(*ACCENT_GOLD, 255))
    return composite_rgba(canvas, ov)


def render_cascade_compass_frame(alcove_path: Path, hood_bluff_path: Path, t_norm: float) -> Image.Image:
    """True-North (+26.81 deg NNE) & Cascade Range Mountain Placement Compass."""
    canvas = Image.new("RGB", (W, H), BG_DARK)
    draw = ImageDraw.Draw(canvas)

    f_h = get_font(FONT_SANS_BOLD, 46)
    f_m = get_font(FONT_MONO_BOLD, 25)
    f_s = get_font(FONT_SANS_REG, 26)

    draw.text((70, 120), "Geodetic Sky & Cascade Range Horizon Calibration", font=f_h, fill=TEXT_MAIN)
    draw.text(
        (70, 182),
        "45.0579° N, 122.7755° W · Building Reference North rotated +26.81° CW (NNE) from True North",
        font=f_s,
        fill=TEXT_MUTED,
    )

    # Left panel: crisp vector azimuth compass (shifted left so right-side labels have 390+ px clearance)
    cx, cy, R = 460, 775, 325
    f_xs = get_font(FONT_MONO_MED, 20)
    draw.rounded_rectangle((70, 252, 1190, 1226), radius=18, fill=PANEL_BG, outline=BORDER_SUB, width=2)
    for r_ring in (R, int(R * 0.68), int(R * 0.36)):
        draw.ellipse((cx - r_ring, cy - r_ring, cx + r_ring, cy + r_ring), outline=(44, 54, 70), width=2)

    # True North & East axes
    draw.line((cx, cy - R - 20, cx, cy + R + 20), fill=(68, 82, 102), width=2)
    draw.line((cx - R - 20, cy, cx + R + 20, cy), fill=(68, 82, 102), width=2)
    draw.text((cx, cy - R - 42), "TRUE NORTH (0°)", font=f_m, fill=TEXT_MUTED, anchor="mm")
    draw.text((cx + R + 16, cy), "E 90°", font=f_xs, fill=TEXT_MUTED, anchor="lm")

    # Building Reference North (+26.81 deg CW) with clean angle wedge arc (zero collision with peaks)
    ref_rad = math.radians(26.81)
    rx = cx + int((R + 14) * math.sin(ref_rad))
    ry = cy - int((R + 14) * math.cos(ref_rad))
    draw.line((cx, cy, rx, ry), fill=ACCENT_CYAN, width=4)
    arc_r = 155
    draw.arc((cx - arc_r, cy - arc_r, cx + arc_r, cy + arc_r), start=-90, end=-63, fill=ACCENT_CYAN, width=3)
    draw.text((cx + 38, cy - 178), "+26.81°", font=f_xs, fill=ACCENT_CYAN)
    draw.rounded_rectangle((98, 1138, 636, 1196), radius=10, fill=(18, 28, 40), outline=ACCENT_CYAN, width=2)
    draw.text((120, 1154), "REF NORTH: +26.81° CW (NNE)", font=f_m, fill=ACCENT_CYAN)

    # Exact Cascade Volcano Azimuths from Mount Angel Abbey (explicit non-overlapping label positions)
    peaks = [
        ("Mt. St. Helens", "20.3° · 133.3 km", 20.3, ACCENT_CYAN, (592, 424)),
        ("Mt. Adams", "38.4° · 161.8 km", 38.4, ACCENT_CYAN, (686, 514)),
        ("MT. HOOD", "67.1° · 92.7 km · Alcove", 67.07, ACCENT_GOLD, (782, 622)),
        ("Mt. Jefferson", "118.8° · 90.0 km · Lounge", 118.8, ACCENT_TERRA, (774, 922)),
    ]
    reveal = smoothstep(0.05, 0.72, t_norm)
    for idx, (pname, psub, az_deg, col, (lx, ly)) in enumerate(peaks):
        rad = math.radians(az_deg)
        ray_len = int(R * (0.35 + 0.65 * min(1.0, reveal * 1.4 - idx * 0.12)))
        px = cx + int(ray_len * math.sin(rad))
        py = cy - int(ray_len * math.cos(rad))
        w_line = 6 if "HOOD" in pname else 3
        draw.line((cx, cy, px, py), fill=col, width=w_line)
        draw.ellipse((px - 10, py - 10, px + 10, py + 10), fill=col)
        draw.text((lx, ly), pname, font=f_m, fill=col)
        draw.text((lx, ly + 30), psub, font=f_xs, fill=TEXT_MUTED)

    # Library marker at center
    draw.ellipse((cx - 14, cy - 14, cx + 14, cy + 14), fill=ACCENT_GOLD, outline=BG_DARK, width=3)

    # Right stacked real renders: H-Column D Mt. Hood Alcove (top) & Phase 2 Mt. Hood Vista (bottom)
    im_top = fit_image_canvas(load_image_rgb(str(alcove_path)), 1230, 468, mode="cover")
    # Crop from top of frame_0008 so Mount Hood's snowy peak over the conical skylights is 100% unobstructed
    raw_bot = load_image_rgb(str(hood_bluff_path))
    bot_scaled = raw_bot.resize((1230, round(raw_bot.height * (1230 / raw_bot.width))), Image.Resampling.LANCZOS)
    im_bot = bot_scaled.crop((0, 0, 1230, min(468, bot_scaled.height)))
    if im_bot.height < 468:
        im_bot = fit_image_canvas(raw_bot, 1230, 468, mode="cover")
    canvas.paste(im_top, (1250, 252))
    canvas.paste(im_bot, (1250, 756))
    draw.rectangle((1250, 252, 2480, 720), outline=ACCENT_GOLD, width=3)
    draw.rectangle((1250, 756, 2480, 1224), outline=ACCENT_CYAN, width=3)

    ov = build_chrome_overlay(
        "ACT IV · SKY, MOUNTAINS & BROAD SITE",
        "True Geodesy — Placing the Cascade Range on the Horizon",
        "26.81° NNE grid lock aligns Mount Hood dead-center in H-Column D's reading-room alcove & above Mount Angel Butte",
        tag_pill="45.0579° N · 122.7755° W",
    )
    od = ImageDraw.Draw(ov)
    _draw_pill(od, (1268, 270), "H-COL D ALCOVE · MT. HOOD AT 67.07° ENE", f_m, fill=(14, 18, 26, 224), text_color=(*ACCENT_GOLD, 255))
    _draw_pill(od, (1268, 1152), "PHASE 2 CYCLES · MT. HOOD OVER CONICAL SKYLIGHTS", f_m, fill=(14, 18, 26, 224), text_color=(*ACCENT_CYAN, 255))
    return composite_rgba(canvas, ov)


def render_music_timeline_frame(t_norm: float, *, spotlight: bool = False) -> Image.Image:
    """Live 30 fps animated Beat-to-Bar D-Modal Musical Composition & Camera Sync Diagram."""
    canvas = Image.new("RGB", (W, H), BG_DARK)
    draw = ImageDraw.Draw(canvas)

    f_h = get_font(FONT_SANS_BOLD, 48)
    f_m = get_font(FONT_MONO_BOLD, 25)
    f_s = get_font(FONT_SANS_REG, 27)
    f_sm = get_font(FONT_MONO_MED, 21)

    head = (
        "Live Beat-Synced Score — Music & Camera Breathing as One Instrument"
        if spotlight
        else "Musical Strategy — Composing in Code to Sequence Beats"
    )
    draw.text((70, 118), head, font=f_h, fill=ACCENT_GOLD if spotlight else TEXT_MAIN)
    draw.text(
        (70, 182),
        "harmonic-resonance/midiator + KBH Swell Choir + FluidR3 GM · 60 / 120 BPM D-Modal Benedictine Hours Grid",
        font=f_s,
        fill=TEXT_MUTED,
    )

    # Timeline box
    gx0, gy0, gw, gh = 70, 260, 2420, 930
    draw.rounded_rectangle((gx0, gy0, gx0 + gw, gy0 + gh), radius=18, fill=PANEL_BG, outline=BORDER_SUB, width=2)

    # 4 synced musical/camera columns (Benedictine Hours / Scene 00 Broad-Site Beats)
    cols = [
        ("BARS 1–4 · LAUDS", "Dadd9 (D–A–D–E–A)", "0.0s Abbey Dawn", "Cello Pedal + Soft Harp", ACCENT_GOLD),
        ("BARS 5–8 · TERCE", "Fmaj7 (F–A–C–E–A)", "9.2s South Entrance", "8th-Note Harp Propulsion", ACCENT_CYAN),
        ("BARS 9–12 · SEXT", "Gmaj7/D (G–B–F#–A)", "20.5s North Facade Vista", "Full Benedictine Swell Choir", ACCENT_TERRA),
        ("BARS 13–16 · VESPERS", "Dmaj9 (D–A–D–F#–A)", "40.0s Plaza Handoff", "Solo Ooh Cantus + Resolution", ACCENT_GREEN),
    ]
    label_w = 310
    track_x0 = gx0 + label_w
    track_w = gw - label_w - 40
    col_w = track_w // 4

    # Track row headers
    rows = [
        ("CAMERA BEATS", 300, 110),
        ("CHORD PILLARS", 440, 115),
        ("HARP 8TH PULSE", 585, 130),
        ("SWELL CHOIR", 745, 165),
        ("CELLO & VIBE", 940, 130),
    ]
    for rname, ry, rh in rows:
        draw.text((gx0 + 28, ry + rh // 2 - 14), rname, font=f_m, fill=TEXT_MUTED)
        draw.line((track_x0, ry + rh + 14, track_x0 + track_w, ry + rh + 14), fill=(36, 44, 58), width=2)

    playhead_x = track_x0 + int(track_w * t_norm)

    for i, (bar_lbl, chord_lbl, cam_lbl, orch_lbl, col) in enumerate(cols):
        cx0 = track_x0 + i * col_w + 10
        cx1 = track_x0 + (i + 1) * col_w - 10
        is_active = cx0 <= playhead_x <= cx1

        # 1. Camera beat block
        draw.rounded_rectangle(
            (cx0, 300, cx1, 405),
            radius=12,
            fill=(30, 38, 52) if is_active else (18, 23, 32),
            outline=col if is_active else BORDER_SUB,
            width=3 if is_active else 2,
        )
        draw.text((cx0 + 18, 314), bar_lbl, font=f_sm, fill=col)
        draw.text((cx0 + 18, 352), cam_lbl, font=f_m, fill=TEXT_MAIN)

        # 2. Chord pillar block
        draw.rounded_rectangle(
            (cx0, 442, cx1, 550),
            radius=12,
            fill=(int(col[0] * 0.24), int(col[1] * 0.24), int(col[2] * 0.24)) if is_active else (22, 28, 38),
            outline=col,
            width=3 if is_active else 2,
        )
        draw.text((cx0 + 18, 458), chord_lbl, font=f_m, fill=TEXT_MAIN)
        draw.text((cx0 + 18, 500), orch_lbl, font=f_sm, fill=TEXT_MUTED)

        # 3. Animated 8th-note harp arpeggio dots
        n_dots = 16
        arp_h = [0.85, 0.55, 0.35, 0.15, 0.35, 0.55, 0.20, 0.70]
        for d in range(n_dots):
            dx = cx0 + 18 + int((cx1 - cx0 - 36) * (d / (n_dots - 1)))
            dy = 602 + int(95 * arp_h[d % 8])
            lit = abs(dx - playhead_x) < 42
            rad = 10 if lit else 6
            draw.ellipse((dx - rad, dy - rad, dx + rad, dy + rad), fill=ACCENT_GOLD if lit else col)

        # 4. Smooth cosine choral swell envelope curve
        pts: list[tuple[int, int]] = []
        steps = 40
        for s in range(steps + 1):
            u = s / steps
            sx = cx0 + int((cx1 - cx0) * u)
            swell = math.sin(u * math.pi) ** 1.3
            amp = 135 if (spotlight and i >= 1) else 105
            sy = 900 - int(amp * swell)
            pts.append((sx, sy))
        poly = [(cx0, 902), *pts, (cx1, 902)]
        draw.polygon(poly, fill=(int(col[0] * 0.28), int(col[1] * 0.28), int(col[2] * 0.28)))
        draw.line(pts, fill=col, width=4 if is_active else 3)

        # 5. Cello resonant fifth bars + vibraphone accents
        draw.rounded_rectangle((cx0, 962, cx1, 1004), radius=8, fill=(44, 56, 74), outline=col, width=2)
        draw.text(
            ((cx0 + cx1) // 2, 983),
            "CELLO D2+A2 · 2-BAR SWELL",
            font=get_font(FONT_MONO_MED, 19),
            fill=TEXT_MAIN,
            anchor="mm",
        )
        for v_i in range(4):
            vx = cx0 + 24 + int((cx1 - cx0 - 48) * (v_i / 3.5))
            draw.rounded_rectangle((vx, 1022, vx + 72, 1054), radius=6, fill=ACCENT_GOLD if is_active else BORDER_SUB)

    # Bottom code bar
    draw.text(
        (track_x0, 1118),
        "choir.ramp_volume_up(bar * 0.45, lo=34, hi=96)   |   duck_curve = cosine_duck(-11 dB under Argon III-C narration)",
        font=f_m,
        fill=ACCENT_CYAN,
    )

    # Glowing live playhead line
    draw.line((playhead_x, gy0 + 18, playhead_x, gy0 + gh - 90), fill=ACCENT_GOLD, width=5)
    draw.polygon(
        [(playhead_x, gy0 + 22), (playhead_x - 14, gy0 + 4), (playhead_x + 14, gy0 + 4)],
        fill=ACCENT_GOLD,
    )

    ov = build_chrome_overlay(
        "ACT VI · COMPOSING MUSIC TO THE BEATS",
        "Benedictine Hours — Procedural D-Modal Scoring" if not spotlight else "Listening — Choir, Harp & Cello Aligned to the Cut",
        "120 BPM kinetic subdivision of Mount Angel's 60 BPM harmonic world · Rendered via TiMidity & KBH Swell Choir",
        tag_pill="LIVE SCORE · 120 BPM" if spotlight else "MIDIATOR · D-MODAL",
    )
    return composite_rgba(canvas, ov)


def render_gpu_benchmarks_frame(t_norm: float, colab_shot_path: Path) -> Image.Image:
    """Live animated growing-bar comparison of measured QHD 64 spp Cycles GPU/CPU performance."""
    canvas = Image.new("RGB", (W, H), BG_DARK)
    draw = ImageDraw.Draw(canvas)

    f_h = get_font(FONT_SANS_BOLD, 48)
    f_m = get_font(FONT_MONO_BOLD, 26)
    f_s = get_font(FONT_SANS_REG, 26)
    f_big = get_font(FONT_MONO_BOLD, 34)

    draw.text((70, 118), "Remote Blender 5.2 Cycles — Measured Chip Throughput", font=f_h, fill=TEXT_MAIN)
    draw.text(
        (70, 182),
        "Native 2560×1440 QHD · 64 spp · 1,039 hero trees + 18 km valley · OptiX GPU-only with 25-frame Drive checkpoints",
        font=f_s,
        fill=TEXT_MUTED,
    )

    # Left panel: Animated throughput bar chart (frames/hour — higher is faster!)
    px0, py0, pw, ph = 70, 256, 1340, 956
    draw.rounded_rectangle((px0, py0, px0 + pw, py0 + ph), radius=18, fill=PANEL_BG, outline=BORDER_SUB, width=2)
    draw.text((px0 + 36, py0 + 28), "THROUGHPUT (QHD 64 SPP FRAMES / HOUR)", font=f_m, fill=ACCENT_GOLD)

    chips = [
        ("Local Host CPU (4-core)", "~300 s/frame", 12, "Free · Lookdev previews", (120, 130, 148)),
        ("Colab Pro+ Tesla T4 (15 GB)", "41.15 s/frame", 88, "~1.1 CU/hr · ~76 frames/CU", ACCENT_CYAN),
        ("Colab Pro+ NVIDIA L4 (24 GB)", "15.44 s/frame", 233, "2.73 CU/hr · ~85 frames/CU", ACCENT_GOLD),
        ("Runpod RTX 4090 / 5090", "~3.5 s/frame", 1020, "Direct-TCP · ~$0.45–0.85/hr", ACCENT_GREEN),
    ]
    grow = smoothstep(0.05, 0.72, t_norm)
    bar_max_w = pw - 110
    y_cur = py0 + 108
    for cname, spf, fph, note, col in chips:
        draw.text((px0 + 38, y_cur), cname, font=f_m, fill=TEXT_MAIN)
        draw.text((px0 + pw - 38, y_cur), f"{spf}  ·  {fph:,} f/hr", font=f_big, fill=col, anchor="ra")
        # Log-scaled bar width so CPU/T4/L4/4090 are all clearly legible!
        frac = math.log1p(fph) / math.log1p(1050.0)
        bw = max(24, int(bar_max_w * frac * grow))
        draw.rounded_rectangle((px0 + 38, y_cur + 48, px0 + 38 + bar_max_w, y_cur + 100), radius=12, fill=(14, 18, 25))
        draw.rounded_rectangle((px0 + 38, y_cur + 48, px0 + 38 + bw, y_cur + 100), radius=12, fill=col)
        draw.text((px0 + 38, y_cur + 114), note, font=f_s, fill=TEXT_MUTED)
        y_cur += 206

    # Right panel: Live Colab L4 OptiX screenshot + key engineering insight box
    rx0 = 1460
    rw = W - rx0 - 70
    if colab_shot_path.exists():
        shot = fit_image_canvas(load_image_rgb(str(colab_shot_path)), rw, 630, mode="cover")
        canvas.paste(shot, (rx0, py0))
        draw.rectangle((rx0, py0, rx0 + rw, py0 + 630), outline=ACCENT_GOLD, width=3)

    iy0 = py0 + 662
    draw.rounded_rectangle((rx0, iy0, rx0 + rw, py0 + ph), radius=18, fill=PANEL_BG, outline=ACCENT_CYAN, width=2)
    draw.text((rx0 + 28, iy0 + 24), "WHY VRAM STAYS AT ~3.0 GB", font=f_m, fill=ACCENT_CYAN)
    notes = [
        "• 115 linked fixtures + 1,039 instanced trees",
        "• Entire 18 km scene packs into a 6.3 MB tarball",
        "• Speed is RT-core ray-intersection bound",
        "• 25-frame Drive checkpoints enable zero-loss",
        "  resume across T4, L4 & Runpod RTX workers",
    ]
    ny = iy0 + 74
    for ln in notes:
        draw.text((rx0 + 28, ny), ln, font=f_s, fill=TEXT_MAIN)
        ny += 40

    ov = build_chrome_overlay(
        "ACT VI · REMOTE BLENDER RENDERING & TELEMETRY",
        "Cloud GPU Acceleration — Benchmarking Every Chip",
        "From 4-core CPU lookdev to automated multi-lane Colab OptiX & Direct-TCP RTX 4090/5090 bursts",
        tag_pill="OPTIX · 2560×1440",
    )
    return composite_rgba(canvas, ov)


def render_fabrica_ecosystem_frame() -> Image.Image:
    """Clean studio ecosystem diagram linking Mount Angel -> tools -> Fabrica 20 lessons."""
    canvas = Image.new("RGB", (W, H), BG_DARK)
    draw = ImageDraw.Draw(canvas)

    f_h = get_font(FONT_SANS_BOLD, 50)
    f_m = get_font(FONT_MONO_BOLD, 27)
    f_s = get_font(FONT_SANS_REG, 26)
    f_sm = get_font(FONT_MONO_MED, 22)

    draw.text((70, 118), "The Augmented Atelier — Tools Forged Along the Way", font=f_h, fill=TEXT_MAIN)
    draw.text(
        (70, 184),
        "Engelbart C-Activity [3b10u]: every architectural commission compounds reusable tools and permanent craft rules.",
        font=f_s,
        fill=TEXT_MUTED,
    )

    cards = [
        ("phi-WORKS / ingetrazo", "Parametric BIM + MCP Bridge", "Watertight unpaired==0 solids,\nlive viewport queries, dual export", ACCENT_CYAN),
        ("photon-platform / studio", "QHD Cinema & Remote GPU CLI", "2560×1440 @ 30 fps motion engine,\nArgon III-C TTS, Runpod/Colab dispatch", ACCENT_GOLD),
        ("harmonic-resonance / midiator", "Beat-Synced Musical Scoring", "60/120 BPM D-modal Benedictine\nscores, KBH Choir & GM Soundfonts", ACCENT_TERRA),
        ("photon-platform / publish", "Digital Monograph & WebGL2", "Sphinx documentation, interactive\n3D viewers & 60 fps Director Apps", ACCENT_CYAN),
        ("phiarchitect / fabrica", "20 Distilled Craft Lessons", "OSIP datum lock, 18 km valley mist,\nzero-flicker PBR, sharded L4 lanes", ACCENT_GREEN),
        ("phiarchitect / mountangel", "Living Architectural Archive", "Frozen v1.0 legacy + Phase 2 LiDAR\nBroad-Site · Open-source craft study", ACCENT_GOLD),
    ]
    cw, ch, gap_x, gap_y = 770, 400, 55, 52
    sx0, sy0 = 70, 276
    for idx, (repo, role, desc, col) in enumerate(cards):
        col_i = idx % 3
        row_i = idx // 3
        x0 = sx0 + col_i * (cw + gap_x)
        y0 = sy0 + row_i * (ch + gap_y)
        draw.rounded_rectangle((x0, y0, x0 + cw, y0 + ch), radius=18, fill=PANEL_BG, outline=col, width=3)
        draw.rectangle((x0 + 28, y0 + 28, x0 + 40, y0 + 72), fill=col)
        draw.text((x0 + 56, y0 + 30), repo, font=f_m, fill=col)
        draw.text((x0 + 32, y0 + 104), role, font=get_font(FONT_SANS_BOLD, 34), fill=TEXT_MAIN)
        dy = y0 + 174
        for ln in desc.split("\n"):
            draw.text((x0 + 32, dy), ln, font=f_s, fill=TEXT_MUTED)
            dy += 42
        draw.text((x0 + 32, y0 + ch - 52), "VERIFIED · PYTHON 3.13 · GIT-TRACKED", font=f_sm, fill=(96, 112, 134))

    ov = build_chrome_overlay(
        "ACT VI · FABRICA & THE AUGMENTED ATELIER",
        "One Commission, Six Reusable Open Tools, Twenty Permanent Lessons",
        "Every problem solved at Mount Angel now accelerates the next architectural reconstruction",
        tag_pill="FABRICA · 20 LESSONS",
    )
    return composite_rgba(canvas, ov)
