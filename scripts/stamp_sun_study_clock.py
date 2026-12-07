#!/usr/bin/env python3
"""
Minimalist Alvar Aalto Architectural Corner Clock & Solar HUD Stamper
for the Mount Angel Abbey Library Course-of-Light Sun Study (`2560x1440` QHD).

Renders a 2x supersampled anti-aliased smoked-glass architectural clock pill
in the chosen corner (`top-left`, `bottom-right`, or `bottom-left`), featuring:
  - Minimalist 12-hour analog clock dial with delicate hands + sunrise-to-sunset daylight arc
  - Crisp tabular digital clock (`08:30 AM`), date/season subtitle, solar Alt & True Az
  - Warm amber / cool slate Library Lights status dot (`LIGHTS ON` / `LIGHTS OFF` / `AWAKENING`)

Usage:
  uv run --offline --no-project --with pillow python3 scripts/stamp_sun_study_clock.py \
      --input frame.png --output frame_clock.png --hour 8.5 --doy 172 --light-level 1.0
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

LAT_DEG = 45.0579
LAT_RAD = math.radians(LAT_DEG)
SIN_LAT = math.sin(LAT_RAD)
COS_LAT = math.cos(LAT_RAD)

SEASON_LABELS: dict[int, tuple[str, str]] = {
    172: ("JUNE 21", "SUMMER SOLSTICE"),
    218: ("AUGUST 6", "FEAST OF THE TRANSFIGURATION"),
    265: ("SEPTEMBER 22", "AUTUMNAL EQUINOX"),
    80: ("MARCH 20", "VERNAL EQUINOX"),
    355: ("DECEMBER 21", "WINTER SOLSTICE"),
}

FONT_CANDIDATES_BOLD = (
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/ubuntu/Ubuntu-B.ttf",
)
FONT_CANDIDATES_REG = (
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    "/usr/share/fonts/truetype/ubuntu/Ubuntu-R.ttf",
)
FONT_CANDIDATES_MONO = (
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
)


def _load_font(candidates: tuple[str, ...], size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in candidates:
        if Path(path).is_file():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def solar_alt_true_az(doy: float, solar_hour: float) -> tuple[float, float]:
    """Return `(alt_deg, true_az_deg)` at Mount Angel Abbey Library (45.0579 deg N)."""
    decl = math.radians(23.44) * math.sin((2.0 * math.pi * (doy - 81.0)) / 365.0)
    ha = math.radians((solar_hour - 12.0) * 15.0)
    sin_d, cos_d = math.sin(decl), math.cos(decl)
    sin_h, cos_h = math.sin(ha), math.cos(ha)
    e_true = -cos_d * sin_h
    n_true = COS_LAT * sin_d - SIN_LAT * cos_d * cos_h
    sz = SIN_LAT * sin_d + COS_LAT * cos_d * cos_h
    alt_deg = math.degrees(math.asin(max(-1.0, min(1.0, sz))))
    az_deg = math.degrees(math.atan2(e_true, n_true)) % 360.0
    return alt_deg, az_deg


def daylight_span_hours(doy: float) -> tuple[float, float]:
    """Approximate sunrise and sunset solar hours for given DOY at 45.0579 deg N."""
    decl = math.radians(23.44) * math.sin((2.0 * math.pi * (doy - 81.0)) / 365.0)
    cos_h0 = max(-1.0, min(1.0, -math.tan(LAT_RAD) * math.tan(decl)))
    half_day_h = math.degrees(math.acos(cos_h0)) / 15.0
    return (12.0 - half_day_h, 12.0 + half_day_h)


def format_clock_12h(hour: float) -> tuple[str, str]:
    total_min = round((hour % 24.0) * 60.0) % (24 * 60)
    hh24, mm = divmod(total_min, 60)
    ampm = "AM" if hh24 < 12 else "PM"
    hh12 = hh24 % 12
    if hh12 == 0:
        hh12 = 12
    return f"{hh12:02d}:{mm:02d}", ampm


def cardinal_8(az_deg: float) -> str:
    dirs = ("N", "NE", "E", "SE", "S", "SW", "W", "NW")
    return dirs[int(((az_deg + 22.5) % 360.0) // 45.0)]


def stamp_clock_on_image(
    img: Image.Image,
    hour: float,
    doy: float,
    light_level: float = 0.0,
    corner: str = "top-left",
    phase_label: str | None = None,
    opacity: float = 1.0,
) -> Image.Image:
    """Composite a 2x supersampled minimalist architectural clock badge onto `img`."""
    if opacity <= 0.005:
        return img.convert("RGB")
    base = img.convert("RGBA")
    w, h = base.size
    scale = max(0.5, w / 2560.0)
    ss = 2  # 2x supersampling for crisp anti-aliased arcs & typography

    # Pill dimensions in final pixels, rendered at 2x
    pad_edge = round(44 * scale)
    pill_w = round(468 * scale)
    pill_h = round(132 * scale)
    radius = round(18 * scale)

    pw, ph = pill_w * ss, pill_h * ss
    overlay = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    # Smoked dark-architectural glass backdrop + delicate warm birch border
    draw.rounded_rectangle(
        (0, 0, pw - 1, ph - 1),
        radius=radius * ss,
        fill=(11, 15, 22, 184),
        outline=(216, 179, 132, 110),
        width=max(2, round(1.5 * scale * ss)),
    )

    # Analog 12-hour watch dial on left side of pill
    cx = round(68 * scale * ss)
    cy = ph // 2
    r_dial = round(44 * scale * ss)

    # Subtle outer dial ring & 12 cardinal ticks
    draw.ellipse(
        (cx - r_dial, cy - r_dial, cx + r_dial, cy + r_dial),
        fill=(18, 24, 36, 170),
        outline=(216, 179, 132, 135),
        width=max(2, round(1.6 * scale * ss)),
    )

    # 24-hour golden daylight progress arc right inside the dial rim
    sr_h, ss_h = daylight_span_hours(doy)
    r_arc = r_dial - round(5 * scale * ss)
    # Map 00:00 at bottom (+90 deg in Pillow), 12:00 at top (-90 deg) -> CW
    a_sr = (sr_h / 24.0) * 360.0 + 90.0
    a_ss = (ss_h / 24.0) * 360.0 + 90.0
    draw.arc(
        (cx - r_arc, cy - r_arc, cx + r_arc, cy + r_arc),
        start=a_sr,
        end=a_ss,
        fill=(234, 179, 8, 95),
        width=max(2, round(2.5 * scale * ss)),
    )
    # Current solar dot on 24h daylight track
    a_now_rad = math.radians((hour / 24.0) * 360.0 + 90.0)
    sx = cx + r_arc * math.cos(a_now_rad)
    sy = cy + r_arc * math.sin(a_now_rad)
    dot_r = round(3.6 * scale * ss)
    alt_deg, az_deg = solar_alt_true_az(doy, hour)
    sun_dot_col = (254, 240, 138, 255) if alt_deg > 0.0 else (125, 168, 224, 220)
    draw.ellipse((sx - dot_r, sy - dot_r, sx + dot_r, sy + dot_r), fill=sun_dot_col)

    # 12 crisp hour ticks
    for k in range(12):
        ang = math.radians(k * 30.0 - 90.0)
        is_card = (k % 3 == 0)
        r0 = r_dial - round((9.0 if is_card else 5.5) * scale * ss)
        r1 = r_dial - round(2.2 * scale * ss)
        draw.line(
            (cx + r0 * math.cos(ang), cy + r0 * math.sin(ang), cx + r1 * math.cos(ang), cy + r1 * math.sin(ang)),
            fill=(243, 229, 171, 210 if is_card else 120),
            width=max(2, round((2.0 if is_card else 1.2) * scale * ss)),
        )

    # Hour & Minute hands (12-hour analog clock)
    h12 = hour % 12.0
    m_frac = hour % 1.0
    ang_h = math.radians((h12 / 12.0) * 360.0 - 90.0)
    ang_m = math.radians(m_frac * 360.0 - 90.0)
    lh = r_dial * 0.54
    lm = r_dial * 0.78
    draw.line(
        (cx, cy, cx + lh * math.cos(ang_h), cy + lh * math.sin(ang_h)),
        fill=(248, 250, 252, 245),
        width=max(3, round(3.0 * scale * ss)),
    )
    draw.line(
        (cx, cy, cx + lm * math.cos(ang_m), cy + lm * math.sin(ang_m)),
        fill=(216, 179, 132, 235),
        width=max(2, round(1.9 * scale * ss)),
    )
    pin_r = round(3.0 * scale * ss)
    draw.ellipse((cx - pin_r, cy - pin_r, cx + pin_r, cy + pin_r), fill=(254, 243, 199, 255))

    # Digital clock + architectural solar telemetry on right side
    tx = round(132 * scale * ss)
    f_time = _load_font(FONT_CANDIDATES_MONO, max(16, round(38 * scale * ss)))
    f_ampm = _load_font(FONT_CANDIDATES_BOLD, max(12, round(18 * scale * ss)))
    f_date = _load_font(FONT_CANDIDATES_BOLD, max(10, round(14 * scale * ss)))
    f_meta = _load_font(FONT_CANDIDATES_REG, max(10, round(13 * scale * ss)))

    hhmm, ampm = format_clock_12h(hour)
    date_txt, season_txt = SEASON_LABELS.get(round(doy), (f"DOY {round(doy)}", "MOUNT ANGEL ABBEY"))

    # Top micro-eyebrow: DATE · SEASON
    draw.text((tx, round(16 * scale * ss)), f"{date_txt}  ·  {season_txt}", font=f_date, fill=(216, 179, 132, 235))

    # Main digital clock readout
    y_time = round(38 * scale * ss)
    draw.text((tx, y_time), hhmm, font=f_time, fill=(248, 250, 252, 252))
    bbox = draw.textbbox((tx, y_time), hhmm, font=f_time)
    draw.text((bbox[2] + round(9 * scale * ss), y_time + round(16 * scale * ss)), ampm, font=f_ampm, fill=(203, 213, 225, 220))

    # Bottom row: Solar Alt/Az + Library Lights status indicator
    y_bot = round(92 * scale * ss)
    alt_str = f"ALT {alt_deg:+.1f}°" if alt_deg < 0.0 else f"ALT {alt_deg:.1f}°"
    meta_str = f"{alt_str}  ·  TRUE {az_deg:.0f}° {cardinal_8(az_deg)}"
    draw.text((tx, y_bot), meta_str, font=f_meta, fill=(148, 163, 184, 230))

    # Right-aligned lights dot & status
    if phase_label is not None:
        st_txt = phase_label
    elif light_level >= 0.85:
        st_txt = "LIGHTS ON"
    elif light_level > 0.05:
        st_txt = f"LIGHTS {round(light_level * 100)}%"
    else:
        st_txt = "LIGHTS OFF"

    dot_col = (250, 204, 21, 255) if light_level > 0.05 else (100, 116, 139, 190)
    st_col = (254, 240, 138, 235) if light_level > 0.05 else (148, 163, 184, 200)
    st_box = draw.textbbox((0, 0), st_txt, font=f_meta)
    st_w = st_box[2] - st_box[0]
    sx_txt = pw - round(22 * scale * ss) - st_w
    draw.text((sx_txt, y_bot), st_txt, font=f_meta, fill=st_col)
    ld_r = round(4.2 * scale * ss)
    ld_cx = sx_txt - round(11 * scale * ss)
    ld_cy = y_bot + round(7.5 * scale * ss)
    draw.ellipse((ld_cx - ld_r, ld_cy - ld_r, ld_cx + ld_r, ld_cy + ld_r), fill=dot_col)

    pill = overlay.resize((pill_w, pill_h), Image.Resampling.LANCZOS)
    if opacity < 0.995:
        alpha = pill.getchannel("A").point(lambda a: round(a * max(0.0, min(1.0, opacity))))
        pill.putalpha(alpha)

    if corner == "top-right":
        pos = (w - pill_w - pad_edge, pad_edge)
    elif corner == "bottom-right":
        pos = (w - pill_w - pad_edge, h - pill_h - pad_edge)
    elif corner == "bottom-left":
        pos = (pad_edge, h - pill_h - pad_edge)
    else:  # top-left
        pos = (pad_edge, pad_edge)

    base.alpha_composite(pill, dest=pos)
    return base.convert("RGB")


def main() -> None:
    parser = argparse.ArgumentParser(description="Stamp minimalist architectural corner clock onto a sun-study frame.")
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--hour", type=float, required=True)
    parser.add_argument("--doy", type=float, default=172.0)
    parser.add_argument("--light-level", type=float, default=0.0)
    parser.add_argument("--corner", choices=("top-left", "top-right", "bottom-left", "bottom-right"), default="top-left")
    parser.add_argument("--phase-label", type=str, default=None)
    args = parser.parse_args()

    im = Image.open(args.input)
    out = stamp_clock_on_image(
        im,
        hour=args.hour,
        doy=args.doy,
        light_level=args.light_level,
        corner=args.corner,
        phase_label=args.phase_label,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    out.save(args.output)
    print(f"Stamped clock ({args.hour:.2f}h, DOY {args.doy:.0f}, lights={args.light_level:.2f}) -> {args.output}")


if __name__ == "__main__":
    main()
