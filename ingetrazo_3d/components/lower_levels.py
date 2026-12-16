"""
Layers 2 & 3: Lower Hillside Tiers (`2_Level_1_Base` & `3_Level_2_Middle`).

  - Level 1 (-28'-6" / -8.69 m): Downhill fan stack floorplate, 5-sided interior
    reinforced-concrete core retaining wall, and 2 concentric rings (`Sheet 31-f3`:
    13 inner + 24 outer) of utilitarian modular cantilevered steel bookstacks
    (`end_slats="none"`, integrated overhead stack light bars).
  - Level 2 (-14'-0" / -4.27 m): Main lower stack floorplate, curved R = 31'-10"
    interior core wall, perimeter study carrel alcoves, and 3 concentric tiers
    (`Sheet 29-f1`, `ST-10`, `ST-16/17`: 9 inner-well stubs + 12 middle + 22 outer)
    of modular cantilevered steel bookstacks with 13-batten OPEN birch end-screens
    on both ends and continuous overhead linear fluorescent light bars.
  - Mezzanine / Reading Level (-5'-4" / -1.63 m): Slate-blue carpeted gallery deck,
    inner-arc 3-shelf curved Birch Reference Bookwall + East/West L-corner birch
    returns with warm concealed overhead linear cove light (`13-a13`, `MZ-11/13/14`),
    outer-arc cantilevered matte-black linoleum workbench (`R = 31'-10"`), standoff-mounted
    raised birch parapet lamp rail (`MZ-08`), 11 custom parapet-mounted angled-arm white
    mushroom lamps, 11 Artek 69 reading chairs, and West & East switchback stairs.
"""

from __future__ import annotations

import math

from phiarchitect.mountangel.vectors import (
    AaltoGeometry,
    get_carrel_alcoves_ft,
    get_h_pier_polygons_ft,
    get_l1_inner_pentagon_ft,
    get_level1_envelope_ft,
    get_level2_envelope_ft,
    polar_pt,
)

from .aalto_bookcases import add_aalto_bookcase_ft, add_aalto_curved_bookwall_ft
from .primitives import (
    MATERIALS,
    add_aalto_parapet_lamp,
    add_arc_band_ft,
    add_artek_chair_69,
    add_counter_wall_bracket,
    add_cylinder_ft,
    add_extruded_polygon_ft,
    add_frustum_ft,
    add_oriented_box_ft,
    add_polytube_m,
    add_quad,
    add_stepped_stair_ft,
    add_wall_strip_ft,
    as_concrete,
    create_scene_group,
    m_ft,
    offset_polyline_right_ft,
    xy_m,
)


def _add_radial_steel_ranges(
    mesh,
    specs: list[tuple[float, float, float]],
    z_floor_m: float,
    *,
    height_m: float = 2.15,
    end_slats: str = "both",
    has_light_bar: bool = True,
    seed_offset: int = 0,
):
    """Emit modular cantilevered steel bookstack ranges from `(deg, r_start_ft, r_end_ft)` tuples."""
    G = AaltoGeometry
    for idx, (deg, r_start, r_end) in enumerate(specs):
        rad = math.radians(deg)
        ux, uy = math.cos(rad), math.sin(rad)
        l_stack = r_end - r_start
        r_mid = 0.5 * (r_start + r_end)
        c_stk = (G.WP3A[0] + r_mid * ux, G.WP3A[1] + r_mid * uy)
        add_aalto_bookcase_ft(
            mesh,
            center_ft=c_stk,
            length_ft=l_stack,
            depth_ft=2.15,
            angle_deg=deg,
            z_floor_m=z_floor_m,
            height_m=height_m,
            double_sided=True,
            n_shelf_tiers=7,
            construction="steel_modular",
            end_slats=end_slats,
            has_light_bar=has_light_bar,
            populate_books=True,
            seed=seed_offset + idx * 17,
        )


def build_lower_levels(scene):
    G = AaltoGeometry
    z_l1 = m_ft(G.Z_L1_FT)              # -8.69 m (-28'-6" / EL. +100'-0")
    z_l2 = m_ft(G.Z_L2_FT)              # -4.27 m (-14'-0" / EL. +114'-6")
    z_gal = m_ft(G.Z_REF_GALLERY_FT)    # -1.63 m ( -5'-4" / EL. +123'-2" Mezzanine / Reading Level)
    z_l3 = m_ft(G.Z_L3_FT)              #  0.00 m (  0'-0" / EL. +128'-6")
    mezz_slab_m = m_ft(1.0)             #  0.305 m (1'-0" concrete slab per Sheet 46-s15 Detail N2)

    conc_mat = as_concrete(MATERIALS["concrete"])
    plaster_conc = as_concrete(MATERIALS["white_plaster"])

    # =========================================================================
    # LAYER 2: LEVEL 1 DOWNHILL BASE (-8.69 m / -28'-6")
    # =========================================================================
    grp_l1 = create_scene_group(scene, "2_Level_1_Base")
    m1 = grp_l1.mesh

    # Level 1 Structural Concrete Slab
    add_extruded_polygon_ft(
        m1,
        get_level1_envelope_ft(),
        z_l1 - 0.38,
        z_l1,
        as_concrete(MATERIALS["floor_lower"]),
        conc_mat,
    )

    # Belled Drilled Concrete Caissons (`33-s2`, `37-s6` Detail C/S6), Radial Grade Beams & Retaining Wall Spread Footings
    caisson_mat = as_concrete(MATERIALS["concrete_dark"])
    z_l1_bot = z_l1 - 0.38                   # -9.07 m bottom of Level 1 floor slab
    z_l1_foot = z_l1_bot - 0.58              # -9.65 m excavated earth bench (`excav_l1_z`)
    z_shaft_bot = z_l1_bot - m_ft(8.0)       # -11.51 m embedded in bedrock
    z_bell_bot = z_l1_bot - m_ft(10.5)       # -12.27 m belled toe in basalt
    south_ret_pts = [(-69.5, 10.2), G.WELL_COLS_FT["Well_W_South"], (10.8, 0.5), G.WELL_COLS_FT["Well_4_ENE"], (44.5, 25.0)]

    # 5-Sided Interior Reinforced-Concrete Retaining Wall + Spread T-Footing on excavated earth floor
    pent = get_l1_inner_pentagon_ft()
    add_wall_strip_ft(m1, pent, 1.25, z_l1_bot, z_l2 - 0.28, conc_mat)
    add_wall_strip_ft(m1, pent, 3.60, z_l1_foot, z_l1_bot - 0.005, caisson_mat)
    # South retaining wall closing Level 1 core along Grid 6 + Spread T-Footing
    add_wall_strip_ft(m1, south_ret_pts, 1.20, z_l1_bot, z_l2 - 0.28, conc_mat)
    add_wall_strip_ft(m1, south_ret_pts, 3.60, z_l1_foot, z_l1_bot - 0.005, caisson_mat)

    caisson_pts = [*G.PAIRED_COLS_FT.values(), *G.WELL_COLS_FT.values()]
    for hp_u in get_h_pier_polygons_ft(level=1):
        cx_h = sum(p[0] for p in hp_u) / len(hp_u)
        cy_h = sum(p[1] for p in hp_u) / len(hp_u)
        caisson_pts.append((cx_h, cy_h))
    for cpt in caisson_pts:
        add_cylinder_ft(m1, cpt, 1.0, z_shaft_bot, z_l1_bot, caisson_mat, sides=48)
        add_frustum_ft(
            m1,
            cpt,
            r0_ft=2.0,
            r1_ft=1.0,
            z0_m=z_bell_bot,
            z1_m=z_shaft_bot,
            attrs=caisson_mat,
            sides=48,
            cap_top=True,
            cap_bottom=True,
        )
    # Radial concrete grade beams tying Well Columns -> Paired Columns -> H-Column footings along Rays B, C, D
    for ray_deg_g, r_end_g in ((G.RAY_B_DEG, 81.5), (G.RAY_C_DEG, 83.5), (G.RAY_D_DEG, 90.0)):
        p_g0 = polar_pt(G.WP3, 30.0, ray_deg_g)
        p_g1 = polar_pt(G.WP3, r_end_g, ray_deg_g)
        g_len = math.hypot(p_g1[0] - p_g0[0], p_g1[1] - p_g0[1])
        g_mid = (0.5 * (p_g0[0] + p_g1[0]), 0.5 * (p_g0[1] + p_g1[1]))
        add_oriented_box_ft(m1, g_mid, g_len, 1.33, ray_deg_g, z_l1_bot - m_ft(2.5), z_l1_bot, conc_mat)

    # Level 1 Archival Modular Steel Bookstacks (`Sheet 31-f3`: 2 concentric rings — 13 inner + 24 outer)
    # Clean utilitarian steel end frames (`end_slats="none"`) + continuous overhead stack light bars (`has_light_bar=True`).
    l1_inner_specs = [(42.0 + k * 10.0, 36.5, 48.5) for k in range(13)]
    l1_outer_specs = [
        # Bay A-B (5 ranges)
        (168.5, 53.5, 71.5), (163.0, 53.5, 71.5), (157.5, 53.5, 71.5), (152.0, 53.5, 71.5), (146.5, 53.5, 71.5),
        # Bay B-C (6 ranges)
        (134.7, 53.5, 71.5), (129.2, 53.5, 71.5), (123.7, 53.5, 71.5), (118.2, 53.5, 71.5), (112.7, 53.5, 71.5), (107.2, 53.5, 71.5),
        # Bay C-D (7 ranges)
        (96.5, 54.0, 72.0), (92.0, 54.0, 72.0), (87.5, 54.0, 72.0), (83.0, 54.0, 72.0), (78.5, 54.0, 72.0), (74.0, 54.0, 72.0), (69.5, 54.0, 72.0),
        # Bay D-E (6 ranges: 4 main + 2 outer prow)
        (59.0, 59.0, 77.0), (53.6, 59.0, 77.0), (48.2, 59.0, 77.0), (42.8, 59.0, 77.0),
        (46.5, 80.5, 92.5), (41.5, 80.5, 92.5),
    ]
    _add_radial_steel_ranges(m1, l1_inner_specs, z_l1, height_m=2.12, end_slats="none", has_light_bar=True, seed_offset=101)
    _add_radial_steel_ranges(m1, l1_outer_specs, z_l1, height_m=2.12, end_slats="none", has_light_bar=True, seed_offset=140)

    # =========================================================================
    # LAYER 3: LEVEL 2 STACKS (-14'-0"), MEZZANINE (-5'-4") & SWITCHBACK STAIRS
    # =========================================================================
    grp_l2 = create_scene_group(scene, "3_Level_2_Middle")
    m2 = grp_l2.mesh

    # Level 2 Concrete Floor Slab (-4.27 m, inset 0.52 ft inside exterior face brick veneer)
    add_extruded_polygon_ft(
        m2,
        offset_polyline_right_ft(get_level2_envelope_ft(), 0.52, closed=True),
        z_l2 - 0.30,
        z_l2,
        as_concrete(MATERIALS["floor_oatmeal"]),
        conc_mat,
    )

    # South Retaining Wall of Level 2 along Grid 4 & West Bindery + Spread Footing on L2 Hillside Bench
    l2_ret_pts = [
        (G.X_AUD_E, G.GRID_Y["5"]),
        (G.X_AUD_E, G.GRID_Y["4"]),
        (G.X_SOUTH_STEP, G.GRID_Y["4"]),
        (G.X_SOUTH_STEP, G.GRID_Y["3"]),
        (G.X_WEST_WING, G.GRID_Y["3"]),
        (G.X_WEST_WING, G.GRID_Y["6"]),
    ]
    add_wall_strip_ft(m2, l2_ret_pts, 1.10, z_l2 - 0.045, z_l3 - 0.25, conc_mat)
    add_wall_strip_ft(m2, l2_ret_pts, 3.20, z_l2 - 0.45, z_l2 - 0.05, caisson_mat)

    # Curved Structural Concrete Core Wall at R = 31'-10" enclosing Level 2 Mechanical / Vertical File (`04-a4` & `46-s15`)
    add_arc_band_ft(
        m2,
        G.WP3A,
        G.R_WELL_L2_WALL - 0.65,
        G.R_WELL_L2_WALL + 0.25,
        42.0,
        161.0,
        z_l2,
        z_gal - mezz_slab_m,
        plaster_conc,
        steps=36,
    )

    # Cast-in-Place Concrete Framing (`34-s3` Level 2 & `35-s4` Level 3):
    # Two-span radial beams broken at the Mid-Span Tangential Girder Ring (`G2.1–G2.4` / `G3.1–G3.4`)
    # passing across the Paired 18"Ø Columns (`Pair_B/C/D`), plus outer perimeter spandrels (`G2.5–G2.8` / `G3.5–G3.8`).
    def _mid2(a: tuple[float, float], b: tuple[float, float]) -> tuple[float, float]:
        return (0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1]))

    def _lerp2(a: tuple[float, float], b: tuple[float, float], t: float) -> tuple[float, float]:
        return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)

    mid_nodes_ft = [
        polar_pt(G.WP3, 57.5, G.RAY_A_DEG),
        _mid2(G.PAIRED_COLS_FT["Pair_B_L"], G.PAIRED_COLS_FT["Pair_B_R"]),
        _mid2(G.PAIRED_COLS_FT["Pair_C_L"], G.PAIRED_COLS_FT["Pair_C_R"]),
        _mid2(G.PAIRED_COLS_FT["Pair_D_L"], G.PAIRED_COLS_FT["Pair_D_R"]),
        _lerp2(G.PT_LOUNGE_JUNC, G.PT_E, 0.48),
    ]
    out_nodes_ft = [
        (G.PT_A[0] + 2.2, G.PT_A[1] - 0.8),
        polar_pt(G.WP3, 81.5, G.RAY_B_DEG),
        polar_pt(G.WP3, 83.5, G.RAY_C_DEG),
        polar_pt(G.WP3, 90.0, G.RAY_D_DEG),
        (G.PT_E[0] - 2.6, G.PT_E[1] - 1.8),
    ]
    # Inner bearing line around Core/Well for inner radial beam spans
    in_nodes_l2_ft = [polar_pt(G.WP3A, 32.5, math.degrees(math.atan2(mn[1] - G.WP3A[1], mn[0] - G.WP3A[0]))) for mn in mid_nodes_ft]
    in_nodes_l3_ft = [polar_pt(G.WP3A, 44.0, math.degrees(math.atan2(mn[1] - G.WP3A[1], mn[0] - G.WP3A[0]))) for mn in mid_nodes_ft]

    def _add_beam_span(p0: tuple[float, float], p1: tuple[float, float], width_ft: float, z0_m: float, z1_m: float) -> None:
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        blen = math.hypot(dx, dy)
        if blen > 0.5:
            ang = math.degrees(math.atan2(dy, dx))
            add_oriented_box_ft(m2, _mid2(p0, p1), blen, width_ft, ang, z0_m, z1_m, conc_mat)

    for z_slab_bot, in_nodes in ((z_l2 - 0.30, in_nodes_l2_ft), (z_l3 - 0.28, in_nodes_l3_ft)):
        for b_i in range(4):
            ma, mb = mid_nodes_ft[b_i], mid_nodes_ft[b_i + 1]
            oa, ob = out_nodes_ft[b_i], out_nodes_ft[b_i + 1]
            ia, ib = in_nodes[b_i], in_nodes[b_i + 1]
            # 1. Mid-Span Tangential Girder (`G2.1–G2.4` / `G3.1–G3.4`) over Paired Columns
            _add_beam_span(ma, mb, 1.35, z_slab_bot - m_ft(2.0), z_slab_bot)
            # 2. Outer Perimeter Spandrel Girder (`G2.5–G2.8` / `G3.5–G3.8`)
            _add_beam_span(oa, ob, 1.00, z_slab_bot - m_ft(1.8), z_slab_bot)
            # 3. Radial Concrete Floor Beams (`BM 2.x` / `BM 3.x`) broken cleanly at mid-span girder
            fracs = (0.0, 1.0 / 3.0, 2.0 / 3.0, 1.0) if b_i == 3 else (0.0, 1.0 / 3.0, 2.0 / 3.0)
            for u_b in fracs:
                p_in = _lerp2(ia, ib, u_b)
                p_mid = _lerp2(ma, mb, u_b)
                p_out = _lerp2(oa, ob, u_b)
                _add_beam_span(p_in, p_mid, 0.95, z_slab_bot - m_ft(1.45), z_slab_bot)
                _add_beam_span(p_mid, p_out, 0.95, z_slab_bot - m_ft(1.45), z_slab_bot)

    # Inner Reading Well ring girder at R = 44'-0" under Level 3 floor slab edge (`35-s4`)
    add_arc_band_ft(m2, G.WP3A, 43.2, 44.3, 40.0, 165.0, z_l3 - 0.28 - m_ft(1.4), z_l3 - 0.28, conc_mat, steps=36)

    # Level 2 Perimeter Study Carrel Partitions & Birch Desks (20 alcoves along Bays A-B..D-E)
    for c_box in get_carrel_alcoves_ft():
        add_wall_strip_ft(m2, [c_box[0], c_box[3]], 0.35, z_l2, z_l2 + 2.05, MATERIALS["white_plaster"])
        add_wall_strip_ft(m2, [c_box[1], c_box[2]], 0.35, z_l2, z_l2 + 2.05, MATERIALS["white_plaster"])
        desk_quad = [
            c_box[0],
            c_box[1],
            (0.55 * c_box[1][0] + 0.45 * c_box[2][0], 0.55 * c_box[1][1] + 0.45 * c_box[2][1]),
            (0.55 * c_box[0][0] + 0.45 * c_box[3][0], 0.55 * c_box[0][1] + 0.45 * c_box[3][1]),
        ]
        add_extruded_polygon_ft(m2, desk_quad, z_l2 + 0.70, z_l2 + 0.76, {**MATERIALS["birch_wood"], "furniture": True})

    # Level 2 Modular Cantilevered Steel Bookstacks (`Sheet 29-f1`, `ST-10`, `ST-16/17`)
    # Three concentric tiers (9 inner-well stubs + 12 middle + 22 outer) with 13-batten OPEN birch end-screens
    # on BOTH ends + continuous integrated linear fluorescent light bars (`has_light_bar=True`).
    l2_inner_stubs = [
        (59.8, 34.2, 40.2),
        (70.5, 34.2, 40.2), (79.5, 34.2, 40.2), (88.5, 34.2, 40.2), (97.5, 34.2, 40.2),
        (109.5, 34.2, 40.2), (118.5, 34.2, 40.2), (127.5, 34.2, 40.2), (136.5, 34.2, 40.2),
    ]
    l2_mid_specs = [(59.0 + k * 7.8, 44.0, 53.0) for k in range(12)]
    l2_outer_specs = [
        # Bay A-B (4 ranges)
        (163.8, 57.0, 72.0), (158.0, 57.0, 72.0), (152.2, 57.0, 72.0), (146.4, 57.0, 72.0),
        # Bay B-C (6 ranges)
        (134.8, 57.0, 72.0), (129.3, 57.0, 72.0), (123.8, 57.0, 72.0), (118.3, 57.0, 72.0), (112.8, 57.0, 72.0), (107.3, 57.0, 72.0),
        # Bay C-D (6 ranges)
        (95.6, 57.0, 72.0), (90.5, 57.0, 72.0), (85.4, 57.0, 72.0), (80.3, 57.0, 72.0), (75.2, 57.0, 72.0), (70.1, 57.0, 72.0),
        # Bay D-E (6 ranges: 4 main + 2 outer prow clearing SE Stair #3)
        (59.2, 60.0, 78.0), (54.6, 60.0, 78.0), (50.0, 60.0, 78.0), (45.4, 60.0, 78.0),
        (47.7, 81.0, 93.0), (42.7, 81.0, 93.0),
    ]
    _add_radial_steel_ranges(m2, l2_inner_stubs, z_l2, height_m=2.12, end_slats="both", has_light_bar=True, seed_offset=201)
    _add_radial_steel_ranges(m2, l2_mid_specs, z_l2, height_m=2.12, end_slats="both", has_light_bar=True, seed_offset=230)
    _add_radial_steel_ranges(m2, l2_outer_specs, z_l2, height_m=2.12, end_slats="both", has_light_bar=True, seed_offset=301)

    # =========================================================================
    # MEZZANINE / READING LEVEL (-5'-4" / -1.626 m / EL. +123'-2")
    # Sheet 46-s15 Detail N2: 1'-0" concrete slab spanning 9'-10" (R = 22'-0" .. 31'-10"),
    # 3-shelf reference bookcases (`1.24 m` tall) tucked cleanly beneath Level 3 4" plaster lip (`13-a13` Det. 9).
    # =========================================================================
    # 1. Semicircular Mezzanine Structural Slab (1'-0" thick) + Slate-Blue Wool Carpet Deck (R = 20.8..32.25 ft)
    add_arc_band_ft(
        m2,
        G.WP3A,
        G.R_GALLERY_RAIL - 1.20,
        G.R_WELL_L2_WALL + 0.42,
        41.8,
        161.5,
        z_gal - mezz_slab_m,
        z_gal - 0.02,
        plaster_conc,
        steps=40,
    )
    add_arc_band_ft(
        m2,
        G.WP3A,
        G.R_GALLERY_RAIL - 1.20,
        G.R_WELL_L2_WALL + 0.42,
        41.8,
        161.5,
        z_gal - 0.02,
        z_gal,
        MATERIALS["carpet_blue"],
        steps=40,
    )

    # 2. Inner (-R) Arc: Curved 3-Shelf Birch Reference Bookwall tucked under Control Peninsula (`13-a13` Det. 9, `mezzaninewithdictionaryweb2`)
    # Bookcase height 1.24 m -> top at -1.626 + 1.24 = -0.386 m, flush under the -0.38 m Level 3 plaster soffit lip!
    mezz_bc_height_m = 1.24
    add_aalto_curved_bookwall_ft(
        m2,
        center_ft=G.WP3A,
        radius_ft=G.R_GALLERY_RAIL - 0.35,  # 21.65 ft centerline -> front book face at ~22.22 ft
        deg_start=42.2,
        deg_end=161.1,
        z_floor_m=z_gal,
        height_m=mezz_bc_height_m,
        depth_ft=1.15,
        n_shelf_tiers=3,
        face_inward=False,
        seed=42,
    )

    # Straight Radial 3-Shelf End Bookcases closing East (41.8°) & West (161.5°) Mezzanine Ends
    # (`Sheet 13-a13: EAST @ STAIR #2 / WEST @ STAIR #1` & visible behind columns in `mezzaninewithdictionaryweb2`!)
    for end_deg, in_sign, slat_side in ((41.8, 1.0, "start"), (161.5, -1.0, "end")):
        rad_e = math.radians(end_deg)
        urx, ury = math.cos(rad_e), math.sin(rad_e)
        itx, ity = in_sign * (-ury), in_sign * urx  # points inward onto Mezzanine carpet
        cx0, cy0 = G.WP3A
        # Structural concrete end wall under Level 3 stairwell edge
        back_quad = [
            (cx0 + (G.R_GALLERY_RAIL - 0.90) * urx - 0.28 * itx, cy0 + (G.R_GALLERY_RAIL - 0.90) * ury - 0.28 * ity),
            (cx0 + 32.1 * urx - 0.28 * itx, cy0 + 32.1 * ury - 0.28 * ity),
            (cx0 + 32.1 * urx + 0.05 * itx, cy0 + 32.1 * ury + 0.05 * ity),
            (cx0 + (G.R_GALLERY_RAIL - 0.90) * urx + 0.05 * itx, cy0 + (G.R_GALLERY_RAIL - 0.90) * ury + 0.05 * ity),
        ]
        add_extruded_polygon_ft(m2, back_quad, z_gal - mezz_slab_m, z_l3 - 0.28, plaster_conc)

        # 3-shelf birch bookcase (R = 22.35..31.45 ft, L = 9.10 ft, D = 1.05 ft, H = 1.24 m) under plaster spandrel beam
        r_mid = 26.90
        c_x = cx0 + r_mid * urx + 0.58 * itx
        c_y = cy0 + r_mid * ury + 0.58 * ity
        ang = end_deg if in_sign > 0 else (end_deg + 180.0) % 360.0

        add_aalto_bookcase_ft(
            m2,
            center_ft=(c_x, c_y),
            length_ft=9.10,
            depth_ft=1.05,
            angle_deg=ang,
            z_floor_m=z_gal,
            height_m=mezz_bc_height_m,
            double_sided=False,
            n_shelf_tiers=3,
            canopy_style="birch",
            end_slats="none",
            construction="birch_millwork",
            has_cove_light=True,
            populate_books=True,
            seed=int(end_deg * 10),
        )

    # 3. Outer (+R) Arc: Lowered Mezzanine Parapet (`2'-0 1/2"` per 22-a22 Det. 3), FLOATING Curved Reading Desk
    #    on White Tubular Steel Pipes, Floating 6"-Tall Birch Lamp/Guard Plank on Standoffs (`MZ-08`),
    #    Mushroom Lamps & Artek 69 Chairs (`MZ-08`, `MZ-10`, `IMG_5143`)
    birch_furn = {**MATERIALS["birch_wood"], "furniture": True}
    mezz_deg0, mezz_deg1 = 55.8, 147.8
    r_mezz_in = G.R_WELL_L2_WALL - 0.18   # 31.65 ft (Mezzanine-facing plaster wall)
    r_mezz_out = G.R_WELL_L2_WALL + 0.42  # 32.25 ft (Well-facing plaster wall overlooking Level 2 stacks)

    # Lowered structural upturned concrete parapet wall (+0.63 m) + inner birch baseboard + birch cap (+0.63..+0.655 m)
    add_arc_band_ft(m2, G.WP3A, r_mezz_in, r_mezz_out, mezz_deg0, mezz_deg1, z_gal - mezz_slab_m, z_gal + 0.63, plaster_conc, steps=38)
    add_arc_band_ft(m2, G.WP3A, r_mezz_in - 0.10, r_mezz_in + 0.02, mezz_deg0, mezz_deg1, z_gal, z_gal + 0.09, birch_furn, steps=38)
    add_arc_band_ft(m2, G.WP3A, r_mezz_in - 0.04, r_mezz_out + 0.04, mezz_deg0, mezz_deg1, z_gal + 0.63, z_gal + 0.655, birch_furn, steps=38)

    # FLOATING Curved Matte-Black Linoleum Workbench + Birch Front Bullnose (`+0.72 .. +0.76 m`, open gap above parapet!)
    lino_furn = {**MATERIALS["black_linoleum"], "furniture": True}
    add_arc_band_ft(m2, G.WP3A, 29.40, r_mezz_out - 0.08, mezz_deg0 + 0.2, mezz_deg1 - 0.2, z_gal + 0.72, z_gal + 0.755, birch_furn, steps=38)
    add_arc_band_ft(m2, G.WP3A, 29.52, r_mezz_out - 0.14, mezz_deg0 + 0.3, mezz_deg1 - 0.3, z_gal + 0.755, z_gal + 0.768, lino_furn, steps=38)

    # FLOATING 6"-Tall Solid Curved Birch Outer Lamp/Guard Rail (`+0.84 .. +1.00 m`) on vertical pipe standoffs (`MZ-08`)
    add_arc_band_ft(m2, G.WP3A, r_mezz_out - 0.14, r_mezz_out + 0.06, mezz_deg0 + 0.2, mezz_deg1 - 0.2, z_gal + 0.84, z_gal + 1.00, birch_furn, steps=38)
    r_post_out = r_mezz_out - 0.04
    for post_i in range(15):
        p_deg = mezz_deg0 + 1.0 + post_i * ((mezz_deg1 - mezz_deg0 - 2.0) / 14.0)
        add_cylinder_ft(m2, polar_pt(G.WP3A, r_post_out, p_deg), 0.036, z_gal + 0.655, z_gal + 0.845, MATERIALS["lamp_white"], sides=8)

    # 12 White Painted Steel Tubular Pipe Brackets supporting the FLOATING Mezzanine Counter (`22-a22` Det. 3, `IMG_5143`)
    n_mezz_stations = 11
    mezz_step = (144.2 - 59.4) / (n_mezz_stations - 1)
    for b_i in range(n_mezz_stations + 1):
        b_deg = 59.4 - 0.5 * mezz_step + b_i * mezz_step
        b_deg = max(mezz_deg0 + 1.0, min(mezz_deg1 - 1.0, b_deg))
        add_counter_wall_bracket(m2, G.WP3A, r_mezz_in, b_deg, z_gal, seat_sign=-1)

    # 11 Custom Parapet-Mounted Angled-Arm White Mushroom Lamps + 11 Aalto Artek 69 Reading Chairs (`IMG_5143`)
    chair_swivels = (-5.0, 4.0, -3.0, 6.0, -4.0, 2.0, -6.0, 3.0, -2.0, 5.0, -4.0)
    for i in range(n_mezz_stations):
        st_deg = 59.4 + i * mezz_step
        # Lamp bracket bolted to +R well-facing side (r_mezz_out = 32.25 ft), arm angling -R inward over counter!
        add_aalto_parapet_lamp(m2, G.WP3A, r_well_face_ft=r_mezz_out, deg=st_deg, z_floor_m=z_gal, inward_sign=-1)
        # Aalto Artek 69 backrest chair on slate-blue carpet facing +R toward the workbench!
        chair_pt = polar_pt(G.WP3A, 28.35, st_deg)
        add_artek_chair_69(m2, chair_pt, facing_deg=st_deg + chair_swivels[i % len(chair_swivels)], z_floor_m=z_gal)

    # =========================================================================
    # WEST & EAST RADIAL SWITCHBACK (U-TURN) WELL STAIRS + SE STAIR #2 (`22-a22`)
    # =========================================================================
    # Sheet 22-a22:
    #   - Upper flight (outer lane): 10 risers @ 6.40" = 5'-4" (Level 3 0'-0" -> Mezzanine -5'-4")
    #   - Lower flight (inner lane): 16 risers @ 6.50" = 8'-8" (Mezzanine -5'-4" -> Level 2 -14'-0")
    for ang_up, ang_dn, w_side in ((45.1, 52.0, 1), (158.2, 151.3, -1)):
        p_l3_top = polar_pt(G.WP3A, G.R_MEZZ_OPENING, ang_up)
        p_mezz_in = polar_pt(G.WP3A, 32.3, ang_up)
        add_stepped_stair_ft(
            m2,
            p_l3_top,
            p_mezz_in,
            width_ft=3.65,
            z_top_m=z_l3,
            z_bot_m=z_gal,
            n_steps=10,
            tread_attrs=MATERIALS["carpet_blue"],
            wall_side=w_side,
            concrete_struct=True,
        )

        p_mezz_out = polar_pt(G.WP3A, 32.4, ang_dn)
        p_l2_bot = polar_pt(G.WP3A, 45.2, ang_dn)
        add_stepped_stair_ft(
            m2,
            p_mezz_out,
            p_l2_bot,
            width_ft=3.65,
            z_top_m=z_gal,
            z_bot_m=z_l2,
            n_steps=16,
            tread_attrs=MATERIALS["carpet_blue"],
            concrete_struct=True,
        )

    # Aalto's Sculptural Bronze Pipe Handrail Wrapping Around Round Column `Well_1_WNW` (`MZ-09`, `MZ-10`, `22-a22`)
    # Sweeps horizontally off the West switchback stair balustrade (`151.3°`), rides a vertical bronze post
    # over the birch-capped landing cheek, and hugs ~210° around column `Well_1_WNW` (`(-24.08, 22.47)`)!
    rail_bronze = {**MATERIALS["railing_bronze"], "furniture": True}
    z_wr = z_gal + 0.89
    col_w = G.WELL_COLS_FT["Well_1_WNW"]
    r_hug = 0.94  # 18"Ø column radius 0.75 ft + ~2.3" standoff clearance (`MZ-09`, `MZ-10`)
    p_stair_w = polar_pt(G.WP3A, 32.15, 149.2)
    wrap_pts_ft: list[tuple[float, float]] = [p_stair_w]
    for k_c in range(15):
        c_deg = 165.0 + 210.0 * (k_c / 14.0)
        wrap_pts_ft.append((col_w[0] + r_hug * math.cos(math.radians(c_deg)), col_w[1] + r_hug * math.sin(math.radians(c_deg))))
    wrap_pts_m = [(*xy_m(pt), z_wr) for pt in wrap_pts_ft]
    add_polytube_m(m2, wrap_pts_m, 0.021, rail_bronze, sides=8)
    px_post, py_post = xy_m(p_stair_w)
    add_polytube_m(m2, [(px_post, py_post, z_gal + 0.58), (px_post, py_post, z_wr)], 0.012, rail_bronze, sides=6)
    for b_ang in (215.0, 315.0):
        pa = xy_m((col_w[0] + 0.74 * math.cos(math.radians(b_ang)), col_w[1] + 0.74 * math.sin(math.radians(b_ang))))
        pb = xy_m((col_w[0] + r_hug * math.cos(math.radians(b_ang)), col_w[1] + r_hug * math.sin(math.radians(b_ang))))
        add_polytube_m(m2, [(pa[0], pa[1], z_wr - 0.04), (pb[0], pb[1], z_wr - 0.04), (pb[0], pb[1], z_wr)], 0.010, rail_bronze, sides=6)

    # Matching East Mezzanine Switchback Corner Pipe Return wrapping from Stair #2 cheek (`52.0°`) to Desk End (`55.8°`)
    e_ret_pts_m = [
        (*xy_m(polar_pt(G.WP3A, 32.15, 53.6)), z_wr),
        (*xy_m(polar_pt(G.WP3A, 31.85, 54.8)), z_wr),
        (*xy_m(polar_pt(G.WP3A, 31.65, 55.8)), z_wr),
        (*xy_m(polar_pt(G.WP3A, 31.65, 55.8)), z_gal + 0.65),
    ]
    add_polytube_m(m2, e_ret_pts_m, 0.021, rail_bronze, sides=8)
    pe_x, pe_y = xy_m(polar_pt(G.WP3A, 32.15, 53.6))
    add_polytube_m(m2, [(pe_x, pe_y, z_gal + 0.58), (pe_x, pe_y, z_wr)], 0.012, rail_bronze, sides=6)

    # SE Stair #3 (Sheet 23-a23) tucked inside Axis E diagonal brick wall (connecting Level 3 0'-0" -> Level 2 -14'-0")
    dx_e = G.PT_E[0] - G.PT_LOUNGE_JUNC[0]
    dy_e = G.PT_E[1] - G.PT_LOUNGE_JUNC[1]
    L_e = math.hypot(dx_e, dy_e)
    uxe_w, uye_w = dx_e / L_e, dy_e / L_e
    nxe_w, nye_w = -uye_w, uxe_w  # Inward normal into Reading Room
    c_dist = 4.05  # 1.12 ft wall + 0.15 ft clearance + 2.78 ft half-width = 4.05 ft
    st2_top = (G.PT_LOUNGE_JUNC[0] + 15.0 * uxe_w + c_dist * nxe_w, G.PT_LOUNGE_JUNC[1] + 15.0 * uye_w + c_dist * nye_w)
    st2_bot = (G.PT_LOUNGE_JUNC[0] + 34.5 * uxe_w + c_dist * nxe_w, G.PT_LOUNGE_JUNC[1] + 34.5 * uye_w + c_dist * nye_w)
    add_stepped_stair_ft(m2, st2_top, st2_bot, width_ft=5.8, z_top_m=z_l3, z_bot_m=z_l2, n_steps=22, wall_side=-1, concrete_struct=True)

    # =========================================================================
    # LAYER 5c: SKILLED CARPENTRY FORMWORK & BEAM-TO-SLAB REBAR (`5c_Concrete_Formwork`)
    # 5-stage build sequence color-classified via R channel for library-3d.js:
    #   1. Whole 4x4 timber shore columns (`r=0.58`)
    #   2. Ledgers, diagonal X-braces & 4x6 head stringers framing neighbors (`r=0.65`)
    #   3. Open-topped wooden beam boxes & perimeter edge screeds (`r=0.74`)
    #   4. Individual ~4'x8' plywood bay deck sheets laid piece-by-piece (`r=0.84`)
    #   5. Steel rebar beam cages, projecting U-stirrups & 2-way slab mat (`r=0.28`)
    # Every rigid piece maintains >= 0.02 ft isolation gap so Union-Find animates
    # rapid piece-by-piece erection and reverse piece-by-piece dismantling.
    # =========================================================================
    grp_fw = create_scene_group(scene, "5c_Concrete_Formwork")
    mf = grp_fw.mesh
    form_post = {"color": (0.58, 0.40, 0.22), "roughness": 0.85, "metallic": 0.02}
    form_brace = {"color": (0.65, 0.47, 0.27), "roughness": 0.83, "metallic": 0.02}
    form_box = {"color": (0.74, 0.55, 0.34), "roughness": 0.80, "metallic": 0.02}
    form_deck = {"color": (0.84, 0.69, 0.45), "roughness": 0.76, "metallic": 0.02}
    rebar_mat = {"color": (0.28, 0.21, 0.18), "roughness": 0.55, "metallic": 0.65}

    avoid_pts = [
        *G.PAIRED_COLS_FT.values(),
        *G.WELL_COLS_FT.values(),
        *G.SOUTH_WING_COLS_FT,
    ]
    l1_poly_ft = get_level1_envelope_ft()
    l2_poly_ft = get_level2_envelope_ft()

    def _pt_in_poly(pt: tuple[float, float], poly: list[tuple[float, float]]) -> bool:
        x, y = pt
        inside = False
        n = len(poly)
        j = n - 1
        for k in range(n):
            xk, yk = poly[k]
            xj, yj = poly[j]
            if ((yk > y) != (yj > y)) and (x < (xj - xk) * (y - yk) / ((yj - yk) or 1e-9) + xk):
                inside = not inside
            j = k
        return inside

    def _clear_of_cols(pt: tuple[float, float], min_d: float = 2.5) -> bool:
        return all(math.hypot(pt[0] - cp[0], pt[1] - cp[1]) >= min_d for cp in avoid_pts)

    def _add_strut_3d_ft(
        p0_ft: tuple[float, float],
        z0_m: float,
        p1_ft: tuple[float, float],
        z1_m: float,
        w_ft: float,
        h_ft: float,
        attrs: dict,
    ) -> None:
        """Emit a 3D sloped rectangular timber stick (X-brace / diagonal) in metres."""
        ax, ay = xy_m(p0_ft)
        bx, by = xy_m(p1_ft)
        dx, dy, dz = bx - ax, by - ay, z1_m - z0_m
        L = math.sqrt(dx * dx + dy * dy + dz * dz)
        if L < 0.05:
            return
        tx, ty, tz = dx / L, dy / L, dz / L
        # Lateral horizontal normal
        hx, hy = -ty, tx
        hl = math.hypot(hx, hy)
        if hl > 1e-6:
            ux, uy, uz = hx / hl, hy / hl, 0.0
        else:
            ux, uy, uz = 1.0, 0.0, 0.0
        # Orthogonal cross normal v = t x u
        vx = ty * uz - tz * uy
        vy = tz * ux - tx * uz
        vz = tx * uy - ty * ux
        hw_m = m_ft(w_ft) * 0.5
        hh_m = m_ft(h_ft) * 0.5

        def _ring(px: float, py: float, pz: float):
            return [
                (px - hw_m * ux - hh_m * vx, py - hw_m * uy - hh_m * vy, pz - hw_m * uz - hh_m * vz),
                (px + hw_m * ux - hh_m * vx, py + hw_m * uy - hh_m * vy, pz + hw_m * uz - hh_m * vz),
                (px + hw_m * ux + hh_m * vx, py + hw_m * uy + hh_m * vy, pz + hw_m * uz + hh_m * vz),
                (px - hw_m * ux + hh_m * vx, py - hw_m * uy + hh_m * vy, pz - hw_m * uz + hh_m * vz),
            ]

        r0 = _ring(ax, ay, z0_m)
        r1 = _ring(bx, by, z1_m)
        add_quad(mf, r0[0], r0[3], r0[2], r0[1], attrs)
        add_quad(mf, r1[0], r1[1], r1[2], r1[3], attrs)
        for k in range(4):
            kn = (k + 1) % 4
            add_quad(mf, r0[k], r1[k], r1[kn], r0[kn], attrs)

    def _inset_quad_ft(
        quad: tuple[tuple[float, float], tuple[float, float], tuple[float, float], tuple[float, float]],
        insets: tuple[float, float, float, float],
    ) -> list[tuple[float, float]]:
        """Inset a convex 4-pt quad edge-by-edge without permuting vertex/inset order."""
        area = 0.0
        for i in range(4):
            x0, y0 = quad[i]
            x1, y1 = quad[(i + 1) % 4]
            area += x0 * y1 - x1 * y0
        sign = 1.0 if area >= 0.0 else -1.0
        lines = []
        for i in range(4):
            ax, ay = quad[i]
            bx, by = quad[(i + 1) % 4]
            dx, dy = bx - ax, by - ay
            el = math.hypot(dx, dy) or 1.0
            nx, ny = -sign * dy / el, sign * dx / el
            ins = insets[i]
            lines.append((ax + ins * nx, ay + ins * ny, bx + ins * nx, by + ins * ny))
        out_pts: list[tuple[float, float]] = []
        for i in range(4):
            x1, y1, x2, y2 = lines[(i - 1) % 4]
            x3, y3, x4, y4 = lines[i]
            denom = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
            if abs(denom) < 1e-8:
                out_pts.append((x3, y3))
            else:
                px = ((x1 * y2 - y1 * x2) * (x3 - x4) - (x1 - x2) * (x3 * y4 - y3 * x4)) / denom
                py = ((x1 * y2 - y1 * x2) * (y3 - y4) - (y1 - y2) * (x3 * y4 - y3 * x4)) / denom
                out_pts.append((px, py))
        return out_pts

    def _add_subdivided_deck_sheets_ft(
        quad_ft: list[tuple[float, float]],
        z0_m: float,
        z1_m: float,
        *,
        nu: int = 2,
        nv: int = 3,
        gap_ft: float = 0.045,
        attrs: dict = form_deck,
    ) -> None:
        """Divide an inset bay deck quad into discrete ~4'x8' plywood sheets."""
        p00, p10, p11, p01 = quad_ft

        def _bilerp(u: float, v: float) -> tuple[float, float]:
            a = _lerp2(p00, p01, v)
            b = _lerp2(p10, p11, v)
            return _lerp2(a, b, u)

        for iu in range(nu):
            u0, u1 = iu / nu, (iu + 1) / nu
            for iv in range(nv):
                v0, v1 = iv / nv, (iv + 1) / nv
                cell = (_bilerp(u0, v0), _bilerp(u1, v0), _bilerp(u1, v1), _bilerp(u0, v1))
                sheet = _inset_quad_ft(cell, (gap_ft, gap_ft, gap_ft, gap_ft))
                add_extruded_polygon_ft(mf, sheet, z0_m, z1_m, attrs)

    def _add_segmented_box_strip_ft(
        p0: tuple[float, float],
        p1: tuple[float, float],
        width_ft: float,
        offset_ft: float,
        z0_m: float,
        z1_m: float,
        attrs: dict,
        max_seg_ft: float = 16.0,
        seam_ft: float = 0.03,
    ) -> None:
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        blen = math.hypot(dx, dy)
        if blen < 0.25:
            return
        ang = math.degrees(math.atan2(dy, dx))
        ux, uy = dx / blen, dy / blen
        nx, ny = -uy, ux
        n_seg = max(1, math.ceil(blen / max_seg_ft))
        seg_step = blen / n_seg
        for si in range(n_seg):
            s0 = si * seg_step + (seam_ft * 0.5 if si > 0 else 0.0)
            s1 = (si + 1) * seg_step - (seam_ft * 0.5 if si + 1 < n_seg else 0.0)
            sl = s1 - s0
            if sl > 0.15:
                sm = 0.5 * (s0 + s1)
                cx = p0[0] + ux * sm + nx * offset_ft
                cy = p0[1] + uy * sm + ny * offset_ft
                add_oriented_box_ft(mf, (cx, cy), sl, width_ft, ang, z0_m, z1_m, attrs)

    def _add_beam_box_ft(
        p0: tuple[float, float],
        p1: tuple[float, float],
        clear_w_ft: float,
        z_beam_bot: float,
        z_slab_bot: float,
        *,
        trim0_ft: float = 0.0,
        trim1_ft: float = 0.0,
    ) -> None:
        """Open-topped wooden beam trough (bottom plank + two vertical side cheeks)."""
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        blen = math.hypot(dx, dy)
        if blen <= trim0_ft + trim1_ft + 0.4:
            return
        ux, uy = dx / blen, dy / blen
        q0 = (p0[0] + ux * trim0_ft, p0[1] + uy * trim0_ft)
        q1 = (p1[0] - ux * trim1_ft, p1[1] - uy * trim1_ft)
        cheek_off = clear_w_ft * 0.5 + 0.045
        # Bottom soffit plank
        _add_segmented_box_strip_ft(
            q0, q1, clear_w_ft + 0.16, 0.0, z_beam_bot - 0.055, z_beam_bot - 0.008, form_box
        )
        # Vertical left & right beam cheek forms (isolated vertically by >= 0.012 m from bottom & deck)
        _add_segmented_box_strip_ft(
            q0, q1, 0.08, -cheek_off, z_beam_bot + 0.004, z_slab_bot - 0.012, form_box
        )
        _add_segmented_box_strip_ft(
            q0, q1, 0.08, +cheek_off, z_beam_bot + 0.004, z_slab_bot - 0.012, form_box
        )

    def _add_beam_rebar_cage_ft(
        p0: tuple[float, float],
        p1: tuple[float, float],
        clear_w_ft: float,
        z_beam_bot: float,
        z_slab_top: float,
        *,
        n_bot: int = 3,
        n_top: int = 2,
        bar_ft: float = 0.068,
        stirrup_spacing_ft: float = 2.0,
        add_web_bars: bool = False,
        trim0_ft: float = 0.0,
        trim1_ft: float = 0.0,
    ) -> None:
        """Steel rebar cage inside open beam box with U-stirrups projecting into slab."""
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        blen = math.hypot(dx, dy)
        if blen <= trim0_ft + trim1_ft + 0.6:
            return
        ang = math.degrees(math.atan2(dy, dx))
        ux, uy = dx / blen, dy / blen
        nx, ny = -uy, ux
        q0 = (p0[0] + ux * trim0_ft, p0[1] + uy * trim0_ft)
        q1 = (p1[0] - ux * trim1_ft, p1[1] - uy * trim1_ft)
        span_len = math.hypot(q1[0] - q0[0], q1[1] - q0[1]) - 0.18
        if span_len < 0.4:
            return
        qm = _mid2(q0, q1)

        hw = max(0.18, clear_w_ft * 0.5 - 0.16)
        bar_m = m_ft(bar_ft)
        z_bot_bar = z_beam_bot + 0.070
        z_top_bar = z_slab_top - 0.058

        def _row_offsets(cnt: int) -> list[float]:
            if cnt <= 1:
                return [0.0]
            return [-hw + (2.0 * hw * idx) / (cnt - 1) for idx in range(cnt)]

        # Longitudinal bottom tension bars
        for off in _row_offsets(n_bot):
            add_oriented_box_ft(
                mf, (qm[0] + nx * off, qm[1] + ny * off), span_len, bar_ft, ang,
                z_bot_bar, z_bot_bar + bar_m, rebar_mat,
            )
        # Longitudinal top continuity bars inside slab thickness
        for off in _row_offsets(n_top):
            add_oriented_box_ft(
                mf, (qm[0] + nx * off, qm[1] + ny * off), span_len, bar_ft, ang,
                z_top_bar - bar_m, z_top_bar, rebar_mat,
            )
        # Optional mid-depth web bars on deeper girders
        if add_web_bars:
            z_web = 0.5 * (z_bot_bar + z_top_bar)
            for off in (-hw, +hw):
                add_oriented_box_ft(
                    mf, (qm[0] + nx * off, qm[1] + ny * off), span_len, bar_ft * 0.85, ang,
                    z_web - bar_m * 0.45, z_web + bar_m * 0.45, rebar_mat,
                )

        # Open-top U-stirrups projecting above soffit into slab reinforcement zone (bottom leg buried under main bars omitted for speed)
        stir_w = bar_ft * 0.78
        stir_m = m_ft(stir_w)
        n_stir = max(2, int(span_len / stirrup_spacing_ft))
        s_off = hw + bar_ft * 0.55 + 0.025
        for si in range(n_stir):
            s_dist = 0.55 + (si / max(1, n_stir - 1)) * max(0.1, span_len - 1.1)
            px = q0[0] + ux * (0.09 + s_dist)
            py = q0[1] + uy * (0.09 + s_dist)
            loop_w = 2.0 * s_off + stir_w
            add_oriented_box_ft(
                mf, (px, py), stir_w, loop_w, ang,
                z_top_bar + 0.004, z_top_bar + stir_m + 0.004, rebar_mat,
            )
            # Left & right vertical shear legs rising straight into the floor slab steel
            for side in (-1.0, 1.0):
                lx = px + nx * (side * s_off)
                ly = py + ny * (side * s_off)
                add_oriented_box_ft(
                    mf, (lx, ly), stir_w, stir_w, ang,
                    z_bot_bar, z_top_bar, rebar_mat,
                )

    def _project_r_wp3a(pt: tuple[float, float], r_target: float) -> tuple[float, float]:
        ang = math.degrees(math.atan2(pt[1] - G.WP3A[1], pt[0] - G.WP3A[0]))
        return polar_pt(G.WP3A, r_target, ang)

    def _build_level_formwork(
        *,
        z_floor: float,
        z_slab_top: float,
        z_slab_bot: float,
        in_nodes: list[tuple[float, float]],
        r_rings: tuple[float, ...],
        poly_clip: list[tuple[float, float]],
        is_l3: bool,
    ) -> None:
        # Collect beam / girder centerlines so shore tops stop neatly beneath beam boxes when directly underneath
        beam_segs: list[tuple[tuple[float, float], tuple[float, float], float, float]] = []
        for b_i in range(4):
            ma, mb = mid_nodes_ft[b_i], mid_nodes_ft[b_i + 1]
            oa, ob = out_nodes_ft[b_i], out_nodes_ft[b_i + 1]
            ia, ib = in_nodes[b_i], in_nodes[b_i + 1]
            beam_segs.append((ma, mb, 1.05, z_slab_bot - m_ft(2.0)))
            beam_segs.append((oa, ob, 0.85, z_slab_bot - m_ft(1.8)))
            fracs_b = (0.0, 1.0 / 3.0, 2.0 / 3.0, 1.0) if b_i == 3 else (0.0, 1.0 / 3.0, 2.0 / 3.0)
            for u_b in fracs_b:
                p_i = _project_r_wp3a(_lerp2(ia, ib, u_b), 44.42 if is_l3 else 32.5)
                p_m = _lerp2(ma, mb, u_b)
                p_o = _lerp2(oa, ob, u_b)
                beam_segs.append((p_i, p_m, 0.78, z_slab_bot - m_ft(1.45)))
                beam_segs.append((p_m, p_o, 0.78, z_slab_bot - m_ft(1.45)))

        def _dist_seg_sq(p: tuple[float, float], a: tuple[float, float], b: tuple[float, float]) -> float:
            dx, dy = b[0] - a[0], b[1] - a[1]
            l2 = dx * dx + dy * dy
            if l2 < 1e-8:
                return math.hypot(p[0] - a[0], p[1] - a[1])
            t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l2))
            return math.hypot(p[0] - (a[0] + t * dx), p[1] - (a[1] + t * dy))

        def _post_z_top(pt: tuple[float, float], ri: int) -> float:
            zt = z_slab_bot - 0.072
            if is_l3 and ri == 0:
                zt = min(zt, z_slab_bot - m_ft(1.40) - 0.072)
            for a_b, b_b, half_w, z_bb in beam_segs:
                if _dist_seg_sq(pt, a_b, b_b) <= half_w:
                    zt = min(zt, z_bb - 0.072)
            return zt

        # 1. & 2. Whole 4x4 Vertical Timber Shore Columns + Neighbor Ledgers, X-Braces & Upper Ties
        rings_pts: list[dict[int, tuple[float, float]]] = []
        ang_grid = [round(46.0 + k * 8.5, 2) for k in range(13)]
        for r_sh in r_rings:
            row: dict[int, tuple[float, float]] = {}
            for ai, ang_sh in enumerate(ang_grid):
                if (not is_l3) and r_sh < 44.0 and (ang_sh < 54.0 or ang_sh > 148.0):
                    continue
                if is_l3 and r_sh < 46.0 and (ang_sh < 55.0 or ang_sh > 148.0):
                    continue
                p_sh = polar_pt(G.WP3A, r_sh, ang_sh)
                if _clear_of_cols(p_sh, 2.5) and _pt_in_poly(p_sh, poly_clip):
                    row[ai] = p_sh
            rings_pts.append(row)

        # Horizontal upper neighbor tie sits strictly beneath deepest girder bottom (0.665 m below slab_bot)
        z_upper_tie = z_slab_bot - 0.84
        z_brace_hi = z_upper_tie - 0.14
        z_brace_lo = z_floor + 0.24
        z_mid = 0.5 * (z_brace_lo + z_upper_tie)

        # Emit whole 4x4 shore columns
        for ri, row in enumerate(rings_pts):
            for ai, p_sh in row.items():
                ang_sh = ang_grid[ai]
                add_oriented_box_ft(mf, p_sh, 0.34, 0.34, ang_sh, z_floor + 0.004, _post_z_top(p_sh, ri), form_post)

        # Frame neighboring shores together with ledgers, diagonal X-braces & upper horizontal ties
        for ri, row in enumerate(rings_pts):
            ais = sorted(row.keys())
            for k_a in range(len(ais) - 1):
                a0, a1 = ais[k_a], ais[k_a + 1]
                p0, p1 = row[a0], row[a1]
                dx, dy = p1[0] - p0[0], p1[1] - p0[1]
                span = math.hypot(dx, dy)
                if span < 0.8 or span > 13.5:
                    continue
                ang = math.degrees(math.atan2(dy, dx))
                ux, uy = dx / span, dy / span
                # Upper 4x6 bent ledger below beam soffits tying neighboring shore columns together
                add_oriented_box_ft(mf, _mid2(p0, p1), max(0.3, span - 0.42), 0.24, ang, z_upper_tie, z_upper_tie + 0.15, form_brace)
                # Mid-height horizontal 2x6 ledger
                add_oriented_box_ft(mf, _mid2(p0, p1), max(0.3, span - 0.42), 0.16, ang, z_mid - 0.07, z_mid + 0.07, form_brace)
                # Criss-cross 2x4 diagonal X-bracing on alternating bays
                if (ri + a0) % 2 == 0 and z_brace_hi > z_brace_lo + 0.4:
                    q0 = (p0[0] + ux * 0.26, p0[1] + uy * 0.26)
                    q1 = (p1[0] - ux * 0.26, p1[1] - uy * 0.26)
                    _add_strut_3d_ft(q0, z_brace_lo, q1, z_brace_hi, 0.13, 0.18, form_brace)
                    _add_strut_3d_ft(q0, z_brace_hi, q1, z_brace_lo, 0.13, 0.18, form_brace)

            # Radial horizontal tie ledgers & diagonal stiffening frames to next concentric ring
            if ri + 1 < len(rings_pts):
                next_row = rings_pts[ri + 1]
                for ai, p0 in row.items():
                    if ai not in next_row:
                        continue
                    p1 = next_row[ai]
                    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
                    rspan = math.hypot(dx, dy)
                    if rspan < 0.8 or rspan > 13.5:
                        continue
                    ang = math.degrees(math.atan2(dy, dx))
                    ux, uy = dx / rspan, dy / rspan
                    add_oriented_box_ft(mf, _mid2(p0, p1), max(0.3, rspan - 0.42), 0.24, ang, z_upper_tie, z_upper_tie + 0.15, form_brace)
                    add_oriented_box_ft(mf, _mid2(p0, p1), max(0.3, rspan - 0.42), 0.16, ang, z_mid - 0.07, z_mid + 0.07, form_brace)
                    if ai % 3 == 0 and z_brace_hi > z_brace_lo + 0.4:
                        q0 = (p0[0] + ux * 0.26, p0[1] + uy * 0.26)
                        q1 = (p1[0] - ux * 0.26, p1[1] - uy * 0.26)
                        _add_strut_3d_ft(q0, z_brace_lo, q1, z_brace_hi, 0.13, 0.18, form_brace)
                        _add_strut_3d_ft(q0, z_brace_hi, q1, z_brace_lo, 0.13, 0.18, form_brace)

        # 3., 4. & 5. Open Wooden Beam Boxes, Individual ~4'x8' Deck Sheets & Full Rebar System
        for b_i in range(4):
            ma, mb = mid_nodes_ft[b_i], mid_nodes_ft[b_i + 1]
            oa, ob = out_nodes_ft[b_i], out_nodes_ft[b_i + 1]
            ia, ib = in_nodes[b_i], in_nodes[b_i + 1]

            # Mid-span tangential girder (`G2.1-G2.4` / `G3.1-G3.4`) box & heavy rebar cage
            z_g_bot = z_slab_bot - m_ft(2.0)
            _add_beam_box_ft(ma, mb, 1.35, z_g_bot, z_slab_bot)
            _add_beam_rebar_cage_ft(
                ma, mb, 1.35, z_g_bot, z_slab_top,
                n_bot=4, n_top=3, bar_ft=0.078, stirrup_spacing_ft=2.4, add_web_bars=True,
            )

            # Outer perimeter spandrel (`G2.5-G2.8` / `G3.5-G3.8`) box, outer screed & rebar cage
            z_sp_bot = z_slab_bot - m_ft(1.8)
            _add_beam_box_ft(oa, ob, 1.00, z_sp_bot, z_slab_bot)
            _add_segmented_box_strip_ft(
                oa, ob, 0.08, -0.56, z_slab_bot + 0.004, z_slab_top + 0.045, form_box,
            )
            _add_beam_rebar_cage_ft(
                oa, ob, 1.00, z_sp_bot, z_slab_top,
                n_bot=3, n_top=2, bar_ft=0.068, stirrup_spacing_ft=3.0,
            )

            # Radial beams (`BM 2.x` / `BM 3.x`) boxes & rebar cages
            z_rb_bot = z_slab_bot - m_ft(1.45)
            fracs = (0.0, 1.0 / 3.0, 2.0 / 3.0, 1.0) if b_i == 3 else (0.0, 1.0 / 3.0, 2.0 / 3.0)
            for u_b in fracs:
                p_in = _lerp2(ia, ib, u_b)
                p_in_arc = _project_r_wp3a(p_in, 44.42 if is_l3 else 32.5)
                p_in_reb = _project_r_wp3a(p_in, 43.85 if is_l3 else 33.2)
                p_mid = _lerp2(ma, mb, u_b)
                p_out = _lerp2(oa, ob, u_b)

                _add_beam_box_ft(
                    p_in_arc, p_mid, 0.95, z_rb_bot, z_slab_bot, trim0_ft=0.04, trim1_ft=0.79,
                )
                _add_beam_box_ft(
                    p_mid, p_out, 0.95, z_rb_bot, z_slab_bot, trim0_ft=0.79, trim1_ft=0.62,
                )
                _add_beam_rebar_cage_ft(
                    p_in_reb, p_mid, 0.95, z_rb_bot, z_slab_top,
                    n_bot=3, n_top=2, bar_ft=0.065, stirrup_spacing_ft=2.9,
                )
                _add_beam_rebar_cage_ft(
                    p_mid, p_out, 0.95, z_rb_bot, z_slab_top,
                    n_bot=3, n_top=2, bar_ft=0.065, stirrup_spacing_ft=2.9,
                )

            # Edge screed forms along far West (`b_i=0, u=0`) & far East (`b_i=3, u=1`) fan edges
            if b_i == 0:
                _add_segmented_box_strip_ft(
                    _project_r_wp3a(ia, 44.42 if is_l3 else 32.5), ma, 0.08, +0.62,
                    z_slab_bot, z_slab_top + 0.045, form_box,
                )
                _add_segmented_box_strip_ft(
                    ma, oa, 0.08, +0.62, z_slab_bot, z_slab_top + 0.045, form_box,
                )
            elif b_i == 3:
                _add_segmented_box_strip_ft(
                    _project_r_wp3a(ib, 44.42 if is_l3 else 32.5), mb, 0.08, -0.62,
                    z_slab_bot, z_slab_top + 0.045, form_box,
                )
                _add_segmented_box_strip_ft(
                    mb, ob, 0.08, -0.62, z_slab_bot, z_slab_top + 0.045, form_box,
                )

            # Sub-bay discrete ~5'x8' plywood bay soffit sheets (96 sheets per level!)
            for s_i in range(3):
                u0, u1 = s_i / 3.0, (s_i + 1) / 3.0
                r_inner = 44.44 if is_l3 else 32.5
                q_in0 = _project_r_wp3a(_lerp2(ia, ib, u0), r_inner)
                q_in1 = _project_r_wp3a(_lerp2(ia, ib, u1), r_inner)
                q_mid0, q_mid1 = _lerp2(ma, mb, u0), _lerp2(ma, mb, u1)
                q_out0, q_out1 = _lerp2(oa, ob, u0), _lerp2(oa, ob, u1)

                inner_deck = _inset_quad_ft(
                    (q_in0, q_mid0, q_mid1, q_in1),
                    (0.58, 0.78, 0.58, 0.06 if is_l3 else 0.35),
                )
                _add_subdivided_deck_sheets_ft(
                    inner_deck, z_slab_bot - 0.055, z_slab_bot - 0.008, nu=2, nv=2, gap_ft=0.045,
                )
                outer_deck = _inset_quad_ft(
                    (q_mid0, q_out0, q_out1, q_mid1),
                    (0.58, 0.60, 0.58, 0.78),
                )
                _add_subdivided_deck_sheets_ft(
                    outer_deck, z_slab_bot - 0.055, z_slab_bot - 0.008, nu=2, nv=2, gap_ft=0.045,
                )

                # Continuous radial & negative-moment slab bars tying beams/girders into floor slab
                z_rad_lo = z_slab_bot + 0.126
                z_rad_hi = z_slab_bot + 0.146
                for kr in (1, 2, 3):
                    uk = u0 + (u1 - u0) * (kr / 4.0)
                    r_a = _project_r_wp3a(_lerp2(ia, ib, uk), 43.85 if is_l3 else 32.7)
                    r_b = _lerp2(oa, ob, uk)
                    # Trim 0.20 ft inside outer spandrel cover
                    rdx, rdy = r_b[0] - r_a[0], r_b[1] - r_a[1]
                    rlen = math.hypot(rdx, rdy)
                    if rlen > 1.0:
                        rang = math.degrees(math.atan2(rdy, rdx))
                        r_end = (r_b[0] - (rdx / rlen) * 0.20, r_b[1] - (rdy / rlen) * 0.20)
                        add_oriented_box_ft(
                            mf, _mid2(r_a, r_end), rlen - 0.20, 0.052, rang,
                            z_rad_lo, z_rad_hi, rebar_mat,
                        )

            # Continuous tangential floor slab bars bridging across all radial beam troughs & sub-bays
            z_tan_mid = z_slab_bot + 0.092
            z_tan_lo = z_slab_bot + 0.082
            z_tan_hi = z_slab_bot + 0.102
            for v_frac in (0.10, 0.23, 0.36, 0.50, 0.64, 0.77, 0.90):
                # Follow curved inner arc along sub-bay joints so bars never cross into L3 circular well
                pts_t_i = []
                for uk_t in (0.02, 1.0 / 3.0, 2.0 / 3.0, 0.98):
                    p_start_t = _project_r_wp3a(_lerp2(ia, ib, uk_t), 44.35 if is_l3 else 32.7)
                    p_end_t = _lerp2(ma, mb, uk_t)
                    pts_t_i.append((*xy_m(_lerp2(p_start_t, p_end_t, v_frac)), z_tan_mid))
                add_polytube_m(mf, pts_t_i, m_ft(0.028), rebar_mat, sides=4)
                # Outer bay continuous bar
                ta_o = _lerp2(ma, oa, v_frac)
                tb_o = _lerp2(mb, ob, v_frac)
                dx_o, dy_o = tb_o[0] - ta_o[0], tb_o[1] - ta_o[1]
                olen = math.hypot(dx_o, dy_o)
                if olen > 0.6:
                    add_oriented_box_ft(
                        mf, _mid2(ta_o, tb_o), olen - 0.16, 0.052, math.degrees(math.atan2(dy_o, dx_o)),
                        z_tan_lo, z_tan_hi, rebar_mat,
                    )

        # Level 3 curved R=44' Well Ring Girder wooden box + curved steel rebar cage & U-stirrups
        if is_l3:
            z_rg_bot = z_slab_bot - m_ft(1.40)
            n_arc = 12
            d_ang = (160.0 - 40.0) / n_arc
            for ai in range(n_arc):
                ad0 = 40.0 + ai * d_ang + 0.18
                ad1 = 40.0 + (ai + 1) * d_ang - 0.18
                # Bottom ring trough plank
                add_arc_band_ft(mf, G.WP3A, 43.12, 44.38, ad0, ad1, z_rg_bot - 0.055, z_rg_bot - 0.008, form_box, steps=3)
                # Inner well-side vertical cheek + slab edge screed
                add_arc_band_ft(mf, G.WP3A, 43.05, 43.13, ad0, ad1, z_rg_bot + 0.004, z_slab_top + 0.045, form_box, steps=3)
                # Outer room-side vertical cheek
                add_arc_band_ft(mf, G.WP3A, 44.32, 44.40, ad0, ad1, z_rg_bot + 0.004, z_slab_bot - 0.012, form_box, steps=3)

            # Curved ring girder longitudinal bars (3 bottom + 2 top slab zone) + radial shear U-stirrups
            z_rb0 = z_rg_bot + 0.070
            z_rt0 = z_slab_top - 0.058
            bar_m_rg = m_ft(0.068)
            for rb_r in (43.40, 43.75, 44.10):
                pts_r = [(*xy_m(polar_pt(G.WP3A, rb_r, 41.0 + k * (118.0 / 24.0))), z_rb0) for k in range(25)]
                add_polytube_m(mf, pts_r, bar_m_rg * 0.55, rebar_mat, sides=4)
            for rt_r in (43.45, 44.05):
                pts_t = [(*xy_m(polar_pt(G.WP3A, rt_r, 41.0 + k * (118.0 / 24.0))), z_rt0) for k in range(25)]
                add_polytube_m(mf, pts_t, bar_m_rg * 0.55, rebar_mat, sides=4)
            n_rg_stir = 18
            for sk in range(n_rg_stir):
                s_ang = 41.5 + sk * (117.0 / (n_rg_stir - 1))
                p_in_s = polar_pt(G.WP3A, 43.34, s_ang)
                p_out_s = polar_pt(G.WP3A, 44.16, s_ang)
                pm_s = _mid2(p_in_s, p_out_s)
                sw_ft = 0.052
                add_oriented_box_ft(mf, pm_s, 0.84, sw_ft, s_ang, z_rt0 + 0.004, z_rt0 + 0.036, rebar_mat)
                add_oriented_box_ft(mf, p_in_s, sw_ft, sw_ft, s_ang, z_rb0, z_rt0, rebar_mat)
                add_oriented_box_ft(mf, p_out_s, sw_ft, sw_ft, s_ang, z_rb0, z_rt0, rebar_mat)

    # Level 2 Shored Carpentry Formwork & Monolithic Rebar (z_l1 .. z_l2)
    _build_level_formwork(
        z_floor=z_l1,
        z_slab_top=z_l2,
        z_slab_bot=z_l2 - 0.30,
        in_nodes=in_nodes_l2_ft,
        r_rings=(37.5, 48.0, 58.5, 69.0),
        poly_clip=l1_poly_ft,
        is_l3=False,
    )

    # Level 3 Shored Carpentry Formwork & Monolithic Rebar (z_l2 .. z_l3)
    _build_level_formwork(
        z_floor=z_l2,
        z_slab_top=z_l3,
        z_slab_bot=z_l3 - 0.28,
        in_nodes=in_nodes_l3_ft,
        r_rings=(43.75, 51.5, 60.5, 69.5, 76.0),
        poly_clip=l2_poly_ft,
        is_l3=True,
    )

    return grp_l1, grp_l2

