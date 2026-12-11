"""Survey-accurate 29-building campus, East Ridge, valley farmstead & road builder.

Combines:
  - Layer ``1a_Library_Sitework``: Alvar Aalto Library South Forecourt Plaza, West & East
    flank hillside staircases, dark-charcoal retaining walls, and Level 1 toe apron.
  - Layer ``1b_Campus_Roads_Walks``: Formal Quad concrete walkways, Abbey Church
    semicircular forecourt, draped Marion County GIS roadways (``Abbey Drive``,
    ``East College Rd``), and the South Athletic Track oval seated on real 1 m LiDAR.
  - Layer ``1c_Campus_Buildings_LOD25``:
      * **Tier 1 (8 Photo-Matched Hero Buildings, LOD 2.5)**: Post-Knox (`B02`),
        Anselm Hall (`B03`), Aquinas Hall (`B04`), Annunciation Hall (`B06`),
        Abbey Church + 110-ft Tower of the Visitation + Grand Monastery (`B07`),
        Damian Center (`B08`), St. Benedict Guesthouse (`B09`), and full-footprint
        Abbey Press (`B10`) — reused directly from `site_terrain.py` seated onto
        the real 1 m DOGAMI LiDAR DTM.
      * **Tier 2 (9 Newly Visible Hilltop & East Ridge Buildings, LOD 2.0)**:
        North Utility (`B05`) + East Ridge Monastery Support, Benedictine Brewery,
        and Campus Farm (`B11–B18`) extruded cleanly from OSIP-registered DOGAMI
        footprints + 1 m DSM heights with concrete plinths, pitched roofs & windows.
      * **Tier 3 (11 Willamette Valley Floor Farmsteads & Barns, LOD 1.5)**:
        Watertight pitched rural farmhouses & agricultural barns seated on the
        1 m LiDAR valley floor.
"""

from __future__ import annotations

import math
from typing import Any

from ingetrazo_3d.components.primitives import (
    MATERIALS,
    add_extruded_polygon_ft,
    add_quad,
    add_tri,
    create_scene_group,
)
from ingetrazo_3d.components.site_terrain import (
    _add_facade_windows_ft,
    _add_mitered_ribbon_ft,
    build_campus_roads_and_walks,
    build_hero_campus_buildings,
    build_library_sitework,
    use_ground_z_fn,
)

from .geodesy import FT_TO_M, BroadSiteGIS

# Canonical mapping of the 9 core hilltop buildings handled by Library Layers 2–7 + Tier 1 Hero builders
HERO_ORBLD_MAP: dict[str, dict[str, str]] = {
    "24-1009729": {"code": "B01", "name": "Alvar Aalto Mount Angel Abbey Library", "tier": "library"},
    "24-1051841": {"code": "B02", "name": "Post-Knox Boiler House & Studio", "tier": "hero_lod25"},
    "24-1032447": {"code": "B03", "name": "Anselm Hall", "tier": "hero_lod25"},
    "24-1012514": {"code": "B04", "name": "Aquinas Hall", "tier": "hero_lod25"},
    "24-1022448": {"code": "B06", "name": "Annunciation Hall", "tier": "hero_lod25"},
    "24-1018044": {"code": "B07", "name": "Abbey Church, Bell Tower & Grand Monastery", "tier": "hero_lod25"},
    "24-1039038": {"code": "B08", "name": "Damian Center", "tier": "hero_lod25"},
    "24-1035275": {"code": "B09", "name": "St. Benedict Guesthouse & Retreat Center", "tier": "hero_lod25"},
    "24-1050672": {"code": "B10", "name": "Abbey Press Building", "tier": "hero_lod25"},
}

# Curated architectural profiles for Tier 2 East Ridge & North Utility buildings (verified on 20 cm OSIP)
TIER2_PROFILES: dict[str, dict[str, Any]] = {
    "24-1041757": {
        "code": "B05",
        "name": "North Utility & Maintenance Annex",
        "wall": (0.79, 0.76, 0.69),
        "roof": (0.34, 0.37, 0.41),
        "eave_cap_m": 4.2,
        "ridge_add_m": 1.6,
        "windows": True,
    },
    "24-1008088": {
        "code": "B11",
        "name": "East Cloister Garden Gazebo / Tower",
        "wall": (0.86, 0.83, 0.76),
        "roof": (0.58, 0.34, 0.25),
        "eave_cap_m": 5.2,
        "ridge_add_m": 2.4,
        "windows": False,
    },
    "24-1028596": {
        "code": "B12",
        "name": "East Ridge Monastery Cottage",
        "wall": (0.84, 0.80, 0.72),
        "roof": (0.42, 0.44, 0.46),
        "eave_cap_m": 5.5,
        "ridge_add_m": 2.5,
        "windows": True,
    },
    "24-1038548": {
        "code": "B13",
        "name": "East Ridge Retreat Workshop",
        "wall": (0.82, 0.76, 0.66),
        "roof": (0.45, 0.46, 0.48),
        "eave_cap_m": 5.8,
        "ridge_add_m": 2.4,
        "windows": True,
    },
    "24-1054561": {
        "code": "B14",
        "name": "East Ridge Outbuilding",
        "wall": (0.79, 0.76, 0.70),
        "roof": (0.46, 0.48, 0.50),
        "eave_cap_m": 3.8,
        "ridge_add_m": 1.4,
        "windows": False,
    },
    "24-1025214": {
        "code": "B15",
        "name": "East Ridge Agricultural Barn",
        "wall": (0.78, 0.76, 0.72),
        "roof": (0.58, 0.60, 0.63),
        "eave_cap_m": 5.4,
        "ridge_add_m": 2.8,
        "windows": True,
    },
    "24-1023553": {
        "code": "B16",
        "name": "Benedictine Brewery & Taproom",
        "wall": (0.88, 0.86, 0.82),
        "roof": (0.82, 0.84, 0.86),
        "eave_cap_m": 6.4,
        "ridge_add_m": 2.6,
        "windows": True,
    },
    "24-1033001": {
        "code": "B17",
        "name": "East Farm Equipment Shed",
        "wall": (0.76, 0.74, 0.70),
        "roof": (0.64, 0.66, 0.69),
        "eave_cap_m": 4.4,
        "ridge_add_m": 1.8,
        "windows": False,
    },
    "24-1029655": {
        "code": "B18",
        "name": "Benedictine Farm Timber Barn",
        "wall": (0.64, 0.52, 0.42),
        "roof": (0.58, 0.34, 0.25),
        "eave_cap_m": 5.2,
        "ridge_add_m": 2.8,
        "windows": True,
    },
}


def _signed_area_2d(pts: list[tuple[float, float]]) -> float:
    a = 0.0
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        a += x0 * y1 - x1 * y0
    return 0.5 * a


def _clean_ring(pts: list[tuple[float, float]], eps: float = 0.15) -> list[tuple[float, float]]:
    out: list[tuple[float, float]] = []
    for p in pts:
        if not out or math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) > eps:
            out.append(p)
    if len(out) >= 2 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) <= eps:
        out.pop()
    if len(out) >= 3 and _signed_area_2d(out) < 0.0:
        out.reverse()
    return out


def _pca_obb_2d(ring: list[tuple[float, float]]) -> tuple[float, float, float, float, float]:
    """Compute oriented bounding box `(cx, cy, half_l, half_w, angle_rad)` from longest edge."""
    best_len = -1.0
    best_ang = 0.0
    n = len(ring)
    for i in range(n):
        x0, y0 = ring[i]
        x1, y1 = ring[(i + 1) % n]
        el = math.hypot(x1 - x0, y1 - y0)
        if el > best_len:
            best_len = el
            best_ang = math.atan2(y1 - y0, x1 - x0)
    ca, sa = math.cos(best_ang), math.sin(best_ang)
    us = [p[0] * ca + p[1] * sa for p in ring]
    vs = [-p[0] * sa + p[1] * ca for p in ring]
    u0, u1 = min(us), max(us)
    v0, v1 = min(vs), max(vs)
    cu = 0.5 * (u0 + u1)
    cv = 0.5 * (v0 + v1)
    cx = cu * ca - cv * sa
    cy = cu * sa + cv * ca
    return cx, cy, 0.5 * (u1 - u0), 0.5 * (v1 - v0), best_ang


def _add_watertight_pitched_building_m(
    mesh,
    ring_m: list[tuple[float, float]],
    z_bot_m: float,
    z_ground_m: float,
    eave_h_m: float,
    ridge_h_m: float,
    wall_attrs: dict,
    roof_attrs: dict,
    plinth_attrs: dict,
    trim_attrs: dict,
    window_attrs: dict,
    *,
    add_windows: bool = True,
) -> None:
    """Build a watertight (`unpaired == 0`) pitched-roof building in Library Ref-North metres."""
    ring = _clean_ring(ring_m, eps=0.20)
    if len(ring) < 3:
        return

    ring_ft = [(x / FT_TO_M, y / FT_TO_M) for x, y in ring]
    z_plinth_top = z_ground_m + 0.55
    z_eave = z_ground_m + max(2.8, eave_h_m)
    z_ridge = z_ground_m + max(eave_h_m + 0.6, ridge_h_m)

    # 1. Ground-seated concrete foundation plinth (slightly inset vertically by 4 mm so
    #    wall & plinth solids remain cleanly 2-manifold without welded shared edges)
    add_extruded_polygon_ft(mesh, ring_ft, z_bot_m, z_plinth_top - 0.004, plinth_attrs, plinth_attrs)
    add_extruded_polygon_ft(mesh, ring_ft, z_plinth_top, z_eave - 0.004, wall_attrs, wall_attrs)

    # 2. Clean watertight gabled/hipped roof solid fitted to oriented bounding box with overhang
    cx, cy, hl, hw, ang = _pca_obb_2d(ring)
    if hw > hl:
        hl, hw = hw, hl
        ang += math.pi * 0.5
    ov = 0.45
    hl_r = hl + ov
    hw_r = hw + ov
    hip = min(hw_r * 0.65, hl_r * 0.35)
    ca, sa = math.cos(ang), math.sin(ang)

    def _to_world(u: float, v: float, z: float) -> tuple[float, float, float]:
        return (cx + u * ca - v * sa, cy + u * sa + v * ca, z)

    p0 = _to_world(-hl_r, -hw_r, z_eave)
    p1 = _to_world(+hl_r, -hw_r, z_eave)
    p2 = _to_world(+hl_r, +hw_r, z_eave)
    p3 = _to_world(-hl_r, +hw_r, z_eave)
    r0 = _to_world(-hl_r + hip, 0.0, z_ridge)
    r1 = _to_world(+hl_r - hip, 0.0, z_ridge)

    # Closed 2-manifold hipped roof solid (+Z slopes, -Z soffit)
    add_quad(mesh, p0, p3, p2, p1, trim_attrs)  # bottom soffit (-Z)
    add_quad(mesh, p0, p1, r1, r0, roof_attrs)  # south-like slope
    add_quad(mesh, p2, p3, r0, r1, roof_attrs)  # north-like slope
    add_tri(mesh, p3, p0, r0, roof_attrs)       # west hip
    add_tri(mesh, p1, p2, r1, roof_attrs)       # east hip

    # 3. Articulated recessed facade windows along long exterior walls (LOD 2.0)
    if add_windows and (z_eave - z_plinth_top) >= 2.8:
        stories = 2 if (z_eave - z_plinth_top) >= 5.6 else 1
        sill_zs = [z_plinth_top + 1.05] if stories == 1 else [z_plinth_top + 0.95, z_plinth_top + 3.65]
        for i in range(len(ring_ft)):
            pa = ring_ft[i]
            pb = ring_ft[(i + 1) % len(ring_ft)]
            edge_ft = math.hypot(pb[0] - pa[0], pb[1] - pa[1])
            if edge_ft >= 24.0:
                n_bays = max(2, min(9, int(edge_ft // 12.0)))
                _add_facade_windows_ft(
                    mesh,
                    pa,
                    pb,
                    sill_zs,
                    n_bays,
                    4.0,
                    1.55,
                    window_attrs,
                    trim_attrs,
                    margin_ft=5.0,
                )


def _add_athletic_track_and_marion_roads(mesh, gis: BroadSiteGIS) -> dict[str, int]:
    """Drape Marion County roads & the South Athletic Track oval onto the 1 m LiDAR DTM."""
    road_asphalt = MATERIALS["concrete_dark"]
    track_cinder = {"color": (0.64, 0.44, 0.34), "roughness": 0.90, "metallic": 0.02}
    track_curb = {"color": (0.82, 0.80, 0.75), "roughness": 0.84, "metallic": 0.03}

    n_roads = 0
    for rd in gis.load_marion_roads_lib_m():
        pts_m = rd["pts_lib_m"]
        # Subdivide long segments to ~14 m steps so ribbons hug the 1 m LiDAR slope cleanly
        dense_ft: list[tuple[float, float]] = []
        for i in range(len(pts_m) - 1):
            x0, y0 = pts_m[i]
            x1, y1 = pts_m[i + 1]
            seg_len = math.hypot(x1 - x0, y1 - y0)
            steps = max(1, math.ceil(seg_len / 14.0))
            for s in range(steps):
                t = s / steps
                dense_ft.append(((x0 + (x1 - x0) * t) / FT_TO_M, (y0 + (y1 - y0) * t) / FT_TO_M))
        dense_ft.append((pts_m[-1][0] / FT_TO_M, pts_m[-1][1] / FT_TO_M))

        # Only drape road segments OUTSIDE the immediate central Quad box already handled by Abbey Drive
        # (prevents z-fighting on the hilltop core while draping the full valley-to-butte climb!)
        kept_chunks: list[list[tuple[float, float]]] = []
        cur_chunk: list[tuple[float, float]] = []
        for px, py in dense_ft:
            in_core_drive = (-510.0 <= px <= 510.0) and (-450.0 <= py <= 170.0)
            if not in_core_drive:
                cur_chunk.append((px, py))
            else:
                if len(cur_chunk) >= 2:
                    kept_chunks.append(cur_chunk)
                cur_chunk = []
        if len(cur_chunk) >= 2:
            kept_chunks.append(cur_chunk)

        for chunk in kept_chunks:
            _add_mitered_ribbon_ft(
                mesh,
                chunk,
                22.0,
                road_asphalt,
                z_lift_m=0.18,
                thickness_m=0.65,
            )
            n_roads += 1

    # South Athletic Track oval (verified SW of Annunciation Hall on 20 cm OSIP aerial)
    # Center in Library Ref-North ft: (-122, -622), oriented along Campus E-W axis (angle 0 deg)
    cx_ft, cy_ft = -128.0, -615.0
    straight_half = 115.0
    radius_ft = 96.0
    oval_pts: list[tuple[float, float]] = []
    # East semicircle (-90..+90 deg)
    for k in range(17):
        a = math.radians(-90.0 + 180.0 * k / 16.0)
        oval_pts.append((cx_ft + straight_half + radius_ft * math.cos(a), cy_ft + radius_ft * math.sin(a)))
    # West semicircle (+90..+270 deg)
    for k in range(17):
        a = math.radians(90.0 + 180.0 * k / 16.0)
        oval_pts.append((cx_ft - straight_half + radius_ft * math.cos(a), cy_ft + radius_ft * math.sin(a)))
    oval_pts.append(oval_pts[0])
    _add_mitered_ribbon_ft(
        mesh,
        oval_pts,
        18.0,
        track_cinder,
        track_curb,
        z_lift_m=0.12,
        thickness_m=0.45,
    )
    return {"marion_road_segments": n_roads, "athletic_track_pts": len(oval_pts)}


def build_broad_site_architectural_groups(scene, gis: BroadSiteGIS) -> dict[str, Any]:
    """Populate `scene` with `1a_Library_Sitework`, `1b_Campus_Roads_Walks`, `1c_Campus_Buildings_LOD25`."""
    ground_fn = gis.ground_z_lib_ft_to_m

    # 1. Library Sitework (South Forecourt Plaza, West/East Flank Stairs & Retaining Walls)
    grp_sw = create_scene_group(scene, "1a_Library_Sitework")
    build_library_sitework(grp_sw.mesh, ground_z_fn=ground_fn)

    # 2. Draped Campus Roads, Quad Walkways, Marion Roads & South Athletic Track
    grp_rd = create_scene_group(scene, "1b_Campus_Roads_Walks")
    build_campus_roads_and_walks(grp_rd.mesh, ground_z_fn=ground_fn, drape_quad_walks=True)
    with use_ground_z_fn(ground_fn):
        road_stats = _add_athletic_track_and_marion_roads(grp_rd.mesh, gis)

    # 3. All 29 Campus & Valley Buildings (Tier 1 Hero + Tier 2 East Ridge + Tier 3 Valley)
    grp_bld = create_scene_group(scene, "1c_Campus_Buildings_LOD25")
    build_hero_campus_buildings(grp_bld.mesh, ground_z_fn=ground_fn, extend_abbey_press=True)

    plinth_attrs = {"color": (0.58, 0.58, 0.55), "roughness": 0.88, "metallic": 0.04}
    trim_attrs = {"color": (0.88, 0.86, 0.77), "roughness": 0.78, "metallic": 0.03}
    window_attrs = {"color": (0.11, 0.15, 0.20), "roughness": 0.08, "metallic": 0.15}

    dogami_buildings = gis.load_dogami_buildings()
    catalog: list[dict[str, Any]] = []
    tier_counts = {"library": 0, "hero_lod25": 0, "east_ridge_lod20": 0, "valley_lod15": 0}

    with use_ground_z_fn(ground_fn):
        for idx, b in enumerate(dogami_buildings):
            bid = b["id"]
            if bid in HERO_ORBLD_MAP:
                info = HERO_ORBLD_MAP[bid]
                tier = info["tier"]
                tier_counts[tier] += 1
                catalog.append(
                    {
                        "orbld_id": bid,
                        "code": info["code"],
                        "name": info["name"],
                        "tier": tier,
                        "sq_ft": b["sq_ft"],
                        "centroid_lib_ft": [round(v, 1) for v in b["centroid_lib_ft"]],
                    }
                )
                continue

            if bid in TIER2_PROFILES:
                prof = TIER2_PROFILES[bid]
                tier = "east_ridge_lod20"
                tier_counts[tier] += 1
                eave_h = min(b["eave_h_m"], float(prof["eave_cap_m"]))
                ridge_h = eave_h + float(prof["ridge_add_m"])
                wall_attrs = {"color": prof["wall"], "roughness": 0.84, "metallic": 0.04}
                roof_attrs = {"color": prof["roof"], "roughness": 0.76, "metallic": 0.08}
                _add_watertight_pitched_building_m(
                    grp_bld.mesh,
                    b["ring_lib_m"],
                    z_bot_m=b["z_ground_min_lib_m"] - 1.60,
                    z_ground_m=b["z_ground_mean_lib_m"],
                    eave_h_m=eave_h,
                    ridge_h_m=ridge_h,
                    wall_attrs=wall_attrs,
                    roof_attrs=roof_attrs,
                    plinth_attrs=plinth_attrs,
                    trim_attrs=trim_attrs,
                    window_attrs=window_attrs,
                    add_windows=bool(prof["windows"]),
                )
                catalog.append(
                    {
                        "orbld_id": bid,
                        "code": prof["code"],
                        "name": prof["name"],
                        "tier": tier,
                        "sq_ft": b["sq_ft"],
                        "centroid_lib_ft": [round(v, 1) for v in b["centroid_lib_ft"]],
                    }
                )
            else:
                tier = "valley_lod15"
                tier_counts[tier] += 1
                # Muted Oregon rural farmstead & barn palette (alternating cream clapboard, cedar & barn-red)
                wall_pal = (
                    (0.78, 0.76, 0.71),
                    (0.62, 0.44, 0.34),
                    (0.72, 0.71, 0.67),
                    (0.56, 0.32, 0.27),
                )
                roof_pal = (
                    (0.36, 0.39, 0.42),
                    (0.48, 0.38, 0.31),
                    (0.54, 0.56, 0.58),
                    (0.42, 0.35, 0.30),
                )
                w_col = wall_pal[idx % len(wall_pal)]
                r_col = roof_pal[idx % len(roof_pal)]
                eave_h = max(3.0, min(b["eave_h_m"], 7.0))
                ridge_h = eave_h + max(1.4, min(3.2, b["ridge_h_m"] - b["eave_h_m"]))
                _add_watertight_pitched_building_m(
                    grp_bld.mesh,
                    b["ring_lib_m"],
                    z_bot_m=b["z_ground_min_lib_m"] - 1.40,
                    z_ground_m=b["z_ground_mean_lib_m"],
                    eave_h_m=eave_h,
                    ridge_h_m=ridge_h,
                    wall_attrs={"color": w_col, "roughness": 0.86, "metallic": 0.03},
                    roof_attrs={"color": r_col, "roughness": 0.74, "metallic": 0.14},
                    plinth_attrs=plinth_attrs,
                    trim_attrs=trim_attrs,
                    window_attrs=window_attrs,
                    add_windows=(b["sq_ft"] >= 1000),
                )
                catalog.append(
                    {
                        "orbld_id": bid,
                        "code": f"V{tier_counts[tier]:02d}",
                        "name": f"Willamette Valley Farmstead ({bid})",
                        "tier": tier,
                        "sq_ft": b["sq_ft"],
                        "centroid_lib_ft": [round(v, 1) for v in b["centroid_lib_ft"]],
                    }
                )

    return {
        "total_dogami_buildings": len(dogami_buildings),
        "tier_counts": tier_counts,
        "road_stats": road_stats,
        "faces": {
            "1a_Library_Sitework": len(grp_sw.mesh.faces),
            "1b_Campus_Roads_Walks": len(grp_rd.mesh.faces),
            "1c_Campus_Buildings_LOD25": len(grp_bld.mesh.faces),
        },
        "catalog": catalog,
    }
