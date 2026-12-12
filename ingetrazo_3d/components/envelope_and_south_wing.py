"""
Layers 5 & 6: Structural Columns/H-Piers (`5_Structural_Frame`) &
Buff-Brick Faceted Envelope, Curtain Walls & South Wing (`6_Envelope_And_South_Wing`).

  - 18"Ø round white concrete columns (including the 3 paired twin-column clusters
    on Rays B, C, D at 5'-4" c/c and the multi-story Well columns rising cleanly
    into the concave plaster reflector vault and below the 1.20 m Fan Roof plenum!)
  - 3 full-height Buff-Brick & Dark-Steel Perimeter H-Piers (B, C, D)
  - 3-Story Faceted North Buff-Brick Curtain Wall (Bays A-B, B-C, C-D, D-E) with
    ribbon window bands, bronze mullions, and exterior vertical wood sun louvers
  - Periodical Lounge East Mt. Hood floor-to-ceiling picture window & louvers
  - One-Story South Entrance Wing (Taller SE Brick Auditorium volume, Glazed Projecting
    Vestibule 316, West Cataloging Wing) & South Entry Canopy with Open Pergola Trellises!
"""

from __future__ import annotations

import math

from phiarchitect.mountangel.vectors import (
    AaltoGeometry,
    get_faceted_curtain_bays_ft,
    get_h_pier_polygons_ft,
    get_north_perimeter_with_pockets_ft,
)

from .primitives import (
    MATERIALS,
    add_aalto_door_pull_ft,
    add_aalto_door_pushbar_ft,
    add_cylinder_ft,
    add_extruded_polygon_ft,
    add_louver_bank_ft,
    add_oriented_box_ft,
    add_quad,
    add_tri,
    add_wall_strip_ft,
    as_concrete,
    as_steel,
    create_scene_group,
    m_ft,
    offset_polyline_right_ft,
    triangulate_polygon_2d,
    xy_m,
)


def _lerp2(a: tuple[float, float], b: tuple[float, float], t: float) -> tuple[float, float]:
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def _add_hpier_l2_solid_ft(
    mesh_struct,
    hp_poly_l2_ft: list[tuple[float, float]],
    z_bot_m: float,
    z_top_m: float,
) -> None:
    """
    Build a watertight 2-manifold Level 2 H-Column solid (`45-s14` Row 3, `ST-12`):
    inner pocket closed flush with `white_plaster` facing the Level 2 cubicle corridor,
    outer fins & exterior legs in `buff_brick_dark`.
    """
    pts_m = [xy_m(p) for p in hp_poly_l2_ft]
    if len(pts_m) < 8:
        return
    p_inner_a, p_inner_b = pts_m[6], pts_m[7]
    ccw_pts, tris = triangulate_polygon_2d(pts_m)
    brick_side = as_concrete(MATERIALS["buff_brick_dark"])
    conc_cap = as_concrete(MATERIALS["concrete"])
    plaster_in = as_concrete(MATERIALS["white_plaster"])

    for i0, i1, i2 in tris:
        a, b, c = ccw_pts[i0], ccw_pts[i1], ccw_pts[i2]
        add_tri(mesh_struct, (*a, z_top_m), (*b, z_top_m), (*c, z_top_m), conc_cap)
        add_tri(mesh_struct, (*a, z_bot_m), (*c, z_bot_m), (*b, z_bot_m), conc_cap)

    m = len(ccw_pts)
    for ei in range(m):
        p0, p1 = ccw_pts[ei], ccw_pts[(ei + 1) % m]
        is_inner_closure = (
            (math.hypot(p0[0] - p_inner_a[0], p0[1] - p_inner_a[1]) < 1e-4 and math.hypot(p1[0] - p_inner_b[0], p1[1] - p_inner_b[1]) < 1e-4)
            or (math.hypot(p0[0] - p_inner_b[0], p0[1] - p_inner_b[1]) < 1e-4 and math.hypot(p1[0] - p_inner_a[0], p1[1] - p_inner_a[1]) < 1e-4)
        )
        mat = plaster_in if is_inner_closure else brick_side
        add_quad(mesh_struct, (*p0, z_bot_m), (*p1, z_bot_m), (*p1, z_top_m), (*p0, z_top_m), mat)


def _add_hpier_solid_ft(
    mesh_struct,
    mesh_env,
    hp_poly_ft: list[tuple[float, float]],
    z_bot_m: float,
    z_l3_m: float,
    z_fan_low_m: float,
    z_top_m: float,
    has_alcove_window: bool = False,
):
    """
    Build a 100% watertight 2-manifold H-Column pier (`5_Structural_Frame`), with:
      - Interior Level 3 alcove faces (`p10->p9`, `p9->p8`, `p8->p7` over `z_l3 .. z_fan_low`) finished
        in crisp `white_plaster` while exterior fins & scupper pocket are `buff_brick_dark`
      - Optional eye-level square punched window (`HPier_D` on Ray D = 65.72° ENE framing Mt. Hood on entry;
        Sheets 05-a5, 11-a11 & 12-a12) with closed dark-bronze frame and clear glazing in `6_Envelope_And_South_Wing`.
    """
    pts_m = [xy_m(p) for p in hp_poly_ft]
    # hp_poly_ft is 12 vertices in CW order:
    # 0:L_tip_out, 1:L_tip_in, 2:wL_out, 3:wR_out, 4:R_tip_in, 5:R_tip_out,
    # 6:R_bot_out, 7:R_bot_in, 8:wR_in,  9:wL_in,  10:L_bot_in, 11:L_bot_out
    brick_side = as_concrete(MATERIALS["buff_brick_dark"])
    brick_top = as_concrete(MATERIALS["buff_brick"])
    conc_bot = as_concrete(MATERIALS["concrete"])
    plaster = as_concrete(MATERIALS["white_plaster"])

    # Collar split points `cL` (on L_tip_out->L_bot_out) and `cR` (on R_tip_out->R_bot_out)
    # plus mid-leg spine vertices `bL`, `bR` opposite `wL_out`, `wR_out` so `collar_ccw` never
    # grazes the tapered pocket corners `pts_m[2]` / `pts_m[3]`.
    cL = _lerp2(pts_m[0], pts_m[11], 0.13)
    cR = _lerp2(pts_m[5], pts_m[6], 0.13)
    bL = (
        pts_m[2][0] + 0.5 * (pts_m[0][0] - pts_m[1][0]),
        pts_m[2][1] + 0.5 * (pts_m[0][1] - pts_m[1][1]),
    )
    bR = (
        pts_m[3][0] + 0.5 * (pts_m[5][0] - pts_m[4][0]),
        pts_m[3][1] + 0.5 * (pts_m[5][1] - pts_m[4][1]),
    )

    # Sloped roof-plenum cap height `_z_leg_m(pt)` so interior reading-room alcove legs (`p6..p11`)
    # rise cleanly above the sloped ceiling soffit (+Z) while staying strictly buried below the built-up roof!
    wp3a_m = xy_m(AaltoGeometry.WP3A)
    r_hinge_m = m_ft(67.0)
    r_outer_ref_m = max(
        r_hinge_m + 1.0,
        min(
            math.hypot(pts_m[2][0] - wp3a_m[0], pts_m[2][1] - wp3a_m[1]),
            math.hypot(pts_m[3][0] - wp3a_m[0], pts_m[3][1] - wp3a_m[1]),
        )
        + m_ft(0.8),
    )

    def _z_leg_m(pt_xy: tuple[float, float]) -> float:
        r_m = math.hypot(pt_xy[0] - wp3a_m[0], pt_xy[1] - wp3a_m[1])
        u = max(0.0, min(1.0, (r_m - r_hinge_m) / (r_outer_ref_m - r_hinge_m)))
        return (z_fan_low_m + 0.08) + u * ((z_top_m - 0.62) - (z_fan_low_m + 0.08))

    leg_L_ccw = [cL, pts_m[11], pts_m[10], pts_m[9], bL]
    leg_R_ccw = [pts_m[8], pts_m[7], pts_m[6], cR, bR]
    collar_ccw = [pts_m[0], cL, bL, pts_m[9], pts_m[8], bR, cR, pts_m[5], pts_m[4], pts_m[3], pts_m[2], pts_m[1]]

    if not has_alcove_window:
        for sub_ccw, is_collar in ((leg_L_ccw, False), (leg_R_ccw, False), (collar_ccw, True)):
            _, tris = triangulate_polygon_2d(sub_ccw)
            for i0, i1, i2 in tris:
                a, b, c = sub_ccw[i0], sub_ccw[i1], sub_ccw[i2]
                za = z_top_m if is_collar else _z_leg_m(a)
                zb = z_top_m if is_collar else _z_leg_m(b)
                zc = z_top_m if is_collar else _z_leg_m(c)
                add_tri(mesh_struct, (*a, za), (*b, zb), (*c, zc), brick_top)
                add_tri(mesh_struct, (*a, z_bot_m), (*c, z_bot_m), (*b, z_bot_m), conc_bot)

        full_ccw = [pts_m[0], cL, pts_m[11], pts_m[10], pts_m[9], pts_m[8], pts_m[7], pts_m[6], cR, pts_m[5], pts_m[4], pts_m[3], pts_m[2], pts_m[1]]
        alcove_edges = {3, 4, 5}  # p10->p9, p9->p8, p8->p7
        m = len(full_ccw)
        for ei in range(m):
            p0, p1 = full_ccw[ei], full_ccw[(ei + 1) % m]
            add_quad(mesh_struct, (*p0, z_bot_m), (*p1, z_bot_m), (*p1, z_l3_m), (*p0, z_l3_m), brick_side)
            mat_l3 = plaster if ei in alcove_edges else brick_side
            add_quad(mesh_struct, (*p0, z_l3_m), (*p1, z_l3_m), (*p1, _z_leg_m(p1)), (*p0, _z_leg_m(p0)), mat_l3)

        mc = len(collar_ccw)
        for ei in range(mc):
            p0, p1 = collar_ccw[ei], collar_ccw[(ei + 1) % mc]
            add_quad(mesh_struct, (*p0, _z_leg_m(p0)), (*p1, _z_leg_m(p1)), (*p1, z_top_m), (*p0, z_top_m), brick_side)
        return

    # Genus-1 H-Pier (`HPier_D`) pierced by the eye-level square Mt. Hood alcove window:
    # Clear structural opening: u = 0.21..0.79 (~3'-8" wide) x z = +1.04..+2.14 m (+3'-5" sill to +7'-0" head)
    u0, u1 = 0.21, 0.79
    z_sill = z_l3_m + 1.04
    z_head = z_l3_m + 2.14

    wo0 = _lerp2(pts_m[2], pts_m[3], u0)
    wo1 = _lerp2(pts_m[2], pts_m[3], u1)
    wi0 = _lerp2(pts_m[9], pts_m[8], u0)
    wi1 = _lerp2(pts_m[9], pts_m[8], u1)

    collar_L = [pts_m[0], cL, bL, pts_m[9], wi0, wo0, pts_m[2], pts_m[1]]
    collar_C = [wo0, wi0, wi1, wo1]
    collar_R = [pts_m[5], pts_m[4], pts_m[3], wo1, wi1, pts_m[8], bR, cR]

    for sub_ccw, is_collar in (
        (leg_L_ccw, False),
        (leg_R_ccw, False),
        (collar_L, True),
        (collar_C, True),
        (collar_R, True),
    ):
        _, tris = triangulate_polygon_2d(sub_ccw)
        for i0, i1, i2 in tris:
            a, b, c = sub_ccw[i0], sub_ccw[i1], sub_ccw[i2]
            za = z_top_m if is_collar else _z_leg_m(a)
            zb = z_top_m if is_collar else _z_leg_m(b)
            zc = z_top_m if is_collar else _z_leg_m(c)
            add_tri(mesh_struct, (*a, za), (*b, zb), (*c, zc), brick_top)
            add_tri(mesh_struct, (*a, z_bot_m), (*c, z_bot_m), (*b, z_bot_m), conc_bot)

    z_low_tiers = [z_bot_m, z_l3_m, z_sill, z_head, None]
    low_L = [pts_m[0], cL, pts_m[11], pts_m[10], pts_m[9], wi0, wo0, pts_m[2], pts_m[1]]
    low_R = [pts_m[5], pts_m[4], pts_m[3], wo1, wi1, pts_m[8], pts_m[7], pts_m[6], cR]

    for ti in range(len(z_low_tiers) - 1):
        za_fixed, zb_fixed = z_low_tiers[ti], z_low_tiers[ti + 1]
        in_l3 = ti >= 1
        for ei in range(len(low_L)):
            if ei == 5:
                continue
            p0, p1 = low_L[ei], low_L[(ei + 1) % len(low_L)]
            zb0 = _z_leg_m(p0) if zb_fixed is None else zb_fixed
            zb1 = _z_leg_m(p1) if zb_fixed is None else zb_fixed
            mat = plaster if (in_l3 and ei in (3, 4)) else brick_side
            add_quad(mesh_struct, (*p0, za_fixed), (*p1, za_fixed), (*p1, zb1), (*p0, zb0), mat)
        for ei in range(len(low_R)):
            if ei == 3:
                continue
            p0, p1 = low_R[ei], low_R[(ei + 1) % len(low_R)]
            zb0 = _z_leg_m(p0) if zb_fixed is None else zb_fixed
            zb1 = _z_leg_m(p1) if zb_fixed is None else zb_fixed
            mat = plaster if (in_l3 and ei in (4, 5)) else brick_side
            add_quad(mesh_struct, (*p0, za_fixed), (*p1, za_fixed), (*p1, zb1), (*p0, zb0), mat)
        if ti != 2:
            zbo0 = _z_leg_m(wo0) if zb_fixed is None else zb_fixed
            zbo1 = _z_leg_m(wo1) if zb_fixed is None else zb_fixed
            zbi0 = _z_leg_m(wi0) if zb_fixed is None else zb_fixed
            zbi1 = _z_leg_m(wi1) if zb_fixed is None else zb_fixed
            add_quad(mesh_struct, (*wo1, za_fixed), (*wo0, za_fixed), (*wo0, zbo0), (*wo1, zbo1), brick_side)
            add_quad(mesh_struct, (*wi0, za_fixed), (*wi1, za_fixed), (*wi1, zbi1), (*wi0, zbi0), plaster if in_l3 else brick_side)

    collar_sub_ccw = [pts_m[0], cL, bL, pts_m[9], wi0, wi1, pts_m[8], bR, cR, pts_m[5], pts_m[4], pts_m[3], wo1, wo0, pts_m[2], pts_m[1]]
    for ei in range(len(collar_sub_ccw)):
        p0, p1 = collar_sub_ccw[ei], collar_sub_ccw[(ei + 1) % len(collar_sub_ccw)]
        add_quad(mesh_struct, (*p0, _z_leg_m(p0)), (*p1, _z_leg_m(p1)), (*p1, z_top_m), (*p0, z_top_m), brick_side)

    # Window tunnel reveals (z_sill .. z_head): sill (+Z), head (-Z), left jamb (+u), right jamb (-u)
    add_quad(mesh_struct, (*wo0, z_sill), (*wi0, z_sill), (*wi1, z_sill), (*wo1, z_sill), plaster)
    add_quad(mesh_struct, (*wo0, z_head), (*wo1, z_head), (*wi1, z_head), (*wi0, z_head), plaster)
    add_quad(mesh_struct, (*wi0, z_sill), (*wo0, z_sill), (*wo0, z_head), (*wi0, z_head), plaster)
    add_quad(mesh_struct, (*wo1, z_sill), (*wi1, z_sill), (*wi1, z_head), (*wo1, z_head), plaster)

    # Closed 2-manifold dark-bronze picture-window frame + clear square glazing in Layer 6 (`mesh_env`)
    f_out0 = _lerp2(_lerp2(wo0, wi0, 0.32), _lerp2(wo1, wi1, 0.32), 0.008)
    f_out1 = _lerp2(_lerp2(wo0, wi0, 0.32), _lerp2(wo1, wi1, 0.32), 0.992)
    b_out0 = _lerp2(_lerp2(wo0, wi0, 0.68), _lerp2(wo1, wi1, 0.68), 0.008)
    b_out1 = _lerp2(_lerp2(wo0, wi0, 0.68), _lerp2(wo1, wi1, 0.68), 0.992)

    f_in0 = _lerp2(_lerp2(wo0, wi0, 0.32), _lerp2(wo1, wi1, 0.32), 0.056)
    f_in1 = _lerp2(_lerp2(wo0, wi0, 0.32), _lerp2(wo1, wi1, 0.32), 0.944)
    b_in0 = _lerp2(_lerp2(wo0, wi0, 0.68), _lerp2(wo1, wi1, 0.68), 0.056)
    b_in1 = _lerp2(_lerp2(wo0, wi0, 0.68), _lerp2(wo1, wi1, 0.68), 0.944)

    zo0, zo1 = z_sill + 0.006, z_head - 0.006
    zi0, zi1 = z_sill + 0.056, z_head - 0.056
    f_mat = MATERIALS["mullion_bronze"]

    # Front (exterior pocket side, +r normal) & Back (interior alcove side, -r normal) 4-quad mitered rings
    O_f = [(*f_out0, zo0), (*f_out1, zo0), (*f_out1, zo1), (*f_out0, zo1)]
    I_f = [(*f_in0, zi0), (*f_in1, zi0), (*f_in1, zi1), (*f_in0, zi1)]
    O_b = [(*b_out0, zo0), (*b_out1, zo0), (*b_out1, zo1), (*b_out0, zo1)]
    I_b = [(*b_in0, zi0), (*b_in1, zi0), (*b_in1, zi1), (*b_in0, zi1)]
    for k in range(4):
        kn = (k + 1) % 4
        add_quad(mesh_env, O_f[k], O_f[kn], I_f[kn], I_f[k], f_mat)
        add_quad(mesh_env, O_b[kn], O_b[k], I_b[k], I_b[kn], f_mat)
        add_quad(mesh_env, O_b[k], O_b[kn], O_f[kn], O_f[k], f_mat)
        add_quad(mesh_env, I_f[k], I_f[kn], I_b[kn], I_b[k], f_mat)

    # Clear square glass pane centered in frame (`trans_pos`, allowing unobstructed sightline & solar beam!)
    g_f0 = _lerp2(_lerp2(wo0, wi0, 0.47), _lerp2(wo1, wi1, 0.47), 0.056)
    g_f1 = _lerp2(_lerp2(wo0, wi0, 0.47), _lerp2(wo1, wi1, 0.47), 0.944)
    g_b0 = _lerp2(_lerp2(wo0, wi0, 0.53), _lerp2(wo1, wi1, 0.53), 0.056)
    g_b1 = _lerp2(_lerp2(wo0, wi0, 0.53), _lerp2(wo1, wi1, 0.53), 0.944)
    g_mat = MATERIALS["glass_clear"]
    Gf = [(*g_f0, zi0), (*g_f1, zi0), (*g_f1, zi1), (*g_f0, zi1)]
    Gb = [(*g_b0, zi0), (*g_b1, zi0), (*g_b1, zi1), (*g_b0, zi1)]
    add_quad(mesh_env, Gf[0], Gf[1], Gf[2], Gf[3], g_mat)
    add_quad(mesh_env, Gb[1], Gb[0], Gb[3], Gb[2], g_mat)
    for k in range(4):
        kn = (k + 1) % 4
        add_quad(mesh_env, Gb[k], Gb[kn], Gf[kn], Gf[k], g_mat)


def _add_faceted_curtain_bay(
    mesh,
    p0_ft: tuple[float, float],
    p1_ft: tuple[float, float],
    z_l2_m: float,
    z_l3_m: float,
    z_parapet_m: float,
    trim_start_ft: float = 0.0,
    trim_end_ft: float = 0.0,
    bay_idx: int = 0,
):
    """
    Build one cantilevered Level 2–3 faceted North bay (A-B, B-C, C-D, or D-E)
    terminating flush against the mitered outer fin tips of H-Columns B, C, D
    (Sheets 11-a11, 12-a12, 17-a17 Sec. 1, 21-a21 Det. 1–6 & Photos EX-14/15, ST-06/10/11/12):
      - **Level 2 (Bottom Row)**: Carrel ribbon window (`+3'-1"` sill to `+11'-9"` head) recessed
        inside the buff-brick opening behind Aalto's **dense fixed vertical wood louver screen**
        (`8" o.c.`, ~66–72 slim `1 3/8" x 5"` vertical slats framed in dark steel top/bottom/jamb
        angles, sitting **flush inside the brick reveal** with zero exterior projection).
      - **Solid Buff-Brick Band**: Monumental outer buff-brick + inner white-plaster reading-room
        wall rising to **above head height (`+8'-4"` / `+2.55 m`)** on Level 3 behind stacks/carrels.
      - **Level 3 (Top Row)**: High clerestory window band (`+2.55 .. +4.58 m`, `12` equal bays on
        A-B/B-C/C-D per Window `A`, `13` equal bays on D-E per Window `B` with 3-lite operable vent
        sashes in the 2nd bay from each end) topped by a **dark anodized-aluminum fascia band**
        (`ANODIZED ALUM FASCIA, TYP.`), screened by **wide-spaced projecting vertical wood fins**
        aligned **1:1 on every window mullion and both jambs** (`13` or `14` fins/bay, projecting
        proud of the brick/fascia, hanging `7"` below the sill and rising to the copper coping!).
    """
    dx, dy = p1_ft[0] - p0_ft[0], p1_ft[1] - p0_ft[1]
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    # Inward normal (Southward into fan: rotate clockwise 90 deg -> (uy, -ux))
    ix, iy = uy, -ux
    # Outward normal (Northward exterior face)
    nx, ny = -ix, -iy

    q0 = (p0_ft[0] + ux * trim_start_ft, p0_ft[1] + uy * trim_start_ft)
    q1 = (p1_ft[0] - ux * trim_end_ft, p1_ft[1] - uy * trim_end_ft)
    qdx, qdy = q1[0] - q0[0], q1[1] - q0[1]
    eff_L = max(8.0, math.hypot(qdx, qdy))

    z_l2_sill = z_l2_m + 0.95        # -3.32 m (+3'-1 3/8" above L2 floor; Sheet 17-a17 Sec. 1)
    z_l2_head = z_l2_sill + 2.64     # -0.68 m (8'-8" window opening; 2'-2 5/8" below L3 floor)
    z_l3_sill = z_l3_m + 2.55        # +2.55 m (+8'-4" above L3 floor — clear above stacks!)
    z_l3_head = 4.58                 # +4.58 m (just below the +4.62 m upward-sweeping ceiling soffit!)

    # Outer Mount Angel buff-brick wythe (`offset_mode="right"`, 0.72 ft thick)
    # Note: Above Level 3 glass (`z_l3_head .. z_parapet_m`) is the recessed dark anodized-aluminum
    # fascia panel (`ANODIZED ALUM FASCIA, TYP.`, Sheet 12-a12 & EX-14/15), NOT buff brick!
    brick_bands = [
        (z_l2_m - 0.30, z_l2_sill),
        (z_l2_head, z_l3_sill),
    ]
    for zb, zt in brick_bands:
        add_wall_strip_ft(mesh, [q0, q1], 0.72, zb, zt, MATERIALS["buff_brick"], offset_mode="right")

    # Recessed dark anodized-aluminum fascia band spanning above Level 3 glass up to the copper coping
    fa0 = (q0[0] + ix * 0.18, q0[1] + iy * 0.18)
    fa1 = (q1[0] + ix * 0.18, q1[1] + iy * 0.18)
    add_wall_strip_ft(mesh, [fa0, fa1], 0.54, z_l3_head, z_parapet_m, MATERIALS["steel_pier"], offset_mode="right")

    # Inner crisp white-plaster reading-room backing wythe (inset 0.75 ft, 0.37 ft thick -> total 1.12 ft wall)
    pl0 = (q0[0] + ix * 0.75, q0[1] + iy * 0.75)
    pl1 = (q1[0] + ix * 0.75, q1[1] + iy * 0.75)
    plaster_bands = [
        (z_l2_m + 0.01, z_l2_sill),
        (z_l2_head, z_l3_m - 0.30),
        (z_l3_m + 0.01, z_l3_sill),
        (z_l3_head, 4.61),
    ]
    for zb, zt in plaster_bands:
        add_wall_strip_ft(mesh, [pl0, pl1], 0.37, zb, zt, MATERIALS["white_plaster"], offset_mode="right")
    # Inner brick parapet band above the +4.93 m outer roof deck
    add_wall_strip_ft(mesh, [pl0, pl1], 0.37, 4.94, z_parapet_m, MATERIALS["buff_brick"], offset_mode="right")

    # Glazing plane (`+0.48 ft` inward from outer brick face)
    g0 = (q0[0] + ix * 0.48, q0[1] + iy * 0.48)
    g1 = (q1[0] + ix * 0.48, q1[1] + iy * 0.48)
    ang_bay_deg = math.degrees(math.atan2(dy, dx))
    ang_out_deg = math.degrees(math.atan2(ny, nx))
    mull_mat = MATERIALS["mullion_bronze"]
    wood_mat = MATERIALS["louver_wood"]

    # -------------------------------------------------------------------------
    # 1. BOTTOM ROW — LEVEL 2 CARREL WINDOWS & DENSE RECESSED WOOD LOUVER COMB
    #    Sheets 11-a11 Det. 10, 12-a12 Windows C/D/E/F, 21-a21 Det. 5 & EX-14
    # -------------------------------------------------------------------------
    add_wall_strip_ft(mesh, [g0, g1], 0.16, z_l2_sill, z_l2_head, MATERIALS["glass_clear"], offset_mode="center")
    add_wall_strip_ft(mesh, [g0, g1], 0.42, z_l2_sill, z_l2_sill + 0.07, mull_mat, offset_mode="center")
    add_wall_strip_ft(mesh, [g0, g1], 0.42, z_l2_head - 0.07, z_l2_head, mull_mat, offset_mode="center")

    n_l2_bays = 11 if bay_idx == 3 else 10
    for k in range(n_l2_bays + 1):
        t = k / n_l2_bays
        mx = g0[0] + (g1[0] - g0[0]) * t
        my = g0[1] + (g1[1] - g0[1]) * t
        add_oriented_box_ft(mesh, (mx, my), 0.20, 0.44, ang_bay_deg, z_l2_sill, z_l2_head, mull_mat)

    # Recessed dark steel L-angle frame flush inside the buff-brick opening (`0.02..0.44 ft` inward)
    f2_0 = (q0[0] + ix * 0.23, q0[1] + iy * 0.23)
    f2_1 = (q1[0] + ix * 0.23, q1[1] + iy * 0.23)
    add_wall_strip_ft(mesh, [f2_0, f2_1], 0.40, z_l2_sill, z_l2_sill + 0.045, mull_mat, offset_mode="center")
    add_wall_strip_ft(mesh, [f2_0, f2_1], 0.40, z_l2_head - 0.045, z_l2_head, mull_mat, offset_mode="center")
    for end_pt in (
        (f2_0[0] + ux * 0.05, f2_0[1] + uy * 0.05),
        (f2_1[0] - ux * 0.05, f2_1[1] - uy * 0.05),
    ):
        add_oriented_box_ft(mesh, end_pt, 0.10, 0.40, ang_bay_deg, z_l2_sill, z_l2_head, mull_mat)

    # Dense fixed vertical wood louvers @ 8" o.c. (`0.667 ft`), flush inside the brick opening!
    l2_spacing_ft = 0.667
    n_l2_slats = max(12, round((eff_L - 0.24) / l2_spacing_ft))
    for i in range(1, n_l2_slats):
        t = (0.12 + (eff_L - 0.24) * (i / n_l2_slats)) / eff_L
        sx = f2_0[0] + (f2_1[0] - f2_0[0]) * t
        sy = f2_0[1] + (f2_1[1] - f2_0[1]) * t
        add_oriented_box_ft(
            mesh,
            (sx, sy),
            0.42,
            0.115,
            ang_out_deg,
            z_l2_sill + 0.045,
            z_l2_head - 0.045,
            wood_mat,
        )

    # -------------------------------------------------------------------------
    # 2. TOP ROW — LEVEL 3 CLERESTORY & WIDE-SPACED PROJECTING VERTICAL WOOD FINS
    #    Sheets 11-a11 Det. 9/11, 12-a12 Windows A & B, 21-a21 Det. 1–4 & EX-15
    # -------------------------------------------------------------------------
    add_wall_strip_ft(mesh, [g0, g1], 0.16, z_l3_sill, z_l3_head, MATERIALS["glass_clear"], offset_mode="center")
    add_wall_strip_ft(mesh, [g0, g1], 0.46, z_l3_sill, z_l3_sill + 0.08, mull_mat, offset_mode="center")
    add_wall_strip_ft(mesh, [g0, g1], 0.46, z_l3_head - 0.08, z_l3_head, mull_mat, offset_mode="center")

    # Window A (Bays A-B, B-C, C-D): 12 equal spaces = 13 projecting vertical wood fins
    # Window B (Bay D-E):            13 equal spaces = 14 projecting vertical wood fins
    n_l3_bays = 13 if bay_idx == 3 else 12
    z_fin_bot = z_l3_sill - 0.18       # ~7" drop below brick sill (Sheet 11-a11 Det. 11 & EX-15)
    z_fin_top = z_parapet_m - 0.01     # meets underside of continuous copper parapet coping
    fin_depth_ft = 0.78                # extends from recessed fascia (`+0.16 ft` in) to `0.62 ft` proud!
    fin_thick_ft = 0.16

    for k in range(n_l3_bays + 1):
        t = k / n_l3_bays
        # Bronze structural window mullion at glass plane
        mx = g0[0] + (g1[0] - g0[0]) * t
        my = g0[1] + (g1[1] - g0[1]) * t
        add_oriented_box_ft(mesh, (mx, my), 0.22, 0.46, ang_bay_deg, z_l3_sill, z_l3_head, mull_mat)

        # Projecting exterior vertical wood fin aligned 1:1 on EVERY mullion and both jambs
        # Inset end fins half-thickness cleanly inside bay boundary so jambs stay flush
        t_fin = t
        if k == 0:
            t_fin = (fin_thick_ft * 0.55) / eff_L
        elif k == n_l3_bays:
            t_fin = 1.0 - (fin_thick_ft * 0.55) / eff_L
        fx = q0[0] + qdx * t_fin + nx * 0.23
        fy = q0[1] + qdy * t_fin + ny * 0.23
        add_oriented_box_ft(mesh, (fx, fy), fin_depth_ft, fin_thick_ft, ang_out_deg, z_fin_bot, z_fin_top, wood_mat)

    # 3-lite horizontal operable vent muntins in the 2nd bay from each end (`12-a12` Win A/B & `EX-15`)
    l3_h = z_l3_head - z_l3_sill
    for vent_idx in (1, n_l3_bays - 2):
        ta = vent_idx / n_l3_bays
        tb = (vent_idx + 1) / n_l3_bays
        va = (g0[0] + (g1[0] - g0[0]) * ta, g0[1] + (g1[1] - g0[1]) * ta)
        vb = (g0[0] + (g1[0] - g0[0]) * tb, g0[1] + (g1[1] - g0[1]) * tb)
        for frac in (0.33, 0.67):
            zm = z_l3_sill + l3_h * frac
            add_wall_strip_ft(mesh, [va, vb], 0.26, zm - 0.035, zm + 0.035, mull_mat, offset_mode="center")


def _add_stepped_l1_concrete_bay(
    mesh,
    p0_ft: tuple[float, float],
    p1_ft: tuple[float, float],
    z_base_m: float,
    z_l1_m: float,
    z_l2_m: float,
    trim_start_ft: float = 0.0,
    trim_end_ft: float = 0.0,
):
    """
    Build the stepped-back Level 1 exposed-concrete foundation wall & high clerestory
    ribbon windows (`(M)` on North Elevation Sheet 12 & Sheet 17-a17 Section 1) flush with H-column U-channels.
    """
    dx, dy = p1_ft[0] - p0_ft[0], p1_ft[1] - p0_ft[1]
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    ix, iy = uy, -ux

    q0 = (p0_ft[0] + ux * trim_start_ft, p0_ft[1] + uy * trim_start_ft)
    q1 = (p1_ft[0] - ux * trim_end_ft, p1_ft[1] - uy * trim_end_ft)

    # Sheet 17-a17 Sec. 1: L1 floor-to-L2 = 14'-6" (4.42 m); high ribbon window ~6'-8"..10'-10" above L1
    z_win_bot = z_l1_m + 2.35
    z_win_top = z_l2_m - 0.68
    conc_mat = as_concrete(MATERIALS["concrete"])
    add_wall_strip_ft(mesh, [q0, q1], 1.15, z_base_m, z_win_bot, conc_mat, offset_mode="right")
    add_wall_strip_ft(mesh, [q0, q1], 1.15, z_win_top, z_l2_m - 0.30, conc_mat, offset_mode="right")

    g0 = (q0[0] + ix * 0.45, q0[1] + iy * 0.45)
    g1 = (q1[0] + ix * 0.45, q1[1] + iy * 0.45)
    add_wall_strip_ft(mesh, [g0, g1], 0.18, z_win_bot, z_win_top, MATERIALS["glass_clear"], offset_mode="center")

    ang_deg = math.degrees(math.atan2(dy, dx))
    eff_L = max(8.0, L - trim_start_ft - trim_end_ft)
    n_mull = max(4, int(eff_L / 6.0))
    for k in range(n_mull + 1):
        t = k / n_mull
        mx = g0[0] + (g1[0] - g0[0]) * t
        my = g0[1] + (g1[1] - g0[1]) * t
        add_oriented_box_ft(mesh, (mx, my), 0.22, 0.48, ang_deg, z_win_bot, z_win_top, MATERIALS["mullion_bronze"])


def _add_mitered_strip_between_offsets_ft(
    mesh,
    pts_ft: list[tuple[float, float]],
    d_outer_ft: float,
    d_inner_ft: float,
    z0_m: float,
    z1_m: float,
    attrs: dict,
    side_attrs: dict | None = None,
):
    """Extrude an exact mitered wall wythe bounded by inward offsets `d_outer_ft` and `d_inner_ft`."""
    outer_chain = offset_polyline_right_ft(pts_ft, d_outer_ft)
    inner_chain = offset_polyline_right_ft(pts_ft, d_inner_ft)
    poly_ft = [*outer_chain, *reversed(inner_chain)]
    add_extruded_polygon_ft(mesh, poly_ft, z0_m, z1_m, attrs, side_attrs or attrs)


def build_envelope_and_south_wing(scene):
    G = AaltoGeometry
    z_crawl = m_ft(G.Z_CRAWL_FT)            # -10.67 m (-35'-0")
    z_l1 = m_ft(G.Z_L1_FT)                  #  -8.69 m (-28'-6" / EL. +100'-0")
    z_l2 = m_ft(G.Z_L2_FT)                  #  -4.27 m (-14'-0" / EL. +114'-6")
    z_l3 = m_ft(G.Z_L3_FT)                  #   0.00 m (  0'-0" / EL. +128'-6")
    z_lobby = m_ft(G.Z_LOBBY_FT)            #  +0.41 m ( +1'-4" / EL. +129'-10")
    z_canopy = m_ft(G.Z_CANOPY_FT)          #  +3.30 m (+10'-10")
    z_s_ceil = m_ft(G.Z_SOUTH_CEIL_FT)      #  +3.19 m (+10'-5 1/2")
    z_fan_ceil = m_ft(G.Z_FAN_CEIL_FT)      #  +3.45 m (+11'-4" / EL. +139'-10")
    z_hb_bot = m_ft(G.Z_HEADER_BEAM_BOT_FT) #  +4.013 m (+13'-2" header beam soffit; 48-s17 Det. B)
    z_s_par = m_ft(G.Z_SOUTH_PARAPET_FT)    #  +4.57 m (+15'-0" South Wing parapet)
    z_fan_high = m_ft(G.Z_FAN_ROOF_HIGH_FT) #  +4.93 m (+16'-2" outer North fan roof deck)
    z_aud_par = m_ft(G.Z_AUDITORIUM_PARAPET_FT)  # +5.88 m (+19'-3 3/8" Auditorium parapet)
    z_par_n = m_ft(G.Z_FAN_PARAPET_N_FT)    #  +5.47 m (+17'-11 3/8" North fan parapet)

    # Centralized South Wing & Periodical Lounge grid anchors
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

    conc_mat = as_concrete(MATERIALS["concrete"])
    col_conc = as_concrete(MATERIALS["white_column"])
    brick_shear = as_concrete(MATERIALS["buff_brick"])

    # =========================================================================
    # LAYER 5: STRUCTURAL COLUMNS, PAIRED COLUMNS & 3 IRREGULAR H-COLUMNS
    # =========================================================================
    grp_str = create_scene_group(scene, "5_Structural_Frame")
    ms = grp_str.mesh

    grp_env = create_scene_group(scene, "6_Envelope_And_South_Wing")
    me = grp_env.mesh

    # 6 Multi-Story Well & Throat Columns:
    #   - `Well_1_WNW`, `Well_2_NNW`, `Well_3_NNE` sit on Radial Axes B, C, D (from WP #3) intersected
    #     with R = 32'-0" around WP #3A, stopping dead-flush under the skylight header beams (`z_hb_bot`).
    #   - `Well_W_South`, `Well_4_ENE`, `South_W1` rise cleanly to the flat Reading Room ceiling (`z_fan_ceil`).
    scoop_well_cols = {"Well_1_WNW", "Well_2_NNW", "Well_3_NNE"}
    for cname, cpt in G.WELL_COLS_FT.items():
        z_top = z_hb_bot if cname in scoop_well_cols else z_fan_ceil
        add_cylinder_ft(ms, cpt, 0.78, z_l1, z_top, col_conc, sides=18)

    # 6 Paired Twin 18"Ø Columns straddling WP #3 Radial Axes B, C, D (5'-4" c/c, Sheet 06-a6 & Sheet 47-s16 Detail D):
    # Terminate cleanly at the flat fan ceiling soffit (`z_fan_ceil = +3.45 m`), below the 1.20 m 24WF68 roof plenum!
    for cpt in G.PAIRED_COLS_FT.values():
        add_cylinder_ft(ms, cpt, 0.75, z_l1, z_fan_ceil, col_conc, sides=18)

    # South Wing & Periodical Lounge Structural Columns (West throat col `(-19.0, 0.0)` rises to `z_fan_ceil`)
    for cpt in G.SOUTH_WING_COLS_FT:
        z_bot = z_l2 if cpt[1] > y_g3 - 0.5 else z_lobby - 0.8
        z_col_top = z_fan_ceil if cpt == (-19.0, 0.0) else z_s_ceil
        add_cylinder_ft(ms, cpt, 0.68, z_bot, z_col_top, col_conc, sides=14)

    # 3 Distinct Irregular Perimeter H-Columns (B @ WP #5, C @ WP #6/#7, D @ WP #8/#9; Sheets 06-a6 & 45-s14):
    #   (a) Level 1 Stepped-Back Concrete U-Channel Piers (+1'-6" inner leg extension)
    for u_poly in get_h_pier_polygons_ft(level=1):
        add_extruded_polygon_ft(ms, u_poly, z_crawl + 0.6, z_l2 - 0.30, conc_mat, conc_mat)

    #   (b) Level 2 Solid-Faced Irregular H-Columns (`45-s14` Row 3, `ST-12`) closing flush to L2 cubicles
    for hp_l2 in get_h_pier_polygons_ft(level=2):
        _add_hpier_l2_solid_ft(ms, hp_l2, z_bot_m=z_l2 - 0.30, z_top_m=z_l3)

    #   (c) Levels 3–Roof Splayed Irregular Buff-Brick H-Columns (with eye-level square Mt. Hood window in HPier_D!)
    for hp_idx, hp_poly in enumerate(get_h_pier_polygons_ft(level=3)):
        _add_hpier_solid_ft(
            ms,
            me,
            hp_poly,
            z_bot_m=z_l3,
            z_l3_m=z_l3,
            z_fan_low_m=z_fan_ceil,
            z_top_m=z_par_n + 0.01,
            has_alcove_window=(hp_idx == 2),  # HPier_D (Ray D = 64.5° ENE) frames Mt. Hood on entry!
        )
        # Exterior rainwater scupper leader pipe tucked into the left corner of the recessed H-pocket (Sheets 07-a7 & 11-a11)
        wx, wy = _lerp2(hp_poly[2], hp_poly[3], 0.12)
        tx = 0.5 * (hp_poly[1][0] + hp_poly[4][0]) - 0.5 * (hp_poly[2][0] + hp_poly[3][0])
        ty = 0.5 * (hp_poly[1][1] + hp_poly[4][1]) - 0.5 * (hp_poly[2][1] + hp_poly[3][1])
        tl = max(1e-4, math.hypot(tx, ty))
        scup_pt = (wx + (tx / tl) * 0.42, wy + (ty / tl) * 0.42)
        add_cylinder_ft(ms, scup_pt, 0.16, z_crawl + 0.6, z_par_n - 0.18, MATERIALS["copper_roof"], sides=12)

    # NOTE: Primary `24WF68` radial roof girders (`36-s5`, `48-s17`) sit concealed inside the 1.20 m Fan Roof
    # plenum above `z_fan_ceil` (+3.45 m); the finished Reading Room ceiling above the stacks is flat, flush
    # white acoustic plaster (`10-a10`, `Angel-090508`) with zero protruding rectangular boxes or ribs.

    # =========================================================================
    # LAYER 6: FACETED NORTH BRICK CURTAIN WALL, ACUTE PROWS & SOUTH WING
    # =========================================================================
    # 4 Cantilevered Level 2–3 Faceted Curtain-Wall Bays:
    #   - Bay 0 (West) trims 3.85 ft (`3'-10"`) from `PT_A` for the solid mitered West Jamb (`Sheet 06-a6 Detail 1`)
    #   - Bay 3 (East) trims 4.10 ft (`4'-1"`) from `PT_E` for the solid mitered East Prow Jamb (`Sheet 06-a6 Detail 2`)
    curtain_bays = get_faceted_curtain_bays_ft()
    west_jamb_trim = 3.85
    east_jamb_trim = 4.10
    for b_idx, (bp0, bp1) in enumerate(curtain_bays):
        t_s = west_jamb_trim if b_idx == 0 else 0.0
        t_e = east_jamb_trim if b_idx == len(curtain_bays) - 1 else 0.0
        _add_faceted_curtain_bay(
            me, bp0, bp1, z_l2, z_l3, z_par_n + 0.01, trim_start_ft=t_s, trim_end_ft=t_e, bay_idx=b_idx
        )

    # Stepped-Back Level 1 Exposed-Concrete Foundation Wall, Clerestory Windows & Mitered L1 Flank Corners
    l1_perim = get_north_perimeter_with_pockets_ft(level=1)
    l1_west_trim = 2.80
    l1_east_trim = 3.10
    l1_bays = [
        (l1_perim[0], l1_perim[1], z_crawl + 1.0, l1_west_trim, 0.0),
        (l1_perim[2], l1_perim[3], z_crawl + 0.6, 0.0, 0.0),
        (l1_perim[4], l1_perim[5], z_crawl + 0.6, 0.0, 0.0),
        (l1_perim[6], l1_perim[7], z_crawl + 1.1, 0.0, l1_east_trim),
    ]
    for lp0, lp1, zb_l1, ts1, te1 in l1_bays:
        _add_stepped_l1_concrete_bay(me, lp0, lp1, zb_l1, z_l1, z_l2, trim_start_ft=ts1, trim_end_ft=te1)

    # Mitered Level 1 Exposed-Concrete West & East Acute Corner / Flank Retaining Walls (Sheets 03-a3 & 11-a11)
    l1_b0_len = math.hypot(l1_perim[1][0] - l1_perim[0][0], l1_perim[1][1] - l1_perim[0][1])
    l1_b3_len = math.hypot(l1_perim[7][0] - l1_perim[6][0], l1_perim[7][1] - l1_perim[6][1])
    l1_jamb_a = _lerp2(l1_perim[0], l1_perim[1], l1_west_trim / l1_b0_len)
    l1_jamb_e = _lerp2(l1_perim[6], l1_perim[7], 1.0 - l1_east_trim / l1_b3_len)
    _add_mitered_strip_between_offsets_ft(
        me,
        [(x_elev, y_g6), G.PT_A_INNER_JUNC, l1_perim[0], l1_jamb_a],
        0.0,
        1.15,
        z_crawl + 1.0,
        z_l2 - 0.30,
        conc_mat,
    )
    _add_mitered_strip_between_offsets_ft(
        me,
        [l1_jamb_e, l1_perim[7], (44.5, 25.0), G.WELL_COLS_FT["Well_4_ENE"]],
        0.0,
        1.15,
        z_crawl + 1.1,
        z_l2 - 0.30,
        conc_mat,
    )

    # Continuous Concrete Cantilever Soffit wrapping seamlessly around North Curtain Wall & BOTH Acute Prows!
    soffit_outer = offset_polyline_right_ft([G.PT_A_INNER_JUNC, *get_north_perimeter_with_pockets_ft(level=3), G.PT_LOUNGE_JUNC], 0.42)
    soffit_inner = offset_polyline_right_ft([G.PT_A_INNER_JUNC, *l1_perim, (44.5, 25.0)], 0.85)
    cantilever_soffit_poly = [*soffit_outer, *reversed(soffit_inner)]
    add_extruded_polygon_ft(me, cantilever_soffit_poly, z_l2 - 0.34, z_l2 - 0.28, conc_mat, conc_mat)

    # Exact Acute Mitered Buff-Brick Veneer Corners & Flank Walls (`Sheet 06-a6 Details 1 & 2`, `Sheet 11-a11`):
    b0_p0, b0_p1 = curtain_bays[0]
    b3_p0, b3_p1 = curtain_bays[-1]
    jamb_A_pt = _lerp2(b0_p0, b0_p1, west_jamb_trim / math.hypot(b0_p1[0] - b0_p0[0], b0_p1[1] - b0_p0[1]))
    jamb_E_pt = _lerp2(b3_p0, b3_p1, 1.0 - east_jamb_trim / math.hypot(b3_p1[0] - b3_p0[0], b3_p1[1] - b3_p0[1]))

    # 1. West Acute Corner (`PT_A` = WP #4):
    _add_mitered_strip_between_offsets_ft(
        me,
        [G.PT_A_INNER_JUNC, G.PT_A, jamb_A_pt],
        0.0,
        0.72,
        z_l2 - 0.34,
        z_par_n + 0.01,
        MATERIALS["buff_brick"],
    )
    _add_mitered_strip_between_offsets_ft(
        me,
        [_lerp2(G.PT_A, G.PT_A_INNER_JUNC, 0.94), G.PT_A, jamb_A_pt],
        0.72,
        1.12,
        z_fan_high - 0.02,
        z_par_n + 0.01,
        MATERIALS["buff_brick"],
    )
    _add_mitered_strip_between_offsets_ft(
        me,
        [(x_elev, y_g6), G.PT_A_INNER_JUNC],
        0.0,
        1.12,
        z_l2 - 0.34,
        z_s_par,
        MATERIALS["buff_brick"],
    )
    for zb_pl, zt_pl in ((z_l2 + 0.01, z_l3 - 0.30), (z_l3 + 0.01, z_fan_ceil - 0.02)):
        _add_mitered_strip_between_offsets_ft(
            me,
            [_lerp2(G.PT_A, G.PT_A_INNER_JUNC, 0.94), G.PT_A, jamb_A_pt],
            0.75,
            1.12,
            zb_pl,
            zt_pl,
            MATERIALS["white_plaster"],
        )

    # 2. East Acute Prow (`PT_E` = WP #10, `Sheet 06-a6 Detail 2 EAST JAMB`):
    _add_mitered_strip_between_offsets_ft(
        me,
        [jamb_E_pt, G.PT_E, G.PT_LOUNGE_JUNC],
        0.0,
        0.72,
        z_l2 - 0.34,
        z_par_n + 0.01,
        MATERIALS["buff_brick"],
    )
    _add_mitered_strip_between_offsets_ft(
        me,
        [jamb_E_pt, G.PT_E, _lerp2(G.PT_E, G.PT_LOUNGE_JUNC, 0.965)],
        0.72,
        1.12,
        z_fan_high - 0.02,
        z_par_n + 0.01,
        MATERIALS["buff_brick"],
    )
    for zb_pl, zt_pl in ((z_l2 + 0.01, z_l3 - 0.30), (z_l3 + 0.01, z_fan_ceil - 0.02)):
        _add_mitered_strip_between_offsets_ft(
            me,
            [jamb_E_pt, G.PT_E, _lerp2(G.PT_E, G.PT_LOUNGE_JUNC, 0.965)],
            0.75,
            1.12,
            zb_pl,
            zt_pl,
            MATERIALS["white_plaster"],
        )

    # Periodical Lounge East Wall featuring Mt. Hood Picture Window & Wood Louvers (`X = X_LOUNGE_E = +52'-2"`)!
    y_lng_top = G.PT_LOUNGE_JUNC[1]
    y_win_n = min(y_lng_top - 4.0, 30.0)
    y_win_s = -4.5
    add_wall_strip_ft(me, [(x_lng_e, y_lng_top), (x_lng_e, y_win_n)], 1.25, z_l2 - 0.8, z_s_par, MATERIALS["buff_brick"], offset_mode="right")
    add_wall_strip_ft(me, [(x_lng_e, y_win_s), (x_lng_e, y_g5)], 1.25, z_l2 - 0.8, z_s_par, MATERIALS["buff_brick"], offset_mode="right")
    add_wall_strip_ft(me, [(x_lng_e, y_win_n), (x_lng_e, y_win_s)], 1.15, z_l2 - 0.8, z_l3 + 0.25, MATERIALS["buff_brick"], offset_mode="right")
    add_wall_strip_ft(me, [(x_lng_e, y_win_n), (x_lng_e, y_win_s)], 1.15, z_s_ceil - 0.05, z_s_par, MATERIALS["buff_brick"], offset_mode="right")
    # Tall Mt. Hood Picture Window (L3) & Louvers
    add_wall_strip_ft(me, [(x_lng_e, y_win_n), (x_lng_e, y_win_s)], 0.20, z_l3 + 0.25, z_s_ceil - 0.05, MATERIALS["glass_clear"])
    for wy in range(-4, int(y_win_n) + 1, 4):
        add_oriented_box_ft(me, (x_lng_e, float(wy)), 0.60, 0.24, 0.0, z_l3 + 0.25, z_s_ceil - 0.05, MATERIALS["mullion_bronze"])
    add_louver_bank_ft(me, (x_lng_e + 0.4, y_win_n - 0.5), (x_lng_e + 0.4, y_win_s + 0.5), z_l3 + 2.0, z_s_ceil - 0.10, spacing_ft=2.2, blade_depth_ft=1.0)

    # =========================================================================
    # ONE-STORY SOUTH ENTRANCE WING (TALLER AUDITORIUM, LOBBY & WEST WING)
    # =========================================================================
    # Rare Book Vault East Concrete Bearing Wall (rising to z_s_par = +4.57 m)
    add_wall_strip_ft(
        me,
        [(x_lng_e, y_g5), (x_aud_e, y_g5), (x_aud_e, y_g4)],
        1.35,
        z_lobby - 0.55,
        z_s_par,
        brick_shear,
        offset_mode="right",
    )

    # Taller SE Auditorium Buff-Brick Envelope (`z_aud_par = +5.88 m`) WITH Wrapping Louvered Clerestory Windows
    # & East Rear EXIT Door (`Sheets 11-a11, 12-a12, 16-a16`; `AU-01/06/09/11`, `EX-05/08/09`)!
    z_aud_bot = z_lobby - 0.55
    z_cl_bot = z_lobby + 2.68      # Clerestory sill (~+8'-9" above Lobby)
    z_cl_top = z_lobby + 4.24      # Clerestory head (~+13'-11" above Lobby, below parapet)
    z_exit_top = z_lobby + 2.13    # 7'-0" East rear EXIT door head

    # North/NW solid brick walls connecting Vault & Auditorium along Grid 4
    add_wall_strip_ft(
        me,
        [(18.5, y_g4), (18.5, -13.8), (36.8, -13.8), (36.8, y_g4), (x_aud_e, y_g4)],
        1.35, z_aud_bot, z_aud_par, brick_shear, offset_mode="right",
    )

    # EAST AUDITORIUM WALL (`X = x_aud_e`, `Y = y_g4..-61.0`):
    #   - North clerestory bay (`Y = -22.5..-39.5`), East EXIT door (`Y = -42.5..-46.0`), solid SE stage wall
    y_ec_n, y_ec_s = y_g4 - 1.0, -39.5
    y_ex_n, y_ex_s = -42.4, -45.9
    # Full-height solid piers flanking East clerestory & EXIT door
    add_wall_strip_ft(me, [(x_aud_e, y_g4), (x_aud_e, y_ec_n)], 1.35, z_aud_bot, z_aud_par, brick_shear, offset_mode="right")
    add_wall_strip_ft(me, [(x_aud_e, y_ec_s), (x_aud_e, y_ex_n)], 1.35, z_aud_bot, z_aud_par, brick_shear, offset_mode="right")
    add_wall_strip_ft(me, [(x_aud_e, y_ex_s), (x_aud_e, y_g1)], 1.35, z_aud_bot, z_aud_par, brick_shear, offset_mode="right")
    # Solid spandrel below & parapet above East clerestory window
    add_wall_strip_ft(me, [(x_aud_e, y_ec_n), (x_aud_e, y_ec_s)], 1.35, z_aud_bot, z_cl_bot, brick_shear, offset_mode="right")
    add_wall_strip_ft(me, [(x_aud_e, y_ec_n), (x_aud_e, y_ec_s)], 1.35, z_cl_top, z_aud_par, brick_shear, offset_mode="right")
    # East Clerestory glazing, bronze mullions & recessed exterior vertical louvers (`EX-05`, `EX-08`, `AU-06`)
    add_wall_strip_ft(me, [(x_aud_e - 0.55, y_ec_n), (x_aud_e - 0.55, y_ec_s)], 0.16, z_cl_bot, z_cl_top, MATERIALS["glass_clear"])
    for k_m in range(6):
        my = y_ec_n + (y_ec_s - y_ec_n) * (k_m / 5.0)
        add_oriented_box_ft(me, (x_aud_e - 0.55, my), 0.45, 0.22, 0.0, z_cl_bot, z_cl_top, MATERIALS["mullion_bronze"])
    add_louver_bank_ft(me, (x_aud_e - 0.08, y_ec_n - 0.3), (x_aud_e - 0.08, y_ec_s + 0.3), z_cl_bot + 0.04, z_cl_top - 0.04, spacing_ft=0.58, blade_depth_ft=0.52)
    # East Rear EXIT Door (`Y = -42.4..-45.9`, `AU-01/02`, `EX-05/08`) + solid masonry above door
    add_wall_strip_ft(me, [(x_aud_e, y_ex_n), (x_aud_e, y_ex_s)], 1.35, z_exit_top, z_aud_par, brick_shear, offset_mode="right")
    add_wall_strip_ft(me, [(x_aud_e, y_ex_n), (x_aud_e, y_ex_s)], 1.35, z_aud_bot, z_lobby, brick_shear, offset_mode="right")
    add_oriented_box_ft(me, (x_aud_e - 0.45, 0.5 * (y_ex_n + y_ex_s)), 0.24, abs(y_ex_n - y_ex_s) - 0.10, 0.0, z_lobby, z_exit_top, MATERIALS["mullion_bronze"])

    # SOUTH AUDITORIUM WALL (`Y = y_g1`, `X = x_aud_e..x_aud_sw`):
    #   - Solid SE stage half (`X = x_aud_e..44.0`) + South Clerestory Ribbon (`X = 44.0..x_aud_sw + 0.8`) (`EX-09`, `AU-01/09/11`)
    x_sc_e, x_sc_w = 44.0, x_aud_sw + 0.8
    add_wall_strip_ft(me, [(x_aud_e, y_g1), (x_sc_e, y_g1)], 1.35, z_aud_bot, z_aud_par, brick_shear, offset_mode="right")
    add_wall_strip_ft(me, [(x_sc_w, y_g1), (x_aud_sw, y_g1)], 1.35, z_aud_bot, z_aud_par, brick_shear, offset_mode="right")
    add_wall_strip_ft(me, [(x_sc_e, y_g1), (x_sc_w, y_g1)], 1.35, z_aud_bot, z_cl_bot, brick_shear, offset_mode="right")
    add_wall_strip_ft(me, [(x_sc_e, y_g1), (x_sc_w, y_g1)], 1.35, z_cl_top, z_aud_par, brick_shear, offset_mode="right")
    add_wall_strip_ft(me, [(x_sc_e, y_g1 + 0.55), (x_sc_w, y_g1 + 0.55)], 0.16, z_cl_bot, z_cl_top, MATERIALS["glass_clear"])
    for k_m in range(7):
        mx = x_sc_e + (x_sc_w - x_sc_e) * (k_m / 6.0)
        add_oriented_box_ft(me, (mx, y_g1 + 0.55), 0.22, 0.45, 0.0, z_cl_bot, z_cl_top, MATERIALS["mullion_bronze"])
    add_louver_bank_ft(me, (x_sc_e - 0.3, y_g1 + 0.08), (x_sc_w + 0.3, y_g1 + 0.08), z_cl_bot + 0.04, z_cl_top - 0.04, spacing_ft=0.58, blade_depth_ft=0.52)

    # SW WRAPPING CLERESTORY & SPLAYED WEST AUDITORIUM WALL (`(x_aud_sw, y_g1) -> (x_lob_e, y_g2) -> (18.5, y_g4)`):
    #   - Wrapping clerestory window spans SW corner (`y_g1..y_g2`) above Lobby roof (`AU-09`, `AU-11`, `16-a16`)
    add_wall_strip_ft(me, [(x_aud_sw, y_g1), (x_lob_e, y_g2)], 1.35, z_aud_bot, z_cl_bot, brick_shear, offset_mode="right")
    add_wall_strip_ft(me, [(x_aud_sw, y_g1), (x_lob_e, y_g2)], 1.35, z_cl_top, z_aud_par, brick_shear, offset_mode="right")
    add_wall_strip_ft(me, [(x_aud_sw + 0.50, y_g1 + 0.50), (x_lob_e + 0.50, y_g2 - 0.40)], 0.16, z_cl_bot, z_cl_top, MATERIALS["glass_clear"])
    add_louver_bank_ft(me, (x_aud_sw + 0.08, y_g1 + 0.40), (x_lob_e + 0.08, y_g2 - 0.40), z_cl_bot + 0.04, z_cl_top - 0.04, spacing_ft=0.60, blade_depth_ft=0.48)
    # Upper clerestory wall rising above Lobby roof along splayed West Lobby/Auditorium line
    add_wall_strip_ft(me, [(x_lob_e, y_g2), (18.5, y_g4)], 1.35, z_s_par - 0.35, z_aud_par, brick_shear, offset_mode="right")

    # Main South Entrance Facade along Grid 2 (`Y = y_g2 = -51'-8"`, `05-a5`, `12-a12`, `LV-01/02`, `EX-20`):
    #   - Outer 3-single-door Vestibule 316 screen sits **100% FLUSH on Grid 2** (`X = -18.5..0.0`), while
    #     Vestibule 316 itself projects **INWARD into Lobby 317** (`south_wing_interiors.py`), leaving the area
    #     under the South Entry Canopy completely open!
    #   - Both flanking Lobby South bays (`X = -32.2..-18.5` West & `X = 0.0..+15.6` East) are full-height
    #     dark-bronze South Quad picture windows over low birch-capped window sills (`LV-01`, `LV-02`).
    x_v0, x_v1 = -18.5, 0.0
    x_lw_w, x_lw_e = -32.2, 15.6
    z_v_top = z_s_ceil - 0.02
    z_vd_top = z_lobby + 2.13
    z_sill_win = z_lobby + 0.50

    # End brick piers flanking Lobby South glazing + continuous upper buff-brick fascia above Lobby glazing
    add_wall_strip_ft(me, [(x_lob_e, y_g2), (x_lw_e, y_g2)], 1.30, z_lobby - 0.4, z_s_par, MATERIALS["buff_brick"])
    add_wall_strip_ft(me, [(x_lw_w, y_g2), (-34.5, y_g2)], 1.30, z_lobby - 0.4, z_s_par, MATERIALS["buff_brick"])
    add_wall_strip_ft(me, [(x_lw_e, y_g2), (x_lw_w, y_g2)], 1.25, z_v_top, z_s_par, MATERIALS["buff_brick"])

    # Flanking East & West Lobby South Quad Picture Windows (`LV-01`, `LV-02`)
    for w_xa, w_xb, m_xs in (
        (x_lw_w, x_v0, (-32.2, -25.4, -18.5)),
        (x_v1, x_lw_e, (0.0, 5.2, 10.4, 15.6)),
    ):
        add_wall_strip_ft(me, [(w_xb, y_g2), (w_xa, y_g2)], 1.15, z_lobby - 0.4, z_sill_win, MATERIALS["buff_brick"])
        add_wall_strip_ft(me, [(w_xb, y_g2 + 0.25), (w_xa, y_g2 + 0.25)], 0.72, z_sill_win - 0.04, z_sill_win + 0.02, MATERIALS["birch_wood"])
        add_wall_strip_ft(me, [(w_xb, y_g2), (w_xa, y_g2)], 0.14, z_sill_win + 0.02, z_v_top, MATERIALS["glass_clear"])
        add_wall_strip_ft(me, [(w_xb, y_g2), (w_xa, y_g2)], 0.28, z_sill_win, z_sill_win + 0.07, MATERIALS["mullion_bronze"])
        add_wall_strip_ft(me, [(w_xb, y_g2), (w_xa, y_g2)], 0.28, z_v_top - 0.06, z_v_top, MATERIALS["mullion_bronze"])
        for mx in m_xs:
            add_oriented_box_ft(me, (mx, y_g2), 0.24, 0.36, 0.0, z_sill_win, z_v_top, MATERIALS["mullion_bronze"])

    # Flush Outer Vestibule 316 Glazed Entry Screen on Grid 2 (`X = -18.5..0.0`, `Y = y_g2`, 3 single doors + sidelights)
    add_wall_strip_ft(me, [(x_v0, y_g2), (x_v1, y_g2)], 0.28, z_lobby, z_lobby + 0.04, MATERIALS["mullion_bronze"])
    add_wall_strip_ft(me, [(x_v0, y_g2), (x_v1, y_g2)], 0.30, z_vd_top, z_vd_top + 0.08, MATERIALS["mullion_bronze"])
    add_wall_strip_ft(me, [(x_v0, y_g2), (x_v1, y_g2)], 0.30, z_v_top - 0.06, z_v_top, MATERIALS["mullion_bronze"])
    for vx in (-18.5, -16.8, -13.6, -10.85, -7.65, -4.9, -1.7, 0.0):
        is_maj = vx in (-18.5, -12.22, -6.27, 0.0)
        add_oriented_box_ft(me, (vx, y_g2), 0.28 if is_maj else 0.22, 0.36, 0.0, z_lobby, z_v_top, MATERIALS["mullion_bronze"])
    for bx0, bx1 in ((-18.3, -12.35), (-12.1, -6.4), (-6.15, -0.2)):
        add_oriented_box_ft(me, (0.5 * (bx0 + bx1), y_g2), bx1 - bx0, 0.05, 0.0, z_vd_top + 0.08, z_v_top - 0.06, MATERIALS["glass_clear"])
    for sx0, sx1 in ((-18.5, -16.8), (-13.6, -10.85), (-7.65, -4.9), (-1.7, 0.0)):
        w = (sx1 - sx0) - 0.26
        cx = 0.5 * (sx0 + sx1)
        if w > 0.2:
            add_oriented_box_ft(me, (cx, y_g2), w, 0.22, 0.0, z_lobby + 0.04, z_lobby + 0.34, MATERIALS["mullion_bronze"])
            add_oriented_box_ft(me, (cx, y_g2), w, 0.05, 0.0, z_lobby + 0.34, z_vd_top, MATERIALS["glass_clear"])
    for dx0, dx1 in ((-16.8, -13.6), (-10.85, -7.65), (-4.9, -1.7)):
        lw = (dx1 - dx0) - 0.24
        cx = 0.5 * (dx0 + dx1)
        x_stile_w = cx - lw * 0.44
        x_stile_e = cx + lw * 0.44
        add_oriented_box_ft(me, (cx, y_g2), lw, 0.20, 0.0, z_lobby + 0.04, z_lobby + 0.34, MATERIALS["mullion_bronze"])
        add_oriented_box_ft(me, (cx, y_g2), lw, 0.20, 0.0, z_vd_top - 0.12, z_vd_top, MATERIALS["mullion_bronze"])
        add_oriented_box_ft(me, (x_stile_w, y_g2), 0.18, 0.20, 0.0, z_lobby + 0.34, z_vd_top - 0.12, MATERIALS["mullion_bronze"])
        add_oriented_box_ft(me, (x_stile_e, y_g2), 0.18, 0.20, 0.0, z_lobby + 0.34, z_vd_top - 0.12, MATERIALS["mullion_bronze"])
        add_oriented_box_ft(me, (cx, y_g2), lw - 0.38, 0.04, 0.0, z_lobby + 0.34, z_vd_top - 0.12, MATERIALS["glass_clear"])
        # Authentic Alvar Aalto cast-bronze wing pull on West latch stile (exterior Plaza face, wing projecting East over glass)
        # + horizontal bronze panic push bar on interior Vestibule face (`20261120_121148/121150.jpg`)
        add_aalto_door_pull_ft(
            me,
            stile_inner_x_ft=x_stile_w + 0.09,
            door_y_ft=y_g2,
            z_floor_m=z_lobby,
            wing_dir_x=+1,
            face_dir_y=-1,
            door_half_thick_ft=0.10,
            with_lock_cylinder=True,
        )
        add_aalto_door_pushbar_ft(
            me,
            x_left_stile_ft=x_stile_w,
            x_right_stile_ft=x_stile_e,
            door_y_ft=y_g2,
            z_floor_m=z_lobby,
            face_dir_y=+1,
            door_half_thick_ft=0.10,
        )

    # South-West Administration & Staff Offices Facade (X = X_SOUTH_STEP..-34.5 along Grid 2, with high window strip)
    add_wall_strip_ft(me, [(-34.5, y_g2), (x_step, y_g2)], 1.25, z_lobby - 0.4, z_lobby + 1.35, MATERIALS["buff_brick"])
    add_wall_strip_ft(me, [(-34.5, y_g2), (x_step, y_g2)], 0.20, z_lobby + 1.35, z_lobby + 2.65, MATERIALS["glass_clear"])
    add_wall_strip_ft(me, [(-34.5, y_g2), (x_step, y_g2)], 1.25, z_lobby + 2.65, z_s_par, MATERIALS["buff_brick"])
    add_louver_bank_ft(me, (-35.5, y_g2 - 0.4), (x_step + 1.5, y_g2 - 0.4), z_lobby + 1.40, z_lobby + 2.60, spacing_ft=2.5, blade_depth_ft=0.85)

    # West Cataloging & Bindery Wing Concrete Bearing Perimeter (stepping along Grid 3 -> X = X_WEST_WING -> Grid 6)
    add_wall_strip_ft(
        me,
        [(x_step, y_g2), (x_step, y_g3), (x_w, y_g3), (x_w, y_g6), (x_elev, y_g6)],
        1.25,
        z_l2 - 0.5,
        z_s_par,
        brick_shear,
    )

    # Helper for Aalto's Pure Welded Cruciform Steel + 4 Beveled Timber Stave Pergola Columns (`28-a27` Det. 3, `EX-12/13`)
    def _add_cruciform_canopy_column(pt_ft: tuple[float, float], z_bot: float, z_top: float) -> None:
        cx_p, cy_p = pt_ft
        steel_c = as_steel(MATERIALS["steel_pier"])
        timber_c = MATERIALS["louver_wood"]
        # Square concrete pier footing pad
        add_oriented_box_ft(ms, (cx_p, cy_p), 0.92, 0.92, 0.0, z_bot, z_bot + 0.14, conc_mat)
        # Pure welded cruciform steel plates (no central cylinder protruding at base, per `EX-13`)
        add_oriented_box_ft(ms, (cx_p, cy_p), 0.66, 0.14, 0.0, z_bot + 0.14, z_top, steel_c)
        add_oriented_box_ft(ms, (cx_p, cy_p), 0.14, 0.66, 0.0, z_bot + 0.14, z_top, steel_c)
        # 4 beveled vertical dark-timber cladding staves stopping ~10" (0.26 m) above concrete pier (`EX-13`)
        z_stave_bot = z_bot + 0.40
        z_stave_top = z_top - 0.04
        for dx_s, dy_s, sx_w, sy_w in (
            (0.0, 0.30, 0.26, 0.14),
            (0.0, -0.30, 0.26, 0.14),
            (0.30, 0.0, 0.14, 0.26),
            (-0.30, 0.0, 0.14, 0.26),
        ):
            add_oriented_box_ft(me, (cx_p + dx_s, cy_p + dy_s), sx_w, sy_w, 0.0, z_stave_bot, z_stave_top, timber_c)

    # Central Solid Portico Marquee with Recessed Egg-Crate Coffered Soffit (`28-a27`, `49-s18`, `EX-10`)
    y_can_s = y_g2 - 16.8   # -68.47 ft (accommodates 49-s18 16'-6" N-S column spacing)
    z_col_base = z_lobby - 0.08  # +0.33 m
    canopy_poly = [(-19.5, y_g2), (1.5, y_g2), (1.5, y_can_s), (-19.5, y_can_s)]
    add_extruded_polygon_ft(
        me,
        canopy_poly,
        z_canopy - 0.14,
        z_canopy + 0.08,
        MATERIALS["copper_roof"],
        MATERIALS["steel_pier"],
        MATERIALS["white_soffit"],
    )
    # Recessed White Egg-Crate Coffered Grid Soffit + Dark Perimeter Steel Fascia (`EX-10`, `28-a27`)
    z_egg_b = z_canopy - 0.24
    z_egg_t = z_canopy - 0.145
    add_wall_strip_ft(me, [(-19.5, y_g2), (1.5, y_g2), (1.5, y_can_s), (-19.5, y_can_s), (-19.5, y_g2)], 0.36, z_egg_b - 0.02, z_canopy + 0.08, MATERIALS["steel_pier"])
    for k_ex in range(1, 14):
        ex_ft = -19.2 + k_ex * (20.4 / 14.0)
        add_oriented_box_ft(me, (ex_ft, 0.5 * (y_g2 + y_can_s)), 0.12, 16.2, 0.0, z_egg_b, z_egg_t, MATERIALS["white_soffit"])
    for k_ey in range(1, 11):
        ey_ft = y_can_s + k_ey * (16.2 / 11.0)
        add_oriented_box_ft(me, (-9.0, ey_ft), 20.4, 0.12, 0.0, z_egg_b, z_egg_t, MATERIALS["white_soffit"])
    for sc_x in (-14.0, -4.0):
        for sc_y in (y_g2 - 4.8, y_g2 - 11.8):
            add_cylinder_ft(me, (sc_x, sc_y), 0.42, z_egg_b - 0.06, z_egg_b, MATERIALS["steel_pier"], sides=12)

    # Sheet 49-s18: 2x2 (17'-0" E-W x 16'-6" N-S) grid of 5"Ø steel downspout pipe columns (`5_Structural_Frame`)
    pipe_col_steel = as_steel(MATERIALS["steel_pier"])
    for cx_ft in (-17.5, -0.5):
        for cy_ft in (y_g2 - 0.5, y_g2 - 17.0):
            # Footing pier pad at Lobby floor level for front row; flush with facade apron at back row
            if cy_ft < y_g2 - 2.0:
                add_oriented_box_ft(ms, (cx_ft, cy_ft), 0.85, 0.85, 0.0, z_col_base, z_col_base + 0.14, conc_mat)
            add_cylinder_ft(ms, (cx_ft, cy_ft), 0.21, z_col_base + 0.14, z_egg_b, pipe_col_steel, sides=12)

    # Flanking Open Grey-Steel Pergola Trellises + Cruciform Timber-Clad Columns (`12-a12`, `28-a27`, `EX-11..13`)
    z_tr_b = z_canopy - 0.18
    z_tr_t = z_canopy + 0.04
    y_tr_s = y_g2 - 13.8
    y_trellis_lines = [y_g2, y_g2 - 4.6, y_g2 - 9.2, y_tr_s]
    pergola_steel = MATERIALS["steel_pier"]

    # West Pergola Trellis
    x_tw0, x_tw1 = G.X_RESTROOM_E, -19.5
    for y_b in y_trellis_lines:
        add_oriented_box_ft(me, (0.5 * (x_tw0 + x_tw1), y_b), x_tw1 - x_tw0, 0.36, 0.0, z_tr_b, z_tr_t, pergola_steel)
    for k_x in range(4):
        x_b = x_tw0 + (x_tw1 - x_tw0) * (k_x / 3.0)
        for k in range(len(y_trellis_lines) - 1):
            y_mid = 0.5 * (y_trellis_lines[k] + y_trellis_lines[k + 1])
            y_span = (y_trellis_lines[k] - 0.18) - (y_trellis_lines[k + 1] + 0.18)
            add_oriented_box_ft(me, (x_b, y_mid), 0.36, y_span, 0.0, z_tr_b, z_tr_t, pergola_steel)
    for c_pt in ((x_tw0, y_tr_s), (x_tw0 + 2.0 * (x_tw1 - x_tw0) / 3.0, y_tr_s), (x_tw0, y_g2 - 6.8)):
        _add_cruciform_canopy_column(c_pt, z_col_base, z_tr_b)

    # East Pergola Trellis
    x_te0, x_te1 = 1.5, x_lob_e
    for y_b in y_trellis_lines:
        add_oriented_box_ft(me, (0.5 * (x_te0 + x_te1), y_b), x_te1 - x_te0, 0.36, 0.0, z_tr_b, z_tr_t, pergola_steel)
    for k_x in range(4):
        x_b = x_te0 + (x_te1 - x_te0) * (k_x / 3.0)
        for k in range(len(y_trellis_lines) - 1):
            y_mid = 0.5 * (y_trellis_lines[k] + y_trellis_lines[k + 1])
            y_span = (y_trellis_lines[k] - 0.18) - (y_trellis_lines[k + 1] + 0.18)
            add_oriented_box_ft(me, (x_b, y_mid), 0.36, y_span, 0.0, z_tr_b, z_tr_t, pergola_steel)
    for c_pt in ((x_te1, y_tr_s), (x_te0 + (x_te1 - x_te0) / 3.0, y_tr_s), (x_te1, y_g2 - 6.8)):
        _add_cruciform_canopy_column(c_pt, z_col_base, z_tr_b)

    return grp_str, grp_env
