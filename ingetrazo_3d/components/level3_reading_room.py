"""
Layer 4: Level 3 Main Fan Reading Room, Mezzanine Counter, Control Desk & Stacks (``4_Level_3_Reading_Room``).

Constructs Aalto's iconic main reading room at Z = 0.00 m reconciled against archival drawings
(``05-a5``, ``16-a16``, ``24-a24``, ``27-a26``, ``30-f2``) and November 20, 2026 site photographs:

- C-shaped asymmetric fan deck framing the open double-height Reading Well
- Lobby 317 dark-brown quarry tile floor & extended Entry Area 318 upper landing (``+1'-4"``)
  stepping down 3 carpeted risers (``Y = -12.8..-8.8 ft``) into the polycentric Control Counter
- Control Area semicircular peninsula (R = 22.0 ft) with open 3-rail dark-bronze tubular
  guardrail + polycentric asymmetric smooth-birch Control Counter (``27-a26``, ``CD-04..14``)
  with stepped South Nose, matte-black linoleum top, raised dark-bronze handrail on J-brackets,
  Book Return chute, and NE Dutch Door
- West Entry white-brick wall pierced by Aalto's 7-fin birch louver aperture (``24-a24`` Det. 41),
  rounded plaster pier & low vertical-birch patron barrier fence + East throat curved wood-batten wall
- Continuous curved white plaster parapet + raised birch curb + cantilevered matte-black
  linoleum workbench (R = 44.1..46.6 ft) on white steel wall T-brackets, mushroom lamps & Artek 60 stools
- 20 radiating double-faced modular steel bookstack ranges (``30-f2``, ``ST-02..04``, ``obs_04``)
  with 7 olive-grey steel shelf tiers & 13-batten OPEN birch end-screens on both ends,
  plus single-sided modular steel wall units along East Diagonal (Ray E)
- 20 perimeter study carrel alcoves, Periodical Lounge, 9-bay glazed Circ. Librarian &
    Periodical Lounge partition terminating into a solid white plaster East wall with Fire Hose
    Cabinet screen and wall bookcase, and serpentine Public Catalogue wall with card-catalog islands
"""

from __future__ import annotations

import math

from phiarchitect.mountangel.vectors import (
    AaltoGeometry,
    arc_pts,
    get_carrel_alcoves_ft,
    get_h_pier_polygons_ft,
    get_north_perimeter_with_pockets_ft,
    polar_pt,
)

from .aalto_bookcases import add_aalto_bookcase_ft
from .primitives import (
    MATERIALS,
    _clean_ring_2d,
    add_aalto_linear_parapet_lamp,
    add_aalto_parapet_lamp,
    add_arc_band_ft,
    add_artek_chair_69,
    add_artek_stool_60,
    add_counter_wall_bracket,
    add_cylinder_ft,
    add_extruded_polygon_ft,
    add_extruded_polygon_with_holes_ft,
    add_oriented_box_ft,
    add_quad,
    add_stepped_stair_ft,
    add_tubular_arc_railing_ft,
    add_wall_strip_ft,
    as_concrete,
    create_scene_group,
    m_ft,
    offset_polyline_right_ft,
    xy_m,
)


def _add_sloped_bottom_wall_ft(
    mesh,
    p_in_a: tuple[float, float],
    p_out_a: tuple[float, float],
    p_out_b: tuple[float, float],
    p_in_b: tuple[float, float],
    z_top_m: float,
    z_bot_in_m: float,
    z_bot_out_m: float,
    attrs: dict,
):
    """Build a 100% closed 2-manifold 6-face wall wedge with horizontal top `z_top_m` and sloped bottom."""
    pts_raw = [xy_m(p_in_a), xy_m(p_out_a), xy_m(p_out_b), xy_m(p_in_b)]
    area = 0.0
    for i in range(4):
        x0, y0 = pts_raw[i]
        x1, y1 = pts_raw[(i + 1) % 4]
        area += x0 * y1 - x1 * y0
    if area < 0.0:
        # Swap a <-> b so ring is strictly CCW while preserving in=(0,3) and out=(1,2)
        pts = [pts_raw[3], pts_raw[2], pts_raw[1], pts_raw[0]]
    else:
        pts = pts_raw

    zb = [z_bot_in_m, z_bot_out_m, z_bot_out_m, z_bot_in_m]
    add_quad(mesh, (*pts[0], z_top_m), (*pts[1], z_top_m), (*pts[2], z_top_m), (*pts[3], z_top_m), attrs)
    add_quad(mesh, (*pts[0], zb[0]), (*pts[3], zb[3]), (*pts[2], zb[2]), (*pts[1], zb[1]), attrs)
    for k in range(4):
        kn = (k + 1) % 4
        add_quad(
            mesh,
            (*pts[k], zb[k]),
            (*pts[kn], zb[kn]),
            (*pts[kn], z_top_m),
            (*pts[k], z_top_m),
            attrs,
        )


def _add_l3_stair_bookcase(
    mesh,
    deg: float,
    room_sign: float,
    z_l3: float,
    z_gal: float,
):
    """
    Build Alvar Aalto's counter-height stairwell bookcase & white-plaster stair parapet along
    the radial edge where the Mezzanine stairs descend from Level 3 (`0'-0"`) to the Mezzanine (`-4'-6"`)
    (`mezzaninewithdictionaryweb2`, `Angel-090508`, `Sheet 22-a22 Section B`, `Sheet 30-f2`):
      - Stairwell-facing side: smooth white-plaster parapet + sloped stair-cheek wall + continuous birch cap
      - Level 3 top-floor side: counter-height birch bookcase (`+3'-1"` flat birch counter top replacing open guardrail)
      - 4 custom parapet-mounted white angled-arm mushroom reading lamps illuminating the bookcase counter.
    """
    G = AaltoGeometry
    rad = math.radians(deg)
    urx, ury = math.cos(rad), math.sin(rad)
    # Unit vector pointing perpendicular to the radial stairwell edge INTO the Level 3 room
    tx, ty = room_sign * (-ury), room_sign * urx
    arm_dir_deg = deg + room_sign * 90.0
    cx, cy = G.WP3A

    def rpt(r_ft: float, t_ft: float) -> tuple[float, float]:
        return (cx + r_ft * urx + t_ft * tx, cy + r_ft * ury + t_ft * ty)

    r_in = G.R_GALLERY_RAIL          # 22'-0" (meets curved Control Peninsula bronze guardrail)
    r_out = G.R_MEZZ_OPENING + 0.30  # 44'-3.6" (meets outer curved Level 3 workbench parapet)

    # 1. Stairwell-facing structural concrete guardrail backing wall (z = -0.28 .. +0.89 m)
    plaster_conc = as_concrete(MATERIALS["white_plaster"])
    wall_quad = _clean_ring_2d([rpt(r_in, -0.10), rpt(r_out, -0.10), rpt(r_out, 0.32), rpt(r_in, 0.32)], ccw=True)
    add_extruded_polygon_ft(mesh, wall_quad, z_l3 - 0.28, z_l3 + 0.89, plaster_conc)

    # Structural spandrel fascia over 3-shelf Mezzanine end bookcase (z = -0.38 .. -0.285 m) + sloped stair-cheek infill
    spandrel_quad = _clean_ring_2d([rpt(r_in, -0.10), rpt(32.25, -0.10), rpt(32.25, 0.30), rpt(r_in, 0.30)], ccw=True)
    add_extruded_polygon_ft(mesh, spandrel_quad, z_l3 - 0.38, z_l3 - 0.285, plaster_conc)
    _add_sloped_bottom_wall_ft(
        mesh,
        rpt(32.30, -0.10),
        rpt(G.R_MEZZ_OPENING, -0.10),
        rpt(G.R_MEZZ_OPENING, 0.30),
        rpt(32.30, 0.30),
        z_top_m=z_l3 - 0.285,
        z_bot_in_m=z_gal - 0.305,
        z_bot_out_m=z_l3 - 0.34,
        attrs=plaster_conc,
    )

    # Continuous raised Birch Curb / Rail Cap matching the curved Level 3 workbench parapet (+0.895 .. +0.99 m)
    cap_quad = _clean_ring_2d([rpt(r_in - 0.15, -0.15), rpt(r_out, -0.15), rpt(r_out, 0.36), rpt(r_in - 0.15, 0.36)], ccw=True)
    add_extruded_polygon_ft(mesh, cap_quad, z_l3 + 0.895, z_l3 + 0.99, MATERIALS["birch_wood"])

    # 2. Counter-Height Birch Bookcase facing Level 3 using add_aalto_bookcase_ft (3 open shelves)
    depth_ft = 1.20
    length_ft = r_out - r_in - 0.20
    r_mid = 0.5 * (r_in + 0.10 + r_out - 0.10)
    t_mid = 0.33 + 0.5 * depth_ft
    c_bookcase = rpt(r_mid, t_mid)
    ang_bc = (deg + 180.0) % 360.0 if room_sign < 0.0 else deg

    add_aalto_bookcase_ft(
        mesh,
        center_ft=c_bookcase,
        length_ft=length_ft,
        depth_ft=depth_ft,
        angle_deg=ang_bc,
        z_floor_m=z_l3,
        height_m=0.935,
        double_sided=False,
        n_shelf_tiers=3,
        canopy_style="counter",
        end_slats="none",
        populate_books=True,
        seed=int(deg * 10),
    )

    # 3. 4 Parapet-Mounted Angled-Arm White Mushroom Lamps along the stairwell bookcase cap (`mezzaninewithdictionaryweb2`)
    for r_lamp in (25.4, 30.7, 36.0, 41.3):
        add_aalto_linear_parapet_lamp(mesh, rpt(r_lamp, -0.10), arm_dir_deg=arm_dir_deg, z_floor_m=z_l3)


def _add_wall_mounted_bookcase_ft(
    mesh,
    z_floor_m: float,
    height_m: float = 2.08,
):
    """Single-faced modular steel wall bookcases (`10" x 3'-0"`) along East Diagonal (`Sheet 30-f2`)."""
    G = AaltoGeometry
    rad_e = math.radians(G.RAY_E_DEG)
    uxe, uye = math.cos(rad_e), math.sin(rad_e)
    nxe, nye = -uye, uxe
    depth_ft = 1.05
    # Inset 1.15 ft from wall line so single-sided units clear interior brick cleanly
    d_mid = 1.15
    # Two clear runs flanking SE Stair #2 (south segment: 4 x 3'-0", north segment: 6 x 3'-0")
    for seg_idx, (s_start, s_end) in enumerate(((1.50, 13.50), (35.80, 53.80))):
        length_ft = s_end - s_start
        s_mid = 0.5 * (s_start + s_end)
        c_x = G.PT_LOUNGE_JUNC[0] + s_mid * uxe + d_mid * nxe
        c_y = G.PT_LOUNGE_JUNC[1] + s_mid * uye + d_mid * nye
        add_aalto_bookcase_ft(
            mesh,
            center_ft=(c_x, c_y),
            length_ft=length_ft,
            depth_ft=depth_ft,
            angle_deg=G.RAY_E_DEG,
            z_floor_m=z_floor_m,
            height_m=height_m,
            double_sided=False,
            n_shelf_tiers=7,
            construction="steel_modular",
            end_slats="both",
            has_light_bar=True,
            populate_books=True,
            seed=42 + seg_idx * 100,
        )


def _add_l3_workbench_segment(
    mesh,
    deg0: float,
    deg1: float,
    z_l3: float,
    lamp_degs: list[float],
    steps: int,
):
    """
    Build the Level 3 well parapet and Aalto's FLOATING curved reading desk mounted on pipes
    (`Sheet 22-a22 Det. 3: TYP. COUNTER DET.`, `IMG_5145`, `RF-07`):
      - Structural concrete/plaster parapet wall stops at `2'-0 1/2"` (`+0.63 m`) with a crisp birch cap
      - Curved matte-black linoleum & birch reading desk FLOATS `6.5 cm` clear above the parapet cap
        (`+0.72 .. +0.76 m`) on white-painted tubular steel pipe brackets (`add_counter_wall_bracket`)
      - Raised curved birch lamp/guard fascia plank (`+0.74 .. +0.97 m`) floats along the well edge
        on vertical steel pipe standoffs, carrying Aalto's parapet-mounted mushroom lamps.
    """
    G = AaltoGeometry
    r_well_face = G.R_MEZZ_OPENING - 0.35   # 43.45 ft (well-facing plaster face)
    r_room_face = G.R_MEZZ_OPENING + 0.30   # 44.10 ft (reading-room-facing plaster face)
    birch_furn = {**MATERIALS["birch_wood"], "furniture": True}
    lino_furn = {**MATERIALS["black_linoleum"], "furniture": True}

    # 1. Lowered structural concrete well parapet (`2'-0 1/2"` = +0.63 m) + birch baseboard + birch wall cap
    add_arc_band_ft(mesh, G.WP3A, r_well_face, r_room_face, deg0, deg1, z_l3 - 0.28, z_l3 + 0.63, as_concrete(MATERIALS["white_plaster"]), steps=steps)
    add_arc_band_ft(mesh, G.WP3A, r_room_face - 0.02, r_room_face + 0.09, deg0, deg1, z_l3, z_l3 + 0.09, birch_furn, steps=steps)
    add_arc_band_ft(mesh, G.WP3A, r_well_face - 0.04, r_room_face + 0.04, deg0, deg1, z_l3 + 0.63, z_l3 + 0.655, birch_furn, steps=steps)

    # 2. FLOATING Curved Reading Desk Plane (`+0.72 .. +0.76 m`, open shadow/air gap above parapet cap!)
    add_arc_band_ft(mesh, G.WP3A, r_well_face + 0.08, G.R_MEZZ_DESK + 0.18, deg0 + 0.15, deg1 - 0.15, z_l3 + 0.72, z_l3 + 0.755, birch_furn, steps=steps)
    add_arc_band_ft(mesh, G.WP3A, r_well_face + 0.14, G.R_MEZZ_DESK + 0.06, deg0 + 0.25, deg1 - 0.25, z_l3 + 0.755, z_l3 + 0.768, lino_furn, steps=steps)

    # 3. Floating curved birch outer book-stop / lamp guard plank along the well edge (`+0.74 .. +0.97 m`)
    add_arc_band_ft(mesh, G.WP3A, r_well_face - 0.06, r_well_face + 0.12, deg0 + 0.10, deg1 - 0.10, z_l3 + 0.74, z_l3 + 0.97, birch_furn, steps=steps)

    # 4. Custom parapet-mounted angled-arm white mushroom lamps + tubular pipe brackets + Artek 60 stools
    for idx, l_deg in enumerate(lamp_degs):
        add_aalto_parapet_lamp(mesh, G.WP3A, r_well_face_ft=r_well_face, deg=l_deg, z_floor_m=z_l3, inward_sign=1)
        stool_pt = polar_pt(G.WP3A, G.R_MEZZ_DESK + 1.05, l_deg)
        add_artek_stool_60(mesh, stool_pt, z_l3, rot_deg=l_deg + (15.0 if idx % 2 == 0 else -12.0))

    if len(lamp_degs) >= 2:
        step_d = lamp_degs[1] - lamp_degs[0]
        for k in range(len(lamp_degs) + 1):
            b_deg = max(deg0 + 0.8, min(deg1 - 0.8, lamp_degs[0] - 0.5 * step_d + k * step_d))
            add_counter_wall_bracket(mesh, G.WP3A, r_room_face, b_deg, z_l3, seat_sign=1)
    elif len(lamp_degs) == 1:
        add_counter_wall_bracket(mesh, G.WP3A, r_room_face, lamp_degs[0], z_l3, seat_sign=1)


def build_level3_reading_room(scene):
    grp = create_scene_group(scene, "4_Level_3_Reading_Room")
    mesh = grp.mesh
    G = AaltoGeometry
    z_l3 = m_ft(G.Z_L3_FT)              #  0.00 m (0'-0" / EL. +128'-6")
    z_gal = m_ft(G.Z_REF_GALLERY_FT)    # -1.63 m (-5'-4" / EL. +123'-2" Mezzanine)
    z_lobby = m_ft(G.Z_LOBBY_FT)        # +0.41 m (+1'-4" / EL. +129'-10" Lobby)
    z_s_ceil = m_ft(G.Z_SOUTH_CEIL_FT)  # +3.19 m (+10'-5 1/2" South Wing Ceiling)
    z_fan_ceil = m_ft(G.Z_FAN_CEIL_FT)  # +3.45 m (+11'-4" Flat Reading Room Ceiling)
    z_wall_top = z_s_ceil - 0.01        # +3.18 m (cleanly flush under South roof slab)
    z_fan_wall_top = z_fan_ceil - 0.005 # +3.45 m (flush under flat Reading Room ceiling)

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

    birch_furn = {**MATERIALS["birch_wood"], "furniture": True}
    lino_furn = {**MATERIALS["black_linoleum"], "furniture": True}
    brass_furn = {**MATERIALS["brass"], "furniture": True}
    plaster_mat = MATERIALS["white_plaster"]
    plaster_conc = as_concrete(MATERIALS["white_plaster"])
    conc_mat = as_concrete(MATERIALS["concrete"])
    glass_mat = MATERIALS["glass_clear"]

    # 1. Unified Watertight Level 3 Floorplate (`0'-0"`) pierced by the Annular-Sector Reading Well
    #    Entry Area 318 upper landing (`+1'-4"`) projects north to Y = -12.8 ft between X = -17.5..+18.5
    #    so the 3 carpeted entry steps descend right at the Control Counter nose (`27-a26`, `CD-01/11..14`).
    y_step_top = -12.80
    deg_well_e, deg_well_w = 41.8, 161.5
    ext_l3_chain = offset_polyline_right_ft(
        [(x_elev, y_g6), G.PT_A_INNER_JUNC, *get_north_perimeter_with_pockets_ft(level=3), G.PT_LOUNGE_JUNC, (x_lng_e, y_g5)],
        0.52,
    )
    x_elev_in = x_elev + 0.52
    l3_outer_poly = [
        *ext_l3_chain[1:-1],
        (x_lng_e - 0.52, y_g5),     # Periodical Lounge SE corner (inset inside East brick wall)
        (18.5, y_g5),
        (18.5, y_step_top),         # Steps cleanly around Entry Area 318 upper landing
        (-17.5, y_step_top),
        (-17.5, y_g4),              # Public Catalogue 320 stays at Level 3 (0'-0") back to Grid 4
        (x_elev_in, y_g4),
        (x_elev_in, y_g6),
    ]
    well_hole_poly = [
        *arc_pts(G.WP3A, G.R_MEZZ_OPENING, deg_well_e, deg_well_w, 48),
        *reversed(arc_pts(G.WP3A, G.R_GALLERY_RAIL, deg_well_e, deg_well_w, 32)),
    ]
    add_extruded_polygon_with_holes_ft(
        mesh,
        l3_outer_poly,
        [well_hole_poly],
        z_l3 - 0.28,
        z_l3,
        as_concrete(MATERIALS["floor_oatmeal"]),
        conc_mat,
        plaster_conc,
        plaster_conc,
    )

    # Control Peninsula 4" Structural Soffit Lip (`Sheet 13-a13 Detail 9`): drops from -0.28 to -0.38 m
    # right over the top of the 3-shelf curved Mezzanine Reference Bookwall (`top = -0.386 m`)!
    add_arc_band_ft(
        mesh,
        G.WP3A,
        G.R_GALLERY_RAIL - 0.35,
        G.R_GALLERY_RAIL + 0.02,
        deg_well_e,
        deg_well_w,
        z_l3 - 0.38,
        z_l3 - 0.28,
        plaster_conc,
        steps=36,
    )

    # 2. Upper South Entrance Lobby, Entry Landing & West Cataloging Floorplate (Z = +0.41 m / +1'-4" / EL. +129'-10")
    #    South facade terminates flush at Grid 2 (`Y = y_g2`): Vestibule 316 sits INSIDE Lobby 317 (`05-a5`, `LV-01/02`).
    south_upper_poly = [
        (x_elev_in, y_g4),
        (-17.5, y_g4),
        (-17.5, y_step_top),        # Entry Area 318 upper landing projects to top of 3 steps (`Y = -12.8`)
        (18.5, y_step_top),
        (18.5, y_g5),
        (x_aud_e, y_g5),
        (x_aud_e, y_g1),
        (x_aud_sw, y_g1),
        (x_lob_e, y_g2 + 0.5),
        (x_step, y_g2 + 0.5),
        (x_step, y_g3),
        (x_w, y_g3),
        (x_w, y_g6),
        (x_elev_in, y_g6),
    ]
    add_extruded_polygon_ft(
        mesh,
        south_upper_poly,
        z_lobby - 0.32,
        z_lobby,
        as_concrete(MATERIALS["floor_lobby"]),
        conc_mat,
    )

    # Dark-brown quarry/clinker tile floor finish across Lobby 317 & Interior Vestibule 316 (`LV-01..09`)
    lobby_tile_poly = [
        (-34.2, y_g4 - 0.15),
        (17.9, y_g4 - 0.15),
        (17.3, y_g2 + 0.65),
        (-34.2, y_g2 + 0.65),
    ]
    add_extruded_polygon_ft(
        mesh,
        lobby_tile_poly,
        z_lobby + 0.002,
        z_lobby + 0.014,
        MATERIALS["floor_lobby_tile"],
    )

    # Oatmeal wool carpet finish across Entry Area 318 upper landing north of Grid 4 (`CD-01`, `CD-06`)
    entry_carpet_poly = [
        (-17.3, y_g4 + 0.20),
        (18.1, y_g4 + 0.20),
        (18.1, y_step_top),
        (-17.3, y_step_top),
    ]
    add_extruded_polygon_ft(
        mesh,
        entry_carpet_poly,
        z_lobby + 0.002,
        z_lobby + 0.012,
        MATERIALS["floor_oatmeal"],
    )

    # 0.50 ft Concrete riser apron spanning z_l3 .. z_lobby - 0.32 (+0.086 m) to seal floor step
    add_wall_strip_ft(
        mesh,
        [(x_elev_in, y_g4), (-17.5, y_g4), (-17.5, y_step_top), (18.5, y_step_top), (18.5, y_g5)],
        0.50,
        z_l3,
        z_lobby - 0.32,
        conc_mat,
    )

    # Three Carpeted Entry Steps descending 1'-4" (3 risers @ 1'-4" treads = 4'-0", Y = -12.8..-8.8 ft; `27-a26`, `CD-01/03/06/11..14`)
    add_stepped_stair_ft(
        mesh,
        (0.35, y_step_top),
        (0.35, y_step_top + 4.0),
        width_ft=35.2,
        z_top_m=z_lobby,
        z_bot_m=z_l3,
        n_steps=3,
        tread_attrs=MATERIALS["floor_oatmeal"],
        concrete_struct=True,
    )

    # Curved dark-bronze wall-mounted entry handrails flanking the 3 carpeted steps (`CD-01`, `CD-06`)
    bronze_rail = MATERIALS["railing_bronze"]
    for rx_wall, bracket_sign in ((-16.95, -1.0), (17.55, 1.0)):
        # Upper horizontal return on landing + sloped run over steps + lower return at Level 3
        add_oriented_box_ft(mesh, (rx_wall, y_step_top - 0.7), 1.4, 0.14, 90.0, z_lobby + 0.84, z_lobby + 0.90, bronze_rail)
        for s_k in range(8):
            t0 = s_k / 8.0
            t1 = (s_k + 1) / 8.0
            ym = y_step_top + 4.0 * 0.5 * (t0 + t1)
            zm = z_lobby * (1.0 - 0.5 * (t0 + t1)) + z_l3 * (0.5 * (t0 + t1)) + 0.86
            add_oriented_box_ft(mesh, (rx_wall, ym), 0.54, 0.14, 90.0, zm - 0.03, zm + 0.03, bronze_rail)
        add_oriented_box_ft(mesh, (rx_wall, y_step_top + 4.6), 1.2, 0.14, 90.0, z_l3 + 0.84, z_l3 + 0.90, bronze_rail)
        for by, bz in ((y_step_top - 0.9, z_lobby + 0.84), (y_step_top + 2.0, 0.5 * (z_lobby + z_l3) + 0.84), (y_step_top + 4.7, z_l3 + 0.84)):
            add_oriented_box_ft(mesh, (rx_wall + bracket_sign * 0.16, by), 0.30, 0.08, 0.0, bz - 0.06, bz, bronze_rail)

    # Aalto curved brass floor inlay strip at Entry Area (`CD-03`)
    add_arc_band_ft(
        mesh,
        (-1.0, -14.0),
        10.5,
        10.75,
        66.0,
        114.0,
        z_l3,
        z_l3 + 0.012,
        brass_furn,
        steps=16,
    )

    # 3. Iconic Level 3 Curved Parapet, Matte-Black Linoleum Workbench, Mushroom Lamps & Artek 60 Stools
    #    Sweeping continuously (`47.9°..155.4°`) between the East & West Mezzanine stair entries
    main_lamp_degs = [51.2 + i * (101.0 / 15.0) for i in range(16)]
    _add_l3_workbench_segment(mesh, 47.9, 155.4, z_l3, main_lamp_degs, steps=44)

    # 4. Counter-Height Birch Bookcases & Plaster Stair Parapets along East (`41.8°`) & West (`161.5°`) Mezzanine Stairs
    _add_l3_stair_bookcase(mesh, deg=deg_well_e, room_sign=-1.0, z_l3=z_l3, z_gal=z_gal)
    _add_l3_stair_bookcase(mesh, deg=deg_well_w, room_sign=+1.0, z_l3=z_l3, z_gal=z_gal)

    # 5. Open 3-Rail Dark-Bronze Tubular Guardrail around the Control Peninsula (`Angel-090508`, `13-a13` Det. 9)
    add_tubular_arc_railing_ft(
        mesh,
        G.WP3A,
        G.R_GALLERY_RAIL - 0.18,
        deg_well_e + 0.3,
        deg_well_w - 0.3,
        z_l3,
        post_step_deg=9.15,
    )

    # 6. Polycentric Smooth-Birch Circulation Control Counter (`27-a26`, `CD-04..06`, `CD-11..14`)
    #    - Main North/East Horseshoe Bulb (`3'-0"` = 0.915 m above L3): smooth birch veneer apron + black linoleum top
    #    - Elevated South-West / South Nose Return (`3'-8"` = 1.12 m above L3): steps +8" up across the 3 entry steps,
    #      topped with matte-black linoleum + raised 1-5/8" dark-bronze tubular handrail on curved J-brackets,
    #      plus recessed BOOK RETURN chute (`CD-11`) and NE Dutch Door (`27-a26` Det. 12).
    r_desk_in = 8.40
    r_desk_out = 11.20
    desk_deg_e, desk_deg_w = 5.0, 186.0
    # Main North Bulb: recessed black kick plinth, smooth natural birch cabinet, black linoleum top & staff work shelf
    add_arc_band_ft(mesh, G.WP_DESK, r_desk_in + 0.20, r_desk_out - 0.22, desk_deg_e, desk_deg_w, z_l3, z_l3 + 0.10, lino_furn, steps=36)
    add_arc_band_ft(mesh, G.WP_DESK, r_desk_in, r_desk_out, desk_deg_e, desk_deg_w, z_l3 + 0.10, z_l3 + 0.87, birch_furn, steps=36)
    add_arc_band_ft(mesh, G.WP_DESK, r_desk_in - 0.20, r_desk_out + 0.22, desk_deg_e, desk_deg_w, z_l3 + 0.87, z_l3 + 0.915, lino_furn, steps=36)
    add_arc_band_ft(mesh, G.WP_DESK, r_desk_in - 1.15, r_desk_in, desk_deg_e + 4.0, desk_deg_w - 4.0, z_l3 + 0.10, z_l3 + 0.72, birch_furn, steps=28)
    # Subtle vertical half-round birch veneer joint bead ribs (`27-a26` Det. 6)
    for b_deg in range(18, 180, 22):
        b_pt = polar_pt(G.WP_DESK, r_desk_out + 0.03, float(b_deg))
        add_cylinder_ft(mesh, b_pt, 0.04, z_l3 + 0.10, z_l3 + 0.87, birch_furn, sides=6)

    # Elevated South-West / South Nose Return built with exact compass arcs (`WP "X"`, Sheet `27-a26`)
    # Narrow ~9'-4" outer nose clears West & East carpeted entry passages (`CD-13`, `CD-10`).
    wp_x = (-3.20, -7.80)
    r_nose_in, r_nose_out = 2.35, 4.65
    r_nose_mid = 0.5 * (r_nose_in + r_nose_out)  # 3.50 ft -> ~9'-4" overall South Nose width
    nose_deg0, nose_deg1 = 180.0, 340.0

    # 1. West connecting cheek (Main Bulb West end -> South Nose West tangent)
    p_w0 = polar_pt(G.WP_DESK, 0.5 * (r_desk_in + r_desk_out), desk_deg_w)
    p_w1 = polar_pt(wp_x, r_nose_mid, nose_deg0)
    wdx, wdy = p_w1[0] - p_w0[0], p_w1[1] - p_w0[1]
    wlen = math.hypot(wdx, wdy)
    wang = math.degrees(math.atan2(wdy, wdx))
    wmid = (0.5 * (p_w0[0] + p_w1[0]), 0.5 * (p_w0[1] + p_w1[1]))
    add_oriented_box_ft(mesh, wmid, wlen + 0.35, 2.30, wang, z_l3, z_l3 + 1.07, birch_furn)
    add_oriented_box_ft(mesh, wmid, wlen + 0.35, 2.68, wang, z_l3 + 1.07, z_l3 + 1.12, lino_furn)
    add_oriented_box_ft(mesh, wmid, wlen, 0.14, wang, z_l3 + 1.24, z_l3 + 1.29, bronze_rail)
    for frac in (0.18, 0.55, 0.90):
        add_cylinder_ft(mesh, (p_w0[0] + frac * wdx, p_w0[1] + frac * wdy), 0.055, z_l3 + 1.12, z_l3 + 1.25, bronze_rail, sides=8)

    # 2. Semicircular South Nose Arc centered on WP "X" crossing the 3 carpeted entry steps
    add_arc_band_ft(mesh, wp_x, r_nose_in, r_nose_out, nose_deg0, nose_deg1, z_l3, z_l3 + 1.07, birch_furn, steps=28)
    add_arc_band_ft(mesh, wp_x, r_nose_in - 0.19, r_nose_out + 0.19, nose_deg0, nose_deg1, z_l3 + 1.07, z_l3 + 1.12, lino_furn, steps=28)
    add_arc_band_ft(mesh, wp_x, r_nose_mid - 0.07, r_nose_mid + 0.07, nose_deg0, nose_deg1, z_l3 + 1.24, z_l3 + 1.29, bronze_rail, steps=28)
    for n_deg in (198.0, 228.0, 258.0, 288.0, 318.0):
        add_cylinder_ft(mesh, polar_pt(wp_x, r_nose_mid, n_deg), 0.055, z_l3 + 1.12, z_l3 + 1.25, bronze_rail, sides=8)

    # 3. East return cheek (South Nose SE tangent -> NE Dutch Door threshold)
    p_e0 = polar_pt(wp_x, r_nose_mid, nose_deg1)
    p_e1 = (7.90, -0.45)
    edx, edy = p_e1[0] - p_e0[0], p_e1[1] - p_e0[1]
    elen = math.hypot(edx, edy)
    eang = math.degrees(math.atan2(edy, edx))
    emid = (0.5 * (p_e0[0] + p_e1[0]), 0.5 * (p_e0[1] + p_e1[1]))
    add_oriented_box_ft(mesh, emid, elen + 0.35, 2.30, eang, z_l3, z_l3 + 1.07, birch_furn)
    add_oriented_box_ft(mesh, emid, elen + 0.35, 2.68, eang, z_l3 + 1.07, z_l3 + 1.12, lino_furn)
    add_oriented_box_ft(mesh, emid, elen, 0.14, eang, z_l3 + 1.24, z_l3 + 1.29, bronze_rail)
    for frac in (0.20, 0.55, 0.88):
        add_cylinder_ft(mesh, (p_e0[0] + frac * edx, p_e0[1] + frac * edy), 0.055, z_l3 + 1.12, z_l3 + 1.25, bronze_rail, sides=8)

    # Recessed BOOK RETURN chute on west cheek outer face of South Nose (`CD-11`)
    wnx, wny = -wdy / max(1e-4, wlen), wdx / max(1e-4, wlen)
    if wnx > 0.0:
        wnx, wny = -wnx, -wny
    add_oriented_box_ft(mesh, (wmid[0] + 1.08 * wnx, wmid[1] + 1.08 * wny), 2.15, 0.24, wang, z_l3 + 0.72, z_l3 + 0.96, lino_furn)
    add_oriented_box_ft(mesh, (wmid[0] + 1.18 * wnx, wmid[1] + 1.18 * wny), 1.65, 0.06, wang, z_l3 + 0.98, z_l3 + 1.05, MATERIALS["stack_label_white"])
    # NE Double-Acting Birch Dutch Door closing staff entry (`27-a26` Det. 12)
    p_dutch0 = p_e1
    p_dutch1 = polar_pt(G.WP_DESK, 0.5 * (r_desk_in + r_desk_out), desk_deg_e)
    d_dx, d_dy = p_dutch1[0] - p_dutch0[0], p_dutch1[1] - p_dutch0[1]
    d_len = math.hypot(d_dx, d_dy)
    d_ang = math.degrees(math.atan2(d_dy, d_dx))
    d_mid = (0.5 * (p_dutch0[0] + p_dutch1[0]), 0.5 * (p_dutch0[1] + p_dutch1[1]))
    add_oriented_box_ft(mesh, d_mid, max(0.5, d_len - 0.15), 0.22, d_ang, z_l3 + 0.04, z_l3 + 0.87, birch_furn)
    add_oriented_box_ft(mesh, d_mid, max(0.5, d_len - 0.10), 0.36, d_ang, z_l3 + 0.87, z_l3 + 0.915, lino_furn)

    # 7. 20 Radiating Modular Cantilevered Steel Bookstack Ranges on Level 3 (`Sheet 30-f2`, `ST-02..04`, `obs_04`)
    #    Shared 3'-0" module, 7 olive-grey steel shelf tiers, slim central slotted steel uprights (open front-to-back),
    #    13-batten OPEN vertical birch end-screens on BOTH ends rising above dark steel top canopy, NO top light bars.
    #    Angles strictly clear `Pair_B` (137.9°..143.3°), `Pair_C` (98.8°..104.3°), `Pair_D` (62.1°..67.0°, preserving
    #    the axial Mt. Hood vista to H-Col D), and SE Stair #2!
    l3_stack_specs = [
        # Bay A-B (4 ranges, West)
        (164.5, 50.5, 71.5),
        (158.5, 50.5, 71.5),
        (152.5, 50.5, 71.5),
        (146.8, 50.5, 71.5),
        # Bay B-C (5 ranges, NW)
        (133.6, 50.5, 68.5),
        (127.2, 50.5, 71.5),
        (120.8, 50.5, 71.5),
        (114.4, 50.5, 71.5),
        (108.0, 50.5, 68.5),
        # Bay C-D (5 ranges, NE — leaves crisp open axial vista along Ray D 64.5° to H-Col D!)
        (94.8,  50.5, 71.5),
        (88.8,  50.5, 71.5),
        (82.8,  50.5, 74.5),
        (76.8,  50.5, 74.5),
        (70.8,  50.5, 74.5),
        # Bay D-E (6 ranges, East — 4 main ranges + 2 outer-prow ranges clearing SE Stair #2)
        (58.5,  52.5, 76.5),
        (53.5,  52.5, 76.5),
        (48.5,  52.5, 76.5),
        (43.5,  52.5, 73.5),
        (46.0,  79.5, 91.5),
        (41.0,  79.5, 91.5),
    ]
    for idx, (deg, r_start, r_end) in enumerate(l3_stack_specs):
        rad = math.radians(deg)
        ux, uy = math.cos(rad), math.sin(rad)
        l_stack = r_end - r_start
        r_mid = 0.5 * (r_start + r_end)
        c_stk = (G.WP3A[0] + r_mid * ux, G.WP3A[1] + r_mid * uy)
        # Outer flank / deep shaded Level 3 bookcases (Bay A-B & Bay D-E) carry integrated top linear lighting
        l3_has_light = (deg >= 140.0) or (deg <= 58.5)
        add_aalto_bookcase_ft(
            mesh,
            center_ft=c_stk,
            length_ft=l_stack,
            depth_ft=2.15,
            angle_deg=deg,
            z_floor_m=z_l3,
            height_m=2.08,
            double_sided=True,
            n_shelf_tiers=7,
            construction="steel_modular",
            end_slats="both",
            has_light_bar=l3_has_light,
            populate_books=True,
            seed=idx,
        )

    # East Diagonal Single-Sided Modular Steel Wall Stack Units (`Sheet 30-f2`, with top linear light bars)
    _add_wall_mounted_bookcase_ft(mesh, z_l3, height_m=2.08)

    # Continuous Warm Under-Sill Perimeter Carrel Cove Light along all 4 North Facade Bays (`ST-05`, `ST-06`)
    cove_glow = {**MATERIALS["lamp_glow"], "emissive": True, "furniture": True}
    from phiarchitect.mountangel.vectors import get_faceted_curtain_bays_ft
    for b_idx, (bp0, bp1) in enumerate(get_faceted_curtain_bays_ft()):
        bdx, bdy = bp1[0] - bp0[0], bp1[1] - bp0[1]
        blen = math.hypot(bdx, bdy)
        bux, buy = bdx / blen, bdy / blen
        bix, biy = buy, -bux  # inward into Reading Room
        ts = 4.2 if b_idx == 0 else 0.8
        te = 4.5 if b_idx == 3 else 0.8
        c0 = (bp0[0] + bux * ts + bix * 1.25, bp0[1] + buy * ts + biy * 1.25)
        c1 = (bp1[0] - bux * te + bix * 1.25, bp1[1] - buy * te + biy * 1.25)
        add_wall_strip_ft(mesh, [c0, c1], 0.24, z_l3 + 2.50, z_l3 + 2.56, birch_furn, offset_mode="center")
        add_wall_strip_ft(mesh, [c0, c1], 0.14, z_l3 + 2.45, z_l3 + 2.50, cove_glow, offset_mode="center")

    # 8. Level 3 Perimeter Study Carrel Partitions & Built-in Birch Desks (tucked cleanly under the +8'-4" clerestory sill!)
    for c_box in get_carrel_alcoves_ft():
        add_wall_strip_ft(mesh, [c_box[0], c_box[3]], 0.35, z_l3 + 0.01, z_l3 + 2.10, plaster_mat)
        add_wall_strip_ft(mesh, [c_box[1], c_box[2]], 0.35, z_l3 + 0.01, z_l3 + 2.10, plaster_mat)
        desk_quad = [
            c_box[0],
            c_box[1],
            (0.55 * c_box[1][0] + 0.45 * c_box[2][0], 0.55 * c_box[1][1] + 0.45 * c_box[2][1]),
            (0.55 * c_box[0][0] + 0.45 * c_box[3][0], 0.55 * c_box[0][1] + 0.45 * c_box[3][1]),
        ]
        add_extruded_polygon_ft(mesh, desk_quad, z_l3 + 0.72, z_l3 + 0.78, birch_furn)

    # Built-in Birch Counters tucked inside the 3 interior H-Column reading alcoves (under HPier_D's eye-level Mt. Hood window!)
    for hp_poly in get_h_pier_polygons_ft(level=3):
        alcove_desk = [
            hp_poly[9],
            hp_poly[8],
            (0.42 * hp_poly[8][0] + 0.58 * hp_poly[7][0], 0.42 * hp_poly[8][1] + 0.58 * hp_poly[7][1]),
            (0.42 * hp_poly[9][0] + 0.58 * hp_poly[10][0], 0.42 * hp_poly[9][1] + 0.58 * hp_poly[10][1]),
        ]
        add_extruded_polygon_ft(mesh, alcove_desk, z_l3 + 0.72, z_l3 + 0.78, birch_furn)

    # 9. Periodical Lounge Reading Tables (East Flank facing Mt. Hood Picture Window)
    for py_ft in (4.0, 15.0, 26.0):
        add_cylinder_ft(mesh, (39.0, py_ft), 2.4, z_l3 + 0.66, z_l3 + 0.72, birch_furn, sides=36)
        add_cylinder_ft(mesh, (39.0, py_ft), 0.35, z_l3, z_l3 + 0.66, birch_furn, sides=24)
        for c_ang in (0, 90, 180, 270):
            sx = 39.0 + 3.4 * math.cos(math.radians(c_ang))
            sy = py_ft + 3.4 * math.sin(math.radians(c_ang))
            add_artek_stool_60(mesh, (sx, sy), z_l3, rot_deg=float(c_ang))

    # 10. East Diagonal Partition Wall (`PT_EAST_THROAT -> PT_LOUNGE_JUNC`, Sheets `05-a5`, `16-a16`, `24-a24`,
    #     `control_glass_wide.jpg`, `RF-07`, `ST-01`):
    #     - SW Glazed Zone (`s = 0..23.13 ft`, 7 bays @ ~3.30 ft up to `Well_4_ENE`):
    #         Bay 0 (Circ. Librarian sidelight), Bay 1 (Glazed Birch Door #322), Bay 2 (Circ. Librarian),
    #         [interior #322/#324 divider meets mullion at Bay 2/3],
    #         Bay 3 & Bay 4 (Periodicals Lounge), Bay 5 (Glazed Birch Door #324), Bay 6 (Periodicals Lounge)
    #     - Round 18"Ø Concrete Column `Well_4_ENE` (`s = 23.13..24.69 ft`) cleanly interrupting the glass wall
    #     - NE Glazed Zone (`s = 24.69..30.91 ft`, exact `7'-0"` past `Well_4_ENE` center per `05-a5`):
    #         2 equal clear-glass bays (`3.11 ft` each) terminating cleanly at a dark-steel jamb (`s = 30.91 ft`)
    #     - Solid White Plaster Wall (`s = 30.91..49.08 ft`, `GYP. BD.` / `6" STUD` per `05-a5` & `16-a16`):
    #         Floor-to-ceiling white plaster (`0.00..z_fan_wall_top`), recessed slatted-birch Fire Hose Cabinet
    #         Screen (`24-a24` Det. 16), red fire-alarm pull box, and 4-bay single-sided wall bookcase (`ST-01`).
    #     - Upper white plaster spandrel (`2.82..z_fan_wall_top`) rises flush into the flat `+11'-4"` Reading Room
    #       ceiling, while glass head rail (`2.82 m`) aligns dead-flush with the slatted wood ceiling drum bottom.
    p_gl0 = G.PT_EAST_THROAT
    p_gl1 = G.PT_LOUNGE_JUNC
    dx_gl = p_gl1[0] - p_gl0[0]
    dy_gl = p_gl1[1] - p_gl0[1]
    l_gl = math.hypot(dx_gl, dy_gl)
    ux_gl, uy_gl = dx_gl / l_gl, dy_gl / l_gl
    # Reading-room-facing NW outward normal
    nx_gl, ny_gl = -uy_gl, ux_gl
    if ny_gl < 0.0:
        nx_gl, ny_gl = -nx_gl, -ny_gl
    ang_gl = math.degrees(math.atan2(dy_gl, dx_gl))
    mullion_bronze = MATERIALS["mullion_bronze"]

    col_e = G.WELL_COLS_FT["Well_4_ENE"]
    s_col = (col_e[0] - p_gl0[0]) * ux_gl + (col_e[1] - p_gl0[1]) * uy_gl  # 23.911 ft
    s_sw_col = s_col - 0.78                                                # 23.131 ft (SW face of 18"Ø column)
    s_ne_col = s_col + 0.78                                                # 24.691 ft (NE face of 18"Ø column)
    s_glass_end = s_col + 7.00                                             # 30.911 ft (exact 7'-0" on Sheet 05-a5)

    z_glass_head = 2.820  # Dead-flush with underside of slatted wood ceiling drum (`control_glass_wide.jpg`)
    t_steel = 0.085       # Slim 1-3/4" x 2-3/4" dark-bronze painted steel tube mullion (`24-a24` Det. 1)
    t_stop = 0.045        # Slender 3/4" natural birch glazing stops framing each clear-glass pane (`24-a24` Det. 1)
    d_steel = 0.38

    def _pt_gl(s_val: float, n_off: float = 0.0) -> tuple[float, float]:
        return (p_gl0[0] + s_val * ux_gl + n_off * nx_gl, p_gl0[1] + s_val * uy_gl + n_off * ny_gl)

    def _add_glazed_bay(s_left: float, s_right: float, *, is_door: bool = False) -> None:
        s_a = s_left + t_steel * 0.5
        s_b = s_right - t_steel * 0.5
        w_open = s_b - s_a
        if w_open <= 0.4:
            return
        pt_c = _pt_gl(0.5 * (s_a + s_b))

        # Head rail: dark-bronze steel head tube (`2.775..2.820 m`) + slender birch inner stop (`2.745..2.775 m`)
        add_oriented_box_ft(mesh, pt_c, w_open, d_steel, ang_gl, z_glass_head - 0.045, z_glass_head, mullion_bronze)
        add_oriented_box_ft(mesh, pt_c, w_open, 0.18, ang_gl, z_glass_head - 0.075, z_glass_head - 0.045, birch_furn)

        if is_door:
            # Authentic Aalto double-light birch glazed office door (`control_glass_wide.jpg`, `RF-07`, `16-a16`):
            # tall upper vision glass + birch lock rail + lower vision light + full-height clear glass transom!
            w_stile = 0.34
            pt_s0 = _pt_gl(s_a + w_stile * 0.5)
            pt_s1 = _pt_gl(s_b - w_stile * 0.5)
            add_oriented_box_ft(mesh, pt_s0, w_stile, 0.14, ang_gl, 0.00, 2.13, birch_furn)
            add_oriented_box_ft(mesh, pt_s1, w_stile, 0.14, ang_gl, 0.00, 2.13, birch_furn)
            w_mid = w_open - 2.0 * w_stile
            add_oriented_box_ft(mesh, pt_c, w_mid, 0.14, ang_gl, 0.00, 0.18, birch_furn)     # bottom rail
            add_oriented_box_ft(mesh, pt_c, w_mid, 0.06, ang_gl, 0.18, 0.52, glass_mat)      # lower vision light
            add_oriented_box_ft(mesh, pt_c, w_mid, 0.14, ang_gl, 0.52, 0.78, birch_furn)     # middle lock rail
            add_oriented_box_ft(mesh, pt_c, w_mid, 0.06, ang_gl, 0.78, 1.98, glass_mat)      # upper vision light
            add_oriented_box_ft(mesh, pt_c, w_mid, 0.14, ang_gl, 1.98, 2.13, birch_furn)     # top rail
            # Bronze vertical D-pull handle on right (SW) stile
            add_oriented_box_ft(mesh, _pt_gl(s_a + 0.18, 0.14), 0.05, 0.12, ang_gl, 0.84, 1.06, bronze_rail)
            # Dark-bronze steel transom bar + birch side glazing stops + clear transom glass up to `2.745 m`
            add_oriented_box_ft(mesh, pt_c, w_open, 0.24, ang_gl, 2.13, 2.19, mullion_bronze)
            add_oriented_box_ft(mesh, _pt_gl(s_a + t_stop * 0.5), t_stop, 0.18, ang_gl, 2.19, z_glass_head - 0.075, birch_furn)
            add_oriented_box_ft(mesh, _pt_gl(s_b - t_stop * 0.5), t_stop, 0.18, ang_gl, 2.19, z_glass_head - 0.075, birch_furn)
            add_oriented_box_ft(mesh, pt_c, w_open - 2.0 * t_stop, 0.06, ang_gl, 2.19, z_glass_head - 0.075, glass_mat)
        else:
            # Low white asbestos-cement wainscot panel recessed slightly behind dark-bronze steel grid (`ST-01`)
            add_oriented_box_ft(mesh, pt_c, w_open, 0.36, ang_gl, 0.00, 0.06, mullion_bronze)
            add_oriented_box_ft(mesh, pt_c, w_open, 0.32, ang_gl, 0.06, 0.82, plaster_mat)
            add_oriented_box_ft(mesh, pt_c, w_open, d_steel, ang_gl, 0.82, 0.865, mullion_bronze)
            add_oriented_box_ft(mesh, pt_c, w_open, 0.18, ang_gl, 0.865, 0.895, birch_furn)
            # Slender birch side glazing stops flanking clear glass pane (`24-a24` Det. 1)
            add_oriented_box_ft(mesh, _pt_gl(s_a + t_stop * 0.5), t_stop, 0.18, ang_gl, 0.895, z_glass_head - 0.075, birch_furn)
            add_oriented_box_ft(mesh, _pt_gl(s_b - t_stop * 0.5), t_stop, 0.18, ang_gl, 0.895, z_glass_head - 0.075, birch_furn)
            add_oriented_box_ft(mesh, pt_c, w_open - 2.0 * t_stop, 0.06, ang_gl, 0.895, z_glass_head - 0.075, glass_mat)

    # Glazed Zone A (SW of `Well_4_ENE`: 7 bays — Circ. Librarian #322 Bays 0..2 + Periodicals Lounge #324 Bays 3..6)
    n_bays_sw = 7
    w_bay_sw = s_sw_col / n_bays_sw
    for k in range(n_bays_sw + 1):
        s_k = max(t_steel * 0.5, min(s_sw_col - t_steel * 0.5, k * w_bay_sw))
        add_oriented_box_ft(mesh, _pt_gl(s_k), t_steel, d_steel, ang_gl, 0.00, z_glass_head, mullion_bronze)
    for i in range(n_bays_sw):
        _add_glazed_bay(i * w_bay_sw, (i + 1) * w_bay_sw, is_door=(i in (1, 5)))
    # Smooth white plaster spandrel header above Glazed Zone A (`2.82..z_fan_wall_top`, flush to flat ceiling!)
    add_oriented_box_ft(mesh, _pt_gl(0.5 * s_sw_col), s_sw_col, 0.42, ang_gl, z_glass_head, z_fan_wall_top, plaster_mat)

    # Glazed Zone B (NE of `Well_4_ENE`: 2 equal clear-glass bays spanning exact `7'-0"` past column center!)
    n_bays_ne = 2
    w_bay_ne = (s_glass_end - s_ne_col) / n_bays_ne
    for k in range(n_bays_ne + 1):
        s_k = max(s_ne_col + t_steel * 0.5, min(s_glass_end - t_steel * 0.5, s_ne_col + k * w_bay_ne))
        add_oriented_box_ft(mesh, _pt_gl(s_k), t_steel, d_steel, ang_gl, 0.00, z_glass_head, mullion_bronze)
    for i in range(n_bays_ne):
        _add_glazed_bay(s_ne_col + i * w_bay_ne, s_ne_col + (i + 1) * w_bay_ne, is_door=False)
    # Smooth white plaster spandrel header above Glazed Zone B (`2.82..z_fan_wall_top`, flush to flat ceiling!)
    add_oriented_box_ft(
        mesh,
        _pt_gl(0.5 * (s_ne_col + s_glass_end)),
        s_glass_end - s_ne_col,
        0.42,
        ang_gl,
        z_glass_head,
        z_fan_wall_top,
        plaster_mat,
    )

    # Solid White Plaster Wall (`s = 30.91..49.08 ft` to `PT_LOUNGE_JUNC`, `GYP. BD.` / `6" STUD` on `05-a5` & `16-a16`)
    l_solid = l_gl - s_glass_end
    add_oriented_box_ft(mesh, _pt_gl(0.5 * (s_glass_end + l_gl)), l_solid, 0.46, ang_gl, 0.00, z_fan_wall_top, plaster_mat)
    # Continuous natural-birch baseboard along Reading-Room NW face of solid plaster wall (`ST-01`)
    add_oriented_box_ft(mesh, _pt_gl(0.5 * (s_glass_end + l_gl), 0.25), l_solid, 0.06, ang_gl, 0.002, 0.11, birch_furn)

    # Recessed Slatted Birch Fire Hose Cabinet Screen (`24-a24` Det. 16, `16-a16`, `ST-01`, `RF-07`, `control_glass_wide.jpg`)
    s_fhc = s_glass_end + 1.95
    w_fhc = 2.40
    add_oriented_box_ft(mesh, _pt_gl(s_fhc, 0.24), w_fhc, 0.04, ang_gl, 0.92, 2.02, mullion_bronze)
    n_fhc_slats = 12
    for j_f in range(n_fhc_slats):
        sf = s_fhc - 0.5 * w_fhc + 0.10 + (w_fhc - 0.20) * (j_f / (n_fhc_slats - 1))
        add_oriented_box_ft(mesh, _pt_gl(sf, 0.28), 0.075, 0.075, ang_gl, 0.90, 2.04, birch_furn)
    # Small red fire-alarm pull box immediately SW of Fire Hose Cabinet (`RF-07`, `control_glass_wide.jpg`)
    add_oriented_box_ft(mesh, _pt_gl(s_glass_end + 0.52, 0.26), 0.30, 0.07, ang_gl, 1.28, 1.46, MATERIALS["book_terracotta"])

    # 4-Bay Single-Sided Modular Wall Bookcase along Solid White Plaster Wall (`ST-01`, `RF-07`, `control_glass_wide.jpg`)
    s_bc0, s_bc1 = s_glass_end + 5.30, l_gl - 0.65
    add_aalto_bookcase_ft(
        mesh,
        center_ft=_pt_gl(0.5 * (s_bc0 + s_bc1), 0.80),
        length_ft=s_bc1 - s_bc0,
        depth_ft=1.05,
        angle_deg=ang_gl,
        z_floor_m=z_l3,
        height_m=2.08,
        double_sided=False,
        n_shelf_tiers=7,
        construction="steel_modular",
        end_slats="none",
        has_light_bar=True,
        populate_books=True,
        seed=324,
    )
    # Solid natural-birch end cheek panel facing SW toward the Fire Hose Cabinet (`ST-01`, `RF-07`)
    add_oriented_box_ft(mesh, _pt_gl(s_bc0 - 0.05, 0.80), 0.09, 1.12, ang_gl, z_l3 + 0.01, z_l3 + 2.12, birch_furn)

    # East Entry white-brick wall along X = +18.2 from Grid 4 to `(18.2, -5.0)` meeting the curved slatted throat flush (`CD-06`)
    brick_w = MATERIALS["white_brick"]
    add_wall_strip_ft(mesh, [(16.5, y_g4), (18.5, y_g4)], 0.55, z_lobby, z_wall_top, brick_w)
    add_wall_strip_ft(mesh, [(18.2, y_g4), (18.2, -5.00)], 0.55, z_l3, z_wall_top, brick_w)

    # Executive desk & Artek 69 chairs inside Circ. Librarian #322 (`05-a5`)
    desk_center = (23.6, 1.2)
    add_oriented_box_ft(mesh, desk_center, 5.5, 3.0, ang_gl, 0.72, 0.76, birch_furn)
    add_oriented_box_ft(mesh, desk_center, 5.1, 2.6, ang_gl, 0.76, 0.765, lino_furn)
    for d_s in (-2.0, 2.0):
        ped_pt = (desk_center[0] + d_s * ux_gl, desk_center[1] + d_s * uy_gl)
        add_oriented_box_ft(mesh, ped_pt, 1.2, 2.6, ang_gl, 0.00, 0.72, birch_furn)
    add_artek_chair_69(mesh, (desk_center[0] - 2.8 * (-uy_gl), desk_center[1] - 2.8 * ux_gl), ang_gl + 90.0, 0.00)
    add_artek_chair_69(mesh, (desk_center[0] + 2.8 * (-uy_gl), desk_center[1] + 2.8 * ux_gl), ang_gl - 90.0, 0.00)

    # 11. West Entry Wall with 7-Fin Birch Louver Aperture & Rounded White Plaster Bullnose Pier
    #     (`24-a24` Det. 41 "41 WOOD FINS AT ENTRY AREA", `CD-01/02/03/09/10`, `RF-01/02`)
    #     (East–West open vertical-birch barrier fence, wavy plaster wall, ramp & front office
    #      separations are populated by `front_offices_and_ref.populate_front_offices_and_ref`.)
    x_we = -17.50
    y_ap0, y_ap1 = -14.20, -5.80
    z_ap0, z_ap1 = z_l3 + 0.92, z_l3 + 2.38
    # Solid white-painted brick wall segments framing the rectangular aperture
    add_wall_strip_ft(mesh, [(x_we, y_g4), (x_we, y_ap0)], 0.65, z_l3, z_wall_top, brick_w)
    add_wall_strip_ft(mesh, [(x_we, y_ap0), (x_we, y_ap1)], 0.65, z_l3, z_ap0, brick_w)
    add_wall_strip_ft(mesh, [(x_we, y_ap0), (x_we, y_ap1)], 0.65, z_ap1, z_wall_top, brick_w)
    add_wall_strip_ft(mesh, [(x_we, y_ap1), (x_we, -4.60)], 0.65, z_l3, z_wall_top, brick_w)
    # Birch aperture casing (sill, head & jamb liners)
    add_oriented_box_ft(mesh, (x_we, 0.5 * (y_ap0 + y_ap1)), y_ap1 - y_ap0, 0.76, 90.0, z_ap0, z_ap0 + 0.06, birch_furn)
    add_oriented_box_ft(mesh, (x_we, 0.5 * (y_ap0 + y_ap1)), y_ap1 - y_ap0, 0.76, 90.0, z_ap1 - 0.06, z_ap1, birch_furn)
    add_oriented_box_ft(mesh, (x_we, y_ap0 + 0.04), 0.08, 0.72, 90.0, z_ap0 + 0.06, z_ap1 - 0.06, birch_furn)
    add_oriented_box_ft(mesh, (x_we, y_ap1 - 0.04), 0.08, 0.72, 90.0, z_ap0 + 0.06, z_ap1 - 0.06, birch_furn)
    # 7 angled vertical natural-birch louver fins (10" x 1.5", canted ~45° on twin black steel pins)
    n_fins = 7
    for j in range(n_fins):
        fy = y_ap0 + 0.70 + j * ((y_ap1 - y_ap0 - 1.40) / (n_fins - 1))
        add_oriented_box_ft(mesh, (x_we, fy), 0.85, 0.13, 45.0, z_ap0 + 0.10, z_ap1 - 0.10, birch_furn)
        add_cylinder_ft(mesh, (x_we, fy), 0.04, z_ap0 + 0.05, z_ap0 + 0.11, bronze_rail, sides=8)
        add_cylinder_ft(mesh, (x_we, fy), 0.04, z_ap1 - 0.11, z_ap1 - 0.05, bronze_rail, sides=8)
    # Rounded white plaster bullnose pier at north end (`CD-10`, `RF-01`)
    add_cylinder_ft(mesh, (x_we, -4.35), 0.92, z_l3, z_wall_top, plaster_mat, sides=48)

    # 12. Hook for Reference Area Wavy Wall & Front Office Separations (`front_offices_and_ref.py`)
    from .front_offices_and_ref import populate_front_offices_and_ref
    populate_front_offices_and_ref(mesh)

    # 13. Hook for south_wing_interiors.py
    try:
        from .south_wing_interiors import populate_south_wing_interiors
        populate_south_wing_interiors(mesh)
    except (ImportError, ModuleNotFoundError):
        pass

    return grp
