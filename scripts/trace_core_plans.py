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
    arc_pts,
    get_carrel_alcoves_ft,
    get_faceted_curtain_bays_ft,
    get_h_pier_polygons_ft,
    get_l1_inner_pentagon_ft,
    get_north_perimeter_with_pockets_ft,
    get_radial_bookstacks_ft,
    get_well_stairs_ft,
    polar_pt,
)

SHEETS_DIR = REPO_ROOT / "drawings" / "sheets"

MAT_CONC = "concrete_board_formed"
MAT_BRICK = "brick_fired_clay"
MAT_GLASS = "glass_architectural"
MAT_GYPSUM = "clt_plywood_laminated"
MAT_CASEWORK = "timber_douglas_fir"
MAT_WOOD_STRUCT = "timber_douglas_fir"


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
        ("sw2-w-nw", (-45.5, 22.0), (-37.5, 19.0)),
        ("sw2-w-ne", (-34.5, 17.8), (-26.0, 14.6)),
        ("sw2-w-end", (-45.5, 22.0), (-47.3, 16.9)),
        ("sw2-w-mid", (-47.3, 16.9), (-31.5, 11.0)),
        ("sw2-w-s", (-48.7, 12.1), (-33.0, 6.2)),
    ],
    "east_stair_walls": [
        ("sw2-e-nw", (21.5, 28.2), (29.5, 35.6)),
        ("sw2-e-ne", (32.0, 38.0), (38.5, 44.5)),
        ("sw2-e-end", (38.5, 44.5), (42.5, 40.8)),
        ("sw2-e-mid", (30.3, 29.8), (42.5, 40.8)),
        ("sw2-e-s", (34.0, 26.2), (45.8, 37.2)),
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
    note_prefix: str = "",
) -> None:
    if include_walls:
        for slug, p0, p1 in VERTICAL_STACK["west_stair_walls"] + VERTICAL_STACK["east_stair_walls"]:
            tb.wall_poly(slug, thick_wall_poly(p0, p1, 0.8), f"{note_prefix}Switchback stair concrete wall {slug}", mat=MAT_CONC, thick_in=9.6)

    e_mid0, e_mid1 = (30.3, 29.8), (42.5, 40.8)
    flights = [
        ("stair-well-w1", thick_wall_poly((-46.4, 19.5), (-31.5, 13.9), 4.1), f"{note_prefix}West Switchback Stair Upper Flight"),
        ("stair-well-w2", thick_wall_poly((-48.0, 14.5), (-32.2, 8.6), 4.1), f"{note_prefix}West Switchback Stair Lower Flight"),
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


def _add_l2_inner_cols(tb: TraceBuilder) -> None:
    for cname, pt in VERTICAL_STACK["l2_inner_cols"]:
        tb.add(cname, "column_round", circle_poly(pt[0], pt[1], 0.583), closed=True, thickness_in=14.0, fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STR-COL", notes="14\" dia Level-2 inner reading well column")


def build_06_a6(record: dict[str, Any]) -> None:
    # Fix calibration on PLAN/A6 using CALIBRATED_SHEETS[6] and calibrate 1/A6, 2/A6, 3/A6
    for det in record["details"]:
        did = det["detail_id"]
        if did == "PLAN/A6":
            det["origin_px"] = [692.86, 693.37]
            det["px_per_ft_x"] = 6.7271
            det["px_per_ft_y"] = 6.7271
            det["rot_deg"] = 0.321
            det["status"] = "traced"
        elif did == "1/A6":
            det["px_per_ft_x"] = 40.5
            det["px_per_ft_y"] = 40.5
            det["origin_px"] = [116.0, 44.0]
            det["rot_deg"] = -27.0
            det["status"] = "traced"
        elif did == "2/A6":
            det["px_per_ft_x"] = 40.5
            det["px_per_ft_y"] = 40.5
            det["origin_px"] = [274.0, 34.0]
            det["rot_deg"] = 38.0
            det["status"] = "traced"
        elif did == "3/A6":
            det["px_per_ft_x"] = 40.5
            det["px_per_ft_y"] = 40.5
            det["origin_px"] = [428.0, 48.0]
            det["rot_deg"] = -14.0
            det["status"] = "traced"

    for fact in record.get("facts", []):
        if fact.get("fact_id") == "F-A6-PLAN-001":
            fact["measured_px"] = 385.7
            fact["measured_ft"] = 57.3353
            fact["residual_in"] = -0.023

    tb = TraceBuilder("a6", "PLAN/A6")
    # Clip rays/grids cleanly inside visible region of PLAN/A6 scan
    _add_shared_rays_and_wps(tb, xmin=-94.0, ymin=-2.0, xmax=56.0, ymax=96.0)
    _add_grid_lines(tb, -93.0, 56.0, [("6", 0.0)])

    # 4 North Faceted H-Columns
    for idx, poly in enumerate(get_h_pier_polygons_ft(level=3), start=1):
        tb.wall_poly(f"h-col-{idx}", poly, f"Concrete H-Column Pier #{idx} (Level 3)", mat=MAT_CONC, kind="h_column", thick_in=14.0)

    # Outer brick veneer wall segments flanking H-columns on PLAN/A6
    bays = get_faceted_curtain_bays_ft()
    for b_idx, (p0, p1) in enumerate(bays[:3], start=1):
        tb.wall_poly(f"bay-wall-{b_idx}", thick_wall_poly(p0, p1, 1.05, offset_ratio=-0.45), f"Faceted Curtain Bay #{b_idx} Masonry & Sill Wall", mat=MAT_BRICK, thick_in=12.5)
    # Curtain mullions inside the bays visible on A6
    for m_idx, line in enumerate(_bay_curtain_lines(bays[:3], n_mullions=7), start=1):
        tb.add(f"curtain-line-{m_idx}", "curtain_glazing", line, fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-GLAZ", notes="Bay window frame & mullions")

    # Bay D-E stub clipped to x<=56 on PLAN/A6
    tb.wall_poly("bay-wall-4-stub", thick_wall_poly(G.PT_D, (56.0, 85.4), 1.05, offset_ratio=-0.45), "East Curtain Bay #4 masonry & sill wall stub", mat=MAT_BRICK, thick_in=12.5)
    # West Lobby Jamb & Elevator/Stair North Edge shown in SW corner of A6 (duplicate Bay A-B removed)
    tb.wall_poly("west-wp4-jamb", thick_wall_poly(G.PT_A, G.PT_A_INNER_JUNC, 1.0, offset_ratio=-0.4), "West Lobby North Return Jamb @ WP #4", mat=MAT_CONC, thick_in=12.0)
    tb.wall_poly("west-elev-wall", thick_wall_poly(G.PT_A_INNER_JUNC, (VERTICAL_STACK["x_elev_e"], -1.5), 1.0, offset_ratio=0.0), "Elevator / West Wing Concrete Wall (plumb on X_ELEV_E)", mat=MAT_CONC, thick_in=12.0)
    tb.wall_poly("lounge-east-wall", thick_wall_poly((VERTICAL_STACK["x_lounge_e"], 0.0), G.PT_LOUNGE_JUNC, 1.15, offset_ratio=-0.45), "East Periodical Lounge Exterior Wall (x=52.17')", mat=MAT_BRICK, thick_in=14.0)
    tb.wall_poly("east-diag-stub", thick_wall_poly(G.PT_LOUNGE_JUNC, (56.5, 40.2), 1.15, offset_ratio=-0.45), "East Diagonal Exterior Wall stub", mat=MAT_BRICK, thick_in=14.0)

    # All round concrete columns visible on PLAN/A6
    for cname, pt in G.WELL_COLS_FT.items():
        tb.add(f"col-{cname.lower()}", "column_round", circle_poly(pt[0], pt[1], 0.67), closed=True, thickness_in=16.0, fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STR-COL", notes=f"16\" dia round col {cname}")
    for cname, pt in G.PAIRED_COLS_FT.items():
        tb.add(f"col-{cname.lower()}", "column_round", circle_poly(pt[0], pt[1], 0.67), closed=True, thickness_in=16.0, fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STR-COL", notes=f"Paired 16\" dia round col {cname}")
    _add_l2_inner_cols(tb)
    _add_inner_well_piers(tb, note_prefix="A6 Reference: ")

    # Concentric Well Curves centered on WP #3A
    for r_ft, name, a0, a1 in [
        (G.R_GALLERY_RAIL, "well-inner-arc", 5.0, 178.0),
        (G.R_SCOOP_INNER, "well-scoop-arc", 5.0, 178.0),
        (G.R_WELL_L2_WALL, "well-col-ring-arc", 5.0, 178.0),
        (G.R_SCOOP_OUTER, "well-outer-step-arc", 15.0, 165.0),
    ]:
        tb.add(name, "construction_arc", _pts_r(arc_pts(G.WP3A, r_ft, a0, a1, steps=44)), ingetrazo_layer="L-ANNO-ARC", notes=f"Concentric Reading Well Arc R={r_ft:.2f}' @ WP #3A")

    # Pentagonal Level 1 concrete retaining core dashed/traced on A6 + L1 stepped north outline
    pent = get_l1_inner_pentagon_ft()
    for idx in range(len(pent) - 1):
        tb.wall_poly(f"pent-core-{idx+1}", thick_wall_poly(pent[idx], pent[idx + 1], 0.9), f"Level 1 Pentagonal Core Wall #{idx+1}", mat=MAT_CONC, thick_in=10.0)
    # Level 1 dashed stepped concrete perimeter behind Level 3 H-columns
    tb.add("l1-north-ref", "datum_line", _pts_r(get_north_perimeter_with_pockets_ft(level=1)), ingetrazo_layer="L-ANNO-REF", notes="Level 1 Concrete Face Reference (dashed on A6)")
    # Switchback radial stairs (canonical plumb West & East stair #2)
    _add_switchback_stairs(tb, stair_mat=MAT_CONC, include_walls=True, note_prefix="A6 Dashed Reference: ")

    # Small Enlarged Jamb Details 1/A6, 2/A6, 3/A6 (each in detail-local feet, 1.5"=1'-0")
    tb1 = TraceBuilder("a6d1", "1/A6")
    tb1.wall_poly("conc-core", rect_poly(0.0, 0.0, 0.75, 0.95), "8\"-11\" poured concrete H-pier core", mat=MAT_CONC, thick_in=9.0)
    tb1.wall_poly("brick-west", rect_poly(-0.48, -0.45, -0.05, 1.0), "West split-brick veneer jamb course", mat=MAT_BRICK, thick_in=5.2)
    tb1.wall_poly("brick-south", rect_poly(-0.48, -0.45, 0.80, -0.08), "South split-brick corner return", mat=MAT_BRICK, thick_in=4.5)

    tb2 = TraceBuilder("a6d2", "2/A6")
    tb2.wall_poly("conc-core", rect_poly(-0.75, 0.0, 0.0, 0.95), "8\"-11\" poured concrete H-pier core", mat=MAT_CONC, thick_in=9.0)
    tb2.wall_poly("brick-east", rect_poly(0.05, -0.45, 0.48, 1.0), "East split-brick veneer jamb course", mat=MAT_BRICK, thick_in=5.2)
    tb2.wall_poly("brick-south", rect_poly(-0.80, -0.45, 0.48, -0.08), "South split-brick corner return", mat=MAT_BRICK, thick_in=4.5)

    tb3 = TraceBuilder("a6d3", "3/A6")
    tb3.wall_poly("conc-core", rect_poly(0.0, 0.0, 0.75, 0.95), "Level 2 notched concrete jamb core @ WP #9", mat=MAT_CONC, thick_in=9.0)
    tb3.wall_poly("brick-west", rect_poly(-0.48, -0.05, -0.06, 1.15), "Obtuse-angle saw-cut brick outer course", mat=MAT_BRICK, thick_in=5.0)
    tb3.wall_poly("brick-top", rect_poly(-0.48, 0.98, 0.75, 1.38), "Obtuse-angle brick jamb face", mat=MAT_BRICK, thick_in=4.8)

    record["primitives"] = tb.items + tb1.items + tb2.items + tb3.items


def build_05_a5(record: dict[str, Any]) -> None:
    for det in record["details"]:
        did = det["detail_id"]
        if did == "PLAN/A5":
            det["origin_px"] = [623.0, 419.5]
            det["px_per_ft_x"] = 3.380
            det["px_per_ft_y"] = 3.338
            det["rot_deg"] = 0.02
            det["status"] = "traced"
        elif did == "1/A5":
            det["px_per_ft_x"] = 6.75
            det["px_per_ft_y"] = 6.75
            det["origin_px"] = [1018.0, 92.0]
            det["rot_deg"] = 0.0
            det["status"] = "traced"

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

    # 1. North Faceted Fan Structural H-Columns + Brick Curtain Perimeter + Mullions
    for idx, poly in enumerate(get_h_pier_polygons_ft(level=3), start=1):
        tb.wall_poly(f"h-col-{idx}", poly, f"H-Column Pier #{idx} (Level 3)", mat=MAT_CONC, kind="h_column", thick_in=14.0)

    bays = get_faceted_curtain_bays_ft()
    for b_idx, (p0, p1) in enumerate(bays, start=1):
        tb.wall_poly(f"north-bay-{b_idx}", thick_wall_poly(p0, p1, 1.05, offset_ratio=-0.45), f"North Curtain Wall Sill/Masonry Bay #{b_idx}", mat=MAT_BRICK, thick_in=12.5)
    for m_idx, line in enumerate(_bay_curtain_lines(bays, n_mullions=8), start=1):
        tb.add(f"north-glaz-{m_idx}", "curtain_glazing", line, fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-GLAZ", notes="North Facade Glazing & Clerestory Mullions")

    # 2. East Diagonal Wall (Lounge Junc -> PT_E) and Brick Rectilinear Envelope (plumb & flush corners)
    V = VERTICAL_STACK
    ext_walls = [
        ("west-jamb-ret", G.PT_A, G.PT_A_INNER_JUNC, 1.05, -0.4, MAT_BRICK, "West Wing North Jamb Return"),
        ("west-elev-north", G.PT_A_INNER_JUNC, (V["x_elev_e"], 0.0), 1.0, 0.0, MAT_CONC, "Elevator Shaft North Exterior Wall (plumb on X_ELEV_E)"),
        ("west-wing-north", (V["x_elev_e"], 0.0), (V["x_west_wing"] - 1.09, 0.0), 1.15, -0.45, MAT_BRICK, "West Wing North Wall along Grid 6"),
        ("west-wing-west", (V["x_west_wing"], 0.0), (V["x_west_wing"], V["y_grid3_wall"] - 1.09), 1.15, -0.45, MAT_BRICK, "West Wing West Brick Wall"),
        ("west-wing-south", (V["x_west_wing"] - 1.09, V["y_grid3_wall"]), (V["x_south_step"], V["y_grid3_wall"]), 1.15, -0.45, MAT_BRICK, "West Wing South Wall near Grid 3"),
        ("south-step-w", (V["x_south_step"], V["y_grid3_wall"]), (V["x_south_step"], V["y_grid2_wall"] - 0.57), 1.15, -0.45, MAT_BRICK, "Office/Lounge West Brick Wall"),
        ("south-grid2", (V["x_south_step"] - 1.09, V["y_grid2_wall"]), (17.5, V["y_grid2_wall"]), 1.15, 0.45, MAT_BRICK, "South Facade Brick Wall along Grid 2"),
        ("aud-step-sw", (17.5, V["y_grid2_wall"]), (19.17, V["y_grid1_wall"]), 1.15, 0.45, MAT_BRICK, "Rare Book Room Entry Step"),
        ("aud-south-g1", (19.17, V["y_grid1_wall"]), (V["x_aud_e"], V["y_grid1_wall"]), 1.15, 0.45, MAT_BRICK, "Rare Book & Meeting Rm South Brick Wall (Grid 1)"),
        ("aud-east", (V["x_aud_e"], V["y_grid1_wall"] - 0.06), (V["x_aud_e"], V["y_grid5_wall"] + 0.57), 1.15, 0.45, MAT_BRICK, "Rare Book & Workroom East Brick Wall (plumb)"),
        ("east-step-g5", (V["x_aud_e"], V["y_grid5_wall"]), (V["x_lounge_e"], V["y_grid5_wall"]), 1.15, 0.0, MAT_BRICK, "Grid 5 East Step Brick Wall (plumb)"),
        ("lounge-east", (V["x_lounge_e"], V["y_grid5_wall"]), G.PT_LOUNGE_JUNC, 1.15, -0.45, MAT_BRICK, "Periodical Lounge East Brick Wall"),
        ("east-diag-wall", G.PT_LOUNGE_JUNC, G.PT_E, 1.15, -0.45, MAT_BRICK, "SE Diagonal Brick Exterior Wall (Stair #3)"),
    ]
    for slug, p0, p1, th, off, mat, note in ext_walls:
        tb.wall_poly(slug, thick_wall_poly(p0, p1, th, offset_ratio=off), note, mat=mat, thick_in=round(th * 12, 1))

    # 3. Structural Columns
    for cname, pt in G.WELL_COLS_FT.items():
        tb.add(f"col-{cname.lower()}", "column_round", circle_poly(pt[0], pt[1], 0.67), closed=True, thickness_in=16.0, fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STR-COL", notes=f"Well Col {cname}")
    for cname, pt in G.PAIRED_COLS_FT.items():
        tb.add(f"col-{cname.lower()}", "column_round", circle_poly(pt[0], pt[1], 0.67), closed=True, thickness_in=16.0, fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STR-COL", notes=f"Paired Col {cname}")
    for idx, pt in enumerate(G.SOUTH_WING_COLS_FT, start=1):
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
        ("cat-mid", (-44.0, 0.0), (-44.0, -21.0), 0.5, "Pub. Catalog 305 / Museum divider"),
        ("cat-e", (-19.5, 0.0), (-19.5, -21.0), 0.65, "Lobby West / Coatroom partition"),
        ("cat-s", (-62.0, -21.0), (-19.5, -21.0), 0.55, "Museum / Catalog south corridor wall"),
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
        ("vest-n", (-18.5, -42.5), (4.5, -42.5), 0.45, "Main Entrance Vestibule inner glazing line", MAT_GLASS),
        ("vest-w", (-18.5, -42.5), (-18.5, -51.67), 0.45, "Main Entrance Vestibule west glass wall", MAT_GLASS),
        ("vest-e", (4.5, -42.5), (4.5, -51.67), 0.45, "Main Entrance Vestibule east glass wall", MAT_GLASS),
        ("vault-n", (12.8, V["y_grid5_wall"]), (62.4, V["y_grid5_wall"]), 0.85, "Vault / Workroom North concrete wall", MAT_CONC),
        ("vault-s", (12.8, -20.5), (62.4, -20.5), 0.75, "Vault / Workroom South partition", MAT_CONC),
        ("vault-w", (12.8, V["y_grid5_wall"]), (12.8, -20.5), 0.85, "Vault / Lobby concrete wall", MAT_CONC),
        ("vault-e", (21.5, V["y_grid5_wall"]), (21.5, -20.5), 0.75, "Vault / AV Storage concrete divider", MAT_CONC),
        ("av-e", (36.5, V["y_grid5_wall"]), (36.5, -20.5), 0.55, "AV Storage / Workroom partition", MAT_GYPSUM),
        ("stair4-w", (54.0, V["y_grid5_wall"]), (54.0, -20.5), 0.75, "Rare Book East Stair enclosure", MAT_CONC),
        ("aud-fold-part", (17.5, -26.0), (36.5, -20.5), 0.45, "Rare Book angled audiovisual screen partition", MAT_GYPSUM),
    ]
    for slug, p0, p1, th, note, mat in lobby_east_parts:
        kind = "curtain_glazing" if mat == MAT_GLASS else "interior_partition"
        tb.add(slug, kind, thick_wall_poly(p0, p1, th), closed=True, thickness_in=round(th * 12, 1), fabrica_material_id=mat, ingetrazo_layer="L-WALL-INT", notes=note)

    for l_idx, gx in enumerate([-26.0, -18.5, -11.0, -3.5, 4.0, 11.5], start=1):
        tb.add(f"lobby-grid-x-{l_idx}", "millwork_outline", _pts_r([(gx, -22.0), (gx, -42.5)]), fabrica_material_id=MAT_CONC, ingetrazo_layer="L-PAVE", notes="Lobby floor paving grid")
    for l_idx, gy in enumerate([-28.0, -35.0, -42.5], start=1):
        tb.add(f"lobby-grid-y-{l_idx}", "millwork_outline", _pts_r([(-28.0, gy), (18.0, gy)]), fabrica_material_id=MAT_CONC, ingetrazo_layer="L-PAVE", notes="Lobby floor paving grid")

    tb.add("aud-podium-arc", "construction_arc", _pts_r(arc_pts((61.5, -59.5), 14.5, 95.0, 175.0, steps=18)), ingetrazo_layer="L-ANNO-ARC", notes="Rare Book Room acoustic/seating arc")

    # 7. Reading Well Curves, Switchback Stairs, Stacks & Study Carrels (Level 3)
    for r_ft, name, a0, a1 in [
        (G.R_GALLERY_RAIL, "well-open-inner", 5.0, 178.0),
        (G.R_SCOOP_INNER, "well-scoop-inner", 5.0, 178.0),
        (G.R_WELL_L2_WALL, "well-parapet", 5.0, 178.0),
        (G.R_SCOOP_OUTER, "well-scoop-outer", 15.0, 168.0),
    ]:
        tb.add(name, "construction_arc", _pts_r(arc_pts(G.WP3A, r_ft, a0, a1, steps=44)), ingetrazo_layer="L-WELL-ARC", notes=f"Level 3 Reading Well Curve R={r_ft:.2f}'")
    # Hollow C-shaped Control Desk crescent around WP #3A (leaves WP #3 & #3A cleanly visible)
    desk_poly = _pts_r([
        *arc_pts(G.WP3A, G.R_DESK_OUTER, 12.0, 168.0, steps=20),
        *arc_pts(G.WP3A, G.R_DESK_INNER, 168.0, 12.0, steps=20),
    ])
    tb.add("control-desk", "millwork_outline", desk_poly, closed=True, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes="Hollow C-shaped Circulation / Control Desk Counter")

    _add_switchback_stairs(tb, stair_mat=MAT_WOOD_STRUCT, include_walls=False, note_prefix="Level 3 Opening: ")
    tb.add("well-stair-5", "stair_flight", _pts_r(get_well_stairs_ft()[4]), closed=True, fabrica_material_id=MAT_WOOD_STRUCT, ingetrazo_layer="L-STAIR", notes="Reading Well / SE Stair #3")
    # SE Stair #3 & East Stair #4 treads
    for t_idx, seg in enumerate(_stair_treads((54.5, -9.0), 0.0, -1.0, 9.0, 6.5, 0.0, 8), start=1):
        tb.add(f"stair4-tread-{t_idx}", "stair_flight", seg, fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STAIR", notes="East stair treads")

    stacks_clean = [st for idx, st in enumerate(get_radial_bookstacks_ft()) if idx < 13]
    for st_idx, st_poly in enumerate(stacks_clean, start=1):
        tb.add(f"stack-{st_idx:02d}", "millwork_outline", _pts_r(st_poly), closed=True, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes=f"Level 3 Radial Bookstack #{st_idx}")
    for c_idx, c_poly in enumerate(get_carrel_alcoves_ft(), start=1):
        tb.add(f"carrel-{c_idx:02d}", "millwork_outline", _pts_r(c_poly), closed=True, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes=f"Perimeter Study Carrel #{c_idx}")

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
            det["origin_px"] = [622.2, 420.5]
            det["px_per_ft_x"] = 3.380
            det["px_per_ft_y"] = 3.345
            det["rot_deg"] = 0.10
            det["status"] = "traced"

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

    # 1. North Faceted Fan Level 2 H-Columns (recessed concrete pockets + brick pilasters)
    for idx, poly in enumerate(get_h_pier_polygons_ft(level=2), start=1):
        tb.wall_poly(f"h-col-{idx}", poly, f"H-Column Pier #{idx} (Level 2 recessed sash)", mat=MAT_CONC, kind="h_column", thick_in=14.0)

    bays = get_faceted_curtain_bays_ft()
    for b_idx, (p0, p1) in enumerate(bays, start=1):
        tb.wall_poly(f"north-bay-{b_idx}", thick_wall_poly(p0, p1, 1.05, offset_ratio=-0.45), f"North Wall Bay #{b_idx} Masonry", mat=MAT_BRICK, thick_in=12.5)
    for m_idx, line in enumerate(_bay_curtain_lines(bays, n_mullions=8), start=1):
        tb.add(f"north-glaz-{m_idx}", "curtain_glazing", line, fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-GLAZ", notes="North Facade Glazing (Level 2)")

    # 2. Level 2 Exterior Concrete Retaining Walls & West Wing / East Wing Shell (canonical VERTICAL_STACK)
    V = VERTICAL_STACK
    ext_walls = [
        ("west-jamb-ret", G.PT_A, G.PT_A_INNER_JUNC, 1.05, -0.4, MAT_CONC, "West Wing North Concrete Return"),
        ("west-elev-north", G.PT_A_INNER_JUNC, (V["x_elev_e"], 0.0), 1.0, 0.0, MAT_CONC, "Elevator Shaft North Retaining Wall (plumb on X_ELEV_E)"),
        ("west-wing-north", (V["x_elev_e"], 0.0), (V["x_west_wing"] - 1.09, 0.0), 1.15, -0.45, MAT_CONC, "West Wing Receiving North Wall (Grid 6)"),
        ("west-wing-west", (V["x_west_wing"], 0.0), (V["x_west_wing"], V["y_grid3_wall"] - 1.09), 1.15, -0.45, MAT_CONC, "West Wing West Retaining Wall"),
        ("west-ret-fin", (V["x_west_wing"], V["y_grid3_wall"] - 1.09), (V["x_west_wing"], -47.0), 1.0, -0.45, MAT_CONC, "South Retaining Wing Extension Wall"),
        ("west-wing-south", (V["x_west_wing"] - 1.09, V["y_grid3_wall"]), (V["x_elev_e"], V["y_grid3_wall"]), 1.15, -0.45, MAT_CONC, "Receiving & Bindery South Retaining Wall (Grid 3)"),
        ("west-step-g4", (V["x_elev_e"], V["y_grid3_wall"]), (V["x_elev_e"], V["y_grid4_wall"] - 0.6), 1.0, 0.0, MAT_CONC, "Bindery / Stair #1 Step to Grid 4"),
        ("mech-south-g4", (V["x_elev_e"], V["y_grid4_wall"]), (V["x_aud_e"], V["y_grid4_wall"]), 1.2, 0.0, MAT_CONC, "South Foundation / Mechanical Retaining Wall (Grid 4 plumb)"),
        ("east-ret-wing", (V["x_aud_e"], V["y_grid1_wall"] - 0.06), (V["x_aud_e"], V["y_grid5_wall"] + 0.57), 1.15, 0.45, MAT_CONC, "East Cantilevered Retaining Wall extending to Grid 1 (plumb)"),
        ("east-step-g5", (V["x_aud_e"], V["y_grid5_wall"]), (V["x_lounge_e"], V["y_grid5_wall"]), 1.15, 0.0, MAT_CONC, "Grid 5 East Retaining Step (plumb)"),
        ("benedictina-e", (V["x_lounge_e"], V["y_grid5_wall"]), G.PT_LOUNGE_JUNC, 1.15, -0.45, MAT_BRICK, "Benedictina Room East Exterior Wall"),
        ("east-diag-wall", G.PT_LOUNGE_JUNC, G.PT_E, 1.15, -0.45, MAT_BRICK, "SE Diagonal Exterior Brick Wall"),
    ]
    for slug, p0, p1, th, off, mat, note in ext_walls:
        tb.wall_poly(slug, thick_wall_poly(p0, p1, th, offset_ratio=off), note, mat=mat, thick_in=round(th * 12, 1))

    # 3. Level 2 Structural Round Columns (including plumb 14" L2 inner cols shared with 06-a6)
    for cname, pt in G.WELL_COLS_FT.items():
        tb.add(f"col-{cname.lower()}", "column_round", circle_poly(pt[0], pt[1], 0.67), closed=True, thickness_in=16.0, fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STR-COL", notes=f"Well Col {cname}")
    for cname, pt in G.PAIRED_COLS_FT.items():
        tb.add(f"col-{cname.lower()}", "column_round", circle_poly(pt[0], pt[1], 0.67), closed=True, thickness_in=16.0, fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STR-COL", notes=f"Paired Col {cname}")
    _add_l2_inner_cols(tb)
    for idx, pt in enumerate([(-104.5, 0.0), (-91.17, 0.0), (-55.0, 0.0), (-35.5, 0.0), (-19.0, 0.0), (52.17, 0.0), (52.17, 16.5), (52.17, 33.5), (14.5, -8.5), (22.5, -8.5), (34.5, -7.5), (42.5, -7.5)], start=1):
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

    # 6. Well Atrium Curves + Plumb Switchback Stairs #2 (West & East) & SE Stair #3
    tb.add("well-parapet-arc", "construction_arc", _pts_r(arc_pts(G.WP3A, 22.0, 5.0, 178.0, steps=36)), ingetrazo_layer="L-WELL-ARC", notes="Level 2 Central Well Inner Atrium Curve")
    tb.add("well-enclosure-arc", "interior_partition", _pts_r(arc_pts(G.WP3A, 22.8, 5.0, 178.0, steps=36)), fabrica_material_id=MAT_GYPSUM, ingetrazo_layer="L-WALL-INT", notes="Level 2 Outer Well Atrium Wall")
    _add_switchback_stairs(tb, stair_mat=MAT_CONC, include_walls=True, note_prefix="Level 2 Plumb: ")
    tb.add("stair-5", "stair_flight", _pts_r(get_well_stairs_ft()[4]), closed=True, fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STAIR", notes="Level 2 SE Stair #3")
    for t_idx, seg in enumerate(_stair_treads((st["x_w"] + 0.4, -4.0), 0.0, -1.0, 14.0, st["x_mid"] - st["x_w"] - 0.8, 0.0, 11) + _stair_treads((st["x_mid"] + 0.4, -4.0), 0.0, -1.0, 14.0, st["x_e"] - st["x_mid"] - 0.8, 0.0, 11), start=1):
        tb.add(f"stair1-tread-{t_idx}", "stair_flight", seg, fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STAIR", notes="Stair #1 stair treads")

    record["primitives"] = tb.items


def build_03_a3(record: dict[str, Any]) -> None:
    for det in record["details"]:
        did = det["detail_id"]
        if did == "PLAN/A3":
            det["origin_px"] = [621.8, 419.5]
            det["px_per_ft_x"] = 3.368
            det["px_per_ft_y"] = 3.345
            det["rot_deg"] = 0.12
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

    tb = TraceBuilder("a3", "PLAN/A3")
    _add_shared_rays_and_wps(tb, xmin=-135.0, ymin=-32.0, xmax=105.0, ymax=105.0)
    _add_grid_lines(tb, -135.0, 68.0, [
        ("6", 0.0),
        ("5", -8.833),
        ("4", -21.5),
        ("3", -30.5),
    ])
    tb.add("sec-aa", "section_cut", _pts_r([(-14.0, 95.0), (-14.0, -25.0)]), ingetrazo_layer="L-ANNO-SEC", notes="Section Cut A-A (Level 1)", label="A-A")

    # 1. Level 1 Stepped-Back Reinforced Concrete North Retaining Wall & H-Pier Footings
    for idx, poly in enumerate(get_h_pier_polygons_ft(level=1), start=1):
        tb.wall_poly(f"h-col-l1-{idx}", poly, f"Level 1 Concrete H-Pier Base #{idx}", mat=MAT_CONC, kind="h_column", thick_in=14.0)

    l1_north = get_north_perimeter_with_pockets_ft(level=1)
    # Trim rightmost SE tip cleanly where L1 SE diagonal meets North wall (~88.5, 68.5)
    l1_north_clean = l1_north[:-1] + [(88.5, 69.2)]
    for idx in range(len(l1_north_clean) - 1):
        p0, p1 = l1_north_clean[idx], l1_north_clean[idx + 1]
        if math.hypot(p1[0] - p0[0], p1[1] - p0[1]) > 0.2:
            tb.wall_poly(f"l1-north-seg-{idx+1}", thick_wall_poly(p0, p1, 1.15, offset_ratio=-0.4), "Level 1 Stepped Reinforced-Concrete North Wall", mat=MAT_CONC, thick_in=14.0)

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
        ("l1-west-stair-ret", (V["x_elev_e"], 12.1), (V["x_elev_e"], st["y_s"] - 0.6), 1.0, 0.0, "Level 1 West Concrete Retaining Wall (plumb on X_ELEV_E)"),
        ("l1-core-s", (V["x_elev_e"] - 0.5, st["y_s"]), (st["x_e"] + 0.55, st["y_s"]), 1.2, 0.0, "Level 1 Stair #4 / Elect South Retaining Wall (plumb)"),
        ("l1-core-e", (st["x_e"], st["y_s"]), (st["x_e"], 9.5), 1.1, 0.0, "Level 1 Stair #4 East Concrete Wall (plumb with Stair #1 E)"),
        ("l1-stair-w", (st["x_w"], st["y_n"]), (st["x_w"], st["y_s"]), 0.75, 0.0, "Stair #4 west / Elect Panel divider (plumb with Stair #1 W)"),
        ("l1-core-mid-y", (V["x_elev_e"], -8.0), (-51.0, -8.0), 0.95, 0.0, "Workroom / Stair #4 Horizontal Concrete Wall"),
        ("l1-workrm-e", (-51.0, -8.0), (-51.0, 4.5), 1.0, 0.0, "Level 1 Workroom East Retaining Wall"),
        ("l1-west-stair-diag-w", (st["x_e"], 9.5), (-31.15, 1.8), 1.1, 0.0, "West Corridor South Retaining Wall"),
        ("l1-se-diag", (33.28, 19.92), (88.5, 68.5), 1.2, 0.0, "Level 1 SE Stepped Diagonal Retaining Wall"),
        ("l1-east-ret-n", (V["x_lounge_e"], V["y_grid5_wall"]), (V["x_lounge_e"], 34.0), 1.15, -0.45, "Level 1 East Retaining Wall (x=52.17' plumb)"),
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

    # Dashed "Extent of Level 2 Above" reference lines on PLAN/A3
    tb.add("l1-above-west", "datum_line", _pts_r([(-87.2, 0.4), (V["x_west_wing"], 0.4), (V["x_west_wing"], V["y_grid3_wall"]), (V["x_elev_e"], V["y_grid3_wall"])]), ingetrazo_layer="L-ANNO-REF", notes="Extent of Level 2 West Wing Above")
    tb.add("l1-above-south", "datum_line", _pts_r([(st["x_e"], V["y_grid4_wall"]), (V["x_aud_e"], V["y_grid4_wall"])]), ingetrazo_layer="L-ANNO-REF", notes="Extent of Level 2 Mechanical Wall Above (Grid 4)")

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


def main() -> None:
    builders = {
        "06-a6": build_06_a6,
        "05-a5": build_05_a5,
        "04-a4": build_04_a4,
        "03-a3": build_03_a3,
    }
    for sid, fn in builders.items():
        path = SHEETS_DIR / f"{sid}.json"
        record = json.loads(path.read_text(encoding="utf-8"))
        fn(record)
        path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        print(f"[trace_core_plans] {sid}: {len(record['primitives'])} primitives")


if __name__ == "__main__":
    main()
