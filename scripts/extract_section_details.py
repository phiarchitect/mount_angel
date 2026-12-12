"""Extract structural section detail crops and build a labeled contact sheet."""

from __future__ import annotations

import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        ]
        if bold
        else [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        ]
    )
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def _crop_sheet(sheet_path: Path, crop_norm: list[float], upscale: int = 2) -> Image.Image:
    with Image.open(sheet_path) as img:
        rgb = img.convert("RGB")
        w, h = rgb.size
        x0 = max(0, min(w - 1, round(crop_norm[0] * w)))
        y0 = max(0, min(h - 1, round(crop_norm[1] * h)))
        x1 = max(x0 + 1, min(w, round(crop_norm[2] * w)))
        y1 = max(y0 + 1, min(h, round(crop_norm[3] * h)))
        cropped = rgb.crop((x0, y0, x1, y1))
        if upscale > 1:
            cropped = cropped.resize(
                (cropped.width * upscale, cropped.height * upscale),
                Image.Resampling.LANCZOS,
            )
        return cropped


def _annotate_crop(
    crop_img: Image.Image,
    badge: str,
    title: str,
    subtitle: str,
) -> Image.Image:
    pad = 12
    header_h = 56
    canvas_w = max(crop_img.width + 2 * pad, 860)
    canvas = Image.new(
        "RGB",
        (canvas_w, crop_img.height + header_h + 2 * pad),
        (248, 249, 250),
    )
    draw = ImageDraw.Draw(canvas)
    font_badge = _load_font(18, bold=True)
    font_title = _load_font(16, bold=True)
    font_sub = _load_font(13, bold=False)

    # Header bar
    draw.rectangle((0, 0, canvas.width, header_h), fill=(26, 32, 44))
    badge_w = max(110, len(badge) * 12 + 22)
    draw.rounded_rectangle((12, 11, 12 + badge_w, header_h - 11), radius=4, fill=(197, 75, 44))
    draw.text((22, 17), badge, fill=(255, 255, 255), font=font_badge)
    draw.text((26 + badge_w, 9), title, fill=(247, 250, 252), font=font_title)
    draw.text((26 + badge_w, 32), subtitle, fill=(203, 213, 224), font=font_sub)

    framed = ImageOps.expand(crop_img, border=2, fill=(74, 85, 104))
    paste_x = (canvas_w - framed.width) // 2
    canvas.paste(framed, (paste_x, header_h + pad - 2))
    return canvas


def build_contact_sheet(
    cards: list[tuple[dict, Image.Image]],
    out_path: Path,
    cols: int = 2,
) -> None:
    cell_w, cell_h = 1240, 760
    pad = 24
    title_banner_h = 84
    rows = math.ceil(len(cards) / cols)
    sheet_w = cols * cell_w + (cols + 1) * pad
    sheet_h = title_banner_h + rows * cell_h + (rows + 1) * pad

    sheet = Image.new("RGB", (sheet_w, sheet_h), (237, 242, 247))
    draw = ImageDraw.Draw(sheet)
    font_banner = _load_font(28, bold=True)
    font_banner_sub = _load_font(16, bold=False)
    font_badge = _load_font(18, bold=True)
    font_card_title = _load_font(16, bold=True)
    font_meta = _load_font(13, bold=False)

    draw.rectangle((0, 0, sheet_w, title_banner_h), fill=(20, 25, 35))
    draw.text(
        (pad, 16),
        "Mount Angel Abbey Library — Core Structural & Section Detail Contact Sheet",
        fill=(255, 255, 255),
        font=font_banner,
    )
    draw.text(
        (pad, 52),
        "Canonical WP #3 Coordinates (ft) | 8 Mapped S-Series & A-Series Details | Archival Scans (1967-1968)",
        fill=(160, 174, 192),
        font=font_banner_sub,
    )

    for idx, (entry, raw_crop) in enumerate(cards):
        row = idx // cols
        col = idx % cols
        x0 = pad + col * (cell_w + pad)
        y0 = title_banner_h + pad + row * (cell_h + pad)

        # Card background & border
        draw.rectangle((x0, y0, x0 + cell_w, y0 + cell_h), fill=(255, 255, 255), outline=(160, 174, 192), width=2)
        card_hdr_h = 68
        draw.rectangle((x0, y0, x0 + cell_w, y0 + card_hdr_h), fill=(30, 41, 59))

        badge = entry["id"]
        badge_w = max(108, len(badge) * 12 + 20)
        draw.rounded_rectangle((x0 + 12, y0 + 14, x0 + 12 + badge_w, y0 + card_hdr_h - 14), radius=4, fill=(197, 75, 44))
        draw.text((x0 + 22, y0 + 22), badge, fill=(255, 255, 255), font=font_badge)

        anchor = entry["anchor_ft"]
        meta_line = (
            f"Sheet: {entry['sheet']}  |  "
            f"WP #3 Anchor: ({anchor[0]:.2f}, {anchor[1]:.2f}, {anchor[2]:.2f}) ft  |  "
            f"Photos: {len(entry.get('photos', []))}"
        )
        draw.text((x0 + 24 + badge_w, y0 + 12), entry["title"], fill=(248, 250, 252), font=font_card_title)
        draw.text((x0 + 24 + badge_w, y0 + 38), meta_line, fill=(203, 213, 224), font=font_meta)

        avail_w = cell_w - 24
        avail_h = cell_h - card_hdr_h - 24
        fitted = ImageOps.contain(raw_crop, (avail_w, avail_h), method=Image.Resampling.LANCZOS)
        ix = x0 + 12 + (avail_w - fitted.width) // 2
        iy = y0 + card_hdr_h + 12 + (avail_h - fitted.height) // 2
        sheet.paste(fitted, (ix, iy))

    sheet.save(out_path, format="PNG")


def main() -> int:
    repo_root = Path(__file__).resolve().parent.parent
    manifest_path = repo_root / "references" / "structural_details" / "details_manifest.json"
    crops_dir = repo_root / "references" / "structural_details" / "crops"
    crops_dir.mkdir(parents=True, exist_ok=True)

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    drawings_dir = repo_root / manifest["source_drawings_dir"]

    cards: list[tuple[dict, Image.Image]] = []
    for entry in manifest["details"]:
        sheet_path = drawings_dir / entry["sheet"]
        if not sheet_path.exists():
            raise FileNotFoundError(f"Missing source drawing: {sheet_path}")

        raw_crop = _crop_sheet(sheet_path, entry["crop_norm"], upscale=2)
        anchor = entry["anchor_ft"]
        subtitle = f"{entry['sheet']}  |  WP #3 Anchor: ({anchor[0]:.2f}, {anchor[1]:.2f}, {anchor[2]:.2f}) ft"
        annotated = _annotate_crop(raw_crop, entry["id"], entry["title"], subtitle)
        crop_out = crops_dir / f"{entry['id']}.png"
        annotated.save(crop_out, format="PNG")
        cards.append((entry, raw_crop))

        for sec_idx, sec in enumerate(entry.get("secondary_crops", []), start=1):
            sec_sheet = drawings_dir / sec["sheet"]
            if not sec_sheet.exists():
                raise FileNotFoundError(f"Missing secondary drawing: {sec_sheet}")
            sec_raw = _crop_sheet(sec_sheet, sec["crop_norm"], upscale=2)
            sec_ann = _annotate_crop(sec_raw, f"{entry['id']}#{sec_idx}", sec["label"], sec["sheet"])
            sec_out = crops_dir / f"{entry['id']}_sec_{sec_idx}.png"
            sec_ann.save(sec_out, format="PNG")

    contact_out = repo_root / "references" / "structural_details" / "contact_sheet.png"
    build_contact_sheet(cards, contact_out, cols=2)
    print(f"Wrote {len(cards)} primary crops and contact sheet -> {contact_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
