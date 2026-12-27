"""Apply analytically anchored 3D world_frame placements to key Scriptorium details."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = REPO_ROOT / "src"
SCRIPTS_DIR = REPO_ROOT / "scripts"
for _p in (SRC_DIR, SCRIPTS_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from phiarchitect.mountangel.scriptorium import validate_sheet_record
from phiarchitect.mountangel.vectors import (
    AaltoGeometry,
    ft,
    get_faceted_curtain_bays_ft,
    get_h_pier_polygons_ft,
    polar_pt,
)
from trace_core_plans import _fan_ring_geometry

SHEETS_DIR = REPO_ROOT / "drawings" / "sheets"


def _radial_pt(
    center_ft: tuple[float, float],
    radius_ft: float,
    deg: float,
    z_ft: float,
) -> list[float]:
    rad = math.radians(deg)
    return [
        round(center_ft[0] + radius_ft * math.cos(rad), 4),
        round(center_ft[1] + radius_ft * math.sin(rad), 4),
        round(z_ft, 4),
    ]


def _radial_u(deg: float, inward: bool = False) -> list[float]:
    rad = math.radians(deg)
    sign = -1.0 if inward else 1.0
    return [round(sign * math.cos(rad), 6), round(sign * math.sin(rad), 6), 0.0]


def build_world_frame_specs() -> dict[tuple[str, str], dict[str, Any]]:
    """Return mapping of ``(sheet_id, detail_id)`` -> ``world_frame`` dicts."""
    g = AaltoGeometry
    y_g2 = g.GRID_Y["2"]  # -51.6667 ft
    y_can_s = y_g2 - 16.5  # -68.1667 ft
    x_can_sw = -17.5

    specs: dict[tuple[str, str], dict[str, Any]] = {
        ("31-f3", "PLAN/F3"): {
            "origin_ft": [0.0, 0.0, -28.1],
            "u_axis": [1.0, 0.0, 0.0],
            "v_axis": [0.0, 1.0, 0.0],
            "section_cut": {"mode": "z", "pos_m": -8.2, "flip": False},
            "placement_note": "Level 1 Add-Alternate Stack Layout Plan F3 anchored on WP #3 @ Z = -28'-1\"",
        },
        ("29-f1", "PLAN/F1"): {
            "origin_ft": [0.0, 0.0, -13.6],
            "u_axis": [1.0, 0.0, 0.0],
            "v_axis": [0.0, 1.0, 0.0],
            "section_cut": {"mode": "z", "pos_m": -3.8, "flip": False},
            "placement_note": "Level 2 Three-Ring Radial Stack Layout Plan F1 anchored on WP #3 @ Z = -13'-7\"",
        },
        ("30-f2", "PLAN/F2"): {
            "origin_ft": [0.0, 0.0, 0.55],
            "u_axis": [1.0, 0.0, 0.0],
            "v_axis": [0.0, 1.0, 0.0],
            "section_cut": {"mode": "z", "pos_m": 1.1, "flip": False},
            "placement_note": "Level 3 20-Range Reading Room Stack Layout Plan F2 anchored on WP #3 @ Z = +0'-7\"",
        },
        ("02-a2", "PLAN/A2"): {
            "origin_ft": [0.0, 0.0, -29.0],
            "u_axis": [1.0, 0.0, 0.0],
            "v_axis": [0.0, 1.0, 0.0],
            "section_cut": None,
            "placement_note": "Site Plan (1/16\" = 1'-0\" datum) anchored on WP #3 (0, 0) at Z = -29'-0\"",
        },
        ("03-a3", "PLAN/A3"): {
            "origin_ft": [0.0, 0.0, -28.5],
            "u_axis": [1.0, 0.0, 0.0],
            "v_axis": [0.0, 1.0, 0.0],
            "section_cut": {"mode": "z", "pos_m": -8.2, "flip": False},
            "placement_note": "Level 1 Subterranean Stacks & Retaining Core (+100'-0\" datum) anchored on WP #3 (0, 0)",
        },
        ("04-a4", "PLAN/A4"): {
            "origin_ft": [0.0, 0.0, -14.0],
            "u_axis": [1.0, 0.0, 0.0],
            "v_axis": [0.0, 1.0, 0.0],
            "section_cut": {"mode": "z", "pos_m": -3.8, "flip": False},
            "placement_note": "Level 2 Mezzanine, Enclosed Carrels & Mechanical Plan (+114'-6\" datum) anchored on WP #3 (0, 0)",
        },
        ("05-a5", "PLAN/A5"): {
            "origin_ft": [0.0, 0.0, 0.15],
            "u_axis": [1.0, 0.0, 0.0],
            "v_axis": [0.0, 1.0, 0.0],
            "section_cut": {"mode": "z", "pos_m": 1.1, "flip": False},
            "placement_note": "Level 3 Master Plan (+128'-6\" datum) anchored on WP #3 (0, 0)",
        },
        ("06-a6", "PLAN/A6"): {
            "origin_ft": [0.0, 0.0, 0.25],
            "u_axis": [1.0, 0.0, 0.0],
            "v_axis": [0.0, 1.0, 0.0],
            "section_cut": {"mode": "z", "pos_m": 1.2, "flip": False},
            "placement_note": "Basic Plan Layout (Polycentric WPs & Radial Grid @ +128'-6\" datum) anchored on WP #3 (0, 0)",
        },
        ("06-a6", "1/A6"): {
            "origin_ft": [round(g.PT_A[0], 4), round(g.PT_A[1], 4), 3.5],
            "u_axis": [1.0, 0.0, 0.0],
            "v_axis": [0.0, 1.0, 0.0],
            "section_cut": {"mode": "z", "pos_m": 1.25, "flip": False},
            "placement_note": "West Jamb Brick & Concrete Detail 1/A6 (1-1/2\" = 1'-0\") @ West Prow WP #4",
        },
        ("06-a6", "2/A6"): {
            "origin_ft": [round(g.PT_E[0], 4), round(g.PT_E[1], 4), 3.5],
            "u_axis": [1.0, 0.0, 0.0],
            "v_axis": [0.0, 1.0, 0.0],
            "section_cut": {"mode": "z", "pos_m": 1.25, "flip": False},
            "placement_note": "East Jamb Brick & Concrete Detail 2/A6 (1-1/2\" = 1'-0\") @ East Prow WP #10",
        },
        ("06-a6", "3/A6"): {
            "origin_ft": [
                round(get_h_pier_polygons_ft(level=3)[2][5][0], 4),
                round(get_h_pier_polygons_ft(level=3)[2][5][1], 4),
                3.5,
            ],
            "u_axis": [1.0, 0.0, 0.0],
            "v_axis": [0.0, 1.0, 0.0],
            "section_cut": {"mode": "z", "pos_m": 1.25, "flip": False},
            "placement_note": "Obtuse Angle Jamb East of WP #9 Detail 3/A6 (1-1/2\" = 1'-0\") @ H-Pier D Right Flange",
        },
        ("07-a7", "PLAN/A7"): {
            "origin_ft": [0.0, 0.0, 16.6],
            "u_axis": [1.0, 0.0, 0.0],
            "v_axis": [0.0, 1.0, 0.0],
            "section_cut": None,
            "placement_note": "Architectural Roof Plan, Parapets, Skylight Monitor & 14 Conical Domes anchored on WP #3 (0, 0) @ Z = +16'-7\"",
        },
        ("33-s2", "PLAN/S2"): {
            "origin_ft": [0.0, 0.0, -28.8],
            "u_axis": [1.0, 0.0, 0.0],
            "v_axis": [0.0, 1.0, 0.0],
            "section_cut": {"mode": "z", "pos_m": -8.2, "flip": False},
            "placement_note": "Level 1 Foundation, Belled Caissons & Grade Beams Plan S2 anchored on WP #3 (0, 0) @ Z = -28'-10\"",
        },
        ("34-s3", "PLAN/S3"): {
            "origin_ft": [0.0, 0.0, -14.3],
            "u_axis": [1.0, 0.0, 0.0],
            "v_axis": [0.0, 1.0, 0.0],
            "section_cut": {"mode": "z", "pos_m": -3.8, "flip": False},
            "placement_note": "Level 2 Monolithic Concrete Girders & Radial T-Beams Plan S3 anchored on WP #3 (0, 0) @ Z = -14'-4\"",
        },
        ("35-s4", "PLAN/S4"): {
            "origin_ft": [0.0, 0.0, -0.3],
            "u_axis": [1.0, 0.0, 0.0],
            "v_axis": [0.0, 1.0, 0.0],
            "section_cut": {"mode": "z", "pos_m": 1.1, "flip": False},
            "placement_note": "Level 3 Structural Concrete Framing Plan S4 anchored on WP #3 (0, 0) @ Z = -0'-4\"",
        },
        ("36-s5", "PLAN/S5"): {
            "origin_ft": [0.0, 0.0, 15.28],
            "u_axis": [1.0, 0.0, 0.0],
            "v_axis": [0.0, 1.0, 0.0],
            "section_cut": None,
            "placement_note": "Roof Level ASTM A36 Steel Framing Plan S5 (24WF68, 16WF36 Saddles, 8WF17 Rafters) @ EL. +143'-9 3/8\"",
        },
        ("08-a8", "PLAN/A8"): {
            "origin_ft": [0.0, 0.0, -15.5],
            "u_axis": [1.0, 0.0, 0.0],
            "v_axis": [0.0, 1.0, 0.0],
            "section_cut": {"mode": "z", "pos_m": -4.72, "flip": False},
            "placement_note": "Level 1 Reflected Ceiling Plan (EL. +113'-0\") anchored on WP #3 (0, 0)",
        },
        ("09-a9", "PLAN/A9"): {
            "origin_ft": [0.0, 0.0, -2.5],
            "u_axis": [1.0, 0.0, 0.0],
            "v_axis": [0.0, 1.0, 0.0],
            "section_cut": {"mode": "z", "pos_m": -0.76, "flip": False},
            "placement_note": "Level 2 Reflected Ceiling Plan (EL. +126'-0\") anchored on WP #3 (0, 0)",
        },
        ("10-a10", "PLAN/A10"): {
            "origin_ft": [0.0, 0.0, 11.3333],
            "u_axis": [1.0, 0.0, 0.0],
            "v_axis": [0.0, 1.0, 0.0],
            "section_cut": {"mode": "z", "pos_m": 3.45, "flip": False},
            "placement_note": "Level 3 Reflected Ceiling Plan (EL. +139'-10\") anchored on WP #3 (0, 0)",
        },
        ("11-a11", "EAST/A11"): {
            "origin_ft": [98.0, 0.0, 0.0],
            "u_axis": [0.0, 1.0, 0.0],
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": None,
            "placement_note": "East Exterior Elevation anchored outside WP #10 prow @ X = +98'-0\"",
        },
        ("11-a11", "WEST/A11"): {
            "origin_ft": [-132.0, 0.0, 0.0],
            "u_axis": [0.0, -1.0, 0.0],
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": None,
            "placement_note": "West Exterior Elevation anchored outside West Wing wall @ X = -132'-0\"",
        },
        ("12-a12", "SOUTH/A12"): {
            "origin_ft": [0.0, -69.5, 0.0],
            "u_axis": [1.0, 0.0, 0.0],
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": None,
            "placement_note": "South Entry Plaza Elevation anchored in front of Entry Canopy @ Y = -69'-6\"",
        },
        ("12-a12", "NORTH/A12"): {
            "origin_ft": [0.0, 92.5, 0.0],
            "u_axis": [-1.0, 0.0, 0.0],
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": None,
            "placement_note": "North Panoramic Exterior Elevation anchored outside WP #6/#8 face @ Y = +92'-6\"",
        },
        ("13-a13", "SEC_AA/A13"): {
            "origin_ft": [-11.1877, 0.0, 0.0],
            "u_axis": [0.0, 1.0, 0.0],
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": {"mode": "x", "pos_m": -3.41, "flip": False},
            "placement_note": "Longitudinal Section A-A cut at X = -3.41 m looking East across Reading Well",
        },
        ("13-a13", "SEC_BB/A13"): {
            "origin_ft": [0.0, -26.4108, 0.0],
            "u_axis": [-1.0, 0.0, 0.0],
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": {"mode": "y", "pos_m": -8.05, "flip": False},
            "placement_note": "Transverse Section B-B cut at Y = -8.05 m across Auditorium, Lobby & West Wing",
        },
        ("18-a18", "4/A18"): {
            "origin_ft": _radial_pt(g.WP3A, g.R_SCOOP_INNER, g.RAY_C_DEG, g.Z_FAN_CEIL_FT),
            "u_axis": _radial_u(g.RAY_C_DEG),
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": {"mode": "radial", "radialDeg": round(g.RAY_C_DEG, 2), "flip": False},
            "placement_note": "North Daylight Scoop Architectural Section on Ray C (99.37°) from R=28'-10\" @ EL. +139'-10\"",
        },
        ("48-s17", "D/S17"): {
            "origin_ft": _radial_pt(g.WP3A, g.R_SCOOP_INNER, g.RAY_D_DEG, g.Z_FAN_CEIL_FT),
            "u_axis": _radial_u(g.RAY_D_DEG),
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": {"mode": "radial", "radialDeg": round(g.RAY_D_DEG, 2), "flip": False},
            "placement_note": "Main Skylight Steel Truss Detail D/S17 placed on Ray D (64.54°) from WP #3A R=28'-10\"",
        },
        ("48-s17", "A/S17"): {
            "origin_ft": _radial_pt(g.WP3A, g.R_SCOOP_OUTER, g.RAY_C_DEG, g.Z_HEADER_BEAM_BOT_FT),
            "u_axis": _radial_u(g.RAY_C_DEG),
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": {"mode": "radial", "radialDeg": round(g.RAY_C_DEG, 2), "flip": False},
            "placement_note": "18WF50 Radial Header Beam to 21WF Skylight Ring @ R=41'-2\" on Ray C",
        },
        ("48-s17", "B/S17"): {
            "origin_ft": _radial_pt(g.WP3A, g.R_WELL_COL_RING, g.RAY_C_DEG, g.Z_HEADER_BEAM_BOT_FT),
            "u_axis": _radial_u(g.RAY_C_DEG),
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": {"mode": "radial", "radialDeg": round(g.RAY_C_DEG, 2), "flip": False},
            "placement_note": "Header Beam Bearing Seat on Concrete Well Column @ R=32'-0\" on Ray C",
        },
        ("48-s17", "F/S17"): {
            "origin_ft": _radial_pt(g.WP3A, g.R_SCOOP_OUTER, g.RAY_B_DEG, g.Z_HEADER_BEAM_TOP_FT),
            "u_axis": _radial_u(g.RAY_B_DEG),
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": {"mode": "radial", "radialDeg": round(g.RAY_B_DEG, 2), "flip": False},
            "placement_note": "24WF68 Inner Polygonal Ring Splice Connection @ R=41'-2\" on Ray B",
        },
        ("48-s17", "G/S17"): {
            "origin_ft": _radial_pt(g.WP3, 76.0, g.RAY_C_DEG, g.Z_HEADER_BEAM_TOP_FT),
            "u_axis": _radial_u(g.RAY_C_DEG),
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": {"mode": "radial", "radialDeg": round(g.RAY_C_DEG, 2), "flip": False},
            "placement_note": "8WF17 North Eave +10\" Step-Up to 21WF96 Perimeter Edge Beam on Ray C",
        },
        ("49-s18", "A1/S18"): {
            "origin_ft": [x_can_sw, y_can_s, 0.5],
            "u_axis": [1.0, 0.0, 0.0],
            "v_axis": [0.0, 1.0, 0.0],
            "section_cut": {"mode": "z", "pos_m": 1.6, "flip": False},
            "placement_note": "South Entry Canopy Grade Beams 1-3 Foundation Plan below Marquee",
        },
        ("49-s18", "B1/S18"): {
            "origin_ft": [x_can_sw, y_can_s, round(g.Z_CANOPY_FT + 0.15, 4)],
            "u_axis": [1.0, 0.0, 0.0],
            "v_axis": [0.0, 1.0, 0.0],
            "section_cut": None,
            "placement_note": "South Entry Canopy 17'-0\" x 16'-6\" 2x2 Pipe Column Steel Framing Plan @ Z=+10'-10\"",
        },
        ("49-s18", "A2/S18"): {
            "origin_ft": [x_can_sw, y_can_s, round(g.Z_LOBBY_FT, 4)],
            "u_axis": [1.0, 0.0, 0.0],
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": None,
            "placement_note": "South Entry Canopy Grade Beam 1 Elevation along South Column Line",
        },
        ("49-s18", "A5/S18"): {
            "origin_ft": [x_can_sw, y_can_s, round(g.Z_CANOPY_FT, 4)],
            "u_axis": [0.0, 1.0, 0.0],
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": None,
            "placement_note": "SW Entry Canopy 5\"Ø Pipe Column Top Cap & Twin 8C18.75 Girder Seat",
        },
        ("49-s18", "A8/S18"): {
            "origin_ft": [x_can_sw, y_can_s, round(g.Z_LOBBY_FT, 4)],
            "u_axis": [0.0, 1.0, 0.0],
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": None,
            "placement_note": "SW Entry Canopy 5\"Ø Pipe Column Base Plate on Concrete Grade Beam",
        },
        ("21-a21", "1/A21"): {
            "origin_ft": _radial_pt(g.WP3, 88.5, g.RAY_C_DEG, g.Z_FAN_CEIL_FT),
            "u_axis": _radial_u(g.RAY_C_DEG, inward=True),
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": {"mode": "radial", "radialDeg": round(g.RAY_C_DEG, 2), "flip": False},
            "placement_note": "North Clerestory Window Head Detail 1/A21 @ Level 3 Fan Eave on Ray C",
        },
        ("21-a21", "4/A21"): {
            "origin_ft": _radial_pt(g.WP3, 88.5, g.RAY_C_DEG, 3.5),
            "u_axis": _radial_u(g.RAY_C_DEG, inward=True),
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": {"mode": "radial", "radialDeg": round(g.RAY_C_DEG, 2), "flip": False},
            "placement_note": "North Clerestory Window Sill & Brick Curb 4/A21 @ Level 3 on Ray C",
        },
        ("21-a21", "5/A21"): {
            "origin_ft": _radial_pt(g.WP3, 88.5, g.RAY_C_DEG, 8.5),
            "u_axis": _radial_u(g.RAY_C_DEG, inward=True),
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": {"mode": "radial", "radialDeg": round(g.RAY_C_DEG, 2), "flip": False},
            "placement_note": "North Wall / Carrel Lintel Window Head 5/A21 on Ray C",
        },
        ("21-a21", "15/A21"): {
            "origin_ft": [-6.0, round(y_g2, 4), round(g.Z_SOUTH_CEIL_FT, 4)],
            "u_axis": [0.0, 1.0, 0.0],
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": {"mode": "x", "pos_m": round(-6.0 * 0.3048, 3), "flip": False},
            "placement_note": "South Lobby Window Head Detail 15/A21 at Grid 2 Curtain Wall",
        },
        ("21-a21", "20/A21"): {
            "origin_ft": [-6.0, round(y_g2, 4), round(g.Z_LOBBY_FT + 1.5, 4)],
            "u_axis": [0.0, 1.0, 0.0],
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": {"mode": "x", "pos_m": round(-6.0 * 0.3048, 3), "flip": False},
            "placement_note": "South Lobby Sill Curb & Sawtooth Brick Detail 20/A21 at Grid 2",
        },
        ("21-a21", "27/A21"): {
            "origin_ft": [-3.0, round(y_g2, 4), round(g.Z_SOUTH_CEIL_FT, 4)],
            "u_axis": [0.0, 1.0, 0.0],
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": None,
            "placement_note": "Full-Scale Lobby Aluminum Head Extrusion 27/A21 at Grid 2 South Wall",
        },
    }

    # All 20 Horizontal Plan Cuts on Sheet 45-s14 (A1-E4/S14 across Roof, L3, L2, L1)
    ft_to_m = 0.3048
    s14_rows = [
        ("1", "Section @ Roof", 16.2, None),
        ("2", "Sect. Betw. Roof & Level 3", 5.0, {"mode": "z", "pos_m": 1.65, "flip": False}),
        ("3", "Sect. Betw. Level 3 & Level 2", -8.0, {"mode": "z", "pos_m": -2.30, "flip": False}),
        ("4", "Sect. Betw. Level 2 & Level 1", -22.0, {"mode": "z", "pos_m": -6.55, "flip": False}),
    ]
    s14_cols = [
        ("A", "Corner Wall @ WP #4", g.WP4, g.RAY_A_DEG),
        ("B", "H-Column @ WP #5", g.WP5, g.RAY_B_DEG),
        ("C", "H-Column @ WP #6/#7", g.WP6, g.RAY_C_DEG),
        ("D", "H-Column @ WP #8/#9", g.WP8, g.RAY_D_DEG),
        ("E", "Corner Wall @ WP #10", g.WP10, g.RAY_E_DEG),
    ]
    for col, col_title, wp_ft, ray_deg in s14_cols:
        rad = math.radians(ray_deg)
        cam_off = [round(math.cos(rad) * 5.8, 3), round(math.sin(rad) * 5.8, 3), 4.4]
        for rnum, rtitle, z_ft, sec_cut in s14_rows:
            tgt_m = [
                round((wp_ft[0] - 2.5 * math.cos(rad)) * ft_to_m, 4),
                round((wp_ft[1] - 2.5 * math.sin(rad)) * ft_to_m, 4),
                round(z_ft * ft_to_m, 4),
            ]
            specs[("45-s14", f"{col}{rnum}/S14")] = {
                "origin_ft": [round(wp_ft[0], 4), round(wp_ft[1], 4), round(z_ft, 4)],
                "u_axis": [1.0, 0.0, 0.0],
                "v_axis": [0.0, 1.0, 0.0],
                "camera": {"target": tgt_m, "eye_offset_m": cam_off},
                "section_cut": sec_cut,
                "placement_note": f"{col_title} ({rtitle}) placed on {col}{rnum}/S14 at Z = {z_ft:+.1f}'",
            }

    # Vertical Spine Elevation & Section F/S14 anchored plumb along Ray C at H-Column C outer web face
    w_out_c = polar_pt(g.WP7, -ft(3, 8.5), g.RAY_C_DEG)
    ray_c_rad = math.radians(g.RAY_C_DEG)
    specs[("45-s14", "F/S14")] = {
        "origin_ft": [round(w_out_c[0], 4), round(w_out_c[1], 4), 0.0],
        "u_axis": _radial_u(g.RAY_C_DEG, inward=True),
        "v_axis": [0.0, 0.0, 1.0],
        "camera": {
            "target": [round(w_out_c[0] * ft_to_m, 4), round(w_out_c[1] * ft_to_m, 4), -2.5],
            "eye_offset_m": [round(math.sin(ray_c_rad) * 14.0, 3), round(-math.cos(ray_c_rad) * 14.0, 3), 2.0],
        },
        "section_cut": {"mode": "radial", "radialDeg": round(g.RAY_C_DEG, 2), "flip": False},
        "placement_note": "H-Column Typical Vertical Section F/S14 on Ray C (99.37°) from Footing (-44') to 24WF68 Roof Pocket (+16.6')",
    }
    # Wave 3: 07-a7 Roof Details, 17-a17 & 18-a18 Wall Sections, 47-s16 / 48-s17 / 49-s18 Remaining Details
    mid_bc_deg = 0.5 * (g.RAY_B_DEG + g.RAY_C_DEG)
    bays = get_faceted_curtain_bays_ft()
    bc_mid_ft = (0.5 * (bays[1][0][0] + bays[1][1][0]), 0.5 * (bays[1][0][1] + bays[1][1][1]))
    canopy_col_sw = (x_can_sw + 0.8, y_can_s + 0.8)

    wave3_specs: dict[tuple[str, str], dict[str, Any]] = {
        # 17-a17 Split Wall Sections (each segment anchored to its true architectural Z elevation)
        ("17-a17", "1A/A17"): {
            "origin_ft": [round(bc_mid_ft[0], 4), round(bc_mid_ft[1], 4), round(g.Z_FAN_CEIL_FT, 4)],
            "u_axis": _radial_u(mid_bc_deg, inward=False),
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": {"mode": "radial", "radialDeg": round(mid_bc_deg, 2), "flip": False},
            "placement_note": "North Wall Roof Eave, 24WF68 & L3 Clerestory 1A/A17 @ EL. +139'-10\" (Z=+11.33')",
        },
        ("17-a17", "1B/A17"): {
            "origin_ft": [round(bc_mid_ft[0], 4), round(bc_mid_ft[1], 4), 0.0],
            "u_axis": _radial_u(mid_bc_deg, inward=False),
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": {"mode": "radial", "radialDeg": round(mid_bc_deg, 2), "flip": False},
            "placement_note": "North Wall Continuous Level 3 & Level 2 Story 1B/A17 @ EL. +128'-6\" (Z=0.0')",
        },
        ("17-a17", "1C/A17"): {
            "origin_ft": _radial_pt(bc_mid_ft, -4.69, mid_bc_deg, -21.0),
            "u_axis": _radial_u(mid_bc_deg, inward=False),
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": {"mode": "radial", "radialDeg": round(mid_bc_deg, 2), "flip": False},
            "placement_note": "North Wall L1 Clerestory Window Sill 1C/A17 @ EL. +107'-6\" (Z=-21.0', L1 step-back -4.69')",
        },
        ("17-a17", "1D/A17"): {
            "origin_ft": _radial_pt(bc_mid_ft, -4.69, mid_bc_deg, round(g.Z_L1_FT, 4)),
            "u_axis": _radial_u(mid_bc_deg, inward=False),
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": {"mode": "radial", "radialDeg": round(mid_bc_deg, 2), "flip": False},
            "placement_note": "North Wall Level 1 Floor Slab & Grade Wall 1D/A17 @ EL. +100'-0\" (Z=-28.5', L1 step-back -4.69')",
        },
        ("17-a17", "2A/A17"): {
            "origin_ft": [round(g.X_LOUNGE_E, 4), 12.0, 0.0],
            "u_axis": [1.0, 0.0, 0.0],
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": {"mode": "y", "pos_m": round(12.0 * 0.3048, 3), "flip": False},
            "placement_note": "East Wall Roof->L3->L2 Continuous 2A/A17 @ EL. +128'-6\" (Z=0.0')",
        },
        ("17-a17", "2B/A17"): {
            "origin_ft": [round(g.X_LOUNGE_E, 4), 12.0, -19.0],
            "u_axis": [1.0, 0.0, 0.0],
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": {"mode": "y", "pos_m": round(12.0 * 0.3048, 3), "flip": False},
            "placement_note": "East Wall Spread Footing 2B/A17 @ T.O. FTG (Z=-19.0')",
        },
        ("17-a17", "3A/A17"): {
            "origin_ft": [-108.0, 0.0, round(g.Z_LOBBY_FT, 4)],
            "u_axis": [0.0, 1.0, 0.0],
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": {"mode": "x", "pos_m": round(-108.0 * 0.3048, 3), "flip": False},
            "placement_note": "West Wing Wall Roof->Lobby->L2 Continuous 3A/A17 @ EL. +129'-10\" (Z=+1.33')",
        },
        ("17-a17", "3B/A17"): {
            "origin_ft": [-108.0, 0.0, -19.0],
            "u_axis": [0.0, 1.0, 0.0],
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": {"mode": "x", "pos_m": round(-108.0 * 0.3048, 3), "flip": False},
            "placement_note": "West Wing Wall Spread Footing 3B/A17 @ T.O. FTG (Z=-19.0')",
        },
        ("17-a17", "4A/A17"): {
            "origin_ft": [-72.0, round(y_g2, 4), round(g.Z_LOBBY_FT, 4)],
            "u_axis": [0.0, 1.0, 0.0],
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": {"mode": "x", "pos_m": round(-72.0 * 0.3048, 3), "flip": False},
            "placement_note": "South Office Wall Roof->Lobby Continuous 4A/A17 @ EL. +129'-10\" (Z=+1.33')",
        },
        ("17-a17", "4B/A17"): {
            "origin_ft": [-72.0, round(y_g2, 4), -3.5],
            "u_axis": [0.0, 1.0, 0.0],
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": {"mode": "x", "pos_m": round(-72.0 * 0.3048, 3), "flip": False},
            "placement_note": "South Office Wall Footing 4B/A17 @ T.O. FTG (Z=-3.5')",
        },
        ("17-a17", "5A/A17"): {
            "origin_ft": [42.0, round(g.GRID_Y["1"], 4), 17.3333],
            "u_axis": [0.0, 1.0, 0.0],
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": {"mode": "x", "pos_m": round(42.0 * 0.3048, 3), "flip": False},
            "placement_note": "Rare Book / Meeting Room High Clerestory & Roof 5A/A17 @ EL. +145'-10\" (Z=+17.33')",
        },
        ("17-a17", "5B/A17"): {
            "origin_ft": [42.0, round(g.GRID_Y["1"], 4), round(g.Z_LOBBY_FT, 4)],
            "u_axis": [0.0, 1.0, 0.0],
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": {"mode": "x", "pos_m": round(42.0 * 0.3048, 3), "flip": False},
            "placement_note": "Rare Book / Meeting Room Lobby Floor Slab 5B/A17 @ EL. +129'-10\" (Z=+1.33')",
        },
        ("17-a17", "PILASTER/A17"): {
            "origin_ft": [round(g.PT_A[0], 4), round(g.PT_A[1], 4), 4.5],
            "u_axis": [1.0, 0.0, 0.0],
            "v_axis": [0.0, 1.0, 0.0],
            "section_cut": None,
            "placement_note": "Flared Brick & Concrete Exterior Pilaster Plan Detail @ West Prow",
        },
        # 18-a18 South Wall & Skylight Sections (1..3 anchored to Lobby EL. +129'-10"; 5A/5B spread across skylight opening)
        ("18-a18", "3/A18"): {
            "origin_ft": [-10.0, round(y_g2, 4), round(g.Z_LOBBY_FT, 4)],
            "u_axis": [0.0, 1.0, 0.0],
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": {"mode": "x", "pos_m": round(-10.0 * 0.3048, 3), "flip": False},
            "placement_note": "South Wall @ Lobby Section 3/A18 along Grid 2 @ EL. +129'-10\"",
        },
        ("18-a18", "2/A18"): {
            "origin_ft": [-3.0, round(y_g2, 4), round(g.Z_LOBBY_FT, 4)],
            "u_axis": [0.0, 1.0, 0.0],
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": {"mode": "x", "pos_m": round(-3.0 * 0.3048, 3), "flip": False},
            "placement_note": "South Wall @ Entrance Vestibule Section 2/A18 along Grid 2 @ EL. +129'-10\"",
        },
        ("18-a18", "1/A18"): {
            "origin_ft": [-42.0, round(y_g2, 4), round(g.Z_LOBBY_FT, 4)],
            "u_axis": [0.0, 1.0, 0.0],
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": {"mode": "x", "pos_m": round(-42.0 * 0.3048, 3), "flip": False},
            "placement_note": "South Wall @ Corridor & Conical Skylight 1/A18 along Grid 2 @ EL. +129'-10\"",
        },
        ("18-a18", "5A/A18"): {
            "origin_ft": _radial_pt(g.WP3A, g.R_SCOOP_OUTER, g.RAY_B_DEG, g.Z_FAN_CEIL_FT),
            "u_axis": _radial_u(g.RAY_B_DEG),
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": {"mode": "radial", "radialDeg": round(g.RAY_B_DEG, 2), "flip": False},
            "placement_note": "Skylight Well Outer Cheek Wall & Curb 5A/A18 @ R=41'-2\" on Ray B",
        },
        ("18-a18", "5B/A18"): {
            "origin_ft": _radial_pt(g.WP3A, g.R_SCOOP_INNER, g.RAY_B_DEG, g.Z_FAN_CEIL_FT),
            "u_axis": _radial_u(g.RAY_B_DEG),
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": {"mode": "radial", "radialDeg": round(g.RAY_B_DEG, 2), "flip": False},
            "placement_note": "Skylight Inner 24WF68 Header & Column 5B/A18 @ R=28'-10\" on Ray B",
        },
        ("18-a18", "5C/A18"): {
            "origin_ft": _radial_pt(g.WP3A, g.R_SCOOP_INNER, g.RAY_B_DEG, g.Z_HEADER_BEAM_BOT_FT + 1.0),
            "u_axis": _radial_u(g.RAY_B_DEG),
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": None,
            "placement_note": "Enlarged 24WF68 Plaster Encasement Detail 5C/A18 @ Header Beam",
        },
        ("18-a18", "6/A18"): {
            "origin_ft": [round(g.PT_E[0], 4), round(g.PT_E[1], 4), 16.0],
            "u_axis": _radial_u(g.RAY_E_DEG, inward=True),
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": None,
            "placement_note": "16 oz Standing-Seam Copper Fascia Detail 6/A18 @ WP #10 Roof Eave",
        },
        ("18-a18", "7/A18"): {
            "origin_ft": [round(g.PT_E[0], 4), round(g.PT_E[1], 4), 17.5],
            "u_axis": [1.0, 0.0, 0.0],
            "v_axis": [0.0, 1.0, 0.0],
            "section_cut": None,
            "placement_note": "Copper Fascia Corner Plan Detail 7/A18 @ WP #10",
        },
        # 07-a7 Roof, Skylight & Parapet Details (anchored to printed lollipop cut locations)
        ("07-a7", "8/A7"): {
            "origin_ft": _radial_pt(g.WP3A, g.R_SCOOP_OUTER, 80.0, 17.2),
            "u_axis": _radial_u(80.0),
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": None,
            "placement_note": "Daylight Scoop Skylight Sill Curb Detail 8/A7 (central scoop lollipop)",
        },
        ("07-a7", "9/A7"): {
            "origin_ft": _radial_pt(g.WP3A, 34.5, 80.0, 20.2),
            "u_axis": _radial_u(80.0),
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": None,
            "placement_note": "Daylight Scoop Skylight Head & Ridge Frame 9/A7 (central scoop lollipop)",
        },
        ("07-a7", "10/A7"): {
            "origin_ft": _radial_pt(g.WP3A, 37.8, 80.0, 19.0),
            "u_axis": [1.0, 0.0, 0.0],
            "v_axis": [0.0, 1.0, 0.0],
            "section_cut": None,
            "placement_note": "Skylight Vertical Steel Tube Mullion Plan 10/A7 (central scoop lollipop)",
        },
        ("07-a7", "11/A7"): {
            "origin_ft": [round(g.CONICAL_SKYLIGHTS[0][0], 4), round(g.CONICAL_SKYLIGHTS[0][1], 4), 16.0],
            "u_axis": [1.0, 0.0, 0.0],
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": None,
            "placement_note": "Conical Acrylic Dome Skylight Curb & T-Beam 11/A7 (lollipop @ west conical skylight)",
        },
        ("07-a7", "12/A7"): {
            "origin_ft": [round(g.WP5[0], 4), round(g.WP5[1], 4), 17.5],
            "u_axis": [0.0, 1.0, 0.0],
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": None,
            "placement_note": "Roof Overflow Scupper & Parapet Curb 12/A7 (lollipop @ WP #5)",
        },
        ("07-a7", "1/A7"): {
            "origin_ft": [round(bc_mid_ft[0], 4), round(bc_mid_ft[1], 4), 17.2],
            "u_axis": _radial_u(mid_bc_deg),
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": None,
            "placement_note": "North Sloped Roof Parapet Wall Section 1/A7 & 1A WF I-Beam (Bay 2 lollipop)",
        },
        ("07-a7", "2/A7"): {
            "origin_ft": [-40.0, round(g.GRID_Y["2"], 4), 14.5],
            "u_axis": [0.0, 1.0, 0.0],
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": None,
            "placement_note": "South Wing Brick Parapet & Detail 3 Hero WF I-Beam 2/A7 (south parapet lollipop)",
        },
        ("07-a7", "13/A7"): {
            "origin_ft": [-25.8, 69.2, 17.4],
            "u_axis": _radial_u(mid_bc_deg),
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": None,
            "placement_note": "Bay 2 Boardwalk & Window Washer Safety Anchor 13/A7 (lollipop)",
        },
        ("07-a7", "14/A7"): {
            "origin_ft": [25.7, 81.9, 17.2],
            "u_axis": [0.0, 1.0, 0.0],
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": None,
            "placement_note": "Bay 3 Roof Boardwalk Section 14/A7 (lollipop)",
        },
        ("07-a7", "COPPER_EAVE/A7"): {
            "origin_ft": [-28.8, 15.5, 17.0],
            "u_axis": [1.0, 0.0, 0.0],
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": None,
            "placement_note": "Standing-Seam Sloped Copper Eave Section D-D (west scoop cheek lollipop)",
        },
        # 47-s16, 48-s17, 49-s18 Remaining Steel & Canopy Details
        ("47-s16", "ROOF_DECK_A/S16"): {
            "origin_ft": _radial_pt(g.WP3, 62.0, g.RAY_C_DEG, 15.28),
            "u_axis": _radial_u(g.RAY_C_DEG),
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": None,
            "placement_note": "1-1/2\" Steel Roof Deck & Plug Weld Details A/S16 @ Roof Level",
        },
        ("47-s16", "B_B1_C/S16"): {
            "origin_ft": [round(g.WP5[0], 4), round(g.WP5[1], 4), 15.28],
            "u_axis": _radial_u(g.RAY_B_DEG),
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": None,
            "placement_note": "24WF68 Girder Bearing Pocket on Concrete H-Column B_B1_C/S16 @ WP #5",
        },
        ("47-s16", "D_S16/S16"): {
            "origin_ft": [round(g.PAIRED_COLS_FT["Pair_C_L"][0], 4), round(g.PAIRED_COLS_FT["Pair_C_L"][1], 4), 15.28],
            "u_axis": _radial_u(g.RAY_C_DEG),
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": None,
            "placement_note": "24WF68 Radial Girder to 16WF36 Twin-Column Transfer Saddle D/S16",
        },
        ("48-s17", "C/S17"): {
            "origin_ft": _radial_pt(g.WP3A, g.R_SCOOP_OUTER, g.RAY_E_DEG, g.Z_HEADER_BEAM_BOT_FT),
            "u_axis": _radial_u(g.RAY_E_DEG),
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": None,
            "placement_note": "Header Beam to Concrete Wall Pocket Detail C/S17",
        },
        ("48-s17", "E_E1/S17"): {
            "origin_ft": _radial_pt(g.WP3A, 48.0, g.RAY_C_DEG, 15.28),
            "u_axis": _radial_u(g.RAY_C_DEG),
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": None,
            "placement_note": "Skewed Beam-to-WF Side Shear Connection E_E1/S17",
        },
        ("49-s18", "B2/S18"): {
            "origin_ft": [x_can_sw, y_can_s + 16.5, round(g.Z_LOBBY_FT, 4)],
            "u_axis": [1.0, 0.0, 0.0],
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": None,
            "placement_note": "South Entry Canopy Grade Beam 2 Elevation B2/S18",
        },
        ("49-s18", "A6/S18"): {
            "origin_ft": [round(canopy_col_sw[0], 4), round(canopy_col_sw[1] + 8.0, 4), round(g.Z_CANOPY_FT, 4)],
            "u_axis": [0.0, 1.0, 0.0],
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": None,
            "placement_note": "8C8.5 Joist to Twin 8C18.75 Girder Connection A6/S18",
        },
        ("49-s18", "A7/S18"): {
            "origin_ft": [x_can_sw, y_can_s, round(g.Z_CANOPY_FT, 4)],
            "u_axis": [1.0, 0.0, 0.0],
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": None,
            "placement_note": "8C8.5 Joist to 10C15.3 Perimeter Fascia Channel A7/S18",
        },
        ("49-s18", "A9/S18"): {
            "origin_ft": [x_can_sw + 17.0, y_can_s, round(g.Z_CANOPY_FT + 0.1, 4)],
            "u_axis": [1.0, 0.0, 0.0],
            "v_axis": [0.0, 1.0, 0.0],
            "section_cut": None,
            "placement_note": "Canopy SE Fascia Corner Miter Plan A9/S18 (10C15.3)",
        },
        # Wave 4: Control Counter (27-a26), Stairs & Elevator (22-a22, 23-a23), Canopy (28-a27), Foundations (37-s6), & Remaining 21-a21 Windows
        ("27-a26", "PLAN/A26"): {
            "origin_ft": [0.0, 1.0, 0.65],
            "u_axis": [1.0, 0.0, 0.0],
            "v_axis": [0.0, 1.0, 0.0],
            "section_cut": {"mode": "z", "pos_m": 1.25, "flip": False},
            "placement_note": "Control Counter Keyhole Plan (1/2\" = 1'-0\") placed at WP #3A Desk Zone",
        },
        ("27-a26", "8_9_10/A26"): {
            "origin_ft": [0.0, 2.0, 0.0],
            "u_axis": [1.0, 0.0, 0.0],
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": None,
            "placement_note": "Control Counter Oak Batten Elevation & Section 8_9_10/A26",
        },
        ("22-a22", "STAIR1_SECT/A22"): {
            "origin_ft": [-38.0, 15.0, 0.0],
            "u_axis": _radial_u(159.5, inward=False),
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": None,
            "placement_note": "Stair No. 1 West Reading Well Switchback Section L1-L3",
        },
        ("22-a22", "STAIR2_SECT/A22"): {
            "origin_ft": [35.0, 35.0, 0.0],
            "u_axis": _radial_u(43.0, inward=False),
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": None,
            "placement_note": "Stair No. 2 East Reading Well Switchback Section L1-L3",
        },
        ("22-a22", "3/A22"): {
            "origin_ft": [-35.0, 14.0, 1.5],
            "u_axis": _radial_u(159.5, inward=False),
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": None,
            "placement_note": "Stair Cheek Typical Counter Trim Detail 3/A22",
        },
        ("23-a23", "STAIR4/A23"): {
            "origin_ft": [-70.8, -12.0, 0.0],
            "u_axis": [0.0, 1.0, 0.0],
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": None,
            "placement_note": "Stair No. 4 Service Core Concrete Stair Section L1-Roof",
        },
        ("23-a23", "ELEVATOR/A23"): {
            "origin_ft": [-84.0, -3.8, -14.0],
            "u_axis": [1.0, 0.0, 0.0],
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": None,
            "placement_note": "Elevator Hoistway Pit & Multi-Level Shaft Section",
        },
        ("28-a27", "CANOPY_RCP/A27"): {
            "origin_ft": [x_can_sw, y_can_s, round(g.Z_CANOPY_FT - 0.15, 4)],
            "u_axis": [1.0, 0.0, 0.0],
            "v_axis": [0.0, 1.0, 0.0],
            "section_cut": None,
            "placement_note": "South Entry Canopy Sinuous Wood-Slat Reflected Ceiling Plan @ Z=+10'-8\"",
        },
        ("28-a27", "CANOPY_SILL_COL/A27"): {
            "origin_ft": [-9.0, round(y_g2, 4), round(g.Z_CANOPY_FT, 4)],
            "u_axis": [0.0, -1.0, 0.0],
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": None,
            "placement_note": "Canopy South Wall Junction & Drain Fascia Section 4/5/A27",
        },
        ("28-a27", "PERGOLA_POST/A27"): {
            "origin_ft": [round(canopy_col_sw[0], 4), round(canopy_col_sw[1], 4), 5.5],
            "u_axis": [1.0, 0.0, 0.0],
            "v_axis": [0.0, 1.0, 0.0],
            "section_cut": None,
            "placement_note": "Cruciform Timber-Clad 5\" Pipe Column Plan Detail @ SW Canopy Post",
        },
        ("37-s6", "C/S6"): {
            "origin_ft": [0.0, 84.0, -28.8],
            "u_axis": [1.0, 0.0, 0.0],
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": None,
            "placement_note": "Typical Belled Drilled Caisson Detail C/S6 @ North Perimeter Line",
        },
        ("37-s6", "E/S6"): {
            "origin_ft": [-84.0, -3.8, -28.5],
            "u_axis": [1.0, 0.0, 0.0],
            "v_axis": [0.0, 1.0, 0.0],
            "section_cut": None,
            "placement_note": "Elevator Pit Plan & Waterproof Sump E/S6 @ Hoistway Base",
        },
        ("37-s6", "RET_WALL/S6"): {
            "origin_ft": [12.0, 83.0, round(g.Z_L2_FT, 4)],
            "u_axis": [0.0, 1.0, 0.0],
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": None,
            "placement_note": "Cantilever Retaining Wall Section @ North L2->L3 (EL. +114'-6\" -> +128'-6\")",
        },
        # Additional 21-a21 Window Details across North, East, South, and West Facades
        ("21-a21", "2/A21"): {"origin_ft": _radial_pt(g.WP3, 88.5, g.RAY_B_DEG, 11.0), "u_axis": _radial_u(g.RAY_B_DEG, inward=True), "v_axis": [0.0, 0.0, 1.0], "section_cut": None, "placement_note": "North L3 Window Jamb Detail 2/A21 on Ray B"},
        ("21-a21", "3/A21"): {"origin_ft": _radial_pt(g.WP3, 88.5, g.RAY_D_DEG, 11.0), "u_axis": _radial_u(g.RAY_D_DEG, inward=True), "v_axis": [0.0, 0.0, 1.0], "section_cut": None, "placement_note": "Reading Room Vertical Mullion 3/A21 on Ray D"},
        ("21-a21", "6/A21"): {"origin_ft": _radial_pt(g.WP3, 88.5, g.RAY_B_DEG, -6.5), "u_axis": _radial_u(g.RAY_B_DEG, inward=True), "v_axis": [0.0, 0.0, 1.0], "section_cut": None, "placement_note": "L2 Carrel & Clerestory Jamb 6/A21 on Ray B"},
        ("21-a21", "8/A21"): {"origin_ft": _radial_pt(g.WP3, 88.5, g.RAY_D_DEG, -10.0), "u_axis": _radial_u(g.RAY_D_DEG, inward=True), "v_axis": [0.0, 0.0, 1.0], "section_cut": None, "placement_note": "Reading Room Sill Detail 8/A21 at Level 2"},
        ("21-a21", "9/A21"): {"origin_ft": _radial_pt(g.WP3, 84.0, g.RAY_C_DEG, -17.0), "u_axis": _radial_u(g.RAY_C_DEG, inward=True), "v_axis": [0.0, 0.0, 1.0], "section_cut": None, "placement_note": "North L1 Clerestory Head 9/A21 on Ray C"},
        ("21-a21", "10/A21"): {"origin_ft": _radial_pt(g.WP3, 84.0, g.RAY_B_DEG, -19.0), "u_axis": _radial_u(g.RAY_B_DEG, inward=True), "v_axis": [0.0, 0.0, 1.0], "section_cut": None, "placement_note": "North L1 Column Jamb 10/A21 on Ray B"},
        ("21-a21", "11/A21"): {"origin_ft": _radial_pt(g.WP3, 84.0, g.RAY_D_DEG, -20.5), "u_axis": _radial_u(g.RAY_D_DEG, inward=True), "v_axis": [0.0, 0.0, 1.0], "section_cut": None, "placement_note": "North L1 Clerestory Sill 11/A21 on Ray D"},
        ("21-a21", "12/A21"): {"origin_ft": [round(g.X_LOUNGE_E, 4), 18.0, 11.5], "u_axis": [1.0, 0.0, 0.0], "v_axis": [0.0, 0.0, 1.0], "section_cut": None, "placement_note": "Periodical Lounge East Window Head 12/A21"},
        ("21-a21", "13/A21"): {"origin_ft": [round(g.X_LOUNGE_E, 4), 24.0, 6.0], "u_axis": [1.0, 0.0, 0.0], "v_axis": [0.0, 0.0, 1.0], "section_cut": None, "placement_note": "Periodical Lounge East Column Mullion 13/A21"},
        ("21-a21", "16/A21"): {"origin_ft": [-14.0, round(y_g2, 4), 6.0], "u_axis": [0.0, 1.0, 0.0], "v_axis": [0.0, 0.0, 1.0], "section_cut": None, "placement_note": "South Lobby Curtain Wall Jamb 16/A21"},
        ("21-a21", "17/A21"): {"origin_ft": [-20.0, round(y_g2, 4), 6.0], "u_axis": [0.0, 1.0, 0.0], "v_axis": [0.0, 0.0, 1.0], "section_cut": None, "placement_note": "South Lobby Structural Column Window Pocket 17/A21"},
        ("21-a21", "19/A21"): {"origin_ft": [-38.0, round(y_g2, 4), 5.0], "u_axis": [0.0, 1.0, 0.0], "v_axis": [0.0, 0.0, 1.0], "section_cut": None, "placement_note": "SW Office Wall Window Sill Curb 19/A21"},
        ("21-a21", "21/A21"): {"origin_ft": [-10.0, -44.0, 8.5], "u_axis": [0.0, 1.0, 0.0], "v_axis": [0.0, 0.0, 1.0], "section_cut": None, "placement_note": "Entrance Vestibule Inner Glazing Head 21/A21"},
        ("21-a21", "22/A21"): {"origin_ft": [36.0, round(g.GRID_Y["1"], 4), 16.0], "u_axis": [0.0, 1.0, 0.0], "v_axis": [0.0, 0.0, 1.0], "section_cut": None, "placement_note": "Rare Book / Auditorium South Clerestory Head 22/A21"},
        ("21-a21", "23/A21"): {"origin_ft": [19.17, round(g.GRID_Y["1"], 4), 10.0], "u_axis": [1.0, 0.0, 0.0], "v_axis": [0.0, 0.0, 1.0], "section_cut": None, "placement_note": "Rare Book SW Corner Column Detail 23/A21"},
        ("21-a21", "25/A21"): {"origin_ft": [36.0, round(g.GRID_Y["1"], 4), 11.0], "u_axis": [0.0, 1.0, 0.0], "v_axis": [0.0, 0.0, 1.0], "section_cut": None, "placement_note": "Rare Book South Clerestory Sill 25/A21"},
        ("21-a21", "28/A21"): {"origin_ft": [-115.0, 0.0, -10.5], "u_axis": [0.0, 1.0, 0.0], "v_axis": [0.0, 0.0, 1.0], "section_cut": None, "placement_note": "Receiving & Bindery Level 2 Sill 28/A21"},
        ("21-a21", "30/A21"): {"origin_ft": [round(g.PT_LOUNGE_JUNC[0], 4), round(g.PT_LOUNGE_JUNC[1], 4), 8.0], "u_axis": [1.0, 0.0, 0.0], "v_axis": [0.0, 0.0, 1.0], "section_cut": None, "placement_note": "Periodical Lounge Corner Detail 30/A21"},
        ("21-a21", "32/A21"): {"origin_ft": [4.0, round(y_g2, 4), 6.0], "u_axis": [0.0, 1.0, 0.0], "v_axis": [0.0, 0.0, 1.0], "section_cut": None, "placement_note": "Lobby South East Jamb Detail 32/A21"},
    }
    specs.update(wave3_specs)

    fg = _fan_ring_geometry()
    l1_bays = fg["l1_bays"]
    bays = fg["bays"]
    c13, c14, c15, c16, c17, c18, c19, c20 = (fg[k] for k in ("c13", "c14", "c15", "c16", "c17", "c18", "c19", "c20"))

    def _chord_u(p0: tuple[float, float], p1: tuple[float, float]) -> list[float]:
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        d = math.hypot(dx, dy)
        return [round(dx / d, 6), round(dy / d, 6), 0.0]

    for b_idx, did in enumerate(("J/S12", "K/S12", "L/S12", "M/S12")):
        p0, p1 = l1_bays[b_idx]
        specs[("43-s12", did)] = {
            "origin_ft": [round(p0[0], 4), round(p0[1], 4), round(g.Z_L2_FT, 4)],
            "u_axis": _chord_u(p0, p1),
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": None,
            "placement_note": f"Level 1 North Wall Bay #{b_idx + 1} Elevation {did}",
        }
    for b_idx, did in enumerate(("N/S12", "P/S12", "Q/S12", "R/S12")):
        p0, p1 = bays[b_idx]
        specs[("43-s12", did)] = {
            "origin_ft": [round(p0[0], 4), round(p0[1], 4), round(g.Z_L3_FT, 4)],
            "u_axis": _chord_u(p0, p1),
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": None,
            "placement_note": f"Levels 2 & 3 North Clerestory Wall Bay #{b_idx + 1} Elevation {did}",
        }

    fulcrum_spans = [(c13, c14), (c15, c16), (c17, c18), (c19, c20)]
    for b_idx, ((ga, gb), s7_did, s8_did) in enumerate(zip(fulcrum_spans, ("A/S7", "B/S7", "C/S7", "D/S7"), ("A/S8", "B/S8", "C/S8", "D/S8")), start=1):
        specs[("38-s7", s7_did)] = {
            "origin_ft": [round(ga[0], 4), round(ga[1], 4), round(g.Z_L2_FT, 4)],
            "u_axis": _chord_u(ga, gb),
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": None,
            "placement_note": f"Level 2 Fulcrum Girder G2.{b_idx} Elevation {s7_did}",
        }
        specs[("39-s8", s8_did)] = {
            "origin_ft": [round(ga[0], 4), round(ga[1], 4), round(g.Z_L3_FT, 4)],
            "u_axis": _chord_u(ga, gb),
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": None,
            "placement_note": f"Level 3 Fulcrum Girder G3.{b_idx} Elevation {s8_did}",
        }

    w_pts = fg["w_pts"]
    specs.update({
        ("36-s5", "VAULT_CEIL/S5"): {
            "origin_ft": [0.0, 0.0, 12.0],
            "u_axis": [1.0, 0.0, 0.0],
            "v_axis": [0.0, 1.0, 0.0],
            "section_cut": {"mode": "z", "pos_m": 4.0, "flip": False},
            "placement_note": "Rare Book Vault Ceiling Framing Plan VAULT_CEIL/S5 @ EL. 139'-3\"",
        },
        ("38-s7", "E/S7"): {
            "origin_ft": [round(w_pts[1][0], 4), round(w_pts[1][1], 4), round(g.Z_L2_FT, 4)],
            "u_axis": _chord_u(w_pts[1], w_pts[3]),
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": None,
            "placement_note": "Level 2 Inner Ring Fulcrum Transfer Girder G2.6 E/S7",
        },
        ("38-s7", "F/S7"): {
            "origin_ft": [round(w_pts[2][0], 4), round(w_pts[2][1], 4), round(g.Z_L2_FT, 4)],
            "u_axis": _chord_u(w_pts[2], w_pts[4]),
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": None,
            "placement_note": "Level 2 Inner Drum Chord Girder G2.9 F/S7",
        },
        ("38-s7", "J/S7"): {
            "origin_ft": [round(w_pts[2][0], 4), round(w_pts[2][1], 4), round(g.Z_L2_FT, 4)],
            "u_axis": _radial_u(g.RAY_C_DEG),
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": None,
            "placement_note": "Level 2 Radial Cantilever Beam BM 2.4 Elevation J/S7 along Ray C",
        },
        ("38-s7", "L/S7"): {
            "origin_ft": [round(w_pts[1][0], 4), round(w_pts[1][1], 4), round(g.Z_L2_FT, 4)],
            "u_axis": _radial_u(g.RAY_B_DEG),
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": None,
            "placement_note": "Level 2 Radial Cantilever Rib BM 2.7 Elevation L/S7 along Ray B",
        },
        ("39-s8", "E/S8"): {
            "origin_ft": [round(w_pts[1][0], 4), round(w_pts[1][1], 4), round(g.Z_L3_FT, 4)],
            "u_axis": _chord_u(w_pts[1], w_pts[3]),
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": None,
            "placement_note": "Level 3 Inner Drum Girder G3.5 Elevation E/S8",
        },
        ("39-s8", "F/S8"): {
            "origin_ft": [round(w_pts[3][0], 4), round(w_pts[3][1], 4), round(g.Z_L3_FT, 4)],
            "u_axis": _chord_u(w_pts[3], fg["c20"]),
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": None,
            "placement_note": "Level 3 Periodical Lounge Girder G3.8 Elevation F/S8",
        },
        ("40-s9", "BM3_1_TO_3_21/S9"): {
            "origin_ft": [round(g.WP3A[0], 4), round(g.WP3A[1], 4), round(g.Z_L3_FT, 4)],
            "u_axis": _radial_u(g.RAY_C_DEG),
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": None,
            "placement_note": "Level 3 Radial Cantilever Beams B3.1-B3.21 Elevation",
        },
        ("41-s10", "BM3_49_TO_3_76/S10"): {
            "origin_ft": [round(g.WP3A[0], 4), round(g.WP3A[1], 4), round(g.Z_L3_FT, 4)],
            "u_axis": _radial_u(g.RAY_D_DEG),
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": None,
            "placement_note": "Level 3 Beams B3.49-B3.76 Cantilever Series",
        },
        ("42-s11", "WALLS_A_TO_F/S11"): {
            "origin_ft": [round(g.X_SOUTH_STEP, 4), round(g.GRID_Y["2"], 4), round(g.Z_L3_FT, 4)],
            "u_axis": [1.0, 0.0, 0.0],
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": None,
            "placement_note": "South Entry & Core Concrete Wall Elevations WALLS_A_TO_F/S11",
        },
        ("46-s15", "MEZZ_N1_N2/S15"): {
            "origin_ft": [round(g.WP3A[0], 4), round(g.WP3A[1], 4), 0.2],
            "u_axis": [1.0, 0.0, 0.0],
            "v_axis": [0.0, 1.0, 0.0],
            "section_cut": {"mode": "z", "pos_m": 0.6, "flip": False},
            "placement_note": "Mezzanine Slab Reinforcing Layout MEZZ_N1_N2/S15 @ WP #3A",
        },
        ("14-a14", "ROW7_L2_209_CARRELS/A14"): {
            "origin_ft": [-72.0, 18.0, round(g.Z_L2_FT, 4)],
            "u_axis": [1.0, 0.0, 0.0],
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": None,
            "placement_note": "Level 2 Stack #209 & Carrels Interior Elevation ROW7_L2_209_CARRELS/A14",
        },
        ("15-a15", "ROW8_LOBBY_317/A15"): {
            "origin_ft": [-21.75, round(g.GRID_Y["3"], 4), round(g.Z_LOBBY_FT, 4)],
            "u_axis": [1.0, 0.0, 0.0],
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": None,
            "placement_note": "Main Entrance Lobby #317 Interior Elevations ROW8_LOBBY_317/A15",
        },
        ("16-a16", "ROW2_321_UPPER/A16"): {
            "origin_ft": [22.0, round(g.GRID_Y["5"], 4), round(g.Z_L3_FT, 4)],
            "u_axis": [1.0, 0.0, 0.0],
            "v_axis": [0.0, 0.0, 1.0],
            "section_cut": None,
            "placement_note": "Upper Receiving Room #321 Clerestory & Wainscot Elevation ROW2_321_UPPER/A16",
        },
    })
    return specs


def main() -> int:
    specs = build_world_frame_specs()
    by_sheet: dict[str, dict[str, dict[str, Any]]] = {}
    for (sid, did), wf in specs.items():
        by_sheet.setdefault(sid, {})[did] = wf

    updated_details = 0
    for sid, det_map in sorted(by_sheet.items()):
        sp = SHEETS_DIR / f"{sid}.json"
        record = json.loads(sp.read_text(encoding="utf-8"))
        for detail in record.get("details", []):
            did = str(detail["detail_id"])
            if did in det_map:
                detail["world_frame"] = det_map[did]
                updated_details += 1
        errs = validate_sheet_record(record, repo_root=REPO_ROOT)
        if errs:
            raise ValueError(f"Validation failed on {sid}: {errs}")
        sp.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")

    print(f"[world] anchored {updated_details} details across {len(by_sheet)} sheets")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
