"""
Alvar Aalto Parametric Millwork & Modular Bookstack Module (Mount Angel Abbey Library).
=======================================================================================
Constructive, 100% 2-manifold (`unpaired == 0`), parametric builder supporting both
of the library's verified bookcase systems (Dossier 02):

  1. `construction="birch_millwork"` — Built-in Solid Natural Birch Millwork
     (`Sheet 13-a13` Details 9–14, `MZ-11/13/14`, `obs_05_stair_bc_photo.jpg`):
     Used for the Mezzanine (`-5'-4"`) curved Reference Bookwall + East/West straight
     90° L-corner returns and counter-height birch units. Solid birch bay dividers
     (`~3'-0"` o.c.), solid birch shelves, back panel, recessed kick plinth, solid birch
     canopy, and optional warm concealed overhead linear cove light (`has_cove_light=True`).

  2. `construction="steel_modular"` — Open Modular Cantilevered Steel Library Stacks
     (`Sheets 29-f1 [Level 2], 30-f2 [Level 3], 31-f3 [Level 1]`, `ST-02/03/04/10/16/17`,
     `obs_04_bookcase_photo.jpg`):
     Shared `3'-0"` bay module across Levels 1, 2, and 3:
       - Recessed matte-black steel base plinth (`~4"` tall)
       - Slim dark-charcoal slotted central steel T-uprights every `3'-0"` (completely OPEN
         between front and back faces—no solid wood dividers or solid central wood spine)
       - 7 tiers (base + 6 cantilevered) of warm olive-grey folded sheet-steel shelves
       - Dark charcoal-grey steel top canopy cap
       - Per-floor variations:
           * Level 3 (`30-f2`): 13-batten OPEN vertical birch end-screens on BOTH ends
             (rising ~5.5" above steel canopy with white horizontal call-number index strip),
             no top light bars (`has_light_bar=False`).
           * Level 2 (`29-f1`): 13-batten OPEN vertical birch end-screens on BOTH ends +
             continuous integrated overhead linear fluorescent light bars (`has_light_bar=True`).
           * Level 1 (`31-f3`): Clean utilitarian dark-steel end frames (`end_slats="none"`) +
             integrated overhead stack light bars (`has_light_bar=True`).
"""

from __future__ import annotations

import math

from .primitives import (
    FT_TO_M,
    MATERIALS,
    add_extruded_polygon_ft,
    mark_web_instance,
)

# -----------------------------------------------------------------------------
# Architectural Constants & Tolerances
# -----------------------------------------------------------------------------
BAY_MODULE_FT = 3.00       # Canonical 3'-0" Aalto/library steel & birch module
DIVIDER_THICK_FT = 0.085   # ~1.0" solid birch cheek / intermediate bay divider
SPINE_THICK_FT = 0.065     # ~0.78" central longitudinal spine / back panel
PLINTH_HEIGHT_M = 0.100    # ~3.9" (10 cm) recessed base plinth
SHELF_THICK_M = 0.022      # ~0.85" solid birch or folded steel shelf lip
CANOPY_THICK_M = 0.032     # ~1.25" top canopy board
COUNTER_CANOPY_M = 0.040   # ~1.6" heavy solid birch counter-top slab

# Millwork Tolerances to prevent coplanar Z-fighting across 3D renderers
TOL_FT = 0.008             # ~2.4 mm clearance along horizontal axes
TOL_M = 0.0025             # 2.5 mm clearance along vertical Z axis

BOOK_PALETTE = (
    "book_terracotta",
    "book_slate",
    "book_ochre",
    "book_sage",
)


def _furn_mat(key: str, **overrides) -> dict:
    """Return material dictionary guaranteed to have 'furniture': True."""
    base = MATERIALS.get(key, {"color": (0.82, 0.63, 0.40), "roughness": 0.54, "metallic": 0.05})
    return {**base, "furniture": True, **overrides}


def _pseudo_rand(seed: int, *args: int) -> float:
    """Deterministic integer hash returning a float in [0.0, 1.0)."""
    h = (seed & 0xFFFFFFFF) ^ 0x9E3779B9
    for a in args:
        h = ((h * 1664525) + (a & 0xFFFFFFFF) + 1013904223) & 0xFFFFFFFF
    return ((h >> 8) & 0x00FFFFFF) / 16777216.0


def _add_box_local_ft(
    mesh,
    cx: float,
    cy: float,
    ux: float,
    uy: float,
    nx: float,
    ny: float,
    s0: float,
    s1: float,
    t0: float,
    t1: float,
    z0_m: float,
    z1_m: float,
    top_attrs: dict,
    side_attrs: dict | None = None,
    bottom_attrs: dict | None = None,
):
    """Emit a 100% closed 2-manifold 6-face solid box oriented in the local (u, n) frame."""
    if s0 > s1:
        s0, s1 = s1, s0
    if t0 > t1:
        t0, t1 = t1, t0
    if z0_m > z1_m:
        z0_m, z1_m = z1_m, z0_m

    p0 = (cx + s0 * ux + t0 * nx, cy + s0 * uy + t0 * ny)
    p1 = (cx + s1 * ux + t0 * nx, cy + s1 * uy + t0 * ny)
    p2 = (cx + s1 * ux + t1 * nx, cy + s1 * uy + t1 * ny)
    p3 = (cx + s0 * ux + t1 * nx, cy + s0 * uy + t1 * ny)

    start_idx = len(mesh.faces)
    add_extruded_polygon_ft(mesh, [p0, p1, p2, p3], z0_m, z1_m, top_attrs, side_attrs, bottom_attrs)

    sx_m = (s1 - s0) * FT_TO_M
    sy_m = (t1 - t0) * FT_TO_M
    sz_m = z1_m - z0_m
    if sx_m > 1e-5 and sy_m > 1e-5 and sz_m > 1e-5:
        sm = 0.5 * (s0 + s1)
        tm = 0.5 * (t0 + t1)
        tx_m = (cx + sm * ux + tm * nx) * FT_TO_M
        ty_m = (cy + sm * uy + tm * ny) * FT_TO_M
        tz_m = 0.5 * (z0_m + z1_m)
        rot_rad = math.atan2(uy, ux)
        has_slate_top = (
            side_attrs is not None
            and top_attrs.get("color") != side_attrs.get("color")
        )
        if has_slate_top:
            mark_web_instance(
                mesh, start_idx, "unit_box_slate_top",
                tx_m, ty_m, tz_m, rot_rad, sx_m, sy_m, sz_m,
            )
        else:
            mark_web_instance(
                mesh, start_idx, "unit_box",
                tx_m, ty_m, tz_m, rot_rad, sx_m, sy_m, sz_m,
                color_rgb=top_attrs.get("color"),
            )


def _populate_books_on_shelves(
    mesh,
    cx: float,
    cy: float,
    ux: float,
    uy: float,
    nx: float,
    ny: float,
    bay_bounds: list[tuple[float, float]],
    shelf_z_levels: list[float],
    z_top: float,
    t_canopy: float,
    depth_ft: float,
    t_sp: float,
    double_sided: bool,
    seed: int,
) -> None:
    """Place varied octavo/quarto book clusters deterministically on every shelf tier."""
    n_tiers = len(shelf_z_levels)
    sides_config = (
        ((-1, -depth_ft * 0.5, -t_sp * 0.5), (1, t_sp * 0.5, depth_ft * 0.5))
        if double_sided
        else ((1, -depth_ft * 0.5 + t_sp, depth_ft * 0.5),)
    )

    for tier_idx, z_sh in enumerate(shelf_z_levels):
        z_bk_bot = z_sh + SHELF_THICK_M + TOL_M
        z_ceil = (
            z_top - t_canopy - TOL_M
            if tier_idx == n_tiers - 1
            else (shelf_z_levels[tier_idx + 1] - TOL_M)
        )
        h_open = z_ceil - z_bk_bot
        if h_open < 0.12:
            continue

        for bay_idx, (s_a, s_b) in enumerate(bay_bounds):
            bay_avail_s = (s_b - TOL_FT) - (s_a + TOL_FT)
            if bay_avail_s < 0.6:
                continue

            for side_sign, t_back_limit, t_front_limit in sides_config:
                n_clusters = 3 if bay_avail_s >= 2.4 else 2
                m_end = 0.04
                gap = 0.06
                net_len = bay_avail_s - 2.0 * m_end - (n_clusters - 1) * gap
                if net_len < 0.3:
                    continue
                base_cluster_len = net_len / n_clusters

                curr_s = s_a + TOL_FT + m_end
                for c_idx in range(n_clusters):
                    r_len = _pseudo_rand(seed, bay_idx, tier_idx, side_sign, c_idx, 1)
                    r_h = _pseudo_rand(seed, bay_idx, tier_idx, side_sign, c_idx, 2)
                    r_d = _pseudo_rand(seed, bay_idx, tier_idx, side_sign, c_idx, 3)
                    r_mat = _pseudo_rand(seed, bay_idx, tier_idx, side_sign, c_idx, 4)

                    len_factor = 0.82 + 0.36 * r_len
                    c_len = base_cluster_len * len_factor
                    max_remain = (s_b - TOL_FT - m_end) - curr_s
                    if c_idx == n_clusters - 1 or c_len > max_remain:
                        c_len = max(0.20, max_remain)

                    b_s0 = curr_s
                    b_s1 = curr_s + c_len
                    curr_s = b_s1 + gap

                    h_factor = 0.68 + 0.20 * r_h
                    z_bk_top = z_bk_bot + min(h_open - 0.018, max(0.15, h_open * h_factor))

                    setback = 0.07 + 0.04 * r_d
                    if side_sign > 0:
                        b_t0 = t_back_limit + 0.04
                        b_t1 = t_front_limit - setback
                    else:
                        b_t0 = t_front_limit + setback
                        b_t1 = t_back_limit - 0.04

                    if b_t1 <= b_t0 or b_s1 <= b_s0:
                        continue

                    book_key = BOOK_PALETTE[int(r_mat * len(BOOK_PALETTE)) % len(BOOK_PALETTE)]
                    book_mat = _furn_mat(book_key)
                    _add_box_local_ft(
                        mesh, cx, cy, ux, uy, nx, ny,
                        b_s0, b_s1, b_t0, b_t1,
                        z_bk_bot, z_bk_top,
                        book_mat,
                    )


def _add_open_birch_end_screen(
    mesh,
    cx: float,
    cy: float,
    ux: float,
    uy: float,
    nx: float,
    ny: float,
    s_inner_face: float,
    out_sign: float,
    depth_ft: float,
    z_fl: float,
    z_top: float,
    birch_mat: dict,
    label_mat: dict,
) -> None:
    """
    Build Alvar Aalto's authentic 13-batten OPEN vertical birch end-screen (`ST-02`, `obs_04`):
      - 13 slim vertical birch battens (~0.8" wide x 1.4" deep) spaced cleanly across the full
        stack width with daylight/books visible right between slats (NO solid wood cheek panel!)
      - Rising ~5.5" (0.14 m) above the dark steel top canopy
      - Tied together by 3 slim recessed rear birch cross-rails + white horizontal index label bar
    """
    n_slats = 13 if depth_ft >= 1.8 else 7
    w_slat = 0.068      # ~0.82" wide vertical batten
    th_slat = 0.115     # ~1.38" deep vertical batten
    z_slat_bot = z_fl + PLINTH_HEIGHT_M * 0.55
    z_slat_top = z_top + 0.140  # projects ~5.5" above top steel canopy (`ST-02`)

    t_margin = 0.055
    t_span = depth_ft - 2.0 * t_margin
    step_t = t_span / (n_slats - 1) if n_slats > 1 else 0.0

    if out_sign < 0.0:
        s0, s1 = s_inner_face - th_slat, s_inner_face - TOL_FT
        rail_s0, rail_s1 = s_inner_face - TOL_FT, s_inner_face + 0.045
        lbl_s0, lbl_s1 = s0 - 0.025, s0 - 0.003
    else:
        s0, s1 = s_inner_face + TOL_FT, s_inner_face + th_slat
        rail_s0, rail_s1 = s_inner_face - 0.045, s_inner_face + TOL_FT
        lbl_s0, lbl_s1 = s1 + 0.003, s1 + 0.025

    for j in range(n_slats):
        tj_mid = -depth_ft * 0.5 + t_margin + j * step_t
        _add_box_local_ft(
            mesh, cx, cy, ux, uy, nx, ny,
            s0, s1,
            tj_mid - w_slat * 0.5, tj_mid + w_slat * 0.5,
            z_slat_bot, z_slat_top,
            birch_mat,
        )

    # 3 recessed rear tie-rails linking the 13 vertical slats to the steel end upright
    for z_r in (z_fl + 0.24, z_fl + 1.12, z_top - 0.10):
        _add_box_local_ft(
            mesh, cx, cy, ux, uy, nx, ny,
            rail_s0, rail_s1,
            -depth_ft * 0.5 + t_margin, depth_ft * 0.5 - t_margin,
            z_r, z_r + 0.045,
            birch_mat,
        )

    # Horizontal white call-number directory bar across the outer face (`ST-02`)
    z_lbl = z_fl + 1.24
    _add_box_local_ft(
        mesh, cx, cy, ux, uy, nx, ny,
        lbl_s0, lbl_s1,
        -depth_ft * 0.5 + 0.10, depth_ft * 0.5 - 0.10,
        z_lbl, z_lbl + 0.095,
        label_mat,
    )


def add_aalto_bookcase_ft(
    mesh,
    center_ft: tuple[float, float],
    length_ft: float,
    depth_ft: float,
    angle_deg: float,
    z_floor_m: float,
    height_m: float = 2.08,
    *,
    double_sided: bool = True,
    n_shelf_tiers: int = 6,
    canopy_style: str = "birch",
    end_slats: str = "both",
    construction: str = "birch_millwork",
    has_light_bar: bool = False,
    has_cove_light: bool = False,
    populate_books: bool = True,
    seed: int = 0,
):
    """
    Construct a parametric, 100% 2-manifold Alvar Aalto bookcase or modular steel bookstack range.

    Parameters:
      construction:
        - 'birch_millwork': Solid natural birch cabinets (Mezzanine bookwall, counter units, Vault).
        - 'steel_modular': Open modular cantilevered steel stacks (`29-f1`, `30-f2`, `31-f3`, `ST-02/03/10/16`)
          with dark-charcoal central slotted steel uprights every 3'-0", warm olive-grey steel
          cantilevered shelves, dark steel top canopy, optional 13-batten OPEN birch end-screens,
          and optional overhead linear fluorescent light bars.
      end_slats: 'both', 'inner'/'start', 'outer'/'end', or 'none'
      has_light_bar: True to add continuous overhead linear fluorescent light strip on top canopy (L1 & L2)
      has_cove_light: True to add warm concealed under-soffit glow strip (Mezzanine Reference Bookwall)
    """
    cx, cy = float(center_ft[0]), float(center_ft[1])
    L = max(1.5, float(length_ft))
    D = max(0.8, float(depth_ft))
    H = max(0.6, float(height_m))
    z_fl = float(z_floor_m)
    z_top = z_fl + H

    rad = math.radians(angle_deg)
    ux, uy = math.cos(rad), math.sin(rad)
    nx, ny = -uy, ux  # +n is +90 deg CCW from u

    birch_mat = _furn_mat("birch_wood")
    lino_mat = _furn_mat("black_linoleum")
    canopy_grey_mat = _furn_mat("stack_canopy_grey")
    olive_steel_mat = _furn_mat("steel_shelf_olive")
    dark_steel_mat = _furn_mat("steel_upright_dark")
    label_white_mat = _furn_mat("stack_label_white")
    glow_mat = _furn_mat("lamp_glow", emissive=True)

    slats_mode = str(end_slats).lower().strip()
    add_start_slats = slats_mode in ("inner", "start", "both")
    add_end_slats = slats_mode in ("outer", "end", "both")

    # =========================================================================
    # SYSTEM B: OPEN MODULAR CANTILEVERED STEEL STACKS (L1, L2 & L3 FANS)
    # =========================================================================
    if construction == "steel_modular":
        n_bays = max(1, round(L / BAY_MODULE_FT))
        bay_step = L / n_bays
        t_upright = 0.14   # ~1.7" wide slim dark slotted central steel post
        d_upright = 0.22   # ~2.6" transverse column depth along center spine
        t_canopy = 0.036
        h_plinth = PLINTH_HEIGHT_M

        # 1. Recessed Matte-Black Steel Base Plinth (`ST-02`)
        plinth_t0 = -D * 0.5 + 0.14 if double_sided else (-D * 0.5 + 0.03)
        plinth_t1 = D * 0.5 - 0.14
        _add_box_local_ft(
            mesh, cx, cy, ux, uy, nx, ny,
            -L * 0.5 + 0.04, L * 0.5 - 0.04,
            plinth_t0, plinth_t1,
            z_fl + 0.001, z_fl + h_plinth,
            dark_steel_mat,
        )

        # 2. Slim Central Dark-Charcoal Slotted Steel Uprights (every 3'-0", OPEN between faces!)
        z_up_bot = z_fl + h_plinth + TOL_M
        z_up_top = z_top - t_canopy - TOL_M
        u_t0 = -d_upright * 0.5 if double_sided else (-D * 0.5 + 0.03)
        u_t1 = d_upright * 0.5 if double_sided else (-D * 0.5 + 0.03 + d_upright)

        for b in range(n_bays + 1):
            s_u = -L * 0.5 + b * bay_step
            if b == 0:
                s_u += t_upright * 0.5
            elif b == n_bays:
                s_u -= t_upright * 0.5
            _add_box_local_ft(
                mesh, cx, cy, ux, uy, nx, ny,
                s_u - t_upright * 0.5, s_u + t_upright * 0.5,
                u_t0, u_t1,
                z_up_bot, z_up_top,
                dark_steel_mat,
            )

        # Utilitarian dark-steel end frames when birch end-slats are absent (Level 1 / Rm 216)
        if not add_start_slats:
            _add_box_local_ft(
                mesh, cx, cy, ux, uy, nx, ny,
                -L * 0.5, -L * 0.5 + 0.055,
                -D * 0.5 + 0.04, D * 0.5 - 0.04,
                z_up_bot, z_up_top,
                olive_steel_mat,
            )
        if not add_end_slats:
            _add_box_local_ft(
                mesh, cx, cy, ux, uy, nx, ny,
                L * 0.5 - 0.055, L * 0.5,
                -D * 0.5 + 0.04, D * 0.5 - 0.04,
                z_up_bot, z_up_top,
                olive_steel_mat,
            )

        # 3. Dark Charcoal-Grey Steel Top Canopy Cap (`ST-02`, `ST-16`)
        _add_box_local_ft(
            mesh, cx, cy, ux, uy, nx, ny,
            -L * 0.5, L * 0.5,
            -D * 0.5, D * 0.5,
            z_top - t_canopy, z_top,
            dark_steel_mat,
        )

        # 4. Optional Integrated Overhead Linear Fluorescent Stack Light Bar (Levels 1 & 2; `29-f1`, `ST-10`, `ST-16`)
        if has_light_bar:
            bar_w = min(0.42, D * 0.28)
            _add_box_local_ft(
                mesh, cx, cy, ux, uy, nx, ny,
                -L * 0.5 + 0.25, L * 0.5 - 0.25,
                -bar_w * 0.5, bar_w * 0.5,
                z_top + 0.004, z_top + 0.055,
                dark_steel_mat,
            )
            _add_box_local_ft(
                mesh, cx, cy, ux, uy, nx, ny,
                -L * 0.5 + 0.35, L * 0.5 - 0.35,
                -bar_w * 0.36, bar_w * 0.36,
                z_top + 0.055, z_top + 0.072,
                glow_mat,
            )

        # 5. Cantilevered Warm Olive-Grey Folded Steel Shelves (`ST-03`: base + 6 cantilevered tiers = 7 tiers)
        bay_bounds: list[tuple[float, float]] = []
        for b in range(n_bays):
            s_a = -L * 0.5 + b * bay_step + (t_upright if b == 0 else t_upright * 0.5)
            s_b = -L * 0.5 + (b + 1) * bay_step - (t_upright if b == n_bays - 1 else t_upright * 0.5)
            bay_bounds.append((s_a, s_b))

        n_tiers = max(1, int(n_shelf_tiers))
        z_sh_bot = z_fl + h_plinth + TOL_M
        z_sh_max = z_top - t_canopy - TOL_M
        dz_tier = (z_sh_max - z_sh_bot) / n_tiers
        shelf_z_levels = [z_sh_bot + k * dz_tier for k in range(n_tiers)]

        for z_k0 in shelf_z_levels:
            z_k1 = z_k0 + 0.020
            for s_a, s_b in bay_bounds:
                sh_s0 = s_a + TOL_FT
                sh_s1 = s_b - TOL_FT
                if sh_s1 <= sh_s0:
                    continue
                if double_sided:
                    _add_box_local_ft(
                        mesh, cx, cy, ux, uy, nx, ny,
                        sh_s0, sh_s1,
                        -D * 0.5 + 0.015, -d_upright * 0.5 - TOL_FT,
                        z_k0, z_k1,
                        olive_steel_mat,
                    )
                    _add_box_local_ft(
                        mesh, cx, cy, ux, uy, nx, ny,
                        sh_s0, sh_s1,
                        d_upright * 0.5 + TOL_FT, D * 0.5 - 0.015,
                        z_k0, z_k1,
                        olive_steel_mat,
                    )
                else:
                    _add_box_local_ft(
                        mesh, cx, cy, ux, uy, nx, ny,
                        sh_s0, sh_s1,
                        u_t1 + TOL_FT, D * 0.5 - 0.015,
                        z_k0, z_k1,
                        olive_steel_mat,
                    )

        # 6. Signature 13-Batten OPEN Vertical Birch End-Screens (`ST-02`, `ST-16`, `obs_04`)
        if add_start_slats:
            _add_open_birch_end_screen(
                mesh, cx, cy, ux, uy, nx, ny,
                s_inner_face=-L * 0.5, out_sign=-1.0,
                depth_ft=D, z_fl=z_fl, z_top=z_top,
                birch_mat=birch_mat, label_mat=label_white_mat,
            )
        if add_end_slats:
            _add_open_birch_end_screen(
                mesh, cx, cy, ux, uy, nx, ny,
                s_inner_face=L * 0.5, out_sign=+1.0,
                depth_ft=D, z_fl=z_fl, z_top=z_top,
                birch_mat=birch_mat, label_mat=label_white_mat,
            )

        # 7. Parametric Book Clusters
        if populate_books:
            _populate_books_on_shelves(
                mesh, cx, cy, ux, uy, nx, ny,
                bay_bounds, shelf_z_levels, z_top, t_canopy, D, d_upright, double_sided, seed,
            )
        return

    # =========================================================================
    # SYSTEM A: SOLID NATURAL BIRCH MILLWORK (MEZZANINE BOOKWALL / COUNTERS)
    # =========================================================================
    t_canopy = COUNTER_CANOPY_M if canopy_style == "counter" else CANOPY_THICK_M
    h_plinth = PLINTH_HEIGHT_M

    n_bays = max(1, round(L / BAY_MODULE_FT))
    t_end = min(DIVIDER_THICK_FT, L * 0.15)
    t_div = min(DIVIDER_THICK_FT, L * 0.12)
    t_sp = min(SPINE_THICK_FT, D * 0.20)

    bay_bounds = []
    if n_bays == 1:
        bay_bounds.append((-L * 0.5 + t_end, L * 0.5 - t_end))
    else:
        bay_step = L / n_bays
        for b in range(n_bays):
            s_a = -L * 0.5 + t_end if b == 0 else (-L * 0.5 + b * bay_step + t_div * 0.5)
            s_b = L * 0.5 - t_end if b == n_bays - 1 else (-L * 0.5 + (b + 1) * bay_step - t_div * 0.5)
            bay_bounds.append((s_a, s_b))

    # Recessed Base Plinth
    plinth_s0 = -L * 0.5 + min(0.067, t_end * 0.8)
    plinth_s1 = L * 0.5 - min(0.067, t_end * 0.8)
    plinth_t0 = -D * 0.5 + (0.125 if double_sided else 0.020)
    plinth_t1 = D * 0.5 - 0.125
    _add_box_local_ft(
        mesh, cx, cy, ux, uy, nx, ny,
        plinth_s0, plinth_s1, plinth_t0, plinth_t1,
        z_fl + 0.001, z_fl + h_plinth,
        birch_mat if not double_sided else lino_mat,
    )

    # Solid Birch End Cheeks & Intermediate Bay Dividers
    z_div_bot = z_fl + h_plinth + TOL_M
    z_div_top = z_top - t_canopy - TOL_M
    _add_box_local_ft(
        mesh, cx, cy, ux, uy, nx, ny,
        -L * 0.5, -L * 0.5 + t_end, -D * 0.5, D * 0.5,
        z_fl + 0.002, z_div_top, birch_mat,
    )
    _add_box_local_ft(
        mesh, cx, cy, ux, uy, nx, ny,
        L * 0.5 - t_end, L * 0.5, -D * 0.5, D * 0.5,
        z_fl + 0.002, z_div_top, birch_mat,
    )
    if n_bays > 1:
        bay_step = L / n_bays
        for b in range(1, n_bays):
            div_s_mid = -L * 0.5 + b * bay_step
            _add_box_local_ft(
                mesh, cx, cy, ux, uy, nx, ny,
                div_s_mid - t_div * 0.5, div_s_mid + t_div * 0.5,
                -D * 0.5 + TOL_FT, D * 0.5 - TOL_FT,
                z_div_bot, z_div_top, birch_mat,
            )

    # Longitudinal Back Panel / Spine
    for s_a, s_b in bay_bounds:
        sp_s0, sp_s1 = s_a + TOL_FT, s_b - TOL_FT
        if sp_s1 <= sp_s0:
            continue
        sp_t0 = -t_sp * 0.5 if double_sided else (-D * 0.5 + TOL_FT)
        sp_t1 = t_sp * 0.5 if double_sided else (-D * 0.5 + t_sp)
        _add_box_local_ft(
            mesh, cx, cy, ux, uy, nx, ny,
            sp_s0, sp_s1, sp_t0, sp_t1,
            z_div_bot, z_div_top, birch_mat,
        )

    # Top Canopy Board
    z_can_bot, z_can_top = z_top - t_canopy, z_top
    if canopy_style == "counter":
        c_t0 = -D * 0.5 if not double_sided else (-D * 0.5 - 0.15)
        _add_box_local_ft(
            mesh, cx, cy, ux, uy, nx, ny,
            -L * 0.5 - 0.12, L * 0.5 + 0.12, c_t0, D * 0.5 + 0.15,
            z_can_bot, z_can_top, birch_mat,
        )
    elif canopy_style == "slate_grey":
        _add_box_local_ft(
            mesh, cx, cy, ux, uy, nx, ny,
            -L * 0.5, L * 0.5, -D * 0.5, D * 0.5,
            z_can_bot, z_can_top,
            top_attrs=canopy_grey_mat, side_attrs=birch_mat, bottom_attrs=birch_mat,
        )
    else:
        _add_box_local_ft(
            mesh, cx, cy, ux, uy, nx, ny,
            -L * 0.5, L * 0.5, -D * 0.5, D * 0.5,
            z_can_bot, z_can_top, birch_mat,
        )

    # Optional warm concealed linear under-soffit glow (`MZ-11`, `MZ-13`, `MZ-14`)
    if has_cove_light:
        _add_box_local_ft(
            mesh, cx, cy, ux, uy, nx, ny,
            -L * 0.5 + 0.12, L * 0.5 - 0.12,
            D * 0.5 - 0.22, D * 0.5 - 0.06,
            z_can_bot - 0.022, z_can_bot - 0.003,
            glow_mat,
        )

    # Horizontal Birch Shelves
    n_tiers = max(1, int(n_shelf_tiers))
    z_sh_bot = z_fl + h_plinth + TOL_M
    z_sh_max = z_top - t_canopy - TOL_M
    dz_tier = (z_sh_max - z_sh_bot) / n_tiers
    shelf_z_levels = [z_sh_bot + k * dz_tier for k in range(n_tiers)]

    for z_k0 in shelf_z_levels:
        z_k1 = z_k0 + SHELF_THICK_M
        for s_a, s_b in bay_bounds:
            sh_s0, sh_s1 = s_a + TOL_FT, s_b - TOL_FT
            if sh_s1 <= sh_s0:
                continue
            if double_sided:
                _add_box_local_ft(
                    mesh, cx, cy, ux, uy, nx, ny,
                    sh_s0, sh_s1, -D * 0.5 + 0.015, -t_sp * 0.5 - TOL_FT,
                    z_k0, z_k1, birch_mat,
                )
                _add_box_local_ft(
                    mesh, cx, cy, ux, uy, nx, ny,
                    sh_s0, sh_s1, t_sp * 0.5 + TOL_FT, D * 0.5 - 0.015,
                    z_k0, z_k1, birch_mat,
                )
            else:
                _add_box_local_ft(
                    mesh, cx, cy, ux, uy, nx, ny,
                    sh_s0, sh_s1, -D * 0.5 + t_sp + TOL_FT, D * 0.5 - 0.015,
                    z_k0, z_k1, birch_mat,
                )

    if add_start_slats:
        _add_open_birch_end_screen(
            mesh, cx, cy, ux, uy, nx, ny,
            s_inner_face=-L * 0.5, out_sign=-1.0,
            depth_ft=D, z_fl=z_fl, z_top=z_top,
            birch_mat=birch_mat, label_mat=label_white_mat,
        )
    if add_end_slats:
        _add_open_birch_end_screen(
            mesh, cx, cy, ux, uy, nx, ny,
            s_inner_face=L * 0.5, out_sign=+1.0,
            depth_ft=D, z_fl=z_fl, z_top=z_top,
            birch_mat=birch_mat, label_mat=label_white_mat,
        )

    if populate_books:
        _populate_books_on_shelves(
            mesh, cx, cy, ux, uy, nx, ny,
            bay_bounds, shelf_z_levels, z_top, t_canopy, D, t_sp, double_sided, seed,
        )


def add_aalto_curved_bookwall_ft(
    mesh,
    center_ft: tuple[float, float],
    radius_ft: float,
    deg_start: float,
    deg_end: float,
    z_floor_m: float,
    height_m: float = 1.24,
    depth_ft: float = 1.15,
    n_shelf_tiers: int = 3,
    face_inward: bool = True,
    has_cove_light: bool = True,
    seed: int = 0,
):
    """Construct Alvar Aalto's faceted curved birch Reference Bookwall (`13-a13`, `MZ-11/13/14`)."""
    cx, cy = float(center_ft[0]), float(center_ft[1])
    r = float(radius_ft)
    d_span = abs(deg_end - deg_start)
    arc_len = r * math.radians(d_span)
    n_facets = max(2, round(arc_len / BAY_MODULE_FT))
    d_step = (deg_end - deg_start) / n_facets

    for i in range(n_facets):
        d0 = deg_start + i * d_step
        d1 = d0 + d_step
        rad0 = math.radians(d0)
        rad1 = math.radians(d1)

        p0 = (cx + r * math.cos(rad0), cy + r * math.sin(rad0))
        p1 = (cx + r * math.cos(rad1), cy + r * math.sin(rad1))

        vx = p1[0] - p0[0]
        vy = p1[1] - p0[1]
        chord_len = math.hypot(vx, vy)
        if chord_len < 0.1:
            continue

        mid_x = (p0[0] + p1[0]) * 0.5
        mid_y = (p0[1] + p1[1]) * 0.5
        chord_deg = math.degrees(math.atan2(vy, vx))

        chord_rad = math.radians(chord_deg)
        nx = -math.sin(chord_rad)
        ny = math.cos(chord_rad)
        to_center_x = cx - mid_x
        to_center_y = cy - mid_y
        dot_inward = nx * to_center_x + ny * to_center_y

        if face_inward:
            if dot_inward < 0.0:
                chord_deg = (chord_deg + 180.0) % 360.0
        else:
            if dot_inward > 0.0:
                chord_deg = (chord_deg + 180.0) % 360.0

        add_aalto_bookcase_ft(
            mesh,
            center_ft=(mid_x, mid_y),
            length_ft=chord_len,
            depth_ft=depth_ft,
            angle_deg=chord_deg,
            z_floor_m=z_floor_m,
            height_m=height_m,
            double_sided=False,
            n_shelf_tiers=n_shelf_tiers,
            canopy_style="birch",
            end_slats="none",
            construction="birch_millwork",
            has_cove_light=has_cove_light,
            populate_books=True,
            seed=seed + i * 19,
        )
