#!/usr/bin/env python3
"""Render the 2560x1440 @ 30.00 fps QHD 'Making Of' Documentary for Mount Angel Abbey Library.

Zero Blender rendering — assembles 57 lively, detail-focused cut scenes directly from
existing archival drawings, field photos, git-history static photo-match plates, live
QHD film clips, animated Before/After wipes, and live technical infographics, synchronized
frame-for-frame to `making_of_master.wav` (`306.0 s`, 120 BPM D-modal score + Argon III-C).

Usage:
    # 1. Render 10 diagnostic QHD plates + YouTube thumbnail (~5s) for visual inspection
    uv run --offline --no-project --with numpy --with pillow python3 videos/making_of/render_making_of.py --keyframes-only

    # 2. Render all 8 acts & assemble final QHD master MP4
    uv run --offline --no-project --with numpy --with pillow python3 videos/making_of/render_making_of.py
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import graphics as G
import numpy as np
from PIL import Image

MAKING_DIR = Path(__file__).resolve().parent
EVO_DIR = MAKING_DIR.parent / "evolution"
if str(EVO_DIR) not in sys.path:
    sys.path.insert(0, str(EVO_DIR))

import render_evolution as EVO

REPO = MAKING_DIR.parent.parent
STATIC = REPO / "docsrc" / "_static"
GIT_HIST = MAKING_DIR / "frames" / "git_history"
ARTIFACT_DIR = Path("/home/phi/.gemini/antigravity/brain/4768df74-1748-4fc0-a58b-24739213ea5d")
FABRICA_STATIC = Path("/home/phi/PROJECTS/phiarchitect/fabrica/docsrc/_static/mount-angel-site")

_EVO_MANIFEST_CACHE: dict[str, Any] | None = None


def _get_evo_manifest() -> dict[str, Any]:
    global _EVO_MANIFEST_CACHE
    if _EVO_MANIFEST_CACHE is None:
        _EVO_MANIFEST_CACHE = json.loads((EVO_DIR / "evolution_manifest.json").read_text(encoding="utf-8"))
    return _EVO_MANIFEST_CACHE

FPS = 30
FFMPEG = "/usr/bin/ffmpeg"
FFPROBE = "/usr/bin/ffprobe"


def _p(path: Path) -> Path:
    if not path.exists():
        raise FileNotFoundError(f"Missing Making Of visual asset: {path}")
    return path


def build_storyboard() -> list[dict[str, Any]]:
    """Return all 8 Acts (exact durations summing to 306.0 s) & 57 lively detail cut scenes."""
    s00_verify = ARTIFACT_DIR / "scratch/scene00_broad_pbr_verify/scene00_dawn_arrival_broad_beats/frames"
    s00_flicker = ARTIFACT_DIR / "scratch/scene00_flicker_test/scene00_dawn_arrival_broad/frames"
    dir_shot = ARTIFACT_DIR / "browser_evidence/0be964a8-f8f3-4be4-b079-8cf3498b4916/final_step_40.png"
    colab_shot = ARTIFACT_DIR / "browser_evidence/f58eb10a-a42b-4a3d-9042-11e2fae73e2f/final_step_87.png"

    vid_s01 = REPO / "videos/unfolding_blender/scene01_entrance_qhd_master.mp4"
    vid_broll = REPO / "videos/unfolding_blender/broll_montage_qhd_master.mp4"
    vid_s00 = REPO / "videos/unfolding_blender/scene00_dawn_arrival_qhd_master.mp4"
    vid_sec_cyc = REPO / "videos/unfolding_blender/scene03_section_longitudinal_qhd_master.mp4"
    vid_sec_web = REPO / "videos/unfolding/seg05_section_of_light/seg05_section_of_light.mp4"
    vid_conc_web = REPO / "videos/unfolding/seg03_concrete_genesis/seg03_concrete_genesis.mp4"
    vid_solstice = REPO / "videos/sun_study/course_of_light_jun21_24h_qhd_1441f_native30fps.mp4"

    return [
        # =====================================================================
        # ACT 01 — COLD OPEN (28.0 s) — Clause-Synced to c01 (1.4-11.9s) & c02 (12.6-26.6s)
        # =====================================================================
        {
            "id": "act01_cold_open",
            "duration": 28.0,
            "cuts": [
                {
                    # 0.0-5.8s | c01 clause 1 (1.4-5.5s): "daylight pours down Alvar Aalto's curved scoop..."
                    "type": "video_clip",
                    "dur": 5.8,
                    "src": vid_s01,
                    "start": 26.0,
                    "badge": "MAKING OF · MOUNT ANGEL ABBEY LIBRARY",
                    "title": "Alvar Aalto's Curved North Daylight Scoop",
                    "sub": "Path-traced Blender 5.2 Cycles · Reconstructed strictly from executable Python",
                    "tag": "2560×1440 QHD",
                },
                {
                    # 5.8-9.2s | c01 clause 2 (6.0-8.8s): "...washes across three stories of buff brick..."
                    "type": "plate",
                    "dur": 3.4,
                    "src": s00_flicker / "frame_0785.png",
                    "fit": "cover",
                    "zoom_a": 1.00,
                    "zoom_b": 1.06,
                    "badge": "COLD OPEN · THREE STORIES OF BUFF BRICK",
                    "title": "Cantilevered North Fan Facade & Curved Daylight Scoop",
                    "sub": "Running-bond buff brick, Oregon hemlock louvers & stepped concrete piers",
                },
                {
                    # 9.2-12.4s | c01 clause 3 (9.4-11.8s): "...and opens out over the Willamette Valley."
                    "type": "plate",
                    "dur": 3.2,
                    "src": ARTIFACT_DIR / "broad_site_lookdev_04.png",
                    "fit": "cover",
                    "zoom_a": 1.00,
                    "zoom_b": 1.06,
                    "badge": "COLD OPEN · PHASE 2 BROAD SITE",
                    "title": "Mount Angel Butte Opening Out Over the Willamette Valley",
                    "sub": "1 m DOGAMI LiDAR Butte · 29 surveyed buildings · 1,039 instanced trees · 18 km apron",
                },
                {
                    # 12.4-14.8s | c02 clause 1a (12.6-14.8s): "Every brick..."
                    "type": "plate",
                    "dur": 2.4,
                    "src": s00_verify / "frame_0008.png",
                    "fit": "cover",
                    "zoom_a": 1.00,
                    "zoom_b": 1.05,
                    "badge": "COLD OPEN · BUILT FROM CODE",
                    "title": "Running-Bond Buff Brick, Brushed-Bronze Canopy & Conical Skylights",
                    "sub": "Every mortar joint, louver & canopy beam generated parametrically in Python",
                },
                {
                    # 14.8-17.6s | c02 clause 1b (14.8-17.2s): "...rail, and beam you see here was built from code."
                    "type": "video_clip",
                    "dur": 2.8,
                    "src": vid_s01,
                    "start": 22.0,
                    "badge": "COLD OPEN · PARAMETRIC PRECISION",
                    "title": "Curved Mezzanine Rail, Radial Beams & Sunken Reading Well",
                    "sub": "Single Python scene graph driving native .igz BIM, WebGL2 & Cycles",
                },
                {
                    # 17.6-20.6s | c02 clause 2 (18.1-20.2s): "The real question wasn't how to render it—"
                    "type": "video_clip",
                    "dur": 3.0,
                    "src": vid_broll,
                    "start": 30.5,
                    "badge": "COLD OPEN · BEYOND RENDERING",
                    "title": "Physical AgX Daylight Across Birch, Linoleum & Plaster",
                    "sub": "Path tracing is only as truthful as the architectural data underneath it",
                },
                {
                    # 20.6-28.0s | c02 clause 3 (20.9-26.5s): "...how to establish the exact information..."
                    "type": "title_card",
                    "dur": 7.4,
                    "src": STATIC / "renders/flagship_v1_hero.jpg",
                    "kicker": "THE CENTRAL QUESTION",
                    "headline": "How do you establish the exact information\nneeded to pull a building together?",
                    "subline": "Archival scans · Field photos · Parametric CAD · Public LiDAR · Beat-synced music",
                },
            ],
        },
        # =====================================================================
        # ACT 02 — ACT I: FUZZY DRAWINGS & WORKING POINTS (34.0 s)
        # =====================================================================
        {
            "id": "act02_fuzzy_drawings",
            "duration": 34.0,
            "cuts": [
                {
                    "type": "plate",
                    "dur": 4.0,
                    "src": STATIC / "drawings/06-a6_gm-1149x700.jpg",
                    "fit": "contain",
                    "zoom_a": 1.04,
                    "zoom_b": 1.16,
                    "badge": "ACT I · FUZZY DRAWINGS & A FEW PHOTOS",
                    "title": "Day 1 — Low-Resolution Scans of 1967 Construction Sheets",
                    "sub": "Sheet 06-A6 Level 3 Plan · 1149×700 px scan · Illegible radial callouts",
                    "tag": "DAY 1 · 1967 INK",
                },
                {
                    "type": "plate",
                    "dur": 3.5,
                    "src": STATIC / "drawings/13-a13_gm-1150x700.jpg",
                    "fit": "contain",
                    "zoom_a": 1.02,
                    "zoom_b": 1.12,
                    "badge": "ACT I · ARCHIVAL SECTIONS",
                    "title": "Transverse Section Scan — Curves, Slopes & Mezzanine Drop",
                    "sub": "Sheet 13-A13 · Reconstructing 3D elevations from low-contrast scans",
                },
                {
                    "type": "split_pair",
                    "dur": 3.5,
                    "left": STATIC / "photos/campus_quad_aerial.jpg",
                    "right": STATIC / "photos/control_glass_wide.jpg",
                    "left_lbl": "EARLY AERIAL REFERENCE",
                    "right_lbl": "EARLY INTERIOR REFERENCE",
                    "badge": "ACT I · HANDFUL OF PHOTOS",
                    "title": "Only a Few Archival Reference Photographs to Start",
                    "sub": "Clues for roof tiers, brick palette, skylight scoop & glazed circulation throat",
                },
                {
                    "type": "split_pair",
                    "dur": 4.5,
                    "left": STATIC / "freecad-blockout/mount_angel.png",
                    "right": STATIC / "freecad-blockout/mount_angel_top.png",
                    "left_lbl": "SEPT 2026 · FREECAD BLOCKOUT",
                    "right_lbl": "FIRST PARAMETRIC FAN PLAN",
                    "badge": "ACT I · FIRST PROTOTYPE",
                    "title": "First Headless Parametric Massing in FreeCAD",
                    "sub": "Commit a244e26 · Proving the stepped hillside & radiating fan concept",
                    "tag": "v0.1 · FREECAD",
                },
                {
                    "type": "wipe",
                    "dur": 6.0,
                    "left": STATIC / "code/calib_plan06_before.jpg",
                    "right": STATIC / "code/calib_plan06_after.jpg",
                    "left_lbl": "BEFORE · UNCALIBRATED",
                    "right_lbl": "AFTER · WP #3A–#10 LOCKED",
                    "badge": "ACT I · POLYCENTRIC WORKING POINTS",
                    "title": "Projecting Vector SVG Overlays Directly Over Aalto's Ink",
                    "sub": "Working Points #3A, #4–#10 locked to Reference North (+26.81° NNE)",
                    "tag": "SVG PROOF",
                },
                {
                    "type": "plate",
                    "dur": 3.5,
                    "src": STATIC / "code/calib_sec13_after.jpg",
                    "fit": "contain",
                    "zoom_a": 1.00,
                    "zoom_b": 1.06,
                    "badge": "ACT I · SECTION REGISTRATION",
                    "title": "Vertical Elevation Lock — Level 1 (-28'-6\") to Roof Scoop",
                    "sub": "Sheet 13-A13 calibrated to sub-pixel tolerance before 3D extrusion",
                },
                {
                    "type": "timelapse",
                    "dur": 6.5,
                    "badge": "ACT I · CUT-AND-TRY CONVERGENCE",
                    "title": "Seven-Pass Convergence of Aalto's Irregular H-Columns",
                    "sub": "Rotating local coordinate grids along Rays B, C & D until 3D ink locked",
                    "steps": [
                        (STATIC / "code/hcol_1_grid.png", "PASS 1 · GRID", "Measuring Grid Over Ink"),
                        (STATIC / "code/hcol_2_v1.png", "PASS 2 · V1", "Initial Test Polygon"),
                        (STATIC / "code/hcol_3_v4.png", "PASS 3 · V4", "Asymmetric Flange Fit"),
                        (STATIC / "code/hcol_4_v7.png", "PASS 4 · V7", "Sub-Pixel Ink Lock"),
                        (STATIC / "code/hcol_5_plan_bcd.png", "PASS 5 · RAYS B/C/D", "All 3 Perimeter H-Columns"),
                        (STATIC / "code/hcol_6_3d_early.jpg", "PASS 6 · 3D EXTRUSION", "Extruded Concrete Piers"),
                    ],
                    "fit": "contain",
                },
                {
                    "type": "plate",
                    "dur": 2.5,
                    "src": STATIC / "code/calib_roof07_after.jpg",
                    "fit": "contain",
                    "zoom_a": 1.00,
                    "zoom_b": 1.04,
                    "badge": "ACT I · ROOF REGISTRATION",
                    "title": "14 Conical Skylights & Daylight Scoop Locked on Sheet 07-A7",
                    "sub": "Every geometric datum proven in 2D SVG before moving into full 3D",
                },
            ],
        },
        # =====================================================================
        # ACT 03 — ACT II: ITERATING IN CODE & INGETRAZO MCP BRIDGE (36.0 s)
        # =====================================================================
        {
            "id": "act03_iterating_code",
            "duration": 36.0,
            "cuts": [
                {
                    "type": "infographic",
                    "kind": "mcp_bridge",
                    "dur": 6.5,
                    "stage1": STATIC / "code/stage1_cutaway.jpg",
                    "stage3": STATIC / "code/stage3_cutaway.jpg",
                },
                {
                    # 11 shared git commits stepped simultaneously across 4 locked QHD cameras!
                    "type": "evo_matrix_4up",
                    "dur": 7.0,
                },
                {
                    "type": "video_clip",
                    "dur": 5.0,
                    "src": vid_conc_web,
                    "start": 7.0,
                    "badge": "ACT II · CAPAS 2.0 ISOLATION",
                    "title": "Cross-Layer Concrete & Steel Structural Isolation",
                    "sub": "Every floor & column checked by core.solids.solid_report (unpaired == 0)",
                },
                {
                    "type": "wipe",
                    "dur": 4.0,
                    "left": STATIC / "code/catch2_roofstep_before.jpg",
                    "right": STATIC / "code/catch2_roofstep_after.jpg",
                    "left_lbl": "BEFORE · ROOF STEP CLASH",
                    "right_lbl": "AFTER · CLEAN STEPPED TIER",
                    "badge": "ACT II · LOCKED-CAMERA CATCH #1",
                    "title": "Catching Geometry Clashes Through Automated Camera Sweeps",
                    "sub": "Three-tier roof transition reconciled cleanly across Lobby, Fan & Auditorium",
                },
                {
                    "type": "wipe",
                    "dur": 4.0,
                    "left": STATIC / "code/catch3_audroof_before.jpg",
                    "right": STATIC / "code/catch3_audroof_after.jpg",
                    "left_lbl": "BEFORE · Z-FIGHTING",
                    "right_lbl": "AFTER · CLOSED-LOOP FIX",
                    "badge": "ACT II · LOCKED-CAMERA CATCH #2",
                    "title": "Eliminating Auditorium Roof Coplanar Z-Fighting (v0.4.1)",
                    "sub": "Closed-loop wall caps resolved topological bleed-through permanently",
                },
                {
                    "type": "wipe",
                    "dur": 4.0,
                    "left": STATIC / "code/catch4_parapet_before.jpg",
                    "right": STATIC / "code/catch4_parapet_after.jpg",
                    "left_lbl": "BEFORE · MISSING PARAPET",
                    "right_lbl": "AFTER · SHEET 18-A18 DET. 4",
                    "badge": "ACT II · LOCKED-CAMERA CATCH #3",
                    "title": "Continuous Brick Parapet Behind the Daylight Scoop Springing",
                    "sub": "Every catch fixed in Python source — zero manual GUI tweaks",
                },
                {
                    # 12 git commits + v1.0.0 Cycles AgX: early cones -> curved linoleum desk & mushroom lamps!
                    "type": "evo_camera",
                    "cam_id": "studio_04",
                    "dur": 5.5,
                    "fit": "cover",
                },
            ],
        },
        # =====================================================================
        # ACT 04 — ACT III: FIELD SURVEY & GIT PHOTO-MATCH TIME-LAPSE (44.0 s)
        # =====================================================================
        {
            "id": "act04_photo_match",
            "duration": 44.0,
            "cuts": [
                {
                    "type": "plate",
                    "dur": 3.5,
                    "src": STATIC / "field-survey/photo_map_level3.png",
                    "fit": "contain",
                    "zoom_a": 1.00,
                    "zoom_b": 1.06,
                    "badge": "ACT III · ON-SITE FIELD PHOTO SURVEY",
                    "title": "Hundreds of Field Photos Mapped to Exact EXIF Camera Stations",
                    "sub": "Level 3 Camera Station Map · Anchoring real observations to Working Points",
                    "tag": "v0.10.0 · SURVEY",
                },
                {
                    "type": "plate",
                    "dur": 2.5,
                    "src": STATIC / "field-survey/photo_map_exterior.png",
                    "fit": "contain",
                    "zoom_a": 1.00,
                    "zoom_b": 1.05,
                    "badge": "ACT III · EXTERIOR SURVEY",
                    "title": "Full Perimeter Walk — Retaining Walls, Stairs & Louver Fins",
                    "sub": "Reconciling 1967 architectural drawings against as-built Oregon reality",
                },
                {
                    "type": "split_pair",
                    "dur": 3.5,
                    "left": STATIC / "furniture/obs_03_stool60_photo.jpg",
                    "right": STATIC / "furniture/render_03_stool60.jpg",
                    "left_lbl": "FIELD PHOTO · 3 LEGS!",
                    "right_lbl": "v0.6.1 FIX · ARTEK STOOL 60",
                    "badge": "ACT III · MICRO-CRAFT CATCH",
                    "title": "Real Photos Catch Details Drawings Miss: 3-Legged Artek Stool 60",
                    "sub": "Bent birch L-legs & curved matte-black linoleum mezzanine workbench",
                },
                {
                    "type": "timelapse",
                    "dur": 3.5,
                    "badge": "ACT III · FIXTURE EVOLUTION",
                    "title": "Custom Parapet-Mounted Angled Mushroom Reading Lamps",
                    "sub": "Evolving from rough early cone placeholder to photo-matched luminaire",
                    "steps": [
                        (STATIC / "furniture/obs_01_early_cone.jpg", "EARLY MODEL", "Generic Cone Placeholder"),
                        (STATIC / "furniture/obs_01_lamp_photo.jpg", "FIELD PHOTO", "Actual Angled-Arm Mushroom Lamp"),
                        (STATIC / "furniture/render_01_lamp.jpg", "FINAL MODEL", "Parametric Enamel Shade & Stem"),
                    ],
                    "fit": "contain",
                },
                {
                    "type": "plate",
                    "dur": 3.0,
                    "src": STATIC / "renders/skylight_audit_section_overlay.png",
                    "fit": "contain",
                    "zoom_a": 1.00,
                    "zoom_b": 1.06,
                    "badge": "ACT III · FORENSIC SKYLIGHT AUDIT",
                    "title": "Rebuilding the 52.4° Steep North Daylight Scoop & Copper Back",
                    "sub": "Verified against archival section, aerial fit & interior bounce lighting",
                },
                {
                    "type": "video_clip",
                    "dur": 3.5,
                    "src": vid_broll,
                    "start": 1.2,
                    "badge": "ACT III · HARDWARE CRAFT",
                    "title": "Alvar Aalto's Hand-Rubbed Cast-Bronze Door Handle",
                    "sub": "Ambient-occlusion patina darkening recessed crevices & mounting screws",
                },
                {
                    # ALL 9 git commits of photo_match_02 (auditorium Z-fighting vanishes -> Cycles!)
                    "type": "evo_camera",
                    "cam_id": "photo_match_02",
                    "dur": 5.5,
                    "fit": "contain",
                },
                {
                    # ALL 10 commits of photo_match_01 (9 git + Phase 2 18 km valley!)
                    "type": "evo_camera",
                    "cam_id": "photo_match_01",
                    "dur": 6.0,
                    "fit": "cover",
                },
                {
                    # ALL 6 git commits of photo_match_06 (WebGL shell -> header beams -> Cycles AgX!)
                    "type": "evo_camera",
                    "cam_id": "photo_match_06",
                    "dur": 5.5,
                    "fit": "cover",
                },
                {
                    "type": "wipe",
                    "dur": 4.0,
                    "left": STATIC / "photos/MA-121713-578-web-1400x700.jpg",
                    "right": GIT_HIST / "photo_match_06_v1.0.0.png",
                    "left_lbl": "REAL PHOTOGRAPH",
                    "right_lbl": "BLENDER 5.2 CYCLES MODEL",
                    "badge": "ACT III · PHOTO-MATCH VERIFICATION",
                    "title": "Shot 06 — Mezzanine Upward View to Control Rail, Scoop & Drum",
                    "sub": "Pixel-calibrated optical center, FOV & interior bounce lighting",
                    "tag": "PHOTO ↔ CYCLES",
                },
                {
                    "type": "wipe",
                    "dur": 3.5,
                    "left": STATIC / "photos/control_glass_wide.jpg",
                    "right": GIT_HIST / "photo_match_03_v1.0.0.png",
                    "left_lbl": "REAL PHOTOGRAPH",
                    "right_lbl": "BLENDER 5.2 CYCLES MODEL",
                    "badge": "ACT III · SHOT 03 VERIFICATION",
                    "title": "Control Peninsula, Glazed Director's Office & Flat East Ceiling",
                    "sub": "Slim dark-bronze steel mullions, birch stops & upward drum cove glow",
                    "tag": "PHOTO ↔ CYCLES",
                },
            ],
        },
        # =====================================================================
        # ACT 05 — ACT IV: SKY, MOUNTAINS & THE ADVANCED BROAD SITE (48.0 s)
        # =====================================================================
        {
            "id": "act05_broad_site",
            "duration": 48.0,
            "cuts": [
                {
                    "type": "infographic",
                    "kind": "cascade_compass",
                    "dur": 5.0,
                    "alcove": STATIC / "renders/studio_16_entry_mthood_alcove.png",
                    "bluff": s00_verify / "frame_0008.png",
                },
                {
                    # 12 git commits + Phase 2 Cycles: watch Mount Hood literally appear on the horizon!
                    "type": "evo_camera",
                    "cam_id": "studio_02",
                    "dur": 6.0,
                    "fit": "cover",
                },
                {
                    "type": "plate",
                    "dur": 4.5,
                    "src": FABRICA_STATIC / "mount_angel_broad_site_analysis.png",
                    "fit": "contain",
                    "zoom_a": 1.00,
                    "zoom_b": 1.06,
                    "badge": "ACT IV · PUBLIC OREGON GIS & LIDAR",
                    "title": "1 m DOGAMI Bare-Earth LiDAR + 20 cm OSIP Aerial + 29 Buildings",
                    "sub": "Sub-20 cm datum lock (crest err = 1.5 cm, footing err = 2 mm) · 1,039 CHM trees",
                    "tag": "NAVD88 DATUM",
                },
                {
                    "type": "wipe",
                    "dur": 5.5,
                    "left": GIT_HIST / "photo_match_01_v1.0.0.png",
                    "right": ARTIFACT_DIR / "broad_site_lookdev_04.png",
                    "left_lbl": "v1.0 ARCHIVED PLINTH",
                    "right_lbl": "PHASE 2 · 18 KM VALLEY APRON",
                    "badge": "ACT IV · BREAKING OFF THE PLINTH",
                    "title": "C1 Radial Willamette Valley Apron & Zero-Noise Analytical Mist",
                    "sub": "0.000000 m seam across 1,154 perimeter vertices · Camera+Transmission ray mask",
                    "tag": "v1.0 ↔ PHASE 2",
                },
                {
                    # 12 git commits + Phase 2 LiDAR Cycles: bare Nov 12 plinth -> full Oregon hillside!
                    "type": "evo_camera",
                    "cam_id": "studio_01",
                    "dur": 6.0,
                    "fit": "cover",
                },
                {
                    "type": "plate",
                    "dur": 4.0,
                    "src": ARTIFACT_DIR / "scratch/qhd_frame_0001_verify.png",
                    "fit": "cover",
                    "zoom_a": 1.00,
                    "zoom_b": 1.05,
                    "badge": "ACT IV · EAST CAMPUS APPROACH",
                    "title": "Abbey Church, Bell Tower & Cascade Panorama Synced to Sun Angle",
                    "sub": "Full 2560×1440 64 spp Colab L4 render · Nishita sky driving valley basin mist",
                },
                {
                    "type": "plate",
                    "dur": 4.5,
                    "src": s00_verify / "frame_0004.png",
                    "fit": "cover",
                    "zoom_a": 1.00,
                    "zoom_b": 1.05,
                    "badge": "ACT IV · ZERO-FLICKER CAMPUS GEOMETRY",
                    "title": "All 28 Adjacent Buildings Audited to open == 0, shared_tangent == 0",
                    "sub": "4–12 mm wing & belfry offsets kill coplanar Z-fighting · Reflective Fresnel windows",
                    "tag": "ZERO COPLANAR",
                },
                {
                    "type": "plate",
                    "dur": 4.5,
                    "src": s00_verify / "frame_0007.png",
                    "fit": "cover",
                    "zoom_a": 1.00,
                    "zoom_b": 1.05,
                    "badge": "ACT IV · UPGRADED EXTERIOR PBR",
                    "title": "Mineral-Gravel Fan Roof, Matte Charcoal Retaining Wall & North Facade",
                    "sub": "Zeroed flat-mesh shadow terminator offsets stop black-polygon frame pops",
                },
                {
                    "type": "plate",
                    "dur": 4.5,
                    "src": s00_verify / "frame_0008.png",
                    "fit": "cover",
                    "zoom_a": 1.00,
                    "zoom_b": 1.05,
                    "badge": "ACT IV · DISTANCE-MIP PBR SHADERS",
                    "title": "Running-Bond Buff Brick, Scored Concrete & Mount Hood Horizon",
                    "sub": "Camera-distance MIP fades high-frequency procedural bump beyond 30–95 m",
                },
                {
                    "type": "plate",
                    "dur": 3.5,
                    "src": s00_verify / "frame_0010.png",
                    "fit": "cover",
                    "zoom_a": 1.00,
                    "zoom_b": 1.04,
                    "badge": "ACT IV · ARCHITECTURAL CRAFT CLOSE-UP",
                    "title": "Vertical Oregon Hemlock Slats & Waffle Soffit at South Entry",
                    "sub": "Exact Scene 01 Walk-Thru handoff pose preserved bit-for-bit",
                },
            ],
        },
        # =====================================================================
        # ACT 06 — ACT V: BRINGING THE MODEL TO LIFE (40.0 s)
        # =====================================================================
        {
            "id": "act06_comes_to_life",
            "duration": 40.0,
            "cuts": [
                {
                    "type": "video_clip",
                    "dur": 6.5,
                    "src": vid_sec_web,
                    "start": 6.0,
                    "badge": "ACT V · BRINGING THE MODEL TO LIFE",
                    "title": "Living X-Ray Sections — Real-Time WebGL2 Red-Poche Cut",
                    "sub": "Slicing straight through Aalto's roof to expose the daylight geometry inside",
                    "tag": "LIVE STENCIL POCHE",
                },
                {
                    "type": "video_clip",
                    "dur": 6.5,
                    "src": vid_sec_cyc,
                    "start": 6.0,
                    "badge": "ACT V · PATH-TRACED SECTION",
                    "title": "Cycles Longitudinal Section — Physical North Light Bounce",
                    "sub": "Showing how light reflects off the plaster scoop without hitting books directly",
                },
                {
                    "type": "video_clip",
                    "dur": 5.5,
                    "src": vid_s01,
                    "start": 21.5,
                    "badge": "ACT V · READING WELL EXPERIENCE",
                    "title": "Standing Inside the Sunken Reading Well at Morning Light",
                    "sub": "Three stepped tiers radiating out from the central librarian control desk",
                },
                {
                    "type": "video_clip",
                    "dur": 9.0,
                    "src": vid_solstice,
                    "start": 10.0,
                    "speed": 4.0,
                    "badge": "ACT V · COMPRESSING TIME (4× SPEED)",
                    "title": "24-Hour June Solstice — Midday Sun to Polaris Starry Midnight",
                    "sub": "Camera/GI World Split keeps stars firefly-free & OIDN-safe over moonlit shelves",
                    "tag": "24H SOLSTICE · 45.06° N",
                },
                {
                    "type": "video_clip",
                    "dur": 5.5,
                    "src": vid_broll,
                    "start": 6.2,
                    "badge": "ACT V · INTIMATE CINEMA",
                    "title": "From Mountain Ridge Down to Lobby Fixtures & Hemlock Screens",
                    "sub": "One consistent 3D scene serves aerial flyovers and macro tactile close-ups",
                },
                {
                    "type": "split_pair",
                    "dur": 7.0,
                    "left": dir_shot,
                    "right": STATIC / "renders/visitor_guide_preview.png",
                    "left_lbl": "60 FPS BROAD-SITE WEBGL2 EXPLORER",
                    "right_lbl": "INTERACTIVE VISITOR GUIDE",
                    "badge": "ACT V · ZERO-INSTALL BROWSER EXPLORATION",
                    "title": "Handing Anyone Live Sun Sliders, Sections & Free-Fly in a Browser",
                    "sub": "131,598 arch tris + 1,039 instanced trees + 18 km valley running at 60 fps",
                    "tag": "60 FPS WEBGL2",
                },
            ],
        },
        # =====================================================================
        # ACT 07 — ACT VI: COMPOSING MUSIC TO BEATS, REMOTE GPUS & FABRICA (52.0 s)
        # =====================================================================
        {
            "id": "act07_music_and_tools",
            "duration": 52.0,
            "cuts": [
                {
                    "type": "infographic",
                    "kind": "music_strategy",
                    "dur": 11.0,
                },
                {
                    "type": "infographic",
                    "kind": "music_spotlight",
                    "dur": 15.5,
                },
                {
                    "type": "plate",
                    "dur": 6.5,
                    "src": dir_shot,
                    "fit": "contain",
                    "zoom_a": 1.00,
                    "zoom_b": 1.04,
                    "badge": "ACT VI · 60 FPS PCHIP DIRECTOR APP",
                    "title": "Choreographing Drone Flights Before Spending a Single GPU Credit",
                    "sub": "Live PCHIP spline preview, beat chips, WASD free-fly & 1,201-frame tree audit (0 hits)",
                    "tag": "DIRECTOR APP",
                },
                {
                    "type": "plate",
                    "dur": 6.0,
                    "src": colab_shot,
                    "fit": "contain",
                    "zoom_a": 1.00,
                    "zoom_b": 1.04,
                    "badge": "ACT VI · AUTOMATED REMOTE BLENDER",
                    "title": "Hands-Free Cloud OptiX Rendering on Google Colab & Runpod",
                    "sub": "6.3 MB self-contained tarball · Sharded multi-GPU lanes · 25-frame Drive resume",
                    "tag": "COLAB + RUNPOD",
                },
                {
                    "type": "infographic",
                    "kind": "gpu_benchmarks",
                    "dur": 7.0,
                    "colab_shot": colab_shot,
                },
                {
                    "type": "infographic",
                    "kind": "fabrica_ecosystem",
                    "dur": 6.0,
                },
            ],
        },
        # =====================================================================
        # ACT 08 — EPILOGUE: FULL CIRCLE (24.0 s)
        # =====================================================================
        {
            "id": "act08_epilogue",
            "duration": 24.0,
            "cuts": [
                {
                    "type": "video_clip",
                    "dur": 6.5,
                    "src": vid_s00,
                    "start": 18.0,
                    "badge": "EPILOGUE · FULL CIRCLE",
                    "title": "The Living Architecture of Mount Angel Abbey Library",
                    "sub": "Alvar Aalto (1970) · Mount Angel, Oregon",
                },
                {
                    "type": "plate",
                    "dur": 6.0,
                    "src": s00_flicker / "frame_0785.png",
                    "fit": "cover",
                    "zoom_a": 1.00,
                    "zoom_b": 1.06,
                    "badge": "EPILOGUE · PHASE 2 BROAD SITE",
                    "title": "Grounded on the Real Promontory — Overlooking the Willamette Valley",
                    "sub": "Ready for full 1,201-frame QHD Scene 00 broad-site assembly",
                },
                {
                    "type": "plate",
                    "dur": 5.5,
                    "src": s00_verify / "frame_0010.png",
                    "fit": "cover",
                    "zoom_a": 1.00,
                    "zoom_b": 1.05,
                    "badge": "EPILOGUE · SOUTH ENTRANCE",
                    "title": "Every Commission Leaves Sharper Craft Behind",
                    "sub": "phiarchitect/mountangel · phiarchitect/fabrica",
                },
                {
                    "type": "title_card",
                    "dur": 6.0,
                    "src": ARTIFACT_DIR / "broad_site_lookdev_04.png",
                    "kicker": "PHI ARCHITECT · MOUNT ANGEL ABBEY LIBRARY",
                    "headline": "Building With Code",
                    "subline": "Alvar Aalto's 1970 Masterwork · Reconstructed & Explored",
                    "credits": [
                        "Parametric BIM & MCP Bridge: phi-WORKS / ingetrazo",
                        "Rendering: Blender 5.2.2 LTS Cycles (Runpod RTX & Colab L4/T4)",
                        "Original Score: harmonic-resonance / midiator (60/120 BPM D-Modal Choir)",
                        "Production & Lessons: photon-platform / studio · publish · phiarchitect / fabrica",
                    ],
                },
            ],
        },
    ]


def _render_cut_to_pipe(cut: dict[str, Any], proc_stdin) -> int:
    """Write exact `round(cut['dur'] * FPS)` raw RGB24 2560x1440 frames to FFmpeg stdin."""
    n_frames = max(1, round(float(cut["dur"]) * FPS))
    ctype = cut["type"]

    if ctype == "plate":
        src = _p(cut["src"])
        fit = cut.get("fit", "cover")
        za = float(cut.get("zoom_a", 1.0))
        zb = float(cut.get("zoom_b", 1.04))
        ov = G.build_chrome_overlay(cut.get("badge", ""), cut.get("title", ""), cut.get("sub", ""), tag_pill=cut.get("tag"))
        ov_arr = np.asarray(ov, dtype=np.float32)
        alpha = ov_arr[:, :, 3:4] / 255.0
        ov_rgb = ov_arr[:, :, :3] * alpha
        inv_alpha = 1.0 - alpha

        raw_img = G.load_image_rgb(str(src))
        # Fast Ken Burns via pre-scaled oversize canvas when fit=="cover"
        if fit == "cover" and abs(zb - za) > 1e-4:
            max_z = max(za, zb)
            big = G.fit_image_canvas(raw_img, round(G.W * max_z), round(G.H * max_z), mode="cover")
            big_arr = np.asarray(big, dtype=np.uint8)
            bh, bw = big_arr.shape[:2]
            for i in range(n_frames):
                t = i / max(1, n_frames - 1)
                z = za + (zb - za) * t
                cw = max(G.W, min(bw, round(G.W * (max_z / z))))
                ch = max(G.H, min(bh, round(G.H * (max_z / z))))
                x0 = (bw - cw) // 2
                y0 = (bh - ch) // 2
                crop = Image.fromarray(big_arr[y0 : y0 + ch, x0 : x0 + cw]).resize((G.W, G.H), Image.Resampling.BILINEAR)
                fr = (np.asarray(crop, dtype=np.float32) * inv_alpha + ov_rgb).astype(np.uint8)
                proc_stdin.write(fr.tobytes())
        else:
            # Static or contain plate: fast render once or smooth zoom
            if abs(zb - za) < 1e-4:
                base = G.fit_image_canvas(raw_img, G.W, G.H, mode=fit, zoom=za)
                fr = G.composite_rgba(base, ov).tobytes()
                for _ in range(n_frames):
                    proc_stdin.write(fr)
            else:
                # Render every 3rd step smoothly or per-frame PIL Lanczos (only ~3-4s per 120 frames)
                base_a = np.asarray(G.fit_image_canvas(raw_img, G.W, G.H, mode=fit, zoom=za), dtype=np.uint8)
                base_b = np.asarray(G.fit_image_canvas(raw_img, G.W, G.H, mode=fit, zoom=zb), dtype=np.uint8)
                # Subtle smooth scale on contain canvas via center crop
                for i in range(n_frames):
                    t = i / max(1, n_frames - 1)
                    if t < 0.01:
                        cur = base_a
                    elif t > 0.99:
                        cur = base_b
                    else:
                        z = 1.0 + (zb / max(0.01, za) - 1.0) * t
                        cw = max(64, round(G.W / z))
                        ch = max(64, round(G.H / z))
                        x0, y0 = (G.W - cw) // 2, (G.H - ch) // 2
                        cur = np.asarray(
                            Image.fromarray(base_a[y0 : y0 + ch, x0 : x0 + cw]).resize((G.W, G.H), Image.Resampling.BILINEAR),
                            dtype=np.uint8,
                        )
                    fr = (cur.astype(np.float32) * inv_alpha + ov_rgb).astype(np.uint8)
                    proc_stdin.write(fr.tobytes())
        return n_frames

    if ctype == "split_pair":
        im = G.make_split_pair_frame(
            _p(cut["left"]),
            _p(cut["right"]),
            cut["left_lbl"],
            cut["right_lbl"],
            cut.get("badge", ""),
            cut.get("title", ""),
            cut.get("sub", ""),
        )
        raw = im.tobytes()
        for _ in range(n_frames):
            proc_stdin.write(raw)
        return n_frames

    if ctype == "wipe":
        l_arr = np.asarray(G.fit_image_canvas(G.load_image_rgb(str(_p(cut["left"]))), G.W, G.H, mode="cover"), dtype=np.uint8)
        r_arr = np.asarray(G.fit_image_canvas(G.load_image_rgb(str(_p(cut["right"]))), G.W, G.H, mode="cover"), dtype=np.uint8)
        ov = G.build_chrome_overlay(cut.get("badge", ""), cut.get("title", ""), cut.get("sub", ""), tag_pill=cut.get("tag"))
        for i in range(n_frames):
            t = i / max(1, n_frames - 1)
            fr = G.render_wipe_frame_np(l_arr, r_arr, t, cut["left_lbl"], cut["right_lbl"], ov)
            proc_stdin.write(fr.tobytes())
        return n_frames

    if ctype == "timelapse":
        steps = cut["steps"]
        fit = cut.get("fit", "cover")
        n_steps = len(steps)
        rendered_steps = [
            np.asarray(
                G.make_plate_frame(
                    _p(sp),
                    cut.get("badge", ""),
                    cut.get("title", ""),
                    f"{cut.get('sub', '')}  ·  {s_desc}",
                    fit=fit,
                    tag_pill=s_tag,
                    progress=(idx, n_steps, f"STEP {idx + 1}/{n_steps} · {s_tag}"),
                ),
                dtype=np.float32,
            )
            for idx, (sp, s_tag, s_desc) in enumerate(steps)
        ]
        frames_per = n_frames / n_steps
        xfade = max(2, min(8, int(frames_per * 0.18)))
        for i in range(n_frames):
            s_idx = min(n_steps - 1, int(i / frames_per))
            local_f = i - s_idx * frames_per
            if s_idx > 0 and local_f < xfade:
                w = local_f / xfade
                fr = (rendered_steps[s_idx - 1] * (1.0 - w) + rendered_steps[s_idx] * w).astype(np.uint8)
            else:
                fr = rendered_steps[s_idx].astype(np.uint8)
            proc_stdin.write(fr.tobytes())
        return n_frames

    if ctype == "evo_matrix_4up":
        manifest = _get_evo_manifest()
        m_steps = manifest["matrix_4up"]
        frames_root = EVO_DIR / "frames"
        plates = [
            np.asarray(EVO.render_matrix_step_plate(st, i, len(m_steps), frames_root), dtype=np.float32)
            for i, st in enumerate(m_steps)
        ]
        n_steps = len(plates)
        frames_per = n_frames / n_steps
        xfade = max(2, min(6, int(frames_per * 0.22)))
        for i in range(n_frames):
            s_idx = min(n_steps - 1, int(i / frames_per))
            local_f = i - s_idx * frames_per
            if s_idx > 0 and local_f < xfade:
                w = local_f / xfade
                fr = (plates[s_idx - 1] * (1.0 - w) + plates[s_idx] * w).astype(np.uint8)
            else:
                fr = plates[s_idx].astype(np.uint8)
            proc_stdin.write(fr.tobytes())
        return n_frames

    if ctype == "evo_camera":
        manifest = _get_evo_manifest()
        cams = {c["id"]: c for c in manifest["cameras"]}
        cam = cams[cut["cam_id"]]
        fit = cut.get("fit", "cover")
        frames_root = EVO_DIR / "frames"
        plates = [
            np.asarray(EVO.render_single_camera_plate(cam, fr, i, len(cam["frames"]), frames_root, fit=fit), dtype=np.float32)
            for i, fr in enumerate(cam["frames"])
        ]
        n_steps = len(plates)
        # Hold the final capstone/Cycles plate ~2.2x longer so viewers savor the arrival!
        weights = [1.0] * (n_steps - 1) + [2.2]
        tot_w = sum(weights)
        cum_f: list[float] = []
        acc = 0.0
        for w in weights:
            acc += (w / tot_w) * n_frames
            cum_f.append(acc)
        xfade = 4
        for i in range(n_frames):
            s_idx = next((k for k, lim in enumerate(cum_f) if i < lim), n_steps - 1)
            prev_lim = 0.0 if s_idx == 0 else cum_f[s_idx - 1]
            local_f = i - prev_lim
            if s_idx > 0 and local_f < xfade:
                w = local_f / xfade
                fr = (plates[s_idx - 1] * (1.0 - w) + plates[s_idx] * w).astype(np.uint8)
            else:
                fr = plates[s_idx].astype(np.uint8)
            proc_stdin.write(fr.tobytes())
        return n_frames

    if ctype == "title_card":
        im = G.make_title_card_frame(
            _p(cut["src"]),
            cut["kicker"],
            cut["headline"],
            cut["subline"],
            credits_lines=cut.get("credits"),
        )
        arr = np.asarray(im, dtype=np.float32)
        fade_out_n = 24 if cut.get("credits") else 0
        for i in range(n_frames):
            if fade_out_n and i >= n_frames - fade_out_n:
                f = max(0.0, (n_frames - 1 - i) / fade_out_n)
                proc_stdin.write((arr * f).astype(np.uint8).tobytes())
            else:
                proc_stdin.write(arr.astype(np.uint8).tobytes())
        return n_frames

    if ctype == "infographic":
        kind = cut["kind"]
        if kind == "fabrica_ecosystem":
            raw = G.render_fabrica_ecosystem_frame().tobytes()
            for _ in range(n_frames):
                proc_stdin.write(raw)
        elif kind == "mcp_bridge":
            for i in range(n_frames):
                im = G.render_mcp_bridge_frame(_p(cut["stage1"]), _p(cut["stage3"]), i / max(1, n_frames - 1))
                proc_stdin.write(im.tobytes())
        elif kind == "cascade_compass":
            for i in range(n_frames):
                im = G.render_cascade_compass_frame(_p(cut["alcove"]), _p(cut["bluff"]), i / max(1, n_frames - 1))
                proc_stdin.write(im.tobytes())
        elif kind in ("music_strategy", "music_spotlight"):
            is_spot = kind == "music_spotlight"
            for i in range(n_frames):
                im = G.render_music_timeline_frame(i / max(1, n_frames - 1), spotlight=is_spot)
                proc_stdin.write(im.tobytes())
        elif kind == "gpu_benchmarks":
            for i in range(n_frames):
                im = G.render_gpu_benchmarks_frame(i / max(1, n_frames - 1), _p(cut["colab_shot"]))
                proc_stdin.write(im.tobytes())
        return n_frames

    raise ValueError(f"Unknown cut type for pipe: {ctype}")


def _render_video_clip_to_mp4(cut: dict[str, Any], out_mp4: Path, tmp_dir: Path) -> None:
    """Trim an existing QHD MP4 clip, composite crisp transparent HUD overlay, encode exact 30 fps."""
    src = _p(cut["src"])
    dur = float(cut["dur"])
    start = float(cut.get("start", 0.0))
    speed = float(cut.get("speed", 1.0))

    ov = G.build_chrome_overlay(cut.get("badge", ""), cut.get("title", ""), cut.get("sub", ""), tag_pill=cut.get("tag"))
    ov_path = tmp_dir / f"{out_mp4.stem}_ov.png"
    ov.save(ov_path)

    src_dur = dur * speed
    vfilt = (
        f"[0:v]setpts=(PTS-STARTPTS)/{speed:.4f},fps={FPS},scale={G.W}:{G.H}:flags=lanczos[bg];"
        f"[bg][1:v]overlay=0:0:shortest=1,format=yuv420p[out]"
    )
    cmd = [
        FFMPEG,
        "-y",
        "-ss",
        f"{start:.3f}",
        "-t",
        f"{src_dur + 0.15:.3f}",
        "-i",
        str(src),
        "-loop",
        "1",
        "-i",
        str(ov_path),
        "-filter_complex",
        vfilt,
        "-map",
        "[out]",
        "-t",
        f"{dur:.6f}",
        "-r",
        str(FPS),
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-crf",
        "17",
        "-pix_fmt",
        "yuv420p",
        "-an",
        str(out_mp4),
    ]
    subprocess.run(cmd, check=True, capture_output=True)


def render_act(act: dict[str, Any], seg_dir: Path) -> Path:
    """Render one complete Act (`segments/<act_id>.mp4`) by encoding & concatenating its cuts."""
    act_id = str(act["id"])
    act_tmp = seg_dir / f"tmp_{act_id}"
    act_tmp.mkdir(parents=True, exist_ok=True)
    out_act = seg_dir / f"{act_id}.mp4"

    t0 = time.perf_counter()
    cut_mp4s: list[Path] = []
    # Group consecutive pipe cuts together into one FFmpeg process for max speed!
    cuts = act["cuts"]
    idx = 0
    chunk_i = 0
    while idx < len(cuts):
        c = cuts[idx]
        chunk_mp4 = act_tmp / f"chunk_{chunk_i:02d}.mp4"
        if c["type"] == "video_clip":
            _render_video_clip_to_mp4(c, chunk_mp4, act_tmp)
            cut_mp4s.append(chunk_mp4)
            idx += 1
        else:
            # Batch consecutive non-video cuts into one FFmpeg rawvideo stream
            cmd = [
                FFMPEG,
                "-y",
                "-f",
                "rawvideo",
                "-vcodec",
                "rawvideo",
                "-pix_fmt",
                "rgb24",
                "-s",
                f"{G.W}x{G.H}",
                "-r",
                str(FPS),
                "-i",
                "pipe:0",
                "-c:v",
                "libx264",
                "-preset",
                "fast",
                "-crf",
                "17",
                "-pix_fmt",
                "yuv420p",
                "-an",
                str(chunk_mp4),
            ]
            proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            assert proc.stdin is not None
            try:
                while idx < len(cuts) and cuts[idx]["type"] != "video_clip":
                    _render_cut_to_pipe(cuts[idx], proc.stdin)
                    idx += 1
            finally:
                proc.stdin.close()
            stderr_out = proc.stderr.read().decode("utf-8", errors="replace") if proc.stderr else ""
            rc = proc.wait()
            if rc != 0:
                raise RuntimeError(f"FFmpeg failed on {act_id} chunk {chunk_i}: {stderr_out[-800:]}")
            cut_mp4s.append(chunk_mp4)
        chunk_i += 1

    # Stream-copy concatenate all chunks in this Act
    list_txt = act_tmp / "concat.txt"
    list_txt.write_text("\n".join(f"file '{p.resolve()}'" for p in cut_mp4s) + "\n", encoding="utf-8")
    subprocess.run(
        [FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", str(list_txt), "-c", "copy", str(out_act)],
        check=True,
        capture_output=True,
    )
    print(f"[act] {act_id:22s} ({act['duration']:4.1f}s, {len(cuts):2d} cuts) -> {out_act.name} in {time.perf_counter() - t0:.1f}s")
    return out_act


def render_diagnostic_keyframes(storyboard: list[dict[str, Any]]) -> Path:
    """Render 10 representative QHD diagnostic plates + YouTube thumbnail for visual verification."""
    diag_dir = MAKING_DIR / "frames" / "diagnostics"
    diag_dir.mkdir(parents=True, exist_ok=True)
    s00_verify = ARTIFACT_DIR / "scratch/scene00_broad_pbr_verify/scene00_dawn_arrival_broad_beats/frames"
    colab_shot = ARTIFACT_DIR / "browser_evidence/f58eb10a-a42b-4a3d-9042-11e2fae73e2f/final_step_87.png"

    plates: list[tuple[str, Image.Image]] = [
        (
            "diag_01_cold_open_question.png",
            G.make_title_card_frame(
                _p(STATIC / "renders/flagship_v1_hero.jpg"),
                "THE CENTRAL QUESTION",
                "How do you establish the exact information\nneeded to pull a building together?",
                "Archival scans · Field photos · Parametric CAD · Public LiDAR · Beat-synced music",
            ),
        ),
        (
            "diag_02_act1_svg_wipe.png",
            Image.fromarray(
                G.render_wipe_frame_np(
                    np.asarray(G.fit_image_canvas(G.load_image_rgb(str(_p(STATIC / "code/calib_plan06_before.jpg"))), G.W, G.H), dtype=np.uint8),
                    np.asarray(G.fit_image_canvas(G.load_image_rgb(str(_p(STATIC / "code/calib_plan06_after.jpg"))), G.W, G.H), dtype=np.uint8),
                    0.48,
                    "BEFORE · UNCALIBRATED",
                    "AFTER · WP #3A–#10 LOCKED",
                    G.build_chrome_overlay(
                        "ACT I · POLYCENTRIC WORKING POINTS",
                        "Projecting Vector SVG Overlays Directly Over Aalto's Ink",
                        "Working Points #3A, #4–#10 locked to Reference North (+26.81° NNE)",
                        tag_pill="SVG PROOF",
                    ),
                )
            ),
        ),
        (
            "diag_03_act2_mcp_bridge.png",
            G.render_mcp_bridge_frame(_p(STATIC / "code/stage1_cutaway.jpg"), _p(STATIC / "code/stage3_cutaway.jpg"), 0.35),
        ),
        (
            "diag_04_act3_photo_match_wipe.png",
            Image.fromarray(
                G.render_wipe_frame_np(
                    np.asarray(G.fit_image_canvas(G.load_image_rgb(str(_p(STATIC / "photos/MA-121713-578-web-1400x700.jpg"))), G.W, G.H), dtype=np.uint8),
                    np.asarray(G.fit_image_canvas(G.load_image_rgb(str(_p(GIT_HIST / "photo_match_06_v1.0.0.png"))), G.W, G.H), dtype=np.uint8),
                    0.46,
                    "REAL PHOTOGRAPH",
                    "BLENDER 5.2 CYCLES MODEL",
                    G.build_chrome_overlay(
                        "ACT III · PHOTO-MATCH VERIFICATION",
                        "Shot 06 — Mezzanine Upward View to Control Rail, Scoop & Drum",
                        "Pixel-calibrated optical center, FOV & interior bounce lighting",
                        tag_pill="PHOTO ↔ CYCLES",
                    ),
                )
            ),
        ),
        (
            "diag_05_act4_cascade_compass.png",
            G.render_cascade_compass_frame(
                _p(STATIC / "renders/studio_16_entry_mthood_alcove.png"),
                _p(s00_verify / "frame_0008.png"),
                0.85,
            ),
        ),
        (
            "diag_06_act4_broad_site_wipe.png",
            Image.fromarray(
                G.render_wipe_frame_np(
                    np.asarray(G.fit_image_canvas(G.load_image_rgb(str(_p(GIT_HIST / "photo_match_01_v1.0.0.png"))), G.W, G.H), dtype=np.uint8),
                    np.asarray(G.fit_image_canvas(G.load_image_rgb(str(_p(ARTIFACT_DIR / "broad_site_lookdev_04.png"))), G.W, G.H), dtype=np.uint8),
                    0.46,
                    "v1.0 ARCHIVED PLINTH",
                    "PHASE 2 · 18 KM VALLEY APRON",
                    G.build_chrome_overlay(
                        "ACT IV · BREAKING OFF THE PLINTH",
                        "C1 Radial Willamette Valley Apron & Zero-Noise Analytical Mist",
                        "0.000000 m seam across 1,154 perimeter vertices · Camera+Transmission ray mask",
                        tag_pill="v1.0 ↔ PHASE 2",
                    ),
                )
            ),
        ),
        (
            "diag_07_act6_music_timeline.png",
            G.render_music_timeline_frame(0.58, spotlight=True),
        ),
        (
            "diag_08_act6_gpu_benchmarks.png",
            G.render_gpu_benchmarks_frame(0.88, _p(colab_shot)),
        ),
        (
            "diag_09_act6_fabrica_ecosystem.png",
            G.render_fabrica_ecosystem_frame(),
        ),
        (
            "diag_10_epilogue_credits.png",
            G.make_title_card_frame(
                _p(ARTIFACT_DIR / "broad_site_lookdev_04.png"),
                "PHI ARCHITECT · MOUNT ANGEL ABBEY LIBRARY",
                "Building With Code",
                "Alvar Aalto's 1970 Masterwork · Reconstructed & Explored",
                credits_lines=[
                    "Parametric BIM & MCP Bridge: phi-WORKS / ingetrazo",
                    "Rendering: Blender 5.2.2 LTS Cycles (Runpod RTX & Colab L4/T4)",
                    "Original Score: harmonic-resonance / midiator (60/120 BPM D-Modal Choir)",
                    "Production & Lessons: photon-platform / studio · publish · phiarchitect / fabrica",
                ],
            ),
        ),
    ]

    for fname, im in plates:
        out_p = diag_dir / fname
        im.save(out_p, optimize=True)
        print(f"  [diag] {out_p.name}")

    render_thumbnail()
    return diag_dir


def render_thumbnail() -> Path:
    """Build crisp YouTube thumbnail (< 2 MB, 1280x720 JPG) with skylight dead-center on right half."""
    s00_flicker = ARTIFACT_DIR / "scratch/scene00_flicker_test/scene00_dawn_arrival_broad/frames"
    thumb_l = G.fit_image_canvas(G.load_image_rgb(str(_p(STATIC / "code/calib_plan06_after.jpg"))), G.W, G.H)
    thumb_r_src = G.fit_image_canvas(G.load_image_rgb(str(_p(s00_flicker / "frame_0785.png"))), G.W, G.H)
    split_x = int(G.W * 0.44)  # 1126 px -> right panel 1434 px wide (center x = 1843)
    right_center_x = split_x + (G.W - split_x) // 2
    skylight_src_x = int(G.W * 0.515)  # Curved daylight scoop center in frame_0785.png
    pan_dx = right_center_x - skylight_src_x
    thumb_r_panned = Image.new("RGB", (G.W, G.H), G.BG_DARK)
    thumb_r_panned.paste(thumb_r_src, (pan_dx, 0))

    from PIL import ImageDraw

    thumb_canvas = thumb_l.copy()
    thumb_canvas.paste(thumb_r_panned.crop((split_x, 0, G.W, G.H)), (split_x, 0))
    thumb_base = thumb_canvas.convert("RGBA")
    td = ImageDraw.Draw(thumb_base)
    # Crisp vertical golden divider & clean top corner pills
    td.rectangle((split_x - 3, 0, split_x + 3, G.H), fill=(*G.ACCENT_GOLD, 245))
    tr_f = G.get_font(G.FONT_MONO_BOLD, 30)
    G._draw_pill(td, (54, 46), "1967 INK + SVG", tr_f, fill=(12, 16, 23, 224), text_color=(*G.TEXT_MAIN, 255))
    G._draw_pill(
        td,
        (G.W - 54, 46),
        "PHASE 2 CYCLES",
        tr_f,
        fill=(12, 16, 23, 224),
        text_color=(*G.ACCENT_GOLD, 255),
        outline=(*G.ACCENT_GOLD, 220),
        anchor_right=True,
    )

    scrim = Image.new("RGBA", (G.W, G.H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(scrim)
    for y in range(G.H - 350, G.H):
        a = int(226 * ((y - (G.H - 350)) / 350.0) ** 1.15)
        sd.line((0, y, G.W, y), fill=(8, 11, 16, a))
    sd.rectangle((68, G.H - 256, 84, G.H - 74), fill=(*G.ACCENT_GOLD, 255))
    sd.text((112, G.H - 262), "MAKING OF · ALVAR AALTO'S MOUNT ANGEL LIBRARY", font=G.get_font(G.FONT_MONO_BOLD, 36), fill=(*G.ACCENT_GOLD, 255))
    sd.text((112, G.H - 202), "Building Architecture From Code", font=G.get_font(G.FONT_SANS_BOLD, 112), fill=(255, 255, 255, 255))
    thumb_full = Image.alpha_composite(thumb_base, scrim).convert("RGB")
    thumb_out = MAKING_DIR / "making_of_thumb.jpg"
    thumb_full.resize((1280, 720), Image.Resampling.LANCZOS).save(thumb_out, quality=92)
    print(f"[thumb] {thumb_out} ({thumb_out.stat().st_size / 1024:.1f} KB)")
    return thumb_out


def assemble_master(act_mp4s: list[Path], master_wav: Path, out_mp4: Path) -> None:
    seg_dir = out_mp4.parent / "segments"
    concat_txt = seg_dir / "acts_concat.txt"
    concat_txt.write_text("\n".join(f"file '{p.resolve()}'" for p in act_mp4s) + "\n", encoding="utf-8")

    cmd = [
        FFMPEG,
        "-y",
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        str(concat_txt),
        "-i",
        str(master_wav),
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-c:v",
        "copy",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-ar",
        "48000",
        "-movflags",
        "+faststart",
        "-shortest",
        str(out_mp4),
    ]
    subprocess.run(cmd, check=True, capture_output=True)
    info = json.loads(
        subprocess.check_output(
            [
                FFPROBE,
                "-v",
                "error",
                "-show_entries",
                "stream=codec_type,codec_name,width,height,pix_fmt,r_frame_rate,avg_frame_rate,sample_rate,channels,duration",
                "-of",
                "json",
                str(out_mp4),
            ],
            text=True,
        )
    )
    print(f"\n[DONE] Assembled {out_mp4} ({out_mp4.stat().st_size / 1e6:.2f} MB)")
    print(json.dumps(info, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(description="Render Mount Angel Making Of QHD Documentary.")
    parser.add_argument("--keyframes-only", action="store_true", help="Render 10 diagnostic QHD plates + thumbnail")
    parser.add_argument("--thumb-only", action="store_true", help="Render only making_of_thumb.jpg")
    parser.add_argument("--act", default=None, help="Render a single Act by id (e.g. act01_cold_open)")
    parser.add_argument("--remux", action="store_true", help="Re-assemble master MP4 from all existing segments after rendering --act")
    args = parser.parse_args()

    if args.thumb_only:
        render_thumbnail()
        return

    storyboard = build_storyboard()
    # Audit act cut sums strictly against audio timeline
    for act in storyboard:
        cut_sum = round(sum(float(c["dur"]) for c in act["cuts"]), 3)
        if abs(cut_sum - float(act["duration"])) > 1e-3:
            raise AssertionError(f"Act {act['id']} cuts sum to {cut_sum}s != {act['duration']}s")

    if args.keyframes_only:
        render_diagnostic_keyframes(storyboard)
        return

    seg_dir = MAKING_DIR / "segments"
    seg_dir.mkdir(parents=True, exist_ok=True)
    act_filter = {a.strip() for a in args.act.split(",") if a.strip()} if args.act else None
    act_mp4s: list[Path] = []
    for act in storyboard:
        if act_filter and act["id"] not in act_filter:
            act_mp4s.append(seg_dir / f"{act['id']}.mp4")
            continue
        act_mp4s.append(render_act(act, seg_dir))

    if not args.act or args.remux:
        assemble_master(act_mp4s, MAKING_DIR / "making_of_master.wav", MAKING_DIR / "mount_angel_making_of_qhd.mp4")


if __name__ == "__main__":
    main()
