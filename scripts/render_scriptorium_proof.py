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
    VIEW_TYPE_COLORS,
    render_sheet_segmentation_svg,
    resolve_primitive_style,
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


def _draw_dashed_polyline(
    draw: ImageDraw.ImageDraw,
    pts: list[tuple[float, float]],
    color: tuple[int, int, int, int],
    width: int,
    dash_len: float = 10.0,
    gap_len: float = 6.0,
) -> None:
    """Rasterize a dashed polyline onto Pillow overlay."""
    for idx in range(len(pts) - 1):
        x0, y0 = pts[idx]
        x1, y1 = pts[idx + 1]
        dx, dy = x1 - x0, y1 - y0
        seg_len = math.hypot(dx, dy)
        if seg_len < 1e-4:
            continue
        ux, uy = dx / seg_len, dy / seg_len
        pos = 0.0
        while pos < seg_len:
            end = min(pos + dash_len, seg_len)
            draw.line(
                (x0 + ux * pos, y0 + uy * pos, x0 + ux * end, y0 + uy * end),
                fill=color,
                width=width,
            )
            pos += dash_len + gap_len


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
        if not pts:
            continue
        kind = str(prim.get("kind") or "")
        st = resolve_primitive_style(prim)
        s_rgb = _hex_to_rgb(st["stroke"])
        f_rgb = _hex_to_rgb(st["fill"])
        w = max(1, round(float(st["stroke_width"])))

        if kind == "working_point":
            wx, wy = pts[0]
            draw.ellipse((wx - 5, wy - 5, wx + 5, wy + 5), fill=(*f_rgb, 80), outline=(*s_rgb, 245), width=2)
            draw.line((wx - 9, wy, wx + 9, wy), fill=(*s_rgb, 245), width=2)
            draw.line((wx, wy - 9, wx, wy + 9), fill=(*s_rgb, 245), width=2)
            if prim.get("label"):
                draw.text((wx + 11, wy - 7), str(prim["label"]), fill=(120, 53, 15, 255))
            continue

        if len(pts) < 2:
            continue

        if prim.get("closed") and len(pts) >= 3 and not st["dasharray"]:
            alpha = round(float(st["fill_opacity"]) * 255)
            draw.polygon(pts, fill=((*f_rgb, alpha) if alpha > 0 else None), outline=(*s_rgb, 240), width=w)
        else:
            render_pts = list(pts)
            if kind == "break_line" and len(render_pts) == 2:
                (x0, y0), (x1, y1) = render_pts
                dx, dy = x1 - x0, y1 - y0
                seg_len = math.hypot(dx, dy)
                if seg_len >= 18.0:
                    ux, uy = dx / seg_len, dy / seg_len
                    nx, ny = -uy, ux
                    mx, my = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
                    jog, amp = 6.0, 5.5
                    render_pts = [
                        (x0, y0),
                        (mx - ux * jog, my - uy * jog),
                        (mx - ux * (jog * 0.35) + nx * amp, my - uy * (jog * 0.35) + ny * amp),
                        (mx + ux * (jog * 0.35) - nx * amp, my + uy * (jog * 0.35) - ny * amp),
                        (mx + ux * jog, my + uy * jog),
                        (x1, y1),
                    ]
            if prim.get("closed"):
                render_pts.append(render_pts[0])
            if st["dasharray"]:
                _draw_dashed_polyline(draw, render_pts, (*s_rgb, 230), width=w)
            else:
                draw.line(render_pts, fill=(*s_rgb, 235), width=w)

        if prim.get("label") and st["bubble"]:
            bx, by = pts[0]
            lbl_s = str(prim["label"])
            if kind == "datum_line" and len(lbl_s) > 3:
                pill_w = max(28, 6 * len(lbl_s) + 10)
                pill_h = 14
                draw.rounded_rectangle(
                    (bx, by - pill_h * 0.5, bx + pill_w, by + pill_h * 0.5),
                    radius=3,
                    fill=(255, 255, 255, 238),
                    outline=(*s_rgb, 245),
                    width=1,
                )
                draw.text((bx + 5, by - 5), lbl_s, fill=(*s_rgb, 255))
            else:
                r_b = 10 if kind == "section_cut" else 9
                draw.ellipse((bx - r_b, by - r_b, bx + r_b, by + r_b), fill=(255, 255, 255, 235), outline=(*s_rgb, 245), width=2)
                draw.text((bx - 3 * len(lbl_s), by - 5), lbl_s, fill=(*s_rgb, 255))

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
