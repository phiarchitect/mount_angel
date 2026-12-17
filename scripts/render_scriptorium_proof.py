"""Validate, emit SVG overlays, and rasterize visual proof PNGs for Scriptorium sheets."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from phiarchitect.mountangel.scriptorium import (
    FABRICA_MATERIAL_STYLES,
    VIEW_TYPE_COLORS,
    render_sheet_segmentation_svg,
    validate_sheet_record,
)

SHEETS_DIR = REPO_ROOT / "drawings" / "sheets"
DRAWINGS_DIR = REPO_ROOT / "docsrc" / "_static" / "drawings"
OVERLAYS_DIR = REPO_ROOT / "drawings" / "overlays"
PROOFS_DIR = REPO_ROOT / "drawings" / "proofs"


def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    s = hex_color.lstrip("#")
    return int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)


def _ft_to_px(pt_ft: list[float], detail: dict) -> tuple[float, float] | None:
    origin = detail.get("origin_px")
    px_x = detail.get("px_per_ft_x")
    px_y = detail.get("px_per_ft_y")
    if not origin or not px_x or not px_y:
        return None
    rot_rad = math.radians(float(detail.get("rot_deg", 0.0)))
    rx = float(pt_ft[0]) * math.cos(rot_rad) - float(pt_ft[1]) * math.sin(rot_rad)
    ry = float(pt_ft[0]) * math.sin(rot_rad) + float(pt_ft[1]) * math.cos(rot_rad)
    return float(origin[0]) + rx * float(px_x), float(origin[1]) - ry * float(px_y)


def render_sheet_artifacts(sheet_path: Path) -> tuple[Path, Path]:
    """Validate sheet JSON, write SVG overlay, and composite raster proof PNG."""
    record = json.loads(sheet_path.read_text(encoding="utf-8"))
    errors = validate_sheet_record(record, repo_root=REPO_ROOT)
    if errors:
        raise ValueError(f"Validation failed for {sheet_path.name}: {errors}")

    sheet_id = record["sheet_id"]
    img_path = DRAWINGS_DIR / record["drawing_file"]
    OVERLAYS_DIR.mkdir(parents=True, exist_ok=True)
    PROOFS_DIR.mkdir(parents=True, exist_ok=True)

    svg_path = OVERLAYS_DIR / f"{sheet_id}.svg"
    rel_img = f"../../docsrc/_static/drawings/{record['drawing_file']}"
    svg_path.write_text(
        render_sheet_segmentation_svg(record, image_href=rel_img),
        encoding="utf-8",
    )

    proof_path = PROOFS_DIR / f"{sheet_id}_proof.png"
    with Image.open(img_path) as src_im:
        base = src_im.convert("RGBA")
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    detail_map: dict[str, dict] = {}
    for detail in record.get("details", []):
        did = str(detail["detail_id"])
        detail_map[did] = detail
        x0, y0, x1, y1 = detail["bbox_px"]
        rgb = _hex_to_rgb(VIEW_TYPE_COLORS.get(str(detail.get("view_type")), "#0284c7"))
        draw.rectangle((x0, y0, x1, y1), fill=(*rgb, 20), outline=(*rgb, 230), width=2)

        badge = f"{did} | {detail.get('scale_label', 'N.T.S.')}"
        by0 = max(2, y0 + 2) if y0 < 18 else y0 - 16
        bw = max(56, len(badge) * 6 + 8)
        draw.rectangle((x0 + 2, by0, min(x0 + bw, base.width - 2), by0 + 15), fill=(*rgb, 230))
        draw.text((x0 + 6, by0 + 2), badge, fill=(255, 255, 255, 255))

        origin = detail.get("origin_px")
        if origin:
            ox, oy = float(origin[0]), float(origin[1])
            draw.ellipse((ox - 4, oy - 4, ox + 4, oy + 4), fill=(245, 158, 11, 255))
            draw.line((ox - 12, oy, ox + 12, oy), fill=(245, 158, 11, 255), width=2)
            draw.line((ox, oy - 12, ox, oy + 12), fill=(245, 158, 11, 255), width=2)

    for prim in record.get("primitives", []):
        detail = detail_map.get(str(prim.get("detail_id")))
        if not detail:
            continue
        pts = [pt for pt in (_ft_to_px(p, detail) for p in prim.get("points_ft", [])) if pt]
        if len(pts) < 2:
            continue
        mat_id = str(prim.get("fabrica_material_id") or "")
        style = FABRICA_MATERIAL_STYLES.get(mat_id)
        if style:
            s_rgb = _hex_to_rgb(style["stroke"])
            f_rgb = _hex_to_rgb(style["fill"])
            if prim.get("closed") and len(pts) >= 3:
                draw.polygon(pts, fill=(*f_rgb, 64), outline=(*s_rgb, 235), width=2)
            else:
                if prim.get("closed"):
                    pts.append(pts[0])
                draw.line(pts, fill=(*s_rgb, 235), width=2)
        else:
            if prim.get("closed"):
                pts.append(pts[0])
            color = (22, 163, 74, 225) if prim.get("kind") == "regulating_ray" else (225, 29, 72, 235)
            draw.line(pts, fill=color, width=2)

    Image.alpha_composite(base, overlay).convert("RGB").save(proof_path)
    return svg_path, proof_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Render Scriptorium SVG & PNG proofs.")
    parser.add_argument("sheets", nargs="*", help="Sheet IDs (e.g. 05-a5 18-a18); defaults to all.")
    args = parser.parse_args()

    targets = (
        [SHEETS_DIR / f"{sid}.json" for sid in args.sheets]
        if args.sheets
        else sorted(SHEETS_DIR.glob("*.json"))
    )
    for sp in targets:
        svg_p, png_p = render_sheet_artifacts(sp)
        print(f"[proof] {sp.stem}: {svg_p.name}, {png_p.name}")


if __name__ == "__main__":
    main()
