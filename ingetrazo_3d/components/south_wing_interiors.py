"""
Alvar Aalto South Wing Interior Architecture (Mount Angel Abbey Library, 1970).

Populates Layer 4 (``4_Level_3_Reading_Room``) with Alvar Aalto's South Entrance
Wing interior architecture reconciled against archival construction drawings
AND November 20, 2026 on-site photographs (``Dossier 01``):

- Sheet 05-a5 (Main Level 3 Floor Plan)
- Sheet 10-a10 (Reflected Ceiling Plan Level #3 — Lobby luminaires & Auditorium canopy)
- Sheet 16-a16 (Interior Elevations — Lobby 317, Entry Area 318, Auditorium 327, AV Booth 328)
- Sheet 17-a17 (Wall Sections & Section 4 through Rare Book & Meeting Room)
- Sheet 23-a23 (Stairs, Elevator & Auditorium Details)
- Sheet 24-a24 (Glazed Airlock Screen, Wood Screens & Millwork Details)
- Sheet 28-a27 (Restrooms 314 & 315 Layouts, Screen Elevations & Entry Canopy)
- Site Photos: ``LV-01..10``, ``AU-01..11``, ``EX-05/08..13``

Architectural Elements:

1. Glazed Vestibule 316 Inner Screen (``Y = -51'-8"``, ``X = -18.5..0.0 ft``):
   3 single dark-bronze glazed entry doors separated by narrow fixed sidelights + transom glass (``LV-01``).
2. Grid 4 Glazed Lobby-to-Entry Partition (``Y = -21'-6"``, ``X = -17.5..+16.5 ft``):
   Full-width 6-bay dark-bronze storefront partition with center glazed doors, bronze pulls,
   continuous clerestory transom glass, and freestanding sloped birch rare-book display vitrine (``LV-04..07``).
3. Lobby 317 Ceiling 3×3 Aalto Tiered Concentric-Ring Luminaires (``10-a10``, ``LV-01..03``).
4. Restrooms 314 & 315 + Freestanding ~6'-6" Serpentine S-Curved Birch Coat-Rack Screen (``05-a5``, ``LV-02/03/08/09``).
5. Chair Storage 341 & Rare Book Vault 342 (``30-f2``, ``05-a5``).
6. Auditorium 327 (Rare Book & Meeting Room):

   - Splayed fluted-concrete West wall with double birch entry doors (``AU-08/09``).
   - Continuous sweeping curved vertical-batten natural-birch North / AV Booth 328 wall (``16-a16``, ``AU-04..08``).
   - Quarter-circle SE birch stage backed by Aalto's flared cantilevered horizontal-slat acoustic shell (``16-a16``, ``AU-01..03``),
     plus birch lectern and black grand piano.
   - Free-form floating open slatted-wood acoustic ceiling canopy (``10-a10``, ``AU-01..06/11``) with curved dark
     divider ribs inside a white plaster perimeter soffit, hung with Aalto white flat-ring stem pendants.
   - Concentric rows of Artek bent-birch woven-webbing chairs facing the SE stage (``AU-10``).

All elements are constructed as 100% watertight 2-manifold solids (``unpaired == 0``).
"""

from __future__ import annotations

import math

from phiarchitect.mountangel.vectors import (
    AaltoGeometry as G,
)
from phiarchitect.mountangel.vectors import (
    arc_pts,
)

from .aalto_bookcases import add_aalto_bookcase_ft
from .primitives import (
    MATERIALS,
    add_aalto_door_pull_ft,
    add_aalto_door_pushbar_ft,
    add_arc_band_ft,
    add_cylinder_ft,
    add_extruded_polygon_ft,
    add_oriented_box_ft,
    add_wall_strip_ft,
    m_ft,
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


def _clip_horiz_line_to_poly(y: float, poly: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Return sorted horizontal (x0, x1) span segments of y = const inside a simple 2D polygon."""
    xs: list[float] = []
    n = len(poly)
    for i in range(n):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % n]
        if (y0 <= y < y1) or (y1 <= y < y0):
            t = (y - y0) / (y1 - y0)
            xs.append(x0 + t * (x1 - x0))
    xs.sort()
    spans: list[tuple[float, float]] = []
    for k in range(0, len(xs) - 1, 2):
        if xs[k + 1] - xs[k] > 0.35:
            spans.append((xs[k], xs[k + 1]))
    return spans


# =============================================================================
# A. GLAZED INNER VESTIBULE 316 SCREEN (3 SINGLE DOORS + SIDELIGHTS; `LV-01`)
# =============================================================================

def _add_glazed_vestibule_screen(mesh, z_lobby: float, z_head: float) -> None:
    """
    Interior glazed Vestibule 316 airlock box projecting **INWARD into Lobby 317**
    from Grid 2 (`Y = -51'-8"`) to `Y = -44'-2"` (`7'-6"` deep inside the Lobby, `X = -18.5..0.0 ft`),
    matching `Sheet 05-a5`, `LV-01`, `LV-02`, and `EX-20`:
      - North inner screen (`Y = y_g2 + 7.5`): 3 single dark-bronze glazed entry doors (~3'-0" wide)
        separated by narrow fixed sidelights + full-width upper transom glass + curved bronze pull handles.
      - East (`X = 0.0`) & West (`X = -18.5`) full-height bronze-framed glass side walls enclosing
        Vestibule 316 cleanly inside Lobby 317, plus 2 dark ceiling downlight cans (`LV-01`).
    """
    bronze = MATERIALS["mullion_bronze"]
    glass = MATERIALS["glass_clear"]
    glow = _furn("lamp_glow", emissive=True)
    z_door_top = z_lobby + 2.13
    y_s = G.GRID_Y["2"]
    y_c = y_s + 7.5  # -44.17 ft — projects INWARD into Lobby 317!
    x_v0, x_v1 = -18.5, 0.0
    span_w = x_v1 - x_v0
    x_mid = 0.5 * (x_v0 + x_v1)

    # 1. East & West Interior Glazed Side Return Walls (`Y = y_s .. y_c`, `LV-01`, `LV-02`)
    y_side_mid = 0.5 * (y_s + y_c)
    side_len = y_c - y_s
    for sx in (x_v0, x_v1):
        add_oriented_box_ft(mesh, (sx, y_side_mid), 0.24, side_len, 0.0, z_lobby, z_lobby + 0.34, bronze)
        add_oriented_box_ft(mesh, (sx, y_side_mid), 0.26, side_len, 0.0, z_door_top, z_door_top + 0.07, bronze)
        add_oriented_box_ft(mesh, (sx, y_side_mid), 0.26, side_len, 0.0, z_head - 0.05, z_head, bronze)
        add_oriented_box_ft(mesh, (sx, y_side_mid), 0.05, side_len - 0.36, 0.0, z_lobby + 0.34, z_door_top, glass)
        add_oriented_box_ft(mesh, (sx, y_side_mid), 0.05, side_len - 0.36, 0.0, z_door_top + 0.07, z_head - 0.05, glass)
        add_oriented_box_ft(mesh, (sx, y_side_mid), 0.24, 0.22, 0.0, z_lobby, z_head, bronze)

    # 2 dark cylindrical ceiling downlight cans inside Vestibule 316 (`LV-01`, `LV-02`)
    for cx_can in (-13.6, -4.9):
        add_cylinder_ft(mesh, (cx_can, y_c - 1.2), 0.24, z_head - 0.28, z_head, bronze, sides=12)
        add_cylinder_ft(mesh, (cx_can, y_c - 1.2), 0.18, z_head - 0.29, z_head - 0.26, glow, sides=10)

    # 2. Inner North Vestibule Screen (`Y = y_c`)
    add_oriented_box_ft(mesh, (x_mid, y_c), span_w, 0.34, 0.0, z_head - 0.05, z_head, bronze)
    add_oriented_box_ft(mesh, (x_mid, y_c), span_w, 0.34, 0.0, z_door_top, z_door_top + 0.07, bronze)
    add_oriented_box_ft(mesh, (x_mid, y_c), span_w, 0.34, 0.0, z_lobby, z_lobby + 0.035, bronze)

    # Vertical mullions dividing: sidelight | Door 1 | sidelight | Door 2 | sidelight | Door 3 | sidelight
    mullion_xs = (-18.5, -16.8, -13.6, -10.85, -7.65, -4.9, -1.7, 0.0)
    for mx in mullion_xs:
        is_major = mx in (-18.5, -12.22, -6.27, 0.0)
        add_oriented_box_ft(mesh, (mx, y_c), 0.30 if is_major else 0.22, 0.34, 0.0, z_lobby, z_head, bronze)

    # Upper transom glass panels across 3 main structural bays
    for bx0, bx1 in ((-18.3, -12.35), (-12.1, -6.4), (-6.15, -0.2)):
        add_oriented_box_ft(mesh, (0.5 * (bx0 + bx1), y_c), bx1 - bx0, 0.05, 0.0, z_door_top + 0.07, z_head - 0.05, glass)

    # 3 single glazed doors + 4 narrow fixed sidelight panels
    door_spans = ((-16.8, -13.6), (-10.85, -7.65), (-4.9, -1.7))
    side_spans = ((-18.5, -16.8), (-13.6, -10.85), (-7.65, -4.9), (-1.7, 0.0))

    for sx0, sx1 in side_spans:
        w = (sx1 - sx0) - 0.28
        cx = 0.5 * (sx0 + sx1)
        if w > 0.2:
            add_oriented_box_ft(mesh, (cx, y_c), w, 0.22, 0.0, z_lobby + 0.035, z_lobby + 0.34, bronze)
            add_oriented_box_ft(mesh, (cx, y_c), w, 0.05, 0.0, z_lobby + 0.34, z_door_top, glass)

    for dx0, dx1 in door_spans:
        leaf_w = (dx1 - dx0) - 0.24
        cx = 0.5 * (dx0 + dx1)
        x_stile_w = cx - leaf_w * 0.44
        x_stile_e = cx + leaf_w * 0.44
        add_oriented_box_ft(mesh, (cx, y_c), leaf_w, 0.20, 0.0, z_lobby + 0.035, z_lobby + 0.34, bronze)
        add_oriented_box_ft(mesh, (cx, y_c), leaf_w, 0.20, 0.0, z_door_top - 0.12, z_door_top, bronze)
        add_oriented_box_ft(mesh, (x_stile_w, y_c), 0.18, 0.20, 0.0, z_lobby + 0.34, z_door_top - 0.12, bronze)
        add_oriented_box_ft(mesh, (x_stile_e, y_c), 0.18, 0.20, 0.0, z_lobby + 0.34, z_door_top - 0.12, bronze)
        add_oriented_box_ft(mesh, (cx, y_c), leaf_w - 0.38, 0.04, 0.0, z_lobby + 0.34, z_door_top - 0.12, glass)
        # Back-to-back Alvar Aalto cast-bronze wing pulls on West latch stile (projecting East over glass,
        # matching `20261120_121148/121150.jpg` — paired cleanly across the glass pane!)
        for fdir in (-1, +1):
            add_aalto_door_pull_ft(
                mesh,
                stile_inner_x_ft=x_stile_w + 0.09,
                door_y_ft=y_c,
                z_floor_m=z_lobby,
                wing_dir_x=+1,
                face_dir_y=fdir,
                door_half_thick_ft=0.10,
                with_lock_cylinder=False,
            )


# =============================================================================
# B. GRID 4 GLAZED LOBBY-TO-ENTRY PARTITION & DISPLAY CASE (`16-a16`, `LV-04..07`)
# =============================================================================

def _add_grid4_lobby_entry_screen(mesh, z_lobby: float, z_head: float) -> None:
    """
    Full-width dark-bronze glazed storefront wall separating Main Lobby 317 from Entry Area 318
    along Grid 4 (`Y = -21'-6"`, `X = -17.5..+16.5 ft`), matching Nov 20, 2026 field-survey photos
    (`20261120_121157`, `121159`, `121202`, `121206`):
      - 5 structural transom bays centered symmetrically on `X = -0.50 ft`:
        * Bay 1 (West outer):   Fixed sidelight + Door 1 (hinged West, pull East, panic bar inside)
        * Bay 2 (West inner):   Fixed sidelight + Door 2 immediately LEFT of display case
                                (hinged West, back-to-back Aalto bronze pulls + lock cylinder East)
        * Bay 3 (Center 7.2'):  Wide fixed picture glass framing Control Counter behind the centered
                                sloped birch rare-book display case (`vc_x = -0.50 ft`)
        * Bay 4 (East inner):   Mirrored Door 3 immediately RIGHT of display case + Fixed sidelight
        * Bay 5 (East outer):   Mirrored Door 4 + Fixed sidelight against East white-brick wall
    """
    bronze = MATERIALS["mullion_bronze"]
    glass = MATERIALS["glass_clear"]
    birch = _furn("birch_wood")
    lino = _furn("black_linoleum")

    y_g4 = G.GRID_Y["4"]
    x0, x1 = -17.50, 16.50
    span_w = x1 - x0
    x_mid = 0.5 * (x0 + x1)  # -0.50 ft
    z_door_top = z_lobby + 2.13

    # Continuous head, transom bar & threshold
    add_oriented_box_ft(mesh, (x_mid, y_g4), span_w, 0.34, 0.0, z_head - 0.05, z_head, bronze)
    add_oriented_box_ft(mesh, (x_mid, y_g4), span_w, 0.34, 0.0, z_door_top, z_door_top + 0.07, bronze)
    add_oriented_box_ft(mesh, (x_mid, y_g4), span_w, 0.34, 0.0, z_lobby, z_lobby + 0.035, bronze)

    # 5 structural transom bays (4 full-height structural mullions + 2 wall jambs)
    bay_edges = (-17.50, -10.80, -4.10, 3.10, 9.80, 16.50)
    for mx in bay_edges:
        add_oriented_box_ft(mesh, (mx, y_g4), 0.28, 0.36, 0.0, z_lobby, z_head, bronze)

    for b in range(5):
        bx0, bx1 = bay_edges[b], bay_edges[b + 1]
        bx = 0.5 * (bx0 + bx1)
        gw = (bx1 - bx0) - 0.28
        # Full-width clear upper transom glass
        add_oriented_box_ft(mesh, (bx, y_g4), gw, 0.05, 0.0, z_door_top + 0.07, z_head - 0.05, glass)

    def _add_grid4_door_bay(
        bx0: float,
        bx1: float,
        *,
        door_on_right: bool,
        with_lock: bool,
        with_panic_bar: bool,
    ) -> None:
        """Build one Grid 4 bay with a 3.04 ft glazed door leaf + adjacent fixed sidelight."""
        d_w = 3.04
        sub_m = 0.20
        inner_x0 = bx0 + 0.14
        inner_x1 = bx1 - 0.14
        if door_on_right:
            # Sidelight on West (left), Door on East (right) — hinged West, Aalto pull on East stile
            d_x1 = inner_x1
            d_x0 = d_x1 - d_w
            sm_x = d_x0 - 0.5 * sub_m
            s_x0 = inner_x0
            s_x1 = sm_x - 0.5 * sub_m
            wing_dir = -1  # wing projects West (-X) over glass from East latch stile
        else:
            # Mirrored: Door on West (left), Sidelight on East (right) — hinged East, Aalto pull on West stile
            d_x0 = inner_x0
            d_x1 = d_x0 + d_w
            sm_x = d_x1 + 0.5 * sub_m
            s_x0 = sm_x + 0.5 * sub_m
            s_x1 = inner_x1
            wing_dir = +1  # wing projects East (+X) over glass from West latch stile

        # Intermediate sub-mullion separating sidelight from door jamb
        add_oriented_box_ft(mesh, (sm_x, y_g4), sub_m, 0.30, 0.0, z_lobby + 0.035, z_door_top, bronze)

        # Fixed sidelight panel
        s_w = s_x1 - s_x0
        if s_w > 0.25:
            s_cx = 0.5 * (s_x0 + s_x1)
            add_oriented_box_ft(mesh, (s_cx, y_g4), s_w, 0.22, 0.0, z_lobby + 0.035, z_lobby + 0.38, bronze)
            add_oriented_box_ft(mesh, (s_cx, y_g4), s_w, 0.05, 0.0, z_lobby + 0.38, z_door_top, glass)

        # Glazed dark-bronze door leaf (exact kickplate, top rail, stiles & clear glass)
        d_cx = 0.5 * (d_x0 + d_x1)
        x_stile_w = d_cx - d_w * 0.44
        x_stile_e = d_cx + d_w * 0.44
        add_oriented_box_ft(mesh, (d_cx, y_g4), d_w, 0.20, 0.0, z_lobby + 0.035, z_lobby + 0.38, bronze)
        add_oriented_box_ft(mesh, (d_cx, y_g4), d_w, 0.20, 0.0, z_door_top - 0.12, z_door_top, bronze)
        add_oriented_box_ft(mesh, (x_stile_w, y_g4), 0.18, 0.20, 0.0, z_lobby + 0.38, z_door_top - 0.12, bronze)
        add_oriented_box_ft(mesh, (x_stile_e, y_g4), 0.18, 0.20, 0.0, z_lobby + 0.38, z_door_top - 0.12, bronze)
        add_oriented_box_ft(mesh, (d_cx, y_g4), d_w - 0.38, 0.04, 0.0, z_lobby + 0.38, z_door_top - 0.12, glass)

        # Authentic Alvar Aalto cast-bronze wing pull on latch stile (Lobby -Y face, plus Entry +Y face on inner doors)
        stile_inner_x = (x_stile_e - 0.09) if wing_dir == -1 else (x_stile_w + 0.09)
        add_aalto_door_pull_ft(
            mesh,
            stile_inner_x_ft=stile_inner_x,
            door_y_ft=y_g4,
            z_floor_m=z_lobby,
            wing_dir_x=wing_dir,
            face_dir_y=-1,
            door_half_thick_ft=0.10,
            with_lock_cylinder=with_lock,
        )
        if with_panic_bar:
            add_aalto_door_pushbar_ft(
                mesh,
                x_left_stile_ft=x_stile_w,
                x_right_stile_ft=x_stile_e,
                door_y_ft=y_g4,
                z_floor_m=z_lobby,
                face_dir_y=+1,
                door_half_thick_ft=0.10,
            )
        else:
            add_aalto_door_pull_ft(
                mesh,
                stile_inner_x_ft=stile_inner_x,
                door_y_ft=y_g4,
                z_floor_m=z_lobby,
                wing_dir_x=wing_dir,
                face_dir_y=+1,
                door_half_thick_ft=0.10,
                with_lock_cylinder=False,
            )

    # Bay 1 (West outer) & Bay 2 (West inner, left of display case)
    _add_grid4_door_bay(-17.50, -10.80, door_on_right=True, with_lock=False, with_panic_bar=True)
    _add_grid4_door_bay(-10.80, -4.10, door_on_right=True, with_lock=True, with_panic_bar=False)

    # Bay 3 (Center wide fixed picture glass directly behind sloped birch display case)
    c_w = (3.10 - (-4.10)) - 0.28
    add_oriented_box_ft(mesh, (x_mid, y_g4), c_w, 0.22, 0.0, z_lobby + 0.035, z_lobby + 0.38, bronze)
    add_oriented_box_ft(mesh, (x_mid, y_g4), c_w, 0.05, 0.0, z_lobby + 0.38, z_door_top, glass)

    # Bay 4 (East inner, right of display case) & Bay 5 (East outer) — exact bilateral mirror
    _add_grid4_door_bay(3.10, 9.80, door_on_right=False, with_lock=True, with_panic_bar=False)
    _add_grid4_door_bay(9.80, 16.50, door_on_right=False, with_lock=False, with_panic_bar=True)

    # Freestanding sloped birch rare-book display case centered dead-on Bay 3 (`LV-05`, `LV-06`, `20261120_121202.jpg`)
    vc_x, vc_y = x_mid, y_g4 - 2.30
    for dx in (-2.5, 2.5):
        for dy in (-1.0, 1.0):
            add_oriented_box_ft(mesh, (vc_x + dx, vc_y + dy), 0.18, 0.18, 0.0, z_lobby, z_lobby + 0.88, birch)
    add_oriented_box_ft(mesh, (vc_x, vc_y), 5.3, 2.2, 0.0, z_lobby + 0.84, z_lobby + 1.06, birch)
    add_oriented_box_ft(mesh, (vc_x, vc_y), 4.9, 1.8, 0.0, z_lobby + 1.06, z_lobby + 1.09, lino)
    add_oriented_box_ft(mesh, (vc_x, vc_y), 5.2, 2.1, 0.0, z_lobby + 1.09, z_lobby + 1.32, glass)


# =============================================================================
# C. LOBBY 317 TIERED CONCENTRIC-RING CEILING LUMINAIRES (`10-a10`, `LV-01..03`)
# =============================================================================

def _add_lobby_luminaires(mesh, z_s_ceil: float) -> None:
    """Aalto white tiered concentric-ring Lobby ceiling fixtures (`10-a10`, `LV-01..03`), clear of Vestibule 316 & skylights."""
    lamp_w = _furn("lamp_white")
    glow = _furn("lamp_glow", emissive=True)
    # 3 West-column fixtures flanking West window/coat screen (`LV-02`), 2 directly north of Vestibule (`LV-01`),
    # plus central/east Lobby grid clear of the 2 conical Lobby skylights at (-12, -26) and (4, -26)
    fixture_pts = [
        (-25.0, -45.2), (-25.0, -37.2), (-25.0, -29.2),
        (-13.8, -40.5), (-4.6, -40.5),
        (-13.8, -32.2), (-4.6, -32.2),
        (7.5, -45.2), (7.5, -36.8), (7.5, -28.5),
    ]
    for lx, ly in fixture_pts:
        # Short ceiling stem + 3 stepped concentric white louver rings + glowing diffuser center
        add_cylinder_ft(mesh, (lx, ly), 0.14, z_s_ceil - 0.24, z_s_ceil - 0.01, lamp_w, sides=10)
        add_cylinder_ft(mesh, (lx, ly), 1.35, z_s_ceil - 0.28, z_s_ceil - 0.24, lamp_w, sides=18)
        add_cylinder_ft(mesh, (lx, ly), 0.96, z_s_ceil - 0.34, z_s_ceil - 0.30, lamp_w, sides=16)
        add_cylinder_ft(mesh, (lx, ly), 0.58, z_s_ceil - 0.39, z_s_ceil - 0.35, glow, sides=14)


# =============================================================================
# D. RESTROOMS 314 & 315 & SERPENTINE COAT-RACK SCREEN (`05-a5`, `LV-02/03/08/09`)
# =============================================================================

def _add_restrooms_and_screen(mesh, z_lobby: float, z_s_ceil: float) -> None:
    """
    Restroom enclosure walls for Men 314 and Women 315 west of Lobby 317 (white-painted brick),
    recessed birch doors, and Alvar Aalto's freestanding ~6'-6" S-curved vertical birch coat-rack screen.
    """
    brick_w = MATERIALS["white_brick"]
    bronze = MATERIALS["railing_bronze"]
    birch_furn = _furn("birch_wood")

    z_bot = z_lobby + 0.005
    z_top = z_s_ceil - 0.02
    z_lintel_bot = z_lobby + 2.13
    w_th = 0.45
    y_n = G.GRID_Y["3"]          # -29'-0"
    y_s = G.GRID_Y["2"] + 0.80   # -50.87 ft
    y_mid = 0.5 * (y_n + y_s)    # -39.93 ft
    x_w, x_e = -54.0, -34.5

    # Restroom enclosure walls (white-painted brick facing Lobby)
    add_wall_strip_ft(mesh, [(x_w, y_n), (x_e, y_n)], w_th, z_bot, z_top, brick_w)
    add_wall_strip_ft(mesh, [(x_w, y_mid), (x_e, y_mid)], w_th, z_bot, z_top, brick_w)
    add_wall_strip_ft(mesh, [(x_w, y_s), (x_w, y_n)], w_th, z_bot, z_top, brick_w)
    add_wall_strip_ft(mesh, [(x_w, y_s), (x_e, y_s)], w_th, z_bot, z_top, brick_w)

    # East wall facing coat-screen alcove (with 2 recessed restroom doorways)
    add_wall_strip_ft(mesh, [(x_e, y_s), (x_e, -46.2)], w_th, z_bot, z_top, brick_w)
    add_wall_strip_ft(mesh, [(x_e, -43.2), (x_e, -36.5)], w_th, z_bot, z_top, brick_w)
    add_wall_strip_ft(mesh, [(x_e, -33.5), (x_e, y_n)], w_th, z_bot, z_top, brick_w)
    add_wall_strip_ft(mesh, [(x_e, -46.2), (x_e, -43.2)], w_th, z_lintel_bot, z_top, brick_w)
    add_wall_strip_ft(mesh, [(x_e, -36.5), (x_e, -33.5)], w_th, z_lintel_bot, z_top, brick_w)

    for y_d in (-44.7, -35.0):
        add_oriented_box_ft(mesh, (x_e, y_d), 2.90, 0.16, 90.0, z_lobby + 0.01, z_lintel_bot, birch_furn)

    # Signature Freestanding ~6'-6" (1.98 m) S-Curved Vertical Birch Coat-Rack Island (`05-a5`, `LV-02/03/08/09`)
    # Gently inflected serpentine curve standing on short metal feet (NOT floor-to-ceiling!)
    ctrl_curve = [
        (-31.2, -45.6),
        (-28.4, -45.0),
        (-27.6, -42.2),
        (-28.4, -39.0),
        (-27.2, -35.6),
        (-28.2, -32.8),
        (-31.0, -32.3),
    ]
    dense_pts = _catmull_rom_2d(ctrl_curve, n_sub=10)
    # Resample to ~56 evenly spaced vertical birch battens
    cum = [0.0]
    for i in range(1, len(dense_pts)):
        cum.append(cum[-1] + math.hypot(dense_pts[i][0] - dense_pts[i - 1][0], dense_pts[i][1] - dense_pts[i - 1][1]))
    total_len = cum[-1]
    n_slats = 56
    z_sc_bot = z_lobby + 0.11
    z_sc_top = z_lobby + 1.98  # ~6'-6" tall freestanding screen

    sampled: list[tuple[float, float, float]] = []
    for k in range(n_slats):
        target_d = total_len * (k / (n_slats - 1))
        idx = 0
        while idx < len(cum) - 2 and cum[idx + 1] < target_d:
            idx += 1
        seg = max(1e-6, cum[idx + 1] - cum[idx])
        t = (target_d - cum[idx]) / seg
        px = dense_pts[idx][0] + t * (dense_pts[idx + 1][0] - dense_pts[idx][0])
        py = dense_pts[idx][1] + t * (dense_pts[idx + 1][1] - dense_pts[idx][1])
        ang = math.degrees(math.atan2(dense_pts[idx + 1][1] - dense_pts[idx][1], dense_pts[idx + 1][0] - dense_pts[idx][0]))
        sampled.append((px, py, ang))
        add_oriented_box_ft(mesh, (px, py), 0.13, 0.12, ang, z_sc_bot, z_sc_top, birch_furn)

    # Curved upper/lower inner birch tie rails + interior coat-hanging rod + 6 short black feet
    rail_pts = [(p[0], p[1]) for p in sampled[::4]]
    add_wall_strip_ft(mesh, rail_pts, 0.10, z_sc_bot + 0.08, z_sc_bot + 0.15, birch_furn)
    add_wall_strip_ft(mesh, rail_pts, 0.10, z_sc_top - 0.18, z_sc_top - 0.11, birch_furn)
    add_wall_strip_ft(mesh, rail_pts[2:-2], 0.08, z_lobby + 1.62, z_lobby + 1.66, bronze)
    for k_foot in (2, 12, 24, 36, 46, 53):
        fx, fy, _ = sampled[k_foot]
        add_cylinder_ft(mesh, (fx, fy), 0.08, z_lobby, z_sc_bot + 0.02, bronze, sides=8)


# =============================================================================
# E. CHAIR STORAGE 341 & RARE BOOK VAULT 342 (`05-a5`, `30-f2`)
# =============================================================================

def _add_vault_and_storage(mesh, z_lobby: float, z_s_ceil: float) -> None:
    """Chair Storage 341, Rare Book Vault 342, vault door, and 30-f2 vault stack ranges."""
    plaster = MATERIALS["white_plaster"]
    steel = _furn("steel_pier")
    brass = _furn("brass")
    birch_furn = _furn("birch_wood")

    z_bot = z_lobby + 0.005
    z_top = z_s_ceil - 0.02
    z_head = z_lobby + 2.13
    z_vdoor = z_lobby + 2.00
    y_g5 = G.GRID_Y["5"]
    y_g4 = G.GRID_Y["4"]
    x_v_east = G.X_AUD_E - 1.5

    add_wall_strip_ft(mesh, [(18.8, y_g5), (G.X_LOUNGE_E - 0.6, y_g5)], 0.55, z_bot, z_top, plaster)
    add_wall_strip_ft(mesh, [(18.5, y_g4), (42.0, y_g4)], 0.65, z_bot, z_top, plaster)
    add_wall_strip_ft(mesh, [(47.0, y_g4), (x_v_east, y_g4)], 0.65, z_bot, z_top, plaster)
    add_wall_strip_ft(mesh, [(42.0, y_g4), (47.0, y_g4)], 0.65, z_head, z_top, plaster)
    add_oriented_box_ft(mesh, (44.5, y_g4), 4.90, 0.18, 0.0, z_lobby + 0.01, z_head, birch_furn)

    add_wall_strip_ft(mesh, [(26.0, y_g4), (26.0, y_g5)], 0.45, z_bot, z_top, plaster)
    add_wall_strip_ft(mesh, [(37.0, y_g4), (37.0, -16.8)], 0.55, z_bot, z_top, plaster)
    add_wall_strip_ft(mesh, [(37.0, -13.8), (37.0, y_g5)], 0.55, z_bot, z_top, plaster)
    add_wall_strip_ft(mesh, [(37.0, -16.8), (37.0, -13.8)], 0.55, z_vdoor, z_top, plaster)
    add_oriented_box_ft(mesh, (37.0, -15.3), 2.90, 0.32, 90.0, z_lobby + 0.01, z_vdoor, steel)
    add_cylinder_ft(mesh, (37.22, -15.3), 0.52, z_lobby + 1.20, z_lobby + 1.25, brass, sides=16)

    # Sheet 30-f2 Rare Book Vault 342 stack rows (modular olive-grey steel shelving)
    for rx in (41.0, 45.5, 50.0, 54.5):
        add_aalto_bookcase_ft(
            mesh,
            center_ft=(rx, 0.5 * (y_g5 + y_g4)),
            length_ft=9.2,
            depth_ft=1.95,
            angle_deg=90.0,
            z_floor_m=z_lobby,
            height_m=2.08,
            double_sided=True,
            n_shelf_tiers=6,
            construction="steel_modular",
            end_slats="none",
            populate_books=True,
            seed=3420 + int(rx),
        )


# =============================================================================
# F. AUDITORIUM 327 — RARE BOOK & MEETING ROOM (`10-a10`, `16-a16`, `AU-01..11`)
# =============================================================================

def _add_auditorium(mesh, z_lobby: float, z_s_ceil: float) -> None:
    """
    Reconciled Rare Book & Meeting Room 327 (`10-a10`, `16-a16`, `AU-01..11`):
      - Splayed fluted architectural concrete West wall with double birch entry doors.
      - Continuous sweeping curved vertical-batten birch North / AV Booth 328 acoustic wall
        (`1 5/8" x 1 1/2"` battens @ ~1'-4" o.c., flush concealed projection hatches).
      - Quarter-circle SE stage dais backed by Aalto's flared cantilevered horizontal-slat
        acoustic reflector shell (`WOOD BAFFLE OVER STAGE`), birch lectern, and grand piano.
      - Concentric rows of Artek bent-birch woven-webbing seating (`AU-10`).
      - Free-form floating open slatted-wood acoustic ceiling canopy (`10-a10`) inside a
        white plaster perimeter soffit with Aalto white flat-ring stem pendants.
    """
    fluted = MATERIALS["concrete_fluted"]
    birch_furn = _furn("birch_wood")
    hemlock_furn = _furn("hemlock_slat")
    lino_furn = _furn("black_linoleum")
    floor_booth = MATERIALS["floor_lobby"]

    z_aud_wall_top = m_ft(G.Z_AUDITORIUM_ROOF_FT) - 0.68  # +4.76 m
    z_door_top = z_lobby + 2.13
    y_g4 = G.GRID_Y["4"]
    y_g2 = G.GRID_Y["2"]
    y_g1 = G.GRID_Y["1"]

    # 1. Splayed West Fluted-Concrete Lobby-Dividing Wall with Double Birch Doors (`AU-08/09`)
    x_s0, y_s0 = G.X_LOBBY_E_G2 + 0.3, y_g2 + 0.6
    x_s1, y_s1 = 18.5, y_g4
    y_d0, y_d1 = -43.8, -38.2
    x_d_south = x_s0 + ((y_d0 - y_s0) / (y_s1 - y_s0)) * (x_s1 - x_s0)
    x_d_north = x_s0 + ((y_d1 - y_s0) / (y_s1 - y_s0)) * (x_s1 - x_s0)
    w_splay = 0.70

    add_wall_strip_ft(mesh, [(x_s0, y_s0), (x_d_south, y_d0)], w_splay, z_lobby + 0.005, z_aud_wall_top, fluted)
    add_wall_strip_ft(mesh, [(x_d_north, y_d1), (x_s1, y_s1)], w_splay, z_lobby + 0.005, z_aud_wall_top, fluted)
    add_wall_strip_ft(mesh, [(x_d_south, y_d0), (x_d_north, y_d1)], w_splay, z_door_top, z_aud_wall_top, fluted)
    splay_deg = math.degrees(math.atan2(y_s1 - y_s0, x_s1 - x_s0))
    add_oriented_box_ft(
        mesh,
        center_ft=((x_d_south + x_d_north) * 0.5, 0.5 * (y_d0 + y_d1)),
        length_ft=5.50,
        width_ft=0.20,
        angle_deg=splay_deg,
        z0_m=z_lobby + 0.01,
        z1_m=z_door_top,
        attrs=birch_furn,
    )

    # 2. Continuous Sweeping Curved Vertical-Batten Birch North / AV Booth 328 Wall (`16-a16`, `AU-04..08`)
    # Raised interior AV Booth floor platform tucked behind the curved birch acoustic wall
    booth_ctrl = [
        (18.8, -28.0),
        (22.2, -28.6),
        (26.8, -27.8),
        (31.5, -25.4),
        (37.2, -23.0),
        (46.0, -22.2),
        (G.X_AUD_E - 1.5, -22.2),
    ]
    north_curve = _catmull_rom_2d(booth_ctrl, n_sub=8)
    booth_floor_poly = [(18.6, y_g4 - 0.3), (18.6, -28.0)] + north_curve[:28] + [(33.0, y_g4 - 0.3)]
    add_extruded_polygon_ft(mesh, booth_floor_poly, z_lobby, z_lobby + 0.76, floor_booth)

    z_birch_top = 4.20  # cleanly flush under Auditorium white plaster perimeter soffit (4.22 m)
    add_wall_strip_ft(mesh, north_curve, 0.42, z_lobby + 0.01, z_birch_top, birch_furn)

    # Proud 1 5/8" x 1 1/2" vertical birch acoustic battens @ ~1'-4" (1.35 ft) o.c. (`16-a16`, `AU-04/05`)
    cum_n = [0.0]
    for i in range(1, len(north_curve)):
        cum_n.append(cum_n[-1] + math.hypot(north_curve[i][0] - north_curve[i - 1][0], north_curve[i][1] - north_curve[i - 1][1]))
    tot_n = cum_n[-1]
    n_battens = max(12, round(tot_n / 1.35))
    for k in range(n_battens + 1):
        td = tot_n * (k / n_battens)
        idx = 0
        while idx < len(cum_n) - 2 and cum_n[idx + 1] < td:
            idx += 1
        seg = max(1e-6, cum_n[idx + 1] - cum_n[idx])
        t = (td - cum_n[idx]) / seg
        px = north_curve[idx][0] + t * (north_curve[idx + 1][0] - north_curve[idx][0])
        py = north_curve[idx][1] + t * (north_curve[idx + 1][1] - north_curve[idx][1])
        dx = north_curve[idx + 1][0] - north_curve[idx][0]
        dy = north_curve[idx + 1][1] - north_curve[idx][1]
        ll = max(1e-6, math.hypot(dx, dy))
        # Outward normal into Auditorium (-Y side of E-going curve -> (+dy, -dx)/ll)
        nx_in, ny_in = dy / ll, -dx / ll
        ang = math.degrees(math.atan2(dy, dx))
        bx = px + 0.28 * nx_in
        by = py + 0.28 * ny_in
        add_oriented_box_ft(mesh, (bx, by), 0.14, 0.14, ang, z_lobby + 0.02, z_birch_top - 0.02, hemlock_furn)

    # 3. Quarter-Circle SE Corner Stage Dais + Flared Cantilevered Horizontal-Slat Acoustic Shell (`16-a16`, `AU-01..03`)
    stage_center = (G.X_AUD_E - 1.35, y_g1 + 1.35)  # (+61.07, -59.65)
    poly_stage = [stage_center] + arc_pts(stage_center, 15.8, 90.0, 180.0, 20)
    add_extruded_polygon_ft(mesh, poly_stage, z_lobby + 0.005, z_lobby + 0.52, birch_furn)

    poly_step1 = arc_pts(stage_center, 17.6, 90.0, 180.0, 20) + arc_pts(stage_center, 16.7, 180.0, 90.0, 20)
    add_extruded_polygon_ft(mesh, poly_step1, z_lobby + 0.005, z_lobby + 0.17, birch_furn)

    poly_step2 = arc_pts(stage_center, 16.7, 90.0, 180.0, 20) + arc_pts(stage_center, 15.8, 180.0, 90.0, 20)
    add_extruded_polygon_ft(mesh, poly_step2, z_lobby + 0.005, z_lobby + 0.35, birch_furn)

    # Flared Horizontal-Wood-Slat Acoustic Stage Shell (`WOOD BAFFLE OVER STAGE` on `16-a16`, `AU-01..03`):
    # Vertical curved horizontal-slat drum (z = +0.52..+2.30 m) flaring outward ~45 deg (+2.30..+3.95 m)
    n_shell_bands = 18
    z_sh_base = z_lobby + 0.52
    z_sh_knee = z_lobby + 2.28
    z_sh_top = z_lobby + 3.92
    for b_i in range(n_shell_bands):
        u0 = b_i / n_shell_bands
        u1 = (b_i + 1) / n_shell_bands
        zb = z_sh_base + u0 * (z_sh_top - z_sh_base)
        zt = z_sh_base + u1 * (z_sh_top - z_sh_base) - 0.025
        z_mid = 0.5 * (zb + zt)
        if z_mid <= z_sh_knee:
            r_out = 10.6
        else:
            f = (z_mid - z_sh_knee) / (z_sh_top - z_sh_knee)
            # Smooth trumpet flare sweeping from R=10.6 ft out to R=16.8 ft overhead
            r_out = 10.6 + 6.2 * (f * f * 0.55 + f * 0.45)
        r_in = max(1.5, r_out - 0.65)
        # Span smoothly across SE corner from East wall (~96 deg) to South wall (~174 deg)
        ang_s = 94.0 + 4.0 * max(0.0, (z_mid - z_sh_knee) / max(0.01, z_sh_top - z_sh_knee))
        ang_e = 176.0 - 4.0 * max(0.0, (z_mid - z_sh_knee) / max(0.01, z_sh_top - z_sh_knee))
        add_arc_band_ft(mesh, stage_center, r_in, r_out, ang_s, ang_e, zb, zt, hemlock_furn, steps=14)

    # Birch Lectern on Stage + Black Grand Piano beside stage (`AU-01/02/09`)
    add_oriented_box_ft(mesh, (stage_center[0] - 8.5, stage_center[1] + 9.0), 1.80, 1.40, 135.0, z_lobby + 0.52, z_lobby + 1.45, birch_furn)
    add_oriented_box_ft(mesh, (stage_center[0] - 8.7, stage_center[1] + 9.2), 2.00, 1.50, 135.0, z_lobby + 1.45, z_lobby + 1.62, birch_furn)
    # Grand Piano (SW side of stage)
    px_p, py_p = 44.5, -54.5
    add_oriented_box_ft(mesh, (px_p, py_p), 6.2, 4.8, 12.0, z_lobby + 0.72, z_lobby + 1.02, lino_furn)
    add_oriented_box_ft(mesh, (px_p - 2.6, py_p - 0.4), 1.4, 4.4, 12.0, z_lobby + 0.68, z_lobby + 0.84, lino_furn)
    for lx_off, ly_off in ((-2.4, -1.8), (-2.4, 1.8), (2.4, 0.0)):
        add_cylinder_ft(mesh, (px_p + lx_off, py_p + ly_off), 0.16, z_lobby, z_lobby + 0.72, lino_furn, sides=8)

    # 4. Concentric Rows of Artek Woven-Webbing Bent-Birch Seating (`AU-10`)
    row_radii = (22.0, 25.5, 29.0, 32.5, 36.0, 39.5)
    chair_angles = (106.5, 113.5, 120.5, 127.5, 142.5, 149.5, 156.5, 163.5)

    for r_seat in row_radii:
        for ang_deg in chair_angles:
            ang_rad = math.radians(ang_deg)
            cx = stage_center[0] + r_seat * math.cos(ang_rad)
            cy = stage_center[1] + r_seat * math.sin(ang_rad)
            if cx < 21.0 or cy > -28.0:
                continue
            rot_deg = (ang_deg + 180.0) % 360.0
            rot_rad = math.radians(rot_deg)
            ux, uy = math.cos(rot_rad), math.sin(rot_rad)
            nx, ny = -uy, ux

            # Bent-birch L-leg side frames + black upholstered seat + 3 woven black webbing backrest straps
            add_oriented_box_ft(mesh, (cx, cy), 1.60, 1.50, rot_deg + 90.0, z_lobby + 0.41, z_lobby + 0.48, lino_furn)
            back_cx = cx - 0.68 * ux
            back_cy = cy - 0.68 * uy
            for z_str in (0.54, 0.66, 0.78):
                add_oriented_box_ft(mesh, (back_cx, back_cy), 1.52, 0.09, rot_deg + 90.0, z_lobby + z_str, z_lobby + z_str + 0.08, lino_furn)
            for sgn in (-1.0, 1.0):
                # Front & rear birch L-legs + backrest stiles
                fl_x = cx + 0.65 * ux + sgn * 0.74 * nx
                fl_y = cy + 0.65 * uy + sgn * 0.74 * ny
                bl_x = cx - 0.65 * ux + sgn * 0.74 * nx
                bl_y = cy - 0.65 * uy + sgn * 0.74 * ny
                add_oriented_box_ft(mesh, (fl_x, fl_y), 0.14, 0.14, rot_deg, z_lobby, z_lobby + 0.44, birch_furn)
                add_oriented_box_ft(mesh, (bl_x, bl_y), 0.14, 0.14, rot_deg, z_lobby, z_lobby + 0.86, birch_furn)
                add_oriented_box_ft(mesh, (cx + sgn * 0.74 * nx, cy + sgn * 0.74 * ny), 1.42, 0.12, rot_deg, z_lobby + 0.36, z_lobby + 0.43, birch_furn)

    # 5. Free-Form Floating Open Slatted-Wood Acoustic Ceiling Canopy + Ring Pendants (`10-a10`, `AU-01..06/11`)
    _add_auditorium_acoustic_ceiling(mesh, z_lobby=z_lobby)


def _add_auditorium_acoustic_ceiling(mesh, z_lobby: float) -> None:
    """
    Build Alvar Aalto's authentic Auditorium 327 ceiling (`Sheet 10-a10`, `AU-01..06`, `AU-11`):
      1. White plaster perimeter ceiling soffit framing the walls & clerestory light-wells.
      2. Sculpted free-form floating canopy of open parallel dark-hemlock wood slats
         (plan contour traced directly from Sheet `10-a10` bottom-right, notched cleanly around
         the flared SE stage shell) with curved dark divider ribs.
      3. 9 Aalto white flat-ring stem pendant luminaires hanging cleanly through the slatted grid.
    """
    soffit_mat = MATERIALS["white_soffit"]
    hemlock_furn = _furn("hemlock_slat")
    dark_rib = _furn("mullion_bronze")
    lamp_w = _furn("lamp_white")
    glow = _furn("lamp_glow", emissive=True)

    # Free-form floating slatted ceiling polygon traced from Sheet 10-a10 (CCW in WP #3 ft)
    canopy_poly = [
        (24.0, -54.5),
        (39.0, -56.2),
        (45.5, -51.5),
        (48.5, -45.0),
        (54.8, -42.5),
        (56.0, -34.0),
        (54.5, -26.5),
        (39.5, -26.5),
        (31.5, -29.8),
        (24.8, -35.8),
        (23.5, -46.0),
    ]

    # 1. White Plaster Perimeter Ceiling Soffit framing the North/West edges (`z = 4.22..4.36 m`)
    y_g4 = G.GRID_Y["4"]
    y_g1 = G.GRID_Y["1"]
    x_e = G.X_AUD_E - 1.4
    add_extruded_polygon_ft(mesh, [(19.0, y_g4 - 0.5), (x_e, y_g4 - 0.5), (x_e, -25.8), (19.0, -25.8)], 4.22, 4.36, soffit_mat)
    add_extruded_polygon_ft(mesh, [(19.0, -25.8), (24.0, -25.8), (24.0, y_g1 + 1.5), (19.0, y_g1 + 1.5)], 4.22, 4.36, soffit_mat)

    # 2. Open Parallel Wood Slats filling the free-form floating canopy (`z = 3.88..4.06 m`)
    z_slat_bot = 3.88
    z_slat_top = 4.06
    slat_spacing = 0.88  # crisp architectural open slat cadence
    y_curr = -55.8
    while y_curr <= -26.8:
        for x0, x1 in _clip_horiz_line_to_poly(y_curr, canopy_poly):
            add_oriented_box_ft(
                mesh,
                center_ft=(0.5 * (x0 + x1), y_curr),
                length_ft=x1 - x0,
                width_ft=0.20,
                angle_deg=0.0,
                z0_m=z_slat_bot,
                z1_m=z_slat_top,
                attrs=hemlock_furn,
            )
        y_curr += slat_spacing

    # Continuous perimeter fascia band tracing the sculpted floating canopy edge
    add_wall_strip_ft(mesh, [*canopy_poly, canopy_poly[0]], 0.26, z_slat_bot - 0.02, z_slat_top + 0.04, dark_rib)

    # 2 sweeping curved dark-wood acoustic divider ribs crossing the slatted ceiling (`AU-01..04`)
    stage_c = (G.X_AUD_E - 1.35, y_g1 + 1.35)
    for r_rib in (24.5, 34.5):
        rib_pts = [p for p in arc_pts(stage_c, r_rib, 102.0, 168.0, 18) if p[0] > 24.0 and p[1] < -26.8]
        if len(rib_pts) >= 2:
            add_wall_strip_ft(mesh, rib_pts, 0.24, z_slat_bot - 0.03, z_slat_top + 0.02, dark_rib)

    # 3. 9 Aalto White Flat-Ring Stem Pendant Luminaires (`AU-01..03`, `AU-07..09`, `AU-11`)
    pendants = [
        (29.0, -49.0), (38.0, -50.5), (30.5, -40.5),
        (39.0, -41.5), (47.5, -41.0), (35.0, -32.5),
        (44.0, -32.5), (52.0, -33.0), (45.0, -47.0),
    ]
    z_pend = z_lobby + 2.75
    for px, py in pendants:
        # White suspension stem from canopy down to luminaire
        add_cylinder_ft(mesh, (px, py), 0.06, z_pend + 0.22, z_slat_top + 0.05, lamp_w, sides=8)
        # Signature Aalto wide flat horizontal white baffle ring + cylindrical white diffuser drum
        add_cylinder_ft(mesh, (px, py), 0.92, z_pend + 0.14, z_pend + 0.19, lamp_w, sides=16)
        add_cylinder_ft(mesh, (px, py), 0.42, z_pend, z_pend + 0.26, lamp_w, sides=14)
        add_cylinder_ft(mesh, (px, py), 0.36, z_pend - 0.02, z_pend + 0.01, glow, sides=12)


# =============================================================================
# MASTER PUBLIC EXPORT
# =============================================================================

def populate_south_wing_interiors(mesh) -> None:
    """
    Populate Layer 4 (`4_Level_3_Reading_Room`) with Alvar Aalto's South Wing
    interior architecture reconciled with Sheets 05-a5, 10-a10, 16-a16, 17-a17,
    23-a23, 24-a24, 28-a27, 30-f2 and Nov 20, 2026 site photos.
    """
    z_lobby = m_ft(G.Z_LOBBY_FT)        # +1'-4"      = +0.4064 m
    z_s_ceil = m_ft(G.Z_SOUTH_CEIL_FT)  # +10'-5 1/2" = +3.1877 m

    _add_glazed_vestibule_screen(mesh, z_lobby=z_lobby, z_head=z_s_ceil - 0.04)
    _add_grid4_lobby_entry_screen(mesh, z_lobby=z_lobby, z_head=z_s_ceil - 0.04)
    _add_lobby_luminaires(mesh, z_s_ceil=z_s_ceil)
    _add_restrooms_and_screen(mesh, z_lobby=z_lobby, z_s_ceil=z_s_ceil)
    _add_vault_and_storage(mesh, z_lobby=z_lobby, z_s_ceil=z_s_ceil)
    _add_auditorium(mesh, z_lobby=z_lobby, z_s_ceil=z_s_ceil)
