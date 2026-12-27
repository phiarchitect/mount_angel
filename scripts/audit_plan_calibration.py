"""Audit multi-landmark affine WP calibration accuracy across all 16 horizontal plan sheets."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from phiarchitect.mountangel.scriptorium.cad import fit_wp_calibration
from phiarchitect.mountangel.vectors import AaltoGeometry as G

SHEETS_DIR = REPO_ROOT / "drawings" / "sheets"
REPORT_PATH = REPO_ROOT / "drawings" / "plan_calibration_audit.json"
MAX_RMS_PX = 1.2

WPS: dict[str, tuple[float, float]] = {
    "WP1": G.WP1,
    "WP2": G.WP2,
    "WP3": G.WP3,
    "WP3A": G.WP3A,
    "WP4": G.WP4,
    "WP5": G.WP5,
    "WP6": G.WP6,
    "WP8": G.WP8,
    "WP10": G.WP10,
}

# Verified scan-pixel landmarks measured directly from zoomed 5px/10px pixel-grid crops
PLAN_LANDMARKS: dict[str, list[tuple[str, tuple[float, float]]]] = {
    "02-a2": [
        ("WP4", (412.7, 375.0)),
        ("WP5", (455.5, 299.2)),
        ("WP6", (536.6, 249.8)),
        ("WP8", (631.0, 250.3)),
        ("WP10", (719.7, 277.6)),
        ("WP1", (661.3, 502.6)),
    ],
    "03-a3": [
        ("WP3", (619.5, 420.5)),
        ("WP3A", (625.0, 410.0)),
        ("WP4", (319.5, 376.0)),
        ("WP5", (404.5, 223.5)),
        ("WP6", (568.0, 121.5)),
        ("WP8", (761.0, 120.5)),
        ("WP10", (941.5, 171.0)),
    ],
    "04-a4": [
        ("WP3", (621.0, 420.5)),
        ("WP4", (321.0, 376.0)),
        ("WP5", (405.5, 222.5)),
        ("WP6", (569.5, 121.0)),
        ("WP8", (762.5, 120.0)),
        ("WP10", (943.5, 170.5)),
        ("WP1", (832.5, 624.5)),
    ],
    "05-a5": [
        ("WP3", (622.0, 420.0)),
        ("WP3A", (627.5, 408.5)),
        ("WP4", (321.8, 375.5)),
        ("WP5", (406.5, 222.0)),
        ("WP6", (570.5, 120.5)),
        ("WP8", (763.5, 119.5)),
        ("WP10", (944.8, 170.0)),
        ("WP1", (833.5, 623.5)),
    ],
    "06-a6": [
        ("WP3", (693.7, 693.6)),
        ("WP3A", (704.5, 670.9)),
        ("WP4", (92.5, 603.5)),
        ("WP5", (263.0, 297.5)),
        ("WP6", (591.6, 94.4)),
        ("WP8", (978.5, 92.8)),
    ],
    "07-a7": [
        ("WP3", (619.3, 418.2)),
        ("WP3A", (624.7, 406.8)),
        ("WP4", (318.7, 371.6)),
        ("WP5", (404.6, 218.2)),
        ("WP6", (569.5, 116.7)),
        ("WP8", (763.0, 116.7)),
        ("WP10", (944.4, 168.7)),
        ("WP1", (830.0, 623.8)),
    ],
    "08-a8": [
        ("WP3", (618.0, 422.0)),
        ("WP3A", (623.5, 411.0)),
        ("WP4", (318.0, 377.5)),
        ("WP5", (403.0, 224.5)),
        ("WP6", (566.5, 122.0)),
        ("WP8", (760.0, 121.0)),
        ("WP10", (941.0, 172.0)),
    ],
    "09-a9": [
        ("WP3", (615.0, 419.5)),
        ("WP3A", (620.5, 408.0)),
        ("WP4", (315.0, 374.5)),
        ("WP5", (399.5, 221.0)),
        ("WP6", (564.0, 118.5)),
        ("WP8", (757.0, 118.0)),
        ("WP10", (938.5, 169.0)),
    ],
    "10-a10": [
        ("WP3", (623.4, 422.2)),
        ("WP3A", (628.8, 410.9)),
        ("WP4", (323.6, 376.0)),
        ("WP5", (409.2, 223.6)),
        ("WP6", (573.6, 122.8)),
        ("WP8", (766.7, 122.7)),
        ("WP10", (947.7, 174.3)),
        ("WP1", (833.6, 626.4)),
    ],
    "29-f1": [
        ("WP3", (615.0, 418.0)),
        ("WP3A", (620.5, 407.0)),
        ("WP4", (315.5, 373.5)),
        ("WP5", (401.0, 221.0)),
        ("WP6", (565.5, 120.5)),
        ("WP8", (758.5, 120.0)),
        ("WP10", (939.5, 170.5)),
    ],
    "30-f2": [
        ("WP3", (619.0, 419.0)),
        ("WP4", (320.0, 373.0)),
        ("WP5", (405.5, 221.5)),
        ("WP6", (569.5, 121.0)),
        ("WP8", (762.5, 120.5)),
        ("WP10", (943.5, 171.5)),
        ("WP1", (830.5, 625.5)),
    ],
    "31-f3": [
        ("WP4", (319.0, 378.0)),
        ("WP5", (404.5, 227.5)),
        ("WP6", (567.5, 128.0)),
        ("WP8", (759.0, 128.5)),
        ("WP10", (938.5, 179.5)),
    ],
    "33-s2": [
        ("WP3", (619.5, 417.5)),
        ("WP3A", (625.0, 406.0)),
        ("WP4", (319.2, 371.5)),
        ("WP5", (404.7, 217.0)),
        ("WP6", (569.2, 114.8)),
        ("WP8", (762.6, 114.2)),
        ("WP10", (943.9, 166.0)),
        ("WP1", (830.7, 623.7)),
    ],
    "34-s3": [
        ("WP3", (617.7, 417.5)),
        ("WP3A", (623.0, 406.0)),
        ("WP4", (317.8, 373.0)),
        ("WP5", (402.5, 218.0)),
        ("WP6", (566.5, 116.0)),
        ("WP8", (759.5, 115.0)),
        ("WP10", (940.8, 165.5)),
        ("WP1", (829.5, 622.5)),
    ],
    "35-s4": [
        ("WP3", (617.8, 417.3)),
        ("WP3A", (623.2, 405.8)),
        ("WP4", (317.6, 372.1)),
        ("WP5", (402.5, 217.3)),
        ("WP6", (566.5, 114.5)),
        ("WP8", (759.6, 113.4)),
        ("WP10", (941.0, 164.7)),
        ("WP1", (829.2, 622.9)),
    ],
    "36-s5": [
        ("WP3", (618.2, 418.2)),
        ("WP3A", (623.6, 406.7)),
        ("WP4", (318.4, 371.1)),
        ("WP5", (404.3, 217.0)),
        ("WP6", (568.8, 115.2)),
        ("WP8", (761.8, 115.4)),
        ("WP10", (942.8, 167.8)),
        ("WP1", (828.2, 625.1)),
    ],
}


def compute_calibration_audit() -> dict[str, Any]:
    """Compare active sheet JSON calibrations against verified scan-pixel WP landmarks."""
    results: list[dict[str, Any]] = []
    failures: list[str] = []

    for sid, landmarks in PLAN_LANDMARKS.items():
        pairs = [(WPS[lbl], px) for lbl, px in landmarks]
        fit = fit_wp_calibration(pairs)

        rec = json.loads((SHEETS_DIR / f"{sid}.json").read_text(encoding="utf-8"))
        pdet = next(d for d in rec["details"] if d["detail_id"].startswith("PLAN/"))
        ox, oy = pdet["origin_px"]
        sx, sy = pdet["px_per_ft_x"], pdet["px_per_ft_y"]
        rad = math.radians(pdet.get("rot_deg") or 0.0)
        c, s = math.cos(rad), math.sin(rad)

        residuals: list[dict[str, Any]] = []
        sq_errs: list[float] = []
        max_err = 0.0
        for lbl, (tx, ty) in landmarks:
            u, v = WPS[lbl]
            px = ox + (u * c - v * s) * sx
            py = oy - (u * s + v * c) * sy
            dx, dy = tx - px, ty - py
            err = math.hypot(dx, dy)
            sq_errs.append(err * err)
            max_err = max(max_err, err)
            residuals.append({
                "wp": lbl,
                "target_px": [tx, ty],
                "pred_px": [round(px, 2), round(py, 2)],
                "err_px": round(err, 3),
            })

        actual_rms = math.sqrt(sum(sq_errs) / len(sq_errs))
        ok = actual_rms <= MAX_RMS_PX
        if not ok:
            failures.append(f"{sid}: actual_rms_px={actual_rms:.3f} > {MAX_RMS_PX}")

        results.append({
            "sheet_id": sid,
            "detail_id": pdet["detail_id"],
            "landmark_count": len(landmarks),
            "active_origin_px": [ox, oy],
            "active_px_per_ft": [sx, sy],
            "active_rot_deg": pdet.get("rot_deg") or 0.0,
            "actual_rms_px": round(actual_rms, 3),
            "actual_max_err_px": round(max_err, 3),
            "fitted": fit,
            "status": "ok" if ok else "drift",
            "residuals": residuals,
        })

    return {
        "sheet_count": len(results),
        "max_allowed_rms_px": MAX_RMS_PX,
        "failure_count": len(failures),
        "max_rms_px": round(max(r["actual_rms_px"] for r in results), 3),
        "failures": failures,
        "sheets": results,
    }


def main() -> int:
    report = compute_calibration_audit()
    REPORT_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(
        f"[calib] sheets={report['sheet_count']} failures={report['failure_count']} "
        f"max_rms_px={report['max_rms_px']:.3f} -> {REPORT_PATH.name}"
    )
    for row in report["sheets"]:
        flag = "OK" if row["status"] == "ok" else "DRIFT"
        print(
            f"  [{flag}] {row['sheet_id']:6s} rms={row['actual_rms_px']:.3f}px max={row['actual_max_err_px']:.3f}px "
            f"n={row['landmark_count']} fit={row['fitted']['origin_px']} ({row['fitted']['px_per_ft_x']},{row['fitted']['px_per_ft_y']}) rot={row['fitted']['rot_deg']}"
        )
    return 0 if report["failure_count"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
