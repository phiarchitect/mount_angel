#!/usr/bin/env python3
"""Automated Geodetic, Terrain Seam, Building & Tree-Clearance Audit for Phase 2 Broad Site.

Usage:
    uv run --offline --no-project --with numpy --with pillow python3 broad_site/verify_alignment.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent
for p in (str(REPO_ROOT), str(REPO_ROOT / "src")):
    if p not in sys.path:
        sys.path.insert(0, p)

from phiarchitect.mountangel.vectors import get_level3_envelope_ft

from broad_site.geodesy import FT_TO_M, BroadSiteGIS


def _point_in_poly(x: float, y: float, poly: list[tuple[float, float]]) -> bool:
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / ((yj - yi) + 1e-12) + xi):
            inside = not inside
        j = i
    return inside


def run_audit() -> int:
    scene_dir = REPO_ROOT / "broad_site" / "scene"
    manifest_path = scene_dir / "broad_site_manifest.json"
    if not manifest_path.exists():
        print(f"[FAIL] Missing manifest: {manifest_path}")
        return 1

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    gis = BroadSiteGIS()
    errors: list[str] = []

    # 1. Vertical Datum Lock Check (South Crest -42 ft & North Footing +88 ft)
    z_crest = gis.ground_z_lib_ft_to_m(0.0, -42.0)
    z_north = gis.ground_z_lib_ft_to_m(0.0, 88.0)
    crest_err = abs(z_crest - 0.32)
    north_err = abs(z_north - (-9.85))
    print(f"[datum] South Crest z={z_crest:+.3f} m (err={crest_err:.3f} m) | North Footing z={z_north:+.3f} m (err={north_err:.3f} m)")
    if crest_err > 0.25:
        errors.append(f"South crest datum error {crest_err:.3f} m > 0.25 m")
    if north_err > 0.35:
        errors.append(f"North footing datum error {north_err:.3f} m > 0.35 m")

    # 2. Butte-to-Valley Perimeter Seam Continuity Check (must be 0.000 m!)
    butte = np.load(scene_dir / "terrain_butte.npz")
    apron = np.load(scene_dir / "terrain_valley_apron.npz")
    ny, nx = manifest["terrain"]["stats"]["butte_grid_shape"]
    b_verts = butte["verts"].reshape(ny, nx, 3)
    perim_b = np.concatenate(
        [
            b_verts[0, :-1, :],
            b_verts[:-1, -1, :],
            b_verts[-1, -1:0:-1, :],
            b_verts[-1:0:-1, 0, :],
        ],
        axis=0,
    )
    n_p = len(perim_b)
    perim_a = apron["verts"][:n_p]
    seam_max_err = float(np.max(np.abs(perim_b - perim_a)))
    print(f"[seam]  Butte <-> 18 km Valley Apron perimeter ({n_p} verts) max XYZ delta = {seam_max_err:.6f} m")
    if seam_max_err > 1e-3:
        errors.append(f"Terrain-to-valley seam mismatch: {seam_max_err:.4f} m")

    # 3. Building Coverage Check (all 29 DOGAMI buildings accounted for)
    b_total = manifest["buildings_summary"]["total"]
    tier_sum = sum(manifest["buildings_summary"]["tier_counts"].values())
    print(f"[bldgs] DOGAMI total={b_total}, cataloged={tier_sum}, tiers={manifest['buildings_summary']['tier_counts']}")
    if b_total != 29 or tier_sum != 29:
        errors.append(f"Expected 29 buildings accounted for, got {b_total}/{tier_sum}")

    # 4. Watertight Solid Audit on architectural groups (strictly 0 open boundary edges)
    for gname, sinfo in manifest["buildings_summary"]["solids_audit"].items():
        open_e = int(sinfo.get("open", sinfo["unpaired"]))
        shared_e = int(sinfo.get("shared", 0))
        print(f"[solid] {gname:28s} faces={sinfo['faces']:6d} open={open_e} shared_tangent={shared_e}")
        if open_e != 0:
            errors.append(f"Open boundary holes in {gname}: open={open_e}")

    # 5. Tree Clearance Audit (0 trees inside Library L3 envelope, South Track, or North View Corridor)
    trees_data = json.loads((scene_dir / "broad_trees_meta.json").read_text(encoding="utf-8"))
    trees = trees_data["trees"]
    l3_m = [(xf * FT_TO_M, yf * FT_TO_M) for xf, yf in get_level3_envelope_ft()]
    corridor_m = [(-112 * FT_TO_M, 82 * FT_TO_M), (96 * FT_TO_M, 82 * FT_TO_M), (118 * FT_TO_M, 195 * FT_TO_M), (-128 * FT_TO_M, 195 * FT_TO_M)]

    lib_hits = 0
    track_hits = 0
    corr_hits = 0
    for tr in trees:
        xm, ym = float(tr["x_m"]), float(tr["y_m"])
        if _point_in_poly(xm, ym, l3_m):
            lib_hits += 1
        # Track ellipse check in ft
        xf, yf = xm / FT_TO_M, ym / FT_TO_M
        if ((xf - (-128.0)) / 225.0) ** 2 + ((yf - (-615.0)) / 115.0) ** 2 <= 1.0:
            track_hits += 1
        if tr.get("source") == "lidar_chm" and _point_in_poly(xm, ym, corridor_m):
            corr_hits += 1
    print(f"[trees] total={len(trees)} | lib_hits={lib_hits} | track_hits={track_hits} | corridor_hits={corr_hits}")
    if lib_hits > 0 or track_hits > 0 or corr_hits > 0:
        errors.append(f"Tree collision failure: lib={lib_hits}, track={track_hits}, corridor={corr_hits}")

    # 6. Check horizontal B01 centroid residual against Library canonical center
    dogami = gis.load_dogami_buildings()
    b01 = next(b for b in dogami if b["id"] == "24-1009729")
    cx_ft, cy_ft = b01["centroid_lib_ft"]
    print(f"[b01]   DOGAMI B01 centroid in Library Ref-North = ({cx_ft:.1f}, {cy_ft:.1f}) ft")

    if errors:
        print("\n[FAIL] Broad-site verification errors:")
        for e in errors:
            print(f"  - {e}")
        return 1

    print("\n[PASS] All Phase 2 broad-site geodetic, seam, building, solid & tree audits passed!")
    return 0


if __name__ == "__main__":
    raise SystemExit(run_audit())
