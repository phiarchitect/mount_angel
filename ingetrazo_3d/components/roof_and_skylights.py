"""
Layer 7: Dual-Scoop Daylight Roof, Copper Fascia & 12 Conical Lanterns (`7_Roof_And_Daylight_Scoop`).

Models Alvar Aalto's celebrated Mount Angel daylighting roof system:
  1. Curved Central North Daylight Monitor Scoop (R = 24.0..39.6 ft, peak +6.55 m):
     - Copper-clad curved exterior shell + copper ridge & sill flashings
     - Smooth concave white plaster interior reflector vault
     - Closed 2-manifold steep North-facing skylight glazing with 19 radial aluminum mullions
     - Watertight 8-vertex copper/plaster end-cheek gable walls (`Sheet 18-a18 Detail 4`)
       sealing flush against the curved vault, glazing, curb, fan roof, and step parapet!
  2. High North Perimeter Fan Roof (+4.65 m with 1.20 m / 3'-11" plenum, sweeping upward
     to +4.95 m along the 4 faceted North Curtain-Wall Bays): mitered cleanly into the acute
     East & West prows, with upward daylight-scoop ceiling soffit (+4.62 m).
  3. Lower South Wing Built-up Roof (+3.86 m, 0.56 m structural thickness!), continuous Buff-Brick +
     Copper-Capped Clerestory Step Walls rising up to +4.83 m, Taller SE Auditorium Dark-Membrane
     Roof (+5.69 m, 0.64 m slab!), Authentic Radial Wood-Slatted Sector Ceiling with circumferential
     joint ring, and 12 Conical Roof Skylight Lanterns!
"""

from __future__ import annotations

import math

from phiarchitect.mountangel.vectors import (
    AaltoGeometry,
    arc_pts,
    get_north_perimeter_with_pockets_ft,
    polar_pt,
)

from .primitives import (
    FT_TO_M,
    MATERIALS,
    add_arc_band_ft,
    add_cylinder_ft,
    add_extruded_polygon_ft,
    add_extruded_polygon_with_holes_ft,
    add_frustum_ft,
    add_oriented_box_ft,
    add_quad,
    add_tri,
    add_wall_strip_ft,
    as_concrete,
    create_scene_group,
    m_ft,
    mark_web_instance,
    offset_polyline_right_ft,
    triangulate_polygon_2d,
    xy_m,
)


def _add_instanced_slat_ft(
    mesh,
    center_ft: tuple[float, float],
    length_ft: float,
    width_ft: float,
    angle_deg: float,
    z0_m: float,
    z1_m: float,
    attrs: dict,
) -> None:
    """Emit a watertight oriented ceiling slat box and register it as a GPU `unit_box` instance."""
    start_idx = len(mesh.faces)
    add_oriented_box_ft(mesh, center_ft, length_ft, width_ft, angle_deg, z0_m, z1_m, attrs)
    mark_web_instance(
        mesh,
        start_idx,
        "unit_box",
        center_ft[0] * FT_TO_M,
        center_ft[1] * FT_TO_M,
        0.5 * (z0_m + z1_m),
        math.radians(angle_deg),
        length_ft * FT_TO_M,
        width_ft * FT_TO_M,
        z1_m - z0_m,
        color_rgb=attrs["color"],
    )


def _clip_vert_line_to_poly(x: float, poly: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Return sorted vertical `(y0, y1)` span segments of `x = const` inside a simple 2D polygon."""
    ys: list[float] = []
    n = len(poly)
    for i in range(n):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % n]
        if (x0 <= x < x1) or (x1 <= x < x0):
            t = (x - x0) / (x1 - x0)
            ys.append(y0 + t * (y1 - y0))
    ys.sort()
    spans: list[tuple[float, float]] = []
    for k in range(0, len(ys) - 1, 2):
        if ys[k + 1] - ys[k] > 0.15:
            spans.append((ys[k], ys[k + 1]))
    return spans


def _ray_segment_dist_ft(
    origin: tuple[float, float],
    deg: float,
    a: tuple[float, float],
    b: tuple[float, float],
) -> float | None:
    """Intersect ray from `origin` at `deg` with line segment `a -> b`; return distance in ft."""
    rad = math.radians(deg)
    dx, dy = math.cos(rad), math.sin(rad)
    sx, sy = b[0] - a[0], b[1] - a[1]
    denom = dx * sy - dy * sx
    if abs(denom) < 1e-8:
        return None
    qpx, qpy = a[0] - origin[0], a[1] - origin[1]
    t = (qpx * sy - qpy * sx) / denom
    u = (qpx * dy - qpy * dx) / denom
    if t > 1.0 and -0.005 <= u <= 1.005:
        return t
    return None


def _fan_outer_radius_at_angle(deg: float, chain: list[tuple[float, float]]) -> float:
    """Distance from WP3A along `deg` to the inward-offset Fan Roof centerline boundary."""
    G = AaltoGeometry
    best = None
    for idx in range(len(chain) - 1):
        d = _ray_segment_dist_ft(G.WP3A, deg, chain[idx], chain[idx + 1])
        if d is not None and (best is None or d < best):
            best = d
    return best if best is not None else 82.0


def _add_scoop_end_cheek_solid(
    mesh,
    center_ft: tuple[float, float],
    end_deg: float,
    cheek_rz_m: list[tuple[float, float]],
    s0_m: float,
    s1_m: float,
    s0_attrs: dict,
    s1_attrs: dict,
    rim_attrs: dict,
    bottom_rim_attrs: dict | None = None,
):
    """
    Extrude a closed 2D `(r_m, z_m)` profile along tangential normal `n = (sin(deg), -cos(deg), 0)`
    from `s0_m` to `s1_m` as a 100% watertight 2-manifold solid (`unpaired = 0`).
    When `bottom_rim_attrs` is given, downward-facing interior bottom rim segments (`r1 > r0`
    around a CCW `(r, z)` loop) use `bottom_rim_attrs` so exterior copper never bleeds into
    the interior white plaster skylight well.
    """
    cx_m, cy_m = xy_m(center_ft)
    rad = math.radians(end_deg)
    urx, ury = math.cos(rad), math.sin(rad)
    nx, ny = ury, -urx  # +n = u_r x +Z (points in -deg tangential direction)

    ccw_rz, tris = triangulate_polygon_2d(cheek_rz_m)
    if len(ccw_rz) < 3:
        return

    def pt3(r_m: float, z_m: float, s_m: float) -> tuple[float, float, float]:
        return (cx_m + r_m * urx + s_m * nx, cy_m + r_m * ury + s_m * ny, z_m)

    # +n cap at s1_m and -n cap at s0_m
    for i0, i1, i2 in tris:
        r0, z0 = ccw_rz[i0]
        r1, z1 = ccw_rz[i1]
        r2, z2 = ccw_rz[i2]
        add_tri(mesh, pt3(r0, z0, s1_m), pt3(r1, z1, s1_m), pt3(r2, z2, s1_m), s1_attrs)
        add_tri(mesh, pt3(r0, z0, s0_m), pt3(r2, z2, s0_m), pt3(r1, z1, s0_m), s0_attrs)

    # Outward-normal perimeter rim quads around CCW `(r_m, z_m)` loop
    m = len(ccw_rz)
    for i in range(m):
        r0, z0 = ccw_rz[i]
        r1, z1 = ccw_rz[(i + 1) % m]
        edge_attrs = bottom_rim_attrs if (bottom_rim_attrs is not None and (r1 - r0) > 1e-4) else rim_attrs
        add_quad(mesh, pt3(r0, z0, s0_m), pt3(r1, z1, s0_m), pt3(r1, z1, s1_m), pt3(r0, z0, s1_m), edge_attrs)


def _add_revolved_profile_solid_ft(
    mesh,
    center_ft: tuple[float, float],
    deg0: float,
    deg1: float,
    n_steps: int,
    rz_ft_m: list[tuple[float, float]],
    edge_attrs: list[dict],
    cap0_attrs: dict,
    cap1_attrs: dict,
) -> None:
    """
    Revolve a strictly CCW closed 2D `(r_ft, z_m)` profile around `center_ft` from `deg0` to `deg1`
    as a 100% watertight 2-manifold solid (`unpaired = 0`, outward normals on all side quads & caps).
    `edge_attrs[k]` supplies the material dict for edge `k -> (k + 1) % m`.
    """
    rz_m = [(m_ft(r_ft), z_m) for r_ft, z_m in rz_ft_m]
    m = len(rz_m)
    if m < 3 or len(edge_attrs) != m:
        raise ValueError("rz_ft_m and edge_attrs must have equal length >= 3")
    area2 = sum(rz_m[k][0] * rz_m[(k + 1) % m][1] - rz_m[(k + 1) % m][0] * rz_m[k][1] for k in range(m))
    if area2 <= 0.0:
        raise ValueError(f"Revolved profile must be strictly CCW in (r, z); got 2*area={area2:.6f}")

    ccw_rz, tris = triangulate_polygon_2d(rz_m)
    cx_m, cy_m = xy_m(center_ft)
    angles = [deg0 + (deg1 - deg0) * (i / n_steps) for i in range(n_steps + 1)]
    rings: list[list[tuple[float, float, float]]] = []
    for ang in angles:
        rad = math.radians(ang)
        ca, sa = math.cos(rad), math.sin(rad)
        rings.append([(cx_m + r_m * ca, cy_m + r_m * sa, z_m) for r_m, z_m in ccw_rz])

    for i in range(n_steps):
        r0 = rings[i]
        r1 = rings[i + 1]
        for k in range(m):
            kn = (k + 1) % m
            add_quad(mesh, r0[k], r1[k], r1[kn], r0[kn], edge_attrs[k])

    # East cap at deg0 (-u_theta outward) and West cap at deg1 (+u_theta outward)
    ring_start = rings[0]
    ring_end = rings[-1]
    for i0, i1, i2 in tris:
        add_tri(mesh, ring_start[i0], ring_start[i1], ring_start[i2], cap0_attrs)
        add_tri(mesh, ring_end[i0], ring_end[i2], ring_end[i1], cap1_attrs)


def build_roof_and_skylights(scene):
    grp = create_scene_group(scene, "7_Roof_And_Daylight_Scoop")
    mesh = grp.mesh
    G = AaltoGeometry

    z_fan_low = m_ft(G.Z_FAN_ROOF_LOW_FT)       # +4.65 m (+15'-3" Main Fan Roof Deck)
    z_fan_high = m_ft(G.Z_FAN_ROOF_HIGH_FT)     # +4.93 m (+16'-2" Outer North Perimeter Roof)
    z_fan_ceil = m_ft(G.Z_FAN_CEIL_FT)          # +3.45 m (+11'-4" Main Fan Reading Room Ceiling)
    z_s_ceil = m_ft(G.Z_SOUTH_CEIL_FT)          # +3.19 m (+10'-5 1/2" South Wing Interior Ceiling)
    z_south_rf = m_ft(G.Z_SOUTH_ROOF_FT)        # +4.17 m (+13'-8" Lower South Wing Roof Deck)
    z_s_par = m_ft(G.Z_SOUTH_PARAPET_FT)        # +4.57 m (+15'-0" South Wing Parapet Coping)
    z_aud_rf = m_ft(G.Z_AUDITORIUM_ROOF_FT)     # +5.44 m (+17'-10" Taller SE Auditorium Roof Deck)
    z_aud_par = m_ft(G.Z_AUDITORIUM_PARAPET_FT) # +5.88 m (+19'-3 3/8" Taller SE Auditorium Parapet Coping)
    z_par_n = m_ft(G.Z_FAN_PARAPET_N_FT)        # +5.47 m (+17'-11 3/8" North Fan Parapet Coping)
    z_ridge = m_ft(G.Z_SCOOP_RIDGE_FT)          # +6.50 m (+21'-4" Daylight Scoop Peak Ridge)
    z_lantern = m_ft(G.Z_LANTERN_TOP_FT)        # +4.98 m (+16'-4" Conical Skylight Lantern Peak)

    # =========================================================================
    # 1. CURVED CENTRAL NORTH DAYLIGHT MONITOR SCOOP (44° .. 159° around WP3A)
    #    Verified against Sheet 18-a18 Sec. 4, Sheet 48-s17 Det. D, Sheet 07-a7 Det. 8-10,
    #    Sheet 10-a10 RCP & homography-calibrated satellite ortho (`roof_tiers_aerial.jpg`):
    #      - Curved brick step parapet: R = 21'-10" (`R_SCOOP_STEP_WALL`), leaving 2'-4" gutter
    #      - Exterior copper back slope: STRAIGHT 19.5° pitched deck (`10'-7"`, R = 24'-2"..34'-9")
    #      - Interior reflector vault: smooth R = 7'-4" circular arc springing vertically from
    #        R = 28'-10" (`R_SCOOP_INNER`) + recessed `1'-0" x 10"` PLASTER COVE uplight trough
    #      - Ridge apex: R = 34'-9", ext. copper Z = +20'-3" (+6.172 m), steel bot +19'-8" (+5.994 m)
    #      - Steep North glazing: 52.4° slope (R = 34'-9"..37'-4.5", Z = +20'-1.8"..+16'-9"),
    #        19 mullions @ 4'-0" o.c. yielding nearly square 4'-0" x 4'-4" panes, CO-PLANAR
    #        with the sloped curb & outer splayed plaster coffer down to R = 41'-2" ceiling rim!
    # =========================================================================
    n_scoop = 36
    deg0, deg1 = 44.0, 159.0
    angles = [deg0 + (deg1 - deg0) * (i / n_scoop) for i in range(n_scoop + 1)]
    r_curb_top = G.R_SCOOP_GLASS_SILL   # 37'-4 1/2" (37.375 ft) skylight sill atop 52.4° curb
    r_curb_toe = G.R_SCOOP_CURB_TOE     # 38'-1 1/2" (38.125 ft) outer sloped curb toe at Fan Roof
    z_curb = m_ft(16.75)                # +16'-9" (+5.105 m) skylight sill curb top (`07-a7` Det. 8)
    z_copper_low = m_ft(16.50)          # +16'-6" (+5.029 m) low south copper curb (`9"` above Fan Roof)
    z_ridge_int = m_ft(G.Z_SCOOP_RIDGE_INT_FT) - 0.036  # +5.958 m (+19'-6.5" interior plaster ridge)
    z_cove_in = z_fan_ceil + 0.055      # +3.509 m recessed plaster light cove trough floor
    z_cove_lip = z_fan_ceil + m_ft(10.0 / 12.0)  # +3.708 m (+12'-2", 10" upturned plaster cove lip)

    # Interior co-planar 52.5° curb-to-coffer radius at `z_fan_low` so sill -> curb -> coffer -> 41'-2" is 1 laser plane!
    r_sill_in = r_curb_top - 0.35       # 37.025 ft interior plaster face directly under glazing sill
    r_coffer_top = r_sill_in + ((z_curb - z_fan_low) / (z_curb - z_fan_ceil)) * (G.R_SCOOP_OUTER - r_sill_in)

    scoop_cop_conc = as_concrete(MATERIALS["copper_roof"])
    plaster_conc = as_concrete(MATERIALS["white_plaster"])
    plaster_conc_smooth = {**plaster_conc, "smooth": True}
    soffit_conc = as_concrete(MATERIALS["white_soffit"])
    builtup_conc = as_concrete(MATERIALS["builtup_roof"])
    aud_rf_conc = as_concrete(MATERIALS["auditorium_roof"])
    brick_conc = as_concrete(MATERIALS["buff_brick"])

    # Closed CCW `(r_ft, z_m)` cross-section for the entire South-side Monitor Shell:
    # flat ceiling (21'-10"..28'-10") + recessed 1'-0"x10" PLASTER COVE + R=7'-4" circular concave vault +
    # tangent upper soffit + ridge cap + STRAIGHT 19.5° copper roof (34'-9"..24'-2") + 2'-4" roof gutter!
    vault_shell_pts: list[tuple[float, float]] = [
        (G.R_SCOOP_STEP_WALL, z_fan_ceil),          #  0 ->  1: flat ceiling + cove bottom soffit
        (G.R_SCOOP_INNER + 1.0, z_fan_ceil),        #  1 ->  2: front face of 10" cove lip
        (G.R_SCOOP_INNER + 1.0, z_cove_lip),        #  2 ->  3: 2" top edge of cove lip
        (G.R_SCOOP_INNER + 0.833, z_cove_lip),      #  3 ->  4: inner back wall of cove lip
        (G.R_SCOOP_INNER + 0.833, z_cove_in),       #  4 ->  5: inner floor of cove light trough
        (G.R_SCOOP_INNER, z_cove_in),               #  5 ->  6: vertical plaster tangent up to +11'-11.2"
        (G.R_SCOOP_INNER, 3.637),                   #  6 ->  7: start of R=7'-4" circular arc
        (28.898, 3.932),                            #  7 ->  8
        (29.089, 4.223),                            #  8 ->  9
        (29.405, 4.502),                            #  9 -> 10
        (29.839, 4.767),                            # 10 -> 11
        (30.384, 5.012),                            # 11 -> 12
        (31.030, 5.232),                            # 12 -> 13
        (31.766, 5.425),                            # 13 -> 14
        (32.579, 5.587),                            # 14 -> 15: upper TANGENT PT. -> straight soffit to ridge
        (G.R_SCOOP_RIDGE, z_ridge_int),             # 15 -> 16: vertical ridge fascia behind flashing
        (G.R_SCOOP_RIDGE, z_ridge),                 # 16 -> 17: STRAIGHT 19.5° exterior copper roof deck
        (G.R_SCOOP_COPPER_IN, z_copper_low),        # 17 -> 18: 9" vertical exterior copper south curb
        (G.R_SCOOP_COPPER_IN, z_fan_low),           # 18 -> 19: flat 2'-4" built-up roof gutter
        (G.R_SCOOP_STEP_WALL, z_fan_low),           # 19 ->  0: vertical plenum face inside brick parapet
    ]
    vault_shell_mats: list[dict] = [
        soffit_conc,          #  0 ->  1
        plaster_conc,         #  1 ->  2
        plaster_conc,         #  2 ->  3
        plaster_conc,         #  3 ->  4
        plaster_conc,         #  4 ->  5
        plaster_conc_smooth,  #  5 ->  6
        plaster_conc_smooth,  #  6 ->  7
        plaster_conc_smooth,  #  7 ->  8
        plaster_conc_smooth,  #  8 ->  9
        plaster_conc_smooth,  #  9 -> 10
        plaster_conc_smooth,  # 10 -> 11
        plaster_conc_smooth,  # 11 -> 12
        plaster_conc_smooth,  # 12 -> 13
        plaster_conc_smooth,  # 13 -> 14
        plaster_conc_smooth,  # 14 -> 15
        scoop_cop_conc,       # 15 -> 16
        scoop_cop_conc,       # 16 -> 17
        scoop_cop_conc,       # 17 -> 18
        builtup_conc,         # 18 -> 19
        plaster_conc,         # 19 ->  0
    ]
    _add_revolved_profile_solid_ft(
        mesh,
        G.WP3A,
        deg0,
        deg1,
        n_scoop,
        vault_shell_pts,
        vault_shell_mats,
        cap0_attrs=plaster_conc,
        cap1_attrs=plaster_conc,
    )
    # Recessed indirect fluorescent lamp strip concealed inside the 1'-0" x 10" plaster cove trough (`RF-08`)
    add_arc_band_ft(
        mesh,
        G.WP3A,
        G.R_SCOOP_INNER + 0.22,
        G.R_SCOOP_INNER + 0.58,
        deg0 + 0.5,
        deg1 - 0.5,
        z_cove_in + 0.005,
        z_cove_in + 0.055,
        {**MATERIALS["lamp_glow"], "emissive": True},
        steps=n_scoop,
    )

    for i in range(n_scoop):
        a0, a1 = angles[i], angles[i + 1]
        # Closed 2-manifold Steep 52.4° North-Facing Skylight Glazing Shell (thickness = 24 mm)
        rg0_xy = xy_m(polar_pt(G.WP3A, G.R_SCOOP_RIDGE, a0))
        rg1_xy = xy_m(polar_pt(G.WP3A, G.R_SCOOP_RIDGE, a1))
        cb0_xy = xy_m(polar_pt(G.WP3A, r_curb_top, a0))
        cb1_xy = xy_m(polar_pt(G.WP3A, r_curb_top, a1))
        zr_t, zr_b = z_ridge - 0.030, z_ridge - 0.054
        zc_t, zc_b = z_curb + 0.030, z_curb + 0.006
        add_quad(mesh, (*rg0_xy, zr_t), (*cb0_xy, zc_t), (*cb1_xy, zc_t), (*rg1_xy, zr_t), MATERIALS["glass_skylight"])
        add_quad(mesh, (*rg0_xy, zr_b), (*rg1_xy, zr_b), (*cb1_xy, zc_b), (*cb0_xy, zc_b), MATERIALS["glass_skylight"])
        add_quad(mesh, (*rg0_xy, zr_b), (*rg0_xy, zr_t), (*rg1_xy, zr_t), (*rg1_xy, zr_b), MATERIALS["glass_skylight"])
        add_quad(mesh, (*cb0_xy, zc_t), (*cb0_xy, zc_b), (*cb1_xy, zc_b), (*cb1_xy, zc_t), MATERIALS["glass_skylight"])
        if i == 0:
            add_quad(mesh, (*rg0_xy, zr_b), (*cb0_xy, zc_b), (*cb0_xy, zc_t), (*rg0_xy, zr_t), MATERIALS["glass_skylight"])
        if i == n_scoop - 1:
            add_quad(mesh, (*rg1_xy, zr_t), (*cb1_xy, zc_t), (*cb1_xy, zc_b), (*rg1_xy, zr_b), MATERIALS["glass_skylight"])

    # Radial 3x5 Steel Tube Skylight Mullions along Steep North Glazing (19 closed bars @ 4'-0" o.c.; `07-a7` Det. 9/10)
    for i in range(0, n_scoop + 1, 2):
        ang = angles[i] + (0.42 if i == 0 else (-0.42 if i == n_scoop else 0.0))
        m_top = xy_m(polar_pt(G.WP3A, G.R_SCOOP_RIDGE, ang))
        m_bot = xy_m(polar_pt(G.WP3A, r_curb_top, ang))
        rad = math.radians(ang + 90.0)
        ox, oy = 0.045 * math.cos(rad), 0.045 * math.sin(rad)
        zt0, zt1 = z_ridge - 0.055, z_ridge + 0.025
        zb0, zb1 = z_curb + 0.005, z_curb + 0.075
        t_l0, t_r0 = (m_top[0] - ox, m_top[1] - oy, zt0), (m_top[0] + ox, m_top[1] + oy, zt0)
        t_l1, t_r1 = (m_top[0] - ox, m_top[1] - oy, zt1), (m_top[0] + ox, m_top[1] + oy, zt1)
        b_l0, b_r0 = (m_bot[0] - ox, m_bot[1] - oy, zb0), (m_bot[0] + ox, m_bot[1] + oy, zb0)
        b_l1, b_r1 = (m_bot[0] - ox, m_bot[1] - oy, zb1), (m_bot[0] + ox, m_bot[1] + oy, zb1)
        add_quad(mesh, t_l1, b_l1, b_r1, t_r1, MATERIALS["mullion_alum"])  # top
        add_quad(mesh, t_r0, b_r0, b_l0, t_l0, MATERIALS["mullion_alum"])  # bottom
        add_quad(mesh, t_l0, b_l0, b_l1, t_l1, MATERIALS["mullion_alum"])  # left
        add_quad(mesh, t_r1, b_r1, b_r0, t_r0, MATERIALS["mullion_alum"])  # right
        add_quad(mesh, t_r0, t_l0, t_l1, t_r1, MATERIALS["mullion_alum"])  # ridge end
        add_quad(mesh, b_l0, b_r0, b_r1, b_l1, MATERIALS["mullion_alum"])  # curb end

    # Weathered Copper Ridge Flashing Cap sealing the Ridge Apex (`Sheet 07-a7 Detail 9: HEAD DETAIL SKYLIGHT`)
    add_arc_band_ft(
        mesh,
        G.WP3A,
        G.R_SCOOP_RIDGE - 0.35,
        G.R_SCOOP_RIDGE + 0.25,
        deg0 - 0.12,
        deg1 + 0.12,
        z_ridge - 0.035,
        z_ridge + 0.042,
        MATERIALS["copper_roof"],
        steps=n_scoop,
    )

    # Co-Planar 52.5° Sloped Skylight Sill Curb & Copper Sill Flashing (`Sheet 07-a7 Det. 8` & `18-a18` Sec. 4)
    # Interior face `(r_sill_in, z_curb) -> (r_coffer_top, z_fan_low)` continues dead-flush into outer coffer!
    curb_pts = [
        (r_coffer_top, z_fan_low),  # 0 -> 1: seat on Fan Roof deck
        (r_curb_toe, z_fan_low),    # 1 -> 2: exterior sloped 53° copper-flashed sill curb
        (r_curb_top, z_curb),       # 2 -> 3: flat sill cap under skylight glazing
        (r_sill_in, z_curb),        # 3 -> 0: interior 52.5° white plaster coffer continuation
    ]
    curb_mats = [plaster_conc, scoop_cop_conc, MATERIALS["copper_roof"], plaster_conc_smooth]
    _add_revolved_profile_solid_ft(
        mesh,
        G.WP3A,
        deg0,
        deg1,
        n_scoop,
        curb_pts,
        curb_mats,
        cap0_attrs=plaster_conc,
        cap1_attrs=plaster_conc,
    )
    add_arc_band_ft(
        mesh,
        G.WP3A,
        r_curb_top - 0.16,
        r_curb_top + 0.08,
        deg0 - 0.12,
        deg1 + 0.12,
        z_curb,
        z_curb + 0.032,
        MATERIALS["copper_roof"],
        steps=n_scoop,
    )

    # Radial Skylight Header Beams across the Daylight Scoop (`Sheet 18-a18 Sec. 4 & 5: 24 WF 68 BEAM`
    # wrapped in 3/4" furring + lath/plaster): running along true Radial Axes B, C, D from WP #3 (0,0),
    # emerging cleanly from the R = 28'-10" concave plaster vault, bearing dead-center on `Well_1/2/3`
    # columns (`+13'-2"` soffit), and continuing straight into the `41'-2"` coffer plenum (`R = 42.0 ft`).
    beam_z0 = m_ft(G.Z_HEADER_BEAM_BOT_FT)  # +4.013 m (+13'-2")
    beam_z1 = m_ft(G.Z_HEADER_BEAM_TOP_FT)  # +4.686 m (+15'-4 1/2")
    beam_w_ft = 1.33
    for ray_deg in (G.RAY_B_DEG, G.RAY_C_DEG, G.RAY_D_DEG):
        ux, uy = math.cos(math.radians(ray_deg)), math.sin(math.radians(ray_deg))
        ox, oy = G.WP3[0] - G.WP3A[0], G.WP3[1] - G.WP3A[1]
        b = ox * ux + oy * uy
        c0 = ox * ox + oy * oy

        def _t_at_r(r_ft: float, _b: float = b, _c0: float = c0) -> float:
            # Distance along the ray from WP3 at which radius from WP3A equals r_ft
            return -_b + math.sqrt(_b * _b - _c0 + r_ft * r_ft)

        t0, t1 = _t_at_r(28.9), _t_at_r(42.0)
        t_mid = 0.5 * (t0 + t1)
        add_oriented_box_ft(
            mesh,
            (G.WP3[0] + t_mid * ux, G.WP3[1] + t_mid * uy),
            t1 - t0,
            beam_w_ft,
            ray_deg,
            beam_z0,
            beam_z1,
            plaster_conc,
        )

    # Watertight Copper/Plaster End-Cheek Gables closing East (44°) & West (159°) Scoop Ends
    # (`Sheet 18-a18 Detail 4: 16 OZ COPPER FASCIA & WALL` — seals full skylight monitor from straight
    # copper back slope, ridge, 52.4° glazing & curb down to the `z_fan_ceil` ceiling opening `28'-10"..41'-2"`!)
    z_cheek_bot = z_fan_ceil + 0.004
    cheek_rz_m = [
        (m_ft(G.R_SCOOP_INNER),     z_cheek_bot),
        (m_ft(G.R_SCOOP_OUTER),     z_cheek_bot),
        (m_ft(r_curb_toe),          z_fan_low),
        (m_ft(r_curb_top),          z_curb + 0.032),
        (m_ft(G.R_SCOOP_RIDGE),     z_ridge + 0.038),
        (m_ft(G.R_SCOOP_COPPER_IN), z_copper_low),
        (m_ft(G.R_SCOOP_COPPER_IN), z_fan_low),
    ]
    # East End Cheek (`deg0 = 44.0°`): +n (-deg) faces outside (`copper_roof`), -n (+deg) faces inside (`white_plaster`)
    _add_scoop_end_cheek_solid(
        mesh,
        G.WP3A,
        deg0,
        cheek_rz_m,
        s0_m=-m_ft(0.42),
        s1_m=+m_ft(0.16),
        s0_attrs=plaster_conc,
        s1_attrs=scoop_cop_conc,
        rim_attrs=scoop_cop_conc,
        bottom_rim_attrs=plaster_conc,
    )
    # West End Cheek (`deg1 = 159.0°`): -n (+deg) faces outside (`copper_roof`), +n (-deg) faces inside (`white_plaster`)
    _add_scoop_end_cheek_solid(
        mesh,
        G.WP3A,
        deg1,
        cheek_rz_m,
        s0_m=-m_ft(0.16),
        s1_m=+m_ft(0.42),
        s0_attrs=scoop_cop_conc,
        s1_attrs=plaster_conc,
        rim_attrs=scoop_cop_conc,
        bottom_rim_attrs=plaster_conc,
    )

    # =========================================================================
    # 2. MAIN FAN ROOF PLENUM (1.20 m / 3'-11" DEEP) & TAPERED CLERESTORY SOFFIT
    # =========================================================================
    perim_outer = [G.PT_A_INNER_JUNC, *get_north_perimeter_with_pockets_ft(level=3), G.PT_LOUNGE_JUNC]
    ext_w = (
        G.PT_A_INNER_JUNC[0] + 1.40 * (G.PT_A_INNER_JUNC[0] - G.PT_A[0]),
        G.PT_A_INNER_JUNC[1] + 1.40 * (G.PT_A_INNER_JUNC[1] - G.PT_A[1]),
    )
    ext_e = (
        G.PT_LOUNGE_JUNC[0] + 0.30 * (G.PT_LOUNGE_JUNC[0] - G.PT_E[0]),
        G.PT_LOUNGE_JUNC[1] + 0.30 * (G.PT_LOUNGE_JUNC[1] - G.PT_E[1]),
    )
    perim_outer_ext = [ext_w, *perim_outer[1:-1], ext_e]
    roof_inner_chain = offset_polyline_right_ft(perim_outer_ext, 0.55)

    pt_e_mid = roof_inner_chain[-2]   # Mitered centerline inside East Acute Prow `PT_E`
    pt_a_mid = roof_inner_chain[1]    # Mitered centerline inside West Acute Corner `PT_A`
    deg_pt_e = math.degrees(math.atan2(pt_e_mid[1] - G.WP3A[1], pt_e_mid[0] - G.WP3A[0]))
    deg_pt_a = math.degrees(math.atan2(pt_a_mid[1] - G.WP3A[1], pt_a_mid[0] - G.WP3A[0]))

    deg_step_w_outer = math.degrees(math.atan2(G.PT_A_INNER_JUNC[1] - G.WP3A[1], G.PT_A_INNER_JUNC[0] - G.WP3A[0]))
    deg_step_e_outer = math.degrees(math.atan2(G.PT_LOUNGE_JUNC[1] - G.WP3A[1], G.PT_LOUNGE_JUNC[0] - G.WP3A[0]))
    deg_e_ramp = deg_step_e_outer + 0.5
    f_deg0 = deg_step_e_outer
    f_deg1 = deg_step_w_outer

    raw_angles = [f_deg0 + (f_deg1 - f_deg0) * (i / 84) for i in range(85)]
    raw_angles.extend([deg0, deg1, deg_pt_e, deg_pt_a, deg_e_ramp])
    # Include exact vertex angles of every H-column scupper pocket & prow corner in `roof_inner_chain`
    for vx, vy in roof_inner_chain[1:-1]:
        vang = math.degrees(math.atan2(vy - G.WP3A[1], vx - G.WP3A[0]))
        for eps in (-0.05, 0.0, 0.05):
            cand = vang + eps
            if f_deg0 <= cand <= f_deg1:
                raw_angles.append(cand)
    raw_angles.sort()
    f_angles: list[float] = []
    for a in raw_angles:
        if not f_angles or (a - f_angles[-1]) > 0.025:
            f_angles.append(a)

    def _z_outer_roof_and_soffit(deg: float) -> tuple[float, float]:
        """
        Outer perimeter built-up roof & interior daylight-scoop soffit Z at polar angle `deg`
        (`Sheet 07-a7 Detail 1: PARAPET DETAIL NORTH WALL` & `Sheet 13-a13 Section A-A`):
          - Flat at `z_fan_low` (+4.65 m) where the fan meets the East Periodical Lounge step (`<= deg_e_ramp`),
            sweeping smoothly up to `z_fan_high` (+4.93 m) at the East Acute Prow (`deg_pt_e`),
          - Constant `z_fan_high` (+4.93 m, +4.62 m soffit) across all 4 North Bays (`deg_pt_e .. deg_pt_a`),
          - Smooth taper back down to `z_fan_low` (+4.65 m, +3.45 m soffit) across West Throat (`deg_pt_a .. f_deg1`).
        """
        if deg <= deg_e_ramp:
            return z_fan_low, z_fan_ceil
        if deg < deg_pt_e:
            t = (deg - deg_e_ramp) / max(1e-4, deg_pt_e - deg_e_ramp)
            s = t * t * (3.0 - 2.0 * t)
            zt = z_fan_low + s * (z_fan_high - z_fan_low)
            zb = z_fan_ceil + s * (4.62 - z_fan_ceil)
            return zt, zb
        if deg <= deg_pt_a:
            return z_fan_high, 4.62
        t_w = (deg - deg_pt_a) / max(1e-4, f_deg1 - deg_pt_a)
        s_w = min(1.0, max(0.0, t_w))
        zt = z_fan_high + s_w * (z_fan_low - z_fan_high)
        zb = 4.62 + s_w * (z_fan_ceil - 4.62)
        return zt, zb

    raw_slices = []
    for i in range(len(f_angles) - 1):
        a0, a1 = f_angles[i], f_angles[i + 1]
        eps = min(0.012, 0.25 * (a1 - a0))
        r_out0 = _fan_outer_radius_at_angle(a0 + eps, roof_inner_chain)
        r_out1 = _fan_outer_radius_at_angle(a1 - eps, roof_inner_chain)
        a_mid = 0.5 * (a0 + a1)
        is_scoop = (deg0 <= a_mid <= deg1)
        r_tin = r_coffer_top if is_scoop else G.R_SCOOP_STEP_WALL
        r_bin = G.R_SCOOP_OUTER if is_scoop else G.R_SCOOP_STEP_WALL
        raw_slices.append([a0, a1, r_tin, r_bin, r_out0, r_out1, is_scoop])

    # Snap shared radial vertices across smooth joints (including oblique East/West Prow edges where
    # dr across 2*eps can reach ~1.0 ft, while keeping true ~3.5-4.5 ft H-column scupper steps sharp)
    n_sl = len(raw_slices)
    for i in range(n_sl - 1):
        if abs(raw_slices[i][5] - raw_slices[i + 1][4]) <= 1.50:
            shared_r = 0.5 * (raw_slices[i][5] + raw_slices[i + 1][4])
            raw_slices[i][5] = shared_r
            raw_slices[i + 1][4] = shared_r

    for i, (a0, a1, r_tin, r_bin, r_out0, r_out1, is_scoop) in enumerate(raw_slices):
        r_hinge0 = min(67.0, r_out0 - 1.2)
        r_hinge1 = min(67.0, r_out1 - 1.2)
        zt_ou0, zb_ou0 = _z_outer_roof_and_soffit(a0)
        zt_ou1, zb_ou1 = _z_outer_roof_and_soffit(a1)

        q_tin0 = xy_m(polar_pt(G.WP3A, r_tin, a0))
        q_tin1 = xy_m(polar_pt(G.WP3A, r_tin, a1))
        q_bin0 = xy_m(polar_pt(G.WP3A, r_bin, a0))
        q_bin1 = xy_m(polar_pt(G.WP3A, r_bin, a1))
        q_hg0 = xy_m(polar_pt(G.WP3A, r_hinge0, a0))
        q_hg1 = xy_m(polar_pt(G.WP3A, r_hinge1, a1))
        q_ou0 = xy_m(polar_pt(G.WP3A, r_out0, a0))
        q_ou1 = xy_m(polar_pt(G.WP3A, r_out1, a1))

        # Zone A: Top Built-Up Roof from r_tin to r_hinge (Z = +4.65 m)
        add_quad(mesh, (*q_tin0, z_fan_low), (*q_hg0, z_fan_low), (*q_hg1, z_fan_low), (*q_tin1, z_fan_low), builtup_conc)

        # Zone B: Upward-Sweeping Perimeter Built-Up Roof (`Sheet 07-a7`) & Daylight-Scoop Plaster Soffit
        zone_b_mat = builtup_conc
        if abs(zt_ou0 - zt_ou1) > 1e-5:
            add_tri(mesh, (*q_hg0, z_fan_low), (*q_ou0, zt_ou0), (*q_ou1, zt_ou1), zone_b_mat)
            add_tri(mesh, (*q_hg0, z_fan_low), (*q_ou1, zt_ou1), (*q_hg1, z_fan_low), zone_b_mat)
            add_tri(mesh, (*q_hg0, z_fan_ceil), (*q_hg1, z_fan_ceil), (*q_ou1, zb_ou1), soffit_conc)
            add_tri(mesh, (*q_hg0, z_fan_ceil), (*q_ou1, zb_ou1), (*q_ou0, zb_ou0), soffit_conc)
        else:
            add_quad(mesh, (*q_hg0, z_fan_low), (*q_ou0, zt_ou0), (*q_ou1, zt_ou1), (*q_hg1, z_fan_low), zone_b_mat)
            add_quad(mesh, (*q_hg0, z_fan_ceil), (*q_hg1, z_fan_ceil), (*q_ou1, zb_ou1), (*q_ou0, zb_ou0), soffit_conc)

        # Zone A: Bottom Horizontal Soffit from r_bin to r_hinge (Z = +3.45 m, 1.20 m plenum!)
        add_quad(mesh, (*q_bin0, z_fan_ceil), (*q_bin1, z_fan_ceil), (*q_hg1, z_fan_ceil), (*q_hg0, z_fan_ceil), soffit_conc)

        # Outer rim face at r_out (+r outward normal)
        add_quad(mesh, (*q_ou0, zt_ou0), (*q_ou0, zb_ou0), (*q_ou1, zb_ou1), (*q_ou1, zt_ou1), zone_b_mat)

        # Inner face: Smooth Diagonal Splayed Coffer (inside Scoop) or Vertical Rim (outside Scoop)
        if is_scoop:
            add_quad(mesh, (*q_tin0, z_fan_low), (*q_tin1, z_fan_low), (*q_bin1, z_fan_ceil), (*q_bin0, z_fan_ceil), plaster_conc_smooth)
        else:
            add_quad(mesh, (*q_tin0, z_fan_ceil), (*q_tin0, z_fan_low), (*q_tin1, z_fan_low), (*q_tin1, z_fan_ceil), soffit_conc)

        # Seal radial cheek rims at outer ends, sector transitions, or H-pocket radial steps
        # (Use white plaster so interior skylight end-cheeks at 45° & 156° match the plaster well!)
        cap_east = (i == 0) or (raw_slices[i][6] != raw_slices[i - 1][6]) or (raw_slices[i][4] != raw_slices[i - 1][5])
        cap_west = (i == n_sl - 1) or (raw_slices[i][6] != raw_slices[i + 1][6]) or (raw_slices[i][5] != raw_slices[i + 1][4])
        if cap_east:
            add_quad(mesh, (*q_bin0, z_fan_ceil), (*q_hg0, z_fan_ceil), (*q_hg0, z_fan_low), (*q_tin0, z_fan_low), plaster_conc)
            add_quad(mesh, (*q_hg0, z_fan_ceil), (*q_ou0, zb_ou0), (*q_ou0, zt_ou0), (*q_hg0, z_fan_low), plaster_conc)
        if cap_west:
            add_quad(mesh, (*q_tin1, z_fan_low), (*q_hg1, z_fan_low), (*q_hg1, z_fan_ceil), (*q_bin1, z_fan_ceil), plaster_conc)
            add_quad(mesh, (*q_hg1, z_fan_low), (*q_ou1, zt_ou1), (*q_ou1, zb_ou1), (*q_hg1, z_fan_ceil), plaster_conc)

    # Weathered Copper Parapet Fascia Cap mitering razor-sharp around ALL 3 H-Pockets & BOTH Acute Prows!
    add_wall_strip_ft(
        mesh,
        perim_outer,
        1.26,
        z_par_n,
        z_par_n + 0.14,
        MATERIALS["copper_roof"],
        offset_mode="right",
        overhang_left_ft=0.08,
    )

    # 3 Outer-Fan Rooftop Exhaust Fan Hoods alongside Structural Rays B, C, D (`Sheets 07-a7 & 36-s5`)
    for fx, fy, fr in G.FAN_ROOF_EXHAUST_FANS:
        r_fan = math.hypot(fx - G.WP3A[0], fy - G.WP3A[1])
        u_slope = max(0.0, min(1.0, (r_fan - 67.0) / 18.0))
        z_rf_here = z_fan_low + u_slope * (z_fan_high - z_fan_low)
        # Curb base + brushed aluminum spun-hood exhaust cap
        add_arc_band_ft(mesh, (fx, fy), 0.10, fr * 0.72, 0.0, 360.0, z_rf_here - 0.04, z_rf_here + 0.36, MATERIALS["mullion_alum"], steps=16)
        add_frustum_ft(
            mesh,
            (fx, fy),
            r0_ft=fr * 1.05,
            r1_ft=fr * 0.62,
            z0_m=z_rf_here + 0.34,
            z1_m=z_rf_here + 0.62,
            attrs=MATERIALS["white_column"],
            sides=16,
            cap_top=True,
            cap_bottom=True,
        )

    # Centralized South Wing grid anchors
    x_w = G.X_WEST_WING        # -129'-5"
    x_step = G.X_SOUTH_STEP    #  -91'-2"
    x_elev = G.X_ELEV_E        #  -80'-10"
    x_lob_e = G.X_LOBBY_E_G2   #  +17'-6"
    x_aud_sw = G.X_AUD_SW      #  +19'-2"
    x_lng_e = G.X_LOUNGE_E     #  +52'-2"
    x_aud_e = G.X_AUD_E        #  +62'-5"
    y_g6 = G.GRID_Y["6"]       #    0'-0"
    y_g5 = G.GRID_Y["5"]       #   -8'-10"
    y_g4 = G.GRID_Y["4"]       #  -21'-6"
    y_g3 = G.GRID_Y["3"]       #  -29'-0"
    y_g2 = G.GRID_Y["2"]       #  -51'-8"
    y_g1 = G.GRID_Y["1"]       #  -61'-0"

    # =========================================================================
    # 3. TALLER SE AUDITORIUM ROOF (+5.44 m) & COPPER-COPED BRICK PARAPET (+5.88 m)
    # =========================================================================
    auditorium_roof_poly = [
        (x_lob_e, y_g2),
        (x_aud_sw, y_g1),
        (x_aud_e, y_g1),
        (x_aud_e, y_g4),
        (36.8, y_g4),
        (36.8, -13.8),
        (18.5, -13.8),
        (18.5, y_g4),
    ]
    aud_wall_ft = 1.35
    aud_slab_poly = offset_polyline_right_ft(auditorium_roof_poly, -aud_wall_ft, closed=True)
    add_extruded_polygon_ft(
        mesh,
        aud_slab_poly,
        z_aud_rf - 0.64,
        z_aud_rf,
        aud_rf_conc,
        brick_conc,
        soffit_conc,
    )
    aud_coping_loop = [*reversed(auditorium_roof_poly), auditorium_roof_poly[-1]]
    add_wall_strip_ft(
        mesh,
        aud_coping_loop,
        aud_wall_ft + 0.16,
        z_aud_par,
        z_aud_par + 0.14,
        MATERIALS["copper_roof"],
        offset_mode="right",
        overhang_left_ft=0.08,
    )

    # =========================================================================
    # 4. LOWER SOUTH WING BUILT-UP ROOF (+4.17 m) & FLAT READING-ROOM CRESCENT CEILING
    # =========================================================================
    south_roof_arc = [
        polar_pt(G.WP3A, G.R_SCOOP_STEP_WALL, deg_step_w_outer - (deg_step_w_outer - deg_step_e_outer) * (k / 36))
        for k in range(37)
    ]
    # Split Lower South Wing roof plenum along the true interior ceiling step line (`10-a10`, `18-a18 Sec. 4`,
    # `control_glass_wide.jpg`, `RF-07..09`):
    #   (A) Reading Room / Control Desk Crescent (`reading_crescent_roof_poly`): flat white plaster ceiling
    #       at `z_fan_ceil` (+3.454 m / +11'-4"), dead-coplanar with `raw_slices` & `vault_shell` across the
    #       entire East Throat, skylight cheek, and curved cove crescent — ZERO step over the East glass wall!
    #   (B) South Wing / Offices / Periodical Lounge (`south_wing_roof_poly`): lower `z_s_ceil` (+3.188 m)
    #       strictly SE of the East Diagonal Wall (`PT_EAST_THROAT -> PT_LOUNGE_JUNC`), above the slatted drum,
    #       and South of Ray A (`PT_A_INNER_JUNC -> pt_west_step`, matching the clean West drop beam in `RF-07..09`).
    pt_west_step = (
        -16.90,
        G.WP2[1] + (-16.90 - G.WP2[0]) * math.tan(math.radians(G.RAY_A_DEG)),
    )
    pt_east_drum = (15.20, pt_west_step[1])
    reading_crescent_roof_poly = [
        G.PT_A_INNER_JUNC,
        *south_roof_arc,
        G.PT_LOUNGE_JUNC,
        G.PT_EAST_THROAT,
        pt_east_drum,
        pt_west_step,
    ]
    south_wing_roof_poly = [
        (x_w, y_g6),
        (x_elev, y_g6),
        G.PT_A_INNER_JUNC,
        pt_west_step,
        pt_east_drum,
        G.PT_EAST_THROAT,
        G.PT_LOUNGE_JUNC,
        (x_lng_e, y_g5),
        (x_aud_e, y_g5),
        (x_aud_e, y_g4),
        (36.8, y_g4),
        (36.8, -13.8),
        (18.5, -13.8),
        (18.5, y_g4),
        (x_lob_e, y_g2),
        (x_step, y_g2),
        (x_step, y_g3),
        (x_w, y_g3),
    ]
    sides_sky = 20
    roof_skylight_holes = [
        [
            (
                sx + (sr - 0.10) * math.cos(2.0 * math.pi * k / sides_sky),
                sy + (sr - 0.10) * math.sin(2.0 * math.pi * k / sides_sky),
            )
            for k in range(sides_sky)
        ]
        for sx, sy, sr in G.CONICAL_SKYLIGHTS
    ]
    # (A) Flat Reading-Room Crescent & East/West Throat Ceiling (`z_fan_ceil .. z_south_rf`) with 2 drum oculi
    add_extruded_polygon_with_holes_ft(
        mesh,
        reading_crescent_roof_poly,
        roof_skylight_holes[:2],
        z_fan_ceil,
        z_south_rf,
        builtup_conc,
        plaster_conc,
        plaster_conc,
        soffit_conc,
    )
    # (B) Lower South Wing, Entry, Public Catalogue & Periodical Lounge (`z_s_ceil .. z_south_rf`) with 12 oculi
    add_extruded_polygon_with_holes_ft(
        mesh,
        south_wing_roof_poly,
        roof_skylight_holes[2:],
        z_s_ceil,
        z_south_rf,
        builtup_conc,
        brick_conc,
        plaster_conc,
        soffit_conc,
    )
    # Clean white-plaster vertical beam drop ONLY along the West Ray A ceiling step (`RF-07..09`, `10-a10`),
    # masking the buff-brick side face of `south_wing_roof_poly` between `z_s_ceil` and `z_fan_ceil` (zero overshoot!)
    add_wall_strip_ft(
        mesh,
        [G.PT_A_INNER_JUNC, pt_west_step],
        0.06,
        z_s_ceil,
        z_fan_ceil,
        plaster_conc,
        offset_mode="left",
    )

    # Continuous Watertight Buff-Brick + Copper-Capped Clerestory Step Parapet rising UP from the
    # Lower South Wing Roof (+4.17 m) along `R_SCOOP_STEP_WALL` (`21'-10"`), leaving the authentic
    # ~2'-0" flat built-up roof gutter strip before `R_SCOOP_COPPER_IN` (`24'-2"`) (`18-a18`, `roof_tiers_aerial.jpg`).
    n_step_arc = 48
    step_pts = [
        G.PT_A_INNER_JUNC,
        *[
            polar_pt(G.WP3A, G.R_SCOOP_STEP_WALL, deg_step_w_outer - (deg_step_w_outer - deg_step_e_outer) * (k / n_step_arc))
            for k in range(n_step_arc + 1)
        ],
        G.PT_LOUNGE_JUNC,
    ]
    step_ov_l, step_th = 0.45, 1.25
    add_wall_strip_ft(
        mesh,
        step_pts,
        step_th,
        z_south_rf - 0.12,
        z_fan_low + 0.35,
        MATERIALS["buff_brick"],
        offset_mode="right",
        overhang_left_ft=step_ov_l,
    )
    add_wall_strip_ft(
        mesh,
        step_pts,
        step_th + 0.16,
        z_fan_low + 0.35,
        z_fan_low + 0.49,
        MATERIALS["copper_roof"],
        offset_mode="right",
        overhang_left_ft=step_ov_l + 0.08,
    )

    # Copper Parapet Coping around Lower South Wing & Periodical Lounge Perimeter
    south_coping_chain_e = [
        G.PT_LOUNGE_JUNC, (x_lng_e, y_g5), (x_aud_e, y_g5), (x_aud_e, y_g4),
    ]
    south_coping_chain_w = [
        (x_lob_e, y_g2), (x_step, y_g2), (x_step, y_g3),
        (x_w, y_g3), (x_w, y_g6), (x_elev, y_g6), G.PT_A_INNER_JUNC,
    ]
    for c_chain in (south_coping_chain_e, south_coping_chain_w):
        add_wall_strip_ft(
            mesh,
            c_chain,
            1.45,
            z_s_par,
            z_s_par + 0.14,
            MATERIALS["copper_roof"],
            offset_mode="right",
            overhang_left_ft=0.08,
        )

    # =========================================================================
    # 5. AUTHENTIC FLOATING TWO-ZONE SLATTED WOOD CEILING DRUM (`10-a10`, `RF-07..10`, `CD-04..05`)
    #    - Fine bookcase-rhythm hemlock battens (`0.072 ft` wide x `75 mm` deep on `~0.185 ft` pitch)
    #      registered as GPU `unit_box` instances for lightweight WebGL2 + full CAD/Cycles geometry.
    #    - INNER ZONE (`R < 14.90 ft` continuing seamlessly South to Entry drop header `Y = -10.50 ft`):
    #      dense PARALLEL North-South slats trimmed cleanly around both `R = 2'-2"` circular oculi
    #      (`10-a10` Det. 16 & 20) and recessed dark-baffle downlights.
    #    - OUTER CURVED COLLAR (`R = 15.10..19.20 ft`, `14°..180°`, ~4'-1" wide per `10-a10`):
    #      dense RADIAL slats (`256` battens) with OPEN sawtooth tips (NO vertical birch fascia!),
    #      separated from the inner parallel zone by a crisp dark circumferential reveal seam (`R = 15.0 ft`).
    #    - Recessed smooth curved white plaster drum riser (`R = 17.20..17.55 ft`) + white curved cove lip
    #      shielding the concealed continuous indirect fluorescent cove uplight (`10-a10` Det. 4, `RF-07..09`).
    # =========================================================================
    wp_desk = G.WP_DESK
    drum_skylights = [G.CONICAL_SKYLIGHTS[0][:2], G.CONICAL_SKYLIGHTS[1][:2]]  # (-10.8, 8.8), (+5.2, 8.8)
    r_div_in = 14.90
    r_div_out = 15.10
    r_drum_out = 19.20
    r_back_out = r_drum_out - 0.14  # 19.06 ft (recessed behind open sawtooth radial tips)
    deg_e, deg_w = 14.0, 180.0
    y_entry_s = -10.50              # Straight drop header north of Entry skylights (`10-a10`, `CD-04`)
    x_in_w, x_in_e = -16.90, 17.85

    z_drum_bot = 2.820              # +9'-3" slatted ceiling underside (`RF-07`, `CD-04/05`)
    z_back_bot = 2.895              # +75 mm tall slats meet recessed dark acoustic plywood backing
    z_back_top = 2.935              # 40 mm acoustic backing deck
    z_cove_lip_top = 3.010          # Crisp white curved cove lip molding shielding indirect uplight

    # Pre-compute authentic dark-baffle recessed downlight coordinates inside the inner parallel-slat zone
    # (ZERO downlights in the outer 4'-1" radial cantilever overhang, matching `RF-07..10`, `CD-04/05`!)
    drum_downlights: list[tuple[float, float]] = []
    for a_dc in (32.0, 60.0, 88.0, 116.0, 144.0, 168.0):
        pt_dc = polar_pt(wp_desk, 12.75, a_dc)
        if all(math.hypot(pt_dc[0] - sx, pt_dc[1] - sy) > 3.1 for sx, sy in drum_skylights):
            drum_downlights.append(pt_dc)
    drum_downlights.extend(
        [
            (-2.8, 8.8),
            (-10.8, 3.2),
            (-2.8, 2.0),
            (5.2, 3.2),
            (-11.0, -3.5),
            (-2.8, -3.8),
            (5.5, -3.5),
            (-11.0, -8.2),
            (5.5, -8.2),
        ]
    )

    # A. Unified Dark Acoustic Plywood Backing Deck (`z = 2.895..2.935 m`) pierced cleanly at both `R = 2.12 ft` oculi
    p_back_e = polar_pt(wp_desk, r_back_out, deg_e)
    backing_poly = [
        (x_in_w, y_entry_s),
        (x_in_e, y_entry_s),
        (x_in_e, -5.00),
        (16.70, -0.80),
        (15.50, 3.60),
        *arc_pts(wp_desk, r_back_out, deg_e, deg_w, 48),
        (x_in_w, wp_desk[1]),
    ]
    plenum_holes = [
        [
            (
                sx + (sr - 0.08) * math.cos(2.0 * math.pi * k / sides_sky),
                sy + (sr - 0.08) * math.sin(2.0 * math.pi * k / sides_sky),
            )
            for k in range(sides_sky)
        ]
        for sx, sy, sr in G.CONICAL_SKYLIGHTS[:2]
    ]
    add_extruded_polygon_with_holes_ft(
        mesh,
        backing_poly,
        plenum_holes,
        z_back_bot,
        z_back_top,
        MATERIALS["black_linoleum"],
    )

    # B. Smooth Recessed White Plaster Drum Riser (`R = 17.20..17.55 ft`, `z = 2.935..z_fan_ceil`),
    #    White Curved Cove Lip (`z = 2.935..3.010 m`) & Concealed Indirect Cove Uplight (`10-a10` Det. 4, `RF-07..09`)
    add_arc_band_ft(
        mesh, wp_desk, 17.20, 17.55, deg_e, deg_w, z_back_top, z_fan_ceil, plaster_conc_smooth, steps=48
    )
    add_arc_band_ft(
        mesh, wp_desk, 18.88, r_back_out, deg_e, deg_w, z_back_top, z_cove_lip_top, MATERIALS["white_plaster"], steps=48
    )
    add_arc_band_ft(
        mesh,
        wp_desk,
        18.10,
        18.65,
        deg_e + 1.0,
        deg_w - 1.0,
        z_back_top + 0.003,
        z_back_top + 0.048,
        {**MATERIALS["lamp_glow"], "emissive": True},
        steps=48,
    )
    # Clean radial white cove lip & plaster bulkhead end returns at East (`14°`) & West (`180°`) ends
    for a_end in (deg_e, deg_w):
        rad_e = math.radians(a_end)
        mid_lip_r = 0.5 * (17.52 + r_back_out)
        c_lip = (wp_desk[0] + mid_lip_r * math.cos(rad_e), wp_desk[1] + mid_lip_r * math.sin(rad_e))
        add_oriented_box_ft(mesh, c_lip, r_back_out - 17.52, 0.20, a_end, z_back_top, z_cove_lip_top, MATERIALS["white_plaster"])
    # West plaster riser return meeting West bullnose pier wall & East return meeting throat bulkhead
    p_ris_e = polar_pt(wp_desk, 17.38, deg_e)
    add_wall_strip_ft(mesh, [(15.50, 3.60), p_ris_e], 0.34, z_back_top, z_fan_ceil, plaster_conc)
    p_ris_w = polar_pt(wp_desk, 17.38, deg_w)
    add_wall_strip_ft(mesh, [p_ris_w, (x_in_w, wp_desk[1])], 0.34, z_back_top, z_fan_ceil, plaster_conc)
    # Straight South Entry drop plaster header at Y = -10.50 ft with dark linear slot return-air diffuser (`CD-04`)
    add_oriented_box_ft(
        mesh,
        (0.5 * (x_in_w + x_in_e), y_entry_s + 0.14),
        x_in_e - x_in_w,
        0.28,
        0.0,
        z_back_bot,
        z_s_ceil,
        plaster_conc,
    )
    add_oriented_box_ft(
        mesh,
        (0.5 * (x_in_w + x_in_e), y_entry_s - 0.01),
        x_in_e - x_in_w - 2.4,
        0.04,
        0.0,
        z_back_top + 0.05,
        z_s_ceil - 0.10,
        MATERIALS["black_linoleum"],
    )

    # C. Crisp Recessed Dark Circumferential Divider Seam (`R = 14.90..15.10 ft`, `14°..180°`, `RF-10`)
    add_arc_band_ft(
        mesh, wp_desk, r_div_in, r_div_out, deg_e, deg_w, z_drum_bot + 0.040, z_back_bot + 0.002, MATERIALS["black_linoleum"], steps=48
    )

    # D. Dense Outer Radial Hemlock Ceiling Slats (`256` battens, `0.072 ft` wide, OPEN sawtooth tips; `RF-09/10`)
    slat_mat = MATERIALS["hemlock_slat"]
    w_slat = 0.072
    n_rad_slats = 256
    rad_slat_len = r_drum_out - r_div_out
    rad_slat_mid = 0.5 * (r_div_out + r_drum_out)
    for k in range(n_rad_slats):
        ang_deg = deg_e + (deg_w - deg_e) * (k / (n_rad_slats - 1))
        rad = math.radians(ang_deg)
        c_pt = (wp_desk[0] + rad_slat_mid * math.cos(rad), wp_desk[1] + rad_slat_mid * math.sin(rad))
        _add_instanced_slat_ft(mesh, c_pt, rad_slat_len, w_slat, ang_deg, z_drum_bot, z_back_bot, slat_mat)

    # E. Dense Inner PARALLEL North–South Hemlock Ceiling Slats (`0.185 ft` pitch, matching bookcase battens!)
    #    Continuously spans the entire inner circular dome (`R <= 14.90 ft`) and South Entry Area to `Y = -10.50 ft`,
    #    clipped cleanly around both circular `R = 2.14 ft` oculi (`10-a10` Det. 20) & recessed dark-baffle downlights!
    inner_slat_poly = [
        (x_in_w, y_entry_s),
        (x_in_e, y_entry_s),
        (x_in_e, -5.00),
        (16.70, -0.80),
        (15.50, 3.60),
        p_back_e,
        *arc_pts(wp_desk, r_div_in, deg_e, deg_w, 48),
        (x_in_w, wp_desk[1]),
    ]
    slat_cutouts = [
        *[(sx, sy, sr - 0.06) for sx, sy, sr in G.CONICAL_SKYLIGHTS[:2]],
        *[(dx, dy, 0.31) for dx, dy in drum_downlights],
    ]
    slat_pitch_ft = 0.185
    x_curr = x_in_w + 0.12
    while x_curr <= x_in_e - 0.10:
        y_segs = _clip_vert_line_to_poly(x_curr, inner_slat_poly)
        if y_segs:
            blocked_y: list[tuple[float, float]] = []
            for cx_c, cy_c, r_clr in slat_cutouts:
                dx_c = abs(x_curr - cx_c)
                if dx_c < r_clr:
                    dy_c = math.sqrt(r_clr * r_clr - dx_c * dx_c)
                    blocked_y.append((cy_c - dy_c, cy_c + dy_c))
            for b0, b1 in blocked_y:
                new_segs: list[tuple[float, float]] = []
                for s0, s1 in y_segs:
                    if b1 <= s0 or b0 >= s1:
                        new_segs.append((s0, s1))
                    else:
                        if s0 < b0:
                            new_segs.append((s0, b0))
                        if b1 < s1:
                            new_segs.append((b1, s1))
                y_segs = new_segs
            for y0, y1 in y_segs:
                if y1 - y0 > 0.18:
                    _add_instanced_slat_ft(
                        mesh, (x_curr, 0.5 * (y0 + y1)), w_slat, y1 - y0, 0.0, z_drum_bot, z_back_bot, slat_mat
                    )
        x_curr += slat_pitch_ft

    # =========================================================================
    # 6. 14 SIGNATURE AALTO CONICAL ROOF SKYLIGHT LANTERNS (WATERTIGHT SHELLS)
    # =========================================================================
    for sx, sy, sr in G.CONICAL_SKYLIGHTS:
        add_arc_band_ft(mesh, (sx, sy), sr - 0.10, sr + 0.28, 0.0, 360.0, z_south_rf, z_lantern - 0.22, MATERIALS["copper_roof"], steps=sides_sky)

        add_frustum_ft(
            mesh,
            (sx, sy),
            r0_ft=sr + 0.30,
            r1_ft=0.35,
            z0_m=z_lantern - 0.22,
            z1_m=z_lantern + 0.28,
            attrs=MATERIALS["glass_skylight"],
            sides=sides_sky,
            cap_top=True,
            cap_bottom=True,
        )

        # Watertight Flush & Seamless White-Plaster Conical Light-Diffusing Throat (`10-a10` Det. 2, 3 & 16)
        # Inside the Control Desk drum (`sy > 4.0`), the white plaster skylight shaft starts STRICTLY ABOVE
        # the wood slats (`z_back_bot = 2.895 m`), NEVER protruding down through the slat ceiling (`RF-10`, `CD-04/05`)!
        plaster_smooth = {**MATERIALS["white_plaster"], "smooth": True}
        if sy > 4.0:
            z_ceil = z_back_bot
            z_throat_top = z_south_rf + 0.04
            r0_in_ft, r0_out_ft = sr - 0.10, sr + 0.16
            r1_in_ft, r1_out_ft = sr - 0.16, sr + 0.12
        else:
            z_ceil = z_s_ceil
            z_throat_top = z_south_rf + 0.04
            r0_in_ft, r0_out_ft = sr - 0.10, sr + 0.12
            r1_in_ft, r1_out_ft = sr - 0.36, sr - 0.10
        cx_m, cy_m = xy_m((sx, sy))
        r0_in, r0_out = m_ft(r0_in_ft), m_ft(r0_out_ft)
        r1_in, r1_out = m_ft(r1_in_ft), m_ft(r1_out_ft)
        in0, out0, in1, out1 = [], [], [], []
        for s_i in range(sides_sky):
            ang = 2.0 * math.pi * s_i / sides_sky
            ca, sa = math.cos(ang), math.sin(ang)
            in0.append((cx_m + r0_in * ca, cy_m + r0_in * sa, z_ceil))
            out0.append((cx_m + r0_out * ca, cy_m + r0_out * sa, z_ceil))
            in1.append((cx_m + r1_in * ca, cy_m + r1_in * sa, z_throat_top))
            out1.append((cx_m + r1_out * ca, cy_m + r1_out * sa, z_throat_top))
        for s_i in range(sides_sky):
            s_j = (s_i + 1) % sides_sky
            add_quad(mesh, out0[s_i], out0[s_j], out1[s_j], out1[s_i], plaster_smooth)
            add_quad(mesh, in0[s_j], in0[s_i], in1[s_i], in1[s_j], plaster_smooth)
            add_quad(mesh, in0[s_j], out0[s_j], out0[s_i], in0[s_i], MATERIALS["white_plaster"])
            add_quad(mesh, in1[s_i], out1[s_i], out1[s_j], in1[s_j], MATERIALS["white_plaster"])

    # =========================================================================
    # 7. RECESSED CEILING DOWNLIGHTS (`10-a10`, `ST-04/07`, `RF-07..10`, `CD-04/05`)
    #    - Small flush dark-baffle pinholes recessed cleanly inside the slatted wood drum
    #    - Small dark-baffle pinholes in the curved white plaster soffit ring outside the drum
    #    - Flush circular downlights across Main Fan Reading Room & Entry Area plaster ceiling
    # =========================================================================
    can_trim = {**MATERIALS["lamp_white"], "furniture": True}
    can_baffle = {**MATERIALS["railing_bronze"], "furniture": True}
    can_glow = {**MATERIALS["lamp_glow"], "emissive": True, "furniture": True}

    def _add_flush_can_light(pt_ft: tuple[float, float], z_ceil_m: float, r_ft: float = 0.42) -> None:
        add_cylinder_ft(mesh, pt_ft, r_ft + 0.08, z_ceil_m - 0.014, z_ceil_m, can_trim, sides=12)
        add_cylinder_ft(mesh, pt_ft, r_ft, z_ceil_m - 0.020, z_ceil_m - 0.008, can_glow, sides=12)

    def _add_dark_baffle_can_light(
        pt_ft: tuple[float, float], z_bot_m: float, z_top_m: float, r_out_ft: float = 0.26, r_in_ft: float = 0.19
    ) -> None:
        # Hollow dark-bronze recessed baffle collar flush with slat bottom + recessed warm glowing aperture inside
        add_arc_band_ft(mesh, pt_ft, r_in_ft, r_out_ft, 0.0, 360.0, z_bot_m, z_top_m, can_baffle, steps=14)
        add_cylinder_ft(mesh, pt_ft, r_in_ft - 0.005, z_bot_m + 0.028, z_bot_m + 0.048, can_glow, sides=14)

    # Control Desk inner slatted wood drum recessed dark-baffle pinholes (`RF-07..10`, `CD-04/05`, `10-a10`)
    for pt_dc in drum_downlights:
        _add_dark_baffle_can_light(pt_dc, z_drum_bot + 0.002, z_back_bot, r_out_ft=0.26, r_in_ft=0.19)

    # White plaster soffit crescent pinhole downlights outside the floating drum (`RF-07`, `RF-08`, `RF-10`, `10-a10`)
    for a_sof in (42.0, 62.0, 82.0, 102.0, 122.0, 142.0, 162.0):
        pt_sof = polar_pt(G.WP3A, 22.8, a_sof)
        add_cylinder_ft(mesh, pt_sof, 0.24, z_fan_ceil - 0.010, z_fan_ceil, can_baffle, sides=12)
        add_cylinder_ft(mesh, pt_sof, 0.15, z_fan_ceil - 0.012, z_fan_ceil - 0.004, can_glow, sides=12)

    # Main Fan Reading Room concentric radial ceiling downlights (`10-a10`, `ST-04`, `ST-07`)
    for r_fan, degs_fan in (
        (49.5, (50.0, 61.5, 67.5, 79.0, 91.0, 103.0, 115.0, 127.0, 139.0, 151.0, 161.0)),
        (61.5, (48.0, 58.0, 68.0, 78.0, 89.0, 100.0, 111.0, 122.0, 133.0, 144.0, 155.0)),
    ):
        for a_fan in degs_fan:
            _add_flush_can_light(polar_pt(G.WP3, r_fan, a_fan), z_fan_ceil, r_ft=0.40)

    # Entry Area 318 plaster ceiling downlights flanking the two Entry skylights (`10-a10`, `CD-01/06`)
    for ex_l, ey_l in ((-14.0, -18.0), (-4.0, -18.0), (6.0, -18.0), (14.0, -18.0), (-14.0, -11.5), (14.0, -11.5)):
        _add_flush_can_light((ex_l, ey_l), z_s_ceil, r_ft=0.32)

    return grp
