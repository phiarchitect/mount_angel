"""Render 4x zoomed crops, layered SVG overlays, and PNG proof cards per DetailViewport."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from phiarchitect.mountangel.scriptorium import (
    FABRICA_MATERIAL_STYLES,
    _choose_grid_step_ft,
    _format_ft_tick,
    detail_slug,
    render_detail_proof_svg,
    validate_sheet_record,
)

SHEETS_DIR = REPO_ROOT / "drawings" / "sheets"
DRAWINGS_DIR = REPO_ROOT / "docsrc" / "_static" / "drawings"
DETAILS_DIR = REPO_ROOT / "drawings" / "details"


def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    s = hex_color.lstrip("#")
    return int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)


def _ft_to_px(pt_ft: list[float], detail: dict[str, Any]) -> tuple[float, float] | None:
    origin = detail.get("origin_px")
    px_x = detail.get("px_per_ft_x")
    px_y = detail.get("px_per_ft_y")
    if not origin or not px_x or not px_y:
        return None
    rot_rad = math.radians(float(detail.get("rot_deg", 0.0)))
    rx = float(pt_ft[0]) * math.cos(rot_rad) - float(pt_ft[1]) * math.sin(rot_rad)
    ry = float(pt_ft[0]) * math.sin(rot_rad) + float(pt_ft[1]) * math.cos(rot_rad)
    return float(origin[0]) + rx * float(px_x), float(origin[1]) - ry * float(px_y)


def _render_detail_png(
    record: dict[str, Any],
    detail: dict[str, Any],
    crop_up: Image.Image,
    out_png: Path,
    zoom: float,
) -> None:
    """Render rasterized 4x PNG detail proof matching render_detail_proof_svg."""
    x0, y0, x1, y1 = [int(v) for v in detail["bbox_px"]]
    zw, zh = crop_up.size
    pad_l, pad_t, pad_r, pad_b = 48, 36, 20, 54
    total_w = pad_l + zw + pad_r
    total_h = pad_t + zh + pad_b

    canvas = Image.new("RGBA", (total_w, total_h), (248, 250, 252, 255))
    canvas.paste(crop_up.convert("RGBA"), (pad_l, pad_t))
    overlay = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    did = str(detail["detail_id"])
    scale_label = str(detail.get("scale_label", "N.T.S."))
    title_txt = str(detail.get("title", did))
    draw.rectangle((0, 0, total_w, 28), fill=(15, 23, 42, 255))
    header_txt = f"{did} | {title_txt} | {scale_label}"
    draw.text((10, 8), header_txt[: max(24, (total_w - 20) // 6)], fill=(248, 250, 252, 255))
    draw.rectangle((pad_l, pad_t, pad_l + zw, pad_t + zh), outline=(71, 85, 105, 255), width=2)

    px_x = detail.get("px_per_ft_x")
    px_y = detail.get("px_per_ft_y")
    origin = detail.get("origin_px")
    if origin and px_x and px_y:
        ox, oy = float(origin[0]), float(origin[1])
        px_per_ft_x = float(px_x)
        px_per_ft_y = float(px_y)
        step_x = _choose_grid_step_ft(px_per_ft_x)
        step_y = _choose_grid_step_ft(px_per_ft_y)

        kx_start = math.ceil(((x0 - ox) / px_per_ft_x) / step_x)
        kx_end = math.floor(((x1 - ox) / px_per_ft_x) / step_x)
        for k in range(kx_start, kx_end + 1):
            x_ft = k * step_x
            gx = pad_l + ((ox + x_ft * px_per_ft_x) - x0) * zoom
            if pad_l <= gx <= pad_l + zw:
                draw.line((gx, pad_t, gx, pad_t + zh), fill=(148, 163, 184, 115), width=1)
                tick = _format_ft_tick(x_ft)
                draw.text((max(pad_l, gx - 10), pad_t + zh + 4), tick, fill=(51, 65, 85, 255))

        ky_start = math.ceil(((oy - y1) / px_per_ft_y) / step_y)
        ky_end = math.floor(((oy - y0) / px_per_ft_y) / step_y)
        for k in range(ky_start, ky_end + 1):
            y_ft = k * step_y
            gy = pad_t + ((oy - y_ft * px_per_ft_y) - y0) * zoom
            if pad_t <= gy <= pad_t + zh:
                draw.line((pad_l, gy, pad_l + zw, gy), fill=(148, 163, 184, 115), width=1)
                tick = _format_ft_tick(y_ft)
                draw.text((4, max(pad_t, gy - 6)), tick, fill=(51, 65, 85, 255))

    if origin:
        ox_z = pad_l + (float(origin[0]) - x0) * zoom
        oy_z = pad_t + (float(origin[1]) - y0) * zoom
        draw.ellipse((ox_z - 5, oy_z - 5, ox_z + 5, oy_z + 5), fill=(245, 158, 11, 255))
        draw.line((ox_z - 14, oy_z, ox_z + 14, oy_z), fill=(245, 158, 11, 255), width=2)
        draw.line((ox_z, oy_z - 14, ox_z, oy_z + 14), fill=(245, 158, 11, 255), width=2)

    used_materials: list[str] = []
    for prim in record.get("primitives", []):
        if str(prim.get("detail_id")) != did:
            continue
        pts = [pt for pt in (_ft_to_px(p, detail) for p in prim.get("points_ft", [])) if pt]
        if len(pts) < 2:
            continue
        z_pts = [(pad_l + (px - x0) * zoom, pad_t + (py - y0) * zoom) for px, py in pts]
        mat_id = str(prim.get("fabrica_material_id") or "")
        style = FABRICA_MATERIAL_STYLES.get(mat_id)
        if style:
            if mat_id not in used_materials:
                used_materials.append(mat_id)
            s_rgb = _hex_to_rgb(style["stroke"])
            f_rgb = _hex_to_rgb(style["fill"])
            if prim.get("closed") and len(z_pts) >= 3:
                draw.polygon(z_pts, fill=(*f_rgb, 72), outline=(*s_rgb, 245), width=2)
            else:
                if prim.get("closed"):
                    z_pts.append(z_pts[0])
                draw.line(z_pts, fill=(*s_rgb, 245), width=2)
        else:
            if prim.get("closed"):
                z_pts.append(z_pts[0])
            color = (22, 163, 74, 225) if prim.get("kind") == "regulating_ray" else (225, 29, 72, 235)
            draw.line(z_pts, fill=color, width=2)

    legend_y = pad_t + zh + 26
    lx = float(pad_l)
    for mat_id in used_materials:
        style = FABRICA_MATERIAL_STYLES[mat_id]
        s_rgb = _hex_to_rgb(style["stroke"])
        f_rgb = _hex_to_rgb(style["fill"])
        draw.rectangle(
            (lx, legend_y, lx + 12, legend_y + 12),
            fill=(*f_rgb, 140),
            outline=(*s_rgb, 255),
            width=2,
        )
        lbl = style["label"]
        draw.text((lx + 16, legend_y), lbl, fill=(15, 23, 42, 255))
        lx += 16 + len(lbl) * 6.5 + 14

    Image.alpha_composite(canvas, overlay).convert("RGB").save(out_png)


def render_sheet_detail_cards(
    sheet_path: Path,
    zoom: float = 4.0,
    crops_only: bool = False,
) -> list[Path]:
    """Generate zoomed crop PNGs (and optional SVG+PNG proof cards) for every sheet detail."""
    record = json.loads(sheet_path.read_text(encoding="utf-8"))
    errors = validate_sheet_record(record, repo_root=REPO_ROOT)
    if errors:
        raise ValueError(f"Validation failed for {sheet_path.name}: {errors}")

    sheet_id = record["sheet_id"]
    img_path = DRAWINGS_DIR / record["drawing_file"]
    out_dir = DETAILS_DIR / sheet_id
    out_dir.mkdir(parents=True, exist_ok=True)

    outputs: list[Path] = []
    with Image.open(img_path) as src_im:
        base = src_im.convert("RGB")

    for detail in record.get("details", []):
        did = str(detail["detail_id"])
        slug = detail_slug(did)
        x0, y0, x1, y1 = [int(v) for v in detail["bbox_px"]]
        crop = base.crop((x0, y0, x1, y1))
        crop_up = crop.resize((round((x1 - x0) * zoom), round((y1 - y0) * zoom)), Image.Resampling.LANCZOS)
        crop_path = out_dir / f"{slug}_crop.png"
        crop_up.save(crop_path)
        outputs.append(crop_path)

        if not crops_only:
            svg_path = out_dir / f"{slug}_proof.svg"
            svg_path.write_text(
                render_detail_proof_svg(record, detail, crop_href=crop_path.name, zoom=zoom),
                encoding="utf-8",
            )
            png_path = out_dir / f"{slug}_proof.png"
            _render_detail_png(record, detail, crop_up, png_path, zoom=zoom)
            outputs.extend([svg_path, png_path])

    return outputs


def main() -> None:
    parser = argparse.ArgumentParser(description="Render per-detail 4x Scriptorium crops and proofs.")
    parser.add_argument("sheets", nargs="+", help="Sheet IDs (e.g. 21-a21 48-s17 49-s18).")
    parser.add_argument("--zoom", type=float, default=4.0, help="Zoom multiplier (default 4.0).")
    parser.add_argument("--crops-only", action="store_true", help="Emit only raw upscaled *_crop.png files.")
    args = parser.parse_args()

    for sid in args.sheets:
        sp = SHEETS_DIR / f"{sid}.json"
        out = render_sheet_detail_cards(sp, zoom=args.zoom, crops_only=args.crops_only)
        print(f"[details] {sid}: wrote {len(out)} artifacts -> {DETAILS_DIR / sid}")


if __name__ == "__main__":
    main()
