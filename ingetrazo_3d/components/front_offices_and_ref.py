"""
Alvar Aalto Reference Area Wavy Wall & Front Office Separations (Mount Angel Abbey Library, 1970).
==================================================================================================
Populates Layer 4 (`4_Level_3_Reading_Room`) with the reconciled West Wing, Reference Area
(`PUB. CATALOGUE #315`), Microfilm Library (`#311`), Staff Corridor (`#305/#306`), West/SW
Front Administrative & Technical Offices (`#300–#312`), and East Front Office (`CIRC. LIBRARIAN #322`
& `STORAGE #323`) architecture verified against Sheets `05-a5`, `10-a10`, `15-a15`, `16-a16`,
`20-a20`, `24-a24` and November 20, 2026 site photos (`RF-01..08`, `CD-04..06`; Dossier 03).

All elements are constructed as 100% watertight 2-manifold solids (`unpaired == 0`).
"""

from __future__ import annotations

import math

from phiarchitect.mountangel.vectors import AaltoGeometry as G

from .primitives import (
    MATERIALS,
    add_artek_chair_69,
    add_cylinder_ft,
    add_extruded_polygon_ft,
    add_oriented_box_ft,
    add_quad,
    add_stepped_stair_ft,
    add_wall_strip_ft,
    as_concrete,
    m_ft,
    xy_m,
)


def _furn(mat_key: str, **kwargs) -> dict:
    """Return material dictionary with 'furniture': True for cutaway visibility."""
    base = MATERIALS.get(mat_key, {"color": (0.82, 0.63, 0.40), "roughness": 0.54, "metallic": 0.05})
    return {**base, "furniture": True, **kwargs}


def _catmull_rom_2d(ctrl: list[tuple[float, float]], n_sub: int = 6) -> list[tuple[float, float]]:
    """Interpolate a smooth open Catmull-Rom spline through 2D control points."""
    pts: list[tuple[float, float]] = []
    m = len(ctrl)
    for i in range(m - 1):
        p0 = ctrl[max(0, i - 1)]
        p1 = ctrl[i]
        p2 = ctrl[i + 1]
        p3 = ctrl[min(m - 1, i + 2)]
        steps = n_sub if i < m - 2 else n_sub + 1
        for s in range(steps):
            t = s / n_sub
            t2, t3 = t * t, t * t * t
            x = 0.5 * (
                2.0 * p1[0]
                + (-p0[0] + p2[0]) * t
                + (2.0 * p0[0] - 5.0 * p1[0] + 4.0 * p2[0] - p3[0]) * t2
                + (-p0[0] + 3.0 * p1[0] - 3.0 * p2[0] + p3[0]) * t3
            )
            y = 0.5 * (
                2.0 * p1[1]
                + (-p0[1] + p2[1]) * t
                + (2.0 * p0[1] - 5.0 * p1[1] + 4.0 * p2[1] - p3[1]) * t2
                + (-p0[1] + 3.0 * p1[1] - 3.0 * p2[1] + p3[1]) * t3
            )
            pts.append((x, y))
    return pts


def _add_ramp_wedge_ft(
    mesh,
    x0: float,
    x1: float,
    y_high: float,
    y_low: float,
    z_base_m: float,
    z_high_m: float,
    z_low_m: float,
    attrs: dict,
) -> None:
    """Build a 100% watertight 6-face sloped ramp prism with flat bottom `z_base_m` and sloped top."""
    if x0 > x1:
        x0, x1 = x1, x0
    # Ensure strictly positive vertical thickness at both ends
    z_hi = max(z_base_m + 0.015, z_high_m)
    z_lo = max(z_base_m + 0.015, z_low_m)

    # Order 2D corners CCW regardless of whether y_high < y_low or y_high > y_low
    if y_high < y_low:
        pts_ft = [(x0, y_high), (x1, y_high), (x1, y_low), (x0, y_low)]
        zt = [z_hi, z_hi, z_lo, z_lo]
    else:
        pts_ft = [(x0, y_low), (x1, y_low), (x1, y_high), (x0, y_high)]
        zt = [z_lo, z_lo, z_hi, z_hi]

    pts = [xy_m(p) for p in pts_ft]
    # Top sloped face (+Z normal)
    add_quad(
        mesh,
        (*pts[0], zt[0]),
        (*pts[1], zt[1]),
        (*pts[2], zt[2]),
        (*pts[3], zt[3]),
        attrs,
    )
    # Bottom flat face (-Z normal)
    add_quad(
        mesh,
        (*pts[0], z_base_m),
        (*pts[3], z_base_m),
        (*pts[2], z_base_m),
        (*pts[1], z_base_m),
        attrs,
    )
    # 4 vertical perimeter side faces
    for k in range(4):
        kn = (k + 1) % 4
        add_quad(
            mesh,
            (*pts[k], z_base_m),
            (*pts[kn], z_base_m),
            (*pts[kn], zt[kn]),
            (*pts[k], zt[k]),
            attrs,
        )


def _add_partition_with_door_ft(
    mesh,
    p0: tuple[float, float],
    p1: tuple[float, float],
    door_frac: float,
    door_w_ft: float,
    z_fl: float,
    z_top: float,
    wall_mat: dict,
    *,
    thick_ft: float = 0.42,
    door_h_m: float = 2.13,
    door_glass_upper: bool = False,
    transom_band: tuple[float, float] | None = None,
) -> None:
    """
    Build a clean interior partition from `p0` to `p1` with a framed birch door opening
    (and optional upper `1/4"` clerical wire-glass clerestory ribbon along the solid runs).
    """
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy)
    if L < 1.0:
        return
    ux, uy = dx / L, dy / L
    ang = math.degrees(math.atan2(dy, dx))
    birch = _furn("birch_wood")
    glass = MATERIALS["glass_clear"]
    bronze = MATERIALS["mullion_bronze"]

    s_mid = max(door_w_ft * 0.55, min(L - door_w_ft * 0.55, door_frac * L))
    s_a = s_mid - 0.5 * door_w_ft
    s_b = s_mid + 0.5 * door_w_ft
    z_head = z_fl + door_h_m

    def pt_at(s: float) -> tuple[float, float]:
        return (p0[0] + s * ux, p0[1] + s * uy)

    # Solid segments flanking doorway (with optional clerical transom glass ribbon)
    for seg_a, seg_b in ((0.0, s_a), (s_b, L)):
        seg_l = seg_b - seg_a
        if seg_l < 0.25:
            continue
        pa, pb = pt_at(seg_a), pt_at(seg_b)
        if transom_band is not None and seg_l > 1.2:
            zt0, zt1 = transom_band
            add_wall_strip_ft(mesh, [pa, pb], thick_ft, z_fl, zt0, wall_mat)
            add_wall_strip_ft(mesh, [pa, pb], thick_ft, zt1, z_top, wall_mat)
            # Clear/wire-glass clerical ribbon + dark bronze mullions
            add_wall_strip_ft(mesh, [pa, pb], 0.08, zt0 + 0.04, zt1 - 0.04, glass)
            add_wall_strip_ft(mesh, [pa, pb], thick_ft * 0.85, zt0, zt0 + 0.05, bronze)
            add_wall_strip_ft(mesh, [pa, pb], thick_ft * 0.85, zt1 - 0.05, zt1, bronze)
            n_m = max(2, round(seg_l / 3.8))
            for k in range(n_m + 1):
                sm = seg_a + seg_l * (k / n_m)
                add_oriented_box_ft(mesh, pt_at(sm), 0.14, thick_ft * 0.85, ang, zt0, zt1, bronze)
        else:
            add_wall_strip_ft(mesh, [pa, pb], thick_ft, z_fl, z_top, wall_mat)

    # Door header above lintel
    add_wall_strip_ft(mesh, [pt_at(s_a), pt_at(s_b)], thick_ft, z_head, z_top, wall_mat)
    # Birch door jambs & leaf
    add_oriented_box_ft(mesh, pt_at(s_a + 0.08), 0.16, thick_ft + 0.08, ang, z_fl, z_head, birch)
    add_oriented_box_ft(mesh, pt_at(s_b - 0.08), 0.16, thick_ft + 0.08, ang, z_fl, z_head, birch)
    add_oriented_box_ft(mesh, pt_at(s_mid), door_w_ft, thick_ft + 0.08, ang, z_head - 0.08, z_head, birch)
    leaf_w = max(0.5, door_w_ft - 0.34)
    if door_glass_upper:
        # Birch rail/stile door with frosted upper vision panel (`RF-03/04` Door #323)
        add_oriented_box_ft(mesh, pt_at(s_mid), leaf_w, 0.14, ang, z_fl + 0.02, z_fl + 1.05, birch)
        add_oriented_box_ft(mesh, pt_at(s_mid), leaf_w, 0.14, ang, z_head - 0.24, z_head - 0.08, birch)
        add_oriented_box_ft(mesh, pt_at(s_mid - leaf_w * 0.38), leaf_w * 0.24, 0.14, ang, z_fl + 1.05, z_head - 0.24, birch)
        add_oriented_box_ft(mesh, pt_at(s_mid + leaf_w * 0.38), leaf_w * 0.24, 0.14, ang, z_fl + 1.05, z_head - 0.24, birch)
        add_oriented_box_ft(mesh, pt_at(s_mid), leaf_w * 0.52, 0.05, ang, z_fl + 1.05, z_head - 0.24, glass)
    else:
        add_oriented_box_ft(mesh, pt_at(s_mid), leaf_w, 0.14, ang, z_fl + 0.02, z_head - 0.08, birch)


# =============================================================================
# A. REFERENCE AREA (`PUB. CATALOGUE #315`) WAVY WALL, RAMP, FENCE & FURNITURE
# =============================================================================

def _add_reference_area_and_wavy_wall(mesh, z_l3: float, z_lobby: float, z_wall_top: float, z_fan_top: float) -> None:
    """
    Build Alvar Aalto's Reference Area (`PUB. CATALOGUE #315`, `RF-01..05/07`, `05-a5`, `15-a15`):
      - Sculptural double-inflected wavy white plaster wall (`PLASTER PTN. TO MICROFILM`)
        running north from Grid 4 (`-46.8, -21.5`) along the accessibility ramp, swelling in a
        graceful S-wave, and sweeping ~90° west to meet round white column `South_W1` (`-56.17, +6.98`)
      - Continuous bent natural-birch baseboard + wall clock (`RF-04/05`)
      - Solid Grid 4 South wall (`Y = -21'-6"`) with wide birch-framed bulletin board + recessed Staff Door `#323`
      - Carpeted accessibility ramp descending from Corridor `#306` (`+1'-4"`) to Level 3 (`0'-0"`)
      - East–West open vertical-birch slatted patron barrier fence from rounded West bullnose pier to Control Desk
      - 4-station matte-black Artek computer table, under-louver worktable, Reference Librarian desk & drum lights
    """
    plaster = MATERIALS["white_plaster"]
    birch = _furn("birch_wood")
    lino = _furn("black_linoleum")
    bronze = MATERIALS["railing_bronze"]
    carpet = MATERIALS["floor_oatmeal"]
    lamp_w = _furn("lamp_white")
    glow = _furn("lamp_glow", emissive=True)
    y_g4 = G.GRID_Y["4"]  # -21'-6"

    # 1. Sculptural Double-Inflected Wavy White Plaster Wall (`PLASTER PTN. TO MICROFILM`, `RF-04`, `RF-05`, `05-a5`)
    #    Straight north along ramp (-21.5 -> -11.5), then organic S-wave bowing gently east, inflecting west,
    #    and sweeping around a bold convex rounded prow directly into round column `South_W1` (-56.17, +6.98).
    wavy_ctrl = [
        (-46.80, y_g4),
        (-46.80, -16.50),
        (-46.80, -11.40),
        (-45.55, -6.20),
        (-46.85, -1.60),
        (-45.55, 2.35),
        (-47.15, 5.30),
        (-50.60, 6.65),
        (-54.10, 6.95),
        G.WELL_COLS_FT["South_W1"],
    ]
    wavy_pts = _catmull_rom_2d(wavy_ctrl, n_sub=6)
    plaster_smooth = {**plaster, "smooth": True}

    # Lower south portion under South ceiling (`+10'-5 1/2"`) vs north convex prow rising cleanly to Fan ceiling (`+11'-4"`)
    # Split cleanly right where the South roof soffit steps upward (~Y = +5.0 ft)
    split_idx = next((i for i, p in enumerate(wavy_pts) if p[1] >= 4.8), len(wavy_pts) - 1)
    add_wall_strip_ft(mesh, wavy_pts[: split_idx + 1], 0.56, z_l3, z_wall_top, plaster_smooth)
    if split_idx < len(wavy_pts) - 1:
        add_wall_strip_ft(mesh, wavy_pts[split_idx:], 0.56, z_l3, z_fan_top, plaster_smooth)

    # Continuous bent natural-birch baseboard hugging the Reference-facing side of the wavy wall (`RF-04`, `RF-05`)
    add_wall_strip_ft(mesh, wavy_pts, 0.66, z_l3 + 0.002, z_l3 + 0.115, {**birch, "smooth": True})

    # Round black-rimmed wall clock mounted proud on the straight ramp zone of the wavy wall (`RF-04`, `RF-05`)
    add_oriented_box_ft(mesh, (-46.47, -13.00), 0.14, 1.05, 0.0, z_l3 + 2.24, z_l3 + 2.56, lino)
    add_oriented_box_ft(mesh, (-46.39, -13.00), 0.04, 0.88, 0.0, z_l3 + 2.28, z_l3 + 2.52, MATERIALS["stack_label_white"])

    # 2. Grid 4 South Wall of `PUB. CATALOGUE #315` (`Y = -21'-6"`, `X = -46.8..-17.5`) + Staff Door `#323` & Tackboard
    _add_partition_with_door_ft(
        mesh,
        (-46.80, y_g4),
        (-17.50, y_g4),
        door_frac=0.088,  # centers recessed Staff Door `#323` at X = -44.2 ft right at top of ramp (`RF-03/04`)
        door_w_ft=3.15,
        z_fl=z_lobby,
        z_top=z_wall_top,
        wall_mat=plaster,
        thick_ft=0.55,
        door_h_m=2.13,
        door_glass_upper=True,
    )
    # Seal lower step apron (`z_l3..z_lobby`) beneath Grid 4 wall along Reference Area
    add_wall_strip_ft(mesh, [(-46.80, y_g4), (-17.50, y_g4)], 0.55, z_l3, z_lobby + 0.005, plaster)
    # Birch baseboard + large birch-framed white fabric bulletin/tackboard (`RF-02`, `RF-03`)
    add_wall_strip_ft(mesh, [(-41.80, y_g4 + 0.30), (-17.85, y_g4 + 0.30)], 0.08, z_l3 + 0.002, z_l3 + 0.115, birch)
    add_oriented_box_ft(mesh, (-30.6, y_g4 + 0.32), 20.8, 0.08, 0.0, z_l3 + 0.96, z_l3 + 2.34, birch)
    add_oriented_box_ft(mesh, (-30.6, y_g4 + 0.36), 20.4, 0.04, 0.0, z_l3 + 1.02, z_l3 + 2.28, MATERIALS["stack_label_white"])

    # 3. Carpeted Accessibility Ramp & Birch-Capped Curb from Staff Door `#323` (`+1'-4"` -> `0'-0"`, `RF-03`, `RF-04`)
    #    Upper landing right outside Door `#323` (`Y = -21.2..-17.8`) + sloped ramp (`Y = -17.8..-8.4`)
    add_extruded_polygon_ft(
        mesh,
        [(-46.50, y_g4 + 0.28), (-42.30, y_g4 + 0.28), (-42.30, -17.80), (-46.50, -17.80)],
        z_l3,
        z_lobby,
        carpet,
        birch,
    )
    _add_ramp_wedge_ft(mesh, -46.50, -42.30, -17.80, -8.40, z_l3, z_lobby, z_l3 + 0.015, carpet)
    # Low angled birch side-curb along east edge of ramp + stepped birch-capped guard wing beside Librarian Desk (`RF-03/04`)
    _add_ramp_wedge_ft(mesh, -42.35, -42.08, -17.80, -8.35, z_l3, z_lobby + 0.12, z_l3 + 0.04, birch)
    add_oriented_box_ft(mesh, (-42.22, -19.50), 0.30, 3.40, 0.0, z_l3, z_lobby + 0.92, plaster)
    add_oriented_box_ft(mesh, (-42.22, -19.50), 0.38, 3.50, 0.0, z_lobby + 0.92, z_lobby + 0.98, birch)

    # 4. East–West Open Vertical-Birch Slatted Patron Barrier Fence (`RF-01`, `RF-07`, `CD-04`)
    #    Bridges EAST–WEST from rounded West bullnose pier `(-17.5, -4.35)` straight to Control Desk west cheek!
    y_fence = -4.35
    x_f0, x_f1 = -16.75, -12.05
    # Two dark-bronze vertical end stanchions + twin horizontal steel tie-rods
    for fx_p in (x_f0, x_f1):
        add_cylinder_ft(mesh, (fx_p, y_fence), 0.28, z_l3, z_l3 + 0.03, bronze, sides=12)
        add_cylinder_ft(mesh, (fx_p, y_fence), 0.09, z_l3 + 0.03, z_l3 + 0.96, bronze, sides=10)
    for z_rod in (z_l3 + 0.16, z_l3 + 0.88):
        add_oriented_box_ft(mesh, (0.5 * (x_f0 + x_f1), y_fence), x_f1 - x_f0 + 0.4, 0.06, 0.0, z_rod - 0.02, z_rod + 0.02, bronze)
    # 16 slim vertical natural-birch pickets across the span (`RF-01`)
    n_pickets = 16
    for kp in range(n_pickets):
        px = x_f0 + 0.12 + kp * ((x_f1 - x_f0 - 0.24) / (n_pickets - 1))
        add_oriented_box_ft(mesh, (px, y_fence + 0.06), 0.09, 0.13, 0.0, z_l3 + 0.04, z_l3 + 0.98, birch)
    # Curved black handrail stub returning from bullnose pier onto fence (`RF-01`)
    add_oriented_box_ft(mesh, (-17.15, y_fence - 0.18), 0.90, 0.10, -15.0, z_l3 + 0.86, z_l3 + 0.92, bronze)
    # Twin dark-bronze loop book-security gate arches flanking patron passage beside Control Desk (`RF-01`, `CD-04`)
    for gy_arch in (-3.65, -1.75):
        add_oriented_box_ft(mesh, (-12.05, gy_arch), 0.12, 0.85, 0.0, z_l3, z_l3 + 0.04, bronze)
        add_oriented_box_ft(mesh, (-12.05, gy_arch - 0.34), 0.10, 0.10, 0.0, z_l3 + 0.04, z_l3 + 1.52, bronze)
        add_oriented_box_ft(mesh, (-12.05, gy_arch + 0.34), 0.10, 0.10, 0.0, z_l3 + 0.04, z_l3 + 1.52, bronze)
        add_oriented_box_ft(mesh, (-12.05, gy_arch), 0.10, 0.78, 0.0, z_l3 + 1.50, z_l3 + 1.58, bronze)

    # 5. Reference Area Furnishings (`RF-01..04`, `RF-07`)
    #    A) Long birch-legged matte-black worktable beneath the 7-fin birch louver aperture (`RF-01`, `RF-02`)
    wt_x, wt_y = -19.15, -10.50
    add_oriented_box_ft(mesh, (wt_x, wt_y), 2.40, 8.80, 0.0, z_l3 + 0.72, z_l3 + 0.76, birch)
    add_oriented_box_ft(mesh, (wt_x, wt_y), 2.26, 8.66, 0.0, z_l3 + 0.76, z_l3 + 0.775, lino)
    for dy_l in (-4.1, -1.4, 1.4, 4.1):
        for dx_l in (-1.02, 1.02):
            add_oriented_box_ft(mesh, (wt_x + dx_l, wt_y + dy_l), 0.14, 0.14, 0.0, z_l3, z_l3 + 0.72, birch)

    #    B) 4-Station Matte-Black Linoleum Artek Catalog/Computer Table Pair flanking column `(-35.5, 0.0)` (`RF-03`)
    for tbl_cx in (-32.2, -38.8):
        tbl_cy = -5.80
        add_oriented_box_ft(mesh, (tbl_cx, tbl_cy), 5.60, 4.40, 0.0, z_l3 + 0.72, z_l3 + 0.76, birch)
        add_oriented_box_ft(mesh, (tbl_cx, tbl_cy), 5.44, 4.24, 0.0, z_l3 + 0.76, z_l3 + 0.775, lino)
        for dx_l in (-2.55, 2.55):
            for dy_l in (-1.95, 1.95):
                add_oriented_box_ft(mesh, (tbl_cx + dx_l, tbl_cy + dy_l), 0.14, 0.14, 0.0, z_l3, z_l3 + 0.72, birch)
        # Paired Artek 69 chairs on North & South faces
        add_artek_chair_69(mesh, (tbl_cx - 1.2, tbl_cy + 2.85), -90.0, z_l3)
        add_artek_chair_69(mesh, (tbl_cx + 1.2, tbl_cy - 2.85), 90.0, z_l3)

    #    C) Reference Librarian Desk tucked beside the ramp & Staff Door `#323` (`RF-03`, `RF-04`)
    add_oriented_box_ft(mesh, (-38.8, -15.6), 6.20, 2.80, 0.0, z_l3, z_l3 + 0.76, birch)
    add_oriented_box_ft(mesh, (-38.8, -15.6), 6.35, 2.95, 0.0, z_l3 + 0.76, z_l3 + 0.80, lino)

    #    D) 6 Circular White Flush-Mount Drum Ceiling Luminaires flanking the two conical skylights (`RF-02..04`)
    for lx in (-43.5, -34.5, -24.0):
        for ly in (-16.8, -6.5):
            add_cylinder_ft(mesh, (lx, ly), 1.05, z_wall_top - 0.13, z_wall_top + 0.01, lamp_w, sides=16)
            add_cylinder_ft(mesh, (lx, ly), 0.90, z_wall_top - 0.16, z_wall_top - 0.13, glow, sides=16)


# =============================================================================
# B. MICROFILM `#311`, RAY-A NORTH WALL, STAIR `#4`, ELEVATOR & RAMPED CORR. `#305`
# =============================================================================

def _add_microfilm_and_stair4_core(mesh, z_l3: float, z_lobby: float, z_wall_top: float, z_fan_top: float) -> None:
    """
    Build `MICROFILM LIB #311`, the straight `Ray A` North Reading-Room wall (`16-a16 WEST #321A`, `RF-05`)
    with its two birch doors and slatted wood fire-hose cabinet screen (`24-a24` Det. 16), plus
    enclosed `STAIR #4`, `ELEVATOR`, and ramped `CORRIDOR #305` (`05-a5`, `15-a15`).
    """
    plaster = MATERIALS["white_plaster"]
    birch = _furn("birch_wood")
    lino = _furn("black_linoleum")
    hemlock = _furn("hemlock_slat")
    bronze = MATERIALS["mullion_bronze"]
    conc = as_concrete(MATERIALS["concrete"])
    y_g4 = G.GRID_Y["4"]  # -21'-6"
    y_g6 = G.GRID_Y["6"]  #   0'-0"

    # 1. Straight `Ray A` North Wall separating `MICROFILM #311` & `CORRIDOR #305` from West Fan Reading Room (`RF-05`, `16-a16 WEST #321A`)
    p_a0 = G.WELL_COLS_FT["South_W1"]   # (-56.17, +6.98)
    p_a1 = G.PT_A_INNER_JUNC            # (-80.83, +12.11)
    dx_a, dy_a = p_a1[0] - p_a0[0], p_a1[1] - p_a0[1]
    L_a = math.hypot(dx_a, dy_a)
    ux_a, uy_a = dx_a / L_a, dy_a / L_a
    ang_a = math.degrees(math.atan2(dy_a, dx_a))
    # Reading-room-facing (+Y / North) normal
    nx_a, ny_a = -uy_a, ux_a
    if ny_a < 0.0:
        nx_a, ny_a = -nx_a, -ny_a

    def pt_a(s: float) -> tuple[float, float]:
        return (p_a0[0] + s * ux_a, p_a0[1] + s * uy_a)

    # Two birch doors along Ray A wall (`RF-05` & `16-a16 WEST #321A`):
    #   Door 1 (s = 3.2..6.4 ft): into `MICROFILM LIB #311` (just west of column `South_W1`)
    #   Door 2 (s = 18.2..21.4 ft): into `CORRIDOR #305` / Elevator Lobby
    z_head = z_l3 + 2.13
    wall_runs = [(0.0, 3.2), (6.4, 18.2), (21.4, L_a)]
    for sa, sb in wall_runs:
        add_wall_strip_ft(mesh, [pt_a(sa), pt_a(sb)], 0.56, z_l3, z_fan_top, plaster)
    for da, db in ((3.2, 6.4), (18.2, 21.4)):
        add_wall_strip_ft(mesh, [pt_a(da), pt_a(db)], 0.56, z_head, z_fan_top, plaster)
        dmid = pt_a(0.5 * (da + db))
        add_oriented_box_ft(mesh, pt_a(da + 0.08), 0.16, 0.64, ang_a, z_l3, z_head, birch)
        add_oriented_box_ft(mesh, pt_a(db - 0.08), 0.16, 0.64, ang_a, z_l3, z_head, birch)
        add_oriented_box_ft(mesh, dmid, (db - da) - 0.34, 0.16, ang_a, z_l3 + 0.02, z_head - 0.06, birch)

    # Slatted Wood Fire Hose Cabinet Screen (`24-a24` Det. 16, `16-a16 WEST #321A`, visible in `RF-05`!)
    fhc_c = pt_a(10.8)
    fhc_face = (fhc_c[0] + 0.32 * nx_a, fhc_c[1] + 0.32 * ny_a)
    add_oriented_box_ft(mesh, fhc_face, 2.40, 0.14, ang_a, z_l3 + 1.05, z_l3 + 2.05, birch)
    for k_f in range(9):
        sf = 9.75 + k_f * 0.26
        pf = pt_a(sf)
        add_oriented_box_ft(mesh, (pf[0] + 0.40 * nx_a, pf[1] + 0.40 * ny_a), 0.09, 0.10, ang_a, z_l3 + 1.05, z_l3 + 2.05, hemlock)

    # 2. `MICROFILM LIB #311` South (`Y = -21.5`) & West (`X = -67.5`) Enclosing Walls (`05-a5`, `15-a15`)
    _add_partition_with_door_ft(
        mesh,
        (-67.50, y_g4),
        (-46.80, y_g4),
        door_frac=0.22,
        door_w_ft=3.00,
        z_fl=z_lobby,
        z_top=z_wall_top,
        wall_mat=plaster,
        thick_ft=0.52,
    )
    add_wall_strip_ft(mesh, [(-67.50, y_g4), (-46.80, y_g4)], 0.52, z_l3, z_lobby + 0.005, plaster)
    # West wall of Microfilm #311 separating it from Stair #4 (runs north to meet Ray A at X = -67.5, Y = +9.33)
    y_ray_a_675 = p_a0[1] + (-67.50 - p_a0[0]) * (dy_a / dx_a)
    add_wall_strip_ft(mesh, [(-67.50, y_g4), (-67.50, y_ray_a_675)], 0.48, z_l3, z_wall_top, plaster)
    # Microfilm reader carrel tables inside Microfilm #311
    for mx_t in (-53.0, -61.0):
        add_oriented_box_ft(mesh, (mx_t, -9.0), 4.5, 9.5, 0.0, z_l3 + 0.72, z_l3 + 0.76, birch)
        add_oriented_box_ft(mesh, (mx_t, -9.0), 4.3, 9.3, 0.0, z_l3 + 0.76, z_l3 + 0.775, lino)

    # 3. Enclosed `STAIR #4` (`X = -73.5..-67.5, Y = -21.5..+2.0`), `ELEVATOR` (`X = -86.5..-80.8`) & Ramped `CORRIDOR #305`
    add_wall_strip_ft(mesh, [(-73.50, y_g4), (-73.50, 2.20)], 0.48, z_l3, z_wall_top, plaster)
    _add_partition_with_door_ft(
        mesh,
        (-73.50, 2.20),
        (-67.50, 2.20),
        door_frac=0.50,
        door_w_ft=3.10,
        z_fl=z_l3,
        z_top=z_wall_top,
        wall_mat=plaster,
        thick_ft=0.45,
    )
    add_wall_strip_ft(mesh, [(-73.50, y_g4), (-67.50, y_g4)], 0.48, z_l3, z_wall_top, plaster)
    # Top flight of Stair #4 tucked inside shaft (descending South-to-North into Level 2)
    add_stepped_stair_ft(
        mesh,
        (-70.50, -2.50),
        (-70.50, -17.50),
        width_ft=4.8,
        z_top_m=z_l3,
        z_bot_m=z_l3 - 2.6,
        n_steps=14,
        tread_attrs=MATERIALS["floor_lower"],
        concrete_struct=True,
    )

    # Ramped `CORRIDOR #305` (`X = -80.2..-73.7`, descending from `z_lobby` at Grid 4 down to `z_l3` at Y = -6.5; `15-a15`)
    _add_ramp_wedge_ft(mesh, -80.15, -73.75, y_g4, -6.50, z_l3, z_lobby, z_l3 + 0.015, MATERIALS["floor_lobby"])
    _add_ramp_wedge_ft(mesh, -74.05, -73.75, y_g4, -6.50, z_l3, z_lobby + 0.90, z_l3 + 0.90, plaster)
    # West wall of Corridor #305 along `X = -80.83` (separating Corridor #305 from Cataloging #304 & Elevator)
    add_wall_strip_ft(mesh, [(G.X_ELEV_E, y_g4), (G.X_ELEV_E, -6.50)], 0.52, z_l3, z_wall_top, plaster)
    add_wall_strip_ft(mesh, [(G.X_ELEV_E, y_g6), (G.X_ELEV_E, G.PT_A_INNER_JUNC[1])], 0.56, z_l3, z_fan_top, plaster)

    # Elevator Core (`X = -86.5..-80.8, Y = -6.5..0.0`) with bronze hoistway door opening East into Corridor #305
    add_wall_strip_ft(mesh, [(-86.50, -6.50), (-86.50, -0.70), (G.X_ELEV_E, -0.70)], 0.58, z_l3, z_wall_top, conc)
    add_wall_strip_ft(mesh, [(-86.50, -6.50), (G.X_ELEV_E, -6.50)], 0.58, z_l3, z_wall_top, conc)
    add_wall_strip_ft(mesh, [(G.X_ELEV_E, -6.50), (G.X_ELEV_E, -0.70)], 0.55, z_l3 + 2.13, z_wall_top, conc)
    add_oriented_box_ft(mesh, (G.X_ELEV_E, -3.60), 0.24, 3.60, 0.0, z_l3, z_l3 + 2.13, bronze)


# =============================================================================
# C. FRONT OFFICES SEPARATION: CORRIDOR `#306` & WEST/SW OFFICES `#300–#312`
# =============================================================================

def _add_west_front_offices(mesh, z_lobby: float, z_wall_top: float) -> None:
    """
    Construct Aalto's complete Front Office & Technical Wing separation (`05-a5`, `15-a15`, `20-a20`):
      1. Lobby-to-Front-Offices full-height bronze & `1/4"` plate-glass door screen at `X = -34.5` (`CORRIDOR #306 EAST`)
      2. South-West Administrative Front Offices (`SECRETARY #307`, `LIBRARIAN #308`, `REST #309`, `STAFF #310`, `JANITOR #312`)
         with clerical wire-glass reception wall along `CORRIDOR #306` & clerestory transom between Secretary & Librarian
      3. North-West Technical Offices (`CATALOGING #304` with clerical transom ribbon onto Corridor `#306`,
         `REPRODUCTION #303`, `DARK ROOM #300`, `PRINT ROOM #301`, `MICROFILM LAB #302`)
    """
    plaster = MATERIALS["white_plaster"]
    birch = _furn("birch_wood")
    lino = _furn("black_linoleum")
    bronze = MATERIALS["mullion_bronze"]
    glass = MATERIALS["glass_clear"]

    y_g6_in = G.GRID_Y["6"] - 0.72    #  -0.72 ft (inside North Cataloging brick wall)
    y_g4 = G.GRID_Y["4"]              # -21.50 ft (Corridor #306 North wall)
    y_g3 = G.GRID_Y["3"]              # -29.00 ft (Corridor #306 South wall / West Wing South wall)
    y_g2_in = G.GRID_Y["2"] + 0.72    # -50.95 ft (inside South Office louvered window wall)
    x_step_in = G.X_SOUTH_STEP + 0.72 # -90.45 ft (inside West patio wall of Librarian/Secretary)
    x_w_in = G.X_WEST_WING + 0.72     # -128.70 ft (inside West Wing exterior brick wall)
    x_rest_w = -54.00                 # West face of existing Restrooms 313/314 in south_wing_interiors.py
    z_fl = z_lobby + 0.004
    z_door_top = z_lobby + 2.13

    # 1. Lobby-to-Front-Office Corridor `#306` Glazed Bronze Door & Sidelight Partition (`X = -34.5`, `15-a15 CORRIDOR #306 EAST`)
    x_sep = -34.50
    y_s0, y_s1 = y_g3, y_g4
    add_oriented_box_ft(mesh, (x_sep, 0.5 * (y_s0 + y_s1)), 0.30, y_s1 - y_s0, 0.0, z_wall_top - 0.06, z_wall_top, bronze)
    add_oriented_box_ft(mesh, (x_sep, 0.5 * (y_s0 + y_s1)), 0.30, y_s1 - y_s0, 0.0, z_door_top, z_door_top + 0.07, bronze)
    add_oriented_box_ft(mesh, (x_sep, 0.5 * (y_s0 + y_s1)), 0.28, y_s1 - y_s0, 0.0, z_fl, z_fl + 0.04, bronze)
    for my in (y_s0 + 0.15, -25.60, -22.50, y_s1 - 0.15):
        add_oriented_box_ft(mesh, (x_sep, my), 0.30, 0.22, 0.0, z_fl, z_wall_top, bronze)
    # Transom glass across full 7'-6" corridor width
    add_oriented_box_ft(mesh, (x_sep, 0.5 * (y_s0 + y_s1)), 0.05, (y_s1 - y_s0) - 0.35, 0.0, z_door_top + 0.07, z_wall_top - 0.06, glass)
    # Glazed sidelight (south half) + single bronze-framed plate-glass door (north half)
    add_oriented_box_ft(mesh, (x_sep, -27.30), 0.22, 3.10, 0.0, z_fl + 0.04, z_fl + 0.36, bronze)
    add_oriented_box_ft(mesh, (x_sep, -27.30), 0.05, 3.10, 0.0, z_fl + 0.36, z_door_top, glass)
    add_oriented_box_ft(mesh, (x_sep, -24.05), 0.18, 2.90, 0.0, z_fl + 0.04, z_fl + 0.28, bronze)
    add_oriented_box_ft(mesh, (x_sep, -24.05), 0.18, 2.90, 0.0, z_door_top - 0.12, z_door_top, bronze)
    add_oriented_box_ft(mesh, (x_sep, -24.05), 0.05, 2.50, 0.0, z_fl + 0.28, z_door_top - 0.12, glass)

    # 2. South-West Administrative Front Offices (`Y = -50.95..-29.00`, `X = -90.45..-54.00`)
    y_off_mid = -38.50  # Divides Secretary/Janitor/Rest (North) from Librarian/Staff Room (South)
    x_lib_e = -72.50    # Structural column line dividing Librarian/Secretary (West) from Staff/Closets (East)

    # Corridor #306 South Wall (`Y = -29.0`):
    #   A) `SECRETARY #307` Glazed Clerical Reception Wall (`X = -90.45..-72.50`, `15-a15 SECRETARY #307 NORTH`)
    _add_partition_with_door_ft(
        mesh,
        (x_step_in, y_g3),
        (x_lib_e, y_g3),
        door_frac=0.78,
        door_w_ft=3.00,
        z_fl=z_fl,
        z_top=z_wall_top,
        wall_mat=plaster,
        thick_ft=0.44,
        door_glass_upper=True,
        transom_band=(z_lobby + 1.05, z_lobby + 2.48),  # Wide glazed reception window looking into Corridor #306!
    )
    #   B) `REST #309` & `JANITOR #312` Corridor Wall (`X = -72.50..-54.00`, `15-a15 CORRIDOR #306 SOUTH`)
    _add_partition_with_door_ft(
        mesh,
        (x_lib_e, y_g3),
        (-63.25, y_g3),
        door_frac=0.45,
        door_w_ft=2.85,
        z_fl=z_fl,
        z_top=z_wall_top,
        wall_mat=plaster,
        thick_ft=0.44,
    )
    _add_partition_with_door_ft(
        mesh,
        (-63.25, y_g3),
        (x_rest_w, y_g3),
        door_frac=0.55,
        door_w_ft=2.85,
        z_fl=z_fl,
        z_top=z_wall_top,
        wall_mat=plaster,
        thick_ft=0.44,
    )

    # Divider between `SECRETARY #307` and `LIBRARIAN #308` (`Y = -38.50`, `X = -90.45..-72.50`)
    # Features high `3/16" WIRE GLASS` clerestory transom ribbon (`15-a15 LIBRARIAN #308 NORTH` & `SECRETARY #307 SOUTH`)
    _add_partition_with_door_ft(
        mesh,
        (x_step_in, y_off_mid),
        (x_lib_e, y_off_mid),
        door_frac=0.80,
        door_w_ft=3.00,
        z_fl=z_fl,
        z_top=z_wall_top,
        wall_mat=plaster,
        thick_ft=0.42,
        door_glass_upper=True,
        transom_band=(z_lobby + 2.13, z_lobby + 2.66),
    )
    # Divider between `REST #309` / `JANITOR #312` and `STAFF ROOM #310` (`Y = -38.50`, `X = -72.50..-54.00`)
    _add_partition_with_door_ft(
        mesh,
        (x_lib_e, y_off_mid),
        (x_rest_w, y_off_mid),
        door_frac=0.22,
        door_w_ft=2.90,
        z_fl=z_fl,
        z_top=z_wall_top,
        wall_mat=plaster,
        thick_ft=0.42,
    )
    # North–South cross-walls dividing Librarian/Staff (`X = -72.50`) and Rest/Janitor (`X = -63.25`)
    _add_partition_with_door_ft(
        mesh,
        (x_lib_e, y_g2_in),
        (x_lib_e, y_off_mid),
        door_frac=0.50,
        door_w_ft=2.90,
        z_fl=z_fl,
        z_top=z_wall_top,
        wall_mat=plaster,
        thick_ft=0.42,
    )
    add_wall_strip_ft(mesh, [(x_lib_e, y_off_mid), (x_lib_e, y_g3)], 0.42, z_fl, z_wall_top, plaster)
    add_wall_strip_ft(mesh, [(-63.25, y_off_mid), (-63.25, y_g3)], 0.40, z_fl, z_wall_top, plaster)

    # Front Office Desks & Seating (`LIBRARIAN #308`, `SECRETARY #307`, `STAFF ROOM #310`)
    for dx_o, dy_o, w_o, d_o, rot_o in (
        (-81.5, -44.8, 6.0, 3.0, 0.0),   # Head Librarian #308 executive desk
        (-82.5, -33.6, 5.4, 2.6, 0.0),   # Secretary #307 reception desk
        (-63.2, -44.8, 6.4, 3.2, 0.0),   # Staff Room #310 lounge/conference table
    ):
        add_oriented_box_ft(mesh, (dx_o, dy_o), w_o, d_o, rot_o, z_lobby + 0.72, z_lobby + 0.76, birch)
        add_oriented_box_ft(mesh, (dx_o, dy_o), w_o - 0.25, d_o - 0.25, rot_o, z_lobby + 0.76, z_lobby + 0.775, lino)
        for sx_p in (-w_o * 0.36, w_o * 0.36):
            add_oriented_box_ft(mesh, (dx_o + sx_p, dy_o), 1.1, d_o - 0.35, rot_o, z_lobby, z_lobby + 0.72, birch)
        add_artek_chair_69(mesh, (dx_o, dy_o + d_o * 0.85), -90.0, z_lobby)
        add_artek_chair_69(mesh, (dx_o, dy_o - d_o * 0.85), 90.0, z_lobby)

    # 3. North-West Technical & Cataloging Offices (`X = -128.70..-80.83`, `Y = -28.25..-0.72`)
    x_cat_w = -104.50  # Divides `CATALOGING #304` (East) from `REPRODUCTION #303` (West)
    x_lab_e = -117.50  # Divides `REPRODUCTION #303` (East) from Darkroom/Print/Lab suite (West)

    # `CATALOGING #304` South Wall (`Y = -21.50`, `X = -104.50..-80.83`) with clerical `1/4" WIRE GLASS` transom ribbon (`15-a15`)
    _add_partition_with_door_ft(
        mesh,
        (x_cat_w, y_g4),
        (G.X_ELEV_E, y_g4),
        door_frac=0.82,
        door_w_ft=3.10,
        z_fl=z_fl,
        z_top=z_wall_top,
        wall_mat=plaster,
        thick_ft=0.45,
        transom_band=(z_lobby + 2.13, z_lobby + 2.66),
    )
    # `CATALOGING #304` / `REPRODUCTION #303` divider (`X = -104.50`, `Y = -28.25..-0.72`)
    _add_partition_with_door_ft(
        mesh,
        (x_cat_w, y_g4),
        (x_cat_w, y_g6_in),
        door_frac=0.22,
        door_w_ft=3.00,
        z_fl=z_fl,
        z_top=z_wall_top,
        wall_mat=plaster,
        thick_ft=0.44,
    )
    # Doorway closing west end of `CORRIDOR #306` into `REPRODUCTION #303` (`X = -104.50`, `Y = -28.25..-21.50`)
    _add_partition_with_door_ft(
        mesh,
        (x_cat_w, y_g3 + 0.72),
        (x_cat_w, y_g4),
        door_frac=0.50,
        door_w_ft=3.10,
        z_fl=z_fl,
        z_top=z_wall_top,
        wall_mat=plaster,
        thick_ft=0.44,
    )
    # `REPRODUCTION #303` / West Darkroom Suite wall (`X = -117.50`, `Y = -28.25..-0.72`) + 3 stacked labs (`300`, `301`, `302`)
    for ya, yb in ((y_g3 + 0.72, -18.50), (-18.50, -9.50), (-9.50, y_g6_in)):
        _add_partition_with_door_ft(
            mesh,
            (x_lab_e, ya),
            (x_lab_e, yb),
            door_frac=0.48,
            door_w_ft=2.80,
            z_fl=z_fl,
            z_top=z_wall_top,
            wall_mat=plaster,
            thick_ft=0.42,
        )
    add_wall_strip_ft(mesh, [(x_w_in, -18.50), (x_lab_e, -18.50)], 0.42, z_fl, z_wall_top, plaster)
    add_wall_strip_ft(mesh, [(x_w_in, -9.50), (x_lab_e, -9.50)], 0.42, z_fl, z_wall_top, plaster)

    # Cataloging & Reproduction Worktables
    for wx, wy in ((-92.5, -10.5), (-92.5, -16.2), (-111.0, -13.0)):
        add_oriented_box_ft(mesh, (wx, wy), 8.5, 3.2, 0.0, z_lobby + 0.72, z_lobby + 0.76, birch)
        add_oriented_box_ft(mesh, (wx, wy), 8.2, 2.9, 0.0, z_lobby + 0.76, z_lobby + 0.775, lino)
        for sx_t in (-3.6, 3.6):
            add_oriented_box_ft(mesh, (wx + sx_t, wy), 0.22, 2.6, 0.0, z_lobby, z_lobby + 0.72, birch)


# =============================================================================
# D. EAST FRONT OFFICE (`CIRC. LIBRARIAN #322` & `STORAGE #323`) CURVED GLAZED SCREEN
# =============================================================================

def _add_east_front_office_separation(mesh, z_l3: float, z_wall_top: float) -> None:
    """
    Replaces opaque plaster around `CIRC. LIBRARIAN #322` with Alvar Aalto's authentic
    `24-a24` Details 1–20 & 39 curved glazed + open vertical wood-slat screen (`CD-05`, `CD-06`,
    `RF-01`, `RF-07`), strictly confined to the curved Entry throat (ZERO slats across the straight
    diagonal Director's / Circ. Librarian's glass wall & door, per `control_glass_wide.jpg`,
    `RF-01`, `RF-07`), plus the clerestory-transom divider to `PERIODICALS LOUNGE #324` and
    enclosed triangular `STORAGE #323` (`05-a5`, `16-a16`).
    """
    plaster = MATERIALS["white_plaster"]
    birch = _furn("birch_wood")
    hemlock = _furn("hemlock_slat")
    lino = _furn("black_linoleum")
    bronze = MATERIALS["mullion_bronze"]
    glass = MATERIALS["glass_clear"]

    # 1. Curved `CIRC. LIBRARIAN #322` Throat Partition (`(18.2, -5.0) -> PT_EAST_THROAT (15.8, +3.6)`)
    #    Meets the East Entry white-brick wall flush at `(18.2, -5.0)` (`CD-06`) and curves around to
    #    the corner mullion `PT_EAST_THROAT`. White wainscot (`0.10..0.85 m`) + clear glass up to the
    #    slatted wood ceiling underside (`2.82 m`) in dark steel mullions + freestanding open vertical
    #    wood-slat privacy screen ONLY on this curved throat (`24-a24` Det. 20/39, `CD-05/06`, `RF-01/07`).
    throat_ctrl = [(18.2, -5.0), (17.7, -2.8), (17.1, -0.8), (16.4, 1.4), G.PT_EAST_THROAT]
    throat_pts = _catmull_rom_2d(throat_ctrl, n_sub=4)

    # Lower white wainscot with black base, full-height glazing to slatted drum bottom (`2.82 m`),
    # and concealed upper plaster plenum bulkhead (`2.82..z_wall_top`).
    z_glass_top = z_l3 + 2.82
    add_wall_strip_ft(mesh, throat_pts, 0.36, z_l3, z_l3 + 0.10, lino)
    add_wall_strip_ft(mesh, throat_pts, 0.36, z_l3 + 0.10, z_l3 + 0.85, plaster)
    add_wall_strip_ft(mesh, throat_pts, 0.40, z_l3 + 0.85, z_l3 + 0.90, bronze)
    add_wall_strip_ft(mesh, throat_pts, 0.08, z_l3 + 0.90, z_glass_top - 0.05, glass)
    add_wall_strip_ft(mesh, throat_pts, 0.38, z_glass_top - 0.05, z_glass_top, bronze)
    add_wall_strip_ft(mesh, throat_pts, 0.42, z_glass_top, z_wall_top, plaster)

    # Slim dark steel vertical mullions at chord joints along the curved throat
    for k_m in range(0, len(throat_pts), 4):
        mx, my = throat_pts[k_m]
        k_prev = max(0, k_m - 1)
        k_next = min(len(throat_pts) - 1, k_m + 1)
        ang_m = math.degrees(
            math.atan2(
                throat_pts[k_next][1] - throat_pts[k_prev][1],
                throat_pts[k_next][0] - throat_pts[k_prev][0],
            )
        )
        add_oriented_box_ft(mesh, (mx, my), 0.14, 0.38, ang_m, z_l3 + 0.06, z_glass_top, bronze)

    # Open standoff vertical wood-slat screen (`24-a24` Det. 20 & 39, `CD-05/06`, `RF-01/07`)
    # strictly outside the curved Entry throat — stops cleanly at corner mullion `PT_EAST_THROAT`
    # and leaves an open band of clear glass (`2.54..2.82 m`) directly below the slatted wood ceiling!
    cum = [0.0]
    for i in range(1, len(throat_pts)):
        cum.append(cum[-1] + math.hypot(throat_pts[i][0] - throat_pts[i - 1][0], throat_pts[i][1] - throat_pts[i - 1][1]))
    tot_l = cum[-1]
    n_slats = 26
    rod_pts: list[tuple[float, float]] = []
    for k in range(n_slats):
        td = 0.12 + (tot_l - 0.24) * (k / (n_slats - 1))
        idx = 0
        while idx < len(cum) - 2 and cum[idx + 1] < td:
            idx += 1
        seg = max(1e-6, cum[idx + 1] - cum[idx])
        t = (td - cum[idx]) / seg
        px = throat_pts[idx][0] + t * (throat_pts[idx + 1][0] - throat_pts[idx][0])
        py = throat_pts[idx][1] + t * (throat_pts[idx + 1][1] - throat_pts[idx][1])
        dx = throat_pts[idx + 1][0] - throat_pts[idx][0]
        dy = throat_pts[idx + 1][1] - throat_pts[idx][1]
        ll = max(1e-6, math.hypot(dx, dy))
        nx, ny = dy / ll, -dx / ll
        if nx > 0.0:
            nx, ny = -nx, -ny
        ang = math.degrees(math.atan2(dy, dx))
        sx, sy = px + 0.36 * nx, py + 0.36 * ny
        if k % 3 == 0 or k == n_slats - 1:
            rod_pts.append((sx, sy))
        add_oriented_box_ft(mesh, (sx, sy), 0.12, 0.14, ang, z_l3 + 0.80, z_l3 + 2.54, hemlock)
    # Two horizontal dark-steel spacer rods tying the curved throat slats together (`24-a24` Det. 20)
    for z_sp in (z_l3 + 0.96, z_l3 + 2.42):
        add_wall_strip_ft(mesh, rod_pts, 0.06, z_sp - 0.02, z_sp + 0.02, bronze)

    # 2. Divider between `CIRC. LIBRARIAN #322` & `PERIODICALS LOUNGE #324` + Enclosed `STORAGE #323` (`05-a5`, `16-a16`)
    #    NW anchor `(23.14, 10.26)` meets the exact Bay 2/3 mullion on the East diagonal wall (`05-a5`, `RF-07`,
    #    `control_glass_wide.jpg`: 1 glazed bay NE of Door #322 and 2 glazed bays SW of Door #324).
    _add_partition_with_door_ft(
        mesh,
        (23.14, 10.26),
        (35.20, -5.00),
        door_frac=0.58,
        door_w_ft=3.00,
        z_fl=z_l3,
        z_top=z_wall_top,
        wall_mat=plaster,
        thick_ft=0.42,
        transom_band=(z_l3 + 2.13, z_l3 + 2.78),  # High clear-glass clerestory transom (`16-a16`)
    )
    # Enclosed triangular `STORAGE #323` closet tucked inside SE corner of Circ. Librarian #322 (`05-a5`)
    _add_partition_with_door_ft(
        mesh,
        (28.50, -5.00),
        (28.50, 3.48),
        door_frac=0.45,
        door_w_ft=2.80,
        z_fl=z_l3,
        z_top=z_wall_top,
        wall_mat=plaster,
        thick_ft=0.40,
    )
    # South rear wall of Circ. Librarian #322 & Periodicals Lounge #324 (`Y = -5.0`, with staff exit door at X = 42.8..46.3)
    add_wall_strip_ft(mesh, [(18.20, -5.00), (42.80, -5.00)], 0.45, z_l3, z_wall_top, plaster)
    add_wall_strip_ft(mesh, [(46.30, -5.00), (G.X_LOUNGE_E - 0.60, -5.00)], 0.45, z_l3, z_wall_top, plaster)
    add_wall_strip_ft(mesh, [(42.80, -5.00), (46.30, -5.00)], 0.45, z_l3 + 2.15, z_wall_top, plaster)
    add_oriented_box_ft(mesh, (44.55, -5.00), 3.30, 0.16, 0.0, z_l3 + 0.02, z_l3 + 2.13, birch)


def populate_front_offices_and_ref(mesh) -> None:
    """Populate Layer 4 (`4_Level_3_Reading_Room`) with Reference Area wavy wall & all Front Office separations."""
    z_l3 = m_ft(G.Z_L3_FT)
    z_lobby = m_ft(G.Z_LOBBY_FT)
    z_wall_top = m_ft(G.Z_SOUTH_CEIL_FT) - 0.01   # +3.178 m (flush under South Wing ceiling)
    z_fan_top = m_ft(G.Z_FAN_CEIL_FT) - 0.01      # +3.444 m (flush under Main Fan ceiling)

    _add_reference_area_and_wavy_wall(mesh, z_l3, z_lobby, z_wall_top, z_fan_top)
    _add_microfilm_and_stair4_core(mesh, z_l3, z_lobby, z_wall_top, z_fan_top)
    _add_west_front_offices(mesh, z_lobby, z_wall_top)
    _add_east_front_office_separation(mesh, z_l3, z_wall_top)
