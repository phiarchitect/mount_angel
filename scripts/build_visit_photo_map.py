"""Generate annotated architectural floor-plan SVGs, PHOTO_GUIDE.md, and interactive
photo_map.html for the November 20, 2026 Mount Angel Abbey Library site visit photos.

Reads:
  references/photos/2026-11-20_visit/photo_stations.json

Writes:
  references/photos/2026-11-20_visit/plans/plan_level3.svg
  references/photos/2026-11-20_visit/plans/plan_level2_mezz.svg
  references/photos/2026-11-20_visit/plans/plan_exterior.svg
  references/photos/2026-11-20_visit/PHOTO_GUIDE.md
  references/photos/2026-11-20_visit/photo_map.html

Run from repository root:
  python3 scripts/build_visit_photo_map.py
"""

from __future__ import annotations

import html
import json
import math
import sys
from collections import Counter
from pathlib import Path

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
    get_h_pier_polygons_ft,
    get_level2_envelope_ft,
    get_level3_envelope_ft,
    get_radial_bookstacks_ft,
    get_well_stairs_ft,
    polar_pt,
)

VISIT_DIR = REPO_ROOT / "references" / "photos" / "2026-11-20_visit"
STATIONS_JSON = VISIT_DIR / "photo_stations.json"
PLANS_DIR = VISIT_DIR / "plans"

ZONE_COLORS: dict[str, tuple[str, str]] = {
    "lobby-vestibule": ("#38bdf8", "Lobby & Vestibule (LV)"),
    "auditorium": ("#fb7185", "Auditorium Rm 327 (AU)"),
    "control-desk-entrance": ("#facc15", "Control Desk & Entry (CD)"),
    "reference-area": ("#a78bfa", "Reference / Catalogue (RF)"),
    "rare-books": ("#fb923c", "Rare Books Rm 220 (RB)"),
    "mezzanine": ("#34d399", "Mezzanine & Stairs (MZ)"),
    "stacks-lower-rooms": ("#2dd4bf", "Stacks & Lower Rooms (ST)"),
    "exterior": ("#eab308", "Exterior & Campus (EX)"),
}

DRAWING_FILES: dict[str, tuple[str, str]] = {
    "02-a2": ("02-a2_gm-1140x700.jpg", "Site Plan & Exterior Stairs"),
    "03-a3": ("03-a3_gm-1135x700.jpg", "Level 1 Floor Plan"),
    "04-a4": ("04-a4_gm-1144x700.jpg", "Level 2 Floor Plan"),
    "05-a5": ("05-a5_gm-1145x700.jpg", "Level 3 Floor Plan"),
    "06-a6": ("06-a6_gm-1149x700.jpg", "Basic Plan Layout"),
    "09-a9": ("09-a9_gm-1139x700.jpg", "Level 2 RCP & Carrels"),
    "10-a10": ("10-a10_gm-1145x700.jpg", "Level 3 RCP & Slatted Ceilings"),
    "11-a11": ("11-a11_gm-1142x700.jpg", "East & West Elevations"),
    "12-a12": ("12-a12_gm-1143x700.jpg", "North & South Elevations"),
    "13-a13": ("13-a13_gm-1150x700.jpg", "Sections & Bookcase Details 9-14"),
    "15-a15": ("15-a15_gm-1145x700.jpg", "Seminars & Lounge Elevations"),
    "16-a16": ("16-a16_gm-1149x700.jpg", "Lobby, Entry & Auditorium Elevs"),
    "17-a17": ("17-a17_gm-1148x700.jpg", "Wall Sections"),
    "22-a22": ("22-a22_gm-1146x700.jpg", "Stairs 1 & 2"),
    "23-a23": ("23-a23_gm-1141x700.jpg", "Stairs 3-5 & Auditorium"),
    "24-a24": ("24-a24_gm-1142x700.jpg", "Wood Fins, Carrels & Millwork"),
    "27-a26": ("27-a26_gm-1134x700.jpg", "Control Counter & Carrels"),
    "28-a27": ("28-a27_gm-1130x700.jpg", "Entry Canopy & Restrooms"),
    "29-f1": ("29-f1_gm-1134x700.jpg", "Stack Layout Level #2"),
    "30-f2": ("30-f2_gm-1135x700.jpg", "Stack Layout Level #3"),
    "31-f3": ("31-f3_gm-1144x700.jpg", "Stack Layout Level #1"),
}

ZONE_DEFAULT_SHEETS: dict[str, list[str]] = {
    "lobby-vestibule": ["05-a5", "10-a10", "12-a12", "16-a16", "28-a27"],
    "auditorium": ["05-a5", "10-a10", "11-a11", "12-a12", "16-a16", "17-a17"],
    "control-desk-entrance": ["05-a5", "10-a10", "16-a16", "24-a24", "27-a26"],
    "reference-area": ["05-a5", "10-a10", "13-a13", "24-a24"],
    "rare-books": ["04-a4", "29-f1"],
    "mezzanine": ["04-a4", "05-a5", "13-a13", "22-a22", "30-f2"],
    "stacks-lower-rooms": ["04-a4", "05-a5", "24-a24", "27-a26", "29-f1", "30-f2", "31-f3"],
    "exterior": ["02-a2", "11-a11", "12-a12", "28-a27"],
}

PLAN_CONFIGS: dict[str, dict] = {
    "level3": {
        "title": "Level 3 — Main Entrance, Auditorium, Control Desk & Reading Room",
        "subtitle": "EL. +1'-4\" South Wing · 0'-0\" Reading Room · Canonical WP #3 Coordinates (ft)",
        "w": 1120,
        "h": 780,
        "sc": 4.30,
        "ox": 615.0,
        "oy": 445.0,
        "grid_step": 20,
        "cone_len_ft": 18.0,
        "label_offset_ft": 10.5,
    },
    "level2_mezz": {
        "title": "Mezzanine (-5'-4\") & Level 2 (-14'-0\") — Stacks, Cubicles, Rare Books & Seminars",
        "subtitle": "Sheet 04-a4 Rooms (Rm 220 Rare Books, Seminars 214/216, Cubicles 225–244) · WP #3 Feet",
        "w": 1120,
        "h": 720,
        "sc": 4.55,
        "ox": 625.0,
        "oy": 485.0,
        "grid_step": 20,
        "cone_len_ft": 16.0,
        "label_offset_ft": 9.5,
    },
    "exterior": {
        "title": "Exterior & Abbey Hilltop Campus — Site Walk & Facades",
        "subtitle": "Surveyed Campus Massing (Anselm W · Boiler House NW · Aquinas E · Abbey Church Far E)",
        "w": 1120,
        "h": 760,
        "sc": 1.18,
        "ox": 475.0,
        "oy": 185.0,
        "grid_step": 50,
        "cone_len_ft": 58.0,
        "label_offset_ft": 30.0,
    },
}


def _xy(cfg: dict, pt: tuple[float, float]) -> tuple[float, float]:
    return (cfg["ox"] + pt[0] * cfg["sc"], cfg["oy"] - pt[1] * cfg["sc"])


def _pts_s(cfg: dict, pts: list[tuple[float, float]]) -> str:
    return " ".join(f"{_xy(cfg, p)[0]:.1f},{_xy(cfg, p)[1]:.1f}" for p in pts)


def _rot_box(
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    rot_deg: float = 0.0,
    pivot: tuple[float, float] = (0.0, 0.0),
) -> list[tuple[float, float]]:
    corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    if rot_deg == 0.0:
        return corners
    rad = math.radians(rot_deg)
    c, s = math.cos(rad), math.sin(rad)
    px, py = pivot
    out = []
    for x, y in corners:
        dx, dy = x - px, y - py
        out.append((px + dx * c - dy * s, py + dx * s + dy * c))
    return out


def _build_grid_layer(cfg: dict) -> list[str]:
    w, h, sc, ox, oy, step = cfg["w"], cfg["h"], cfg["sc"], cfg["ox"], cfg["oy"], cfg["grid_step"]
    x_min = math.floor((-ox / sc) / step) * step
    x_max = math.ceil(((w - ox) / sc) / step) * step
    y_min = math.floor(((oy - h) / sc) / step) * step
    y_max = math.ceil((oy / sc) / step) * step

    out = ['  <g class="plan-grid">']
    for gx in range(x_min, x_max + 1, step):
        sx = ox + gx * sc
        if 20 <= sx <= w - 20:
            cls = "grid-axis" if gx == 0 else "grid-line"
            out.append(f'    <line x1="{sx:.1f}" y1="48" x2="{sx:.1f}" y2="{h - 24}" class="{cls}"/>')
            out.append(f'    <text x="{sx:.1f}" y="{h - 9}" text-anchor="middle" class="grid-lbl">{gx:+d}\'</text>')
    for gy in range(y_min, y_max + 1, step):
        sy = oy - gy * sc
        if 52 <= sy <= h - 26:
            cls = "grid-axis" if gy == 0 else "grid-line"
            out.append(f'    <line x1="36" y1="{sy:.1f}" x2="{w - 18}" y2="{sy:.1f}" class="{cls}"/>')
            out.append(f'    <text x="32" y="{sy + 3:.1f}" text-anchor="end" class="grid-lbl">{gy:+d}\'</text>')
    out.append("  </g>")
    return out


def _build_level3_base(cfg: dict) -> list[str]:
    out = ['  <g class="arch-base">']
    env = get_level3_envelope_ft()
    out.append(f'    <polygon points="{_pts_s(cfg, env)}" class="floor-fill"/>')

    # Entry Plaza & Pergolas
    y_g2 = G.GRID_Y["2"]
    y_g1 = G.GRID_Y["1"]
    y_g3 = G.GRID_Y["3"]
    y_g4 = G.GRID_Y["4"]
    y_g5 = G.GRID_Y["5"]
    out.append(f'    <polygon points="{_pts_s(cfg, [(-36.5, -68.0), (18.5, -68.0), (18.5, y_g2), (-36.5, y_g2)])}" class="plaza-fill"/>')
    for x0, x1 in ((-35.5, -19.0), (0.5, 16.5)):
        out.append(f'    <polygon points="{_pts_s(cfg, [(x0, -65.0), (x1, -65.0), (x1, y_g2), (x0, y_g2)])}" class="pergola-box"/>')
    out.append(f'    <polygon points="{_pts_s(cfg, [(-19.0, -66.5), (0.5, -66.5), (0.5, y_g2), (-19.0, y_g2)])}" class="canopy-box"/>')
    # Projecting glazed Vestibule 316
    out.append(f'    <polygon points="{_pts_s(cfg, [(-18.5, y_g2 - 6.8), (0.0, y_g2 - 6.8), (0.0, y_g2), (-18.5, y_g2)])}" class="zone-public"/>')

    # Zone tints
    aud_poly = [(G.X_LOBBY_E_G2, y_g2), (G.X_AUD_SW, y_g1), (G.X_AUD_E, y_g1), (G.X_AUD_E, y_g4), (18.5, y_g4)]
    out.append(f'    <polygon points="{_pts_s(cfg, aud_poly)}" class="zone-aud"/>')
    well_outer = arc_pts(G.WP3A, G.R_MEZZ_OPENING, 41.8, 161.5, 44)
    well_inner = list(reversed(arc_pts(G.WP3A, G.R_GALLERY_RAIL, 41.8, 161.5, 32)))
    out.append(f'    <polygon points="{_pts_s(cfg, well_outer + well_inner)}" class="zone-well"/>')

    # Regulating rays
    for orig, deg in ((G.WP2, G.RAY_A_DEG), (G.WP3, G.RAY_B_DEG), (G.WP3, G.RAY_C_DEG), (G.WP3, G.RAY_D_DEG), (G.WP2, G.RAY_E_DEG)):
        pa, pb = _xy(cfg, orig), _xy(cfg, polar_pt(orig, 96.0, deg))
        out.append(f'    <line x1="{pa[0]:.1f}" y1="{pa[1]:.1f}" x2="{pb[0]:.1f}" y2="{pb[1]:.1f}" class="reg-ray"/>')

    # Radial bookstacks, carrels, stairs
    for stk in get_radial_bookstacks_ft(48.0, 68.0):
        out.append(f'    <polygon points="{_pts_s(cfg, stk)}" class="bookcase"/>')
    for box in get_carrel_alcoves_ft():
        out.append(f'    <polyline points="{_pts_s(cfg, [box[3], box[0], box[1], box[2]])}" class="carrel"/>')
    for st in get_well_stairs_ft():
        out.append(f'    <polygon points="{_pts_s(cfg, st)}" class="stair"/>')

    # Control Desk horseshoe & Reading Well parapet
    out.append(f'    <polyline points="{_pts_s(cfg, arc_pts(G.WP_DESK, 12.6, 15.0, 168.0, 28))}" class="feature-bold"/>')
    out.append(f'    <polyline points="{_pts_s(cfg, arc_pts(G.WP_DESK, 10.0, 200.0, 340.0, 20))}" class="feature-bold"/>')
    out.append(f'    <polyline points="{_pts_s(cfg, arc_pts(G.WP3A, G.R_MEZZ_OPENING, 41.8, 161.5, 44))}" class="wall-int"/>')
    out.append(f'    <polyline points="{_pts_s(cfg, arc_pts(G.WP3A, G.R_SCOOP_RIDGE, 45.0, 156.0, 32))}" class="scoop-arc"/>')

    # South Wing interior walls: Grid 4 glazed Lobby-Entry screen, Restrooms, Coat Screen, Auditorium AV Booth & Stage, Squiggle Wall
    # Grid 4 Lobby-Entry glazed screen
    pa, pb = _xy(cfg, (-17.5, y_g4)), _xy(cfg, (16.5, y_g4))
    out.append(f'    <line x1="{pa[0]:.1f}" y1="{pa[1]:.1f}" x2="{pb[0]:.1f}" y2="{pb[1]:.1f}" class="glass-wall"/>')
    # West entry brick wall with 7-fin aperture
    for seg in [[(-17.5, y_g4), (-17.5, -5.0)], [(16.5, y_g4), (16.5, -5.0)], [(-54.0, y_g3), (-34.5, y_g3), (-34.5, y_g2)], [(18.5, y_g4), (G.X_AUD_E, y_g4)], [(18.5, y_g5), (G.X_LOUNGE_E, y_g5)], [(G.X_LOBBY_E_G2, y_g2), (18.5, y_g4)], [(-54.0, y_g4), (-17.5, y_g4)]]:
        out.append(f'    <polyline points="{_pts_s(cfg, seg)}" class="wall-int"/>')
    # Serpentine freestanding coat screen in Lobby
    coat_pts = [(-29.0, -45.5), (-30.5, -42.5), (-29.2, -39.0), (-27.8, -35.8), (-29.2, -32.2)]
    out.append(f'    <polyline points="{_pts_s(cfg, coat_pts)}" class="feature-bold"/>')
    # Squiggle wall in Public Catalogue
    sq_pts = [(-44.0, -21.0), (-46.5, -15.5), (-49.2, -9.5), (-47.0, -4.5), (-44.0, -0.5)]
    out.append(f'    <polyline points="{_pts_s(cfg, sq_pts)}" class="wall-int"/>')
    # Auditorium AV booth curve & quarter-circle stage
    booth_pts = [(18.8, -27.4), (22.5, -27.9), (27.0, -27.1), (30.2, -24.2), (32.1, y_g4)]
    out.append(f'    <polyline points="{_pts_s(cfg, booth_pts)}" class="wall-int"/>')
    stage_c = (G.X_AUD_E - 1.35, y_g1 + 1.35)
    out.append(f'    <polyline points="{_pts_s(cfg, arc_pts(stage_c, 16.0, 90.0, 180.0, 18))}" class="feature-bold"/>')

    # Outer envelope, H-Piers, Columns
    out.append(f'    <polygon points="{_pts_s(cfg, env)}" class="wall-ext"/>')
    for hp in get_h_pier_polygons_ft(level=3):
        out.append(f'    <polygon points="{_pts_s(cfg, hp)}" class="hpier"/>')
    for cpt in [*G.WELL_COLS_FT.values(), *G.PAIRED_COLS_FT.values()]:
        cx, cy = _xy(cfg, cpt)
        out.append(f'    <circle cx="{cx:.1f}" cy="{cy:.1f}" r="3.0" class="col-dot"/>')

    # Room labels
    labels = [
        ((-9.2, -55.0), "VESTIBULE 316"),
        ((-8.0, -39.5), "MAIN LOBBY 317"),
        ((-30.0, -39.0), "COAT SCREEN"),
        ((-44.5, -40.0), "RESTROOMS"),
        ((-66.0, -25.0), "WEST CORRIDOR"),
        ((-104.0, -14.0), "CATALOGING WING"),
        ((41.0, -41.0), "AUDITORIUM 327"),
        ((52.5, -53.5), "STAGE"),
        ((43.0, -15.0), "VAULT 342"),
        ((-32.0, -11.0), "PUBLIC CATALOGUE 320"),
        ((-5.0, -14.5), "ENTRY 318"),
        ((-1.0, 4.5), "CONTROL DESK"),
        ((35.0, 12.0), "PERIODICAL LOUNGE"),
        ((0.0, 34.0), "READING WELL / MEZZANINE BELOW"),
        ((2.0, 62.0), "MAIN NORTH FAN STACKS (15 RANGES)"),
        ((-64.0, 62.0), "H-COL B"),
        ((-15.0, 91.5), "H-COL C"),
        ((43.0, 91.5), "H-COL D (MT. HOOD)"),
    ]
    for pt, txt in labels:
        lx, ly = _xy(cfg, pt)
        out.append(f'    <text x="{lx:.1f}" y="{ly:.1f}" text-anchor="middle" class="room-lbl">{html.escape(txt)}</text>')

    out.append("  </g>")
    return out


def _build_level2_mezz_base(cfg: dict) -> list[str]:
    out = ['  <g class="arch-base">']
    env = get_level2_envelope_ft()
    out.append(f'    <polygon points="{_pts_s(cfg, env)}" class="floor-fill"/>')

    # Mezzanine crescent (-5'-4") highlighted
    mezz_cres = arc_pts(G.WP3A, G.R_WELL_L2_WALL, 42.0, 161.0, 36) + list(
        reversed(arc_pts(G.WP3A, G.R_GALLERY_RAIL, 42.0, 161.0, 32))
    )
    out.append(f'    <polygon points="{_pts_s(cfg, mezz_cres)}" class="zone-mezz"/>')

    # Enclosed Level 2 Rooms from Sheet 04-a4:
    # 1) Rare Books Room (labeled Vertical File 220 on 04-a4)
    rb_poly = [(-44.0, -16.0), (-17.5, -16.0), (-16.0, 8.0), (-26.0, 11.5), (-44.0, 13.5)]
    out.append(f'    <polygon points="{_pts_s(cfg, rb_poly)}" class="zone-rare"/>')
    # 2) East Flank Seminar 214 (Media) & Seminar 216 (Latin-X)
    sem214 = [(30.0, 18.0), (52.0, 18.0), (52.0, 35.5), (38.0, 27.0)]
    sem216 = [(18.5, 3.0), (52.0, 3.0), (52.0, 18.0), (30.0, 18.0), (18.5, 8.0)]
    out.append(f'    <polygon points="{_pts_s(cfg, sem214)}" class="zone-sem"/>')
    out.append(f'    <polygon points="{_pts_s(cfg, sem216)}" class="zone-sem"/>')
    # 3) Mechanical Area & West Bindery/Receiving
    mech = [(-17.5, -21.5), (52.0, -21.5), (52.0, 3.0), (18.5, 3.0), (-17.5, 3.0)]
    out.append(f'    <polygon points="{_pts_s(cfg, mech)}" class="zone-mech"/>')

    # Regulating rays
    for orig, deg in ((G.WP2, G.RAY_A_DEG), (G.WP3, G.RAY_B_DEG), (G.WP3, G.RAY_C_DEG), (G.WP3, G.RAY_D_DEG), (G.WP2, G.RAY_E_DEG)):
        pa, pb = _xy(cfg, orig), _xy(cfg, polar_pt(orig, 95.0, deg))
        out.append(f'    <line x1="{pa[0]:.1f}" y1="{pa[1]:.1f}" x2="{pb[0]:.1f}" y2="{pb[1]:.1f}" class="reg-ray"/>')

    # Level 2 double-ring radial bookstacks
    for stk in get_radial_bookstacks_ft(34.4, 47.4)[2:13]:
        out.append(f'    <polygon points="{_pts_s(cfg, stk)}" class="bookcase"/>')
    for stk in get_radial_bookstacks_ft(51.4, 68.5):
        out.append(f'    <polygon points="{_pts_s(cfg, stk)}" class="bookcase"/>')
    for st in get_well_stairs_ft():
        out.append(f'    <polygon points="{_pts_s(cfg, st)}" class="stair"/>')

    # Enclosed Frosted-Glass Cubicles 225-244 along perimeter
    for box in get_carrel_alcoves_ft():
        out.append(f'    <polygon points="{_pts_s(cfg, box)}" class="cubicle"/>')

    # Curved Mezzanine arcs & Reference Bookwall
    out.append(f'    <polyline points="{_pts_s(cfg, arc_pts(G.WP3A, G.R_GALLERY_RAIL, 43.0, 160.0, 32))}" class="feature-bold"/>')
    out.append(f'    <polyline points="{_pts_s(cfg, arc_pts(G.WP3A, G.R_WELL_L2_WALL, 42.0, 161.0, 36))}" class="wall-int"/>')
    out.append(f'    <polygon points="{_pts_s(cfg, rb_poly)}" class="wall-int-poly"/>')
    out.append(f'    <polygon points="{_pts_s(cfg, sem214)}" class="wall-int-poly"/>')
    out.append(f'    <polygon points="{_pts_s(cfg, sem216)}" class="wall-int-poly"/>')

    # Outer envelope, H-Piers, Columns
    out.append(f'    <polygon points="{_pts_s(cfg, env)}" class="wall-ext"/>')
    for hp in get_h_pier_polygons_ft(level=3):
        out.append(f'    <polygon points="{_pts_s(cfg, hp)}" class="hpier"/>')
    for cpt in [*G.WELL_COLS_FT.values(), *G.PAIRED_COLS_FT.values()]:
        cx, cy = _xy(cfg, cpt)
        out.append(f'    <circle cx="{cx:.1f}" cy="{cy:.1f}" r="3.0" class="col-dot"/>')

    labels = [
        ((0.0, 27.5), "MEZZANINE (-5'-4\") & REF BOOKWALL"),
        ((-31.0, -3.5), "RARE BOOKS (RM 220)"),
        ((41.5, 24.5), "SEMINAR 214 (MEDIA)"),
        ((35.5, 10.5), "SEMINAR 216 (LATIN-X)"),
        ((15.0, -12.0), "MECHANICAL AREA"),
        ((-104.0, -14.0), "BINDERY & RECEIVING"),
        ((-35.0, 21.5), "WEST STAIR (16R)"),
        ((27.0, 29.0), "EAST STAIR"),
        ((0.0, 56.0), "LEVEL 2 STACKS (-14'-0\")"),
        ((-19.0, 82.0), "RM 234"),
        ((-64.0, 62.0), "H-COL B"),
        ((-15.0, 91.5), "H-COL C"),
        ((43.0, 91.5), "H-COL D"),
        ((12.0, 85.0), "ENCLOSED FROSTED-GLASS CUBICLES (225–244)"),
    ]
    for pt, txt in labels:
        lx, ly = _xy(cfg, pt)
        out.append(f'    <text x="{lx:.1f}" y="{ly:.1f}" text-anchor="middle" class="room-lbl">{html.escape(txt)}</text>')

    out.append("  </g>")
    return out


def _build_exterior_base(cfg: dict) -> list[str]:
    out = ['  <g class="arch-base">']
    # Hilltop Quad lawn polygon & bluff contour
    lawn = [(-360, -445), (490, -445), (490, 20), (200, 85), (45, 108), (-115, 102), (-230, 75), (-360, 10)]
    out.append(f'    <polygon points="{_pts_s(cfg, lawn)}" class="lawn-fill"/>')
    bluff = [(-365, 18), (-230, 82), (-115, 110), (45, 115), (200, 92), (490, 28)]
    out.append(f'    <polyline points="{_pts_s(cfg, bluff)}" class="bluff-line"/>')
    # Formal Quad walkways (from site_terrain.py)
    for wpoly in [
        [(-375, -205), (228, -205), (228, -191), (-375, -191)],
        [(-160, -90), (228, -90), (228, -80), (-160, -80)],
        [(-20, -85), (2, -85), (2, -52), (-20, -52)],
        [(228, -199)] + arc_pts((228, -199), 52.0, 90.0, 270.0, 20),
    ]:
        out.append(f'    <polygon points="{_pts_s(cfg, wpoly)}" class="walkway"/>')

    # Surveyed Campus Buildings (from site_terrain.py exact coordinates!)
    # 1) Post-Knox Boiler House (NW downhill)
    out.append(f'    <polygon points="{_pts_s(cfg, _rot_box(-210, 25, -142, 64, -8.3, (-167, 45)))}" class="ctx-bldg"/>')
    out.append(f'    <polygon points="{_pts_s(cfg, _rot_box(-142, 44, -120.5, 64, -8.3, (-167, 45)))}" class="ctx-bldg"/>')
    # 2) Anselm Hall (West)
    for bx in [(-310, -96, -162, -52), (-308, -140, -264, -96), (-202, -52, -162, -12), (-202, -112, -158, -96)]:
        out.append(f'    <polygon points="{_pts_s(cfg, _rot_box(*bx, 5.0, (-240, -75)))}" class="ctx-bldg"/>')
    # 3) Aquinas Hall (East)
    out.append(f'    <polygon points="{_pts_s(cfg, _rot_box(155.5, -41.0, 321.5, 10.0))}" class="ctx-bldg"/>')
    out.append(f'    <polygon points="{_pts_s(cfg, [(175, 10), (298, 10), (298, 32), (192, 54), (175, 54)])}" class="ctx-bldg"/>')
    # 4) Abbey Church, Bell Tower & Grand Monastery (Far East)
    for bx in [(416, -356, 456, -38), (370, -82, 416, -38), (372, -356, 416, -314), (252, -217, 436, -181), (226, -260, 252, -144)]:
        out.append(f'    <polygon points="{_pts_s(cfg, _rot_box(*bx))}" class="ctx-bldg"/>')
    out.append(f'    <polygon points="{_pts_s(cfg, _rot_box(260, -239, 280, -219))}" class="bell-tower"/>')
    # 5) Annunciation Hall (SW)
    for bx in [(-360, -402, -252, -316), (-252, -396, -224, -338), (-224, -386, -142, -350), (-172, -350, -138, -318)]:
        out.append(f'    <polygon points="{_pts_s(cfg, _rot_box(*bx, 1.8, (-250, -360)))}" class="ctx-bldg"/>')
    # 6) St. Benedict Retreat Center (SE)
    out.append(f'    <polygon points="{_pts_s(cfg, _rot_box(195, -445.5, 353.5, -404))}" class="ctx-bldg"/>')
    out.append(f'    <polygon points="{_pts_s(cfg, _rot_box(230, -404, 256.5, -391))}" class="ctx-bldg"/>')

    # Hero: Aalto Library Envelope + Entry Canopy
    out.append(f'    <polygon points="{_pts_s(cfg, get_level3_envelope_ft())}" class="hero-bldg"/>')
    out.append(f'    <polygon points="{_pts_s(cfg, [(-35.5, -66.5), (16.5, -66.5), (16.5, G.GRID_Y["2"]), (-35.5, G.GRID_Y["2"])])}" class="canopy-box"/>')

    labels = [
        ((-15.0, 20.0), "AALTO LIBRARY"),
        ((-168.0, 48.0), "BOILER HOUSE"),
        ((-235.0, -78.0), "ANSELM HALL"),
        ((238.0, -15.0), "AQUINAS HALL"),
        ((345.0, -198.0), "ABBEY CHURCH"),
        ((270.0, -252.0), "BELL TOWER"),
        ((436.0, -110.0), "MONASTERY"),
        ((-248.0, -362.0), "ANNUNCIATION HALL"),
        ((274.0, -424.0), "RETREAT CENTER"),
        ((25.0, -172.0), "ABBEY QUAD LAWN"),
        ((-15.0, 98.0), "NORTH BLUFF & ABBEY DRIVE"),
    ]
    for pt, txt in labels:
        lx, ly = _xy(cfg, pt)
        cls = "hero-lbl" if txt == "AALTO LIBRARY" else "room-lbl"
        out.append(f'    <text x="{lx:.1f}" y="{ly:.1f}" text-anchor="middle" class="{cls}">{html.escape(txt)}</text>')

    out.append("  </g>")
    return out


def _spread_static_labels(stations: list[dict], cfg: dict) -> dict[str, tuple[float, float]]:
    """Compute clean non-overlapping SVG label coordinates for static key plans."""
    # Start each badge pushed slightly along its own viewing direction so panoramas fan out naturally!
    pos: dict[str, list[float]] = {}
    base_off_px = cfg["label_offset_ft"] * cfg["sc"]

    # Group tightly clustered stations (same standing spot) so their badges fan cleanly
    for st in stations:
        sx, sy = _xy(cfg, (st["x_ft"], st["y_ft"]))
        rad = math.radians(st["yaw_deg"])
        # Note SVG Y is inverted relative to +Y North
        dx = math.cos(rad)
        dy = -math.sin(rad)
        lx = sx + dx * base_off_px
        ly = sy + dy * base_off_px
        pos[st["id"]] = [lx, ly]

    # Gentle iterative repulsion in SVG pixels so zero badges collide
    ids = [s["id"] for s in stations]
    min_dx, min_dy = 38.0, 17.5
    for _ in range(45):
        moved = False
        for i in range(len(ids)):
            a = pos[ids[i]]
            for j in range(i + 1, len(ids)):
                b = pos[ids[j]]
                ddx = b[0] - a[0]
                ddy = b[1] - a[1]
                if abs(ddx) < min_dx and abs(ddy) < min_dy:
                    ov_x = min_dx - abs(ddx)
                    ov_y = min_dy - abs(ddy)
                    if ov_y < ov_x:
                        push = (ov_y * 0.52) * (1.0 if ddy >= 0 else -1.0)
                        a[1] -= push
                        b[1] += push
                    else:
                        push = (ov_x * 0.52) * (1.0 if ddx >= 0 else -1.0)
                        a[0] -= push
                        b[0] += push
                    moved = True
            # Clamp inside SVG safe canvas
            a[0] = max(56.0, min(cfg["w"] - 36.0, a[0]))
            a[1] = max(62.0, min(cfg["h"] - 36.0, a[1]))
        if not moved:
            break
    return {k: (v[0], v[1]) for k, v in pos.items()}


def _fov_wedge_path(cfg: dict, x_ft: float, y_ft: float, yaw_deg: float, fov_deg: float, length_ft: float) -> str:
    sx, sy = _xy(cfg, (x_ft, y_ft))
    half = min(fov_deg, 110.0) * 0.5
    p1 = _xy(cfg, polar_pt((x_ft, y_ft), length_ft, yaw_deg - half))
    p2 = _xy(cfg, polar_pt((x_ft, y_ft), length_ft, yaw_deg + half))
    r_px = length_ft * cfg["sc"]
    return f"M {sx:.1f},{sy:.1f} L {p1[0]:.1f},{p1[1]:.1f} A {r_px:.1f},{r_px:.1f} 0 0,0 {p2[0]:.1f},{p2[1]:.1f} Z"


def build_plan_svg(plan_key: str, stations: list[dict], include_stations: bool = True) -> str:
    cfg = PLAN_CONFIGS[plan_key]
    w, h = cfg["w"], cfg["h"]

    css = """
    .bg { fill: #0d131d; }
    .hdr-bg { fill: #111927; stroke: #273549; stroke-width: 1; }
    .hdr-title { fill: #fef3c7; font-family: 'Inter', sans-serif; font-size: 15px; font-weight: 700; }
    .hdr-sub { fill: #94a3b8; font-family: 'JetBrains Mono', monospace; font-size: 11px; font-weight: 500; }
    .grid-line { stroke: #94a3b8; stroke-opacity: 0.14; stroke-width: 0.7; }
    .grid-axis { stroke: #eab308; stroke-opacity: 0.30; stroke-width: 1.0; stroke-dasharray: 4 3; }
    .grid-lbl { fill: #94a3b8; fill-opacity: 0.70; font-family: 'JetBrains Mono', monospace; font-size: 9px; font-weight: 500; }
    .floor-fill { fill: #162030; }
    .plaza-fill { fill: #1b2433; stroke: #334155; stroke-width: 0.8; }
    .pergola-box { fill: #d8b384; fill-opacity: 0.09; stroke: #d8b384; stroke-opacity: 0.50; stroke-width: 0.9; stroke-dasharray: 3 2; }
    .canopy-box { fill: #d8b384; fill-opacity: 0.20; stroke: #d8b384; stroke-width: 1.1; }
    .zone-public { fill: #38bdf8; fill-opacity: 0.12; stroke: #38bdf8; stroke-opacity: 0.50; stroke-width: 1.0; }
    .zone-aud { fill: #fb7185; fill-opacity: 0.10; }
    .zone-well { fill: #0f172a; fill-opacity: 0.65; stroke: #94a3b8; stroke-opacity: 0.35; stroke-width: 0.8; }
    .zone-mezz { fill: #34d399; fill-opacity: 0.15; }
    .zone-rare { fill: #fb923c; fill-opacity: 0.15; }
    .zone-sem { fill: #2dd4bf; fill-opacity: 0.14; }
    .zone-mech { fill: #64748b; fill-opacity: 0.18; }
    .reg-ray { stroke: #38bdf8; stroke-opacity: 0.24; stroke-width: 0.8; stroke-dasharray: 4 4; }
    .scoop-arc { fill: none; stroke: #facc15; stroke-opacity: 0.50; stroke-width: 1.3; stroke-dasharray: 5 3; }
    .bookcase { fill: #d8b384; fill-opacity: 0.26; stroke: #d8b384; stroke-opacity: 0.62; stroke-width: 0.7; }
    .carrel { fill: none; stroke: #cbd5e1; stroke-opacity: 0.50; stroke-width: 0.9; }
    .cubicle { fill: #2dd4bf; fill-opacity: 0.12; stroke: #2dd4bf; stroke-opacity: 0.70; stroke-width: 0.95; }
    .stair { fill: #f8fafc; fill-opacity: 0.14; stroke: #e2e8f0; stroke-opacity: 0.60; stroke-width: 0.9; }
    .glass-wall { stroke: #38bdf8; stroke-width: 1.8; stroke-dasharray: 5 2; }
    .wall-int { fill: none; stroke: #94a3b8; stroke-width: 1.3; }
    .wall-int-poly { fill: none; stroke: #94a3b8; stroke-width: 1.3; }
    .feature-bold { fill: none; stroke: #f3e5ab; stroke-width: 1.8; }
    .wall-ext { fill: none; stroke: #e2e8f0; stroke-width: 2.0; }
    .hpier { fill: #d8b384; stroke: #fef3c7; stroke-width: 0.8; }
    .col-dot { fill: #f8fafc; stroke: #0f172a; stroke-width: 0.8; }
    .lawn-fill { fill: #12211c; stroke: #1e3a2f; stroke-width: 1.0; }
    .bluff-line { fill: none; stroke: #34d399; stroke-opacity: 0.50; stroke-width: 1.4; stroke-dasharray: 6 4; }
    .walkway { fill: #cbd5e1; fill-opacity: 0.16; stroke: #cbd5e1; stroke-opacity: 0.35; stroke-width: 0.8; }
    .ctx-bldg { fill: #1e293b; stroke: #64748b; stroke-width: 1.2; }
    .bell-tower { fill: #7c2d12; stroke: #fb923c; stroke-width: 1.4; }
    .hero-bldg { fill: #d8b384; fill-opacity: 0.30; stroke: #facc15; stroke-width: 2.2; }
    .room-lbl { fill: #cbd5e1; fill-opacity: 0.78; font-family: 'Inter', sans-serif; font-size: 9px; font-weight: 600; letter-spacing: 0.5px; }
    .hero-lbl { fill: #fef08a; font-family: 'Inter', sans-serif; font-size: 10.5px; font-weight: 700; letter-spacing: 0.8px; }
    .leader-line { stroke-width: 0.85; stroke-opacity: 0.72; }
    .pin-badge { stroke-width: 1.1; }
    .pin-txt { fill: #0b1018; font-family: 'JetBrains Mono', monospace; font-size: 8.5px; font-weight: 700; }
    .legend-txt { fill: #cbd5e1; font-family: 'Inter', sans-serif; font-size: 10px; font-weight: 500; }
    """

    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" data-plan="{plan_key}">',
        f"  <style>{css}</style>",
        f'  <rect x="0" y="0" width="{w}" height="{h}" class="bg"/>',
        f'  <rect x="0" y="0" width="{w}" height="44" class="hdr-bg"/>',
        f'  <text x="18" y="20" class="hdr-title">{html.escape(cfg["title"])}</text>',
        f'  <text x="18" y="35" class="hdr-sub">{html.escape(cfg["subtitle"])}</text>',
        # North Arrow
        f'  <g transform="translate({w - 34}, 22)">',
        '    <circle cx="0" cy="0" r="14" fill="none" stroke="#475569" stroke-width="1"/>',
        '    <polygon points="0,-10 4,5 0,2 -4,5" fill="#facc15"/>',
        '    <text x="0" y="-12" text-anchor="middle" fill="#facc15" font-size="8" font-family="monospace" font-weight="700">N</text>',
        "  </g>",
    ]

    out.extend(_build_grid_layer(cfg))
    if plan_key == "level3":
        out.extend(_build_level3_base(cfg))
    elif plan_key == "level2_mezz":
        out.extend(_build_level2_mezz_base(cfg))
    else:
        out.extend(_build_exterior_base(cfg))

    if include_stations:
        plan_stations = [s for s in stations if s["plan"] == plan_key]
        label_pos = _spread_static_labels(plan_stations, cfg)
        # 1) FOV wedges first (underneath pins)
        out.append('  <g class="stations-cones">')
        for st in plan_stations:
            col = ZONE_COLORS[st["zone"]][0]
            d = _fov_wedge_path(cfg, st["x_ft"], st["y_ft"], st["yaw_deg"], st["fov_deg"], cfg["cone_len_ft"])
            out.append(f'    <path d="{d}" fill="{col}" fill-opacity="0.11" stroke="{col}" stroke-opacity="0.34" stroke-width="0.7"/>')
        out.append("  </g>")

        # 2) Camera standing points + leader lines + non-overlapping badges
        out.append('  <g class="stations-pins">')
        for st in plan_stations:
            col = ZONE_COLORS[st["zone"]][0]
            sx, sy = _xy(cfg, (st["x_ft"], st["y_ft"]))
            lx, ly = label_pos[st["id"]]
            tip = _xy(cfg, polar_pt((st["x_ft"], st["y_ft"]), cfg["cone_len_ft"] * 0.42, st["yaw_deg"]))
            out.append(f'    <line x1="{sx:.1f}" y1="{sy:.1f}" x2="{tip[0]:.1f}" y2="{tip[1]:.1f}" stroke="{col}" stroke-width="1.3" stroke-opacity="0.8"/>')
            out.append(f'    <line x1="{sx:.1f}" y1="{sy:.1f}" x2="{lx:.1f}" y2="{ly:.1f}" stroke="{col}" class="leader-line"/>')
            out.append(f'    <circle cx="{sx:.1f}" cy="{sy:.1f}" r="3.1" fill="{col}" stroke="#0b1018" stroke-width="1.1"/>')
        for st in plan_stations:
            col = ZONE_COLORS[st["zone"]][0]
            lx, ly = label_pos[st["id"]]
            bw, bh = 36.0, 14.5
            stroke_c = "#fef08a" if st["confidence"] != "high" else "#0b1018"
            out.append(
                f'    <rect x="{lx - bw / 2:.1f}" y="{ly - bh / 2:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="4" '
                f'fill="{col}" stroke="{stroke_c}" class="pin-badge"/>'
            )
            out.append(f'    <text x="{lx:.1f}" y="{ly + 3.0:.1f}" text-anchor="middle" class="pin-txt">{st["id"]}</text>')
        out.append("  </g>")

        # Legend strip in bottom-left
        present_zones = []
        for s in plan_stations:
            if s["zone"] not in present_zones:
                present_zones.append(s["zone"])
        ly0 = h - 38 - len(present_zones) * 16
        out.append('  <g class="legend">')
        out.append(f'    <rect x="44" y="{ly0 - 12}" width="215" height="{len(present_zones) * 16 + 18}" rx="6" fill="#0d131d" fill-opacity="0.90" stroke="#334155"/>')
        for idx, zk in enumerate(present_zones):
            col, zlbl = ZONE_COLORS[zk]
            cnt = sum(1 for s in plan_stations if s["zone"] == zk)
            yy = ly0 + idx * 16
            out.append(f'    <circle cx="57" cy="{yy}" r="4.2" fill="{col}"/>')
            out.append(f'    <text x="67" y="{yy + 3.5}" class="legend-txt">{html.escape(zlbl)} · {cnt}</text>')
        out.append("  </g>")

    out.append("</svg>\n")
    return "\n".join(out)


def build_photo_guide_md(data: dict) -> str:
    stations = data["stations"]
    by_plan = Counter(s["plan"] for s in stations)
    lines = [
        "# Mount Angel Abbey Library — Site Visit Photo Reference & Model Gap Audit (2026-11-20)",
        "",
        "Complete architectural positioning, visual catalog, and 3D model gap analysis for all **109 files (108 unique full-resolution `4000×2252` photos)** captured on **November 20, 2026** (`12:11 – 13:51 PST`).",
        "",
        "## Interactive Floor-Plan Reviewer & Key Maps",
        "",
        "- **Interactive Mapper (drag pins & angles, edit notes, export JSON)**: [`photo_map.html`](./photo_map.html)",
        "- **Canonical Machine-Readable Coordinates**: [`photo_stations.json`](./photo_stations.json) (all positions in canonical `WP #3` feet; `yaw_deg` CCW from `+X` East)",
        f"- **Level 3 Key Plan ({by_plan['level3']} photos)**: [`plans/plan_level3.svg`](./plans/plan_level3.svg)",
        f"- **Mezzanine & Level 2 Key Plan ({by_plan['level2_mezz']} photos)**: [`plans/plan_level2_mezz.svg`](./plans/plan_level2_mezz.svg)",
        f"- **Exterior & Campus Key Plan ({by_plan['exterior']} photos)**: [`plans/plan_exterior.svg`](./plans/plan_exterior.svg)",
        "",
        "## Priority 3D Model Gaps Discovered From On-Site Photos",
        "",
        "These photos reveal concrete architectural details not yet captured (or simplified) in `ingetrazo_3d/`:",
        "",
        "1. **Lobby & Vestibule (`LV-01..LV-10`)**:",
        "   - **Vestibule 316** has **3 single bronze-framed glass doors** separated by narrow sidelights (currently modeled as 3 double-door pairs).",
        "   - **Lobby Coat Screen** is a **freestanding ~6.5-ft tall S-curved serpentine vertical birch-slat coat-rack island** on short feet (currently modeled as a straight floor-to-ceiling privacy screen).",
        "   - **Grid 4 Interior Glazed Screen** (`Y = -21.5 ft`) separates Main Lobby 317 from Entry Area 318 (currently missing), and Lobby walls are **white-painted running-bond brick** over a **dark-brown rectangular quarry-tile floor** with Aalto tiered concentric-ring ceiling fixtures.",
        "2. **Auditorium — Rare Book & Meeting Room 327 (`AU-01..AU-11`, `EX-05`, `EX-08`, `EX-09`)**:",
        "   - **Suspended Acoustic Ceiling** is an **open slatted-wood floating canopy** with curved dark divider ribs inside a white plaster perimeter soffit (not wall-to-wall undulating white plaster).",
        "   - **SE Stage Backdrop** is a **cantilevered, flared horizontal-wood-slat acoustic reflector shell** curving around the corner (not two flat 90° vertical hemlock walls), accompanied by a **rear EXIT door on the East wall**.",
        "   - **Wrapping Clerestory Ribbon Windows** with exterior vertical bronze louvers & geometric Aalto curtains run high along the **South, SW corner, and East** Auditorium walls (currently solid brick).",
        "   - **Curved AV Booth 328 Wall** is **tall vertical-batten birch paneling** with flush concealed rectangular projection hatches (not white plaster with an open glass ribbon slot); South & West walls are **vertical fluted/board-formed concrete**.",
        "3. **Entry Area 318, Control Desk & Public Catalogue 320 (`CD-01..CD-14`, `RF-01..RF-10`)**:",
        "   - **Control Desk** has a **smooth-bent birch veneer apron** (not vertical slats), wraps directly into the **3 carpeted entry steps**, and carries a **raised dark-bronze handrail on curved J-brackets**.",
        "   - **West Entry Wall** features a **punched rectangular aperture with 7 angled vertical birch louver fins** looking into Public Catalogue Rm 320 (`CD-09`); East Throat corner pier is wrapped in **curved vertical wood battens** (`CD-05`).",
        "   - **Control Desk Slatted Ceiling Drum** has a **recessed warm-white indirect uplight cove** around its outer curved rim (`RF-07`, `RF-09`) and chorded radial slat panels with slatted skylight collars (`RF-10`).",
        "   - **Public Catalogue 320** features the smooth **S-curved Squiggle Wall**, circular skylights + flush drum lights, and a **carpeted ADA ramp with triangular birch curb** rising to the West Corridor (`RF-03`, `RF-04`).",
        "4. **Mezzanine & Reading Room (`MZ-01..MZ-14`, `ST-01..ST-09`)**:",
        "   - **Mezzanine Outer Parapet** carries a **raised birch rail bar on metal standoffs** supporting the white mushroom lamp arms (`MZ-08`), and the **3-shelf curved Reference Bookwall** has **warm concealed under-soffit linear lighting** and turns a **90° L-corner** at the East end (`MZ-11`, `MZ-13`, `MZ-14`).",
        "   - **West Switchback Handrail** wraps continuously in a sculptural half-ring directly around the spirally-formed round concrete column (`MZ-09`, `MZ-10`).",
        "   - **Level 3 Radial Bookstacks** have **13-batten vertical birch end-caps** housing **olive-grey cantilevered steel shelving** (`ST-02`, `ST-03`); North perimeter carrels are **hooded birch carrel desks** beneath a **continuous warm under-sill cove light** (`ST-05`, `ST-06`).",
        "5. **Level 2 Enclosed Cubicles & Lower Rooms (`RB-01..RB-06`, `ST-10..ST-20`)**:",
        "   - **Level 2 North Perimeter (Rooms 225–244)** consists of **enclosed full-height birch-framed frosted-glass study cubicles** with clear glass clerestory transoms (`ST-10`, `ST-11` plaque `234`, `ST-12`), NOT open carrel alcoves; Level 2 stacks have **integrated top-mounted fluorescent light bars** (`ST-10`, `ST-16`).",
        "   - **Rare Books Room (`Rm 220`**, originally `Vertical File 220` on Sheet 04-a4, south of the West Mezzanine stair) is fitted with **floor-to-ceiling locked slatted-glass birch cabinetry** and a **custom back-to-back sloped slatted-birch display vitrine** (`RB-01..RB-06`).",
        "   - **East Flank Seminars (`214` Media Room & `216` Latin-X Collection)** have East louvered windows, patterned Aalto curtains, built-in birch media shelving / steel stacks, and an interior round column (`ST-13..ST-15`, `ST-18..ST-20` — *please confirm 214 vs. 216 room assignment on the interactive map!*).",
        "6. **Exterior & Campus Details (`EX-01..EX-24`)**:",
        "   - **South Entry Canopy** has an **egg-crate coffered louver grid soffit** (`EX-10`) and pergola columns are **cruciform painted steel cores clad in 4 beveled vertical timber staves** stopping ~10\" above square concrete plinths (`EX-12`, `EX-13`).",
        "   - **East Facade** includes the Auditorium East louvered clerestory + rear EXIT door/flagstone walk, partial-width Periodical Lounge louvers, **Level 2 Seminar horizontal louver ribbon**, and an **exterior concrete ramp descending to Level 2 East double doors** (`EX-03..EX-08`).",
        "   - **West Facade & Bluff** includes the **cantilevered West Wing service/receiving porch** (dark corner post, birch doors, Bindery window), **exterior concrete NW hillside stairs with tan pipe handrails**, Bay A-B **projecting bronze vertical clerestory fins**, dark-painted Level 1 concrete base, and the **Post-Knox Boiler House copper-roofed skylit terrace** (`EX-14..EX-18`).",
        "",
        "---",
        "",
        "## Complete Zone-by-Zone Camera Station Catalog",
        "",
    ]

    zones_order = list(ZONE_COLORS.keys())
    for zk in zones_order:
        z_st = [s for s in stations if s["zone"] == zk]
        if not z_st:
            continue
        lines.extend([
            f"### {ZONE_COLORS[zk][1]} — {len(z_st)} photos",
            "",
            "| ID | Photo | Time | Plan | WP #3 `(X, Y)` ft | Aim / FOV | Location & Notes | Model Gaps / Verification |",
            "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
        ])
        for s in z_st:
            conf_tag = "" if s["confidence"] == "high" else " *(verify)*"
            lines.append(
                f"| **{s['id']}** | [`{s['filename']}`](./{s['rel_path']}) | `{s['time']}` | `{s['plan']}` | "
                f"`({s['x_ft']:+.1f}, {s['y_ft']:+.1f})` | `{s['yaw_deg']:.0f}°` / `{s['fov_deg']:.0f}°` ({s['focal_35mm']}mm) | "
                f"**{s['location_label']}**{conf_tag} — {s['subject']} | {s['model_gaps']} |"
            )
        lines.append("")

    return "\n".join(lines)


def build_interactive_html(data: dict) -> str:
    # Build clean base-only SVGs (without baked static pins—JS renders interactive draggable pins!)
    base_svgs = {k: build_plan_svg(k, data["stations"], include_stations=False) for k in ("level3", "level2_mezz", "exterior")}
    stations_json_str = json.dumps(data, indent=2).replace("</", "<\\/")
    plan_configs_str = json.dumps(PLAN_CONFIGS)
    zone_colors_str = json.dumps(ZONE_COLORS)
    drawing_files_str = json.dumps(DRAWING_FILES)
    zone_sheets_str = json.dumps(ZONE_DEFAULT_SHEETS)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Site Visit Photo Floor-Plan Mapper (2026-11-20) — Mount Angel Abbey Library</title>
  <style>
    :root {{
      --bg: #0b1018;
      --panel: #111827;
      --panel-2: #172133;
      --border: #263449;
      --brass: #d8b384;
      --gold: #facc15;
      --text: #f1f5f9;
      --muted: #94a3b8;
      --ok: #34d399;
      --warn: #fb923c;
      --mono: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace;
      --sans: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      background: var(--bg);
      color: var(--text);
      font-family: var(--sans);
      height: 100vh;
      display: flex;
      flex-direction: column;
      overflow: hidden;
    }}
    header {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      padding: 10px 16px;
      background: var(--panel);
      border-bottom: 1px solid var(--border);
      flex-shrink: 0;
      flex-wrap: wrap;
    }}
    .brand h1 {{ font-size: 15px; font-weight: 700; color: #fef3c7; letter-spacing: 0.2px; }}
    .brand p {{ font-size: 11px; color: var(--muted); font-family: var(--mono); }}
    .tabs {{ display: flex; gap: 6px; align-items: center; flex-wrap: wrap; }}
    .tab-btn, .act-btn {{
      background: var(--panel-2);
      color: var(--text);
      border: 1px solid var(--border);
      border-radius: 6px;
      padding: 6px 11px;
      font-size: 12px;
      font-weight: 600;
      cursor: pointer;
      transition: all 0.14s ease;
    }}
    .tab-btn:hover, .act-btn:hover {{ border-color: var(--brass); }}
    .tab-btn.active {{ background: rgba(216,179,132,0.22); border-color: var(--gold); color: #fef08a; }}
    .act-btn.primary {{ background: rgba(234,179,8,0.2); border-color: var(--gold); color: #fef08a; }}
    .act-btn.ok {{ background: rgba(52,211,153,0.18); border-color: var(--ok); color: #a7f3d0; }}
    .pill {{
      font-family: var(--mono);
      font-size: 11px;
      padding: 4px 9px;
      border-radius: 999px;
      background: rgba(52,211,153,0.12);
      border: 1px solid rgba(52,211,153,0.35);
      color: #a7f3d0;
    }}

    .workspace {{
      display: grid;
      grid-template-columns: 270px 1fr 410px;
      flex: 1;
      min-height: 0;
    }}

    /* Left Sidebar */
    .sidebar {{
      background: var(--panel);
      border-right: 1px solid var(--border);
      display: flex;
      flex-direction: column;
      min-height: 0;
    }}
    .filters {{
      padding: 10px;
      border-bottom: 1px solid var(--border);
      display: flex;
      flex-direction: column;
      gap: 8px;
    }}
    .filters input, .filters select {{
      width: 100%;
      background: var(--bg);
      color: var(--text);
      border: 1px solid var(--border);
      border-radius: 5px;
      padding: 6px 8px;
      font-size: 12px;
    }}
    .zone-chips {{ display: flex; flex-wrap: wrap; gap: 4px; }}
    .chip {{
      font-family: var(--mono);
      font-size: 10px;
      padding: 3px 6px;
      border-radius: 4px;
      border: 1px solid var(--border);
      background: var(--bg);
      color: var(--muted);
      cursor: pointer;
    }}
    .chip.active {{ color: #0b1018; font-weight: 700; border-color: transparent; }}
    .photo-list {{
      flex: 1;
      overflow-y: auto;
      padding: 6px;
      display: flex;
      flex-direction: column;
      gap: 5px;
    }}
    .photo-item {{
      display: grid;
      grid-template-columns: 64px 1fr;
      gap: 8px;
      padding: 6px;
      border-radius: 6px;
      border: 1px solid transparent;
      background: var(--panel-2);
      cursor: pointer;
      align-items: center;
    }}
    .photo-item:hover {{ border-color: rgba(216,179,132,0.45); }}
    .photo-item.selected {{ border-color: var(--gold); background: rgba(234,179,8,0.12); }}
    .photo-item img {{
      width: 64px;
      height: 44px;
      object-fit: cover;
      border-radius: 4px;
      background: #000;
    }}
    .photo-item .meta-top {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      font-family: var(--mono);
      font-size: 11px;
      font-weight: 700;
    }}
    .photo-item .loc {{
      font-size: 11px;
      color: var(--muted);
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      margin-top: 2px;
    }}
    .badge-dot {{ display: inline-block; width: 7px; height: 7px; border-radius: 50%; margin-right: 4px; }}
    .v-mark {{ color: var(--ok); font-size: 11px; }}
    .c-warn {{ color: var(--warn); font-size: 10px; }}

    /* Center Map Canvas */
    .map-stage {{
      position: relative;
      background: #090e16;
      overflow: hidden;
      display: flex;
      flex-direction: column;
    }}
    .map-toolbar {{
      position: absolute;
      top: 10px;
      left: 10px;
      z-index: 10;
      display: flex;
      gap: 6px;
      align-items: center;
      background: rgba(17,24,39,0.9);
      padding: 6px 10px;
      border-radius: 8px;
      border: 1px solid var(--border);
      font-size: 11px;
      color: var(--muted);
    }}
    .map-toolbar label {{ display: inline-flex; align-items: center; gap: 4px; cursor: pointer; color: var(--text); }}
    .map-hint {{
      position: absolute;
      bottom: 10px;
      left: 10px;
      z-index: 10;
      background: rgba(17,24,39,0.88);
      border: 1px solid var(--border);
      border-radius: 6px;
      padding: 5px 10px;
      font-size: 11px;
      color: var(--muted);
      font-family: var(--mono);
    }}
    #svg-viewport {{
      width: 100%;
      height: 100%;
      cursor: grab;
      user-select: none;
    }}
    #svg-viewport.dragging-pan {{ cursor: grabbing; }}
    #svg-viewport svg {{ width: 100%; height: 100%; display: block; }}
    .pin-group {{ cursor: pointer; }}
    .pin-group.selected {{ cursor: move; }}
    .aim-handle {{ cursor: grab; }}

    /* Right Inspector */
    .inspector {{
      background: var(--panel);
      border-left: 1px solid var(--border);
      overflow-y: auto;
      padding: 12px 14px;
      display: flex;
      flex-direction: column;
      gap: 10px;
    }}
    .preview-box {{
      position: relative;
      background: #05070b;
      border: 1px solid var(--border);
      border-radius: 8px;
      overflow: hidden;
      cursor: zoom-in;
    }}
    .preview-box img {{
      width: 100%;
      max-height: 250px;
      object-fit: contain;
      display: block;
    }}
    .preview-cap {{
      position: absolute;
      bottom: 6px;
      right: 6px;
      background: rgba(11,16,24,0.85);
      border: 1px solid var(--border);
      border-radius: 4px;
      padding: 2px 6px;
      font-family: var(--mono);
      font-size: 10px;
      color: #fef3c7;
    }}
    .ins-head {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
    }}
    .ins-id {{ font-family: var(--mono); font-size: 16px; font-weight: 700; }}
    .ins-meta {{ font-family: var(--mono); font-size: 11px; color: var(--muted); }}
    .nav-row {{ display: flex; gap: 6px; align-items: center; }}
    .grid-2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }}
    .grid-3 {{ display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 6px; }}
    .field label {{
      display: block;
      font-size: 10px;
      font-weight: 600;
      text-transform: uppercase;
      letter-spacing: 0.6px;
      color: var(--muted);
      margin-bottom: 3px;
    }}
    .field input, .field select, .field textarea {{
      width: 100%;
      background: var(--bg);
      color: var(--text);
      border: 1px solid var(--border);
      border-radius: 5px;
      padding: 6px 8px;
      font-size: 12px;
      font-family: var(--sans);
    }}
    .field input[type="number"] {{ font-family: var(--mono); }}
    .field textarea {{ resize: vertical; min-height: 58px; line-height: 1.45; }}
    .gap-box {{
      background: rgba(251,146,60,0.08);
      border: 1px solid rgba(251,146,60,0.35);
      border-radius: 6px;
      padding: 8px;
    }}
    .gap-box label {{ color: #fdba74; }}

    /* Lightbox */
    #lightbox {{
      position: fixed;
      inset: 0;
      z-index: 999;
      background: rgba(5,8,14,0.94);
      display: none;
      align-items: center;
      justify-content: center;
      flex-direction: column;
      gap: 10px;
      padding: 20px;
    }}
    #lightbox.open {{ display: flex; }}
    #lightbox img {{ max-width: 95vw; max-height: 86vh; object-fit: contain; border-radius: 6px; border: 1px solid var(--border); }}
    #lightbox .lb-bar {{ display: flex; gap: 12px; align-items: center; font-family: var(--mono); font-size: 12px; color: #fef3c7; }}
  </style>
</head>
<body>
  <header>
    <div class="brand">
      <h1>Mount Angel Abbey Library — Site Visit Photo Mapper (2026-11-20)</h1>
      <p>Drag camera pins to move (X, Y) in WP #3 ft · Drag gold arrow tip to aim · Arrow keys to step</p>
    </div>
    <div class="tabs" id="plan-tabs">
      <button class="tab-btn active" data-plan="level3">Level 3 (<span id="cnt-level3">0</span>)</button>
      <button class="tab-btn" data-plan="level2_mezz">Mezzanine &amp; Level 2 (<span id="cnt-level2_mezz">0</span>)</button>
      <button class="tab-btn" data-plan="exterior">Exterior &amp; Campus (<span id="cnt-exterior">0</span>)</button>
    </div>
    <div class="tabs">
      <span class="pill" id="verified-pill">0 / 109 verified</span>
      <button class="act-btn" id="btn-load">Load JSON</button>
      <input type="file" id="file-load" accept=".json" style="display:none" />
      <button class="act-btn" id="btn-copy">Copy JSON</button>
      <button class="act-btn primary" id="btn-export">Export photo_stations.json</button>
    </div>
  </header>

  <div class="workspace">
    <aside class="sidebar">
      <div class="filters">
        <input type="search" id="search-input" placeholder="Filter ID, room, feature, gap..." />
        <select id="status-filter">
          <option value="all">All photos on this plan</option>
          <option value="unverified">Unverified only</option>
          <option value="verified">Verified only</option>
          <option value="medium">Needs check (medium confidence)</option>
        </select>
        <div class="zone-chips" id="zone-chips"></div>
      </div>
      <div class="photo-list" id="photo-list"></div>
    </aside>

    <main class="map-stage">
      <div class="map-toolbar">
        <button class="act-btn" id="btn-zin">+</button>
        <button class="act-btn" id="btn-zout">−</button>
        <button class="act-btn" id="btn-zreset">Reset View</button>
        <label><input type="checkbox" id="chk-all-cones" checked /> All FOV cones</label>
        <label><input type="checkbox" id="chk-labels" checked /> Labels</label>
      </div>
      <div id="svg-viewport"></div>
      <div class="map-hint" id="cursor-coords">WP #3: (0.0', 0.0') · Wheel to zoom · Drag background to pan</div>
    </main>

    <aside class="inspector" id="inspector">
      <div class="ins-head">
        <div>
          <div class="ins-id" id="ins-id">—</div>
          <div class="ins-meta" id="ins-meta">Select a photo</div>
        </div>
        <div class="nav-row">
          <button class="act-btn" id="btn-prev" title="Previous photo (Left Arrow)">←</button>
          <button class="act-btn" id="btn-next" title="Next photo (Right Arrow)">→</button>
          <button class="act-btn" id="btn-verify">Mark Verified</button>
        </div>
      </div>

      <div class="preview-box" id="preview-box" title="Click to view full 4000×2252 original">
        <img id="ins-img" src="" alt="" />
        <div class="preview-cap" id="ins-cap">Click for full-res</div>
      </div>

      <div class="grid-2">
        <div class="field">
          <label>Floor Plan</label>
          <select id="f-plan">
            <option value="level3">Level 3</option>
            <option value="level2_mezz">Mezzanine &amp; Level 2</option>
            <option value="exterior">Exterior &amp; Campus</option>
          </select>
        </div>
        <div class="field">
          <label>Confidence</label>
          <select id="f-conf">
            <option value="high">high</option>
            <option value="medium">medium (verify)</option>
            <option value="verify">needs correction</option>
          </select>
        </div>
      </div>

      <div class="grid-3">
        <div class="field"><label>X (ft, +E)</label><input type="number" step="0.5" id="f-x" /></div>
        <div class="field"><label>Y (ft, +N)</label><input type="number" step="0.5" id="f-y" /></div>
        <div class="field"><label>Yaw (° CCW)</label><input type="number" step="1" id="f-yaw" /></div>
      </div>

      <div class="field"><label>Level / Zone Tag</label><input type="text" id="f-level" /></div>
      <div class="field"><label>Camera Standing Location</label><input type="text" id="f-loc" /></div>
      <div class="field"><label>What Is Visible (Subject)</label><textarea id="f-subj"></textarea></div>
      <div class="field gap-box"><label>3D Model Gaps / Discrepancies</label><textarea id="f-gaps"></textarea></div>
      <div class="field">
        <label>Related Archival Drawing Sheets (click to inspect)</label>
        <div class="zone-chips" id="ins-sheets"></div>
      </div>
      <div class="field"><label>Your Review Notes / Corrections</label><textarea id="f-notes" placeholder="Add corrections or room notes here..."></textarea></div>

      <div style="display:flex;justify-content:space-between;align-items:center;padding-top:4px;">
        <a id="ins-open-raw" href="#" target="_blank" style="color:var(--brass);font-size:11px;font-family:var(--mono);">Open full JPEG ↗</a>
        <button class="act-btn" id="btn-reset-local" style="font-size:11px;">Discard localStorage edits</button>
      </div>
    </aside>
  </div>

  <div id="lightbox">
    <img id="lb-img" src="" alt="" />
    <div class="lb-bar">
      <span id="lb-title"></span>
      <button class="act-btn" id="lb-close">Close (Esc)</button>
    </div>
  </div>

  <template id="svg-level3">{base_svgs['level3']}</template>
  <template id="svg-level2_mezz">{base_svgs['level2_mezz']}</template>
  <template id="svg-exterior">{base_svgs['exterior']}</template>
  <script id="initial-data" type="application/json">{stations_json_str}</script>

  <script>
    const PLAN_CONFIGS = {plan_configs_str};
    const ZONE_COLORS = {zone_colors_str};
    const DRAWING_FILES = {drawing_files_str};
    const ZONE_DEFAULT_SHEETS = {zone_sheets_str};
    const STORAGE_KEY = 'mountangel_visit_20261120_v1';

    const initialData = JSON.parse(document.getElementById('initial-data').textContent);
    let data = structuredClone(initialData);
    try {{
      const saved = localStorage.getItem(STORAGE_KEY);
      if (saved) {{
        const parsed = JSON.parse(saved);
        if (parsed && Array.isArray(parsed.stations) && parsed.stations.length === initialData.stations.length) {{
          data = parsed;
        }}
      }}
    }} catch (e) {{}}

    let currentPlan = 'level3';
    let selectedId = data.stations.find(s => s.plan === currentPlan)?.id || data.stations[0].id;
    let activeZones = new Set();
    let viewBox = null;
    let dragState = null;

    const viewport = document.getElementById('svg-viewport');

    function saveLocal() {{
      try {{ localStorage.setItem(STORAGE_KEY, JSON.stringify(data)); }} catch (e) {{}}
      updateCounters();
    }}

    function getStation(id) {{
      return data.stations.find(s => s.id === id);
    }}

    function xyToSvg(cfg, x, y) {{
      return [cfg.ox + x * cfg.sc, cfg.oy - y * cfg.sc];
    }}

    function svgToXy(cfg, sx, sy) {{
      return [(sx - cfg.ox) / cfg.sc, (cfg.oy - sy) / cfg.sc];
    }}

    function fovPath(cfg, st, lenMult = 1.0) {{
      const [sx, sy] = xyToSvg(cfg, st.x_ft, st.y_ft);
      const half = Math.min(st.fov_deg, 110) * 0.5;
      const len = cfg.cone_len_ft * lenMult;
      const r1 = (st.yaw_deg - half) * Math.PI / 180;
      const r2 = (st.yaw_deg + half) * Math.PI / 180;
      const [p1x, p1y] = xyToSvg(cfg, st.x_ft + len * Math.cos(r1), st.y_ft + len * Math.sin(r1));
      const [p2x, p2y] = xyToSvg(cfg, st.x_ft + len * Math.cos(r2), st.y_ft + len * Math.sin(r2));
      const rPx = len * cfg.sc;
      return `M ${{sx.toFixed(1)}},${{sy.toFixed(1)}} L ${{p1x.toFixed(1)}},${{p1y.toFixed(1)}} A ${{rPx.toFixed(1)}},${{rPx.toFixed(1)}} 0 0,0 ${{p2x.toFixed(1)}},${{p2y.toFixed(1)}} Z`;
    }}

    function getFilteredStations() {{
      const q = document.getElementById('search-input').value.trim().toLowerCase();
      const status = document.getElementById('status-filter').value;
      return data.stations.filter(s => {{
        if (s.plan !== currentPlan) return false;
        if (activeZones.size > 0 && !activeZones.has(s.zone)) return false;
        if (status === 'verified' && !s.verified_by_user) return false;
        if (status === 'unverified' && s.verified_by_user) return false;
        if (status === 'medium' && s.confidence === 'high') return false;
        if (q) {{
          const blob = `${{s.id}} ${{s.filename}} ${{s.level_label}} ${{s.location_label}} ${{s.subject}} ${{s.model_gaps}} ${{s.user_notes}}`.toLowerCase();
          if (!blob.includes(q)) return false;
        }}
        return true;
      }});
    }}

    function updateCounters() {{
      for (const pk of ['level3', 'level2_mezz', 'exterior']) {{
        document.getElementById('cnt-' + pk).textContent = data.stations.filter(s => s.plan === pk).length;
      }}
      const v = data.stations.filter(s => s.verified_by_user).length;
      document.getElementById('verified-pill').textContent = `${{v}} / ${{data.stations.length}} verified`;
    }}

    function renderZoneChips() {{
      const container = document.getElementById('zone-chips');
      const zonesOnPlan = [...new Set(data.stations.filter(s => s.plan === currentPlan).map(s => s.zone))];
      container.innerHTML = '';
      for (const z of zonesOnPlan) {{
        const [col, label] = ZONE_COLORS[z];
        const btn = document.createElement('button');
        const active = activeZones.has(z);
        btn.className = 'chip' + (active ? ' active' : '');
        btn.textContent = label.split('(')[1].replace(')', '');
        btn.title = label;
        if (active) btn.style.background = col;
        else btn.style.borderColor = col + '66';
        btn.onclick = () => {{
          if (activeZones.has(z)) activeZones.delete(z); else activeZones.add(z);
          renderZoneChips();
          renderList();
          renderPins();
        }};
        container.appendChild(btn);
      }}
    }}

    function renderList() {{
      const list = document.getElementById('photo-list');
      const items = getFilteredStations();
      list.innerHTML = '';
      for (const st of items) {{
        const col = ZONE_COLORS[st.zone][0];
        const div = document.createElement('div');
        div.className = 'photo-item' + (st.id === selectedId ? ' selected' : '');
        div.innerHTML = `
          <img src="${{st.thumb_path}}" loading="lazy" alt="${{st.id}}" />
          <div style="min-width:0">
            <div class="meta-top">
              <span><span class="badge-dot" style="background:${{col}}"></span>${{st.id}}</span>
              <span>
                ${{st.confidence !== 'high' ? '<span class="c-warn">● check</span> ' : ''}}
                ${{st.verified_by_user ? '<span class="v-mark">✓</span>' : ''}}
              </span>
            </div>
            <div class="loc" title="${{st.location_label}}">${{st.location_label}}</div>
            <div class="loc" style="font-family:var(--mono);font-size:10px;">${{st.time}} · (${{st.x_ft.toFixed(0)}}, ${{st.y_ft.toFixed(0)}}) · ${{Math.round(st.yaw_deg)}}°</div>
          </div>`;
        div.onclick = () => selectStation(st.id, false);
        list.appendChild(div);
      }}
    }}

    function mountPlanSvg() {{
      const cfg = PLAN_CONFIGS[currentPlan];
      const tpl = document.getElementById('svg-' + currentPlan);
      viewport.innerHTML = tpl.innerHTML;
      const svg = viewport.querySelector('svg');
      viewBox = {{ x: 0, y: 0, w: cfg.w, h: cfg.h }};
      applyViewBox();

      const ns = 'http://www.w3.org/2000/svg';
      const gCones = document.createElementNS(ns, 'g');
      gCones.id = 'dyn-cones';
      const gPins = document.createElementNS(ns, 'g');
      gPins.id = 'dyn-pins';
      const gSel = document.createElementNS(ns, 'g');
      gSel.id = 'dyn-selected';
      svg.appendChild(gCones);
      svg.appendChild(gPins);
      svg.appendChild(gSel);

      attachSvgEvents(svg);
      renderPins();
    }}

    function applyViewBox() {{
      const svg = viewport.querySelector('svg');
      if (svg && viewBox) {{
        svg.setAttribute('viewBox', `${{viewBox.x.toFixed(2)}} ${{viewBox.y.toFixed(2)}} ${{viewBox.w.toFixed(2)}} ${{viewBox.h.toFixed(2)}}`);
      }}
    }}

    function clientToSvg(svg, clientX, clientY) {{
      const pt = svg.createSVGPoint();
      pt.x = clientX;
      pt.y = clientY;
      return pt.matrixTransform(svg.getScreenCTM().inverse());
    }}

    function renderPins() {{
      const svg = viewport.querySelector('svg');
      if (!svg) return;
      const cfg = PLAN_CONFIGS[currentPlan];
      const ns = 'http://www.w3.org/2000/svg';
      const gCones = svg.querySelector('#dyn-cones');
      const gPins = svg.querySelector('#dyn-pins');
      const gSel = svg.querySelector('#dyn-selected');
      gCones.innerHTML = '';
      gPins.innerHTML = '';
      gSel.innerHTML = '';

      const showAllCones = document.getElementById('chk-all-cones').checked;
      const showLabels = document.getElementById('chk-labels').checked;
      const items = getFilteredStations();
      const zoomScale = viewBox ? (viewBox.w / cfg.w) : 1.0;

      for (const st of items) {{
        const col = ZONE_COLORS[st.zone][0];
        const isSel = st.id === selectedId;
        const [sx, sy] = xyToSvg(cfg, st.x_ft, st.y_ft);

        if (showAllCones && !isSel) {{
          const p = document.createElementNS(ns, 'path');
          p.setAttribute('d', fovPath(cfg, st, 0.85));
          p.setAttribute('fill', col);
          p.setAttribute('fill-opacity', '0.10');
          p.setAttribute('stroke', col);
          p.setAttribute('stroke-opacity', '0.32');
          p.setAttribute('stroke-width', (0.8 * zoomScale).toFixed(2));
          p.style.cursor = 'pointer';
          p.onclick = (e) => {{ e.stopPropagation(); selectStation(st.id, true); }};
          gCones.appendChild(p);
        }}

        if (!isSel) {{
          const g = document.createElementNS(ns, 'g');
          g.setAttribute('class', 'pin-group');
          const rad = st.yaw_deg * Math.PI / 180;
          const aimLen = cfg.cone_len_ft * 0.36;
          const [tx, ty] = xyToSvg(cfg, st.x_ft + aimLen * Math.cos(rad), st.y_ft + aimLen * Math.sin(rad));

          const ln = document.createElementNS(ns, 'line');
          ln.setAttribute('x1', sx); ln.setAttribute('y1', sy);
          ln.setAttribute('x2', tx); ln.setAttribute('y2', ty);
          ln.setAttribute('stroke', col);
          ln.setAttribute('stroke-width', (1.4 * zoomScale).toFixed(2));
          g.appendChild(ln);

          const c = document.createElementNS(ns, 'circle');
          c.setAttribute('cx', sx); c.setAttribute('cy', sy);
          c.setAttribute('r', (4.4 * zoomScale).toFixed(2));
          c.setAttribute('fill', col);
          c.setAttribute('stroke', st.verified_by_user ? '#34d399' : '#0b1018');
          c.setAttribute('stroke-width', (1.5 * zoomScale).toFixed(2));
          g.appendChild(c);

          if (showLabels) {{
            const t = document.createElementNS(ns, 'text');
            t.setAttribute('x', sx + 6 * zoomScale);
            t.setAttribute('y', sy - 5 * zoomScale);
            t.setAttribute('fill', col);
            t.setAttribute('font-size', (9.5 * zoomScale).toFixed(1));
            t.setAttribute('font-family', 'monospace');
            t.setAttribute('font-weight', '700');
            t.setAttribute('paint-order', 'stroke');
            t.setAttribute('stroke', '#0b1018');
            t.setAttribute('stroke-width', (2.6 * zoomScale).toFixed(2));
            t.textContent = st.id;
            g.appendChild(t);
          }}
          g.onclick = (e) => {{ e.stopPropagation(); selectStation(st.id, true); }};
          gPins.appendChild(g);
        }}
      }}

      // Draw selected station on top with draggable pin + draggable aim handle!
      const sel = getStation(selectedId);
      if (sel && sel.plan === currentPlan) {{
        const col = ZONE_COLORS[sel.zone][0];
        const [sx, sy] = xyToSvg(cfg, sel.x_ft, sel.y_ft);
        const rad = sel.yaw_deg * Math.PI / 180;
        const handleDist = cfg.cone_len_ft * 1.15;
        const [hx, hy] = xyToSvg(cfg, sel.x_ft + handleDist * Math.cos(rad), sel.y_ft + handleDist * Math.sin(rad));

        const cone = document.createElementNS(ns, 'path');
        cone.setAttribute('d', fovPath(cfg, sel, 1.35));
        cone.setAttribute('fill', col);
        cone.setAttribute('fill-opacity', '0.26');
        cone.setAttribute('stroke', '#fef08a');
        cone.setAttribute('stroke-width', (1.5 * zoomScale).toFixed(2));
        gSel.appendChild(cone);

        const ray = document.createElementNS(ns, 'line');
        ray.setAttribute('x1', sx); ray.setAttribute('y1', sy);
        ray.setAttribute('x2', hx); ray.setAttribute('y2', hy);
        ray.setAttribute('stroke', '#fef08a');
        ray.setAttribute('stroke-width', (2.2 * zoomScale).toFixed(2));
        ray.setAttribute('stroke-dasharray', `${{(4 * zoomScale).toFixed(1)}} ${{(2.5 * zoomScale).toFixed(1)}}`);
        gSel.appendChild(ray);

        // Draggable Aim Handle
        const aim = document.createElementNS(ns, 'circle');
        aim.setAttribute('cx', hx); aim.setAttribute('cy', hy);
        aim.setAttribute('r', (6.5 * zoomScale).toFixed(2));
        aim.setAttribute('fill', '#facc15');
        aim.setAttribute('stroke', '#0b1018');
        aim.setAttribute('stroke-width', (1.8 * zoomScale).toFixed(2));
        aim.setAttribute('class', 'aim-handle');
        aim.onmousedown = (e) => {{
          e.stopPropagation();
          dragState = {{ mode: 'aim', station: sel }};
        }};
        gSel.appendChild(aim);

        // Draggable Camera Pin
        const pin = document.createElementNS(ns, 'circle');
        pin.setAttribute('cx', sx); pin.setAttribute('cy', sy);
        pin.setAttribute('r', (7.8 * zoomScale).toFixed(2));
        pin.setAttribute('fill', col);
        pin.setAttribute('stroke', '#ffffff');
        pin.setAttribute('stroke-width', (2.4 * zoomScale).toFixed(2));
        pin.setAttribute('class', 'pin-group selected');
        pin.onmousedown = (e) => {{
          e.stopPropagation();
          dragState = {{ mode: 'pin', station: sel }};
        }};
        gSel.appendChild(pin);

        const lbl = document.createElementNS(ns, 'text');
        lbl.setAttribute('x', sx);
        lbl.setAttribute('y', sy - 11 * zoomScale);
        lbl.setAttribute('text-anchor', 'middle');
        lbl.setAttribute('fill', '#fef08a');
        lbl.setAttribute('font-size', (12 * zoomScale).toFixed(1));
        lbl.setAttribute('font-family', 'monospace');
        lbl.setAttribute('font-weight', '700');
        lbl.setAttribute('paint-order', 'stroke');
        lbl.setAttribute('stroke', '#0b1018');
        lbl.setAttribute('stroke-width', (3.5 * zoomScale).toFixed(2));
        lbl.textContent = `${{sel.id}} (${{sel.x_ft.toFixed(1)}}', ${{sel.y_ft.toFixed(1)}}' · ${{Math.round(sel.yaw_deg)}}°)`;
        gSel.appendChild(lbl);
      }}
    }}

    function attachSvgEvents(svg) {{
      svg.onwheel = (e) => {{
        e.preventDefault();
        const cfg = PLAN_CONFIGS[currentPlan];
        const pt = clientToSvg(svg, e.clientX, e.clientY);
        const factor = e.deltaY < 0 ? 0.84 : 1.19;
        const nw = Math.max(cfg.w / 8, Math.min(cfg.w * 1.4, viewBox.w * factor));
        const nh = nw * (cfg.h / cfg.w);
        const rx = (pt.x - viewBox.x) / viewBox.w;
        const ry = (pt.y - viewBox.y) / viewBox.h;
        viewBox.x = pt.x - rx * nw;
        viewBox.y = pt.y - ry * nh;
        viewBox.w = nw;
        viewBox.h = nh;
        applyViewBox();
        renderPins();
      }};

      svg.onmousedown = (e) => {{
        if (dragState) return;
        dragState = {{
          mode: 'pan',
          startClient: [e.clientX, e.clientY],
          startVb: {{ ...viewBox }},
        }};
        viewport.classList.add('dragging-pan');
      }};

      window.onmousemove = (e) => {{
        const curSvg = viewport.querySelector('svg');
        if (!curSvg) return;
        const cfg = PLAN_CONFIGS[currentPlan];
        const pt = clientToSvg(curSvg, e.clientX, e.clientY);
        const [wx, wy] = svgToXy(cfg, pt.x, pt.y);
        document.getElementById('cursor-coords').textContent =
          `WP #3: (${{wx.toFixed(1)}}', ${{wy.toFixed(1)}}') · Wheel to zoom · Drag pin to move · Drag gold dot to aim`;

        if (!dragState) return;
        if (dragState.mode === 'pan') {{
          const rect = curSvg.getBoundingClientRect();
          const dx = (e.clientX - dragState.startClient[0]) * (dragState.startVb.w / rect.width);
          const dy = (e.clientY - dragState.startClient[1]) * (dragState.startVb.h / rect.height);
          viewBox.x = dragState.startVb.x - dx;
          viewBox.y = dragState.startVb.y - dy;
          applyViewBox();
        }} else if (dragState.mode === 'pin') {{
          dragState.station.x_ft = Math.round(wx * 2) / 2;
          dragState.station.y_ft = Math.round(wy * 2) / 2;
          renderInspector(dragState.station);
          renderPins();
        }} else if (dragState.mode === 'aim') {{
          const ang = Math.atan2(wy - dragState.station.y_ft, wx - dragState.station.x_ft) * 180 / Math.PI;
          dragState.station.yaw_deg = Math.round(((ang % 360) + 360) % 360);
          renderInspector(dragState.station);
          renderPins();
        }}
      }};

      window.onmouseup = () => {{
        if (dragState && (dragState.mode === 'pin' || dragState.mode === 'aim')) {{
          saveLocal();
          renderList();
        }}
        dragState = null;
        viewport.classList.remove('dragging-pan');
      }};
    }}

    function renderInspector(st) {{
      if (!st) return;
      const col = ZONE_COLORS[st.zone][0];
      document.getElementById('ins-id').innerHTML = `<span style="color:${{col}}">${{st.id}}</span> · ${{st.filename}}`;
      document.getElementById('ins-meta').textContent = `${{st.datetime}} · ${{st.focal_35mm}}mm (${{st.fov_deg}}° FOV) · ${{st.orientation}} · pitch: ${{st.pitch}}`;
      document.getElementById('ins-img').src = st.thumb_path;
      document.getElementById('ins-cap').textContent = `${{st.width}}×${{st.height}} · Click to enlarge`;
      document.getElementById('ins-open-raw').href = st.rel_path;
      document.getElementById('f-plan').value = st.plan;
      document.getElementById('f-conf').value = st.confidence;
      document.getElementById('f-x').value = st.x_ft;
      document.getElementById('f-y').value = st.y_ft;
      document.getElementById('f-yaw').value = st.yaw_deg;
      document.getElementById('f-level').value = st.level_label;
      document.getElementById('f-loc').value = st.location_label;
      document.getElementById('f-subj').value = st.subject;
      document.getElementById('f-gaps').value = st.model_gaps;
      document.getElementById('f-notes').value = st.user_notes || '';
      const vb = document.getElementById('btn-verify');
      vb.textContent = st.verified_by_user ? '✓ Verified' : 'Mark Verified';
      vb.className = 'act-btn' + (st.verified_by_user ? ' ok' : '');

      const shBox = document.getElementById('ins-sheets');
      shBox.innerHTML = '';
      const sheets = (st.related_sheets && st.related_sheets.length) ? st.related_sheets : (ZONE_DEFAULT_SHEETS[st.zone] || []);
      for (const sid of sheets) {{
        const entry = DRAWING_FILES[sid];
        if (!entry) continue;
        const [fname, title] = entry;
        const b = document.createElement('button');
        b.className = 'chip';
        b.style.borderColor = '#d8b38488';
        b.style.color = '#fef3c7';
        b.textContent = sid.toUpperCase();
        b.title = `${{sid.toUpperCase()}}: ${{title}}`;
        b.onclick = () => {{
          document.getElementById('lb-img').src = `../../../docs/drawings/${{fname}}`;
          document.getElementById('lb-title').textContent = `Archival Sheet ${{sid.toUpperCase()}} — ${{title}}`;
          lb.classList.add('open');
        }};
        shBox.appendChild(b);
      }}
    }}

    function selectStation(id, scrollList = true) {{
      const st = getStation(id);
      if (!st) return;
      selectedId = id;
      if (st.plan !== currentPlan) {{
        switchPlan(st.plan, id);
        return;
      }}
      renderInspector(st);
      renderList();
      renderPins();
      if (scrollList) {{
        const el = document.querySelector('.photo-item.selected');
        if (el) el.scrollIntoView({{ block: 'nearest' }});
      }}
    }}

    function switchPlan(planKey, keepId = null) {{
      currentPlan = planKey;
      activeZones.clear();
      document.querySelectorAll('#plan-tabs .tab-btn').forEach(b => {{
        b.classList.toggle('active', b.dataset.plan === planKey);
      }});
      const onPlan = data.stations.filter(s => s.plan === planKey);
      if (keepId && onPlan.some(s => s.id === keepId)) {{
        selectedId = keepId;
      }} else if (onPlan.length > 0) {{
        selectedId = onPlan[0].id;
      }}
      renderZoneChips();
      mountPlanSvg();
      renderList();
      renderInspector(getStation(selectedId));
    }}

    // Bind controls
    document.querySelectorAll('#plan-tabs .tab-btn').forEach(b => {{
      b.onclick = () => switchPlan(b.dataset.plan);
    }});
    document.getElementById('search-input').oninput = () => {{ renderList(); renderPins(); }};
    document.getElementById('status-filter').onchange = () => {{ renderList(); renderPins(); }};
    document.getElementById('chk-all-cones').onchange = renderPins;
    document.getElementById('chk-labels').onchange = renderPins;

    document.getElementById('btn-zin').onclick = () => {{
      const cfg = PLAN_CONFIGS[currentPlan];
      const cx = viewBox.x + viewBox.w / 2, cy = viewBox.y + viewBox.h / 2;
      viewBox.w = Math.max(cfg.w / 8, viewBox.w * 0.78);
      viewBox.h = viewBox.w * (cfg.h / cfg.w);
      viewBox.x = cx - viewBox.w / 2; viewBox.y = cy - viewBox.h / 2;
      applyViewBox(); renderPins();
    }};
    document.getElementById('btn-zout').onclick = () => {{
      const cfg = PLAN_CONFIGS[currentPlan];
      const cx = viewBox.x + viewBox.w / 2, cy = viewBox.y + viewBox.h / 2;
      viewBox.w = Math.min(cfg.w * 1.4, viewBox.w * 1.28);
      viewBox.h = viewBox.w * (cfg.h / cfg.w);
      viewBox.x = cx - viewBox.w / 2; viewBox.y = cy - viewBox.h / 2;
      applyViewBox(); renderPins();
    }};
    document.getElementById('btn-zreset').onclick = () => {{
      const cfg = PLAN_CONFIGS[currentPlan];
      viewBox = {{ x: 0, y: 0, w: cfg.w, h: cfg.h }};
      applyViewBox(); renderPins();
    }};

    function bindField(elId, key, parseFn = v => v, reRenderPlan = false) {{
      document.getElementById(elId).oninput = (e) => {{
        const st = getStation(selectedId);
        if (!st) return;
        st[key] = parseFn(e.target.value);
        saveLocal();
        if (reRenderPlan) {{
          if (key === 'plan') switchPlan(st.plan, st.id);
          else {{ renderPins(); renderList(); }}
        }}
      }};
    }}
    bindField('f-plan', 'plan', v => v, true);
    bindField('f-conf', 'confidence', v => v, true);
    bindField('f-x', 'x_ft', v => parseFloat(v) || 0, true);
    bindField('f-y', 'y_ft', v => parseFloat(v) || 0, true);
    bindField('f-yaw', 'yaw_deg', v => ((parseFloat(v) || 0) % 360 + 360) % 360, true);
    bindField('f-level', 'level_label');
    bindField('f-loc', 'location_label', v => v, true);
    bindField('f-subj', 'subject');
    bindField('f-gaps', 'model_gaps');
    bindField('f-notes', 'user_notes');

    document.getElementById('btn-verify').onclick = () => {{
      const st = getStation(selectedId);
      if (!st) return;
      st.verified_by_user = !st.verified_by_user;
      if (st.verified_by_user) st.confidence = 'high';
      saveLocal();
      renderInspector(st);
      renderList();
      renderPins();
    }};

    function stepPhoto(delta) {{
      const items = getFilteredStations();
      if (!items.length) return;
      const idx = items.findIndex(s => s.id === selectedId);
      const next = items[(idx + delta + items.length) % items.length];
      selectStation(next.id, true);
    }}
    document.getElementById('btn-prev').onclick = () => stepPhoto(-1);
    document.getElementById('btn-next').onclick = () => stepPhoto(1);

    // Lightbox for full 4000x2252 photo
    const lb = document.getElementById('lightbox');
    document.getElementById('preview-box').onclick = () => {{
      const st = getStation(selectedId);
      if (!st) return;
      document.getElementById('lb-img').src = st.rel_path;
      document.getElementById('lb-title').textContent = `${{st.id}} · ${{st.filename}} — ${{st.location_label}}`;
      lb.classList.add('open');
    }};
    document.getElementById('lb-close').onclick = () => lb.classList.remove('open');
    lb.onclick = (e) => {{ if (e.target === lb) lb.classList.remove('open'); }};

    window.addEventListener('keydown', (e) => {{
      if (e.key === 'Escape') lb.classList.remove('open');
      if (['INPUT', 'TEXTAREA', 'SELECT'].includes(document.activeElement.tagName)) return;
      if (e.key === 'ArrowLeft') stepPhoto(-1);
      if (e.key === 'ArrowRight') stepPhoto(1);
      if (e.key === 'v' || e.key === 'V') document.getElementById('btn-verify').click();
    }});

    document.getElementById('btn-export').onclick = () => {{
      const blob = new Blob([JSON.stringify(data, null, 2) + '\\n'], {{ type: 'application/json' }});
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'photo_stations.json';
      a.click();
      URL.revokeObjectURL(url);
    }};
    document.getElementById('btn-copy').onclick = async () => {{
      await navigator.clipboard.writeText(JSON.stringify(data, null, 2));
      const b = document.getElementById('btn-copy');
      b.textContent = 'Copied!';
      setTimeout(() => b.textContent = 'Copy JSON', 1400);
    }};
    document.getElementById('btn-load').onclick = () => document.getElementById('file-load').click();
    document.getElementById('file-load').onchange = async (e) => {{
      const f = e.target.files[0];
      if (!f) return;
      const parsed = JSON.parse(await f.text());
      if (parsed && Array.isArray(parsed.stations)) {{
        data = parsed;
        saveLocal();
        switchPlan(currentPlan);
      }}
    }};
    document.getElementById('btn-reset-local').onclick = () => {{
      if (!confirm('Discard unsaved localStorage edits and reload embedded photo_stations.json?')) return;
      localStorage.removeItem(STORAGE_KEY);
      data = structuredClone(initialData);
      updateCounters();
      switchPlan(currentPlan);
    }};

    updateCounters();
    const urlParams = new URLSearchParams(window.location.search);
    const reqPlan = urlParams.get('plan');
    const reqStation = urlParams.get('station');
    const reqSheet = urlParams.get('sheet');
    if (urlParams.get('allcones') === '1') {{
      document.getElementById('chk-all-cones').checked = true;
    }}
    const initPlan = (reqPlan && PLAN_CONFIGS[reqPlan]) ? reqPlan : 'level3';
    switchPlan(initPlan, reqStation || null);
    if (reqStation) {{
      selectStation(reqStation, true);
    }}
    if (reqSheet && DRAWING_FILES[reqSheet.toLowerCase()]) {{
      const [sfname, stitle] = DRAWING_FILES[reqSheet.toLowerCase()];
      document.getElementById('lb-img').src = `../../../docs/drawings/${{sfname}}`;
      document.getElementById('lb-title').textContent = `Archival Sheet ${{reqSheet.toUpperCase()}} — ${{stitle}}`;
      lb.classList.add('open');
    }}
  </script>
</body>
</html>
"""


def main() -> None:
    data = json.loads(STATIONS_JSON.read_text(encoding="utf-8"))
    PLANS_DIR.mkdir(parents=True, exist_ok=True)

    for plan_key in ("level3", "level2_mezz", "exterior"):
        svg_str = build_plan_svg(plan_key, data["stations"], include_stations=True)
        out_svg = PLANS_DIR / f"plan_{plan_key}.svg"
        out_svg.write_text(svg_str, encoding="utf-8")
        print(f"Wrote {out_svg} ({len(svg_str):,} bytes)")

    guide_md = build_photo_guide_md(data)
    guide_path = VISIT_DIR / "PHOTO_GUIDE.md"
    guide_path.write_text(guide_md, encoding="utf-8")
    print(f"Wrote {guide_path} ({len(guide_md):,} bytes)")

    html_str = build_interactive_html(data)
    html_path = VISIT_DIR / "photo_map.html"
    html_path.write_text(html_str, encoding="utf-8")
    print(f"Wrote {html_path} ({len(html_str):,} bytes)")


if __name__ == "__main__":
    main()
