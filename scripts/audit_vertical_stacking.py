"""Audit and visualize plumb XY stacking of vertical elements across 03-a3, 04-a4, 05-a5, and 06-a6."""

from __future__ import annotations

import json
import math
import shutil
import sys
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

REPO_ROOT = Path(__file__).resolve().parent.parent
SHEETS_DIR = REPO_ROOT / "drawings" / "sheets"
PROOFS_DIR = REPO_ROOT / "drawings" / "proofs"
STATIC_PROOFS_DIR = REPO_ROOT / "docsrc" / "_static" / "scriptorium" / "proofs"
REPORT_PATH = REPO_ROOT / "drawings" / "vertical_stack_audit.json"
PROOF_PNG_PATH = PROOFS_DIR / "vertical_stack_audit.png"

SHEET_COLORS: dict[str, tuple[int, int, int, int]] = {
    "03-a3": (37, 99, 235, 195),    # Blue (Level 1)
    "04-a4": (217, 119, 6, 195),    # Amber (Level 2)
    "05-a5": (220, 38, 38, 210),    # Crimson (Level 3)
    "06-a6": (22, 163, 74, 215),    # Green (Double-scale Basic Plan Layout)
    "08-a8": (99, 102, 241, 140),   # Indigo (L1 RCP)
    "09-a9": (245, 158, 11, 140),   # Amber-Gold (L2 RCP)
    "10-a10": (13, 148, 136, 150),  # Teal (L3 RCP)
}


def _centroid(pts: list[list[float]]) -> tuple[float, float]:
    n = len(pts)
    return sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n


def _find_by_suffixes(prims: list[dict[str, Any]], suffixes: tuple[str, ...]) -> dict[str, Any] | None:
    for prim in prims:
        pid = str(prim.get("id", ""))
        for suf in suffixes:
            if pid.endswith(suf):
                return prim
    return None


def compute_stack_checks(records: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Compare shared vertical items across sheets and report XY or X drift in feet."""
    checks: list[dict[str, Any]] = []

    def check_xy_group(group: str, item_name: str, sheet_suffixes: dict[str, tuple[str, ...]]) -> None:
        pts_by_sheet: dict[str, list[float]] = {}
        for sid, sufs in sheet_suffixes.items():
            prim = _find_by_suffixes(records[sid]["primitives"], sufs)
            if prim is None:
                checks.append({
                    "group": group,
                    "item": item_name,
                    "mode": "xy",
                    "sheets": list(sheet_suffixes.keys()),
                    "max_drift_ft": None,
                    "status": "missing",
                    "detail": f"Missing {item_name} on {sid}",
                })
                return
            cx, cy = _centroid(prim["points_ft"])
            pts_by_sheet[sid] = [round(cx, 4), round(cy, 4)]

        coords = list(pts_by_sheet.values())
        ref = coords[0]
        max_d = max(math.hypot(c[0] - ref[0], c[1] - ref[1]) for c in coords[1:])
        checks.append({
            "group": group,
            "item": item_name,
            "mode": "xy",
            "centroids_ft": pts_by_sheet,
            "max_drift_ft": round(max_d, 5),
            "status": "ok" if max_d <= 0.01 else "drift",
        })

    def check_axis_group(axis: str, group: str, item_name: str, sheet_suffixes: dict[str, tuple[str, ...]]) -> None:
        axis_idx = 0 if axis == "x" else 1
        vals_by_sheet: dict[str, float] = {}
        for sid, sufs in sheet_suffixes.items():
            prim = _find_by_suffixes(records[sid]["primitives"], sufs)
            if prim is None:
                checks.append({
                    "group": group,
                    "item": item_name,
                    "mode": axis,
                    "sheets": list(sheet_suffixes.keys()),
                    "max_drift_ft": None,
                    "status": "missing",
                    "detail": f"Missing {item_name} on {sid}",
                })
                return
            cxy = _centroid(prim["points_ft"])
            vals_by_sheet[sid] = round(cxy[axis_idx], 4)

        vals = list(vals_by_sheet.values())
        max_d = max(vals) - min(vals)
        checks.append({
            "group": group,
            "item": item_name,
            "mode": axis,
            f"{axis}_ft": vals_by_sheet,
            "max_drift_ft": round(max_d, 5),
            "status": "ok" if max_d <= 0.01 else "drift",
        })

    all_14_plans = (
        "06-a6", "05-a5", "04-a4", "03-a3",
        "08-a8", "09-a9", "10-a10",
        "29-f1", "30-f2", "31-f3",
        "33-s2", "34-s3", "35-s4", "36-s5",
    )
    for wp_slug in ("wp3", "wp3a", "wp4", "wp5", "wp6", "wp8"):
        check_xy_group(
            "working_points",
            wp_slug,
            {sid: (f"-{wp_slug}",) for sid in all_14_plans},
        )

    primary_and_struct = ("06-a6", "05-a5", "04-a4", "03-a3", "33-s2", "34-s3", "35-s4", "36-s5")
    for col_suf in (
        "-col-well_w_south",
        "-col-well_1_wnw",
        "-col-well_2_nnw",
        "-col-well_3_nne",
        "-col-well_4_ene",
        "-col-south_w1",
        "-col-pair_b_l",
        "-col-pair_b_r",
        "-col-pair_c_l",
        "-col-pair_c_r",
        "-col-pair_d_l",
        "-col-pair_d_r",
    ):
        sheets_for_col = {
            sid: (col_suf,)
            for sid in primary_and_struct
            if not (sid == "36-s5" and col_suf == "-col-south_w1")
        }
        check_xy_group("structural_columns", col_suf.lstrip("-"), sheets_for_col)

    for col_suf in ("-well-bot-w", "-well-bot-e"):
        check_xy_group("l2_inner_columns", col_suf.lstrip("-"), {"06-a6": (col_suf,), "04-a4": (col_suf,)})

    for idx in range(1, 6):
        suf = f"-inner-well-pier-{idx}"
        check_xy_group("inner_well_piers", suf.lstrip("-"), {"06-a6": (suf,), "03-a3": (suf,)})

    for wall in ("w", "s", "e", "n"):
        check_xy_group(
            "elevator_shaft",
            f"elev-{wall}",
            {
                "03-a3": (f"-l1-elev-{wall}",),
                "04-a4": (f"-l2-elev-{wall}",),
                "05-a5": (f"-elev-{wall}",),
            },
        )

    check_axis_group(
        "x",
        "stair_1_4_shaft",
        "stair14-west-wall-x",
        {
            "03-a3": ("-l1-stair-w",),
            "04-a4": ("-l2-stair1-w",),
            "05-a5": ("-stair1-w",),
        },
    )
    check_axis_group(
        "x",
        "stair_1_4_shaft",
        "stair14-east-wall-x",
        {
            "03-a3": ("-l1-core-e",),
            "04-a4": ("-l2-stair1-e",),
        },
    )
    check_axis_group(
        "x",
        "stair_1_4_shaft",
        "stair14-mid-divider-x",
        {
            "04-a4": ("-l2-stair1-mid",),
            "05-a5": ("-stair1-e",),
        },
    )

    for flt in ("stair-well-w1", "stair-well-w2", "stair-well-e1", "stair-well-e2"):
        check_xy_group("switchback_stairs", flt, {sid: (f"-{flt}",) for sid in ("04-a4", "03-a3")})

    for wall_slug in (
        "sw2-w-nw",
        "sw2-w-ne",
        "sw2-w-mid",
        "sw2-w-s",
        "sw2-e-nw",
        "sw2-e-ne",
        "sw2-e-mid",
        "sw2-e-s",
    ):
        check_xy_group("switchback_stair_walls", wall_slug, {sid: (f"-{wall_slug}",) for sid in ("06-a6", "04-a4", "03-a3")})

    # Level 1 stepped north concrete outer face ("Outside face of concrete at Level 1") across 06-a6 & 03-a3
    for b_idx in range(1, 4):
        p_a6 = _find_by_suffixes(records["06-a6"]["primitives"], (f"-l1-north-ref-{b_idx}",))
        p_a3 = _find_by_suffixes(records["03-a3"]["primitives"], (f"-l1-north-seg-{b_idx}",))
        if p_a6 is None or p_a3 is None:
            checks.append({
                "group": "l1_north_wall",
                "item": f"l1-north-bay-{b_idx}",
                "mode": "xy",
                "sheets": ["06-a6", "03-a3"],
                "max_drift_ft": None,
                "status": "missing",
                "detail": f"Missing Level 1 north bay #{b_idx}",
            })
        else:
            c_a6 = _centroid(p_a6["points_ft"])
            # thick_wall_poly(offset_ratio=-0.5) places the outer face on vertices [2], [3]
            pts3 = p_a3["points_ft"]
            c_a3 = _centroid([pts3[3], pts3[2]])
            drift = math.hypot(c_a6[0] - c_a3[0], c_a6[1] - c_a3[1])
            checks.append({
                "group": "l1_north_wall",
                "item": f"l1-north-bay-{b_idx}",
                "mode": "xy",
                "centroids_ft": {
                    "06-a6": [round(c_a6[0], 4), round(c_a6[1], 4)],
                    "03-a3": [round(c_a3[0], 4), round(c_a3[1], 4)],
                },
                "max_drift_ft": round(drift, 5),
                "status": "ok" if drift <= 0.01 else "drift",
            })

    check_axis_group(
        "x",
        "bearing_walls",
        "lounge-east-wall-x",
        {
            "06-a6": ("-lounge-east-wall",),
            "05-a5": ("-lounge-east",),
            "04-a4": ("-benedictina-e",),
            "03-a3": ("-l1-east-ret-n",),
        },
    )
    check_axis_group(
        "x",
        "bearing_walls",
        "aud-east-x",
        {
            "05-a5": ("-aud-east",),
            "04-a4": ("-east-ret-wing",),
            "03-a3": ("-l1-east-ret-s",),
        },
    )
    check_axis_group(
        "x",
        "bearing_walls",
        "west-elev-wall-x",
        {
            "06-a6": ("-west-elev-wall",),
            "05-a5": ("-west-elev-north",),
            "04-a4": ("-west-elev-north",),
            "03-a3": ("-l1-west-stair-ret",),
        },
    )
    check_axis_group(
        "y",
        "bearing_walls",
        "east-step-g5-y",
        {
            "05-a5": ("-east-step-g5",),
            "04-a4": ("-east-step-g5",),
            "03-a3": ("-l1-east-ret-step",),
        },
    )
    check_axis_group(
        "y",
        "bearing_walls",
        "grid4-retaining-y",
        {
            "04-a4": ("-mech-south-g4",),
            "03-a3": ("-l1-core-s",),
        },
    )
    check_axis_group(
        "y",
        "bearing_walls",
        "west-wing-north-y",
        {"05-a5": ("-west-wing-north",), "04-a4": ("-west-wing-north",)},
    )
    check_axis_group(
        "x",
        "bearing_walls",
        "west-wing-west-x",
        {"05-a5": ("-west-wing-west",), "04-a4": ("-west-wing-west",)},
    )
    check_axis_group(
        "y",
        "bearing_walls",
        "west-wing-south-y",
        {"05-a5": ("-west-wing-south",), "04-a4": ("-west-wing-south",)},
    )
    check_xy_group(
        "bearing_walls",
        "east-diag-wall",
        {"05-a5": ("-east-diag-wall",), "04-a4": ("-east-diag-wall",)},
    )
    for b_idx in range(1, 4):
        check_xy_group(
            "north_curtain_bays",
            f"north-bay-{b_idx}",
            {
                "06-a6": (f"-bay-wall-{b_idx}",),
                "05-a5": (f"-north-bay-{b_idx}",),
                "04-a4": (f"-north-bay-{b_idx}",),
            },
        )
    check_xy_group(
        "north_curtain_bays",
        "north-bay-4",
        {"05-a5": ("-north-bay-4",), "04-a4": ("-north-bay-4",)},
    )
    for h_idx, h_label in (
        (1, "h-col-1-wp5"),
        (2, "h-col-2-wp67"),
        (3, "h-col-3-wp89"),
    ):
        check_xy_group(
            "north_h_columns",
            h_label,
            {"06-a6": (f"-h-col-{h_idx}",), "05-a5": (f"-h-col-{h_idx}",), "35-s4": (f"-h-col-{h_idx}",)},
        )
        check_xy_group(
            "north_h_columns_l2",
            f"{h_label}-l2",
            {"04-a4": (f"-h-col-{h_idx}",), "34-s3": (f"-h-col-l2-{h_idx}",)},
        )
        check_xy_group(
            "north_h_columns_l1",
            f"{h_label}-l1",
            {"03-a3": (f"-h-col-l1-{h_idx}",), "33-s2": (f"-h-col-l1-{h_idx}",)},
        )
        check_xy_group(
            "north_h_columns_roof",
            f"{h_label}-roof",
            {"07-a7": (f"-h-col-{h_idx}",), "36-s5": (f"-h-col-{h_idx}",)},
        )

    # Floor Plan <-> Reflected Ceiling Plan (RCP) Overhead Coordination
    for suf in (
        "ovhd-scoop-inner",
        "ovhd-scoop-outer",
        "ovhd-hdr-b",
        "ovhd-hdr-c",
        "ovhd-hdr-d",
        "ovhd-oculus-01",
        "ovhd-oculus-07",
        "ovhd-oculus-13",
    ):
        check_xy_group("rcp_l3_overhead", suf, {"05-a5": (f"-{suf}",), "10-a10": (f"-{suf}",)})

    # Cross-RCP coordination: L1 drum soffit (08-a8) aligns with L2 mezzanine well edge (09-a9),
    # and L1 overhead radial girders (03-a3) align with L2 RCP radial girders (09-a9) without
    # duplicating overhead curves on the primary Level 2 construction plan (04-a4).
    check_xy_group(
        "rcp_l1_l2_overhead",
        "well-31-drum-soffit",
        {"08-a8": ("-l1-drum-soffit",), "09-a9": ("-ovhd-well-31",)},
    )
    for suf in ("ovhd-girder-b", "ovhd-girder-c", "ovhd-girder-d"):
        check_xy_group("rcp_l1_l2_overhead", suf, {"03-a3": (f"-{suf}",), "09-a9": (f"-{suf}",)})

    check_xy_group(
        "rcp_l1_overhead",
        "l1-above-south",
        {"03-a3": ("-l1-above-south",), "08-a8": ("-l1-above-south",)},
    )

    failures = [c for c in checks if c["status"] != "ok"]
    drifts = [float(c["max_drift_ft"]) for c in checks if c["max_drift_ft"] is not None]
    return {
        "check_count": len(checks),
        "failure_count": len(failures),
        "max_drift_ft": round(max(drifts) if drifts else 0.0, 5),
        "failures": failures,
        "checks": checks,
    }


def render_composite_png(records: dict[str, dict[str, Any]], report: dict[str, Any]) -> None:
    """Render a crisp world-foot CAD overlay comparing all 4 floor plans in one shared frame."""
    w, h = 1600, 1080
    img = Image.new("RGBA", (w, h), (15, 23, 42, 255))
    draw = ImageDraw.Draw(img)

    # World ft bounds: X in [-138, 108], Y in [-68, 102]
    xmin, ymin, xmax, ymax = -138.0, -68.0, 108.0, 102.0
    pad_l, pad_t, pad_r, pad_b = 56, 68, 40, 56
    scale = min((w - pad_l - pad_r) / (xmax - xmin), (h - pad_t - pad_b) / (ymax - ymin))
    cx_off = pad_l + ((w - pad_l - pad_r) - (xmax - xmin) * scale) * 0.5
    cy_off = pad_t + ((h - pad_t - pad_b) - (ymax - ymin) * scale) * 0.5

    def to_px(pt: list[float]) -> tuple[float, float]:
        return cx_off + (pt[0] - xmin) * scale, cy_off + (ymax - pt[1]) * scale

    # Subtle 10-ft CAD background grid
    for gx in range(-130, 110, 10):
        col = (51, 65, 85, 160) if gx == 0 else (30, 41, 59, 140)
        draw.line((to_px([gx, ymin]), to_px([gx, ymax])), fill=col, width=1)
        draw.text((to_px([gx, ymin])[0] - 8, h - pad_b + 10), str(gx), fill=(148, 163, 184, 220))
    for gy in range(-60, 110, 10):
        col = (51, 65, 85, 160) if gy == 0 else (30, 41, 59, 140)
        draw.line((to_px([xmin, gy]), to_px([xmax, gy])), fill=col, width=1)
        draw.text((14, to_px([xmin, gy])[1] - 5), f"{gy}'", fill=(148, 163, 184, 220))

    draw_kinds = {
        "structural_wall",
        "h_column",
        "column_round",
        "stair_flight",
        "interior_partition",
        "regulating_ray",
        "working_point",
        "overhead_line",
    }
    for sid in ("03-a3", "04-a4", "05-a5", "06-a6"):
        col = SHEET_COLORS[sid]
        for prim in records[sid]["primitives"]:
            if not str(prim.get("detail_id", "")).startswith("PLAN/"):
                continue
            kind = str(prim.get("kind", ""))
            if kind not in draw_kinds:
                continue
            pts = [to_px(p) for p in prim.get("points_ft", [])]
            if not pts:
                continue
            if kind == "working_point":
                px, py = pts[0]
                draw.ellipse((px - 4, py - 4, px + 4, py + 4), outline=(251, 191, 36, 255), width=2)
                continue
            if len(pts) < 2:
                continue
            if prim.get("closed"):
                pts_c = [*pts, pts[0]]
                draw.line(pts_c, fill=col, width=2 if sid == "06-a6" else 1)
            elif kind == "regulating_ray":
                draw.line(pts, fill=(col[0], col[1], col[2], 95), width=1)
            else:
                draw.line(pts, fill=col, width=1)

    # Header & Legend
    draw.text(
        (pad_l, 18),
        f"VERTICAL STACKING COMPOSITE AUDIT | checks={report['check_count']} | failures={report['failure_count']} | max_drift={report['max_drift_ft']:.4f} ft",
        fill=(248, 250, 252, 255),
    )
    lx = float(pad_l)
    for sid, label in [
        ("03-a3", "03-a3 Level 1 (1/8\")"),
        ("04-a4", "04-a4 Level 2 (1/8\")"),
        ("05-a5", "05-a5 Level 3 (1/8\")"),
        ("06-a6", "06-a6 Double-Scale Basic Plan (1/4\")"),
    ]:
        col = SHEET_COLORS[sid]
        draw.rectangle((lx, 42, lx + 14, 52), fill=col)
        draw.text((lx + 20, 40), label, fill=(226, 232, 240, 255))
        lx += 24 + len(label) * 6.8 + 22

    PROOFS_DIR.mkdir(parents=True, exist_ok=True)
    STATIC_PROOFS_DIR.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(PROOF_PNG_PATH)
    shutil.copy2(PROOF_PNG_PATH, STATIC_PROOFS_DIR / PROOF_PNG_PATH.name)


def main() -> int:
    records = {
        sid: json.loads((SHEETS_DIR / f"{sid}.json").read_text(encoding="utf-8"))
        for sid in (
            "03-a3", "04-a4", "05-a5", "06-a6", "07-a7", "08-a8", "09-a9", "10-a10",
            "29-f1", "30-f2", "31-f3", "33-s2", "34-s3", "35-s4", "36-s5",
        )
    }
    report = compute_stack_checks(records)
    REPORT_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    render_composite_png(records, report)
    print(
        f"[stack] checks={report['check_count']} failures={report['failure_count']} "
        f"max_drift_ft={report['max_drift_ft']:.5f} -> {PROOF_PNG_PATH.name}"
    )
    return 0 if report["failure_count"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
