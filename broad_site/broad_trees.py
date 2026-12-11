"""3-Ring Hybrid Hero + 1 m DOGAMI LiDAR CHM Forest Pipeline for Mount Angel Butte.

Merges:
  1. Our curated hilltop hero specimen catalog (`CAMPUS_TREES` — Cedars of Lebanon,
     Copper Beeches, South Quad 100-ft Giant Sequoias, Sheet 02-A2 Preserved Grove)
     re-seated onto the exact 1 m DOGAMI LiDAR bare-earth DTM.
  2. ~900+ real 1 m LiDAR CHM canopy peaks detected across the full 1.4 km x 1.2 km
     Mount Angel Butte escarpment and Willamette Valley perimeter, strictly masked
     out of all 29 building footprints, Library North View Corridor, Abbey Drive,
     formal Quad walkways, and the South Athletic Track oval.
  3. 3-Ring Instanced LOD tagging (`hero` < 185 m, `mid` 185..520 m, `far` >= 520 m)
     so Blender 5.2 Cycles renders ~950–1,050 authentic Pacific Northwest trees
     (Douglas-fir, Giant Sequoia, Cedar of Lebanon, Oregon White Oak, Copper Beech)
     with linked mesh datablocks and minimal VRAM overhead on Colab L4.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import numpy as np
from ingetrazo_3d.components.campus_trees import CAMPUS_TREES, hash_seed
from ingetrazo_3d.components.site_terrain import get_post_knox_spec
from ingetrazo_3d.components.tree_prototypes import SPECIES_CANONICAL_HR
from phiarchitect.mountangel.vectors import get_level3_envelope_ft

from .geodesy import FT_TO_M, BroadSiteGIS, lib_ft_to_utm, utm_to_lib_m

# Canonical H/R ratios including our new Pacific Northwest Douglas-fir species
BROAD_SPECIES_HR: dict[str, float] = {
    **SPECIES_CANONICAL_HR,
    "douglas_fir": 3.45,
}


def _point_in_poly_2d(x: float, y: float, poly: list[tuple[float, float]]) -> bool:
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


def _dist_point_to_poly_edge(x: float, y: float, poly: list[tuple[float, float]]) -> float:
    best = 1e9
    n = len(poly)
    for i in range(n):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % n]
        dx, dy = x1 - x0, y1 - y0
        l2 = dx * dx + dy * dy
        if l2 < 1e-9:
            d = math.hypot(x - x0, y - y0)
        else:
            t = max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / l2))
            d = math.hypot(x - (x0 + t * dx), y - (y0 + t * dy))
        best = min(best, d)
    return best


def _build_exclusion_mask_utm(
    gis: BroadSiteGIS,
    dogami_buildings: list[dict[str, Any]],
) -> tuple[np.ndarray, list[list[tuple[float, float]]]]:
    """Build 1 m UTM boolean mask excluding all 29 buildings, Library, track & walkways."""
    rows, cols = gis.chm_m.shape
    mask = np.zeros((rows, cols), dtype=bool)
    lib_polys_m: list[list[tuple[float, float]]] = []

    def _mask_poly_utm(ring_utm: list[tuple[float, float]], buf_m: float) -> None:
        es = [p[0] for p in ring_utm]
        ns = [p[1] for p in ring_utm]
        c0 = max(0, math.floor((min(es) - buf_m - gis.e0) / gis.px_m))
        c1 = min(cols - 1, math.ceil((max(es) + buf_m - gis.e0) / gis.px_m))
        r0 = max(0, math.floor((gis.n1 - (max(ns) + buf_m)) / gis.px_m))
        r1 = min(rows - 1, math.ceil((gis.n1 - (min(ns) - buf_m)) / gis.px_m))
        for rr in range(r0, r1 + 1):
            pn = gis.n1 - (rr + 0.5) * gis.px_m
            for cc in range(c0, c1 + 1):
                pe = gis.e0 + (cc + 0.5) * gis.px_m
                if _point_in_poly_2d(pe, pn, ring_utm) or (
                    buf_m > 0.0 and _dist_point_to_poly_edge(pe, pn, ring_utm) <= buf_m
                ):
                    mask[rr, cc] = True

    # 1. All 29 DOGAMI building footprints (+3.5 m drip-line buffer)
    for b in dogami_buildings:
        _mask_poly_utm(b["ring_utm"], buf_m=3.5)
        lib_polys_m.append(b["ring_lib_m"])

    # 2. Exact Aalto Library L3 envelope, South Forecourt Plaza & Post-Knox (+4.0 m)
    l3_utm = [lib_ft_to_utm(xf, yf, gis.datum_utm) for xf, yf in get_level3_envelope_ft()]
    _mask_poly_utm(l3_utm, buf_m=4.5)
    lib_polys_m.append([(xf * FT_TO_M, yf * FT_TO_M) for xf, yf in get_level3_envelope_ft()])

    plaza_ft = [(-100.0, -82.0), (25.0, -82.0), (25.0, -48.0), (-100.0, -48.0)]
    _mask_poly_utm([lib_ft_to_utm(xf, yf, gis.datum_utm) for xf, yf in plaza_ft], buf_m=2.0)

    _, _, _, pk_poly_ft, _, _ = get_post_knox_spec()
    _mask_poly_utm([lib_ft_to_utm(xf, yf, gis.datum_utm) for xf, yf in pk_poly_ft], buf_m=3.5)

    # 3. Tier 1 Hero footprints (Aquinas, Monastery+Church, Anselm, Damian, Annunciation, St. Benedict, Abbey Press)
    hero_rects_ft = [
        (150.0, -52.0, 326.0, 56.0),     # Aquinas + rear annex
        (224.0, -360.0, 492.0, -34.0),   # Church + Bell Tower + Grand Monastery
        (-332.0, -144.0, -154.0, -10.0), # Anselm Hall
        (-482.0, -308.0, -370.0, -140.0),# Damian Center
        (-364.0, -406.0, -134.0, -312.0),# Annunciation Hall
        (190.0, -450.0, 358.0, -388.0),  # St. Benedict Guesthouse
        (-610.0, 2.0, -392.0, 68.0),     # Full NW Abbey Press
    ]
    for x0, y0, x1, y1 in hero_rects_ft:
        rect_ft = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        _mask_poly_utm([lib_ft_to_utm(xf, yf, gis.datum_utm) for xf, yf in rect_ft], buf_m=2.5)
        lib_polys_m.append([(xf * FT_TO_M, yf * FT_TO_M) for xf, yf in rect_ft])

    # 4. South Athletic Track & Field oval (keep track & infield completely tree-free!)
    cx_ft, cy_ft = -128.0, -615.0
    oval_utm = [
        lib_ft_to_utm(
            cx_ft + 235.0 * math.cos(2.0 * math.pi * k / 24.0),
            cy_ft + 124.0 * math.sin(2.0 * math.pi * k / 24.0),
            gis.datum_utm,
        )
        for k in range(24)
    ]
    _mask_poly_utm(oval_utm, buf_m=2.0)

    # 5. Formal Quad Central Promenade & Abbey Church Semicircular Forecourt (keep walkways unobstructed)
    prom_ft = [(-380.0, -214.0), (235.0, -214.0), (235.0, -182.0), (-380.0, -182.0)]
    _mask_poly_utm([lib_ft_to_utm(xf, yf, gis.datum_utm) for xf, yf in prom_ft], buf_m=1.5)

    # 6. Immediate Library North View Corridor (keep Reading Room Mt. Hood vista clear!)
    corridor_ft = [(-112.0, 82.0), (96.0, 82.0), (118.0, 195.0), (-128.0, 195.0)]
    _mask_poly_utm([lib_ft_to_utm(xf, yf, gis.datum_utm) for xf, yf in corridor_ft], buf_m=0.0)

    # 7. Marion County Roadways (+4.5 m roadbed clearance)
    for rd in gis.load_marion_roads_lib_m():
        pts = rd["pts_lib_m"]
        for i in range(len(pts) - 1):
            x0, y0 = pts[i]
            x1, y1 = pts[i + 1]
            dx, dy = x1 - x0, y1 - y0
            seg_l = math.hypot(dx, dy)
            if seg_l < 1.0:
                continue
            steps = max(1, math.ceil(seg_l / 3.0))
            for s in range(steps + 1):
                t = s / steps
                xm = x0 + dx * t
                ym = y0 + dy * t
                ue, un = lib_ft_to_utm(xm / FT_TO_M, ym / FT_TO_M, gis.datum_utm)
                cc = round((ue - gis.e0) / gis.px_m)
                rr = round((gis.n1 - un) / gis.px_m)
                r_lo, r_hi = max(0, rr - 5), min(rows - 1, rr + 5)
                c_lo, c_hi = max(0, cc - 5), min(cols - 1, cc + 5)
                mask[r_lo : r_hi + 1, c_lo : c_hi + 1] = True

    return mask, lib_polys_m


def _detect_chm_peaks(
    gis: BroadSiteGIS,
    exclude_mask: np.ndarray,
    *,
    min_height_m: float = 8.0,
    min_spacing_px: int = 11,
    max_trees: int = 1050,
) -> list[dict[str, float]]:
    """Pure-NumPy local-maxima tree detector over the 1 m DOGAMI CHM raster."""
    chm = gis.chm_m
    rows, cols = chm.shape
    half = max(3, min_spacing_px // 2)

    # Fast separable max-filter via sliding strides (pure NumPy, ~0.08 s on 1204x1399)
    pad = np.pad(chm, ((half, half), (half, half)), mode="constant", constant_values=0.0)
    # Horizontal sliding window max
    win_h = np.lib.stride_tricks.sliding_window_view(pad, 2 * half + 1, axis=1)
    max_h = win_h.max(axis=-1)
    # Vertical sliding window max
    win_v = np.lib.stride_tricks.sliding_window_view(max_h, 2 * half + 1, axis=0)
    local_max = win_v.max(axis=-1)

    cand_mask = (chm >= min_height_m) & (chm >= local_max - 1e-4) & (~exclude_mask)
    # Keep 8 m clean margin inside raster borders
    cand_mask[:8, :] = False
    cand_mask[-8:, :] = False
    cand_mask[:, :8] = False
    cand_mask[:, -8:] = False

    rr_all, cc_all = np.nonzero(cand_mask)
    hh_all = chm[rr_all, cc_all]
    order = np.argsort(-hh_all)  # tallest peaks first

    peaks: list[dict[str, float]] = []
    min_d2 = float(min_spacing_px * min_spacing_px)
    taken = np.zeros((rows, cols), dtype=bool)
    supp_r = max(4, min_spacing_px - 2)

    for idx in order:
        r = int(rr_all[idx])
        c = int(cc_all[idx])
        if taken[r, c]:
            continue
        h_m = float(hh_all[idx])
        # Estimate crown radius from CHM half-height footprint around peak
        r0, r1 = max(0, r - 9), min(rows, r + 10)
        c0, c1 = max(0, c - 9), min(cols, c + 10)
        patch = chm[r0:r1, c0:c1]
        crown_area = float(np.sum(patch >= h_m * 0.45))
        crown_r = max(2.8, min(11.0, math.sqrt(max(1.0, crown_area) / math.pi)))

        ue = gis.e0 + (c + 0.5) * gis.px_m
        un = gis.n1 - (r + 0.5) * gis.px_m
        xm, ym = utm_to_lib_m(ue, un, gis.datum_utm)
        zm = gis.sample_utm_z_lib_m(ue, un)

        # Secondary exact Euclidean check against near peaks
        too_close = False
        for prev in peaks[-80:]:
            if (prev["_r"] - r) ** 2 + (prev["_c"] - c) ** 2 < min_d2:
                too_close = True
                break
        if too_close:
            continue

        peaks.append(
            {
                "x_m": xm,
                "y_m": ym,
                "z_m": zm,
                "h_m": min(h_m, 44.0),
                "r_m": crown_r,
                "elev_navd88_m": zm + gis.z_origin_navd88_m,
                "_r": float(r),
                "_c": float(c),
            }
        )
        taken[max(0, r - supp_r) : min(rows, r + supp_r + 1), max(0, c - supp_r) : min(cols, c + supp_r + 1)] = True
        if len(peaks) >= max_trees:
            break

    return peaks


def _assign_pnw_species(
    height_m: float,
    crown_m: float,
    elev_navd88_m: float,
    x_m: float,
    y_m: float,
) -> str:
    """Assign realistic Mount Angel Butte / Willamette Valley species from LiDAR metrics."""
    h = math.sin(x_m * 0.173 + y_m * 0.291) * 43758.5453
    frac = h - math.floor(h)
    # Monumental spires >= 30 m -> Giant Sequoia or towering old-growth Douglas-fir
    if height_m >= 31.0:
        return "giant_sequoia" if frac < 0.35 else "douglas_fir"
    # Dominant Butte north/east slope conifers (20..31 m) -> Pacific Northwest Douglas-fir
    if height_m >= 20.0:
        if elev_navd88_m >= 134.0 and crown_m >= 6.4 and frac > 0.72:
            return "cedar_lebanon"
        return "douglas_fir" if frac < 0.78 else "oak"
    # Hilltop specimen accents near the Abbey Quad
    if elev_navd88_m >= 135.0 and crown_m >= 5.8 and frac > 0.80:
        return "copper_beech"
    # Native Oregon White Oak woodland & valley perimeter deciduous groves
    return "oak" if frac < 0.68 else "douglas_fir"


def _lod_for_dist(dist_m: float) -> str:
    if dist_m < 185.0:
        return "hero"
    if dist_m < 520.0:
        return "mid"
    return "far"


def build_broad_trees_catalog(
    gis: BroadSiteGIS,
    out_json: Path,
    *,
    max_lidar_trees: int = 1000,
) -> dict[str, Any]:
    """Generate `broad_trees_meta.json` merging curated hero specimens + 1 m LiDAR forest."""
    dogami_buildings = gis.load_dogami_buildings()
    exclude_mask, _ = _build_exclusion_mask_utm(gis, dogami_buildings)

    records: list[dict[str, Any]] = []
    hero_coords: list[tuple[float, float, float]] = []  # (x_m, y_m, clearance_m)
    species_counts: dict[str, int] = {}
    lod_counts: dict[str, int] = {"hero": 0, "mid": 0, "far": 0}

    # 1. Curated Hilltop Hero Specimens (`CAMPUS_TREES`) re-seated cleanly on real 1 m LiDAR DTM
    for idx, spec in enumerate(CAMPUS_TREES):
        xm = spec.x_ft * FT_TO_M
        ym = spec.y_ft * FT_TO_M
        zm = gis.ground_z_lib_m(xm, ym)
        sd = hash_seed(spec.x_ft, spec.y_ft)
        rx = spec.radius_ft * FT_TO_M
        ry = rx * (0.94 + 0.12 * math.sin(sd * 3.1))
        h_m = spec.height_ft * FT_TO_M
        hr = BROAD_SPECIES_HR.get(spec.species, 2.5)
        sz = h_m / hr
        dist_m = math.hypot(xm, ym)
        lod = "hero" if dist_m < 230.0 else "mid"
        records.append(
            {
                "id": len(records),
                "species": spec.species,
                "source": "hero_specimen",
                "lod": lod,
                "x_ft": round(spec.x_ft, 2),
                "y_ft": round(spec.y_ft, 2),
                "h_ft": round(spec.height_ft, 1),
                "r_ft": round(spec.radius_ft, 1),
                "x_m": round(xm, 3),
                "y_m": round(ym, 3),
                "z_m": round(zm, 3),
                "rot_rad": round(sd, 5),
                "sx": round(rx, 4),
                "sy": round(ry, 4),
                "sz": round(sz, 4),
                "variant": idx % 2,
                "note": spec.note,
            }
        )
        hero_coords.append((xm, ym, max(7.5, rx * 1.15)))
        species_counts[spec.species] = species_counts.get(spec.species, 0) + 1
        lod_counts[lod] += 1

    # 2. Real 1 m DOGAMI LiDAR CHM Forest across the full 1.4 km x 1.2 km Butte & Valley
    raw_peaks = _detect_chm_peaks(
        gis,
        exclude_mask,
        min_height_m=8.0,
        min_spacing_px=11,
        max_trees=max_lidar_trees,
    )
    suppressed_by_hero = 0
    for idx, pk in enumerate(raw_peaks):
        xm, ym, zm = pk["x_m"], pk["y_m"], pk["z_m"]
        # Suppress duplicate LiDAR peaks inside a curated hero specimen's crown clearance
        if any(math.hypot(xm - hx, ym - hy) < cr for hx, hy, cr in hero_coords):
            suppressed_by_hero += 1
            continue

        h_m = pk["h_m"]
        r_m = pk["r_m"]
        sp = _assign_pnw_species(h_m, r_m, pk["elev_navd88_m"], xm, ym)
        sd = hash_seed(xm / FT_TO_M, ym / FT_TO_M)
        # Keep natural aspect ratio while honoring LiDAR height
        hr = BROAD_SPECIES_HR.get(sp, 2.5)
        rx = max(2.6, min(r_m, h_m / max(1.6, hr * 0.72)))
        ry = rx * (0.93 + 0.14 * math.sin(sd * 2.7))
        sz = h_m / hr
        dist_m = math.hypot(xm, ym)
        lod = _lod_for_dist(dist_m)

        records.append(
            {
                "id": len(records),
                "species": sp,
                "source": "lidar_chm",
                "lod": lod,
                "x_ft": round(xm / FT_TO_M, 1),
                "y_ft": round(ym / FT_TO_M, 1),
                "h_ft": round(h_m / FT_TO_M, 1),
                "r_ft": round(rx / FT_TO_M, 1),
                "x_m": round(xm, 3),
                "y_m": round(ym, 3),
                "z_m": round(zm, 3),
                "rot_rad": round(sd, 5),
                "sx": round(rx, 4),
                "sy": round(ry, 4),
                "sz": round(sz, 4),
                "variant": idx % 2,
                "note": f"1m DOGAMI CHM ({h_m / FT_TO_M:.0f} ft)",
            }
        )
        species_counts[sp] = species_counts.get(sp, 0) + 1
        lod_counts[lod] += 1

    payload = {
        "schema": "mount-angel-broad-trees-v1",
        "units": "metres",
        "origin": "Working Point #3 on Level 3 Finished Floor (Ref-North 26.81 deg CW)",
        "summary": {
            "total": len(records),
            "hero_specimens": len(CAMPUS_TREES),
            "lidar_chm": len(records) - len(CAMPUS_TREES),
            "suppressed_duplicates": suppressed_by_hero,
            "by_species": species_counts,
            "by_lod": lod_counts,
        },
        "trees": records,
    }
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
    return payload["summary"]
