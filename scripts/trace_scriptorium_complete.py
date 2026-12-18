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
    arc_pts,
    ft,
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
    _add_wps,
    _l1_north_bay_segments,
    _pts_r,
    _r,
    _reconcile_measured_facts,
    _stair_treads,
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


SHEET_BUILDERS: dict[str, Any] = {
    "29-f1": build_29_f1,
    "30-f2": build_30_f2,
    "31-f3": build_31_f3,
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
