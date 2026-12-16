"""
Layer 5b: ASTM A36 Structural Steel Superstructure (`5b_Structural_Steel_Frame`).

Constructs every primary structural steel roof and canopy assembly reconciled from
Stefan J. Medwadowski's structural drawings (`36-s5`, `47-s16`, `48-s17`, `49-s18`)
in canonical `WP #3` feet (`Z = 0.0` at Level 3 Finished Floor `EL. +128'-6"`):

- `D/S16`: Transverse `16WF36` transfer saddles spanning paired `18"Ø` concrete columns
  on Rays B, C, D (`5'-4"` c/c, `47-s16` Detail D).
- `36-s5`: Radial `24WF68` cantilevered Fan Girders on Rays A–E (`T.O. EL. +143'-9 3/8"`).
- `F/S17`: Inner `24WF68` 4-facet chordal ring (`R = 41'-4"` around `WP #3A`),
  concentric `16WF36`/`14B22` fan purlins (`~8'-0"` o.c.), and raised `+10"` North perimeter
  `21WF96` edge beam (`T.O. EL. +144'-7 3/8"`).
- `G/S17`: Sloped `8WF17` cantilevered North eave rafters bracing the raised perimeter beam.
- `D/S17`: Curved radial North Daylight Scoop trusses (`L4x3` `19.5°` upper chord, rolled
  concave `L3x3` `R = 7'-8 5/8"` lower chord, `6C10.5` ties, `52.4°` `L5x3` glazing chords)
  + three `18WF50` radial header beams bearing on `Well_1/2/3`.
- `AUD_S5`: Five clear-span `21WF68` Auditorium girders (`~39'-6"` N–S span at `8'-0"` o.c.)
  with `16WF36` Grid 1 clerestory spandrel.
- `A7/S16`: South Wing `16WF40`/`14B22` roof joists, perimeter `L3.5x3.5x3/8` wall ledgers,
  and `4I7.7` circular conical skylight trimmer boxes around all 14 skylights.
- `CANOPY_S18`: South Entry Canopy `8C18.75` girders, `8C8.5` joists & `10C15.3` perimeter
  fascia channels spanning the `17'-0" x 16'-6"` pipe-column grid.
"""

from __future__ import annotations

import math

from phiarchitect.mountangel.vectors import AaltoGeometry, polar_pt

from .primitives import (
    MATERIALS,
    add_oriented_box_ft,
    add_steel_angle_ft,
    add_steel_channel_ft,
    add_wide_flange_beam_ft,
    as_steel,
    create_scene_group,
    m_ft,
)


def _ray_wp3a_r(ray_deg: float, r_wp3a_ft: float) -> tuple[float, float]:
    """Point along radial axis from `WP #3` intersected at distance `r_wp3a_ft` from `WP #3A`."""
    G = AaltoGeometry
    rad = math.radians(ray_deg)
    ux, uy = math.cos(rad), math.sin(rad)
    # Solve |(ux*t - wp3a.x, uy*t - wp3a.y)| = r_wp3a_ft
    dx = -G.WP3A[0]
    dy = -G.WP3A[1]
    b = 2.0 * (ux * dx + uy * dy)
    c = dx * dx + dy * dy - r_wp3a_ft * r_wp3a_ft
    disc = max(0.0, b * b - 4.0 * c)
    t = 0.5 * (-b + math.sqrt(disc))
    return (t * ux, t * uy)


def build_structural_steel_frame(scene):
    """Build watertight 2-manifold (`unpaired = 0`) ASTM A36 structural steel frame layer."""
    G = AaltoGeometry
    grp = create_scene_group(scene, "5b_Structural_Steel_Frame")
    ms = grp.mesh
    steel = as_steel(MATERIALS["structural_steel"])
    canopy_steel = as_steel(MATERIALS["steel_pier"])

    # Primary structural elevations in canonical WP #3 decimal feet (`Z = 0` at EL. +128'-6")
    z_to_wf_fan = 15.28       # EL. +143'-9 3/8" top of radial 24WF68 fan girders
    z_to_eave = 16.00         # Top of sloped 8WF17 eave rafters strictly below sloped copper deck
    z_to_parapet_beam = 16.05 # T.O. perimeter edge beam strictly below sloped copper roof (min 16.19 ft along e0..e1)
    z_to_saddle = 13.31       # T.O. 16WF36 transfer saddle (bottom flange of 24WF68 is 15.28 - 1.976 = 13.304 ft)
    z_to_header = 14.85       # T.O. 18WF50 radial scoop header beams (bottom flange 13.35 ft inside +13'-2" casing)
    z_to_aud = 17.45          # T.O. 21WF68 Auditorium clear-span girders (inside +17'-10" roof slab)
    z_to_south = 13.10        # T.O. 16WF40 / 14B22 South Wing joists (strictly between +10'-5.5" ceil & +13'-8" roof)

    # =========================================================================
    # 1. DETAIL D/S16: TRANSVERSE 16WF36 TRANSFER SADDLES ON PAIRED COLUMNS
    # =========================================================================
    paired_pairs = [
        (G.PAIRED_COLS_FT["Pair_B_L"], G.PAIRED_COLS_FT["Pair_B_R"]),
        (G.PAIRED_COLS_FT["Pair_C_L"], G.PAIRED_COLS_FT["Pair_C_R"]),
        (G.PAIRED_COLS_FT["Pair_D_L"], G.PAIRED_COLS_FT["Pair_D_R"]),
    ]
    z_cap_m = m_ft(G.Z_FAN_CEIL_FT)
    z_sad_bot_m = m_ft(z_to_saddle - 15.85 / 12.0)
    for p_l, p_r in paired_pairs:
        dx, dy = p_r[0] - p_l[0], p_r[1] - p_l[1]
        span = max(1e-4, math.hypot(dx, dy))
        ux, uy = dx / span, dy / span
        # Steel anchor-bolt cap plates bridging column tops (11'-4") to 16WF36 bottom flange (11'-11 3/4")
        for cap_pt in (p_l, p_r):
            add_oriented_box_ft(ms, cap_pt, 1.45, 1.45, math.degrees(math.atan2(dy, dx)), z_cap_m, z_sad_bot_m, steel)
        add_wide_flange_beam_ft(
            ms,
            (p_l[0] - ux * 1.1, p_l[1] - uy * 1.1, z_to_saddle),
            (p_r[0] + ux * 1.1, p_r[1] + uy * 1.1, z_to_saddle),
            15.85,
            6.99,
            0.30,
            0.43,
            steel,
            top_align=True,
        )

    # =========================================================================
    # 2. SHEET 36-s5 & F/S17: RADIAL 24WF68 FAN GIRDERS & 4-FACET INNER RING
    # =========================================================================
    r_inner_ring = 43.20
    inner_nodes: dict[str, tuple[float, float]] = {
        "A": _ray_wp3a_r(G.RAY_A_DEG, r_inner_ring),
        "B": _ray_wp3a_r(G.RAY_B_DEG, r_inner_ring),
        "C": _ray_wp3a_r(G.RAY_C_DEG, r_inner_ring),
        "D": _ray_wp3a_r(G.RAY_D_DEG, r_inner_ring),
        "E": polar_pt(G.WP2, 48.2, G.RAY_E_DEG),
    }
    outer_nodes: dict[str, tuple[float, float]] = {
        "A": (G.PT_A[0] + 2.4, G.PT_A[1] - 0.8),
        "B": polar_pt(G.WP3, 81.8, G.RAY_B_DEG),
        "C": polar_pt(G.WP3, 84.4, G.RAY_C_DEG),
        "D": polar_pt(G.WP3, 92.2, G.RAY_D_DEG),
        "E": (G.PT_E[0] - 2.8, G.PT_E[1] - 2.0),
    }
    # 2a. Five primary radial 24WF68 fan girders
    for key in ("A", "B", "C", "D", "E"):
        p_in = inner_nodes[key]
        p_out = outer_nodes[key]
        add_wide_flange_beam_ft(
            ms,
            (*p_in, z_to_wf_fan),
            (*p_out, z_to_wf_fan),
            23.71,
            8.96,
            0.42,
            0.58,
            steel,
            top_align=True,
        )

    # 2b. Detail F/S17: Inner 24WF68 4-facet chordal ring around North Daylight Monitor opening
    for k0, k1 in (("A", "B"), ("B", "C"), ("C", "D"), ("D", "E")):
        p0 = inner_nodes[k0]
        p1 = inner_nodes[k1]
        add_wide_flange_beam_ft(
            ms,
            (*p0, z_to_wf_fan),
            (*p1, z_to_wf_fan),
            23.71,
            8.96,
            0.42,
            0.58,
            steel,
            top_align=True,
        )

    # 2c. Graduated Fan Roof Purlins (`16WF36` / `14B22` @ ~8'-0" o.c.) + Raised Outer North `21WF96` Edge Beam (`G/S17`)
    bay_pairs = [("A", "B"), ("B", "C"), ("C", "D"), ("D", "E")]
    for k0, k1 in bay_pairs:
        a0, b0 = inner_nodes[k0], outer_nodes[k0]
        a1, b1 = inner_nodes[k1], outer_nodes[k1]
        for frac, depth_in, bf_in in (
            (0.22, 14.0, 5.5),
            (0.42, 16.0, 7.0),
            (0.62, 16.0, 7.0),
            (0.80, 16.0, 7.0),
        ):
            q0 = (a0[0] + frac * (b0[0] - a0[0]), a0[1] + frac * (b0[1] - a0[1]))
            q1 = (a1[0] + frac * (b1[0] - a1[0]), a1[1] + frac * (b1[1] - a1[1]))
            add_wide_flange_beam_ft(ms, (*q0, z_to_wf_fan), (*q1, z_to_wf_fan), depth_in, bf_in, 0.30, 0.42, steel, top_align=True)

        # Raised +10" Outer North Perimeter Edge Beam (`48-s17` Detail G/S17) inset cleanly inside brick & below copper roof
        e0 = (b0[0] * 0.976, b0[1] * 0.976)
        e1 = (b1[0] * 0.976, b1[1] * 0.976)
        add_wide_flange_beam_ft(ms, (*e0, z_to_parapet_beam), (*e1, z_to_parapet_beam), 10.00, 8.50, 0.50, 0.78, steel, top_align=True)

        # Detail G/S17: Sloped `8WF17` Cantilevered Eave Rafters every ~8'-0" climbing +10" to `21WF96` edge beam
        p_in_0 = (a0[0] + 0.80 * (b0[0] - a0[0]), a0[1] + 0.80 * (b0[1] - a0[1]))
        p_in_1 = (a1[0] + 0.80 * (b1[0] - a1[0]), a1[1] + 0.80 * (b1[1] - a1[1]))
        n_rafters = 6
        for r_i in range(1, n_rafters):
            u_r = r_i / n_rafters
            r_start = (p_in_0[0] + u_r * (p_in_1[0] - p_in_0[0]), p_in_0[1] + u_r * (p_in_1[1] - p_in_0[1]))
            r_end = (e0[0] + u_r * (e1[0] - e0[0]), e0[1] + u_r * (e1[1] - e0[1]))
            add_wide_flange_beam_ft(
                ms,
                (*r_start, z_to_wf_fan),
                (*r_end, z_to_eave),
                8.00,
                5.25,
                0.23,
                0.31,
                steel,
                top_align=True,
            )

    # =========================================================================
    # 3. DETAIL D/S17: CURVED NORTH DAYLIGHT SCOOP TRUSSES, `12WF27` PURLINS & `18WF50` HEADERS
    # =========================================================================
    # 3a. Inner 4-facet `24WF68` well-edge ring (`R = 22.8'` around WP #3A) & concentric `12WF27` support purlins
    z_well_ring = 14.95
    z_scoop_purlin = 15.05
    well_ring_nodes = [_ray_wp3a_r(d, 22.80) for d in (G.RAY_A_DEG, G.RAY_B_DEG, G.RAY_C_DEG, G.RAY_D_DEG, G.RAY_E_DEG)]
    for idx in range(len(well_ring_nodes) - 1):
        add_wide_flange_beam_ft(
            ms,
            (*well_ring_nodes[idx], z_well_ring),
            (*well_ring_nodes[idx + 1], z_well_ring),
            23.71,
            8.96,
            0.42,
            0.58,
            steel,
            top_align=True,
        )

    scoop_ang_knots = (44.55, 64.53, 104.10, 145.00, 158.45)
    for r_purlin in (26.35, 28.15):
        p_knots = [polar_pt(G.WP3A, r_purlin, ang) for ang in scoop_ang_knots]
        for idx in range(len(p_knots) - 1):
            add_wide_flange_beam_ft(
                ms,
                (*p_knots[idx], z_scoop_purlin),
                (*p_knots[idx + 1], z_scoop_purlin),
                11.96,
                6.50,
                0.24,
                0.40,
                steel,
                top_align=True,
            )

    # Radial `12WF27` support stringers tying both `12WF27` purlins back into the inner `24WF68` well ring
    for ang_str in scoop_ang_knots:
        s0 = polar_pt(G.WP3A, 22.50, ang_str)
        s1 = polar_pt(G.WP3A, 28.15, ang_str)
        add_wide_flange_beam_ft(
            ms,
            (*s0, z_scoop_purlin),
            (*s1, z_scoop_purlin),
            11.96,
            6.50,
            0.24,
            0.40,
            steel,
            top_align=True,
        )

    # 3b. Three `18WF50` radial header beams bridging `Well_1/2/3` (R = 32') to inner `24WF68` ring (R = 43.2')
    for well_k, ray_k in (("Well_1_WNW", "B"), ("Well_2_NNW", "C"), ("Well_3_NNE", "D")):
        w_pt = G.WELL_COLS_FT[well_k]
        i_pt = inner_nodes[ray_k]
        add_wide_flange_beam_ft(
            ms,
            (*w_pt, z_to_header),
            (*i_pt, z_to_header),
            18.00,
            7.50,
            0.36,
            0.57,
            steel,
            top_align=True,
        )

    # 3c. 19 Curved Radial Daylight Scoop Trusses (`44.55°..158.45°` around `WP #3A`)
    # Cantilevered off the two concentric `12WF27` support purlins with top `6C10.5` & bottom `L4x3` clamps (`48-s17` Detail D)
    upper_rz = [(24.65, 15.92), (34.45, 19.86)]
    vault_rz = [
        (28.50, 12.10),
        (28.58, 13.05),
        (28.78, 14.02),
        (29.10, 14.98),
        (29.55, 15.88),
        (30.12, 16.72),
        (30.80, 17.48),
        (31.58, 18.14),
        (32.42, 18.70),
        (34.45, 19.72),
    ]
    mullion_rz = [(34.72, 20.20), (37.375, 16.88)]
    for t_i in range(19):
        ang_d = 44.55 + (158.45 - 44.55) * (t_i / 18.0)
        # Straight 19.5° upper chord `L3.5x2.5x5/16`
        u0 = polar_pt(G.WP3A, upper_rz[0][0], ang_d)
        u1 = polar_pt(G.WP3A, upper_rz[1][0], ang_d)
        add_steel_angle_ft(ms, (*u0, upper_rz[0][1]), (*u1, upper_rz[1][1]), 3.5, 2.5, 0.35, steel)

        # Rolled concave `L3x3x5/16` lower chord following `R = 7'-8 5/8"` vault curve inside plaster cavity
        for k_v in range(len(vault_rz) - 1):
            r0_v, z0_v = vault_rz[k_v]
            r1_v, z1_v = vault_rz[k_v + 1]
            pv0 = polar_pt(G.WP3A, r0_v, ang_d)
            pv1 = polar_pt(G.WP3A, r1_v, ang_d)
            add_steel_angle_ft(ms, (*pv0, z0_v), (*pv1, z1_v), 3.0, 3.0, 0.35, steel)

        # Top cantilever clamp `6C10.5` seated on `12WF27` top flanges (`z=15.30`) + bottom tie angle `L4x3` under bottom flanges (`z=13.88`)
        c_t0 = polar_pt(G.WP3A, 24.65, ang_d)
        c_t1 = polar_pt(G.WP3A, 29.60, ang_d)
        add_steel_channel_ft(ms, (*c_t0, 15.30), (*c_t1, 15.30), 6.0, 2.0, 0.31, 0.34, steel)
        c_b0 = polar_pt(G.WP3A, 24.55, ang_d)
        c_b1 = polar_pt(G.WP3A, 28.60, ang_d)
        add_steel_angle_ft(ms, (*c_b0, 13.88), (*c_b1, 13.88), 4.0, 3.0, 0.35, steel)

        # Vertical `L4x3` web strut & upper horizontal `6C10.5` web tie inside scoop cavity
        p_st = polar_pt(G.WP3A, 28.45, ang_d)
        add_steel_angle_ft(ms, (*p_st, 15.30), (*p_st, 17.45), 4.0, 3.0, 0.35, steel)
        pt_a = polar_pt(G.WP3A, 29.80, ang_d)
        pt_b = polar_pt(G.WP3A, 31.40, ang_d)
        add_steel_channel_ft(ms, (*pt_a, 18.10), (*pt_b, 18.10), 6.0, 2.0, 0.31, 0.34, steel)

        # Splayed north `L2.5x2x5/16` mullion chord enclosed inside 3x5 skylight mullions
        pm0 = polar_pt(G.WP3A, mullion_rz[0][0], ang_d)
        pm1 = polar_pt(G.WP3A, mullion_rz[1][0], ang_d)
        add_steel_angle_ft(ms, (*pm0, mullion_rz[0][1]), (*pm1, mullion_rz[1][1]), 2.5, 2.0, 0.30, steel)

        # Detail D/S17 North Sill & Coffer Hanger Bracket (`6C10.5` under-purlin hanger + `L5x3` coffer + `L3x3` V-brace)
        h_n0 = polar_pt(G.WP3A, 39.20, ang_d)
        h_n1 = polar_pt(G.WP3A, 44.80, ang_d)
        add_steel_channel_ft(ms, (*h_n0, 13.15), (*h_n1, 13.15), 6.0, 2.0, 0.31, 0.34, steel)
        s_n0 = polar_pt(G.WP3A, 37.55, ang_d)
        s_n1 = polar_pt(G.WP3A, 41.25, ang_d)
        add_steel_angle_ft(ms, (*s_n0, 16.45), (*s_n1, 11.75), 5.0, 3.0, 0.35, steel)
        v_n1 = polar_pt(G.WP3A, 43.20, ang_d)
        add_steel_angle_ft(ms, (*s_n1, 11.75), (*v_n1, 13.15), 3.0, 3.0, 0.35, steel)

    # =========================================================================
    # 4. AUD_S5: FIVE CLEAR-SPAN `21WF68` AUDITORIUM GIRDERS (`36-s5`)
    # =========================================================================
    y_aud_n = G.GRID_Y["4"] - 0.85  # Inside Grid 4 concrete shear wall
    y_aud_s = G.GRID_Y["1"] + 0.85  # Inside Grid 1 South wall
    for x_aud in (24.8, 32.8, 40.8, 48.8, 56.8):
        add_wide_flange_beam_ft(
            ms,
            (x_aud, y_aud_n, z_to_aud),
            (x_aud, y_aud_s, z_to_aud),
            21.13,
            8.27,
            0.43,
            0.69,
            steel,
            top_align=True,
        )
    # Grid 1 South clerestory `16WF36` spandrel & bridging purlins
    add_wide_flange_beam_ft(
        ms,
        (G.X_AUD_SW + 0.8, y_aud_s, z_to_aud),
        (G.X_AUD_E - 0.8, y_aud_s, z_to_aud),
        15.85,
        6.99,
        0.30,
        0.43,
        steel,
        top_align=True,
    )
    add_wide_flange_beam_ft(
        ms,
        (21.5, 0.5 * (y_aud_n + y_aud_s), z_to_aud - 0.15),
        (G.X_AUD_E - 0.8, 0.5 * (y_aud_n + y_aud_s), z_to_aud - 0.15),
        12.00,
        6.50,
        0.24,
        0.38,
        steel,
        top_align=True,
    )

    # =========================================================================
    # 5. SOUTH WING ROOF JOISTS, LEDGER ANGLES & DETAIL `A7/S16` SKYLIGHT TRIMMERS
    # =========================================================================
    # 5a. West Cataloging Wing (`X = -128.8 .. -81.0`, `Y = -28.5 .. +12.0`) `16WF40` @ ~8'-0" o.c.
    for x_w in range(-124, -82, 8):
        y_n_lim = max(0.0, G.PT_A_INNER_JUNC[1] - 0.8) if x_w <= -81 else 0.0
        add_wide_flange_beam_ft(
            ms,
            (float(x_w), G.GRID_Y["3"] + 0.6, z_to_south),
            (float(x_w), y_n_lim, z_to_south),
            16.00,
            7.00,
            0.31,
            0.50,
            steel,
            top_align=True,
        )

    # 5b. Main South Entrance & Lobby Roof Joists (`X = -89.5 .. +17.5`, `Y = -51.0 .. -0.5`)
    for x_s in range(-84, 18, 8):
        add_wide_flange_beam_ft(
            ms,
            (float(x_s), G.GRID_Y["2"] + 0.6, z_to_south),
            (float(x_s), -1.0, z_to_south),
            16.00,
            7.00,
            0.31,
            0.50,
            steel,
            top_align=True,
        )
    # Cross girder along Grid 4 (`Y = -21'-6"`) and Grid 2 (`Y = -51'-8"`)
    add_wide_flange_beam_ft(
        ms,
        (G.X_SOUTH_STEP + 0.6, G.GRID_Y["4"], z_to_south),
        (G.X_AUD_SW - 0.5, G.GRID_Y["4"], z_to_south),
        16.00,
        7.00,
        0.31,
        0.50,
        steel,
        top_align=True,
    )
    add_wide_flange_beam_ft(
        ms,
        (G.X_SOUTH_STEP + 0.6, G.GRID_Y["2"] + 0.6, z_to_south),
        (G.X_LOBBY_E_G2 - 0.5, G.GRID_Y["2"] + 0.6, z_to_south),
        16.00,
        7.00,
        0.31,
        0.50,
        steel,
        top_align=True,
    )

    # 5c. Periodical Lounge #324 (`X = +18 .. +51`, `Y = -5 .. +35`) `14B22` joists
    for y_l in (0.0, 8.0, 16.0, 24.0, 32.0):
        x_start_l = 16.5 if y_l < 10.0 else (18.0 + (y_l - 8.0) * 1.1)
        if G.X_LOUNGE_E - 0.8 - x_start_l > 6.0:
            add_wide_flange_beam_ft(
                ms,
                (x_start_l, y_l, z_to_south),
                (G.X_LOUNGE_E - 0.8, y_l, z_to_south),
                13.72,
                5.00,
                0.23,
                0.34,
                steel,
                top_align=True,
            )

    # 5d. Detail A7/S16: `4I7.7` trimmer boxes framing all 14 circular conical roof skylight shafts
    for sx, sy, sr in G.CONICAL_SKYLIGHTS:
        hs = sr + 0.25  # 2.45 ft half-width -> 4.90 ft square frame outside 4'-4" dia. conical opening
        corners = [
            (sx - hs, sy - hs, z_to_south - 0.15),
            (sx + hs, sy - hs, z_to_south - 0.15),
            (sx + hs, sy + hs, z_to_south - 0.15),
            (sx - hs, sy + hs, z_to_south - 0.15),
        ]
        for ci in range(4):
            add_wide_flange_beam_ft(ms, corners[ci], corners[(ci + 1) % 4], 4.0, 2.66, 0.19, 0.29, steel, top_align=True)

    # =========================================================================
    # 6. CANOPY_S18: SOUTH ENTRY CANOPY STEEL GRID (`49-s18` A1/A2/B2/C2)
    # =========================================================================
    # Entire steel channel grid fits strictly inside `[z_canopy - 0.14 .. z_canopy + 0.04 m]` (`+10.35..+10.95 ft`)
    z_can_top = 10.94
    y_g2 = G.GRID_Y["2"]
    y_can_s = y_g2 - 16.8
    x_c0, x_c1 = -19.2, 1.2
    # C2/S18: `10C15.3` perimeter fascia channels
    can_ring = [
        (x_c0, y_g2 - 0.2, z_can_top),
        (x_c1, y_g2 - 0.2, z_can_top),
        (x_c1, y_can_s + 0.2, z_can_top),
        (x_c0, y_can_s + 0.2, z_can_top),
    ]
    for ci in range(4):
        add_steel_channel_ft(ms, can_ring[ci], can_ring[(ci + 1) % 4], 10.0, 2.60, 0.24, 0.44, canopy_steel, top_align=True)
    # A2/S18: Twin E-W `8C18.75` primary girders at column lines `y_g2 - 0.5` and `y_g2 - 17.0`
    for y_gr in (y_g2 - 0.6, y_can_s + 0.6):
        add_steel_channel_ft(ms, (x_c0 + 0.3, y_gr, z_can_top - 0.05), (x_c1 - 0.3, y_gr, z_can_top - 0.05), 8.0, 2.53, 0.49, 0.39, canopy_steel, top_align=True)
    # B2/S18: N-S `8C8.5` secondary joists @ ~4'-3" o.c. carrying the egg-crate soffit
    for k_j in range(5):
        xj = -17.5 + k_j * 4.25
        add_steel_channel_ft(ms, (xj, y_can_s + 0.6, z_can_top - 0.05), (xj, y_g2 - 0.6, z_can_top - 0.05), 8.0, 2.26, 0.18, 0.39, canopy_steel, top_align=True)

    return grp
