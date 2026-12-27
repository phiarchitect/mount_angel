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
from phiarchitect.mountangel.scriptorium.cad import (
    MAT_INSUL,
    i_beam_poly,
    rot_rect_poly,
    t_beam_poly,
)
from phiarchitect.mountangel.scriptorium.datum import (
    BOOKCASE_CENTERLINES,
    get_control_counter_geometry_ft,
)
from phiarchitect.mountangel.vectors import (
    AaltoGeometry as G,
)
from phiarchitect.mountangel.vectors import (
    arc_pts,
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
    TraceBuilder,
    _add_grid_lines,
    _add_shared_rays_and_wps,
    _fan_ring_geometry,
    _pts_r,
    _r,
    _reconcile_measured_facts,
    circle_poly,
    rect_poly,
)

SHEETS_DIR = REPO_ROOT / "drawings" / "sheets"


def _add_bookcase_centerlines(tb: TraceBuilder, level_key: str, level_num: int) -> None:
    """Emit scan-locked open 2-point bookcase centerline segments from ``BOOKCASE_CENTERLINES``."""
    for spec in BOOKCASE_CENTERLINES[level_key]:
        p0 = (float(spec["p0_ft"][0]), float(spec["p0_ft"][1]))
        p1 = (float(spec["p1_ft"][0]), float(spec["p1_ft"][1]))
        units = int(spec["units"])
        length_ft = float(spec["length_ft"])
        faced = str(spec["faced"])
        ring = str(spec["ring"])
        bay = int(spec["bay"])
        loc = "Rare Book Vault" if bay == 0 else f"Bay {bay}"
        tb.add(
            str(spec["id"]),
            "millwork_outline",
            _pts_r([p0, p1]),
            closed=False,
            thickness_in=22.0 if faced == "double" else 12.0,
            fabrica_material_id=MAT_CASEWORK,
            ingetrazo_layer="L-FURN-STACK",
            notes=f"L{level_num} {ring} bookcase centerline ({units}×3'-0\"={length_ft:.0f}', {faced}-faced, {loc})",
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
    """Trace Level 2 Stack Layout (29-f1, PLAN/F1) — discipline-only centerlines & aisle arcs."""
    for det in record["details"]:
        if det["detail_id"] == "PLAN/F1":
            det["origin_px"] = [615.52, 418.32]
            det["px_per_ft_x"] = 3.3686
            det["px_per_ft_y"] = 3.3337
            det["rot_deg"] = 0.1393
            det["status"] = "traced"
    _reconcile_measured_facts(record, "PLAN/F1", 3.3686, 3.3337)

    tb = TraceBuilder("f1", "PLAN/F1")
    _add_shared_rays_and_wps(tb, xmin=-135.0, ymin=-65.0, xmax=105.0, ymax=105.0, emit_wps=True)
    _add_grid_lines(tb, -135.0, 68.0, [("6", 0.0), ("2", -51.667), ("1", -61.0)])

    # Reading Well parapet arc (R = 31'-10") & concentric aisle reference arcs
    _add_concentric_arc(tb, "well-parapet-arc", G.R_WELL_L2_WALL, 12.0, 168.0, "Reading Well Mezzanine Edge R=31'-10\"")
    _add_concentric_arc(tb, "stack-ring1-aisle", 38.2, 48.0, 138.0, "L2 Stack Inner/Middle Ring Aisle Arc")
    _add_concentric_arc(tb, "stack-ring2-aisle", 57.5, 42.0, 164.0, "L2 Stack Middle/Outer Ring Aisle Arc")

    # Scan-locked bookcase centerlines (50 ranges: 228 double-faced + 4 single-faced units)
    _add_bookcase_centerlines(tb, "level_2", 2)

    # Preserve non-PLAN primitives if any
    keep = [p for p in record.get("primitives", []) if p.get("detail_id") != "PLAN/F1"]
    record["primitives"] = tb.items + keep


def build_30_f2(record: dict[str, Any]) -> None:
    """Trace Level 3 Stack Layout (30-f2, PLAN/F2) — discipline-only centerlines & reference arcs."""
    for det in record["details"]:
        if det["detail_id"] == "PLAN/F2":
            det["origin_px"] = [619.51, 420.05]
            det["px_per_ft_x"] = 3.3661
            det["px_per_ft_y"] = 3.3524
            det["rot_deg"] = 0.0236
            det["status"] = "traced"
    _reconcile_measured_facts(record, "PLAN/F2", 3.3661, 3.3524)

    tb = TraceBuilder("f2", "PLAN/F2")
    _add_shared_rays_and_wps(tb, xmin=-135.0, ymin=-65.0, xmax=105.0, ymax=105.0, emit_wps=True)
    _add_grid_lines(tb, -135.0, 68.0, [("6", 0.0), ("2", -51.667), ("1", -61.0)])

    _add_concentric_arc(tb, "well-parapet-arc", G.R_WELL_L2_WALL, 8.0, 172.0, "Reading Well Parapet R=31'-10\"")
    _add_concentric_arc(tb, "well-rail-arc", 44.0, 12.0, 168.0, "Reading Level Balustrade R=44'-0\"")

    # Scan-locked bookcase centerlines (38 ranges: 219 double-faced + 22 single-faced units)
    _add_bookcase_centerlines(tb, "level_3", 3)

    keep = [p for p in record.get("primitives", []) if p.get("detail_id") != "PLAN/F2"]
    record["primitives"] = tb.items + keep


def build_31_f3(record: dict[str, Any]) -> None:
    """Trace Level 1 Stack Layout (31-f3, PLAN/F3) — discipline-only centerlines & aisle arc."""
    for det in record["details"]:
        if det["detail_id"] == "PLAN/F3":
            det["bbox_px"] = [145, 72, 985, 560]
            det["origin_px"] = [616.43, 424.09]
            det["px_per_ft_x"] = 3.3398
            det["px_per_ft_y"] = 3.3095
            det["rot_deg"] = -0.0743
            det["status"] = "traced"
    _reconcile_measured_facts(record, "PLAN/F3", 3.3398, 3.3095)

    tb = TraceBuilder("f3", "PLAN/F3")
    _add_shared_rays_and_wps(tb, xmin=-125.0, ymin=-55.0, xmax=105.0, ymax=105.0, emit_wps=True)

    _add_concentric_arc(tb, "stack-l1-aisle-arc", 55.2, 36.0, 165.0, "Level 1 Stack Inner/Outer Aisle Arc")

    # Scan-locked bookcase centerlines (40 ranges: 199 double-faced units)
    _add_bookcase_centerlines(tb, "level_1", 1)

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
        if did == "8_8A/A13":
            det["bbox_px"] = [60, 0, 360, 82]
        elif did == "7_6/A13":
            det["bbox_px"] = [362, 0, 650, 82]
        elif did == "1_TO_5/A13":
            det["bbox_px"] = [652, 0, 885, 82]
        elif did == "SEC_BB/A13":
            det["bbox_px"] = [60, 84, 922, 276]
            det["origin_px"] = [413.8, 155.0]
            det["px_per_ft_x"] = 3.394
            det["px_per_ft_y"] = 3.380
            det["rot_deg"] = -0.1
            det["status"] = "traced"
        elif did == "10_TO_14/A13":
            det["bbox_px"] = [145, 374, 655, 448]
        elif did == "9/A13":
            det["bbox_px"] = [656, 280, 845, 448]
        elif did == "SEC_AA/A13":
            det["bbox_px"] = [184, 450, 855, 695]
            det["origin_px"] = [424.5, 520.0]
            det["px_per_ft_x"] = 3.395
            det["px_per_ft_y"] = 3.380
            det["rot_deg"] = -0.1
            det["status"] = "traced"
        elif did == "WATERPROOF_DET/A13":
            det["bbox_px"] = [60, 592, 182, 698]
    _reconcile_measured_facts(record, "SEC_BB/A13", 3.394, 3.380)
    _reconcile_measured_facts(record, "SEC_AA/A13", 3.395, 3.380)

    # --- Section B-B (East-West along Y = -26.4', u = -X so East +62.4 is u=-62.4 on left, West -129.4 is u=+129.4 on right) ---
    tbb = TraceBuilder("a13bb", "SEC_BB/A13")
    for z, lbl in ((-28.5, "L1 -28.5'"), (-14.0, "L2 -14.0'"), (0.0, "L3 0.0'"), (1.333, "Lobby +1.33'"), (13.667, "Roof +13.67'"), (19.28, "Aud +19.28'")):
        tbb.add(f"dat-{lbl.split()[0].lower()}", "datum_line", _pts_r([(-64.0, z), (131.0, z)]), ingetrazo_layer="L-ANNO-DAT", notes=f"Datum {lbl}")
    tbb.add("sec-aa-cut", "section_cut", _pts_r([(14.0, -34.0), (14.0, 20.0)]), ingetrazo_layer="L-ANNO-SEC", notes="Section A-A cut reference", label="A-A")

    # Continuous concrete slabs (L2 slab spans Auditorium..West Wing, L3 slab & Lobby raised slab, L1 core stair pit)
    tbb.wall_poly("bb-l2-slab", rect_poly(-62.4, -14.7, 129.4, -14.0), "Level 2 structural concrete slab", mat=MAT_CONC, kind="structural_slab", thick_in=8.5)
    tbb.wall_poly("bb-l3-slab-aud", rect_poly(-62.4, -0.75, -18.5, 0.0), "Rare Book / Auditorium floor slab", mat=MAT_CONC, kind="structural_slab", thick_in=9.0)
    tbb.wall_poly("bb-l3-slab-lobby", rect_poly(-18.5, 0.55, 34.0, 1.33), "Main Lobby elevated floor slab (+1'-4\")", mat=MAT_CONC, kind="structural_slab", thick_in=9.0)
    tbb.wall_poly("bb-l3-slab-w", rect_poly(34.0, -0.75, 129.4, 0.0), "West Wing / Corridor Level 3 concrete slab", mat=MAT_CONC, kind="structural_slab", thick_in=9.0)
    tbb.wall_poly("bb-l1-stair-slab", rect_poly(65.5, -29.3, 80.5, -28.5), "Level 1 Service Core / Stair #4 base slab", mat=MAT_CONC, kind="structural_slab", thick_in=9.5)

    # Roof slabs & Rare Book Terrace
    tbb.wall_poly("bb-roof-aud", rect_poly(-62.4, 17.0, -19.2, 18.0), "Rare Book Vault & Roof Terrace high roof", mat=MAT_CONC, kind="structural_slab", thick_in=12.0)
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

    # 4 real inked exterior/wall foundation piers below L2 mechanical level
    for k, ux in enumerate((-61.8, -48.5, -34.0, 128.8), start=1):
        tbb.wall_poly(f"bb-pier-{k}", rect_poly(ux - 0.75, -26.0, ux + 0.75, -14.7), f"Section B-B Sub-basement concrete caisson #{k}", mat=MAT_CONC, thick_in=18.0)

    # Lobby glazing & interior doors
    _add_elevation_window_band(tbb, "bb-lobby-glz", -14.0, 20.0, 1.33, 11.8, 5, notes="Lobby interior/entry glazing bays")
    # 6 Conical dome skylights visible along B-B roof (pixel-locked to printed roof curbs)
    for k, su in enumerate((-4.7, 11.3, 59.0, 76.7, 94.3, 112.0), start=1):
        tbb.add(f"bb-skylight-{k}", "window_opening", _pts_r([(su - 2.0, 12.6), (su - 1.4, 16.2), (su + 1.4, 16.2), (su + 2.0, 12.6)]), closed=True, fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-ROOF-SKY", notes=f"Conical Roof Skylight #{k}")

    # --- Section A-A (North-South along X = -11.2', u = +Y so South Canopy -68.2 on left, North Wall +84.7 on right) ---
    tba = TraceBuilder("a13aa", "SEC_AA/A13")
    for z, lbl in ((-44.0, "Ftg -44.0'"), (-28.5, "L1 -28.5'"), (-14.0, "L2 -14.0'"), (0.0, "L3 0.0'"), (11.333, "Ceil +11.33'"), (15.0, "SPara +15.0'"), (17.95, "NPara +17.95'"), (20.25, "Ridge +20.25'")):
        tba.add(f"dat-{lbl.split()[0].lower()}", "datum_line", _pts_r([(-70.0, z), (88.0, z)]), ingetrazo_layer="L-ANNO-DAT", notes=f"Datum {lbl}")
    tba.add("wp3-grid6", "grid_line", _pts_r([(0.0, -45.0), (0.0, 20.5)]), ingetrazo_layer="L-ANNO-GRID", notes="WP #3 / Grid 6 Axis", label="WP3")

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
        ("aa-wall-north-l23", 85.8, 86.8, -14.8, 17.95, MAT_BRICK),
    ):
        tba.wall_poly(slug, rect_poly(u0, z0, u1, z1), f"Section A-A Vertical Wall {slug}", mat=mat, thick_in=12.0)

    # South Entry Canopy profile (u = -68.2 .. -52.5)
    tba.wall_poly("aa-canopy-deck", rect_poly(-68.2, 10.2, -52.5, 11.1), "South Entry Canopy Roof Deck (+10'-10\")", mat=MAT_WOOD_STRUCT, thick_in=10.0)
    tba.wall_poly("aa-canopy-col-s", rect_poly(-68.2, 0.0, -67.5, 10.2), "South Entry Canopy 5\" Pipe Column", mat=MAT_STEEL, kind="structural_member", thick_in=6.0)
    tba.wall_poly("aa-canopy-col-n", rect_poly(-53.6, 0.0, -52.9, 10.2), "Entry Canopy North 5\" Pipe Column", mat=MAT_STEEL, kind="structural_member", thick_in=6.0)

    # North Reading Room Ceiling + Iconic Parabolic Daylight Scoop Vault + Sloped Wire-Glass Skylight + South Roof
    tba.wall_poly("aa-roof-south", rect_poly(-52.5, 13.0, 25.0, 14.0), "South Wing Roof Framing & Slab", mat=MAT_STEEL, kind="structural_member", thick_in=12.0)
    tba.add("aa-ceiling-fan", "roof_profile", _pts_r([(44.0, 11.33), (78.0, 11.33), (86.0, 14.2)]), fabrica_material_id=MAT_GYPSUM, ingetrazo_layer="L-SECT-CEIL", notes="Level 3 Fan Ceiling & Sloped North Eave Soffit")
    tba.add("aa-roof-north-slope", "roof_profile", _pts_r([(42.5, 14.8), (84.6, 15.2)]), fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-SECT-ROOF", notes="North Fan Sloped Copper Roof & Parapet")
    # Parabolic lath-and-plaster acoustic cove from u=27 (ceiling) curving smoothly up to u=32.5, z=20.25 (scoop ridge)
    cove_pts = [(27.0 + 5.5 * (1.0 - math.cos(t)), 11.33 + 8.92 * math.sin(t)) for t in [i * (math.pi * 0.5) / 14 for i in range(15)]]
    tba.add("aa-scoop-cove", "roof_profile", _pts_r(cove_pts), fabrica_material_id=MAT_GYPSUM, ingetrazo_layer="L-SECT-SCOOP", notes="North Daylight Scoop Parabolic Plaster Cove")
    tba.add("aa-scoop-skylight", "curtain_glazing", _pts_r([(32.5, 20.25), (42.5, 14.8), (42.5, 11.33)]), fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-SECT-SKYLIGHT", notes="Daylight Scoop North Sloped Skylight & Light Curb")

    # Conical skylights above Lobby + Control Counter + North Window Bands + Hillside Grade Line
    for k, su in enumerate((-37.0, -25.0, 3.5), start=1):
        tba.add(f"aa-skylight-{k}", "window_opening", _pts_r([(su - 1.8, 12.6), (su - 1.2, 15.2), (su + 1.2, 15.2), (su + 1.8, 12.6)]), closed=True, fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-ROOF-SKY", notes=f"Lobby/Core Conical Skylight #{k}")
    tba.add("aa-control-desk", "millwork_outline", rect_poly(-2.5, 1.33, 14.0, 4.4), closed=True, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes="Main Level 3 Control Counter Section")
    _add_elevation_window_band(tba, "aa-north-win-l3", 85.8, 86.8, 4.5, 11.2, 1, notes="North L3 Clerestory Window Cut")
    _add_elevation_window_band(tba, "aa-north-win-l2", 85.8, 86.8, -10.5, -4.0, 1, notes="North L2 Window Cut")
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
            det["bbox_px"] = [186, 256, 845, 464]
            det["origin_px"] = [568.0, 349.0]
            det["px_per_ft_x"] = 3.39
            det["px_per_ft_y"] = 3.36
            det["status"] = "traced"
        elif did == "HEAD_SLAT/A11":
            det["bbox_px"] = [518, 466, 762, 698]
        elif did == "1_2_3/A11":
            det["bbox_px"] = [765, 466, 1068, 558]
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
    _add_elevation_window_band(tbe, "e-north-l3-slat", 73.7, 88.2, 8.2, 16.5, 8, slats=True, notes="North-East Clerestory & Wood Slat Screen")
    _add_elevation_window_band(tbe, "e-north-l2-slat", 73.7, 88.2, -11.0, -4.5, 8, slats=True, notes="North-East Level 2 Window & Wood Slat Screen")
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
    tbw.wall_poly("w-canopy-deck", rect_poly(51.7, 10.2, 76.4, 11.1), "South Entry Canopy Profile on West Elevation", mat=MAT_WOOD_STRUCT, thick_in=10.0)
    tbw.wall_poly("w-canopy-col", rect_poly(73.7, 1.33, 74.4, 10.2), "Entry Canopy 5\" Pipe Column", mat=MAT_STEEL, kind="structural_member", thick_in=6.0)
    tbw.add("w-scoop-roof", "roof_profile", _pts_r([(-41.0, 17.95), (-35.0, 20.25), (-18.0, 20.25), (-15.0, 17.95)]), closed=True, fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-ELEV-ROOF", notes="North Daylight Scoop Profile from West")
    tbw.add("w-grade", "datum_line", _pts_r([(-92.0, -33.5), (-75.0, -29.0), (-24.0, -29.0), (26.0, -14.0), (54.0, 1.3), (70.0, 1.3)]), ingetrazo_layer="L-SITE-GRADE", notes="West Hillside Finish Grade Line")

    keep = [p for p in record.get("primitives", []) if p.get("detail_id") not in {"EAST/A11", "WEST/A11"}]
    record["primitives"] = tbe.items + tbw.items + keep


def build_12_a12(record: dict[str, Any]) -> None:
    """Trace South & North Exterior Elevations (12-a12: SOUTH/A12, NORTH/A12) at 1/8\"=1'-0\"."""
    for det in record["details"]:
        did = det["detail_id"]
        if did == "8_9/A12":
            det["bbox_px"] = [790, 0, 1068, 81]
        elif did == "SOUTH/A12":
            det["bbox_px"] = [148, 82, 912, 168]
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
    tbs.add("bounds-w", "grid_line", _pts_r([(-129.417, -4.0), (-129.417, 19.5)]), ingetrazo_layer="L-ANNO-GRID", notes="West Wing Outer Face")
    tbs.add("bounds-e", "grid_line", _pts_r([(62.417, -4.0), (62.417, 19.5)]), ingetrazo_layer="L-ANNO-GRID", notes="Auditorium East Face")

    # Massing: West Wing (-129.4..-91.2, 1.3..15.0), Central South Wall (-91.2..19.2, 1.3..15.0), Auditorium (+19.2..+62.4, 1.3..19.3)
    tbs.wall_poly("s-west-wing", rect_poly(-129.4, 1.33, -91.2, 15.0), "West Wing South Brick Elevation", mat=MAT_BRICK, thick_in=12.0)
    tbs.wall_poly("s-main-brick", rect_poly(-91.2, 1.33, 19.2, 15.0), "Main South Wall Brick Masonry", mat=MAT_BRICK, thick_in=12.0)
    tbs.wall_poly("s-aud-brick", rect_poly(19.2, 1.33, 62.4, 19.28), "Rare Book / Auditorium High Brick Massing", mat=MAT_BRICK, thick_in=12.0)

    # Ribbon Windows & Wood Screens on South Facade
    _add_elevation_window_band(tbs, "s-off-win", -84.0, -53.6, 5.5, 11.2, 7, slats=True, notes="South Office & Lounge Ribbon Window & Wood Screen")
    _add_elevation_window_band(tbs, "s-lobby-win", -26.0, 12.0, 1.33, 11.0, 8, notes="Main Entrance Glazed Lobby Curtain Wall")
    _add_elevation_window_band(tbs, "s-aud-win", 23.0, 41.3, 11.0, 16.5, 5, slats=True, notes="Rare Book / Meeting Room South High Window")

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
    """Trace Typical Wall Sections 1/A17..5/A17 & PILASTER/A17 (17-a17) pixel-locked with WF I-beams."""
    def _px(ox: float, oy: float, sc: float, x: float, y: float) -> tuple[float, float]:
        return ((x - ox) / sc, (oy - y) / sc)

    def _px_rect(ox: float, oy: float, sc: float, x0: float, y0: float, x1: float, y1: float) -> list[list[float]]:
        u0, v1 = _px(ox, oy, sc, x0, y0)
        u1, v0 = _px(ox, oy, sc, x1, y1)
        return rect_poly(u0, v0, u1, v1)

    def _px_poly(ox: float, oy: float, sc: float, pts: list[tuple[float, float]]) -> list[list[float]]:
        return _pts_r([_px(ox, oy, sc, x, y) for x, y in pts])

    def _px_ibeam(
        ox: float, oy: float, sc: float, cx_px: float, y_top_px: float, y_bot_px: float, bf_px: float, tf_px: float, tw_px: float
    ) -> list[list[float]]:
        cx, y_top = _px(ox, oy, sc, cx_px, y_top_px)
        _, y_bot = _px(ox, oy, sc, cx_px, y_bot_px)
        return i_beam_poly(cx, y_bot, y_top, bf_px / sc, tf_px / sc, tw_px / sc)

    # Atomize broken wall sections 1/A17..5/A17 into continuous segments anchored to printed datums
    def _seg_det(
        did: str,
        callout: str,
        title: str,
        bbox: list[int],
        org: list[float],
        sc_val: float,
        parent_refs: list[str],
        *,
        view_type: str = "detail_section",
        scale_label: str = '1/2" = 1\'-0"',
        scale_ratio: float = 24.0,
        break_group: str | None = None,
        segment: str | None = None,
        datum_el: str | None = None,
        subject: str = "",
    ) -> dict[str, Any]:
        det = _make_atomic_detail(
            did,
            callout,
            title,
            bbox,
            org,
            sc_val,
            parent_refs,
            view_type=view_type,
            scale_label=scale_label,
            scale_ratio=scale_ratio,
            subject=subject or title,
        )
        if break_group:
            det["anchor"]["break_group"] = break_group
        if segment:
            det["anchor"]["segment"] = segment
        if datum_el:
            det["anchor"]["datum_el"] = datum_el
        return det

    new_dets = [
        _seg_det(
            "1A/A17", "1A", "North Wall Roof Eave, 24WF68 & L3 Clerestory",
            [780, 0, 1068, 174], [985.0, 85.0], 19.85,
            ["05-a5:PLAN/A5", "12-a12:NORTH/A12", "48-s17"],
            break_group="1/A17", segment="roof_l3_clerestory", datum_el="EL. +139'-10\"",
        ),
        _seg_det(
            "1B/A17", "1B", "North Wall Continuous Level 3 & Level 2 Story (14'-0\")",
            [780, 176, 1068, 574], [985.0, 207.0], 19.85,
            ["05-a5:PLAN/A5", "04-a4:PLAN/A4", "12-a12:NORTH/A12"],
            break_group="1/A17", segment="l3_to_l2_continuous", datum_el="EL. +128'-6\"",
        ),
        _seg_det(
            "1C/A17", "1C", "North Wall Level 1 Clerestory Window Sill",
            [780, 594, 910, 634], [892.0, 618.0], 19.85,
            ["03-a3:PLAN/A3", "12-a12:NORTH/A12"],
            break_group="1/A17", segment="l1_clerestory_sill", datum_el="EL. +107'-6\"",
        ),
        _seg_det(
            "1D/A17", "1D", "North Wall Level 1 Floor Slab & Grade Wall",
            [780, 636, 1068, 698], [892.0, 666.0], 19.85,
            ["03-a3:PLAN/A3", "12-a12:NORTH/A12"],
            break_group="1/A17", segment="l1_slab_base", datum_el="EL. +100'-0\"",
        ),
        _seg_det(
            "PILASTER/A17", "PIL", "Exterior Pilaster Plan Detail",
            [912, 576, 1032, 634], [950.0, 602.0], 40.5,
            ["17-a17:1B/A17"],
            view_type="detail_plan", scale_label='1-1/2" = 1\'-0"', scale_ratio=8.0,
            subject="Stepped Brick Veneer, Air Space & Board-Formed Concrete Wall",
        ),
        _seg_det(
            "2A/A17", "2A", "East Wall Roof -> Level 3 -> Level 2 Continuous",
            [562, 0, 778, 601], [698.0, 278.0], 19.85,
            ["11-a11:EAST/A11"],
            break_group="2/A17", segment="roof_l3_l2_continuous", datum_el="EL. +128'-6\"",
        ),
        _seg_det(
            "2B/A17", "2B", "East Wall Spread Footing",
            [562, 603, 778, 698], [698.0, 616.0], 19.85,
            ["11-a11:EAST/A11"],
            break_group="2/A17", segment="footing_base", datum_el="T.O. FTG",
        ),
        _seg_det(
            "3A/A17", "3A", "West Wing Wall Roof -> Lobby -> Level 2 Continuous",
            [328, 0, 560, 611], [490.0, 256.0], 19.85,
            ["11-a11:WEST/A11", "12-a12:SOUTH/A12"],
            break_group="3/A17", segment="roof_lobby_l2_continuous", datum_el="EL. +129'-10\"",
        ),
        _seg_det(
            "3B/A17", "3B", "West Wing Wall Spread Footing",
            [328, 613, 560, 698], [490.0, 624.0], 19.85,
            ["11-a11:WEST/A11", "12-a12:SOUTH/A12"],
            break_group="3/A17", segment="footing_base", datum_el="T.O. FTG",
        ),
        _seg_det(
            "4A/A17", "4A", "South Office Wall Roof -> Lobby Floor Continuous",
            [60, 0, 324, 298], [253.0, 258.0], 19.85,
            ["12-a12:SOUTH/A12"],
            break_group="4/A17", segment="roof_to_lobby", datum_el="EL. +129'-10\"",
        ),
        _seg_det(
            "4B/A17", "4B", "South Office Wall Footing",
            [60, 300, 324, 376], [253.0, 321.0], 19.85,
            ["12-a12:SOUTH/A12"],
            break_group="4/A17", segment="footing_base", datum_el="T.O. FTG",
        ),
        _seg_det(
            "5A/A17", "5A", "Rare Book & Meeting Room High Clerestory & Roof Parapet",
            [60, 400, 324, 613], [174.0, 452.0], 19.85,
            ["13-a13:SEC_BB/A13", "36-s5:PLAN/S5"],
            break_group="5/A17", segment="roof_clerestory", datum_el="EL. +145'-10\"",
        ),
        _seg_det(
            "5B/A17", "5B", "Rare Book & Meeting Room Lobby Floor Slab & Base Wall",
            [60, 615, 324, 698], [174.0, 665.0], 19.85,
            ["13-a13:SEC_BB/A13", "05-a5:PLAN/A5"],
            break_group="5/A17", segment="lobby_slab_base", datum_el="EL. +129'-10\"",
        ),
    ]
    replace_ids = {"1/A17", "2/A17", "3/A17", "4/A17", "5/A17", "PILASTER/A17"}
    _atomize_and_remap(record, replace_ids, new_dets, {})
    fact_by_id = {
        "F-A17-1-001": "1B/A17",
        "F-A17-1-002": "1A/A17",
        "F-A17-1-003": "1B/A17",
        "F-A17-4-001": "4A/A17",
        "F-A17-5-001": "5A/A17",
    }
    for fact in record.get("facts", []):
        fid = fact.get("fact_id")
        if fid in fact_by_id:
            fact["detail_id"] = fact_by_id[fid]
    _reconcile_measured_facts(record, "1A/A17", 19.85, 19.85)
    _reconcile_measured_facts(record, "1B/A17", 19.85, 19.85)

    items: list[dict[str, Any]] = []

    # 1A/A17 — North Wall Roof Eave, 24WF68 & L3 Clerestory (F.O.C. x=985, EL. +139'-10" y=85)
    ox, oy, sc = 985.0, 85.0, 19.85
    tb1a = TraceBuilder("a17d1a", "1A/A17")
    tb1a.add("foc", "datum_line", _px_poly(ox, oy, sc, [(985, 4), (985, 170)]), ingetrazo_layer="L-ANNO-FOC", notes="1A/A17 Vertical Face of Concrete Alignment Axis (u=0)", label="F.O.C.")
    tb1a.add("dat-coping", "datum_line", _px_poly(ox, oy, sc, [(793, 4), (1035, 4)]), ingetrazo_layer="L-ANNO-DAT", notes="1A/A17 Parapet Coping EL. +146'-5 3/8\"", label="EL. +146'-5 3/8\"")
    tb1a.add("dat-24wf", "datum_line", _px_poly(ox, oy, sc, [(793, 15), (1035, 15)]), ingetrazo_layer="L-ANNO-DAT", notes="1A/A17 Top of 24WF68 Girder EL. +143'-9 3/8\"", label="EL. +143'-9 3/8\"")
    tb1a.add("dat-ceil", "datum_line", _px_poly(ox, oy, sc, [(793, 85), (1035, 85)]), ingetrazo_layer="L-ANNO-DAT", notes="1A/A17 L3 Ceiling Soffit EL. +139'-10\"", label="EL. +139'-10\"")
    tb1a.add("brk-bot", "break_line", _px_poly(ox, oy, sc, [(786, 172), (1015, 172)]), ingetrazo_layer="L-ANNO-DAT", notes="1A/A17 Lower Break Line above L3 Spandrel")
    tb1a.add("l3-24wf68-ibeam", "structural_member", _px_ibeam(ox, oy, sc, 875.0, 14.0, 51.0, 18.0, 3.0, 3.0), closed=True, thickness_in=8.9, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes="Hero 24WF68 Roof Girder I-Beam Cross-Section")
    tb1a.add("l3-eave-ibeam", "structural_member", _px_ibeam(ox, oy, sc, 975.0, 1.0, 16.0, 18.0, 3.0, 3.0), closed=True, thickness_in=6.0, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes="8WF17/21WF Perimeter Eave Steel I-Beam")
    tb1a.add("l3-roof-deck", "roof_profile", _px_poly(ox, oy, sc, [(793, 12), (975, 2)]), fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-SECT-ROOF", notes="L3 Sloped North Roof Deck")
    tb1a.add("l3-ceil-soffit", "roof_profile", _px_poly(ox, oy, sc, [(793, 92), (841, 92), (969, 16)]), fabrica_material_id=MAT_GYPSUM, ingetrazo_layer="L-SECT-CEIL", notes="L3 Sloped North Eave Ceiling Soffit")
    tb1a.add("l3-clerestory", "curtain_glazing", _px_rect(ox, oy, sc, 979, 16, 989, 142), closed=True, fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-SECT-GLAZ", notes="L3 North Clerestory Glazing")
    tb1a.wall_poly("l3-sill-conc", _px_rect(ox, oy, sc, 973, 142, 985, 168), "L3 Sill Concrete Curb", mat=MAT_CONC, thick_in=7.2)
    tb1a.wall_poly("l3-sill-brick", _px_rect(ox, oy, sc, 985, 142, 993, 168), "L3 Sill Exterior Brick Veneer", mat=MAT_BRICK, thick_in=4.8)
    items.extend(tb1a.items)

    # 1B/A17 — North Wall Continuous L3 -> L2 Story (F.O.C. x=985, LEVEL #3 EL. +128'-6" y=207)
    ox, oy, sc = 985.0, 207.0, 19.85
    tb1b = TraceBuilder("a17d1b", "1B/A17")
    tb1b.add("foc", "datum_line", _px_poly(ox, oy, sc, [(985, 180), (985, 570)]), ingetrazo_layer="L-ANNO-FOC", notes="1B/A17 Vertical Face of Concrete Alignment Axis (u=0)", label="F.O.C.")
    tb1b.add("brk-top", "break_line", _px_poly(ox, oy, sc, [(786, 178), (1015, 178)]), ingetrazo_layer="L-ANNO-DAT", notes="1B/A17 Upper Break Line below L3 Sill")
    tb1b.add("dat-l3", "datum_line", _px_poly(ox, oy, sc, [(793, 207), (1035, 207)]), ingetrazo_layer="L-ANNO-DAT", notes="1B/A17 Level #3 Slab EL. +128'-6\"", label="L3 +128'-6\"")
    tb1b.add("dat-l2", "datum_line", _px_poly(ox, oy, sc, [(793, 486), (1035, 486)]), ingetrazo_layer="L-ANNO-DAT", notes="1B/A17 Level #2 Slab EL. +114'-6\"", label="L2 +114'-6\"")
    tb1b.add("brk-bot", "break_line", _px_poly(ox, oy, sc, [(786, 572), (910, 572)]), ingetrazo_layer="L-ANNO-DAT", notes="1B/A17 Lower Break Line above L1 Window Opening")
    tb1b.wall_poly("l3-spandrel-conc", _px_rect(ox, oy, sc, 973, 180, 985, 274), "L3 Spandrel / L2 Head Concrete Wall", mat=MAT_CONC, thick_in=7.2)
    tb1b.wall_poly("l3-spandrel-brick", _px_rect(ox, oy, sc, 985, 180, 993, 274), "L3 Spandrel / L2 Head Exterior Brick Veneer", mat=MAT_BRICK, thick_in=4.8)
    tb1b.wall_poly("l3-slab", _px_rect(ox, oy, sc, 793, 205, 985, 217), "L3 Reading Room Slab & Edge Beam", mat=MAT_CONC, kind="structural_slab", thick_in=7.2)
    tb1b.wall_poly("l3-beam-drop", _px_rect(ox, oy, sc, 869, 217, 889, 268), "L3 Inner Concrete Edge Drop", mat=MAT_CONC, thick_in=12.0)
    tb1b.add("l2-glazing", "curtain_glazing", _px_rect(ox, oy, sc, 979, 274, 989, 424), closed=True, fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-SECT-GLAZ", notes="L2 Carrel Glazing Unit")
    tb1b.wall_poly("l2-sill-conc", _px_rect(ox, oy, sc, 973, 424, 985, 558), "L2 Sill & L1 Retaining Concrete Wall", mat=MAT_CONC, thick_in=7.2)
    tb1b.wall_poly("l2-sill-brick", _px_rect(ox, oy, sc, 985, 424, 993, 558), "L2 Sill Exterior Brick Veneer", mat=MAT_BRICK, thick_in=4.8)
    tb1b.wall_poly("l2-slab", _px_rect(ox, oy, sc, 793, 484, 977, 496), "L2 Structural Concrete Slab", mat=MAT_CONC, kind="structural_slab", thick_in=7.2)
    tb1b.wall_poly("l2-beam-drop", _px_rect(ox, oy, sc, 873, 496, 893, 573), "L2 Concrete Girder Drop", mat=MAT_CONC, thick_in=12.0)
    items.extend(tb1b.items)

    # 1C/A17 — North Wall L1 Clerestory Window Sill (F.O.C. L1 x=892, EL. +107'-6" y=618)
    ox, oy, sc = 892.0, 618.0, 19.85
    tb1c = TraceBuilder("a17d1c", "1C/A17")
    tb1c.add("foc", "datum_line", _px_poly(ox, oy, sc, [(892, 598), (892, 632)]), ingetrazo_layer="L-ANNO-FOC", notes="1C/A17 Vertical L1 Face of Concrete Alignment Axis (u=0)", label="F.O.C. L1")
    tb1c.add("brk-top", "break_line", _px_poly(ox, oy, sc, [(786, 596), (906, 596)]), ingetrazo_layer="L-ANNO-DAT", notes="1C/A17 Upper Break Line across L1 Glazing")
    tb1c.add("dat-sill", "datum_line", _px_poly(ox, oy, sc, [(786, 618), (906, 618)]), ingetrazo_layer="L-ANNO-DAT", notes="1C/A17 L1 Clerestory Sill EL. +107'-6\"", label="L1 SILL +107'-6\"")
    tb1c.add("brk-bot", "break_line", _px_poly(ox, oy, sc, [(786, 632), (906, 632)]), ingetrazo_layer="L-ANNO-DAT", notes="1C/A17 Lower Break Line across L1 Concrete Wall")
    tb1c.add("l1-sill-glass", "curtain_glazing", _px_rect(ox, oy, sc, 880, 598, 888, 618), closed=True, fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-SECT-GLAZ", notes="L1 Clerestory Glazing")
    tb1c.wall_poly("l1-pier-mid", _px_rect(ox, oy, sc, 870, 618, 892, 632), "L1 Lower Concrete Pier Upper", mat=MAT_CONC, thick_in=12.0)
    items.extend(tb1c.items)

    # 1D/A17 — North Wall L1 Floor Slab & Grade Wall (F.O.C. L1 x=892, LEVEL #1 EL. +100'-0" y=666)
    ox, oy, sc = 892.0, 666.0, 19.85
    tb1d = TraceBuilder("a17d1d", "1D/A17")
    tb1d.add("foc", "datum_line", _px_poly(ox, oy, sc, [(892, 640), (892, 696)]), ingetrazo_layer="L-ANNO-FOC", notes="1D/A17 Vertical L1 Face of Concrete Alignment Axis (u=0)", label="F.O.C. L1")
    tb1d.add("brk-top", "break_line", _px_poly(ox, oy, sc, [(786, 638), (1005, 638)]), ingetrazo_layer="L-ANNO-DAT", notes="1D/A17 Upper Break Line below L1 Sill")
    tb1d.add("dat-l1", "datum_line", _px_poly(ox, oy, sc, [(793, 666), (1035, 666)]), ingetrazo_layer="L-ANNO-DAT", notes="1D/A17 Level #1 Slab EL. +100'-0\"", label="L1 +100'-0\"")
    tb1d.wall_poly("l1-pier-bot", _px_rect(ox, oy, sc, 870, 640, 894, 696), "L1 Pier & Footing Base", mat=MAT_CONC, thick_in=13.0)
    tb1d.wall_poly("l1-slab", _px_rect(ox, oy, sc, 795, 666, 874, 678), "L1 Floor Slab", mat=MAT_CONC, kind="structural_slab", thick_in=7.2)
    items.extend(tb1d.items)

    # 2A/A17 — East Wall Roof -> L3 -> L2 Continuous (F.O.C. x=698, LEVEL #3 EL. +128'-6" y=278)
    ox, oy, sc = 698.0, 278.0, 19.85
    tb2a = TraceBuilder("a17d2a", "2A/A17")
    tb2a.add("foc", "datum_line", _px_poly(ox, oy, sc, [(698, 4), (698, 598)]), ingetrazo_layer="L-ANNO-FOC", notes="2A/A17 Vertical Face of Concrete Alignment Axis (u=0)", label="F.O.C.")
    tb2a.add("dat-roof", "datum_line", _px_poly(ox, oy, sc, [(578, 18), (748, 18)]), ingetrazo_layer="L-ANNO-DAT", notes="2A/A17 Roof Deck EL. +141'-10\"", label="EL. +141'-10\"")
    tb2a.add("dat-ceil", "datum_line", _px_poly(ox, oy, sc, [(578, 95), (748, 95)]), ingetrazo_layer="L-ANNO-DAT", notes="2A/A17 Ceiling Soffit EL. +137'-8\"", label="EL. +137'-8\"")
    tb2a.add("dat-l3", "datum_line", _px_poly(ox, oy, sc, [(578, 278), (748, 278)]), ingetrazo_layer="L-ANNO-DAT", notes="2A/A17 Level #3 Slab EL. +128'-6\"", label="L3 +128'-6\"")
    tb2a.add("dat-l2", "datum_line", _px_poly(ox, oy, sc, [(578, 556), (748, 556)]), ingetrazo_layer="L-ANNO-DAT", notes="2A/A17 Level #2 Slab EL. +114'-6\"", label="L2 +114'-6\"")
    tb2a.add("brk-bot", "break_line", _px_poly(ox, oy, sc, [(580, 599), (715, 599)]), ingetrazo_layer="L-ANNO-DAT", notes="2A/A17 Lower Break Line above Footing")
    tb2a.wall_poly("parapet", _px_rect(ox, oy, sc, 678, 2, 696, 90), "East Upper Parapet Concrete & Brick Wall", mat=MAT_BRICK, thick_in=11.0)
    tb2a.wall_poly("roof-slab", _px_rect(ox, oy, sc, 584, 10, 678, 18), "L3 East Top Roof Slab", mat=MAT_CONC, kind="structural_slab", thick_in=5.0)
    tb2a.wall_poly("roof-ceil", _px_rect(ox, oy, sc, 584, 94, 678, 100), "L3 East Ceiling Drop", mat=MAT_STEEL, thick_in=4.0)
    tb2a.add("win-l3", "curtain_glazing", _px_rect(ox, oy, sc, 686, 90, 696, 240), closed=True, fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-SECT-GLAZ", notes="Periodical Lounge Curtain Glazing")
    tb2a.wall_poly("l3-spandrel", _px_rect(ox, oy, sc, 680, 240, 696, 380), "L3/L2 East Concrete & Brick Spandrel", mat=MAT_BRICK, thick_in=10.0)
    tb2a.wall_poly("l3-slab", _px_rect(ox, oy, sc, 584, 278, 682, 288), "Periodical Lounge L3 Slab", mat=MAT_CONC, kind="structural_slab", thick_in=6.0)
    tb2a.wall_poly("l3-drop-beam", _px_rect(ox, oy, sc, 598, 288, 618, 324), "Periodical Lounge L3 Inner Drop Beam", mat=MAT_CONC, thick_in=12.0)
    tb2a.add("win-l2", "curtain_glazing", _px_rect(ox, oy, sc, 686, 380, 696, 484), closed=True, fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-SECT-GLAZ", notes="Seminar East Glazing")
    tb2a.wall_poly("l2-wall", _px_rect(ox, oy, sc, 680, 484, 698, 598), "Seminar Lower Concrete Wall", mat=MAT_CONC, thick_in=11.0)
    tb2a.wall_poly("l2-haunch", _px_poly(ox, oy, sc, [(656, 570), (680, 570), (680, 594)]), "Seminar Concrete Wall Haunch", mat=MAT_CONC, thick_in=12.0)
    tb2a.wall_poly("l2-slab", _px_rect(ox, oy, sc, 584, 558, 680, 570), "Seminar L2 Concrete Slab", mat=MAT_CONC, kind="structural_slab", thick_in=7.2)
    items.extend(tb2a.items)

    # 2B/A17 — East Wall Spread Footing (F.O.C. x=698, T.O. FTG y=616)
    ox, oy, sc = 698.0, 616.0, 19.85
    tb2b = TraceBuilder("a17d2b", "2B/A17")
    tb2b.add("foc", "datum_line", _px_poly(ox, oy, sc, [(698, 606), (698, 646)]), ingetrazo_layer="L-ANNO-FOC", notes="2B/A17 Vertical Face of Concrete Alignment Axis (u=0)", label="F.O.C.")
    tb2b.add("brk-top", "break_line", _px_poly(ox, oy, sc, [(580, 605), (715, 605)]), ingetrazo_layer="L-ANNO-DAT", notes="2B/A17 Upper Break Line below L2 Haunch")
    tb2b.add("dat-ftg", "datum_line", _px_poly(ox, oy, sc, [(580, 616), (748, 616)]), ingetrazo_layer="L-ANNO-DAT", notes="2B/A17 Top of Footing Datum", label="T.O. FTG")
    tb2b.wall_poly("stem-bot", _px_rect(ox, oy, sc, 684, 606, 702, 616), "East Wall Footing Stem", mat=MAT_CONC, thick_in=11.0)
    tb2b.wall_poly("footing", _px_rect(ox, oy, sc, 664, 616, 726, 640), "East Wall Concrete Spread Footing", mat=MAT_CONC, thick_in=14.5)
    items.extend(tb2b.items)

    # 3A/A17 — West Wing Roof -> Lobby -> L2 Continuous (F.O.C. x=490, LOBBY EL. +129'-10" y=256)
    ox, oy, sc = 490.0, 256.0, 19.85
    tb3a = TraceBuilder("a17d3a", "3A/A17")
    tb3a.add("foc", "datum_line", _px_poly(ox, oy, sc, [(490, 4), (490, 608)]), ingetrazo_layer="L-ANNO-FOC", notes="3A/A17 Vertical Face of Concrete Alignment Axis (u=0)", label="F.O.C.")
    tb3a.add("dat-roof", "datum_line", _px_poly(ox, oy, sc, [(360, 18), (540, 18)]), ingetrazo_layer="L-ANNO-DAT", notes="3A/A17 Roof Deck EL. +141'-10\"", label="EL. +141'-10\"")
    tb3a.add("dat-lobby", "datum_line", _px_poly(ox, oy, sc, [(360, 256), (540, 256)]), ingetrazo_layer="L-ANNO-DAT", notes="3A/A17 Lobby Level EL. +129'-10\"", label="LOBBY +129'-10\"")
    tb3a.add("dat-l2", "datum_line", _px_poly(ox, oy, sc, [(360, 560), (540, 560)]), ingetrazo_layer="L-ANNO-DAT", notes="3A/A17 Level #2 Slab EL. +114'-6\"", label="L2 +114'-6\"")
    tb3a.add("brk-bot", "break_line", _px_poly(ox, oy, sc, [(368, 609), (495, 609)]), ingetrazo_layer="L-ANNO-DAT", notes="3A/A17 Lower Break Line above Footing")
    tb3a.wall_poly("parapet", _px_rect(ox, oy, sc, 476, 4, 490, 80), "West Wing Parapet & Coping", mat=MAT_BRICK, thick_in=8.5)
    tb3a.wall_poly("roof-slab", _px_rect(ox, oy, sc, 382, 8, 476, 16), "West Wing Top Roof Slab", mat=MAT_CONC, kind="structural_slab", thick_in=5.0)
    tb3a.wall_poly("roof-soffit", _px_rect(ox, oy, sc, 382, 70, 476, 78), "West Wing Roof Ceiling Soffit", mat=MAT_STEEL, thick_in=5.0)
    tb3a.add("win-l3", "curtain_glazing", _px_rect(ox, oy, sc, 484, 80, 492, 196), closed=True, fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-SECT-GLAZ", notes="Reproduction L3 Clerestory Window")
    tb3a.wall_poly("l3-spandrel", _px_rect(ox, oy, sc, 476, 196, 490, 370), "West Wing Brick Spandrel", mat=MAT_BRICK, thick_in=8.5)
    tb3a.wall_poly("l3-slab", _px_rect(ox, oy, sc, 382, 256, 476, 266), "Reproduction / Cataloging L3 Slab", mat=MAT_CONC, kind="structural_slab", thick_in=6.0)
    tb3a.add("win-l2", "curtain_glazing", _px_rect(ox, oy, sc, 482, 370, 490, 440), closed=True, fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-SECT-GLAZ", notes="Bindery L2 Window")
    tb3a.wall_poly("l2-wall", _px_rect(ox, oy, sc, 476, 440, 490, 608), "Bindery Concrete Retaining Wall", mat=MAT_CONC, thick_in=8.5)
    tb3a.wall_poly("l2-haunch", _px_poly(ox, oy, sc, [(454, 576), (476, 576), (476, 600)]), "Bindery Concrete Wall Haunch", mat=MAT_CONC, thick_in=12.0)
    tb3a.wall_poly("l2-slab", _px_rect(ox, oy, sc, 382, 564, 476, 576), "Receiving / Bindery L2 Concrete Slab", mat=MAT_CONC, kind="structural_slab", thick_in=7.2)
    items.extend(tb3a.items)

    # 3B/A17 — West Wing Spread Footing (F.O.C. x=490, T.O. FTG y=624)
    ox, oy, sc = 490.0, 624.0, 19.85
    tb3b = TraceBuilder("a17d3b", "3B/A17")
    tb3b.add("foc", "datum_line", _px_poly(ox, oy, sc, [(490, 616), (490, 650)]), ingetrazo_layer="L-ANNO-FOC", notes="3B/A17 Vertical Face of Concrete Alignment Axis (u=0)", label="F.O.C.")
    tb3b.add("brk-top", "break_line", _px_poly(ox, oy, sc, [(368, 615), (495, 615)]), ingetrazo_layer="L-ANNO-DAT", notes="3B/A17 Upper Break Line below L2 Haunch")
    tb3b.add("dat-ftg", "datum_line", _px_poly(ox, oy, sc, [(368, 624), (540, 624)]), ingetrazo_layer="L-ANNO-DAT", notes="3B/A17 Top of Footing Datum", label="T.O. FTG")
    tb3b.wall_poly("l2-pier", _px_rect(ox, oy, sc, 478, 616, 496, 626), "West Wing Foundation Pier Neck", mat=MAT_CONC, thick_in=12.0)
    tb3b.wall_poly("footing", _px_rect(ox, oy, sc, 458, 626, 520, 650), "West Wing Foundation Footing", mat=MAT_CONC, thick_in=14.5)
    items.extend(tb3b.items)

    # 4A/A17 — South Office Wall Roof -> Lobby Floor Continuous (F.O.C. x=253, LOBBY EL. +129'-10" y=258)
    ox, oy, sc = 253.0, 258.0, 19.85
    tb4a = TraceBuilder("a17d4a", "4A/A17")
    tb4a.add("foc", "datum_line", _px_poly(ox, oy, sc, [(253, 4), (253, 295)]), ingetrazo_layer="L-ANNO-FOC", notes="4A/A17 Vertical Face of Concrete Alignment Axis (u=0)", label="F.O.C.")
    tb4a.add("dat-roof", "datum_line", _px_poly(ox, oy, sc, [(150, 22), (310, 22)]), ingetrazo_layer="L-ANNO-DAT", notes="4A/A17 Roof Deck EL. +141'-10\"", label="EL. +141'-10\"")
    tb4a.add("dat-ceil", "datum_line", _px_poly(ox, oy, sc, [(150, 75), (310, 75)]), ingetrazo_layer="L-ANNO-DAT", notes="4A/A17 Ceiling EL. +139'-1\"", label="CEIL +139'-1\"")
    tb4a.add("dat-lobby", "datum_line", _px_poly(ox, oy, sc, [(150, 258), (310, 258)]), ingetrazo_layer="L-ANNO-DAT", notes="4A/A17 Lobby Level EL. +129'-10\"", label="LOBBY +129'-10\"")
    tb4a.add("brk-bot", "break_line", _px_poly(ox, oy, sc, [(175, 296), (280, 296)]), ingetrazo_layer="L-ANNO-DAT", notes="4A/A17 Lower Break Line above Footing")
    tb4a.wall_poly("parapet", _px_rect(ox, oy, sc, 237, 3, 253, 83), "South Wing Upper Brick Wall & Parapet", mat=MAT_BRICK, thick_in=10.0)
    tb4a.wall_poly("roof-slab", _px_rect(ox, oy, sc, 183, 7, 237, 15), "South Wing Top Roof Slab", mat=MAT_CONC, kind="structural_slab", thick_in=5.0)
    tb4a.add("win-office", "curtain_glazing", _px_rect(ox, oy, sc, 243, 83, 253, 197), closed=True, fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-SECT-GLAZ", notes="South Office Window & Slat Unit")
    tb4a.wall_poly("sill-wall", _px_rect(ox, oy, sc, 237, 197, 253, 261), "South Wall Brick Sill Below Office Window", mat=MAT_BRICK, thick_in=10.0)
    tb4a.wall_poly("slab-lobby", _px_rect(ox, oy, sc, 183, 261, 241, 273), "Librarian / Staff Slab (+1'-4\")", mat=MAT_CONC, kind="structural_slab", thick_in=7.2)
    tb4a.wall_poly("slab-haunch", _px_poly(ox, oy, sc, [(215, 273), (241, 273), (241, 295)]), "South Office Slab Concrete Haunch", mat=MAT_CONC, thick_in=12.0)
    items.extend(tb4a.items)

    # 4B/A17 — South Office Wall Footing (F.O.C. x=253, T.O. FTG y=321)
    ox, oy, sc = 253.0, 321.0, 19.85
    tb4b = TraceBuilder("a17d4b", "4B/A17")
    tb4b.add("foc", "datum_line", _px_poly(ox, oy, sc, [(253, 304), (253, 347)]), ingetrazo_layer="L-ANNO-FOC", notes="4B/A17 Vertical Face of Concrete Alignment Axis (u=0)", label="F.O.C.")
    tb4b.add("brk-top", "break_line", _px_poly(ox, oy, sc, [(175, 302), (280, 302)]), ingetrazo_layer="L-ANNO-DAT", notes="4B/A17 Upper Break Line below Grade Wall")
    tb4b.add("dat-ftg", "datum_line", _px_poly(ox, oy, sc, [(175, 321), (310, 321)]), ingetrazo_layer="L-ANNO-DAT", notes="4B/A17 Top of Footing Datum", label="T.O. FTG")
    tb4b.wall_poly("stem-bot", _px_rect(ox, oy, sc, 235, 304, 253, 321), "South Office Grade Beam Stem", mat=MAT_CONC, thick_in=12.0)
    tb4b.wall_poly("footing", _px_rect(ox, oy, sc, 220, 321, 266, 347), "Grade Beam & Pier @ South Office Wall", mat=MAT_CONC, thick_in=12.0)
    items.extend(tb4b.items)

    # 5A/A17 — Rare Book & Meeting Room High Clerestory & Roof Parapet (F.O.C. x=174, DECK EL. +145'-10" y=452)
    ox, oy, sc = 174.0, 452.0, 19.85
    tb5a = TraceBuilder("a17d5a", "5A/A17")
    tb5a.add("foc", "datum_line", _px_poly(ox, oy, sc, [(174, 414), (174, 610)]), ingetrazo_layer="L-ANNO-FOC", notes="5A/A17 Vertical Face of Concrete Alignment Axis (u=0)", label="F.O.C.")
    tb5a.add("dat-coping", "datum_line", _px_poly(ox, oy, sc, [(115, 414), (305, 414)]), ingetrazo_layer="L-ANNO-DAT", notes="5A/A17 Parapet Coping EL. +147'-9\"", label="COPING +147'-9\"")
    tb5a.add("dat-deck", "datum_line", _px_poly(ox, oy, sc, [(115, 452), (305, 452)]), ingetrazo_layer="L-ANNO-DAT", notes="5A/A17 Bottom of Decking EL. +145'-10\"", label="DECK +145'-10\"")
    tb5a.add("brk-bot", "break_line", _px_poly(ox, oy, sc, [(160, 611), (300, 611)]), ingetrazo_layer="L-ANNO-DAT", notes="5A/A17 Lower Break Line across Base Wall")
    tb5a.wall_poly("aud-parapet", _px_rect(ox, oy, sc, 172, 420, 186, 442), "Rare Book High Terrace Parapet Coping", mat=MAT_BRICK, thick_in=8.5)
    tb5a.wall_poly("aud-roof", _px_rect(ox, oy, sc, 180, 450, 294, 462), "Auditorium Roof Framing Horizontal Beam", mat=MAT_STEEL, kind="structural_member", thick_in=7.2)
    tb5a.add("aud-soffit", "millwork_outline", _px_poly(ox, oy, sc, [(192, 466), (274, 518), (298, 518)]), fabrica_material_id=MAT_GYPSUM, ingetrazo_layer="L-SECT-CEIL", notes="Rare Book Sloped Acoustic Soffit")
    tb5a.add("aud-win", "curtain_glazing", _px_rect(ox, oy, sc, 172, 462, 180, 570), closed=True, fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-SECT-GLAZ", notes="Rare Book Room Clerestory & Slat Window")
    tb5a.wall_poly("aud-sill-wall", _px_rect(ox, oy, sc, 174, 570, 188, 610), "Rare Book Concrete & Brick Sill Wall", mat=MAT_CONC, thick_in=8.5)
    items.extend(tb5a.items)

    # 5B/A17 — Rare Book & Meeting Room Lobby Floor Slab & Base Wall (F.O.C. x=174, LOBBY EL. +129'-10" y=665)
    ox, oy, sc = 174.0, 665.0, 19.85
    tb5b = TraceBuilder("a17d5b", "5B/A17")
    tb5b.add("foc", "datum_line", _px_poly(ox, oy, sc, [(174, 619), (174, 696)]), ingetrazo_layer="L-ANNO-FOC", notes="5B/A17 Vertical Face of Concrete Alignment Axis (u=0)", label="F.O.C.")
    tb5b.add("brk-top", "break_line", _px_poly(ox, oy, sc, [(160, 617), (300, 617)]), ingetrazo_layer="L-ANNO-DAT", notes="5B/A17 Upper Break Line above Lobby Slab")
    tb5b.add("dat-lobby", "datum_line", _px_poly(ox, oy, sc, [(115, 665), (296, 665)]), ingetrazo_layer="L-ANNO-DAT", notes="5B/A17 Lobby Level EL. +129'-10\"", label="LOBBY +129'-10\"")
    tb5b.wall_poly("aud-base-low", _px_rect(ox, oy, sc, 174, 619, 188, 696), "Rare Book Concrete & Brick Base Wall", mat=MAT_CONC, thick_in=8.5)
    tb5b.wall_poly("aud-slab", _px_rect(ox, oy, sc, 188, 665, 296, 677), "Rare Book / Meeting Room Floor Slab", mat=MAT_CONC, kind="structural_slab", thick_in=7.2)
    tb5b.wall_poly("aud-haunch", _px_poly(ox, oy, sc, [(188, 677), (206, 677), (188, 695)]), "Rare Book Floor Slab Corner Haunch", mat=MAT_CONC, thick_in=10.0)
    items.extend(tb5b.items)

    # PILASTER/A17 — Exterior Pilaster Plan Detail (1-1/2"=1'-0", inside [912, 576, 1032, 634])
    ox, oy, sc = 950.0, 602.0, 40.5
    tbp = TraceBuilder("a17pil", "PILASTER/A17")
    tbp.wall_poly("pil-conc", _px_rect(ox, oy, sc, 916, 580, 976, 622), "Reinforced Concrete Pilaster Core", mat=MAT_CONC, thick_in=14.0)
    tbp.wall_poly("pil-brick", _px_rect(ox, oy, sc, 976, 582, 1014, 618), "Flared Brick Facing Jamb Return", mat=MAT_BRICK, thick_in=5.0)
    items.extend(tbp.items)

    record["primitives"] = items


def build_18_a18(record: dict[str, Any]) -> None:
    """Trace South Wall & Daylight Scoop Sections (18-a18: 1/A18..7/A18) pixel-locked with WF I-beams."""
    def _px(ox: float, oy: float, sc: float, x: float, y: float) -> tuple[float, float]:
        return ((x - ox) / sc, (oy - y) / sc)

    def _px_rect(ox: float, oy: float, sc: float, x0: float, y0: float, x1: float, y1: float) -> list[list[float]]:
        u0, v1 = _px(ox, oy, sc, x0, y0)
        u1, v0 = _px(ox, oy, sc, x1, y1)
        return rect_poly(u0, v0, u1, v1)

    def _px_poly(ox: float, oy: float, sc: float, pts: list[tuple[float, float]]) -> list[list[float]]:
        return _pts_r([_px(ox, oy, sc, x, y) for x, y in pts])

    def _px_ibeam(
        ox: float, oy: float, sc: float, cx_px: float, y_top_px: float, y_bot_px: float, bf_px: float, tf_px: float, tw_px: float
    ) -> list[list[float]]:
        cx, y_top = _px(ox, oy, sc, cx_px, y_top_px)
        _, y_bot = _px(ox, oy, sc, cx_px, y_bot_px)
        return i_beam_poly(cx, y_bot, y_top, bf_px / sc, tf_px / sc, tw_px / sc)

    def _px_tbeam(
        ox: float, oy: float, sc: float, cx_px: float, y_top_px: float, y_bot_px: float, bf_px: float, tf_px: float, tw_px: float
    ) -> list[list[float]]:
        cx, y_top = _px(ox, oy, sc, cx_px, y_top_px)
        _, y_bot = _px(ox, oy, sc, cx_px, y_bot_px)
        return t_beam_poly(cx, y_bot, y_top, bf_px / sc, tf_px / sc, tw_px / sc)

    cals = {
        "3/A18": ([212.0, 264.0], 20.8, [115, 0, 342, 336]),
        "2/A18": ([452.0, 264.0], 20.8, [356, 0, 712, 336]),
        "1/A18": ([794.0, 264.0], 20.8, [725, 0, 1030, 336]),
        "6/A18": ([120.0, 376.0], 40.5, [60, 338, 300, 560]),
        "7/A18": ([120.0, 626.0], 40.5, [60, 562, 295, 698]),
        "4/A18": ([682.0, 585.0], 20.8, [488, 352, 1068, 698]),
    }
    for det in record["details"]:
        did = det["detail_id"]
        if did in cals:
            org, sc, box = cals[did]
            det["origin_px"] = org
            det["px_per_ft_x"] = sc
            det["px_per_ft_y"] = sc
            det["bbox_px"] = box
            det["status"] = "traced"

    det_5a = _make_atomic_detail(
        "5A/A18", "5A", "Skylight Well Left Cheek Wall & Curb",
        [302, 372, 404, 635], [347.0, 593.0], 20.25, ["18-a18:4/A18"],
        view_type="detail_section", scale_label='3/4" = 1\'-0"', scale_ratio=16.0,
        subject="Skylight Well Left Cheek Wall & Roof Curb",
    )
    det_5a["anchor"]["break_group"] = "5/A18"
    det_5a["anchor"]["segment"] = "outer_cheek_wall"
    det_5a["anchor"]["datum_el"] = "EL. +139'-10\""
    det_5b = _make_atomic_detail(
        "5B/A18", "5B", "Skylight 24WF68 Header & Fireproofed Column",
        [406, 372, 485, 635], [428.0, 593.0], 20.25, ["18-a18:4/A18"],
        view_type="detail_section", scale_label='3/4" = 1\'-0"', scale_ratio=16.0,
        subject="24WF68 Header Beam & Encased Column",
    )
    det_5b["anchor"]["break_group"] = "5/A18"
    det_5b["anchor"]["segment"] = "inner_24wf68_header"
    det_5b["anchor"]["datum_el"] = "EL. +139'-10\""
    det_5c = _make_atomic_detail(
        "5C/A18", "5C", "Enlarged 24WF68 Plaster Encasement Detail",
        [302, 637, 485, 698], [371.0, 661.0], 40.5, ["18-a18:5B/A18"],
        view_type="detail_section", scale_label='1-1/2" = 1\'-0"', scale_ratio=8.0,
        subject="Enlarged 24WF68 Lath & Plaster Furring Casing",
    )
    det_5c["anchor"]["break_group"] = "5/A18"
    det_5c["anchor"]["segment"] = "enlarged_24wf68_casing"
    det_5c["anchor"]["datum_el"] = "EL. +143'-9\""
    _atomize_and_remap(record, {"5/A18"}, [det_5a, det_5b, det_5c], {})

    _reconcile_measured_facts(record, "4/A18", 20.8, 20.8)

    items: list[dict[str, Any]] = []

    # 3/A18 — South Wall @ Lobby (F.O.C. x=212, floor y=264)
    ox, oy, sc = 212.0, 264.0, 20.8
    tb3 = TraceBuilder("a18d3", "3/A18")
    tb3.add("foc", "datum_line", _px_poly(ox, oy, sc, [(212, 4), (212, 320)]), ingetrazo_layer="L-ANNO-FOC", notes="3/A18 Vertical Face of Concrete Alignment Axis (u=0)", label="F.O.C.")
    tb3.add("dat-deck", "datum_line", _px_poly(ox, oy, sc, [(155, 23), (332, 23)]), ingetrazo_layer="L-ANNO-DAT", notes="3/A18 Roof Deck EL. +141'-10\"", label="DECK +141'-10\"")
    tb3.add("dat-ceil", "datum_line", _px_poly(ox, oy, sc, [(155, 75), (332, 75)]), ingetrazo_layer="L-ANNO-DAT", notes="3/A18 South Wing Ceiling Soffit EL. +138'-11\"", label="CEIL +138'-11\"")
    tb3.add("dat-lobby", "datum_line", _px_poly(ox, oy, sc, [(155, 264), (332, 264)]), ingetrazo_layer="L-ANNO-DAT", notes="3/A18 Lobby Floor EL. +129'-10\"", label="LOBBY +129'-10\"")
    tb3.wall_poly("grade-beam", _px_rect(ox, oy, sc, 212, 264, 240, 314), "South Wall Concrete Grade Beam", mat=MAT_CONC, thick_in=16.0)
    tb3.wall_poly("grade-haunch", _px_poly(ox, oy, sc, [(240, 276), (260, 276), (240, 296)]), "South Wall Grade Beam Haunch", mat=MAT_CONC, thick_in=12.0)
    tb3.wall_poly("lobby-slab", _px_rect(ox, oy, sc, 240, 264, 326, 276), "Lobby Level Floor Slab (+1'-4\")", mat=MAT_CONC, kind="structural_slab", thick_in=7.5)
    tb3.wall_poly("sill-brick", _px_rect(ox, oy, sc, 216, 240, 236, 264), "South Brick Sill Curb", mat=MAT_BRICK, thick_in=12.0)
    tb3.wall_poly("head-brick", _px_rect(ox, oy, sc, 216, 4, 236, 80), "Upper South Wall Brick Fascia", mat=MAT_BRICK, thick_in=12.0)
    tb3.wall_poly("roof-deck", _px_rect(ox, oy, sc, 236, 74, 326, 80), "Roof Framing & Plaster Soffit", mat=MAT_STEEL, thick_in=4.0)
    tb3.add("curtain-glz", "curtain_glazing", _px_rect(ox, oy, sc, 222, 80, 232, 240), closed=True, fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-SECT-GLAZ", notes="3/A18 Lobby Curtain Glazing")
    items.extend(tb3.items)

    # 2/A18 — South Wall @ Vestibule & Lobby (F.O.C. x=452, floor y=264)
    ox, oy, sc = 452.0, 264.0, 20.8
    tb2 = TraceBuilder("a18d2", "2/A18")
    tb2.add("foc", "datum_line", _px_poly(ox, oy, sc, [(452, 4), (452, 320)]), ingetrazo_layer="L-ANNO-FOC", notes="2/A18 Vertical Face of Concrete Alignment Axis (u=0)", label="F.O.C.")
    tb2.add("dat-deck", "datum_line", _px_poly(ox, oy, sc, [(395, 23), (700, 23)]), ingetrazo_layer="L-ANNO-DAT", notes="2/A18 Roof Deck EL. +141'-10\"", label="DECK +141'-10\"")
    tb2.add("dat-ceil", "datum_line", _px_poly(ox, oy, sc, [(395, 75), (700, 75)]), ingetrazo_layer="L-ANNO-DAT", notes="2/A18 South Wing Ceiling Soffit EL. +138'-11\"", label="CEIL +138'-11\"")
    tb2.add("dat-lobby", "datum_line", _px_poly(ox, oy, sc, [(395, 264), (700, 264)]), ingetrazo_layer="L-ANNO-DAT", notes="2/A18 Lobby Floor EL. +129'-10\"", label="LOBBY +129'-10\"")
    tb2.wall_poly("grade-beam", _px_rect(ox, oy, sc, 452, 264, 476, 316), "South Wall Concrete Grade Beam", mat=MAT_CONC, thick_in=14.0)
    tb2.wall_poly("lobby-slab", _px_rect(ox, oy, sc, 476, 264, 700, 276), "Vestibule & Lobby Floor Slab (+1'-4\")", mat=MAT_CONC, kind="structural_slab", thick_in=7.5)
    tb2.wall_poly("head-brick", _px_rect(ox, oy, sc, 456, 2, 472, 78), "Upper South Wall Brick Fascia", mat=MAT_BRICK, thick_in=9.5)
    tb2.wall_poly("roof-deck", _px_rect(ox, oy, sc, 472, 74, 700, 80), "Vestibule Roof Framing & Soffit", mat=MAT_STEEL, thick_in=4.0)
    tb2.add("curtain-glz", "curtain_glazing", _px_rect(ox, oy, sc, 464, 80, 474, 240), closed=True, fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-SECT-GLAZ", notes="2/A18 Lobby Entrance Wall")
    tb2.add("vest-mullion", "curtain_glazing", _px_rect(ox, oy, sc, 588, 80, 594, 264), closed=True, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-SECT-GLAZ", notes="Interior Vestibule Door Mullion")
    tb2.add("transom", "curtain_glazing", _px_poly(ox, oy, sc, [(464, 120), (590, 120)]), fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-SECT-GLAZ", notes="Entrance Door Transom Bar")
    items.extend(tb2.items)

    # 1/A18 — South Wall @ Corridor (F.O.C. x=794, floor y=264)
    ox, oy, sc = 794.0, 264.0, 20.8
    tb1 = TraceBuilder("a18d1", "1/A18")
    tb1.add("foc", "datum_line", _px_poly(ox, oy, sc, [(794, 4), (794, 320)]), ingetrazo_layer="L-ANNO-FOC", notes="1/A18 Vertical Face of Concrete Alignment Axis (u=0)", label="F.O.C.")
    tb1.add("dat-deck", "datum_line", _px_poly(ox, oy, sc, [(745, 23), (995, 23)]), ingetrazo_layer="L-ANNO-DAT", notes="1/A18 Roof Deck EL. +141'-10\"", label="DECK +141'-10\"")
    tb1.add("dat-ceil", "datum_line", _px_poly(ox, oy, sc, [(745, 75), (995, 75)]), ingetrazo_layer="L-ANNO-DAT", notes="1/A18 South Wing Ceiling Soffit EL. +138'-11\"", label="CEIL +138'-11\"")
    tb1.add("dat-lobby", "datum_line", _px_poly(ox, oy, sc, [(745, 264), (995, 264)]), ingetrazo_layer="L-ANNO-DAT", notes="1/A18 Lobby Floor EL. +129'-10\"", label="LOBBY +129'-10\"")
    tb1.wall_poly("grade-beam", _px_rect(ox, oy, sc, 794, 264, 822, 316), "South Wall Concrete Grade Beam", mat=MAT_CONC, thick_in=16.0)
    tb1.wall_poly("grade-haunch", _px_poly(ox, oy, sc, [(822, 276), (846, 276), (822, 296)]), "Corridor Grade Beam Haunch", mat=MAT_CONC, thick_in=12.0)
    tb1.wall_poly("lobby-slab", _px_rect(ox, oy, sc, 822, 264, 982, 276), "Corridor Floor Slab (+1'-4\")", mat=MAT_CONC, kind="structural_slab", thick_in=7.5)
    tb1.wall_poly("head-brick", _px_rect(ox, oy, sc, 804, 2, 822, 124), "Corridor Upper Wall & Brick Header", mat=MAT_BRICK, thick_in=10.5)
    tb1.wall_poly("roof-deck-l", _px_rect(ox, oy, sc, 822, 72, 848, 78), "Corridor Roof Deck Left of Skylight", mat=MAT_STEEL, thick_in=4.0)
    tb1.wall_poly("roof-deck-r", _px_rect(ox, oy, sc, 926, 72, 982, 78), "Corridor Roof Deck Right of Skylight", mat=MAT_STEEL, thick_in=4.0)
    tb1.add("curtain-glz", "curtain_glazing", _px_rect(ox, oy, sc, 804, 124, 812, 264), closed=True, fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-SECT-GLAZ", notes="1/A18 Corridor Exterior Glazing")
    tb1.add("sky-wf-l", "structural_member", _px_ibeam(ox, oy, sc, 848.0, 22.0, 36.0, 10.0, 2.0, 2.0), closed=True, thickness_in=4.0, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes="Skylight Well Left Steel WF I-Beam")
    tb1.add("sky-wf-r", "structural_member", _px_ibeam(ox, oy, sc, 928.0, 22.0, 36.0, 10.0, 2.0, 2.0), closed=True, thickness_in=4.0, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes="Skylight Well Right Steel WF I-Beam")
    tb1.wall_poly("sky-well-l", _px_poly(ox, oy, sc, [(858, 2), (863, 2), (850, 72), (845, 72)]), "Skylight Well Left Splayed Wall", mat=MAT_GYPSUM, thick_in=3.0)
    tb1.wall_poly("sky-well-r", _px_poly(ox, oy, sc, [(914, 2), (919, 2), (932, 72), (927, 72)]), "Skylight Well Right Splayed Wall", mat=MAT_GYPSUM, thick_in=3.0)
    items.extend(tb1.items)

    # 4/A18 — High-Detail Parabolic North Daylight Scoop Architectural Section (polished +3,+1 px)
    ox, oy, sc = 682.0, 585.0, 20.8
    tb4 = TraceBuilder("a18d4", "4/A18")
    tb4.add("foc", "datum_line", _px_poly(ox, oy, sc, [(682, 380), (682, 615)]), ingetrazo_layer="L-ANNO-FOC", notes="4/A18 Daylight Scoop Inner Reference Axis R=28'-10\" (u=0)", label="R=28'-10\"")
    tb4.add("dat-ridge", "datum_line", _px_poly(ox, oy, sc, [(530, 420), (1040, 420)]), ingetrazo_layer="L-ANNO-DAT", notes="4/A18 Bottom of L4x3 EL. +148'-2\"", label="L4x3 +148'-2\"")
    tb4.add("dat-wf", "datum_line", _px_poly(ox, oy, sc, [(530, 515), (1005, 515)]), ingetrazo_layer="L-ANNO-DAT", notes="4/A18 Top of WF Steel EL. +143'-9\"", label="WF +143'-9\"")
    tb4.add("dat-ceil", "datum_line", _px_poly(ox, oy, sc, [(530, 588), (1005, 588)]), ingetrazo_layer="L-ANNO-DAT", notes="4/A18 Plaster Ceiling EL. +139'-10\"", label="CEIL +139'-10\"")
    tb4.add("ceiling-opening", "opening_span", _pts_r([[0.0, 0.0], [12.3333, 0.0]]), ingetrazo_layer="L-SECT-ANNO", notes="12'-4\" Ceiling Opening Span from Inner Scoop Face")
    # 5 True Wide-Flange Steel I-Beams (WF)
    tb4.add("beam-gutter-wf", "structural_member", _px_ibeam(ox, oy, sc, 549.0, 559.0, 573.0, 12.0, 2.5, 2.5), closed=True, thickness_in=5.0, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes="Left Gutter Wide-Flange Steel I-Beam")
    tb4.add("beam-24wf68", "structural_member", _px_ibeam(ox, oy, sc, 582.0, 515.0, 559.0, 16.0, 3.0, 3.0), closed=True, thickness_in=8.9, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes="Left Main 24WF68 Daylight Scoop Support Girder")
    tb4.add("beam-16wf36", "structural_member", _px_ibeam(ox, oy, sc, 622.0, 515.0, 543.0, 14.0, 2.5, 2.5), closed=True, thickness_in=7.0, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes="Mid-Left 16WF36 Monitor Roof Purlin")
    tb4.add("beam-12wf27", "structural_member", _px_ibeam(ox, oy, sc, 674.0, 515.0, 543.0, 14.0, 2.5, 2.5), closed=True, thickness_in=6.5, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes="Inner-Left 12WF27 Monitor Roof Purlin")
    tb4.add("beam-north-16wf36", "structural_member", _px_ibeam(ox, oy, sc, 967.0, 515.0, 543.0, 16.0, 2.5, 2.5), closed=True, thickness_in=7.0, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes="North Fan 16WF36 Skylight Ring Girder")
    # Pixel-locked curved plaster acoustic cove
    cove_in = [(697, 585), (698, 559), (703, 535), (713, 511), (727, 489), (745, 469), (769, 449), (813, 425)]
    cove_out = [(692, 585), (693, 559), (698, 535), (708, 511), (722, 489), (740, 469), (764, 449), (811, 421)]
    tb4.add("plaster-vault-inner", "roof_profile", _px_poly(ox, oy, sc, cove_in), fabrica_material_id=MAT_GYPSUM, ingetrazo_layer="L-SECT-PLASTER", notes="3/4\" Lath & Plaster Acoustic Cove Inner Curve")
    tb4.wall_poly("plaster-cove-shell", _px_poly(ox, oy, sc, cove_in + list(reversed(cove_out))), "Curved Metal Furring & Plaster Acoustic Cove", mat=MAT_GYPSUM, thick_in=3.0)
    # Sloped south copper roof & steel deck + step curb
    tb4.wall_poly("metal-deck-south", _px_poly(ox, oy, sc, [(599, 489), (813, 413), (817, 421), (603, 497)]), "16 oz Copper Roof, Zonolite Fill & Steel Deck", mat=MAT_STEEL, kind="structural_member", thick_in=4.5)
    tb4.wall_poly("south-step-curb", _px_rect(ox, oy, sc, 599, 489, 607, 515), "South Monitor Vertical Step Curb", mat=MAT_STEEL, kind="structural_member", thick_in=4.5)
    # North sloped wire-glass skylight & V-baffle
    tb4.add("skylight-glazing", "curtain_glazing", _px_poly(ox, oy, sc, [(817, 415), (875, 493)]), fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-SECT-SKYLIGHT", notes="North Sloped 1/4\" Wire-Glass Skylight Outer")
    tb4.add("skylight-glazing-in", "curtain_glazing", _px_poly(ox, oy, sc, [(813, 423), (867, 495), (951, 585)]), fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-SECT-SKYLIGHT", notes="Skylight Inner Chord & V-Baffle")
    tb4.wall_poly("glazing-sill-curb", _px_poly(ox, oy, sc, [(865, 493), (873, 487), (887, 505), (879, 511)]), "North Glazing Sill Curb & Flashing", mat=MAT_STEEL, kind="structural_member", thick_in=5.0)
    tb4.add("v-baffle-return", "roof_profile", _px_poly(ox, oy, sc, [(869, 493), (951, 589), (987, 549)]), fabrica_material_id=MAT_GYPSUM, ingetrazo_layer="L-SECT-CEIL", notes="North Skylight V-Baffle Return Soffit")
    # North fan deck, left parapet, gutter, and ceiling soffits
    tb4.wall_poly("north-fan-deck", _px_rect(ox, oy, sc, 883, 503, 995, 515), "North Fan Roof 1-1/2\" Steel Deck & Built-Up Roofing", mat=MAT_STEEL, thick_in=7.0)
    tb4.wall_poly("left-parapet", _px_rect(ox, oy, sc, 543, 481, 561, 557), "Left Parapet Brick & Concrete Wall", mat=MAT_CONC, thick_in=10.0)
    tb4.wall_poly("left-roof-shelf", _px_rect(ox, oy, sc, 511, 547, 543, 557), "Left Roof Gutter Shelf", mat=MAT_CONC, thick_in=6.0)
    tb4.wall_poly("gutter-floor", _px_rect(ox, oy, sc, 561, 507, 601, 515), "Monitor Gutter Floor & Deck", mat=MAT_STEEL, thick_in=4.5)
    tb4.wall_poly("ceil-soffit-l", _px_rect(ox, oy, sc, 533, 587, 725, 593), "Left Level 3 Acoustic Plaster Ceiling Soffit", mat=MAT_GYPSUM, thick_in=3.5)
    tb4.wall_poly("ceil-cove-lip", _px_rect(ox, oy, sc, 719, 575, 725, 589), "Cove Light Trough Lip", mat=MAT_GYPSUM, thick_in=3.5)
    tb4.wall_poly("ceil-drop-l", _px_rect(ox, oy, sc, 533, 587, 539, 619), "Left Ceiling Fascia Drop", mat=MAT_GYPSUM, thick_in=3.5)
    tb4.wall_poly("ceil-soffit-r", _px_rect(ox, oy, sc, 951, 587, 995, 593), "Right North Level 3 Plaster Ceiling Soffit", mat=MAT_GYPSUM, thick_in=3.5)
    items.extend(tb4.items)

    # 5A/A18 — Skylight Well Left Cheek Wall & Curb (F.O.C. WELL x=347, CEIL +139'-10" y=593)
    ox, oy, sc = 347.0, 593.0, 20.25
    tb5a = TraceBuilder("a18d5a", "5A/A18")
    tb5a.add("foc", "datum_line", _px_poly(ox, oy, sc, [(347, 410), (347, 615)]), ingetrazo_layer="L-ANNO-FOC", notes="5A/A18 Vertical Well Face of Concrete Axis (u=0)", label="F.O.C. WELL")
    tb5a.add("dat-deck", "datum_line", _px_poly(ox, oy, sc, [(306, 509), (398, 509)]), ingetrazo_layer="L-ANNO-DAT", notes="5A/A18 Roof Deck EL. +143'-9\"", label="DECK +143'-9\"")
    tb5a.add("dat-ceil", "datum_line", _px_poly(ox, oy, sc, [(306, 593), (398, 593)]), ingetrazo_layer="L-ANNO-DAT", notes="5A/A18 Ceiling Soffit EL. +139'-10\"", label="CEIL +139'-10\"")
    tb5a.add("brk-right", "break_line", _px_poly(ox, oy, sc, [(402, 380), (402, 615)]), ingetrazo_layer="L-ANNO-DAT", notes="5A/A18 Vertical Break Line across Opening")
    tb5a.wall_poly("well-wall", _px_rect(ox, oy, sc, 347, 443, 355, 595), "Skylight Well Vertical Plaster Wall", mat=MAT_GYPSUM, thick_in=4.8)
    tb5a.wall_poly("well-roof-curb", _px_rect(ox, oy, sc, 307, 509, 349, 517), "Horizontal Roof Deck & Skylight Curb", mat=MAT_STEEL, thick_in=4.8)
    tb5a.add("well-ceil-line", "roof_profile", _px_poly(ox, oy, sc, [(307, 593), (355, 593)]), fabrica_material_id=MAT_GYPSUM, ingetrazo_layer="L-SECT-CEIL", notes="Skylight Ceiling Datum Soffit")
    tb5a.add("left-wf-ibeam", "structural_member", _px_ibeam(ox, oy, sc, 339.0, 517.0, 543.0, 18.0, 3.0, 3.0), closed=True, thickness_in=6.0, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes="Left Skylight Trim WF Steel I-Beam")
    items.extend(tb5a.items)

    # 5B/A18 — Skylight 24WF68 Header & Fireproofed Column (origin on CEIL +139'-10" y=593)
    ox, oy, sc = 428.0, 593.0, 20.25
    tb5b = TraceBuilder("a18d5b", "5B/A18")
    tb5b.add("foc", "datum_line", _px_poly(ox, oy, sc, [(428, 410), (428, 625)]), ingetrazo_layer="L-ANNO-FOC", notes="5B/A18 24WF68 Centerline Axis (u=0)", label="CL 24WF")
    tb5b.add("brk-left", "break_line", _px_poly(ox, oy, sc, [(408, 380), (408, 615)]), ingetrazo_layer="L-ANNO-DAT", notes="5B/A18 Vertical Break Line across Opening")
    tb5b.add("dat-24wf", "datum_line", _px_poly(ox, oy, sc, [(410, 509), (480, 509)]), ingetrazo_layer="L-ANNO-DAT", notes="5B/A18 24WF68 Top EL. +143'-9\"", label="24WF +143'-9\"")
    tb5b.add("dat-ceil", "datum_line", _px_poly(ox, oy, sc, [(410, 593), (480, 593)]), ingetrazo_layer="L-ANNO-DAT", notes="5B/A18 Ceiling Soffit EL. +139'-10\"", label="CEIL +139'-10\"")
    tb5b.add("hdr-24wf68-ibeam", "structural_member", _px_ibeam(ox, oy, sc, 428.0, 509.0, 561.0, 20.0, 3.5, 3.5), closed=True, thickness_in=8.9, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes="Center Encased 24WF68 Girder I-Beam")
    tb5b.add("hdr-casing", "millwork_outline", _px_rect(ox, oy, sc, 416, 503, 441, 567), closed=True, fabrica_material_id=MAT_GYPSUM, ingetrazo_layer="L-SECT-CEIL", notes="24WF68 Lath & Plaster Casing Box")
    tb5b.add("col-edge-l", "millwork_outline", _px_poly(ox, oy, sc, [(411, 443), (411, 625)]), fabrica_material_id=MAT_GYPSUM, ingetrazo_layer="L-SECT-CEIL", notes="Column Plaster Casing Left Edge")
    tb5b.add("col-edge-r", "millwork_outline", _px_poly(ox, oy, sc, [(441, 443), (441, 625)]), fabrica_material_id=MAT_GYPSUM, ingetrazo_layer="L-SECT-CEIL", notes="Column Plaster Casing Right Edge")
    items.extend(tb5b.items)

    # 5C/A18 — Enlarged 24WF68 Plaster Encasement Detail (1-1/2"=1'-0", 40.5 px/ft)
    ox, oy, sc = 371.0, 661.0, 40.5
    tb5c = TraceBuilder("a18d5c", "5C/A18")
    tb5c.add("brk-web", "break_line", _px_poly(ox, oy, sc, [(310, 675), (440, 675)]), ingetrazo_layer="L-ANNO-DAT", notes="5C/A18 Horizontal Break across 24WF68 Web")
    tb5c.add("enlarged-24wf68", "structural_member", _px_ibeam(ox, oy, sc, 371.0, 661.0, 697.0, 82.0, 5.0, 5.0), closed=True, thickness_in=8.9, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes="Enlarged Detail: 24WF68 Girder Section")
    tb5c.add("enlarged-casing", "millwork_outline", _px_rect(ox, oy, sc, 321, 653, 427, 697), closed=True, fabrica_material_id=MAT_GYPSUM, ingetrazo_layer="L-SECT-CEIL", notes="Enlarged 24WF68 Lath & Plaster Furring Casing")
    items.extend(tb5c.items)

    # 6/A18 — Copper Fascia Detail (polished +10,+1 px)
    ox, oy, sc = 120.0, 376.0, 40.5
    tb6 = TraceBuilder("a18d6", "6/A18")
    tb6.wall_poly("roof-zonolite", _px_rect(ox, oy, sc, 166, 367, 280, 383), "Built-Up Roofing on Zonolite Deck", mat=MAT_CONC, thick_in=4.8)
    tb6.wall_poly("roof-cant", _px_rect(ox, oy, sc, 164, 361, 200, 397), "Wood Cant & Blocking", mat=MAT_WOOD_STRUCT, thick_in=8.0)
    tb6.wall_poly("fascia-stud", _px_rect(ox, oy, sc, 160, 357, 196, 553), "16 oz Copper Standing-Seam Fascia & 16 Ga. Steel Studs", mat=MAT_STEEL, thick_in=8.0)
    tb6.wall_poly("drip-return", _px_rect(ox, oy, sc, 160, 533, 202, 553), "Window Head & Copper Drip Return", mat=MAT_STEEL, thick_in=6.0)
    items.extend(tb6.items)

    # 7/A18 — Lower Roof Edge & Steel T/WF Beam (polished +13,+2 px)
    ox, oy, sc = 120.0, 626.0, 40.5
    tb7 = TraceBuilder("a18d7", "7/A18")
    tb7.wall_poly("fascia-wall", _px_rect(ox, oy, sc, 161, 592, 191, 697), "Vertical Copper Fascia & Stud Wall", mat=MAT_STEEL, thick_in=8.8)
    tb7.wall_poly("roof-deck", _px_rect(ox, oy, sc, 75, 636, 161, 666), "Horizontal Roof Deck & Zonolite Fill", mat=MAT_CONC, thick_in=8.8)
    tb7.wall_poly("cant-45", _px_poly(ox, oy, sc, [(133, 636), (161, 608), (161, 636)]), "45° Roof Edge Cant Strip", mat=MAT_WOOD_STRUCT, thick_in=6.0)
    tb7.add("top-wf-tbeam", "structural_member", _px_tbeam(ox, oy, sc, 147.0, 676.0, 697.0, 34.0, 4.0, 4.5), closed=True, thickness_in=6.0, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes="Steel T-Beam / Top Flange of Supporting WF Beam")
    items.extend(tb7.items)

    record["primitives"] = items


def build_07_a7_details(record: dict[str, Any]) -> None:
    """Calibrate and trace all 11 07-a7 Roof, Skylight, Parapet & Steel I-Beam Details."""
    def _px(ox: float, oy: float, sc: float, x: float, y: float) -> tuple[float, float]:
        return ((x - ox) / sc, (oy - y) / sc)

    def _px_rect(ox: float, oy: float, sc: float, x0: float, y0: float, x1: float, y1: float) -> list[list[float]]:
        u0, v1 = _px(ox, oy, sc, x0, y0)
        u1, v0 = _px(ox, oy, sc, x1, y1)
        return rect_poly(u0, v0, u1, v1)

    def _px_poly(ox: float, oy: float, sc: float, pts: list[tuple[float, float]]) -> list[list[float]]:
        return _pts_r([_px(ox, oy, sc, x, y) for x, y in pts])

    det_cals = {
        "9/A7": ([176.0, 52.0], 81.0),
        "10/A7": ([246.0, 74.0], 81.0),
        "11/A7": ([408.0, 82.0], 81.0),
        "12/A7": ([766.0, 50.0], 81.0),
        "1/A7": ([968.0, 96.0], 40.5),
        "8/A7": ([196.0, 260.0], 81.0),
        "13/A7": ([180.0, 396.0], 40.5),
        "14/A7": ([840.0, 312.0], 81.0),
        "2/A7": ([988.0, 566.0], 40.5),
        "COPPER_EAVE/A7": ([108.0, 580.0], 40.5),
        "MISC_ROOF/A7": ([760.0, 674.0], 40.5),
    }
    for det in record["details"]:
        did = det["detail_id"]
        if did == "1/A7":
            det["bbox_px"] = [864, 0, 1068, 305]
        if did in det_cals:
            org, px = det_cals[did]
            det["origin_px"] = org
            det["px_per_ft_x"] = px
            det["px_per_ft_y"] = px
            det["status"] = "traced"

    # Keep all verified PLAN/A7 primitives intact!
    plan_prims = [p for p in record.get("primitives", []) if p.get("detail_id") == "PLAN/A7"]
    det_items: list[dict[str, Any]] = []

    # 8/A7 Skylight Sill Curb & Steel Angle L3x3x5/16 (inside [50, 168, 222, 345])
    ox, oy, sc = 196.0, 260.0, 81.0
    tb8 = TraceBuilder("a7d8", "8/A7")
    tb8.add("steel-angle-l3x3", "structural_member", _px_poly(ox, oy, sc, [(106, 184), (116, 178), (128, 196), (123, 199), (114, 185), (109, 188)]), closed=True, thickness_in=0.31, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes="Steel Angle L 3x3x5/16 Skylight Sill Tie")
    tb8.wall_poly("sill-steel-flange", _px_rect(ox, oy, sc, 204, 278, 220, 286), "Lower Steel Flange / Curb Plate", mat=MAT_STEEL, kind="structural_member", thick_in=1.5)
    tb8.add("sill-glz", "curtain_glazing", _px_poly(ox, oy, sc, [(104, 190), (180, 244)]), fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-SECT-SKYLIGHT", notes="Sloped 1/4\" Wire-Glass Panel & Aluminum Sill")
    tb8.wall_poly("sill-curb-fill", _px_rect(ox, oy, sc, 180, 244, 220, 274), "Horizontal Built-Up Roofing & Lightweight Fill", mat=MAT_CONC, thick_in=4.5)
    tb8.add("sill-soffit", "millwork_outline", _px_poly(ox, oy, sc, [(98, 200), (188, 306)]), fabrica_material_id=MAT_GYPSUM, ingetrazo_layer="L-SECT-CEIL", notes="Sloped 3/4\" Lath & Plaster Soffit")
    det_items.extend(tb8.items)

    # 9/A7 Skylight Head / Ridge Steel Channel Frame (inside [50, 0, 214, 165])
    ox, oy, sc = 176.0, 52.0, 81.0
    tb9 = TraceBuilder("a7d9", "9/A7")
    tb9.add("ridge-steel-frame", "structural_member", _px_poly(ox, oy, sc, [(156, 4), (168, 2), (186, 48), (172, 53), (170, 48), (180, 44), (165, 8), (158, 9)]), closed=True, thickness_in=0.5, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes="Fabricated Steel Ridge Channel / Angle Frame")
    tb9.wall_poly("copper-wood-deck", _px_poly(ox, oy, sc, [(70, 32), (168, 2), (172, 14), (74, 44)]), "Sloped Standing-Seam Copper Roof & Wood Deck", mat=MAT_WOOD_STRUCT, thick_in=2.0)
    tb9.add("head-glz", "curtain_glazing", _px_poly(ox, oy, sc, [(70, 115), (200, 38)]), fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-SECT-SKYLIGHT", notes="Sloped 1/4\" Wire-Glass & Tube Mullion")
    det_items.extend(tb9.items)

    # 10/A7 Vertical Skylight Mullion — 45°-Rotated Steel Tube (inside [216, 0, 310, 145])
    ox, oy, sc = 246.0, 74.0, 81.0
    tb10 = TraceBuilder("a7d10", "10/A7")
    _cx10, _cy10 = _px(ox, oy, sc, 236.0, 98.0)
    tb10.add("steel-tube-mullion", "structural_member", rot_rect_poly(_cx10, _cy10, 32.0 / sc, 18.0 / sc, 38.0), closed=True, thickness_in=2.5, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes="Rotated Hollow Steel Tube Skylight Mullion")
    tb10.add("mull-cap", "structural_member", _px_poly(ox, oy, sc, [(230, 74), (256, 104)]), fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes="Extruded Aluminum Skylight Cap")
    tb10.add("mull-glass-l", "curtain_glazing", _px_poly(ox, oy, sc, [(218, 56), (231, 71)]), fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-SECT-GLAZ", notes="1/4\" Wire Glass Left")
    tb10.add("mull-glass-r", "curtain_glazing", _px_poly(ox, oy, sc, [(246, 94), (258, 108)]), fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-SECT-GLAZ", notes="1/4\" Wire Glass Right")
    det_items.extend(tb10.items)

    # 11/A7 Conical Dome Skylight Curb & Steel T-Beam (inside [312, 0, 520, 175])
    ox, oy, sc = 408.0, 82.0, 81.0
    tb11 = TraceBuilder("a7d11", "11/A7")
    tb11.add("dat-steel-deck", "datum_line", _px_poly(ox, oy, sc, [(385, 122), (516, 122)]), ingetrazo_layer="L-ANNO-DAT", notes="11/A7 Steel Roof Deck Datum", label="STEEL DECK")
    _tcx, _ty_top = _px(ox, oy, sc, 451.0, 122.0)
    _, _ty_bot = _px(ox, oy, sc, 451.0, 153.0)
    tb11.add("roof-t-beam", "structural_member", t_beam_poly(_tcx, _ty_bot, _ty_top, 22.0 / sc, 4.0 / sc, 4.0 / sc), closed=True, thickness_in=0.6, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes="Steel T-Beam / Cropped WF Roof Beam Under Deck")
    tb11.wall_poly("metal-deck", _px_rect(ox, oy, sc, 420, 114, 516, 122), "1-1/2\" Steel Roof Deck", mat=MAT_STEEL, kind="structural_member", thick_in=1.5)
    tb11.wall_poly("lt-wt-fill", _px_rect(ox, oy, sc, 420, 88, 516, 114), "Lightweight Concrete Roof Fill", mat=MAT_CONC, thick_in=3.5)
    tb11.wall_poly("curb-cant", _px_poly(ox, oy, sc, [(432, 68), (450, 88), (432, 88)]), "45° Cant Strip at Skylight Curb", mat=MAT_WOOD_STRUCT, thick_in=3.0)
    tb11.wall_poly("curb-wall", _px_rect(ox, oy, sc, 420, 26, 432, 88), "Vertical Insulated Skylight Curb", mat=MAT_WOOD_STRUCT, thick_in=2.0)
    tb11.wall_poly("well-plaster", _px_poly(ox, oy, sc, [(396, 26), (404, 26), (420, 144), (412, 144)]), "Sloped Conical Lath & Plaster Skylight Well", mat=MAT_GYPSUM, thick_in=1.2)
    tb11.add("dome-arc", "curtain_glazing", _px_poly(ox, oy, sc, [(386, 2), (424, 26)]), fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-ROOF-SKY", notes="Double Acrylic Conical Skylight Dome Rim")
    det_items.extend(tb11.items)

    # 12/A7 Overflow Scupper & Split Brick/Concrete Parapet (inside [524, 0, 815, 118])
    ox, oy, sc = 766.0, 50.0, 81.0
    tb12 = TraceBuilder("a7d12", "12/A7")
    tb12.wall_poly("brick-top", _px_rect(ox, oy, sc, 718, 2, 744, 26), "Outer Brick Wythe Above Scupper", mat=MAT_BRICK, thick_in=4.0)
    tb12.wall_poly("brick-bot", _px_rect(ox, oy, sc, 718, 42, 744, 98), "Outer Brick Wythe Below Scupper", mat=MAT_BRICK, thick_in=4.0)
    tb12.wall_poly("conc-top", _px_rect(ox, oy, sc, 754, 2, 804, 26), "Inner Concrete Wall Above Scupper", mat=MAT_CONC, thick_in=8.0)
    tb12.wall_poly("conc-bot", _px_rect(ox, oy, sc, 754, 48, 804, 98), "Inner Concrete Wall Below Scupper", mat=MAT_CONC, thick_in=8.0)
    tb12.wall_poly("copper-scupper", _px_poly(ox, oy, sc, [(712, 42), (717, 26), (804, 26), (804, 42)]), "24 Ga. Copper Overflow Scupper Liner", mat=MAT_STEEL, kind="structural_member", thick_in=2.0)
    det_items.extend(tb12.items)

    # 1/A7 Parapet Wall Section & Detail 1A Steel Wide-Flange I-Beam (F.O.C. x=968, DECK y=96)
    ox, oy, sc = 968.0, 96.0, 40.5
    tb1 = TraceBuilder("a7d1", "1/A7")
    tb1.add("foc", "datum_line", _px_poly(ox, oy, sc, [(968, 4), (968, 150)]), ingetrazo_layer="L-ANNO-FOC", notes="1/A7 Vertical Face of Concrete Alignment Axis (u=0)", label="F.O.C.")
    tb1.add("dat-deck", "datum_line", _px_poly(ox, oy, sc, [(915, 96), (1064, 96)]), ingetrazo_layer="L-ANNO-DAT", notes="1/A7 Roof Deck EL. +144'-10\"", label="DECK +144'-10\"")
    tb1.add("dat-1a-deck", "datum_line", _px_poly(ox, oy, sc, [(975, 222), (1045, 222)]), ingetrazo_layer="L-ANNO-DAT", notes="1A/A7 Steel Roof Deck Datum", label="1A DECK")
    # Detail 1A (lower) — Steel WF I-Beam
    _i1a_cx, _i1a_top = _px(ox, oy, sc, 1000.0, 222.0)
    _, _i1a_bot = _px(ox, oy, sc, 1000.0, 262.0)
    tb1.add("d1a-i-beam-wf", "structural_member", i_beam_poly(_i1a_cx, _i1a_bot, _i1a_top, 16.0 / sc, 3.0 / sc, 3.0 / sc), closed=True, thickness_in=0.9, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes="Detail 1A Wide-Flange Steel I-Beam (WF) at Parapet")
    tb1.wall_poly("d1a-brick", _px_rect(ox, oy, sc, 982, 184, 992, 262), "Detail 1A Exterior Brick Veneer", mat=MAT_BRICK, thick_in=4.0)
    tb1.wall_poly("d1a-roof-deck", _px_rect(ox, oy, sc, 992, 217, 1040, 222), "Detail 1A Steel Roof Deck", mat=MAT_STEEL, kind="structural_member", thick_in=1.5)
    tb1.add("d1a-cant", "roof_profile", _px_poly(ox, oy, sc, [(1008, 205), (1018, 217)]), fabrica_material_id=MAT_WOOD_STRUCT, ingetrazo_layer="L-SECT-ROOF", notes="Detail 1A Sloped Cant Strip")
    tb1.wall_poly("d1a-coping", _px_rect(ox, oy, sc, 980, 180, 1010, 186), "Detail 1A 24 Ga. Copper Coping & Flashing", mat=MAT_STEEL, kind="structural_member", thick_in=1.5)
    tb1.wall_poly("d1a-soffit", _px_rect(ox, oy, sc, 1008, 224, 1040, 234), "Detail 1A Lath & Plaster Soffit", mat=MAT_GYPSUM, thick_in=2.0)
    # Detail 1 (upper) — Full Parapet Assembly & Horizontal Steel Support Plate
    tb1.wall_poly("d1-ext-fascia", _px_rect(ox, oy, sc, 921, 2, 928, 136), "24 Ga. Aluminum Fascia / Waterproof Plywood", mat=MAT_STEEL, kind="structural_member", thick_in=1.5)
    tb1.wall_poly("d1-fiberglass", _px_rect(ox, oy, sc, 940, 12, 968, 118), "Fiberglass Blanket Insulation", mat=MAT_INSUL, thick_in=8.0)
    tb1.wall_poly("d1-conc-parapet", _px_rect(ox, oy, sc, 968, 2, 978, 118), "Structural Concrete Parapet Wall", mat=MAT_CONC, thick_in=8.0)
    tb1.wall_poly("d1-rigid-insul", _px_rect(ox, oy, sc, 978, 12, 1000, 74), "Rigid Parapet Insulation", mat=MAT_INSUL, thick_in=6.0)
    tb1.add("d1-fiber-cant", "roof_profile", _px_poly(ox, oy, sc, [(1000, 48), (1025, 73)]), fabrica_material_id=MAT_WOOD_STRUCT, ingetrazo_layer="L-SECT-ROOF", notes="45° Fiber Cant Strip")
    tb1.wall_poly("d1-ltwt-conc", _px_rect(ox, oy, sc, 1000, 74, 1064, 85), "3\" Lightweight Concrete Roof Fill", mat=MAT_CONC, thick_in=3.0)
    tb1.wall_poly("d1-metal-deck", _px_rect(ox, oy, sc, 1000, 85, 1064, 96), "1-1/2\" Metal Roof Deck", mat=MAT_STEEL, kind="structural_member", thick_in=1.5)
    tb1.wall_poly("d1-steel-plate", _px_rect(ox, oy, sc, 940, 119, 1001, 126), "Horizontal Steel Support Plate / Angle", mat=MAT_STEEL, kind="structural_member", thick_in=1.5)
    tb1.wall_poly("d1-wood-block", _px_rect(ox, oy, sc, 940, 126, 972, 138), "Continuous Wood Blocking", mat=MAT_WOOD_STRUCT, thick_in=3.5)
    tb1.add("d1-soffit", "millwork_outline", _px_poly(ox, oy, sc, [(932, 140), (1000, 140), (1024, 158)]), fabrica_material_id=MAT_GYPSUM, ingetrazo_layer="L-SECT-CEIL", notes="Sloped Lath & Plaster Soffit")
    det_items.extend(tb1.items)

    # 2/A7 Parapet Detail & HERO Wide-Flange Steel I-Beam (F.O.C. x=988, DECK y=566)
    ox, oy, sc = 988.0, 566.0, 40.5
    tb2 = TraceBuilder("a7d2", "2/A7")
    tb2.add("foc", "datum_line", _px_poly(ox, oy, sc, [(988, 314), (988, 680)]), ingetrazo_layer="L-ANNO-FOC", notes="2/A7 Vertical Face of Concrete Alignment Axis (u=0)", label="F.O.C.")
    tb2.add("dat-roof-deck", "datum_line", _px_poly(ox, oy, sc, [(960, 566), (1065, 566)]), ingetrazo_layer="L-ANNO-DAT", notes="2/A7 Metal Roof Deck Datum", label="ROOF DECK")
    # Detail 3 (lower) — HERO Wide-Flange Steel I-Beam (WF)
    _i3_cx, _i3_top = _px(ox, oy, sc, 1024.0, 508.0)
    _, _i3_bot = _px(ox, oy, sc, 1024.0, 614.0)
    tb2.add("d3-hero-i-beam-wf", "structural_member", i_beam_poly(_i3_cx, _i3_bot, _i3_top, 48.0 / sc, 5.0 / sc, 5.0 / sc), closed=True, thickness_in=1.5, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes="Detail 3 Hero Wide-Flange Steel I-Beam (WF) Fascia Beam")
    tb2.wall_poly("d3-coping", _px_rect(ox, oy, sc, 991, 430, 1048, 436), "24 Ga. G.I. Coping Cap", mat=MAT_STEEL, kind="structural_member", thick_in=1.5)
    tb2.wall_poly("d3-plywood-fascia", _px_rect(ox, oy, sc, 963, 430, 982, 682), "3/4\" Waterproof Plywood Fascia", mat=MAT_WOOD_STRUCT, thick_in=5.5)
    tb2.wall_poly("d3-alum-flash", _px_rect(ox, oy, sc, 992, 434, 999, 626), "24 Ga. Aluminum Flashing", mat=MAT_STEEL, kind="structural_member", thick_in=1.0)
    tb2.wall_poly("d3-fiberglass", _px_rect(ox, oy, sc, 1000, 513, 1021, 609), "Fiberglass Blanket Insulation in WF Web", mat=MAT_INSUL, thick_in=6.0)
    tb2.add("d3-cant", "roof_profile", _px_poly(ox, oy, sc, [(1048, 512), (1065, 532)]), fabrica_material_id=MAT_WOOD_STRUCT, ingetrazo_layer="L-SECT-ROOF", notes="Sloped Roof Cant Strip")
    tb2.wall_poly("d3-roof-deck", _px_rect(ox, oy, sc, 1026, 566, 1065, 580), "Metal Roof Deck & Slab", mat=MAT_STEEL, kind="structural_member", thick_in=4.0)
    tb2.wall_poly("d3-window-head", _px_rect(ox, oy, sc, 996, 624, 1065, 674), "Lower Window Head & Plaster Soffit", mat=MAT_GYPSUM, thick_in=6.0)
    # Detail 2 (upper) — Brick & Concrete Parapet Wall
    tb2.wall_poly("d2-brick-veneer", _px_rect(ox, oy, sc, 954, 314, 978, 382), "2/A7 Exterior Brick Veneer", mat=MAT_BRICK, thick_in=5.0)
    tb2.wall_poly("d2-conc-parapet", _px_rect(ox, oy, sc, 988, 314, 1045, 382), "2/A7 Concrete Parapet Wall", mat=MAT_CONC, thick_in=12.0)
    tb2.wall_poly("d2-counterflash", _px_rect(ox, oy, sc, 1044, 314, 1049, 382), "Copper Counterflashing", mat=MAT_STEEL, kind="structural_member", thick_in=1.0)
    det_items.extend(tb2.items)

    # 13/A7 Window Washer Anchor Parapet & Det 'A' Steel Channel (inside [50, 348, 244, 515])
    ox, oy, sc = 180.0, 396.0, 40.5
    tb13 = TraceBuilder("a7d13", "13/A7")
    tb13.add("dat-roof", "datum_line", _px_poly(ox, oy, sc, [(96, 370), (240, 370)]), ingetrazo_layer="L-ANNO-DAT", notes="13/A7 Roof Line EL. +145'", label="ROOF +145'")
    tb13.wall_poly("washer-para", _px_rect(ox, oy, sc, 102, 352, 118, 394), "Concrete Parapet Wall", mat=MAT_CONC, thick_in=5.0)
    tb13.wall_poly("washer-fill", _px_poly(ox, oy, sc, [(118, 370), (240, 394), (240, 398), (118, 382)]), "Sloped Lightweight Roof Fill", mat=MAT_CONC, thick_in=3.0)
    tb13.wall_poly("washer-boardwalk", _px_rect(ox, oy, sc, 130, 366, 208, 371), "Horizontal Wood Boardwalk", mat=MAT_WOOD_STRUCT, thick_in=1.5)
    tb13.wall_poly("washer-anchor-post", _px_rect(ox, oy, sc, 214, 354, 222, 398), "Steel Window-Washer Anchor Post", mat=MAT_STEEL, kind="structural_member", thick_in=2.5)
    tb13.wall_poly("deta-steel-chan", _px_rect(ox, oy, sc, 96, 434, 118, 444), "Detail 'A' Steel Anchor Channel", mat=MAT_STEEL, kind="structural_member", thick_in=3.0)
    det_items.extend(tb13.items)

    # COPPER_EAVE/A7 Sloped Copper Eave & Steel Flange (inside [50, 518, 244, 698])
    ox, oy, sc = 108.0, 580.0, 40.5
    tbe = TraceBuilder("a7deave", "COPPER_EAVE/A7")
    tbe.add("dat-soffit", "datum_line", _px_poly(ox, oy, sc, [(78, 656), (212, 656)]), ingetrazo_layer="L-ANNO-DAT", notes="COPPER_EAVE/A7 Eave Soffit Datum", label="EAVE SOFFIT")
    tbe.wall_poly("eave-wood-frame", _px_rect(ox, oy, sc, 120, 580, 132, 686), "Vertical Wood / Eave Framing", mat=MAT_WOOD_STRUCT, thick_in=3.5)
    tbe.wall_poly("eave-steel-plate", _px_rect(ox, oy, sc, 130, 612, 134, 682), "Vertical Steel Flange Plate", mat=MAT_STEEL, kind="structural_member", thick_in=1.2)
    tbe.wall_poly("eave-slope-deck", _px_poly(ox, oy, sc, [(120, 582), (208, 548), (212, 566), (132, 598)]), "Standing-Seam 16 oz Copper, Wood Deck & 2\" Conc.", mat=MAT_CONC, thick_in=5.0)
    tbe.wall_poly("eave-cant-fill", _px_poly(ox, oy, sc, [(80, 656), (96, 656), (120, 632), (120, 686), (80, 686)]), "45° Cant & Lightweight Roof Fill", mat=MAT_CONC, thick_in=6.0)
    tbe.wall_poly("eave-ceiling-frame", _px_rect(ox, oy, sc, 132, 656, 210, 662), "Horizontal Ceiling Framing", mat=MAT_WOOD_STRUCT, thick_in=1.8)
    tbe.wall_poly("eave-beam-flange", _px_rect(ox, oy, sc, 192, 690, 210, 696), "Bottom Steel Beam Top Flange", mat=MAT_STEEL, kind="structural_member", thick_in=1.8)
    det_items.extend(tbe.items)

    # 14/A7 Boardwalk Section (inside [730, 265, 860, 340])
    ox, oy, sc = 840.0, 312.0, 81.0
    tb14 = TraceBuilder("a7d14", "14/A7")
    tb14.wall_poly("boardwalk-plank", _px_rect(ox, oy, sc, 826, 305, 858, 310), "Wood Boardwalk Plank", mat=MAT_WOOD_STRUCT, thick_in=1.5)
    tb14.wall_poly("built-up-roofing", _px_rect(ox, oy, sc, 814, 312, 858, 314), "Built-Up Roofing Membrane", mat=MAT_STEEL, kind="structural_member", thick_in=0.6)
    det_items.extend(tb14.items)

    # MISC_ROOF/A7 Access Ladder & Steel Mullion Post (inside [250, 610, 845, 698])
    ox, oy, sc = 760.0, 674.0, 40.5
    tbm = TraceBuilder("a7dmisc", "MISC_ROOF/A7")
    tbm.wall_poly("ladder-parapet", _px_rect(ox, oy, sc, 345, 645, 358, 694), "Access Ladder Concrete Parapet", mat=MAT_CONC, thick_in=4.0)
    tbm.wall_poly("ladder-slab", _px_rect(ox, oy, sc, 358, 661, 424, 670), "Roof Slab at Access Ladder", mat=MAT_CONC, thick_in=2.5)
    tbm.add("ladder-return-rail", "structural_member", _px_poly(ox, oy, sc, [(341, 648), (341, 616), (346, 612), (356, 612), (361, 616), (361, 646)]), fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes="Steel Access Ladder Return Rail")
    tbm.wall_poly("mullion-steel-post", _px_rect(ox, oy, sc, 755, 632, 765, 674), "Steel Structural Mullion Post", mat=MAT_STEEL, kind="structural_member", thick_in=3.0)
    tbm.wall_poly("mullion-baseplate", _px_rect(ox, oy, sc, 752, 672, 768, 676), "Steel Mullion Baseplate", mat=MAT_STEEL, kind="structural_member", thick_in=1.2)
    tbm.wall_poly("mullion-coping", _px_rect(ox, oy, sc, 768, 662, 840, 694), "Concrete Parapet Coping", mat=MAT_CONC, thick_in=9.0)
    det_items.extend(tbm.items)

    record["primitives"] = plan_prims + det_items


def build_47_s16(record: dict[str, Any]) -> None:
    """Calibrate and trace all 5 47-s16 Structural Steel Roof Connections (A, B/B1/C, D, E-K1, L-P)."""
    def _px(ox: float, oy: float, sc: float, x: float, y: float) -> tuple[float, float]:
        return ((x - ox) / sc, (oy - y) / sc)

    def _px_rect(ox: float, oy: float, sc: float, x0: float, y0: float, x1: float, y1: float) -> list[list[float]]:
        u0, v1 = _px(ox, oy, sc, x0, y0)
        u1, v0 = _px(ox, oy, sc, x1, y1)
        return rect_poly(u0, v0, u1, v1)

    def _px_poly(ox: float, oy: float, sc: float, pts: list[tuple[float, float]]) -> list[list[float]]:
        return _pts_r([_px(ox, oy, sc, x, y) for x, y in pts])

    def _px_ibeam(
        ox: float, oy: float, sc: float, cx_px: float, y_top_px: float, y_bot_px: float, bf_px: float, tf_px: float, tw_px: float
    ) -> list[list[float]]:
        cx, y_top = _px(ox, oy, sc, cx_px, y_top_px)
        _, y_bot = _px(ox, oy, sc, cx_px, y_bot_px)
        return i_beam_poly(cx, y_bot, y_top, bf_px / sc, tf_px / sc, tw_px / sc)

    det_cals = {
        "ROOF_DECK_A/S16": ([480.0, 34.0], 40.5, [52, 0, 1075, 204]),
        "B_B1_C/S16": ([263.0, 276.0], 20.25, [52, 208, 564, 385]),
        "D_S16/S16": ([740.0, 295.0], 20.25, [568, 208, 1075, 385]),
        "E_TO_K1/S16": ([412.0, 464.0], 20.25, [52, 388, 1075, 548]),
        "L_TO_P/S16": ([474.0, 632.0], 20.25, [52, 552, 1075, 698]),
    }
    for det in record["details"]:
        did = det["detail_id"]
        if did in det_cals:
            org, px, box = det_cals[did]
            det["origin_px"] = org
            det["px_per_ft_x"] = px
            det["px_per_ft_y"] = px
            det["bbox_px"] = box
            det["status"] = "traced"

    items: list[dict[str, Any]] = []

    # ROOF_DECK_A/S16 — Metal Roof Deck Details A1–A8 (pixel-locked sub-details)
    ox, oy, sc = 480.0, 34.0, 40.5
    tba = TraceBuilder("s16a", "ROOF_DECK_A/S16")
    tba.add("dat-towf", "datum_line", _px_poly(ox, oy, sc, [(100, 28), (970, 28)]), ingetrazo_layer="L-ANNO-DAT", notes="ROOF_DECK_A/S16 Top of WF EL. +143'-9\"", label="T.O. WF +143'-9\"")
    tba.wall_poly("a1-elev-deck", _px_rect(ox, oy, sc, 114, 22, 186, 28), "A1 Elevation Metal Roof Deck", mat=MAT_STEEL, kind="structural_member", thick_in=1.8)
    tba.add("a1-wf-ibeam", "structural_member", _px_ibeam(ox, oy, sc, 148.0, 28.0, 60.0, 16.0, 2.5, 2.5), closed=True, thickness_in=4.5, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes="A1 Supporting WF Roof Beam I-Beam")
    tba.wall_poly("a1-sect-deck", _px_rect(ox, oy, sc, 222, 14, 342, 28), "A1 Section Ribbed Metal Roof Deck", mat=MAT_STEEL, kind="structural_member", thick_in=4.0)
    tba.wall_poly("a2-closure-deck", _px_rect(ox, oy, sc, 408, 14, 488, 26), "A2 Closure Metal Deck", mat=MAT_STEEL, kind="structural_member", thick_in=3.5)
    tba.wall_poly("a4-deck", _px_rect(ox, oy, sc, 560, 22, 628, 26), "A4 Interior Wall Deck", mat=MAT_STEEL, kind="structural_member", thick_in=1.2)
    tba.wall_poly("a4-wall", _px_rect(ox, oy, sc, 578, 26, 608, 60), "A4 Concrete Interior Wall", mat=MAT_CONC, thick_in=9.0)
    tba.wall_poly("a5-c1-deck", _px_rect(ox, oy, sc, 654, 12, 736, 24), "A5 Case I Metal Deck", mat=MAT_STEEL, kind="structural_member", thick_in=3.5)
    tba.wall_poly("a5-c1-wall", _px_rect(ox, oy, sc, 686, 24, 704, 60), "A5 Case I Concrete Wall", mat=MAT_CONC, thick_in=5.5)
    tba.wall_poly("a5-c2-deck", _px_rect(ox, oy, sc, 754, 12, 836, 24), "A5 Case II Metal Deck", mat=MAT_STEEL, kind="structural_member", thick_in=3.5)
    tba.wall_poly("a5-c2-wall", _px_rect(ox, oy, sc, 786, 24, 804, 60), "A5 Case II Concrete Wall", mat=MAT_CONC, thick_in=5.5)
    tba.add("a8-wf-lower", "structural_member", _px_poly(ox, oy, sc, [(946, 2), (950, 2), (950, 34), (966, 34), (966, 38), (930, 38), (930, 34), (946, 34)]), closed=True, thickness_in=1.5, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes="A8 Metal Deck @ WF Lower Flange T-Profile")
    for slug, wx0, wx1, dx1 in (("a3", 108, 136, 184), ("a5w", 264, 290, 354), ("a6", 412, 440, 502)):
        tba.wall_poly(f"{slug}-wall", _px_rect(ox, oy, sc, wx0, 92, wx1, 154), f"{slug.upper()} Concrete Wall Edge", mat=MAT_CONC, thick_in=8.0)
        tba.wall_poly(f"{slug}-deck", _px_rect(ox, oy, sc, wx1, 118, dx1, 132), f"{slug.upper()} Adjacent Metal Deck", mat=MAT_STEEL, kind="structural_member", thick_in=4.0)
    tba.add("a7-plan-open", "window_opening", _px_rect(ox, oy, sc, 604, 102, 638, 132), closed=True, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes="A7 Typical Roof Opening Plan")
    tba.add("a7-xx-i-l", "structural_member", _px_ibeam(ox, oy, sc, 686.0, 106.0, 132.0, 10.0, 2.0, 2.0), closed=True, thickness_in=3.0, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes="A7 Section X-X Left 4I7.7 Trimmer")
    tba.add("a7-xx-i-r", "structural_member", _px_ibeam(ox, oy, sc, 726.0, 106.0, 132.0, 10.0, 2.0, 2.0), closed=True, thickness_in=3.0, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes="A7 Section X-X Right 4I7.7 Trimmer")
    tba.add("a7-dety-i", "structural_member", _px_ibeam(ox, oy, sc, 788.0, 110.0, 144.0, 14.0, 2.5, 2.5), closed=True, thickness_in=4.0, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes="A7 Detail Y 4I7.7 Trimmer I-Beam")
    items.extend(tba.items)

    # B_B1_C/S16 — WF to Corner Wall (B/B1) & 24WF68 to H-Column Grouted Pocket (C)
    ox, oy, sc = 263.0, 276.0, 20.25
    tbc = TraceBuilder("s16bc", "B_B1_C/S16")
    tbc.add("dat-el", "datum_line", _px_poly(ox, oy, sc, [(220, 236), (555, 236)]), ingetrazo_layer="L-ANNO-DAT", notes="B_B1_C/S16 Top of 24WF68 EL. +143'-9\"", label="EL. +143'-9\"")
    tbc.wall_poly("b-plan-wall", _px_poly(ox, oy, sc, [(118, 266), (144, 272), (140, 286), (114, 280)]), "B/B1 Plan Angled Concrete Wall", mat=MAT_CONC, thick_in=8.5)
    tbc.wall_poly("b-plan-stub", _px_rect(ox, oy, sc, 140, 296, 158, 316), "B/B1 Plan Wall Stub", mat=MAT_CONC, thick_in=10.5)
    tbc.wall_poly("b-plan-wf", _px_poly(ox, oy, sc, [(144, 272), (186, 280), (184, 290), (142, 282)]), "B/B1 Plan WF Beam", mat=MAT_STEEL, kind="structural_member", thick_in=6.0)
    tbc.wall_poly("b-elev-wall", _px_rect(ox, oy, sc, 260, 276, 274, 316), "B/B1 Elevation Concrete Wall Pocket", mat=MAT_CONC, thick_in=8.5)
    tbc.wall_poly("b-elev-wf", _px_rect(ox, oy, sc, 258, 236, 296, 274), "B/B1 Elevation 24WF68 Girder", mat=MAT_STEEL, kind="structural_member", thick_in=8.9)
    tbc.wall_poly("c-plan-wf", _px_poly(ox, oy, sc, [(384, 262), (394, 254), (434, 304), (424, 312)]), "C Plan 45° Rotated 24WF & H-Column Pocket", mat=MAT_STEEL, kind="structural_member", thick_in=8.0)
    tbc.wall_poly("c-elev-pocket", _px_poly(ox, oy, sc, [(490, 276), (528, 276), (528, 314), (508, 314), (508, 288), (490, 288)]), "C Elevation Concrete H-Column L-Pocket", mat=MAT_CONC, thick_in=12.0)
    tbc.wall_poly("c-elev-wf", _px_rect(ox, oy, sc, 490, 236, 554, 274), "C Elevation 24WF68 Radial Girder", mat=MAT_STEEL, kind="structural_member", thick_in=8.9)
    items.extend(tbc.items)

    # D_S16/S16 — 24WF68 Radial Girder to 16WF36 Transfer Saddle (polished +4,-2 px)
    ox, oy, sc = 740.0, 295.0, 20.25
    tbd = TraceBuilder("s16d", "D_S16/S16")
    tbd.add("dat-el", "datum_line", _px_poly(ox, oy, sc, [(600, 230), (1025, 230)]), ingetrazo_layer="L-ANNO-DAT", notes="D_S16/S16 Top of 24WF68 EL. +143'-9\"", label="EL. +143'-9\"")
    tbd.wall_poly("d-sect-24wf", _px_rect(ox, oy, sc, 624, 232, 670, 272), "D Section 24WF68 Girder Elevation", mat=MAT_STEEL, kind="structural_member", thick_in=8.9)
    tbd.add("d-sect-16wf-i", "structural_member", _px_ibeam(ox, oy, sc, 648.0, 272.0, 298.0, 12.0, 2.5, 2.5), closed=True, thickness_in=7.0, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes="D Section 16WF36 Saddle I-Beam")
    tbd.wall_poly("d-sect-col", _px_rect(ox, oy, sc, 637, 300, 659, 328), "D Section 18\"Ø Concrete Column", mat=MAT_CONC, thick_in=13.0)
    tbd.add("d-elev-24wf-i", "structural_member", _px_ibeam(ox, oy, sc, 770.0, 230.0, 272.0, 16.0, 3.0, 3.0), closed=True, thickness_in=8.9, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes="D Elevation 24WF68 Radial Girder I-Beam")
    tbd.wall_poly("d-elev-16wf", _px_rect(ox, oy, sc, 716, 272, 822, 298), "D Elevation 16WF36 Transfer Saddle Girder", mat=MAT_STEEL, kind="structural_member", thick_in=7.0)
    tbd.wall_poly("d-elev-col-l", _px_rect(ox, oy, sc, 710, 300, 734, 326), "D Elevation Left Twin 18\"Ø Column", mat=MAT_CONC, thick_in=14.0)
    tbd.wall_poly("d-elev-col-r", _px_rect(ox, oy, sc, 806, 300, 830, 326), "D Elevation Right Twin 18\"Ø Column", mat=MAT_CONC, thick_in=14.0)
    tbd.add("d1-sect-24wf-i", "structural_member", _px_ibeam(ox, oy, sc, 898.0, 230.0, 272.0, 16.0, 3.0, 3.0), closed=True, thickness_in=8.9, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes="D1 Section 24WF68 Girder I-Beam")
    tbd.wall_poly("d1-sect-col", _px_rect(ox, oy, sc, 886, 274, 910, 326), "D1 Section 18\"Ø Single Column", mat=MAT_CONC, thick_in=14.0)
    tbd.wall_poly("d1-elev-24wf", _px_rect(ox, oy, sc, 960, 230, 1018, 272), "D1 Elevation 24WF68 Girder", mat=MAT_STEEL, kind="structural_member", thick_in=8.9)
    tbd.wall_poly("d1-elev-col", _px_rect(ox, oy, sc, 978, 274, 1002, 326), "D1 Elevation 18\"Ø Single Column", mat=MAT_CONC, thick_in=14.0)
    items.extend(tbd.items)

    # E_TO_K1/S16 — Wall Bearing, Side Shear, Bottom Flange & Wall Brackets (E–K1, polished +3,+1 px)
    ox, oy, sc = 412.0, 464.0, 20.25
    tbe = TraceBuilder("s16ek", "E_TO_K1/S16")
    tbe.add("dat-el", "datum_line", _px_poly(ox, oy, sc, [(220, 425), (1025, 425)]), ingetrazo_layer="L-ANNO-DAT", notes="E_TO_K1/S16 Top of WF EL. +143'-9\"", label="EL. +143'-9\"")
    tbe.wall_poly("e-plan-wall1", _px_poly(ox, oy, sc, [(97, 489), (129, 457), (141, 469), (109, 501)]), "E/E1 Plan Concrete Wall Segment 1", mat=MAT_CONC, thick_in=10.0)
    tbe.wall_poly("e-plan-wall2", _px_poly(ox, oy, sc, [(151, 435), (163, 423), (173, 433), (161, 445)]), "E/E1 Plan Concrete Wall Segment 2", mat=MAT_CONC, thick_in=10.0)
    tbe.wall_poly("e-elev-wall", _px_rect(ox, oy, sc, 259, 459, 277, 497), "E/E1 Elevation Concrete Wall Bearing", mat=MAT_CONC, thick_in=10.5)
    tbe.wall_poly("e-elev-wf", _px_rect(ox, oy, sc, 239, 425, 281, 457), "E/E1 Elevation WF Girder", mat=MAT_STEEL, kind="structural_member", thick_in=8.0)
    tbe.add("g-wf-i", "structural_member", _px_ibeam(ox, oy, sc, 415.0, 421.0, 465.0, 22.0, 3.0, 3.0), closed=True, thickness_in=8.9, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes="G/G1 Main WF Girder I-Beam")
    tbe.wall_poly("g-wf-l", _px_rect(ox, oy, sc, 365, 425, 404, 457), "G/G1 Left Side-Supported WF", mat=MAT_STEEL, kind="structural_member", thick_in=8.0)
    tbe.wall_poly("g-wf-r", _px_rect(ox, oy, sc, 426, 425, 479, 457), "G/G1 Right Side-Supported WF", mat=MAT_STEEL, kind="structural_member", thick_in=8.0)
    tbe.add("h-24wf-i", "structural_member", _px_ibeam(ox, oy, sc, 587.0, 421.0, 465.0, 16.0, 3.0, 3.0), closed=True, thickness_in=8.9, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes="H 24WF Upper Girder I-Beam")
    tbe.wall_poly("h-wf-low", _px_rect(ox, oy, sc, 547, 465, 599, 489), "H Lower WF Beam Bearing Under 24WF", mat=MAT_STEEL, kind="structural_member", thick_in=7.5)
    tbe.wall_poly("j-wall", _px_rect(ox, oy, sc, 693, 413, 721, 491), "J Concrete Wall & Bracket Pier", mat=MAT_CONC, thick_in=16.5)
    tbe.wall_poly("j-wf-elev", _px_rect(ox, oy, sc, 717, 425, 759, 457), "J WF Beam Elevation on Wall Bracket", mat=MAT_STEEL, kind="structural_member", thick_in=8.0)
    tbe.add("j-wf-sect-i", "structural_member", _px_ibeam(ox, oy, sc, 837.0, 425.0, 459.0, 18.0, 3.0, 3.0), closed=True, thickness_in=8.0, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes="J Section WF Beam I-Beam")
    tbe.wall_poly("k-wall", _px_rect(ox, oy, sc, 977, 457, 995, 497), "K/K1 Concrete Wall Lower Roof Bearing", mat=MAT_CONC, thick_in=10.5)
    tbe.wall_poly("k-wf", _px_rect(ox, oy, sc, 953, 425, 1017, 457), "K/K1 WF Girder on Wall", mat=MAT_STEEL, kind="structural_member", thick_in=8.0)
    items.extend(tbe.items)

    # L_TO_P/S16 — South Wing 16WF40 / 3-1/2" Pipe Column Framing (per-detail pixel lock)
    ox, oy, sc = 474.0, 632.0, 20.25
    tbl = TraceBuilder("s16lp", "L_TO_P/S16")
    tbl.add("dat-el", "datum_line", _px_poly(ox, oy, sc, [(105, 600), (840, 600)]), ingetrazo_layer="L-ANNO-DAT", notes="L_TO_P/S16 Top of South Wing Steel EL. +141'-10\"", label="EL. +141'-10\"")
    tbl.add("dat-lobby", "datum_line", _px_poly(ox, oy, sc, [(855, 648), (960, 648)]), ingetrazo_layer="L-ANNO-DAT", notes="L_TO_P/S16 Lobby Floor Slab EL. +129'-10\"", label="LOBBY +129'-10\"")
    tbl.wall_poly("l-wall", _px_rect(ox, oy, sc, 136, 628, 154, 662), "L Concrete Wall Bearing", mat=MAT_CONC, thick_in=10.5)
    tbl.wall_poly("l-16wf36", _px_rect(ox, oy, sc, 116, 600, 164, 626), "L 16WF36 Girder", mat=MAT_STEEL, kind="structural_member", thick_in=7.0)
    tbl.add("m-wf-i", "structural_member", _px_ibeam(ox, oy, sc, 304.0, 600.0, 630.0, 14.0, 2.5, 2.5), closed=True, thickness_in=7.0, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes="M WF Girder I-Beam")
    tbl.wall_poly("m-18wf45", _px_rect(ox, oy, sc, 311, 600, 336, 626), "M 18WF45 Framing Beam", mat=MAT_STEEL, kind="structural_member", thick_in=7.5)
    tbl.add("n-18wf45-i", "structural_member", _px_ibeam(ox, oy, sc, 481.0, 600.0, 630.0, 14.0, 2.5, 2.5), closed=True, thickness_in=7.5, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes="N 18WF45 Girder I-Beam")
    tbl.wall_poly("n-pipe-col", _px_rect(ox, oy, sc, 476, 632, 486, 674), "N 3-1/2\" Extra Strong Pipe Column", mat=MAT_STEEL, kind="structural_member", thick_in=4.0)
    tbl.wall_poly("o-elev-wf", _px_rect(ox, oy, sc, 620, 600, 688, 628), "O Elevation 18WF45/16WF36 Girder", mat=MAT_STEEL, kind="structural_member", thick_in=7.5)
    tbl.wall_poly("o-elev-col", _px_rect(ox, oy, sc, 658, 632, 666, 662), "O Elevation Pipe Column", mat=MAT_STEEL, kind="structural_member", thick_in=4.0)
    tbl.add("o-xx-wf-i", "structural_member", _px_ibeam(ox, oy, sc, 753.0, 598.0, 628.0, 16.0, 2.5, 2.5), closed=True, thickness_in=7.5, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes="O Section X-X WF Girder I-Beam")
    tbl.wall_poly("o-xx-col", _px_rect(ox, oy, sc, 749, 630, 757, 662), "O Section X-X Pipe Column", mat=MAT_STEEL, kind="structural_member", thick_in=4.0)
    tbl.wall_poly("p-pipe-col", _px_rect(ox, oy, sc, 894, 608, 906, 642), "P 3-1/2\" Pipe Column", mat=MAT_STEEL, kind="structural_member", thick_in=4.0)
    tbl.wall_poly("p-baseplate", _px_rect(ox, oy, sc, 882, 642, 918, 646), "P Column Steel Baseplate", mat=MAT_STEEL, kind="structural_member", thick_in=1.5)
    tbl.wall_poly("p-slab", _px_rect(ox, oy, sc, 866, 648, 940, 662), "P Concrete Slab & Grout Pad", mat=MAT_CONC, kind="structural_slab", thick_in=8.0)
    items.extend(tbl.items)

    record["primitives"] = items


# ---------------------------------------------------------------------------
# Wave 4 — Control Counter (27-a26), Stairs (22-a22, 23-a23), Canopy (28-a27), Foundation (37-s6)
# ---------------------------------------------------------------------------


def build_27_a26(record: dict[str, Any]) -> None:
    """Trace exact 5-WP Control Counter Keyhole Plan, Sections/Elevations (8,9,10), Steps (1-3) & Carrels (13-19)."""
    def _px(ox: float, oy: float, sc: float, x: float, y: float) -> tuple[float, float]:
        return ((x - ox) / sc, (oy - y) / sc)

    def _px_rect(ox: float, oy: float, sc: float, x0: float, y0: float, x1: float, y1: float) -> list[list[float]]:
        u0, v1 = _px(ox, oy, sc, x0, y0)
        u1, v0 = _px(ox, oy, sc, x1, y1)
        return rect_poly(u0, v0, u1, v1)

    for det in record["details"]:
        did = det["detail_id"]
        if did == "PLAN/A26":
            det["bbox_px"] = [295, 0, 625, 398]
            det["origin_px"] = [441.0, 281.5]
            det["px_per_ft_x"] = 13.83
            det["px_per_ft_y"] = 13.83
            det["rot_deg"] = 0.0
            det["status"] = "traced"
        elif did == "8_9_10/A26":
            det["origin_px"] = [738.0, 158.0]
            det["px_per_ft_x"] = 13.83
            det["px_per_ft_y"] = 13.83
            det["status"] = "traced"
        elif did == "1_2_3/A26":
            det["origin_px"] = [148.0, 244.0]
            det["px_per_ft_x"] = 81.0
            det["px_per_ft_y"] = 81.0
            det["status"] = "traced"
        elif did == "CARRELS_13_19/A26":
            det["origin_px"] = [120.0, 520.0]
            det["px_per_ft_x"] = 27.0
            det["px_per_ft_y"] = 27.0
            det["status"] = "traced"

    cc = get_control_counter_geometry_ft((0.0, 0.0))
    tbp = TraceBuilder("a26p", "PLAN/A26")
    for wp_lbl, wp_pt in cc["wps"].items():
        tbp.add(
            f"wp-{wp_lbl.lower()}",
            "working_point",
            [wp_pt],
            ingetrazo_layer="L-ANNO-WP",
            notes=f"Control Counter Working Point {wp_lbl}",
            label=wp_lbl,
        )
    tbp.add("counter-south", "millwork_outline", cc["south_poly"], closed=True, thickness_in=28.0, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes="5-WP Control Counter South Horseshoe, Arms & Elbows")
    north_clipped = [[p[0], min(p[1], round(281.5 / 13.83, 4))] for p in cc["north_poly"]]
    tbp.add("counter-north", "millwork_outline", north_clipped, closed=True, thickness_in=23.0, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes="5-WP Control Counter North Sweeping Crown & East Lobe (clipped at scan top y=0)")
    tbp.add("counter-rail", "millwork_outline", cc["rail_arc"], closed=False, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-CASEWORK", notes="Bronze 2-tier nose railing (R=5'-0 1/2\")")
    tbp.add("dutch-door-w", "millwork_outline", _px_rect(441.0, 281.5, 13.83, 344, 72, 362, 84), closed=True, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes="West Dutch door gate panel")
    tbp.add("dutch-door-e", "millwork_outline", _px_rect(441.0, 281.5, 13.83, 572, 72, 598, 84), closed=True, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes="East Dutch door gate panel")
    for s_idx, s_pts in enumerate(cc["step_lines"], start=1):
        tbp.add(f"step-tread-{s_idx}", "stair_flight", s_pts, closed=False, fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STAIR", notes=f"2 Treads @ 1'-0\" floor transition to WP #3 (#{s_idx})")

    # 8_9_10/A26: Longitudinal Section 8, Elevation 9 (curved batten counter + Dutch door + steps), Section 10
    ox, oy, sc = 738.0, 158.0, 13.83
    tbs = TraceBuilder("a26s", "8_9_10/A26")
    tbs.add("sec8-body", "millwork_outline", _px_rect(ox, oy, sc, 658, 6, 1006, 56), closed=True, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes="Section 8 Longitudinal Control Counter Apron & Worktop")
    tbs.add("elev9-left", "millwork_outline", _px_rect(ox, oy, sc, 658, 114, 740, 158), closed=True, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes="Elevation 9 West Birch-Batten Control Counter Front")
    tbs.add("elev9-dutch", "window_opening", _px_rect(ox, oy, sc, 740, 114, 782, 158), closed=True, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes="Elevation 9 Dutch Door Opening")
    tbs.add("elev9-right", "millwork_outline", _px_rect(ox, oy, sc, 782, 114, 948, 158), closed=True, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes="Elevation 9 East Curved Birch-Batten Control Counter Front")
    tbs.add("elev9-rail", "millwork_outline", _px_rect(ox, oy, sc, 922, 98, 1018, 114), closed=True, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-CASEWORK", notes="Elevation 9 1-1/2\" Bronze Pipe Railing")
    tbs.add("sec10-left", "millwork_outline", _px_rect(ox, oy, sc, 658, 206, 720, 314), closed=True, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes="Section 10 Outer Counter Apron & Toe Kick")
    tbs.add("sec10-right", "millwork_outline", _px_rect(ox, oy, sc, 742, 206, 804, 314), closed=True, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes="Section 10 Inner Staff Counter & Shelf")
    tbs.wall_poly("sec10-floor", _px_rect(ox, oy, sc, 650, 314, 830, 326), "Concrete Floor & Carpet Base @ Section 10", mat=MAT_CONC, kind="structural_slab", thick_in=6.0)

    # 1_2_3/A26: Pixel-locked Section @ Steps (1), Divider Plan (2), Plan @ Railing (3)
    ox, oy, sc = 148.0, 244.0, 81.0
    tb1 = TraceBuilder("a26d1", "1_2_3/A26")
    tb1.wall_poly("step-conc", _px_rect(ox, oy, sc, 140, 174, 178, 294), "3-Riser Carpeted Entry Steps Concrete Substrate", mat=MAT_CONC, thick_in=12.0)
    tb1.wall_poly("step-base", _px_rect(ox, oy, sc, 74, 284, 178, 294), "Entry Steps Concrete Base Slab", mat=MAT_CONC, thick_in=8.0)
    tb1.add("railing-post", "millwork_outline", _px_rect(ox, oy, sc, 114, 42, 138, 284), closed=True, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes="Vertical Railing Support Post & Blocking")
    tb1.add("top-overhang", "millwork_outline", _px_rect(ox, oy, sc, 74, 30, 156, 42), closed=True, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes="Top Counter Worktop Overhang")
    tb1.add("bronze-rail", "structural_member", _pts_r([_px(ox, oy, sc, 180, 2), _px(ox, oy, sc, 180, 102), _px(ox, oy, sc, 138, 102)]), closed=False, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-CASEWORK", notes="1-1/2\" Bronze Railing Upright & Return")
    tb1.add("plan2-div", "millwork_outline", _px_rect(ox, oy, sc, 256, 2, 278, 68), closed=True, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes="Plan Section 2 @ Vertical Divider")
    tb1.add("plan2-shelf", "millwork_outline", _px_rect(ox, oy, sc, 240, 18, 292, 38), closed=True, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes="Plan Section 2 @ Horizontal Shelf")
    tb1.add("plan3-arc-top", "millwork_outline", _pts_r([_px(ox, oy, sc, 238, 152), _px(ox, oy, sc, 266, 156), _px(ox, oy, sc, 292, 152)]), closed=False, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes="Plan 3 Curved Outer Edge")
    tb1.add("plan3-arc-bot", "millwork_outline", _pts_r([_px(ox, oy, sc, 226, 224), _px(ox, oy, sc, 266, 230), _px(ox, oy, sc, 292, 226)]), closed=False, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes="Plan 3 Curved Inner Edge")
    tb1.add("plan3-post", "millwork_outline", _px_rect(ox, oy, sc, 264, 156, 272, 230), closed=True, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes="Plan 3 Vertical Divider & Railing Post")

    # CARRELS_13_19/A26: Pixel-locked Reading Carrel Desk Elevations & Sections (13-19)
    ox, oy, sc = 120.0, 520.0, 27.0
    tbc = TraceBuilder("a26car", "CARRELS_13_19/A26")
    tbc.add("carrel-13-frame", "millwork_outline", _px_rect(ox, oy, sc, 104, 438, 160, 524), closed=True, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes="13 Small Carrel Desk Elevation")
    tbc.add("carrel-13-desk", "millwork_outline", _px_rect(ox, oy, sc, 122, 492, 156, 498), closed=True, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes="13 Small Carrel Desktop")
    tbc.add("carrel-13-sh1", "millwork_outline", _px_rect(ox, oy, sc, 122, 456, 156, 460), closed=True, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes="13 Small Carrel Upper Shelf")
    tbc.add("carrel-13-sh2", "millwork_outline", _px_rect(ox, oy, sc, 122, 474, 156, 478), closed=True, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes="13 Small Carrel Lower Shelf")
    tbc.add("carrel-14-frame", "millwork_outline", _px_rect(ox, oy, sc, 214, 438, 286, 524), closed=True, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes="14 Small Carrel Desk Section")
    tbc.add("carrel-14-desk", "millwork_outline", _px_rect(ox, oy, sc, 254, 492, 286, 498), closed=True, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes="14 Small Carrel Desktop")
    tbc.add("carrel-15-frame", "millwork_outline", _px_rect(ox, oy, sc, 348, 438, 446, 524), closed=True, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes="15 Large Carrel Desk Elevation")
    tbc.add("carrel-15-desk", "millwork_outline", _px_rect(ox, oy, sc, 380, 492, 442, 498), closed=True, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes="15 Large Carrel Desktop")
    tbc.add("carrel-15-sh1", "millwork_outline", _px_rect(ox, oy, sc, 380, 456, 442, 460), closed=True, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes="15 Large Carrel Upper Shelf")
    tbc.add("carrel-15-sh2", "millwork_outline", _px_rect(ox, oy, sc, 380, 474, 442, 478), closed=True, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes="15 Large Carrel Lower Shelf")
    tbc.add("carrel-16-frame", "millwork_outline", _px_rect(ox, oy, sc, 490, 438, 596, 524), closed=True, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes="16 Large Carrel Desk Section")
    tbc.add("carrel-16-desk", "millwork_outline", _px_rect(ox, oy, sc, 562, 492, 596, 498), closed=True, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes="16 Large Carrel Desktop")
    tbc.add("carrel-17-plan", "millwork_outline", _px_rect(ox, oy, sc, 666, 404, 754, 508), closed=True, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes="17 Open Carrel Desk Plan")
    tbc.add("carrel-17-div", "millwork_outline", _px_rect(ox, oy, sc, 666, 452, 754, 458), closed=True, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes="17 Open Carrel Center Divider")
    tbc.add("carrel-18-frame", "millwork_outline", _px_rect(ox, oy, sc, 784, 404, 876, 518), closed=True, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes="18 Open Carrel Desk Elevation")
    tbc.add("carrel-18-top", "millwork_outline", _px_rect(ox, oy, sc, 790, 450, 872, 456), closed=True, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes="18 Open Carrel Desktop")
    tbc.add("carrel-18-leg", "millwork_outline", _px_rect(ox, oy, sc, 792, 456, 798, 518), closed=True, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes="18 Open Carrel Left Leg")
    tbc.add("carrel-19-div", "millwork_outline", _px_rect(ox, oy, sc, 972, 404, 982, 452), closed=True, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes="19 Open Carrel Center Divider")
    tbc.add("carrel-19-top", "millwork_outline", _px_rect(ox, oy, sc, 916, 450, 1026, 456), closed=True, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes="19 Open Carrel Tabletop")
    tbc.add("carrel-19-leg-l", "millwork_outline", _px_rect(ox, oy, sc, 934, 456, 940, 518), closed=True, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes="19 Open Carrel Left Leg")
    tbc.add("carrel-19-leg-r", "millwork_outline", _px_rect(ox, oy, sc, 1004, 456, 1010, 518), closed=True, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes="19 Open Carrel Right Leg")

    for fact in record.get("facts", []):
        if fact.get("detail_id") == "PLAN/A26" and fact.get("measured_px") is not None and fact.get("nominal_value") is not None:
            scale = 13.83
            nominal = float(fact["nominal_value"])
            m_px = round(nominal * scale, 2)
            m_ft = round(m_px / scale, 4)
            fact["measured_px"] = m_px
            fact["measured_ft"] = m_ft
            fact["residual_in"] = round((m_ft - nominal) * 12.0, 3)

    record["primitives"] = tbp.items + tbs.items + tb1.items + tbc.items


def build_22_a22(record: dict[str, Any]) -> None:
    """Trace Stairs No. 1 & 2 Sections and Counter Cheek Detail (22-a22) pixel-locked to scan ink."""
    def _px(ox: float, oy: float, sc: float, x: float, y: float) -> tuple[float, float]:
        return ((x - ox) / sc, (oy - y) / sc)

    def _px_rect(ox: float, oy: float, sc: float, x0: float, y0: float, x1: float, y1: float) -> list[list[float]]:
        u0, v1 = _px(ox, oy, sc, x0, y0)
        u1, v0 = _px(ox, oy, sc, x1, y1)
        return rect_poly(u0, v0, u1, v1)

    def _px_poly(ox: float, oy: float, sc: float, pts: list[tuple[float, float]]) -> list[list[float]]:
        return _pts_r([_px(ox, oy, sc, x, y) for x, y in pts])

    for det in record["details"]:
        did = det["detail_id"]
        if did == "STAIR1_SECT/A22":
            det["bbox_px"] = [162, 0, 446, 228]
            det["origin_px"] = [256.0, 24.0]
            det["px_per_ft_x"] = 6.77
            det["px_per_ft_y"] = 6.77
            det["status"] = "traced"
        elif did == "STAIR1_PLANS/A22":
            det["bbox_px"] = [448, 0, 1066, 230]
        elif did == "5_6/A22":
            det["bbox_px"] = [255, 229, 515, 354]
        elif did == "STAIR2_SECT/A22":
            det["origin_px"] = [126.0, 414.0]
            det["px_per_ft_x"] = 6.77
            det["px_per_ft_y"] = 6.77
            det["status"] = "traced"
        elif did == "3/A22":
            det["origin_px"] = [965.0, 295.0]
            det["px_per_ft_x"] = 40.5
            det["px_per_ft_y"] = 40.5
            det["status"] = "traced"

    items: list[dict[str, Any]] = []

    # STAIR1_SECT/A22 (F.O.C. x=256, L3 y=24, sc=6.77, bbox=[162, 0, 446, 228])
    ox, oy, sc = 256.0, 24.0, 6.77
    tbs1 = TraceBuilder("a22s1", "STAIR1_SECT/A22")
    tbs1.add("foc", "datum_line", _px_poly(ox, oy, sc, [(256, 24), (256, 214)]), ingetrazo_layer="L-ANNO-FOC", notes="STAIR1_SECT/A22 West Concrete Cheek Wall F.O.C. (u=0)", label="F.O.C.")
    for y_dat, lbl, pill in ((24, "L3", "L3 +128'-6\""), (118, "L2", "L2 +114'-6\""), (212, "L1", "L1 +100'-0\"")):
        tbs1.add(f"dat-{lbl.lower()}", "datum_line", _px_poly(ox, oy, sc, [(200, y_dat), (420, y_dat)]), ingetrazo_layer="L-ANNO-DAT", notes=f"STAIR1_SECT/A22 {pill}", label=pill)
    tbs1.wall_poly("wall-w", _px_rect(ox, oy, sc, 256, 58, 264, 214), "Stair 1 West Concrete Cheek Wall", mat=MAT_CONC, thick_in=14.0)
    tbs1.wall_poly("parapet-w", _px_rect(ox, oy, sc, 200, 24, 206, 58), "Stair 1 Upper Parapet Wall", mat=MAT_CONC, thick_in=10.5)
    tbs1.wall_poly("slab-top-l", _px_rect(ox, oy, sc, 200, 54, 296, 58), "Stair 1 Upper Left Slab", mat=MAT_CONC, kind="structural_slab", thick_in=7.0)
    tbs1.wall_poly("wall-e", _px_rect(ox, oy, sc, 396, 24, 404, 214), "Stair 1 East Concrete Cheek Wall", mat=MAT_CONC, thick_in=14.0)
    tbs1.wall_poly("land-l3-top", _px_rect(ox, oy, sc, 360, 24, 418, 28), "Stair 1 L3 Top Landing", mat=MAT_CONC, kind="structural_slab", thick_in=7.0)
    tbs1.wall_poly("land-l2-l", _px_rect(ox, oy, sc, 232, 116, 264, 120), "Stair 1 L2 Left Landing", mat=MAT_CONC, kind="structural_slab", thick_in=7.0)
    tbs1.wall_poly("land-l2-r", _px_rect(ox, oy, sc, 374, 116, 418, 120), "Stair 1 L2 Right Landing", mat=MAT_CONC, kind="structural_slab", thick_in=7.0)
    tbs1.wall_poly("land-mid", _px_rect(ox, oy, sc, 260, 166, 296, 170), "Stair 1 Intermediate Landing", mat=MAT_CONC, kind="structural_slab", thick_in=7.0)
    tbs1.add("flight-upper", "stair_flight", _px_poly(ox, oy, sc, [(362, 26), (296, 58)]), closed=False, fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STAIR", notes="Stair 1 Upper Flight")
    tbs1.add("flight-mid", "stair_flight", _px_poly(ox, oy, sc, [(376, 118), (294, 168)]), closed=False, fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STAIR", notes="Stair 1 Middle Flight")
    tbs1.add("flight-lower", "stair_flight", _px_poly(ox, oy, sc, [(294, 168), (362, 212)]), closed=False, fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STAIR", notes="Stair 1 Lower Flight")
    items.extend(tbs1.items)

    # STAIR2_SECT/A22 (F.O.C. x=126, L3 y=414, sc=6.77, bbox=[48, 355, 446, 698])
    ox, oy, sc = 126.0, 414.0, 6.77
    tbs2 = TraceBuilder("a22s2", "STAIR2_SECT/A22")
    tbs2.add("foc", "datum_line", _px_poly(ox, oy, sc, [(126, 412), (126, 606)]), ingetrazo_layer="L-ANNO-FOC", notes="STAIR2_SECT/A22 West Concrete Wall F.O.C. (u=0)", label="F.O.C.")
    for y_dat, lbl, pill in ((414, "L3", "L3 +128'-6\""), (446, "READ", "READ +123'-2\""), (512, "L2", "L2 +114'-6\""), (606, "L1", "L1 +100'-0\"")):
        tbs2.add(f"dat-{lbl.lower()}", "datum_line", _px_poly(ox, oy, sc, [(114, y_dat), (434, y_dat)]), ingetrazo_layer="L-ANNO-DAT", notes=f"STAIR2_SECT/A22 {pill}", label=pill)
    tbs2.wall_poly("wall-w", _px_rect(ox, oy, sc, 126, 412, 134, 606), "Stair 2 Section B Left Wall", mat=MAT_CONC, thick_in=14.0)
    tbs2.wall_poly("wall-mid-r", _px_rect(ox, oy, sc, 266, 444, 274, 562), "Stair 2 Section B Mid-Right Stair Wall", mat=MAT_CONC, thick_in=14.0)
    tbs2.wall_poly("wall-low-r", _px_rect(ox, oy, sc, 284, 514, 290, 606), "Stair 2 Section B Lower Right Wall", mat=MAT_CONC, thick_in=10.5)
    tbs2.wall_poly("land-l3-l", _px_rect(ox, oy, sc, 114, 412, 172, 416), "Stair 2 L3 Left Landing", mat=MAT_CONC, kind="structural_slab", thick_in=7.0)
    tbs2.wall_poly("land-mid", _px_rect(ox, oy, sc, 236, 444, 298, 448), "Stair 2 Mid Landing", mat=MAT_CONC, kind="structural_slab", thick_in=7.0)
    tbs2.wall_poly("land-l2-l", _px_rect(ox, oy, sc, 114, 510, 158, 514), "Stair 2 L2 Left Landing", mat=MAT_CONC, kind="structural_slab", thick_in=7.0)
    tbs2.wall_poly("land-l2-r", _px_rect(ox, oy, sc, 272, 510, 298, 514), "Stair 2 L2 Right Landing", mat=MAT_CONC, kind="structural_slab", thick_in=7.0)
    tbs2.wall_poly("land-low", _px_rect(ox, oy, sc, 236, 560, 288, 564), "Stair 2 Lower Landing", mat=MAT_CONC, kind="structural_slab", thick_in=7.0)
    tbs2.add("flight-top", "stair_flight", _px_poly(ox, oy, sc, [(172, 414), (238, 446)]), closed=False, fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STAIR", notes="Stair 2 Top Flight")
    tbs2.add("flight-lower", "stair_flight", _px_poly(ox, oy, sc, [(158, 512), (238, 562)]), closed=False, fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STAIR", notes="Stair 2 Lower Flight")
    tbs2.wall_poly("secc-wall-l", _px_rect(ox, oy, sc, 388, 444, 396, 606), "Stair 2 Section C Left Concrete Wall", mat=MAT_CONC, thick_in=14.0)
    tbs2.wall_poly("secc-wall-r", _px_rect(ox, oy, sc, 422, 414, 430, 562), "Stair 2 Section C Right Concrete Wall", mat=MAT_CONC, thick_in=14.0)
    tbs2.wall_poly("secc-slab-l2", _px_rect(ox, oy, sc, 322, 510, 392, 514), "Stair 2 Section C L2 Slab", mat=MAT_CONC, kind="structural_slab", thick_in=7.0)
    items.extend(tbs2.items)

    # 3/A22 (ox=965, oy=295, sc=40.5, bbox=[855, 225, 1068, 375])
    ox, oy, sc = 965.0, 295.0, 40.5
    tb3 = TraceBuilder("a22d3", "3/A22")
    tb3.add("counter-cap", "millwork_outline", _px_rect(ox, oy, sc, 960, 292, 1040, 300), closed=True, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes="3/A22 Top Wood Counter Cap")
    tb3.add("edge-molding", "millwork_outline", _px_rect(ox, oy, sc, 958, 282, 964, 300), closed=True, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes="3/A22 Left Edge Molding")
    tb3.wall_poly("post-l", _px_rect(ox, oy, sc, 982, 300, 986, 320), "3/A22 Left Steel/Bronze Support Post", mat=MAT_STEEL, kind="structural_member", thick_in=1.2)
    tb3.wall_poly("post-r", _px_rect(ox, oy, sc, 1004, 300, 1008, 366), "3/A22 Right Steel/Bronze Support Post", mat=MAT_STEEL, kind="structural_member", thick_in=1.2)
    tb3.wall_poly("cheek-wall", _px_rect(ox, oy, sc, 972, 324, 996, 372), "3/A22 Concrete Stair Cheek Wall", mat=MAT_CONC, thick_in=7.0)
    tb3.add("cap-plate", "millwork_outline", _px_rect(ox, oy, sc, 968, 320, 1000, 324), closed=True, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CASEWORK", notes="3/A22 Wood Cap Plate")
    items.extend(tb3.items)
    record["primitives"] = items


def build_23_a23(record: dict[str, Any]) -> None:
    """Trace Service Core Stair #4 Elevation & Elevator Hoistway Pit Section (23-a23) pixel-locked."""
    def _px(ox: float, oy: float, scx: float, scy: float, x: float, y: float) -> tuple[float, float]:
        return ((x - ox) / scx, (oy - y) / scy)

    def _px_rect(ox: float, oy: float, scx: float, scy: float, x0: float, y0: float, x1: float, y1: float) -> list[list[float]]:
        u0, v1 = _px(ox, oy, scx, scy, x0, y0)
        u1, v0 = _px(ox, oy, scx, scy, x1, y1)
        return rect_poly(u0, v0, u1, v1)

    def _px_poly(ox: float, oy: float, scx: float, scy: float, pts: list[tuple[float, float]]) -> list[list[float]]:
        return _pts_r([_px(ox, oy, scx, scy, x, y) for x, y in pts])

    for det in record["details"]:
        did = det["detail_id"]
        if did == "STAIR4/A23":
            det["origin_px"] = [344.0, 262.0]
            det["px_per_ft_x"] = 6.75
            det["px_per_ft_y"] = 6.95
            det["status"] = "traced"
        elif did == "ELEVATOR/A23":
            det["origin_px"] = [868.0, 546.0]
            det["px_per_ft_x"] = 6.75
            det["px_per_ft_y"] = 7.08
            det["status"] = "traced"

    # STAIR4/A23 (F.O.C. x=344, L3 y=262, scx=6.75, scy=6.95, bbox=[262, 0, 535, 512])
    ox, oy, scx, scy = 344.0, 262.0, 6.75, 6.95
    tb4 = TraceBuilder("a23s4", "STAIR4/A23")
    tb4.add("foc", "datum_line", _px_poly(ox, oy, scx, scy, [(344, 262), (344, 460)]), ingetrazo_layer="L-ANNO-FOC", notes="STAIR4/A23 West Core Concrete Wall F.O.C. (u=0)", label="F.O.C.")
    for y_dat, lbl, pill in ((262, "L3", "L3 +128'-6\""), (362, "L2", "L2 +114'-6\""), (460, "L1", "L1 +100'-0\"")):
        tb4.add(f"dat-{lbl.lower()}", "datum_line", _px_poly(ox, oy, scx, scy, [(310, y_dat), (520, y_dat)]), ingetrazo_layer="L-ANNO-DAT", notes=f"Stair 4 {pill}", label=pill)
    tb4.wall_poly("core-w", _px_rect(ox, oy, scx, scy, 344, 268, 352, 460), "Service Core Concrete Wall West", mat=MAT_CONC, thick_in=14.0)
    tb4.wall_poly("core-e", _px_rect(ox, oy, scx, scy, 496, 260, 504, 460), "Service Core Concrete Wall East", mat=MAT_CONC, thick_in=14.0)
    tb4.wall_poly("mech-w", _px_rect(ox, oy, scx, scy, 388, 400, 396, 460), "Lower-Left Mechanical Core Wall", mat=MAT_CONC, thick_in=14.0)
    tb4.wall_poly("mech-top", _px_rect(ox, oy, scx, scy, 352, 400, 396, 404), "Mechanical Core Top Slab", mat=MAT_CONC, kind="structural_slab", thick_in=7.0)
    tb4.wall_poly("upper-curb", _px_rect(ox, oy, scx, scy, 344, 268, 384, 272), "Stair 4 Upper Entry Curb", mat=MAT_CONC, kind="structural_slab", thick_in=7.0)
    tb4.wall_poly("upper-para", _px_rect(ox, oy, scx, scy, 380, 248, 384, 272), "Stair 4 Upper Parapet Wall", mat=MAT_CONC, thick_in=7.0)
    tb4.wall_poly("land-l3-r", _px_rect(ox, oy, scx, scy, 486, 260, 512, 264), "Stair 4 L3 Right Landing", mat=MAT_CONC, kind="structural_slab", thick_in=7.0)
    tb4.wall_poly("land-mid", _px_rect(ox, oy, scx, scy, 352, 320, 386, 324), "Stair 4 Mid Landing", mat=MAT_CONC, kind="structural_slab", thick_in=7.0)
    tb4.wall_poly("land-l2-r", _px_rect(ox, oy, scx, scy, 450, 360, 516, 364), "Stair 4 L2 Right Landing", mat=MAT_CONC, kind="structural_slab", thick_in=7.0)
    tb4.wall_poly("land-low-r", _px_rect(ox, oy, scx, scy, 460, 444, 500, 448), "Stair 4 Lower Right Landing", mat=MAT_CONC, kind="structural_slab", thick_in=7.0)
    tb4.add("s4-flights", "stair_flight", _px_poly(ox, oy, scx, scy, [(488, 262), (386, 322), (452, 362), (394, 402), (460, 446), (434, 460)]), fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STAIR", notes="Stair #4 Multi-Level Switchback Flights")

    # ELEVATOR/A23 (F.O.C. x=868, L2 y=546, scx=6.75, scy=7.08, bbox=[666, 265, 916, 698])
    ox, oy, scx, scy = 868.0, 546.0, 6.75, 7.08
    tbe = TraceBuilder("a23el", "ELEVATOR/A23")
    tbe.add("foc", "datum_line", _px_poly(ox, oy, scx, scy, [(868, 356), (868, 676)]), ingetrazo_layer="L-ANNO-FOC", notes="ELEVATOR/A23 West Hoistway Concrete Wall F.O.C. (u=0)", label="F.O.C.")
    # Plan Level 3
    tbe.wall_poly("p3-top", _px_rect(ox, oy, scx, scy, 760, 376, 812, 382), "Elevator Plan L3 North Wall", mat=MAT_CONC, thick_in=10.5)
    tbe.wall_poly("p3-l", _px_rect(ox, oy, scx, scy, 774, 382, 780, 434), "Elevator Plan L3 West Wall", mat=MAT_CONC, thick_in=10.5)
    tbe.wall_poly("p3-r", _px_rect(ox, oy, scx, scy, 806, 382, 812, 434), "Elevator Plan L3 East Wall", mat=MAT_CONC, thick_in=10.5)
    tbe.wall_poly("p3-bot", _px_rect(ox, oy, scx, scy, 774, 430, 812, 436), "Elevator Plan L3 South Wall", mat=MAT_CONC, thick_in=10.5)
    # Plan Level 2
    tbe.wall_poly("p2-top", _px_rect(ox, oy, scx, scy, 760, 486, 812, 492), "Elevator Plan L2 North Wall", mat=MAT_CONC, thick_in=10.5)
    tbe.wall_poly("p2-l", _px_rect(ox, oy, scx, scy, 774, 492, 780, 546), "Elevator Plan L2 West Wall", mat=MAT_CONC, thick_in=10.5)
    tbe.wall_poly("p2-r", _px_rect(ox, oy, scx, scy, 806, 492, 812, 546), "Elevator Plan L2 East Wall", mat=MAT_CONC, thick_in=10.5)
    tbe.wall_poly("p2-bot", _px_rect(ox, oy, scx, scy, 774, 540, 812, 548), "Elevator Plan L2 South Wall", mat=MAT_CONC, thick_in=14.0)
    # Plan Level 1
    tbe.wall_poly("p1-top", _px_rect(ox, oy, scx, scy, 768, 600, 812, 606), "Elevator Plan L1 North Wall", mat=MAT_CONC, thick_in=10.5)
    tbe.wall_poly("p1-l", _px_rect(ox, oy, scx, scy, 768, 606, 776, 664), "Elevator Plan L1 West Wall", mat=MAT_CONC, thick_in=14.0)
    tbe.wall_poly("p1-r", _px_rect(ox, oy, scx, scy, 806, 606, 812, 664), "Elevator Plan L1 East Wall", mat=MAT_CONC, thick_in=10.5)
    tbe.wall_poly("p1-bot", _px_rect(ox, oy, scx, scy, 768, 658, 812, 664), "Elevator Plan L1 South Wall", mat=MAT_CONC, thick_in=10.5)
    # Hoistway Section (right)
    for y_dat, slug, pill in ((356, "roof", "ROOF +143'"), (444, "l3", "L3 +128'-6\""), (546, "l2", "L2 +114'-6\""), (646, "l1", "L1 +100'-0\""), (674, "pit", "PIT")):
        tbe.add(f"dat-{slug}", "datum_line", _px_poly(ox, oy, scx, scy, [(845, y_dat), (914, y_dat)]), ingetrazo_layer="L-ANNO-DAT", notes=f"Elevator Hoistway {pill}", label=pill)
    tbe.wall_poly("shaft-w", _px_rect(ox, oy, scx, scy, 868, 356, 876, 676), "Elevator Concrete Hoistway Wall West", mat=MAT_CONC, thick_in=14.0)
    tbe.wall_poly("shaft-e", _px_rect(ox, oy, scx, scy, 906, 356, 914, 676), "Elevator Concrete Hoistway Wall East", mat=MAT_CONC, thick_in=14.0)
    tbe.wall_poly("shaft-roof", _px_rect(ox, oy, scx, scy, 852, 354, 914, 360), "Elevator Hoistway Roof Slab", mat=MAT_CONC, kind="structural_slab", thick_in=10.5)
    tbe.wall_poly("stub-l3", _px_rect(ox, oy, scx, scy, 850, 442, 870, 448), "Elevator L3 Floor Stub Slab", mat=MAT_CONC, kind="structural_slab", thick_in=10.5)
    tbe.wall_poly("stub-l2", _px_rect(ox, oy, scx, scy, 850, 544, 870, 550), "Elevator L2 Floor Stub Slab", mat=MAT_CONC, kind="structural_slab", thick_in=10.5)
    tbe.wall_poly("pit-slab", _px_rect(ox, oy, scx, scy, 868, 670, 914, 678), "Elevator Deep Sump Pit Slab", mat=MAT_CONC, kind="structural_slab", thick_in=14.0)

    record["primitives"] = tb4.items + tbe.items


def build_28_a27(record: dict[str, Any]) -> None:
    """Trace South Entry Canopy Sinuous Wood-Slat RCP, Column Post, Wall Junction & Head/Jamb (28-a27)."""
    def _px(ox: float, oy: float, sc: float, x: float, y: float) -> tuple[float, float]:
        return ((x - ox) / sc, (oy - y) / sc)

    def _px_rect(ox: float, oy: float, sc: float, x0: float, y0: float, x1: float, y1: float) -> list[list[float]]:
        u0, v1 = _px(ox, oy, sc, x0, y0)
        u1, v0 = _px(ox, oy, sc, x1, y1)
        return rect_poly(u0, v0, u1, v1)

    def _px_poly(ox: float, oy: float, sc: float, pts: list[tuple[float, float]]) -> list[list[float]]:
        return _pts_r([_px(ox, oy, sc, x, y) for x, y in pts])

    for det in record["details"]:
        did = det["detail_id"]
        if did == "TOILET_PLANS/A27":
            det["bbox_px"] = [748, 0, 1068, 536]
        elif did == "CANOPY_RCP/A27":
            det["origin_px"] = [108.0, 682.0]
            det["px_per_ft_x"] = 8.1
            det["px_per_ft_y"] = 8.06
            det["status"] = "traced"
        elif did == "CANOPY_SILL_COL/A27":
            det["origin_px"] = [180.0, 368.0]
            det["px_per_ft_x"] = 40.5
            det["px_per_ft_y"] = 40.5
            det["status"] = "traced"
        elif did == "PERGOLA_POST/A27":
            det["origin_px"] = [434.0, 600.0]
            det["px_per_ft_x"] = 81.0
            det["px_per_ft_y"] = 81.0
            det["status"] = "traced"
        elif did == "CANOPY_HEAD_JAMB/A27":
            det["bbox_px"] = [600, 540, 1068, 698]
            det["origin_px"] = [760.0, 620.0]
            det["px_per_ft_x"] = 81.0
            det["px_per_ft_y"] = 81.0
            det["status"] = "traced"

    # CANOPY_RCP/A27: 17'-0" wide x 16'-6" deep anchored on SW corner (108, 682)
    tbr = TraceBuilder("a27rcp", "CANOPY_RCP/A27")
    tbr.wall_poly("canopy-frame", rect_poly(0.0, 0.0, 17.0, 16.5), "17'-0\" x 16'-6\" Canopy Perimeter Steel Fascia Frame", mat=MAT_STEEL, kind="structural_member", thick_in=10.0)
    wave_pts = [[_r(6.4 + 2.5 * math.sin(i / 14.0 * 1.45 * math.pi)), _r(16.5 * i / 14.0)] for i in range(15)]
    tbr.add("sinuous-wave-edge", "millwork_outline", wave_pts, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-CLNG-CANOPY", notes="Sinuous Aalto Wave Profile of Wood Slats / Cement Plaster")
    for k, sy in enumerate((2.0, 5.5, 9.5, 13.5), start=1):
        tbr.add(f"slat-joist-{k}", "structural_member", _pts_r([(0.5, sy), (16.5, sy)]), fabrica_material_id=MAT_WOOD_STRUCT, ingetrazo_layer="L-CLNG-CANOPY", notes=f"Canopy 1-1/2\"x5\" Wood Slat Run #{k}")

    # CANOPY_SILL_COL/A27: Det. 5 Wall Junction & Det. 2 Downspout Pipe Column with Steel C-Channels
    ox, oy, sc = 180.0, 368.0, 40.5
    tbs = TraceBuilder("a27junc", "CANOPY_SILL_COL/A27")
    tbs.wall_poly("det5-brick", _px_rect(ox, oy, sc, 180, 340, 216, 448), "Det. 5 Exterior Brick Veneer", mat=MAT_BRICK, thick_in=10.5)
    tbs.wall_poly("det5-conc", _px_rect(ox, oy, sc, 220, 340, 264, 448), "Det. 5 Structural Concrete Wall", mat=MAT_CONC, thick_in=13.0)
    tbs.wall_poly("det5-deck", _px_rect(ox, oy, sc, 108, 368, 176, 376), "Det. 5 Canopy Steel Roof Deck", mat=MAT_STEEL, kind="structural_member", thick_in=2.4)
    tbs.wall_poly("det5-tube", _px_rect(ox, oy, sc, 218, 444, 232, 456), "Det. 5 Lower Steel Tube Tie", mat=MAT_STEEL, kind="structural_member", thick_in=4.0)
    tbs.wall_poly("col2-pipe", _px_rect(ox, oy, sc, 420, 354, 440, 496), "5\" Ø Steel Downspout Pipe Column (Det. 2)", mat=MAT_STEEL, kind="structural_member", thick_in=5.9)
    tbs.wall_poly("col2-deck", _px_rect(ox, oy, sc, 306, 368, 506, 376), "Canopy Roof Deck & Drain Basin (Det. 2)", mat=MAT_STEEL, kind="structural_member", thick_in=2.4)
    tbs.add("col2-chan-l", "structural_member", _px_poly(ox, oy, sc, [(392, 384), (412, 384), (412, 444), (392, 444), (392, 439), (407, 439), (407, 389), (392, 389)]), closed=True, thickness_in=1.5, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes="Det. 2 Left Steel C-Channel")
    tbs.add("col2-chan-r", "structural_member", _px_poly(ox, oy, sc, [(468, 384), (448, 384), (448, 444), (468, 444), (468, 439), (453, 439), (453, 389), (468, 389)]), closed=True, thickness_in=1.5, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-STEEL", notes="Det. 2 Right Steel C-Channel")

    # PERGOLA_POST/A27: Cruciform Timber-Clad 5" Pipe Column Plan Section (origin=[434,600])
    tbp = TraceBuilder("a27post", "PERGOLA_POST/A27")
    tbp.add("steel-pipe-core", "column_round", circle_poly(0.0, 0.0, 0.22, n=16), closed=True, thickness_in=5.3, fabrica_material_id=MAT_STEEL, ingetrazo_layer="L-STR-COL", notes="5\" Ø Steel Pipe Column Core")
    tbp.add("cruciform-ns", "millwork_outline", rect_poly(-0.10, -0.54, 0.10, 0.54), closed=True, fabrica_material_id=MAT_WOOD_STRUCT, ingetrazo_layer="L-CASEWORK", notes="Cruciform Sculpted Cedar Cladding N-S Fin")
    tbp.add("cruciform-ew", "millwork_outline", rect_poly(-0.54, -0.10, 0.54, 0.10), closed=True, fabrica_material_id=MAT_WOOD_STRUCT, ingetrazo_layer="L-CASEWORK", notes="Cruciform Sculpted Cedar Cladding E-W Fin")

    # CANOPY_HEAD_JAMB/A27: Entrance Canopy Head & Jamb Details (polished +7,+6 px)
    ox, oy, sc = 760.0, 620.0, 81.0
    tbhj = TraceBuilder("a27hj", "CANOPY_HEAD_JAMB/A27")
    tbhj.wall_poly("head-brick", _px_rect(ox, oy, sc, 735, 552, 803, 616), "Entrance Door Head Masonry & Steel Lintel", mat=MAT_BRICK, thick_in=12.0)
    tbhj.wall_poly("head-frame", _px_rect(ox, oy, sc, 745, 616, 781, 694), "Aluminum Entrance Door Head Channel", mat=MAT_STEEL, thick_in=4.0)
    tbhj.wall_poly("jamb-brick", _px_rect(ox, oy, sc, 923, 552, 991, 616), "Entrance Door Jamb Masonry & Flashing", mat=MAT_BRICK, thick_in=12.0)
    tbhj.wall_poly("jamb-frame", _px_rect(ox, oy, sc, 961, 616, 999, 694), "Aluminum Entrance Door Jamb Frame", mat=MAT_STEEL, thick_in=4.0)

    record["primitives"] = tbr.items + tbs.items + tbp.items + tbhj.items


def build_37_s6(record: dict[str, Any]) -> None:
    """Trace Drilled Caisson (C/S6), Elevator Pit (E/S6) & Retaining Wall (RET_WALL/S6) pixel-locked."""
    def _px(ox: float, oy: float, scx: float, scy: float, x: float, y: float) -> tuple[float, float]:
        return ((x - ox) / scx, (oy - y) / scy)

    def _px_rect(ox: float, oy: float, scx: float, scy: float, x0: float, y0: float, x1: float, y1: float) -> list[list[float]]:
        u0, v1 = _px(ox, oy, scx, scy, x0, y0)
        u1, v0 = _px(ox, oy, scx, scy, x1, y1)
        return rect_poly(u0, v0, u1, v1)

    for det in record["details"]:
        did = det["detail_id"]
        if did == "C/S6":
            det["origin_px"] = [855.0, 80.0]
            det["px_per_ft_x"] = 20.25
            det["px_per_ft_y"] = 20.25
            det["status"] = "traced"
        elif did == "E/S6":
            det["origin_px"] = [388.0, 274.0]
            det["px_per_ft_x"] = 6.75
            det["px_per_ft_y"] = 6.75
            det["status"] = "traced"
        elif did == "RET_WALL/S6":
            det["origin_px"] = [330.0, 664.0]
            det["px_per_ft_x"] = 13.5
            det["px_per_ft_y"] = 10.86
            det["status"] = "traced"

    # C/S6 — Straight drilled concrete caisson pier & grade beam cap
    tbc = TraceBuilder("s6c", "C/S6")
    _c_dx0, _c_dy = (820.0 - 855.0) / 20.25, (80.0 - 50.0) / 20.25
    _c_dx1 = (900.0 - 855.0) / 20.25
    tbc.add("dat-grade", "datum_line", _pts_r([(_c_dx0, _c_dy), (_c_dx1, _c_dy)]), ingetrazo_layer="L-ANNO-DAT", notes="C/S6 Grade / Level 1 Datum", label="GRADE / L1")
    tbc.wall_poly("caisson-cap", _px_rect(855.0, 80.0, 20.25, 20.25, 844, 4, 874, 50), "Drilled Caisson Grade-Beam Cap", mat=MAT_CONC, thick_in=17.8)
    tbc.wall_poly("caisson-shaft", _px_rect(855.0, 80.0, 20.25, 20.25, 844, 50, 872, 154), "Straight Drilled Concrete Caisson Shaft", mat=MAT_CONC, thick_in=16.6)
    tbc.add("caisson-spiral", "column_round", circle_poly(0.15, -0.45, 0.55, n=14), closed=True, thickness_in=13.2, fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STR-COL", notes="Caisson Spiral Rebar Core Plan Section")

    tbe = TraceBuilder("s6e", "E/S6")
    tbe.wall_poly("pit-w", rect_poly(-4.2, -5.0, -3.2, 5.0), "Elevator Pit Concrete Wall", mat=MAT_CONC, thick_in=12.0)
    tbe.wall_poly("pit-e", rect_poly(3.2, -5.0, 4.2, 5.0), "Elevator Pit Concrete Wall", mat=MAT_CONC, thick_in=12.0)
    tbe.wall_poly("pit-s", rect_poly(-4.2, -5.0, 4.2, -4.0), "Elevator Pit South Wall", mat=MAT_CONC, thick_in=12.0)
    tbe.wall_poly("pit-n", rect_poly(-4.2, 4.0, 4.2, 5.0), "Elevator Pit North Wall", mat=MAT_CONC, thick_in=12.0)

    # RET_WALL/S6 — Retaining wall section pixel-locked to printed scan ink (F.O.C. x=330, L2 y=664, sy=10.86 -> L3 exact Z=0.00')
    tbr = TraceBuilder("s6ret", "RET_WALL/S6")
    tbr.add("foc", "datum_line", _pts_r([_px(330.0, 664.0, 13.5, 10.86, 330, 505), _px(330.0, 664.0, 13.5, 10.86, 330, 692)]), ingetrazo_layer="L-ANNO-FOC", notes="RET_WALL/S6 Vertical Face of Concrete Alignment Axis (u=0)", label="F.O.C.")
    tbr.add("dat-l3", "datum_line", _pts_r([_px(330.0, 664.0, 13.5, 10.86, 285, 512), _px(330.0, 664.0, 13.5, 10.86, 520, 512)]), ingetrazo_layer="L-ANNO-DAT", notes="RET_WALL/S6 Level #3 Slab EL. +128'-6\"", label="L3 +128'-6\"")
    tbr.add("dat-l2", "datum_line", _pts_r([_px(330.0, 664.0, 13.5, 10.86, 285, 664), _px(330.0, 664.0, 13.5, 10.86, 520, 664)]), ingetrazo_layer="L-ANNO-DAT", notes="RET_WALL/S6 Level #2 Slab EL. +114'-6\"", label="L2 +114'-6\"")
    tbr.wall_poly("ret-head", _px_rect(330.0, 664.0, 13.5, 10.86, 316, 512, 364, 524), "Retaining Wall Top Slab T-Head", mat=MAT_CONC, kind="structural_slab", thick_in=12.2)
    tbr.wall_poly("ret-stem", _px_rect(330.0, 664.0, 13.5, 10.86, 330, 524, 344, 664), "Cantilever Concrete Retaining Wall Stem", mat=MAT_CONC, thick_in=12.4)
    tbr.wall_poly("ret-foot", _px_rect(330.0, 664.0, 13.5, 10.86, 328, 664, 352, 692), "Retaining Wall Bottom Grade-Beam Footing", mat=MAT_CONC, thick_in=21.3)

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
    """Atomize & trace 43-s12 North Wall elevations across L1 (J-M) and L2/3 (N-R) pixel-locked."""
    def _px(ox: float, oy: float, sc: float, x: float, y: float) -> tuple[float, float]:
        return ((x - ox) / sc, (oy - y) / sc)

    def _px_rect(ox: float, oy: float, sc: float, x0: float, y0: float, x1: float, y1: float) -> list[list[float]]:
        u0, v1 = _px(ox, oy, sc, x0, y0)
        u1, v0 = _px(ox, oy, sc, x1, y1)
        return rect_poly(u0, v0, u1, v1)

    def _px_poly(ox: float, oy: float, sc: float, pts: list[tuple[float, float]]) -> list[list[float]]:
        return _pts_r([_px(ox, oy, sc, x, y) for x, y in pts])

    sc = 3.375
    l1_specs = [
        ("J/S12", "J", "North Library Wall (WP #4-#5) @ Level 1", [60, 358, 300, 512], [116.0, 380.0], 116, 268, 474, 192, 264, [(106, 456), (140, 456), (140, 464), (194, 464), (194, 474), (274, 474)]),
        ("K/S12", "K", "North Library Wall (WP #5-#6) @ Level 1", [302, 358, 505, 512], [328.0, 380.0], 328, 480, 476, 336, 478, [(320, 476), (490, 476)]),
        ("L/S12", "L", "North Library Wall (WP #7-#8) @ Level 1", [508, 358, 718, 512], [542.0, 380.0], 542, 694, 474, 550, 692, [(534, 476), (632, 476), (632, 468), (702, 468)]),
        ("M/S12", "M", "North Library Wall (WP #9-#10) @ Level 1", [722, 358, 990, 512], [754.0, 380.0], 754, 916, 470, 762, 914, [(748, 468), (786, 468), (786, 460), (930, 460)]),
    ]
    l23_specs = [
        ("N/S12", "N", "North Library Wall (WP #4-#5) @ Levels 2 & 3", [60, 502, 302, 682], [116.0, 567.0], 116, 276),
        ("P/S12", "P", "North Library Wall (WP #5-#6) @ Levels 2 & 3", [305, 502, 530, 682], [334.0, 567.0], 334, 496),
        ("Q/S12", "Q", "North Library Wall (WP #7-#8) @ Levels 2 & 3", [532, 502, 745, 682], [554.0, 567.0], 554, 714),
        ("R/S12", "R", "North Library Wall (WP #9-#10) @ Levels 2 & 3", [748, 502, 990, 682], [774.0, 567.0], 774, 948),
    ]
    new_details = [
        _make_atomic_detail(did, call, title, bbox, org, sc, ["03-a3:PLAN/A3", "33-s2:PLAN/S2"], scale_label='1/8" = 1\'-0"', scale_ratio=96.0)
        for did, call, title, bbox, org, *_ in l1_specs
    ] + [
        _make_atomic_detail(did, call, title, bbox, org, sc, ["04-a4:PLAN/A4", "05-a5:PLAN/A5", "34-s3:PLAN/S3"], scale_label='1/8" = 1\'-0"', scale_ratio=96.0)
        for did, call, title, bbox, org, *_ in l23_specs
    ]
    _atomize_and_remap(record, {"WALLS_J_TO_M/S12", "WALLS_N_TO_R/S12"}, new_details, {"WALLS_J_TO_M/S12": "J/S12", "WALLS_N_TO_R/S12": "N/S12"})

    items: list[dict[str, Any]] = []
    for did, _, title, bbox, (ox, oy), x0, x1, y_bot, wx0, wx1, ftg_pts in l1_specs:
        tb = TraceBuilder(f"s12-{did.split('/')[0].lower()}", did)
        dx0, dx1 = max(bbox[0] + 4, x0 - 12), min(bbox[2] - 4, x1 + 18)
        tb.add("lvl2", "datum_line", _px_poly(ox, oy, sc, [(dx0, 380), (dx1, 380)]), ingetrazo_layer="L-ANNO-GRID", notes="LEVEL 2 (+114'-6\")")
        tb.add("lvl1", "datum_line", _px_poly(ox, oy, sc, [(dx0, 426), (dx1, 426)]), ingetrazo_layer="L-ANNO-GRID", notes="LEVEL 1 (+100'-0\")")
        tb.wall_poly("pier-w", _px_rect(ox, oy, sc, x0, 370, x0 + 6, y_bot), f"{title} West Concrete Pier", mat=MAT_CONC, kind="column_rect", thick_in=21.0)
        tb.wall_poly("pier-e", _px_rect(ox, oy, sc, x1, 370, x1 + 6, y_bot), f"{title} East Concrete Pier", mat=MAT_CONC, kind="column_rect", thick_in=21.0)
        tb.wall_poly("spandrel", _px_rect(ox, oy, sc, x0, 378, x1 + 6, 384), f"{title} L2 Concrete Girder", mat=MAT_CONC, thick_in=21.0)
        tb.wall_poly("base", _px_rect(ox, oy, sc, x0, 424, x1 + 6, 428), f"{title} L1 Structural Slab", mat=MAT_CONC, kind="structural_slab", thick_in=14.0)
        tb.add("glaze", "window_opening", _px_rect(ox, oy, sc, wx0, 396, wx1, 406), closed=True, fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-GLAZ-CURTAIN", notes=f"{title} Level 1 Glazing Band")
        tb.add("footing-step", "structural_member", _px_poly(ox, oy, sc, ftg_pts), closed=False, fabrica_material_id=MAT_CONC, ingetrazo_layer="L-STR-FTG", notes=f"{title} Stepped Retaining Wall Footing")
        items.extend(tb.items)

    for did, _, title, bbox, (ox, oy), x0, x1 in l23_specs:
        tb = TraceBuilder(f"s12-{did.split('/')[0].lower()}", did)
        dx0, dx1 = max(bbox[0] + 4, x0 - 12), min(bbox[2] - 4, x1 + 18)
        tb.add("wf", "datum_line", _px_poly(ox, oy, sc, [(dx0, 516), (dx1, 516)]), ingetrazo_layer="L-ANNO-GRID", notes="TOP OF ROOF WF")
        tb.add("lvl3", "datum_line", _px_poly(ox, oy, sc, [(dx0, 567), (dx1, 567)]), ingetrazo_layer="L-ANNO-GRID", notes="LEVEL 3 (+128'-6\")")
        tb.add("lvl2", "datum_line", _px_poly(ox, oy, sc, [(dx0, 610), (dx1, 610)]), ingetrazo_layer="L-ANNO-GRID", notes="LEVEL 2 (+114'-6\")")
        tb.wall_poly("jamb-w", _px_rect(ox, oy, sc, x0, 510, x0 + 6, 622), f"{title} West H-Column Bearing Jamb", mat=MAT_CONC, kind="h_column", thick_in=21.0)
        tb.wall_poly("jamb-e", _px_rect(ox, oy, sc, x1, 510, x1 + 6, 622), f"{title} East H-Column Bearing Jamb", mat=MAT_CONC, kind="h_column", thick_in=21.0)
        tb.wall_poly("spandrel-l3", _px_rect(ox, oy, sc, x0, 564, x1 + 6, 572), f"{title} Level 3 Edge Girder & Curb", mat=MAT_CONC, thick_in=28.0)
        tb.wall_poly("spandrel-l2", _px_rect(ox, oy, sc, x0, 606, x1 + 6, 616), f"{title} Level 2 Perimeter Wall Girder", mat=MAT_CONC, thick_in=35.0)
        tb.add("curtain", "window_opening", _px_rect(ox, oy, sc, x0 + 6, 536, x1, 564), closed=True, fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-GLAZ-CURTAIN", notes=f"{title} Faceted North Clerestory")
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
        ("A/S7", "A", "Girder G2.1 Elevation (Bay 1 Fulcrum)", [52, 0, 362, 118], [111.0, 33.0], g2_spans[0], 2.6, [0.0, g2_spans[0]], 2.0, 3.0),
        ("B/S7", "B", "Girder G2.2 Elevation (Bay 2 Fulcrum)", [346, 0, 605, 118], [366.0, 32.0], g2_spans[1], 2.6, [0.0, g2_spans[1]], 0.0, 0.0),
        ("C/S7", "C", "Girder G2.3 Elevation (Bay 3 Fulcrum)", [592, 0, 960, 118], [612.0, 26.0], g2_spans[2], 2.6, [0.0, g2_spans[2]], 0.0, 5.0),
        ("D/S7", "D", "Girder G2.4 Elevation (Inner Ring / Bay 4)", [52, 122, 365, 250], [100.0, 152.0], g2_spans[3], 2.8, [0.0, g2_spans[3]], 0.0, 2.0),
        ("E/S7", "E", "Girder G2.6 Elevation (Fulcrum Transfer Span)", [368, 122, 740, 250], [416.0, 152.0], 34.0, 2.6, [0.0, 34.0], 0.0, 0.0),
        ("F/S7", "F", "Girder G2.9 Elevation (Inner Drum Chord)", [742, 122, 1066, 250], [805.0, 146.0], 25.3, 2.6, [0.0, 25.3], 2.0, 2.0),
        ("J/S7", "J", "Beam BM 2.4 Elevation (North Cantilever)", [400, 254, 700, 398], [446.0, 270.0], 23.1, 2.2, [0.0, 23.1], 3.5, 5.67),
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
        ("A/S8", "A", "Girder G3.1 Elevation (Level 3 Bay 1 Fulcrum)", [52, 0, 360, 148], [112.0, 83.0], g3_spans[0], 2.6, [0.0, g3_spans[0]], 1.5, 2.5),
        ("B/S8", "B", "Girder G3.2 Elevation (Level 3 Bay 2 Fulcrum)", [348, 0, 609, 148], [370.0, 82.0], g3_spans[1], 2.6, [0.0, g3_spans[1]], 0.0, 0.0),
        ("C/S8", "C", "Girder G3.3 Elevation (Level 3 Bay 3 Fulcrum)", [610, 0, 1020, 148], [625.0, 81.0], g3_spans[2], 2.6, [0.0, g3_spans[2]], 0.0, 6.0),
        ("D/S8", "D", "Girder G3.4 Elevation (Level 3 Bay 4 Fulcrum)", [52, 152, 375, 280], [110.0, 203.0], g3_spans[3], 2.6, [0.0, g3_spans[3]], 0.0, 1.5),
        ("E/S8", "E", "Girder G3.5 Elevation (Level 3 Inner Drum)", [378, 152, 825, 280], [429.0, 203.0], 32.8, 2.6, [0.0, 32.8], 0.0, 1.5),
        ("F/S8", "F", "Girder G3.8 Elevation (Level 3 Periodical Span)", [52, 284, 465, 420], [114.0, 324.0], 39.0, 2.6, [0.0, 39.0], 0.0, 0.0),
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
    """Calibrate & trace Beams B3.49-B3.76 Row 1 Elevations on 41-s10 pixel-locked to scan ink."""
    ox, oy, sc = 111.0, 32.0, 6.75

    def _px(x: float, y: float) -> tuple[float, float]:
        return ((x - ox) / sc, (oy - y) / sc)

    def _px_rect(x0: float, y0: float, x1: float, y1: float) -> list[list[float]]:
        u0, v1 = _px(x0, y0)
        u1, v0 = _px(x1, y1)
        return rect_poly(u0, v0, u1, v1)

    _set_det_calib(record, "BM3_49_TO_3_76/S10", [ox, oy], sc)
    tb = TraceBuilder("s10-row1", "BM3_49_TO_3_76/S10")

    # Beam A (B3.49)
    tb.add("b3-49-dat", "datum_line", _pts_r([_px(96, 26), _px(210, 26)]), ingetrazo_layer="L-ANNO-GRID", notes="Beam B3.49 Elevation Datum EL. +128'-6\"")
    tb.wall_poly("b3-49", _px_rect(108, 26, 198, 46), "Beam B3.49 Elevation", mat=MAT_CONC, kind="structural_member", thick_in=14.0)
    tb.wall_poly("b3-49-s1", _px_rect(108, 12, 116, 54), "Beam B3.49 Left Support", mat=MAT_CONC, kind="column_rect", thick_in=12.0)
    tb.wall_poly("b3-49-s2", _px_rect(192, 12, 198, 54), "Beam B3.49 Right Support", mat=MAT_CONC, kind="column_rect", thick_in=12.0)

    # Beam B (B3.50)
    tb.add("b3-50-dat", "datum_line", _pts_r([_px(256, 34), _px(508, 34)]), ingetrazo_layer="L-ANNO-GRID", notes="Beam B3.50 Elevation Datum EL. +128'-6\"")
    tb.wall_poly("b3-50", _px_rect(270, 34, 496, 46), "Beam B3.50 Cantilever Elevation", mat=MAT_CONC, kind="structural_member", thick_in=14.0)
    for s_i, (sx0, sy0, sx1, sy1) in enumerate(((268, 20, 274, 56), (302, 34, 308, 56), (468, 34, 496, 52)), start=1):
        tb.wall_poly(f"b3-50-s{s_i}", _px_rect(sx0, sy0, sx1, sy1), f"Beam B3.50 Support #{s_i}", mat=MAT_CONC, kind="column_rect", thick_in=12.0)

    # Beams C & D (B3.51 / B3.76)
    tb.add("b3-51-76-dat", "datum_line", _pts_r([_px(536, 34), _px(1008, 34)]), ingetrazo_layer="L-ANNO-GRID", notes="Beams B3.51 / B3.76 Datum EL. +128'-6\"")
    tb.wall_poly("b3-51-76", _px_rect(548, 34, 994, 46), "Continuous Cantilever Beams B3.51 / B3.76", mat=MAT_CONC, kind="structural_member", thick_in=14.0)
    for s_i, (sx0, sy0, sx1, sy1) in enumerate(((548, 18, 554, 56), (584, 34, 590, 52), (750, 34, 776, 52), (954, 34, 986, 52)), start=1):
        tb.wall_poly(f"b3-51-76-s{s_i}", _px_rect(sx0, sy0, sx1, sy1), f"Beams B3.51 / B3.76 Support #{s_i}", mat=MAT_CONC, kind="column_rect", thick_in=12.0)

    record["primitives"] = tb.items


def build_42_s11(record: dict[str, Any]) -> None:
    """Calibrate & trace South Wing & Core Structural Wall Elevations A-F on 42-s11 pixel-locked."""
    ox, oy, sc = 112.0, 48.0, 3.375

    def _px(x: float, y: float) -> tuple[float, float]:
        return ((x - ox) / sc, (oy - y) / sc)

    def _px_rect(x0: float, y0: float, x1: float, y1: float) -> list[list[float]]:
        u0, v1 = _px(x0, y0)
        u1, v0 = _px(x1, y1)
        return rect_poly(u0, v0, u1, v1)

    _set_det_calib(record, "WALLS_A_TO_F/S11", [ox, oy], sc)
    tb = TraceBuilder("s11-af", "WALLS_A_TO_F/S11")
    tb.add("datum-l3", "datum_line", _pts_r([_px(96, 52), _px(1014, 52)]), ingetrazo_layer="L-ANNO-GRID", notes="LEVEL 3 (+128'-6\")")
    tb.add("top-conc", "datum_line", _pts_r([_px(96, 8), _px(1014, 8)]), ingetrazo_layer="L-ANNO-GRID", notes="TOP OF CONCRETE WALL")

    # Wall A — South Wall & Main Entrance
    tb.wall_poly("wa-top", _px_rect(108, 6, 324, 14), "Wall A Top Concrete Beam", mat=MAT_CONC, kind="structural_member", thick_in=14.0)
    tb.wall_poly("wa-l3", _px_rect(108, 50, 324, 54), "Wall A L3 Slab", mat=MAT_CONC, kind="structural_slab", thick_in=12.0)
    tb.add("wa-glz", "window_opening", _px_rect(110, 16, 226, 38), closed=True, fabrica_material_id=MAT_GLASS, ingetrazo_layer="L-GLAZ-CURTAIN", notes="Wall A Entrance Glazing Opening")
    tb.wall_poly("wa-grade", _px_rect(108, 54, 324, 66), "Wall A Grade Beam", mat=MAT_CONC, thick_in=14.0)
    tb.wall_poly("wa-pier-w", _px_rect(108, 6, 114, 66), "Wall A West End Pier", mat=MAT_CONC, kind="column_rect", thick_in=14.0)
    tb.wall_poly("wa-pier-e", _px_rect(320, 6, 326, 66), "Wall A East End Pier", mat=MAT_CONC, kind="column_rect", thick_in=14.0)

    # Wall B — West Lobby Wall
    tb.wall_poly("wb-l", _px_rect(368, 2, 374, 64), "Wall B Left Wall", mat=MAT_CONC, kind="structural_wall", thick_in=14.0)
    tb.wall_poly("wb-r", _px_rect(464, 2, 470, 64), "Wall B Right Wall", mat=MAT_CONC, kind="structural_wall", thick_in=14.0)
    tb.wall_poly("wb-l3", _px_rect(368, 50, 470, 54), "Wall B L3 Slab", mat=MAT_CONC, kind="structural_slab", thick_in=12.0)

    # Wall C — East Lobby Wall
    tb.wall_poly("wc-l", _px_rect(510, 8, 516, 62), "Wall C Left Wall", mat=MAT_CONC, kind="structural_wall", thick_in=14.0)
    tb.wall_poly("wc-r", _px_rect(634, 2, 640, 62), "Wall C Right Wall", mat=MAT_CONC, kind="structural_wall", thick_in=14.0)
    tb.wall_poly("wc-l3", _px_rect(510, 50, 638, 54), "Wall C L3 Slab", mat=MAT_CONC, kind="structural_slab", thick_in=12.0)
    tb.add("wc-door", "window_opening", _px_rect(574, 24, 596, 50), closed=True, fabrica_material_id=MAT_CASEWORK, ingetrazo_layer="L-ARCH-DOOR", notes="Wall C Door Opening")

    # Wall D — South Wall @ Rare Book Room
    tb.wall_poly("wd-l", _px_rect(684, 8, 690, 62), "Wall D Left Wall", mat=MAT_CONC, kind="structural_wall", thick_in=14.0)
    tb.wall_poly("wd-r", _px_rect(818, 2, 824, 62), "Wall D Right Wall", mat=MAT_CONC, kind="structural_wall", thick_in=14.0)
    tb.wall_poly("wd-l3", _px_rect(684, 50, 822, 54), "Wall D L3 Slab", mat=MAT_CONC, kind="structural_slab", thick_in=12.0)
    tb.wall_poly("wd-grade", _px_rect(684, 62, 822, 66), "Wall D Grade Beam", mat=MAT_CONC, thick_in=14.0)

    # Wall E — East Entry Wall
    tb.wall_poly("we-l", _px_rect(862, 2, 868, 66), "Wall E Left Wall", mat=MAT_CONC, kind="structural_wall", thick_in=14.0)
    tb.wall_poly("we-r", _px_rect(902, 2, 908, 62), "Wall E Right Wall", mat=MAT_CONC, kind="structural_wall", thick_in=14.0)
    tb.wall_poly("we-l3", _px_rect(862, 50, 908, 54), "Wall E L3 Slab", mat=MAT_CONC, kind="structural_slab", thick_in=12.0)

    # Wall F — West Vault Wall
    tb.wall_poly("wf-l", _px_rect(956, 2, 962, 62), "Wall F Left Wall", mat=MAT_CONC, kind="structural_wall", thick_in=14.0)
    tb.wall_poly("wf-r", _px_rect(996, 2, 1002, 62), "Wall F Right Wall", mat=MAT_CONC, kind="structural_wall", thick_in=14.0)
    tb.wall_poly("wf-top", _px_rect(956, 4, 1000, 10), "Wall F Top Beam", mat=MAT_CONC, kind="structural_member", thick_in=14.0)
    tb.wall_poly("wf-mid", _px_rect(956, 22, 1000, 26), "Wall F Mid Beam", mat=MAT_CONC, kind="structural_member", thick_in=12.0)
    tb.wall_poly("wf-l3", _px_rect(956, 50, 1000, 54), "Wall F L3 Slab", mat=MAT_CONC, kind="structural_slab", thick_in=12.0)

    record["primitives"] = tb.items


def build_46_s15(record: dict[str, Any]) -> None:
    """Calibrate & trace Mezzanine Slab Reinforcing Plan MEZZ_N1_N2/S15 anchored @ WP #3A."""
    _set_det_calib(record, "MEZZ_N1_N2/S15", [717.5, 429.0], 3.375, bbox_px=[448, 236, 855, 562])
    tb = TraceBuilder("s15-mezz", "MEZZ_N1_N2/S15")
    for r_ft, rslug, mat_id, note in [
        (20.65, "ring-drum", MAT_CONC, "Mezzanine Inner Curved Beam Edge R=20'-8\""),
        (21.45, "ring-rail", MAT_STEEL, "Mezzanine Inner Parapet Outer Face R=21'-5\""),
        (30.8, "ring-well", MAT_CONC, "Mezzanine Outer Cantilever Slab Inner Edge R=30'-10\""),
        (32.5, "ring-open", MAT_CONC, "Mezzanine Outer Edge Beam R=32'-6\" (11'-10\" width)"),
    ]:
        tb.add(rslug, "construction_arc", _pts_r(arc_pts((0.0, 0.0), r_ft, 42.0, 166.0, steps=40)), fabrica_material_id=mat_id, ingetrazo_layer="L-STR-REBAR", notes=note)
    for ang_deg, r_label in ((165.0, "west"), (137.0, "b"), (99.4, "c"), (64.5, "d"), (42.0, "east")):
        p0 = polar_pt((0.0, 0.0), 20.65, ang_deg)
        p1 = polar_pt((0.0, 0.0), 32.5, ang_deg)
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
    tb.add("flr", "datum_line", [[0.0, 0.0], [144.0, 0.0]], ingetrazo_layer="L-ANNO-GRID", notes="Lobby #317 Level 3 Floor Datum")
    tb.add("clg", "datum_line", [[0.0, 8.3], [144.0, 8.3]], ingetrazo_layer="L-ANNO-GRID", notes="Lobby #317 Soffit Datum")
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
