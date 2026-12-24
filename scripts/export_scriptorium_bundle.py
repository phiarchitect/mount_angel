"""Export unified JSON bundles and 3D world-space placements for static web apps."""

from __future__ import annotations

import json
import math
import shutil
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from phiarchitect.mountangel.scriptorium import (
    FABRICA_MATERIAL_STYLES,
    VIEW_TYPE_COLORS,
    detail_slug,
    project_detail_to_3d,
)
from phiarchitect.mountangel.vectors import AaltoGeometry, ft, polar_pt

SHEETS_DIR = REPO_ROOT / "drawings" / "sheets"
MANIFEST_PATH = REPO_ROOT / "drawings" / "manifest.json"
AUDIT_REPORT_PATH = REPO_ROOT / "drawings" / "audit_report.json"
PLAN_CALIB_AUDIT_PATH = REPO_ROOT / "drawings" / "plan_calibration_audit.json"
SELF_EVAL_REPORT_PATH = REPO_ROOT / "drawings" / "self_evaluation_report.json"
ATOMIC_COVERAGE_PATH = REPO_ROOT / "drawings" / "atomic_coverage.json"
DETAILS_SRC_DIR = REPO_ROOT / "drawings" / "details"
STATIC_SCRIPTORIUM_DIR = REPO_ROOT / "docsrc" / "_static" / "scriptorium"
STATIC_DETAILS_DIR = STATIC_SCRIPTORIUM_DIR / "details"
BUNDLE_PATH = STATIC_SCRIPTORIUM_DIR / "scriptorium_bundle.json"
PLACEMENTS_PATH = STATIC_SCRIPTORIUM_DIR / "placements_3d.json"


def _classify_artifact_category(sheet_id: str, detail_id: str, view_type: str) -> str:
    """Group each 3D drawing artifact into one of 8 architectural discovery categories."""
    if sheet_id in {"08-a8", "09-a9", "10-a10"}:
        return "rcps"
    if sheet_id in {"33-s2", "34-s3", "35-s4", "36-s5"}:
        return "structural_plans"
    if sheet_id in {"29-f1", "30-f2", "31-f3"}:
        return "stacks"
    if sheet_id == "45-s14" or (sheet_id == "06-a6" and detail_id in {"1/A6", "2/A6", "3/A6"}):
        return "h_columns"
    if sheet_id in {"11-a11", "12-a12", "14-a14", "15-a15", "16-a16"} and view_type in {"elevation", "detail_elevation"}:
        return "elevations"
    if sheet_id == "13-a13" or (sheet_id == "17-a17" and detail_id != "PILASTER/A17") or (sheet_id == "18-a18" and detail_id in {"1/A18", "2/A18", "3/A18", "4/A18", "5/A18"}):
        return "sections"
    if sheet_id in {"02-a2", "03-a3", "04-a4", "05-a5", "06-a6", "07-a7"} and detail_id.startswith("PLAN/"):
        return "plans"
    return "details"


def _project_user_redlines(
    sheets_by_id: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    """Project saved 2D user_traces.json polylines into 3D world metres when target artifact has a world_frame."""
    traces_path = REPO_ROOT / "drawings" / "user_traces.json"
    if not traces_path.exists():
        return []
    raw_doc = json.loads(traces_path.read_text(encoding="utf-8"))
    out: list[dict[str, Any]] = []
    ft_to_m = 0.3048

    for tr in raw_doc.get("traces", []):
        sid = str(tr.get("sheet_id", ""))
        did = str(tr.get("detail_id", ""))
        pts_px = tr.get("points_px") or []
        rec = sheets_by_id.get(sid)
        if not rec or len(pts_px) < 2:
            continue
        det = next((d for d in rec.get("details", []) if str(d.get("detail_id")) == did), None)
        if not det or not det.get("world_frame") or not det.get("origin_px"):
            continue
        px_x = det.get("px_per_ft_x")
        px_y = det.get("px_per_ft_y")
        if not px_x or not px_y:
            continue

        ox_px, oy_px = float(det["origin_px"][0]), float(det["origin_px"][1])
        inv_rot = math.radians(-float(det.get("rot_deg", 0.0)))
        c_r, s_r = math.cos(inv_rot), math.sin(inv_rot)
        wf = det["world_frame"]
        org_ft = wf["origin_ft"]
        u_ax = wf["u_axis"]
        v_ax = wf["v_axis"]

        pts_m: list[list[float]] = []
        for px, py in pts_px:
            rx = (float(px) - ox_px) / float(px_x)
            ry = (oy_px - float(py)) / float(px_y)
            u_ft = rx * c_r - ry * s_r
            v_ft = rx * s_r + ry * c_r
            wx = (float(org_ft[0]) + u_ft * float(u_ax[0]) + v_ft * float(v_ax[0])) * ft_to_m
            wy = (float(org_ft[1]) + u_ft * float(u_ax[1]) + v_ft * float(v_ax[1])) * ft_to_m
            wz = (float(org_ft[2]) + u_ft * float(u_ax[2]) + v_ft * float(v_ax[2])) * ft_to_m
            pts_m.append([round(wx, 4), round(wy, 4), round(wz, 4)])

        out.append({
            "id": tr.get("id"),
            "key": f"{sid}:{did}",
            "label": tr.get("label", "Redline"),
            "comment": tr.get("comment", ""),
            "points_m": pts_m,
        })
    return out


def _build_3d_scaffold() -> dict[str, Any]:
    """Export canonical AaltoGeometry regulating scaffold (WPs, rays, grids, datums) in metres."""
    G = AaltoGeometry
    ft_to_m = 0.3048

    def xy_m(pt_ft: tuple[float, float]) -> list[float]:
        return [round(float(pt_ft[0]) * ft_to_m, 4), round(float(pt_ft[1]) * ft_to_m, 4)]

    wp_points = [
        ("WP1", "WP #1", G.WP1),
        ("WP2", "WP #2", G.WP2),
        ("WP3", "WP #3", G.WP3),
        ("WP3A", "WP #3A", G.WP3A),
        ("WP4", "WP #4", G.WP4),
        ("WP5", "WP #5", G.WP5),
        ("WP6", "WP #6", G.WP6),
        ("WP7", "WP #7", G.WP7),
        ("WP8", "WP #8", G.WP8),
        ("WP9", "WP #9", G.WP9),
        ("WP10", "WP #10", G.WP10),
    ]
    ray_specs = [
        ("A", G.WP2, G.WP4, G.RAY_A_DEG),
        ("B", G.WP3, G.WP5, G.RAY_B_DEG),
        ("C", G.WP3, G.WP6, G.RAY_C_DEG),
        ("D", G.WP3, G.WP8, G.RAY_D_DEG),
        ("E", G.WP2, G.WP10, G.RAY_E_DEG),
    ]
    rays: list[dict[str, Any]] = []
    for lbl, hub, wp_out, ang in ray_specs:
        ext_len = math.hypot(wp_out[0] - hub[0], wp_out[1] - hub[1]) + 14.0
        p1 = polar_pt(hub, ext_len, ang)
        rays.append({"label": f"Ray {lbl}", "p0_m": xy_m(hub), "p1_m": xy_m(p1)})

    grids = [
        {
            "label": f"Grid {k}",
            "y_ft": round(float(y_ft), 4),
            "y_m": round(float(y_ft) * ft_to_m, 4),
            "x0_m": round(-135.0 * ft_to_m, 4),
            "x1_m": round(70.0 * ft_to_m, 4),
        }
        for k, y_ft in G.GRID_Y.items()
    ]
    datums = [
        {"label": "Footing (-44'-0\")", "z_ft": -44.0, "z_m": round(-44.0 * ft_to_m, 4)},
        {"label": "Level 1 (-28'-6\")", "z_ft": -28.5, "z_m": round(-28.5 * ft_to_m, 4)},
        {"label": "L1 RCP (-15'-6\")", "z_ft": -15.5, "z_m": round(-15.5 * ft_to_m, 4)},
        {"label": "Level 2 (-14'-0\")", "z_ft": -14.0, "z_m": round(-14.0 * ft_to_m, 4)},
        {"label": "L2 RCP (-2'-6\")", "z_ft": -2.5, "z_m": round(-2.5 * ft_to_m, 4)},
        {"label": "Level 3 (0'-0\")", "z_ft": 0.0, "z_m": 0.0},
        {"label": "L3 RCP (+11'-4\")", "z_ft": 11.3333, "z_m": round(11.3333 * ft_to_m, 4)},
        {"label": "Roof Steel (+15'-3\")", "z_ft": 15.2813, "z_m": round(15.2813 * ft_to_m, 4)},
        {"label": "Roof Parapet (+16'-7\")", "z_ft": ft(16, 7), "z_m": round(ft(16, 7) * ft_to_m, 4)},
    ]
    return {
        "z_min_m": round(-45.5 * ft_to_m, 4),
        "z_max_m": round(21.0 * ft_to_m, 4),
        "working_points": [{"id": wid, "label": wlbl, "xy_m": xy_m(pt)} for wid, wlbl, pt in wp_points],
        "rays": rays,
        "grids": grids,
        "datums": datums,
    }


def _sync_detail_crops(sheet_ids: list[str]) -> int:
    """Copy *_crop.png files alongside static proof cards for WebGL2 detail planes."""
    copied = 0
    for sid in sheet_ids:
        src_dir = DETAILS_SRC_DIR / sid
        if not src_dir.exists():
            continue
        dst_dir = STATIC_DETAILS_DIR / sid
        dst_dir.mkdir(parents=True, exist_ok=True)
        for crop_png in sorted(src_dir.glob("*_crop.png")):
            shutil.copy2(crop_png, dst_dir / crop_png.name)
            copied += 1
    return copied


def export_bundles() -> tuple[dict[str, Any], dict[str, Any]]:
    """Build scriptorium_bundle.json and placements_3d.json from all 47 sheet records."""
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    report = json.loads(AUDIT_REPORT_PATH.read_text(encoding="utf-8"))
    coverage = (
        json.loads(ATOMIC_COVERAGE_PATH.read_text(encoding="utf-8"))
        if ATOMIC_COVERAGE_PATH.exists()
        else {"atomic_sheets": [], "grouped_strip_sheets": []}
    )
    plan_calib_rms: dict[tuple[str, str], float] = {}
    if PLAN_CALIB_AUDIT_PATH.exists():
        calib_doc = json.loads(PLAN_CALIB_AUDIT_PATH.read_text(encoding="utf-8"))
        for row in calib_doc.get("sheets", []):
            plan_calib_rms[(str(row["sheet_id"]), str(row["detail_id"]))] = float(row["actual_rms_px"])

    eval_summary: dict[str, Any] | None = None
    eval_ask_user: list[dict[str, Any]] = []
    eval_sheet_map: dict[str, dict[str, Any]] = {}
    eval_detail_map: dict[tuple[str, str], dict[str, Any]] = {}
    eval_prim_map: dict[tuple[str, str], dict[str, Any]] = {}
    if SELF_EVAL_REPORT_PATH.exists():
        eval_doc = json.loads(SELF_EVAL_REPORT_PATH.read_text(encoding="utf-8"))
        eval_summary = eval_doc.get("summary")
        eval_ask_user = list(eval_doc.get("triage", {}).get("ask_user_candidates", []))
        for srow in eval_doc.get("sheets", []):
            eval_sheet_map[str(srow["sheet_id"])] = srow
        for drow in eval_doc.get("details", []):
            eval_detail_map[(str(drow["sheet_id"]), str(drow["detail_id"]))] = drow
        for prow in eval_doc.get("flagged_primitives", []):
            eval_prim_map[(str(prow["sheet_id"]), str(prow["prim_id"]))] = prow

    sheet_ids = [str(entry["sheet_id"]) for entry in manifest["sheets"]]
    crops_copied = _sync_detail_crops(sheet_ids)

    atomic_set = set(coverage.get("atomic_sheets", []))
    sheets_payload: list[dict[str, Any]] = []
    placements: list[dict[str, Any]] = []

    for sid in sheet_ids:
        record = json.loads((SHEETS_DIR / f"{sid}.json").read_text(encoding="utf-8"))
        src_det_dir = DETAILS_SRC_DIR / sid
        has_cards = src_det_dir.exists() and any(src_det_dir.glob("*_proof.png"))

        enriched_details: list[dict[str, Any]] = []
        for det in record.get("details", []):
            det_copy = dict(det)
            slug = detail_slug(str(det["detail_id"]))
            det_copy["slug"] = slug
            rms_val = plan_calib_rms.get((sid, str(det["detail_id"])))
            if rms_val is not None:
                det_copy["calibration_rms_px"] = round(rms_val, 3)
            ev_det = eval_detail_map.get((sid, str(det["detail_id"])))
            if ev_det is not None:
                det_copy["eval_mean_ink_px"] = ev_det.get("mean_ink_px")
                det_copy["eval_hit2_pct"] = ev_det.get("hit2_pct")
                det_copy["eval_best_shift_px"] = ev_det.get("best_shift_px")
                det_copy["eval_status"] = ev_det.get("trace_status")
            crop_exists = (STATIC_DETAILS_DIR / sid / f"{slug}_crop.png").exists()
            det_copy["crop_url"] = (
                f"_static/scriptorium/details/{sid}/{slug}_crop.png"
                if crop_exists
                else None
            )

            proj = project_detail_to_3d(record, det)
            det_copy["has_3d_placement"] = proj is not None
            if proj is not None:
                did_str = str(det["detail_id"])
                vtype = str(det.get("view_type", "detail"))
                proj["key"] = f"{sid}:{did_str}"
                proj["crop_url"] = det_copy["crop_url"]
                proj["view_type"] = vtype
                proj["category"] = _classify_artifact_category(sid, did_str, vtype)
                proj["facts"] = [
                    {
                        "fact_id": f.get("fact_id"),
                        "category": f.get("category"),
                        "subject": f.get("subject"),
                        "raw_ink_text": f.get("raw_ink_text"),
                        "nominal_value": f.get("nominal_value"),
                        "unit": f.get("unit"),
                        "verification": f.get("verification"),
                        "fabrica_material_id": f.get("fabrica_material_id"),
                    }
                    for f in record.get("facts", [])
                    if str(f.get("detail_id")) == did_str
                ]
                placements.append(proj)

            enriched_details.append(det_copy)

        rec_out = dict(record)
        enriched_prims: list[dict[str, Any]] = []
        for prim in record.get("primitives", []):
            p_copy = dict(prim)
            ev_p = eval_prim_map.get((sid, str(prim["id"])))
            if ev_p is not None:
                p_copy["eval_ink_px"] = ev_p.get("mean_ink_dist_px")
                p_copy["eval_hit2_pct"] = ev_p.get("hit_2px_pct")
                p_copy["eval_flag"] = (
                    "miss"
                    if ev_p.get("classification") == "HALLUCINATION_OR_MISS"
                    else "warn"
                )
            enriched_prims.append(p_copy)
        rec_out["primitives"] = enriched_prims
        ev_sh = eval_sheet_map.get(sid)
        if ev_sh is not None:
            rec_out["eval_mean_ink_px"] = ev_sh.get("mean_ink_px")
            rec_out["eval_hit2_pct"] = ev_sh.get("hit2_pct")
            rec_out["eval_flagged_count"] = ev_sh.get("flagged_count", 0)
        rec_out["details"] = enriched_details
        rec_out["classification"] = "atomic" if sid in atomic_set else "grouped_strips"
        rec_out["detail_cards_available"] = has_cards
        rec_out["image_url"] = f"_static/drawings/{record['drawing_file']}"
        rec_out["proof_url"] = f"_static/scriptorium/proofs/{sid}_proof.png"
        sheets_payload.append(rec_out)

    bundle = {
        "schema_version": "1.0",
        "generated_counts": {
            "total_sheets": len(sheets_payload),
            "total_details": sum(len(s.get("details", [])) for s in sheets_payload),
            "total_primitives": sum(len(s.get("primitives", [])) for s in sheets_payload),
            "total_facts": sum(len(s.get("facts", [])) for s in sheets_payload),
            "placements_3d": len(placements),
            "crops_synced": crops_copied,
        },
        "material_styles": FABRICA_MATERIAL_STYLES,
        "view_type_colors": VIEW_TYPE_COLORS,
        "audit_summary": {
            "checked_numeric_bindings": report["aalto_geometry_audit"]["checked_numeric_bindings"],
            "exact_matches": report["aalto_geometry_audit"]["exact_matches"],
            "within_tolerance": report["aalto_geometry_audit"]["within_tolerance"],
            "discrepancies": report["aalto_geometry_audit"]["discrepancies"],
            "fabrica_parameter_count": report["fabrica_parameter_count"],
        },
        "atomic_coverage": {
            "atomic_sheet_count": coverage.get("atomic_sheet_count", len(atomic_set)),
            "grouped_strip_sheet_count": coverage.get("grouped_strip_sheet_count", 0),
        },
        "self_evaluation_summary": eval_summary,
        "ask_user_candidates": eval_ask_user,
        "sheets": sheets_payload,
    }

    sheets_by_id = {str(s["sheet_id"]): s for s in sheets_payload}
    user_redlines = _project_user_redlines(sheets_by_id)

    placements_doc = {
        "schema_version": "1.0",
        "placement_count": len(placements),
        "material_styles": FABRICA_MATERIAL_STYLES,
        "scaffold": _build_3d_scaffold(),
        "placements": placements,
        "user_redlines": user_redlines,
    }
    return bundle, placements_doc


def main() -> int:
    bundle, placements_doc = export_bundles()
    STATIC_SCRIPTORIUM_DIR.mkdir(parents=True, exist_ok=True)
    BUNDLE_PATH.write_text(json.dumps(bundle, separators=(",", ":")) + "\n", encoding="utf-8")
    PLACEMENTS_PATH.write_text(json.dumps(placements_doc, indent=2) + "\n", encoding="utf-8")
    counts = bundle["generated_counts"]
    print(
        f"[bundle] sheets={counts['total_sheets']} details={counts['total_details']} "
        f"primitives={counts['total_primitives']} 3d_placements={counts['placements_3d']} "
        f"crops={counts['crops_synced']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
