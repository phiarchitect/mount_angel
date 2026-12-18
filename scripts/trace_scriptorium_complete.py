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
    _fan_ring_geometry,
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
            det["origin_px"] = [615.26, 418.15]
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
            det["origin_px"] = [619.34, 418.49]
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
            det["origin_px"] = [616.02, 424.22]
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


def _atomize_and_remap(
    record: dict[str, Any],
    replace_ids: set[str],
    new_details: list[dict[str, Any]],
    fact_remap: dict[str, str],
) -> None:
    """Replace coarse or prior atomic entries with `new_details` idempotently and remap facts."""
    new_ids = {d["detail_id"] for d in new_details}
    drop_ids = replace_ids | new_ids
    kept: list[dict[str, Any]] = []
    inserted = False
    for det in record.get("details", []):
        if det["detail_id"] in drop_ids:
            if not inserted:
                kept.extend(new_details)
                inserted = True
            continue
        kept.append(det)
    if not inserted:
        kept.extend(new_details)
    record["details"] = kept
    for fact in record.get("facts", []):
        did = fact.get("detail_id")
        if did in fact_remap:
            fact["detail_id"] = fact_remap[did]


def _make_atomic_detail(
    detail_id: str,
    callout: str,
    title: str,
    bbox_px: list[int],
    origin_px: list[float],
    px_per_ft: float,
    parent_refs: list[str],
    *,
    view_type: str = "detail_elevation",
    scale_label: str = '1/4" = 1\'-0"',
    scale_ratio: float = 48.0,
    subject: str = "",
) -> dict[str, Any]:
    """Construct a calibrated atomic detail record."""
    return {
        "detail_id": detail_id,
        "callout_number": callout,
        "title": title,
        "view_type": view_type,
        "bbox_px": bbox_px,
        "scale_label": scale_label,
        "scale_ratio": scale_ratio,
        "px_per_ft_x": px_per_ft,
        "px_per_ft_y": px_per_ft,
        "scale_source": "calibrated",
        "origin_px": origin_px,
        "rot_deg": 0.0,
        "anchor": {"plane": "vertical_detail", "subject": subject or title},
        "parent_refs": parent_refs,
        "status": "traced",
    }


def _set_det_calib(
    record: dict[str, Any],
    detail_id: str,
    origin_px: list[float],
    px_per_ft: float,
    *,
    bbox_px: list[int] | None = None,
    status: str = "traced",
) -> None:
    """Apply uniform calibration fields to an existing detail record."""
    for det in record.get("details", []):
        if det["detail_id"] == detail_id:
            if bbox_px is not None:
                det["bbox_px"] = bbox_px
            det["origin_px"] = origin_px
            det["px_per_ft_x"] = px_per_ft
            det["px_per_ft_y"] = px_per_ft
            det["scale_source"] = "calibrated"
            det["rot_deg"] = 0.0
            det["status"] = status


def _trace_girder_elev(
    tb: TraceBuilder,
    span_ft: float,
    depth_ft: float,
    support_xs: list[float],
    *,
    cant_left_ft: float = 0.0,
    cant_right_ft: float = 0.0,
    slab_thk_ft: float = 0.65,
    note_prefix: str = "Girder",
) -> None:
    """Emit slab band, girder stem, datum line, and column/girder supports in detail elevation space."""
    x0 = -cant_left_ft
    x1 = span_ft + cant_right_ft
    tb.add("datum", "datum_line", [[round(x0 - 2.0, 2), 0.0], [round(x1 + 2.0, 2), 0.0]], ingetrazo_layer="L-ANNO-GRID", notes=f"{note_prefix} Top-of-Slab Datum")
    tb.wall_poly("slab", rect_poly(x0, -slab_thk_ft, x1, 0.0), f"{note_prefix} Monolithic Slab Band", mat=MAT_CONC, kind="slab_outline", thick_in=round(slab_thk_ft * 12, 1))
    tb.wall_poly("stem", rect_poly(x0, -depth_ft, x1, -slab_thk_ft), f"{note_prefix} Concrete Girder Stem", mat=MAT_CONC, kind="structural_member", thick_in=14.0)
    for idx, sx in enumerate(support_xs, start=1):
        tb.wall_poly(f"sup-{idx}", rect_poly(sx - 0.6, -depth_ft - 2.2, sx + 0.6, 0.0), f"{note_prefix} Supporting Pier / Column #{idx}", mat=MAT_CONC, kind="column_rect", thick_in=14.0)


def build_43_s12(record: dict[str, Any]) -> None:
    """Atomize & trace 43-s12 North Wall elevations across L1 (J-M) and L2/3 (N-R)."""
    fg = _fan_ring_geometry()
    l1_bays = fg["l1_bays"]
    bays = fg["bays"]
    l1_specs = [
        ("J/S12", "J", "North Library Wall (WP #4-#5) @ Level 1", [60, 358, 300, 512], [109.0, 376.0], l1_bays[0]),
        ("K/S12", "K", "North Library Wall (WP #5-#6) @ Level 1", [302, 358, 505, 512], [326.0, 376.0], l1_bays[1]),
        ("L/S12", "L", "North Library Wall (WP #7-#8) @ Level 1", [508, 358, 718, 512], [537.0, 376.0], l1_bays[2]),
        ("M/S12", "M", "North Library Wall (WP #9-#10) @ Level 1", [722, 358, 990, 512], [750.0, 376.0], l1_bays[3]),
    ]
    l23_specs = [
        ("N/S12", "N", "North Library Wall (WP #4-#5) @ Levels 2 & 3", [60, 502, 302, 682], [96.0, 567.0], bays[0]),
        ("P/S12", "P", "North Library Wall (WP #5-#6) @ Levels 2 & 3", [305, 502, 530, 682], [341.0, 567.0], bays[1]),
        ("Q/S12", "Q", "North Library Wall (WP #7-#8) @ Levels 2 & 3", [532, 502, 745, 682], [554.0, 567.0], bays[2]),
        ("R/S12", "R", "North Library Wall (WP #9-#10) @ Levels 2 & 3", [748, 502, 990, 682], [770.0, 567.0], bays[3]),
    ]
    new_details = [
        _make_atomic_detail(did, call, title, bbox, org, 3.375, ["03-a3:PLAN/A3", "33-s2:PLAN/S2"], scale_label='1/8" = 1\'-0"', scale_ratio=96.0)
        for did, call, title, bbox, org, _ in l1_specs
    ] + [
        _make_atomic_detail(did, call, title, bbox, org, 3.375, ["04-a4:PLAN/A4", "05-a5:PLAN/A5", "34-s3:PLAN/S3"], scale_label='1/8" = 1\'-0"', scale_ratio=96.0)
        for did, call, title, bbox, org, _ in l23_specs
    ]
    _atomize_and_remap(record, {"WALLS_J_TO_M/S12", "WALLS_N_TO_R/S12"}, new_details, {"WALLS_J_TO_M/S12": "J/S12", "WALLS_N_TO_R/S12": "N/S12"})

    items: list[dict[str, Any]] = []
    for idx, (did, _, title, _, _, (p0, p1)) in enumerate(l1_specs, start=1):
        span = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        tb = TraceBuilder(f"s12-{did.split('/')[0].lower()}", did)
        tb.add("lvl2", "datum_line", [[-2.0, 0.0], [round(span + 2.0, 2), 0.0]], ingetrazo_layer="L-ANNO-GRID", notes="LEVEL 2 (+114'-6\")")
        tb.add("lvl1", "datum_line", [[-2.0, -14.5], [round(span + 2.0, 2), -14.5]], ingetrazo_layer="L-ANNO-GRID", notes="LEVEL 1 (+100'-0\")")
        tb.wall_poly("spandrel", rect_poly(0.0, -4.5, span, 0.0), f"{title} L2 Concrete Spandrel Beam", mat=MAT_CONC, thick_in=12.0)
        tb.wall_poly("base", rect_poly(0.0, -15.5, span, -14.0), f"{title} L1 Grade Beam & Sill Wall", mat=MAT_CONC, thick_in=12.0)
        for m_i in range(4):
            cx = round(m_i * span / 3.0, 2)
            tb.wall_poly(f"col-{m_i+1}", rect_poly(cx - 0.65, -18.5, cx + 0.65, 3.0), f"{title} Vertical Concrete Wall Pier #{m_i+1}", mat=MAT_CONC, kind="column_rect", thick_in=12.0)
        tb.add("glaze", "window_opening", rect_poly(1.5, -12.0, span - 1.5, -4.5), closed=True, fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-GLAZ-CURTAIN", notes=f"{title} Level 1 Glazing Band")
        items.extend(tb.items)

    for idx, (did, _, title, _, _, (p0, p1)) in enumerate(l23_specs, start=1):
        span = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        tb = TraceBuilder(f"s12-{did.split('/')[0].lower()}", did)
        tb.add("wf", "datum_line", [[-3.0, 16.3], [round(span + 3.0, 2), 16.3]], ingetrazo_layer="L-ANNO-GRID", notes="TOP OF ROOF WF")
        tb.add("lvl3", "datum_line", [[-3.0, 0.0], [round(span + 3.0, 2), 0.0]], ingetrazo_layer="L-ANNO-GRID", notes="LEVEL 3 (+128'-6\")")
        tb.add("lvl2", "datum_line", [[-3.0, -14.0], [round(span + 3.0, 2), -14.0]], ingetrazo_layer="L-ANNO-GRID", notes="LEVEL 2 (+114'-6\")")
        tb.wall_poly("roof-band", rect_poly(-2.5, 13.8, span + 2.5, 16.5), f"{title} Roof Eave Concrete Band", mat=MAT_CONC, thick_in=12.0)
        tb.wall_poly("spandrel-l3", rect_poly(-2.0, -2.5, span + 2.0, 0.0), f"{title} Level 3 Edge Girder & Curb", mat=MAT_CONC, thick_in=12.0)
        tb.wall_poly("spandrel-l2", rect_poly(-2.0, -14.8, span + 2.0, -13.0), f"{title} Level 2 Perimeter Wall Footing / Girder", mat=MAT_CONC, thick_in=12.0)
        tb.wall_poly("jamb-w", rect_poly(-3.0, -15.5, 0.0, 17.0), f"{title} West H-Column Bearing Jamb", mat=MAT_CONC, kind="h_column", thick_in=12.0)
        tb.wall_poly("jamb-e", rect_poly(span, -15.5, span + 3.0, 17.0), f"{title} East H-Column Bearing Jamb", mat=MAT_CONC, kind="h_column", thick_in=12.0)
        tb.add("curtain", "window_opening", rect_poly(0.0, 0.0, span, 13.8), closed=True, fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-GLAZ-CURTAIN", notes=f"{title} Faceted North Clerestory")
        items.extend(tb.items)

    record["primitives"] = items


def build_38_s7(record: dict[str, Any]) -> None:
    """Atomize & trace Level Two Tangential Girders & Radial Cantilevers on 38-s7."""
    fg = _fan_ring_geometry()
    c13, c14, c15, c16, c17, c18, c19, c20 = (fg[k] for k in ("c13", "c14", "c15", "c16", "c17", "c18", "c19", "c20"))
    g2_spans = [
        math.hypot(c14[0] - c13[0], c14[1] - c13[1]),
        math.hypot(c16[0] - c15[0], c16[1] - c15[1]),
        math.hypot(c18[0] - c17[0], c18[1] - c17[1]),
        math.hypot(c20[0] - c19[0], c20[1] - c19[1]),
    ]
    specs = [
        ("A/S7", "A", "Girder G2.1 Elevation (Bay 1 Fulcrum)", [52, 0, 344, 118], [100.0, 26.0], g2_spans[0], 2.6, [0.0, g2_spans[0]], 2.0, 3.0),
        ("B/S7", "B", "Girder G2.2 Elevation (Bay 2 Fulcrum)", [346, 0, 605, 118], [355.0, 26.0], g2_spans[1], 2.6, [0.0, g2_spans[1]], 0.0, 0.0),
        ("C/S7", "C", "Girder G2.3 Elevation (Bay 3 Fulcrum)", [607, 0, 960, 118], [612.0, 26.0], g2_spans[2], 2.6, [0.0, g2_spans[2]], 0.0, 5.0),
        ("D/S7", "D", "Girder G2.4 Elevation (Inner Ring / Bay 4)", [52, 122, 365, 250], [100.0, 152.0], g2_spans[3], 2.8, [0.0, g2_spans[3]], 0.0, 2.0),
        ("E/S7", "E", "Girder G2.6 Elevation (Fulcrum Transfer Span)", [368, 122, 740, 250], [416.0, 152.0], 34.0, 2.6, [0.0, 34.0], 0.0, 0.0),
        ("F/S7", "F", "Girder G2.9 Elevation (Inner Drum Chord)", [742, 122, 1066, 250], [805.0, 146.0], 25.3, 2.6, [0.0, 25.3], 2.0, 2.0),
        ("J/S7", "J", "Beam BM 2.4 Elevation (North Cantilever)", [418, 254, 700, 398], [446.0, 270.0], 23.1, 2.2, [0.0, 23.1], 3.5, 5.67),
        ("L/S7", "L", "Beam BM 2.7 Elevation (Radial Floor Rib)", [52, 355, 315, 472], [118.0, 380.0], 19.6, 2.2, [0.0, 19.6], 0.0, 2.0),
    ]
    new_details = [
        _make_atomic_detail(did, call, title, bbox, org, 6.75, ["34-s3:PLAN/S3"])
        for did, call, title, bbox, org, *_ in specs
    ]
    _atomize_and_remap(
        record,
        {"G2_1_TO_G2_3/S7", "G2_4_TO_G2_9/S7", "BM2_1_TO_2_29/S7", "BM2_7_TO_2_45/S7"},
        new_details,
        {"G2_1_TO_G2_3/S7": "A/S7", "G2_4_TO_G2_9/S7": "D/S7", "BM2_1_TO_2_29/S7": "J/S7", "BM2_7_TO_2_45/S7": "L/S7"},
    )
    items: list[dict[str, Any]] = []
    for did, _, title, _, _, span, depth, sups, cl, cr in specs:
        tb = TraceBuilder(f"s7-{did.split('/')[0].lower()}", did)
        _trace_girder_elev(tb, span, depth, sups, cant_left_ft=cl, cant_right_ft=cr, note_prefix=title)
        items.extend(tb.items)
    record["primitives"] = items


def build_39_s8(record: dict[str, Any]) -> None:
    """Atomize & trace Level Three Tangential Girders G3.1-G3.8 on 39-s8."""
    fg = _fan_ring_geometry()
    c13, c14, c15, c16, c17, c18, c19, c20 = (fg[k] for k in ("c13", "c14", "c15", "c16", "c17", "c18", "c19", "c20"))
    g3_spans = [
        math.hypot(c14[0] - c13[0], c14[1] - c13[1]),
        math.hypot(c16[0] - c15[0], c16[1] - c15[1]),
        math.hypot(c18[0] - c17[0], c18[1] - c17[1]),
        math.hypot(c20[0] - c19[0], c20[1] - c19[1]),
    ]
    specs = [
        ("A/S8", "A", "Girder G3.1 Elevation (Level 3 Bay 1 Fulcrum)", [52, 0, 345, 148], [100.0, 76.0], g3_spans[0], 2.6, [0.0, g3_spans[0]], 1.5, 2.5),
        ("B/S8", "B", "Girder G3.2 Elevation (Level 3 Bay 2 Fulcrum)", [348, 0, 615, 148], [358.0, 76.0], g3_spans[1], 2.6, [0.0, g3_spans[1]], 0.0, 0.0),
        ("C/S8", "C", "Girder G3.3 Elevation (Level 3 Bay 3 Fulcrum)", [618, 0, 1020, 148], [628.0, 76.0], g3_spans[2], 2.6, [0.0, g3_spans[2]], 0.0, 6.0),
        ("D/S8", "D", "Girder G3.4 Elevation (Level 3 Bay 4 Fulcrum)", [52, 152, 375, 280], [100.0, 194.0], g3_spans[3], 2.6, [0.0, g3_spans[3]], 0.0, 1.5),
        ("E/S8", "E", "Girder G3.5 Elevation (Level 3 Inner Drum)", [378, 152, 825, 280], [426.0, 194.0], 32.8, 2.6, [0.0, 32.8], 0.0, 1.5),
        ("F/S8", "F", "Girder G3.8 Elevation (Level 3 Periodical Span)", [52, 284, 465, 420], [110.0, 314.0], 39.0, 2.6, [0.0, 39.0], 0.0, 0.0),
    ]
    new_details = [
        _make_atomic_detail(did, call, title, bbox, org, 6.75, ["35-s4:PLAN/S4"])
        for did, call, title, bbox, org, *_ in specs
    ]
    _atomize_and_remap(
        record,
        {"G3_1_TO_3_3/S8", "G3_4_TO_3_5/S8", "G3_8_TO_3_11/S8"},
        new_details,
        {"G3_1_TO_3_3/S8": "A/S8", "G3_4_TO_3_5/S8": "D/S8", "G3_8_TO_3_11/S8": "F/S8"},
    )
    items: list[dict[str, Any]] = []
    for did, _, title, _, _, span, depth, sups, cl, cr in specs:
        tb = TraceBuilder(f"s8-{did.split('/')[0].lower()}", did)
        _trace_girder_elev(tb, span, depth, sups, cant_left_ft=cl, cant_right_ft=cr, note_prefix=title)
        items.extend(tb.items)
    record["primitives"] = items


def build_40_s9(record: dict[str, Any]) -> None:
    """Calibrate & trace Top-Row Cantilever & Radial Beams B3.1-B3.21 on 40-s9."""
    _set_det_calib(record, "BM3_1_TO_3_21/S9", [112.0, 19.0], 6.75)
    tb = TraceBuilder("s9-row1", "BM3_1_TO_3_21/S9")
    for bslug, bx0, bx1, depth, sups, note in [
        ("b3-1", 0.0, 13.5, 3.8, [0.0, 12.2], "Beam B3.1 Concrete Cantilever Elevation"),
        ("b3-2", 22.8, 37.5, 3.8, [22.8, 36.2], "Beam B3.2 Concrete Elevation"),
        ("b3-3-4", 48.9, 79.7, 2.3, [48.9, 64.3, 79.7], "Beams B3.3 / B3.4 Two-Span Concrete Elevation"),
        ("b3-6", 88.0, 116.7, 2.4, [88.0, 116.7], "Beam B3.6 Long-Span Concrete Elevation"),
    ]:
        tb.add(f"{bslug}-dat", "datum_line", [[round(bx0 - 2.0, 2), 0.0], [round(bx1 + 2.0, 2), 0.0]], ingetrazo_layer="L-ANNO-GRID", notes=f"{note} Datum EL. +128'-6\"")
        tb.wall_poly(bslug, rect_poly(bx0, -depth, bx1, 0.0), note, mat=MAT_CONC, kind="structural_member", thick_in=14.0)
        for s_i, sx in enumerate(sups, start=1):
            tb.wall_poly(f"{bslug}-s{s_i}", rect_poly(sx - 0.6, -depth - 1.2, sx + 0.6, 0.2), f"{note} Support #{s_i}", mat=MAT_CONC, kind="column_rect", thick_in=12.0)
    record["primitives"] = tb.items


def build_41_s10(record: dict[str, Any]) -> None:
    """Calibrate & trace Beams B3.49-B3.76 Row 1 Elevations on 41-s10."""
    _set_det_calib(record, "BM3_49_TO_3_76/S10", [104.0, 26.0], 6.75)
    tb = TraceBuilder("s10-row1", "BM3_49_TO_3_76/S10")
    for bslug, bx0, bx1, depth, sups, note in [
        ("b3-49", 0.0, 13.5, 4.2, [0.0, 13.5], "Beam B3.49 Elevation"),
        ("b3-50", 24.3, 55.0, 2.5, [24.3, 29.0, 53.5], "Beam B3.50 Cantilever Elevation"),
        ("b3-51-76", 64.9, 130.5, 2.5, [64.9, 70.5, 98.1, 128.5], "Continuous Cantilever Beams B3.51 / B3.76"),
    ]:
        tb.add(f"{bslug}-dat", "datum_line", [[round(bx0 - 2.0, 2), 0.0], [round(bx1 + 2.0, 2), 0.0]], ingetrazo_layer="L-ANNO-GRID", notes=f"{note} Datum EL. +128'-6\"")
        tb.wall_poly(bslug, rect_poly(bx0, -depth, bx1, 0.0), note, mat=MAT_CONC, kind="structural_member", thick_in=14.0)
        for s_i, sx in enumerate(sups, start=1):
            tb.wall_poly(f"{bslug}-s{s_i}", rect_poly(sx - 0.55, -depth - 1.1, sx + 0.55, 0.2), f"{note} Support #{s_i}", mat=MAT_CONC, kind="column_rect", thick_in=12.0)
    record["primitives"] = tb.items


def build_42_s11(record: dict[str, Any]) -> None:
    """Calibrate & trace South Wing & Core Structural Wall Elevations A-F on 42-s11."""
    _set_det_calib(record, "WALLS_A_TO_F/S11", [112.0, 48.0], 3.375)
    tb = TraceBuilder("s11-af", "WALLS_A_TO_F/S11")
    tb.add("datum-l3", "datum_line", [[-4.0, 0.0], [272.0, 0.0]], ingetrazo_layer="L-ANNO-GRID", notes="LEVEL 3 (+128'-6\")")
    tb.add("top-conc", "datum_line", [[-4.0, 13.0], [272.0, 13.0]], ingetrazo_layer="L-ANNO-GRID", notes="TOP OF CONCRETE WALL")
    for wslug, wx0, wx1, ybot, ytop, note in [
        ("wall-a-south", 0.0, 67.5, -9.0, 13.0, "Wall A: South Wall & Main Entrance Elevation"),
        ("wall-b-wlobby", 75.5, 104.0, -9.0, 13.0, "Wall B: West Lobby Wall Elevation"),
        ("wall-c-elobby", 116.5, 154.0, -9.0, 13.0, "Wall C: East Lobby Wall Elevation"),
        ("wall-d-rare", 164.0, 208.5, -9.0, 13.0, "Wall D: South Wall @ Rare Book Room Elevation"),
        ("wall-e-entry", 217.5, 232.0, -9.0, 13.0, "Wall E: East Entry Wall Elevation"),
        ("wall-f-vault", 246.5, 259.0, -9.0, 13.0, "Wall F: West Vault Wall Elevation"),
    ]:
        tb.wall_poly(wslug, rect_poly(wx0, ybot, wx1, ytop), note, mat=MAT_CONC, kind="structural_wall", thick_in=12.0)
    tb.add("wall-a-ent-open", "window_opening", rect_poly(2.0, 0.0, 32.0, 9.5), closed=True, fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-GLAZ-CURTAIN", notes="South Main Entrance Canopy Opening")
    record["primitives"] = tb.items


def build_46_s15(record: dict[str, Any]) -> None:
    """Calibrate & trace Mezzanine Slab Reinforcing Plan MEZZ_N1_N2/S15 anchored @ WP #3A."""
    _set_det_calib(record, "MEZZ_N1_N2/S15", [701.0, 414.0], 3.375)
    tb = TraceBuilder("s15-mezz", "MEZZ_N1_N2/S15")
    for r_ft, rslug, mat_id, note in [
        (17.5, "ring-drum", MAT_CONC, "Mezzanine Inner Core Drum Edge R=17.5'"),
        (22.0, "ring-rail", MAT_STEEL, "Mezzanine Gallery Rail Edge Ring R=22.0'"),
        (31.83, "ring-well", MAT_CONC, "Mezzanine Well Girder Ring R=31.8'"),
        (44.0, "ring-open", MAT_CONC, "Mezzanine Cantilever Edge Beam R=44.0'"),
        (46.33, "ring-desk", MAT_CONC, "Mezzanine Outer Desk Arc R=46.3'"),
    ]:
        tb.add(rslug, "construction_arc", _pts_r(arc_pts((0.0, 0.0), r_ft, 25.0, 172.0, steps=40)), fabrica_material_id=mat_id, ingetrazo_layer="L-STR-REBAR", notes=note)
    for ang_deg, r_label in ((165.0, "west"), (137.0, "b"), (99.4, "c"), (64.5, "d"), (40.3, "east")):
        p0 = polar_pt((0.0, 0.0), 17.5, ang_deg)
        p1 = polar_pt((0.0, 0.0), 46.3, ang_deg)
        tb.add(f"rad-{r_label}", "datum_line", [_pts_r([p0, p1])[0], _pts_r([p0, p1])[1]], ingetrazo_layer="L-ANNO-RAY", notes=f"Mezzanine Reinforcing Radial Ray @ {ang_deg:.1f}°")
    record["primitives"] = tb.items


def build_14_a14(record: dict[str, Any]) -> None:
    """Calibrate & trace Level 2 Stack #209 & Study Carrels Row 7 on 14-a14."""
    _set_det_calib(record, "ROW7_L2_209_CARRELS/A14", [108.0, 604.0], 6.75)
    tb = TraceBuilder("a14-row7", "ROW7_L2_209_CARRELS/A14")
    tb.add("flr", "datum_line", [[-2.0, 0.0], [140.0, 0.0]], ingetrazo_layer="L-ANNO-GRID", notes="L2 #209 / #209A Floor Datum")
    tb.add("clg", "datum_line", [[-2.0, 9.93], [140.0, 9.93]], ingetrazo_layer="L-ANNO-GRID", notes="L2 #209 Ceiling Line")
    for wslug, x0, x1, mat_id, note in [
        ("n-209", 0.0, 42.5, MAT_GLASS, "North #209 Stacks & Reading Glazed Screen Wall"),
        ("w-209", 44.4, 75.6, MAT_GYPSUM, "West #209 Stack Wall Elevation"),
        ("e-209a", 79.1, 99.6, MAT_GYPSUM, "East #209A Wall Elevation with Two Doors"),
        ("w-209a", 102.5, 138.0, MAT_GYPSUM, "West #209A Wall Elevation"),
    ]:
        tb.part_seg(f"{wslug}-top", (x0, 9.93), (x1, 9.93), thick_ft=0.35, notes=note, mat=mat_id)
        tb.part_seg(f"{wslug}-bot", (x0, 0.0), (x1, 0.0), thick_ft=0.35, notes=note, mat=mat_id)
    for d_i, (dx0, dx1) in enumerate(((2.1, 6.8), (12.7, 17.5), (33.2, 37.9), (82.1, 85.0), (89.5, 92.4), (103.1, 106.1), (111.1, 114.1), (125.0, 128.0)), start=1):
        tb.add(f"door-{d_i}", "window_opening", rect_poly(dx0, 0.0, dx1, 7.0), closed=True, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-ARCH-DOOR", notes=f"Room 209/209A Door Opening #{d_i}")
    record["primitives"] = tb.items


def build_15_a15(record: dict[str, Any]) -> None:
    """Calibrate & trace Main Lobby #317 Interior Elevations (North/East/South) on 15-a15."""
    _set_det_calib(record, "ROW8_LOBBY_317/A15", [86.0, 682.0], 6.75)
    tb = TraceBuilder("a15-row8", "ROW8_LOBBY_317/A15")
    tb.add("flr", "datum_line", [[-2.0, 0.0], [144.0, 0.0]], ingetrazo_layer="L-ANNO-GRID", notes="Lobby #317 Level 3 Floor Datum")
    tb.add("clg", "datum_line", [[-2.0, 8.3], [144.0, 8.3]], ingetrazo_layer="L-ANNO-GRID", notes="Lobby #317 Soffit Datum")
    for wslug, x0, x1, kind, mat_id, note in [
        ("lobby-n", 0.0, 52.7, "window_opening", MAT_GLASS, "North Lobby #317 Vestibule & Glazing Wall"),
        ("lobby-e", 55.7, 88.0, "structural_wall", MAT_BRICK, "East Lobby #317 Brick-Faced Wall & Double Door"),
        ("lobby-s", 90.7, 141.0, "window_opening", MAT_GLASS, "South Lobby #317 Main Entry Storefront Window Wall"),
    ]:
        tb.add(wslug, kind, rect_poly(x0, 0.0, x1, 8.3), closed=True, fabrica_material_id=mat_id, ingetrazo_layer="L-ARCH-ELEV", notes=note)
    record["primitives"] = tb.items


def build_16_a16(record: dict[str, Any]) -> None:
    """Calibrate & trace Upper Receiving Room #321 Interior Elevations (Row 2) on 16-a16."""
    _set_det_calib(record, "ROW2_321_UPPER/A16", [330.0, 183.0], 6.75)
    tb = TraceBuilder("a16-row2", "ROW2_321_UPPER/A16")
    tb.add("flr", "datum_line", [[-2.0, 0.0], [80.0, 0.0]], ingetrazo_layer="L-ANNO-GRID", notes="Receiving Room #321 Floor Datum")
    tb.add("clg", "datum_line", [[-2.0, 12.0], [80.0, 12.0]], ingetrazo_layer="L-ANNO-GRID", notes="Receiving Room #321 Ceiling Line")
    tb.add("north-321", "window_opening", rect_poly(0.0, 8.74, 45.6, 12.0), closed=True, fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-GLAZ-CURTAIN", notes="North Wall #321 High Clerestory Window Ribbon")
    tb.wall_poly("north-321-wall", rect_poly(0.0, 0.0, 45.6, 8.74), "North Wall #321 Cedar Wainscot & Wall", mat=MAT_GYPSUM, kind="partition", thick_in=6.0)
    tb.wall_poly("west-321-wall", rect_poly(51.1, 0.0, 78.2, 12.0), "West Wall #321 Receiving Elevation", mat=MAT_GYPSUM, kind="partition", thick_in=6.0)
    for d_i, (dx0, dx1) in enumerate(((56.0, 59.3), (71.7, 75.0)), start=1):
        tb.add(f"door-{d_i}", "window_opening", rect_poly(dx0, 0.0, dx1, 7.0), closed=True, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-ARCH-DOOR", notes=f"Room 321 Door Opening #{d_i}")
    record["primitives"] = tb.items


SHEET_BUILDERS: dict[str, Any] = {
    "07-a7": build_07_a7_details,
    "11-a11": build_11_a11,
    "12-a12": build_12_a12,
    "13-a13": build_13_a13,
    "14-a14": build_14_a14,
    "15-a15": build_15_a15,
    "16-a16": build_16_a16,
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
    "38-s7": build_38_s7,
    "39-s8": build_39_s8,
    "40-s9": build_40_s9,
    "41-s10": build_41_s10,
    "42-s11": build_42_s11,
    "43-s12": build_43_s12,
    "46-s15": build_46_s15,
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
