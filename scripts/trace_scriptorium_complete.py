"""Modular semantic vector builders for Mount Angel Abbey Library Scriptorium (Waves 1-4)."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = REPO_ROOT / "src"
SCRIPTS_DIR = REPO_ROOT / "scripts"
for p in (SRC_DIR, SCRIPTS_DIR):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from phiarchitect.mountangel.scriptorium import validate_sheet_record
from phiarchitect.mountangel.vectors import (
    AaltoGeometry as G,
)
from phiarchitect.mountangel.vectors import (
    arc_pts,
    get_faceted_curtain_bays_ft,
    get_h_pier_brick_veneer_polygons_ft,
    get_h_pier_polygons_ft,
    get_l1_inner_pentagon_ft,
    polar_pt,
)
from trace_core_plans import (
    MAT_BRICK,
    MAT_CASEWORK,
    MAT_CONC,
    MAT_GLASS,
    MAT_GYPSUM,
    MAT_STEEL,
    MAT_WOOD_STRUCT,
    VERTICAL_STACK,
    TraceBuilder,
    _add_elevator_shaft,
    _add_grid_lines,
    _add_inner_well_piers,
    _add_l2_inner_cols,
    _add_shared_rays_and_wps,
    _add_switchback_stairs,
    _l1_north_bay_segments,
    _pts_r,
    _r,
    _reconcile_measured_facts,
    circle_poly,
    rect_poly,
    thick_wall_poly,
)

SHEETS_DIR = REPO_ROOT / "drawings" / "sheets"


def _add_radial_stack(
    tb: TraceBuilder,
    slug: str,
    r0: float,
    r1: float,
    deg: float,
    *,
    width_ft: float = 2.0,
    hub_ft: tuple[float, float] = G.WP3A,
    notes: str = "",
) -> None:
    """Emit a double-faced radial bookstack range aligned along ray from hub_ft."""
    p0 = polar_pt(hub_ft, r0, deg)
    p1 = polar_pt(hub_ft, r1, deg)
    tb.add(
        slug,
        "millwork_outline",
        thick_wall_poly(p0, p1, width_ft),
        closed=True,
        thickness_in=round(width_ft * 12.0, 1),
        fabrica_material_id=MAT_CASEWORK,
        ingetrazo_layer="L-FURN-STACK",
        notes=notes or f"Radial bookstack range @ {deg:.1f}° (R={r0:.1f}'..{r1:.1f}')",
    )


def _add_concentric_arc(
    tb: TraceBuilder,
    slug: str,
    radius_ft: float,
    deg0: float,
    deg1: float,
    notes: str,
    *,
    hub_ft: tuple[float, float] = G.WP3A,
    steps: int = 36,
) -> None:
    tb.add(
        slug,
        "construction_arc",
        _pts_r(arc_pts(hub_ft, radius_ft, deg0, deg1, steps=steps)),
        ingetrazo_layer="L-ANNO-ARC",
        notes=notes,
    )


# ---------------------------------------------------------------------------
# Wave 1 — F-Series Stack & Furniture Layouts (29-f1, 30-f2, 31-f3)
# ---------------------------------------------------------------------------


def build_29_f1(record: dict[str, Any]) -> None:
    """Trace Level 2 Stack Layout (29-f1, PLAN/F1): envelope, H-cols, and 3 concentric stack rings."""
    for det in record["details"]:
        if det["detail_id"] == "PLAN/F1":
            det["origin_px"] = [617.5, 416.0]
            det["px_per_ft_x"] = 3.36
            det["px_per_ft_y"] = 3.33
            det["rot_deg"] = 0.0
            det["status"] = "traced"
    _reconcile_measured_facts(record, "PLAN/F1", 3.36, 3.33)

    tb = TraceBuilder("f1", "PLAN/F1")
    _add_shared_rays_and_wps(tb, xmin=-135.0, ymin=-65.0, xmax=105.0, ymax=105.0, emit_wps=True)
    _add_grid_lines(tb, -135.0, 68.0, [("6", 0.0), ("2", -51.667), ("1", -61.0)])

    # Structural shell (L2 H-columns, brick veneer, curtain bays, columns, switchback stairs)
    for idx, poly in enumerate(get_h_pier_polygons_ft(level=2), start=1):
        tb.wall_poly(f"h-col-{idx}", poly, f"H-Column Pier #{idx} (Level 2)", mat=MAT_CONC, kind="h_column", thick_in=14.0)
    for idx, bpoly in enumerate(get_h_pier_brick_veneer_polygons_ft(), start=1):
        tb.wall_poly(f"h-col-brick-{idx}", bpoly, f"5\" Brick Veneer on H-Pier #{idx}", mat=MAT_BRICK, thick_in=5.0)
    for b_idx, (p0, p1) in enumerate(get_faceted_curtain_bays_ft(), start=1):
        tb.wall_poly(f"north-bay-{b_idx}", thick_wall_poly(p0, p1, 1.05, offset_ratio=-0.10), f"North Carrel Bay #{b_idx}", mat=MAT_BRICK, thick_in=12.5)

    V = VERTICAL_STACK
    tb.wall_poly("west-elev-wall", thick_wall_poly(G.PT_A_INNER_JUNC, (V["x_elev_e"], 0.0), 1.0, offset_ratio=0.5), "Elevator N wall", mat=MAT_CONC, thick_in=12.0)
    for slug, p0, p1, th, off, mat in (
        ("west-jamb-ret", G.PT_A, G.PT_A_INNER_JUNC, 1.05, -0.4, MAT_BRICK),
        ("west-wing-north", (V["x_elev_e"], 0.0), (V["x_west_wing"] - 1.09, 0.0), 1.15, -0.45, MAT_BRICK),
        ("west-wing-west", (V["x_west_wing"], 0.0), (V["x_west_wing"], V["y_grid3_wall"] - 1.09), 1.15, -0.45, MAT_BRICK),
        ("west-wing-south", (V["x_west_wing"] - 1.09, V["y_grid3_wall"]), (V["x_south_step"], V["y_grid3_wall"]), 1.15, -0.45, MAT_BRICK),
        ("lounge-east", (V["x_lounge_e"], V["y_grid5_wall"]), G.PT_LOUNGE_JUNC, 1.15, -0.4, MAT_BRICK),
        ("east-diag-wall", G.PT_LOUNGE_JUNC, G.PT_E, 1.15, -0.45, MAT_BRICK),
    ):
        tb.wall_poly(slug, thick_wall_poly(p0, p1, th, offset_ratio=off), f"L2 Stack Plan Wall {slug}", mat=mat, thick_in=round(th * 12, 1))
    _add_elevator_shaft(tb, "elev", mat=MAT_CONC)
    _add_switchback_stairs(tb, stair_mat=MAT_CONC, include_walls=True, include_flights=True, note_prefix="L2 Stack Plan: ")

    for cname, pt in {**G.WELL_COLS_FT, **G.PAIRED_COLS_FT}.items():
        tb.add(f"col-{cname.lower()}", "column_round", circle_poly(pt[0], pt[1], 0.67), closed=True, thickness_in=16.0, fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STR-COL", notes=f"Col {cname}")
    _add_l2_inner_cols(tb)

    # Reading Well parapet arc (R = 31'-10") & concentric aisle arcs
    _add_concentric_arc(tb, "well-parapet-arc", G.R_WELL_L2_WALL, 12.0, 168.0, "Reading Well Mezzanine Edge R=31'-10\"")
    _add_concentric_arc(tb, "stack-ring1-aisle", 38.2, 48.0, 138.0, "L2 Stack Inner/Middle Ring Aisle Arc")
    _add_concentric_arc(tb, "stack-ring2-aisle", 57.5, 42.0, 164.0, "L2 Stack Middle/Outer Ring Aisle Arc")

    # Inner Ring (R = 24.5'..35.5'): 9 ranges around reading well
    inner_angs = [125.0, 116.5, 108.0, 99.5, 90.5, 81.5, 72.5, 64.0, 55.5]
    for i, ang in enumerate(inner_angs, start=1):
        _add_radial_stack(tb, f"stk-l2-in-{i:02d}", 24.5, 35.5, ang, width_ft=1.8, notes=f"L2 Inner Stack Range #{i} ({ang:.1f}°)")

    # Middle Ring (R = 40.5'..55.5'): 15 ranges across core fan
    mid_angs = [136.5, 129.5, 122.5, 115.5, 108.5, 101.5, 94.5, 87.5, 80.5, 73.5, 66.5, 59.5, 53.0, 47.0]
    for i, ang in enumerate(mid_angs, start=1):
        _add_radial_stack(tb, f"stk-l2-mid-{i:02d}", 40.5, 55.5, ang, width_ft=2.0, notes=f"L2 Middle Stack Range #{i} ({ang:.1f}°)")

    # Outer Ring (R = 59.5'..75.5'): West wing + fan perimeter ranges
    west_long = [(50.5, 78.0, 162.5), (49.5, 76.5, 155.5)]
    for i, (r0, r1, ang) in enumerate(west_long, start=1):
        _add_radial_stack(tb, f"stk-l2-west-{i:02d}", r0, r1, ang, width_ft=2.0, notes=f"L2 West Wing Extended Stack #{i} ({ang:.1f}°)")

    outer_specs = [
        (148.5, 60.0, 74.5), (142.0, 59.5, 74.0), (135.5, 59.5, 74.5), (129.0, 59.5, 75.0),
        (122.5, 59.5, 75.0), (116.0, 59.5, 75.5), (109.5, 59.5, 76.0), (103.0, 59.5, 76.5),
        (96.5, 59.5, 77.0), (90.0, 59.5, 76.5), (83.5, 59.5, 76.0), (77.0, 59.5, 76.0),
        (70.5, 59.5, 76.5), (60.5, 59.5, 75.5), (56.0, 59.5, 75.0), (51.5, 59.5, 75.0),
        (47.0, 59.5, 74.5), (42.5, 59.5, 74.0), (38.5, 60.0, 73.5),
    ]
    for i, (ang, r0, r1) in enumerate(outer_specs, start=1):
        _add_radial_stack(tb, f"stk-l2-out-{i:02d}", r0, r1, ang, width_ft=2.0, notes=f"L2 Outer Stack Range #{i} ({ang:.1f}°)")

    # Preserve non-PLAN primitives if any
    keep = [p for p in record.get("primitives", []) if p.get("detail_id") != "PLAN/F1"]
    record["primitives"] = tb.items + keep


def build_30_f2(record: dict[str, Any]) -> None:
    """Trace Level 3 Stack Layout (30-f2, PLAN/F2): 20 main reading room radial stack ranges + perimeter."""
    for det in record["details"]:
        if det["detail_id"] == "PLAN/F2":
            det["origin_px"] = [617.5, 416.0]
            det["px_per_ft_x"] = 3.36
            det["px_per_ft_y"] = 3.33
            det["rot_deg"] = 0.0
            det["status"] = "traced"
    _reconcile_measured_facts(record, "PLAN/F2", 3.36, 3.33)

    tb = TraceBuilder("f2", "PLAN/F2")
    _add_shared_rays_and_wps(tb, xmin=-135.0, ymin=-65.0, xmax=105.0, ymax=105.0, emit_wps=True)
    _add_grid_lines(tb, -135.0, 68.0, [("6", 0.0), ("2", -51.667), ("1", -61.0)])

    for idx, poly in enumerate(get_h_pier_polygons_ft(level=3), start=1):
        tb.wall_poly(f"h-col-{idx}", poly, f"H-Column Pier #{idx} (Level 3)", mat=MAT_CONC, kind="h_column", thick_in=14.0)
    for idx, bpoly in enumerate(get_h_pier_brick_veneer_polygons_ft(), start=1):
        tb.wall_poly(f"h-col-brick-{idx}", bpoly, f"5\" Brick Veneer on H-Pier #{idx}", mat=MAT_BRICK, thick_in=5.0)
    bays = get_faceted_curtain_bays_ft()
    for b_idx, (p0, p1) in enumerate(bays, start=1):
        tb.wall_poly(f"north-bay-{b_idx}", thick_wall_poly(p0, p1, 1.05, offset_ratio=-0.10), f"North Curtain Wall Bay #{b_idx}", mat=MAT_BRICK, thick_in=12.5)

    V = VERTICAL_STACK
    for slug, p0, p1, th, off, mat in (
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
    ):
        tb.wall_poly(slug, thick_wall_poly(p0, p1, th, offset_ratio=off), f"L3 Stack Plan Wall {slug}", mat=mat, thick_in=round(th * 12, 1))
    _add_elevator_shaft(tb, "elev", mat=MAT_CONC)

    for cname, pt in {**G.WELL_COLS_FT, **G.PAIRED_COLS_FT}.items():
        tb.add(f"col-{cname.lower()}", "column_round", circle_poly(pt[0], pt[1], 0.67), closed=True, thickness_in=16.0, fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STR-COL", notes=f"Col {cname}")

    _add_concentric_arc(tb, "well-parapet-arc", G.R_WELL_L2_WALL, 8.0, 172.0, "Reading Well Parapet R=31'-10\"")
    _add_concentric_arc(tb, "well-rail-arc", 44.0, 12.0, 168.0, "Reading Level Balustrade R=44'-0\"")

    # Control counter crescent
    desk_poly = _pts_r([
        *arc_pts(G.WP3A, G.R_WOOD_DRUM, 10.0, 170.0, steps=22),
        *arc_pts(G.WP3A, G.R_DESK_OUTER, 170.0, 10.0, steps=22),
    ])
    tb.add("control-desk", "millwork_outline", desk_poly, closed=True, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes="Level 3 Control Counter Crescent")

    # 20 Main Reading Room Radial Stack Ranges across Bays A-E
    l3_stack_specs = [
        (169.5, 50.0, 81.5), (163.5, 50.0, 80.5), (156.5, 49.5, 78.5), (149.5, 49.0, 76.5),
        (135.5, 49.0, 76.5), (128.0, 49.0, 75.5), (120.5, 49.0, 75.5), (113.0, 49.0, 76.5), (105.5, 49.0, 77.5),
        (96.5, 48.5, 77.5), (90.0, 48.5, 76.5), (83.5, 48.5, 76.5), (77.0, 48.5, 77.0), (70.5, 48.5, 77.5),
        (60.5, 48.5, 76.5), (56.0, 48.5, 76.5), (51.5, 48.5, 76.5), (47.0, 48.5, 76.5), (42.5, 49.0, 76.0), (38.0, 50.0, 75.0),
    ]
    for i, (ang, r0, r1) in enumerate(l3_stack_specs, start=1):
        _add_radial_stack(tb, f"stk-l3-{i:02d}", r0, r1, ang, width_ft=2.0, notes=f"L3 Reading Room Stack Range #{i} ({ang:.1f}°)")

    # SE Periodical Lounge wall-mounted stack units (along PT_LOUNGE_JUNC -> PT_E)
    dx_e = G.PT_E[0] - G.PT_LOUNGE_JUNC[0]
    dy_e = G.PT_E[1] - G.PT_LOUNGE_JUNC[1]
    L_e = math.hypot(dx_e, dy_e)
    uxe, uye = dx_e / L_e, dy_e / L_e
    nxe, nye = -uye, uxe
    tb.add(
        "stk-l3-se-wall",
        "millwork_outline",
        _pts_r([
            (G.PT_LOUNGE_JUNC[0] + 6.0 * uxe + 1.1 * nxe, G.PT_LOUNGE_JUNC[1] + 6.0 * uye + 1.1 * nye),
            (G.PT_LOUNGE_JUNC[0] + 24.0 * uxe + 1.1 * nxe, G.PT_LOUNGE_JUNC[1] + 24.0 * uye + 1.1 * nye),
            (G.PT_LOUNGE_JUNC[0] + 24.0 * uxe + 3.0 * nxe, G.PT_LOUNGE_JUNC[1] + 24.0 * uye + 3.0 * nye),
            (G.PT_LOUNGE_JUNC[0] + 6.0 * uxe + 3.0 * nxe, G.PT_LOUNGE_JUNC[1] + 6.0 * uye + 3.0 * nye),
        ]),
        closed=True,
        fabrica_material_id=MAT_CASEWORK,
        ingetrazo_layer="L-FURN-STACK",
        notes="14 Library stack units wall-mounted at Periodical Lounge SE wall",
    )

    # Rare Book Vault island stacks (east of AV storage, x=34..52, y=-19.5..-9.5)
    for k, vx in enumerate((34.0, 38.5, 43.0, 47.5, 52.0), start=1):
        tb.add(
            f"stk-rb-vault-{k}",
            "millwork_outline",
            rect_poly(vx - 0.85, -19.5, vx + 0.85, -9.5),
            closed=True,
            fabrica_material_id=MAT_CASEWORK,
            ingetrazo_layer="L-FURN-STACK",
            notes=f"Rare Book Vault Bookstack #{k}",
        )

    keep = [p for p in record.get("primitives", []) if p.get("detail_id") != "PLAN/F2"]
    record["primitives"] = tb.items + keep


def build_31_f3(record: dict[str, Any]) -> None:
    """Trace Level 1 Stack Layout (31-f3, PLAN/F3): Pentagonal core + stepped L1 north wall + 2 stack rings."""
    for det in record["details"]:
        if det["detail_id"] == "PLAN/F3":
            det["origin_px"] = [615.0, 414.0]
            det["px_per_ft_x"] = 3.34
            det["px_per_ft_y"] = 3.31
            det["rot_deg"] = -0.1
            det["status"] = "traced"
    _reconcile_measured_facts(record, "PLAN/F3", 3.34, 3.31)

    tb = TraceBuilder("f3", "PLAN/F3")
    _add_shared_rays_and_wps(tb, xmin=-125.0, ymin=-55.0, xmax=105.0, ymax=105.0, emit_wps=True)

    # Level 1 H-Columns, brick pockets, & stepped concrete retaining wall
    for idx, poly in enumerate(get_h_pier_polygons_ft(level=1), start=1):
        tb.wall_poly(f"h-col-l1-{idx}", poly, f"Level 1 H-Column Pier #{idx}", mat=MAT_CONC, kind="h_column", thick_in=14.0)
    l1_bays, l1_pockets = _l1_north_bay_segments()
    for idx, (q0, q1) in enumerate(l1_bays, start=1):
        tb.wall_poly(f"l1-north-seg-{idx}", thick_wall_poly(q0, q1, 1.0, offset_ratio=-0.5), f"Level 1 North Concrete Wall Bay #{idx}", mat=MAT_CONC, thick_in=12.0)
    for idx, (pk0, pk1) in enumerate(l1_pockets, start=1):
        tb.wall_poly(f"l1-north-pocket-{idx}", thick_wall_poly(pk0, pk1, 0.9), f"Level 1 H-Pier Concrete Pocket #{idx}", mat=MAT_CONC, thick_in=11.0)

    pent = get_l1_inner_pentagon_ft()
    for idx in range(len(pent) - 1):
        tb.wall_poly(f"pent-core-{idx+1}", thick_wall_poly(pent[idx], pent[idx + 1], 0.95), f"L1 Pentagonal Core Retaining Wall #{idx+1}", mat=MAT_CONC, thick_in=11.5)
    _add_elevator_shaft(tb, "l1-elev", mat=MAT_CONC)
    st = VERTICAL_STACK["stair14"]
    tb.wall_poly("l1-stair-w", thick_wall_poly((st["x_w"], 0.4), (st["x_w"], -21.8), 0.9), "L1 Core Stair West Wall", mat=MAT_CONC, thick_in=10.8)
    tb.wall_poly("l1-stair-e", thick_wall_poly((st["x_e"], 0.4), (st["x_e"], -21.8), 0.9), "L1 Core Stair East Wall", mat=MAT_CONC, thick_in=10.8)
    tb.wall_poly("l1-stair-s", thick_wall_poly((st["x_w"], -21.8), (st["x_e"], -21.8), 0.9), "L1 Core Stair South Wall", mat=MAT_CONC, thick_in=10.8)
    _add_switchback_stairs(tb, stair_mat=MAT_CONC, include_walls=True, include_flights=True, note_prefix="L1 Stack Plan: ")
    _add_inner_well_piers(tb, note_prefix="L1 Stack Plan: ")

    for cname, pt in {**G.WELL_COLS_FT, **G.PAIRED_COLS_FT}.items():
        tb.add(f"col-{cname.lower()}", "column_round", circle_poly(pt[0], pt[1], 0.67), closed=True, thickness_in=16.0, fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STR-COL", notes=f"L1 Col {cname}")

    _add_concentric_arc(tb, "stack-l1-aisle-arc", 55.2, 36.0, 165.0, "Level 1 Stack Inner/Outer Aisle Arc")

    # Inner Ring (R = 37.5'..53.0'): 12 ranges between switchback stairs
    l1_in_angs = [135.5, 128.5, 121.0, 113.5, 106.0, 98.5, 91.5, 84.5, 77.0, 69.5, 62.0, 54.5]
    for i, ang in enumerate(l1_in_angs, start=1):
        _add_radial_stack(tb, f"stk-l1-in-{i:02d}", 37.5, 53.0, ang, width_ft=2.0, notes=f"L1 Inner Stack Range #{i} ({ang:.1f}°)")

    # Outer Ring (R = 57.5'..73.0'): 21 ranges around north stepped retaining wall
    l1_out_specs = [
        (161.5, 56.5, 72.5), (155.0, 56.5, 72.0), (148.5, 57.0, 72.0), (142.0, 57.0, 72.0),
        (135.5, 57.5, 72.5), (129.0, 57.5, 73.0), (122.5, 57.5, 73.5), (116.0, 57.5, 74.0),
        (109.5, 57.5, 74.5), (103.0, 57.5, 74.5), (96.5, 57.5, 75.0), (90.0, 57.5, 74.5),
        (83.5, 57.5, 74.0), (77.0, 57.5, 73.5), (70.5, 57.5, 73.5), (60.5, 57.5, 73.0),
        (56.0, 57.5, 72.5), (51.5, 57.5, 72.0), (47.0, 57.5, 71.5), (42.5, 57.5, 71.0),
        (38.5, 58.0, 70.0),
    ]
    for i, (ang, r0, r1) in enumerate(l1_out_specs, start=1):
        _add_radial_stack(tb, f"stk-l1-out-{i:02d}", r0, r1, ang, width_ft=2.0, notes=f"L1 Outer Stack Range #{i} ({ang:.1f}°)")

    keep = [p for p in record.get("primitives", []) if p.get("detail_id") != "PLAN/F3"]
    record["primitives"] = tb.items + keep


# ---------------------------------------------------------------------------
# Wave 2 — Building Sections (13-a13) & Exterior Elevations (11-a11, 12-a12)
# ---------------------------------------------------------------------------


def _add_elevation_window_band(
    tb: TraceBuilder,
    prefix: str,
    u0: float,
    u1: float,
    v0: float,
    v1: float,
    n_bays: int,
    *,
    slats: bool = False,
    notes: str = "Window ribbon",
) -> None:
    """Draw a continuous architectural window band with vertical mullions (or wood slats)."""
    tb.add(f"{prefix}-frame", "curtain_glazing", rect_poly(u0, v0, u1, v1), closed=True, fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-ELEV-GLAZ", notes=notes)
    for k in range(1, n_bays):
        uk = u0 + (u1 - u0) * (k / n_bays)
        tb.add(f"{prefix}-m{k:02d}", "curtain_glazing", _pts_r([(uk, v0), (uk, v1)]), fabrica_material_id=MAT_WOOD_STRUCT if slats else MAT_GLASS, ingetrazo_layer="L-ELEV-MULL", notes=notes)


def build_13_a13(record: dict[str, Any]) -> None:
    """Trace Building Sections A-A & B-B (13-a13) with full vertical slabs, footings, walls & scoop."""
    for det in record["details"]:
        did = det["detail_id"]
        if did == "SEC_BB/A13":
            det["origin_px"] = [416.8, 149.0]
            det["px_per_ft_x"] = 3.394
            det["px_per_ft_y"] = 3.380
            det["rot_deg"] = -0.1
            det["status"] = "traced"
        elif did == "SEC_AA/A13":
            det["origin_px"] = [424.5, 520.0]
            det["px_per_ft_x"] = 3.395
            det["px_per_ft_y"] = 3.380
            det["rot_deg"] = -0.1
            det["status"] = "traced"
    _reconcile_measured_facts(record, "SEC_BB/A13", 3.394, 3.380)
    _reconcile_measured_facts(record, "SEC_AA/A13", 3.395, 3.380)

    # --- Section B-B (East-West along Y = -26.4', u = -X so East +62.4 is u=-62.4 on left, West -129.4 is u=+129.4 on right) ---
    tbb = TraceBuilder("a13bb", "SEC_BB/A13")
    for z, lbl in ((-28.5, "L1 -28.5'"), (-14.0, "L2 -14.0'"), (0.0, "L3 0.0'"), (1.333, "Lobby +1.33'"), (13.667, "Roof +13.67'"), (19.28, "Aud +19.28'")):
        tbb.add(f"dat-{lbl.split()[0].lower()}", "datum_line", _pts_r([(-64.0, z), (131.0, z)]), ingetrazo_layer="L-ANNO-DAT", notes=f"Datum {lbl}")
    tbb.add("sec-aa-cut", "section_cut", _pts_r([(14.0, -34.0), (14.0, 22.0)]), ingetrazo_layer="L-ANNO-SEC", notes="Section A-A cut reference", label="A-A")

    # Continuous concrete slabs (L2 slab spans Auditorium..West Wing, L3 slab & Lobby raised slab, L1 core stair pit)
    tbb.wall_poly("bb-l2-slab", rect_poly(-62.4, -14.7, 129.4, -14.0), "Level 2 structural concrete slab", mat=MAT_CONC, kind="structural_slab", thick_in=8.5)
    tbb.wall_poly("bb-l3-slab-aud", rect_poly(-62.4, -0.75, -18.5, 0.0), "Rare Book / Auditorium floor slab", mat=MAT_CONC, kind="structural_slab", thick_in=9.0)
    tbb.wall_poly("bb-l3-slab-lobby", rect_poly(-18.5, 0.55, 34.0, 1.33), "Main Lobby elevated floor slab (+1'-4\")", mat=MAT_CONC, kind="structural_slab", thick_in=9.0)
    tbb.wall_poly("bb-l3-slab-w", rect_poly(34.0, -0.75, 129.4, 0.0), "West Wing / Corridor Level 3 concrete slab", mat=MAT_CONC, kind="structural_slab", thick_in=9.0)
    tbb.wall_poly("bb-l1-stair-slab", rect_poly(65.5, -29.3, 80.5, -28.5), "Level 1 Service Core / Stair #4 base slab", mat=MAT_CONC, kind="structural_slab", thick_in=9.5)

    # Roof slabs & Rare Book Terrace
    tbb.wall_poly("bb-roof-aud", rect_poly(-62.4, 18.2, -19.2, 19.3), "Rare Book Vault & Roof Terrace high roof", mat=MAT_CONC, kind="structural_slab", thick_in=13.0)
    tbb.wall_poly("bb-roof-aud-low", rect_poly(-62.4, 12.2, -25.0, 13.0), "Rare Book Vault ceiling concrete slab", mat=MAT_CONC, kind="structural_slab", thick_in=9.5)
    tbb.wall_poly("bb-roof-main", rect_poly(-14.0, 13.0, 129.4, 14.0), "Main South Wing flat roof steel & concrete deck", mat=MAT_STEEL, kind="structural_member", thick_in=12.0)

    # Vertical exterior/core concrete & brick walls
    for slug, u0, u1, z0, z1, mat in (
        ("bb-wall-east", -62.4, -61.2, -14.7, 19.3, MAT_BRICK),
        ("bb-wall-aud-step", -25.5, -24.5, -0.75, 19.3, MAT_BRICK),
        ("bb-wall-lobby-e", -19.2, -18.0, -14.7, 19.3, MAT_CONC),
        ("bb-wall-st4-e", 66.0, 66.8, -29.3, 14.0, MAT_CONC),
        ("bb-wall-st4-w", 74.3, 75.1, -29.3, 14.0, MAT_CONC),
        ("bb-wall-elev-w", 79.5, 80.3, -29.3, 14.0, MAT_CONC),
        ("bb-wall-west", 128.3, 129.4, -14.7, 14.0, MAT_BRICK),
    ):
        tbb.wall_poly(slug, rect_poly(u0, z0, u1, z1), f"Section B-B vertical wall {slug}", mat=mat, thick_in=12.0)

    # Perimeter caissons / foundation piers below L2 mechanical level
    for k, ux in enumerate((-61.8, -42.0, -24.8, -14.0, 10.0, 35.0, 58.0, 100.0, 128.8), start=1):
        tbb.wall_poly(f"bb-pier-{k}", rect_poly(ux - 0.75, -28.5, ux + 0.75, -14.7), f"Section B-B Sub-basement concrete caisson #{k}", mat=MAT_CONC, thick_in=18.0)

    # Lobby glazing & interior doors
    _add_elevation_window_band(tbb, "bb-lobby-glz", -14.0, 32.0, 1.33, 11.8, 7, notes="Lobby interior/entry glazing bays")
    # 5 Conical dome skylights visible along B-B roof
    for k, su in enumerate((-1.5, 16.5, 62.0, 81.5, 108.0), start=1):
        tbb.add(f"bb-skylight-{k}", "window_opening", _pts_r([(su - 2.2, 14.0), (su - 1.5, 17.5), (su + 1.5, 17.5), (su + 2.2, 14.0)]), closed=True, fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-ROOF-SKY", notes=f"Conical Roof Skylight #{k}")

    # --- Section A-A (North-South along X = -11.2', u = +Y so South Canopy -68.2 on left, North Wall +84.7 on right) ---
    tba = TraceBuilder("a13aa", "SEC_AA/A13")
    for z, lbl in ((-44.0, "Ftg -44.0'"), (-28.5, "L1 -28.5'"), (-14.0, "L2 -14.0'"), (0.0, "L3 0.0'"), (11.333, "Ceil +11.33'"), (15.0, "SPara +15.0'"), (17.95, "NPara +17.95'"), (20.25, "Ridge +20.25'")):
        tba.add(f"dat-{lbl.split()[0].lower()}", "datum_line", _pts_r([(-70.0, z), (88.0, z)]), ingetrazo_layer="L-ANNO-DAT", notes=f"Datum {lbl}")
    tba.add("wp3-grid6", "grid_line", _pts_r([(0.0, -45.0), (0.0, 22.0)]), ingetrazo_layer="L-ANNO-GRID", notes="WP #3 / Grid 6 Axis", label="WP3")

    # Stepped floor slabs + footing foundations + crawl space slab
    tba.wall_poly("aa-l1-slab", rect_poly(0.0, -29.3, 84.5, -28.5), "Level 1 Stack Room Slab (-28'-6\")", mat=MAT_CONC, kind="structural_slab", thick_in=9.5)
    tba.wall_poly("aa-l2-slab", rect_poly(-25.5, -14.8, 84.5, -14.0), "Level 2 Mezzanine & Mechanical Slab (-14'-0\")", mat=MAT_CONC, kind="structural_slab", thick_in=9.5)
    tba.wall_poly("aa-mezz-well", rect_poly(26.5, -6.2, 44.5, -5.33), "Lower Reading Well Stepped Deck (-5'-4\")", mat=MAT_CONC, kind="structural_slab", thick_in=10.0)
    tba.wall_poly("aa-l3-north", rect_poly(44.5, -0.8, 84.5, 0.0), "Level 3 North Reading Room Floor Slab (0'-0\")", mat=MAT_CONC, kind="structural_slab", thick_in=9.5)
    tba.wall_poly("aa-l3-lobby", rect_poly(-52.5, 0.5, 25.0, 1.33), "Lobby & Control Desk Slab (+1'-4\")", mat=MAT_CONC, kind="structural_slab", thick_in=9.5)

    # Vertical walls: South Lobby wall (Grid 2), Mechanical Retaining wall (WP3), Inner Core Pentagonal wall (R=32), North 3-story Curtain/Concrete Wall
    for slug, u0, u1, z0, z1, mat in (
        ("aa-wall-grid2", -52.5, -51.4, -3.5, 15.2, MAT_BRICK),
        ("aa-wall-ret-mid", -26.5, -25.5, -15.5, 0.5, MAT_CONC),
        ("aa-wall-ret-wp3", -1.0, 0.0, -31.0, 1.33, MAT_CONC),
        ("aa-wall-core-well", 26.0, 27.0, -32.0, -5.33, MAT_CONC),
        ("aa-wall-north-l1", 79.8, 80.8, -44.0, -14.0, MAT_CONC),
        ("aa-wall-north-l23", 83.6, 84.6, -14.8, 17.95, MAT_BRICK),
    ):
        tba.wall_poly(slug, rect_poly(u0, z0, u1, z1), f"Section A-A Vertical Wall {slug}", mat=mat, thick_in=12.0)

    # South Entry Canopy profile (u = -68.2 .. -52.5)
    tba.wall_poly("aa-canopy-deck", rect_poly(-68.2, 10.2, -52.5, 11.1), "South Entry Canopy Roof Deck (+10'-10\")", mat=MAT_WOOD_STRUCT, thick_in=10.0)
    tba.wall_poly("aa-canopy-col-s", rect_poly(-67.2, 0.0, -66.5, 10.2), "South Entry Canopy 5\" Pipe Column", mat=MAT_STEEL, kind="structural_member", thick_in=6.0)
    tba.wall_poly("aa-canopy-col-n", rect_poly(-54.8, 0.0, -54.1, 10.2), "Entry Canopy North 5\" Pipe Column", mat=MAT_STEEL, kind="structural_member", thick_in=6.0)

    # North Reading Room Ceiling + Iconic Parabolic Daylight Scoop Vault + Sloped Wire-Glass Skylight + South Roof
    tba.wall_poly("aa-roof-south", rect_poly(-52.5, 13.0, 25.0, 14.0), "South Wing Roof Framing & Slab", mat=MAT_STEEL, kind="structural_member", thick_in=12.0)
    tba.add("aa-ceiling-fan", "roof_profile", _pts_r([(44.0, 11.33), (78.0, 11.33), (84.0, 14.2)]), fabrica_material_id=MAT_GYPSUM, ingetrazo_layer="L-SECT-CEIL", notes="Level 3 Fan Ceiling & Sloped North Eave Soffit")
    tba.add("aa-roof-north-slope", "roof_profile", _pts_r([(42.5, 16.5), (84.6, 17.95)]), fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-SECT-ROOF", notes="North Fan Sloped Copper Roof & Parapet")
    # Parabolic lath-and-plaster acoustic cove from u=27 (ceiling) curving smoothly up to u=32.5, z=20.25 (scoop ridge)
    cove_pts = [(27.0 + 5.5 * (1.0 - math.cos(t)), 11.33 + 8.92 * math.sin(t)) for t in [i * (math.pi * 0.5) / 14 for i in range(15)]]
    tba.add("aa-scoop-cove", "roof_profile", _pts_r(cove_pts), fabrica_material_id=MAT_GYPSUM, ingetrazo_layer="L-SECT-SCOOP", notes="North Daylight Scoop Parabolic Plaster Cove")
    tba.add("aa-scoop-skylight", "curtain_glazing", _pts_r([(32.5, 20.25), (42.5, 16.5), (42.5, 11.33)]), fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-SECT-SKYLIGHT", notes="Daylight Scoop North Sloped Skylight & Light Curb")

    # Conical skylights above Lobby + Control Counter + North Window Bands + Hillside Grade Line
    for k, su in enumerate((-37.0, -25.0, 3.5), start=1):
        tba.add(f"aa-skylight-{k}", "window_opening", _pts_r([(su - 2.0, 14.0), (su - 1.4, 17.2), (su + 1.4, 17.2), (su + 2.0, 14.0)]), closed=True, fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-ROOF-SKY", notes=f"Lobby/Core Conical Skylight #{k}")
    tba.add("aa-control-desk", "millwork_outline", rect_poly(-2.5, 1.33, 14.0, 4.4), closed=True, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes="Main Level 3 Control Counter Section")
    _add_elevation_window_band(tba, "aa-north-win-l3", 83.6, 84.6, 4.5, 11.2, 1, notes="North L3 Clerestory Window Cut")
    _add_elevation_window_band(tba, "aa-north-win-l2", 83.6, 84.6, -10.5, -4.0, 1, notes="North L2 Window Cut")
    _add_elevation_window_band(tba, "aa-north-win-l1", 79.8, 80.8, -22.5, -18.0, 1, notes="North L1 Clerestory Window Cut")
    tba.add("aa-grade-profile", "datum_line", _pts_r([(-70.0, -0.5), (-46.0, -1.0), (-22.0, -14.5), (1.0, -29.2), (45.0, -32.5), (80.5, -31.0), (110.0, -39.0)]), ingetrazo_layer="L-SITE-GRADE", notes="Existing / Finish Hillside Excavation & Grade Profile")

    keep = [p for p in record.get("primitives", []) if p.get("detail_id") not in {"SEC_BB/A13", "SEC_AA/A13"}]
    record["primitives"] = tbb.items + tba.items + keep


def build_11_a11(record: dict[str, Any]) -> None:
    """Trace East & West Exterior Elevations (11-a11: EAST/A11, WEST/A11) at 1/8\"=1'-0\"."""
    for det in record["details"]:
        did = det["detail_id"]
        if did == "EAST/A11":
            det["origin_px"] = [474.0, 122.0]
            det["px_per_ft_x"] = 3.39
            det["px_per_ft_y"] = 3.36
            det["status"] = "traced"
        elif did == "WEST/A11":
            det["origin_px"] = [568.0, 349.0]
            det["px_per_ft_x"] = 3.39
            det["px_per_ft_y"] = 3.36
            det["status"] = "traced"
    _reconcile_measured_facts(record, "EAST/A11", 3.39, 3.36)
    _reconcile_measured_facts(record, "WEST/A11", 3.39, 3.36)

    # --- EAST/A11 (u = +Y: South Grid 1 = -61.0 on left, North WP8 = +89.4 on right) ---
    tbe = TraceBuilder("a11e", "EAST/A11")
    for z, lbl in ((-28.5, "L1"), (-14.0, "L2"), (0.0, "L3"), (15.0, "SPara"), (17.95, "NPara"), (20.25, "Ridge")):
        tbe.add(f"dat-{lbl.lower()}", "datum_line", _pts_r([(-64.0, z), (92.0, z)]), ingetrazo_layer="L-ANNO-DAT", notes=f"East Elev {lbl}")
    tbe.add("grid-6", "grid_line", _pts_r([(0.0, -32.0), (0.0, 22.0)]), ingetrazo_layer="L-ANNO-GRID", notes="Grid 6 Axis", label="6")
    tbe.add("grid-1", "grid_line", _pts_r([(-61.0, -32.0), (-61.0, 22.0)]), ingetrazo_layer="L-ANNO-GRID", notes="Grid 1 South Wall", label="1")

    # Massing silhouettes: South Rare Book Wing (-61..-8, +1.3..+19.3), Lounge & Fan (-8..+84.5, -28.5..+17.95)
    tbe.wall_poly("e-aud-masonry", rect_poly(-61.0, 1.33, -7.8, 15.2), "Auditorium / Workroom East Brick Massing", mat=MAT_BRICK, thick_in=12.0)
    tbe.wall_poly("e-aud-terrace", rect_poly(-24.0, 15.2, -9.0, 19.3), "Rare Book Roof Terrace Parapet Massing", mat=MAT_BRICK, thick_in=12.0)
    tbe.wall_poly("e-fan-upper", rect_poly(-7.8, -14.0, 84.5, 17.95), "East Periodical Lounge & Fan Curve Brick Massing", mat=MAT_BRICK, thick_in=12.0)
    tbe.wall_poly("e-fan-l1", rect_poly(22.0, -28.5, 76.0, -14.0), "Level 1 Exposed Board-Formed Concrete Retaining Base", mat=MAT_CONC, thick_in=12.0)
    tbe.wall_poly("e-hcol-d-mask", rect_poly(74.0, -14.0, 84.5, 17.95), "East Prow WP #10 / H-Column D Brick Pier", mat=MAT_BRICK, thick_in=14.0)

    # Ribbon Windows & Vertical Wood-Slat Sunscreens
    _add_elevation_window_band(tbe, "e-aud-win", -46.0, -23.0, 6.0, 12.2, 6, slats=True, notes="Rare Book & Meeting Room East Window & Wood Screen")
    _add_elevation_window_band(tbe, "e-lounge-l3-win", -6.0, 34.0, 4.5, 14.5, 12, slats=False, notes="Periodical Lounge Level 3 Window Wall")
    _add_elevation_window_band(tbe, "e-lounge-l2-win", 8.0, 34.0, -10.5, -5.0, 7, slats=True, notes="Benedictina Level 2 Window Band")
    _add_elevation_window_band(tbe, "e-north-l3-slat", 69.0, 82.0, 8.2, 16.5, 8, slats=True, notes="North-East Clerestory & Wood Slat Screen")
    _add_elevation_window_band(tbe, "e-north-l2-slat", 68.0, 82.0, -11.0, -4.5, 8, slats=True, notes="North-East Level 2 Window & Wood Slat Screen")
    _add_elevation_window_band(tbe, "e-north-l1-win", 64.0, 74.0, -20.5, -16.8, 5, notes="Level 1 East Clerestory Windows")

    # Daylight scoop & hillside grade
    tbe.add("e-scoop-roof", "roof_profile", _pts_r([(16.0, 17.95), (22.0, 20.25), (36.5, 20.25), (39.5, 17.95)]), closed=True, fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-ELEV-ROOF", notes="North Daylight Scoop Copper & Glazed Gable")
    tbe.add("e-grade", "datum_line", _pts_r([(-68.0, 1.3), (-34.0, 1.3), (-10.0, -11.5), (34.0, -28.8), (85.0, -29.2), (96.0, -34.0)]), ingetrazo_layer="L-SITE-GRADE", notes="East Hillside Finish Grade Line")

    # --- WEST/A11 (u = -Y: North WP6 = -89.4 on left, South Canopy = +68.2 on right) ---
    tbw = TraceBuilder("a11w", "WEST/A11")
    for z, lbl in ((-28.5, "L1"), (-14.0, "L2"), (0.0, "L3"), (15.0, "SPara"), (17.95, "NPara"), (20.25, "Ridge")):
        tbw.add(f"dat-{lbl.lower()}", "datum_line", _pts_r([(-92.0, z), (70.0, z)]), ingetrazo_layer="L-ANNO-DAT", notes=f"West Elev {lbl}")
    tbw.add("grid-6", "grid_line", _pts_r([(0.0, -32.0), (0.0, 22.0)]), ingetrazo_layer="L-ANNO-GRID", notes="Grid 6 Axis", label="6")

    # Massing silhouettes: Fan West Facade (-84..-13.8), West Wing (-13.8..+30.7), South Lobby Step (+30.7..+51.7), Canopy (+51.7..+68.2)
    tbw.wall_poly("w-fan-upper", rect_poly(-83.5, -14.0, -13.8, 17.95), "West Fan Curve Brick Upper Facade", mat=MAT_BRICK, thick_in=12.0)
    tbw.wall_poly("w-fan-l1", rect_poly(-75.5, -28.5, -16.0, -14.0), "West Fan Level 1 Concrete Base", mat=MAT_CONC, thick_in=12.0)
    tbw.wall_poly("w-wing-brick", rect_poly(-13.8, -14.0, 30.7, 15.0), "West Wing Brick Massing (Grid 6 to Grid 3)", mat=MAT_BRICK, thick_in=12.0)
    tbw.wall_poly("w-south-step", rect_poly(30.7, -3.0, 51.7, 15.0), "West Entry Return Brick Wall (Grid 3 to Grid 2)", mat=MAT_BRICK, thick_in=12.0)
    tbw.wall_poly("w-penthouse-core", rect_poly(7.0, 15.0, 18.0, 21.0), "Elevator & Mechanical Penthouse Roof Housing", mat=MAT_CONC, thick_in=12.0)

    # Ribbon Clerestory + Carrel Windows + Wood Slat Screens + L1 Clerestory
    _add_elevation_window_band(tbw, "w-clerestory-bc", -82.5, -60.0, 9.0, 15.8, 10, slats=True, notes="West Bay B-C North Clerestory & Wood Slats")
    _add_elevation_window_band(tbw, "w-clerestory-ab", -56.0, -16.0, 9.0, 15.8, 16, slats=True, notes="West Bay A-B Clerestory & Wood Slats")
    _add_elevation_window_band(tbw, "w-carrel-bc", -80.0, -61.5, -10.5, -3.8, 6, slats=True, notes="Level 2 West Reading Window Band (B-C)")
    _add_elevation_window_band(tbw, "w-carrel-ab", -52.0, -19.0, -10.5, -3.8, 10, slats=True, notes="Level 2 West Reading Window Band (A-B)")
    _add_elevation_window_band(tbw, "w-l1-clerestory", -72.0, -25.0, -20.5, -17.0, 10, notes="Level 1 Concrete Base Window Ribbon")

    # Canopy & Roof Scoop & West Wing Stair Grade
    tbw.wall_poly("w-canopy-deck", rect_poly(51.7, 10.2, 68.2, 11.1), "South Entry Canopy Profile on West Elevation", mat=MAT_WOOD_STRUCT, thick_in=10.0)
    tbw.wall_poly("w-canopy-col", rect_poly(66.5, 1.33, 67.2, 10.2), "Entry Canopy 5\" Pipe Column", mat=MAT_STEEL, kind="structural_member", thick_in=6.0)
    tbw.add("w-scoop-roof", "roof_profile", _pts_r([(-41.0, 17.95), (-35.0, 20.25), (-18.0, 20.25), (-15.0, 17.95)]), closed=True, fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-ELEV-ROOF", notes="North Daylight Scoop Profile from West")
    tbw.add("w-grade", "datum_line", _pts_r([(-92.0, -35.0), (-75.0, -29.0), (-24.0, -29.0), (26.0, -14.0), (54.0, 1.3), (70.0, 1.3)]), ingetrazo_layer="L-SITE-GRADE", notes="West Hillside Finish Grade Line")

    keep = [p for p in record.get("primitives", []) if p.get("detail_id") not in {"EAST/A11", "WEST/A11"}]
    record["primitives"] = tbe.items + tbw.items + keep


def build_12_a12(record: dict[str, Any]) -> None:
    """Trace South & North Exterior Elevations (12-a12: SOUTH/A12, NORTH/A12) at 1/8\"=1'-0\"."""
    for det in record["details"]:
        did = det["detail_id"]
        if did == "SOUTH/A12":
            det["origin_px"] = [667.5, 150.5]
            det["px_per_ft_x"] = 3.404
            det["px_per_ft_y"] = 3.36
            det["status"] = "traced"
        elif did == "NORTH/A12":
            det["origin_px"] = [473.0, 325.0]
            det["px_per_ft_x"] = 3.39
            det["px_per_ft_y"] = 3.36
            det["status"] = "traced"
    _reconcile_measured_facts(record, "SOUTH/A12", 3.404, 3.36)
    _reconcile_measured_facts(record, "NORTH/A12", 3.39, 3.36)

    # --- SOUTH/A12 (u = +X: West -129.4 on left, East +62.4 on right) ---
    tbs = TraceBuilder("a12s", "SOUTH/A12")
    for z, lbl in ((0.0, "L3"), (1.333, "Lobby"), (10.833, "Canopy"), (15.0, "SPara"), (19.28, "AudPara")):
        tbs.add(f"dat-{lbl.lower()}", "datum_line", _pts_r([(-132.0, z), (65.0, z)]), ingetrazo_layer="L-ANNO-DAT", notes=f"South Elev {lbl}")
    tbs.add("bounds-w", "grid_line", _pts_r([(-129.417, -4.0), (-129.417, 22.0)]), ingetrazo_layer="L-ANNO-GRID", notes="West Wing Outer Face")
    tbs.add("bounds-e", "grid_line", _pts_r([(62.417, -4.0), (62.417, 22.0)]), ingetrazo_layer="L-ANNO-GRID", notes="Auditorium East Face")

    # Massing: West Wing (-129.4..-91.2, 1.3..15.0), Central South Wall (-91.2..19.2, 1.3..15.0), Auditorium (+19.2..+62.4, 1.3..19.3)
    tbs.wall_poly("s-west-wing", rect_poly(-129.4, 1.33, -91.2, 15.0), "West Wing South Brick Elevation", mat=MAT_BRICK, thick_in=12.0)
    tbs.wall_poly("s-main-brick", rect_poly(-91.2, 1.33, 19.2, 15.0), "Main South Wall Brick Masonry", mat=MAT_BRICK, thick_in=12.0)
    tbs.wall_poly("s-aud-brick", rect_poly(19.2, 1.33, 62.4, 19.28), "Rare Book / Auditorium High Brick Massing", mat=MAT_BRICK, thick_in=12.0)

    # Ribbon Windows & Wood Screens on South Facade
    _add_elevation_window_band(tbs, "s-off-win", -84.0, -40.0, 5.5, 11.2, 10, slats=True, notes="South Office & Lounge Ribbon Window & Wood Screen")
    _add_elevation_window_band(tbs, "s-lobby-win", -26.0, 12.0, 1.33, 11.0, 8, notes="Main Entrance Glazed Lobby Curtain Wall")
    _add_elevation_window_band(tbs, "s-aud-win", 23.0, 50.0, 11.0, 16.5, 7, slats=True, notes="Rare Book / Meeting Room South High Window")

    # Entry Canopy + 5" Pipe Columns + Roof Conical Skylights + Scoop Behind
    tbs.wall_poly("s-canopy-fascia", rect_poly(-18.5, 9.8, 0.5, 10.9), "South Entry Canopy Copper Fascia (-17.5' to -0.5')", mat=MAT_WOOD_STRUCT, thick_in=13.0)
    tbs.wall_poly("s-canopy-col-w", rect_poly(-17.2, 1.33, -16.6, 9.8), "Canopy West 5\" Pipe Column", mat=MAT_STEEL, kind="structural_member", thick_in=6.0)
    tbs.wall_poly("s-canopy-col-e", rect_poly(-1.4, 1.33, -0.8, 9.8), "Canopy East 5\" Pipe Column", mat=MAT_STEEL, kind="structural_member", thick_in=6.0)
    tbs.add("s-scoop-ridge", "roof_profile", _pts_r([(-28.0, 15.0), (-23.0, 20.25), (16.0, 20.25), (19.2, 15.0)]), ingetrazo_layer="L-ELEV-ROOF", notes="North Daylight Scoop Copper Peak Behind")
    for k, su in enumerate((-108.0, -82.0, -61.0, -37.0, -14.0, 8.0), start=1):
        tbs.add(f"s-conical-{k}", "window_opening", _pts_r([(su - 1.6, 15.0), (su - 1.0, 17.8), (su + 1.0, 17.8), (su + 1.6, 15.0)]), closed=True, fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-ROOF-SKY", notes=f"South Roof Conical Skylight #{k}")

    # --- NORTH/A12 (u = -X: East WP10 = -96.3 on left, WP8 = -42.6, WP6 = +14.8, WP5 = +63.6, WP4 = +89.0, West = +129.4 on right) ---
    tbn = TraceBuilder("a12n", "NORTH/A12")
    for z, lbl in ((-28.5, "L1"), (-14.0, "L2"), (0.0, "L3"), (15.0, "SPara"), (17.95, "NPara"), (20.25, "Ridge")):
        tbn.add(f"dat-{lbl.lower()}", "datum_line", _pts_r([(-98.0, z), (132.0, z)]), ingetrazo_layer="L-ANNO-DAT", notes=f"North Elev {lbl}")

    # Architectural Massing: Fan Bays (-96.3..+89.0) & West Wing (+89.0..+129.4)
    tbn.wall_poly("n-fan-brick", rect_poly(-96.3, -14.0, 89.0, 17.95), "North Fan Faceted Brick Facade (WP #10 to WP #4)", mat=MAT_BRICK, thick_in=12.0)
    tbn.wall_poly("n-fan-l1-conc", rect_poly(-87.0, -28.5, 81.0, -14.0), "North Level 1 Exposed Board-Formed Concrete Wall", mat=MAT_CONC, thick_in=12.0)
    tbn.wall_poly("n-west-wing", rect_poly(89.0, -14.0, 129.4, 15.0), "West Wing North Brick Facade (+89.0' to +129.4')", mat=MAT_BRICK, thick_in=12.0)

    # 3 Prominent Brick-Veneered H-Column Piers (WP8 @ -42.6, WP6 @ +14.8, WP5 @ +63.6) + WP10 East & WP4 West Prows
    for k, hu in enumerate((-42.6, 14.8, 63.6), start=1):
        tbn.wall_poly(f"n-hcol-pier-{k}", rect_poly(hu - 4.2, -14.0, hu + 4.2, 17.95), f"North H-Column Pier #{4-k} Brick Projection", mat=MAT_BRICK, kind="h_column", thick_in=14.0)

    # Faceted Ribbon Windows: L3 Clerestory + L2 Carrel Band + L1 Exposed Concrete Clerestory across all 4 bays
    north_bays_u = [(-93.0, -47.0, 10), (-38.0, 10.5, 11), (19.0, 59.0, 10), (67.5, 87.5, 7)]
    for b_idx, (u0, u1, nb) in enumerate(north_bays_u, start=1):
        _add_elevation_window_band(tbn, f"n-l3-clere-b{b_idx}", u0, u1, 9.2, 15.6, nb, slats=True, notes=f"North L3 Clerestory & Copper/Wood Fins Bay #{b_idx}")
        _add_elevation_window_band(tbn, f"n-l2-band-b{b_idx}", u0, u1, -10.5, -3.8, nb, slats=(b_idx >= 3), notes=f"North L2 Reading Room Window Band Bay #{b_idx}")
        _add_elevation_window_band(tbn, f"n-l1-band-b{b_idx}", u0 + 4.0, u1 - 2.0, -20.5, -17.0, max(4, nb // 2), notes=f"North L1 Concrete Clerestory Ribbon Bay #{b_idx}")

    # West wing north windows & North Daylight Scoop monitor rising behind WP8..WP5
    _add_elevation_window_band(tbn, "n-ww-l3-win", 93.0, 112.0, 5.5, 11.2, 4, notes="West Wing Level 3 Window Band")
    _add_elevation_window_band(tbn, "n-ww-l2-win", 93.0, 108.0, -9.5, -4.5, 3, notes="West Wing Level 2 Window Band")
    tbn.add("n-scoop-skylight", "curtain_glazing", rect_poly(-45.0, 17.95, 45.0, 20.25), closed=True, fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-ELEV-ROOF", notes="North Daylight Scoop Sloped Wire-Glass Monitor (+20'-3\")")
    tbn.add("n-grade", "datum_line", _pts_r([(-98.0, -33.0), (-50.0, -32.0), (14.0, -31.5), (65.0, -28.8), (110.0, -19.0), (132.0, -14.0)]), ingetrazo_layer="L-SITE-GRADE", notes="North Hillside Stepped Grade Profile")

    keep = [p for p in record.get("primitives", []) if p.get("detail_id") not in {"SOUTH/A12", "NORTH/A12"}]
    record["primitives"] = tbs.items + tbn.items + keep


# ---------------------------------------------------------------------------
# Wave 3 — Wall Sections (17-a17, 18-a18), Roof Details (07-a7), Steel (47-s16)
# ---------------------------------------------------------------------------


def build_17_a17(record: dict[str, Any]) -> None:
    """Trace Typical Wall Sections 1/A17..5/A17 & PILASTER/A17 (17-a17) at 1/2\"=1'-0\"."""
    for det in record["details"]:
        did = det["detail_id"]
        if did == "1/A17":
            det["origin_px"] = [955.0, 285.0]
            det["px_per_ft_x"] = 13.78
            det["px_per_ft_y"] = 13.78
            det["status"] = "traced"
        elif did == "2/A17":
            det["origin_px"] = [698.0, 285.0]
            det["px_per_ft_x"] = 13.78
            det["px_per_ft_y"] = 13.78
            det["status"] = "traced"
        elif did == "3/A17":
            det["origin_px"] = [492.0, 285.0]
            det["px_per_ft_x"] = 13.78
            det["px_per_ft_y"] = 13.78
            det["status"] = "traced"
        elif did == "4/A17":
            det["origin_px"] = [232.0, 265.0]
            det["px_per_ft_x"] = 13.78
            det["px_per_ft_y"] = 13.78
            det["status"] = "traced"
        elif did == "5/A17":
            det["origin_px"] = [180.0, 683.4]
            det["px_per_ft_x"] = 13.78
            det["px_per_ft_y"] = 13.78
            det["status"] = "traced"
        elif did == "PILASTER/A17":
            det["origin_px"] = [920.0, 622.0]
            det["px_per_ft_x"] = 40.5
            det["px_per_ft_y"] = 40.5
            det["status"] = "traced"
    _reconcile_measured_facts(record, "1/A17", 13.78, 13.78)

    items: list[dict[str, Any]] = []

    # 1/A17 — 3-Story North Curtain Wall Section (u=0 outer brick face, interior left u<0, v=+Z)
    tb1 = TraceBuilder("a17d1", "1/A17")
    for z, lbl in ((-28.5, "L1"), (-14.0, "L2"), (0.0, "L3"), (11.333, "Ceil"), (17.95, "NPara")):
        tb1.add(f"dat-{lbl.lower()}", "datum_line", _pts_r([(-11.5, z), (3.5, z)]), ingetrazo_layer="L-ANNO-DAT", notes=f"1/A17 {lbl}")
    tb1.wall_poly("footing", rect_poly(-4.5, -31.0, -0.8, -29.2), "North Wall Concrete Spread Footing", mat=MAT_CONC, thick_in=22.0)
    tb1.wall_poly("l1-wall", rect_poly(-3.8, -29.2, -2.5, -14.0), "Level 1 Exposed Concrete Retaining Wall (stepped back 2'-6\")", mat=MAT_CONC, thick_in=15.0)
    tb1.wall_poly("l2-spandrel", rect_poly(-1.1, -14.8, 0.0, -10.5), "Level 2 Exterior Brick Spandrel & Concrete Curb", mat=MAT_BRICK, thick_in=13.0)
    tb1.wall_poly("l3-spandrel", rect_poly(-1.1, -0.8, 0.0, 3.2), "Level 3 Brick Sill Wall & Concrete Edge Beam", mat=MAT_BRICK, thick_in=13.0)
    tb1.wall_poly("roof-parapet", rect_poly(-1.1, 14.5, 0.0, 17.95), "North Roof Coping Parapet & Steel Eave Cantilever", mat=MAT_BRICK, thick_in=13.0)
    tb1.wall_poly("slab-l1", rect_poly(-11.0, -29.2, -3.5, -28.5), "L1 Slab on Grade", mat=MAT_CONC, kind="structural_slab", thick_in=8.5)
    tb1.wall_poly("slab-l2", rect_poly(-11.0, -14.8, -0.8, -14.0), "L2 Structural Concrete Slab & Beam", mat=MAT_CONC, kind="structural_slab", thick_in=9.5)
    tb1.wall_poly("slab-l3", rect_poly(-11.0, -0.8, -0.8, 0.0), "L3 Reading Room Slab & Edge Girder", mat=MAT_CONC, kind="structural_slab", thick_in=9.5)
    tb1.wall_poly("roof-deck", rect_poly(-11.0, 11.33, 0.0, 15.6), "Cantilevered North Eave Steel & Wood Ceiling Deck", mat=MAT_WOOD_STRUCT, thick_in=10.0)
    tb1.add("win-l2", "curtain_glazing", rect_poly(-0.7, -10.5, -0.2, -3.8), closed=True, fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-SECT-GLAZ", notes="Level 2 Carrel Glazing Unit")
    tb1.add("win-l3", "curtain_glazing", rect_poly(-0.7, 9.2, -0.2, 14.5), closed=True, fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-SECT-GLAZ", notes="Level 3 North Clerestory Glazing")
    tb1.add("carrel-desk", "millwork_outline", rect_poly(-5.5, 0.0, -1.2, 2.5), closed=True, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes="North Perimeter Reading Desk")
    items.extend(tb1.items)

    # 2/A17 — East Wall Section (Periodical Lounge / Seminar)
    tb2 = TraceBuilder("a17d2", "2/A17")
    tb2.wall_poly("footing", rect_poly(-3.0, -22.0, 0.5, -20.0), "East Wall Concrete Footing", mat=MAT_CONC, thick_in=24.0)
    tb2.wall_poly("l12-wall", rect_poly(-1.2, -20.0, 0.0, -10.5), "East Foundation & Seminar Lower Wall", mat=MAT_CONC, thick_in=14.0)
    tb2.wall_poly("l23-spandrel", rect_poly(-1.1, -3.5, 0.0, 4.0), "Level 2/3 East Brick Spandrel", mat=MAT_BRICK, thick_in=13.0)
    tb2.wall_poly("parapet", rect_poly(-1.1, 13.8, 0.0, 17.95), "East Wall Parapet & Coping", mat=MAT_BRICK, thick_in=13.0)
    tb2.wall_poly("slab-l2", rect_poly(-8.5, -14.8, -1.0, -14.0), "Seminar L2 Concrete Slab", mat=MAT_CONC, kind="structural_slab", thick_in=9.0)
    tb2.wall_poly("slab-l3", rect_poly(-8.5, -0.8, -1.0, 0.0), "Periodical Lounge L3 Slab", mat=MAT_CONC, kind="structural_slab", thick_in=9.0)
    tb2.wall_poly("roof-deck", rect_poly(-8.5, 13.2, 0.0, 14.3), "Roof Framing & Metal Deck", mat=MAT_STEEL, thick_in=12.0)
    tb2.add("win-l2", "curtain_glazing", rect_poly(-0.7, -10.5, -0.2, -3.5), closed=True, fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-SECT-GLAZ", notes="Seminar East Glazing")
    tb2.add("win-l3", "curtain_glazing", rect_poly(-0.7, 4.0, -0.2, 13.2), closed=True, fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-SECT-GLAZ", notes="Periodical Lounge Curtain Glazing")
    items.extend(tb2.items)

    # 3/A17 — West Wing North & West Walls (Receiving / Bindery / Reproduction)
    tb3 = TraceBuilder("a17d3", "3/A17")
    tb3.wall_poly("footing", rect_poly(-2.5, -26.0, 1.0, -24.0), "West Wing Foundation Footing", mat=MAT_CONC, thick_in=24.0)
    tb3.wall_poly("wall-l12", rect_poly(-1.1, -24.0, 0.0, -10.0), "Bindery Concrete Retaining Wall", mat=MAT_CONC, thick_in=13.0)
    tb3.wall_poly("wall-l23", rect_poly(-1.1, -4.5, 0.0, 4.5), "West Wing Brick Wall", mat=MAT_BRICK, thick_in=13.0)
    tb3.wall_poly("parapet", rect_poly(-1.1, 13.8, 0.0, 15.0), "West Wing South/North Parapet", mat=MAT_BRICK, thick_in=13.0)
    tb3.wall_poly("slab-l2", rect_poly(-10.0, -14.8, -1.0, -14.0), "Receiving / Bindery L2 Concrete Slab", mat=MAT_CONC, kind="structural_slab", thick_in=9.0)
    tb3.wall_poly("slab-l3", rect_poly(-10.0, -0.8, -1.0, 0.0), "Reproduction / Cataloging L3 Slab", mat=MAT_CONC, kind="structural_slab", thick_in=9.0)
    tb3.wall_poly("roof", rect_poly(-10.0, 13.2, 0.0, 14.1), "West Wing Roof Slab", mat=MAT_STEEL, thick_in=10.5)
    tb3.add("win-l2", "curtain_glazing", rect_poly(-0.7, -10.0, -0.2, -4.5), closed=True, fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-SECT-GLAZ", notes="Bindery L2 Window")
    tb3.add("win-l3", "curtain_glazing", rect_poly(-0.7, 4.5, -0.2, 13.2), closed=True, fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-SECT-GLAZ", notes="Reproduction L3 Clerestory Window")
    items.extend(tb3.items)

    # 4/A17 — South & West Walls (Librarian & Staff)
    tb4 = TraceBuilder("a17d4", "4/A17")
    tb4.wall_poly("footing", rect_poly(-1.2, -5.0, 1.5, -1.0), "Grade Beam & Pier @ South Office Wall", mat=MAT_CONC, thick_in=18.0)
    tb4.wall_poly("sill-wall", rect_poly(0.0, 1.33, 1.1, 5.2), "South Wall Brick Sill Below Office Window", mat=MAT_BRICK, thick_in=13.0)
    tb4.wall_poly("parapet", rect_poly(0.0, 11.4, 1.1, 15.0), "South Wing Wall & Copper Parapet", mat=MAT_BRICK, thick_in=13.0)
    tb4.wall_poly("slab-lobby", rect_poly(0.5, 0.5, 7.5, 1.33), "Librarian / Staff Slab (+1'-4\")", mat=MAT_CONC, kind="structural_slab", thick_in=9.0)
    tb4.wall_poly("roof-deck", rect_poly(0.0, 13.2, 7.5, 14.0), "South Wing Roof Framing", mat=MAT_STEEL, thick_in=10.0)
    tb4.add("win-office", "curtain_glazing", rect_poly(0.2, 5.2, 0.7, 11.4), closed=True, fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-SECT-GLAZ", notes="South Office Window & Slat Unit")
    items.extend(tb4.items)

    # 5/A17 — Rare Book & Meeting Room (Auditorium) High Wall Section
    tb5 = TraceBuilder("a17d5", "5/A17")
    tb5.wall_poly("aud-base", rect_poly(-0.8, -1.5, 1.2, 6.2), "Rare Book Concrete & Brick Lower Wall", mat=MAT_BRICK, thick_in=14.0)
    tb5.wall_poly("aud-parapet", rect_poly(0.0, 16.2, 1.1, 19.28), "Rare Book High Terrace Brick Parapet (+19'-3\")", mat=MAT_BRICK, thick_in=13.0)
    tb5.wall_poly("aud-slab", rect_poly(0.8, 0.5, 9.0, 1.33), "Rare Book / Meeting Room Floor Slab", mat=MAT_CONC, kind="structural_slab", thick_in=9.5)
    tb5.wall_poly("aud-roof", rect_poly(0.5, 16.5, 9.0, 17.6), "Auditorium Sloped Roof Beam & Acoustic Soffit", mat=MAT_CONC, kind="structural_member", thick_in=13.0)
    tb5.add("aud-win", "curtain_glazing", rect_poly(0.2, 6.2, 0.7, 16.2), closed=True, fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-SECT-GLAZ", notes="Rare Book Room Clerestory & Slat Window")
    items.extend(tb5.items)

    # PILASTER/A17 — Exterior Pilaster Plan Detail (1-1/2"=1'-0")
    tbp = TraceBuilder("a17pil", "PILASTER/A17")
    tbp.wall_poly("pil-conc", rect_poly(-0.8, -0.5, 0.8, 0.6), "Reinforced Concrete Pilaster Core", mat=MAT_CONC, thick_in=14.0)
    tbp.wall_poly("pil-brick", rect_poly(-1.2, -0.9, 1.4, -0.5), "Flared Brick Facing Jamb Return", mat=MAT_BRICK, thick_in=5.0)
    items.extend(tbp.items)

    record["primitives"] = items


def build_18_a18(record: dict[str, Any]) -> None:
    """Trace South Wall & Daylight Scoop Sections (18-a18: 1/A18..7/A18) with high-detail CAD curves."""
    for det in record["details"]:
        did = det["detail_id"]
        if did == "3/A18":
            det["origin_px"] = [204.0, 293.7]
            det["px_per_ft_x"] = 20.8
            det["px_per_ft_y"] = 20.8
            det["status"] = "traced"
        elif did == "2/A18":
            det["origin_px"] = [450.0, 293.7]
            det["px_per_ft_x"] = 20.8
            det["px_per_ft_y"] = 20.8
            det["status"] = "traced"
        elif did == "1/A18":
            det["origin_px"] = [804.0, 293.7]
            det["px_per_ft_x"] = 20.8
            det["px_per_ft_y"] = 20.8
            det["status"] = "traced"
        elif did == "6/A18":
            det["origin_px"] = [186.0, 376.0]
            det["px_per_ft_x"] = 40.5
            det["px_per_ft_y"] = 40.5
            det["status"] = "traced"
        elif did == "7/A18":
            det["origin_px"] = [186.0, 626.0]
            det["px_per_ft_x"] = 40.5
            det["px_per_ft_y"] = 40.5
            det["status"] = "traced"
        elif did == "5/A18":
            det["origin_px"] = [396.0, 528.0]
            det["px_per_ft_x"] = 20.25
            det["px_per_ft_y"] = 20.25
            det["status"] = "traced"
        elif did == "4/A18":
            det["origin_px"] = [681.0, 613.0]
            det["px_per_ft_x"] = 22.05
            det["px_per_ft_y"] = 22.05
            det["status"] = "traced"

    items: list[dict[str, Any]] = []

    # Helper for 1/A18, 2/A18, 3/A18 South Wall Sections (u=0 outer brick face, v=Z ft)
    def add_south_wall_sec(did: str, slug_pre: str, has_lobby_door: bool = False, has_skylight: bool = False) -> None:
        tb = TraceBuilder(slug_pre, did)
        tb.wall_poly("grade-beam", rect_poly(-0.3, -1.5, 1.5, 0.7), "South Wall Concrete Grade Beam", mat=MAT_CONC, thick_in=18.0)
        tb.wall_poly("lobby-slab", rect_poly(0.8, 0.7, 5.8, 1.33), "Lobby Level Floor Slab (+1'-4\")", mat=MAT_CONC, kind="structural_slab", thick_in=7.5)
        tb.wall_poly("sill-brick", rect_poly(0.0, 1.33, 1.1, 2.2), "South Brick Sill Curb", mat=MAT_BRICK, thick_in=13.0)
        tb.wall_poly("head-brick", rect_poly(0.0, 11.4, 1.1, 15.0), "Upper South Wall Brick Fascia & Parapet (+15'-0\")", mat=MAT_BRICK, thick_in=13.0)
        tb.wall_poly("roof-deck", rect_poly(0.5, 11.6, 5.8, 12.6), "Roof Framing, Metal Deck & Lath/Plaster Soffit", mat=MAT_STEEL, thick_in=12.0)
        tb.add("curtain-glz", "curtain_glazing", rect_poly(0.25, 2.2, 0.65, 11.4), closed=True, fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-SECT-GLAZ", notes=f"{did} Aluminum Curtain Wall / Door Elevation")
        if has_lobby_door:
            tb.add("transom", "curtain_glazing", _pts_r([(0.25, 8.33), (5.5, 8.33)]), fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-SECT-GLAZ", notes="8'-4\" Lobby Entrance Door Transom Bar")
        if has_skylight:
            tb.add("conical-well", "window_opening", _pts_r([(2.5, 11.6), (3.1, 15.2), (4.7, 15.2), (5.3, 11.6)]), closed=True, fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-ROOF-SKY", notes="Conical Dome Skylight Well & Splayed Curb")
        items.extend(tb.items)

    add_south_wall_sec("3/A18", "a18d3")
    add_south_wall_sec("2/A18", "a18d2", has_lobby_door=True)
    add_south_wall_sec("1/A18", "a18d1", has_skylight=True)

    # 4/A18 — High-Detail Parabolic North Daylight Scoop Architectural Section (30+ primitives)
    tb4 = TraceBuilder("a18d4", "4/A18")
    tb4.add("ceiling-opening", "opening_span", _pts_r([[0.0, 0.0], [12.3333, 0.0]]), ingetrazo_layer="L-SECT-ANNO", notes="12'-4\" Ceiling Opening Span from Inner Scoop Face")
    # Parabolic acoustic lath & plaster vault (0,0) curving smoothly up to skylight crest (5.92, 8.33)
    vault_pts = [[_r(5.92 * (1.0 - math.cos(t))), _r(8.33 * math.sin(t))] for t in [i * (math.pi * 0.5) / 18 for i in range(19)]]
    tb4.add("plaster-vault-inner", "roof_profile", vault_pts, fabrica_material_id=MAT_GYPSUM, ingetrazo_layer="L-SECT-PLASTER", notes="3/4\" Lath & Plaster Acoustic Cove Inner Curve (R=7'-8\")")
    vault_out = [[_r(p[0] - 0.35), _r(p[1] + 0.15)] for p in vault_pts]
    tb4.wall_poly("plaster-cove-shell", vault_pts + list(reversed(vault_out)), "Curved Metal Furring & Plaster Acoustic Cove", mat=MAT_GYPSUM, thick_in=4.0)
    # Sloped Copper Monitor Roof & Zonolite Lightweight Concrete Fill over Metal Deck
    tb4.add("copper-roof-south", "roof_profile", _pts_r([(-5.2, 4.9), (6.1, 8.65)]), fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-SECT-ROOF", notes="16 oz Copper Standing-Seam Scoop Roof & 2\" Zonolite Fill")
    tb4.wall_poly("metal-deck-south", _pts_r([(-5.2, 3.6), (6.1, 8.35), (6.1, 8.0), (-5.2, 3.2)]), "1-1/2\" Steel Deck Supporting Copper Scoop", mat=MAT_STEEL, kind="structural_member", thick_in=4.0)
    # North Sloped Wire-Glass Skylight Assembly (6.1, 8.5) -> (12.33, 0.0)
    tb4.wall_poly("skylight-curb-top", rect_poly(5.4, 8.0, 6.5, 8.95), "Skylight Ridge Structural Curb & Copper Flashing", mat=MAT_STEEL, kind="structural_member", thick_in=8.0)
    tb4.add("skylight-glazing", "curtain_glazing", _pts_r([[6.05, 8.45], [12.333, 0.0]]), fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-SECT-SKYLIGHT", notes="North Sloped 1/4\" Wire-Glass Skylight Monitor")
    tb4.add("skylight-glazing-in", "curtain_glazing", _pts_r([[5.85, 8.15], [12.05, 0.0]]), fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-SECT-SKYLIGHT", notes="Skylight Aluminum Mullion Inner Chord")
    # Roof Steel Framing Beams (24WF68 / 18WF50 / 12WF27) & North Roof Deck beyond scoop
    tb4.wall_poly("beam-18wf50", rect_poly(-0.35, 3.4, 0.35, 4.9), "18WF50 / 24WF68 Daylight Scoop Support Girder", mat=MAT_STEEL, kind="structural_member", thick_in=8.4)
    tb4.wall_poly("beam-12wf27-mid", rect_poly(-3.8, 3.4, -3.2, 4.5), "12WF27 Monitor Roof Purlin", mat=MAT_STEEL, kind="structural_member", thick_in=6.5)
    tb4.wall_poly("north-fan-deck", rect_poly(9.0, 3.5, 14.5, 4.25), "North Fan Roof 1-1/2\" Steel Deck & Built-Up Roofing", mat=MAT_STEEL, thick_in=9.0)
    tb4.wall_poly("beam-north-ring", rect_poly(12.2, 2.2, 13.0, 3.8), "24WF68 North Skylight Ring Girder", mat=MAT_STEEL, kind="structural_member", thick_in=9.0)
    tb4.wall_poly("well-col-stub", rect_poly(-1.0, -2.5, 0.0, 0.2), "Concrete Well Column Support Edge", mat=MAT_CONC, thick_in=12.0)
    tb4.add("ceiling-cove-soffit", "roof_profile", _pts_r([(-6.5, 0.0), (0.0, 0.0)]), fabrica_material_id=MAT_GYPSUM, ingetrazo_layer="L-SECT-CEIL", notes="Level 3 Acoustic Plaster Ceiling Soffit")
    items.extend(tb4.items)

    # 5/A18 — Typical Well Wall / Column Skylight Section (u=-3..+3, v=-3..+8)
    tb5 = TraceBuilder("a18d5", "5/A18")
    tb5.wall_poly("well-wall", rect_poly(-1.8, -2.0, -0.6, 5.2), "Skylight Well Curb & Lath/Plaster Wall", mat=MAT_GYPSUM, thick_in=12.0)
    tb5.wall_poly("hdr-24wf68", rect_poly(-0.7, -2.5, 0.7, -0.5), "24WF68 Girder Plastered Soffit", mat=MAT_STEEL, kind="structural_member", thick_in=9.0)
    tb5.wall_poly("top-cap", rect_poly(-1.9, 5.2, 1.8, 5.8), "Skylight Roof Edge Coping", mat=MAT_STEEL, thick_in=6.0)
    items.extend(tb5.items)

    # 6/A18 & 7/A18 — Copper Fascia Detail & Corner Plan Detail (1-1/2"=1'-0")
    tb6 = TraceBuilder("a18d6", "6/A18")
    tb6.wall_poly("fascia-stud", rect_poly(0.0, -3.5, 0.7, 0.0), "16 oz Copper Standing-Seam Fascia & 16 Ga. Steel Studs", mat=MAT_STEEL, thick_in=8.0)
    tb6.wall_poly("roof-cant", rect_poly(0.0, -0.6, 2.6, 0.2), "Built-up Roofing on Zonolite & Wood Blocking", mat=MAT_WOOD_STRUCT, thick_in=8.0)
    items.extend(tb6.items)

    tb7 = TraceBuilder("a18d7", "7/A18")
    tb7.wall_poly("corner-l", _pts_r([(0.0, 0.0), (2.2, 0.0), (2.2, 0.7), (0.7, 0.7), (0.7, 2.2), (0.0, 2.2)]), "Copper Fascia Corner Return Plan", mat=MAT_STEEL, thick_in=8.0)
    items.extend(tb7.items)

    record["primitives"] = items


def build_07_a7_details(record: dict[str, Any]) -> None:
    """Calibrate and trace 07-a7 Roof, Skylight & Parapet Details while preserving PLAN/A7 primitives."""
    det_cals = {
        "9/A7": ([195.0, 80.0], 81.0),
        "10/A7": ([275.0, 60.0], 81.0),
        "11/A7": ([415.0, 80.0], 81.0),
        "12/A7": ([760.0, 60.0], 81.0),
        "1/A7": ([980.0, 90.0], 40.5),
        "8/A7": ([200.0, 270.0], 81.0),
        "13/A7": ([180.0, 430.0], 40.5),
        "2/A7": ([975.0, 460.0], 40.5),
        "COPPER_EAVE/A7": ([160.0, 590.0], 40.5),
    }
    for det in record["details"]:
        did = det["detail_id"]
        if did in det_cals:
            org, px = det_cals[did]
            det["origin_px"] = org
            det["px_per_ft_x"] = px
            det["px_per_ft_y"] = px
            det["status"] = "traced"

    # Keep all verified PLAN/A7 primitives intact!
    plan_prims = [p for p in record.get("primitives", []) if p.get("detail_id") == "PLAN/A7"]
    det_items: list[dict[str, Any]] = []

    # 8/A7 Skylight Sill Curb
    tb8 = TraceBuilder("a7d8", "8/A7")
    tb8.wall_poly("sill-curb", rect_poly(-0.5, -0.8, 0.4, 0.1), "Skylight Sill Concrete Curb & Copper Flashing", mat=MAT_CONC, thick_in=10.0)
    tb8.add("sill-glz", "curtain_glazing", _pts_r([(-0.05, 0.05), (-1.4, 1.9)]), fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-SECT-SKYLIGHT", notes="Sloped 1/4\" Wire-Glass Panel from Sill Shoe")
    det_items.extend(tb8.items)

    # 9/A7 Skylight Head / Ridge
    tb9 = TraceBuilder("a7d9", "9/A7")
    tb9.wall_poly("head-angle", rect_poly(-0.3, -0.2, 0.4, 0.5), "Structural Steel L3x2 Ridge Frame & Copper Cap", mat=MAT_STEEL, thick_in=6.0)
    tb9.add("head-glz", "curtain_glazing", _pts_r([(0.1, -0.05), (-1.2, -1.6)]), fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-SECT-SKYLIGHT", notes="Skylight Head Glass Seat")
    det_items.extend(tb9.items)

    # 10/A7 Vertical Skylight Mullion Plan
    tb10 = TraceBuilder("a7d10", "10/A7")
    tb10.wall_poly("mull-cap", rect_poly(-0.15, -0.25, 0.15, 0.25), "Extruded Aluminum Skylight Mullion Bar", mat=MAT_STEEL, thick_in=3.5)
    tb10.add("mull-glass-l", "curtain_glazing", _pts_r([(-0.5, 0.0), (-0.15, 0.0)]), fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-SECT-GLAZ", notes="1/4\" Wire Glass Left")
    tb10.add("mull-glass-r", "curtain_glazing", _pts_r([(0.15, 0.0), (0.5, 0.0)]), fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-SECT-GLAZ", notes="1/4\" Wire Glass Right")
    det_items.extend(tb10.items)

    # 11/A7 Conical Dome Skylight Curb
    tb11 = TraceBuilder("a7d11", "11/A7")
    tb11.wall_poly("curb-wall", rect_poly(-0.6, -1.0, 0.0, 0.7), "Circular Steel/Plywood Skylight Curb & Plaster Liner", mat=MAT_STEEL, thick_in=7.0)
    tb11.wall_poly("roof-slab", rect_poly(0.0, -0.5, 1.1, -0.1), "1-1/2\" Steel Deck & Built-Up Roofing", mat=MAT_STEEL, thick_in=5.0)
    tb11.add("dome-arc", "curtain_glazing", _pts_r([(0.0, 0.7), (-0.4, 0.9), (-0.8, 0.8)]), fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-ROOF-SKY", notes="Double Acrylic Conical Skylight Dome Rim")
    det_items.extend(tb11.items)

    # 12/A7 Overflow Scupper & Curb
    tb12 = TraceBuilder("a7d12", "12/A7")
    tb12.wall_poly("scupper-parapet", rect_poly(-0.6, -0.6, 0.4, 0.7), "Brick Parapet & Copper Overflow Scupper Liner", mat=MAT_BRICK, thick_in=12.0)
    det_items.extend(tb12.items)

    # 1/A7 & 2/A7 Parapet Wall Sections
    for did, pre in (("1/A7", "a7d1"), ("2/A7", "a7d2")):
        tbp = TraceBuilder(pre, did)
        tbp.wall_poly("brick-para", rect_poly(-0.8, -2.5, 0.2, 2.5), f"{did} Brick Parapet & 24 Ga. Copper Coping", mat=MAT_BRICK, thick_in=12.0)
        tbp.wall_poly("deck-tie", rect_poly(-2.0, -1.0, -0.8, -0.3), f"{did} Cantilevered Roof Deck & Cant Strip", mat=MAT_STEEL, thick_in=8.0)
        det_items.extend(tbp.items)

    # 13/A7 Window Washer Anchor Parapet
    tb13 = TraceBuilder("a7d13", "13/A7")
    tb13.wall_poly("washer-para", rect_poly(-0.5, -1.6, 0.5, 1.5), "North Parapet with Cast Aluminum Window Washer Eye Bolt", mat=MAT_BRICK, thick_in=12.0)
    det_items.extend(tb13.items)

    # COPPER_EAVE/A7 Sloped Copper Eave
    tbe = TraceBuilder("a7deave", "COPPER_EAVE/A7")
    tbe.wall_poly("eave-fascia", rect_poly(-0.4, -1.6, 0.2, 0.2), "Sloped 16 oz Standing-Seam Copper Eave Edge", mat=MAT_STEEL, thick_in=7.0)
    tbe.add("eave-slope", "roof_profile", _pts_r([(0.2, 0.2), (1.8, 1.2)]), fabrica_material_id=MAT_WOOD_STRUCT, ingetrazo_layer="L-SECT-ROOF", notes="Wood Nailers & Zonolite Roof Slope")
    det_items.extend(tbe.items)

    record["primitives"] = plan_prims + det_items


def build_47_s16(record: dict[str, Any]) -> None:
    """Calibrate and trace key 47-s16 Structural Steel Roof Connections (A, B/B1/C, D)."""
    det_cals = {
        "ROOF_DECK_A/S16": ([480.0, 100.0], 40.5),
        "B_B1_C/S16": ([350.0, 295.0], 20.25),
        "D_S16/S16": ([740.0, 295.0], 20.25),
    }
    for det in record["details"]:
        did = det["detail_id"]
        if did in det_cals:
            org, px = det_cals[did]
            det["origin_px"] = org
            det["px_per_ft_x"] = px
            det["px_per_ft_y"] = px
            det["status"] = "traced"

    items: list[dict[str, Any]] = []
    tba = TraceBuilder("s16a", "ROOF_DECK_A/S16")
    tba.wall_poly("deck-sheet", rect_poly(-10.0, 0.0, 10.0, 0.4), "1-1/2\" 18 Ga. Ribbed Metal Roof Deck over WF Beams", mat=MAT_STEEL, kind="structural_member", thick_in=4.5)
    tba.wall_poly("deck-beam", rect_poly(-0.4, -1.2, 0.4, 0.0), "24WF / 16WF Roof Beam Supporting Deck Plug Welds", mat=MAT_STEEL, kind="structural_member", thick_in=9.0)
    items.extend(tba.items)

    tbc = TraceBuilder("s16bc", "B_B1_C/S16")
    tbc.wall_poly("hcol-pocket", rect_poly(-0.6, -2.5, 0.6, 0.5), "Concrete H-Column Pocket with Grout Bed", mat=MAT_CONC, thick_in=14.0)
    tbc.wall_poly("girder-24wf68", rect_poly(-0.8, 0.5, 4.5, 2.5), "24WF68 Radial Girder Anchor-Bolted to H-Column", mat=MAT_STEEL, kind="structural_member", thick_in=9.0)
    items.extend(tbc.items)

    tbd = TraceBuilder("s16d", "D_S16/S16")
    tbd.wall_poly("saddle-16wf36", rect_poly(-1.5, -0.5, 1.5, 0.9), "16WF36 Twin-Column Transfer Saddle Girder", mat=MAT_STEEL, kind="structural_member", thick_in=7.0)
    tbd.wall_poly("girder-24wf68", rect_poly(-0.5, 0.9, 0.5, 2.9), "24WF68 Radial Girder Bearing on Saddle", mat=MAT_STEEL, kind="structural_member", thick_in=9.0)
    tbd.wall_poly("col-pair", rect_poly(-0.7, -3.5, 0.7, -0.5), "16\" Ø Twin Concrete Column Pair Bearing", mat=MAT_CONC, thick_in=16.0)
    items.extend(tbd.items)

    record["primitives"] = items


# ---------------------------------------------------------------------------
# Wave 4 — Control Counter (27-a26), Stairs (22-a22, 23-a23), Canopy (28-a27), Foundation (37-s6)
# ---------------------------------------------------------------------------


def build_27_a26(record: dict[str, Any]) -> None:
    """Trace Control Counter Keyhole Plan & Section (27-a26: PLAN/A26, 8_9_10/A26)."""
    for det in record["details"]:
        did = det["detail_id"]
        if did == "PLAN/A26":
            det["origin_px"] = [438.0, 292.0]
            det["px_per_ft_x"] = 14.1
            det["px_per_ft_y"] = 14.1
            det["status"] = "traced"
        elif did == "8_9_10/A26":
            det["origin_px"] = [732.0, 315.0]
            det["px_per_ft_x"] = 13.5
            det["px_per_ft_y"] = 13.5
            det["status"] = "traced"

    # Keyhole desk outer/inner oak-batten counter loop centered at (0,0) = South WP X
    outer_pts = [
        *arc_pts((0.0, 0.0), 5.4, 180.0, 360.0, steps=16),
        (5.4, 8.2),
        *arc_pts((0.0, 12.8), 7.2, -33.0, 213.0, steps=22),
        (-5.4, 8.2),
    ]
    inner_pts = [
        *arc_pts((0.0, 0.0), 3.6, 180.0, 360.0, steps=14),
        (3.6, 8.4),
        *arc_pts((0.0, 12.8), 5.4, -30.0, 210.0, steps=20),
        (-3.6, 8.4),
    ]
    tbp = TraceBuilder("a26p", "PLAN/A26")
    tbp.add("counter-outer", "millwork_outline", _pts_r(outer_pts), closed=True, thickness_in=24.0, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes="Control Counter Keyhole Outer Counter Perimeter")
    tbp.add("counter-inner", "millwork_outline", _pts_r(inner_pts), closed=True, thickness_in=18.0, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes="Control Counter Inner Edge & Staff Workspace")
    tbp.add("wp-x", "working_point", [[0.0, 0.0]], ingetrazo_layer="L-ANNO-WP", notes="Control Counter WP X", label="WPX")

    tbs = TraceBuilder("a26s", "8_9_10/A26")
    tbs.add("counter-elev-body", "millwork_outline", rect_poly(-7.5, 0.0, 7.5, 3.0), closed=True, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes="Control Counter Oak-Batten Body Elevation (3'-0\" high)")
    tbs.add("counter-rail", "millwork_outline", rect_poly(-7.5, 3.0, 7.5, 4.0), closed=True, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-CASEWORK", notes="Bronze Pipe Railings above Control Counter")
    tbs.wall_poly("counter-slab", rect_poly(-8.5, -0.8, 8.5, 0.0), "Lobby Concrete Floor Slab below Counter", mat=MAT_CONC, kind="structural_slab", thick_in=9.5)

    record["primitives"] = tbp.items + tbs.items


def build_22_a22(record: dict[str, Any]) -> None:
    """Trace Stairs No. 1 & 2 Sections and Counter Cheek Detail (22-a22)."""
    for det in record["details"]:
        did = det["detail_id"]
        if did == "STAIR1_SECT/A22":
            det["origin_px"] = [350.0, 24.0]
            det["px_per_ft_x"] = 6.77
            det["px_per_ft_y"] = 6.77
            det["status"] = "traced"
        elif did == "STAIR2_SECT/A22":
            det["origin_px"] = [195.0, 408.0]
            det["px_per_ft_x"] = 6.77
            det["px_per_ft_y"] = 6.77
            det["status"] = "traced"
        elif did == "3/A22":
            det["origin_px"] = [965.0, 295.0]
            det["px_per_ft_x"] = 40.5
            det["px_per_ft_y"] = 40.5
            det["status"] = "traced"

    items: list[dict[str, Any]] = []
    for did, pre in (("STAIR1_SECT/A22", "a22s1"), ("STAIR2_SECT/A22", "a22s2")):
        tb = TraceBuilder(pre, did)
        for z, lbl in ((-28.5, "L1"), (-14.0, "L2"), (0.0, "L3")):
            tb.add(f"dat-{lbl.lower()}", "datum_line", _pts_r([(-14.0, z), (12.0, z)]), ingetrazo_layer="L-ANNO-DAT", notes=f"{did} {lbl}")
        tb.wall_poly("wall-w", rect_poly(-11.5, -29.5, -10.5, 3.0), f"{did} West Cheek Concrete Wall", mat=MAT_CONC, thick_in=12.0)
        tb.wall_poly("wall-e", rect_poly(9.0, -29.5, 10.0, 3.0), f"{did} East Cheek Concrete Wall", mat=MAT_CONC, thick_in=12.0)
        tb.add("flight-l3-l2", "stair_flight", _pts_r([(8.5, 0.0), (-9.5, -7.2), (-9.5, -8.2), (8.5, -14.0)]), closed=False, fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STAIR", notes=f"{did} Upper Switchback Flights L3->L2")
        tb.add("flight-l2-l1", "stair_flight", _pts_r([(8.5, -14.0), (-9.5, -21.2), (-9.5, -22.2), (8.5, -28.5)]), closed=False, fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STAIR", notes=f"{did} Lower Switchback Flights L2->L1")
        items.extend(tb.items)

    tb3 = TraceBuilder("a22d3", "3/A22")
    tb3.wall_poly("cheek-wall", rect_poly(-0.5, -1.6, 0.5, 1.5), "Concrete Stair Cheek Wall & Wood Rail Cap", mat=MAT_CONC, thick_in=12.0)
    tb3.add("counter-shelf", "millwork_outline", rect_poly(-1.8, 0.4, 1.4, 0.9), closed=True, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes="Stair Cheek Counter Trim")
    items.extend(tb3.items)
    record["primitives"] = items


def build_23_a23(record: dict[str, Any]) -> None:
    """Trace Service Core Stair #4 Elevation & Elevator Hoistway Pit Section (23-a23)."""
    for det in record["details"]:
        did = det["detail_id"]
        if did == "STAIR4/A23":
            det["origin_px"] = [415.0, 255.0]
            det["px_per_ft_x"] = 6.75
            det["px_per_ft_y"] = 6.75
            det["status"] = "traced"
        elif did == "ELEVATOR/A23":
            det["origin_px"] = [775.0, 480.0]
            det["px_per_ft_x"] = 6.75
            det["px_per_ft_y"] = 6.75
            det["status"] = "traced"

    tb4 = TraceBuilder("a23s4", "STAIR4/A23")
    for z, lbl in ((-28.5, "L1"), (-14.0, "L2"), (0.0, "L3"), (14.0, "Roof")):
        tb4.add(f"dat-{lbl.lower()}", "datum_line", _pts_r([(-10.0, z), (10.0, z)]), ingetrazo_layer="L-ANNO-DAT", notes=f"Stair 4 {lbl}")
    tb4.wall_poly("core-w", rect_poly(-8.5, -29.5, -7.6, 15.0), "Service Core Concrete Wall West", mat=MAT_CONC, thick_in=11.0)
    tb4.wall_poly("core-e", rect_poly(7.6, -29.5, 8.5, 15.0), "Service Core Concrete Wall East", mat=MAT_CONC, thick_in=11.0)
    tb4.add("s4-flights", "stair_flight", _pts_r([(-7.0, 0.0), (7.0, -7.0), (-7.0, -14.0), (7.0, -21.0), (-7.0, -28.5)]), fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STAIR", notes="Stair #4 Multi-Level Switchback Flights")

    tbe = TraceBuilder("a23el", "ELEVATOR/A23")
    tbe.wall_poly("shaft-w", rect_poly(-4.0, -19.0, -3.1, 28.0), "Elevator Concrete Hoistway Wall West", mat=MAT_CONC, thick_in=11.0)
    tbe.wall_poly("shaft-e", rect_poly(3.1, -19.0, 4.0, 28.0), "Elevator Concrete Hoistway Wall East", mat=MAT_CONC, thick_in=11.0)
    tbe.wall_poly("pit-slab", rect_poly(-4.5, -20.5, 4.5, -19.0), "Elevator Deep Sump Pit Slab", mat=MAT_CONC, kind="structural_slab", thick_in=18.0)

    record["primitives"] = tb4.items + tbe.items


def build_28_a27(record: dict[str, Any]) -> None:
    """Trace South Entry Canopy Sinuous Wood-Slat RCP, Column Post, and Wall Junction (28-a27)."""
    for det in record["details"]:
        did = det["detail_id"]
        if did == "CANOPY_RCP/A27":
            det["origin_px"] = [122.0, 665.0]
            det["px_per_ft_x"] = 8.1
            det["px_per_ft_y"] = 8.06
            det["status"] = "traced"
        elif did == "CANOPY_SILL_COL/A27":
            det["origin_px"] = [200.0, 365.0]
            det["px_per_ft_x"] = 40.5
            det["px_per_ft_y"] = 40.5
            det["status"] = "traced"
        elif did == "PERGOLA_POST/A27":
            det["origin_px"] = [442.0, 610.0]
            det["px_per_ft_x"] = 81.0
            det["px_per_ft_y"] = 81.0
            det["status"] = "traced"

    # CANOPY_RCP/A27: 17'-0" wide x 16'-6" deep anchored on SW corner (0,0) matching B1/S18
    tbr = TraceBuilder("a27rcp", "CANOPY_RCP/A27")
    tbr.wall_poly("canopy-frame", rect_poly(0.0, 0.0, 17.0, 16.5), "17'-0\" x 16'-6\" Canopy Perimeter Steel Fascia Frame", mat=MAT_STEEL, kind="structural_member", thick_in=10.0)
    # Iconic Aalto sinuous wave curve separating cement plaster ceiling from wood slats
    wave_pts = [[_r(6.4 + 2.5 * math.sin(i / 14.0 * 1.45 * math.pi)), _r(16.5 * i / 14.0)] for i in range(15)]
    tbr.add("sinuous-wave-edge", "millwork_outline", wave_pts, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CLNG-CANOPY", notes="Sinuous Aalto Wave Profile of Wood Slats / Cement Plaster")
    for k, sy in enumerate((2.0, 5.5, 9.5, 13.5), start=1):
        tbr.add(f"slat-joist-{k}", "structural_member", _pts_r([(0.5, sy), (16.5, sy)]), fabrica_material_id=MAT_WOOD_STRUCT, ingetrazo_layer="L-CLNG-CANOPY", notes=f"Canopy 1-1/2\"x5\" Wood Slat Run #{k}")

    # CANOPY_SILL_COL/A27: Canopy Wall Junction @ South Brick Wall (5)
    tbs = TraceBuilder("a27junc", "CANOPY_SILL_COL/A27")
    tbs.wall_poly("brick-wall-junc", rect_poly(-0.5, -2.5, 0.5, 1.5), "South Lobby Brick Wall Junction @ Canopy", mat=MAT_BRICK, thick_in=12.0)
    tbs.wall_poly("canopy-roof-tie", rect_poly(-3.5, -0.4, -0.5, 0.4), "Canopy Steel Channel & Copper Flashing Tie-in", mat=MAT_STEEL, thick_in=9.0)

    # PERGOLA_POST/A27: Cruciform Timber-Clad 5" Pipe Column Plan Section (origin=column center)
    tbp = TraceBuilder("a27post", "PERGOLA_POST/A27")
    tbp.add("steel-pipe-core", "column_round", circle_poly(0.0, 0.0, 0.21, n=14), closed=True, thickness_in=5.0, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-COL", notes="5\" Ø Steel Pipe Column Core")
    tbp.add("cruciform-ns", "millwork_outline", rect_poly(-0.18, -0.58, 0.18, 0.58), closed=True, fabrica_material_id=MAT_WOOD_STRUCT, ingetrazo_layer="L-CASEWORK", notes="Cruciform Sculpted Cedar Cladding N-S Fin")
    tbp.add("cruciform-ew", "millwork_outline", rect_poly(-0.58, -0.18, 0.58, 0.18), closed=True, fabrica_material_id=MAT_WOOD_STRUCT, ingetrazo_layer="L-CASEWORK", notes="Cruciform Sculpted Cedar Cladding E-W Fin")

    record["primitives"] = tbr.items + tbs.items + tbp.items


def build_37_s6(record: dict[str, Any]) -> None:
    """Trace Belled Caisson (C/S6), Elevator Pit (E/S6) & Retaining Wall (RET_WALL/S6)."""
    for det in record["details"]:
        did = det["detail_id"]
        if did == "C/S6":
            det["origin_px"] = [855.0, 80.0]
            det["px_per_ft_x"] = 20.25
            det["px_per_ft_y"] = 20.25
            det["status"] = "traced"
        elif did == "E/S6":
            det["origin_px"] = [383.0, 286.0]
            det["px_per_ft_x"] = 6.75
            det["px_per_ft_y"] = 6.75
            det["status"] = "traced"
        elif did == "RET_WALL/S6":
            det["origin_px"] = [342.0, 582.0]
            det["px_per_ft_x"] = 13.5
            det["px_per_ft_y"] = 11.8
            det["status"] = "traced"

    tbc = TraceBuilder("s6c", "C/S6")
    tbc.wall_poly("caisson-shaft", rect_poly(-0.9, -4.0, 0.9, 1.5), "Drilled Concrete Caisson Shaft & Reinforcing Cage", mat=MAT_CONC, thick_in=22.0)
    tbc.wall_poly("caisson-bell", _pts_r([(-0.9, -4.0), (0.9, -4.0), (2.2, -5.5), (-2.2, -5.5)]), "30° Belled Caisson Base", mat=MAT_CONC, thick_in=24.0)

    tbe = TraceBuilder("s6e", "E/S6")
    tbe.wall_poly("pit-w", rect_poly(-4.2, -5.0, -3.2, 5.0), "Elevator Pit Concrete Wall", mat=MAT_CONC, thick_in=12.0)
    tbe.wall_poly("pit-e", rect_poly(3.2, -5.0, 4.2, 5.0), "Elevator Pit Concrete Wall", mat=MAT_CONC, thick_in=12.0)
    tbe.wall_poly("pit-s", rect_poly(-4.2, -5.0, 4.2, -4.0), "Elevator Pit South Wall", mat=MAT_CONC, thick_in=12.0)
    tbe.wall_poly("pit-n", rect_poly(-4.2, 4.0, 4.2, 5.0), "Elevator Pit North Wall", mat=MAT_CONC, thick_in=12.0)

    tbr = TraceBuilder("s6ret", "RET_WALL/S6")
    tbr.wall_poly("ret-stem", rect_poly(-0.6, -7.5, 0.6, 8.0), "Cantilever Concrete Retaining Wall Stem (12\"-16\")", mat=MAT_CONC, thick_in=14.0)
    tbr.wall_poly("ret-foot", rect_poly(-3.5, -9.2, 2.8, -7.5), "Cantilever Retaining Wall Toe & Heel Footing", mat=MAT_CONC, thick_in=20.0)

    record["primitives"] = tbc.items + tbe.items + tbr.items


SHEET_BUILDERS: dict[str, Any] = {
    "07-a7": build_07_a7_details,
    "11-a11": build_11_a11,
    "12-a12": build_12_a12,
    "13-a13": build_13_a13,
    "17-a17": build_17_a17,
    "18-a18": build_18_a18,
    "22-a22": build_22_a22,
    "23-a23": build_23_a23,
    "27-a26": build_27_a26,
    "28-a27": build_28_a27,
    "29-f1": build_29_f1,
    "30-f2": build_30_f2,
    "31-f3": build_31_f3,
    "37-s6": build_37_s6,
    "47-s16": build_47_s16,
}


def main() -> int:
    parser = argparse.ArgumentParser(description="Build semantic vector traces for Mount Angel Scriptorium.")
    parser.add_argument("sheets", nargs="*", help="Optional subset of sheet IDs to build (default: all).")
    args = parser.parse_args()
    targets = args.sheets if args.sheets else list(SHEET_BUILDERS.keys())
    for sid in targets:
        if sid not in SHEET_BUILDERS:
            raise KeyError(f"Unknown sheet builder: {sid}")
        sp = SHEETS_DIR / f"{sid}.json"
        record = json.loads(sp.read_text(encoding="utf-8"))
        SHEET_BUILDERS[sid](record)
        errs = validate_sheet_record(record, repo_root=REPO_ROOT)
        if errs:
            raise ValueError(f"Validation failed on {sid}: {errs}")
        sp.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        print(f"[trace_complete] {sid}: {len(record['primitives'])} primitives")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
