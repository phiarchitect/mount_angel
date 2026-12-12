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

    # 5-Sided Interior Reinforced-Concrete Retaining Wall along Well Columns
    pent = get_l1_inner_pentagon_ft()
    add_wall_strip_ft(m1, pent, 1.25, z_l1, z_l2 - 0.28, conc_mat)
    # South retaining wall closing Level 1 core along Grid 6
    add_wall_strip_ft(
        m1,
        [(-69.5, 10.2), G.WELL_COLS_FT["Well_W_South"], (10.8, 0.5), G.WELL_COLS_FT["Well_4_ENE"], (44.5, 25.0)],
        1.20,
        z_l1,
        z_l2 - 0.28,
        conc_mat,
    )

    # Belled Drilled Concrete Caissons (`33-s2`, `37-s6` Detail C/S6) & Radial Grade Beams under North Fan
    caisson_mat = as_concrete(MATERIALS["concrete_dark"])
    z_l1_bot = z_l1 - 0.38
    z_shaft_bot = z_l1_bot - m_ft(8.0)
    z_bell_bot = z_l1_bot - m_ft(10.5)
    caisson_pts = [*G.PAIRED_COLS_FT.values(), *G.WELL_COLS_FT.values()]
    for hp_u in get_h_pier_polygons_ft(level=1):
        cx_h = sum(p[0] for p in hp_u) / len(hp_u)
        cy_h = sum(p[1] for p in hp_u) / len(hp_u)
        caisson_pts.append((cx_h, cy_h))
    for cpt in caisson_pts:
        add_cylinder_ft(m1, cpt, 1.0, z_shaft_bot, z_l1_bot, caisson_mat, sides=12)
        add_frustum_ft(
            m1,
            cpt,
            r0_ft=2.0,
            r1_ft=1.0,
            z0_m=z_bell_bot,
            z1_m=z_shaft_bot,
            attrs=caisson_mat,
            sides=12,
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

    # South Retaining Wall of Level 2 along Grid 4 & West Bindery
    add_wall_strip_ft(
        m2,
        [
            (G.X_AUD_E, G.GRID_Y["5"]),
            (G.X_AUD_E, G.GRID_Y["4"]),
            (G.X_SOUTH_STEP, G.GRID_Y["4"]),
            (G.X_SOUTH_STEP, G.GRID_Y["3"]),
            (G.X_WEST_WING, G.GRID_Y["3"]),
            (G.X_WEST_WING, G.GRID_Y["6"]),
        ],
        1.10,
        z_l2,
        z_l3 - 0.25,
        conc_mat,
    )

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

    # Cast-in-Place Radial Concrete Floor Girders `G2.1–G2.9` (`34-s3`, `150 psf`) & `G3.1–G3.12` (`35-s4`)
    for ray_deg_f, r_end_f in ((G.RAY_B_DEG, 81.5), (G.RAY_C_DEG, 83.5), (G.RAY_D_DEG, 90.0)):
        p_f0 = polar_pt(G.WP3, 30.0, ray_deg_f)
        p_f1 = polar_pt(G.WP3, r_end_f, ray_deg_f)
        f_len = math.hypot(p_f1[0] - p_f0[0], p_f1[1] - p_f0[1])
        f_mid = (0.5 * (p_f0[0] + p_f1[0]), 0.5 * (p_f0[1] + p_f1[1]))
        # Level 2 concrete girders below L2 slab (`z_l2 - 0.30`)
        add_oriented_box_ft(m2, f_mid, f_len, 1.17, ray_deg_f, z_l2 - 0.30 - m_ft(1.8), z_l2 - 0.30, conc_mat)
        # Level 3 radial concrete girders below L3 deck (`z_l3 - 0.28`, outside Reading Well `R >= 44 ft`)
        p_l3_0 = polar_pt(G.WP3, 44.0, ray_deg_f)
        l3_len = math.hypot(p_f1[0] - p_l3_0[0], p_f1[1] - p_l3_0[1])
        l3_mid = (0.5 * (p_l3_0[0] + p_f1[0]), 0.5 * (p_l3_0[1] + p_f1[1]))
        add_oriented_box_ft(m2, l3_mid, l3_len, 1.17, ray_deg_f, z_l3 - 0.28 - m_ft(1.8), z_l3 - 0.28, conc_mat)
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

    return grp_l1, grp_l2

