"""Automated 3D Cross-Plane Alignment Audit (Plans x Vertical Sections & F.O.C. Axes).

Checks every vertical section in ``docsrc/_static/scriptorium/placements_3d.json``:
1. Labeled horizontal floor/ceiling/steel ``datum_line`` primitives project to the
   true architectural Z-elevation within ``+/- 0.75 ft`` (``+/- 0.25 ft`` on primary
   anchored floor/ceiling datums).
2. All 22 core wall, stair, retaining, and parapet sections carry a vertical
   ``L-ANNO-FOC`` concrete-face alignment axis passing through ``u = 0.0``
   (distance from ``origin_m`` along ``u_axis`` ``<= 0.05 ft``).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

PLACEMENTS_PATH = REPO_ROOT / "docsrc" / "_static" / "scriptorium" / "placements_3d.json"
OUT_PATH = REPO_ROOT / "drawings" / "alignment_3d_audit.json"

FT_TO_M = 0.3048
M_TO_FT = 1.0 / FT_TO_M

# Canonical architectural Z elevations (ft relative to Level 3 EL. +128'-6" = 0.0')
EXPECTED_DATUM_Z_FT: dict[str, float] = {
    "L3 +128'-6\"": 0.0,
    "L2 +114'-6\"": -14.0,
    "L1 +100'-0\"": -28.5,
    "LOBBY +129'-10\"": 1.3333,
    "CEIL +139'-10\"": 11.3333,
    "T.O. WF +143'-9\"": 15.2813,
    "DECK +145'-10\"": 17.3333,
}

# Primary anchored floor/ceiling datums expect tighter tolerance (<= 0.25 ft)
PRIMARY_TOL_FT = 0.25
SECONDARY_TOL_FT = 0.75
FOC_U_TOL_FT = 0.05

# Core 22 wall, stair, retaining, and parapet sections requiring a vertical F.O.C. axis at u=0
REQUIRED_FOC_KEYS: tuple[str, ...] = (
    "17-a17:1A/A17",
    "17-a17:1B/A17",
    "17-a17:1C/A17",
    "17-a17:1D/A17",
    "17-a17:2A/A17",
    "17-a17:2B/A17",
    "17-a17:3A/A17",
    "17-a17:3B/A17",
    "17-a17:4A/A17",
    "17-a17:4B/A17",
    "17-a17:5A/A17",
    "17-a17:5B/A17",
    "18-a18:1/A18",
    "18-a18:2/A18",
    "18-a18:3/A18",
    "18-a18:5A/A18",
    "18-a18:5B/A18",
    "45-s14:F/S14",
    "37-s6:RET_WALL/S6",
    "22-a22:STAIR1_SECT/A22",
    "22-a22:STAIR2_SECT/A22",
    "23-a23:STAIR4/A23",
    "07-a7:1/A7",
    "07-a7:2/A7",
)


def _dot3(a: list[float], b: list[float]) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def run_audit() -> dict[str, Any]:
    """Evaluate 3D Z-datum and vertical F.O.C. alignment across all placements."""
    doc = json.loads(PLACEMENTS_PATH.read_text(encoding="utf-8"))
    by_key = {str(p["key"]): p for p in doc["placements"]}

    z_checks: list[dict[str, Any]] = []
    foc_checks: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []

    for key, pl in sorted(by_key.items()):
        v_ax = pl.get("v_axis") or [0.0, 0.0, 1.0]
        if abs(float(v_ax[2])) < 0.9:
            continue
        for pr in pl.get("primitives", []):
            if pr.get("kind") != "datum_line":
                continue
            lbl = str(pr.get("prim_label") or "").strip()
            if lbl not in EXPECTED_DATUM_Z_FT:
                continue
            pts = pr.get("points_m") or []
            if len(pts) < 2:
                continue
            z0 = float(pts[0][2]) * M_TO_FT
            z1 = float(pts[1][2]) * M_TO_FT
            if abs(z1 - z0) > 0.1:
                continue  # skip non-horizontal lines
            z_exp = EXPECTED_DATUM_Z_FT[lbl]
            delta = round(z0 - z_exp, 4)
            is_primary = lbl == str(pl.get("datum_el") or "").strip()
            tol = PRIMARY_TOL_FT if is_primary else SECONDARY_TOL_FT
            ok = abs(delta) <= tol
            rec = {
                "key": key,
                "label": lbl,
                "z_actual_ft": round(z0, 4),
                "z_expected_ft": z_exp,
                "delta_ft": delta,
                "tol_ft": tol,
                "status": "ok" if ok else "fail",
            }
            z_checks.append(rec)
            if not ok:
                failures.append({"type": "z_datum", **rec})

    for key in REQUIRED_FOC_KEYS:
        pl = by_key.get(key)
        if pl is None:
            rec = {"key": key, "status": "fail", "reason": "missing_placement"}
            foc_checks.append(rec)
            failures.append({"type": "foc_axis", **rec})
            continue
        foc_prims = [
            pr for pr in pl.get("primitives", [])
            if pr.get("kind") == "datum_line" and pr.get("ingetrazo_layer") == "L-ANNO-FOC"
        ]
        if not foc_prims:
            rec = {"key": key, "status": "fail", "reason": "missing_L-ANNO-FOC"}
            foc_checks.append(rec)
            failures.append({"type": "foc_axis", **rec})
            continue
        pr = foc_prims[0]
        org = [float(v) for v in pl["origin_m"]]
        u_ax = [float(v) for v in pl["u_axis"]]
        p0 = [float(v) for v in pr["points_m"][0]]
        p1 = [float(v) for v in pr["points_m"][1]]
        u0_ft = _dot3([p0[i] - org[i] for i in range(3)], u_ax) * M_TO_FT
        u1_ft = _dot3([p1[i] - org[i] for i in range(3)], u_ax) * M_TO_FT
        max_u_err = round(max(abs(u0_ft), abs(u1_ft)), 4)
        dz_span_ft = round(abs(p1[2] - p0[2]) * M_TO_FT, 3)
        ok = max_u_err <= FOC_U_TOL_FT and dz_span_ft >= 1.0
        rec = {
            "key": key,
            "label": pr.get("prim_label"),
            "max_u_err_ft": max_u_err,
            "dz_span_ft": dz_span_ft,
            "status": "ok" if ok else "fail",
        }
        foc_checks.append(rec)
        if not ok:
            failures.append({"type": "foc_axis", **rec})

    # Also check 18-a18:4/A18 optional R=28'-10" datum
    extra_foc_keys = [
        k for k, pl in sorted(by_key.items())
        if k not in REQUIRED_FOC_KEYS
        and any(pr.get("kind") == "datum_line" and pr.get("ingetrazo_layer") == "L-ANNO-FOC" for pr in pl.get("primitives", []))
    ]

    max_z_err = max((abs(c["delta_ft"]) for c in z_checks), default=0.0)
    max_foc_err = max((c.get("max_u_err_ft", 0.0) for c in foc_checks if "max_u_err_ft" in c), default=0.0)
    return {
        "schema_version": "1.0",
        "z_checked": len(z_checks),
        "foc_checked": len(foc_checks),
        "extra_foc_keys": extra_foc_keys,
        "failures": len(failures),
        "max_z_err_ft": round(max_z_err, 4),
        "max_foc_err_ft": round(max_foc_err, 4),
        "failure_details": failures,
        "z_checks": z_checks,
        "foc_checks": foc_checks,
    }


def main() -> int:
    report = run_audit()
    OUT_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(
        f"[align3d] z_checks={report['z_checked']} (max_err={report['max_z_err_ft']}ft) "
        f"foc_checks={report['foc_checked']} (max_u_err={report['max_foc_err_ft']}ft) "
        f"failures={report['failures']}"
    )
    if report["failures"]:
        for f in report["failure_details"]:
            print("  FAIL:", f, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
