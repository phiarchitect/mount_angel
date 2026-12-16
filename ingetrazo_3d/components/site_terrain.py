"""
Layer 1: Mount Angel Abbey Bluff Terrain, Surveyed Campus Massing & Quad Walkways (`1_Abbey_Hillside_Site`).

Calibrated to zoom-19 Google satellite ortho-aerial (45.0576° N, -122.7748° W, Reference North
26.81° CW from True North), OpenStreetMap surveyed footprints, and Alvar Aalto's 1967–1970
archival Sheets 01-A1 (Location & Access Plan) and 02-A2 (Plot Plan) in Working Point #3 feet.

Models:
  - Expanded 2-manifold Abbey hilltop promontory (X = -560..+580 ft, Y = -480..+240 ft)
  - Dense 10-ft topography & Library excavation across [-140..+115] x [-70..+110] ft
  - Pre-construction unexcavated bare bluff restoration (`8_PreConstruction_Hill`)
  - Surveyed Quad formal walkways (Central E-W Axis at Y=-198 ft, Semicircular Abbey Church
    Forecourt, Curved Crescent Walk, West/East cross-walks, South Stair) & seamless Abbey Drive
  - Clean 2-manifold architectural maquette massing for all surrounding campus buildings:
    Post-Knox Boiler House & Studio (dark basalt flat roof + dome skylight grid),
    Anselm Hall, Damian Center, Aquinas Hall, Mount Angel Abbey Church / 110-ft Tower of
    the Visitation Bell Tower (Soderstrom 2007) / Grand Monastery, Annunciation Hall,
    Saint Benedict Guesthouse & Retreat Center, and Abbey Press Building.
  - Cast-in-place West & East flank exterior hillside staircases, landings, painted
    charcoal concrete retaining/cheek walls, garden paths, and 3-bar steel pipe handrails.
"""

from __future__ import annotations

import contextlib
import itertools
import math
from collections.abc import Callable, Iterator

from phiarchitect.mountangel.vectors import (
    AaltoGeometry,
    arc_pts,
    get_level1_envelope_ft,
    get_level2_envelope_ft,
    get_level3_envelope_ft,
    get_north_perimeter_with_pockets_ft,
)

from .primitives import (
    MATERIALS,
    add_box_m,
    add_cylinder_ft,
    add_extruded_polygon_ft,
    add_oriented_box_ft,
    add_quad,
    add_tri,
    add_wall_strip_ft,
    create_scene_group,
    m_ft,
    xy_m,
)


def _point_in_poly_2d(pt: tuple[float, float], poly: list[tuple[float, float]]) -> bool:
    x, y = pt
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


def _smoothstep(edge0: float, edge1: float, x: float) -> float:
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def natural_hillside_z_m(x_ft: float, y_ft: float) -> float:
    """Smooth Mount Angel Abbey hilltop promontory elevation (metres) outside building excavation.

    Preserves the exact historical formula across the Library core [-140..115] x [-70..110] ft
    so every foundation wall, apron, and `8_PreConstruction_Hill` vertex remains locked, while
    blending smoothly outward across the entire hilltop Quad plateau (-560..+580 x -480..+240 ft).
    """
    # Exact locked Library core region (matches `library-3d.html` radial guide draping)
    if -140.0 <= x_ft <= 115.0 and -70.0 <= y_ft <= 110.0:
        if y_ft <= -42.0:
            return 0.32 - 0.002 * max(0.0, -42.0 - y_ft) - 0.0008 * max(0.0, abs(x_ft) - 70.0)
        if y_ft <= 88.0:
            t = (y_ft - (-42.0)) / (88.0 - (-42.0))
            s = t * t * (3.0 - 2.0 * t)
            z = 0.32 * (1.0 - s) + (-9.85) * s
        else:
            t2 = (y_ft - 88.0) / 54.0
            z = -9.85 - 2.35 * t2
        z -= 0.000045 * (x_ft * x_ft)
        return z

    # Continuous north bluff crest line across the full hilltop promontory
    if x_ft < -140.0:
        # Blend smoothly from Library crest (-42 ft) to Anselm/Damian bluff crest (+12 ft)
        w = _smoothstep(-140.0, -240.0, x_ft)
        y_crest = -42.0 * (1.0 - w) + 12.0 * w
    elif x_ft > 115.0:
        # Blend smoothly from Library crest (-42 ft) to Aquinas/Monastery bluff crest (+18 ft)
        w = _smoothstep(115.0, 195.0, x_ft)
        y_crest = -42.0 * (1.0 - w) + 18.0 * w
    else:
        y_crest = -42.0

    # Gently crown-level hilltop Quad plateau, rolling softly off the far South/West/East flanks
    if y_ft <= y_crest:
        z = 0.30 - 0.0003 * max(0.0, y_crest - y_ft)
        # Keep main hilltop Quad plateau (-495..+510 x -455..y_crest) comfortably level
        if y_ft < -455.0:
            z -= 0.065 * (-455.0 - y_ft)
        if x_ft < -500.0:
            z -= 0.030 * (-500.0 - x_ft)
        elif x_ft > 510.0:
            z -= 0.030 * (x_ft - 510.0)
        return z
    else:
        dy = y_ft - y_crest
        if dy <= 130.0:
            t = dy / 130.0
            s = t * t * (3.0 - 2.0 * t)
            z = 0.30 * (1.0 - s) + (-9.85) * s
        else:
            t2 = (dy - 130.0) / 54.0
            z = -9.85 - 2.35 * t2
        if x_ft < -500.0:
            z -= 0.020 * (-500.0 - x_ft)
        elif x_ft > 510.0:
            z -= 0.020 * (x_ft - 510.0)
        return z


_ACTIVE_GROUND_Z_FN: Callable[[float, float], float] = natural_hillside_z_m


def _sample_ground_z_m(x_ft: float, y_ft: float) -> float:
    return _ACTIVE_GROUND_Z_FN(x_ft, y_ft)


@contextlib.contextmanager
def use_ground_z_fn(fn: Callable[[float, float], float] | None) -> Iterator[None]:
    """Temporarily override the hillside ground elevation function for broad-site LiDAR builds."""
    global _ACTIVE_GROUND_Z_FN
    if fn is None:
        yield
        return
    prev = _ACTIVE_GROUND_Z_FN
    _ACTIVE_GROUND_Z_FN = fn
    try:
        yield
    finally:
        _ACTIVE_GROUND_Z_FN = prev


def get_post_knox_spec() -> tuple[float, float, float, list[tuple[float, float]], list[tuple[float, float]], float]:
    """Return canonical Post-Knox Boiler House placement, roof elevation & hillside cut polygon (Ref-North ft)."""
    pk_cx, pk_cy, pk_rot = -168.0, 44.0, -8.3
    pk_local_poly = [
        (-212.0, 22.0),
        (-148.0, 22.0),
        (-131.0, 35.5),
        (-131.0, 65.0),
        (-212.0, 65.0),
    ]
    pk_world_poly = [_rot_pt(x, y, pk_cx, pk_cy, pk_rot) for x, y in pk_local_poly]
    pk_cut_poly = [
        _rot_pt(x, y, pk_cx, pk_cy, pk_rot)
        for x, y in [
            (-215.0, 19.0),
            (-147.0, 19.0),
            (-129.0, 34.0),
            (-129.0, 67.0),
            (-215.0, 67.0),
        ]
    ]
    pk_z_roof = -2.85
    return pk_cx, pk_cy, pk_rot, pk_world_poly, pk_cut_poly, pk_z_roof


def _campus_materials() -> dict[str, dict]:
    return {
        "buff_brick": MATERIALS["buff_brick"],
        "buff_brick_dark": MATERIALS["buff_brick_dark"],
        "limestone": {"color": (0.88, 0.86, 0.77), "roughness": 0.78, "metallic": 0.03},
        "concrete_plinth": {"color": (0.58, 0.58, 0.55), "roughness": 0.88, "metallic": 0.04},
        "basalt_stone": {"color": (0.26, 0.25, 0.24), "roughness": 0.92, "metallic": 0.04},
        "terracotta_roof": {"color": (0.72, 0.36, 0.25), "roughness": 0.78, "metallic": 0.05},
        "post_knox_roof": {"color": (0.68, 0.44, 0.35), "roughness": 0.84, "metallic": 0.05},
        "gravel_roof": {"color": (0.81, 0.80, 0.76), "roughness": 0.88, "metallic": 0.04},
        "slate_roof": {"color": (0.34, 0.37, 0.41), "roughness": 0.80, "metallic": 0.08},
        "window_dark": {"color": (0.11, 0.15, 0.20), "roughness": 0.08, "metallic": 0.15},
        "skylight_acrylic": {"color": (0.84, 0.89, 0.92), "roughness": 0.18, "metallic": 0.10},
        "copper_roof": MATERIALS["copper_roof"],
        "walk_paving": MATERIALS["plaza_paving"],
        "walk_edge": MATERIALS["concrete"],
        "road_asphalt": MATERIALS["concrete_dark"],
    }


def _rot_pt(x: float, y: float, cx: float, cy: float, deg: float) -> tuple[float, float]:
    rad = math.radians(deg)
    c, s = math.cos(rad), math.sin(rad)
    dx, dy = x - cx, y - cy
    return cx + dx * c - dy * s, cy + dx * s + dy * c


def _add_hipped_roof_ft(
    mesh,
    x0_ft: float,
    y0_ft: float,
    x1_ft: float,
    y1_ft: float,
    z_eaves_m: float,
    z_ridge_m: float,
    attrs: dict,
    hip_x_ft: float = 0.0,
    hip_y_ft: float = 0.0,
    axis: str = "X",
    rot_deg: float = 0.0,
    pivot: tuple[float, float] | None = None,
):
    """Add a closed 2-manifold hipped/gabled roof solid with optional plan rotation (`unpaired == 0`)."""
    if x0_ft > x1_ft:
        x0_ft, x1_ft = x1_ft, x0_ft
    if y0_ft > y1_ft:
        y0_ft, y1_ft = y1_ft, y0_ft

    cx = 0.5 * (x0_ft + x1_ft) if pivot is None else pivot[0]
    cy = 0.5 * (y0_ft + y1_ft) if pivot is None else pivot[1]

    def _pt(x: float, y: float, z: float) -> tuple[float, float, float]:
        if abs(rot_deg) > 1e-6:
            x, y = _rot_pt(x, y, cx, cy, rot_deg)
        return (*xy_m((x, y)), z)

    p0 = _pt(x0_ft, y0_ft, z_eaves_m)
    p1 = _pt(x1_ft, y0_ft, z_eaves_m)
    p2 = _pt(x1_ft, y1_ft, z_eaves_m)
    p3 = _pt(x0_ft, y1_ft, z_eaves_m)

    add_quad(mesh, p0, p3, p2, p1, attrs)  # bottom (-Z)
    if axis == "X":
        ymid = 0.5 * (y0_ft + y1_ft)
        r0 = _pt(x0_ft + hip_x_ft, ymid, z_ridge_m)
        r1 = _pt(x1_ft - hip_x_ft, ymid, z_ridge_m)
        add_quad(mesh, p0, p1, r1, r0, attrs)  # south slope
        add_quad(mesh, p2, p3, r0, r1, attrs)  # north slope
        add_tri(mesh, p3, p0, r0, attrs)       # west gable/hip
        add_tri(mesh, p1, p2, r1, attrs)       # east gable/hip
    else:
        xmid = 0.5 * (x0_ft + x1_ft)
        r0 = _pt(xmid, y0_ft + hip_y_ft, z_ridge_m)
        r1 = _pt(xmid, y1_ft - hip_y_ft, z_ridge_m)
        add_quad(mesh, p0, r0, r1, p3, attrs)  # west slope
        add_quad(mesh, p1, p2, r1, r0, attrs)  # east slope
        add_tri(mesh, p0, p1, r0, attrs)       # south gable/hip
        add_tri(mesh, p2, p3, r1, attrs)       # north gable/hip


def _add_rotated_box_ft(
    mesh,
    x0_ft: float,
    y0_ft: float,
    x1_ft: float,
    y1_ft: float,
    z_bot_m: float,
    z_top_m: float,
    attrs: dict,
    rot_deg: float = 0.0,
    pivot: tuple[float, float] | None = None,
):
    """Add an oriented rectangular prism in local feet (`unpaired == 0`)."""
    if x0_ft > x1_ft:
        x0_ft, x1_ft = x1_ft, x0_ft
    if y0_ft > y1_ft:
        y0_ft, y1_ft = y1_ft, y0_ft
    cx = 0.5 * (x0_ft + x1_ft) if pivot is None else pivot[0]
    cy = 0.5 * (y0_ft + y1_ft) if pivot is None else pivot[1]
    corners = [(x0_ft, y0_ft), (x1_ft, y0_ft), (x1_ft, y1_ft), (x0_ft, y1_ft)]
    if abs(rot_deg) > 1e-6:
        corners = [_rot_pt(x, y, cx, cy, rot_deg) for x, y in corners]
    add_extruded_polygon_ft(mesh, corners, z_bot_m, z_top_m, attrs, attrs)


def _add_pyramidal_roof_ft(
    mesh,
    x0_ft: float,
    y0_ft: float,
    x1_ft: float,
    y1_ft: float,
    z_eaves_m: float,
    z_apex_m: float,
    attrs: dict,
):
    """Add a closed 2-manifold 4-sided pyramidal spire / roof (`unpaired == 0`)."""
    if x0_ft > x1_ft:
        x0_ft, x1_ft = x1_ft, x0_ft
    if y0_ft > y1_ft:
        y0_ft, y1_ft = y1_ft, y0_ft
    p0 = (*xy_m((x0_ft, y0_ft)), z_eaves_m)
    p1 = (*xy_m((x1_ft, y0_ft)), z_eaves_m)
    p2 = (*xy_m((x1_ft, y1_ft)), z_eaves_m)
    p3 = (*xy_m((x0_ft, y1_ft)), z_eaves_m)
    apex = (*xy_m((0.5 * (x0_ft + x1_ft), 0.5 * (y0_ft + y1_ft))), z_apex_m)

    add_quad(mesh, p0, p3, p2, p1, attrs)  # bottom (-Z)
    add_tri(mesh, p0, p1, apex, attrs)     # south
    add_tri(mesh, p1, p2, apex, attrs)     # east
    add_tri(mesh, p2, p3, apex, attrs)     # north
    add_tri(mesh, p3, p0, apex, attrs)     # west


def _terrain_min_z_m(
    x0_ft: float,
    y0_ft: float,
    x1_ft: float,
    y1_ft: float,
    rot_deg: float = 0.0,
    pivot: tuple[float, float] | None = None,
    margin_m: float = 1.25,
) -> float:
    """Return a deep foundation bottom elevation (metres) strictly below terrain across a footprint."""
    if x0_ft > x1_ft:
        x0_ft, x1_ft = x1_ft, x0_ft
    if y0_ft > y1_ft:
        y0_ft, y1_ft = y1_ft, y0_ft
    cx = 0.5 * (x0_ft + x1_ft) if pivot is None else pivot[0]
    cy = 0.5 * (y0_ft + y1_ft) if pivot is None else pivot[1]
    xm, ym = 0.5 * (x0_ft + x1_ft), 0.5 * (y0_ft + y1_ft)
    samples = [
        (x0_ft, y0_ft), (x1_ft, y0_ft), (x1_ft, y1_ft), (x0_ft, y1_ft),
        (xm, y0_ft), (xm, y1_ft), (x0_ft, ym), (x1_ft, ym), (xm, ym),
    ]
    z_min = 1e9
    for sx, sy in samples:
        if abs(rot_deg) > 1e-6:
            sx, sy = _rot_pt(sx, sy, cx, cy, rot_deg)
        z_min = min(z_min, _sample_ground_z_m(sx, sy))
    return min(-0.40, z_min - margin_m)


def _add_shed_roof_ft(
    mesh,
    x0_ft: float,
    y0_ft: float,
    x1_ft: float,
    y1_ft: float,
    z_low_m: float,
    z_high_m: float,
    low_side: str,
    attrs: dict,
    rot_deg: float = 0.0,
    pivot: tuple[float, float] | None = None,
    eave_thick_m: float = 0.16,
):
    """Add a closed 2-manifold mono-pitch shed roof solid (`low_side` in 'N','S','E','W'; `unpaired == 0`)."""
    if x0_ft > x1_ft:
        x0_ft, x1_ft = x1_ft, x0_ft
    if y0_ft > y1_ft:
        y0_ft, y1_ft = y1_ft, y0_ft
    cx = 0.5 * (x0_ft + x1_ft) if pivot is None else pivot[0]
    cy = 0.5 * (y0_ft + y1_ft) if pivot is None else pivot[1]

    def _xy(x: float, y: float) -> tuple[float, float]:
        if abs(rot_deg) > 1e-6:
            x, y = _rot_pt(x, y, cx, cy, rot_deg)
        return xy_m((x, y))

    c0 = _xy(x0_ft, y0_ft)
    c1 = _xy(x1_ft, y0_ft)
    c2 = _xy(x1_ft, y1_ft)
    c3 = _xy(x0_ft, y1_ft)

    z_eave = z_low_m + max(0.06, eave_thick_m)
    z_hi = max(z_eave + 0.05, z_high_m)
    if low_side == "W":
        zts = (z_eave, z_hi, z_hi, z_eave)
    elif low_side == "E":
        zts = (z_hi, z_eave, z_eave, z_hi)
    elif low_side == "S":
        zts = (z_eave, z_eave, z_hi, z_hi)
    else:  # "N"
        zts = (z_hi, z_hi, z_eave, z_eave)

    b = [(*c, z_low_m) for c in (c0, c1, c2, c3)]
    t = [(*c, zt) for c, zt in zip((c0, c1, c2, c3), zts)]
    add_quad(mesh, b[0], b[3], b[2], b[1], attrs)  # bottom (-Z)
    add_quad(mesh, t[0], t[1], t[2], t[3], attrs)  # sloped top (+Z)
    for k in range(4):
        kn = (k + 1) % 4
        add_quad(mesh, b[k], b[kn], t[kn], t[k], attrs)


def _add_sloped_prism_ft(
    mesh,
    p0_ft: tuple[float, float],
    p1_ft: tuple[float, float],
    width_ft: float,
    z0_bot_m: float,
    z0_top_m: float,
    z1_bot_m: float,
    z1_top_m: float,
    attrs: dict,
):
    """Add a closed 6-quad sloped wall, curb, or rail prism between `p0_ft` and `p1_ft` (`unpaired == 0`)."""
    dx, dy = p1_ft[0] - p0_ft[0], p1_ft[1] - p0_ft[1]
    L = math.hypot(dx, dy)
    if L < 1e-4:
        return
    nx, ny = -dy / L, dx / L  # left normal
    hw = width_ft * 0.5
    r0 = xy_m((p0_ft[0] - hw * nx, p0_ft[1] - hw * ny))
    r1 = xy_m((p1_ft[0] - hw * nx, p1_ft[1] - hw * ny))
    l1 = xy_m((p1_ft[0] + hw * nx, p1_ft[1] + hw * ny))
    l0 = xy_m((p0_ft[0] + hw * nx, p0_ft[1] + hw * ny))

    if z0_top_m <= z0_bot_m + 1e-4:
        z0_top_m = z0_bot_m + 0.02
    if z1_top_m <= z1_bot_m + 1e-4:
        z1_top_m = z1_bot_m + 0.02

    b = [(*r0, z0_bot_m), (*r1, z1_bot_m), (*l1, z1_bot_m), (*l0, z0_bot_m)]
    t = [(*r0, z0_top_m), (*r1, z1_top_m), (*l1, z1_top_m), (*l0, z0_top_m)]
    add_quad(mesh, b[0], b[3], b[2], b[1], attrs)
    add_quad(mesh, t[0], t[1], t[2], t[3], attrs)
    for k in range(4):
        kn = (k + 1) % 4
        add_quad(mesh, b[k], b[kn], t[kn], t[k], attrs)


def _add_exterior_pipe_railing_ft(
    mesh,
    pts_ft_z: list[tuple[float, float, float]],
    rail_attrs: dict,
    height_m: float = 0.98,
    post_spacing_ft: float = 5.5,
):
    """Add Mount Angel 3-bar 1.5-inch tubular steel pipe guardrail with posts & baseplates (`unpaired == 0`)."""
    if len(pts_ft_z) < 2:
        return
    bar_w_ft = 0.14
    bar_h_m = 0.044
    rail_fracs = (0.31, 0.64, 1.00)

    post_pts: list[tuple[float, float, float]] = []
    for i in range(len(pts_ft_z) - 1):
        x0, y0, z0 = pts_ft_z[i]
        x1, y1, z1 = pts_ft_z[i + 1]
        L = math.hypot(x1 - x0, y1 - y0)
        if L < 0.05:
            continue
        for frac in rail_fracs:
            dz = height_m * frac
            _add_sloped_prism_ft(
                mesh, (x0, y0), (x1, y1), bar_w_ft,
                z0 + dz - bar_h_m, z0 + dz,
                z1 + dz - bar_h_m, z1 + dz,
                rail_attrs,
            )
        n_seg = max(1, round(L / post_spacing_ft))
        for k in range(n_seg):
            t = k / n_seg
            post_pts.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, z0 + (z1 - z0) * t))
    post_pts.append(pts_ft_z[-1])

    for px, py, pz in post_pts:
        # Steel anchor baseplate seated onto curb/cheek wall + vertical stanchion post
        add_oriented_box_ft(mesh, (px, py), 0.42, 0.42, 0.0, pz - 0.02, pz + 0.025, rail_attrs)
        add_oriented_box_ft(mesh, (px, py), bar_w_ft, bar_w_ft, 0.0, pz + 0.02, pz + height_m, rail_attrs)


def _add_exterior_stair_flight_ft(
    mesh,
    p_top_ft: tuple[float, float],
    p_bot_ft: tuple[float, float],
    width_ft: float,
    z_top_m: float,
    z_bot_m: float,
    n_steps: int,
    tread_attrs: dict,
    cheek_attrs: dict,
    rail_attrs: dict,
    left_cheek: bool = True,
    right_cheek: bool = True,
    left_rail: bool = True,
    right_rail: bool = True,
    cheek_above_m: float = 0.24,
):
    """Build cast-in-place exterior concrete hillside stair flight with deep cheek walls & 3-bar pipe rails."""
    dx, dy = p_bot_ft[0] - p_top_ft[0], p_bot_ft[1] - p_top_ft[1]
    L = math.hypot(dx, dy)
    if L < 0.5 or n_steps < 1:
        return
    ux, uy = dx / L, dy / L
    nx, ny = -uy, ux  # left normal
    ang_deg = math.degrees(math.atan2(dy, dx))

    step_run = L / n_steps
    dz = (z_top_m - z_bot_m) / n_steps
    for s in range(n_steps):
        scx = p_top_ft[0] + ux * (s + 0.5) * step_run
        scy = p_top_ft[1] + uy * (s + 0.5) * step_run
        zt = z_top_m - s * dz
        zg = _sample_ground_z_m(scx, scy)
        zb = min(zt - dz - 0.45, zg - 0.85)
        add_oriented_box_ft(mesh, (scx, scy), step_run * 1.04, width_ft, ang_deg, zb, zt, tread_attrs)

    cheek_w = 0.68
    for side, has_cheek, has_rail in (
        (+1.0, left_cheek, left_rail),
        (-1.0, right_cheek, right_rail),
    ):
        off = side * (width_ft * 0.5 + cheek_w * 0.5 - 0.04)
        c0 = (p_top_ft[0] + nx * off, p_top_ft[1] + ny * off)
        c1 = (p_bot_ft[0] + nx * off, p_bot_ft[1] + ny * off)
        zb0 = min(z_top_m - 1.40, _sample_ground_z_m(*c0) - 1.05)
        zb1 = min(z_bot_m - 1.40, _sample_ground_z_m(*c1) - 1.05)
        zt0 = z_top_m + cheek_above_m
        zt1 = z_bot_m + cheek_above_m
        if has_cheek:
            _add_sloped_prism_ft(mesh, c0, c1, cheek_w, zb0, zt0, zb1, zt1, cheek_attrs)
        if has_rail:
            rz0 = zt0 if has_cheek else z_top_m
            rz1 = zt1 if has_cheek else z_bot_m
            _add_exterior_pipe_railing_ft(mesh, [(*c0, rz0), (*c1, rz1)], rail_attrs, height_m=0.96, post_spacing_ft=5.2)


def _add_facade_windows_ft(
    mesh,
    p0_ft: tuple[float, float],
    p1_ft: tuple[float, float],
    z_floors_m: list[float],
    n_bays: int,
    win_w_ft: float,
    win_h_m: float,
    glass_attrs: dict,
    sill_attrs: dict,
    margin_ft: float = 4.5,
    depth_ft: float = 0.24,
    arched_top: bool = False,
):
    """Place crisp punched window bays & limestone sills along CCW exterior facade `p0_ft -> p1_ft`."""
    dx, dy = p1_ft[0] - p0_ft[0], p1_ft[1] - p0_ft[1]
    L = math.hypot(dx, dy)
    if L < 2.0 * margin_ft + 1.0 or n_bays < 1:
        return
    ux, uy = dx / L, dy / L
    ox, oy = dy / L, -dx / L  # outward (right) normal for CCW perimeter
    ang_deg = math.degrees(math.atan2(dy, dx))
    usable = L - 2.0 * margin_ft
    bay_span = usable / n_bays

    for z_sill in z_floors_m:
        for k in range(n_bays):
            s = margin_ft + (k + 0.5) * bay_span
            cx = p0_ft[0] + ux * s + ox * (depth_ft * 0.45)
            cy = p0_ft[1] + uy * s + oy * (depth_ft * 0.45)
            # Dark recessed window pane relief
            add_oriented_box_ft(mesh, (cx, cy), win_w_ft, depth_ft, ang_deg, z_sill, z_sill + win_h_m, glass_attrs)
            # Projecting limestone sill & crisp lintel
            sx = p0_ft[0] + ux * s + ox * (depth_ft * 0.72)
            sy = p0_ft[1] + uy * s + oy * (depth_ft * 0.72)
            add_oriented_box_ft(mesh, (sx, sy), win_w_ft + 0.55, depth_ft * 1.15, ang_deg, z_sill - 0.14, z_sill + 0.02, sill_attrs)
            if arched_top:
                # Stepped Romanesque stone arch hood over upper window head (staggered to avoid coplanar faces)
                add_oriented_box_ft(mesh, (sx, sy), win_w_ft + 0.35, depth_ft * 0.95, ang_deg, z_sill + win_h_m - 0.02, z_sill + win_h_m + 0.175, sill_attrs)
                sx2 = p0_ft[0] + ux * s + ox * (depth_ft * 0.68)
                sy2 = p0_ft[1] + uy * s + oy * (depth_ft * 0.68)
                add_oriented_box_ft(mesh, (sx2, sy2), win_w_ft * 0.62, depth_ft * 0.88, ang_deg, z_sill + win_h_m + 0.18, z_sill + win_h_m + 0.34, sill_attrs)


def _add_facade_arcade_ft(
    mesh,
    p0_ft: tuple[float, float],
    p1_ft: tuple[float, float],
    z_base_m: float,
    z_top_m: float,
    n_bays: int,
    depth_ft: float,
    brick_attrs: dict,
    shadow_attrs: dict,
    stone_attrs: dict,
    pier_w_ft: float = 1.65,
    arch_frac: float = 0.76,
):
    """Build a recessed 3D Romanesque colonnade / arcaded portico along CCW facade `p0_ft -> p1_ft`."""
    dx, dy = p1_ft[0] - p0_ft[0], p1_ft[1] - p0_ft[1]
    L = math.hypot(dx, dy)
    if L < 2.0 or n_bays < 1:
        return
    ux, uy = dx / L, dy / L
    ox, oy = dy / L, -dx / L  # outward normal
    ang_deg = math.degrees(math.atan2(dy, dx))

    h_tot = z_top_m - z_base_m
    z_spring = z_base_m + h_tot * (arch_frac - 0.14)
    z_arch_top = z_base_m + h_tot * arch_frac

    # Deep recessed shadow backing behind the arcade openings
    bx = 0.5 * (p0_ft[0] + p1_ft[0]) - ox * (depth_ft * 0.62)
    by = 0.5 * (p0_ft[1] + p1_ft[1]) - oy * (depth_ft * 0.62)
    add_oriented_box_ft(mesh, (bx, by), L - 0.4, depth_ft * 0.36, ang_deg, z_base_m, z_arch_top + 0.10, shadow_attrs)

    # Upper solid spandrel beam above the arches + stone cornice trim
    sx = 0.5 * (p0_ft[0] + p1_ft[0]) - ox * (depth_ft * 0.18)
    sy = 0.5 * (p0_ft[1] + p1_ft[1]) - oy * (depth_ft * 0.18)
    add_oriented_box_ft(mesh, (sx, sy), L, depth_ft * 0.56, ang_deg, z_arch_top, z_top_m, brick_attrs)
    add_oriented_box_ft(mesh, (sx + ox * 0.18, sy + oy * 0.18), L + 0.35, depth_ft * 0.64, ang_deg, z_top_m - 0.18, z_top_m + 0.04, stone_attrs)

    # Projecting piers + stone impost caps + stepped arch spandrel haunches
    bay_span = (L - pier_w_ft) / n_bays
    for k in range(n_bays + 1):
        s_pier = pier_w_ft * 0.5 + k * bay_span
        px = p0_ft[0] + ux * s_pier - ox * (depth_ft * 0.18)
        py = p0_ft[1] + uy * s_pier - oy * (depth_ft * 0.18)
        add_oriented_box_ft(mesh, (px, py), pier_w_ft, depth_ft * 0.58, ang_deg, z_base_m + 0.005, z_arch_top - 0.005, brick_attrs)
        # Limestone pier base plinth & arch springline impost cap
        add_oriented_box_ft(mesh, (px + ox * 0.08, py + oy * 0.08), pier_w_ft + 0.25, depth_ft * 0.66, ang_deg, z_base_m, z_base_m + 0.35, stone_attrs)
        add_oriented_box_ft(mesh, (px + ox * 0.08, py + oy * 0.08), pier_w_ft + 0.30, depth_ft * 0.66, ang_deg, z_spring - 0.12, z_spring + 0.10, stone_attrs)

        # Stepped arch haunch corners flanking each opening head
        if k < n_bays:
            open_w = max(0.8, bay_span - pier_w_ft)
            haunch_w = open_w * 0.22
            for s_h in (
                s_pier + pier_w_ft * 0.5 + haunch_w * 0.5,
                s_pier + bay_span - pier_w_ft * 0.5 - haunch_w * 0.5,
            ):
                hx = p0_ft[0] + ux * s_h - ox * (depth_ft * 0.18)
                hy = p0_ft[1] + uy * s_h - oy * (depth_ft * 0.18)
                add_oriented_box_ft(mesh, (hx, hy), haunch_w, depth_ft * 0.50, ang_deg, z_spring + 0.105, z_arch_top - 0.005, brick_attrs)


def _add_mitered_ribbon_ft(
    mesh,
    pts_ft: list[tuple[float, float]],
    width_ft: float,
    top_attrs: dict,
    side_attrs: dict | None = None,
    z_fixed_top_m: float | None = None,
    z_fixed_bot_m: float | None = None,
    z_lift_m: float = 0.08,
    thickness_m: float = 0.30,
):
    """Extrude a continuous, notch-free mitered 2-manifold roadway or walkway ribbon (`unpaired == 0`)."""
    if len(pts_ft) < 2:
        return
    if side_attrs is None:
        side_attrs = top_attrs

    # Filter duplicate consecutive points
    clean: list[tuple[float, float]] = [pts_ft[0]]
    for pt in pts_ft[1:]:
        if math.hypot(pt[0] - clean[-1][0], pt[1] - clean[-1][1]) > 1e-3:
            clean.append(pt)
    n = len(clean)
    if n < 2:
        return

    half_w = width_ft * 0.5
    seg_normals: list[tuple[float, float]] = []
    for i in range(n - 1):
        dx = clean[i + 1][0] - clean[i][0]
        dy = clean[i + 1][1] - clean[i][1]
        L = math.hypot(dx, dy)
        seg_normals.append((-dy / L, dx / L))  # left normal

    left_top: list[tuple[float, float, float]] = []
    right_top: list[tuple[float, float, float]] = []
    left_bot: list[tuple[float, float, float]] = []
    right_bot: list[tuple[float, float, float]] = []

    for i in range(n):
        x, y = clean[i]
        if i == 0:
            mx, my = seg_normals[0]
            scale = half_w
        elif i == n - 1:
            mx, my = seg_normals[-1]
            scale = half_w
        else:
            n0x, n0y = seg_normals[i - 1]
            n1x, n1y = seg_normals[i]
            bx, by = n0x + n1x, n0y + n1y
            bL = math.hypot(bx, by)
            if bL < 1e-4:
                mx, my, scale = n0x, n0y, half_w
            else:
                mx, my = bx / bL, by / bL
                dot = max(0.45, mx * n0x + my * n0y)
                scale = min(half_w * 2.0, half_w / dot)

        lx, ly = x + mx * scale, y + my * scale
        rx, ry = x - mx * scale, y - my * scale

        if z_fixed_top_m is not None:
            zt = z_fixed_top_m
            zb = z_fixed_bot_m if z_fixed_bot_m is not None else (zt - thickness_m)
        else:
            zg = _sample_ground_z_m(x, y)
            zt = zg + z_lift_m
            zb = zg - (thickness_m - z_lift_m)

        left_top.append((*xy_m((lx, ly)), zt))
        right_top.append((*xy_m((rx, ry)), zt))
        left_bot.append((*xy_m((lx, ly)), zb))
        right_bot.append((*xy_m((rx, ry)), zb))

    for i in range(n - 1):
        # CCW when viewed from outside (+Z top, -Z bottom, +left, +right)
        add_quad(mesh, right_top[i], right_top[i + 1], left_top[i + 1], left_top[i], top_attrs)
        add_quad(mesh, left_bot[i], left_bot[i + 1], right_bot[i + 1], right_bot[i], side_attrs)
        add_quad(mesh, left_top[i], left_top[i + 1], left_bot[i + 1], left_bot[i], side_attrs)
        add_quad(mesh, right_top[i], right_bot[i], right_bot[i + 1], right_top[i + 1], side_attrs)

    # Start & end caps
    add_quad(mesh, left_top[0], left_bot[0], right_bot[0], right_top[0], side_attrs)
    add_quad(mesh, right_top[-1], right_bot[-1], left_bot[-1], left_top[-1], side_attrs)


def build_site_terrain(scene):
    grp = create_scene_group(scene, "1_Abbey_Hillside_Site")
    mesh = grp.mesh
    G = AaltoGeometry

    l1_env = get_level1_envelope_ft()
    l2_env = get_level2_envelope_ft()
    l3_env = get_level3_envelope_ft()
    excav_l1_z = m_ft(G.Z_L1_FT) - 0.96      # -9.65 m deep L1 footing/grade-beam bench (caissons & wall footings seated in earth)
    excav_l2_z = m_ft(G.Z_L2_FT) - 0.45      # -4.72 m stepped mid-level hillside cut under Level 2 Bindery/Mechanical
    excav_l3_z = m_ft(G.Z_LOBBY_FT) - 0.45   # -0.04 m shallow crawl cut under South Wing

    # Expanded Hilltop Promontory Maquette Grid: X = [-560..+580] ft, Y = [-480..+240] ft
    # Dense 5-ft resolution inside Library excavation [-110..+100] x [-45..+100] ft for smooth earth cut banks
    xs_west = [-560.0, -520.0, -480.0, -440.0, -400.0, -360.0, -320.0, -280.0, -245.0, -210.0, -175.0, -155.0, -142.0]
    xs_lib = [float(x) for x in range(-135, 105, 5)]
    xs_east = [110.0, 120.0, 135.0, 160.0, 190.0, 225.0, 260.0, 300.0, 340.0, 380.0, 420.0, 460.0, 500.0, 540.0, 580.0]
    xs = xs_west + xs_lib + xs_east

    ys_south = [-480.0, -455.0, -425.0, -395.0, -365.0, -330.0, -295.0, -260.0, -225.0, -195.0, -165.0, -135.0, -110.0, -88.0, -70.0]
    ys_lib = [float(y) for y in range(-60, 105, 5)]
    ys_north = [110.0, 125.0, 145.0, 168.0, 192.0, 216.0, 240.0]
    ys = ys_south + ys_lib + ys_north

    # Pre-1970 Post-Knox Boiler House footprint (chamfered SE corner, Sheet 02-A2 & Photo 134931)
    _, _, _, _, pk_cut_poly, pk_z_roof = get_post_knox_spec()

    def _dist_to_poly_ft(pt: tuple[float, float], poly: list[tuple[float, float]]) -> float:
        px, py = pt
        best_sq = 1e18
        n_p = len(poly)
        for k_e in range(n_p):
            ax, ay = poly[k_e]
            bx, by = poly[(k_e + 1) % n_p]
            dx, dy = bx - ax, by - ay
            l2 = dx * dx + dy * dy
            t = 0.0 if l2 < 1e-8 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / l2))
            qx, qy = ax + t * dx, ay + t * dy
            dsq = (px - qx) * (px - qx) + (py - qy) * (py - qy)
            best_sq = min(best_sq, dsq)
        return math.sqrt(best_sq)

    grid_z: list[list[float]] = []
    nat_z: list[list[float]] = []
    for x in xs:
        col = []
        ncol = []
        for y in ys:
            nz = natural_hillside_z_m(x, y)
            if _point_in_poly_2d((x, y), pk_cut_poly):
                # Pre-1970 Post-Knox hillside cut keeps bluff grass cleanly below its flat skylight roof
                nz = min(nz, pk_z_roof - 0.85)
            hz = nz
            pt_xy = (x, y)
            # Outer-buffered over-excavation + 1:1 sloped cut earth banks so terrain never clips retaining walls
            d_l3 = 0.0 if _point_in_poly_2d(pt_xy, l3_env) else _dist_to_poly_ft(pt_xy, l3_env)
            if d_l3 <= 1.0:
                hz = min(hz, excav_l3_z)
            d_l2 = 0.0 if _point_in_poly_2d(pt_xy, l2_env) else _dist_to_poly_ft(pt_xy, l2_env)
            if d_l2 <= 2.5:
                hz = min(hz, excav_l2_z)
            elif d_l2 < 8.5:
                s2 = (d_l2 - 2.5) / 6.0
                s2 = s2 * s2 * (3.0 - 2.0 * s2)
                hz = min(hz, excav_l2_z + (nz - excav_l2_z) * s2)
            d_l1 = 0.0 if _point_in_poly_2d(pt_xy, l1_env) else _dist_to_poly_ft(pt_xy, l1_env)
            if d_l1 <= 3.5:
                hz = min(hz, excav_l1_z)
            elif d_l1 < 10.5:
                s1 = (d_l1 - 3.5) / 7.0
                s1 = s1 * s1 * (3.0 - 2.0 * s1)
                outer_ref = min(nz, hz)
                hz = min(hz, excav_l1_z + (outer_ref - excav_l1_z) * s1)
            col.append(hz)
            ncol.append(nz)
        grid_z.append(col)
        nat_z.append(ncol)

    grp_bare = create_scene_group(scene, "8_PreConstruction_Hill")
    mesh_bare = grp_bare.mesh

    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            x0, x1 = xs[i], xs[i + 1]
            y0, y1 = ys[j], ys[j + 1]
            p00 = (*xy_m((x0, y0)), grid_z[i][j])
            p10 = (*xy_m((x1, y0)), grid_z[i + 1][j])
            p11 = (*xy_m((x1, y1)), grid_z[i + 1][j + 1])
            p01 = (*xy_m((x0, y1)), grid_z[i][j + 1])

            cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
            in_pit = _point_in_poly_2d((cx, cy), l1_env) or _point_in_poly_2d((cx, cy), l2_env)
            is_cut_cell = (
                in_pit
                or abs(grid_z[i][j] - nat_z[i][j]) > 0.12
                or abs(grid_z[i + 1][j] - nat_z[i + 1][j]) > 0.12
                or abs(grid_z[i + 1][j + 1] - nat_z[i + 1][j + 1]) > 0.12
                or abs(grid_z[i][j + 1] - nat_z[i][j + 1]) > 0.12
            )
            # Keep solid stepped earth excavation ALWAYS present underneath `8_PreConstruction_Hill` (no hole to -22 m!)
            mat = MATERIALS["hill_earth"] if is_cut_cell else MATERIALS["hill_grass"]
            add_quad(mesh, p00, p10, p11, p01, mat)

            if is_cut_cell:
                n00 = (*xy_m((x0, y0)), nat_z[i][j] + 0.035)
                n10 = (*xy_m((x1, y0)), nat_z[i + 1][j] + 0.035)
                n11 = (*xy_m((x1, y1)), nat_z[i + 1][j + 1] + 0.035)
                n01 = (*xy_m((x0, y1)), nat_z[i][j + 1] + 0.035)
                add_quad(mesh_bare, n00, n10, n11, n01, MATERIALS["hill_grass"])

    # Thickened earthen plinth skirt around outer terrain perimeter (closed 2-manifold maquette block)
    base_z = -22.0
    for i in range(len(xs) - 1):
        x0, y0 = xy_m((xs[i], ys[0]))
        x1, y1 = xy_m((xs[i + 1], ys[0]))
        add_quad(mesh, (x0, y0, base_z), (x1, y1, base_z), (x1, y1, grid_z[i + 1][0]), (x0, y0, grid_z[i][0]), MATERIALS["hill_earth"])
    jn = len(ys) - 1
    for i in range(len(xs) - 1):
        x0, y0 = xy_m((xs[i], ys[jn]))
        x1, y1 = xy_m((xs[i + 1], ys[jn]))
        add_quad(mesh, (x1, y1, base_z), (x0, y0, base_z), (x0, y0, grid_z[i][jn]), (x1, y1, grid_z[i + 1][jn]), MATERIALS["hill_earth"])
    ie = len(xs) - 1
    for j in range(len(ys) - 1):
        x0, y0 = xy_m((xs[ie], ys[j]))
        x1, y1 = xy_m((xs[ie], ys[j + 1]))
        add_quad(mesh, (x0, y0, base_z), (x1, y1, base_z), (x1, y1, grid_z[ie][j + 1]), (x0, y0, grid_z[ie][j]), MATERIALS["hill_earth"])
    for j in range(len(ys) - 1):
        x0, y0 = xy_m((xs[0], ys[j]))
        x1, y1 = xy_m((xs[0], ys[j + 1]))
        add_quad(mesh, (x1, y1, base_z), (x0, y0, base_z), (x0, y0, grid_z[0][j]), (x1, y1, grid_z[0][j + 1]), MATERIALS["hill_earth"])

    cx_b, cy_b = xy_m((0.5 * (xs[0] + xs[ie]), 0.5 * (ys[0] + ys[jn])))
    pc_b = (cx_b, cy_b, base_z)
    perim_b = (
        [(*xy_m((xs[i], ys[0])), base_z) for i in range(ie)]
        + [(*xy_m((xs[ie], ys[j])), base_z) for j in range(jn)]
        + [(*xy_m((xs[i], ys[jn])), base_z) for i in range(ie, 0, -1)]
        + [(*xy_m((xs[0], ys[j])), base_z) for j in range(jn, 0, -1)]
    )
    for k in range(len(perim_b)):
        add_tri(mesh, pc_b, perim_b[(k + 1) % len(perim_b)], perim_b[k], MATERIALS["hill_earth"])

    build_library_sitework(mesh)
    build_campus_roads_and_walks(mesh)
    build_hero_campus_buildings(mesh)
    return grp


def build_library_sitework(mesh, *, ground_z_fn: Callable[[float, float], float] | None = None) -> None:
    """Build Alvar Aalto Library sitework (South Plaza, West/East flank stairs & retaining walls)."""
    G = AaltoGeometry

    def _as_post(m: dict) -> dict:
        return {**m, "post_site": True}

    with use_ground_z_fn(ground_z_fn):
        _build_library_sitework_impl(mesh, G, _as_post)


def _build_library_sitework_impl(mesh, G, _as_post) -> None:
    # =========================================================================
    # LIBRARY POST-CONSTRUCTION SITEWORK (HIDDEN IN `bareHill` MODE)
    # =========================================================================
    plaza_post = _as_post(MATERIALS["plaza_paving"])
    conc_post = _as_post(MATERIALS["concrete"])
    brick_post = _as_post(MATERIALS["buff_brick"])
    z_l1 = m_ft(G.Z_L1_FT)  # -8.69 m

    # Exposed-aggregate South Entrance Forecourt Plaza (flush just below +0.41 m Lobby)
    plaza_poly = [
        (-96.0, G.GRID_Y["2"]),
        (21.0, G.GRID_Y["2"]),
        (21.0, -72.0),
        (-96.0, -72.0),
    ]
    add_extruded_polygon_ft(mesh, plaza_poly, 0.12, 0.36, plaza_post, conc_post)

    # Connector Apron linking Library Portico South to North Perimeter Quad Walk (Y = -77 ft)
    add_extruded_polygon_ft(
        mesh,
        [(-45.0, -72.0), (-15.0, -72.0), (-15.0, -82.0), (-45.0, -82.0)],
        0.08, 0.34, plaza_post, conc_post,
    )

    # Low Buff-Brick Entry Forecourt Bench Wall along South Plaza
    add_wall_strip_ft(mesh, [(-92.0, -68.5), (-30.0, -68.5)], 1.4, 0.36, 0.95, brick_post)

    # Post-construction sitework materials (hidden cleanly in `bareHill` mode)
    charcoal_conc = _as_post({"color": (0.15, 0.16, 0.18), "roughness": 0.86, "metallic": 0.04})
    pipe_rail = _as_post({"color": (0.58, 0.56, 0.48), "roughness": 0.42, "metallic": 0.58})
    flagstone_post = _as_post({"color": (0.52, 0.51, 0.49), "roughness": 0.88, "metallic": 0.04})
    asphalt_post = _as_post(MATERIALS["concrete_dark"])
    grate_post = _as_post({"color": (0.32, 0.34, 0.36), "roughness": 0.48, "metallic": 0.65})

    # -------------------------------------------------------------------------
    # WEST FLANK EXTERIOR HILLSIDE STEPS, RETAINING WALLS, COURT & HANDRAILS
    # Verified against Archival Sheets 02-A2 / 04-A4 & Exterior Photos 134842–134931
    # (Strictly outside West Wing X_WEST_WING - 0.625 = -130.04 ft & Grid 6 + 0.625 = +0.625 ft)
    # -------------------------------------------------------------------------
    # 1. Tall painted-charcoal Type-1 Retaining Wall running South from West Wing SW corner
    _add_sloped_prism_ft(
        mesh, (-130.65, -58.0), (-130.65, -29.8), 0.90,
        -2.40, 0.50, -2.40, -0.18, charcoal_conc,
    )
    _add_exterior_pipe_railing_ft(
        mesh, [(-130.65, -57.5, 0.50), (-130.65, -30.2, -0.18)], pipe_rail, height_m=0.96, post_spacing_ft=5.5,
    )

    # 2. Upper West South-to-Court Cast-in-Place Concrete Stair descending North from South Quad Walk
    add_extruded_polygon_ft(
        mesh, [(-143.5, -58.0), (-135.5, -58.0), (-135.5, -51.0), (-143.5, -51.0)],
        -1.60, 0.34, plaza_post, charcoal_conc,
    )
    _add_exterior_stair_flight_ft(
        mesh, (-139.5, -51.0), (-139.5, -33.0), 6.0, 0.34, -0.56, 7,
        conc_post, charcoal_conc, pipe_rail,
        left_cheek=True, right_cheek=True, left_rail=True, right_rail=True, cheek_above_m=0.26,
    )

    # 3. West Receiving Asphalt Service Court & Concrete Entry Pad alongside Bindery/Receiving Wing
    _add_mitered_ribbon_ft(
        mesh,
        [(-141.0, -33.0), (-141.0, -18.0), (-141.0, -2.0)],
        21.0, asphalt_post, charcoal_conc, z_lift_m=0.14, thickness_m=2.60,
    )
    # Crisp concrete entry threshold pad at West Receiving alcove (clear of X = -130.04 ft)
    _add_sloped_prism_ft(
        mesh, (-133.4, -24.5), (-133.4, -3.0), 6.2,
        -3.20, -0.90, -4.40, -2.52, plaza_post,
    )
    # Low stacked-stone garden planter curb in SE corner of West Court (Photo 134907 foreground)
    add_wall_strip_ft(
        mesh, [(-136.0, -31.5), (-131.0, -30.5), (-131.0, -24.8)],
        1.1, -2.80, -0.55, conc_post,
    )

    # 4. Sculptural West Bluff Staircase (STAIR #11 / #10 / #9, Photos 134842, 134916, 134931)
    # Upper West Landing Platform at NW corner of West Wing (clear of Y = +0.625 ft)
    add_extruded_polygon_ft(
        mesh, [(-136.4, 0.90), (-129.2, 0.90), (-129.2, 9.00), (-136.4, 9.00)],
        -5.60, -2.52, plaza_post, charcoal_conc,
    )
    # Dark-charcoal parapet cheek walls & return 3-bar pipe guardrails framing Upper Landing (Photo 134916)
    add_wall_strip_ft(mesh, [(-136.4, 1.0), (-136.4, 9.0)], 0.72, -5.60, -1.78, charcoal_conc)
    add_wall_strip_ft(mesh, [(-136.4, 1.0), (-132.4, 1.0)], 0.72, -5.60, -1.78, charcoal_conc)
    add_wall_strip_ft(mesh, [(-130.0, 1.0), (-129.2, 1.0), (-129.2, 6.2)], 0.72, -5.60, -1.86, charcoal_conc)
    _add_exterior_pipe_railing_ft(
        mesh,
        [(-132.6, 1.0, -1.78), (-136.4, 1.0, -1.78), (-136.4, 8.9, -1.78)],
        pipe_rail, height_m=0.96, post_spacing_ft=4.8,
    )

    # East Return Flight (`STAIR #10`) stepping along North Wall of West Wing toward West Exit Door
    _add_exterior_stair_flight_ft(
        mesh, (-129.2, 3.8), (-113.0, 3.8), 5.2, -2.52, -2.95, 5,
        conc_post, charcoal_conc, pipe_rail,
        left_cheek=True, right_cheek=False, left_rail=True, right_rail=False, cheek_above_m=0.28,
    )
    add_extruded_polygon_ft(
        mesh, [(-113.2, 1.0), (-99.0, 1.0), (-99.0, 6.6), (-113.2, 6.6)],
        -5.80, -2.95, plaza_post, charcoal_conc,
    )
    add_wall_strip_ft(mesh, [(-113.0, 6.6), (-99.0, 6.6)], 0.68, -5.80, -2.62, charcoal_conc)
    _add_exterior_pipe_railing_ft(
        mesh, [(-112.8, 6.6, -2.62), (-99.2, 6.6, -2.62)], pipe_rail, height_m=0.96, post_spacing_ft=5.0,
    )

    # Mid Diagonal Bluff Flight (`STAIR #9`, descending NE past Post-Knox SE chamfer, Photo 134931)
    _add_exterior_stair_flight_ft(
        mesh, (-131.6, 8.8), (-114.0, 24.8), 5.6, -2.52, -4.92, 16,
        conc_post, charcoal_conc, pipe_rail,
        left_cheek=True, right_cheek=True, left_rail=True, right_rail=True, cheek_above_m=0.26,
    )
    # Intermediate Bluff Landing
    add_extruded_polygon_ft(
        mesh, [(-116.4, 24.2), (-109.2, 24.2), (-107.6, 30.8), (-114.8, 30.8)],
        -7.80, -4.92, plaza_post, charcoal_conc,
    )
    add_wall_strip_ft(mesh, [(-116.2, 24.4), (-114.6, 30.6), (-110.2, 30.6)], 0.68, -7.80, -4.64, charcoal_conc)
    _add_exterior_pipe_railing_ft(
        mesh,
        [(-116.2, 24.4, -4.64), (-114.6, 30.6, -4.64), (-110.5, 30.6, -4.64)],
        pipe_rail, height_m=0.96, post_spacing_ft=4.8,
    )
    # Lower Bluff Flight descending NNE toward Level 1 Maintenance Apron & North Service Slope
    _add_exterior_stair_flight_ft(
        mesh, (-110.4, 30.2), (-94.4, 51.6), 5.6, -4.92, -8.02, 18,
        conc_post, charcoal_conc, pipe_rail,
        left_cheek=True, right_cheek=True, left_rail=True, right_rail=True, cheek_above_m=0.26,
    )
    # Lower concrete footpath linking stair toe cleanly to Level 1 concrete apron & North Bluff Drive
    _add_mitered_ribbon_ft(
        mesh,
        [(-94.4, 51.6), (-86.0, 58.5), (-72.0, 61.2)],
        5.5, plaza_post, charcoal_conc, z_lift_m=0.14, thickness_m=0.90,
    )
    _add_mitered_ribbon_ft(
        mesh,
        [(-94.4, 51.6), (-98.0, 78.0), (-100.0, 118.0), (-102.0, 146.0)],
        5.5, plaza_post, conc_post, z_lift_m=0.14, thickness_m=0.80,
    )

    # -------------------------------------------------------------------------
    # EAST FLANK EXTERIOR TERRACE, RETAINING WALLS, SLOPED WALK & HILLSIDE STEPS
    # Verified against Archival Sheets 02-A2 / 04-A4 & Exterior Photos 131310–131413
    # (Strictly outside X_AUD_E = +62.42 ft, X_LOUNGE_E = +52.17 ft & Ray E diagonal wall)
    # -------------------------------------------------------------------------
    # 1. East Auditorium EXIT Door Concrete Threshold & Brick-Edged Flagstone Walk (Photos 131335, 131413)
    add_extruded_polygon_ft(
        mesh, [(62.55, -47.0), (69.0, -47.0), (69.0, -41.8), (62.55, -41.8)],
        -1.80, 0.36, plaza_post, charcoal_conc,
    )
    east_flag_pts = [(66.2, -46.8), (71.5, -56.0), (74.0, -68.0), (74.5, -78.0)]
    _add_mitered_ribbon_ft(
        mesh, east_flag_pts, 6.8, flagstone_post, brick_post, z_fixed_top_m=0.35, z_fixed_bot_m=-0.40,
    )
    # Low brick edging curbs flanking the flagstone walk (Photo 131413)
    _add_mitered_ribbon_ft(
        mesh, [(62.8, -46.8), (68.0, -56.0), (70.5, -68.0), (71.0, -78.0)],
        0.55, brick_post, brick_post, z_fixed_top_m=0.365, z_fixed_bot_m=-0.30,
    )
    _add_mitered_ribbon_ft(
        mesh, [(69.6, -46.8), (75.0, -56.0), (77.5, -68.0), (78.0, -78.0)],
        0.55, brick_post, brick_post, z_fixed_top_m=0.365, z_fixed_bot_m=-0.30,
    )

    # 2. Monumental Dark-Charcoal Auditorium East Retaining Terrace & 3-Bar Pipe Guardrail (Photos 131310–131413)
    add_extruded_polygon_ft(
        mesh, [(62.55, -41.8), (71.0, -41.8), (71.0, -9.2), (62.55, -9.2)],
        -3.40, 0.34, plaza_post, charcoal_conc,
    )
    # Bold black painted concrete retaining parapet wrapping South, East & North edges
    add_wall_strip_ft(
        mesh, [(62.6, -41.6), (70.8, -41.6), (70.8, -9.4), (62.6, -9.4)],
        0.85, -3.80, 0.56, charcoal_conc,
    )
    _add_exterior_pipe_railing_ft(
        mesh,
        [(63.0, -41.6, 0.56), (70.8, -41.6, 0.56), (70.8, -9.4, 0.56), (62.8, -9.4, 0.56)],
        pipe_rail, height_m=0.96, post_spacing_ft=5.6,
    )

    # 3. East Upper-to-Mid Concrete Hillside Steps descending North along the grassy slope toward Lounge Walk
    _add_exterior_stair_flight_ft(
        mesh, (74.5, -38.0), (74.5, -18.0), 5.2, 0.32, -0.68, 7,
        conc_post, charcoal_conc, pipe_rail,
        left_cheek=True, right_cheek=True, left_rail=True, right_rail=False, cheek_above_m=0.22,
    )
    _add_mitered_ribbon_ft(
        mesh, [(74.5, -18.0), (71.0, -10.0), (61.2, -5.0)],
        5.2, plaza_post, charcoal_conc, z_lift_m=0.14, thickness_m=0.80,
    )

    # 4. Periodical Lounge Sloped East Walkway, Level 2 Double-Door Exit Landing & Charcoal Retaining Wall (Photos 131310–131350)
    # Gently sloping asphalt/concrete walkway hugging X_LOUNGE_E (+52.17 ft) safely outside at X = +52.8..+60.8 ft
    _add_sloped_prism_ft(
        mesh, (56.8, -8.5), (56.8, 26.0), 8.0,
        -4.20, -1.32, -7.20, -4.27, asphalt_post,
    )
    # Level 2 East Stairwell Double-Door Exit Landing tucked cleanly South of East Diagonal Wall (Ray E)
    add_extruded_polygon_ft(
        mesh, [(52.8, 25.8), (61.2, 25.8), (61.2, 35.6), (52.8, 35.6)],
        -7.80, -4.27, plaza_post, charcoal_conc,
    )
    # Crisp dark-charcoal retaining cheek wall & 3-bar pipe rail framing lower half of walkway & exit landing (Photo 131350)
    _add_sloped_prism_ft(
        mesh, (61.1, 10.0), (61.1, 26.0), 0.72,
        -6.60, -2.65, -7.80, -4.05, charcoal_conc,
    )
    add_wall_strip_ft(mesh, [(61.1, 26.0), (61.1, 35.6), (52.9, 35.6)], 0.72, -7.80, -4.05, charcoal_conc)
    _add_exterior_pipe_railing_ft(
        mesh,
        [(61.1, 10.2, -2.65), (61.1, 26.0, -4.05), (61.1, 35.5, -4.05), (53.2, 35.5, -4.05)],
        pipe_rail, height_m=0.96, post_spacing_ft=5.2,
    )

    # 5. Straight Concrete East Garden Walk with Recessed Steel Drainage Grate & Lower NE Bluff Steps (Photos 131310, 131318, 131350)
    _add_mitered_ribbon_ft(
        mesh,
        [(60.8, 7.5), (84.0, 23.5), (106.5, 39.0)],
        4.8, plaza_post, conc_post, z_lift_m=0.14, thickness_m=0.80,
    )
    # Recessed steel storm drainage trench grate crossing garden path (visible center-frame in Photos 131318 & 131350)
    z_grate = _sample_ground_z_m(75.5, 17.6) + 0.155
    add_oriented_box_ft(mesh, (75.5, 17.6), 4.8, 2.4, 34.5, z_grate - 0.12, z_grate, grate_post)
    # Lower NE Bluff Concrete Stair Flight descending from garden path toward East Service Drive
    z_ne_top = _sample_ground_z_m(106.5, 39.0) + 0.14
    z_ne_bot = _sample_ground_z_m(124.5, 55.0) + 0.14
    _add_exterior_stair_flight_ft(
        mesh, (106.5, 39.0), (124.5, 55.0), 5.0, z_ne_top, z_ne_bot, 12,
        conc_post, charcoal_conc, pipe_rail,
        left_cheek=True, right_cheek=True, left_rail=True, right_rail=False, cheek_above_m=0.22,
    )
    _add_mitered_ribbon_ft(
        mesh,
        [(124.5, 55.0), (144.0, 72.0), (176.0, 96.0)],
        5.2, plaza_post, conc_post, z_lift_m=0.14, thickness_m=0.75,
    )

    # North & East Perimeter Concrete Maintenance Apron at Level 1 Toe (-28'-6" / -8.69 m)
    l1_chain = [G.PT_A_INNER_JUNC, *get_north_perimeter_with_pockets_ft(level=1), (44.5, 25.0)]
    apron_pts = [
        (-84.5, 13.5), (-92.5, 16.0), (-65.5, 62.5), (-15.0, 92.5), (44.0, 92.5), (99.5, 74.5), (49.0, 22.0),
        *reversed(l1_chain),
    ]
    add_extruded_polygon_ft(mesh, apron_pts, z_l1 - 1.50, z_l1 - 0.04, plaza_post, conc_post)


def build_campus_roads_and_walks(
    mesh,
    *,
    ground_z_fn: Callable[[float, float], float] | None = None,
    drape_quad_walks: bool = False,
) -> None:
    """Build surveyed Abbey Drive, service drives & formal Quad walkways."""
    with use_ground_z_fn(ground_z_fn):
        _build_campus_roads_and_walks_impl(mesh, drape_quad_walks=drape_quad_walks)


def _build_campus_roads_and_walks_impl(mesh, *, drape_quad_walks: bool = False) -> None:
    mats = _campus_materials()
    walk_paving = mats["walk_paving"]
    walk_edge = mats["walk_edge"]
    road_asphalt = mats["road_asphalt"]

    def _walk_ribbon(pts, width_ft: float, z_fixed_top: float, z_fixed_bot: float) -> None:
        if drape_quad_walks:
            # Subdivide long straight chords (e.g. 344 ft Central Axis) every ~18 ft so ribbons
            # hug real 1 m LiDAR hilltop convexity cleanly with zero terrain poke-through
            dense_pts = [pts[0]]
            for a, b in itertools.pairwise(pts):
                seg_l = math.hypot(b[0] - a[0], b[1] - a[1])
                n_sub = max(1, math.ceil(seg_l / 18.0))
                for k in range(1, n_sub + 1):
                    t = k / n_sub
                    dense_pts.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
            _add_mitered_ribbon_ft(
                mesh, dense_pts, width_ft, walk_paving, walk_edge, z_lift_m=0.16, thickness_m=0.50,
            )
        else:
            _add_mitered_ribbon_ft(
                mesh, pts, width_ft, walk_paving, walk_edge, z_fixed_top_m=z_fixed_top, z_fixed_bot_m=z_fixed_bot,
            )

    # =========================================================================
    # SURVEYED ABBEY DRIVE, SERVICE ROADS & FORMAL QUAD WALKWAYS
    # =========================================================================

    # 1. North Bluff Abbey Drive (exact surveyed curve HWY 5496266, seamless mitered ribbon)
    north_drive_pts = [
        (-540.0, 118.0),
        (-485.0, 136.0),
        (-435.0, 158.0),
        (-410.0, 178.0),
        (-360.0, 168.0),
        (-295.0, 156.0),
        (-215.0, 148.0),
        (-135.0, 146.0),
        (-60.0, 150.0),
        (5.0, 149.0),
        (70.0, 139.0),
        (140.0, 126.0),
        (215.0, 117.0),
        (295.0, 96.0),
        (395.0, 75.0),
        (485.0, 65.0),
        (540.0, 48.0),
    ]
    _add_mitered_ribbon_ft(mesh, north_drive_pts, 22.0, road_asphalt, z_lift_m=0.16, thickness_m=0.45)

    # West Service Driveway sweeping between Anselm Hall & Post-Knox down to North Bluff Abbey Drive
    west_service_pts = [
        (-148.0, -16.0),
        (-182.0, -2.0),
        (-218.0, 16.0),
        (-238.0, 46.0),
        (-250.0, 88.0),
        (-256.0, 148.0),
    ]
    _add_mitered_ribbon_ft(mesh, west_service_pts, 14.0, road_asphalt, z_lift_m=0.16, thickness_m=1.40)

    # North Monastery Service Drive & Parking Apron East of Aquinas Hall (HWY 173105416)
    east_service_pts = [
        (165.0, 123.0),
        (195.0, 88.0),
        (228.0, 76.0),
        (260.0, 64.0),
        (299.0, 50.0),
        (338.0, 36.0),
        (356.0, 16.0),
        (372.0, -4.0),
        (430.0, -6.0),
        (495.0, -8.0),
        (535.0, -25.0),
    ]
    _add_mitered_ribbon_ft(mesh, east_service_pts, 18.0, road_asphalt, z_lift_m=0.25, thickness_m=0.55)

    # South Abbey Drive & South Campus Parking Strip (HWY 5496273 along south bluff edge)
    south_drive_pts = [
        (-520.0, -408.0),
        (-390.0, -420.0),
        (-240.0, -437.0),
        (-112.0, -448.0),
        (3.0, -454.0),
        (158.0, -462.0),
    ]
    if drape_quad_walks:
        _add_mitered_ribbon_ft(mesh, south_drive_pts, 22.0, road_asphalt, z_lift_m=0.14, thickness_m=0.55)
    else:
        _add_mitered_ribbon_ft(mesh, south_drive_pts, 22.0, road_asphalt, z_fixed_top_m=0.22, z_fixed_bot_m=-0.25)

    # 2. Central E-W Axial Quad Promenade (Y = -198 ft, 14 ft wide: Damian Center -> Abbey Church)
    _walk_ribbon(
        [(-372.0, -197.0), (-217.0, -197.0), (-116.0, -198.0), (228.0, -199.0)],
        14.0, 0.33, 0.02,
    )

    # Damian Center East Entry Stone Plaza (framing west terminus of the Central Quad Axis)
    z_dam_plaza = (_sample_ground_z_m(-358.0, -198.0) + 0.14) if drape_quad_walks else 0.34
    add_extruded_polygon_ft(
        mesh,
        [(-384.0, -172.0), (-332.0, -172.0), (-332.0, -224.0), (-384.0, -224.0)],
        z_dam_plaza - 0.50 if drape_quad_walks else 0.02, z_dam_plaza, walk_paving, walk_edge,
    )

    # Semicircular Abbey Church Forecourt Plaza (center=(228.0, -199.0), R=54 ft, West semicircle)
    forecourt_arc = arc_pts((228.0, -199.0), 54.0, 90.0, 270.0, steps=20)
    forecourt_poly = [(228.0, -145.0)] + forecourt_arc + [(228.0, -253.0)]
    z_fc = (_sample_ground_z_m(200.0, -199.0) + 0.14) if drape_quad_walks else 0.36
    add_extruded_polygon_ft(mesh, forecourt_poly, z_fc - 0.55 if drape_quad_walks else 0.02, z_fc, walk_paving, walk_edge)

    # Square Crossing Node where the Curved Crescent Walk intersects the Central Axis (-116, -198)
    z_node = (_sample_ground_z_m(-116.0, -198.0) + 0.13) if drape_quad_walks else 0.345
    add_extruded_polygon_ft(
        mesh,
        [(-130.0, -184.0), (-102.0, -184.0), (-102.0, -212.0), (-130.0, -212.0)],
        z_node - 0.45 if drape_quad_walks else 0.02, z_node, walk_paving, walk_edge,
    )

    # 3. Signature Sweeping Curved Crescent Walk (HWY 178571417: Library South -> Central Node -> South Walk)
    crescent_pts = [
        (-35.3, -77.2),
        (-52.0, -84.0),
        (-72.0, -95.0),
        (-89.0, -110.0),
        (-103.7, -127.3),
        (-112.5, -162.0),
        (-116.1, -198.1),
        (-112.3, -241.2),
        (-104.0, -280.9),
        (-92.0, -310.0),
        (-76.0, -337.0),
        (-61.2, -357.0),
    ]
    _walk_ribbon(crescent_pts, 8.5, 0.32, 0.02)

    # 4. West Formal N-S Cross-Walk (HWY 177081403: Anselm Hall -> Central Axis -> Annunciation Hall)
    _walk_ribbon(
        [(-217.0, -96.0), (-217.0, -197.0), (-218.5, -281.0), (-219.5, -338.0)],
        9.0, 0.32, 0.02,
    )

    # 5. Secondary West E-W Lawn Walk (HWY 178571422 at Y = -281 ft)
    _walk_ribbon(
        [(-346.0, -280.5), (-218.5, -281.0), (-104.0, -280.9)],
        7.5, 0.315, 0.02,
    )

    # West Damian Center North/South Sweeping Perimeter Walks (HWY 177081404 & 177081406)
    _walk_ribbon(
        [(-332.0, -197.0), (-336.0, -155.0), (-346.0, -125.0), (-365.0, -104.0)],
        7.5, 0.31, 0.02,
    )
    _walk_ribbon(
        [(-332.0, -197.0), (-344.0, -248.0), (-346.0, -281.0), (-356.0, -308.0)],
        7.5, 0.31, 0.02,
    )

    # 6. North Perimeter Quad Walk (HWY 177081467: Anselm Hall -> Library Forecourt -> Aquinas Hall)
    _walk_ribbon(
        [(-162.0, -76.0), (-35.3, -77.2), (212.0, -78.0), (338.0, -80.0)],
        9.5, 0.325, 0.02,
    )

    # 7. East Cloister N-S Walk (HWY 177081466 & 177081404: Aquinas Hall -> Church Forecourt -> Retreat Center)
    _walk_ribbon(
        [(212.0, -40.0), (212.0, -78.0), (212.0, -199.0), (209.0, -357.0), (209.0, -402.0)],
        10.0, 0.325, 0.02,
    )

    # 8. South Perimeter Quad Walk (Y = -357 ft: Annunciation East -> South Stair -> East Cloister Walk)
    _walk_ribbon(
        [(-142.0, -357.0), (-61.2, -357.0), (0.4, -357.1), (209.0, -357.0)],
        9.5, 0.32, 0.02,
    )
    # South Quad Grand Approach Steps & Walk down to South Abbey Drive (HWY 177081803)
    _walk_ribbon([(0.4, -357.1), (3.0, -454.0)], 12.0, 0.30, 0.00)
    # East Cloister South Spur to Monastery South Wing & Retreat Center (HWY 177081405)
    _walk_ribbon([(209.0, -339.0), (250.0, -339.0), (374.0, -339.0)], 8.5, 0.315, 0.02)
    _walk_ribbon([(250.0, -339.0), (248.0, -392.0)], 9.0, 0.315, 0.02)


def build_hero_campus_buildings(
    mesh,
    *,
    ground_z_fn: Callable[[float, float], float] | None = None,
    extend_abbey_press: bool = False,
) -> None:
    """Build all 8 photo-matched Mount Angel Abbey hero campus buildings (LOD 2.5)."""
    with use_ground_z_fn(ground_z_fn):
        _build_hero_campus_buildings_impl(mesh, extend_abbey_press=extend_abbey_press)


def _build_hero_campus_buildings_impl(mesh, *, extend_abbey_press: bool = False) -> None:
    mats = _campus_materials()
    buff_brick = mats["buff_brick"]
    buff_brick_dark = mats["buff_brick_dark"]
    limestone = mats["limestone"]
    concrete_plinth = mats["concrete_plinth"]
    basalt_stone = mats["basalt_stone"]
    terracotta_roof = mats["terracotta_roof"]
    post_knox_roof = mats["post_knox_roof"]
    gravel_roof = mats["gravel_roof"]
    slate_roof = mats["slate_roof"]
    window_dark = mats["window_dark"]
    skylight_acrylic = mats["skylight_acrylic"]
    copper_roof = mats["copper_roof"]
    walk_paving = mats["walk_paving"]
    walk_edge = mats["walk_edge"]
    pk_cx, pk_cy, pk_rot, pk_world_poly, _, pk_z_roof = get_post_knox_spec()

    # =========================================================================
    # SURVEYED CAMPUS ARCHITECTURE (CLEAN 2-MANIFOLD ARCHITECTURAL MASSING)
    # =========================================================================

    # --- 1) Post-Knox Boiler House & Studio (NW Downhill Terrace, Pre-1970) ---
    # Verified against Sheet 02-A2 & Photos 134842, 134916, 134931:
    # Dark coursed basalt fieldstone hillside building with chamfered SE corner,
    # flat terracotta-tan membrane roof (`pk_z_roof = -2.85 m`), stepped basalt parapet,
    # and 2x5 acrylic dome skylight grid (footprint `pk_world_poly` pre-defined above).
    pk_z_bot = _terrain_min_z_m(-214.0, 20.0, -128.0, 67.0, pk_rot, (pk_cx, pk_cy), margin_m=1.40)

    # Main dark basalt stone body seated deeply into steep NW bluff
    add_extruded_polygon_ft(mesh, pk_world_poly, pk_z_bot, pk_z_roof, post_knox_roof, basalt_stone)
    # Perimeter flat-roof fascia / low parapet rim around chamfered roof deck
    add_wall_strip_ft(
        mesh, [*pk_world_poly, pk_world_poly[0]], 1.4, pk_z_roof - 0.05, pk_z_roof + 0.24, slate_roof,
    )
    # Stepped taller basalt parapet wall along East/NE downhill edge with dark slate coping (Photo 134931)
    pk_e_top = _rot_pt(-131.6, 64.5, pk_cx, pk_cy, pk_rot)
    pk_e_bot = _rot_pt(-131.6, 35.8, pk_cx, pk_cy, pk_rot)
    add_wall_strip_ft(mesh, [pk_e_bot, pk_e_top], 1.6, pk_z_roof, pk_z_roof + 0.92, basalt_stone)
    add_wall_strip_ft(mesh, [pk_e_bot, pk_e_top], 1.9, pk_z_roof + 0.92, pk_z_roof + 1.06, slate_roof)
    # South stepped concrete retaining wall holding hillside above Post-Knox (Sheet 02-A2)
    pk_ret_a = _rot_pt(-214.0, 17.5, pk_cx, pk_cy, pk_rot)
    pk_ret_b = _rot_pt(-146.0, 17.5, pk_cx, pk_cy, pk_rot)
    add_wall_strip_ft(mesh, [pk_ret_a, pk_ret_b], 1.3, pk_z_bot + 2.0, pk_z_roof + 0.55, concrete_plinth)
    # 2 x 5 grid of raised square frosted-acrylic dome skylights + black cylindrical roof vents (Photo 134931)
    for sx_loc in (-200.0, -185.0, -170.0, -155.0, -141.0):
        for sy_loc in (36.5, 51.5):
            if sx_loc > -145.0 and sy_loc < 40.0:
                continue  # respect chamfered SE corner
            _add_rotated_box_ft(
                mesh, sx_loc - 2.3, sy_loc - 2.3, sx_loc + 2.3, sy_loc + 2.3,
                pk_z_roof, pk_z_roof + 0.22, slate_roof, pk_rot, (pk_cx, pk_cy),
            )
            _add_rotated_box_ft(
                mesh, sx_loc - 1.9, sy_loc - 1.9, sx_loc + 1.9, sy_loc + 1.9,
                pk_z_roof + 0.22, pk_z_roof + 0.42, skylight_acrylic, pk_rot, (pk_cx, pk_cy),
            )
    for vx_loc, vy_loc in ((-192.5, 44.0), (-177.5, 44.0), (-162.5, 44.0), (-148.0, 44.0), (-162.5, 29.0)):
        vx, vy = _rot_pt(vx_loc, vy_loc, pk_cx, pk_cy, pk_rot)
        add_cylinder_ft(mesh, (vx, vy), 0.72, pk_z_roof, pk_z_roof + 0.34, window_dark, sides=10)
    # Recessed utility clerestory window band along tall North downhill facade of Post-Knox
    _add_facade_windows_ft(
        mesh, pk_world_poly[3], pk_world_poly[4],
        [pk_z_roof - 2.40, pk_z_roof - 5.10], 7, 5.2, 1.45, window_dark, concrete_plinth, margin_ft=6.0,
    )

    # --- 2) Anselm Hall (formerly Minor Seminary, immediately West of Library, Pre-1970) ---
    # Verified against aerial_anselm_lib.png & Photos 135101, 135115:
    # 3-story buff-brick H-plan on tall grey cast-concrete basement plinth with limestone belt course,
    # hipped terracotta roofs with triangular attic vents, arched West portico & East glass entry hood.
    an_cx, an_cy, an_rot = -240.0, -75.0, 5.0
    an_z_base = _terrain_min_z_m(-324.0, -142.0, -156.0, -10.0, an_rot, (an_cx, an_cy), margin_m=1.25)
    an_wings = [
        # (x0, y0, x1, y1, z_eave, z_ridge, axis, hip_ft)
        (-310.0, -96.0, -162.0, -52.0, 10.60, 14.60, "X", 18.0),    # Main E-W spine
        (-308.0, -140.0, -264.0, -95.2, 10.58, 14.58, "Y", 16.0),   # SW Wing (seated inside spine, zero coplanar seam)
        (-202.0, -52.8, -162.08, -12.0, 10.56, 14.56, "Y", 15.0),   # NE Wing (24 mm inset from X=-162, zero coplanar wall)
        (-202.0, -112.0, -158.0, -95.2, 10.54, 14.18, "X", 12.0),   # SE Pavilion facing Quad
        (-323.0, -92.0, -309.2, -56.0, 9.60, 12.60, "X", 0.0),      # West entry bay
    ]
    for w_idx, (wx0, wy0, wx1, wy1, ze, zr, ax, hft) in enumerate(an_wings):
        # Tiny 6 mm vertical staggering per wing eliminates Cycles BVH coplanar Z-fighting at junctions
        dz = w_idx * 0.006
        # Exposed grey concrete basement plinth + pale limestone water-table belt + 3-story buff brick
        _add_rotated_box_ft(mesh, wx0 - 0.35, wy0 - 0.35, wx1 + 0.35, wy1 + 0.35, an_z_base + dz, 1.545 - dz, concrete_plinth, an_rot, (an_cx, an_cy))
        _add_rotated_box_ft(mesh, wx0 - 0.55, wy0 - 0.55, wx1 + 0.55, wy1 + 0.55, 1.55 + dz, 1.815 - dz, limestone, an_rot, (an_cx, an_cy))
        _add_rotated_box_ft(mesh, wx0, wy0, wx1, wy1, 1.82 + dz, ze - 0.005, buff_brick, an_rot, (an_cx, an_cy))
        _add_rotated_box_ft(mesh, wx0 - 0.55, wy0 - 0.55, wx1 + 0.55, wy1 + 0.55, ze - 0.28 - dz, ze + 0.04 - dz, limestone, an_rot, (an_cx, an_cy))
        if ax == "X":
            _add_hipped_roof_ft(mesh, wx0 - 1.5, wy0 - 1.5, wx1 + 1.5, wy1 + 1.5, ze + 0.045 - dz, zr, terracotta_roof, hip_x_ft=hft, axis="X", rot_deg=an_rot, pivot=(an_cx, an_cy))
        else:
            _add_hipped_roof_ft(mesh, wx0 - 1.5, wy0 - 1.5, wx1 + 1.5, wy1 + 1.5, ze + 0.045 - dz, zr, terracotta_roof, hip_y_ft=hft, axis="Y", rot_deg=an_rot, pivot=(an_cx, an_cy))
    # Signature triangular attic louver dormers on East & West hipped slopes (Photo 135101 & aerial_anselm_lib)
    _add_hipped_roof_ft(mesh, -172.0, -82.0, -160.0, -66.0, 11.40, 13.10, buff_brick_dark, hip_x_ft=0.0, axis="X", rot_deg=an_rot, pivot=(an_cx, an_cy))
    _add_hipped_roof_ft(mesh, -312.0, -124.0, -270.0, -110.0, 11.40, 13.10, buff_brick_dark, hip_x_ft=0.0, axis="X", rot_deg=an_rot, pivot=(an_cx, an_cy))
    # Arched gabled West Entry Portico (aerial_anselm_lib.png foreground)
    _add_rotated_box_ft(mesh, -330.0, -80.5, -322.5, -67.5, an_z_base, 4.10, buff_brick, an_rot, (an_cx, an_cy))
    _add_hipped_roof_ft(mesh, -331.0, -81.5, -322.0, -66.5, 4.10, 5.55, terracotta_roof, hip_x_ft=0.0, axis="X", rot_deg=an_rot, pivot=(an_cx, an_cy))
    _add_rotated_box_ft(mesh, -330.4, -77.5, -329.4, -70.5, 0.30, 3.30, window_dark, an_rot, (an_cx, an_cy))
    # Modern flat dark-metal East Entry Canopy facing Library plaza (Photo 135101)
    _add_rotated_box_ft(mesh, -162.5, -80.0, -155.5, -68.0, 3.30, 3.65, slate_roof, an_rot, (an_cx, an_cy))
    _add_rotated_box_ft(mesh, -162.2, -78.5, -161.4, -69.5, 0.30, 3.25, window_dark, an_rot, (an_cx, an_cy))
    # Crisp 3-story punched window bays across Anselm Hall's Quad, East & West facades
    an_floors = [2.60, 5.55, 8.35]
    an_facades = [
        ((-162.0, -96.0), (-162.0, -12.0), 7),   # East facade facing Library
        ((-264.0, -96.0), (-202.0, -96.0), 5),   # South courtyard facade
        ((-202.0, -112.0), (-158.0, -112.0), 4), # SE pavilion south face
        ((-308.0, -140.0), (-264.0, -140.0), 4), # SW wing south face
        ((-308.0, -96.0), (-308.0, -140.0), 4),  # SW wing west face
        ((-202.0, -52.0), (-310.0, -52.0), 8),   # North bluff facade
    ]
    for fa, fb, nb in an_facades:
        pa = _rot_pt(*fa, an_cx, an_cy, an_rot)
        pb = _rot_pt(*fb, an_cx, an_cy, an_rot)
        _add_facade_windows_ft(mesh, pa, pb, an_floors, nb, 4.4, 1.75, window_dark, limestone, margin_ft=4.5)

    # --- 3) Damian Center (West End Hall / Gym closing West Quad Axis, Pre-1970) ---
    # Verified against aerial_damian.png & Photo 135101:
    # Romanesque brick gym/hall with central gabled West/East pavilions, 5-bay upper arched window arcades,
    # lower hipped corner wings, and bright white flat cruciform monitor deck with 3 roof vents.
    dm_cx, dm_cy, dm_rot = -426.0, -224.0, -2.1
    dm_z_bot = _terrain_min_z_m(-482.0, -306.0, -370.0, -140.0, dm_rot, (dm_cx, dm_cy), margin_m=1.25)
    # Main 2.5-story rectangular Romanesque block + concrete base + stone cornice
    _add_rotated_box_ft(mesh, -464.5, -303.5, -383.5, -143.5, dm_z_bot, 1.045, concrete_plinth, dm_rot, (dm_cx, dm_cy))
    _add_rotated_box_ft(mesh, -464.0, -303.0, -384.0, -144.0, 1.05, 8.795, buff_brick, dm_rot, (dm_cx, dm_cy))
    _add_rotated_box_ft(mesh, -464.6, -303.6, -383.4, -143.4, 8.55, 8.85, limestone, dm_rot, (dm_cx, dm_cy))
    _add_hipped_roof_ft(mesh, -465.8, -304.8, -382.2, -142.2, 8.855, 12.50, terracotta_roof, hip_y_ft=24.0, axis="Y", rot_deg=dm_rot, pivot=(dm_cx, dm_cy))
    # Signature bright white/gravel flat cruciform center monitor deck + 3 roof ventilator curbs (aerial_damian.png)
    _add_rotated_box_ft(mesh, -442.0, -278.0, -406.0, -170.0, 11.95, 12.60, gravel_roof, dm_rot, (dm_cx, dm_cy))
    _add_rotated_box_ft(mesh, -456.0, -240.0, -392.0, -206.0, 11.97, 12.57, gravel_roof, dm_rot, (dm_cx, dm_cy))
    for vy_dm in (-254.0, -224.0, -194.0):
        _add_rotated_box_ft(mesh, -427.0, vy_dm - 2.2, -421.0, vy_dm + 2.2, 12.605, 13.15, buff_brick, dm_rot, (dm_cx, dm_cy))
    # Lower hipped corner side-wings (West side flank bays, seated into main block with zero coplanar wall)
    for wy0, wy1 in ((-302.0, -276.0), (-172.0, -146.0)):
        _add_rotated_box_ft(mesh, -478.0, wy0, -463.2, wy1, dm_z_bot + 0.02, 4.395, buff_brick, dm_rot, (dm_cx, dm_cy))
        _add_hipped_roof_ft(mesh, -479.2, wy0 - 1.0, -463.2, wy1 + 1.0, 4.40, 6.20, terracotta_roof, hip_y_ft=8.0, axis="Y", rot_deg=dm_rot, pivot=(dm_cx, dm_cy))
    # Central West Gabled Pavilion with monumental arched 2nd-floor window & recessed entry (aerial_damian.png)
    _add_rotated_box_ft(mesh, -471.0, -242.0, -463.5, -206.0, dm_z_bot, 9.10, buff_brick, dm_rot, (dm_cx, dm_cy))
    _add_hipped_roof_ft(mesh, -472.2, -243.0, -463.0, -205.0, 9.10, 11.95, terracotta_roof, hip_x_ft=0.0, axis="X", rot_deg=dm_rot, pivot=(dm_cx, dm_cy))
    _add_rotated_box_ft(mesh, -471.5, -231.5, -470.5, -216.5, 0.30, 3.60, window_dark, dm_rot, (dm_cx, dm_cy))
    _add_rotated_box_ft(mesh, -471.5, -230.5, -470.5, -217.5, 4.65, 8.10, window_dark, dm_rot, (dm_cx, dm_cy))
    # East Entry Pavilion facing straight down Central Quad Axis (Y=-197 ft)
    _add_rotated_box_ft(mesh, -384.5, -220.0, -372.5, -170.0, dm_z_bot, 9.40, buff_brick, dm_rot, (dm_cx, dm_cy))
    _add_hipped_roof_ft(mesh, -385.5, -221.2, -371.5, -168.8, 9.40, 12.10, terracotta_roof, hip_x_ft=0.0, axis="X", rot_deg=dm_rot, pivot=(dm_cx, dm_cy))
    _add_rotated_box_ft(mesh, -372.8, -203.0, -371.9, -187.0, 0.30, 3.80, window_dark, dm_rot, (dm_cx, dm_cy))
    _add_rotated_box_ft(mesh, -372.8, -201.5, -371.9, -188.5, 4.80, 8.30, window_dark, dm_rot, (dm_cx, dm_cy))
    # Flanking Romanesque 5-bay arched upper windows on East & West facades (aerial_damian.png & Photo 135101)
    for fa, fb in (
        ((-384.0, -296.0), (-384.0, -224.0)),
        ((-384.0, -168.0), (-384.0, -148.0)),
        ((-464.0, -204.0), (-464.0, -168.0)),
        ((-464.0, -278.0), (-464.0, -244.0)),
    ):
        pa = _rot_pt(*fa, dm_cx, dm_cy, dm_rot)
        pb = _rot_pt(*fb, dm_cx, dm_cy, dm_rot)
        n_arches = 5 if math.hypot(fb[0] - fa[0], fb[1] - fa[1]) > 50.0 else 3
        _add_facade_windows_ft(mesh, pa, pb, [5.00], n_arches, 3.6, 2.35, window_dark, limestone, margin_ft=4.0, arched_top=True)
        _add_facade_windows_ft(mesh, pa, pb, [1.55], n_arches, 3.4, 1.55, window_dark, limestone, margin_ft=4.0)

    # --- 4) Aquinas Hall (formerly Major Seminary, immediately East of Library, Pre-1970) ---
    # Verified against Photos 131208, 131403 & Sheet 02-A2:
    # 3-story 166x51 ft buff-brick bar on concrete plinth + limestone water table,
    # twin projecting front-gabled South bays, 3-bay Romanesque arched stone-balustraded entry loggia,
    # arched 3rd-floor windows, crisp 3-story window rhythm, West steps & dark-slate north annex.
    aq_z_bot = _terrain_min_z_m(154.0, -48.0, 323.0, 56.0, margin_m=1.25)
    add_box_m(mesh, m_ft(155.0), m_ft(-41.5), aq_z_bot, m_ft(322.0), m_ft(10.5), 0.995, concrete_plinth)
    add_box_m(mesh, m_ft(154.7), m_ft(-41.8), 1.00, m_ft(322.3), m_ft(10.8), 1.235, limestone)
    add_box_m(mesh, m_ft(155.5), m_ft(-41.0), 1.24, m_ft(321.5), m_ft(10.0), 10.445, buff_brick)
    # Limestone floor stringcourses & cornice under terracotta hipped roof (Photo 131208)
    for z_sc in (4.15, 7.25, 10.22):
        add_box_m(mesh, m_ft(155.1), m_ft(-41.4), z_sc, m_ft(321.9), m_ft(10.4), z_sc + 0.18, limestone)
    _add_hipped_roof_ft(mesh, 154.0, -42.5, 323.0, 11.5, 10.45, 14.50, terracotta_roof, hip_x_ft=22.0, axis="X")
    # Twin projecting front-gabled pavilions on South Quad facade (Photo 131208)
    for gx0, gx1 in ((166.0, 198.0), (254.0, 292.0)):
        add_box_m(mesh, m_ft(gx0), m_ft(-43.0), aq_z_bot + 0.02, m_ft(gx1), m_ft(-40.5), 10.545, buff_brick)
        _add_hipped_roof_ft(mesh, gx0 - 1.0, -43.8, gx1 + 1.0, -34.0, 10.55, 13.85, terracotta_roof, hip_y_ft=0.0, axis="Y")
        # 3rd-story round-arched windows in projecting gables (Photo 131208)
        _add_facade_windows_ft(mesh, (gx0, -43.0), (gx1, -43.0), [7.65], 3, 4.2, 2.00, window_dark, limestone, margin_ft=4.0, arched_top=True)
        _add_facade_windows_ft(mesh, (gx0, -43.0), (gx1, -43.0), [4.55], 3, 4.2, 1.95, window_dark, limestone, margin_ft=4.0)
    # Iconic 3-Bay Romanesque Arched Stone-Balustraded South Entry Loggia (Photo 131208 right)
    add_box_m(mesh, m_ft(254.0), m_ft(-49.5), aq_z_bot + 0.03, m_ft(292.0), m_ft(-42.5), 0.395, walk_paving)
    _add_facade_arcade_ft(
        mesh, (254.0, -49.5), (292.0, -49.5), 0.40, 3.845, 3, 7.0,
        buff_brick, window_dark, limestone, pier_w_ft=2.2, arch_frac=0.80,
    )
    add_box_m(mesh, m_ft(253.6), m_ft(-49.9), 3.85, m_ft(292.4), m_ft(-42.5), 4.145, limestone)
    add_box_m(mesh, m_ft(254.2), m_ft(-49.3), 4.15, m_ft(291.8), m_ft(-48.6), 4.78, limestone)
    # Regular 3-story punched window bays across South, West & East facades
    _add_facade_windows_ft(mesh, (198.0, -41.0), (254.0, -41.0), [1.75, 4.65, 7.65], 5, 4.0, 1.85, window_dark, limestone, margin_ft=4.0)
    _add_facade_windows_ft(mesh, (292.0, -41.0), (321.5, -41.0), [1.75, 4.65, 7.65], 3, 3.8, 1.85, window_dark, limestone, margin_ft=3.5)
    _add_facade_windows_ft(mesh, (155.5, 10.0), (155.5, -41.0), [1.75, 4.65, 7.65], 4, 4.0, 1.85, window_dark, limestone, margin_ft=5.0)
    _add_facade_windows_ft(mesh, (321.5, -41.0), (321.5, 10.0), [1.75, 4.65, 7.65], 4, 4.0, 1.85, window_dark, limestone, margin_ft=5.0)
    # West lawn steps into Aquinas Hall (Sheet 02-A2 right margin)
    add_box_m(mesh, m_ft(148.0), m_ft(-30.0), -0.60, m_ft(155.45), m_ft(-8.0), 0.35, walk_paving)
    # Modern low dark-slate north rear service annex tucked deeply behind Aquinas Hall along bluff
    aq_rear = [(175.0, 10.08), (298.0, 10.08), (298.0, 32.0), (192.0, 54.0), (175.0, 54.0)]
    aq_rear_bot = _terrain_min_z_m(174.0, 9.0, 300.0, 56.0, margin_m=1.40)
    add_extruded_polygon_ft(mesh, aq_rear, aq_rear_bot, 4.795, buff_brick, buff_brick)
    add_extruded_polygon_ft(mesh, aq_rear, 4.80, 5.45, slate_roof, slate_roof)

    # --- 5) Mount Angel Abbey Church, 110-ft Tower of the Visitation & Grand Monastery ---
    # Verified against calibrated aerial_bell_tower_3x.png & aerial_church_grid.png (< 1 px fit):
    # Centered dead-on Central Quad Axis Y = -199.0 ft; X = [+226..+490], Y = [-356..-38].
    ch_z_bot = -1.40

    # Grand 3-Story Monastery N-S Spine (318 ft long: X=416..456, Y=-356..-38)
    add_box_m(mesh, m_ft(416.0), m_ft(-356.0), ch_z_bot, m_ft(456.0), m_ft(-38.0), 11.20, buff_brick)
    for z_sc in (3.80, 7.50, 10.98):
        add_box_m(mesh, m_ft(415.6), m_ft(-356.4), z_sc, m_ft(456.4), m_ft(-37.6), z_sc + 0.18, limestone)
    _add_hipped_roof_ft(mesh, 414.5, -357.5, 457.5, -36.5, 11.20, 15.30, terracotta_roof, hip_y_ft=20.0, axis="Y")

    # Twin Symmetrical Projecting Gabled Pavilions & Arched Entry Porches on Monastery West Facade (aerial_church_grid.png)
    for py0, py1 in ((-126.0, -100.0), (-298.0, -272.0)):
        ym = 0.5 * (py0 + py1)
        add_box_m(mesh, m_ft(411.5), m_ft(py0), ch_z_bot, m_ft(416.5), m_ft(py1), 11.35, buff_brick)
        _add_hipped_roof_ft(mesh, 410.5, py0 - 1.0, 422.0, py1 + 1.0, 11.35, 14.30, terracotta_roof, hip_x_ft=0.0, axis="X")
        # Small terracotta-roofed arched entry porch at ground level
        add_box_m(mesh, m_ft(405.5), m_ft(ym - 6.0), ch_z_bot, m_ft(412.0), m_ft(ym + 6.0), 3.65, buff_brick)
        _add_hipped_roof_ft(mesh, 404.8, ym - 6.8, 412.5, ym + 6.8, 3.65, 5.10, terracotta_roof, hip_x_ft=0.0, axis="X")
        add_box_m(mesh, m_ft(405.0), m_ft(ym - 3.2), 0.30, m_ft(406.0), m_ft(ym + 3.2), 2.95, window_dark)
        _add_facade_windows_ft(mesh, (411.5, py1), (411.5, py0), [4.50, 8.10], 2, 4.2, 2.00, window_dark, limestone, margin_ft=4.0)

    # Regular 3-story punched Romanesque window rhythms on Monastery West Spine flanking Church
    _add_facade_windows_ft(mesh, (416.0, -84.0), (416.0, -166.0), [1.35, 4.65, 8.15], 7, 3.8, 1.90, window_dark, limestone, margin_ft=4.5)
    _add_facade_windows_ft(mesh, (416.0, -234.0), (416.0, -314.0), [1.35, 4.65, 8.15], 7, 3.8, 1.90, window_dark, limestone, margin_ft=4.5)

    # North West-Projecting Monastery Wing (X=370..416.5, Y=-82..-38.08) with West gable & windows (zero coplanar seams)
    add_box_m(mesh, m_ft(370.0), m_ft(-82.0), ch_z_bot + 0.02, m_ft(416.5), m_ft(-38.08), 11.19, buff_brick)
    _add_hipped_roof_ft(mesh, 368.5, -83.5, 418.0, -36.58, 11.195, 15.28, terracotta_roof, hip_x_ft=18.0, axis="X")
    _add_hipped_roof_ft(mesh, 369.0, -76.0, 382.0, -44.0, 11.205, 14.30, terracotta_roof, hip_x_ft=0.0, axis="X")
    _add_facade_windows_ft(mesh, (370.0, -38.08), (370.0, -82.0), [1.35, 4.65, 8.15], 3, 4.2, 1.95, window_dark, limestone, margin_ft=5.0)
    # North-East Monastery Service Deck / Terrace Return (X=456.06..490, Y=-80..-38.08)
    add_box_m(mesh, m_ft(455.5), m_ft(-80.0), ch_z_bot + 0.02, m_ft(490.0), m_ft(-38.08), 6.195, buff_brick)
    add_box_m(mesh, m_ft(457.5), m_ft(-78.5), 6.20, m_ft(488.5), m_ft(-39.5), 6.45, gravel_roof)

    # South West-Projecting Monastery Wing (X=372..416.5, Y=-355.92..-314) with West gable, porch & windows
    add_box_m(mesh, m_ft(372.0), m_ft(-355.92), ch_z_bot + 0.02, m_ft(416.5), m_ft(-314.0), 11.19, buff_brick)
    _add_hipped_roof_ft(mesh, 370.5, -357.42, 418.0, -312.5, 11.195, 15.28, terracotta_roof, hip_x_ft=18.0, axis="X")
    _add_hipped_roof_ft(mesh, 371.0, -350.0, 384.0, -320.0, 11.205, 14.30, terracotta_roof, hip_x_ft=0.0, axis="X")
    _add_facade_windows_ft(mesh, (372.0, -314.0), (372.0, -355.92), [1.35, 4.65, 8.15], 3, 4.2, 1.95, window_dark, limestone, margin_ft=5.0)
    add_box_m(mesh, m_ft(366.0), m_ft(-341.0), ch_z_bot + 0.03, m_ft(372.5), m_ft(-329.0), 3.645, buff_brick)
    _add_hipped_roof_ft(mesh, 365.2, -341.8, 373.0, -328.2, 3.65, 5.05, terracotta_roof, hip_x_ft=0.0, axis="X")
    add_box_m(mesh, m_ft(365.5), m_ft(-338.2), 0.30, m_ft(366.5), m_ft(-331.8), 2.95, window_dark)

    # East Choir / Apse Wing projecting East behind Church Nave (X=455.5..472, Y=-220..-180)
    add_box_m(mesh, m_ft(455.5), m_ft(-220.0), ch_z_bot + 0.02, m_ft(472.0), m_ft(-180.0), 9.995, buff_brick)
    _add_hipped_roof_ft(mesh, 455.0, -221.0, 473.0, -179.0, 10.00, 12.80, terracotta_roof, hip_x_ft=6.0, axis="X")

    # Abbey Church Nave (X=252..436, Y=-217..-181, centered dead-on Y=-199 ft)
    add_box_m(mesh, m_ft(252.0), m_ft(-217.0), ch_z_bot, m_ft(436.0), m_ft(-181.0), 13.595, buff_brick)
    _add_hipped_roof_ft(mesh, 250.5, -218.5, 437.5, -179.5, 13.60, 18.60, terracotta_roof, hip_x_ft=0.0, axis="X")
    # Monumental West Rose Window / Romanesque Arched Tracery Relief on Church Nave Gable (aerial_bell_tower_3x.png)
    add_box_m(mesh, m_ft(251.3), m_ft(-206.2), 6.20, m_ft(252.1), m_ft(-191.8), 12.595, limestone)
    add_box_m(mesh, m_ft(251.32), m_ft(-204.2), 12.60, m_ft(252.1), m_ft(-193.8), 13.445, limestone)
    add_box_m(mesh, m_ft(251.34), m_ft(-201.8), 13.45, m_ft(252.1), m_ft(-196.2), 13.95, limestone)
    add_box_m(mesh, m_ft(251.0), m_ft(-204.8), 6.50, m_ft(251.6), m_ft(-193.2), 12.395, window_dark)
    add_box_m(mesh, m_ft(251.02), m_ft(-202.8), 12.40, m_ft(251.6), m_ft(-195.2), 13.30, window_dark)
    # Stone vertical lancet mullions & central rose wheel bar inside window niche
    for my_r in (-201.8, -199.0, -196.2):
        add_box_m(mesh, m_ft(250.85), m_ft(my_r - 0.32), 6.52, m_ft(251.25), m_ft(my_r + 0.32), 13.10, limestone)
    add_box_m(mesh, m_ft(250.82), m_ft(-204.6), 9.65, m_ft(251.22), m_ft(-193.4), 9.95, limestone)
    # Small gable apex liturgical cross on West Nave gable
    add_box_m(mesh, m_ft(250.7), m_ft(-199.3), 18.55, m_ft(251.3), m_ft(-198.7), 19.85, copper_roof)
    add_box_m(mesh, m_ft(250.72), m_ft(-200.4), 19.30, m_ft(251.28), m_ft(-197.6), 19.50, copper_roof)

    # Symmetrical Low Side Aisles flanking Church Nave with mono-pitch sloping terracotta roofs (X=252.12..416)
    add_box_m(mesh, m_ft(252.12), m_ft(-181.0), ch_z_bot + 0.02, m_ft(416.5), m_ft(-166.0), 7.145, buff_brick)
    _add_shed_roof_ft(mesh, 251.0, -181.5, 417.0, -165.0, 7.15, 9.65, "N", terracotta_roof)
    add_box_m(mesh, m_ft(252.12), m_ft(-232.0), ch_z_bot + 0.02, m_ft(416.5), m_ft(-217.0), 7.145, buff_brick)
    _add_shed_roof_ft(mesh, 251.0, -233.0, 417.0, -216.5, 7.15, 9.65, "S", terracotta_roof)

    # North & South Transept Chapels (X=306..344; South Transept meets east face behind Bell Tower)
    add_box_m(mesh, m_ft(306.0), m_ft(-181.5), ch_z_bot + 0.03, m_ft(344.0), m_ft(-148.0), 10.795, buff_brick)
    _add_hipped_roof_ft(mesh, 305.0, -182.0, 345.0, -147.0, 10.80, 14.50, terracotta_roof, hip_y_ft=0.0, axis="Y")
    add_box_m(mesh, m_ft(306.0), m_ft(-246.0), ch_z_bot + 0.03, m_ft(344.0), m_ft(-216.5), 10.795, buff_brick)
    _add_hipped_roof_ft(mesh, 305.0, -247.0, 345.0, -216.0, 10.80, 14.50, terracotta_roof, hip_y_ft=0.0, axis="Y")

    # Flat-Roofed Tower Elevator & Narthex Vestibule Link (between South Side Aisle & Bell Tower, aerial_bell_tower_3x.png)
    add_box_m(mesh, m_ft(252.18), m_ft(-237.0), ch_z_bot + 0.04, m_ft(274.0), m_ft(-224.0), 6.945, buff_brick)
    add_box_m(mesh, m_ft(251.7), m_ft(-237.3), 6.95, m_ft(274.3), m_ft(-223.7), 7.345, limestone)
    add_box_m(mesh, m_ft(253.0), m_ft(-236.0), 7.35, m_ft(273.0), m_ft(-225.0), 7.42, gravel_roof)

    # --- Iconic 110-ft (33.53 m) Abbey Bell Tower ("Tower of the Visitation", Soderstrom 2007) ---
    # Exact calibrated aerial footprint: X = [252.0..268.0], Y = [-253.0..-237.0] (16 x 16 ft square shaft),
    # positioned 20 ft South of Nave wall (-217 ft) right behind South Portico outer bays,
    # leaving the southernmost South Portico bay (-260..-253 ft) extending past the tower!
    bt_x0, bt_x1 = 252.0, 268.0
    bt_y0, bt_y1 = -253.0, -237.0
    bt_xm, bt_ym = 0.5 * (bt_x0 + bt_x1), 0.5 * (bt_y0 + bt_y1)
    # 1. Grounded masonry plinth base + projecting limestone belt course right above South Portico roof
    add_box_m(mesh, m_ft(bt_x0 - 0.3), m_ft(bt_y0 - 0.3), ch_z_bot, m_ft(bt_x1 + 0.3), m_ft(bt_y1 + 0.3), 5.545, buff_brick)
    add_box_m(mesh, m_ft(bt_x0 - 0.65), m_ft(bt_y0 - 0.65), 5.55, m_ft(bt_x1 + 0.65), m_ft(bt_y1 + 0.65), 5.895, limestone)
    # 2. Main 16x16 ft brick shaft (5.90..24.445 m) with subtle projecting corner pilasters & recessed vertical panels
    add_box_m(mesh, m_ft(bt_x0), m_ft(bt_y0), 5.90, m_ft(bt_x1), m_ft(bt_y1), 24.445, buff_brick)
    for px0, px1 in ((bt_x0 - 0.25, bt_x0 + 2.5), (bt_x1 - 2.5, bt_x1 + 0.25)):
        for py0, py1 in ((bt_y0 - 0.25, bt_y0 + 2.5), (bt_y1 - 2.5, bt_y1 + 0.25)):
            add_box_m(mesh, m_ft(px0), m_ft(py0), 5.92, m_ft(px1), m_ft(py1), 24.42, buff_brick)
    # Vertical recessed shaft shadow channels (3 slim flutes per face)
    for off_c in (-3.2, 0.0, 3.2):
        add_box_m(mesh, m_ft(bt_x0 - 0.14), m_ft(bt_ym + off_c - 0.8), 6.40, m_ft(bt_x0 + 0.10), m_ft(bt_ym + off_c + 0.8), 20.60, buff_brick_dark)
        add_box_m(mesh, m_ft(bt_x1 - 0.10), m_ft(bt_ym + off_c - 0.8), 6.40, m_ft(bt_x1 + 0.14), m_ft(bt_ym + off_c + 0.8), 20.60, buff_brick_dark)
        add_box_m(mesh, m_ft(bt_xm + off_c - 0.8), m_ft(bt_y0 - 0.14), 6.40, m_ft(bt_xm + off_c + 0.8), m_ft(bt_y0 + 0.10), 20.60, buff_brick_dark)
        add_box_m(mesh, m_ft(bt_xm + off_c - 0.8), m_ft(bt_y1 - 0.10), 6.40, m_ft(bt_xm + off_c + 0.8), m_ft(bt_y1 + 0.14), 20.60, buff_brick_dark)
    # 3. Recessed Triple-Window Tier below upper cornice (z = 21.04..23.54 m, aerial_bell_tower_3x.png)
    add_box_m(mesh, m_ft(bt_x0 - 0.38), m_ft(bt_y0 - 0.38), 20.82, m_ft(bt_x1 + 0.38), m_ft(bt_y1 + 0.38), 21.035, limestone)
    add_box_m(mesh, m_ft(bt_x0 - 0.38), m_ft(bt_y0 - 0.38), 23.55, m_ft(bt_x1 + 0.38), m_ft(bt_y1 + 0.38), 23.75, limestone)
    for off_w in (-3.3, 0.0, 3.3):
        add_box_m(mesh, m_ft(bt_x0 - 0.20), m_ft(bt_ym + off_w - 0.95), 21.045, m_ft(bt_x0 + 0.08), m_ft(bt_ym + off_w + 0.95), 23.52, window_dark)
        add_box_m(mesh, m_ft(bt_x1 - 0.08), m_ft(bt_ym + off_w - 0.95), 21.045, m_ft(bt_x1 + 0.20), m_ft(bt_ym + off_w + 0.95), 23.52, window_dark)
        add_box_m(mesh, m_ft(bt_xm + off_w - 0.95), m_ft(bt_y0 - 0.20), 21.045, m_ft(bt_xm + off_w + 0.95), m_ft(bt_y0 + 0.08), 23.52, window_dark)
        add_box_m(mesh, m_ft(bt_xm + off_w - 0.95), m_ft(bt_y1 - 0.08), 21.045, m_ft(bt_xm + off_w + 0.95), m_ft(bt_y1 + 0.20), 23.52, window_dark)
    # 4. Prominent Projecting Limestone Belfry Stringcourse & Balcony Cornice (z = 24.45..25.40 m)
    add_box_m(mesh, m_ft(bt_x0 - 0.45), m_ft(bt_y0 - 0.45), 24.45, m_ft(bt_x1 + 0.45), m_ft(bt_y1 + 0.45), 24.845, limestone)
    add_box_m(mesh, m_ft(bt_x0 - 0.90), m_ft(bt_y0 - 0.90), 24.85, m_ft(bt_x1 + 0.90), m_ft(bt_y1 + 0.90), 25.395, limestone)
    # 5. Open Romanesque Paired Arched Belfry (z = 25.40..29.85 m, piers cleanly stopped below spandrel lintel!)
    for px0, px1 in ((bt_x0, bt_x0 + 2.8), (bt_x1 - 2.8, bt_x1)):
        for py0, py1 in ((bt_y0, bt_y0 + 2.8), (bt_y1 - 2.8, bt_y1)):
            add_box_m(mesh, m_ft(px0), m_ft(py0), 25.40, m_ft(px1), m_ft(py1), 29.145, buff_brick)
    add_box_m(mesh, m_ft(bt_x0), m_ft(bt_ym - 0.85), 25.40, m_ft(bt_x0 + 2.0), m_ft(bt_ym + 0.85), 29.145, buff_brick)
    add_box_m(mesh, m_ft(bt_x1 - 2.0), m_ft(bt_ym - 0.85), 25.40, m_ft(bt_x1), m_ft(bt_ym + 0.85), 29.145, buff_brick)
    add_box_m(mesh, m_ft(bt_xm - 0.85), m_ft(bt_y0), 25.40, m_ft(bt_xm + 0.85), m_ft(bt_y0 + 2.0), 29.145, buff_brick)
    add_box_m(mesh, m_ft(bt_xm - 0.85), m_ft(bt_y1 - 2.0), 25.40, m_ft(bt_xm + 0.85), m_ft(bt_y1), 29.145, buff_brick)
    # Stepped arch spandrel lintels framing paired belfry arches
    add_box_m(mesh, m_ft(bt_x0), m_ft(bt_y0), 29.15, m_ft(bt_x1), m_ft(bt_y1), 29.845, buff_brick)
    # Recessed dark inner belfry shaft + hanging bronze bell silhouette centered inside open belfry
    add_box_m(mesh, m_ft(bt_x0 + 3.2), m_ft(bt_y0 + 3.2), 25.40, m_ft(bt_x1 - 3.2), m_ft(bt_y1 - 3.2), 29.14, window_dark)
    add_cylinder_ft(mesh, (bt_xm, bt_ym), 2.1, 26.50, 28.40, copper_roof, sides=12)
    # 6. Belfry Attic Wall (29.85..30.345 m), Limestone Eave Cornice (30.35..30.645 m) & 110-ft Pyramidal Terracotta Roof
    add_box_m(mesh, m_ft(bt_x0 - 0.25), m_ft(bt_y0 - 0.25), 29.85, m_ft(bt_x1 + 0.25), m_ft(bt_y1 + 0.25), 30.345, buff_brick)
    add_box_m(mesh, m_ft(bt_x0 - 0.65), m_ft(bt_y0 - 0.65), 30.35, m_ft(bt_x1 + 0.65), m_ft(bt_y1 + 0.65), 30.645, limestone)
    _add_pyramidal_roof_ft(mesh, bt_x0 - 0.80, bt_y0 - 0.80, bt_x1 + 0.80, bt_y1 + 0.80, 30.65, 33.53, terracotta_roof)
    # Liturgical copper finial cross crowning the 110-ft Bell Tower apex
    add_box_m(mesh, m_ft(bt_xm - 0.25), m_ft(bt_ym - 0.25), 33.48, m_ft(bt_xm + 0.25), m_ft(bt_ym + 0.25), 34.70, copper_roof)
    add_box_m(mesh, m_ft(bt_xm - 0.22), m_ft(bt_ym - 1.05), 34.15, m_ft(bt_xm + 0.22), m_ft(bt_ym + 1.05), 34.35, copper_roof)

    # Wide 1-Story Romanesque Arcaded West Narthex & Cloister Porticos (X=226..252, Y=-260..-144)
    # Central Raised Triple-Arch Entry Vestibule with iconic limestone balustraded parapet (aerial_bell_tower_3x.png)
    add_box_m(mesh, m_ft(230.0), m_ft(-219.0), ch_z_bot, m_ft(252.0), m_ft(-179.0), 5.545, buff_brick)
    _add_facade_arcade_ft(
        mesh, (226.5, -179.0), (226.5, -219.0), 0.30, 5.545, 3, 5.5,
        buff_brick, window_dark, limestone, pier_w_ft=2.8, arch_frac=0.78,
    )
    add_box_m(mesh, m_ft(226.0), m_ft(-219.5), 5.55, m_ft(252.2), m_ft(-178.5), 5.845, limestone)
    add_box_m(mesh, m_ft(228.0), m_ft(-217.5), 5.85, m_ft(250.5), m_ft(-180.5), 5.95, gravel_roof)
    # Pierced pale limestone balustrade parapet crowning Triple-Arch Entry Vestibule
    add_wall_strip_ft(
        mesh, [(251.5, -218.8), (226.8, -218.8), (226.8, -179.2), (251.5, -179.2)],
        1.1, 5.85, 6.42, limestone,
    )
    # North Arcaded Portico Wing (5 Romanesque bays + sloping terracotta shed roof)
    add_box_m(mesh, m_ft(237.0), m_ft(-178.92), ch_z_bot + 0.02, m_ft(252.0), m_ft(-144.0), 4.245, buff_brick)
    _add_facade_arcade_ft(
        mesh, (233.6, -144.0), (233.6, -178.92), 0.30, 4.245, 5, 4.2,
        buff_brick, window_dark, limestone, pier_w_ft=1.6, arch_frac=0.76,
    )
    _add_shed_roof_ft(mesh, 232.6, -179.5, 252.5, -143.2, 4.25, 5.65, "W", terracotta_roof)
    # South Arcaded Portico Wing (6 Romanesque bays extending past Bell Tower to Y=-260 + sloping terracotta shed roof)
    add_box_m(mesh, m_ft(237.0), m_ft(-260.0), ch_z_bot + 0.02, m_ft(252.0), m_ft(-219.08), 4.245, buff_brick)
    _add_facade_arcade_ft(
        mesh, (233.6, -219.08), (233.6, -260.0), 0.30, 4.245, 6, 4.2,
        buff_brick, window_dark, limestone, pier_w_ft=1.6, arch_frac=0.76,
    )
    _add_shed_roof_ft(mesh, 232.6, -260.8, 252.5, -218.5, 4.25, 5.65, "W", terracotta_roof)

    # --- 6) Annunciation Hall (SW Quad Seminary Classrooms & Admin, Post-1970) ---
    # Verified against aerial_annunciation.png & Photo 135115:
    # Stepped flat-roofed buff-brick pavilions with bright pale-stone parapet copings,
    # vertical recessed window bays, arched masonry entry portal, and sawtooth roof skylight monitors.
    ann_cx, ann_cy, ann_rot = -250.0, -360.0, 1.8
    ann_z_bot = _terrain_min_z_m(-362.0, -405.0, -136.0, -315.0, ann_rot, (ann_cx, ann_cy), margin_m=1.25)
    # West larger 2-story pavilion (108 x 86 ft) with stepped roof clerestory deck
    _add_rotated_box_ft(mesh, -360.0, -402.0, -252.0, -316.0, ann_z_bot, 7.195, buff_brick, ann_rot, (ann_cx, ann_cy))
    _add_rotated_box_ft(mesh, -360.4, -402.4, -251.6, -315.6, 7.20, 7.46, limestone, ann_rot, (ann_cx, ann_cy))
    _add_rotated_box_ft(mesh, -358.2, -400.2, -253.8, -317.8, 7.465, 7.54, gravel_roof, ann_rot, (ann_cx, ann_cy))
    # Raised south half penthouse roof & sloped sawtooth skylight monitors (aerial_annunciation.png)
    _add_rotated_box_ft(mesh, -358.0, -400.0, -254.0, -358.0, 7.545, 8.195, buff_brick, ann_rot, (ann_cx, ann_cy))
    _add_rotated_box_ft(mesh, -358.4, -400.4, -253.6, -357.6, 8.20, 8.38, limestone, ann_rot, (ann_cx, ann_cy))
    _add_rotated_box_ft(mesh, -356.5, -398.5, -255.5, -359.5, 8.385, 8.45, gravel_roof, ann_rot, (ann_cx, ann_cy))
    for mx0, my0, mx1, my1, z_base_m in (
        (-346.0, -346.0, -318.0, -334.0, 7.545),
        (-302.0, -346.0, -274.0, -334.0, 7.545),
        (-342.0, -384.0, -304.0, -372.0, 8.455),
        (-290.0, -384.0, -264.0, -372.0, 8.455),
    ):
        _add_shed_roof_ft(mesh, mx0, my0, mx1, my1, z_base_m, z_base_m + 1.35, "S", skylight_acrylic, rot_deg=ann_rot, pivot=(ann_cx, ann_cy))
    # Link gallery between West & East pavilions with arched Quad entry portal (Photo 135115)
    _add_rotated_box_ft(mesh, -252.0, -396.0, -224.0, -338.0, ann_z_bot + 0.02, 6.195, buff_brick, ann_rot, (ann_cx, ann_cy))
    _add_rotated_box_ft(mesh, -252.4, -396.4, -223.6, -337.6, 6.20, 6.40, limestone, ann_rot, (ann_cx, ann_cy))
    _add_rotated_box_ft(mesh, -250.8, -394.8, -225.2, -339.2, 6.405, 6.46, gravel_roof, ann_rot, (ann_cx, ann_cy))
    # East stepped L-pavilion + roof skylight monitors (6 mm wing stagger avoids coplanar roof/wall overlap)
    for e_idx, (ex0, ey0, ex1, ey1) in enumerate(((-224.0, -386.0, -142.0, -350.0), (-172.0, -350.8, -138.0, -318.0))):
        edz = e_idx * 0.008
        _add_rotated_box_ft(mesh, ex0, ey0, ex1, ey1, ann_z_bot + 0.02 + edz, 6.795 - edz, buff_brick, ann_rot, (ann_cx, ann_cy))
        _add_rotated_box_ft(mesh, ex0 - 0.4, ey0 - 0.4, ex1 + 0.4, ey1 + 0.4, 6.80 - edz, 7.00 - edz, limestone, ann_rot, (ann_cx, ann_cy))
        _add_rotated_box_ft(mesh, ex0 + 1.4, ey0 + 1.4, ex1 - 1.4, ey1 - 1.4, 7.005 - edz, 7.06 - edz, gravel_roof, ann_rot, (ann_cx, ann_cy))
    _add_shed_roof_ft(mesh, -214.0, -374.0, -186.0, -362.0, 7.065, 8.15, "S", skylight_acrylic, rot_deg=ann_rot, pivot=(ann_cx, ann_cy))
    _add_shed_roof_ft(mesh, -166.0, -342.0, -144.0, -328.0, 7.065, 8.15, "S", skylight_acrylic, rot_deg=ann_rot, pivot=(ann_cx, ann_cy))
    # Articulated recessed window bays along North (Quad-facing) & East facades of Annunciation Hall
    for fa, fb, nb in (
        ((-252.0, -316.0), (-360.0, -316.0), 7),
        ((-224.0, -338.0), (-252.0, -338.0), 2),
        ((-138.0, -318.0), (-172.0, -318.0), 3),
        ((-142.0, -386.0), (-142.0, -350.0), 3),
    ):
        pa = _rot_pt(*fa, ann_cx, ann_cy, ann_rot)
        pb = _rot_pt(*fb, ann_cx, ann_cy, ann_rot)
        _add_facade_windows_ft(mesh, pa, pb, [1.20, 4.15], nb, 5.2, 2.05, window_dark, limestone, margin_ft=4.5)

    # --- 7) Saint Benedict Guesthouse & Retreat Center (SE Quad, Post-1970) ---
    # Exact surveyed footprint X=[+195..+354], Y=[-446..-391] + gabled entry portico & West arrival plaza
    sb_z_bot = _terrain_min_z_m(194.0, -448.0, 356.0, -390.0, margin_m=1.25)
    add_box_m(mesh, m_ft(194.6), m_ft(-445.9), sb_z_bot, m_ft(353.9), m_ft(-403.6), 0.895, concrete_plinth)
    add_box_m(mesh, m_ft(195.0), m_ft(-445.5), 0.90, m_ft(353.5), m_ft(-404.0), 8.195, buff_brick)
    add_box_m(mesh, m_ft(194.6), m_ft(-445.9), 4.35, m_ft(353.9), m_ft(-403.6), 4.55, limestone)
    add_box_m(mesh, m_ft(194.5), m_ft(-446.0), 8.00, m_ft(354.0), m_ft(-403.5), 8.24, limestone)
    _add_hipped_roof_ft(mesh, 193.5, -447.0, 355.0, -402.5, 8.245, 10.80, terracotta_roof, hip_x_ft=14.0, axis="X")
    # North projecting gabled entry lobby pavilion facing Quad
    add_box_m(mesh, m_ft(230.0), m_ft(-404.4), sb_z_bot + 0.02, m_ft(256.5), m_ft(-391.0), 6.195, buff_brick)
    _add_hipped_roof_ft(mesh, 229.0, -404.5, 257.5, -390.0, 6.20, 8.20, terracotta_roof, hip_y_ft=0.0, axis="Y")
    add_box_m(mesh, m_ft(237.0), m_ft(-391.4), 0.30, m_ft(249.5), m_ft(-390.6), 3.60, window_dark)
    _add_facade_windows_ft(mesh, (353.5, -404.0), (256.5, -404.0), [1.35, 4.95], 6, 4.4, 1.90, window_dark, limestone, margin_ft=5.0)
    _add_facade_windows_ft(mesh, (230.0, -404.0), (195.0, -404.0), [1.35, 4.95], 2, 4.4, 1.90, window_dark, limestone, margin_ft=4.5)
    # Terraced West arrival plaza flanking Retreat Center
    add_extruded_polygon_ft(
        mesh,
        [(138.0, -408.0), (194.5, -408.0), (194.5, -444.0), (138.0, -444.0)],
        -0.60, 0.34, walk_paving, walk_edge,
    )

    # --- 8) Abbey Press Building (Far NW Bluff Context, Pre-1970) ---
    # Surveyed bar grounded deeply into NW hillside (extends to full OSIP NW wing in broad_lidar mode)
    ap_x0 = -606.0 if extend_abbey_press else -554.0
    ap_bays = 12 if extend_abbey_press else 9
    ap_z_bot = _terrain_min_z_m(ap_x0 - 1.0, 5.5, -395.5, 64.0, margin_m=1.40)
    add_box_m(mesh, m_ft(ap_x0 - 0.4), m_ft(6.1), ap_z_bot, m_ft(-396.1), m_ft(63.4), 0.545, concrete_plinth)
    add_box_m(mesh, m_ft(ap_x0), m_ft(6.5), 0.55, m_ft(-396.5), m_ft(63.0), 4.645, buff_brick)
    add_box_m(mesh, m_ft(ap_x0 - 0.5), m_ft(6.0), 4.45, m_ft(-396.0), m_ft(63.5), 4.68, limestone)
    _add_hipped_roof_ft(mesh, ap_x0 - 1.5, 5.0, -395.0, 64.5, 4.685, 7.80, terracotta_roof, hip_x_ft=12.0, axis="X")
    _add_facade_windows_ft(mesh, (ap_x0, 6.5), (-396.5, 6.5), [1.45], ap_bays, 5.2, 2.05, window_dark, limestone, margin_ft=7.0)
    _add_facade_windows_ft(mesh, (-396.5, 6.5), (-396.5, 63.0), [1.45], 4, 4.8, 2.05, window_dark, limestone, margin_ft=6.0)
