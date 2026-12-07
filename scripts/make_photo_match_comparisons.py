#!/usr/bin/env python3
"""
Compose stacked Archival Photograph vs. Blender 5.2 Cycles comparison plates
(`blender_pm_compare_01.png` .. `blender_pm_compare_08.png`) for Alvar Aalto's
Mount Angel Abbey Library (1970).

Usage:
  uv run --offline --no-project --with pillow python3 scripts/make_photo_match_comparisons.py \
      [--renders-dir renders_blender/photo_matches] \
      [--copy-to /path/to/artifact_dir]
"""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

REPO_ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = REPO_ROOT / "docs"
DEFAULT_RENDERS_DIR = REPO_ROOT / "renders_blender" / "photo_matches"

FONT_BOLD_CANDIDATES = [
    "/usr/share/fonts/opentype/urw-base35/NimbusSans-Bold.otf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]
FONT_REG_CANDIDATES = [
    "/usr/share/fonts/opentype/urw-base35/NimbusSans-Regular.otf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
]


def load_font(candidates: list[str], size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in candidates:
        if Path(path).is_file():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def format_solar_hour(hour: float) -> str:
    h = int(hour)
    m = round((hour - h) * 60)
    if m == 60:
        h += 1
        m = 0
    return f"{h:02d}:{m:02d}"


def build_comparison_plate(meta: dict, renders_dir: Path) -> Path:
    sid = int(meta["shot"])
    photo_path = DOCS_DIR / meta["photo"]
    render_path = renders_dir / f"blender_pm_{sid:02d}.png"
    out_path = renders_dir / f"blender_pm_compare_{sid:02d}.png"

    with Image.open(render_path) as r_src:
        render_im = r_src.convert("RGB")
    w, h = render_im.size

    with Image.open(photo_path) as p_src:
        photo_im = p_src.convert("RGB").resize((w, h), Image.Resampling.LANCZOS)

    top_bar_h = 54
    mid_bar_h = 38
    accent_h = 3
    total_h = top_bar_h + h + accent_h + mid_bar_h + h

    canvas = Image.new("RGB", (w, total_h), (20, 22, 26))
    draw = ImageDraw.Draw(canvas)

    font_title = load_font(FONT_BOLD_CANDIDATES, 21)
    font_sub = load_font(FONT_REG_CANDIDATES, 15)
    font_badge = load_font(FONT_BOLD_CANDIDATES, 14)

    # Top monograph header bar
    draw.rectangle([(0, 0), (w, top_bar_h)], fill=(20, 22, 26))
    title_text = f"SHOT {sid:02d}  ·  {meta['name'].upper()}"
    right_brand = "MOUNT ANGEL ABBEY LIBRARY (1970)  ·  ALVAR AALTO"
    draw.text((22, 16), title_text, fill=(242, 238, 228), font=font_title)
    rb_box = draw.textbbox((0, 0), right_brand, font=font_sub)
    draw.text((w - 22 - (rb_box[2] - rb_box[0]), 19), right_brand, fill=(186, 178, 162), font=font_sub)

    # Top panel: Archival photograph
    y_photo = top_bar_h
    canvas.paste(photo_im, (0, y_photo))

    # Subtle top-left badge on archival photo
    badge_bg = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    bdraw = ImageDraw.Draw(badge_bg)
    photo_label = "ARCHIVAL PHOTOGRAPH"
    pl_box = bdraw.textbbox((0, 0), photo_label, font=font_badge)
    pw = (pl_box[2] - pl_box[0]) + 22
    ph = (pl_box[3] - pl_box[1]) + 14
    bdraw.rounded_rectangle([(18, 16), (18 + pw, 16 + ph)], radius=4, fill=(18, 20, 24, 185))
    bdraw.text((29, 22), photo_label, fill=(246, 243, 236, 255), font=font_badge)
    photo_rgba = Image.alpha_composite(photo_im.convert("RGBA"), badge_bg).convert("RGB")
    canvas.paste(photo_rgba, (0, y_photo))

    # Warm birch/brass accent hairline + metadata divider bar
    y_accent = y_photo + h
    draw.rectangle([(0, y_accent), (w, y_accent + accent_h)], fill=(198, 160, 102))

    y_mid = y_accent + accent_h
    draw.rectangle([(0, y_mid), (w, y_mid + mid_bar_h)], fill=(20, 22, 26))
    left_spec = f"BLENDER 5.2 CYCLES  ·  {meta.get('look', 'AgX').upper()}  ·  {meta.get('trees', 'hero').upper()} TREES"
    hr_str = format_solar_hour(float(meta["hour"]))
    right_spec = (
        f"{w}×{h}  ·  {meta['samples']} SPP  ·  DOY {round(meta['doy'])}  ·  "
        f"SOLAR {hr_str} (ALT {meta['sun_alt_deg']:.1f}° / TRUE AZ {meta['sun_true_az_deg']:.1f}°)  ·  "
        f"EXP {meta['exposure']:+.2f} EV"
    )
    draw.text((22, y_mid + 11), left_spec, fill=(232, 212, 174), font=font_badge)
    rs_box = draw.textbbox((0, 0), right_spec, font=font_sub)
    draw.text((w - 22 - (rs_box[2] - rs_box[0]), y_mid + 11), right_spec, fill=(196, 198, 204), font=font_sub)

    # Bottom panel: Blender 5.2 Cycles render
    y_render = y_mid + mid_bar_h
    canvas.paste(render_im, (0, y_render))

    canvas.save(out_path, optimize=True)
    return out_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build stacked Archival Photo vs. Blender Cycles comparison plates.")
    parser.add_argument("--renders-dir", type=Path, default=DEFAULT_RENDERS_DIR, help="Directory with blender_pm_*.png")
    parser.add_argument("--copy-to", type=Path, default=None, help="Optional destination directory to copy renders & plates")
    parser.add_argument("--shot", type=int, action="append", help="Optional specific shot number(s) to rebuild")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    renders_dir: Path = args.renders_dir
    manifest_path = renders_dir / "render_manifest.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Missing render manifest: {manifest_path}")

    manifest: dict[str, dict] = json.loads(manifest_path.read_text(encoding="utf-8"))
    selected = set(args.shot) if args.shot else None

    if args.copy_to is not None:
        args.copy_to.mkdir(parents=True, exist_ok=True)

    for key in sorted(manifest.keys()):
        meta = manifest[key]
        sid = int(meta["shot"])
        if selected is not None and sid not in selected:
            continue
        plate = build_comparison_plate(meta, renders_dir)
        render_png = renders_dir / f"blender_pm_{sid:02d}.png"
        print(f"[compare] Shot {sid:02d} -> {plate}", flush=True)
        if args.copy_to is not None:
            shutil.copy2(render_png, args.copy_to / render_png.name)
            shutil.copy2(plate, args.copy_to / plate.name)
            print(f"          copied -> {args.copy_to / render_png.name} & {plate.name}", flush=True)


if __name__ == "__main__":
    main()
