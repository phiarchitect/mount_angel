"""
Shared 3D geometry primitives, ear-clipping concave polygon triangulation,
extruded architectural elements, and Alvar Aalto material palette for
IngeTrazo 0.6.0 (`mount_angel_library.igz`).

Coordinate System (Metres, Z-Up):
  - Origin (0, 0, 0): Working Point #4 on Level 3 Finished Floor
  - +X = East, +Y = North (Grid Line 6 along Y = 0), +Z = Upward
"""

from __future__ import annotations

import math

FT_TO_M = 0.3048


def m_ft(val_ft: float) -> float:
    """Convert decimal feet to metres."""
    return float(val_ft) * FT_TO_M


def xy_m(pt_ft: tuple[float, float]) -> tuple[float, float]:
    """Convert 2D (X_ft, Y_ft) to (X_m, Y_m)."""
    return (pt_ft[0] * FT_TO_M, pt_ft[1] * FT_TO_M)


# =============================================================================
# ALVAR AALTO MATERIAL PALETTE (MOUNT ANGEL ABBEY LIBRARY, 1970)
# =============================================================================

MATERIALS: dict[str, dict] = {
    # Exterior Masonry & Concrete
    "buff_brick": {"color": (0.80, 0.68, 0.50), "roughness": 0.84, "metallic": 0.04},
    "buff_brick_dark": {"color": (0.70, 0.57, 0.40), "roughness": 0.88, "metallic": 0.05},
    "concrete": {"color": (0.66, 0.65, 0.61), "roughness": 0.86, "metallic": 0.05},
    "concrete_dark": {"color": (0.50, 0.50, 0.48), "roughness": 0.90, "metallic": 0.05},
    "plaza_paving": {"color": (0.75, 0.72, 0.66), "roughness": 0.82, "metallic": 0.04},
    "hill_grass": {"color": (0.37, 0.49, 0.31), "roughness": 0.94, "metallic": 0.02},
    "hill_earth": {"color": (0.43, 0.38, 0.31), "roughness": 0.95, "metallic": 0.02},

    # Interior Plaster, Structure & Flooring
    "white_plaster": {"color": (0.95, 0.94, 0.91), "roughness": 0.72, "metallic": 0.02},
    "white_brick": {"color": (0.91, 0.90, 0.87), "roughness": 0.80, "metallic": 0.02},
    "concrete_fluted": {"color": (0.83, 0.82, 0.79), "roughness": 0.84, "metallic": 0.03},
    "white_soffit": {"color": (0.92, 0.91, 0.88), "roughness": 0.75, "metallic": 0.02},
    "white_column": {"color": (0.93, 0.92, 0.89), "roughness": 0.58, "metallic": 0.06},
    "steel_pier": {"color": (0.22, 0.23, 0.25), "roughness": 0.46, "metallic": 0.72},
    "structural_steel": {"color": (0.24, 0.34, 0.46), "roughness": 0.42, "metallic": 0.80},
    "floor_oatmeal": {"color": (0.71, 0.67, 0.60), "roughness": 0.80, "metallic": 0.03},
    "floor_lobby": {"color": (0.62, 0.58, 0.53), "roughness": 0.76, "metallic": 0.04},
    "floor_lobby_tile": {"color": (0.30, 0.25, 0.22), "roughness": 0.62, "metallic": 0.06},
    "floor_lower": {"color": (0.66, 0.64, 0.59), "roughness": 0.82, "metallic": 0.03},
    "carpet_blue": {"color": (0.38, 0.46, 0.54), "roughness": 0.90, "metallic": 0.02},
    "stack_canopy_grey": {"color": (0.41, 0.44, 0.45), "roughness": 0.62, "metallic": 0.18},
    "steel_shelf_olive": {"color": (0.56, 0.56, 0.50), "roughness": 0.48, "metallic": 0.24},
    "steel_upright_dark": {"color": (0.18, 0.19, 0.21), "roughness": 0.44, "metallic": 0.48},
    "stack_label_white": {"color": (0.95, 0.95, 0.92), "roughness": 0.38, "metallic": 0.02},

    # Aalto Birch, Hemlock, Black Linoleum, Dark Bronze & White Enamel Millwork
    "birch_wood": {"color": (0.82, 0.63, 0.40), "roughness": 0.54, "metallic": 0.05},
    "hemlock_slat": {"color": (0.75, 0.55, 0.33), "roughness": 0.58, "metallic": 0.05},
    "louver_wood": {"color": (0.67, 0.47, 0.28), "roughness": 0.64, "metallic": 0.06},
    "black_linoleum": {"color": (0.14, 0.15, 0.17), "roughness": 0.48, "metallic": 0.08},
    "aalto_bronze": {"color": (0.55, 0.43, 0.25), "roughness": 0.28, "metallic": 0.88},
    "brass": {"color": (0.82, 0.66, 0.31), "roughness": 0.28, "metallic": 0.86},
    "railing_bronze": {"color": (0.20, 0.19, 0.18), "roughness": 0.36, "metallic": 0.78},
    "lamp_shade": {"color": (0.98, 0.96, 0.90), "roughness": 0.30, "metallic": 0.12},
    "lamp_white": {"color": (0.97, 0.97, 0.95), "roughness": 0.24, "metallic": 0.10, "furniture": True},
    "lamp_glow": {"color": (1.00, 0.95, 0.82), "emissive": True},

    # Roof & Skylights
    "copper_roof": {"color": (0.45, 0.32, 0.23), "roughness": 0.42, "metallic": 0.76},
    "copper_patina": {"color": (0.37, 0.47, 0.41), "roughness": 0.50, "metallic": 0.62},
    "builtup_roof": {"color": (0.76, 0.48, 0.38), "roughness": 0.85, "metallic": 0.04},
    "auditorium_roof": {"color": (0.33, 0.35, 0.38), "roughness": 0.82, "metallic": 0.06},
    "mullion_bronze": {"color": (0.28, 0.26, 0.24), "roughness": 0.42, "metallic": 0.74},
    "mullion_alum": {"color": (0.78, 0.80, 0.82), "roughness": 0.34, "metallic": 0.80},
    "glass_clear": {"color": (0.56, 0.77, 0.88), "opacity": 0.30, "roughness": 0.12, "metallic": 0.12},
    "glass_skylight": {"color": (0.78, 0.91, 0.98), "opacity": 0.42, "roughness": 0.16, "metallic": 0.10},

    # Book Collection Accents
    "book_terracotta": {"color": (0.66, 0.31, 0.25), "roughness": 0.78, "metallic": 0.02},
    "book_slate": {"color": (0.27, 0.36, 0.46), "roughness": 0.78, "metallic": 0.02},
    "book_ochre": {"color": (0.72, 0.56, 0.28), "roughness": 0.78, "metallic": 0.02},
    "book_sage": {"color": (0.38, 0.48, 0.39), "roughness": 0.78, "metallic": 0.02},

    # Constructive Regulating Lines
    "reg_cyan": {"color": (0.10, 0.85, 0.98), "emissive": True},
    "reg_amber": {"color": (0.98, 0.62, 0.16), "emissive": True},
    "reg_purple": {"color": (0.74, 0.44, 0.98), "emissive": True},
}


def as_concrete(mat: dict) -> dict:
    """Return a copy of material attributes tagged as primary cast-in-place concrete structure."""
    return {**mat, "concrete_struct": True}


def as_steel(mat: dict) -> dict:
    """Return a copy of material attributes tagged as primary ASTM A36 structural steel."""
    return {**mat, "steel_struct": True}



# =============================================================================
# LOW-LEVEL INGETRAZO MESH HELPERS
# =============================================================================

def create_scene_group(scene, name: str):
    """Create a named IngeTrazo Group with an empty Mesh and append to scene.groups."""
    from core.group import Group
    from core.mesh import Mesh

    mesh = Mesh()
    mesh._web_instances = {}
    grp = Group(name=name, mesh=mesh)
    scene.groups.append(grp)
    return grp


def mark_web_instance(
    mesh,
    start_face_idx: int,
    comp_id: str,
    tx_m: float,
    ty_m: float,
    tz_m: float,
    rot_rad: float = 0.0,
    sx: float = 1.0,
    sy: float = 1.0,
    sz: float = 1.0,
    color_rgb: tuple[float, float, float] | None = None,
) -> None:
    """
    Tag baked faces in `mesh.faces[start_face_idx:]` as `web_instanced=True` so
    native `.igz`/`.obj` exports retain full world-space CAD geometry while the
    componentized WebGL2 JSON exporter emits lightweight instanced transforms.
    """
    for f in mesh.faces[start_face_idx:]:
        f.attrs["web_instanced"] = True
    reg = getattr(mesh, "_web_instances", None)
    if reg is None:
        reg = {}
        mesh._web_instances = reg
    col_key = (
        (round(float(color_rgb[0]), 3), round(float(color_rgb[1]), 3), round(float(color_rgb[2]), 3))
        if color_rgb is not None
        else None
    )
    reg.setdefault(comp_id, []).append(
        (
            round(float(tx_m), 4),
            round(float(ty_m), 4),
            round(float(tz_m), 4),
            round(float(rot_rad), 5),
            round(float(sx), 4),
            round(float(sy), 4),
            round(float(sz), 4),
            col_key,
        )
    )


def add_face(mesh, pts, attrs: dict):
    from PySide6.QtGui import QVector3D

    qpts = [p if isinstance(p, QVector3D) else QVector3D(*p) for p in pts]
    f = mesh.add_face(qpts)
    if f is not None and attrs:
        f.attrs.update(attrs)
    return f


def add_tri(mesh, p0, p1, p2, attrs: dict):
    add_face(mesh, [p0, p1, p2], dict(attrs))


def add_quad(mesh, p0, p1, p2, p3, attrs: dict):
    add_face(mesh, [p0, p1, p2, p3], dict(attrs))


def add_box_m(mesh, x0: float, y0: float, z0: float, x1: float, y1: float, z1: float, attrs: dict):
    """Add an axis-aligned 3D box in metres with outward-facing CCW normals."""
    if x0 > x1:
        x0, x1 = x1, x0
    if y0 > y1:
        y0, y1 = y1, y0
    if z0 > z1:
        z0, z1 = z1, z0
    p000 = (x0, y0, z0)
    p100 = (x1, y0, z0)
    p110 = (x1, y1, z0)
    p010 = (x0, y1, z0)
    p001 = (x0, y0, z1)
    p101 = (x1, y0, z1)
    p111 = (x1, y1, z1)
    p011 = (x0, y1, z1)
    add_quad(mesh, p000, p010, p110, p100, attrs)  # bottom (-Z)
    add_quad(mesh, p001, p101, p111, p011, attrs)  # top (+Z)
    add_quad(mesh, p000, p100, p101, p001, attrs)  # south (-Y)
    add_quad(mesh, p100, p110, p111, p101, attrs)  # east (+X)
    add_quad(mesh, p110, p010, p011, p111, attrs)  # north (+Y)
    add_quad(mesh, p010, p000, p001, p011, attrs)  # west (-X)


def add_oriented_box_ft(
    mesh,
    center_ft: tuple[float, float],
    length_ft: float,
    width_ft: float,
    angle_deg: float,
    z0_m: float,
    z1_m: float,
    attrs: dict,
):
    """Add a rotated 3D box given 2D center/size in feet and Z bounds in metres."""
    rad = math.radians(angle_deg)
    ux, uy = math.cos(rad), math.sin(rad)
    nx, ny = -uy, ux
    hl, hw = length_ft * 0.5, width_ft * 0.5
    cx, cy = center_ft
    poly_ft = [
        (cx - hl * ux - hw * nx, cy - hl * uy - hw * ny),
        (cx + hl * ux - hw * nx, cy + hl * uy - hw * ny),
        (cx + hl * ux + hw * nx, cy + hl * uy + hw * ny),
        (cx - hl * ux + hw * nx, cy - hl * uy + hw * ny),
    ]
    add_extruded_polygon_ft(mesh, poly_ft, z0_m, z1_m, attrs)


# =============================================================================
# CONCAVE 2D POLYGON EAR-CLIPPING & EXTRUSION
# =============================================================================

def _signed_area_2d(pts: list[tuple[float, float]]) -> float:
    area = 0.0
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        area += x0 * y1 - x1 * y0
    return 0.5 * area


def _pt_in_tri_2d(p, a, b, c) -> bool:
    def cross(o, u, v):
        return (u[0] - o[0]) * (v[1] - o[1]) - (u[1] - o[1]) * (v[0] - o[0])

    c1 = cross(a, b, p)
    c2 = cross(b, c, p)
    c3 = cross(c, a, p)
    return (c1 >= -1e-9 and c2 >= -1e-9 and c3 >= -1e-9)


def triangulate_polygon_2d(poly: list[tuple[float, float]]) -> tuple[list[tuple[float, float]], list[tuple[int, int, int]]]:
    """
    Ear-clipping triangulation of a simple (possibly concave) 2D polygon.
    Returns `(ccw_pts, triangles)` where every triangle `(i, j, k)` is CCW (+Z normal).
    """
    pts = list(poly)
    # Remove consecutive duplicate vertices
    cleaned: list[tuple[float, float]] = []
    for p in pts:
        if not cleaned or math.hypot(p[0] - cleaned[-1][0], p[1] - cleaned[-1][1]) > 1e-5:
            cleaned.append(p)
    if len(cleaned) > 1 and math.hypot(cleaned[0][0] - cleaned[-1][0], cleaned[0][1] - cleaned[-1][1]) <= 1e-5:
        cleaned.pop()

    if _signed_area_2d(cleaned) < 0.0:
        cleaned.reverse()

    n = len(cleaned)
    if n < 3:
        return cleaned, []
    if n == 3:
        return cleaned, [(0, 1, 2)]

    idxs = list(range(n))
    tris: list[tuple[int, int, int]] = []
    guard = 0
    while len(idxs) > 3 and guard < n * n + 20:
        guard += 1
        ear_found = False
        m = len(idxs)
        for k in range(m):
            i_prev = idxs[(k - 1) % m]
            i_curr = idxs[k]
            i_next = idxs[(k + 1) % m]
            a, b, c = cleaned[i_prev], cleaned[i_curr], cleaned[i_next]
            cross = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
            if cross <= 1e-8:
                continue
            # Check no other active vertex lies inside triangle (a, b, c)
            inside = False
            for j in idxs:
                if j in (i_prev, i_curr, i_next):
                    continue
                pj = cleaned[j]
                if (
                    math.hypot(pj[0] - a[0], pj[1] - a[1]) <= 1e-7
                    or math.hypot(pj[0] - b[0], pj[1] - b[1]) <= 1e-7
                    or math.hypot(pj[0] - c[0], pj[1] - c[1]) <= 1e-7
                ):
                    continue
                if _pt_in_tri_2d(pj, a, b, c):
                    inside = True
                    break
            if not inside:
                tris.append((i_prev, i_curr, i_next))
                idxs.pop(k)
                ear_found = True
                break
        if not ear_found:
            # Fallback fan for degenerate collinear vertices
            tris.append((idxs[0], idxs[1], idxs[2]))
            idxs.pop(1)

    if len(idxs) == 3:
        tris.append((idxs[0], idxs[1], idxs[2]))
    return cleaned, tris


def _clean_ring_2d(poly: list[tuple[float, float]], ccw: bool = True) -> list[tuple[float, float]]:
    cleaned: list[tuple[float, float]] = []
    for p in poly:
        if not cleaned or math.hypot(p[0] - cleaned[-1][0], p[1] - cleaned[-1][1]) > 1e-6:
            cleaned.append(p)
    if len(cleaned) > 1 and math.hypot(cleaned[0][0] - cleaned[-1][0], cleaned[0][1] - cleaned[-1][1]) <= 1e-6:
        cleaned.pop()
    area = _signed_area_2d(cleaned)
    if (ccw and area < 0.0) or ((not ccw) and area > 0.0):
        cleaned.reverse()
    return cleaned


def _merge_holes_into_polygon_2d(
    outer_ccw: list[tuple[float, float]],
    holes_cw: list[list[tuple[float, float]]],
) -> list[tuple[float, float]]:
    """Merge CW interior holes into a CCW outer polygon via Eberly +X visibility bridges."""
    ring = list(outer_ccw)
    ordered_holes = sorted(holes_cw, key=lambda h: max(p[0] for p in h), reverse=True)

    for hole in ordered_holes:
        if len(hole) < 3:
            continue
        m_idx = max(range(len(hole)), key=lambda idx: (hole[idx][0], hole[idx][1]))
        mx, my = hole[m_idx]

        best_ix = float("inf")
        best_edge_v = -1
        nr = len(ring)
        for i in range(nr):
            ux, uy = ring[i]
            vx, vy = ring[(i + 1) % nr]
            if (uy >= my and vy < my) or (vy >= my and uy < my):
                if abs(vy - uy) <= 1e-12:
                    continue
                t = (my - uy) / (vy - uy)
                ix = ux + t * (vx - ux)
                if ix > mx + 1e-9 and ix < best_ix:
                    best_ix = ix
                    best_edge_v = i if ux >= vx else (i + 1) % nr

        if best_edge_v < 0:
            best_edge_v = min(range(nr), key=lambda idx: math.hypot(ring[idx][0] - mx, ring[idx][1] - my))
        else:
            px, py = ring[best_edge_v]
            if abs(py - my) > 1e-8:
                ix_pt = (best_ix, my)
                tri_a, tri_b, tri_c = ((mx, my), ix_pt, (px, py)) if py > my else ((mx, my), (px, py), ix_pt)
                best_ang = float("inf")
                best_dist = float("inf")
                for i in range(nr):
                    rx, ry = ring[i]
                    if rx <= mx + 1e-9 or math.hypot(rx - px, ry - py) <= 1e-7:
                        continue
                    if _pt_in_tri_2d((rx, ry), tri_a, tri_b, tri_c):
                        ang = math.atan2(abs(ry - my), rx - mx)
                        dist = math.hypot(rx - mx, ry - my)
                        if ang < best_ang - 1e-9 or (abs(ang - best_ang) <= 1e-9 and dist < best_dist):
                            best_ang = ang
                            best_dist = dist
                            best_edge_v = i

        hole_rot = [hole[(m_idx + k) % len(hole)] for k in range(len(hole))]
        ring = (
            ring[: best_edge_v + 1]
            + hole_rot
            + [hole_rot[0], ring[best_edge_v]]
            + ring[best_edge_v + 1 :]
        )
    return ring


def add_extruded_polygon_ft(
    mesh,
    poly_ft: list[tuple[float, float]],
    z0_m: float,
    z1_m: float,
    top_attrs: dict,
    side_attrs: dict | None = None,
    bottom_attrs: dict | None = None,
):
    """Extrude a 2D polygon (in feet) vertically between `z0_m` and `z1_m`."""
    if z0_m > z1_m:
        z0_m, z1_m = z1_m, z0_m
    s_attrs = side_attrs or top_attrs
    b_attrs = bottom_attrs or s_attrs

    pts_m = [xy_m(p) for p in poly_ft]
    ccw_pts, tris = triangulate_polygon_2d(pts_m)
    if len(ccw_pts) < 3:
        return

    # Top (+Z) and Bottom (-Z) triangulated caps
    for i0, i1, i2 in tris:
        x0, y0 = ccw_pts[i0]
        x1, y1 = ccw_pts[i1]
        x2, y2 = ccw_pts[i2]
        add_tri(mesh, (x0, y0, z1_m), (x1, y1, z1_m), (x2, y2, z1_m), top_attrs)
        add_tri(mesh, (x0, y0, z0_m), (x2, y2, z0_m), (x1, y1, z0_m), b_attrs)

    # Perimeter side quads (CCW loop -> outward normal when ordered p0_b, p1_b, p1_t, p0_t)
    m = len(ccw_pts)
    for i in range(m):
        x0, y0 = ccw_pts[i]
        x1, y1 = ccw_pts[(i + 1) % m]
        add_quad(
            mesh,
            (x0, y0, z0_m),
            (x1, y1, z0_m),
            (x1, y1, z1_m),
            (x0, y0, z1_m),
            s_attrs,
        )


def add_extruded_polygon_with_holes_ft(
    mesh,
    outer_poly_ft: list[tuple[float, float]],
    holes_ft: list[list[tuple[float, float]]],
    z0_m: float,
    z1_m: float,
    top_attrs: dict,
    side_attrs: dict | None = None,
    hole_side_attrs: dict | None = None,
    bottom_attrs: dict | None = None,
):
    """Extrude a 2D polygon with interior holes (in feet) as a 100% watertight 2-manifold solid."""
    if not holes_ft:
        add_extruded_polygon_ft(mesh, outer_poly_ft, z0_m, z1_m, top_attrs, side_attrs, bottom_attrs)
        return
    if z0_m > z1_m:
        z0_m, z1_m = z1_m, z0_m
    s_attrs = side_attrs or top_attrs
    h_attrs = hole_side_attrs or s_attrs
    b_attrs = bottom_attrs or s_attrs

    outer_ccw = _clean_ring_2d([xy_m(p) for p in outer_poly_ft], ccw=True)
    holes_cw = [_clean_ring_2d([xy_m(p) for p in h], ccw=False) for h in holes_ft if len(h) >= 3]
    merged = _merge_holes_into_polygon_2d(outer_ccw, holes_cw)
    pts, tris = triangulate_polygon_2d(merged)

    for i0, i1, i2 in tris:
        x0, y0 = pts[i0]
        x1, y1 = pts[i1]
        x2, y2 = pts[i2]
        add_tri(mesh, (x0, y0, z1_m), (x1, y1, z1_m), (x2, y2, z1_m), top_attrs)
        add_tri(mesh, (x0, y0, z0_m), (x2, y2, z0_m), (x1, y1, z0_m), b_attrs)

    for ring_pts, r_attrs in ((outer_ccw, s_attrs), *((hcw, h_attrs) for hcw in holes_cw)):
        m = len(ring_pts)
        for i in range(m):
            x0, y0 = ring_pts[i]
            x1, y1 = ring_pts[(i + 1) % m]
            add_quad(
                mesh,
                (x0, y0, z0_m),
                (x1, y1, z0_m),
                (x1, y1, z1_m),
                (x0, y0, z1_m),
                r_attrs,
            )


def offset_polyline_right_ft(
    pts_ft: list[tuple[float, float]],
    d_inward_ft: float,
    closed: bool = False,
) -> list[tuple[float, float]]:
    """
    Offset an open or closed 2D polyline inward (to the right of `pts_ft[i] -> pts_ft[i+1]`)
    using exact 2D line-line intersections at every interior vertex (including acute prows).
    """
    n = len(pts_ft)
    if n < 2 or abs(d_inward_ft) < 1e-9:
        return list(pts_ft)
    if closed and n >= 3:
        return offset_polyline_right_ft([pts_ft[-1], *pts_ft, pts_ft[0]], d_inward_ft, closed=False)[1:-1]

    off_segs: list[tuple[tuple[float, float], tuple[float, float]]] = []
    for i in range(n - 1):
        x0, y0 = pts_ft[i]
        x1, y1 = pts_ft[i + 1]
        dx, dy = x1 - x0, y1 - y0
        L = math.hypot(dx, dy)
        if L < 1e-7:
            off_segs.append(((x0, y0), (x1, y1)))
        else:
            rx, ry = dy / L, -dx / L  # right normal
            off_segs.append(((x0 + d_inward_ft * rx, y0 + d_inward_ft * ry), (x1 + d_inward_ft * rx, y1 + d_inward_ft * ry)))

    out: list[tuple[float, float]] = [off_segs[0][0]]
    for i in range(n - 2):
        (x1, y1), (x2, y2) = off_segs[i]
        (x3, y3), (x4, y4) = off_segs[i + 1]
        den = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
        if abs(den) < 1e-7:
            out.append((x2, y2))
        else:
            px = ((x1 * y2 - y1 * x2) * (x3 - x4) - (x1 - x2) * (x3 * y4 - y3 * x4)) / den
            py = ((x1 * y2 - y1 * x2) * (y3 - y4) - (y1 - y2) * (x3 * y4 - y3 * x4)) / den
            out.append((px, py))
    out.append(off_segs[-1][1])
    return out


def add_wall_strip_ft(
    mesh,
    pts_ft: list[tuple[float, float]],
    thickness_ft: float,
    z0_m: float,
    z1_m: float,
    attrs: dict,
    offset_mode: str = "center",  # "center", "left", "right"
    overhang_left_ft: float = 0.0,
):
    """Extrude a multi-segment wall along `pts_ft` with exact acute-capable mitered corners.

    If the polyline is closed (first point == last point), the wall is built as a true
    ring solid (outer ring + inner hole) with mitered corners at every vertex, including
    the start/end seam, so its top and bottom caps never fill the enclosed interior.
    """
    n = len(pts_ft)
    if n < 2:
        return
    if offset_mode == "center":
        d_left, d_right = thickness_ft * 0.5, -thickness_ft * 0.5
    elif offset_mode == "left":
        d_left, d_right = thickness_ft, 0.0
    else:
        d_left, d_right = overhang_left_ft, overhang_left_ft - thickness_ft

    is_closed = (
        n >= 4
        and abs(pts_ft[0][0] - pts_ft[-1][0]) < 1e-6
        and abs(pts_ft[0][1] - pts_ft[-1][1]) < 1e-6
    )
    if is_closed:
        ring = list(pts_ft[:-1])
        m = len(ring)
        normals = []
        for i in range(m):
            dx = ring[(i + 1) % m][0] - ring[i][0]
            dy = ring[(i + 1) % m][1] - ring[i][1]
            L = math.hypot(dx, dy)
            normals.append((0.0, 1.0) if L < 1e-6 else (-dy / L, dx / L))
        left_ring = []
        right_ring = []
        for i in range(m):
            n0x, n0y = normals[i - 1]
            n1x, n1y = normals[i]
            mx, my = n0x + n1x, n0y + n1y
            ml = math.hypot(mx, my)
            if ml < 1e-4:
                nx, ny = n1x, n1y
            else:
                mx /= ml
                my /= ml
                dot = max(0.20, mx * n1x + my * n1y)
                nx, ny = mx / dot, my / dot
            px, py = ring[i]
            left_ring.append((px + nx * d_left, py + ny * d_left))
            right_ring.append((px + nx * d_right, py + ny * d_right))
        if abs(_signed_area_2d(left_ring)) >= abs(_signed_area_2d(right_ring)):
            outer, inner = left_ring, right_ring
        else:
            outer, inner = right_ring, left_ring
        if abs(_signed_area_2d(inner)) < 1e-6:
            add_extruded_polygon_ft(mesh, outer, z0_m, z1_m, attrs)
        else:
            add_extruded_polygon_with_holes_ft(mesh, outer, [inner], z0_m, z1_m, attrs)
        return

    seg_normals = []
    for i in range(n - 1):
        dx = pts_ft[i + 1][0] - pts_ft[i][0]
        dy = pts_ft[i + 1][1] - pts_ft[i][1]
        L = math.hypot(dx, dy)
        if L < 1e-6:
            seg_normals.append((0.0, 1.0))
        else:
            seg_normals.append((-dy / L, dx / L))  # left normal

    left_pts = []
    right_pts = []
    for i in range(n):
        if i == 0:
            nx, ny = seg_normals[0]
        elif i == n - 1:
            nx, ny = seg_normals[-1]
        else:
            n0x, n0y = seg_normals[i - 1]
            n1x, n1y = seg_normals[i]
            mx, my = n0x + n1x, n0y + n1y
            ml = math.hypot(mx, my)
            if ml < 1e-4:
                nx, ny = n1x, n1y
            else:
                mx /= ml
                my /= ml
                dot = max(0.20, mx * n1x + my * n1y)
                nx, ny = mx / dot, my / dot
        px, py = pts_ft[i]
        left_pts.append((px + nx * d_left, py + ny * d_left))
        right_pts.append((px + nx * d_right, py + ny * d_right))

    poly_ft = right_pts + list(reversed(left_pts))
    add_extruded_polygon_ft(mesh, poly_ft, z0_m, z1_m, attrs)


def add_arc_band_ft(
    mesh,
    center_ft: tuple[float, float],
    r_in_ft: float,
    r_out_ft: float,
    deg0: float,
    deg1: float,
    z0_m: float,
    z1_m: float,
    attrs: dict,
    steps: int = 36,
):
    """Build a solid curved annular band (parapet, counter, drum, skylight curb)."""
    if deg0 > deg1:
        deg0, deg1 = deg1, deg0
    cx, cy = center_ft
    outer_arc = []
    inner_arc = []
    for i in range(steps + 1):
        ang = math.radians(deg0 + (deg1 - deg0) * (i / steps))
        ca, sa = math.cos(ang), math.sin(ang)
        outer_arc.append((cx + r_out_ft * ca, cy + r_out_ft * sa))
        inner_arc.append((cx + r_in_ft * ca, cy + r_in_ft * sa))

    # Build as individual annular quad segments so convexity is guaranteed without ear-clipping stress
    for i in range(steps):
        seg_poly = [inner_arc[i], outer_arc[i], outer_arc[i + 1], inner_arc[i + 1]]
        add_extruded_polygon_ft(mesh, seg_poly, z0_m, z1_m, attrs)


def add_cylinder_ft(
    mesh,
    center_ft: tuple[float, float],
    radius_ft: float,
    z0_m: float,
    z1_m: float,
    attrs: dict,
    sides: int = 16,
    smooth_sides: bool = True,
):
    """Add a vertical cylinder centered at `center_ft` with radius in feet and Z in metres."""
    cx, cy = center_ft
    poly = [
        (cx + radius_ft * math.cos(2.0 * math.pi * i / sides), cy + radius_ft * math.sin(2.0 * math.pi * i / sides))
        for i in range(sides)
    ]
    side_attrs = {**attrs, "smooth": True} if smooth_sides else attrs
    add_extruded_polygon_ft(mesh, poly, z0_m, z1_m, attrs, side_attrs=side_attrs, bottom_attrs=attrs)


def add_frustum_ft(
    mesh,
    center_ft: tuple[float, float],
    r0_ft: float,
    r1_ft: float,
    z0_m: float,
    z1_m: float,
    attrs: dict,
    sides: int = 18,
    cap_top: bool = False,
    cap_bottom: bool = False,
    double_sided: bool = False,
    smooth_sides: bool = True,
):
    """Add a conical frustum (for Aalto's conical skylight throats & dome lamps)."""
    cx_m, cy_m = xy_m(center_ft)
    r0_m, r1_m = m_ft(r0_ft), m_ft(r1_ft)
    ring0 = []
    ring1 = []
    for i in range(sides):
        ang = 2.0 * math.pi * i / sides
        ca, sa = math.cos(ang), math.sin(ang)
        ring0.append((cx_m + r0_m * ca, cy_m + r0_m * sa, z0_m))
        ring1.append((cx_m + r1_m * ca, cy_m + r1_m * sa, z1_m))

    side_attrs = {**attrs, "smooth": True} if smooth_sides else attrs
    for i in range(sides):
        j = (i + 1) % sides
        add_quad(mesh, ring0[i], ring0[j], ring1[j], ring1[i], side_attrs)
        if double_sided:
            add_quad(mesh, ring0[j], ring0[i], ring1[i], ring1[j], side_attrs)

    if cap_top and r1_m > 1e-4:
        top_c = (cx_m, cy_m, z1_m)
        for i in range(sides):
            j = (i + 1) % sides
            add_tri(mesh, top_c, ring1[i], ring1[j], attrs)
    if cap_bottom and r0_m > 1e-4:
        bot_c = (cx_m, cy_m, z0_m)
        for i in range(sides):
            j = (i + 1) % sides
            add_tri(mesh, bot_c, ring0[j], ring0[i], attrs)


def add_louver_bank_ft(
    mesh,
    p0_ft: tuple[float, float],
    p1_ft: tuple[float, float],
    z0_m: float,
    z1_m: float,
    spacing_ft: float = 2.2,
    blade_depth_ft: float = 1.0,
    blade_thick_ft: float = 0.22,
    attrs: dict | None = None,
):
    """Add a bank of Aalto exterior vertical wood sun-shading louvers along segment p0 -> p1."""
    mat = attrs or MATERIALS["louver_wood"]
    dx, dy = p1_ft[0] - p0_ft[0], p1_ft[1] - p0_ft[1]
    L = math.hypot(dx, dy)
    if L < 1.0:
        return
    ux, uy = dx / L, dy / L
    # Outward normal (assuming p0 -> p1 runs clockwise around fan N facade: (-uy, ux) points North/Outward!)
    nx, ny = -uy, ux
    ang_deg = math.degrees(math.atan2(ny, nx))
    count = max(2, int(L / spacing_ft))
    for i in range(1, count):
        t = i / count
        bx = p0_ft[0] + dx * t + nx * (blade_depth_ft * 0.55)
        by = p0_ft[1] + dy * t + ny * (blade_depth_ft * 0.55)
        add_oriented_box_ft(mesh, (bx, by), blade_depth_ft, blade_thick_ft, ang_deg, z0_m, z1_m, mat)


def add_stepped_stair_ft(
    mesh,
    p_top_ft: tuple[float, float],
    p_bot_ft: tuple[float, float],
    width_ft: float,
    z_top_m: float,
    z_bot_m: float,
    n_steps: int = 16,
    tread_attrs: dict | None = None,
    wall_side: int = 0,
    concrete_struct: bool = False,
):
    """Build a true 3D stepped architectural stair with treads, white stringers, birch caps, and bronze handrails."""
    dx, dy = p_bot_ft[0] - p_top_ft[0], p_bot_ft[1] - p_top_ft[1]
    L = math.hypot(dx, dy)
    if L < 0.5:
        return
    ang_deg = math.degrees(math.atan2(dy, dx))
    rad = math.radians(ang_deg)
    ux, uy = math.cos(rad), math.sin(rad)
    nx, ny = -uy, ux

    t_mat = tread_attrs or MATERIALS["birch_wood"]
    if concrete_struct:
        t_mat = as_concrete(t_mat)
    stringer_mat = as_concrete(MATERIALS["white_plaster"]) if concrete_struct else MATERIALS["white_plaster"]
    step_run = L / n_steps
    dz = (z_top_m - z_bot_m) / n_steps
    for s in range(n_steps):
        scx = p_top_ft[0] + ux * (s + 0.5) * step_run
        scy = p_top_ft[1] + uy * (s + 0.5) * step_run
        zt = z_top_m - s * dz
        zb = zt - dz - 0.14
        add_oriented_box_ft(mesh, (scx, scy), step_run * 1.04, width_ft - 0.3, ang_deg, zb, zt, t_mat)

    # Flanking white stringer / balustrade walls + birch sloped cap + dark-bronze tubular handrail
    rail_mat = {**MATERIALS["railing_bronze"], "furniture": True}
    for side in (-1.0, 1.0):
        off = side * (width_ft * 0.5 - 0.12)
        s0 = xy_m((p_top_ft[0] + nx * off, p_top_ft[1] + ny * off))
        s1 = xy_m((p_bot_ft[0] + nx * off, p_bot_ft[1] + ny * off))
        s0_in = xy_m((p_top_ft[0] + nx * (off - side * 0.22), p_top_ft[1] + ny * (off - side * 0.22)))
        s1_in = xy_m((p_bot_ft[0] + nx * (off - side * 0.22), p_bot_ft[1] + ny * (off - side * 0.22)))
        r_mid0 = xy_m((p_top_ft[0] + nx * (off - side * 0.11), p_top_ft[1] + ny * (off - side * 0.11)))
        r_mid1 = xy_m((p_bot_ft[0] + nx * (off - side * 0.11), p_bot_ft[1] + ny * (off - side * 0.11)))

        is_wall = (wall_side < 0 and side < 0) or (wall_side > 0 and side > 0)
        if not is_wall:
            for z_lo_a, z_hi_a, z_lo_b, z_hi_b, mat in [
                (z_top_m - 0.28, z_top_m + 0.54, z_bot_m - 0.28, z_bot_m + 0.54, stringer_mat),
                (z_top_m + 0.54, z_top_m + 0.59, z_bot_m + 0.54, z_bot_m + 0.59, MATERIALS["birch_wood"]),
            ]:
                p_a0 = (s0[0], s0[1], z_lo_a)
                p_a1 = (s0[0], s0[1], z_hi_a)
                p_b0 = (s1[0], s1[1], z_lo_b)
                p_b1 = (s1[0], s1[1], z_hi_b)
                q_a0 = (s0_in[0], s0_in[1], z_lo_a)
                q_a1 = (s0_in[0], s0_in[1], z_hi_a)
                q_b0 = (s1_in[0], s1_in[1], z_lo_b)
                q_b1 = (s1_in[0], s1_in[1], z_hi_b)
                if side > 0:
                    add_quad(mesh, p_a0, p_b0, p_b1, p_a1, mat)
                    add_quad(mesh, q_b0, q_a0, q_a1, q_b1, mat)
                    add_quad(mesh, p_a1, p_b1, q_b1, q_a1, mat)
                    add_quad(mesh, q_a0, q_b0, p_b0, p_a0, mat)
                    add_quad(mesh, q_a0, p_a0, p_a1, q_a1, mat)
                    add_quad(mesh, p_b0, q_b0, q_b1, p_b1, mat)
                else:
                    add_quad(mesh, p_b0, p_a0, p_a1, p_b1, mat)
                    add_quad(mesh, q_a0, q_b0, q_b1, q_a1, mat)
                    add_quad(mesh, q_a1, q_b1, p_b1, p_a1, mat)
                    add_quad(mesh, p_a0, p_b0, q_b0, q_a0, mat)
                    add_quad(mesh, p_a0, q_a0, q_a1, p_a1, mat)
                    add_quad(mesh, q_b0, p_b0, p_b1, q_b1, mat)

        # Tubular dark-bronze handrail on short standoff posts (or horizontal wall brackets on wall_side)
        # On multi-flight stairs (n_steps >= 6), finish open balustrades with Aalto's 180° hairpin U-return loops
        # wrapping around the birch-capped stair cheek nose (`22-a22` Det. 1, `MZ-05`, `MZ-06`).
        if not is_wall and n_steps >= 6:
            # Smooth sloped rail + curved 180° hairpin U-loops at both top and bottom cheek ends
            ux_m, uy_m = ux, uy
            out_x, out_y = nx * side, ny * side  # points toward outside of stair cheek
            r_u = 0.095  # 3.75" hairpin loop radius
            # Top end hairpin U-return wrapping downward/outward around cheek nose
            t0_x, t0_y, t0_z = r_mid0[0], r_mid0[1], z_top_m + 0.89
            b0_x, b0_y, b0_z = r_mid1[0], r_mid1[1], z_bot_m + 0.89
            rail_pts: list[tuple[float, float, float]] = []
            # Top return anchored into cheek nose -> 180° bend up onto sloped run
            for k_u in range(7):
                ang_u = math.pi * (k_u / 6.0)  # 0 = lower return, pi = upper rail
                d_along = -0.14 - r_u * math.sin(ang_u)
                dz_u = -r_u * (1.0 + math.cos(ang_u))
                rail_pts.append((t0_x + ux_m * d_along, t0_y + uy_m * d_along, t0_z + dz_u))
            rail_pts.append((t0_x, t0_y, t0_z))
            rail_pts.append((b0_x, b0_y, b0_z))
            # Bottom return curving 180° forward around lower stair cheek nose (`MZ-05`)
            for k_u in range(1, 7):
                ang_u = math.pi * (k_u / 6.0)
                d_along = 0.14 + r_u * math.sin(ang_u)
                dz_u = -r_u * (1.0 - math.cos(ang_u))
                rail_pts.append((b0_x + ux_m * d_along, b0_y + uy_m * d_along, b0_z + dz_u))
            # Return horizontal stub back into cheek front nose
            rail_pts.append((b0_x - ux_m * 0.04, b0_y - uy_m * 0.04, b0_z - 2.0 * r_u))
            add_polytube_m(mesh, rail_pts, 0.020, rail_mat, sides=8)
            # Also cap vertical front nose of cheek wall in birch (`MZ-05`)
            nose_cx = p_bot_ft[0] + ux * 0.04 + nx * (off - side * 0.11)
            nose_cy = p_bot_ft[1] + uy * 0.04 + ny * (off - side * 0.11)
            add_oriented_box_ft(mesh, (nose_cx, nose_cy), 0.10, 0.24, ang_deg, z_bot_m - 0.02, z_bot_m + 0.59, MATERIALS["birch_wood"])
            _ = (out_x, out_y)
        else:
            add_polytube_m(
                mesh,
                [(r_mid0[0], r_mid0[1], z_top_m + 0.89), (r_mid1[0], r_mid1[1], z_bot_m + 0.89)],
                0.019,
                rail_mat,
                sides=8,
            )
        n_posts = max(3, int(L / 4.2) + 1)
        w_nx, w_ny = nx * side, ny * side
        for p_idx in range(n_posts):
            t_p = 0.06 + 0.88 * (p_idx / max(1, n_posts - 1))
            px = r_mid0[0] + (r_mid1[0] - r_mid0[0]) * t_p
            py = r_mid0[1] + (r_mid1[1] - r_mid0[1]) * t_p
            pz = z_top_m + (z_bot_m - z_top_m) * t_p
            if is_wall:
                add_polytube_m(
                    mesh,
                    [(px + 0.055 * w_nx, py + 0.055 * w_ny, pz + 0.80), (px, py, pz + 0.80), (px, py, pz + 0.89)],
                    0.010,
                    rail_mat,
                    sides=6,
                )
            else:
                add_polytube_m(mesh, [(px, py, pz + 0.58), (px, py, pz + 0.89)], 0.011, rail_mat, sides=6)


# =============================================================================
# WATERTIGHT 3D MILLWORK, TUBULAR RAILING, LAMP & SEATING PRIMITIVES
# =============================================================================

def _v_sub(a: tuple[float, float, float], b: tuple[float, float, float]) -> tuple[float, float, float]:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _v_dot(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _v_cross(a: tuple[float, float, float], b: tuple[float, float, float]) -> tuple[float, float, float]:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _v_norm(a: tuple[float, float, float]) -> tuple[float, float, float]:
    L = math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])
    if L < 1e-9:
        return (0.0, 0.0, 1.0)
    return (a[0] / L, a[1] / L, a[2] / L)


def _rodrigues_rotate(
    v: tuple[float, float, float],
    k_unit: tuple[float, float, float],
    cos_a: float,
    sin_a: float,
) -> tuple[float, float, float]:
    kv = _v_cross(k_unit, v)
    dot_kv = _v_dot(k_unit, v)
    return (
        v[0] * cos_a + kv[0] * sin_a + k_unit[0] * dot_kv * (1.0 - cos_a),
        v[1] * cos_a + kv[1] * sin_a + k_unit[1] * dot_kv * (1.0 - cos_a),
        v[2] * cos_a + kv[2] * sin_a + k_unit[2] * dot_kv * (1.0 - cos_a),
    )


def add_polytube_m(
    mesh,
    pts_m: list[tuple[float, float, float]],
    radius_m: float,
    attrs: dict,
    sides: int = 8,
):
    """
    Sweep a 100% closed 2-manifold mitered polygonal tube along 3D polyline `pts_m` (in metres).
    Uses parallel-transported Rodrigues frames + bisector-plane miter joints + closed end caps.
    """
    pts: list[tuple[float, float, float]] = []
    for p in pts_m:
        if not pts or math.dist(p, pts[-1]) > 1e-4:
            pts.append((float(p[0]), float(p[1]), float(p[2])))
    if len(pts) < 2:
        return

    tangents = [_v_norm(_v_sub(pts[i + 1], pts[i])) for i in range(len(pts) - 1)]
    t0 = tangents[0]
    ref = (0.0, 0.0, 1.0) if abs(t0[2]) < 0.88 else (1.0, 0.0, 0.0)
    n_cur = _v_norm(_v_cross(ref, t0))
    b_cur = _v_norm(_v_cross(t0, n_cur))
    frames = [(n_cur, b_cur)]

    for s in range(1, len(tangents)):
        t_prev = tangents[s - 1]
        t_next = tangents[s]
        ax = _v_cross(t_prev, t_next)
        sin_a = math.sqrt(_v_dot(ax, ax))
        cos_a = max(-1.0, min(1.0, _v_dot(t_prev, t_next)))
        if sin_a > 1e-6:
            k_u = (ax[0] / sin_a, ax[1] / sin_a, ax[2] / sin_a)
            n_cur = _v_norm(_rodrigues_rotate(n_cur, k_u, cos_a, sin_a))
            b_cur = _v_norm(_v_cross(t_next, n_cur))
        frames.append((n_cur, b_cur))

    angles = [2.0 * math.pi * i / sides for i in range(sides)]
    rings: list[list[tuple[float, float, float]]] = []

    for v_idx, pv in enumerate(pts):
        if v_idx == 0:
            nv, bv = frames[0]
            rings.append(
                [
                    (
                        pv[0] + radius_m * (math.cos(a) * nv[0] + math.sin(a) * bv[0]),
                        pv[1] + radius_m * (math.cos(a) * nv[1] + math.sin(a) * bv[1]),
                        pv[2] + radius_m * (math.cos(a) * nv[2] + math.sin(a) * bv[2]),
                    )
                    for a in angles
                ]
            )
        elif v_idx == len(pts) - 1:
            nv, bv = frames[-1]
            rings.append(
                [
                    (
                        pv[0] + radius_m * (math.cos(a) * nv[0] + math.sin(a) * bv[0]),
                        pv[1] + radius_m * (math.cos(a) * nv[1] + math.sin(a) * bv[1]),
                        pv[2] + radius_m * (math.cos(a) * nv[2] + math.sin(a) * bv[2]),
                    )
                    for a in angles
                ]
            )
        else:
            t_in = tangents[v_idx - 1]
            t_out = tangents[v_idx]
            m_sum = (t_in[0] + t_out[0], t_in[1] + t_out[1], t_in[2] + t_out[2])
            m_plane = _v_norm(m_sum) if _v_dot(m_sum, m_sum) > 1e-6 else t_in
            denom = max(0.28, _v_dot(t_in, m_plane))
            nv, bv = frames[v_idx - 1]
            p_prev = pts[v_idx - 1]
            ring_v = []
            for a in angles:
                ca, sa = math.cos(a), math.sin(a)
                qx = p_prev[0] + radius_m * (ca * nv[0] + sa * bv[0])
                qy = p_prev[1] + radius_m * (ca * nv[1] + sa * bv[1])
                qz = p_prev[2] + radius_m * (ca * nv[2] + sa * bv[2])
                t_ray = _v_dot((pv[0] - qx, pv[1] - qy, pv[2] - qz), m_plane) / denom
                ring_v.append((qx + t_ray * t_in[0], qy + t_ray * t_in[1], qz + t_ray * t_in[2]))
            rings.append(ring_v)

    smooth_attrs = {**attrs, "smooth": True}
    for s in range(len(rings) - 1):
        r0 = rings[s]
        r1 = rings[s + 1]
        for i in range(sides):
            j = (i + 1) % sides
            add_quad(mesh, r0[i], r0[j], r1[j], r1[i], smooth_attrs)

    # Start cap (-T_0 normal) and end cap (+T_{end} normal)
    p_start = pts[0]
    p_end = pts[-1]
    for i in range(sides):
        j = (i + 1) % sides
        add_tri(mesh, p_start, rings[0][j], rings[0][i], attrs)
        add_tri(mesh, p_end, rings[-1][i], rings[-1][j], attrs)


def add_lathe_solid_m(
    mesh,
    center_m: tuple[float, float, float],
    profile_rz_m: list[tuple[float, float]],
    band_attrs: dict | list[dict],
    bottom_attrs: dict | None = None,
    top_attrs: dict | None = None,
    sides: int = 16,
):
    """
    Build a 100% closed 2-manifold solid of revolution around vertical axis through `center_m`.
    `profile_rz_m` lists `(r_m, z_rel_m)` from bottom cap (`-Z`) to top cap (`+Z`), all `r_m > 0`.
    """
    if len(profile_rz_m) < 2:
        return
    cx, cy, cz = center_m
    n_bands = len(profile_rz_m) - 1
    attrs_list = band_attrs if isinstance(band_attrs, list) else [band_attrs] * n_bands
    b_cap_attrs = bottom_attrs or attrs_list[0]
    t_cap_attrs = top_attrs or attrs_list[-1]

    rings: list[list[tuple[float, float, float]]] = []
    for r_m, z_rel in profile_rz_m:
        ring = []
        for i in range(sides):
            ang = 2.0 * math.pi * i / sides
            ring.append((cx + r_m * math.cos(ang), cy + r_m * math.sin(ang), cz + z_rel))
        rings.append(ring)

    for b in range(n_bands):
        ra, rb = rings[b], rings[b + 1]
        mat = {**attrs_list[b], "smooth": True}
        for i in range(sides):
            j = (i + 1) % sides
            add_quad(mesh, ra[i], ra[j], rb[j], rb[i], mat)

    bot_c = (cx, cy, cz + profile_rz_m[0][1])
    top_c = (cx, cy, cz + profile_rz_m[-1][1])
    for i in range(sides):
        j = (i + 1) % sides
        add_tri(mesh, bot_c, rings[0][j], rings[0][i], b_cap_attrs)
        add_tri(mesh, top_c, rings[-1][i], rings[-1][j], {**t_cap_attrs, "smooth": True})


def add_tubular_arc_railing_ft(
    mesh,
    center_ft: tuple[float, float],
    radius_ft: float,
    deg0: float,
    deg1: float,
    z_floor_m: float,
    post_step_deg: float = 9.6,
    wrap_ends: bool = True,
):
    """
    Build Alvar Aalto's open 3-rail dark-bronze tubular steel guardrail (`Angel-090508`, `mezzaninestairsweb`):
    slender vertical posts + heavy top handrail (+0.91 m) + two horizontal mid-rails (+0.61 m, +0.32 m),
    with smooth curved end-return pipe loops tying cleanly into the flanking stair cheeks/walls.
    """
    if deg0 > deg1:
        deg0, deg1 = deg1, deg0
    rail_mat = {**MATERIALS["railing_bronze"], "furniture": True}
    cx, cy = center_ft
    n_arc = max(12, int((deg1 - deg0) / 2.5))
    arc_xy_m = [
        xy_m((cx + radius_ft * math.cos(math.radians(deg0 + (deg1 - deg0) * k / n_arc)),
              cy + radius_ft * math.sin(math.radians(deg0 + (deg1 - deg0) * k / n_arc))))
        for k in range(n_arc + 1)
    ]

    for z_rel, r_tube in ((0.91, 0.020), (0.61, 0.011), (0.32, 0.011)):
        pts_3d = [(x, y, z_floor_m + z_rel) for x, y in arc_xy_m]
        if wrap_ends:
            # Smooth radial outward-and-down return elbows at both railing ends (`22-a22` & `RF-07`)
            r_end0 = math.radians(deg0)
            r_end1 = math.radians(deg1)
            ret_m = 0.28
            p0 = pts_3d[0]
            p1 = pts_3d[-1]
            pts_3d = [
                (p0[0] + ret_m * math.cos(r_end0), p0[1] + ret_m * math.sin(r_end0), p0[2]),
                *pts_3d,
                (p1[0] + ret_m * math.cos(r_end1), p1[1] + ret_m * math.sin(r_end1), p1[2]),
            ]
        add_polytube_m(mesh, pts_3d, r_tube, rail_mat, sides=8)

    n_posts = max(2, round((deg1 - deg0) / post_step_deg))
    for k in range(n_posts + 1):
        deg = deg0 + (deg1 - deg0) * (k / n_posts)
        px, py = xy_m((cx + radius_ft * math.cos(math.radians(deg)), cy + radius_ft * math.sin(math.radians(deg))))
        add_polytube_m(mesh, [(px, py, z_floor_m), (px, py, z_floor_m + 0.91)], 0.015, rail_mat, sides=8)


def add_aalto_parapet_lamp(
    mesh,
    center_ft: tuple[float, float],
    r_well_face_ft: float,
    deg: float,
    z_floor_m: float,
    inward_sign: int = 1,
    *,
    _baking_proto: bool = False,
):
    """
    Alvar Aalto's custom parapet-wall-mounted workbench reading lamp (`Angel-090508`, `IMG_5143`, `mezzaninestairsweb`):
      - White steel channel bracket bolted to the well-facing parapet face (`r_well_face_ft`)
      - White tubular steel arm angling ~55 deg up & across the raised birch curb (`inward_sign = +1` for L3, `-1` for Mezzanine)
        and bending horizontally into the upper shoulder of the shade
      - Smooth oblate rounded white spun-aluminum mushroom dome + stepped cylindrical anti-glare collar
        + recessed warm glowing diffuser + delicate vertical pull-switch stem (leaving the desk 100% clear!).
    """
    start_idx = len(mesh.faces)
    rad = math.radians(deg)
    urx, ury = math.cos(rad), math.sin(rad)
    ix, iy = inward_sign * urx, inward_sign * ury

    cx, cy = center_ft
    ox, oy = xy_m((cx + r_well_face_ft * urx, cy + r_well_face_ft * ury))

    white_mat = MATERIALS["lamp_white"]
    glow_mat = {**MATERIALS["lamp_glow"], "furniture": True}
    brass_mat = {**MATERIALS["brass"], "furniture": True}

    # 1. Wall-mount white rectangular steel channel/box on well-facing parapet face
    brk_r_ft = r_well_face_ft - inward_sign * (0.014 / FT_TO_M)
    brk_pt_ft = (cx + brk_r_ft * urx, cy + brk_r_ft * ury)
    add_oriented_box_ft(
        mesh,
        brk_pt_ft,
        0.028 / FT_TO_M,
        0.052 / FT_TO_M,
        deg,
        z_floor_m + 0.74,
        z_floor_m + 0.91,
        white_mat,
    )

    # 2. Angled white enameled steel tubular arm (r = 10.5 mm)
    arm_pts = [
        (ox - 0.014 * ix, oy - 0.014 * iy, z_floor_m + 0.89),
        (ox - 0.014 * ix, oy - 0.014 * iy, z_floor_m + 1.005),
        (ox + 0.265 * ix, oy + 0.265 * iy, z_floor_m + 1.375),
        (ox + 0.350 * ix, oy + 0.350 * iy, z_floor_m + 1.375),
    ]
    add_polytube_m(mesh, arm_pts, 0.0105, white_mat, sides=8)

    # 3. Oblate rounded mushroom dome + stepped cylindrical anti-glare collar + recessed warm diffuser
    s_dome = 0.440
    dome_center = (ox + s_dome * ix, oy + s_dome * iy, z_floor_m + 1.275)
    shade_profile = [
        (0.084, 0.012),  # recessed diffuser rim
        (0.084, 0.000),  # inner anti-glare collar cavity wall
        (0.098, 0.000),  # anti-glare collar bottom lip (7.7" dia)
        (0.098, 0.026),  # vertical stepped cylindrical collar
        (0.128, 0.034),  # crisp outward step into dome underside
        (0.148, 0.050),
        (0.154, 0.068),  # smooth oblate mushroom equator (12.1" dia)
        (0.146, 0.088),
        (0.128, 0.108),
        (0.096, 0.126),
        (0.052, 0.138),
        (0.018, 0.143),  # rounded crown
    ]
    add_lathe_solid_m(
        mesh,
        dome_center,
        shade_profile,
        band_attrs=white_mat,
        bottom_attrs=glow_mat,
        top_attrs=white_mat,
        sides=36,
    )

    # 4. Delicate off-center vertical pull-switch stem below diffuser
    sw_x = ox + (s_dome - 0.045) * ix
    sw_y = oy + (s_dome - 0.045) * iy
    add_polytube_m(mesh, [(sw_x, sw_y, z_floor_m + 1.215), (sw_x, sw_y, z_floor_m + 1.287)], 0.004, brass_mat, sides=6)

    if not _baking_proto:
        arm_deg = deg if inward_sign > 0 else (deg + 180.0)
        mark_web_instance(mesh, start_idx, "aalto_parapet_lamp", ox, oy, z_floor_m, math.radians(arm_deg))


def add_aalto_linear_parapet_lamp(
    mesh,
    mount_pt_ft: tuple[float, float],
    arm_dir_deg: float,
    z_floor_m: float,
    *,
    _baking_proto: bool = False,
):
    """
    Alvar Aalto's custom parapet-wall-mounted reading lamp along straight radial stairwell bookcases
    (`mezzaninewithdictionaryweb2` & `Angel-090508`), bolted to `mount_pt_ft` on the stairwell face
    and angling across the birch cap along `arm_dir_deg` over the counter-height bookcase.
    """
    start_idx = len(mesh.faces)
    rad = math.radians(arm_dir_deg)
    ix, iy = math.cos(rad), math.sin(rad)
    ox, oy = xy_m(mount_pt_ft)

    white_mat = MATERIALS["lamp_white"]
    glow_mat = {**MATERIALS["lamp_glow"], "furniture": True}
    brass_mat = {**MATERIALS["brass"], "furniture": True}

    brk_off_ft = 0.014 / FT_TO_M
    brk_pt_ft = (mount_pt_ft[0] - brk_off_ft * ix, mount_pt_ft[1] - brk_off_ft * iy)
    add_oriented_box_ft(
        mesh,
        brk_pt_ft,
        0.028 / FT_TO_M,
        0.052 / FT_TO_M,
        arm_dir_deg,
        z_floor_m + 0.74,
        z_floor_m + 0.91,
        white_mat,
    )

    arm_pts = [
        (ox - 0.014 * ix, oy - 0.014 * iy, z_floor_m + 0.89),
        (ox - 0.014 * ix, oy - 0.014 * iy, z_floor_m + 1.005),
        (ox + 0.250 * ix, oy + 0.250 * iy, z_floor_m + 1.375),
        (ox + 0.335 * ix, oy + 0.335 * iy, z_floor_m + 1.375),
    ]
    add_polytube_m(mesh, arm_pts, 0.0105, white_mat, sides=8)

    s_dome = 0.425
    dome_center = (ox + s_dome * ix, oy + s_dome * iy, z_floor_m + 1.275)
    shade_profile = [
        (0.084, 0.012),
        (0.084, 0.000),
        (0.098, 0.000),
        (0.098, 0.026),
        (0.128, 0.034),
        (0.148, 0.050),
        (0.154, 0.068),
        (0.146, 0.088),
        (0.128, 0.108),
        (0.096, 0.126),
        (0.052, 0.138),
        (0.018, 0.143),
    ]
    add_lathe_solid_m(
        mesh,
        dome_center,
        shade_profile,
        band_attrs=white_mat,
        bottom_attrs=glow_mat,
        top_attrs=white_mat,
        sides=36,
    )

    sw_x = ox + (s_dome - 0.045) * ix
    sw_y = oy + (s_dome - 0.045) * iy
    add_polytube_m(mesh, [(sw_x, sw_y, z_floor_m + 1.215), (sw_x, sw_y, z_floor_m + 1.287)], 0.004, brass_mat, sides=6)

    if not _baking_proto:
        mark_web_instance(mesh, start_idx, "aalto_linear_parapet_lamp", ox, oy, z_floor_m, math.radians(arm_dir_deg))


def add_counter_wall_bracket(
    mesh,
    center_ft: tuple[float, float],
    r_inner_wall_ft: float,
    deg: float,
    z_floor_m: float,
    seat_sign: int = 1,
    *,
    _baking_proto: bool = False,
):
    """
    White-painted tubular steel pipe bracket supporting Aalto's FLOATING cantilevered reading desk
    plane above the parapet wall (``Sheet 22-a22 Det. 3: TYP. COUNTER DET.``, ``IMG_5143``, ``IMG_5145``, ``MZ-08/10``):

    - Reader-side vertical 3/4" Ø steel pipe drop + two horizontal wall-anchor standoff lugs
    - Horizontal steel support arm running cleanly under the floating desk (+0.715 m) all the way
      across the parapet top
    - Vertical tubular steel pipe riser standing on top of the lowered parapet cap (+0.655 -> +0.725 m)
      plus outer vertical standoff pipe rising up to hold the floating birch guard/lamp rail (+0.75 -> +0.86 m).
    """
    start_idx = len(mesh.faces)
    rad = math.radians(deg)
    urx, ury = math.cos(rad), math.sin(rad)
    sx, sy = seat_sign * urx, seat_sign * ury
    ox, oy = xy_m((center_ft[0] + r_inner_wall_ft * urx, center_ft[1] + r_inner_wall_ft * ury))
    white_mat = MATERIALS["lamp_white"]

    # 1. Reader-side vertical drop pipe + cantilevered horizontal under-desk support bar spanning over parapet
    add_polytube_m(
        mesh,
        [
            (ox + 0.042 * sx, oy + 0.042 * sy, z_floor_m + 0.18),
            (ox + 0.042 * sx, oy + 0.042 * sy, z_floor_m + 0.705),
            (ox + 0.560 * sx, oy + 0.560 * sy, z_floor_m + 0.705),
        ],
        0.012,
        white_mat,
        sides=8,
    )
    # Continuation of horizontal bar back across the parapet gap to the outer birch guard rail
    add_polytube_m(
        mesh,
        [
            (ox - 0.160 * sx, oy - 0.160 * sy, z_floor_m + 0.705),
            (ox + 0.042 * sx, oy + 0.042 * sy, z_floor_m + 0.705),
        ],
        0.012,
        white_mat,
        sides=8,
    )
    # 2. Vertical pipe riser anchored into the lowered parapet wall cap supporting the floating desk plane (`22-a22` Det. 3)
    add_polytube_m(
        mesh,
        [
            (ox - 0.095 * sx, oy - 0.095 * sy, z_floor_m + 0.640),
            (ox - 0.095 * sx, oy - 0.095 * sy, z_floor_m + 0.725),
        ],
        0.013,
        white_mat,
        sides=8,
    )
    # 3. Outer well-side vertical standoff pipe supporting the floating desk & curved birch rail (`MZ-08`)
    #    Stops cleanly flush beneath the floating desk/rail (`+0.735 m`) so it never pokes through the linoleum top!
    add_polytube_m(
        mesh,
        [
            (ox - 0.165 * sx, oy - 0.165 * sy, z_floor_m + 0.640),
            (ox - 0.165 * sx, oy - 0.165 * sy, z_floor_m + 0.735),
        ],
        0.012,
        white_mat,
        sides=8,
    )
    # 4. Two horizontal wall-mounting standoff pipes bolted to reader-side parapet plaster (`IMG_5143`, `22-a22` Det. 3)
    for z_lug in (0.22, 0.48):
        add_polytube_m(
            mesh,
            [(ox, oy, z_floor_m + z_lug), (ox + 0.045 * sx, oy + 0.045 * sy, z_floor_m + z_lug)],
            0.010,
            white_mat,
            sides=6,
        )

    if not _baking_proto:
        dir_deg = deg if seat_sign > 0 else (deg + 180.0)
        mark_web_instance(mesh, start_idx, "counter_wall_bracket", ox, oy, z_floor_m, math.radians(dir_deg))


# =============================================================================
# ALVAR AALTO CAST-BRONZE ENTRANCE DOOR PULL & PANIC PUSH BAR (MOUNT ANGEL)
# =============================================================================

# Canonical centerline samples `(u_m, w_m, rad_uw_m)` in local door-handle coordinates:
#   u = lateral distance projecting OVER THE GLASS away from the stile inner edge (0..0.087 m)
#   w = vertical height from base of handle (`z_floor + 0.885 m`) to top of upper knuckle (`+0.305 m`)
# Calibrated directly from Nov 20, 2026 macro field-survey photos (`20261120_121148/121159.jpg`).
AALTO_PULL_CURVE_M: tuple[tuple[float, float, float], ...] = (
    (0.006, 0.295, 0.0096),  # emerges horizontally from top of vertical cast-bronze spine
    (0.017, 0.301, 0.0104),  # upper knuckle crown
    (0.032, 0.300, 0.0110),  # outer top curve of bulbous thumb-knuckle
    (0.042, 0.289, 0.0110),  # outer apex of upper knuckle
    (0.042, 0.274, 0.0102),  # underside of upper knuckle
    (0.035, 0.256, 0.0086),  # signature Aalto pinched waist below thumb-knuckle
    (0.039, 0.234, 0.0088),  # start of long diagonal downward sweep
    (0.047, 0.204, 0.0090),
    (0.056, 0.170, 0.0092),
    (0.065, 0.134, 0.0095),
    (0.074, 0.098, 0.0098),
    (0.082, 0.066, 0.0102),  # lower flare over door glass
    (0.087, 0.041, 0.0108),  # widest bottom outer reach (~3.4" over glass)
    (0.083, 0.022, 0.0106),  # generous lower U-bend outer heel
    (0.070, 0.011, 0.0100),
    (0.052, 0.009, 0.0096),  # lower horizontal return
    (0.034, 0.014, 0.0092),  # subtle Aalto concave underside scallop
    (0.018, 0.014, 0.0092),
    (0.006, 0.012, 0.0096),  # joins seamlessly into base of vertical cast-bronze spine
)


def add_aalto_door_pull_ft(
    mesh,
    stile_inner_x_ft: float,
    door_y_ft: float,
    z_floor_m: float,
    *,
    wing_dir_x: int = -1,
    face_dir_y: int = -1,
    door_half_thick_ft: float = 0.10,
    with_lock_cylinder: bool = False,
    is_furniture: bool = False,
):
    """
    Alvar Aalto's sculptural cast-bronze Mount Angel entrance door pull (`20261120_121148/121159.jpg`):
      - Vertical flat mounting flange on the dark-bronze stile with 3 round-head screws
      - Vertical notched cast-bronze spine fin along the stile/glass boundary
      - Swept asymmetric wing/harp grip bar projecting laterally over the door glass (`wing_dir_x`)
        with bulbous upper thumb-knuckle, pinched waist, diagonal taper, and scalloped lower return
      - Optional round satin-brass mortise lock cylinder centered on the stile 4.5" above the flange.
    """
    x0 = stile_inner_x_ft * FT_TO_M
    y0 = (door_y_ft + face_dir_y * door_half_thick_ft) * FT_TO_M
    z_bot = z_floor_m + 0.885
    flip = (wing_dir_x * face_dir_y) < 0

    bronze = {**MATERIALS["aalto_bronze"], "smooth": True}
    bronze_flat = dict(MATERIALS["aalto_bronze"])
    screw_mat = {**MATERIALS["railing_bronze"], "smooth": True}
    brass = {**MATERIALS["brass"], "smooth": True}
    dark = dict(MATERIALS["mullion_bronze"])
    if is_furniture:
        for m in (bronze, bronze_flat, screw_mat, brass, dark):
            m["furniture"] = True

    def _pt(u: float, v: float, w: float) -> tuple[float, float, float]:
        return (x0 + wing_dir_x * u, y0 + face_dir_y * v, z_bot + w)

    def _q(p0, p1, p2, p3, mat):
        if flip:
            add_quad(mesh, p0, p3, p2, p1, mat)
        else:
            add_quad(mesh, p0, p1, p2, p3, mat)

    def _t(p0, p1, p2, mat):
        if flip:
            add_tri(mesh, p0, p2, p1, mat)
        else:
            add_tri(mesh, p0, p1, p2, mat)

    def _lbox(u0: float, u1: float, v0: float, v1: float, w0: float, w1: float, mat):
        a000 = _pt(u0, v0, w0)
        a100 = _pt(u1, v0, w0)
        a110 = _pt(u1, v1, w0)
        a010 = _pt(u0, v1, w0)
        a001 = _pt(u0, v0, w1)
        a101 = _pt(u1, v0, w1)
        a111 = _pt(u1, v1, w1)
        a011 = _pt(u0, v1, w1)
        _q(a000, a010, a110, a100, mat)  # -w
        _q(a001, a101, a111, a011, mat)  # +w
        _q(a000, a100, a101, a001, mat)  # -v
        _q(a100, a110, a111, a101, mat)  # +u
        _q(a110, a010, a011, a111, mat)  # +v
        _q(a010, a000, a001, a011, mat)  # -u

    def _ldisc_v(uc: float, wc: float, r: float, v0: float, v1: float, mat, sides: int = 12):
        ring0 = []
        ring1 = []
        for k in range(sides):
            ang = 2.0 * math.pi * k / sides
            du = r * math.cos(ang)
            dw = r * math.sin(ang)
            ring0.append(_pt(uc + du, v0, wc + dw))
            ring1.append(_pt(uc + du, v1, wc + dw))
        c0 = _pt(uc, v0, wc)
        c1 = _pt(uc, v1, wc)
        for k in range(sides):
            kn = (k + 1) % sides
            _q(ring0[k], ring1[k], ring1[kn], ring0[kn], mat)
            _t(c0, ring0[k], ring0[kn], mat)
            _t(c1, ring1[kn], ring1[k], mat)

    # 1. Flat vertical mounting flange on dark-bronze stile + 3 domed mounting screws
    _lbox(-0.032, 0.002, -0.002, 0.007, 0.004, 0.252, bronze_flat)
    screw_dome = {**MATERIALS["aalto_bronze"], "smooth": True}
    if is_furniture:
        screw_dome["furniture"] = True
    for w_scr in (0.022, 0.128, 0.234):
        _ldisc_v(-0.017, w_scr, 0.0062, 0.006, 0.009, screw_mat, sides=12)
        _ldisc_v(-0.017, w_scr, 0.0048, 0.0085, 0.012, screw_dome, sides=12)

    # 2. Notched vertical cast-bronze spine wall along the stile/glass boundary
    _lbox(0.000, 0.017, -0.002, 0.052, 0.000, 0.284, bronze_flat)
    _lbox(0.000, 0.014, -0.002, 0.036, 0.284, 0.306, bronze_flat)

    # 3. Sculptural asymmetric wing/harp grip bar (Catmull-Rom dense smooth sweep, heavy cast section)
    ctrl = AALTO_PULL_CURVE_M
    pts: list[tuple[float, float, float]] = []
    n_ctrl = len(ctrl)
    sub_steps = 2  # 2 sub-segments per span -> 37 smooth stations for zero macro faceting
    for idx in range(n_ctrl - 1):
        p0 = ctrl[max(0, idx - 1)]
        p1 = ctrl[idx]
        p2 = ctrl[idx + 1]
        p3 = ctrl[min(n_ctrl - 1, idx + 2)]
        k_max = sub_steps if idx < n_ctrl - 2 else sub_steps + 1
        for ks in range(k_max):
            s = ks / float(sub_steps)
            s2 = s * s
            s3 = s2 * s
            vals = []
            for d in range(3):
                v = 0.5 * (
                    (2.0 * p1[d])
                    + (-p0[d] + p2[d]) * s
                    + (2.0 * p0[d] - 5.0 * p1[d] + 4.0 * p2[d] - p3[d]) * s2
                    + (-p0[d] + 3.0 * p1[d] - 3.0 * p2[d] + p3[d]) * s3
                )
                vals.append(v)
            pts.append((vals[0], vals[1], vals[2] * 1.18))

    n_pts = len(pts)
    n_seg = 12
    v_mid = 0.034
    half_v = 0.0225

    # Superellipse cross-section in local (normal_uw, dv) space
    sec_angles = [2.0 * math.pi * k / n_seg for k in range(n_seg)]
    sec_shape = []
    for ang in sec_angles:
        ca, sa = math.cos(ang), math.sin(ang)
        # Soft squircle exponent (0.78) gives Aalto's crisp tactile cast-bronze grip crown
        su = math.copysign(abs(ca) ** 0.78, ca)
        sv = math.copysign(abs(sa) ** 0.78, sa)
        sec_shape.append((su, sv))

    rings: list[list[tuple[float, float, float]]] = []
    for i, (cu, cw, ruw) in enumerate(pts):
        if i == 0:
            tu, tw = pts[1][0] - cu, pts[1][1] - cw
        elif i == n_pts - 1:
            tu, tw = cu - pts[i - 1][0], cw - pts[i - 1][1]
        else:
            tu, tw = pts[i + 1][0] - pts[i - 1][0], pts[i + 1][1] - pts[i - 1][1]
        tlen = max(1e-9, math.hypot(tu, tw))
        tu, tw = tu / tlen, tw / tlen
        # In-plane normal pointing outward along (+tw, -tu)
        nu, nw = tw, -tu
        ring = []
        for su, sv in sec_shape:
            pu = cu + nu * (ruw * su)
            pw = cw + nw * (ruw * su)
            pv = v_mid + half_v * sv
            ring.append(_pt(pu, pv, pw))
        rings.append(ring)

    for i in range(n_pts - 1):
        r0 = rings[i]
        r1 = rings[i + 1]
        for k in range(n_seg):
            kn = (k + 1) % n_seg
            _q(r0[k], r0[kn], r1[kn], r1[k], bronze)

    # Cap both ends cleanly inside the vertical bronze spine
    c_start = _pt(pts[0][0], v_mid, pts[0][1])
    c_end = _pt(pts[-1][0], v_mid, pts[-1][1])
    for k in range(n_seg):
        kn = (k + 1) % n_seg
        _t(c_start, rings[0][kn], rings[0][k], bronze)
        _t(c_end, rings[-1][k], rings[-1][kn], bronze)

    # 4. Optional round satin-brass mortise lock cylinder centered on stile 4.5" above flange
    if with_lock_cylinder:
        u_lock, w_lock = -0.027, 0.375
        _ldisc_v(u_lock, w_lock, 0.019, -0.002, 0.007, bronze_flat, sides=14)
        _ldisc_v(u_lock, w_lock, 0.0135, 0.005, 0.0095, brass, sides=14)
        _lbox(u_lock - 0.0014, u_lock + 0.0014, 0.0090, 0.0102, w_lock - 0.006, w_lock + 0.005, dark)


def add_aalto_door_pushbar_ft(
    mesh,
    x_left_stile_ft: float,
    x_right_stile_ft: float,
    door_y_ft: float,
    z_floor_m: float,
    *,
    face_dir_y: int = 1,
    door_half_thick_ft: float = 0.10,
    is_furniture: bool = False,
):
    """Horizontal brushed-bronze panic push bar spanning the interior push face of glazed doors."""
    y_face = (door_y_ft + face_dir_y * door_half_thick_ft) * FT_TO_M
    y_bar = y_face + face_dir_y * 0.056
    z_bar = z_floor_m + 0.995
    x0 = x_left_stile_ft * FT_TO_M
    x1 = x_right_stile_ft * FT_TO_M
    bronze = {**MATERIALS["aalto_bronze"], "smooth": True}
    dark = dict(MATERIALS["mullion_bronze"])
    if is_furniture:
        bronze["furniture"] = True
        dark["furniture"] = True

    # Two slim vertical bronze mounting stanchions on left & right stiles
    for xs in (x0, x1):
        add_box_m(
            mesh,
            xs - 0.014,
            min(y_face, y_bar),
            z_bar - 0.036,
            xs + 0.014,
            max(y_face, y_bar),
            z_bar + 0.036,
            dark,
        )
    # Continuous horizontal round bronze push bar spanning glass width
    add_polytube_m(mesh, [(x0, y_bar, z_bar), (x1, y_bar, z_bar)], 0.0125, bronze, sides=10)


def add_artek_stool_60(
    mesh,
    pt_ft: tuple[float, float],
    z_floor_m: float,
    rot_deg: float = 0.0,
    *,
    _baking_proto: bool = False,
):
    """Alvar Aalto Artek Stool 60: 3-legged bent-birch backless reading stool (`Angel-090508` Level 3 counter)."""
    start_idx = len(mesh.faces)
    birch = {**MATERIALS["birch_wood"], "furniture": True}
    lino = {**MATERIALS["black_linoleum"], "furniture": True}

    add_cylinder_ft(mesh, pt_ft, 0.175 / FT_TO_M, z_floor_m + 0.422, z_floor_m + 0.448, birch, sides=32)
    add_cylinder_ft(mesh, pt_ft, 0.168 / FT_TO_M, z_floor_m + 0.448, z_floor_m + 0.458, lino, sides=32)

    cx, cy = xy_m(pt_ft)
    # 3 steam-bent "Aalto knee" L-legs at 120° (the 4-legged E60 is a different model)
    for k in range(3):
        ang = math.radians(rot_deg + 60.0 + 120.0 * k)
        ca, sa = math.cos(ang), math.sin(ang)
        leg_pts = [
            (cx + 0.178 * ca, cy + 0.178 * sa, z_floor_m),
            (cx + 0.166 * ca, cy + 0.166 * sa, z_floor_m + 0.390),
            (cx + 0.132 * ca, cy + 0.132 * sa, z_floor_m + 0.428),
            (cx + 0.075 * ca, cy + 0.075 * sa, z_floor_m + 0.432),
        ]
        add_polytube_m(mesh, leg_pts, 0.015, birch, sides=6)

    if not _baking_proto:
        mark_web_instance(mesh, start_idx, "artek_stool_60", cx, cy, z_floor_m, math.radians(rot_deg))


def add_artek_chair_69(
    mesh,
    pt_ft: tuple[float, float],
    facing_deg: float,
    z_floor_m: float,
    *,
    _baking_proto: bool = False,
):
    """
    Alvar Aalto Artek 69 reading chair (`IMG_5143` Mezzanine outer-arc workstations):
      - Wide cushioned matte-black circular seat over birch seat ring
      - 2 front steam-bent birch L-legs
      - 2 rear splayed birch legs rising continuously into side-bolted backrest uprights
      - Curved steam-bent birch backrest rail hugging the reader's back.
    """
    start_idx = len(mesh.faces)
    birch = {**MATERIALS["birch_wood"], "furniture": True}
    cushion = {**MATERIALS["black_linoleum"], "furniture": True}

    # Seat frame & matte-black upholstered seat cushion
    add_cylinder_ft(mesh, pt_ft, 0.205 / FT_TO_M, z_floor_m + 0.405, z_floor_m + 0.432, birch, sides=32)
    add_cylinder_ft(mesh, pt_ft, 0.215 / FT_TO_M, z_floor_m + 0.432, z_floor_m + 0.465, cushion, sides=32)

    cx, cy = xy_m(pt_ft)
    # 2 Front steam-bent birch L-legs (+/- 42 deg from facing direction)
    for d_ang in (-42.0, 42.0):
        ang = math.radians(facing_deg + d_ang)
        ca, sa = math.cos(ang), math.sin(ang)
        front_leg = [
            (cx + 0.218 * ca, cy + 0.218 * sa, z_floor_m),
            (cx + 0.198 * ca, cy + 0.198 * sa, z_floor_m + 0.392),
            (cx + 0.135 * ca, cy + 0.135 * sa, z_floor_m + 0.418),
        ]
        add_polytube_m(mesh, front_leg, 0.016, birch, sides=6)

    # 2 Rear splayed birch legs + continuous backrest uprights (+/- 145 deg from facing direction)
    for d_ang in (-145.0, 145.0):
        ang = math.radians(facing_deg + d_ang)
        ca, sa = math.cos(ang), math.sin(ang)
        rear_stile = [
            (cx + 0.248 * ca, cy + 0.248 * sa, z_floor_m),
            (cx + 0.208 * ca, cy + 0.208 * sa, z_floor_m + 0.420),
            (cx + 0.232 * ca, cy + 0.232 * sa, z_floor_m + 0.768),
        ]
        add_polytube_m(mesh, rear_stile, 0.017, birch, sides=6)

    # Curved steam-bent birch backrest band spanning 114 deg across rear uprights (`IMG_5143`)
    add_arc_band_ft(
        mesh,
        pt_ft,
        0.214 / FT_TO_M,
        0.232 / FT_TO_M,
        facing_deg + 123.0,
        facing_deg + 237.0,
        z_floor_m + 0.665,
        z_floor_m + 0.772,
        birch,
        steps=7,
    )

    if not _baking_proto:
        mark_web_instance(mesh, start_idx, "artek_chair_69", cx, cy, z_floor_m, math.radians(facing_deg))


def _add_extruded_section_3d_ft(
    mesh,
    profile_2d_ft: list[tuple[float, float]],
    p0_ft: tuple[float, float, float],
    p1_ft: tuple[float, float, float],
    attrs: dict,
    up_vec: tuple[float, float, float] = (0.0, 0.0, 1.0),
) -> None:
    """
    Extrude a closed 2D cross-section (`(u_ft, v_ft)` in local right/up feet)
    strictly watertight (2-manifold, `unpaired = 0`) along the 3D segment `p0_ft -> p1_ft`.
    """
    p0 = (m_ft(p0_ft[0]), m_ft(p0_ft[1]), m_ft(p0_ft[2]))
    p1 = (m_ft(p1_ft[0]), m_ft(p1_ft[1]), m_ft(p1_ft[2]))
    dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    seg_len = math.sqrt(dx * dx + dy * dy + dz * dz)
    if seg_len < 1e-5:
        return
    fx, fy, fz = dx / seg_len, dy / seg_len, dz / seg_len

    ux, uy, uz = up_vec
    ul = math.sqrt(ux * ux + uy * uy + uz * uz)
    if ul < 1e-6:
        ux, uy, uz = 0.0, 0.0, 1.0
    else:
        ux, uy, uz = ux / ul, uy / ul, uz / ul

    # right = fwd x up; if nearly collinear, fall back to +X world reference
    rx = fy * uz - fz * uy
    ry = fz * ux - fx * uz
    rz = fx * uy - fy * ux
    rl = math.sqrt(rx * rx + ry * ry + rz * rz)
    if rl < 1e-4:
        ux, uy, uz = 1.0, 0.0, 0.0
        rx = fy * uz - fz * uy
        ry = fz * ux - fx * uz
        rz = fx * uy - fy * ux
        rl = math.sqrt(rx * rx + ry * ry + rz * rz)
    rx, ry, rz = rx / rl, ry / rl, rz / rl

    # Orthonormal local up = right x fwd so (right, up, fwd) is strictly right-handed
    vx = ry * fz - rz * fy
    vy = rz * fx - rx * fz
    vz = rx * fy - ry * fx

    prof_m = [(m_ft(u), m_ft(v)) for u, v in profile_2d_ft]
    ccw_pts, tris = triangulate_polygon_2d(prof_m)
    if len(ccw_pts) < 3 or not tris:
        return

    ring0: list[tuple[float, float, float]] = []
    ring1: list[tuple[float, float, float]] = []
    for u_m, v_m in ccw_pts:
        ox = u_m * rx + v_m * vx
        oy = u_m * ry + v_m * vy
        oz = u_m * rz + v_m * vz
        ring0.append((p0[0] + ox, p0[1] + oy, p0[2] + oz))
        ring1.append((p1[0] + ox, p1[1] + oy, p1[2] + oz))

    for i0, i1, i2 in tris:
        add_tri(mesh, ring0[i0], ring0[i2], ring0[i1], attrs)  # start cap (-fwd)
        add_tri(mesh, ring1[i0], ring1[i1], ring1[i2], attrs)  # end cap (+fwd)

    n = len(ccw_pts)
    for i in range(n):
        j = (i + 1) % n
        add_quad(mesh, ring0[i], ring0[j], ring1[j], ring1[i], attrs)


def add_wide_flange_beam_ft(
    mesh,
    p0_ft: tuple[float, float, float],
    p1_ft: tuple[float, float, float],
    depth_in: float,
    flange_w_in: float,
    web_t_in: float,
    flange_t_in: float,
    attrs: dict,
    *,
    up_vec: tuple[float, float, float] = (0.0, 0.0, 1.0),
    top_align: bool = False,
) -> None:
    """Build a watertight 12-vertex AISC wide-flange (WF / I) structural steel beam along `p0_ft -> p1_ft`."""
    d = depth_in / 12.0
    bf = flange_w_in / 12.0
    tw = max(0.015, web_t_in / 12.0)
    tf = max(0.02, min(d * 0.42, flange_t_in / 12.0))
    hw = bf * 0.5
    htw = tw * 0.5
    v_top = 0.0 if top_align else d * 0.5
    v_bot = -d if top_align else -d * 0.5
    profile = [
        (-hw, v_bot),
        (hw, v_bot),
        (hw, v_bot + tf),
        (htw, v_bot + tf),
        (htw, v_top - tf),
        (hw, v_top - tf),
        (hw, v_top),
        (-hw, v_top),
        (-hw, v_top - tf),
        (-htw, v_top - tf),
        (-htw, v_bot + tf),
        (-hw, v_bot + tf),
    ]
    _add_extruded_section_3d_ft(mesh, profile, p0_ft, p1_ft, attrs, up_vec=up_vec)


def add_steel_channel_ft(
    mesh,
    p0_ft: tuple[float, float, float],
    p1_ft: tuple[float, float, float],
    depth_in: float,
    flange_w_in: float,
    web_t_in: float,
    flange_t_in: float,
    attrs: dict,
    *,
    up_vec: tuple[float, float, float] = (0.0, 0.0, 1.0),
    flip_x: bool = False,
    top_align: bool = False,
) -> None:
    """Build a watertight 8-vertex AISC structural steel channel (C-section) along `p0_ft -> p1_ft`."""
    d = depth_in / 12.0
    bf = flange_w_in / 12.0
    tw = max(0.015, web_t_in / 12.0)
    tf = max(0.02, min(d * 0.42, flange_t_in / 12.0))
    hw = bf * 0.5
    v_top = 0.0 if top_align else d * 0.5
    v_bot = -d if top_align else -d * 0.5
    profile = [
        (-hw, v_bot),
        (hw, v_bot),
        (hw, v_bot + tf),
        (-hw + tw, v_bot + tf),
        (-hw + tw, v_top - tf),
        (hw, v_top - tf),
        (hw, v_top),
        (-hw, v_top),
    ]
    if flip_x:
        profile = [(-u, v) for u, v in reversed(profile)]
    _add_extruded_section_3d_ft(mesh, profile, p0_ft, p1_ft, attrs, up_vec=up_vec)


def add_steel_angle_ft(
    mesh,
    p0_ft: tuple[float, float, float],
    p1_ft: tuple[float, float, float],
    leg_v_in: float,
    leg_h_in: float,
    thick_in: float,
    attrs: dict,
    *,
    up_vec: tuple[float, float, float] = (0.0, 0.0, 1.0),
    flip_x: bool = False,
    flip_y: bool = False,
) -> None:
    """Build a watertight 6-vertex AISC structural steel L-angle along `p0_ft -> p1_ft`."""
    lv = leg_v_in / 12.0
    lh = leg_h_in / 12.0
    t = max(0.015, min(min(lv, lh) * 0.45, thick_in / 12.0))
    u0 = -lh * 0.5
    v0 = -lv * 0.5
    profile = [
        (u0, v0),
        (u0 + lh, v0),
        (u0 + lh, v0 + t),
        (u0 + t, v0 + t),
        (u0 + t, v0 + lv),
        (u0, v0 + lv),
    ]
    if flip_x:
        profile = [(-u, v) for u, v in reversed(profile)]
    if flip_y:
        profile = [(u, -v) for u, v in reversed(profile)]
    _add_extruded_section_3d_ft(mesh, profile, p0_ft, p1_ft, attrs, up_vec=up_vec)


def add_steel_pipe_col_ft(
    mesh,
    pt_ft: tuple[float, float],
    outer_diam_in: float,
    z0_m: float,
    z1_m: float,
    attrs: dict,
    sides: int = 12,
) -> None:
    """Build a watertight vertical round steel pipe column (`outer_diam_in` inches)."""
    add_cylinder_ft(mesh, pt_ft, outer_diam_in / 24.0, z0_m, z1_m, attrs, sides=sides)


def build_component_prototypes() -> dict[str, object]:
    """
    Build canonical origin-space IngeTrazo Mesh prototypes for every instanced
    furniture, lighting, and modular bookcase/book component in the WebGL2 scene.
    """
    from core.mesh import Mesh

    protos: dict[str, object] = {}

    # 1. Artek Stool 60
    m = Mesh()
    add_artek_stool_60(m, (0.0, 0.0), 0.0, rot_deg=0.0, _baking_proto=True)
    protos["artek_stool_60"] = m

    # 2. Artek Chair 69
    m = Mesh()
    add_artek_chair_69(m, (0.0, 0.0), facing_deg=0.0, z_floor_m=0.0, _baking_proto=True)
    protos["artek_chair_69"] = m

    # 3. Alvar Aalto Curved-Parapet Mushroom Lamp
    m = Mesh()
    add_aalto_parapet_lamp(m, (0.0, 0.0), 0.0, 0.0, 0.0, inward_sign=1, _baking_proto=True)
    protos["aalto_parapet_lamp"] = m

    # 4. Alvar Aalto Linear Stairwell-Parapet Lamp
    m = Mesh()
    add_aalto_linear_parapet_lamp(m, (0.0, 0.0), 0.0, 0.0, _baking_proto=True)
    protos["aalto_linear_parapet_lamp"] = m

    # 5. White Painted Steel Reading-Counter Wall Bracket
    m = Mesh()
    add_counter_wall_bracket(m, (0.0, 0.0), 0.0, 0.0, 0.0, seat_sign=1, _baking_proto=True)
    protos["counter_wall_bracket"] = m

    # 6. Unit Architectural Box [-0.5, +0.5]^3 m (bookcase boards, slats, book clusters)
    half_ft = 0.5 / FT_TO_M
    unit_sq = [(-half_ft, -half_ft), (half_ft, -half_ft), (half_ft, half_ft), (-half_ft, half_ft)]
    m = Mesh()
    add_extruded_polygon_ft(m, unit_sq, -0.5, 0.5, {"color": (1.0, 1.0, 1.0), "furniture": True})
    protos["unit_box"] = m

    # 7. Unit Slate-Top Bookcase Canopy [-0.5, +0.5]^3 m (slate-grey laminate top, birch edge/underside)
    m = Mesh()
    add_extruded_polygon_ft(
        m,
        unit_sq,
        -0.5,
        0.5,
        {**MATERIALS["stack_canopy_grey"], "furniture": True},
        {**MATERIALS["birch_wood"], "furniture": True},
        {**MATERIALS["birch_wood"], "furniture": True},
    )
    protos["unit_box_slate_top"] = m

    return protos

