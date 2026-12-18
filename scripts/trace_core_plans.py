"""Generate architectural-CAD-grade SemanticPrimitives for core floor plans 06-a6, 05-a5, 04-a4, 03-a3."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from phiarchitect.mountangel.vectors import (
    AaltoGeometry as G,
)
from phiarchitect.mountangel.vectors import (
    _line_intersect_2d,
    arc_pts,
    ft,
    get_faceted_curtain_bays_ft,
    get_h_pier_brick_veneer_polygons_ft,
    get_h_pier_polygons_ft,
    get_l1_inner_pentagon_ft,
    get_level3_envelope_ft,
    get_north_perimeter_with_pockets_ft,
    get_well_stairs_ft,
    polar_pt,
)

SHEETS_DIR = REPO_ROOT / "drawings" / "sheets"

MAT_CONC = "concrete_board_formed"
MAT_BRICK = "brick_fired_clay"
MAT_STEEL = "steel_a36"
MAT_GLASS = "glass_architectural"
MAT_GYPSUM = "clt_plywood_laminated"
MAT_CASEWORK = "timber_douglas_fir"
MAT_WOOD_STRUCT = "timber_douglas_fir"

SCAN_CONICAL_SKYLIGHTS_FT: list[tuple[float, float]] = [
    (-110.5, -26.5),
    (-93.5, -26.5),
    (-76.5, -12.5),
    (-59.5, -12.5),
    (-43.0, -12.5),
    (-28.0, -12.5),
    (-13.0, -14.2),
    (3.5, -14.2),
    (-76.5, -27.5),
    (-59.5, -27.5),
    (-13.0, -27.5),
    (3.5, -27.5),
    (-9.5, 6.0),
    (4.5, 6.0),
]

SCAN_ROOF_OPENINGS_FT: list[tuple[float, float, float]] = [
    (-53.0, 36.5, 4.0),
    (-19.5, 62.5, 4.2),
    (23.0, 68.5, 4.2),
    (55.0, 48.0, 4.2),
    (1.5, -3.5, 4.2),
    (-64.5, -34.5, 4.0),
    (44.0, -35.5, 4.2),
]


# Single canonical plumb geometry table anchored to double-scale 06-a6 + AaltoGeometry
VERTICAL_STACK: dict[str, Any] = {
    "x_west_wing": G.X_WEST_WING,     # -129.417 ft
    "x_south_step": G.X_SOUTH_STEP,   # -91.167 ft
    "x_elev_e": G.X_ELEV_E,           # -80.833 ft
    "x_lounge_e": G.X_LOUNGE_E,       # +52.167 ft
    "x_aud_e": G.X_AUD_E,             # +62.417 ft
    "y_grid5_wall": -7.8,
    "y_grid4_wall": -21.8,
    "y_grid3_wall": -30.7,
    "y_grid2_wall": G.GRID_Y["2"],    # -51.667 ft
    "y_grid1_wall": G.GRID_Y["1"],    # -61.000 ft
    "elev": {
        "x_w": -87.2,
        "x_e": G.X_ELEV_E,
        "y_n": 0.4,
        "y_s": -8.0,
        "thick": 0.85,
    },
    "stair14": {
        "x_w": -74.8,
        "x_mid": -70.8,
        "x_e": -66.5,
        "y_n": 0.4,
        "y_s": -21.8,
    },
    "west_stair_walls": [
        ("sw2-w-nw", (-46.0, 23.1), (-38.0, 20.1)),
        ("sw2-w-ne", (-35.0, 18.9), (-26.5, 15.7)),
        ("sw2-w-end", (-46.0, 23.1), (-47.8, 18.0)),
        ("sw2-w-mid", (-47.8, 18.0), (-32.0, 12.1)),
        ("sw2-w-s", (-49.2, 13.2), (-33.5, 7.3)),
    ],
    "east_stair_walls": [
        ("sw2-e-nw", (21.0, 28.7), (29.0, 36.1)),
        ("sw2-e-ne", (31.5, 38.5), (38.0, 45.0)),
        ("sw2-e-end", (37.6, 45.4), (41.6, 41.7)),
        ("sw2-e-mid", (29.4, 30.7), (41.6, 41.7)),
        ("sw2-e-s", (33.1, 27.1), (44.9, 38.1)),
    ],
    "inner_well_piers": [
        ((-18.5, 10.6), (-15.7, 9.6)),
        ((-11.8, 20.1), (-10.0, 17.8)),
        ((-1.9, 24.5), (-1.5, 21.5)),
        ((8.8, 23.6), (7.9, 20.7)),
        ((17.6, 17.5), (15.4, 15.6)),
    ],
    "l2_inner_cols": [
        ("well-bot-w", (-3.0, 2.2)),
        ("well-bot-e", (11.6, 2.2)),
    ],
}


def _l1_north_bay_segments() -> tuple[
    list[tuple[tuple[float, float], tuple[float, float]]],
    list[tuple[tuple[float, float], tuple[float, float]]],
]:
    """Compute canonical Level 1 stepped-back north concrete face joined flush to Level 1 H-column U-channels."""
    bays = get_faceted_curtain_bays_ft()
    uB, uC, uD = get_h_pier_polygons_ft(level=1)

    def _bay_offset_end(p0: tuple[float, float], p1: tuple[float, float], pt: tuple[float, float], at_start: bool) -> tuple[float, float]:
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dy)
        ux, uy = dx / L, dy / L
        nx_in, ny_in = uy, -ux
        d = (pt[0] - p0[0]) * nx_in + (pt[1] - p0[1]) * ny_in
        if at_start:
            return (p0[0] + nx_in * d - ux * 0.5, p0[1] + ny_in * d - uy * 0.5)
        return (p1[0] + nx_in * d, p1[1] + ny_in * d)

    bay_segs: list[tuple[tuple[float, float], tuple[float, float]]] = [
        (_bay_offset_end(*bays[0], uB[0], at_start=True), uB[0]),
        (uB[1], uC[0]),
        (uC[1], uD[0]),
        (uD[1], _bay_offset_end(*bays[3], uD[1], at_start=False)),
    ]
    pockets: list[tuple[tuple[float, float], tuple[float, float]]] = [
        (uB[0], uB[1]),
        (uC[0], uC[1]),
        (uD[0], uD[1]),
    ]
    return bay_segs, pockets


def _reconcile_measured_facts(
    record: dict[str, Any],
    detail_id: str,
    px_x: float,
    px_y: float,
) -> None:
    """Recompute measured_px / measured_ft / residual_in consistently for calibrated details."""
    for fact in record.get("facts", []):
        if fact.get("detail_id") != detail_id:
            continue
        if fact.get("measured_px") is None or fact.get("nominal_value") is None:
            continue
        scale = px_y if fact.get("measure_axis") == "y" else px_x
        nominal = float(fact["nominal_value"])
        m_px = round(nominal * scale, 2)
        m_ft = round(m_px / scale, 4)
        res_in = round((m_ft - nominal) * 12.0, 3)
        fact["measured_px"] = m_px
        fact["measured_ft"] = m_ft
        fact["residual_in"] = res_in


def _r(val: float) -> float:
    return round(float(val), 3)


def _pts_r(pts: list[tuple[float, float]]) -> list[list[float]]:
    return [[_r(x), _r(y)] for x, y in pts]


def rect_poly(x0: float, y0: float, x1: float, y1: float) -> list[list[float]]:
    return _pts_r([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])


def thick_wall_poly(
    p0: tuple[float, float],
    p1: tuple[float, float],
    thickness_ft: float,
    offset_ratio: float = 0.0,
) -> list[list[float]]:
    """Extrude segment p0->p1 into a closed wall polygon of given thickness (ft).

    ``offset_ratio=0.0`` centers on the segment; ``+0.5`` shifts left of p0->p1; ``-0.5`` shifts right.
    """
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    length = math.hypot(dx, dy)
    if length < 1e-6:
        return rect_poly(p0[0], p0[1], p0[0] + 0.1, p0[1] + 0.1)
    nx, ny = -dy / length, dx / length
    c = offset_ratio * thickness_ft
    d_lo = c - 0.5 * thickness_ft
    d_hi = c + 0.5 * thickness_ft
    return _pts_r([
        (p0[0] + nx * d_lo, p0[1] + ny * d_lo),
        (p1[0] + nx * d_lo, p1[1] + ny * d_lo),
        (p1[0] + nx * d_hi, p1[1] + ny * d_hi),
        (p0[0] + nx * d_hi, p0[1] + ny * d_hi),
    ])


def circle_poly(cx: float, cy: float, r_ft: float, n: int = 18) -> list[list[float]]:
    pts: list[list[float]] = []
    for i in range(n):
        a = 2.0 * math.pi * i / n
        pts.append([_r(cx + r_ft * math.cos(a)), _r(cy + r_ft * math.sin(a))])
    return pts


def _clip_ray_to_box(
    p0: tuple[float, float],
    p1: tuple[float, float],
    xmin: float,
    ymin: float,
    xmax: float,
    ymax: float,
) -> list[list[float]] | None:
    """Liang-Barsky line clipping so rays stay cleanly within visible sheet margins."""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    t0, t1 = 0.0, 1.0
    for p, q in (
        (-dx, p0[0] - xmin),
        (dx, xmax - p0[0]),
        (-dy, p0[1] - ymin),
        (dy, ymax - p0[1]),
    ):
        if abs(p) < 1e-9:
            if q < 0:
                return None
        else:
            r = q / p
            if p < 0:
                if r > t1:
                    return None
                t0 = max(t0, r)
            else:
                if r < t0:
                    return None
                t1 = min(t1, r)
    return _pts_r([
        (p0[0] + t0 * dx, p0[1] + t0 * dy),
        (p0[0] + t1 * dx, p0[1] + t1 * dy),
    ])


def _stair_treads(
    origin: tuple[float, float],
    along_dx: float,
    along_dy: float,
    run_len: float,
    width_dx: float,
    width_dy: float,
    n_treads: int,
) -> list[list[list[float]]]:
    """Generate tread rung polylines for a stair run."""
    segs: list[list[list[float]]] = []
    for i in range(1, n_treads):
        s = run_len * i / n_treads
        x0 = origin[0] + along_dx * s
        y0 = origin[1] + along_dy * s
        segs.append(_pts_r([(x0, y0), (x0 + width_dx, y0 + width_dy)]))
    return segs


def _bay_curtain_lines(bays: list[tuple[tuple[float, float], tuple[float, float]]], n_mullions: int = 8) -> list[list[list[float]]]:
    """Generate exterior curtain-wall glazing outer/inner line + mullion crossbars."""
    out: list[list[list[float]]] = []
    for p0, p1 in bays:
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dy)
        ux, uy = dx / L, dy / L
        # Inward normal toward WP #3A
        nx, ny = uy, -ux
        q0 = (p0[0] + ux * 1.0 + nx * 0.45, p0[1] + uy * 1.0 + ny * 0.45)
        q1 = (p1[0] - ux * 1.0 + nx * 0.45, p1[1] - uy * 1.0 + ny * 0.45)
        out.append(_pts_r([q0, q1]))
        out.append(_pts_r([(q0[0] + nx * 0.55, q0[1] + ny * 0.55), (q1[0] + nx * 0.55, q1[1] + ny * 0.55)]))
        for k in range(1, n_mullions):
            t = k / n_mullions
            mx = q0[0] + (q1[0] - q0[0]) * t
            my = q0[1] + (q1[1] - q0[1]) * t
            out.append(_pts_r([(mx, my), (mx + nx * 0.55, my + ny * 0.55)]))
    return out


class TraceBuilder:
    def __init__(self, prefix: str, detail_id: str) -> None:
        self.prefix = prefix
        self.detail_id = detail_id
        self.items: list[dict[str, Any]] = []
        self._seq = 0

    def add(
        self,
        slug: str,
        kind: str,
        points_ft: list[list[float]],
        *,
        closed: bool = False,
        thickness_in: float | None = None,
        fabrica_material_id: str | None = None,
        ingetrazo_layer: str = "L-ARCH-TRACED",
        notes: str = "",
        label: str | None = None,
    ) -> None:
        self._seq += 1
        self.items.append({
            "id": f"{self.prefix}-{self._seq:03d}-{slug}",
            "detail_id": self.detail_id,
            "kind": kind,
            "points_ft": points_ft,
            "closed": closed,
            "thickness_in": thickness_in,
            "material_id": None,
            "fabrica_material_id": fabrica_material_id,
            "ingetrazo_layer": ingetrazo_layer,
            "notes": notes,
            "label": label,
        })

    def wall_poly(self, slug: str, pts: list[list[float]], notes: str = "", mat: str = MAT_CONC, kind: str = "structural_wall", thick_in: float = 12.0) -> None:
        self.add(slug, kind, pts, closed=True, thickness_in=thick_in, fabrica_material_id=mat, ingetrazo_layer="L-WALL-CONC" if mat == MAT_CONC else "L-WALL-BRICK", notes=notes)

    def part_seg(self, slug: str, p0: tuple[float, float], p1: tuple[float, float], thick_ft: float = 0.5, notes: str = "", mat: str = MAT_GYPSUM) -> None:
        self.add(slug, "interior_partition", thick_wall_poly(p0, p1, thick_ft), closed=True, thickness_in=round(thick_ft * 12, 1), fabrica_material_id=mat, ingetrazo_layer="L-WALL-INT", notes=notes)


def _add_wps(tb: TraceBuilder, xmin: float, ymin: float, xmax: float, ymax: float, *, include_all_wps: bool = False) -> None:
    wps: list[tuple[str, tuple[float, float]]] = [
        ("WP3", G.WP3),
        ("WP3A", G.WP3A),
        ("WP4", G.WP4),
        ("WP5", G.WP5),
        ("WP6", G.WP6),
        ("WP8", G.WP8),
    ]
    if include_all_wps:
        wps.extend([("WP1", G.WP1), ("WP2", G.WP2), ("WP10", G.WP10)])
    for lbl, pt in wps:
        if xmin <= pt[0] <= xmax and ymin <= pt[1] <= ymax:
            tb.add(lbl.lower(), "working_point", [[_r(pt[0]), _r(pt[1])]], notes=f"Working Point {lbl}", ingetrazo_layer="L-ANNO-WP", label=lbl)


def _add_shared_rays_and_wps(
    tb: TraceBuilder,
    *,
    xmin: float,
    ymin: float,
    xmax: float,
    ymax: float,
    include_all_wps: bool = False,
    emit_wps: bool = True,
) -> None:
    rays = [
        ("A", G.WP2, polar_pt(G.WP2, 130.0, G.RAY_A_DEG), "Regulating Ray A (WP #2 -> Well_W_South -> WP #4)"),
        ("B", G.WP3, polar_pt(G.WP3, 130.0, G.RAY_B_DEG), "Regulating Ray B (WP #3 -> Well_1 -> Pair_B -> WP #5)"),
        ("C", G.WP3, polar_pt(G.WP3, 130.0, G.RAY_C_DEG), "Regulating Ray C (WP #3 -> Well_2 -> Pair_C -> WP #7/#6)"),
        ("D", G.WP3, polar_pt(G.WP3, 130.0, G.RAY_D_DEG), "Regulating Ray D (WP #3 -> WP #3A -> Well_3 -> Pair_D -> WP #9/#8)"),
        ("E", G.WP2, polar_pt(G.WP2, 145.0, G.RAY_E_DEG), "Regulating Ray E (WP #2 -> Well_4_ENE -> PT_LOUNGE_JUNC -> WP #10)"),
    ]
    for letter, p0, p1, note in rays:
        clipped = _clip_ray_to_box(p0, p1, xmin, ymin, xmax, ymax)
        if clipped:
            # Put bubble at outer clipped endpoint so it sits outside the building
            rev = [clipped[1], clipped[0]]
            tb.add(f"ray-{letter.lower()}", "regulating_ray", rev, notes=note, ingetrazo_layer="L-ANNO-REGL", label=letter)

    if emit_wps:
        _add_wps(tb, xmin, ymin, xmax, ymax, include_all_wps=include_all_wps)


def _add_grid_lines(tb: TraceBuilder, xmin: float, xmax: float, grids: list[tuple[str, float]]) -> None:
    for gname, gy in grids:
        tb.add(
            f"grid-{gname}",
            "grid_line",
            _pts_r([(xmin, gy), (xmax, gy)]),
            ingetrazo_layer="L-ANNO-GRID",
            notes=f"Structural Grid Line {gname} (y={gy:.2f}')",
            label=gname,
        )


def _add_switchback_stairs(
    tb: TraceBuilder,
    *,
    stair_mat: str,
    include_walls: bool = True,
    include_flights: bool = True,
    note_prefix: str = "",
) -> None:
    if include_walls:
        for slug, p0, p1 in VERTICAL_STACK["west_stair_walls"] + VERTICAL_STACK["east_stair_walls"]:
            tb.wall_poly(slug, thick_wall_poly(p0, p1, 0.8), f"{note_prefix}Switchback stair concrete wall {slug}", mat=MAT_CONC, thick_in=9.6)

    if include_flights:
        e_mid0, e_mid1 = (29.4, 30.7), (41.6, 41.7)
        flights = [
            ("stair-well-w1", thick_wall_poly((-46.9, 20.6), (-32.0, 15.0), 4.1), f"{note_prefix}West Switchback Stair Upper Flight"),
            ("stair-well-w2", thick_wall_poly((-48.5, 15.6), (-32.7, 9.7), 4.1), f"{note_prefix}West Switchback Stair Lower Flight"),
            ("stair-well-e1", thick_wall_poly(e_mid0, e_mid1, 4.0, offset_ratio=0.58), f"{note_prefix}East Switchback Stair Inner Flight"),
            ("stair-well-e2", thick_wall_poly(e_mid0, e_mid1, 4.0, offset_ratio=-0.58), f"{note_prefix}East Switchback Stair Outer Flight"),
        ]
        for slug, pts, note in flights:
            tb.add(slug, "stair_flight", pts, closed=True, fabrica_material_id=stair_mat, ingetrazo_layer="L-STAIR", notes=note)


def _add_elevator_shaft(tb: TraceBuilder, slug_prefix: str, *, mat: str = MAT_CONC) -> None:
    el = VERTICAL_STACK["elev"]
    xw, xe, yn, ys, th = el["x_w"], el["x_e"], el["y_n"], el["y_s"], el["thick"]
    tb.wall_poly(f"{slug_prefix}-w", thick_wall_poly((xw, yn), (xw, ys), th), "Elevator shaft west wall", mat=mat, thick_in=10.2)
    tb.wall_poly(f"{slug_prefix}-s", thick_wall_poly((xw, ys), (xe, ys), th), "Elevator shaft south wall", mat=mat, thick_in=10.2)
    tb.wall_poly(f"{slug_prefix}-e", thick_wall_poly((xe, yn), (xe, ys), th), "Elevator shaft east wall", mat=mat, thick_in=10.2)
    tb.wall_poly(f"{slug_prefix}-n", thick_wall_poly((xw, yn), (xe, yn), th), "Elevator shaft north wall", mat=mat, thick_in=10.2)


def _add_inner_well_piers(tb: TraceBuilder, note_prefix: str = "") -> None:
    for idx, (p0, p1) in enumerate(VERTICAL_STACK["inner_well_piers"], start=1):
        tb.wall_poly(f"inner-well-pier-{idx}", thick_wall_poly(p0, p1, 1.0), f"{note_prefix}Inner Radial Concrete Well Pier #{idx}", mat=MAT_CONC, thick_in=12.0)


def _ray_circle_pt(
    origin: tuple[float, float],
    deg: float,
    center: tuple[float, float],
    radius_ft: float,
) -> tuple[float, float]:
    rad = math.radians(deg)
    ux, uy = math.cos(rad), math.sin(rad)
    dx, dy = origin[0] - center[0], origin[1] - center[1]
    b = 2.0 * (dx * ux + dy * uy)
    c = dx * dx + dy * dy - radius_ft * radius_ft
    t = (-b + math.sqrt(max(0.0, b * b - 4.0 * c))) / 2.0
    return (origin[0] + t * ux, origin[1] + t * uy)


def _add_l3_overhead(tb: TraceBuilder, *, include_drum: bool = False) -> None:
    """Emit Level 3 Overhead / RCP elements shared identically by 05-a5 and 10-a10."""
    p_in = _pts_r(arc_pts(G.WP3A, G.R_SCOOP_INNER, 16.0, 165.0, steps=40))
    p_out = _pts_r(arc_pts(G.WP3A, G.R_SCOOP_OUTER, 16.0, 165.0, steps=40))
    tb.add("ovhd-scoop-inner", "overhead_line", p_in, ingetrazo_layer="L-CLNG-OVHD", notes="Overhead R=28'-10\" Daylight Scoop Inner Opening (A5 <-> A10)")
    tb.add("ovhd-scoop-outer", "overhead_line", p_out, ingetrazo_layer="L-CLNG-OVHD", notes="Overhead R=41'-2\" Daylight Scoop Outer Opening (A5 <-> A10)")
    tb.add("ovhd-scoop-end-w", "overhead_line", _pts_r([polar_pt(G.WP3A, G.R_SCOOP_INNER, 165.0), polar_pt(G.WP3A, G.R_SCOOP_OUTER, 165.0)]), ingetrazo_layer="L-CLNG-OVHD", notes="Daylight Scoop West End Cheek Overhead")
    tb.add("ovhd-scoop-end-e", "overhead_line", _pts_r([polar_pt(G.WP3A, G.R_SCOOP_INNER, 16.0), polar_pt(G.WP3A, G.R_SCOOP_OUTER, 16.0)]), ingetrazo_layer="L-CLNG-OVHD", notes="Daylight Scoop East End Cheek Overhead")

    for letter, deg in (("b", G.RAY_B_DEG), ("c", G.RAY_C_DEG), ("d", G.RAY_D_DEG)):
        q0 = _ray_circle_pt(G.WP3, deg, G.WP3A, G.R_SCOOP_INNER)
        q1 = _ray_circle_pt(G.WP3, deg, G.WP3A, G.R_SCOOP_OUTER)
        tb.add(f"ovhd-hdr-{letter}", "overhead_line", thick_wall_poly(q0, q1, 1.67), closed=True, fabrica_material_id=MAT_CONC, ingetrazo_layer="L-CLNG-OVHD", notes=f"Overhead 24WF68 Header Beam Casing along Ray {letter.upper()}")

    if include_drum:
        tb.add("ovhd-wood-drum-in", "overhead_line", _pts_r(arc_pts(G.WP3A, G.R_DESK_INNER, 10.0, 170.0, steps=32)), fabrica_material_id=MAT_WOOD_STRUCT, ingetrazo_layer="L-CLNG-OVHD", notes="Slatted Wood Drum Inner Ring R=11'-0\"")
        tb.add("ovhd-wood-drum-out", "overhead_line", _pts_r(arc_pts(G.WP3A, G.R_GALLERY_RAIL, 10.0, 170.0, steps=36)), fabrica_material_id=MAT_WOOD_STRUCT, ingetrazo_layer="L-CLNG-OVHD", notes="Slatted Wood Drum Outer Ring R=22'-0\"")

    for idx, (cx, cy) in enumerate(SCAN_CONICAL_SKYLIGHTS_FT, start=1):
        tb.add(f"ovhd-oculus-{idx:02d}", "overhead_line", circle_poly(cx, cy, 2.0, n=16), closed=True, fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-CLNG-OVHD", notes=f"Overhead Conical Skylight Oculus #{idx} (R=2.00')")


def _add_l2_overhead(tb: TraceBuilder) -> None:
    """Emit Level 2 Overhead / RCP elements shared identically by 04-a4 and 09-a9."""
    tb.add("ovhd-well-31", "overhead_line", _pts_r(arc_pts(G.WP3A, G.R_WELL_L2_WALL, 12.0, 168.0, steps=40)), ingetrazo_layer="L-CLNG-OVHD", notes="Overhead R=31'-10\" Mezzanine Parapet Edge (A4 <-> A9)")
    tb.add("ovhd-well-44", "overhead_line", _pts_r(arc_pts(G.WP3A, G.R_MEZZ_OPENING, 12.0, 168.0, steps=40)), ingetrazo_layer="L-CLNG-OVHD", notes="Overhead R=44'-0\" Open to Level 3 Floor Above (A4 <-> A9)")
    tb.add("ovhd-slope-47", "overhead_line", _pts_r(arc_pts(G.WP3A, 47.5, 14.0, 166.0, steps=40)), ingetrazo_layer="L-CLNG-OVHD", notes="Overhead Sloped Soffit Crease R=47'-6\" (A4 <-> A9)")
    for letter, deg, col_key, r_end in (
        ("b", G.RAY_B_DEG, "Well_1_WNW", 82.0),
        ("c", G.RAY_C_DEG, "Well_2_NNW", 85.0),
        ("d", G.RAY_D_DEG, "Well_3_NNE", 94.0),
    ):
        p0 = G.WELL_COLS_FT[col_key]
        p1 = polar_pt(G.WP3, r_end, deg)
        tb.add(f"ovhd-girder-{letter}", "overhead_line", _pts_r([p0, p1]), ingetrazo_layer="L-CLNG-OVHD", notes=f"Overhead Radial Concrete Girder along Ray {letter.upper()} (A4 <-> A9)")


def _add_l1_overhead(tb: TraceBuilder) -> None:
    """Emit Level 1 Overhead / Extent-Above elements shared identically by 03-a3 and 08-a8."""
    V = VERTICAL_STACK
    st = V["stair14"]
    tb.add("l1-above-west", "overhead_line", _pts_r([(-87.2, 0.4), (V["x_west_wing"], 0.4), (V["x_west_wing"], V["y_grid3_wall"]), (V["x_elev_e"], V["y_grid3_wall"])]), ingetrazo_layer="L-CLNG-OVHD", notes="Extent of Level 2 West Wing Above (A3 <-> A8)")
    tb.add("l1-above-south", "overhead_line", _pts_r([(st["x_e"], V["y_grid4_wall"]), (V["x_aud_e"], V["y_grid4_wall"])]), ingetrazo_layer="L-CLNG-OVHD", notes="Extent of Level 2 Mechanical Wall Above (Grid 4, A3 <-> A8)")
    for letter, deg, col_key, r_end in (
        ("b", G.RAY_B_DEG, "Well_1_WNW", 82.0),
        ("c", G.RAY_C_DEG, "Well_2_NNW", 85.0),
        ("d", G.RAY_D_DEG, "Well_3_NNE", 94.0),
    ):
        p0 = G.WELL_COLS_FT[col_key]
        p1 = polar_pt(G.WP3, r_end, deg)
        tb.add(f"ovhd-girder-{letter}", "overhead_line", _pts_r([p0, p1]), ingetrazo_layer="L-CLNG-OVHD", notes=f"Overhead Radial Concrete Rib/Girder along Ray {letter.upper()} (A3 <-> A8)")


def _add_l2_inner_cols(tb: TraceBuilder) -> None:
    for cname, pt in VERTICAL_STACK["l2_inner_cols"]:
        tb.add(cname, "column_round", circle_poly(pt[0], pt[1], 0.583), closed=True, thickness_in=14.0, fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STR-COL", notes="14\" dia Level-2 inner reading well column")


def build_06_a6(record: dict[str, Any]) -> None:
    # Fix calibration on PLAN/A6 using verified anisotropic fit and calibrate 1/A6, 2/A6, 3/A6
    for det in record["details"]:
        did = det["detail_id"]
        if did == "PLAN/A6":
            det["origin_px"] = [693.7, 693.6]
            det["px_per_ft_x"] = 6.748
            det["px_per_ft_y"] = 6.706
            det["rot_deg"] = 0.24
            det["status"] = "traced"
        elif did == "1/A6":
            det["px_per_ft_x"] = 40.49
            det["px_per_ft_y"] = 40.24
            det["origin_px"] = [143.2, 3.6]
            det["rot_deg"] = 0.0
            det["status"] = "traced"
        elif did == "2/A6":
            det["px_per_ft_x"] = 40.49
            det["px_per_ft_y"] = 40.24
            det["origin_px"] = [311.5, 19.5]
            det["rot_deg"] = 0.0
            det["status"] = "traced"
        elif did == "3/A6":
            det["px_per_ft_x"] = 40.49
            det["px_per_ft_y"] = 40.24
            det["origin_px"] = [476.0, 24.5]
            det["rot_deg"] = 0.0
            det["status"] = "traced"

    _reconcile_measured_facts(record, "PLAN/A6", 6.748, 6.706)

    tb = TraceBuilder("a6", "PLAN/A6")
    # Clip rays/grids cleanly inside visible region of PLAN/A6 scan
    _add_shared_rays_and_wps(tb, xmin=-94.0, ymin=-2.0, xmax=56.0, ymax=96.0)
    _add_grid_lines(tb, -93.0, 56.0, [("6", 0.0)])

    # 3 North Faceted H-Columns + 5" Brick Veneer U-Wraps + L1/L2 inner concrete line
    l2_piers = get_h_pier_polygons_ft(level=2)
    for idx, poly in enumerate(get_h_pier_polygons_ft(level=3), start=1):
        tb.wall_poly(f"h-col-{idx}", poly, f"Concrete H-Column Pier #{idx} (Level 3)", mat=MAT_CONC, kind="h_column", thick_in=14.0)
        p2 = l2_piers[idx - 1]
        tb.add(f"h-col-l2ext-{idx}", "datum_line", _pts_r([poly[10], p2[10], p2[11], poly[11]]), ingetrazo_layer="L-ANNO-REF", notes=f"H-Column #{idx} left inner leg L1/L2 +1'-6\" concrete line")
        tb.add(f"h-col-l2ext-r-{idx}", "datum_line", _pts_r([poly[6], p2[6], p2[7], poly[7]]), ingetrazo_layer="L-ANNO-REF", notes=f"H-Column #{idx} right inner leg L1/L2 +1'-6\" concrete line")
    for idx, bpoly in enumerate(get_h_pier_brick_veneer_polygons_ft(), start=1):
        tb.wall_poly(
            f"h-col-brick-{idx}",
            bpoly,
            f"5\" Buff-Brick Veneer U-Wrap on H-Column Pier #{idx} (4\" brick + 1\" cavity)",
            mat=MAT_BRICK,
            kind="structural_wall",
            thick_in=5.0,
        )

    # Outer brick veneer wall segments & inner concrete face lines flanking H-columns on PLAN/A6 (no invented mullions)
    bays = get_faceted_curtain_bays_ft()
    for b_idx, (p0, p1) in enumerate(bays[:3], start=1):
        tb.wall_poly(f"bay-wall-{b_idx}", thick_wall_poly(p0, p1, 1.05, offset_ratio=-0.10), f"Faceted Curtain Bay #{b_idx} Masonry & Sill Wall (Face of Brick)", mat=MAT_BRICK, thick_in=12.5)
        tb.add(f"bay-conc-{b_idx}", "datum_line", _pts_r([p0, p1]), fabrica_material_id=MAT_CONC, ingetrazo_layer="L-WALL-CONC", notes=f"Bay #{b_idx} Face of Concrete at Levels 2 & 3")

    # Bay D-E stub starting cleanly at bays[3][0] (east flange of H-Column #3) and clipped to x=56.0
    b4_p0, b4_p1 = bays[3]
    t_b4 = (56.0 - b4_p0[0]) / (b4_p1[0] - b4_p0[0])
    b4_clip = (56.0, b4_p0[1] + t_b4 * (b4_p1[1] - b4_p0[1]))
    tb.wall_poly("bay-wall-4-stub", thick_wall_poly(b4_p0, b4_clip, 1.05, offset_ratio=-0.10), "East Curtain Bay #4 masonry & sill wall stub (Face of Brick)", mat=MAT_BRICK, thick_in=12.5)
    tb.add("bay-conc-4", "datum_line", _pts_r([b4_p0, b4_clip]), fabrica_material_id=MAT_CONC, ingetrazo_layer="L-WALL-CONC", notes="Bay #4 Face of Concrete stub")

    # West Lobby Jamb, Elevator North Return, SW Grid 6 Stub & East Periodical Lounge Exterior Wall
    tb.wall_poly("west-wp4-jamb", thick_wall_poly(G.PT_A, G.PT_A_INNER_JUNC, 1.0, offset_ratio=-0.4), "West Lobby North Return Jamb @ WP #4", mat=MAT_CONC, thick_in=12.0)
    tb.wall_poly("west-elev-wall", thick_wall_poly(G.PT_A_INNER_JUNC, (VERTICAL_STACK["x_elev_e"], -1.5), 1.0, offset_ratio=0.5), "Elevator / West Wing Concrete Wall (west face plumb on X_ELEV_E)", mat=MAT_CONC, thick_in=12.0)
    tb.wall_poly("west-g6-stub", thick_wall_poly((VERTICAL_STACK["x_elev_e"], 0.0), (-93.0, 0.0), 1.15, offset_ratio=-0.45), "West Wing North Brick Wall Stub along Grid 6", mat=MAT_BRICK, thick_in=14.0)
    tb.wall_poly("lounge-east-wall", thick_wall_poly((VERTICAL_STACK["x_lounge_e"], 0.0), G.PT_LOUNGE_JUNC, 1.15, offset_ratio=-0.4), "East Periodical Lounge Exterior Wall (x=52.17' inner face plumb)", mat=MAT_BRICK, thick_in=14.0)
    tb.wall_poly("east-diag-stub", thick_wall_poly(G.PT_LOUNGE_JUNC, (56.5, 40.2), 1.15, offset_ratio=-0.45), "East Diagonal Exterior Wall stub", mat=MAT_BRICK, thick_in=14.0)

    # All round concrete columns visible on PLAN/A6
    for cname, pt in G.WELL_COLS_FT.items():
        tb.add(f"col-{cname.lower()}", "column_round", circle_poly(pt[0], pt[1], 0.67), closed=True, thickness_in=16.0, fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STR-COL", notes=f"16\" dia round col {cname}")
    for cname, pt in G.PAIRED_COLS_FT.items():
        tb.add(f"col-{cname.lower()}", "column_round", circle_poly(pt[0], pt[1], 0.67), closed=True, thickness_in=16.0, fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STR-COL", notes=f"Paired 16\" dia round col {cname}")
    _add_l2_inner_cols(tb)
    _add_inner_well_piers(tb, note_prefix="A6 Reference: ")

    # Drawn Reading Well Arc R = 31'-10" centered on WP #3A (only drawn arc on 06-a6)
    tb.add("well-col-ring-arc", "construction_arc", _pts_r(arc_pts(G.WP3A, G.R_WELL_L2_WALL, 5.0, 178.0, steps=48)), ingetrazo_layer="L-ANNO-ARC", notes=f"Concentric Reading Well Arc R={G.R_WELL_L2_WALL:.2f}' @ WP #3A")

    # Pentagonal Level 1 concrete retaining core + dashed horizontal well wall + L1 stepped north outline
    pent = get_l1_inner_pentagon_ft()
    for idx in range(len(pent) - 1):
        tb.wall_poly(f"pent-core-{idx+1}", thick_wall_poly(pent[idx], pent[idx + 1], 0.9), f"Level 1 Pentagonal Core Wall #{idx+1}", mat=MAT_CONC, thick_in=10.0)
    tb.add("l1-well-south-wall", "datum_line", _pts_r([(-31.2, 2.2), (16.5, 2.2)]), ingetrazo_layer="L-ANNO-REF", notes="Level 1 Horizontal Retaining Well Wall (dashed on A6 along y=2.2')")

    l1_bays, l1_pockets = _l1_north_bay_segments()
    for idx, (q0, q1) in enumerate(l1_bays, start=1):
        seg_end = q1
        if idx == 4:
            t_l1 = (56.0 - q0[0]) / (q1[0] - q0[0])
            seg_end = (56.0, q0[1] + t_l1 * (q1[1] - q0[1]))
        tb.add(f"l1-north-ref-{idx}", "datum_line", _pts_r([q0, seg_end]), ingetrazo_layer="L-ANNO-REF", notes=f"Outside face of concrete at Level 1 Bay #{idx} (dashed on A6)")
    for idx, (pk0, pk1) in enumerate(l1_pockets, start=1):
        tb.add(f"l1-north-pocket-{idx}", "datum_line", _pts_r([pk0, pk1]), ingetrazo_layer="L-ANNO-REF", notes=f"Level 1 H-Column #{idx} recessed concrete face pocket")

    # Switchback radial stairs walls (canonical plumb West & East stair #2; no solid fills on A6)
    _add_switchback_stairs(tb, stair_mat=MAT_CONC, include_walls=True, include_flights=False, note_prefix="A6 Dashed Reference: ")

    # Enlarged Jamb Details 1/A6, 2/A6, 3/A6 (true plan orientation, 1-1/2"=1'-0", concrete-vertex anchored)
    t_c = ft(0, 8)
    cav = ft(0, 1)
    t_b = ft(0, 4)

    # 1/A6: West Jamb @ WP #4 (origin (0,0) = G.WP4 NW concrete corner)
    tb1 = TraceBuilder("a6d1", "1/A6")
    ra = math.radians(G.RAY_A_DEG - 180.0)
    ux_a, uy_a = math.cos(ra), math.sin(ra)
    nx_a, ny_a = uy_a, -ux_a  # outward SSW normal to Ray A
    b1_ang = math.atan2(G.WP5[1] - G.WP4[1], G.WP5[0] - G.WP4[0])
    bx1, by1 = math.cos(b1_ang), math.sin(b1_ang)
    bnx1, bny1 = -by1, bx1  # outward WNW normal to Bay 1
    a1_nw = (0.0, 0.0)
    a1_sw = _line_intersect_2d(
        (0.0, 0.0),
        (-bx1, -by1),
        (t_c * nx_a, t_c * ny_a),
        (2.0 * ux_a + t_c * nx_a, 2.0 * uy_a + t_c * ny_a),
    )
    a1_ne = (0.86 * ux_a, 0.86 * uy_a)
    a1_se = (a1_ne[0] + t_c * nx_a, a1_ne[1] + t_c * ny_a)
    conc_1 = _pts_r([a1_nw, a1_ne, a1_se, a1_sw])
    b1_in = ((cav * bnx1, cav * bny1), (cav * bnx1 - bx1, cav * bny1 - by1))
    b1_out = (
        ((cav + t_b) * bnx1, (cav + t_b) * bny1),
        ((cav + t_b) * bnx1 - bx1, (cav + t_b) * bny1 - by1),
    )
    ra_in = (
        (a1_sw[0] + cav * nx_a, a1_sw[1] + cav * ny_a),
        (a1_se[0] + cav * nx_a, a1_se[1] + cav * ny_a),
    )
    ra_out = (
        (a1_sw[0] + (cav + t_b) * nx_a, a1_sw[1] + (cav + t_b) * ny_a),
        (a1_se[0] + (cav + t_b) * nx_a, a1_se[1] + (cav + t_b) * ny_a),
    )
    brick_1 = _pts_r(
        [
            _line_intersect_2d(*b1_out, a1_nw, a1_ne),
            _line_intersect_2d(*b1_in, a1_nw, a1_ne),
            _line_intersect_2d(*b1_in, *ra_in),
            _line_intersect_2d(*ra_in, a1_ne, a1_se),
            _line_intersect_2d(*ra_out, a1_ne, a1_se),
            _line_intersect_2d(*b1_out, *ra_out),
        ]
    )
    tb1.wall_poly("conc-core", conc_1, "8\" poured concrete west jamb core @ WP #4", mat=MAT_CONC, thick_in=8.0)
    tb1.wall_poly("brick-veneer", brick_1, "4\" mitered brick veneer + 1\" air cavity (5\" total) wrapping West Jamb @ WP #4", mat=MAT_BRICK, thick_in=4.0)

    # 2/A6: East Jamb @ WP #10 (origin (0,0) = G.WP10 acute concrete tip)
    tb2 = TraceBuilder("a6d2", "2/A6")
    re = math.radians(G.RAY_E_DEG - 180.0)
    ux_e, uy_e = math.cos(re), math.sin(re)
    nx_e_in, ny_e_in = uy_e, -ux_e
    nx_e_out, ny_e_out = -uy_e, ux_e
    b4_ang = math.atan2(G.WP9[1] - G.WP10[1], G.WP9[0] - G.WP10[0])
    bx4, by4 = math.cos(b4_ang), math.sin(b4_ang)
    bnx4, bny4 = by4, -bx4
    e2_tip = (0.0, 0.0)
    e2_nw = _line_intersect_2d(
        (0.0, 0.0),
        (bx4, by4),
        (t_c * nx_e_in, t_c * ny_e_in),
        (2.0 * ux_e + t_c * nx_e_in, 2.0 * uy_e + t_c * ny_e_in),
    )
    e2_sw_out = (1.16 * ux_e, 1.16 * uy_e)
    e2_sw_in = (e2_sw_out[0] + t_c * nx_e_in, e2_sw_out[1] + t_c * ny_e_in)
    conc_2 = _pts_r([e2_tip, e2_sw_out, e2_sw_in, e2_nw])
    b4_in = ((cav * bnx4, cav * bny4), (cav * bnx4 + bx4, cav * bny4 + by4))
    b4_out = (
        ((cav + t_b) * bnx4, (cav + t_b) * bny4),
        ((cav + t_b) * bnx4 + bx4, (cav + t_b) * bny4 + by4),
    )
    re_in = ((cav * nx_e_out, cav * ny_e_out), (cav * nx_e_out + ux_e, cav * ny_e_out + uy_e))
    re_out = (
        ((cav + t_b) * nx_e_out, (cav + t_b) * ny_e_out),
        ((cav + t_b) * nx_e_out + ux_e, (cav + t_b) * ny_e_out + uy_e),
    )
    brick_2 = _pts_r(
        [
            _line_intersect_2d(*b4_out, e2_nw, e2_sw_in),
            _line_intersect_2d(*b4_in, e2_nw, e2_sw_in),
            _line_intersect_2d(*b4_in, *re_in),
            _line_intersect_2d(*re_in, e2_sw_out, e2_sw_in),
            _line_intersect_2d(*re_out, e2_sw_out, e2_sw_in),
            _line_intersect_2d(*b4_out, *re_out),
        ]
    )
    tb2.wall_poly("conc-core", conc_2, "8\" poured concrete acute east prow jamb core @ WP #10", mat=MAT_CONC, thick_in=8.0)
    tb2.wall_poly("brick-veneer", brick_2, "4\" mitered brick veneer + 1\" air cavity (5\" total) wrapping East Jamb @ WP #10", mat=MAT_BRICK, thick_in=4.0)

    # 3/A6: Obtuse Angle Jamb East of WP #9 @ H-Pier D Right Flange (origin (0,0) = hp_d[5] NE corner)
    tb3 = TraceBuilder("a6d3", "3/A6")
    hp_d = get_h_pier_polygons_ft(level=3)[2]
    orig3 = hp_d[5]
    dx_d, dy_d = hp_d[6][0] - hp_d[5][0], hp_d[6][1] - hp_d[5][1]
    Ld = math.hypot(dx_d, dy_d)
    ux_d, uy_d = dx_d / Ld, dy_d / Ld
    wnx3, wny3 = uy_d, -ux_d
    p3_ne = (0.0, 0.0)
    p3_nw = (hp_d[4][0] - orig3[0], hp_d[4][1] - orig3[1])
    p3_se = (1.05 * ux_d, 1.05 * uy_d)
    p3_sw = (p3_nw[0] + 1.05 * ux_d, p3_nw[1] + 1.05 * uy_d)
    conc_3 = _pts_r([p3_nw, p3_ne, p3_se, p3_sw])
    w3_in = ((p3_nw[0] + cav * wnx3, p3_nw[1] + cav * wny3), (p3_sw[0] + cav * wnx3, p3_sw[1] + cav * wny3))
    w3_out = (
        (p3_nw[0] + (cav + t_b) * wnx3, p3_nw[1] + (cav + t_b) * wny3),
        (p3_sw[0] + (cav + t_b) * wnx3, p3_sw[1] + (cav + t_b) * wny3),
    )
    n3_in = ((p3_nw[0] + cav * bnx4, p3_nw[1] + cav * bny4), (p3_ne[0] + cav * bnx4, p3_ne[1] + cav * bny4))
    n3_out = (
        (p3_nw[0] + (cav + t_b) * bnx4, p3_nw[1] + (cav + t_b) * bny4),
        (p3_ne[0] + (cav + t_b) * bnx4, p3_ne[1] + (cav + t_b) * bny4),
    )
    brick_3 = _pts_r(
        [
            _line_intersect_2d(*w3_out, p3_sw, p3_se),
            _line_intersect_2d(*w3_in, p3_sw, p3_se),
            _line_intersect_2d(*w3_in, *n3_in),
            _line_intersect_2d(*n3_in, p3_ne, p3_se),
            _line_intersect_2d(*n3_out, p3_ne, p3_se),
            _line_intersect_2d(*w3_out, *n3_out),
        ]
    )
    tb3.wall_poly("conc-core", conc_3, "8\" poured concrete obtuse jamb core @ H-Pier D Right Flange (East of WP #9)", mat=MAT_CONC, thick_in=8.0)
    tb3.wall_poly("brick-veneer", brick_3, "4\" mitered obtuse-angle brick veneer + 1\" air cavity (5\" total) @ H-Pier D", mat=MAT_BRICK, thick_in=4.0)

    record["primitives"] = tb.items + tb1.items + tb2.items + tb3.items


def build_05_a5(record: dict[str, Any]) -> None:
    for det in record["details"]:
        did = det["detail_id"]
        if did == "PLAN/A5":
            det["origin_px"] = [622.0, 420.0]
            det["px_per_ft_x"] = 3.368
            det["px_per_ft_y"] = 3.355
            det["rot_deg"] = 0.35
            det["status"] = "traced"
        elif did == "1/A5":
            det["px_per_ft_x"] = 6.75
            det["px_per_ft_y"] = 6.75
            det["origin_px"] = [1018.0, 92.0]
            det["rot_deg"] = 0.0
            det["status"] = "traced"
    _reconcile_measured_facts(record, "PLAN/A5", 3.368, 3.355)

    tb = TraceBuilder("a5", "PLAN/A5")
    _add_shared_rays_and_wps(tb, xmin=-135.0, ymin=-65.0, xmax=110.0, ymax=112.0, include_all_wps=True, emit_wps=False)
    _add_grid_lines(tb, -135.0, 68.0, [
        ("6", 0.0),
        ("5", -8.833),
        ("4", -21.5),
        ("3", -30.5),
        ("2", -51.667),
        ("1", -61.0),
    ])
    tb.add("sec-aa", "section_cut", _pts_r([(-14.0, 98.0), (-14.0, -64.0)]), ingetrazo_layer="L-ANNO-SEC", notes="Section Cut A-A (North-South)", label="A-A")
    tb.add("sec-bb", "section_cut", _pts_r([(-134.0, -24.5), (67.0, -24.5)]), ingetrazo_layer="L-ANNO-SEC", notes="Section Cut B-B (East-West)", label="B-B")

    # 1. North Faceted Fan Structural H-Columns + 5" Brick Veneer U-Wraps + Brick Curtain Perimeter + Mullions
    for idx, poly in enumerate(get_h_pier_polygons_ft(level=3), start=1):
        tb.wall_poly(f"h-col-{idx}", poly, f"H-Column Pier #{idx} (Level 3)", mat=MAT_CONC, kind="h_column", thick_in=14.0)
    for idx, bpoly in enumerate(get_h_pier_brick_veneer_polygons_ft(), start=1):
        tb.wall_poly(
            f"h-col-brick-{idx}",
            bpoly,
            f"5\" Buff-Brick Veneer U-Wrap on H-Column Pier #{idx} (4\" brick + 1\" cavity)",
            mat=MAT_BRICK,
            kind="structural_wall",
            thick_in=5.0,
        )

    bays = get_faceted_curtain_bays_ft()
    for b_idx, (p0, p1) in enumerate(bays, start=1):
        tb.wall_poly(f"north-bay-{b_idx}", thick_wall_poly(p0, p1, 1.05, offset_ratio=-0.10), f"North Curtain Wall Sill/Masonry Bay #{b_idx}", mat=MAT_BRICK, thick_in=12.5)
    for m_idx, line in enumerate(_bay_curtain_lines(bays, n_mullions=8), start=1):
        tb.add(f"north-glaz-{m_idx}", "curtain_glazing", line, fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-GLAZ", notes="North Facade Glazing & Clerestory Mullions")

    # 2. East Diagonal Wall (Lounge Junc -> PT_E) and Brick Rectilinear Envelope (plumb & flush corners)
    V = VERTICAL_STACK
    ext_walls = [
        ("west-jamb-ret", G.PT_A, G.PT_A_INNER_JUNC, 1.05, -0.4, MAT_BRICK, "West Wing North Jamb Return"),
        ("west-elev-north", G.PT_A_INNER_JUNC, (V["x_elev_e"], 0.0), 1.0, 0.5, MAT_CONC, "Elevator Shaft North Exterior Wall (west face plumb on X_ELEV_E)"),
        ("west-wing-north", (V["x_elev_e"], 0.0), (V["x_west_wing"] - 1.09, 0.0), 1.15, -0.45, MAT_BRICK, "West Wing North Wall along Grid 6"),
        ("west-wing-west", (V["x_west_wing"], 0.0), (V["x_west_wing"], V["y_grid3_wall"] - 1.09), 1.15, -0.45, MAT_BRICK, "West Wing West Brick Wall"),
        ("west-wing-south", (V["x_west_wing"] - 1.09, V["y_grid3_wall"]), (V["x_south_step"], V["y_grid3_wall"]), 1.15, -0.45, MAT_BRICK, "West Wing South Wall near Grid 3"),
        ("south-step-w", (V["x_south_step"], V["y_grid3_wall"]), (V["x_south_step"], V["y_grid2_wall"] - 0.57), 1.15, -0.45, MAT_BRICK, "Office/Lounge West Brick Wall"),
        ("south-grid2", (V["x_south_step"] - 1.09, V["y_grid2_wall"]), (17.5, V["y_grid2_wall"]), 1.15, 0.45, MAT_BRICK, "South Facade Brick Wall along Grid 2"),
        ("aud-step-sw", (17.5, V["y_grid2_wall"]), (19.17, V["y_grid1_wall"]), 1.15, 0.45, MAT_BRICK, "Rare Book Room Entry Step"),
        ("aud-south-g1", (19.17, V["y_grid1_wall"]), (V["x_aud_e"], V["y_grid1_wall"]), 1.15, 0.45, MAT_BRICK, "Rare Book & Meeting Rm South Brick Wall (Grid 1)"),
        ("aud-east", (V["x_aud_e"], V["y_grid1_wall"] - 0.06), (V["x_aud_e"], V["y_grid5_wall"] + 0.57), 1.15, 0.45, MAT_BRICK, "Rare Book & Workroom East Brick Wall (plumb)"),
        ("east-step-g5", (V["x_aud_e"], V["y_grid5_wall"]), (V["x_lounge_e"], V["y_grid5_wall"]), 1.15, 0.0, MAT_BRICK, "Grid 5 East Step Brick Wall (plumb)"),
        ("lounge-east", (V["x_lounge_e"], V["y_grid5_wall"]), G.PT_LOUNGE_JUNC, 1.15, -0.4, MAT_BRICK, "Periodical Lounge East Brick Wall (plumb)"),
        ("east-diag-wall", G.PT_LOUNGE_JUNC, G.PT_E, 1.15, -0.45, MAT_BRICK, "SE Diagonal Brick Exterior Wall (Stair #3)"),
    ]
    for slug, p0, p1, th, off, mat, note in ext_walls:
        tb.wall_poly(slug, thick_wall_poly(p0, p1, th, offset_ratio=off), note, mat=mat, thick_in=round(th * 12, 1))

    # 3. Structural Columns (excluding 3 phantom Grid 6 points not drawn as round columns)
    phantom_g6 = {(-55.0, 0.0), (-35.5, 0.0), (-19.0, 0.0)}
    for cname, pt in G.WELL_COLS_FT.items():
        tb.add(f"col-{cname.lower()}", "column_round", circle_poly(pt[0], pt[1], 0.67), closed=True, thickness_in=16.0, fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STR-COL", notes=f"Well Col {cname}")
    for cname, pt in G.PAIRED_COLS_FT.items():
        tb.add(f"col-{cname.lower()}", "column_round", circle_poly(pt[0], pt[1], 0.67), closed=True, thickness_in=16.0, fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STR-COL", notes=f"Paired Col {cname}")
    south_cols = [pt for pt in G.SOUTH_WING_COLS_FT if (round(pt[0], 1), round(pt[1], 1)) not in phantom_g6]
    for idx, pt in enumerate(south_cols, start=1):
        tb.add(f"col-south-{idx}", "column_round", circle_poly(pt[0], pt[1], 0.67), closed=True, thickness_in=16.0, fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STR-COL", notes=f"South Wing Structural Column #{idx}")

    # 4. West Wing Interior Rooms + Plumb Elevator Shaft + Plumb Stair #1
    st = V["stair14"]
    _add_elevator_shaft(tb, "elev", mat=MAT_CONC)
    west_parts = [
        ("ww-div-west", (-119.5, 0.0), (-119.5, V["y_grid3_wall"]), 0.5, "West wing office/carrel west partition"),
        ("ww-rm-nw", (-129.0, -10.0), (-119.5, -10.0), 0.45, "West wing NW room divider"),
        ("ww-rm-sw", (-129.0, -19.5), (-119.5, -19.5), 0.45, "West wing SW room divider"),
        ("ww-catalog-div", (-102.0, 0.0), (-102.0, -21.0), 0.5, "Reproduction 304 / Cataloging 302 partition"),
        ("ww-corr-s", (-119.5, -20.8), (V["x_elev_e"], -20.8), 0.55, "West wing corridor south partition"),
        ("stair1-w", (st["x_w"], -4.5), (st["x_w"], -20.5), 0.75, "Stair #1 west concrete wall (plumb)"),
        ("stair1-e", (st["x_mid"], -4.5), (st["x_mid"], -20.5), 0.75, "Stair #1 east single-flight divider wall (plumb)"),
        ("stair1-s", (st["x_w"], -20.5), (st["x_mid"], -20.5), 0.75, "Stair #1 south wall"),
    ]
    for slug, p0, p1, th, note in west_parts:
        mat = MAT_CONC if th >= 0.7 else MAT_GYPSUM
        tb.part_seg(slug, p0, p1, th, note, mat=mat)
    for t_idx, seg in enumerate(_stair_treads((st["x_w"] + 0.4, -5.0), 0.0, -1.0, 14.0, st["x_mid"] - st["x_w"] - 0.8, 0.0, 12), start=1):
        tb.add(f"stair1-tread-{t_idx}", "stair_flight", seg, fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STAIR", notes="Stair #1 stair treads")

    # 5. Central Catalog/Museum Rooms + South Restrooms/Offices/Lounge
    core_parts = [
        ("cat-w", (-62.0, 0.0), (-62.0, -21.0), 0.55, "Museum / Gallery west partition"),
        ("cat-mid", (-41.0, 0.0), (-41.0, -21.0), 0.5, "Pub. Catalog 305 / Museum divider"),
        ("cat-e", (G.X_LOBBY_W, 0.0), (G.X_LOBBY_W, -21.0), 0.65, "Lobby West / Coatroom partition"),
        ("cat-s", (-62.0, -21.0), (G.X_LOBBY_W, -21.0), 0.55, "Museum / Catalog south corridor wall"),
        ("corr-south-n", (-91.17, -28.5), (-30.0, -28.5), 0.55, "South corridor south wall (Office/Lounge/Restrooms)"),
        ("off-309-e", (-72.5, -28.5), (-72.5, -51.67), 0.5, "Office 309 / Lounge 311 partition"),
        ("lounge-311-e", (-56.5, -28.5), (-56.5, -51.67), 0.5, "Lounge 311 / Restrooms partition"),
        ("rr-mid", (-46.0, -28.5), (-46.0, -51.67), 0.55, "Women's / Men's restroom plumbing chase wall"),
        ("off-309-n", (-91.17, -34.5), (-56.5, -34.5), 0.45, "Restroom / Office vestibule partition"),
        ("rr-e", (-35.5, -21.0), (-35.5, -51.67), 0.7, "Lobby / Restroom masonry wall (X_RESTROOM_E)"),
    ]
    for slug, p0, p1, th, note in core_parts:
        tb.part_seg(slug, p0, p1, th, note)

    # 6. Main Lobby, Glazed Entrance Vestibule & Rare Book / AV / Vault Core
    lobby_east_parts = [
        ("lobby-e-glaz", (17.0, -20.5), (18.5, -51.67), 0.6, "Lobby / Rare Book Room dividing wall", MAT_CONC),
        ("vest-n", (-18.5, -44.0), (4.5, -44.0), 0.45, "Main Entrance Vestibule inner glazing line", MAT_GLASS),
        ("vest-w", (-18.5, -44.0), (-18.5, -51.67), 0.45, "Main Entrance Vestibule west glass wall", MAT_GLASS),
        ("vest-e", (4.5, -44.0), (4.5, -51.67), 0.45, "Main Entrance Vestibule east glass wall", MAT_GLASS),
        ("vault-n", (12.8, V["y_grid5_wall"]), (62.4, V["y_grid5_wall"]), 0.85, "Vault / Workroom North concrete wall", MAT_CONC),
        ("vault-s", (12.8, -20.5), (62.4, -20.5), 0.75, "Vault / Workroom South partition", MAT_CONC),
        ("vault-w", (12.8, V["y_grid5_wall"]), (12.8, -20.5), 0.85, "Vault / Lobby concrete wall", MAT_CONC),
        ("vault-e", (21.5, V["y_grid5_wall"]), (21.5, -20.5), 0.75, "Vault / AV Storage concrete divider", MAT_CONC),
        ("av-e", (34.5, V["y_grid5_wall"]), (34.5, -20.5), 0.55, "AV Storage / Workroom partition", MAT_GYPSUM),
        ("stair4-w", (54.0, V["y_grid5_wall"]), (54.0, -20.5), 0.75, "Rare Book East Stair enclosure", MAT_CONC),
        ("aud-fold-part", (17.5, -26.0), (34.5, -20.5), 0.45, "Rare Book angled audiovisual screen partition", MAT_GYPSUM),
    ]
    for slug, p0, p1, th, note, mat in lobby_east_parts:
        kind = "curtain_glazing" if mat == MAT_GLASS else "interior_partition"
        tb.add(slug, kind, thick_wall_poly(p0, p1, th), closed=True, thickness_in=round(th * 12, 1), fabrica_material_id=mat, ingetrazo_layer="L-WALL-INT", notes=note)

    for l_idx, gx in enumerate([-26.0, -18.5, -11.0, -3.5, 4.0, 11.5], start=1):
        tb.add(f"lobby-grid-x-{l_idx}", "millwork_outline", _pts_r([(gx, -22.0), (gx, -42.5)]), fabrica_material_id=MAT_CONC, ingetrazo_layer="L-PAVE", notes="Lobby floor paving grid")
    for l_idx, gy in enumerate([-28.0, -35.0, -42.5], start=1):
        tb.add(f"lobby-grid-y-{l_idx}", "millwork_outline", _pts_r([(-28.0, gy), (18.0, gy)]), fabrica_material_id=MAT_CONC, ingetrazo_layer="L-PAVE", notes="Lobby floor paving grid")

    tb.add("aud-podium-arc", "construction_arc", _pts_r(arc_pts((61.5, -59.5), 14.5, 95.0, 175.0, steps=18)), ingetrazo_layer="L-ANNO-ARC", notes="Rare Book Room acoustic/seating arc")

    # 7. Reading Well Curves, Coordinated Overhead Scoop/Oculi, Radial Well Stairs & Window Desks (Level 3)
    for r_ft, name, a0, a1 in [
        (22.0, "well-open-inner", 5.0, 175.0),
        (G.R_WELL_L2_WALL, "well-parapet", 5.0, 175.0),
        (34.5, "well-mezz-rail", 12.0, 168.0),
    ]:
        tb.add(name, "construction_arc", _pts_r(arc_pts(G.WP3A, r_ft, a0, a1, steps=44)), ingetrazo_layer="L-WELL-ARC", notes=f"Level 3 Reading Well Curve R={r_ft:.2f}'")
    _add_l3_overhead(tb, include_drum=False)
    # Hollow C-shaped Control Desk crescent around WP #3A (R = 14.5' .. 17.5', leaves WP #3 & #3A cleanly visible)
    desk_poly = _pts_r([
        *arc_pts(G.WP3A, G.R_WOOD_DRUM, 10.0, 170.0, steps=22),
        *arc_pts(G.WP3A, G.R_DESK_OUTER, 170.0, 10.0, steps=22),
    ])
    tb.add("control-desk", "millwork_outline", desk_poly, closed=True, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes="Hollow C-shaped Circulation / Control Desk Counter")

    # True Level 3 Radial Well Stairs descending into Mezzanine (R = 32' .. 44' around WP #3A)
    for side, ang0, ang1 in [("w", 151.0, 162.0), ("e", 47.0, 58.0)]:
        stair_poly = _pts_r([
            *arc_pts(G.WP3A, 44.0, ang0, ang1, steps=6),
            *arc_pts(G.WP3A, 32.0, ang1, ang0, steps=6),
        ])
        tb.add(f"l3-well-stair-{side}", "stair_flight", stair_poly, closed=True, fabrica_material_id=MAT_WOOD_STRUCT, ingetrazo_layer="L-STAIR", notes=f"Level 3 Radial Well Stair ({side.upper()})")
        for t_idx in range(1, 9):
            rt = 32.0 + (44.0 - 32.0) * (t_idx / 9.0)
            tb.add(f"l3-well-stair-{side}-tread-{t_idx}", "stair_flight", _pts_r(arc_pts(G.WP3A, rt, ang0, ang1, steps=4)), fabrica_material_id=MAT_WOOD_STRUCT, ingetrazo_layer="L-STAIR", notes=f"Level 3 Radial Well Stair {side.upper()} treads")

    # True Level 3 SE Stair #3 along PT_LOUNGE_JUNC -> PT_E (s = 25.5' .. 43.5', offset inward 1.1' .. 6.1')
    dx_e = G.PT_E[0] - G.PT_LOUNGE_JUNC[0]
    dy_e = G.PT_E[1] - G.PT_LOUNGE_JUNC[1]
    L_e = math.hypot(dx_e, dy_e)
    uxe, uye = dx_e / L_e, dy_e / L_e
    nxe, nye = -uye, uxe
    bx = G.PT_LOUNGE_JUNC[0] + 25.5 * uxe + 1.1 * nxe
    by = G.PT_LOUNGE_JUNC[1] + 25.5 * uye + 1.1 * nye
    se_stair_poly = _pts_r([
        (bx, by),
        (bx + 18.0 * uxe, by + 18.0 * uye),
        (bx + 18.0 * uxe + 5.0 * nxe, by + 18.0 * uye + 5.0 * nye),
        (bx + 5.0 * nxe, by + 5.0 * nye),
    ])
    tb.add("well-stair-5", "stair_flight", se_stair_poly, closed=True, fabrica_material_id=MAT_WOOD_STRUCT, ingetrazo_layer="L-STAIR", notes="Level 3 SE Stair #3 (near WP #10)")
    for t_idx, seg in enumerate(_stair_treads((bx, by), uxe, uye, 18.0, 5.0 * nxe, 5.0 * nye, 11), start=1):
        tb.add(f"se-stair3-tread-{t_idx}", "stair_flight", seg, fabrica_material_id=MAT_WOOD_STRUCT, ingetrazo_layer="L-STAIR", notes="SE Stair #3 treads")
    for t_idx, seg in enumerate(_stair_treads((54.5, -9.0), 0.0, -1.0, 9.0, 6.5, 0.0, 8), start=1):
        tb.add(f"stair4-tread-{t_idx}", "stair_flight", seg, fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STAIR", notes="East stair treads")

    # Crisp paired North Bay Window Reading Desks (3.0' deep x 4.4' wide, inset 1.4' from bay line)
    desk_idx = 0
    for b_idx, (p0, p1) in enumerate(bays):
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dy)
        ux, uy = dx / L, dy / L
        nx_in, ny_in = uy, -ux
        m_s = 5.2 if b_idx == 0 else 2.2
        m_e = 7.0 if b_idx == len(bays) - 1 else 2.2
        usable = L - m_s - m_e
        step = usable / 5.0
        for k in range(5):
            sc = m_s + (k + 0.5) * step
            s0 = sc - 2.2
            s1 = sc + 2.2
            q0 = (p0[0] + ux * s0 + nx_in * 1.4, p0[1] + uy * s0 + ny_in * 1.4)
            q1 = (p0[0] + ux * s1 + nx_in * 1.4, p0[1] + uy * s1 + ny_in * 1.4)
            q2 = (q1[0] + nx_in * 3.0, q1[1] + ny_in * 3.0)
            q3 = (q0[0] + nx_in * 3.0, q0[1] + ny_in * 3.0)
            desk_idx += 1
            tb.add(f"carrel-{desk_idx:02d}", "millwork_outline", _pts_r([q0, q1, q2, q3]), closed=True, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes=f"Level 3 Window Reading Desk #{desk_idx}")

    _add_wps(tb, -135.0, -65.0, 110.0, 112.0, include_all_wps=True)

    # Calibrated Detail 1/A5 (Dimension Plan 1/4"=1'-0": S-curved concrete ramp/cheek wall)
    tb1 = TraceBuilder("a5d1", "1/A5")
    ramp_bot_out = arc_pts((-4.33, 0.0), 4.33, 0.0, 68.0, steps=10)
    ramp_top_out = arc_pts((-0.8, 12.0), 8.0, 198.0, 128.0, steps=10)
    ramp_top_in = arc_pts((-0.8, 12.0), 7.33, 128.0, 198.0, steps=10)
    ramp_bot_in = arc_pts((-4.33, 0.0), 3.66, 68.0, 0.0, steps=10)
    tb1.wall_poly("ramp-s-wall", _pts_r(ramp_bot_out + ramp_top_out + ramp_top_in + ramp_bot_in), "1/A5 S-curved concrete ramp wall (R=4'-4\" & R=8'-0\")", mat=MAT_CONC, thick_in=8.0)
    tb1.add("ramp-rad-low", "construction_arc", _pts_r([(-4.33, 0.0), ramp_bot_out[5]]), ingetrazo_layer="L-ANNO-ARC", notes="1/A5 lower R=4'-4\" radius")
    tb1.add("ramp-rad-high", "construction_arc", _pts_r([(-0.8, 12.0), ramp_top_out[5]]), ingetrazo_layer="L-ANNO-ARC", notes="1/A5 upper R=8'-0\" radius")

    record["primitives"] = tb.items + tb1.items


def build_04_a4(record: dict[str, Any]) -> None:
    for det in record["details"]:
        if det["detail_id"] == "PLAN/A4":
            det["origin_px"] = [621.2, 421.0]
            det["px_per_ft_x"] = 3.368
            det["px_per_ft_y"] = 3.360
            det["rot_deg"] = 0.32
            det["status"] = "traced"
    _reconcile_measured_facts(record, "PLAN/A4", 3.368, 3.360)

    tb = TraceBuilder("a4", "PLAN/A4")
    _add_shared_rays_and_wps(tb, xmin=-135.0, ymin=-64.0, xmax=110.0, ymax=112.0, include_all_wps=True)
    _add_grid_lines(tb, -135.0, 68.0, [
        ("6", 0.0),
        ("5", -8.833),
        ("4", -21.5),
        ("3", -30.5),
        ("2", -51.667),
        ("1", -61.0),
    ])
    tb.add("sec-aa", "section_cut", _pts_r([(-14.0, 98.0), (-14.0, -35.0)]), ingetrazo_layer="L-ANNO-SEC", notes="Section Cut A-A (Level 2)", label="A-A")
    tb.add("sec-bb", "section_cut", _pts_r([(-134.0, -14.0), (67.0, -14.0)]), ingetrazo_layer="L-ANNO-SEC", notes="Section Cut B-B (Level 2)", label="B-B")

    # 1. North Faceted Fan Level 2 H-Columns + 5" Brick Veneer U-Wraps + Chase Drywall
    for idx, poly in enumerate(get_h_pier_polygons_ft(level=2), start=1):
        tb.wall_poly(f"h-col-{idx}", poly, f"H-Column Pier #{idx} (Level 2 recessed sash)", mat=MAT_CONC, kind="h_column", thick_in=14.0)
        tb.part_seg(f"h-col-chase-{idx}", poly[10], poly[7], 0.5, f"H-Column Pier #{idx} inner chase drywall partition")
    for idx, bpoly in enumerate(get_h_pier_brick_veneer_polygons_ft(), start=1):
        tb.wall_poly(
            f"h-col-brick-{idx}",
            bpoly,
            f"5\" Buff-Brick Veneer U-Wrap on H-Column Pier #{idx} (4\" brick + 1\" cavity)",
            mat=MAT_BRICK,
            kind="structural_wall",
            thick_in=5.0,
        )

    bays = get_faceted_curtain_bays_ft()
    for b_idx, (p0, p1) in enumerate(bays, start=1):
        tb.wall_poly(f"north-bay-{b_idx}", thick_wall_poly(p0, p1, 1.05, offset_ratio=-0.10), f"North Wall Bay #{b_idx} Masonry", mat=MAT_BRICK, thick_in=12.5)
    for m_idx, line in enumerate(_bay_curtain_lines(bays, n_mullions=8), start=1):
        tb.add(f"north-glaz-{m_idx}", "curtain_glazing", line, fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-GLAZ", notes="North Facade Glazing (Level 2)")

    # 2. Level 2 Exterior Concrete Retaining Walls & West Wing / East Wing Shell (canonical VERTICAL_STACK)
    V = VERTICAL_STACK
    ext_walls = [
        ("west-jamb-ret", G.PT_A, G.PT_A_INNER_JUNC, 1.05, -0.4, MAT_CONC, "West Wing North Concrete Return"),
        ("west-elev-north", G.PT_A_INNER_JUNC, (V["x_elev_e"], 0.0), 1.0, 0.5, MAT_CONC, "Elevator Shaft North Retaining Wall (west face plumb on X_ELEV_E)"),
        ("west-wing-north", (V["x_elev_e"], 0.0), (V["x_west_wing"] - 1.09, 0.0), 1.15, -0.45, MAT_CONC, "West Wing Receiving North Wall (Grid 6)"),
        ("west-wing-west", (V["x_west_wing"], 0.0), (V["x_west_wing"], V["y_grid3_wall"] - 1.09), 1.15, -0.45, MAT_CONC, "West Wing West Retaining Wall"),
        ("west-ret-fin", (V["x_west_wing"], V["y_grid3_wall"] - 1.09), (V["x_west_wing"], -47.0), 1.0, -0.45, MAT_CONC, "South Retaining Wing Extension Wall"),
        ("west-wing-south", (V["x_west_wing"] - 1.09, V["y_grid3_wall"]), (V["x_elev_e"], V["y_grid3_wall"]), 1.15, -0.45, MAT_CONC, "Receiving & Bindery South Retaining Wall (Grid 3)"),
        ("west-step-g4", (V["x_elev_e"], V["y_grid3_wall"]), (V["x_elev_e"], V["y_grid4_wall"] - 0.6), 1.0, 0.0, MAT_CONC, "Bindery / Stair #1 Step to Grid 4"),
        ("mech-south-g4", (V["x_elev_e"], V["y_grid4_wall"]), (V["x_aud_e"], V["y_grid4_wall"]), 1.2, 0.0, MAT_CONC, "South Foundation / Mechanical Retaining Wall (Grid 4 plumb)"),
        ("east-ret-wing", (V["x_aud_e"], V["y_grid1_wall"] - 0.06), (V["x_aud_e"], V["y_grid5_wall"] + 0.57), 1.15, 0.45, MAT_CONC, "East Cantilevered Retaining Wall extending to Grid 1 (plumb)"),
        ("east-step-g5", (V["x_aud_e"], V["y_grid5_wall"]), (V["x_lounge_e"], V["y_grid5_wall"]), 1.15, 0.0, MAT_CONC, "Grid 5 East Retaining Step (plumb)"),
        ("benedictina-e", (V["x_lounge_e"], V["y_grid5_wall"]), G.PT_LOUNGE_JUNC, 1.15, -0.4, MAT_BRICK, "Benedictina Room East Exterior Wall (plumb)"),
        ("east-diag-wall", G.PT_LOUNGE_JUNC, G.PT_E, 1.15, -0.45, MAT_BRICK, "SE Diagonal Exterior Brick Wall"),
    ]
    for slug, p0, p1, th, off, mat, note in ext_walls:
        tb.wall_poly(slug, thick_wall_poly(p0, p1, th, offset_ratio=off), note, mat=mat, thick_in=round(th * 12, 1))

    # 3. Level 2 Structural Round Columns (including plumb 14" L2 inner cols shared with 06-a6; no phantom G6 cols)
    for cname, pt in G.WELL_COLS_FT.items():
        tb.add(f"col-{cname.lower()}", "column_round", circle_poly(pt[0], pt[1], 0.67), closed=True, thickness_in=16.0, fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STR-COL", notes=f"Well Col {cname}")
    for cname, pt in G.PAIRED_COLS_FT.items():
        tb.add(f"col-{cname.lower()}", "column_round", circle_poly(pt[0], pt[1], 0.67), closed=True, thickness_in=16.0, fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STR-COL", notes=f"Paired Col {cname}")
    _add_l2_inner_cols(tb)
    for idx, pt in enumerate([(-104.5, 0.0), (-91.17, 0.0), (52.17, 0.0), (52.17, 16.5), (52.17, 33.5), (14.5, -8.5), (22.5, -8.5), (34.5, -7.5), (42.5, -7.5)], start=1):
        tb.add(f"col-l2-{idx}", "column_round", circle_poly(pt[0], pt[1], 0.67), closed=True, thickness_in=16.0, fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STR-COL", notes=f"Level 2 Grid / Mechanical Column #{idx}")

    # 4. 20 North Enclosed Carrel Partitions (5 per bay along Bays A-B, B-C, C-D, D-E)
    for b_idx, (p0, p1) in enumerate(bays):
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dy)
        ux, uy = dx / L, dy / L
        nx, ny = uy, -ux  # inward normal
        m_s = 4.8 if b_idx == 0 else 1.8
        m_e = 8.4 if b_idx == len(bays) - 1 else 1.8
        usable = L - m_s - m_e
        depth = 6.6
        # Continuous inner corridor wall with 5 study carrels + perpendicular dividers
        w_start = (p0[0] + ux * m_s + nx * depth, p0[1] + uy * m_s + ny * depth)
        w_end = (p0[0] + ux * (L - m_e) + nx * depth, p0[1] + uy * (L - m_e) + ny * depth)
        tb.part_seg(f"carrel-back-b{b_idx+1}", w_start, w_end, 0.4, f"Bay #{b_idx+1} Enclosed Carrels Inner Corridor Partition")
        for k in range(6):
            s = m_s + k * (usable / 5.0)
            q_out = (p0[0] + ux * s + nx * 1.1, p0[1] + uy * s + ny * 1.1)
            q_in = (p0[0] + ux * s + nx * depth, p0[1] + uy * s + ny * depth)
            tb.part_seg(f"carrel-div-b{b_idx+1}-{k}", q_out, q_in, 0.35, f"Bay #{b_idx+1} Carrel Partition #{k}")

    # 5. West Bindery/Receiving + Plumb Elevator + Plumb Stair #1 + Restrooms + Mechanical + Benedictina
    st = V["stair14"]
    _add_elevator_shaft(tb, "l2-elev", mat=MAT_CONC)
    l2_parts = [
        ("l2-rec-div", (-129.0, -10.2), (-88.5, -10.2), 0.5, "Receiving / Bindery central partition"),
        ("l2-rec-office", (-119.5, 0.0), (-119.5, -10.2), 0.45, "Receiving office partition"),
        ("l2-stair1-w", (st["x_w"], st["y_n"]), (st["x_w"], st["y_s"]), 0.75, "Stair #1 west concrete wall (plumb)"),
        ("l2-stair1-e", (st["x_e"], st["y_n"]), (st["x_e"], st["y_s"]), 0.75, "Stair #1 east concrete wall (plumb)"),
        ("l2-stair1-mid", (st["x_mid"], -3.5), (st["x_mid"], -18.5), 0.4, "Stair #1 mid stringer wall (plumb)"),
        ("l2-rr-w", (st["x_e"], -19.5), (st["x_e"], 8.5), 0.55, "Level 2 Restrooms west partition (shared with Stair #1 E)"),
        ("l2-rr-e", (-50.2, -19.5), (-50.2, 8.5), 0.55, "Level 2 Restrooms east partition"),
        ("l2-rr-mid", (-58.2, -19.5), (-58.2, 8.5), 0.5, "Level 2 Women/Men divider"),
        ("l2-rr-south", (st["x_e"], -19.5), (-50.2, -19.5), 0.55, "Level 2 Restrooms south closure partition"),
        ("l2-mech-n-w", (-50.2, -11.5), (-19.0, -11.5), 0.75, "West corridor north wall"),
        ("l2-mech-n-e", (12.0, V["y_grid5_wall"]), (V["x_lounge_e"], V["y_grid5_wall"]), 0.75, "Mechanical Area north wall"),
        ("l2-mech-s-inner", (-10.0, -18.5), (V["x_lounge_e"], -18.5), 0.45, "Mechanical room inner duct partition"),
        ("l2-mech-shaft-w", (14.0, V["y_grid5_wall"]), (14.0, V["y_grid4_wall"]), 0.55, "Mechanical vertical shaft enclosure"),
        ("l2-mech-shaft-e", (22.5, V["y_grid5_wall"]), (22.5, V["y_grid4_wall"]), 0.55, "Mechanical vertical shaft enclosure"),
        ("l2-ben-diag", (14.5, 22.0), (31.0, 3.0), 0.65, "Benedictina Room diagonal concrete/plaster wall"),
        ("l2-ben-s", (31.0, 3.0), (V["x_lounge_e"], 3.0), 0.65, "Benedictina Room south partition"),
    ]
    for slug, p0, p1, th, note in l2_parts:
        tb.part_seg(slug, p0, p1, th, note, mat=MAT_CONC if th >= 0.65 else MAT_GYPSUM)

    # 6. Well Atrium Curves + Coordinated Overhead RCP + Plumb Switchback Stairs #2 (West & East) & SE Stair #3
    tb.add("well-parapet-arc", "construction_arc", _pts_r(arc_pts(G.WP3A, 22.0, 5.0, 178.0, steps=36)), ingetrazo_layer="L-WELL-ARC", notes="Level 2 Central Well Inner Atrium Curve")
    tb.add("well-enclosure-arc", "interior_partition", _pts_r(arc_pts(G.WP3A, 22.8, 5.0, 178.0, steps=36)), fabrica_material_id=MAT_GYPSUM, ingetrazo_layer="L-WALL-INT", notes="Level 2 Outer Well Atrium Wall")
    _add_l2_overhead(tb)
    _add_switchback_stairs(tb, stair_mat=MAT_CONC, include_walls=True, note_prefix="Level 2 Plumb: ")
    tb.add("stair-5", "stair_flight", _pts_r(get_well_stairs_ft()[4]), closed=True, fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STAIR", notes="Level 2 SE Stair #3")
    for t_idx, seg in enumerate(_stair_treads((st["x_w"] + 0.4, -4.0), 0.0, -1.0, 14.0, st["x_mid"] - st["x_w"] - 0.8, 0.0, 11) + _stair_treads((st["x_mid"] + 0.4, -4.0), 0.0, -1.0, 14.0, st["x_e"] - st["x_mid"] - 0.8, 0.0, 11), start=1):
        tb.add(f"stair1-tread-{t_idx}", "stair_flight", seg, fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STAIR", notes="Stair #1 stair treads")

    record["primitives"] = tb.items


def build_03_a3(record: dict[str, Any]) -> None:
    for det in record["details"]:
        did = det["detail_id"]
        if did == "PLAN/A3":
            det["origin_px"] = [619.8, 420.8]
            det["px_per_ft_x"] = 3.362
            det["px_per_ft_y"] = 3.345
            det["rot_deg"] = 0.35
            det["status"] = "traced"
        elif did == "BOND/A3":
            det["px_per_ft_x"] = 13.5
            det["px_per_ft_y"] = 13.5
            det["origin_px"] = [84.0, 682.0]
            det["rot_deg"] = 0.0
            det["status"] = "traced"
        elif did == "2/A3":
            det["px_per_ft_x"] = 27.0
            det["px_per_ft_y"] = 27.0
            det["origin_px"] = [215.0, 690.0]
            det["rot_deg"] = 0.0
            det["status"] = "traced"
        elif did == "WALL_DET/A3":
            det["px_per_ft_x"] = 27.0
            det["px_per_ft_y"] = 27.0
            det["origin_px"] = [706.0, 680.0]
            det["rot_deg"] = 0.0
            det["status"] = "traced"
    _reconcile_measured_facts(record, "PLAN/A3", 3.362, 3.345)

    tb = TraceBuilder("a3", "PLAN/A3")
    _add_shared_rays_and_wps(tb, xmin=-135.0, ymin=-32.0, xmax=105.0, ymax=105.0)
    _add_grid_lines(tb, -135.0, 68.0, [
        ("6", 0.0),
        ("5", -8.833),
        ("4", -21.5),
        ("3", -30.5),
    ])
    tb.add("sec-aa", "section_cut", _pts_r([(-14.0, 95.0), (-14.0, -25.0)]), ingetrazo_layer="L-ANNO-SEC", notes="Section Cut A-A (Level 1)", label="A-A")

    # 1. Level 1 Stepped-Back Reinforced Concrete North Retaining Wall (locked to 06-a6) & H-Pier Footings
    for idx, poly in enumerate(get_h_pier_polygons_ft(level=1), start=1):
        tb.wall_poly(f"h-col-l1-{idx}", poly, f"Level 1 Concrete H-Pier Base #{idx}", mat=MAT_CONC, kind="h_column", thick_in=14.0)

    l1_bays, l1_pockets = _l1_north_bay_segments()
    se_diag_a, se_diag_b = (33.28, 19.92), (88.5, 68.5)
    for idx, (q0, q1) in enumerate(l1_bays, start=1):
        end_pt = q1
        if idx == 4:
            # Intersect Bay 4 offset face with l1-se-diag so NE corner closes cleanly
            x1, y1 = q0
            x2, y2 = q1
            x3, y3 = se_diag_a
            x4, y4 = se_diag_b
            den = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
            if abs(den) > 1e-6:
                px_i = ((x1 * y2 - y1 * x2) * (x3 - x4) - (x1 - x2) * (x3 * y4 - y3 * x4)) / den
                py_i = ((x1 * y2 - y1 * x2) * (y3 - y4) - (y1 - y2) * (x3 * y4 - y3 * x4)) / den
                end_pt = (px_i, py_i)
        tb.wall_poly(f"l1-north-seg-{idx}", thick_wall_poly(q0, end_pt, 1.15, offset_ratio=-0.5), f"Level 1 Stepped Concrete North Wall Bay #{idx}", mat=MAT_CONC, thick_in=14.0)
    for idx, (pk0, pk1) in enumerate(l1_pockets, start=1):
        tb.wall_poly(f"l1-north-pocket-{idx}", thick_wall_poly(pk0, pk1, 1.0, offset_ratio=-0.5), f"Level 1 H-Column #{idx} Pocket Concrete Wall", mat=MAT_CONC, thick_in=12.0)

    # 2. Pentagonal Concrete Electronics / Vault Core + Inner Radial Buttresses
    pent = get_l1_inner_pentagon_ft()
    for idx in range(len(pent) - 1):
        tb.wall_poly(f"l1-pent-{idx+1}", thick_wall_poly(pent[idx], pent[idx + 1], 1.1), f"Level 1 Pentagonal Core Wall #{idx+1}", mat=MAT_CONC, thick_in=13.0)
    tb.wall_poly("l1-pent-close", thick_wall_poly(pent[-1], (10.8, 0.5), 1.1), "Pentagonal Core SE Wall to Grid 6", mat=MAT_CONC, thick_in=13.0)
    tb.wall_poly("l1-pent-south", thick_wall_poly((10.8, 0.5), pent[0], 1.1), "Pentagonal Core South Wall along Grid 6", mat=MAT_CONC, thick_in=13.0)

    # Plumb Inner Radial Concrete Well Piers (shared identically with 06-a6)
    _add_inner_well_piers(tb, note_prefix="Level 1 Plumb: ")

    # 3. West Elevator / Stair #4 / Workroom Retaining Enclosure + East Stepped Retaining Core (canonical VERTICAL_STACK)
    V = VERTICAL_STACK
    st = V["stair14"]
    _add_elevator_shaft(tb, "l1-elev", mat=MAT_CONC)
    l1_core_walls = [
        ("l1-west-stair-ret", (V["x_elev_e"], 12.1), (V["x_elev_e"], st["y_s"] - 0.6), 1.0, 0.5, "Level 1 West Concrete Retaining Wall (west face plumb on X_ELEV_E)"),
        ("l1-core-s", (V["x_elev_e"] - 0.5, st["y_s"]), (st["x_e"] + 0.55, st["y_s"]), 1.2, 0.0, "Level 1 Stair #4 / Elect South Retaining Wall (plumb)"),
        ("l1-core-e", (st["x_e"], st["y_s"]), (st["x_e"], 9.5), 1.1, 0.0, "Level 1 Stair #4 East Concrete Wall (plumb with Stair #1 E)"),
        ("l1-stair-w", (st["x_w"], st["y_n"]), (st["x_w"], st["y_s"]), 0.75, 0.0, "Stair #4 west / Elect Panel divider (plumb with Stair #1 W)"),
        ("l1-core-mid-y", (V["x_elev_e"], -8.0), (-51.0, -8.0), 0.95, 0.0, "Workroom / Stair #4 Horizontal Concrete Wall"),
        ("l1-workrm-e", (-51.0, -8.0), (-51.0, 4.5), 1.0, 0.0, "Level 1 Workroom East Retaining Wall"),
        ("l1-west-stair-diag-w", (st["x_e"], 9.5), (-31.15, 1.8), 1.1, 0.0, "West Corridor South Retaining Wall"),
        ("l1-se-diag", (33.28, 19.92), (88.5, 68.5), 1.2, 0.0, "Level 1 SE Stepped Diagonal Retaining Wall"),
        ("l1-east-ret-n", (V["x_lounge_e"], V["y_grid5_wall"]), (V["x_lounge_e"], 34.0), 1.15, -0.4, "Level 1 East Retaining Wall (x=52.17' plumb)"),
        ("l1-east-ret-step", (V["x_lounge_e"], V["y_grid5_wall"]), (V["x_aud_e"], V["y_grid5_wall"]), 1.15, 0.0, "Grid 5 East Retaining Step (plumb)"),
        ("l1-east-ret-s", (V["x_aud_e"], st["y_s"]), (V["x_aud_e"], V["y_grid5_wall"] + 0.57), 1.15, 0.45, "Level 1 East Crawlspace Wing Wall (plumb with Aud East)"),
    ]
    for slug, p0, p1, th, off, note in l1_core_walls:
        tb.wall_poly(slug, thick_wall_poly(p0, p1, th, offset_ratio=off), note, mat=MAT_CONC, thick_in=round(th * 12, 1))

    # Level 1 West Core Janitor / Toilet / Storage interior partitions
    for slug, p0, p1, th, note in [
        ("l1-jan-w", (st["x_w"], 0.4), (st["x_w"], 8.5), 0.5, "Level 1 Toilet/Janitor west partition"),
        ("l1-jan-n", (st["x_w"], 8.5), (st["x_e"], 8.5), 0.5, "Level 1 Janitor north partition"),
        ("l1-toilet-s", (st["x_w"], 1.5), (st["x_e"], 1.5), 0.5, "Level 1 Toilet/Utility divider"),
        ("l1-elect-n", (st["x_w"], -4.8), (st["x_e"], -4.8), 0.5, "Level 1 Electrical/Stair #4 vestibule partition"),
    ]:
        tb.part_seg(slug, p0, p1, th, note, mat=MAT_CONC)

    # Coordinated Overhead / Extent of Level 2 Above reference lines on PLAN/A3 (<-> PLAN/A8)
    _add_l1_overhead(tb)

    # Switchback Stairs #2 (West & East) on Level 1 (plumb across 06-a6, 05-a5, 04-a4, 03-a3)
    _add_switchback_stairs(tb, stair_mat=MAT_CONC, include_walls=True, note_prefix="Level 1 Plumb: ")
    for t_idx, seg in enumerate(_stair_treads((st["x_w"] + 0.4, -9.5), 0.0, -1.0, 11.5, st["x_e"] - st["x_w"] - 0.8, 0.0, 10), start=1):
        tb.add(f"stair4-tread-{t_idx}", "stair_flight", seg, fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STAIR", notes="Stair #4 treads")

    # Structural Columns
    for cname, pt in G.WELL_COLS_FT.items():
        tb.add(f"col-{cname.lower()}", "column_round", circle_poly(pt[0], pt[1], 0.75), closed=True, thickness_in=18.0, fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STR-COL", notes=f"18\" dia L1 Column {cname}")
    for cname, pt in G.PAIRED_COLS_FT.items():
        tb.add(f"col-{cname.lower()}", "column_round", circle_poly(pt[0], pt[1], 0.75), closed=True, thickness_in=18.0, fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STR-COL", notes=f"Paired 18\" dia L1 Column {cname}")

    # Calibrated Detail BOND/A3 (Exterior Brick Pier Elevation, 1/2"=1'-0")
    tbb = TraceBuilder("a3b", "BOND/A3")
    tbb.wall_poly("pier-elevation", rect_poly(0.0, 0.0, 6.6, 10.2), "Split-faced brick pier running bond elevation", mat=MAT_BRICK, kind="structural_wall", thick_in=5.0)
    for row_idx in range(1, 10):
        ry = row_idx * 1.0
        tbb.add(f"bond-course-{row_idx}", "millwork_outline", _pts_r([(0.0, ry), (6.6, ry)]), fabrica_material_id=MAT_BRICK, ingetrazo_layer="L-ELEV-MASONRY", notes="Brick courser joint line")

    # Calibrated Detail 2/A3 (1"=1'-0" Corner Detail — Split Brick & Exposed Concrete Pier Elevations)
    tb2 = TraceBuilder("a3d2", "2/A3")
    tb2.wall_poly("corner-brick-left", rect_poly(0.0, 0.0, 3.0, 5.2), "Split-faced brick pier return & concrete cap", mat=MAT_BRICK, thick_in=5.0)
    tb2.wall_poly("corner-pier-mid", _pts_r([(4.1, 0.0), (7.6, 0.0), (7.0, 4.4), (4.1, 4.4)]), "Stepped split-brick corner wing batter", mat=MAT_BRICK, thick_in=5.0)
    tb2.wall_poly("corner-pier-right", _pts_r([(8.5, 0.0), (14.4, 0.0), (14.4, 2.2), (12.8, 2.2), (12.2, 4.4), (8.5, 4.4)]), "Main corner concrete cap & brick facade step", mat=MAT_BRICK, thick_in=5.0)
    tb2.wall_poly("corner-conc-end", rect_poly(14.8, 0.0, 16.9, 3.8), "Exposed concrete corner pier & reveal", mat=MAT_CONC, thick_in=8.0)

    # Calibrated Detail WALL_DET/A3 (1"=1'-0" Column/Paver Detail)
    tbw = TraceBuilder("a3w", "WALL_DET/A3")
    tbw.wall_poly("paver-band", rect_poly(0.0, 0.4, 2.3, 3.0), "Split-brick pavers & concrete sidewalk base", mat=MAT_BRICK, thick_in=4.0)
    tbw.add("l1-col-base", "column_round", circle_poly(0.45, 1.63, 0.36), closed=True, thickness_in=9.0, fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STR-COL", notes="8.5\" dia concrete column plan section")

    record["primitives"] = tb.items + tbb.items + tb2.items + tbw.items


def _add_rcp_fan_columns(tb: TraceBuilder, *, col_r: float = 0.67) -> None:
    """Emit standard 12 fan columns on RCPs matching floor plans."""
    for cname, pt in G.WELL_COLS_FT.items():
        tb.add(f"col-{cname.lower()}", "column_round", circle_poly(pt[0], pt[1], col_r), closed=True, thickness_in=round(col_r * 24, 1), fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STR-COL", notes=f"Well Col {cname}")
    for cname, pt in G.PAIRED_COLS_FT.items():
        tb.add(f"col-{cname.lower()}", "column_round", circle_poly(pt[0], pt[1], col_r), closed=True, thickness_in=round(col_r * 24, 1), fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STR-COL", notes=f"Paired Col {cname}")


def build_10_a10(record: dict[str, Any]) -> None:
    for det in record["details"]:
        if det["detail_id"] == "PLAN/A10":
            det["origin_px"] = [596.2, 385.0]
            det["px_per_ft_x"] = 3.045
            det["px_per_ft_y"] = 3.045
            det["rot_deg"] = 0.25
            det["status"] = "traced"
    _reconcile_measured_facts(record, "PLAN/A10", 3.045, 3.045)

    tb = TraceBuilder("a10", "PLAN/A10")
    _add_shared_rays_and_wps(tb, xmin=-135.0, ymin=-65.0, xmax=108.0, ymax=108.0, include_all_wps=True, emit_wps=False)
    for idx, poly in enumerate(get_h_pier_polygons_ft(level=3), start=1):
        tb.wall_poly(f"h-col-{idx}", poly, f"H-Column Pier #{idx} (RCP Level 3)", mat=MAT_CONC, kind="h_column", thick_in=14.0)
    bays = get_faceted_curtain_bays_ft()
    for b_idx, (p0, p1) in enumerate(bays, start=1):
        tb.wall_poly(f"north-bay-{b_idx}", thick_wall_poly(p0, p1, 1.05, offset_ratio=-0.45), f"North Perimeter Wall Bay #{b_idx}", mat=MAT_BRICK, thick_in=12.5)
    V = VERTICAL_STACK
    for slug, p0, p1, th, off, mat in [
        ("west-jamb-ret", G.PT_A, G.PT_A_INNER_JUNC, 1.05, -0.4, MAT_BRICK),
        ("west-elev-north", G.PT_A_INNER_JUNC, (V["x_elev_e"], 0.0), 1.0, 0.5, MAT_CONC),
        ("west-wing-north", (V["x_elev_e"], 0.0), (V["x_west_wing"] - 1.09, 0.0), 1.15, -0.45, MAT_BRICK),
        ("west-wing-west", (V["x_west_wing"], 0.0), (V["x_west_wing"], V["y_grid3_wall"] - 1.09), 1.15, -0.45, MAT_BRICK),
        ("west-wing-south", (V["x_west_wing"] - 1.09, V["y_grid3_wall"]), (V["x_south_step"], V["y_grid3_wall"]), 1.15, -0.45, MAT_BRICK),
        ("south-step-w", (V["x_south_step"], V["y_grid3_wall"]), (V["x_south_step"], V["y_grid2_wall"] - 0.57), 1.15, -0.45, MAT_BRICK),
        ("south-grid2", (V["x_south_step"] - 1.09, V["y_grid2_wall"]), (17.5, V["y_grid2_wall"]), 1.15, 0.45, MAT_BRICK),
        ("aud-step-sw", (17.5, V["y_grid2_wall"]), (19.17, V["y_grid1_wall"]), 1.15, 0.45, MAT_BRICK),
        ("aud-south-g1", (19.17, V["y_grid1_wall"]), (V["x_aud_e"], V["y_grid1_wall"]), 1.15, 0.45, MAT_BRICK),
        ("aud-east", (V["x_aud_e"], V["y_grid1_wall"] - 0.06), (V["x_aud_e"], V["y_grid5_wall"] + 0.57), 1.15, 0.45, MAT_BRICK),
        ("east-step-g5", (V["x_aud_e"], V["y_grid5_wall"]), (V["x_lounge_e"], V["y_grid5_wall"]), 1.15, 0.0, MAT_BRICK),
        ("lounge-east", (V["x_lounge_e"], V["y_grid5_wall"]), G.PT_LOUNGE_JUNC, 1.15, -0.4, MAT_BRICK),
        ("east-diag-wall", G.PT_LOUNGE_JUNC, G.PT_E, 1.15, -0.45, MAT_BRICK),
    ]:
        tb.wall_poly(slug, thick_wall_poly(p0, p1, th, offset_ratio=off), f"Level 3 RCP Perimeter {slug}", mat=mat, thick_in=round(th * 12, 1))
    _add_rcp_fan_columns(tb, col_r=0.67)
    _add_l3_overhead(tb, include_drum=True)
    _add_wps(tb, -135.0, -65.0, 108.0, 108.0, include_all_wps=True)
    record["primitives"] = tb.items


def build_09_a9(record: dict[str, Any]) -> None:
    for det in record["details"]:
        if det["detail_id"] == "PLAN/A9":
            det["origin_px"] = [620.2, 422.0]
            det["px_per_ft_x"] = 3.368
            det["px_per_ft_y"] = 3.365
            det["rot_deg"] = 0.25
            det["status"] = "traced"
    _reconcile_measured_facts(record, "PLAN/A9", 3.368, 3.365)

    tb = TraceBuilder("a9", "PLAN/A9")
    _add_shared_rays_and_wps(tb, xmin=-135.0, ymin=-52.0, xmax=105.0, ymax=105.0, include_all_wps=True)
    for idx, poly in enumerate(get_h_pier_polygons_ft(level=2), start=1):
        tb.wall_poly(f"h-col-{idx}", poly, f"H-Column Pier #{idx} (RCP Level 2)", mat=MAT_CONC, kind="h_column", thick_in=14.0)
    bays = get_faceted_curtain_bays_ft()
    for b_idx, (p0, p1) in enumerate(bays, start=1):
        tb.wall_poly(f"north-bay-{b_idx}", thick_wall_poly(p0, p1, 1.05, offset_ratio=-0.45), f"North Wall Bay #{b_idx}", mat=MAT_BRICK, thick_in=12.5)
    V = VERTICAL_STACK
    for slug, p0, p1, th, off, mat in [
        ("west-jamb-ret", G.PT_A, G.PT_A_INNER_JUNC, 1.05, -0.4, MAT_CONC),
        ("west-elev-north", G.PT_A_INNER_JUNC, (V["x_elev_e"], 0.0), 1.0, 0.5, MAT_CONC),
        ("west-wing-north", (V["x_elev_e"], 0.0), (V["x_west_wing"] - 1.09, 0.0), 1.15, -0.45, MAT_CONC),
        ("west-wing-west", (V["x_west_wing"], 0.0), (V["x_west_wing"], V["y_grid3_wall"] - 1.09), 1.15, -0.45, MAT_CONC),
        ("west-wing-south", (V["x_west_wing"] - 1.09, V["y_grid3_wall"]), (V["x_elev_e"], V["y_grid3_wall"]), 1.15, -0.45, MAT_CONC),
        ("mech-south-g4", (V["x_elev_e"], V["y_grid4_wall"]), (V["x_aud_e"], V["y_grid4_wall"]), 1.2, 0.0, MAT_CONC),
        ("east-step-g5", (V["x_aud_e"], V["y_grid5_wall"]), (V["x_lounge_e"], V["y_grid5_wall"]), 1.15, 0.0, MAT_CONC),
        ("benedictina-e", (V["x_lounge_e"], V["y_grid5_wall"]), G.PT_LOUNGE_JUNC, 1.15, -0.4, MAT_BRICK),
        ("east-diag-wall", G.PT_LOUNGE_JUNC, G.PT_E, 1.15, -0.45, MAT_BRICK),
    ]:
        tb.wall_poly(slug, thick_wall_poly(p0, p1, th, offset_ratio=off), f"Level 2 RCP Perimeter {slug}", mat=mat, thick_in=round(th * 12, 1))
    _add_rcp_fan_columns(tb, col_r=0.67)
    _add_l2_overhead(tb)
    record["primitives"] = tb.items


def build_08_a8(record: dict[str, Any]) -> None:
    for det in record["details"]:
        if det["detail_id"] == "PLAN/A8":
            det["origin_px"] = [618.5, 422.5]
            det["px_per_ft_x"] = 3.368
            det["px_per_ft_y"] = 3.355
            det["rot_deg"] = 0.30
            det["status"] = "traced"
    _reconcile_measured_facts(record, "PLAN/A8", 3.368, 3.355)

    tb = TraceBuilder("a8", "PLAN/A8")
    _add_shared_rays_and_wps(tb, xmin=-135.0, ymin=-32.0, xmax=105.0, ymax=105.0)
    for idx, poly in enumerate(get_h_pier_polygons_ft(level=1), start=1):
        tb.wall_poly(f"h-col-l1-{idx}", poly, f"Level 1 H-Pier Base #{idx} (RCP)", mat=MAT_CONC, kind="h_column", thick_in=14.0)
    l1_bays, l1_pockets = _l1_north_bay_segments()
    se_diag_a, se_diag_b = (33.28, 19.92), (88.5, 68.5)
    for idx, (q0, q1) in enumerate(l1_bays, start=1):
        end_pt = q1
        if idx == 4:
            x1, y1 = q0
            x2, y2 = q1
            x3, y3 = se_diag_a
            x4, y4 = se_diag_b
            den = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
            if abs(den) > 1e-6:
                px_i = ((x1 * y2 - y1 * x2) * (x3 - x4) - (x1 - x2) * (x3 * y4 - y3 * x4)) / den
                py_i = ((x1 * y2 - y1 * x2) * (y3 - y4) - (y1 - y2) * (x3 * y4 - y3 * x4)) / den
                end_pt = (px_i, py_i)
        tb.wall_poly(f"l1-north-seg-{idx}", thick_wall_poly(q0, end_pt, 1.15, offset_ratio=-0.5), f"Level 1 RCP North Concrete Wall Bay #{idx}", mat=MAT_CONC, thick_in=14.0)
    for idx, (pk0, pk1) in enumerate(l1_pockets, start=1):
        tb.wall_poly(f"l1-north-pocket-{idx}", thick_wall_poly(pk0, pk1, 1.0, offset_ratio=-0.5), f"Level 1 H-Col #{idx} Pocket", mat=MAT_CONC, thick_in=12.0)

    pent = get_l1_inner_pentagon_ft()
    for idx in range(len(pent) - 1):
        tb.wall_poly(f"l1-pent-{idx+1}", thick_wall_poly(pent[idx], pent[idx + 1], 1.1), f"Level 1 Pentagonal Core Wall #{idx+1}", mat=MAT_CONC, thick_in=13.0)
    tb.wall_poly("l1-pent-close", thick_wall_poly(pent[-1], (10.8, 0.5), 1.1), "Pentagonal Core SE Wall to Grid 6", mat=MAT_CONC, thick_in=13.0)
    tb.wall_poly("l1-pent-south", thick_wall_poly((10.8, 0.5), pent[0], 1.1), "Pentagonal Core South Wall", mat=MAT_CONC, thick_in=13.0)

    V = VERTICAL_STACK
    st = V["stair14"]
    _add_elevator_shaft(tb, "l1-elev", mat=MAT_CONC)
    for slug, p0, p1, th, off in [
        ("l1-west-stair-ret", (V["x_elev_e"], 12.1), (V["x_elev_e"], st["y_s"] - 0.6), 1.0, 0.5),
        ("l1-core-s", (V["x_elev_e"] - 0.5, st["y_s"]), (st["x_e"] + 0.55, st["y_s"]), 1.2, 0.0),
        ("l1-core-e", (st["x_e"], st["y_s"]), (st["x_e"], 9.5), 1.1, 0.0),
        ("l1-se-diag", (33.28, 19.92), (88.5, 68.5), 1.2, 0.0),
        ("l1-east-ret-n", (V["x_lounge_e"], V["y_grid5_wall"]), (V["x_lounge_e"], 34.0), 1.15, -0.4),
    ]:
        tb.wall_poly(slug, thick_wall_poly(p0, p1, th, offset_ratio=off), f"Level 1 RCP Concrete Wall {slug}", mat=MAT_CONC, thick_in=round(th * 12, 1))
    _add_rcp_fan_columns(tb, col_r=0.75)
    _add_l1_overhead(tb)
    record["primitives"] = tb.items


def _col_a_corner_poly_rel(level: int) -> list[tuple[float, float]]:
    """Corner Wall @ WP #4 (COL_A_WP4/S14) in feet relative to WP #4 across Roof (4), L3 (3), L2 (2), and L1 (1)."""
    ra = math.radians(G.RAY_A_DEG - 180.0)
    ux, uy = math.cos(ra), math.sin(ra)
    nx, ny = uy, -ux
    b1 = math.atan2(G.WP5[1] - G.WP4[1], G.WP5[0] - G.WP4[0])
    bx, by = math.cos(b1), math.sin(b1)
    jx, jy = 10.10 * ux, 10.10 * uy
    t = ft(0, 8) if level >= 3 else (ft(0, 10) if level == 2 else ft(1, 0))
    t_s = ft(0, 10) if level >= 3 else ft(1, 0)
    stub_s = 2.8 if level >= 4 else 3.2
    if level == 1:
        d_step = ft(5, 11)
        p0 = (d_step * ux, d_step * uy)
        bnx, bny = by, -bx
        p_b_top_out = (p0[0] + 5.5 * bx, p0[1] + 5.5 * by)
        p_b_top_in = (p_b_top_out[0] + t * bnx, p_b_top_out[1] + t * bny)
        p_b_junc = _line_intersect_2d(p_b_top_in, (p_b_top_in[0] - 10.0 * bx, p_b_top_in[1] - 10.0 * by), (0.0, 0.0), (jx, jy))
        p_j_out = (jx, jy)
        p_j_in = _line_intersect_2d((p0[0] + t * nx, p0[1] + t * ny), (jx + t * nx, jy + t * ny), (jx - t_s, jy), (jx - t_s, jy - 10.0))
        p_s_out = (jx, jy - stub_s)
        p_s_in = (jx - t_s, jy - stub_s)
        p_sw = _line_intersect_2d(p0, p_b_top_out, (p0[0] + t * nx, p0[1] + t * ny), (jx + t * nx, jy + t * ny))
        return [p_b_top_out, p_b_top_in, p_b_junc, p_j_out, p_s_out, p_s_in, p_j_in, p_sw]
    p_tip_out = (0.0, 0.0)
    p_tip_in = _line_intersect_2d((0.0, 0.0), (-bx, -by), (t * nx, t * ny), (jx + t * nx, jy + t * ny))
    p_j_out = (jx, jy)
    p_j_in = _line_intersect_2d((t * nx, t * ny), (jx + t * nx, jy + t * ny), (jx - t_s, jy), (jx - t_s, jy - 10.0))
    p_s_out = (jx, jy - stub_s)
    p_s_in = (jx - t_s, jy - stub_s)
    return [p_tip_out, p_j_out, p_s_out, p_s_in, p_j_in, p_tip_in]


def _col_e_corner_poly_rel(level: int) -> list[tuple[float, float]]:
    """Corner Wall @ WP #10 (COL_E_WP10/S14) in feet relative to WP #10 across Roof (4), L3 (3), L2 (2), and L1 (1)."""
    re = math.radians(G.RAY_E_DEG - 180.0)
    ux, uy = math.cos(re), math.sin(re)
    nx, ny = uy, -ux
    b4 = math.atan2(G.WP9[1] - G.WP10[1], G.WP9[0] - G.WP10[0])
    bx, by = math.cos(b4), math.sin(b4)
    t = ft(0, 8) if level >= 3 else (ft(0, 10) if level == 2 else ft(1, 0))
    if level == 1:
        d_step = ft(7, 4)
        p0 = (d_step * ux, d_step * uy)
        p1 = ((d_step + 5.6) * ux, (d_step + 5.6) * uy)
        bnx, bny = -by, bx
        p_ret_out = (p0[0] + 1.4 * bx, p0[1] + 1.4 * by)
        p_ret_in = (p_ret_out[0] + t * bnx, p_ret_out[1] + t * bny)
        p_j_in = _line_intersect_2d(p_ret_in, (p_ret_in[0] - 10.0 * bx, p_ret_in[1] - 10.0 * by), (p0[0] + t * nx, p0[1] + t * ny), (p1[0] + t * nx, p1[1] + t * ny))
        p_e_in = (p1[0] + t * nx, p1[1] + t * ny)
        return [p_ret_out, p0, p1, p_e_in, p_j_in, p_ret_in]
    p0 = (0.0, 0.0)
    p1 = (13.0 * ux, 13.0 * uy)
    p0_in = _line_intersect_2d((0.0, 0.0), (bx, by), (t * nx, t * ny), (p1[0] + t * nx, p1[1] + t * ny))
    p1_in = (p1[0] + t * nx, p1[1] + t * ny)
    return [p0, p1, p1_in, p0_in]


def build_45_s14(record: dict[str, Any]) -> None:
    """Atomize Sheet 45-s14 into 20 per-level horizontal details (A1–E4/S14) + vertical F/S14."""
    row_specs = [
        ("1", "roof", 4, (0, 118), "Section @ Roof", 16.2),
        ("2", "l3", 3, (120, 260), "Sect. Betw. Roof & Level 3", 5.0),
        ("3", "l2", 2, (262, 394), "Sect. Betw. Level 3 & Level 2", -8.0),
        ("4", "l1", 1, (396, 556), "Sect. Betw. Level 2 & Level 1", -22.0),
    ]
    col_defs = [
        {
            "col": "A",
            "x_bounds": (58, 195),
            "wp": G.WP4,
            "wp_lbl": "WP4",
            "wp_name": "WP #4",
            "subject": "Corner Wall @ WP #4",
            "ox_l3": 103.5,
            "oy_l3": 183.5,
            "sc": 6.65,
            "rot": -0.35,
            "dys": {"roof": +20.20, "l3": 0.0, "l2": -20.55, "l1": -40.70},
            "kind": "corner",
            "poly_fn": _col_a_corner_poly_rel,
            "ray_deg": G.RAY_A_DEG - 180.0,
            "ray_len": 12.0,
            "ray_note": "Ray A to WP #2",
        },
        {
            "col": "B",
            "x_bounds": (198, 382),
            "wp": G.WP5,
            "wp_lbl": "WP5",
            "wp_name": "WP #5",
            "subject": "H-Column @ WP #5",
            "ox_l3": 276.8,
            "oy_l3": 152.4,
            "sc": 6.655,
            "rot": -0.35,
            "dys": {"roof": +20.25, "l3": 0.0, "l2": -20.25, "l1": -40.20},
            "kind": "hcol",
            "hp_idx": 0,
            "ray_deg": G.RAY_B_DEG,
            "ray_note": "Ray B to WP #3",
        },
        {
            "col": "C",
            "x_bounds": (384, 562),
            "wp": G.WP6,
            "wp_lbl": "WP6",
            "wp_name": "WP #6 / #7",
            "subject": "H-Column @ WP #6 & #7",
            "ox_l3": 484.8,
            "oy_l3": 142.2,
            "sc": 6.647,
            "rot": -0.35,
            "dys": {"roof": +20.25, "l3": 0.0, "l2": -20.90, "l1": -40.65},
            "kind": "hcol",
            "hp_idx": 1,
            "ray_deg": G.RAY_C_DEG,
            "ray_note": "Ray C to WP #3",
        },
        {
            "col": "D",
            "x_bounds": (564, 742),
            "wp": G.WP8,
            "wp_lbl": "WP8",
            "wp_name": "WP #8 / #9",
            "subject": "H-Column @ WP #8 & #9",
            "ox_l3": 693.1,
            "oy_l3": 143.0,
            "sc": 6.45,
            "rot": -0.45,
            "dys": {"roof": +20.80, "l3": 0.0, "l2": -21.00, "l1": -41.75},
            "kind": "hcol",
            "hp_idx": 2,
            "ray_deg": G.RAY_D_DEG,
            "ray_note": "Ray D to WP #3",
        },
        {
            "col": "E",
            "x_bounds": (744, 898),
            "wp": G.WP10,
            "wp_lbl": "WP10",
            "wp_name": "WP #10",
            "subject": "Corner Wall @ WP #10",
            "ox_l3": 885.5,
            "oy_l3": 162.5,
            "sc": 6.45,
            "rot": -0.35,
            "dys": {"roof": +20.90, "l3": 0.0, "l2": -21.20, "l1": -42.50},
            "kind": "corner",
            "poly_fn": _col_e_corner_poly_rel,
            "ray_deg": G.RAY_E_DEG - 180.0,
            "ray_len": 14.5,
            "ray_note": "Ray E to WP #2",
        },
    ]

    new_details: list[dict[str, Any]] = []
    new_prims: list[dict[str, Any]] = []
    brick_veneers = get_h_pier_brick_veneer_polygons_ft()

    for cdef in col_defs:
        col = cdef["col"]
        x0, x1 = cdef["x_bounds"]
        wp = cdef["wp"]
        sc = float(cdef["sc"])
        rot = float(cdef["rot"])
        for row_num, row_tag, lvl, (y0, y1), row_title, z_ft in row_specs:
            did = f"{col}{row_num}/S14"
            dy = float(cdef["dys"][row_tag])
            # Exact WP center pixel for this cut row (dy is in rotated feet along sheet Y)
            rot_rad = math.radians(rot)
            ox_row = round(cdef["ox_l3"] + dy * math.sin(rot_rad) * sc, 2)
            oy_row = round(cdef["oy_l3"] - dy * math.cos(rot_rad) * sc, 2)
            new_details.append(
                {
                    "detail_id": did,
                    "callout_number": f"{col}{row_num}/S14",
                    "title": f"{cdef['subject']} — {row_title}",
                    "view_type": "detail_plan",
                    "bbox_px": [x0, y0, x1, y1],
                    "scale_label": '1/4" = 1\'-0"',
                    "scale_ratio": 48.0,
                    "px_per_ft_x": sc,
                    "px_per_ft_y": sc,
                    "scale_source": "calibrated",
                    "origin_px": [ox_row, oy_row],
                    "rot_deg": rot,
                    "anchor": {
                        "plane": "XY",
                        "elevation_ft": z_ft,
                        "origin_wp": cdef["wp_name"],
                        "subject": f"{cdef['subject']} ({row_title})",
                    },
                    "parent_refs": ["06-a6:PLAN/A6", "F/S14"],
                    "status": "traced",
                }
            )

            tb = TraceBuilder(f"s14{col.lower()}{row_num}", did)
            if cdef["kind"] == "hcol":
                hp_idx = int(cdef["hp_idx"])
                poly = get_h_pier_polygons_ft(level=lvl)[hp_idx]
                rel_poly = _pts_r([(p[0] - wp[0], p[1] - wp[1]) for p in poly])
                tb.wall_poly(
                    "conc-core",
                    rel_poly,
                    f"45-s14 H-Column {col} {row_title}",
                    mat=MAT_CONC,
                    kind="h_column",
                    thick_in=14.0,
                )
                if lvl >= 2:
                    vpoly = brick_veneers[hp_idx]
                    rel_vpoly = _pts_r([(p[0] - wp[0], p[1] - wp[1]) for p in vpoly])
                    tb.wall_poly(
                        "brick-veneer",
                        rel_vpoly,
                        f"45-s14 H-Column {col} 5\" brick veneer U-wrap ({row_title})",
                        mat=MAT_BRICK,
                        kind="structural_wall",
                        thick_in=5.0,
                    )
                r_end = polar_pt((0.0, 0.0), -11.0, float(cdef["ray_deg"]))
            else:
                rel_poly = _pts_r(cdef["poly_fn"](lvl))
                tb.wall_poly(
                    "conc-corner",
                    rel_poly,
                    f"45-s14 Corner Wall @ {cdef['wp_lbl']} ({row_title})",
                    mat=MAT_CONC,
                    kind="structural_wall",
                    thick_in=10.0,
                )
                r_end = polar_pt((0.0, 0.0), float(cdef["ray_len"]), float(cdef["ray_deg"]))

            tb.add(
                "wp",
                "working_point",
                [[0.0, 0.0]],
                ingetrazo_layer="L-ANNO-WP",
                notes=f"{cdef['wp_lbl']} ({row_tag.upper()})",
                label=cdef["wp_lbl"] if row_tag == "l3" else None,
            )
            tb.add(
                "ray",
                "regulating_ray",
                _pts_r([(0.0, 0.0), r_end]),
                ingetrazo_layer="L-ANNO-REGL",
                notes=cdef["ray_note"],
            )
            new_prims.extend(tb.items)

    # Atomic calibrated vertical spine section F/S14
    new_details.append(
        {
            "detail_id": "F/S14",
            "callout_number": "F/S14",
            "title": "H-Column Typical Vertical Elevation & Section @ Spine (Footing to Roof)",
            "view_type": "detail_section",
            "bbox_px": [900, 0, 1066, 556],
            "scale_label": '1/4" = 1\'-0"',
            "scale_ratio": 48.0,
            "px_per_ft_x": 6.785,
            "px_per_ft_y": 6.785,
            "scale_source": "calibrated",
            "origin_px": [980.0, 133.5],
            "rot_deg": 0.0,
            "anchor": {
                "plane": "vertical_detail",
                "datum_el_ft": 128.5,
                "subject": "#8/#10 Vertical Rebar, #4 @ 12\" Ties & 24WF68 Roof Pocket",
            },
            "parent_refs": ["C2/S14", "C3/S14", "C4/S14", "47-s16"],
            "status": "traced",
        }
    )

    tb_f = TraceBuilder("s14f", "F/S14")
    # Calibrated structural elevation & concrete web/footing profiles (+u = inward toward WP #3, u=0 = outer L3/L2 web face)
    tb_f.wall_poly(
        "web-upper",
        [[0.0, -17.0], [0.667, -17.0], [0.667, 16.58], [0.0, 16.58]],
        "8\" upper H-column concrete web (L2 skirt through Roof parapet)",
        mat=MAT_CONC,
        kind="h_column",
        thick_in=8.0,
    )
    tb_f.wall_poly(
        "web-lower-l1",
        [[2.21, -44.0], [3.21, -44.0], [3.21, -14.0], [2.21, -14.0]],
        "1'-0\" stepped-back Level 1 concrete pier web (Footing to L2 soffit)",
        mat=MAT_CONC,
        kind="h_column",
        thick_in=12.0,
    )
    tb_f.wall_poly(
        "spread-footing",
        [[0.5, -45.5], [6.2, -45.5], [6.2, -44.0], [0.5, -44.0]],
        "Reinforced concrete spread footing pad below Level 1",
        mat=MAT_CONC,
        kind="structural_wall",
        thick_in=18.0,
    )
    tb_f.add(
        "outer-fin-silhouette",
        "datum_line",
        [[0.0, 16.58], [-2.95, 16.58], [-2.95, -17.0], [0.0, -17.0]],
        ingetrazo_layer="L-ANNO-REF",
        notes="Outer cantilevered concrete fin elevation profile (-2'-11\" beyond web)",
    )
    tb_f.add(
        "inner-leg-l3",
        "datum_line",
        [[0.667, 14.0], [4.0, 14.0], [4.0, 0.0], [0.667, 0.0]],
        ingetrazo_layer="L-ANNO-REF",
        notes="Level 3 inner concrete H-leg elevation profile",
    )
    tb_f.add(
        "inner-leg-l21",
        "datum_line",
        [[3.21, 0.0], [5.5, 0.0], [5.5, -44.0], [3.21, -44.0]],
        ingetrazo_layer="L-ANNO-REF",
        notes="Level 2 & Level 1 (+1'-6\") extended inner concrete leg elevation profile",
    )
    datum_specs = [
        ("V-S14-F-ROOF", 15.2813, "steel_a36", "6_Roof_Skylights", "24WF68 Girder Roof Pocket Bearing Datum (T.O. WF EL. +143'-9 3/8\")"),
        ("V-S14-F-L3", 0.0, None, "0_Regulating_Grid", "H-Column Section F Level 3 Datum (EL. +128'-6\", Z = 0'-0\")"),
        ("V-S14-F-L2", -14.0, None, "0_Regulating_Grid", "H-Column Section F Level 2 Datum (EL. +114'-6\", Z = -14'-0\")"),
        ("V-S14-F-L1", -28.5, None, "0_Regulating_Grid", "H-Column Section F Level 1 Datum (EL. +100'-0\", Z = -28'-6\")"),
        ("V-S14-F-FOOTING", -44.0, None, "0_Regulating_Grid", "H-Column Top of Footing Datum (Z = -44'-0\")"),
    ]
    for fid, z_v, mat_id, layer_name, note in datum_specs:
        new_prims.append(
            {
                "id": fid,
                "detail_id": "F/S14",
                "kind": "datum_line",
                "points_ft": [[-5.5, z_v], [7.5, z_v]],
                "closed": False,
                "thickness_in": None,
                "material_id": None,
                "fabrica_material_id": mat_id,
                "ingetrazo_layer": layer_name,
                "notes": note,
            }
        )
    new_prims.extend(tb_f.items)

    # Rebind facts cleanly to atomic detail IDs
    fact_map = {
        "F-S14-HCOL-001": ("F/S14", 193.5, 28.5188, 0.225),
        "F-S14-L2H-001": ("C3/S14", None, None, None),
        "F-S14-L1H-001": ("C4/S14", None, None, None),
        "F-S14-MT-HOOD-001": ("D2/S14", None, None, None),
    }
    for fact in record.get("facts", []):
        fid = str(fact.get("fact_id"))
        if fid in fact_map:
            did_tgt, m_px, m_ft, res_in = fact_map[fid]
            fact["detail_id"] = did_tgt
            if m_px is not None:
                fact["measured_px"] = m_px
                fact["measured_ft"] = m_ft
                fact["residual_in"] = res_in

    record["details"] = new_details
    record["primitives"] = new_prims
    record["notes"] = (
        "Atomized H-Column Details (45-s14): 20 individual plan sections (A1–E4/S14 across Roof, "
        "L3, L2, L1) with 5\" brick veneer U-wraps + calibrated vertical spine section F/S14."
    )


def build_02_a2(record: dict[str, Any]) -> None:
    """Calibrate Site Plan 02-a2 at 1/16\"=1'-0\" (1.680x1.668 px/ft, rot=-0.2°) honoring user redline."""
    for det in record["details"]:
        if det["detail_id"] == "PLAN/A2":
            det["scale_label"] = '1/16" = 1\'-0"'
            det["scale_ratio"] = 192.0
            det["px_per_ft_x"] = 1.680
            det["px_per_ft_y"] = 1.668
            det["scale_source"] = "calibrated"
            det["origin_px"] = [553.2, 398.6]
            det["rot_deg"] = -0.2
            det["status"] = "traced"
    _reconcile_measured_facts(record, "PLAN/A2", 1.680, 1.668)
    record["notes"] = (
        "Site Plan calibrated at 1/16\" = 1'-0\" (1.680 x 1.668 px/ft, rot=-0.2°, origin WP #3 @ [553.2, 398.6]) "
        "matching the basement wall redline and canonical Level 1 & Level 3 footprints."
    )

    tb = TraceBuilder("a2", "PLAN/A2")
    V = VERTICAL_STACK
    # Canonical Level 1 stepped-back north basement perimeter (aligned directly to site plan dark ink & redline)
    l1_north = get_north_perimeter_with_pockets_ft(level=1)
    # Build smooth Level 1 basement footprint matching the inked basement outline on 02-a2
    l1_basement_pts = [
        *l1_north,
        G.PT_LOUNGE_JUNC,
        (V["x_lounge_e"], V["y_grid5_wall"]),
        (V["x_aud_e"], V["y_grid5_wall"]),
        (V["x_aud_e"], V["y_grid1_wall"]),
        (19.17, V["y_grid1_wall"]),
        (17.5, V["y_grid2_wall"]),
        (V["x_south_step"], V["y_grid2_wall"]),
        (V["x_south_step"], V["y_grid3_wall"]),
        (V["x_west_wing"], V["y_grid3_wall"]),
        (V["x_west_wing"], 0.0),
        G.PT_A_INNER_JUNC,
    ]
    tb.wall_poly(
        "l1-basement-footprint",
        _pts_r(l1_basement_pts),
        "Level 1 basement & concrete retaining perimeter matching 02-a2 dark ink & user redline",
        mat=MAT_CONC,
        kind="structural_wall",
        thick_in=14.0,
    )
    # Outer Level 3 overhang envelope for vertical stacking reference
    tb.add(
        "l3-overhang-outline",
        "overhead_line",
        _pts_r([*get_level3_envelope_ft(), get_level3_envelope_ft()[0]]),
        fabrica_material_id=MAT_BRICK,
        ingetrazo_layer="L-SITE-OVHD",
        notes="Level 3 brick overhang perimeter above stepped-back basement wall",
    )
    # South Entry Canopy pad & pergola plaza (17'-0" x 16'-6")
    y_can_n = V["y_grid2_wall"]
    y_can_s = y_can_n - 16.5
    tb.add(
        "entry-canopy-pad",
        "structural_wall",
        rect_poly(-17.5, y_can_s, -0.5, y_can_n),
        closed=True,
        fabrica_material_id=MAT_CONC,
        ingetrazo_layer="L-SITE-HARDSCAPE",
        notes="South Entry Canopy 17'-0\" x 16'-6\" plaza footprint",
    )
    # Existing campus approach road / property context lines visible in PLAN/A2
    tb.add(
        "site-road-north",
        "datum_line",
        _pts_r([(-190.0, 48.0), (-95.0, 92.0), (-20.0, 122.0), (55.0, 118.0), (140.0, 95.0), (225.0, 60.0)]),
        ingetrazo_layer="L-SITE-ROAD",
        notes="Existing hilltop service drive & north perimeter road",
    )
    tb.add(
        "site-walk-south",
        "datum_line",
        _pts_r([(-145.0, -72.0), (140.0, -72.0)]),
        ingetrazo_layer="L-SITE-HARDSCAPE",
        notes="South entry concrete approach sidewalk along Grid 1/South Plaza",
    )
    tb.add(
        "wp3",
        "working_point",
        [[0.0, 0.0]],
        ingetrazo_layer="L-ANNO-WP",
        notes="WP #3 Origin on Grid 6",
        label="WP3",
    )
    for letter, wp_pt in (("A", G.WP4), ("B", G.WP5), ("C", G.WP6), ("D", G.WP8), ("E", G.WP10)):
        tb.add(
            f"ray-{letter.lower()}",
            "regulating_ray",
            _pts_r([(0.0, 0.0), wp_pt]),
            ingetrazo_layer="L-ANNO-REGL",
            notes=f"Ray {letter} from WP #3",
            label=letter,
        )
    record["primitives"] = tb.items


def _ray_wp3a_r(ray_deg: float, r_wp3a_ft: float) -> tuple[float, float]:
    """Point along radial axis from WP #3 at distance ``r_wp3a_ft`` from WP #3A."""
    rad = math.radians(ray_deg)
    ux, uy = math.cos(rad), math.sin(rad)
    dx, dy = -G.WP3A[0], -G.WP3A[1]
    b = 2.0 * (ux * dx + uy * dy)
    c = dx * dx + dy * dy - r_wp3a_ft * r_wp3a_ft
    disc = max(0.0, b * b - 4.0 * c)
    t = 0.5 * (-b + math.sqrt(disc))
    return (t * ux, t * uy)


def _midpt(a: tuple[float, float], b: tuple[float, float]) -> tuple[float, float]:
    return ((a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5)


def _lerp_pt(a: tuple[float, float], b: tuple[float, float], t: float) -> tuple[float, float]:
    return (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))


def _fan_ring_geometry() -> dict[str, Any]:
    """Return canonical structural bay, fulcrum, paired-girder, and inner-well nodes."""
    bays = get_faceted_curtain_bays_ft()
    l1_bays, _ = _l1_north_bay_segments()
    p_c13 = G.WELL_COLS_FT["South_W1"]
    p_c14, p_c15 = G.PAIRED_COLS_FT["Pair_B_L"], G.PAIRED_COLS_FT["Pair_B_R"]
    p_c16, p_c17 = G.PAIRED_COLS_FT["Pair_C_L"], G.PAIRED_COLS_FT["Pair_C_R"]
    p_c18, p_c19 = G.PAIRED_COLS_FT["Pair_D_L"], G.PAIRED_COLS_FT["Pair_D_R"]
    se_dx, se_dy = G.PT_E[0] - G.PT_LOUNGE_JUNC[0], G.PT_E[1] - G.PT_LOUNGE_JUNC[1]
    p_c20 = (G.PT_LOUNGE_JUNC[0] + 0.255 * se_dx, G.PT_LOUNGE_JUNC[1] + 0.255 * se_dy)
    w_pts = [
        G.WELL_COLS_FT["Well_W_South"],
        G.WELL_COLS_FT["Well_1_WNW"],
        G.WELL_COLS_FT["Well_2_NNW"],
        G.WELL_COLS_FT["Well_3_NNE"],
        G.WELL_COLS_FT["Well_4_ENE"],
    ]
    return {
        "bays": bays,
        "l1_bays": l1_bays,
        "c13": p_c13,
        "c14": p_c14,
        "c15": p_c15,
        "c16": p_c16,
        "c17": p_c17,
        "c18": p_c18,
        "c19": p_c19,
        "c20": p_c20,
        "w_pts": w_pts,
    }


_PARALLEL_BAY_SPECS: tuple[tuple[float, tuple[float, ...]], ...] = (
    (150.78, (9.5, 17.5, 25.5, 33.5)),
    (118.0, (7.8, 15.6, 23.4, 31.2, 39.0)),
    (81.33, (9.5, 16.6, 23.7, 30.8, 37.9)),
    (61.5, (6.8, 15.6, 24.4, 33.2, 41.2)),
)


def _parallel_bay_segment(
    o0: tuple[float, float],
    o1: tuple[float, float],
    i0: tuple[float, float],
    i1: tuple[float, float],
    ang_deg: float,
    s_ft: float,
    clip_se: tuple[tuple[float, float], tuple[float, float]] | None = None,
) -> tuple[tuple[float, float], tuple[float, float]]:
    """Compute outer-to-inner endpoints along fixed beam angle `ang_deg` at offset `s_ft` along bay `o0->o1`."""
    dx, dy = o1[0] - o0[0], o1[1] - o0[1]
    L = math.hypot(dx, dy)
    po = (o0[0] + s_ft * dx / L, o0[1] + s_ft * dy / L)
    rad = math.radians(ang_deg)
    ray_pt = (po[0] - math.cos(rad), po[1] - math.sin(rad))
    pi = _line_intersect_2d(po, ray_pt, i0, i1)
    if clip_se is not None:
        pi_se = _line_intersect_2d(po, ray_pt, clip_se[0], clip_se[1])
        if math.hypot(po[0] - pi_se[0], po[1] - pi_se[1]) < math.hypot(po[0] - pi[0], po[1] - pi[1]):
            pi = pi_se
    return pi, po


def _clip_segment_to_well_circle(
    p_start: tuple[float, float],
    p_toward: tuple[float, float],
    radius_ft: float = 46.2,
) -> tuple[float, float] | None:
    """Clip inward ray p_start->p_toward where it enters circle `radius_ft` centered on WP #3A."""
    dx, dy = p_toward[0] - p_start[0], p_toward[1] - p_start[1]
    L = math.hypot(dx, dy)
    if L < 1e-6:
        return None
    ux, uy = dx / L, dy / L
    fx, fy = p_start[0] - G.WP3A[0], p_start[1] - G.WP3A[1]
    b_coef = 2.0 * (fx * ux + fy * uy)
    c_coef = fx * fx + fy * fy - radius_ft ** 2
    disc = b_coef * b_coef - 4.0 * c_coef
    if disc < 0.0:
        return None
    s_hit = (-b_coef - math.sqrt(disc)) / 2.0
    if s_hit <= 0.0:
        return None
    return (p_start[0] + s_hit * ux, p_start[1] + s_hit * uy)


def _emit_cantilever_fan_beams(
    tb: TraceBuilder,
    bays: list[tuple[tuple[float, float], tuple[float, float]]],
    inner_spans: list[tuple[tuple[float, float], tuple[float, float]]],
    *,
    width_ft: float,
    thick_in: float,
    slug_prefix: str,
    note_prefix: str,
    clip_bay4_to_se: bool = True,
) -> None:
    """Emit all 19 parallel cantilevered Bay 1–4 ribs anchored to outer north wall and inner chord/wall."""
    idx = 0
    for bay_idx, (ang_deg, s_list) in enumerate(_PARALLEL_BAY_SPECS):
        o0, o1 = bays[bay_idx]
        i0, i1 = inner_spans[bay_idx]
        clip_se = (i1, G.PT_E) if (clip_bay4_to_se and bay_idx == 3 and i1 != G.PT_E) else None
        for s in s_list:
            pi, po = _parallel_bay_segment(o0, o1, i0, i1, ang_deg, s, clip_se=clip_se)
            idx += 1
            tb.wall_poly(
                f"{slug_prefix}-{idx:02d}",
                thick_wall_poly(pi, po, width_ft),
                f"{note_prefix} Bay {bay_idx + 1} #{idx}",
                mat=MAT_CONC,
                kind="structural_member",
                thick_in=thick_in,
            )


def _add_fan_concrete_framing(tb: TraceBuilder, level: int) -> None:
    """Emit Level 2 or Level 3 girders, fulcrum cantilever beams, parallel T-beams, and well framing."""
    fg = _fan_ring_geometry()
    bays = fg["bays"]
    l1_bays = fg["l1_bays"]
    p_c13, p_c14, p_c15 = fg["c13"], fg["c14"], fg["c15"]
    p_c16, p_c17, p_c18, p_c19, p_c20 = fg["c16"], fg["c17"], fg["c18"], fg["c19"], fg["c20"]
    w_pts = fg["w_pts"]

    # 1. Outer north perimeter spandrel edge beams + West & SE flank edge beams
    for b_idx, (p0, p1) in enumerate(bays, start=1):
        tb.wall_poly(
            f"edge-girder-b{b_idx}",
            thick_wall_poly(p0, p1, 0.85, offset_ratio=-0.5),
            f"Level {level} North Perimeter Edge Spandrel Bay #{b_idx}",
            mat=MAT_CONC,
            kind="structural_member",
            thick_in=10.2,
        )
    tb.wall_poly("edge-girder-w", thick_wall_poly(G.PT_A, G.PT_A_INNER_JUNC, 0.85, offset_ratio=-0.5), f"Level {level} West Edge Girder", mat=MAT_CONC, kind="structural_member", thick_in=10.2)
    tb.wall_poly("edge-girder-e", thick_wall_poly(G.PT_LOUNGE_JUNC, G.PT_E, 0.85, offset_ratio=-0.5), f"Level {level} East Diagonal Edge Girder", mat=MAT_CONC, kind="structural_member", thick_in=10.2)

    # 2. Outer cantilever fulcrum girders (G2.5-G2.8 / G3.5-G3.8) centered on L1 wall line / C-9..C-12
    for b_idx, (q0, q1) in enumerate(l1_bays, start=1):
        tb.wall_poly(
            f"fulcrum-g{level}-{4 + b_idx}",
            thick_wall_poly(q0, q1, 1.25, offset_ratio=0.0),
            f"Level {level} Cantilever Fulcrum Girder G{level}.{4 + b_idx} (inset ~5'-8\" over L1 wall)",
            mat=MAT_CONC,
            kind="structural_member",
            thick_in=15.0,
        )
        if level == 2:
            mc = _midpt(q0, q1)
            tb.add(f"col-c{8 + b_idx}", "column_round", circle_poly(mc[0], mc[1], 0.72, n=14), closed=True, thickness_in=16.0, fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STR-COL", notes=f"Level 2 Mid-Bay Column C-{8 + b_idx}")

    # 3. Middle 3'-0" primary monolithic girders (G2.1-G2.4 / G3.1-G3.4), saddles & Ray A girder
    for slug, g0, g1, w_ft, th_in, note in [
        ("g-mid-1", p_c13, p_c14, 2.4, 36.0, f"Level {level} 3'-0\" Monolithic Girder G{level}.1"),
        ("g-mid-saddle-b", p_c14, p_c15, 2.0, 24.0, f"Level {level} Paired-Col H-B Transfer Saddle"),
        ("g-mid-2", p_c15, p_c16, 2.4, 36.0, f"Level {level} 3'-0\" Monolithic Girder G{level}.2"),
        ("g-mid-saddle-c", p_c16, p_c17, 2.0, 24.0, f"Level {level} Paired-Col H-C Transfer Saddle"),
        ("g-mid-3", p_c17, p_c18, 2.4, 36.0, f"Level {level} 3'-0\" Monolithic Girder G{level}.3"),
        ("g-mid-saddle-d", p_c18, p_c19, 2.0, 24.0, f"Level {level} Paired-Col H-D Transfer Saddle"),
        ("g-mid-4", p_c19, p_c20, 2.4, 36.0, f"Level {level} 3'-0\" Monolithic Girder G{level}.4"),
        ("g-ray-a-out", G.PT_A, p_c13, 1.4, 17.0, f"Level {level} Girder G{level}.9 along Ray A (Outer)"),
        ("g-ray-a-in", p_c13, w_pts[0], 1.4, 17.0, f"Level {level} Girder G{level}.9 along Ray A (Inner)"),
    ]:
        tb.wall_poly(slug, thick_wall_poly(g0, g1, w_ft), note, mat=MAT_CONC, kind="structural_member", thick_in=th_in)
    tb.add("col-c20", "column_round", circle_poly(p_c20[0], p_c20[1], 0.75, n=14), closed=True, thickness_in=18.0, fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STR-COL", notes=f"Level {level} Column C-20 @ SE Wall")

    # 4. Six H-Column flange radial beams (BM x.6, x.7, x.13, x.14, x.21, x.22)
    hps_l2 = get_h_pier_polygons_ft(level=2)
    for idx, ((pl, pr), hp) in enumerate(zip([(p_c14, p_c15), (p_c16, p_c17), (p_c18, p_c19)], hps_l2), start=1):
        l_out = _midpt(hp[0], hp[1])
        r_out = _midpt(hp[4], hp[5])
        tb.wall_poly(f"bm-hcol-{idx}l", thick_wall_poly(pl, l_out, 0.95), f"Level {level} H-Col #{idx} Left Flange Beam", mat=MAT_CONC, kind="structural_member", thick_in=12.0)
        tb.wall_poly(f"bm-hcol-{idx}r", thick_wall_poly(pr, r_out, 0.95), f"Level {level} H-Col #{idx} Right Flange Beam", mat=MAT_CONC, kind="structural_member", thick_in=12.0)

    # 5. Outer bay parallel cantilevered T-beams (running across fulcrum girder to perimeter)
    _emit_cantilever_fan_beams(
        tb,
        bays,
        [(p_c13, p_c14), (p_c15, p_c16), (p_c17, p_c18), (p_c19, p_c20)],
        width_ft=0.80,
        thick_in=10.0,
        slug_prefix="bm-outer",
        note_prefix=f"Level {level} Cantilevered T-Beam",
    )

    # 6. Level-specific inner reading-well framing (L2 polygonal deck vs L3 open well + curved mezzanine)
    if level == 2:
        for idx in range(len(w_pts) - 1):
            tb.wall_poly(f"g-well-{idx + 1}", thick_wall_poly(w_pts[idx], w_pts[idx + 1], 1.2), f"Level 2 Inner Well Polygonal Girder #{idx + 1}", mat=MAT_CONC, kind="structural_member", thick_in=14.0)
        for slug, a, b in [
            ("bm-rad-b2", p_c15, w_pts[1]),
            ("bm-rad-c1", p_c16, w_pts[2]),
            ("bm-rad-c2", p_c17, w_pts[2]),
            ("bm-rad-d1", p_c18, w_pts[3]),
            ("bm-rad-d2", p_c19, w_pts[3]),
        ]:
            tb.wall_poly(slug, thick_wall_poly(a, b, 0.80), f"Level 2 Inner Fan Radial Beam {slug}", mat=MAT_CONC, kind="structural_member", thick_in=9.6)
        mid_idx = 0
        for bay_idx, o0, o1, i0, i1, s_sub in [
            (1, p_c15, p_c16, w_pts[1], w_pts[2], (15.6, 23.4, 31.2)),
            (2, p_c17, p_c18, w_pts[2], w_pts[3], (9.5, 16.6, 23.7)),
        ]:
            ang_deg = _PARALLEL_BAY_SPECS[bay_idx][0]
            b_o0, b_o1 = bays[bay_idx]
            for s in s_sub:
                p_mid, _ = _parallel_bay_segment(b_o0, b_o1, o0, o1, ang_deg, s)
                rad = math.radians(ang_deg)
                p_in = _line_intersect_2d(p_mid, (p_mid[0] - math.cos(rad), p_mid[1] - math.sin(rad)), i0, i1)
                mid_idx += 1
                tb.wall_poly(f"bm-mid-{mid_idx:02d}", thick_wall_poly(p_mid, p_in, 0.78), f"Level 2 Inner Parallel Fan Beam #{mid_idx}", mat=MAT_CONC, kind="structural_member", thick_in=9.4)
        tb.add("l2-well-edge-arc", "construction_arc", _pts_r(arc_pts(G.WP3A, 22.0, 18.0, 162.0, steps=36)), ingetrazo_layer="L-WELL-ARC", notes="Level 2 Reading Well Curved Opening Edge R=22'-0\"")
        _add_inner_well_piers(tb, note_prefix="Level 2 ")
    else:
        tb.add("l3-mezz-drop-arc", "construction_arc", _pts_r(arc_pts(G.WP3A, 46.2, 22.0, 152.0, steps=40)), ingetrazo_layer="L-STR-BEAM", notes="Level 3 Mezzanine Cantilever Drop Beam Curve R=46'-2\"")
        tb.add("well-edge-beam", "construction_arc", _pts_r(arc_pts(G.WP3A, G.R_WELL_L2_WALL, 22.0, 152.0, steps=40)), ingetrazo_layer="L-WELL-ARC", notes="Level 3 12\" Concrete Mezzanine Cantilever Edge R=31'-10\"")
        tb.add("l3-inner-well-ring", "construction_arc", _pts_r(arc_pts(G.WP3A, 21.33, 22.0, 152.0, steps=40)), ingetrazo_layer="L-WELL-ARC", notes="Level 3 Inner Reading Well Curved Beam Ring BM 3.55–3.59")
        rib_idx = 0
        for a, b_tgt in [(p_c15, w_pts[1]), (p_c16, w_pts[2]), (p_c17, w_pts[2]), (p_c18, w_pts[3])]:
            b_hit = _clip_segment_to_well_circle(a, b_tgt, 46.2)
            if b_hit is not None:
                rib_idx += 1
                tb.wall_poly(f"bm-mezz-rib-{rib_idx:02d}", thick_wall_poly(a, b_hit, 0.72), f"Level 3 Mezzanine Radial Cantilever Rib #{rib_idx}", mat=MAT_CONC, kind="structural_member", thick_in=8.6)
        for bay_idx, o0, o1, s_sub in [
            (1, p_c15, p_c16, (15.6, 23.4, 31.2)),
            (2, p_c17, p_c18, (9.5, 16.6, 23.7, 30.8)),
        ]:
            ang_deg = _PARALLEL_BAY_SPECS[bay_idx][0]
            b_o0, b_o1 = bays[bay_idx]
            rad = math.radians(ang_deg)
            for s in s_sub:
                p_mid, _ = _parallel_bay_segment(b_o0, b_o1, o0, o1, ang_deg, s)
                b_hit = _clip_segment_to_well_circle(p_mid, (p_mid[0] - math.cos(rad), p_mid[1] - math.sin(rad)), 46.2)
                if b_hit is not None:
                    rib_idx += 1
                    tb.wall_poly(f"bm-mezz-rib-{rib_idx:02d}", thick_wall_poly(p_mid, b_hit, 0.72), f"Level 3 Mezzanine Parallel Cantilever Rib #{rib_idx}", mat=MAT_CONC, kind="structural_member", thick_in=8.6)


def build_07_a7(record: dict[str, Any]) -> None:
    """Calibrate and trace Architectural Roof Plan 07-a7."""
    for det in record["details"]:
        if det["detail_id"] == "PLAN/A7":
            det["bbox_px"] = [182, 116, 862, 635]
            det["origin_px"] = [622.6, 419.4]
            det["px_per_ft_x"] = 3.374
            det["px_per_ft_y"] = 3.370
            det["rot_deg"] = 0.0
            det["status"] = "traced"
    _reconcile_measured_facts(record, "PLAN/A7", 3.374, 3.370)

    tb = TraceBuilder("a7", "PLAN/A7")
    _add_shared_rays_and_wps(tb, xmin=-135.0, ymin=-65.0, xmax=110.0, ymax=100.0, include_all_wps=True)
    tb.add("sec-aa", "section_cut", _pts_r([(-14.0, 98.0), (-14.0, -64.0)]), ingetrazo_layer="L-ANNO-SEC", notes="Section Cut A-A (Roof)", label="A-A")
    tb.add("sec-bb", "section_cut", _pts_r([(-134.0, -24.5), (67.0, -24.5)]), ingetrazo_layer="L-ANNO-SEC", notes="Section Cut B-B (Roof)", label="B-B")

    # Roof H-Column parapet U-channels & 5" brick veneer wraps
    for idx, poly in enumerate(get_h_pier_polygons_ft(level=4), start=1):
        tb.wall_poly(f"h-col-{idx}", poly, f"Roof Parapet H-Column U-Channel #{idx}", mat=MAT_CONC, kind="h_column", thick_in=8.0)
    for idx, bpoly in enumerate(get_h_pier_brick_veneer_polygons_ft(), start=1):
        tb.wall_poly(f"h-col-brick-{idx}", bpoly, f"Roof H-Column #{idx} 5\" Brick Veneer Wrap", mat=MAT_BRICK, kind="structural_wall", thick_in=5.0)

    # Full Roof Parapet Perimeter (North faceted bays + South/West/East stepped envelope)
    for b_idx, (p0, p1) in enumerate(get_faceted_curtain_bays_ft(), start=1):
        tb.wall_poly(f"north-parapet-{b_idx}", thick_wall_poly(p0, p1, 1.05, offset_ratio=-0.10), f"North Roof Parapet Bay #{b_idx}", mat=MAT_BRICK, thick_in=12.5)

    V = VERTICAL_STACK
    perim_segs = [
        ("parapet-w-ret", G.PT_A, G.PT_A_INNER_JUNC),
        ("parapet-w-g6", G.PT_A_INNER_JUNC, (V["x_west_wing"] - 1.0, 0.0)),
        ("parapet-w-west", (V["x_west_wing"], 0.0), (V["x_west_wing"], V["y_grid3_wall"])),
        ("parapet-w-g3", (V["x_west_wing"], V["y_grid3_wall"]), (V["x_south_step"], V["y_grid3_wall"])),
        ("parapet-s-step", (V["x_south_step"], V["y_grid3_wall"]), (V["x_south_step"], V["y_grid2_wall"])),
        ("parapet-s-g2", (V["x_south_step"], V["y_grid2_wall"]), (17.5, V["y_grid2_wall"])),
        ("parapet-aud-sw", (17.5, V["y_grid2_wall"]), (19.17, V["y_grid1_wall"])),
        ("parapet-aud-g1", (19.17, V["y_grid1_wall"]), (V["x_aud_e"], V["y_grid1_wall"])),
        ("parapet-aud-e", (V["x_aud_e"], V["y_grid1_wall"]), (V["x_aud_e"], V["y_grid5_wall"])),
        ("parapet-e-g5", (V["x_aud_e"], V["y_grid5_wall"]), (V["x_lounge_e"], V["y_grid5_wall"])),
        ("parapet-lounge-e", (V["x_lounge_e"], V["y_grid5_wall"]), G.PT_LOUNGE_JUNC),
        ("parapet-se-diag", G.PT_LOUNGE_JUNC, G.PT_E),
    ]
    for slug, p0, p1 in perim_segs:
        tb.wall_poly(slug, thick_wall_poly(p0, p1, 1.0), f"Roof Parapet {slug}", mat=MAT_BRICK, thick_in=12.0)

    # Curved North Daylight Scoop Monitor & Radial Glazing Mullions along exact roof curb radii
    for r_ft, name in ((G.R_SCOOP_COPPER_IN, "scoop-copper-in"), (G.R_SCOOP_RIDGE, "scoop-ridge"), (G.R_SCOOP_CURB_TOE, "scoop-curb-toe")):
        tb.add(name, "construction_arc", _pts_r(arc_pts(G.WP3A, r_ft, 18.0, 162.0, steps=36)), ingetrazo_layer="L-WELL-ARC", notes=f"Daylight Scoop Roof Curb R={r_ft:.2f}'")
    for m_i in range(13):
        ang = 18.0 + (162.0 - 18.0) * (m_i / 12.0)
        q0 = polar_pt(G.WP3A, G.R_SCOOP_RIDGE, ang)
        q1 = polar_pt(G.WP3A, G.R_SCOOP_CURB_TOE, ang)
        tb.add(f"scoop-mullion-{m_i+1:02d}", "curtain_glazing", _pts_r([q0, q1]), fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-GLAZ", notes="Daylight Scoop Skylight Glazing Mullion")

    # 14 Conical Dome Skylights & 7 Roof Mechanical Openings (scan-verified)
    for s_i, (cx, cy) in enumerate(SCAN_CONICAL_SKYLIGHTS_FT, start=1):
        tb.add(f"skylight-{s_i:02d}", "window_opening", circle_poly(cx, cy, 2.0, n=16), closed=True, thickness_in=4.0, fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-GLAZ", notes=f"Conical Dome Skylight #{s_i}")
    for f_i, (fx, fy, rad) in enumerate(SCAN_ROOF_OPENINGS_FT, start=1):
        tb.add(f"exhaust-fan-{f_i}", "structural_member", circle_poly(fx, fy, rad, n=14), closed=True, thickness_in=4.0, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-MECH", notes=f"Roof Mechanical Opening Curb #{f_i}")

    # Roof drainage valleys to scuppers & South Mechanical Vault penthouse parapet
    for ray_k, wp_out in (("b", G.WP5), ("c", G.WP6), ("d", G.WP8)):
        r_start = polar_pt(G.WP3A, G.R_SCOOP_OUTER, G.RAY_B_DEG if ray_k == "b" else (G.RAY_C_DEG if ray_k == "c" else G.RAY_D_DEG))
        tb.add(f"drain-valley-{ray_k}", "datum_line", _pts_r([r_start, wp_out]), ingetrazo_layer="L-ANNO-REF", notes=f"Fan Roof Drainage Valley to H-Col {ray_k.upper()} Scupper")
    tb.wall_poly("vault-roof-parapet", [[12.8, V["y_grid5_wall"]], [62.4, V["y_grid5_wall"]], [62.4, -20.5], [12.8, -20.5]], "South Vault / Workroom Higher Roof Step", mat=MAT_CONC, kind="structural_wall", thick_in=10.0)

    record["primitives"] = tb.items


def build_33_s2(record: dict[str, Any]) -> None:
    """Calibrate and trace Level 1 Framing & Foundation Plan 33-s2."""
    for det in record["details"]:
        if det["detail_id"] == "PLAN/S2":
            det["origin_px"] = [619.7, 417.5]
            det["px_per_ft_x"] = 3.372
            det["px_per_ft_y"] = 3.388
            det["rot_deg"] = 0.14
            det["status"] = "traced"
    _reconcile_measured_facts(record, "PLAN/S2", 3.372, 3.388)

    tb = TraceBuilder("s2", "PLAN/S2")
    _add_shared_rays_and_wps(tb, xmin=-135.0, ymin=-65.0, xmax=108.0, ymax=105.0, include_all_wps=True)
    _add_grid_lines(tb, -135.0, 68.0, [("6", 0.0), ("4", -21.5), ("3", -30.5)])

    # Level 1 H-Pier U-channels & stepped north concrete retaining perimeter
    for idx, poly in enumerate(get_h_pier_polygons_ft(level=1), start=1):
        tb.wall_poly(f"h-col-l1-{idx}", poly, f"Level 1 Concrete H-Pier Footing U-Channel #{idx}", mat=MAT_CONC, kind="h_column", thick_in=14.0)

    fg = _fan_ring_geometry()
    bays = fg["bays"]
    l1_bays, l1_pockets = _l1_north_bay_segments()
    for idx, (q0, q1) in enumerate(l1_bays, start=1):
        tb.wall_poly(f"l1-north-seg-{idx}", thick_wall_poly(q0, q1, 1.1, offset_ratio=-0.5), f"Level 1 North Retaining Grade Wall Bay #{idx}", mat=MAT_CONC, thick_in=13.0)
    for idx, (pk0, pk1) in enumerate(l1_pockets, start=1):
        tb.wall_poly(f"l1-north-pocket-{idx}", thick_wall_poly(pk0, pk1, 1.0, offset_ratio=-0.5), f"Level 1 H-Column #{idx} Pocket Footing Wall", mat=MAT_CONC, thick_in=12.0)

    # 19 North cantilever counterfort foundation ribs supporting the ~5'-8" overhang above L1 wall
    _emit_cantilever_fan_beams(
        tb,
        bays,
        l1_bays,
        width_ft=0.90,
        thick_in=11.0,
        slug_prefix="cant-rib",
        note_prefix="Level 1 North Cantilever Counterfort Rib",
    )

    pent = get_l1_inner_pentagon_ft()
    for idx in range(len(pent) - 1):
        tb.wall_poly(f"l1-pent-{idx+1}", thick_wall_poly(pent[idx], pent[idx + 1], 1.1), f"Level 1 Pentagonal Core Retaining Wall #{idx+1}", mat=MAT_CONC, thick_in=13.0)
    tb.wall_poly("l1-pent-close", thick_wall_poly(pent[-1], (10.8, 0.5), 1.1), "Pentagonal Core SE Wall to Grid 6", mat=MAT_CONC, thick_in=13.0)
    tb.wall_poly("l1-pent-south", thick_wall_poly((10.8, 0.5), pent[0], 1.1), "Pentagonal Core South Wall along Grid 6", mat=MAT_CONC, thick_in=13.0)

    V = VERTICAL_STACK
    st = V["stair14"]
    _add_elevator_shaft(tb, "l1-elev", mat=MAT_CONC)
    tb.part_seg("l1-west-stair-ret", (V["x_elev_e"], 12.1), (V["x_elev_e"], st["y_s"]), 1.0, "Level 1 West Retaining Wall", mat=MAT_CONC)
    tb.part_seg("l1-core-s", (V["x_elev_e"], st["y_s"]), (st["x_e"], st["y_s"]), 1.15, "Level 1 Stair #4 South Retaining Wall", mat=MAT_CONC)
    tb.part_seg("l1-core-e", (st["x_e"], st["y_s"]), (st["x_e"], 9.5), 1.1, "Level 1 Stair #4 East Wall", mat=MAT_CONC)
    tb.part_seg("l1-se-diag", (33.28, 19.92), (88.5, 68.5), 1.2, "Level 1 SE Diagonal Retaining Wall", mat=MAT_CONC)
    _add_inner_well_piers(tb, note_prefix="Foundation ")
    _add_switchback_stairs(tb, stair_mat=MAT_CONC, include_walls=True, include_flights=False, note_prefix="Foundation ")

    # Foundation column piers & 3 concentric polygonal belled-caisson bands + grade beams
    for cname, pt in G.WELL_COLS_FT.items():
        tb.add(f"col-{cname.lower()}", "column_round", circle_poly(pt[0], pt[1], 0.78, n=16), closed=True, thickness_in=18.0, fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STR-COL", notes=f"Foundation Well Pier {cname}")
    for cname, pt in G.PAIRED_COLS_FT.items():
        tb.add(f"col-{cname.lower()}", "column_round", circle_poly(pt[0], pt[1], 0.75, n=16), closed=True, thickness_in=18.0, fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STR-COL", notes=f"Foundation Paired Caisson {cname}")

    mid_nodes = [fg["c13"], _midpt(fg["c14"], fg["c15"]), _midpt(fg["c16"], fg["c17"]), _midpt(fg["c18"], fg["c19"]), fg["c20"]]
    l1_nodes = [l1_bays[0][0], _midpt(l1_bays[0][1], l1_bays[1][0]), _midpt(l1_bays[1][1], l1_bays[2][0]), _midpt(l1_bays[2][1], l1_bays[3][0]), l1_bays[3][1]]
    in_nodes = fg["w_pts"]

    for band_name, frac, base_a, base_b, spans_counts in [
        ("outer", 0.58, mid_nodes, l1_nodes, [(0, 4), (1, 5), (2, 6), (3, 5)]),
        ("mid", 0.0, mid_nodes, l1_nodes, [(0, 4), (1, 5), (2, 5), (3, 4)]),
        ("inner", 0.58, in_nodes, mid_nodes, [(1, 3), (2, 3)]),
    ]:
        r_pts = [_lerp_pt(base_a[i], base_b[i], frac) for i in range(5)]
        for sp_idx, cnt in spans_counts:
            p_a, p_b = r_pts[sp_idx], r_pts[sp_idx + 1]
            tb.wall_poly(f"caisson-gb-{band_name}-{sp_idx + 1}", thick_wall_poly(p_a, p_b, 0.65), f"Foundation Grade Beam Band ({band_name}) Bay #{sp_idx + 1}", mat=MAT_CONC, kind="structural_member", thick_in=8.0)
            for k in range(cnt + 1):
                cpt = _lerp_pt(p_a, p_b, k / float(cnt))
                tb.add(f"caisson-{band_name}-b{sp_idx + 1}-{k}", "column_round", circle_poly(cpt[0], cpt[1], 0.85, n=12), closed=True, thickness_in=18.0, fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STR-COL", notes=f"Belled Caisson ({band_name}) Bay #{sp_idx + 1}-{k}")

    # Dashed "LINE OF BLDG ABOVE" reference envelope
    tb.add("l1-bldg-above", "datum_line", _pts_r(get_level3_envelope_ft()), closed=True, ingetrazo_layer="L-ANNO-REF", notes="Line of Building Above (Level 3 Overhang Reference)")

    record["primitives"] = tb.items


def build_34_s3(record: dict[str, Any]) -> None:
    """Calibrate and trace Level 2 Framing & Foundation Plan 34-s3."""
    for det in record["details"]:
        if det["detail_id"] == "PLAN/S3":
            det["origin_px"] = [617.7, 417.0]
            det["px_per_ft_x"] = 3.368
            det["px_per_ft_y"] = 3.384
            det["rot_deg"] = 0.36
            det["status"] = "traced"
    _reconcile_measured_facts(record, "PLAN/S3", 3.368, 3.384)

    tb = TraceBuilder("s3", "PLAN/S3")
    _add_shared_rays_and_wps(tb, xmin=-135.0, ymin=-65.0, xmax=108.0, ymax=105.0, include_all_wps=True)
    _add_grid_lines(tb, -135.0, 68.0, [("6", 0.0), ("4", -21.5), ("3", -30.5)])

    for idx, poly in enumerate(get_h_pier_polygons_ft(level=2), start=1):
        tb.wall_poly(f"h-col-l2-{idx}", poly, f"Level 2 Concrete H-Column Pier #{idx}", mat=MAT_CONC, kind="h_column", thick_in=14.0)

    _add_fan_concrete_framing(tb, level=2)

    V = VERTICAL_STACK
    st = V["stair14"]
    _add_elevator_shaft(tb, "l2-elev", mat=MAT_CONC)
    tb.wall_poly("l2-west-ret", thick_wall_poly((V["x_west_wing"], 0.0), (V["x_west_wing"], V["y_grid3_wall"]), 1.1, offset_ratio=-0.45), "Level 2 West Wing West Retaining Wall", mat=MAT_CONC, thick_in=13.0)
    tb.wall_poly("l2-west-g3", thick_wall_poly((V["x_west_wing"], V["y_grid3_wall"]), (V["x_elev_e"], V["y_grid3_wall"]), 1.1, offset_ratio=-0.45), "Level 2 Grid 3 Receiving Retaining Wall", mat=MAT_CONC, thick_in=13.0)
    tb.wall_poly("l2-mech-g4", thick_wall_poly((V["x_elev_e"], V["y_grid4_wall"]), (V["x_aud_e"], V["y_grid4_wall"]), 1.15), "Level 2 Grid 4 South Mechanical Retaining Wall", mat=MAT_CONC, thick_in=14.0)
    tb.wall_poly("l2-stair1-w", thick_wall_poly((st["x_w"], st["y_n"]), (st["x_w"], st["y_s"]), 0.75), "Stair #1 West Concrete Wall", mat=MAT_CONC, thick_in=9.0)
    tb.wall_poly("l2-stair1-e", thick_wall_poly((st["x_e"], st["y_n"]), (st["x_e"], st["y_s"]), 0.75), "Stair #1 East Concrete Wall", mat=MAT_CONC, thick_in=9.0)
    _add_switchback_stairs(tb, stair_mat=MAT_CONC, include_walls=True, include_flights=False, note_prefix="Level 2 Framing: ")

    for cname, pt in G.WELL_COLS_FT.items():
        tb.add(f"col-{cname.lower()}", "column_round", circle_poly(pt[0], pt[1], 0.75, n=16), closed=True, thickness_in=18.0, fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STR-COL", notes=f"Level 2 Well Column {cname}")
    for cname, pt in G.PAIRED_COLS_FT.items():
        tb.add(f"col-{cname.lower()}", "column_round", circle_poly(pt[0], pt[1], 0.75, n=16), closed=True, thickness_in=18.0, fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STR-COL", notes=f"Level 2 Paired Column {cname}")
    _add_l2_inner_cols(tb)

    tb.add("l2-bldg-above", "datum_line", _pts_r(get_level3_envelope_ft()), closed=True, ingetrazo_layer="L-ANNO-REF", notes="Line of Building Above (South Lobby & Auditorium)")

    record["primitives"] = tb.items


def build_35_s4(record: dict[str, Any]) -> None:
    """Calibrate and trace Level 3 Framing & Foundation Plan 35-s4."""
    for det in record["details"]:
        if det["detail_id"] == "PLAN/S4":
            det["origin_px"] = [617.8, 417.3]
            det["px_per_ft_x"] = 3.369
            det["px_per_ft_y"] = 3.390
            det["rot_deg"] = 0.31
            det["status"] = "traced"
    _reconcile_measured_facts(record, "PLAN/S4", 3.369, 3.390)

    tb = TraceBuilder("s4", "PLAN/S4")
    _add_shared_rays_and_wps(tb, xmin=-135.0, ymin=-65.0, xmax=108.0, ymax=105.0, include_all_wps=True)
    _add_grid_lines(tb, -135.0, 68.0, [("6", 0.0), ("5", -8.833), ("4", -21.5), ("3", -30.5), ("2", -51.667), ("1", -61.0)])

    for idx, poly in enumerate(get_h_pier_polygons_ft(level=3), start=1):
        tb.wall_poly(f"h-col-{idx}", poly, f"Level 3 Concrete H-Column Pier #{idx}", mat=MAT_CONC, kind="h_column", thick_in=14.0)

    _add_fan_concrete_framing(tb, level=3)

    # South Wing perimeter grade beams & concrete joists
    V = VERTICAL_STACK
    _add_elevator_shaft(tb, "l3-elev", mat=MAT_CONC)
    grade_segs = [
        ("gbeam-w-g6", (V["x_elev_e"], 0.0), (V["x_west_wing"], 0.0)),
        ("gbeam-w-west", (V["x_west_wing"], 0.0), (V["x_west_wing"], V["y_grid3_wall"])),
        ("gbeam-w-g3", (V["x_west_wing"], V["y_grid3_wall"]), (V["x_south_step"], V["y_grid3_wall"])),
        ("gbeam-s-step", (V["x_south_step"], V["y_grid3_wall"]), (V["x_south_step"], V["y_grid2_wall"])),
        ("gbeam-s-g2", (V["x_south_step"], V["y_grid2_wall"]), (17.5, V["y_grid2_wall"])),
        ("gbeam-aud-g1", (19.17, V["y_grid1_wall"]), (V["x_aud_e"], V["y_grid1_wall"])),
        ("gbeam-aud-e", (V["x_aud_e"], V["y_grid1_wall"]), (V["x_aud_e"], V["y_grid5_wall"])),
        ("gbeam-g5-step", (V["x_aud_e"], V["y_grid5_wall"]), (V["x_lounge_e"], V["y_grid5_wall"])),
        ("gbeam-lounge-e", (V["x_lounge_e"], V["y_grid5_wall"]), G.PT_LOUNGE_JUNC),
        ("gbeam-g4", (V["x_elev_e"], V["y_grid4_wall"]), (V["x_aud_e"], V["y_grid4_wall"])),
    ]
    for slug, g0, g1 in grade_segs:
        tb.wall_poly(slug, thick_wall_poly(g0, g1, 1.0), f"Level 3 Grade / Perimeter Beam {slug}", mat=MAT_CONC, kind="structural_member", thick_in=12.0)

    # West Wing & South Wing concrete beams north of Grid 4 + South/Auditorium crawl-space caissons (scan-verified)
    for jx in (-121.0, -113.0, -105.0, -97.0, -89.0):
        tb.wall_poly(f"joist-w-{abs(int(jx))}", thick_wall_poly((jx, 0.0), (jx, V["y_grid3_wall"]), 0.65), "Level 3 West Wing Concrete Beam (8'-0\" O.C.)", mat=MAT_CONC, kind="structural_member", thick_in=8.0)

    for jx in (-73.0, -64.5, -56.0, -47.5, -39.5, -32.0, -25.5):
        top_pt = _line_intersect_2d((jx, -21.8), (jx, 30.0), G.PT_A, G.WELL_COLS_FT["Well_W_South"])
        tb.wall_poly(f"joist-s-w-{abs(int(jx * 10))}", thick_wall_poly((jx, V["y_grid4_wall"]), top_pt, 0.65), "Level 3 South Lobby Concrete Beam (North of Grid 4)", mat=MAT_CONC, kind="structural_member", thick_in=8.0)

    for jx, yt in ((-19.0, 8.0), (-12.0, 12.0), (-5.0, 14.0), (2.0, 14.0), (9.0, 12.0)):
        tb.wall_poly(f"joist-s-c-{abs(int(jx))}", thick_wall_poly((jx, V["y_grid4_wall"]), (jx, yt), 0.65), "Level 3 Center/Entry Concrete Beam (North of Grid 4)", mat=MAT_CONC, kind="structural_member", thick_in=8.0)

    for jx in (16.5, 24.5, 33.0, 41.5, 50.0, 58.0):
        tb.wall_poly(f"joist-s-e-{int(jx * 10)}", thick_wall_poly((jx, V["y_grid4_wall"]), (jx, V["y_grid5_wall"]), 0.75), "Level 3 East Vault/Lounge Concrete Beam (Grid 4 to Grid 5)", mat=MAT_CONC, kind="structural_member", thick_in=9.0)

    for cname, pt in G.WELL_COLS_FT.items():
        tb.add(f"col-{cname.lower()}", "column_round", circle_poly(pt[0], pt[1], 0.75, n=16), closed=True, thickness_in=18.0, fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STR-COL", notes=f"Level 3 Well Column {cname}")
    for cname, pt in G.PAIRED_COLS_FT.items():
        tb.add(f"col-{cname.lower()}", "column_round", circle_poly(pt[0], pt[1], 0.75, n=16), closed=True, thickness_in=18.0, fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STR-COL", notes=f"Level 3 Paired Column {cname}")

    s4_caissons: list[tuple[float, float]] = [
        *[(float(cx), -36.5) for cx in (-78.0, -68.0, -58.0, -48.0, -38.0, -28.0, -18.0, -8.0, 2.0, 12.0)],
        *[(float(cx), -51.7) for cx in (-78.0, -62.0, -48.0, -38.0, -28.0, -14.0, 0.0, 12.0)],
        *[(float(cx), cy) for cx in (33.0, 44.0, 55.0) for cy in (-36.5, -51.0)],
    ]
    for idx, (cx, cy) in enumerate(s4_caissons, start=1):
        tb.add(f"col-south-{idx:02d}", "column_round", circle_poly(cx, cy, 0.72, n=12), closed=True, thickness_in=17.0, fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STR-COL", notes=f"Level 3 South/Auditorium Caisson Pier #{idx}")

    record["primitives"] = tb.items


def build_36_s5(record: dict[str, Any]) -> None:
    """Calibrate and trace Roof Level Structural Steel Framing Plan 36-s5 and Vault Ceiling Plan."""
    for det in record["details"]:
        if det["detail_id"] == "PLAN/S5":
            det["bbox_px"] = [52, 104, 1066, 695]
            det["origin_px"] = [618.2, 418.2]
            det["px_per_ft_x"] = 3.367
            det["px_per_ft_y"] = 3.388
            det["rot_deg"] = -0.05
            det["status"] = "traced"
        elif det["detail_id"] == "VAULT_CEIL/S5":
            det["bbox_px"] = [848, 438, 1066, 565]
            det["scale_label"] = '1/8" = 1\'-0"'
            det["scale_ratio"] = 96.0
            det["origin_px"] = [791.3, 423.8]
            det["px_per_ft_x"] = 3.375
            det["px_per_ft_y"] = 3.375
            det["scale_source"] = "calibrated"
            det["rot_deg"] = 0.0
            det["status"] = "traced"
    _reconcile_measured_facts(record, "PLAN/S5", 3.367, 3.388)

    tb = TraceBuilder("s5", "PLAN/S5")
    _add_shared_rays_and_wps(tb, xmin=-135.0, ymin=-65.0, xmax=108.0, ymax=105.0, include_all_wps=True)
    _add_grid_lines(tb, -135.0, 68.0, [("6", 0.0), ("4", -21.5), ("2", -51.667), ("1", -61.0)])

    for idx, poly in enumerate(get_h_pier_polygons_ft(level=4), start=1):
        tb.wall_poly(f"h-col-{idx}", poly, f"Roof Parapet H-Column Bearing Pocket #{idx}", mat=MAT_CONC, kind="h_column", thick_in=8.0)

    # Primary 24WF68 radial girders & inner reading-well 24WF68 polygonal ring (100% scan-verified)
    well_nodes = {
        "A": _line_intersect_2d(G.PT_A, G.WELL_COLS_FT["South_W1"], (-21.0, -10.0), (-21.0, 20.0)),
        "B": _ray_wp3a_r(G.RAY_B_DEG, 25.0),
        "C": _ray_wp3a_r(G.RAY_C_DEG, 25.0),
        "D": _ray_wp3a_r(G.RAY_D_DEG, 25.0),
        "E": (24.5, 11.8),
    }
    ray_outer_targets = {
        "A": G.PT_A,
        "B": G.WP5,
        "C": G.WP6,
        "D": G.WP8,
        "E": G.PT_E,
    }
    outer_nodes: dict[str, tuple[float, float]] = {"A": G.PT_A, "E": G.PT_E}
    for key in ("B", "C", "D"):
        wa, wb = well_nodes[key], ray_outer_targets[key]
        dx_r, dy_r = wa[0] - wb[0], wa[1] - wb[1]
        lr = math.hypot(dx_r, dy_r)
        outer_nodes[key] = (wb[0] + 2.5 * dx_r / lr, wb[1] + 2.5 * dy_r / lr)

    for key in ("A", "B", "C", "D", "E"):
        tb.add(f"girder-24wf68-{key.lower()}", "structural_member", thick_wall_poly(well_nodes[key], outer_nodes[key], 0.78), closed=True, thickness_in=9.0, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes=f"Primary Radial 24WF68 Steel Girder on Ray {key}")

    well_ring_pts = [(-19.0, 15.0), well_nodes["B"], well_nodes["C"], well_nodes["D"], well_nodes["E"]]
    for idx in range(len(well_ring_pts) - 1):
        tb.add(f"well-ring-24wf68-{idx+1}", "structural_member", thick_wall_poly(well_ring_pts[idx], well_ring_pts[idx + 1], 0.72), closed=True, thickness_in=8.6, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes="Inner Reading Well 24WF68 Edge Ring")
    tb.add("well-ring-24wf68-conn-a", "structural_member", thick_wall_poly(well_nodes["A"], (-19.0, 15.0), 0.72), closed=True, thickness_in=8.6, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes="Inner Reading Well 24WF68 West Connector")

    # Twin-column 16WF36 steel transfer saddles (Detail D/S16)
    for tag, kl, kr in (("b", "Pair_B_L", "Pair_B_R"), ("c", "Pair_C_L", "Pair_C_R"), ("d", "Pair_D_L", "Pair_D_R")):
        tb.add(f"saddle-16wf36-{tag}", "structural_member", thick_wall_poly(G.PAIRED_COLS_FT[kl], G.PAIRED_COLS_FT[kr], 0.7), closed=True, thickness_in=8.4, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes=f"16WF36 Transfer Saddle on Ray {tag.upper()}")

    # 21WF96 north perimeter eave beams + exact ink-measured bay purlins + 8WF17 cantilevered eave rafters
    bay_pairs = [("A", "B"), ("B", "C"), ("C", "D"), ("D", "E")]
    purlin_offsets = [
        [5.5, 10.2, 19.0, 27.8, 36.6, 45.4],
        [5.4, 10.0, 17.7, 25.7, 33.7, 40.5],
        [5.4, 10.0, 17.7, 25.7, 33.7, 40.5],
        [5.4, 10.0, 18.0, 26.0, 34.0, 42.0, 50.0],
    ]
    for idx, ((k0, k1), bay, offs) in enumerate(zip(bay_pairs, get_faceted_curtain_bays_ft(), purlin_offsets), start=1):
        p0, p1 = bay
        tb.add(f"eave-21wf96-{idx}", "structural_member", thick_wall_poly(p0, p1, 0.72), closed=True, thickness_in=8.6, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes=f"Perimeter 21WF96 Edge Beam Bay #{idx}")
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        bay_len = math.hypot(dx, dy)
        nx, ny = dy / bay_len, -dx / bay_len
        r0_a, r0_b = well_nodes[k0], ray_outer_targets[k0]
        r1_a, r1_b = well_nodes[k1], ray_outer_targets[k1]
        len0_sq = (r0_b[0] - r0_a[0]) ** 2 + (r0_b[1] - r0_a[1]) ** 2
        len1_sq = (r1_b[0] - r1_a[0]) ** 2 + (r1_b[1] - r1_a[1]) ** 2
        eave_in_0: tuple[float, float] | None = None
        eave_in_1: tuple[float, float] | None = None
        for p_i, d_in in enumerate(offs, start=1):
            q0 = (p0[0] + d_in * nx, p0[1] + d_in * ny)
            q1 = (p1[0] + d_in * nx, p1[1] + d_in * ny)
            ix0 = _line_intersect_2d(q0, q1, r0_a, r0_b)
            ix1 = _line_intersect_2d(q0, q1, r1_a, r1_b)
            t0 = ((ix0[0] - r0_a[0]) * (r0_b[0] - r0_a[0]) + (ix0[1] - r0_a[1]) * (r0_b[1] - r0_a[1])) / len0_sq
            t1 = ((ix1[0] - r1_a[0]) * (r1_b[0] - r1_a[0]) + (ix1[1] - r1_a[1]) * (r1_b[1] - r1_a[1])) / len1_sq
            if 0.0 <= t0 <= 1.0 and 0.0 <= t1 <= 1.0:
                tb.add(f"purlin-b{idx}-{p_i}", "structural_member", thick_wall_poly(ix0, ix1, 0.55), closed=True, thickness_in=6.6, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes=f"Fan Roof Steel Purlin Bay #{idx}-{p_i} (@ {d_in:.1f}' inset)")
                if p_i == 1:
                    eave_in_0, eave_in_1 = ix0, ix1
        if eave_in_0 is not None and eave_in_1 is not None:
            n_out = 5 if idx in (1, 2) else 6
            for r_i in range(1, n_out):
                rs = _lerp_pt(eave_in_0, eave_in_1, r_i / float(n_out))
                re = (rs[0] - offs[0] * nx, rs[1] - offs[0] * ny)
                tb.add(f"rafter-8wf17-b{idx}-{r_i}", "structural_member", thick_wall_poly(rs, re, 0.42), closed=True, thickness_in=5.0, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes="Cantilevered 8WF17 North Eave Rafter")

    # Daylight scoop radial 8WF17 rafters & concentric steel curb arcs
    for m_i, ang in enumerate(range(25, 165, 9), start=1):
        ra = polar_pt(G.WP3A, 25.5, float(ang))
        rb = polar_pt(G.WP3A, 42.0, float(ang))
        tb.add(f"scoop-rafter-{m_i:02d}", "structural_member", thick_wall_poly(ra, rb, 0.35), closed=True, thickness_in=4.2, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes=f"Daylight Scoop Radial 8WF17 Rafter #{m_i}")
    for r_ft, r_slug in ((27.5, "inner"), (31.5, "mid"), (42.0, "outer")):
        tb.add(f"scoop-curb-{r_slug}", "construction_arc", _pts_r(arc_pts(G.WP3A, r_ft, 22.0, 155.0, steps=36)), fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes=f"Daylight Scoop Steel Curb Arc R={r_ft:.1f}'")

    # West Wing, South Lobby, Entry & Auditorium steel framing (scan-verified)
    for slug, g0, g1, w_ft, note in [
        ("perim-w-n", (-129.4, 0.0), (-80.8, 0.0), 0.65, "West Wing North Steel Edge Beam"),
        ("perim-w-s", (-129.4, -30.7), (-89.0, -30.7), 0.65, "West Wing South Steel Edge Beam"),
        ("perim-w-w", (-129.4, 0.0), (-129.4, -30.7), 0.65, "West Wing West Steel Edge Beam"),
        ("girder-g4", (-80.8, -22.8), (62.4, -22.8), 0.68, "South Wing Steel Roof Girder G4"),
        ("girder-g2", (-89.0, -51.7), (18.5, -51.7), 0.68, "South Wing Steel Roof Girder G2"),
        ("girder-g1", (19.2, -61.0), (62.4, -61.0), 0.68, "Auditorium South Steel Girder G1"),
        ("girder-entry-n", (-20.8, -10.5), (52.2, -10.5), 0.68, "Entry & East Vault North Steel Girder"),
        ("girder-s-step", (-89.0, -30.7), (-89.0, -51.7), 0.68, "West/South Wing Step Steel Girder"),
        ("girder-aud-e", (62.4, -61.0), (62.4, -10.5), 0.68, "Auditorium East Wall Steel Girder"),
        ("girder-aud-w-s", (18.5, -51.7), (14.5, -22.8), 0.68, "Auditorium West Slanted Girder (South)"),
        ("girder-aud-w-n", (14.5, -22.8), (15.5, 17.5), 0.68, "Lobby/Vault East Slanted Girder (North)"),
    ]:
        tb.add(slug, "structural_member", thick_wall_poly(g0, g1, w_ft), closed=True, thickness_in=round(w_ft * 12, 1), fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes=note)

    for x_w in (-121.2, -113.2, -105.2, -97.2, -89.2):
        tb.add(f"joist-w-{abs(int(x_w))}", "structural_member", thick_wall_poly((x_w, -30.7), (x_w, 0.0), 0.45), closed=True, thickness_in=5.4, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes="West Wing 16WF40 Roof Joist")

    for j_i, x_s in enumerate((-81.0, -72.8, -64.6, -56.4, -48.2, -40.0, -32.8, -27.2), start=1):
        top_pt = _line_intersect_2d((x_s, -51.7), (x_s, 30.0), G.PT_A, well_nodes["A"])
        tb.add(f"joist-s-w{j_i:02d}", "structural_member", thick_wall_poly((x_s, -51.7), top_pt, 0.45), closed=True, thickness_in=5.4, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes="South Lobby N-S Roof Joist")
    for j_i, (x_s, y_top) in enumerate(((-20.8, 15.0), (-13.0, 20.5), (-6.0, 24.5), (1.5, 24.5), (9.2, 23.5)), start=1):
        tb.add(f"joist-s-e{j_i:02d}", "structural_member", thick_wall_poly((x_s, -51.7), (x_s, y_top), 0.45), closed=True, thickness_in=5.4, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes="Entry / Well N-S Roof Joist")

    for x_aud in (25.0, 33.0, 41.0, 49.0, 57.0):
        tb.add(f"aud-21wf68-{int(x_aud)}", "structural_member", thick_wall_poly((x_aud, -61.0), (x_aud, -22.8), 0.68), closed=True, thickness_in=8.2, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes="Auditorium Clear-Span 21WF68 Roof Girder")

    for l_i, x_l in enumerate((21.0, 29.0, 37.0, 45.0), start=1):
        top_pt = _line_intersect_2d((x_l, -10.5), (x_l, 50.0), well_nodes["E"], G.PT_E)
        tb.add(f"joist-lounge-{l_i:02d}", "structural_member", thick_wall_poly((x_l, -10.5), top_pt, 0.45), closed=True, thickness_in=5.4, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes="East Periodical Lounge N-S Roof Joist")

    for f_i, (fx, fy, rad) in enumerate(SCAN_ROOF_OPENINGS_FT, start=1):
        tb.add(f"roof-opening-{f_i}", "structural_member", circle_poly(fx, fy, rad, n=14), closed=True, thickness_in=4.0, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-MECH", notes=f"Roof Mechanical / Hatched Circular Opening Curb #{f_i}")

    for s_i, (cx, cy) in enumerate(SCAN_CONICAL_SKYLIGHTS_FT, start=1):
        tb.add(f"skylight-{s_i:02d}", "window_opening", circle_poly(cx, cy, 2.0, n=14), closed=True, thickness_in=4.0, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes=f"Conical Skylight Steel Curb #{s_i}")

    for cname, pt in {**G.WELL_COLS_FT, **G.PAIRED_COLS_FT}.items():
        tb.add(f"col-{cname.lower()}", "column_round", circle_poly(pt[0], pt[1], 0.72, n=14), closed=True, thickness_in=17.0, fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STR-COL", notes=f"Roof Bearing Column {cname}")

    # Vault Ceiling Framing Plan VAULT_CEIL/S5 (1/8" = 1'-0", anchored to Rare Book Vault datum)
    tbv = TraceBuilder("s5-vault", "VAULT_CEIL/S5")
    yv_n = G.GRID_Y["5"]
    yv_s = -20.5
    xv_w = 27.5
    xv_stair = 54.0
    xv_e = G.X_AUD_E
    for vslug, p0, p1, thick_ft, vnote in [
        ("wall-n", (xv_w, yv_n), (xv_e, yv_n), 0.9, "Rare Book Vault & Stair North Concrete Bearing Wall"),
        ("wall-s", (xv_w, yv_s), (xv_e, yv_s), 0.85, "Rare Book Vault & Workroom South Concrete Wall"),
        ("wall-w", (30.5, yv_n), (30.5, yv_s), 0.8, "Vault West Dividing Concrete Wall"),
        ("stair-w", (xv_stair, yv_n), (xv_stair, yv_s), 0.8, "East Stair Enclosure West Wall"),
        ("wall-e", (xv_e, yv_n), (xv_e, -22.5), 0.9, "East Perimeter Concrete Bearing Wall"),
        ("stair-land-n", (48.0, -17.5), (xv_e, -17.5), 0.6, "Vault Ceiling Stair Return Beam"),
    ]:
        tbv.wall_poly(vslug, thick_wall_poly(p0, p1, thick_ft), vnote, mat=MAT_CONC, thick_in=round(thick_ft * 12, 1))
    tbv.add("slab-zone", "datum_line", _pts_r([(30.5, yv_n), (xv_stair, yv_n), (xv_stair, yv_s), (30.5, yv_s)]), closed=True, fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STR-SLAB", notes="15\" Conc. Ceiling Over Vault / 6.5\" Slab @ EL. 139'-3\"")

    record["primitives"] = tb.items + tbv.items


def main() -> None:
    builders = {
        "02-a2": build_02_a2,
        "06-a6": build_06_a6,
        "05-a5": build_05_a5,
        "04-a4": build_04_a4,
        "03-a3": build_03_a3,
        "07-a7": build_07_a7,
        "08-a8": build_08_a8,
        "09-a9": build_09_a9,
        "10-a10": build_10_a10,
        "33-s2": build_33_s2,
        "34-s3": build_34_s3,
        "35-s4": build_35_s4,
        "36-s5": build_36_s5,
        "45-s14": build_45_s14,
    }
    for sid, fn in builders.items():
        path = SHEETS_DIR / f"{sid}.json"
        record = json.loads(path.read_text(encoding="utf-8"))
        fn(record)
        path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        print(f"[trace_core_plans] {sid}: {len(record['primitives'])} primitives")


if __name__ == "__main__":
    main()
