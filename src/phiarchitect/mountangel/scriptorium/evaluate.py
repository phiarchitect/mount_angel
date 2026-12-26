"""6-Pillar Self-Evaluation Engine for Scriptorium semantic vector capture.

Evaluates all 47 Mount Angel Abbey Library archival drawing sheets using pure
``PIL`` + ``numpy`` (no OpenCV/SciPy dependency):

1. Ink-to-Vector Precision (per-primitive & per-detail Chamfer ink distance).
2. Rigid Shift Detector (coarse-to-fine translational offset search).
3. Ink-Coverage Recall (fraction of dark ink explained by nearby vectors).
4. Crop & Scale Hygiene (bbox overhangs, non-plan sibling overlaps, scale drift).
5. Cross-Sheet Datum & Calibration Integration (WP RMS & elevation datum hits).
6. Severity-Ranked Triage Queue (fix_now, auto_shift, collisions, ask_user).
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

from . import SheetRecord, _ft_to_px_pt, load_sheet_record, predict_px_per_ft

ANNOTATION_KINDS: frozenset[str] = frozenset(
    {
        "regulating_ray",
        "working_point",
        "section_cut",
        "grid_line",
        "datum_line",
        "break_line",
        "callout",
        "dimension",
        "annotation",
    }
)

HORIZONTAL_PLAN_SHEETS: frozenset[str] = frozenset(
    {
        "02-a2",
        "03-a3",
        "04-a4",
        "05-a5",
        "06-a6",
        "07-a7",
        "08-a8",
        "09-a9",
        "10-a10",
        "29-f1",
        "30-f2",
        "31-f3",
        "33-s2",
        "34-s3",
        "35-s4",
        "36-s5",
    }
)

CORE_SHEETS: frozenset[str] = frozenset(
    {
        "02-a2",
        "03-a3",
        "04-a4",
        "05-a5",
        "06-a6",
        "07-a7",
        "08-a8",
        "09-a9",
        "10-a10",
        "11-a11",
        "12-a12",
        "13-a13",
        "29-f1",
        "30-f2",
        "31-f3",
        "33-s2",
        "34-s3",
        "35-s4",
        "36-s5",
    }
)

EXTENDED_CORE_SHEETS: frozenset[str] = CORE_SHEETS | frozenset(
    {
        "14-a14",
        "15-a15",
        "16-a16",
        "17-a17",
        "18-a18",
        "27-a26",
        "28-a27",
        "45-s14",
        "46-s15",
        "47-s16",
        "48-s17",
        "49-s18",
    }
)

OVERHANG_THRESHOLD_PX = 6.0


def compute_ink_distance_map(gray: np.ndarray, delta: float = 28.0) -> tuple[np.ndarray, np.ndarray]:
    """Compute binary ink mask and 2-pass Chamfer distance transform (px)."""
    med = float(np.median(gray))
    ink = gray < (med - delta)
    height, width = ink.shape
    dist = np.where(ink, 0.0, 1e4).astype(np.float32)

    # Forward pass (top-down, left-right)
    sqrt2 = np.float32(1.4142135)
    for y in range(1, height):
        row = dist[y]
        prev = dist[y - 1]
        np.minimum(row, prev + 1.0, out=row)
        np.minimum(row[1:], prev[:-1] + sqrt2, out=row[1:])
        np.minimum(row[:-1], prev[1:] + sqrt2, out=row[:-1])
    for x in range(1, width):
        col = dist[:, x]
        np.minimum(col, dist[:, x - 1] + 1.0, out=col)

    # Backward pass (bottom-up, right-left)
    for y in range(height - 2, -1, -1):
        row = dist[y]
        nxt = dist[y + 1]
        np.minimum(row, nxt + 1.0, out=row)
        np.minimum(row[1:], nxt[:-1] + sqrt2, out=row[1:])
        np.minimum(row[:-1], nxt[1:] + sqrt2, out=row[:-1])
    for x in range(width - 2, -1, -1):
        col = dist[:, x]
        np.minimum(col, dist[:, x + 1] + 1.0, out=col)

    return ink, dist


def _sample_primitive_px(prim_dict: dict[str, Any], det_dict: dict[str, Any]) -> np.ndarray:
    """Sample all segments of a primitive in image pixel coordinates every ~2 px."""
    coords = prim_dict.get("points_ft") or []
    if len(coords) < 2:
        return np.zeros((0, 2), dtype=np.float32)
    pxs: list[tuple[float, float]] = []
    for pt in coords:
        conv = _ft_to_px_pt(pt, det_dict)
        if conv is None:
            return np.zeros((0, 2), dtype=np.float32)
        pxs.append(conv)

    closed = bool(prim_dict.get("closed"))
    n_pts = len(pxs)
    seg_indices = list(range(n_pts - 1))
    if closed and n_pts >= 3:
        seg_indices.append(n_pts - 1)

    sampled: list[tuple[float, float]] = []
    for idx in seg_indices:
        x0, y0 = pxs[idx]
        x1, y1 = pxs[(idx + 1) % n_pts]
        length = math.hypot(x1 - x0, y1 - y0)
        steps = max(2, int(length / 2.0))
        for step in range(steps + 1):
            t = step / steps
            sampled.append((x0 + t * (x1 - x0), y0 + t * (y1 - y0)))
    return np.asarray(sampled, dtype=np.float32)


def _classify_primitive(mean_d: float, hit2: float) -> str:
    if mean_d >= 4.0 or hit2 < 0.25:
        return "HALLUCINATION_OR_MISS"
    if mean_d >= 2.5 or hit2 < 0.50:
        return "DRIFT_WARN"
    return "OK"


def _compute_max_overhang_px(det_dict: dict[str, Any], prims: list[dict[str, Any]]) -> float:
    bbox = det_dict.get("bbox_px")
    if not bbox or len(bbox) != 4:
        return 0.0
    x0, y0, x1, y1 = (float(v) for v in bbox)
    max_out = 0.0
    for prim in prims:
        if prim.get("kind") in ANNOTATION_KINDS:
            continue
        for pt in prim.get("points_ft") or []:
            conv = _ft_to_px_pt(pt, det_dict)
            if conv is None:
                continue
            px, py = conv
            max_out = max(max_out, x0 - px, px - x1, y0 - py, py - y1)
    return round(max_out, 2)


def _find_best_shift(
    xs: np.ndarray,
    ys: np.ndarray,
    dt: np.ndarray,
    width: int,
    height: int,
    radius: int = 12,
) -> tuple[int, int, float]:
    """Coarse-to-fine rigid translational shift minimizing mean Chamfer distance."""
    base_d = float(dt[ys, xs].mean())
    best_d, best_dx, best_dy = base_d, 0, 0
    for dx in range(-radius, radius + 1, 2):
        nxs = np.clip(xs + dx, 0, width - 1)
        for dy in range(-radius, radius + 1, 2):
            nys = np.clip(ys + dy, 0, height - 1)
            val = float(dt[nys, nxs].mean())
            if val < best_d:
                best_d, best_dx, best_dy = val, dx, dy
    for dx in range(max(-radius, best_dx - 1), min(radius, best_dx + 1) + 1):
        nxs = np.clip(xs + dx, 0, width - 1)
        for dy in range(max(-radius, best_dy - 1), min(radius, best_dy + 1) + 1):
            nys = np.clip(ys + dy, 0, height - 1)
            val = float(dt[nys, nxs].mean())
            if val < best_d:
                best_d, best_dx, best_dy = val, dx, dy
    return best_dx, best_dy, best_d


def _compute_ink_explained_pct(
    ink_crop: np.ndarray,
    all_pts: np.ndarray,
    cx0: int,
    cy0: int,
    tol_px: int = 4,
) -> float:
    """Fraction of dark ink pixels in bbox within ``tol_px`` of a sampled vector point."""
    total_ink = int(ink_crop.sum())
    if total_ink == 0 or len(all_pts) == 0:
        return 0.0
    ch, cw = ink_crop.shape
    mask = np.zeros((ch, cw), dtype=bool)
    lx = np.round(all_pts[:, 0]).astype(int) - cx0
    ly = np.round(all_pts[:, 1]).astype(int) - cy0
    valid = (lx >= -tol_px) & (lx < cw + tol_px) & (ly >= -tol_px) & (ly < ch + tol_px)
    lx = lx[valid]
    ly = ly[valid]
    if len(lx) == 0:
        return 0.0
    for ox in range(-tol_px, tol_px + 1):
        tx = lx + ox
        for oy in range(-tol_px, tol_px + 1):
            if ox * ox + oy * oy > tol_px * tol_px:
                continue
            ty = ly + oy
            in_b = (tx >= 0) & (tx < cw) & (ty >= 0) & (ty < ch)
            mask[ty[in_b], tx[in_b]] = True
    explained = int((ink_crop & mask).sum())
    return round(100.0 * explained / total_ink, 2)


def _check_scale_hygiene(det_dict: dict[str, Any], px_per_paper_in: float) -> dict[str, Any]:
    px_x = det_dict.get("px_per_ft_x")
    px_y = det_dict.get("px_per_ft_y")
    scale_label = str(det_dict.get("scale_label") or "N.T.S.")
    if not px_x or not px_y:
        return {"calibrated": False, "scale_deviation_pct": None, "aspect_distort_pct": None}
    px_xf, px_yf = float(px_x), float(px_y)
    aspect_distort_pct = round(100.0 * abs(px_xf - px_yf) / max(px_xf, px_yf, 1e-6), 2)
    dev_pct: float | None = None
    try:
        pred = predict_px_per_ft(scale_label, px_per_paper_in=px_per_paper_in)
    except ValueError:
        pred = None
    if pred and pred > 0:
        avg = 0.5 * (px_xf + px_yf)
        dev_pct = round(100.0 * (avg - pred) / pred, 2)
    return {
        "calibrated": True,
        "scale_deviation_pct": dev_pct,
        "aspect_distort_pct": aspect_distort_pct,
        "scale_flag": bool(
            (dev_pct is not None and abs(dev_pct) > 20.0) or aspect_distort_pct > 5.0
        ),
    }


def _find_bbox_collisions(sheet_id: str, details: list[dict[str, Any]]) -> list[dict[str, Any]]:
    collisions: list[dict[str, Any]] = []
    n_det = len(details)
    for i in range(n_det):
        d1 = details[i]
        if d1.get("view_type") in {"plan", "rcp"}:
            continue
        b1 = d1.get("bbox_px")
        if not b1 or len(b1) != 4:
            continue
        a1 = max(1, (b1[2] - b1[0]) * (b1[3] - b1[1]))
        for j in range(i + 1, n_det):
            d2 = details[j]
            if d2.get("view_type") in {"plan", "rcp"}:
                continue
            b2 = d2.get("bbox_px")
            if not b2 or len(b2) != 4:
                continue
            a2 = max(1, (b2[2] - b2[0]) * (b2[3] - b2[1]))
            ox = max(0, min(b1[2], b2[2]) - max(b1[0], b2[0]))
            oy = max(0, min(b1[3], b2[3]) - max(b1[1], b2[1]))
            area = ox * oy
            if area <= 400:
                continue
            frac = area / min(a1, a2)
            if frac <= 0.08:
                continue
            # Treat nearly-complete containment as an intentional nested inset
            nested = frac >= 0.95 and (min(a1, a2) / max(a1, a2)) <= 0.35
            collisions.append(
                {
                    "sheet_id": sheet_id,
                    "detail_a": d1["detail_id"],
                    "detail_b": d2["detail_id"],
                    "overlap_w": int(ox),
                    "overlap_h": int(oy),
                    "overlap_area": int(area),
                    "overlap_frac": round(frac, 3),
                    "nested_inset": nested,
                    "severity": "nested" if nested else ("severe" if frac > 0.30 else "minor"),
                }
            )
    return collisions


def _compute_elevation_datum_hits(
    det_dict: dict[str, Any],
    prims: list[dict[str, Any]],
    dt: np.ndarray,
    width: int,
    height: int,
) -> float | None:
    """Measure ink hit rate along horizontal datum/slab/roof lines on elevations/sections."""
    pts_list: list[np.ndarray] = []
    for prim in prims:
        if prim.get("kind") in {"datum_line", "structural_slab", "roof_profile"}:
            pts = _sample_primitive_px(prim, det_dict)
            if len(pts) > 0:
                pts_list.append(pts)
    if not pts_list:
        return None
    pts = np.vstack(pts_list)
    xs = np.clip(np.round(pts[:, 0]).astype(int), 0, width - 1)
    ys = np.clip(np.round(pts[:, 1]).astype(int), 0, height - 1)
    return round(100.0 * float((dt[ys, xs] <= 2.5).mean()), 1)


def _load_plan_calibration_rms(repo_root: Path) -> dict[str, float]:
    audit_path = repo_root / "drawings" / "plan_calibration_audit.json"
    if not audit_path.exists():
        return {}
    data = json.loads(audit_path.read_text(encoding="utf-8"))
    out: dict[str, float] = {}
    for entry in data.get("sheets", []):
        sid = entry.get("sheet_id")
        rms = entry.get("actual_rms_px")
        if sid and rms is not None:
            out[str(sid)] = float(rms)
    return out


def _evaluate_sheet(
    rec: SheetRecord,
    repo_root: Path,
    calib_rms_map: dict[str, float],
) -> tuple[dict[str, Any], list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    img_path = repo_root / "docsrc" / "_static" / "drawings" / rec.drawing_file
    gray = np.asarray(Image.open(img_path).convert("L"), dtype=np.float32)
    ink, dt = compute_ink_distance_map(gray)
    height, width = gray.shape

    detail_dicts = [d.to_dict() for d in rec.details]
    prim_dicts = [p.to_dict() for p in rec.primitives]
    prims_by_det: dict[str, list[dict[str, Any]]] = {}
    for prim in prim_dicts:
        prims_by_det.setdefault(str(prim["detail_id"]), []).append(prim)

    sheet_details: list[dict[str, Any]] = []
    flagged_prims: list[dict[str, Any]] = []
    all_prim_means: list[float] = []
    all_prim_hits2: list[float] = []

    for det_dict in detail_dicts:
        did = str(det_dict["detail_id"])
        d_prims = prims_by_det.get(did, [])
        phys_prims = [p for p in d_prims if p.get("kind") not in ANNOTATION_KINDS]
        anno_count = len(d_prims) - len(phys_prims)

        bbox = det_dict.get("bbox_px") or [0, 0, width, height]
        cx0 = max(0, int(bbox[0]))
        cy0 = max(0, int(bbox[1]))
        cx1 = min(width, int(bbox[2]))
        cy1 = min(height, int(bbox[3]))
        ink_crop = ink[cy0:cy1, cx0:cx1] if cx1 > cx0 and cy1 > cy0 else np.zeros((0, 0), dtype=bool)
        ink_density_pct = round(100.0 * float(ink_crop.mean()), 2) if ink_crop.size > 0 else 0.0

        max_overhang_px = _compute_max_overhang_px(det_dict, d_prims)
        scale_info = _check_scale_hygiene(det_dict, float(rec.px_per_paper_in))

        sample_chunks: list[np.ndarray] = []
        det_prim_means: list[float] = []
        det_prim_hits2: list[float] = []
        det_flagged_count = 0

        for prim in phys_prims:
            pts = _sample_primitive_px(prim, det_dict)
            if len(pts) == 0:
                continue
            sample_chunks.append(pts)
            xs = np.clip(np.round(pts[:, 0]).astype(int), 0, width - 1)
            ys = np.clip(np.round(pts[:, 1]).astype(int), 0, height - 1)
            dists = dt[ys, xs]
            mean_d = float(dists.mean())
            p90_d = float(np.percentile(dists, 90))
            hit2 = float((dists <= 2.0).mean())
            hit25 = float((dists <= 2.5).mean())
            cls_label = _classify_primitive(mean_d, hit2)

            det_prim_means.append(mean_d)
            det_prim_hits2.append(hit2)
            all_prim_means.append(mean_d)
            all_prim_hits2.append(hit2)

            if cls_label != "OK":
                det_flagged_count += 1
                flagged_prims.append(
                    {
                        "sheet_id": rec.sheet_id,
                        "detail_id": did,
                        "prim_id": prim["id"],
                        "kind": prim["kind"],
                        "label": prim.get("label") or "",
                        "notes": str(prim.get("notes") or "")[:90],
                        "mean_ink_dist_px": round(mean_d, 2),
                        "p90_ink_dist_px": round(p90_d, 2),
                        "hit_2px_pct": round(hit2 * 100.0, 1),
                        "hit_25px_pct": round(hit25 * 100.0, 1),
                        "classification": cls_label,
                        "is_core": rec.sheet_id in CORE_SHEETS,
                        "extreme": bool(mean_d >= 12.0 and hit2 < 0.05),
                    }
                )

        all_pts = np.vstack(sample_chunks) if sample_chunks else np.zeros((0, 2), dtype=np.float32)
        ink_explained_pct = (
            _compute_ink_explained_pct(ink_crop, all_pts, cx0, cy0) if ink_crop.size > 0 else 0.0
        )

        mean_ink_px: float | None = None
        hit2_pct: float | None = None
        hit25_pct: float | None = None
        best_shift_px: list[int] | None = None
        shifted_mean_px: float | None = None
        shift_gain_px: float | None = None
        shift_candidate = False

        if len(all_pts) > 0:
            xs = np.clip(np.round(all_pts[:, 0]).astype(int), 0, width - 1)
            ys = np.clip(np.round(all_pts[:, 1]).astype(int), 0, height - 1)
            d_all = dt[ys, xs]
            mean_ink_px = round(float(d_all.mean()), 2)
            hit2_pct = round(100.0 * float((d_all <= 2.0).mean()), 1)
            hit25_pct = round(100.0 * float((d_all <= 2.5).mean()), 1)

            is_horiz_plan = (
                rec.sheet_id in HORIZONTAL_PLAN_SHEETS
                and did.startswith("PLAN/")
            )
            if len(phys_prims) >= 2 and not is_horiz_plan:
                dx, dy, best_d = _find_best_shift(xs, ys, dt, width, height)
                gain = float(d_all.mean()) - best_d
                best_shift_px = [int(dx), int(dy)]
                shifted_mean_px = round(best_d, 2)
                shift_gain_px = round(gain, 2)
                if gain >= 1.2 and best_d <= 2.2:
                    shift_candidate = True

        view_type = str(det_dict.get("view_type") or "")
        if view_type in {"schedule", "notes"}:
            trace_status = "SCHEDULE_OR_NOTES"
        elif len(phys_prims) == 0:
            trace_status = "UNTRACED"
        elif len(phys_prims) <= 5 and ink_explained_pct < 15.0:
            trace_status = "UNDER_TRACED"
        else:
            trace_status = "TRACED"

        datum_hit_pct = None
        if rec.sheet_id in {"11-a11", "12-a12", "13-a13", "14-a14", "15-a15", "16-a16"}:
            datum_hit_pct = _compute_elevation_datum_hits(det_dict, d_prims, dt, width, height)

        sheet_details.append(
            {
                "sheet_id": rec.sheet_id,
                "detail_id": did,
                "title": str(det_dict.get("title") or ""),
                "view_type": view_type,
                "scale_label": str(det_dict.get("scale_label") or "N.T.S."),
                "total_prims": len(d_prims),
                "phys_prims": len(phys_prims),
                "anno_prims": anno_count,
                "flagged_prims": det_flagged_count,
                "mean_ink_px": mean_ink_px,
                "hit2_pct": hit2_pct,
                "hit25_pct": hit25_pct,
                "best_shift_px": best_shift_px,
                "shifted_mean_px": shifted_mean_px,
                "shift_gain_px": shift_gain_px,
                "shift_candidate": shift_candidate,
                "ink_density_pct": ink_density_pct,
                "ink_explained_pct": ink_explained_pct,
                "trace_status": trace_status,
                "max_overhang_px": max_overhang_px,
                "overhang_flag": max_overhang_px > OVERHANG_THRESHOLD_PX,
                "datum_hit_pct": datum_hit_pct,
                "calibration_rms_px": (
                    calib_rms_map.get(rec.sheet_id)
                    if rec.sheet_id in HORIZONTAL_PLAN_SHEETS and did.startswith("PLAN/")
                    else None
                ),
                **scale_info,
            }
        )

    collisions = _find_bbox_collisions(rec.sheet_id, detail_dicts)
    sheet_summary = {
        "sheet_id": rec.sheet_id,
        "series": rec.series,
        "batch": rec.batch,
        "is_core": rec.sheet_id in CORE_SHEETS,
        "detail_count": len(detail_dicts),
        "phys_prim_count": len(all_prim_means),
        "flagged_count": len(flagged_prims),
        "hallucination_count": sum(
            1 for p in flagged_prims if p["classification"] == "HALLUCINATION_OR_MISS"
        ),
        "mean_ink_px": round(float(np.mean(all_prim_means)), 2) if all_prim_means else None,
        "median_ink_px": round(float(np.median(all_prim_means)), 2) if all_prim_means else None,
        "hit2_pct": round(100.0 * float(np.mean(all_prim_hits2)), 1) if all_prim_hits2 else None,
        "calibration_rms_px": calib_rms_map.get(rec.sheet_id),
        "bbox_collision_count": sum(1 for c in collisions if not c["nested_inset"]),
    }
    return sheet_summary, sheet_details, flagged_prims, collisions


def _build_ask_user_candidates(
    details: list[dict[str, Any]],
    flagged_prims: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Rank high-leverage ambiguities where one architect decision unlocks many vectors."""
    candidates: list[dict[str, Any]] = []
    det_by_key = {(d["sheet_id"], d["detail_id"]): d for d in details}

    # Family 1: 07-a7 roof exhaust curbs vs 36-s5 steel roof framing
    a7_curbs = [
        p for p in flagged_prims if p["sheet_id"] == "07-a7" and "exhaust" in p["prim_id"]
    ]
    a7_plan = det_by_key.get(("07-a7", "PLAN/A7"))
    if a7_curbs:
        candidates.append(
            {
                "id": "ask-07-a7-roof-curbs",
                "sheet_id": "07-a7",
                "detail_id": "PLAN/A7",
                "priority": 1,
                "reason": (
                    f"{len(a7_curbs)} roof mechanical curb markers miss printed ink "
                    "(or are faint at scan resolution)."
                ),
                "question": (
                    "On 07-a7 (Roof Plan), please redline or circle the exact exhaust fan / "
                    "mechanical curb locations and confirm whether any of the circular skylights "
                    "should be paired with curbs from 36-s5."
                ),
            }
        )
    elif a7_plan and a7_plan.get("phys_prims", 0) > 0:
        candidates.append(
            {
                "id": "ask-07-a7-roof-curbs",
                "sheet_id": "07-a7",
                "detail_id": "PLAN/A7",
                "priority": 1,
                "reason": (
                    "7 unprinted placeholder exhaust-fan circles were removed from 07-a7 and "
                    "36-s5 because no matching 8-ft holes appear on the scans."
                ),
                "question": (
                    "On 07-a7 (Roof Plan), could you circle the exact real exhaust fan / roof "
                    "hatch curbs (and confirm if any of the 14 small conical skylights pair with "
                    "structural openings on 36-s5)?"
                ),
            }
        )

    # Family 2: 05-a5 control desk / entrance funnel
    a5_plan = det_by_key.get(("05-a5", "PLAN/A5"))
    if a5_plan:
        candidates.append(
            {
                "id": "ask-05-a5-control-desk",
                "sheet_id": "05-a5",
                "detail_id": "PLAN/A5",
                "priority": 2,
                "reason": (
                    "User previously flagged entrance funnel walls & control desk geometry "
                    "on Level 3 as high-value architectural anchors."
                ),
                "question": (
                    "On 05-a5 (Level 3 Plan), could you trace one quick polyline along the inner "
                    "face of the curved control desk and the angled entrance funnel walls so we "
                    "can lock the furniture layer against the construction plan?"
                ),
            }
        )

    # Family 3: High-ink untraced detail sheets (08-a8 RCP / 13-a13 / 11-a11 / 23-a23)
    untraced_high = [
        d
        for d in details
        if d["trace_status"] == "UNTRACED"
        and d["ink_density_pct"] >= 23.0
        and d["sheet_id"] in {"02-a2", "11-a11", "12-a12", "13-a13", "20-a20", "23-a23"}
    ]
    untraced_high.sort(key=lambda d: -d["ink_density_pct"])
    for det in untraced_high[:3]:
        candidates.append(
            {
                "id": f"ask-{det['sheet_id']}-{det['detail_id'].lower().replace('/', '-')}",
                "sheet_id": det["sheet_id"],
                "detail_id": det["detail_id"],
                "priority": 3,
                "reason": (
                    f"High-ink detail ({det['ink_density_pct']:.1f}% ink) with 0 traced vectors."
                ),
                "question": (
                    f"On {det['sheet_id']} ({det['detail_id']}), should this detail be prioritized "
                    "for full vector tracing or kept as an archival crop reference?"
                ),
            }
        )

    # Family 4: 08-a8 / 09-a9 RCP fixture conventions
    a8_plan = det_by_key.get(("08-a8", "PLAN/A8"))
    if a8_plan and (a8_plan["phys_prims"] < 15 or a8_plan["ink_explained_pct"] < 20.0):
        candidates.append(
            {
                "id": "ask-08-a8-rcp-fixtures",
                "sheet_id": "08-a8",
                "detail_id": "PLAN/A8",
                "priority": 2,
                "reason": (
                    f"Level 1 RCP has {a8_plan['phys_prims']} physical primitives "
                    f"({a8_plan['ink_explained_pct']:.1f}% ink explained)."
                ),
                "question": (
                    "On 08-a8 (Level 1 RCP), confirm whether the linear ceiling slots in the fan "
                    "bays are continuous recessed light troffers vs HVAC diffusers so we classify "
                    "them on the right MEP/lighting layer."
                ),
            }
        )

    candidates.sort(key=lambda c: c["priority"])
    return candidates[:6]


def evaluate_all_sheets(
    repo_root: Path,
    sheet_filter: str | None = None,
) -> dict[str, Any]:
    """Run the 6-pillar self-evaluation across all 47 sheets (or one sheet)."""
    sheets_dir = repo_root / "drawings" / "sheets"
    calib_rms_map = _load_plan_calibration_rms(repo_root)
    paths = sorted(sheets_dir.glob("*.json"))
    if sheet_filter:
        paths = [p for p in paths if p.stem == sheet_filter]
        if not paths:
            raise FileNotFoundError(f"Sheet not found: {sheet_filter}")

    sheets_out: list[dict[str, Any]] = []
    details_out: list[dict[str, Any]] = []
    flagged_out: list[dict[str, Any]] = []
    collisions_out: list[dict[str, Any]] = []

    core_prim_weighted_sum = 0.0
    core_prim_weighted_hit2 = 0.0
    core_prim_count = 0
    all_prim_weighted_sum = 0.0
    all_prim_weighted_hit2 = 0.0
    all_prim_count = 0

    for path in paths:
        rec = load_sheet_record(path)
        s_sum, s_dets, s_flags, s_cols = _evaluate_sheet(rec, repo_root, calib_rms_map)
        sheets_out.append(s_sum)
        details_out.extend(s_dets)
        flagged_out.extend(s_flags)
        collisions_out.extend(s_cols)

        cnt = s_sum["phys_prim_count"]
        if cnt > 0 and s_sum["mean_ink_px"] is not None and s_sum["hit2_pct"] is not None:
            all_prim_weighted_sum += s_sum["mean_ink_px"] * cnt
            all_prim_weighted_hit2 += s_sum["hit2_pct"] * cnt
            all_prim_count += cnt
            if s_sum["is_core"]:
                core_prim_weighted_sum += s_sum["mean_ink_px"] * cnt
                core_prim_weighted_hit2 += s_sum["hit2_pct"] * cnt
                core_prim_count += cnt

    flagged_out.sort(key=lambda p: (-p["mean_ink_dist_px"], p["hit_2px_pct"]))
    shift_candidates = sorted(
        [d for d in details_out if d["shift_candidate"]],
        key=lambda d: -(d["shift_gain_px"] or 0.0),
    )
    active_collisions = sorted(
        [c for c in collisions_out if not c["nested_inset"]],
        key=lambda c: -c["overlap_frac"],
    )
    severe_collisions = [c for c in active_collisions if c["severity"] == "severe"]
    core_extreme = [p for p in flagged_out if p["is_core"] and p["extreme"]]

    summary = {
        "sheet_count": len(sheets_out),
        "detail_count": len(details_out),
        "scored_detail_count": sum(1 for d in details_out if d["mean_ink_px"] is not None),
        "untraced_detail_count": sum(1 for d in details_out if d["trace_status"] == "UNTRACED"),
        "under_traced_detail_count": sum(
            1 for d in details_out if d["trace_status"] == "UNDER_TRACED"
        ),
        "phys_prim_count": all_prim_count,
        "overall_mean_ink_px": (
            round(all_prim_weighted_sum / all_prim_count, 2) if all_prim_count else 0.0
        ),
        "overall_hit2_pct": (
            round(all_prim_weighted_hit2 / all_prim_count, 1) if all_prim_count else 0.0
        ),
        "core_phys_prim_count": core_prim_count,
        "core_mean_ink_px": (
            round(core_prim_weighted_sum / core_prim_count, 2) if core_prim_count else 0.0
        ),
        "core_hit2_pct": (
            round(core_prim_weighted_hit2 / core_prim_count, 1) if core_prim_count else 0.0
        ),
        "flagged_prim_count": len(flagged_out),
        "hallucination_count": sum(
            1 for p in flagged_out if p["classification"] == "HALLUCINATION_OR_MISS"
        ),
        "core_extreme_hallucinations": len(core_extreme),
        "shift_candidate_count": len(shift_candidates),
        "bbox_collision_count": len(active_collisions),
        "severe_bbox_collision_count": len(severe_collisions),
        "overhang_detail_count": sum(1 for d in details_out if d["overhang_flag"]),
        "scale_flag_count": sum(1 for d in details_out if d.get("scale_flag")),
    }

    triage = {
        "fix_now_primitives": [
            p for p in flagged_out
            if p["sheet_id"] in EXTENDED_CORE_SHEETS
            and p["classification"] == "HALLUCINATION_OR_MISS"
        ][:60],
        "auto_shift_details": [
            {
                "sheet_id": d["sheet_id"],
                "detail_id": d["detail_id"],
                "mean_ink_px": d["mean_ink_px"],
                "shifted_mean_px": d["shifted_mean_px"],
                "best_shift_px": d["best_shift_px"],
                "shift_gain_px": d["shift_gain_px"],
            }
            for d in shift_candidates
        ],
        "bbox_collisions": active_collisions,
        "ask_user_candidates": _build_ask_user_candidates(details_out, flagged_out),
    }

    return {
        "summary": summary,
        "sheets": sheets_out,
        "details": details_out,
        "flagged_primitives": flagged_out,
        "bbox_collisions": collisions_out,
        "triage": triage,
    }
