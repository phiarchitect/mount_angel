#!/usr/bin/env python3
"""
Blender 5.2.2 LTS Cycles Path-Traced Architectural Renderer
for Alvar Aalto's Mount Angel Abbey Library (1970).

Features:
  - Fast NumPy import of componentized WebGL2 JSON manifest (`docs/overlays/library_3d_scene.json`)
  - 61 procedural Cycles materials (IEC sRGB->linear, zero-obstruction architectural glass)
  - Hybrid Architectural Trees (`--trees hero|cards|maquette|off`, default `hero`):
      * `hero`     (Approach D): 8 linked-datablock botanical hero variants (2/species)
        instanced across all 52 surveyed trees from `docs/overlays/scene/campus_trees_meta.json`
        using `docs/overlays/scene/textures/foliage_atlas.webp` + translucent chlorophyll scatter.
      * `cards`    (Approach C): 4 WebGL2-parity alpha-cutout botanical sprig prototypes.
      * `maquette` (Approach B): 4 museum frosted-celadon contour-wafer maquette prototypes.
      * `off`      : No campus trees.
  - Blender 5.2 MULTIPLE_SCATTERING Nishita sky with exact 45.0579 deg N solar ephemeris
    (Plan/Reference North +26.81 deg CW from True North) and Willamette Valley below-horizon camera mist
  - Toggleable Daytime Architectural Artificial Lighting organized into 3 Outliner Collections:
      * Lights_Ceiling_Downlights    (Reflected Ceiling Plan 10-a10 concentric fan, drum, entry, ref, lounge)
      * Lights_Carrel_And_Bookcase   (North carrel under-sill coves, L3 radial stack aisles, Mezz cove, L2 stacks)
      * Lights_Mushroom_And_Fixtures (35 parapet mushroom/linear lamps, cove fill, Lobby 3x3 rings, Auditorium pendants)

Usage:
  /home/phi/.local/bin/blender-5.2 --background --python scripts/render_blender_cycles.py -- \
      [--shots 1,2,3,4,5] [--samples 64] [--width 1280] [--height 720] \
      [--lights day_all|on|off] [--light-groups ceiling,carrel,fixtures] \
      [--trees hero|cards|maquette|off] [--out-dir renders_blender] \
      [--suffix ""] [--skip-save]
"""

from __future__ import annotations

import argparse
import contextlib
import json
import math
import sys
import time
from pathlib import Path

import bpy
import mathutils
import numpy as np

# =============================================================================
# PATHS & ARCHITECTURAL CONSTANTS
# =============================================================================

REPO_ROOT = Path(__file__).resolve().parent.parent
for _p in (str(REPO_ROOT), str(REPO_ROOT / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

SCENE_DIR = REPO_ROOT / "docs" / "overlays"
MANIFEST_PATH = SCENE_DIR / "library_3d_scene.json"
TREES_META_PATH = SCENE_DIR / "scene" / "campus_trees_meta.json"
ATLAS_PATH = SCENE_DIR / "scene" / "textures" / "foliage_atlas.webp"
BROAD_SITE_SCENE_DIR = REPO_ROOT / "broad_site" / "scene"
DEFAULT_OUT_DIR = REPO_ROOT / "renders_blender"

SKIP_LAYERS = {"0_Regulating_Grid", "8_PreConstruction_Hill"}
_ACTIVE_SITE_MODE = "legacy"

FT_TO_M = 0.3048

# Mount Angel Abbey Library exact coordinates (45.0579 deg N, 122.7755 deg W)
# Archival Sheet 02-A2 & surveyed ortho-aerial: Plan/Reference North (+Y) sits
# 26.81 deg CW (NNE) from True North, so True North lies 26.81 deg CCW of +Y.
LAT_DEG = 45.0579
LAT_RAD = math.radians(LAT_DEG)
SIN_LAT = math.sin(LAT_RAD)
COS_LAT = math.cos(LAT_RAD)
REF_NORTH_CW_DEG = 26.81
REF_NORTH_CW_RAD = math.radians(REF_NORTH_CW_DEG)
COS_REF_N = math.cos(REF_NORTH_CW_RAD)
SIN_REF_N = math.sin(REF_NORTH_CW_RAD)

# Working Points & Elevations (from src/phiarchitect/mountangel/vectors.py, in feet)
WP3A_FT = (1.6119, 3.3859)      # (+1'-7 3/8", +3'-4 5/8") concentric Reading Well & Fan hub
WP_DESK_FT = (-1.10, 2.35)      # Control Desk & 2-tier slatted wood drum center
WP4_FT = (-89.0417, 13.8125)    # West Jamb (Ray A)
WP5_FT = (-63.5833, 59.3333)    # H-Col B ref (Ray B)
WP6_FT = (-14.7500, 89.4167)    # H-Col C ref (Ray C)
WP8_FT = (42.5833, 89.4167)     # H-Col D ref (Ray D)
WP10_FT = (96.3333, 74.0000)    # East Prow Apex (Ray E)

Z_L3_M = 0.0
Z_LOBBY_M = 1.3333 * FT_TO_M            # +0.406 m
Z_MEZZ_M = -5.3333 * FT_TO_M            # -1.626 m
Z_L2_M = -14.0 * FT_TO_M                # -4.267 m
Z_L1_M = -28.5 * FT_TO_M                # -8.687 m
Z_SOUTH_CEIL_M = 10.4583 * FT_TO_M      # +3.188 m
Z_FAN_CEIL_M = 11.3333 * FT_TO_M        # +3.454 m
Z_DRUM_BOT_M = 2.820                    # Slatted wood drum underside (`10-a10`, `RF-07`, `CD-04/05`)

# Physical sky strength scale (0.20 keeps exposures near -1.6..+1.0 and light Watts intuitive)
WORLD_SKY_STRENGTH = 0.20

# =============================================================================
# ALVAR AALTO MATERIAL LIBRARY (from primitives.py + campus/tree colors)
# =============================================================================

MATERIALS_DB: dict[str, dict] = {
    # Exterior Masonry & Concrete
    "buff_brick": {"color": (0.80, 0.68, 0.50), "roughness": 0.84, "metallic": 0.04, "kind": "brick"},
    "buff_brick_dark": {"color": (0.70, 0.57, 0.40), "roughness": 0.88, "metallic": 0.05, "kind": "brick"},
    "concrete": {"color": (0.66, 0.65, 0.61), "roughness": 0.86, "metallic": 0.02, "kind": "concrete"},
    "concrete_dark": {"color": (0.50, 0.50, 0.48), "roughness": 0.90, "metallic": 0.02, "kind": "concrete"},
    "plaza_paving": {"color": (0.75, 0.72, 0.66), "roughness": 0.80, "metallic": 0.02, "kind": "paving"},
    "hill_grass": {"color": (0.37, 0.49, 0.31), "roughness": 0.94, "metallic": 0.0, "kind": "grass"},
    "hill_earth": {"color": (0.43, 0.38, 0.31), "roughness": 0.95, "metallic": 0.0, "kind": "earth"},
    # Campus Context Buildings & Exterior Sitework
    "charcoal_concrete": {"color": (0.15, 0.16, 0.18), "roughness": 0.86, "metallic": 0.04, "kind": "concrete"},
    "campus_stucco": {"color": (0.85, 0.84, 0.80), "roughness": 0.82, "metallic": 0.0, "kind": "plaster"},
    "campus_limestone": {"color": (0.88, 0.86, 0.77), "roughness": 0.78, "metallic": 0.02, "kind": "plaster"},
    "campus_plinth_concrete": {"color": (0.58, 0.58, 0.55), "roughness": 0.88, "metallic": 0.03, "kind": "concrete"},
    "campus_gravel_roof": {"color": (0.81, 0.80, 0.76), "roughness": 0.88, "metallic": 0.02, "kind": "roof"},
    "post_knox_roof": {"color": (0.68, 0.44, 0.35), "roughness": 0.84, "metallic": 0.03, "kind": "roof"},
    "campus_terracotta": {"color": (0.72, 0.36, 0.25), "roughness": 0.80, "metallic": 0.02, "kind": "brick"},
    "campus_roof_slate": {"color": (0.34, 0.37, 0.41), "roughness": 0.72, "metallic": 0.12, "kind": "roof"},
    "campus_window_glass": {"color": (0.11, 0.15, 0.20), "roughness": 0.07, "metallic": 0.12, "kind": "plaster"},
    "campus_skylight": {"color": (0.84, 0.89, 0.92), "roughness": 0.18, "metallic": 0.08, "kind": "plaster"},
    "track_cinder": {"color": (0.64, 0.44, 0.34), "roughness": 0.90, "metallic": 0.02, "kind": "paving"},
    # Interior Plaster, Structure & Flooring
    "white_plaster": {"color": (0.95, 0.94, 0.91), "roughness": 0.72, "metallic": 0.0, "kind": "plaster"},
    "white_brick": {"color": (0.91, 0.90, 0.87), "roughness": 0.78, "metallic": 0.0, "kind": "brick"},
    "concrete_fluted": {"color": (0.83, 0.82, 0.79), "roughness": 0.82, "metallic": 0.02, "kind": "concrete"},
    "white_soffit": {"color": (0.92, 0.91, 0.88), "roughness": 0.76, "metallic": 0.0, "kind": "plaster"},
    "white_column": {"color": (0.93, 0.92, 0.89), "roughness": 0.54, "metallic": 0.03, "kind": "plaster"},
    "steel_pier": {"color": (0.22, 0.23, 0.25), "roughness": 0.44, "metallic": 0.75, "kind": "metal"},
    "structural_steel": {"color": (0.24, 0.34, 0.46), "roughness": 0.40, "metallic": 0.82, "kind": "metal"},
    "floor_oatmeal": {"color": (0.71, 0.67, 0.60), "roughness": 0.90, "metallic": 0.0, "kind": "carpet"},
    "floor_lobby": {"color": (0.62, 0.58, 0.53), "roughness": 0.74, "metallic": 0.02, "kind": "paving"},
    "floor_lobby_tile": {"color": (0.30, 0.25, 0.22), "roughness": 0.30, "metallic": 0.04, "kind": "quarry_tile"},
    "floor_lower": {"color": (0.66, 0.64, 0.59), "roughness": 0.80, "metallic": 0.02, "kind": "concrete"},
    "carpet_blue": {"color": (0.38, 0.46, 0.54), "roughness": 0.92, "metallic": 0.0, "kind": "carpet"},
    "stack_canopy_grey": {"color": (0.41, 0.44, 0.45), "roughness": 0.50, "metallic": 0.30, "kind": "painted_steel"},
    "steel_shelf_olive": {"color": (0.56, 0.56, 0.50), "roughness": 0.46, "metallic": 0.32, "kind": "painted_steel"},
    "steel_upright_dark": {"color": (0.18, 0.19, 0.21), "roughness": 0.42, "metallic": 0.55, "kind": "painted_steel"},
    "stack_label_white": {"color": (0.95, 0.95, 0.92), "roughness": 0.34, "metallic": 0.0, "kind": "enamel"},
    # Aalto Birch, Hemlock, Black Linoleum, Dark Bronze & White Enamel Millwork
    "birch_wood": {"color": (0.82, 0.63, 0.40), "roughness": 0.44, "metallic": 0.0, "kind": "birch"},
    "hemlock_slat": {"color": (0.75, 0.55, 0.33), "roughness": 0.52, "metallic": 0.0, "kind": "wood"},
    "louver_wood": {"color": (0.67, 0.47, 0.28), "roughness": 0.60, "metallic": 0.0, "kind": "wood"},
    "black_linoleum": {"color": (0.14, 0.15, 0.17), "roughness": 0.38, "metallic": 0.02, "kind": "linoleum"},
    "aalto_bronze": {"color": (0.55, 0.43, 0.25), "roughness": 0.28, "metallic": 0.90, "kind": "aalto_bronze"},
    "brass": {"color": (0.82, 0.66, 0.31), "roughness": 0.26, "metallic": 0.90, "kind": "metal"},
    "railing_bronze": {"color": (0.20, 0.19, 0.18), "roughness": 0.34, "metallic": 0.82, "kind": "metal"},
    "lamp_shade": {"color": (0.98, 0.96, 0.90), "roughness": 0.22, "metallic": 0.05, "kind": "enamel"},
    "lamp_white": {"color": (0.97, 0.97, 0.95), "roughness": 0.20, "metallic": 0.05, "kind": "enamel"},
    "lamp_glow": {"color": (1.00, 0.95, 0.82), "emissive": True, "kind": "emissive"},
    # Roof & Skylights
    "copper_roof": {"color": (0.45, 0.32, 0.23), "roughness": 0.38, "metallic": 0.84, "kind": "copper"},
    "copper_patina": {"color": (0.37, 0.47, 0.41), "roughness": 0.48, "metallic": 0.68, "kind": "copper"},
    "builtup_roof": {"color": (0.76, 0.48, 0.38), "roughness": 0.86, "metallic": 0.02, "kind": "roof"},
    "auditorium_roof": {"color": (0.33, 0.35, 0.38), "roughness": 0.84, "metallic": 0.04, "kind": "roof"},
    "mullion_bronze": {"color": (0.28, 0.26, 0.24), "roughness": 0.38, "metallic": 0.80, "kind": "metal"},
    "mullion_alum": {"color": (0.78, 0.80, 0.82), "roughness": 0.30, "metallic": 0.86, "kind": "metal"},
    "glass_clear": {"color": (0.56, 0.77, 0.88), "opacity": 0.30, "roughness": 0.03, "kind": "glass"},
    "glass_skylight": {"color": (0.78, 0.91, 0.98), "opacity": 0.42, "roughness": 0.05, "kind": "glass_skylight"},
    # Book Collection Accents
    "book_terracotta": {"color": (0.66, 0.31, 0.25), "roughness": 0.76, "metallic": 0.0, "kind": "book"},
    "book_slate": {"color": (0.27, 0.36, 0.46), "roughness": 0.76, "metallic": 0.0, "kind": "book"},
    "book_ochre": {"color": (0.72, 0.56, 0.28), "roughness": 0.76, "metallic": 0.0, "kind": "book"},
    "book_sage": {"color": (0.38, 0.48, 0.39), "roughness": 0.76, "metallic": 0.0, "kind": "book"},
}

# Showcase Camera Presets (matching docs/library-3d.js PRESETS)
SHOWCASE_SHOTS = [
    {
        "id": 1,
        "preset": "mezzanine_pov",
        "cam_name": "Cam_01_Reading_Well",
        "filename": "blender_01_reading_well.png",
        "target": (1.20, 6.80, 0.22),
        "yaw": 2.95,
        "pitch": 0.11,
        "dist": 13.5,
        "fov": 60.0,
        "sun_doy": 172,
        "sun_hour": 8.75,
        "exposure": 0.55,
    },
    {
        "id": 2,
        "preset": "hillside_hero",
        "cam_name": "Cam_02_Hillside_Hero",
        "filename": "blender_02_hillside_hero.png",
        "target": (2.0, 7.5, -1.8),
        "yaw": 0.72,
        "pitch": 0.25,
        "dist": 66.0,
        "fov": 44.0,
        "sun_doy": 172,
        "sun_hour": 7.85,
        "exposure": -1.65,
    },
    {
        "id": 3,
        "preset": "entry_control_counter",
        "cam_name": "Cam_03_Control_Counter",
        "filename": "blender_03_control_counter.png",
        "target": (-1.4, -1.2, 1.25),
        "yaw": -0.82,
        "pitch": 0.11,
        "dist": 6.3,
        "fov": 68.0,
        "sun_doy": 172,
        "sun_hour": 11.5,
        "exposure": 0.65,
    },
    {
        "id": 4,
        "preset": "reference_wavy_wall",
        "cam_name": "Cam_04_Wavy_Wall",
        "filename": "blender_04_wavy_wall.png",
        "target": (-13.6, -3.0, 1.35),
        "yaw": 0.28,
        "pitch": 0.045,
        "dist": 6.5,
        "fov": 66.0,
        "sun_doy": 172,
        "sun_hour": 11.5,
        "exposure": 0.55,
    },
    {
        "id": 5,
        "preset": "south_entry",
        "cam_name": "Cam_05_South_Entry",
        "filename": "blender_05_south_entry.png",
        "target": (-3.0, -10.0, 1.8),
        "yaw": -1.06,
        "pitch": 0.24,
        "dist": 49.0,
        "fov": 44.0,
        "sun_doy": 172,
        "sun_hour": 10.25,
        "exposure": -1.55,
    },
]


# =============================================================================
# COLOR, GEOMETRY & SOLAR UTILITIES
# =============================================================================


def polar_ft(center_ft: tuple[float, float], r_ft: float, deg: float) -> tuple[float, float]:
    rad = math.radians(deg)
    return (center_ft[0] + r_ft * math.cos(rad), center_ft[1] + r_ft * math.sin(rad))


def xy_m(pt_ft: tuple[float, float]) -> tuple[float, float]:
    return (pt_ft[0] * FT_TO_M, pt_ft[1] * FT_TO_M)


def srgb_to_linear_ch(c: float) -> float:
    """Exact IEC 61966-2-1 sRGB to scene-linear conversion."""
    c = max(0.0, min(1.0, float(c)))
    if c <= 0.04045:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4


def srgb_to_linear(rgb: tuple[float, float, float], max_luma: float = 0.85) -> tuple[float, float, float]:
    """Convert sRGB 0..1 tuple to scene-linear RGB, clamping extreme albedos for clean GI."""
    r = srgb_to_linear_ch(rgb[0])
    g = srgb_to_linear_ch(rgb[1])
    b = srgb_to_linear_ch(rgb[2])
    peak = max(r, g, b)
    if peak > max_luma and peak > 1e-6:
        scale = max_luma / peak
        r, g, b = r * scale, g * scale, b * scale
    return (r, g, b)


def kelvin_to_linear_rgb(kelvin: float) -> tuple[float, float, float]:
    """Approximate blackbody color temperature (2700K..6500K) in scene-linear RGB."""
    t = max(2000.0, min(10000.0, float(kelvin))) / 100.0
    if t <= 66.0:
        r = 1.0
        g = max(0.0, min(1.0, (99.4708025861 * math.log(t) - 161.1195681661) / 255.0))
        if t <= 19.0:
            b = 0.0
        else:
            b = max(0.0, min(1.0, (138.5177312231 * math.log(t - 10.0) - 305.0447927307) / 255.0))
    else:
        r = max(0.0, min(1.0, (329.698727446 * ((t - 60.0) ** -0.1332047592)) / 255.0))
        g = max(0.0, min(1.0, (288.1221695283 * ((t - 60.0) ** -0.0755148492)) / 255.0))
        b = 1.0
    return (srgb_to_linear_ch(r), srgb_to_linear_ch(g), srgb_to_linear_ch(b))


def solar_angles_at(doy: float, solar_hour: float) -> tuple[float, float]:
    """
    Match docs/library-3d.js `solarVectorAt(doy, solarHour)` for Mount Angel Abbey Library
    (45.0579 deg N, 122.7755 deg W) with Plan/Reference North (+Y) rotated 26.81 deg CW (NNE)
    from True North.

    Returns (elevation_rad, sun_rotation_rad) mapping 1:1 to Blender 5.2 MULTIPLE_SCATTERING
    ShaderNodeTexSky (where sun_rotation=0 points along +Y and increases CW: +90 deg -> +X,
    +180 deg -> -Y, +270 deg -> -X).
    """
    decl = math.radians(23.44) * math.sin((2.0 * math.pi * (doy - 81.0)) / 365.0)
    ha = math.radians((solar_hour - 12.0) * 15.0)
    sin_d, cos_d = math.sin(decl), math.cos(decl)
    sin_h, cos_h = math.sin(ha), math.cos(ha)
    # 1. True Geographic ENU tangent frame (+E = True East, +N = True North, +U = Up)
    e_true = -cos_d * sin_h
    n_true = COS_LAT * sin_d - SIN_LAT * cos_d * cos_h
    sz = SIN_LAT * sin_d + COS_LAT * cos_d * cos_h
    # 2. Rotate into Model / Reference-North frame (+Y = 26.81 deg NNE, +X = 116.81 deg ESE)
    sx = e_true * COS_REF_N - n_true * SIN_REF_N
    sy = e_true * SIN_REF_N + n_true * COS_REF_N
    elev_rad = math.asin(max(-1.0, min(1.0, sz)))
    sun_rot_rad = math.atan2(sx, sy)
    if sun_rot_rad < 0.0:
        sun_rot_rad += 2.0 * math.pi
    return elev_rad, sun_rot_rad


def match_material_spec(rgb: tuple[float, float, float], alpha_mode: str, layer_hint: str = "") -> tuple[str, dict]:
    """Match quantized (r, g, b) + alpha_mode back to MATERIALS_DB or tree/foliage heuristics."""
    r, g, b = rgb
    if alpha_mode == "emissive" or (abs(r - 1.0) <= 0.02 and abs(g - 0.95) <= 0.02 and abs(b - 0.82) <= 0.02):
        if layer_hint == "stack_bar":
            return "lamp_glow_stack", {"color": (1.0, 0.95, 0.82), "emissive": True, "kind": "emissive_stack"}
        return "lamp_glow", MATERIALS_DB["lamp_glow"]

    if alpha_mode == "glass":
        if abs(r - 0.78) + abs(g - 0.91) + abs(b - 0.98) < 0.12:
            return "glass_skylight", MATERIALS_DB["glass_skylight"]
        return "glass_clear", MATERIALS_DB["glass_clear"]

    if "Trees" in layer_hint:
        if r > g and r > b and (g - b) < 0.09 and r >= 0.26:
            name = f"tree_bark_{int(r * 100):02d}_{int(g * 100):02d}_{int(b * 100):02d}"
            return name, {"color": rgb, "roughness": 0.92, "metallic": 0.0, "kind": "bark"}
        name = f"tree_foliage_{int(r * 100):02d}_{int(g * 100):02d}_{int(b * 100):02d}"
        return name, {"color": rgb, "roughness": 0.82, "metallic": 0.0, "kind": "foliage"}

    if layer_hint == "5c_Concrete_Formwork":
        if r < 0.45:
            return "formwork_rebar", {"color": rgb, "roughness": 0.44, "metallic": 0.82, "kind": "metal"}
        name = f"formwork_timber_{int(r * 100):02d}_{int(g * 100):02d}_{int(b * 100):02d}"
        return name, {"color": rgb, "roughness": 0.78, "metallic": 0.02, "kind": "wood"}

    best_name = None
    best_dist = 1e9
    for name, spec in MATERIALS_DB.items():
        if spec.get("emissive") or spec.get("kind", "").startswith("glass"):
            continue
        cr, cg, cb = spec["color"]
        d = max(abs(r - cr), abs(g - cg), abs(b - cb))
        if d < best_dist:
            best_dist = d
            best_name = name

    if best_name is not None and best_dist <= 0.025:
        return best_name, MATERIALS_DB[best_name]

    name = f"mat_{int(r * 100):02d}_{int(g * 100):02d}_{int(b * 100):02d}"
    return name, {"color": rgb, "roughness": 0.75, "metallic": 0.0, "kind": "plaster"}


# =============================================================================
# PROCEDURAL CYCLES SHADER BUILDER
# =============================================================================

_MATERIAL_CACHE: dict[str, bpy.types.Material] = {}


def _set_input(node, name: str, value) -> None:
    if name in node.inputs:
        node.inputs[name].default_value = value


def _add_noise_mix_color(
    nt,
    base_lin: tuple[float, float, float],
    tex_out,
    scale: float,
    detail: float,
    roughness: float,
    delta: float,
    distortion: float = 0.0,
    mapping_scale: tuple[float, float, float] | None = None,
):
    """Return (color_socket, noise_fac_socket) with subtle natural tonal variation."""
    coord_out = tex_out
    if mapping_scale is not None:
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = mapping_scale
        nt.links.new(tex_out, mp.inputs["Vector"])
        coord_out = mp.outputs["Vector"]

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = detail
    noise.inputs["Roughness"].default_value = roughness
    noise.inputs["Distortion"].default_value = distortion
    nt.links.new(coord_out, noise.inputs["Vector"])

    c_dark = (
        max(0.0, base_lin[0] * (1.0 - delta)),
        max(0.0, base_lin[1] * (1.0 - delta)),
        max(0.0, base_lin[2] * (1.0 - delta)),
        1.0,
    )
    c_light = (
        min(0.92, base_lin[0] * (1.0 + delta)),
        min(0.92, base_lin[1] * (1.0 + delta)),
        min(0.92, base_lin[2] * (1.0 + delta)),
        1.0,
    )

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.clamp_factor = True
    mix.inputs["A"].default_value = c_dark
    mix.inputs["B"].default_value = c_light
    nt.links.new(noise.outputs["Fac"], mix.inputs["Factor"])
    return mix.outputs["Result"], noise.outputs["Fac"]


def get_or_create_material(mat_name: str, spec: dict) -> bpy.types.Material:
    """Create rich procedural Blender 5.2 Cycles materials keyed by architectural name."""
    if mat_name in _MATERIAL_CACHE:
        return _MATERIAL_CACHE[mat_name]

    mat = bpy.data.materials.new(name=mat_name)
    if mat.node_tree is None:
        mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (600, 0)
    kind = spec.get("kind", "plaster")

    # 1. EMISSIVE FIXTURES (toggleable between ON glowing warm 2900K and OFF frosted glass)
    if kind in ("emissive", "emissive_stack"):
        lp = nt.nodes.new("ShaderNodeLightPath")
        lp.location = (-360, 260)

        warm_col = (1.0, 0.76, 0.48, 1.0) if kind == "emissive" else (1.0, 0.84, 0.62, 1.0)

        em_cam = nt.nodes.new("ShaderNodeEmission")
        em_cam.name = "Emission_Camera"
        em_cam.location = (-120, 140)
        em_cam.inputs["Color"].default_value = warm_col
        em_cam.inputs["Strength"].default_value = 7.5 if kind == "emissive" else 4.5

        em_lit = nt.nodes.new("ShaderNodeEmission")
        em_lit.name = "Emission_Illum"
        em_lit.location = (-120, -40)
        em_lit.inputs["Color"].default_value = warm_col
        em_lit.inputs["Strength"].default_value = 28.0 if kind == "emissive" else 10.0

        mix_em = nt.nodes.new("ShaderNodeMixShader")
        mix_em.name = "Mix_Emission"
        mix_em.location = (120, 80)
        nt.links.new(lp.outputs["Is Camera Ray"], mix_em.inputs["Fac"])
        nt.links.new(em_lit.outputs["Emission"], mix_em.inputs[1])
        nt.links.new(em_cam.outputs["Emission"], mix_em.inputs[2])

        bsdf_off = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf_off.name = "Diffuser_Off"
        bsdf_off.location = (-120, -260)
        _set_input(bsdf_off, "Base Color", (0.76, 0.75, 0.72, 1.0))
        _set_input(bsdf_off, "Roughness", 0.35)

        mix_power = nt.nodes.new("ShaderNodeMixShader")
        mix_power.name = "LightPowerSwitch"
        mix_power.location = (360, 0)
        mix_power.inputs["Fac"].default_value = 1.0
        nt.links.new(bsdf_off.outputs["BSDF"], mix_power.inputs[1])
        nt.links.new(mix_em.outputs["Shader"], mix_power.inputs[2])
        nt.links.new(mix_power.outputs["Shader"], out.inputs["Surface"])

        if kind == "emissive_stack":
            with contextlib.suppress(AttributeError, TypeError, ValueError):
                mat.cycles.emission_sampling = "NONE"

        _MATERIAL_CACHE[mat_name] = mat
        return mat

    # 2. ARCHITECTURAL GLASS (zero-obstruction daylight + crisp Fresnel reflection)
    if kind in ("glass", "glass_skylight"):
        lp = nt.nodes.new("ShaderNodeLightPath")
        lp.location = (-350, 320)

        bypass = nt.nodes.new("ShaderNodeMath")
        bypass.operation = "MAXIMUM"
        bypass.location = (-100, 320)
        nt.links.new(lp.outputs["Is Shadow Ray"], bypass.inputs[0])
        nt.links.new(lp.outputs["Is Diffuse Ray"], bypass.inputs[1])

        trans_pass = nt.nodes.new("ShaderNodeBsdfTransparent")
        trans_pass.location = (100, 220)
        trans_pass.inputs["Color"].default_value = (0.98, 0.995, 1.0, 1.0)

        lw = nt.nodes.new("ShaderNodeLayerWeight")
        lw.location = (-350, 40)
        lw.inputs["Blend"].default_value = 0.14 if kind == "glass" else 0.18

        fres_map = nt.nodes.new("ShaderNodeMapRange")
        fres_map.location = (-120, 40)
        fres_map.clamp = True
        fres_map.inputs["From Min"].default_value = 0.0
        fres_map.inputs["From Max"].default_value = 1.0
        fres_map.inputs["To Min"].default_value = 0.06
        fres_map.inputs["To Max"].default_value = 0.82
        nt.links.new(lw.outputs["Fresnel"], fres_map.inputs["Value"])

        trans_vis = nt.nodes.new("ShaderNodeBsdfTransparent")
        trans_vis.location = (-120, -140)
        if kind == "glass":
            trans_vis.inputs["Color"].default_value = (0.86, 0.94, 0.97, 1.0)
        else:
            trans_vis.inputs["Color"].default_value = (0.90, 0.96, 0.99, 1.0)

        glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
        glossy.location = (-120, -280)
        glossy.inputs["Color"].default_value = (0.95, 0.98, 1.0, 1.0)
        glossy.inputs["Roughness"].default_value = spec.get("roughness", 0.03)

        glass_vis = nt.nodes.new("ShaderNodeMixShader")
        glass_vis.location = (120, -80)
        nt.links.new(fres_map.outputs["Result"], glass_vis.inputs["Fac"])
        nt.links.new(trans_vis.outputs["BSDF"], glass_vis.inputs[1])
        nt.links.new(glossy.outputs["BSDF"], glass_vis.inputs[2])

        final_mix = nt.nodes.new("ShaderNodeMixShader")
        final_mix.location = (360, 40)
        nt.links.new(bypass.outputs["Value"], final_mix.inputs["Fac"])
        nt.links.new(glass_vis.outputs["Shader"], final_mix.inputs[1])
        nt.links.new(trans_pass.outputs["BSDF"], final_mix.inputs[2])
        nt.links.new(final_mix.outputs["Shader"], out.inputs["Surface"])

        _MATERIAL_CACHE[mat_name] = mat
        return mat

    # 3. OPAQUE ARCHITECTURAL PRINCIPLED BSDF + PROCEDURAL MICRO-DETAIL
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (260, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-700, 0)
    pos_out = geom.outputs["Position"]

    base_srgb = spec["color"]
    max_luma = 0.84 if kind in ("plaster", "enamel") else 0.86
    base_lin = srgb_to_linear(base_srgb, max_luma=max_luma)
    rough = float(spec.get("roughness", 0.72))
    metal = float(spec.get("metallic", 0.0))

    _set_input(bsdf, "Base Color", (*base_lin, 1.0))
    _set_input(bsdf, "Roughness", rough)
    _set_input(bsdf, "Metallic", metal)
    _set_input(bsdf, "Specular IOR Level", 0.45)

    def connect_bump(height_socket, strength: float, distance: float):
        bump_node = nt.nodes.new("ShaderNodeBump")
        bump_node.location = (60, -240)
        bump_node.inputs["Strength"].default_value = strength
        bump_node.inputs["Distance"].default_value = distance
        nt.links.new(height_socket, bump_node.inputs["Height"])
        nt.links.new(bump_node.outputs["Normal"], bsdf.inputs["Normal"])

    def connect_roughness_var(fac_socket, r_min: float, r_max: float):
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.clamp = True
        mr.inputs["From Min"].default_value = 0.25
        mr.inputs["From Max"].default_value = 0.75
        mr.inputs["To Min"].default_value = r_min
        mr.inputs["To Max"].default_value = r_max
        nt.links.new(fac_socket, mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    if kind == "plaster":
        col_out, fac_out = _add_noise_mix_color(nt, base_lin, pos_out, scale=14.0, detail=6.0, roughness=0.65, delta=0.03)
        nt.links.new(col_out, bsdf.inputs["Base Color"])
        connect_roughness_var(fac_out, max(0.45, rough - 0.06), min(0.92, rough + 0.06))
        connect_bump(fac_out, strength=0.03, distance=0.002)

    elif kind == "brick":
        wave = nt.nodes.new("ShaderNodeTexWave")
        wave.wave_type = "BANDS"
        wave.bands_direction = "Z"
        wave.wave_profile = "SAW"
        wave.inputs["Scale"].default_value = 6.5
        wave.inputs["Distortion"].default_value = 0.35
        wave.inputs["Detail"].default_value = 2.0
        nt.links.new(pos_out, wave.inputs["Vector"])

        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.0
        ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
        ramp.color_ramp.elements[1].position = 0.14
        ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
        nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])

        col_brick, n_fac = _add_noise_mix_color(
            nt,
            base_lin,
            pos_out,
            scale=3.2,
            detail=6.0,
            roughness=0.68,
            delta=0.11,
            mapping_scale=(1.2, 1.2, 4.5),
        )
        mortar_col = (base_lin[0] * 0.78, base_lin[1] * 0.78, base_lin[2] * 0.76, 1.0)
        mix_mortar = nt.nodes.new("ShaderNodeMix")
        mix_mortar.data_type = "RGBA"
        mix_mortar.inputs["A"].default_value = mortar_col
        nt.links.new(ramp.outputs["Color"], mix_mortar.inputs["Factor"])
        nt.links.new(col_brick, mix_mortar.inputs["B"])
        nt.links.new(mix_mortar.outputs["Result"], bsdf.inputs["Base Color"])

        bmix = nt.nodes.new("ShaderNodeMath")
        bmix.operation = "MULTIPLY_ADD"
        nt.links.new(n_fac, bmix.inputs[0])
        bmix.inputs[1].default_value = 0.35
        nt.links.new(ramp.outputs["Color"], bmix.inputs[2])
        connect_bump(bmix.outputs["Value"], strength=0.14, distance=0.006)
        connect_roughness_var(n_fac, max(0.72, rough - 0.08), min(0.96, rough + 0.06))

    elif kind in ("birch", "wood"):
        grain_stretch = (1.4, 1.4, 7.5) if kind == "wood" else (2.0, 7.0, 2.0)
        col_out, fac_out = _add_noise_mix_color(
            nt,
            base_lin,
            pos_out,
            scale=5.5 if kind == "birch" else 6.5,
            detail=8.0,
            roughness=0.62,
            delta=0.10 if kind == "birch" else 0.12,
            distortion=0.85,
            mapping_scale=grain_stretch,
        )
        nt.links.new(col_out, bsdf.inputs["Base Color"])
        connect_roughness_var(fac_out, max(0.28, rough - 0.08), min(0.72, rough + 0.08))
        connect_bump(fac_out, strength=0.035 if kind == "birch" else 0.055, distance=0.002)
        if kind == "birch":
            _set_input(bsdf, "Coat Weight", 0.22)
            _set_input(bsdf, "Coat Roughness", 0.24)
        else:
            _set_input(bsdf, "Coat Weight", 0.08)
            _set_input(bsdf, "Coat Roughness", 0.35)

    elif kind == "linoleum":
        col_out, fac_out = _add_noise_mix_color(nt, base_lin, pos_out, scale=55.0, detail=6.0, roughness=0.6, delta=0.10)
        nt.links.new(col_out, bsdf.inputs["Base Color"])
        connect_roughness_var(fac_out, 0.32, 0.44)
        connect_bump(fac_out, strength=0.015, distance=0.001)
        _set_input(bsdf, "Coat Weight", 0.12)
        _set_input(bsdf, "Coat Roughness", 0.32)

    elif kind == "quarry_tile":
        col_out, fac_out = _add_noise_mix_color(nt, base_lin, pos_out, scale=4.5, detail=5.0, roughness=0.55, delta=0.10)
        nt.links.new(col_out, bsdf.inputs["Base Color"])
        connect_roughness_var(fac_out, 0.24, 0.38)
        connect_bump(fac_out, strength=0.025, distance=0.002)
        _set_input(bsdf, "Coat Weight", 0.30)
        _set_input(bsdf, "Coat Roughness", 0.18)

    elif kind == "carpet":
        col_out, fac_out = _add_noise_mix_color(nt, base_lin, pos_out, scale=95.0, detail=8.0, roughness=0.75, delta=0.08)
        nt.links.new(col_out, bsdf.inputs["Base Color"])
        connect_roughness_var(fac_out, 0.88, 0.96)
        connect_bump(fac_out, strength=0.07, distance=0.003)
        _set_input(bsdf, "Sheen Weight", 0.35)
        _set_input(bsdf, "Sheen Roughness", 0.60)
        _set_input(bsdf, "Specular IOR Level", 0.25)

    elif kind in ("concrete", "paving", "roof"):
        col_out, fac_out = _add_noise_mix_color(nt, base_lin, pos_out, scale=2.6, detail=8.0, roughness=0.70, delta=0.08)
        nt.links.new(col_out, bsdf.inputs["Base Color"])
        connect_roughness_var(fac_out, max(0.68, rough - 0.08), min(0.96, rough + 0.06))
        connect_bump(fac_out, strength=0.075, distance=0.004)

    elif kind == "aalto_bronze":
        # Hand-rubbed burnished antique cast bronze: bright warm golden-bronze on exposed ergonomic
        # grip rail, deeper oxidized bronze patina in recessed spine corners & around mounting screws!
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = 0.045
        dark_patina = (base_lin[0] * 0.44, base_lin[1] * 0.38, base_lin[2] * 0.32, 1.0)
        warm_grip = (min(1.0, base_lin[0] * 1.14), min(1.0, base_lin[1] * 1.10), min(1.0, base_lin[2] * 1.00), 1.0)
        ao_ramp = nt.nodes.new("ShaderNodeValToRGB")
        ao_ramp.color_ramp.elements[0].position = 0.28
        ao_ramp.color_ramp.elements[0].color = dark_patina
        ao_ramp.color_ramp.elements[1].position = 0.92
        ao_ramp.color_ramp.elements[1].color = warm_grip
        nt.links.new(ao.outputs["AO"], ao_ramp.inputs["Fac"])

        col_out, fac_out = _add_noise_mix_color(
            nt, base_lin, pos_out, scale=28.0, detail=7.0, roughness=0.65, delta=0.07
        )
        mix_pat = nt.nodes.new("ShaderNodeMix")
        mix_pat.data_type = "RGBA"
        mix_pat.inputs["Factor"].default_value = 0.22
        nt.links.new(ao_ramp.outputs["Color"], mix_pat.inputs["A"])
        nt.links.new(col_out, mix_pat.inputs["B"])
        nt.links.new(mix_pat.outputs["Result"], bsdf.inputs["Base Color"])

        # Smoother where hand-polished (high AO), slightly matte in recessed crevices (low AO)
        r_map = nt.nodes.new("ShaderNodeMapRange")
        r_map.clamp = True
        r_map.inputs["From Min"].default_value = 0.25
        r_map.inputs["From Max"].default_value = 0.95
        r_map.inputs["To Min"].default_value = 0.46
        r_map.inputs["To Max"].default_value = 0.24
        nt.links.new(ao.outputs["AO"], r_map.inputs["Value"])
        nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])
        connect_bump(fac_out, strength=0.018, distance=0.0008)

    elif kind in ("copper", "metal", "painted_steel"):
        col_out, fac_out = _add_noise_mix_color(
            nt,
            base_lin,
            pos_out,
            scale=3.0 if kind == "copper" else 12.0,
            detail=6.0,
            roughness=0.60,
            delta=0.10 if kind == "copper" else 0.05,
        )
        nt.links.new(col_out, bsdf.inputs["Base Color"])
        connect_roughness_var(fac_out, max(0.16, rough - 0.08), min(0.68, rough + 0.08))
        connect_bump(fac_out, strength=0.025, distance=0.0015)

    elif kind == "enamel":
        _set_input(bsdf, "Coat Weight", 0.38)
        _set_input(bsdf, "Coat Roughness", 0.14)

    elif kind == "book":
        col_out, fac_out = _add_noise_mix_color(nt, base_lin, pos_out, scale=18.0, detail=5.0, roughness=0.65, delta=0.14)
        nt.links.new(col_out, bsdf.inputs["Base Color"])
        connect_bump(fac_out, strength=0.03, distance=0.002)

    elif kind in ("grass", "earth"):
        col_out, fac_out = _add_noise_mix_color(nt, base_lin, pos_out, scale=0.45, detail=8.0, roughness=0.72, delta=0.18)
        nt.links.new(col_out, bsdf.inputs["Base Color"])
        connect_bump(fac_out, strength=0.14, distance=0.02)
        _set_input(bsdf, "Specular IOR Level", 0.20)

    elif kind == "foliage":
        col_out, fac_out = _add_noise_mix_color(nt, base_lin, pos_out, scale=2.2, detail=7.0, roughness=0.70, delta=0.16)
        nt.links.new(col_out, bsdf.inputs["Base Color"])
        connect_bump(fac_out, strength=0.15, distance=0.015)
        _set_input(bsdf, "Sheen Weight", 0.25)
        _set_input(bsdf, "Sheen Roughness", 0.55)
        _set_input(bsdf, "Specular IOR Level", 0.22)

    elif kind == "bark":
        col_out, fac_out = _add_noise_mix_color(
            nt,
            base_lin,
            pos_out,
            scale=5.0,
            detail=7.0,
            roughness=0.75,
            delta=0.16,
            mapping_scale=(2.0, 2.0, 0.5),
        )
        nt.links.new(col_out, bsdf.inputs["Base Color"])
        connect_bump(fac_out, strength=0.18, distance=0.008)

    if _ACTIVE_SITE_MODE == "broad_lidar":
        from scripts.materials_pbr import upgrade_material_for_broad_site

        upgrade_material_for_broad_site(mat, mat_name, spec, base_lin)

    _MATERIAL_CACHE[mat_name] = mat
    return mat


# =============================================================================
# APPROACH D / C / B CYCLES TREE SHADERS & LINKED-DATABLOCK INSTANCING
# =============================================================================


def build_cycles_tree_materials(tree_mode: str = "hero") -> dict[str, bpy.types.Material]:
    """Create Cycles PBR materials for Hybrid Tree slots (bark, foliage cards, maquette wafers)."""
    mats: dict[str, bpy.types.Material] = {}
    is_maq = tree_mode == "maquette"

    # Slot 0: Bark / Architectural Turned Walnut
    m_bark = bpy.data.materials.new("TreeBark_Hero")
    if m_bark.node_tree is None:
        m_bark.use_nodes = True
    nt = m_bark.node_tree
    nt.nodes.clear()
    n_out = nt.nodes.new("ShaderNodeOutputMaterial")
    n_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    n_col = nt.nodes.new("ShaderNodeAttribute")
    n_col.attribute_name = "Col"
    n_tc = nt.nodes.new("ShaderNodeTexCoord")
    n_map = nt.nodes.new("ShaderNodeMapping")
    n_map.inputs["Scale"].default_value = (12.0, 12.0, 2.4)
    n_noise = nt.nodes.new("ShaderNodeTexNoise")
    n_noise.inputs["Scale"].default_value = 4.5
    n_noise.inputs["Detail"].default_value = 7.0
    n_noise.inputs["Roughness"].default_value = 0.65
    n_bump = nt.nodes.new("ShaderNodeBump")
    n_bump.inputs["Strength"].default_value = 0.02 if is_maq else 0.24
    n_bump.inputs["Distance"].default_value = 0.03
    _set_input(n_bsdf, "Roughness", 0.56 if is_maq else 0.88)
    _set_input(n_bsdf, "Specular IOR Level", 0.32 if is_maq else 0.18)

    nt.links.new(n_tc.outputs["Object"], n_map.inputs["Vector"])
    nt.links.new(n_map.outputs["Vector"], n_noise.inputs["Vector"])
    nt.links.new(n_noise.outputs["Fac"], n_bump.inputs["Height"])
    nt.links.new(n_col.outputs["Color"], n_bsdf.inputs["Base Color"])
    nt.links.new(n_bump.outputs["Normal"], n_bsdf.inputs["Normal"])
    nt.links.new(n_bsdf.outputs["BSDF"], n_out.inputs["Surface"])
    mats["tree_0_bark"] = m_bark

    # Slot 1: Fallback Opaque Foliage
    m_fol = bpy.data.materials.new("TreeFoliage_Opaque")
    if m_fol.node_tree is None:
        m_fol.use_nodes = True
    nt = m_fol.node_tree
    nt.nodes.clear()
    n_out = nt.nodes.new("ShaderNodeOutputMaterial")
    n_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    n_col = nt.nodes.new("ShaderNodeAttribute")
    n_col.attribute_name = "Col"
    _set_input(n_bsdf, "Roughness", 0.74)
    nt.links.new(n_col.outputs["Color"], n_bsdf.inputs["Base Color"])
    nt.links.new(n_bsdf.outputs["BSDF"], n_out.inputs["Surface"])
    mats["tree_1_foliage"] = m_fol

    # Slot 2: Alpha-Cutout Botanical Sprig Cards (Approach C & Approach D)
    m_card = bpy.data.materials.new("TreeFoliageCard_Hero")
    if m_card.node_tree is None:
        m_card.use_nodes = True
    nt = m_card.node_tree
    nt.nodes.clear()
    n_out = nt.nodes.new("ShaderNodeOutputMaterial")

    n_tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(str(ATLAS_PATH), check_existing=True)
    img.colorspace_settings.name = "sRGB"
    img.alpha_mode = "STRAIGHT"
    n_tex.image = img

    n_col = nt.nodes.new("ShaderNodeAttribute")
    n_col.attribute_name = "Col"
    n_mul = nt.nodes.new("ShaderNodeMix")
    n_mul.data_type = "RGBA"
    n_mul.blend_type = "MULTIPLY"
    n_mul.inputs["Factor"].default_value = 1.0

    # Per-instance organic hue/value variation so 52 linked instances never look cloned
    n_obj = nt.nodes.new("ShaderNodeObjectInfo")
    n_hsv = nt.nodes.new("ShaderNodeHueSaturation")
    n_vmap = nt.nodes.new("ShaderNodeMapRange")
    n_vmap.inputs["To Min"].default_value = 0.88
    n_vmap.inputs["To Max"].default_value = 1.14
    n_hmap = nt.nodes.new("ShaderNodeMapRange")
    n_hmap.inputs["To Min"].default_value = 0.482
    n_hmap.inputs["To Max"].default_value = 0.518

    n_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_input(n_bsdf, "Roughness", 0.58)
    _set_input(n_bsdf, "Specular IOR Level", 0.30)

    n_trans_lift = nt.nodes.new("ShaderNodeHueSaturation")
    n_trans_lift.inputs["Value"].default_value = 1.45
    n_trans_lift.inputs["Saturation"].default_value = 1.10
    n_trans = nt.nodes.new("ShaderNodeBsdfTranslucent")
    n_fol_mix = nt.nodes.new("ShaderNodeMixShader")
    n_fol_mix.inputs["Fac"].default_value = 0.32

    n_alpha_ramp = nt.nodes.new("ShaderNodeValToRGB")
    n_alpha_ramp.color_ramp.elements[0].position = 0.25
    n_alpha_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    n_alpha_ramp.color_ramp.elements[1].position = 0.52
    n_alpha_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    n_transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    n_cut = nt.nodes.new("ShaderNodeMixShader")

    nt.links.new(n_tex.outputs["Color"], n_mul.inputs["A"])
    nt.links.new(n_col.outputs["Color"], n_mul.inputs["B"])
    nt.links.new(n_mul.outputs["Result"], n_hsv.inputs["Color"])
    nt.links.new(n_obj.outputs["Random"], n_vmap.inputs["Value"])
    nt.links.new(n_obj.outputs["Random"], n_hmap.inputs["Value"])
    nt.links.new(n_vmap.outputs["Result"], n_hsv.inputs["Value"])
    nt.links.new(n_hmap.outputs["Result"], n_hsv.inputs["Hue"])
    nt.links.new(n_hsv.outputs["Color"], n_bsdf.inputs["Base Color"])
    nt.links.new(n_hsv.outputs["Color"], n_trans_lift.inputs["Color"])
    nt.links.new(n_trans_lift.outputs["Color"], n_trans.inputs["Color"])
    nt.links.new(n_bsdf.outputs["BSDF"], n_fol_mix.inputs[1])
    nt.links.new(n_trans.outputs["BSDF"], n_fol_mix.inputs[2])
    nt.links.new(n_tex.outputs["Alpha"], n_alpha_ramp.inputs["Fac"])
    nt.links.new(n_alpha_ramp.outputs["Color"], n_cut.inputs["Fac"])
    nt.links.new(n_transp.outputs["BSDF"], n_cut.inputs[1])
    nt.links.new(n_fol_mix.outputs["Shader"], n_cut.inputs[2])
    nt.links.new(n_cut.outputs["Shader"], n_out.inputs["Surface"])
    mats["tree_2_card"] = m_card

    # Slot 3: Museum Architectural Maquette Frosted Celadon Wafers (Approach B)
    m_maq = bpy.data.materials.new("TreeMaquetteFrosted")
    if m_maq.node_tree is None:
        m_maq.use_nodes = True
    nt = m_maq.node_tree
    nt.nodes.clear()
    n_out = nt.nodes.new("ShaderNodeOutputMaterial")
    n_col = nt.nodes.new("ShaderNodeAttribute")
    n_col.attribute_name = "Col"
    n_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_input(n_bsdf, "Roughness", 0.44)
    _set_input(n_bsdf, "Specular IOR Level", 0.36)
    n_trans = nt.nodes.new("ShaderNodeBsdfTranslucent")
    n_mix1 = nt.nodes.new("ShaderNodeMixShader")
    n_mix1.inputs["Fac"].default_value = 0.24
    n_transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    n_mix2 = nt.nodes.new("ShaderNodeMixShader")
    n_mix2.inputs["Fac"].default_value = 0.14

    nt.links.new(n_col.outputs["Color"], n_bsdf.inputs["Base Color"])
    nt.links.new(n_col.outputs["Color"], n_trans.inputs["Color"])
    nt.links.new(n_bsdf.outputs["BSDF"], n_mix1.inputs[1])
    nt.links.new(n_trans.outputs["BSDF"], n_mix1.inputs[2])
    nt.links.new(n_mix1.outputs["Shader"], n_mix2.inputs[1])
    nt.links.new(n_transp.outputs["BSDF"], n_mix2.inputs[2])
    nt.links.new(n_mix2.outputs["Shader"], n_out.inputs["Surface"])
    mats["tree_3_maquette"] = m_maq

    for k, m in mats.items():
        _MATERIAL_CACHE[k] = m
    return mats


def _tree_data_to_blender_mesh(td, mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
    """Convert `TreeMeshData` into a Blender Mesh with custom split normals, UVs, and vertex colors."""
    n_tris = td.tri_count
    n_verts = n_tris * 3
    me = bpy.data.meshes.new(td.name)

    pos_arr = np.asarray(td.pos, dtype=np.float32).reshape((n_verts, 3))
    nrm_arr = np.asarray(td.nrm, dtype=np.float32).reshape((n_verts, 3))
    col_arr = np.asarray(td.col, dtype=np.float32).reshape((n_verts, 4))
    uv_arr = np.asarray(td.uv, dtype=np.float32).reshape((n_verts, 2))

    mat_arr = np.repeat(np.asarray(td.mat_ids, dtype=np.int32), 3)
    rgb = col_arr[:, :3]
    srgb_lin = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    lin_rgb = np.where((mat_arr == 2)[:, None], rgb, srgb_lin)
    col_lin = np.concatenate([lin_rgb, col_arr[:, 3:4]], axis=1).astype(np.float32)

    me.vertices.add(n_verts)
    me.vertices.foreach_set("co", pos_arr.ravel())

    me.loops.add(n_verts)
    me.loops.foreach_set("vertex_index", np.arange(n_verts, dtype=np.int32))

    me.polygons.add(n_tris)
    me.polygons.foreach_set("loop_start", np.arange(0, n_verts, 3, dtype=np.int32))
    me.polygons.foreach_set("loop_total", np.full(n_tris, 3, dtype=np.int32))
    me.polygons.foreach_set("material_index", np.asarray(td.mat_ids, dtype=np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(n_tris, dtype=bool))
    me.update()

    col_attr = me.color_attributes.new(name="Col", type="FLOAT_COLOR", domain="CORNER")
    col_attr.data.foreach_set("color", col_lin.ravel())

    uv_layer = me.uv_layers.new(name="UVMap")
    uv_layer.data.foreach_set("uv", uv_arr.ravel())

    me.normals_split_custom_set(nrm_arr)

    me.materials.append(mats["tree_0_bark"])
    me.materials.append(mats["tree_1_foliage"])
    me.materials.append(mats["tree_2_card"])
    me.materials.append(mats["tree_3_maquette"])
    return me


def populate_cycles_campus_trees(scene: bpy.types.Scene, tree_mode: str = "hero") -> int:
    """
    Populate all 52 surveyed Mount Angel campus trees from `docs/overlays/scene/campus_trees_meta.json`
    using linked-datablock instancing (`hero` Approach D, `cards` Approach C, or `maquette` Approach B).
    """
    if tree_mode == "off" or not TREES_META_PATH.is_file():
        return 0

    from ingetrazo_3d.components.tree_prototypes import (
        SPECIES_LIST,
        build_approach_b_prototype,
        build_approach_c_prototype,
        build_approach_d_hero_prototype,
    )

    meta = json.loads(TREES_META_PATH.read_text(encoding="utf-8"))
    trees = meta.get("trees", [])
    if not trees:
        return 0

    col = bpy.data.collections.new(f"9_Campus_Trees_{tree_mode}")
    scene.collection.children.link(col)

    tree_mats = build_cycles_tree_materials(tree_mode)
    proto_meshes: dict[tuple[str, int], bpy.types.Mesh] = {}
    for sp in SPECIES_LIST:
        if tree_mode == "hero":
            for var in (0, 1):
                td = build_approach_d_hero_prototype(sp, variant=var)
                proto_meshes[(sp, var)] = _tree_data_to_blender_mesh(td, tree_mats)
        elif tree_mode == "cards":
            td = build_approach_c_prototype(sp)
            proto_meshes[(sp, 0)] = _tree_data_to_blender_mesh(td, tree_mats)
        elif tree_mode == "maquette":
            td = build_approach_b_prototype(sp)
            proto_meshes[(sp, 0)] = _tree_data_to_blender_mesh(td, tree_mats)

    for row in trees:
        sp = row["species"]
        var = int(row.get("variant", 0)) if tree_mode == "hero" else 0
        me = proto_meshes[(sp, var)]
        obj = bpy.data.objects.new(f"Tree_{row['id']:02d}_{sp}", me)
        obj.location = (float(row["x_m"]), float(row["y_m"]), float(row["z_m"]))
        obj.rotation_euler = (0.0, 0.0, float(row["rot_rad"]))
        obj.scale = (float(row["sx"]), float(row["sy"]), float(row["sz"]))
        col.objects.link(obj)

    return len(trees)


# =============================================================================
# FAST NUMPY MESH IMPORTERS
# =============================================================================


def build_tri_soup_mesh(
    name: str,
    pos_flat: list[float],
    nrm_flat: list[float],
    col_flat: list[float],
    alpha_mode_default: str,
    layer_hint: str = "",
) -> bpy.types.Mesh | None:
    n_floats = len(pos_flat)
    if n_floats == 0:
        return None
    n_tris = n_floats // 9
    n_verts = n_tris * 3

    pos = np.asarray(pos_flat, dtype=np.float32)
    nrm = np.asarray(nrm_flat, dtype=np.float32).reshape((n_verts, 3))
    col = np.asarray(col_flat, dtype=np.float32).reshape((n_tris, 3, 4))

    f_rgba = col[:, 0, :]
    f_r = np.rint(f_rgba[:, 0] * 100.0).astype(np.int32)
    f_g = np.rint(f_rgba[:, 1] * 100.0).astype(np.int32)
    f_b = np.rint(f_rgba[:, 2] * 100.0).astype(np.int32)
    f_a = f_rgba[:, 3]

    if alpha_mode_default == "glass":
        f_mode = np.ones(n_tris, dtype=np.int32)
    else:
        f_mode = np.where(f_a >= 1.5, 2, np.where(f_a < 0.98, 1, 0)).astype(np.int32)

    keys = (f_r << 20) | (f_g << 10) | (f_b << 2) | f_mode
    uniq_keys, inv_idx = np.unique(keys, return_inverse=True)

    mesh = bpy.data.meshes.new(name)
    mesh.vertices.add(n_verts)
    mesh.vertices.foreach_set("co", pos)

    mesh.loops.add(n_verts)
    mesh.loops.foreach_set("vertex_index", np.arange(n_verts, dtype=np.int32))

    mesh.polygons.add(n_tris)
    mesh.polygons.foreach_set("loop_start", np.arange(0, n_verts, 3, dtype=np.int32))
    mesh.polygons.foreach_set("loop_total", np.full(n_tris, 3, dtype=np.int32))
    mesh.polygons.foreach_set("use_smooth", np.ones(n_tris, dtype=bool))

    slot_for_uniq = np.empty(len(uniq_keys), dtype=np.int32)
    mat_name_to_slot: dict[str, int] = {}
    mode_names = {0: "opaque", 1: "glass", 2: "emissive"}

    for ui, k in enumerate(uniq_keys.tolist()):
        r_i = (k >> 20) & 0x3FF
        g_i = (k >> 10) & 0x3FF
        b_i = (k >> 2) & 0xFF
        m_i = k & 0x3
        rgb = (r_i / 100.0, g_i / 100.0, b_i / 100.0)
        mat_name, spec = match_material_spec(rgb, mode_names[m_i], layer_hint=layer_hint)
        if mat_name not in mat_name_to_slot:
            mat = get_or_create_material(mat_name, spec)
            mat_name_to_slot[mat_name] = len(mesh.materials)
            mesh.materials.append(mat)
        slot_for_uniq[ui] = mat_name_to_slot[mat_name]

    poly_mat_indices = slot_for_uniq[inv_idx]
    mesh.polygons.foreach_set("material_index", poly_mat_indices)
    mesh.update(calc_edges=True)

    lens = np.linalg.norm(nrm, axis=1, keepdims=True)
    safe_nrm = np.where(lens > 1e-6, nrm / np.maximum(lens, 1e-6), np.array([0.0, 0.0, 1.0], dtype=np.float32))
    mesh.normals_split_custom_set(safe_nrm.tolist())
    return mesh


_UNIT_BOX_CORNERS = np.array(
    [
        [-0.5, -0.5, -0.5],
        [+0.5, -0.5, -0.5],
        [+0.5, +0.5, -0.5],
        [-0.5, +0.5, -0.5],
        [-0.5, -0.5, +0.5],
        [+0.5, -0.5, +0.5],
        [+0.5, +0.5, +0.5],
        [-0.5, +0.5, +0.5],
    ],
    dtype=np.float32,
)
_UNIT_BOX_QUADS = np.array(
    [
        [0, 3, 2, 1],
        [4, 5, 6, 7],
        [0, 1, 5, 4],
        [1, 2, 6, 5],
        [2, 3, 7, 6],
        [3, 0, 4, 7],
    ],
    dtype=np.int32,
)
# Per-loop BookUV coordinates for each of the 6 quads (24 loops x 2 floats):
#   Quad 0 (Bottom, Role=2), Quad 1 (Top Pages, Role=1),
#   Quad 2 (-Y Spine, Role=0), Quad 3 (+X End Cover, Role=2),
#   Quad 4 (+Y Spine, Role=0), Quad 5 (-X End Cover, Role=2).
_UNIT_BOX_LOOP_UVS = np.array(
    [
        # Quad 0: Bottom
        [0.0, 0.0], [0.0, 1.0], [1.0, 1.0], [1.0, 0.0],
        # Quad 1: Top Page Block (u across book thickness, v front-to-back depth)
        [0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0],
        # Quad 2: -Y Spine (u across spine width, v shelf-bottom -> top)
        [0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0],
        # Quad 3: +X End Cover
        [0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0],
        # Quad 4: +Y Spine (u across spine width, v shelf-bottom -> top)
        [0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0],
        # Quad 5: -X End Cover
        [0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0],
    ],
    dtype=np.float32,
)
_UNIT_BOX_FACE_ROLES = np.array([2.0, 1.0, 0.0, 2.0, 0.0, 2.0], dtype=np.float32)


def _hash_vec(a: np.ndarray, b: np.ndarray, c: np.ndarray, salt: float) -> np.ndarray:
    """Fast deterministic vectorized hash returning values in [0.0, 1.0)."""
    v = np.sin(a * 12.9898 + b * 78.233 + c * 37.719 + salt * 19.19) * 43758.5453
    return (v - np.floor(v)).astype(np.float32)


def _subdivide_book_unit_boxes(
    tx: np.ndarray,
    ty: np.ndarray,
    tz: np.ndarray,
    rot: np.ndarray,
    sx: np.ndarray,
    sy: np.ndarray,
    sz: np.ndarray,
    pal_idx: np.ndarray,
    is_book: np.ndarray,
    books_per_cluster: int = 6,
) -> tuple[
    np.ndarray,
    np.ndarray,
    np.ndarray,
    np.ndarray,
    np.ndarray,
    np.ndarray,
    np.ndarray,
    np.ndarray,
    np.ndarray,
]:
    """Expand each book-cluster box into stepped individual volumes with guaranteed shelf containment.

    Non-book boxes (birch dividers, shelves, battens, plinths) pass through untouched.
    Every generated book sits 100% flush on the original shelf (`z_bot`), never exceeds
    the original cluster height or depth envelope, and receives deterministic `(color, style, wear)`
    seeds with occasional matching 3-5 volume Abbey theology/periodical sets.
    """
    non_mask = ~is_book
    nb_n = int(np.sum(non_mask))
    bk_mask = is_book & (sx >= 0.10)
    bk_small = is_book & (~bk_mask)
    if np.any(bk_small):
        non_mask = non_mask | bk_small
        nb_n = int(np.sum(non_mask))

    bk_n = int(np.sum(bk_mask))
    if bk_n == 0:
        seeds = np.zeros((len(tx), 3), dtype=np.float32)
        return tx, ty, tz, rot, sx, sy, sz, pal_idx, seeds

    b_tx, b_ty, b_tz, b_rot = tx[bk_mask], ty[bk_mask], tz[bk_mask], rot[bk_mask]
    b_sx, b_sy, b_sz, b_pal = sx[bk_mask], sy[bk_mask], sz[bk_mask], pal_idx[bk_mask]

    k = int(books_per_cluster)
    # 1. Variable book spine thicknesses (0.55..1.55 relative weight -> ~2.0..5.8 cm per volume!)
    w_raw = np.stack(
        [0.55 + 1.00 * _hash_vec(b_tx, b_ty, b_tz, 1.0 + j * 3.17) for j in range(k)],
        axis=1,
    )
    # Occasional multi-volume set (~26% of clusters share matching uniform thickness, height & binding!)
    is_set = _hash_vec(b_tx, b_ty, b_tz, 91.7) < 0.26
    set_run_len = np.where(
        _hash_vec(b_tx, b_ty, b_tz, 93.3) < 0.55,
        np.minimum(k, 4),
        k,
    )
    set_start = np.where(
        is_set,
        np.floor(_hash_vec(b_tx, b_ty, b_tz, 95.1) * np.maximum(1, k - set_run_len + 1)).astype(np.int32),
        k + 1,
    )
    j_idx = np.arange(k, dtype=np.int32)[None, :]
    in_set = (j_idx >= set_start[:, None]) & (j_idx < (set_start + set_run_len)[:, None])

    w_raw = np.where(in_set, 0.96 + 0.08 * w_raw, w_raw)
    w_norm = w_raw / np.sum(w_raw, axis=1, keepdims=True)
    gap_m = 0.0014  # crisp 1.4 mm shadow gap between adjacent volumes
    avail_x = np.maximum(0.02, b_sx - gap_m * (k - 1))
    sub_sx = w_norm * avail_x[:, None]

    # Cumulative centers along local X in [-b_sx/2, +b_sx/2]
    left_edges = np.zeros((bk_n, k), dtype=np.float32)
    if k > 1:
        left_edges[:, 1:] = np.cumsum(sub_sx[:, :-1] + gap_m, axis=1)
    dx_local = -0.5 * b_sx[:, None] + left_edges + 0.5 * sub_sx

    # 2. Stepped heights (0.74..1.00 of cluster height, flush on z_bot -> zero shelf clipping!)
    r_h = np.stack([_hash_vec(b_tx, b_ty, b_tz, 21.0 + j * 5.13) for j in range(k)], axis=1)
    set_h = 0.86 + 0.13 * _hash_vec(b_tx, b_ty, b_tz, 29.7)[:, None]
    h_fac = np.where(in_set, np.clip(set_h + (r_h - 0.5) * 0.015, 0.74, 1.00), 0.74 + 0.26 * r_h)
    sub_sz = b_sz[:, None] * h_fac
    sub_tz = (b_tz - 0.5 * b_sz)[:, None] + 0.5 * sub_sz

    # 3. Staggered front/back depth (0.83..1.00 of cluster depth, strictly inside [-sy/2, +sy/2]!)
    r_d = np.stack([_hash_vec(b_tx, b_ty, b_tz, 41.0 + j * 7.23) for j in range(k)], axis=1)
    r_p = np.stack([_hash_vec(b_tx, b_ty, b_tz, 61.0 + j * 4.31) for j in range(k)], axis=1)
    set_d = 0.92 + 0.06 * _hash_vec(b_tx, b_ty, b_tz, 49.3)[:, None]
    d_fac = np.where(in_set, set_d, 0.83 + 0.17 * r_d)
    sub_sy = b_sy[:, None] * d_fac
    dy_local = np.where(
        in_set,
        (r_p - 0.5) * 0.15 * (b_sy[:, None] - sub_sy),
        (r_p - 0.5) * (b_sy[:, None] - sub_sy),
    )

    cos_b = np.cos(b_rot)[:, None]
    sin_b = np.sin(b_rot)[:, None]
    sub_tx = b_tx[:, None] + cos_b * dx_local - sin_b * dy_local
    sub_ty = b_ty[:, None] + sin_b * dx_local + cos_b * dy_local
    sub_rot = np.repeat(b_rot[:, None], k, axis=1)
    sub_pal = np.repeat(b_pal[:, None], k, axis=1)

    # 4. Deterministic per-volume `(color_hash, style_hash, wear_and_label_hash)`
    c_indiv = np.stack([_hash_vec(b_tx, b_ty, b_tz, 101.0 + j * 11.7) for j in range(k)], axis=1)
    s_indiv = np.stack([_hash_vec(b_tx, b_ty, b_tz, 131.0 + j * 13.3) for j in range(k)], axis=1)
    w_indiv = np.stack([_hash_vec(b_tx, b_ty, b_tz, 161.0 + j * 17.9) for j in range(k)], axis=1)
    c_set = _hash_vec(b_tx, b_ty, b_tz, 199.1)[:, None]
    s_set = _hash_vec(b_tx, b_ty, b_tz, 211.7)[:, None]

    sub_seed_c = np.where(in_set, c_set, c_indiv)
    sub_seed_s = np.where(in_set, s_set, s_indiv)
    sub_seeds = np.stack((sub_seed_c, sub_seed_s, w_indiv), axis=-1).reshape((-1, 3))

    out_tx = np.concatenate([tx[non_mask], sub_tx.reshape((-1,))])
    out_ty = np.concatenate([ty[non_mask], sub_ty.reshape((-1,))])
    out_tz = np.concatenate([tz[non_mask], sub_tz.reshape((-1,))])
    out_rot = np.concatenate([rot[non_mask], sub_rot.reshape((-1,))])
    out_sx = np.concatenate([sx[non_mask], sub_sx.reshape((-1,))])
    out_sy = np.concatenate([sy[non_mask], sub_sy.reshape((-1,))])
    out_sz = np.concatenate([sz[non_mask], sub_sz.reshape((-1,))])
    out_pal = np.concatenate([pal_idx[non_mask], sub_pal.reshape((-1,))])
    out_seeds = np.concatenate([np.zeros((nb_n, 3), dtype=np.float32), sub_seeds], axis=0)
    return out_tx, out_ty, out_tz, out_rot, out_sx, out_sy, out_sz, out_pal, out_seeds


def build_batched_unit_boxes_mesh(
    name: str,
    items: list[list],
    palette: list[list[float]],
    subdivide_books: bool = False,
) -> bpy.types.Mesh | None:
    n_in = len(items)
    if n_in == 0:
        return None

    arr = np.asarray(items, dtype=np.float32)
    tx, ty, tz, rot = arr[:, 0], arr[:, 1], arr[:, 2], arr[:, 3]
    sx = arr[:, 4] if arr.shape[1] >= 7 else np.ones(n_in, dtype=np.float32)
    sy = arr[:, 5] if arr.shape[1] >= 7 else np.ones(n_in, dtype=np.float32)
    sz = arr[:, 6] if arr.shape[1] >= 7 else np.ones(n_in, dtype=np.float32)
    pal_idx = arr[:, 7].astype(np.int32) if arr.shape[1] >= 8 else np.full(n_in, -1, dtype=np.int32)

    # Resolve palette slots upfront so we know exactly which boxes are `kind == "book"`
    uniq_pals = np.unique(pal_idx)
    pal_to_slot: dict[int, int] = {}
    book_pal_ids: set[int] = set()
    slot_mats: list[bpy.types.Material] = []
    for pi in uniq_pals.tolist():
        if 0 <= pi < len(palette):
            rgb = (float(palette[pi][0]), float(palette[pi][1]), float(palette[pi][2]))
        else:
            rgb = (0.82, 0.63, 0.40)
        mat_name, spec = match_material_spec(rgb, "opaque", layer_hint="stack_bar")
        if spec.get("kind") == "book":
            book_pal_ids.add(int(pi))
        mat = get_or_create_material(mat_name, spec)
        pal_to_slot[int(pi)] = len(slot_mats)
        slot_mats.append(mat)

    if subdivide_books and book_pal_ids:
        is_book = np.isin(pal_idx, list(book_pal_ids))
        tx, ty, tz, rot, sx, sy, sz, pal_idx, book_seeds = _subdivide_book_unit_boxes(
            tx, ty, tz, rot, sx, sy, sz, pal_idx, is_book, books_per_cluster=8
        )
    else:
        book_seeds = np.zeros((len(tx), 3), dtype=np.float32)

    n = len(tx)
    cos_r = np.cos(rot)[:, None]
    sin_r = np.sin(rot)[:, None]
    lx = _UNIT_BOX_CORNERS[None, :, 0] * sx[:, None]
    ly = _UNIT_BOX_CORNERS[None, :, 1] * sy[:, None]
    lz = _UNIT_BOX_CORNERS[None, :, 2] * sz[:, None]

    wx = cos_r * lx - sin_r * ly + tx[:, None]
    wy = sin_r * lx + cos_r * ly + ty[:, None]
    wz = lz + tz[:, None]

    coords = np.stack((wx, wy, wz), axis=-1).reshape((-1,))
    base_offsets = (np.arange(n, dtype=np.int32) * 8)[:, None, None]
    loop_verts = (base_offsets + _UNIT_BOX_QUADS[None, :, :]).reshape((-1,))

    n_verts = n * 8
    n_polys = n * 6
    n_loops = n * 24

    mesh = bpy.data.meshes.new(name)
    mesh.vertices.add(n_verts)
    mesh.vertices.foreach_set("co", coords)

    mesh.loops.add(n_loops)
    mesh.loops.foreach_set("vertex_index", loop_verts)

    mesh.polygons.add(n_polys)
    mesh.polygons.foreach_set("loop_start", np.arange(0, n_loops, 4, dtype=np.int32))
    mesh.polygons.foreach_set("loop_total", np.full(n_polys, 4, dtype=np.int32))
    mesh.polygons.foreach_set("use_smooth", np.zeros(n_polys, dtype=bool))

    for mat in slot_mats:
        mesh.materials.append(mat)

    box_slots = np.array([pal_to_slot[int(p)] for p in pal_idx.tolist()], dtype=np.int32)
    poly_slots = np.repeat(box_slots, 6)
    mesh.polygons.foreach_set("material_index", poly_slots)

    # Stamp BookUV (per-loop), BookFaceRole (per-face), and BookSeed (per-face) for procedural book spines
    if subdivide_books:
        uv_layer = mesh.uv_layers.new(name="BookUV")
        uv_flat = np.tile(_UNIT_BOX_LOOP_UVS, (n, 1)).reshape((-1,))
        uv_layer.data.foreach_set("uv", uv_flat)

        role_attr = mesh.attributes.new(name="BookFaceRole", type="FLOAT", domain="FACE")
        role_flat = np.tile(_UNIT_BOX_FACE_ROLES, n)
        role_attr.data.foreach_set("value", role_flat)

        seed_attr = mesh.attributes.new(name="BookSeed", type="FLOAT_VECTOR", domain="FACE")
        seed_flat = np.repeat(book_seeds, 6, axis=0).reshape((-1,))
        seed_attr.data.foreach_set("vector", seed_flat)

    mesh.update(calc_edges=True)
    return mesh


# =============================================================================
# TOGGLEABLE DAYTIME ARCHITECTURAL LIGHTING SYSTEM
# =============================================================================


def _add_area_light(
    col: bpy.types.Collection,
    name: str,
    location: tuple[float, float, float],
    energy: float,
    kelvin: float,
    *,
    shape: str = "DISK",
    size: float = 0.36,
    size_y: float = 0.20,
    spread_deg: float = 120.0,
    rot_euler: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bpy.types.Object:
    ldata = bpy.data.lights.new(name=name, type="AREA")
    ldata.shape = shape
    ldata.size = size
    if shape == "RECTANGLE":
        ldata.size_y = size_y
    ldata.energy = energy
    ldata.color = kelvin_to_linear_rgb(kelvin)
    if hasattr(ldata, "spread"):
        ldata.spread = math.radians(spread_deg)

    lobj = bpy.data.objects.new(name=name, object_data=ldata)
    lobj.location = location
    lobj.rotation_euler = rot_euler
    lobj.visible_camera = False
    col.objects.link(lobj)
    return lobj


def create_daytime_lighting(
    scene: bpy.types.Scene,
    lamp_instances: list[tuple[str, float, float, float, float]],
) -> dict[str, bpy.types.Collection]:
    """
    Build 3 toggleable daytime interior architectural lighting collections under
    `Daytime_Lighting` in the Blender Outliner (150 architectural light sources).
    """
    root_col = bpy.data.collections.new("Daytime_Lighting")
    scene.collection.children.link(root_col)

    col_ceiling = bpy.data.collections.new("Lights_Ceiling_Downlights")
    col_carrel = bpy.data.collections.new("Lights_Carrel_And_Bookcase")
    col_fixtures = bpy.data.collections.new("Lights_Mushroom_And_Fixtures")
    root_col.children.link(col_ceiling)
    root_col.children.link(col_carrel)
    root_col.children.link(col_fixtures)

    counts = {"ceiling": 0, "carrel": 0, "fixtures": 0}

    # 1. Lights_Ceiling_Downlights (Reflected Ceiling Plan 10-a10)
    z_fan = Z_FAN_CEIL_M - 0.055
    z_drum = Z_DRUM_BOT_M - 0.045
    z_south = Z_SOUTH_CEIL_M - 0.055

    fan_bands = [
        ("FanInner", 48.8, 9, 48.0, 156.0, 32.0),
        ("FanMid", 62.5, 10, 44.0, 160.0, 28.0),
        ("FanOuter", 76.0, 9, 46.0, 158.0, 24.0),
    ]
    for tag, r_ft, n_pts, d0, d1, watts in fan_bands:
        for i in range(n_pts):
            deg = d0 + (d1 - d0) * (i / max(1, n_pts - 1))
            xm, ym = xy_m(polar_ft(WP3A_FT, r_ft, deg))
            _add_area_light(
                col_ceiling, f"DL_{tag}_{i:02d}", (xm, ym, z_fan),
                energy=watts, kelvin=3200, shape="DISK", size=0.38, spread_deg=122.0,
            )
            counts["ceiling"] += 1

    # Control Desk inner parallel-slat zone recessed dark-baffle downlights (`10-a10`, `RF-07..10`, `CD-04/05`)
    # Strictly inside R < 14.9 ft (ZERO downlights in the outer 4'-1" radial cantilever overhang!)
    drum_sky_ft = ((-10.8, 8.8), (5.2, 8.8))
    drum_dl_pts: list[tuple[float, float]] = []
    for a_dc in (32.0, 60.0, 88.0, 116.0, 144.0, 168.0):
        px, py = polar_ft(WP_DESK_FT, 12.75, a_dc)
        if all(math.hypot(px - sx, py - sy) > 3.1 for sx, sy in drum_sky_ft):
            drum_dl_pts.append((px, py))
    drum_dl_pts.extend(
        [
            (-2.8, 8.8),
            (-10.8, 3.2),
            (-2.8, 2.0),
            (5.2, 3.2),
            (-11.0, -3.5),
            (-2.8, -3.8),
            (5.5, -3.5),
            (-11.0, -8.2),
            (5.5, -8.2),
        ]
    )
    for idx, (dx, dy) in enumerate(drum_dl_pts):
        xm, ym = xy_m((dx, dy))
        _add_area_light(
            col_ceiling, f"DL_Drum_{idx:02d}", (xm, ym, z_drum),
            energy=28.0, kelvin=3050, shape="DISK", size=0.28, spread_deg=110.0,
        )
        counts["ceiling"] += 1

    # White plaster soffit crescent pinhole downlights outside the floating drum (`RF-07/08/10`, flat `z_fan` ceiling)
    for idx, a_sof in enumerate((42.0, 62.0, 82.0, 102.0, 122.0, 142.0, 162.0)):
        xm, ym = xy_m(polar_ft(WP3A_FT, 22.8, a_sof))
        _add_area_light(
            col_ceiling, f"DL_SoffitCrescent_{idx:02d}", (xm, ym, z_fan),
            energy=22.0, kelvin=3100, shape="DISK", size=0.26, spread_deg=115.0,
        )
        counts["ceiling"] += 1

    # Entry Area 318 flat plaster ceiling downlights south of slatted drop header (`Y < -10.5`)
    entry_pts_ft = [
        (-14.0, -18.0, 30.0),
        (-4.0, -18.0, 32.0),
        (6.0, -18.0, 32.0),
        (14.0, -18.0, 30.0),
        (-14.0, -11.5, 28.0),
        (14.0, -11.5, 28.0),
    ]
    for idx, (ex, ey, watts) in enumerate(entry_pts_ft):
        xm, ym = xy_m((ex, ey))
        _add_area_light(
            col_ceiling, f"DL_Entry_{idx:02d}", (xm, ym, z_south),
            energy=watts, kelvin=3100, shape="DISK", size=0.38, spread_deg=125.0,
        )
        counts["ceiling"] += 1

    ref_pts_ft = [
        (-40.5, -12.0, 22.0),
        (-31.5, -12.0, 22.0),
        (-40.0, -2.5, 22.0),
        (-28.0, -2.0, 22.0),
    ]
    for idx, (rx, ry, watts) in enumerate(ref_pts_ft):
        xm, ym = xy_m((rx, ry))
        _add_area_light(
            col_ceiling, f"DL_Ref_{idx:02d}", (xm, ym, z_south),
            energy=watts, kelvin=3100, shape="DISK", size=0.42, spread_deg=125.0,
        )
        counts["ceiling"] += 1

    lounge_pts_ft = [
        (26.0, 4.0, 26.0),
        (38.0, 6.0, 28.0),
        (38.0, 17.5, 28.0),
        (40.0, 28.0, 28.0),
    ]
    for idx, (lx, ly, watts) in enumerate(lounge_pts_ft):
        xm, ym = xy_m((lx, ly))
        _add_area_light(
            col_ceiling, f"DL_Lounge_{idx:02d}", (xm, ym, z_south),
            energy=watts, kelvin=3150, shape="DISK", size=0.42, spread_deg=125.0,
        )
        counts["ceiling"] += 1

    # 2. Lights_Carrel_And_Bookcase
    carrel_bays = [
        ("BayAB", WP4_FT, WP5_FT),
        ("BayBC", WP5_FT, WP6_FT),
        ("BayCD", WP6_FT, WP8_FT),
        ("BayDE", WP8_FT, WP10_FT),
    ]
    for btag, p0, p1 in carrel_bays:
        vx, vy = p1[0] - p0[0], p1[1] - p0[1]
        bay_len_ft = math.hypot(vx, vy)
        ux, uy = vx / bay_len_ft, vy / bay_len_ft
        nx, ny = uy, -ux
        ang = math.atan2(uy, ux)
        mid_x = 0.5 * (p0[0] + p1[0]) + nx * 3.2
        mid_y = 0.5 * (p0[1] + p1[1]) + ny * 3.2
        xm, ym = xy_m((mid_x, mid_y))
        strip_len_m = (bay_len_ft * 0.72) * FT_TO_M
        _add_area_light(
            col_carrel, f"CarrelCove_{btag}", (xm, ym, Z_L3_M + 2.06),
            energy=52.0, kelvin=3100, shape="RECTANGLE",
            size=strip_len_m, size_y=0.18, spread_deg=115.0,
            rot_euler=(0.0, 0.0, ang),
        )
        counts["carrel"] += 1

    l3_stack_aisles = [
        (161.5, 50.5, 71.5),
        (155.5, 50.5, 71.5),
        (149.6, 50.5, 71.5),
        (130.4, 50.5, 70.5),
        (124.0, 50.5, 71.5),
        (117.6, 50.5, 71.5),
        (111.2, 50.5, 70.5),
        (91.8, 50.5, 71.5),
        (85.8, 50.5, 73.5),
        (79.8, 50.5, 74.5),
        (73.8, 50.5, 74.5),
        (56.0, 52.5, 76.5),
        (51.0, 52.5, 76.5),
        (46.0, 52.5, 75.5),
    ]
    for idx, (deg, r0, r1) in enumerate(l3_stack_aisles):
        r_mid = 0.5 * (r0 + r1)
        xm, ym = xy_m(polar_ft(WP3A_FT, r_mid, deg))
        len_m = (r1 - r0) * FT_TO_M
        _add_area_light(
            col_carrel, f"L3_StackStrip_{idx:02d}", (xm, ym, Z_L3_M + 2.38),
            energy=30.0, kelvin=3200, shape="RECTANGLE",
            size=len_m, size_y=0.22, spread_deg=112.0,
            rot_euler=(0.0, 0.0, math.radians(deg)),
        )
        counts["carrel"] += 1

    n_mezz_segs = 8
    m_d0, m_d1 = 48.0, 156.0
    for idx in range(n_mezz_segs):
        deg = m_d0 + (m_d1 - m_d0) * ((idx + 0.5) / n_mezz_segs)
        xm, ym = xy_m(polar_ft(WP3A_FT, 23.2, deg))
        arc_len_m = (23.2 * math.radians((m_d1 - m_d0) / n_mezz_segs) * 0.90) * FT_TO_M
        _add_area_light(
            col_carrel, f"MezzBookwallCove_{idx:02d}", (xm, ym, -0.24),
            energy=18.0, kelvin=2950, shape="RECTANGLE",
            size=arc_len_m, size_y=0.16, spread_deg=115.0,
            rot_euler=(0.0, 0.0, math.radians(deg + 90.0)),
        )
        counts["carrel"] += 1

    l2_strips = [
        (65.0, 34.5, 51.0), (77.0, 34.5, 51.0), (89.0, 34.5, 51.0),
        (101.0, 34.5, 51.0), (113.0, 34.5, 51.0), (125.0, 34.5, 51.0),
        (137.0, 34.5, 51.0), (149.0, 36.0, 52.0),
        (54.0, 58.0, 76.0), (82.0, 57.0, 72.0), (118.0, 57.0, 72.0), (154.0, 57.0, 72.0),
    ]
    for idx, (deg, r0, r1) in enumerate(l2_strips):
        r_mid = 0.5 * (r0 + r1)
        xm, ym = xy_m(polar_ft(WP3A_FT, r_mid, deg))
        len_m = (r1 - r0) * FT_TO_M
        _add_area_light(
            col_carrel, f"L2_StackStrip_{idx:02d}", (xm, ym, Z_L2_M + 2.22),
            energy=34.0, kelvin=3200, shape="RECTANGLE",
            size=len_m, size_y=0.20, spread_deg=118.0,
            rot_euler=(0.0, 0.0, math.radians(deg)),
        )
        counts["carrel"] += 1

    # Level 1 (-28'-6") lower hillside bookstack overhead strips so all 3 tiers glow in sections & dusk views
    l1_strips = [
        (60.0, 48.0, 74.0), (76.0, 48.0, 74.0), (92.0, 48.0, 74.0), (108.0, 48.0, 74.0),
        (124.0, 48.0, 74.0), (140.0, 48.0, 74.0), (154.0, 50.0, 74.0), (100.0, 36.0, 48.0),
    ]
    for idx, (deg, r0, r1) in enumerate(l1_strips):
        r_mid = 0.5 * (r0 + r1)
        xm, ym = xy_m(polar_ft(WP3A_FT, r_mid, deg))
        len_m = (r1 - r0) * FT_TO_M
        _add_area_light(
            col_carrel, f"L1_StackStrip_{idx:02d}", (xm, ym, Z_L1_M + 2.22),
            energy=44.0, kelvin=3200, shape="RECTANGLE",
            size=len_m, size_y=0.22, spread_deg=120.0,
            rot_euler=(0.0, 0.0, math.radians(deg)),
        )
        counts["carrel"] += 1

    # Lower South Utility / Stair Hall / Bindery / Archive vaults (L2 & L1) strictly inside Grid 4 (`Y >= -21.5 ft`)
    lower_south_pts_ft = [
        (-14.0, -14.0, Z_L2_M + 3.3, 28.0),
        (-14.0, 2.0, Z_L2_M + 3.3, 26.0),
        (-14.0, 16.0, Z_L2_M + 2.6, 24.0),
        (-14.0, -10.0, Z_L1_M + 3.3, 26.0),
        (-14.0, 6.0, Z_L1_M + 3.3, 28.0),
        (-14.0, 22.0, Z_L1_M + 3.0, 26.0),
    ]
    for idx, (sx, sy, sz_m, watts) in enumerate(lower_south_pts_ft):
        xm, ym = xy_m((sx, sy))
        _add_area_light(
            col_ceiling, f"DL_LowerSouth_{idx:02d}", (xm, ym, sz_m),
            energy=watts, kelvin=3050, shape="DISK", size=0.65, spread_deg=140.0,
        )
        counts["ceiling"] += 1

    # 3. Lights_Mushroom_And_Fixtures
    for idx, (cid, tx, ty, tz, rot) in enumerate(lamp_instances):
        local_r = 0.44 if cid == "aalto_parapet_lamp" else 0.425
        wx = tx + local_r * math.cos(rot)
        wy = ty + local_r * math.sin(rot)
        wz = tz + 1.252
        _add_area_light(
            col_fixtures, f"Lamp_{cid}_{idx:02d}", (wx, wy, wz),
            energy=11.0, kelvin=2850, shape="DISK", size=0.22, spread_deg=135.0,
        )
        counts["fixtures"] += 1

    # Concealed indirect upward cove wash tucked behind the white drum cove lip (`R = 18.35 ft`, `z = 2.99 m`)
    # Pointing UPWARD (`rot_x = pi`) onto the recessed white plaster drum riser & ceiling soffit (`RF-07`, `RF-08`, `RF-09`)!
    for idx in range(8):
        deg = 22.0 + (172.0 - 22.0) * (idx / 7.0)
        xm, ym = xy_m(polar_ft(WP_DESK_FT, 18.35, deg))
        _add_area_light(
            col_fixtures, f"DrumCoveWash_{idx:02d}", (xm, ym, 2.995),
            energy=38.0, kelvin=2950, shape="RECTANGLE",
            size=1.55, size_y=0.16, spread_deg=140.0,
            rot_euler=(math.pi, 0.0, math.radians(deg + 90.0)),
        )
        counts["fixtures"] += 1

    # Recessed North Daylight Scoop `1'-0" x 10"` Plaster Cove indirect fluorescent uplights (`18-a18` Sec. 4 & `RF-08`)
    # Pointing UPWARD (`rot_x = pi`) from inside the cove trough (`R = 29.25 ft`, `z = 3.59 m`) onto the smooth
    # `R = 7'-4"` circular concave plaster vault!
    for idx in range(8):
        deg = 51.0 + (152.0 - 51.0) * (idx / 7.0)
        xm, ym = xy_m(polar_ft(WP3A_FT, 29.25, deg))
        _add_area_light(
            col_fixtures, f"SkylightCoveWash_{idx:02d}", (xm, ym, 3.59),
            energy=42.0, kelvin=3050, shape="RECTANGLE",
            size=1.80, size_y=0.16, spread_deg=120.0,
            rot_euler=(math.pi, 0.0, math.radians(deg + 90.0)),
        )
        counts["fixtures"] += 1

    idx_l = 0
    for lx in (-22.0, -9.2, 3.6):
        for ly in (-45.0, -35.5, -26.5):
            xm, ym = xy_m((lx, ly))
            _add_area_light(
                col_fixtures, f"LobbyRing_{idx_l:02d}", (xm, ym, Z_SOUTH_CEIL_M - 0.43),
                energy=28.0, kelvin=3000, shape="DISK", size=0.45, spread_deg=130.0,
            )
            idx_l += 1
            counts["fixtures"] += 1

    aud_pendants = [
        (29.0, -49.0), (38.0, -50.5), (30.5, -40.5),
        (39.0, -41.5), (47.5, -41.0), (35.0, -32.5),
        (44.0, -32.5), (52.0, -33.0), (45.0, -47.0),
    ]
    z_aud_emit = Z_LOBBY_M + 2.75 - 0.06
    for idx, (px, py) in enumerate(aud_pendants):
        xm, ym = xy_m((px, py))
        _add_area_light(
            col_fixtures, f"AudPendant_{idx:02d}", (xm, ym, z_aud_emit),
            energy=28.0, kelvin=3000, shape="DISK", size=0.38, spread_deg=128.0,
        )
        counts["fixtures"] += 1

    print(
        f"[lights] Created toggleable Daytime_Lighting: "
        f"ceiling={counts['ceiling']}, carrel/bookcase={counts['carrel']}, "
        f"mushroom/fixtures={counts['fixtures']} (total={sum(counts.values())})"
    )
    return {
        "root": root_col,
        "ceiling": col_ceiling,
        "carrel": col_carrel,
        "fixtures": col_fixtures,
    }


def set_lighting_mode(
    light_cols: dict[str, bpy.types.Collection],
    mode: str = "day_all",
    enabled_groups: set[str] | None = None,
    energy_scale: float = 1.0,
    group_scales: dict[str, float] | None = None,
) -> None:
    """Toggle or smoothly scale interior artificial lighting across the 3 Outliner collections & emissives."""
    is_on = mode.lower() in ("on", "day_all", "true", "1")
    active = (
        enabled_groups
        if (is_on and enabled_groups is not None)
        else ({"ceiling", "carrel", "fixtures"} if is_on else set())
    )
    base_scale = max(0.0, float(energy_scale))

    resolved: dict[str, float] = {}
    for key in ("ceiling", "carrel", "fixtures"):
        if group_scales is not None and key in group_scales:
            s = max(0.0, float(group_scales[key])) if is_on else 0.0
        else:
            s = base_scale if (key in active) else 0.0
        resolved[key] = s

        col = light_cols.get(key)
        if col is None:
            continue
        hide = s <= 1e-4
        col.hide_render = hide
        col.hide_viewport = hide
        for obj in col.objects:
            if obj.type == "LIGHT" and obj.data is not None:
                if "_base_energy" not in obj.data:
                    obj.data["_base_energy"] = float(obj.data.energy)
                obj.data.energy = float(obj.data["_base_energy"]) * s

    carrel_s = resolved["carrel"]
    main_s = max(resolved["fixtures"], resolved["ceiling"])
    for mat in bpy.data.materials:
        if not mat.name.startswith("lamp_glow") or mat.node_tree is None:
            continue
        ms = carrel_s if mat.name.startswith("lamp_glow_stack") else main_s
        sw = mat.node_tree.nodes.get("LightPowerSwitch")
        if sw is not None:
            sw.inputs["Fac"].default_value = min(1.0, ms)
        for node in mat.node_tree.nodes:
            if node.type == "EMISSION":
                if "_base_str" not in node:
                    node["_base_str"] = float(node.inputs["Strength"].default_value)
                node.inputs["Strength"].default_value = float(node["_base_str"]) * max(0.0, ms * 0.85)


# =============================================================================
# SCENE ASSEMBLY, WORLD SKY & CAMERAS
# =============================================================================


def clear_scene() -> None:
    global _ACTIVE_SITE_MODE
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _MATERIAL_CACHE.clear()
    _ACTIVE_SITE_MODE = "legacy"


def update_cascade_horizon_for_sun(
    scene: bpy.types.Scene,
    sun_elev_rad: float,
    star_boost: float = 1.0,
) -> None:
    """Modulate Cascade panorama, midnight-indigo night glow & emerging starfield with solar elevation."""
    world = scene.world
    if world is None or not world.use_nodes or world.node_tree is None:
        return
    nt = world.node_tree
    bg_casc = nt.nodes.get("CascadePanorama")
    n_tint = nt.nodes.get("CascadeTint")
    bg_night = nt.nodes.get("NightSkyGlow")
    bg_stars = nt.nodes.get("StarfieldBackground")

    alt_deg = math.degrees(sun_elev_rad)

    def _ss(e0: float, e1: float, x: float) -> float:
        t = max(0.0, min(1.0, (x - e0) / max(1e-6, e1 - e0)))
        return t * t * (3.0 - 2.0 * t)

    day_t = _ss(-5.5, 20.0, alt_deg)
    gold_t = _ss(-3.0, 6.0, alt_deg) * (1.0 - _ss(8.0, 22.0, alt_deg))
    night_t = 1.0 - _ss(-9.5, -2.0, alt_deg)
    star_t = (1.0 - _ss(-9.2, -2.6, alt_deg)) ** 1.45

    if bg_casc is not None:
        # Matches NishitaSky * WORLD_SKY_STRENGTH (~0.20) horizon radiance at midday (~2.35),
        # settling gently into dark silhouette foothills after sunset.
        strength = 0.006 + 0.034 * (1.0 - night_t) + 2.31 * day_t
        bg_casc.inputs["Strength"].default_value = strength

    if n_tint is not None:
        # Crisp alpine daylight -> rose-gold alpenglow near sunrise/sunset -> deep indigo night
        r = (0.18 + 0.10 * (1.0 - night_t) + 0.72 * day_t) + 0.16 * gold_t
        g = (0.24 + 0.10 * (1.0 - night_t) + 0.66 * day_t) - 0.10 * gold_t
        b = (0.42 + 0.10 * (1.0 - night_t) + 0.48 * day_t) - 0.24 * gold_t
        n_tint.outputs[0].default_value = (r, g, b, 1.0)

    if bg_night is not None:
        bg_night.inputs["Strength"].default_value = 0.44 * night_t

    if bg_stars is not None:
        bg_stars.inputs["Strength"].default_value = max(0.0, float(star_boost)) * star_t

    if _ACTIVE_SITE_MODE == "broad_lidar":
        from scripts.materials_pbr import update_broad_site_atmosphere

        update_broad_site_atmosphere(sun_elev_rad)


def setup_world_sky(scene: bpy.types.Scene):
    """Create Blender 5.2 MULTIPLE_SCATTERING Nishita physical sky world with Cascade Mt. Hood horizon."""
    world = bpy.data.worlds.new("MountAngel_Sky")
    if world.node_tree is None:
        world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.name = "NishitaSky"
    sky.location = (-320, 140)
    sky.sky_type = "MULTIPLE_SCATTERING"
    sky.sun_disc = True
    sky.sun_size = math.radians(0.545)
    sky.sun_intensity = 1.0
    sky.altitude = 150.0
    sky.air_density = 1.0
    sky.aerosol_density = 1.45
    sky.ozone_density = 1.25
    sky.ground_albedo = 0.38

    bg_sky = nt.nodes.new("ShaderNodeBackground")
    bg_sky.name = "SkyBackground"
    bg_sky.location = (-40, 140)
    bg_sky.inputs["Strength"].default_value = WORLD_SKY_STRENGTH
    nt.links.new(sky.outputs["Color"], bg_sky.inputs["Color"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-1040, -160)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-840, -160)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (-420, 340)

    # Visible to direct Camera rays AND Transmission rays (so Mt. Hood appears cleanly through glass windows!)
    vis_ray = nt.nodes.new("ShaderNodeMath")
    vis_ray.operation = "MAXIMUM"
    vis_ray.location = (-200, 260)
    nt.links.new(lp.outputs["Is Camera Ray"], vis_ray.inputs[0])
    nt.links.new(lp.outputs["Is Transmission Ray"], vis_ray.inputs[1])

    pano_path = REPO_ROOT / "assets" / "cascade_horizon_band.png"
    if pano_path.exists():
        # Exact surveyed 360-deg Cascade Range & Mt. Hood horizon band (elev [-14 deg, +8 deg])
        n_atan = nt.nodes.new("ShaderNodeMath")
        n_atan.operation = "ARCTAN2"
        n_atan.location = (-640, -80)
        nt.links.new(sep.outputs["Y"], n_atan.inputs[0])
        nt.links.new(sep.outputs["X"], n_atan.inputs[1])

        n_u = nt.nodes.new("ShaderNodeMapRange")
        n_u.clamp = False
        n_u.location = (-460, -80)
        n_u.inputs["From Min"].default_value = -math.pi
        n_u.inputs["From Max"].default_value = math.pi
        n_u.inputs["To Min"].default_value = 0.0
        n_u.inputs["To Max"].default_value = 1.0
        nt.links.new(n_atan.outputs["Value"], n_u.inputs["Value"])

        n_asin = nt.nodes.new("ShaderNodeMath")
        n_asin.operation = "ARCSINE"
        n_asin.location = (-640, -280)
        nt.links.new(sep.outputs["Z"], n_asin.inputs[0])

        n_v = nt.nodes.new("ShaderNodeMapRange")
        n_v.clamp = True
        n_v.location = (-460, -280)
        n_v.inputs["From Min"].default_value = math.radians(-14.0)
        n_v.inputs["From Max"].default_value = math.radians(8.0)
        n_v.inputs["To Min"].default_value = 0.001
        n_v.inputs["To Max"].default_value = 0.999
        nt.links.new(n_asin.outputs["Value"], n_v.inputs["Value"])

        n_uv = nt.nodes.new("ShaderNodeCombineXYZ")
        n_uv.location = (-280, -180)
        nt.links.new(n_u.outputs["Result"], n_uv.inputs["X"])
        nt.links.new(n_v.outputs["Result"], n_uv.inputs["Y"])

        img_node = nt.nodes.new("ShaderNodeTexImage")
        img_node.name = "CascadeHorizonTex"
        img_node.location = (-100, -260)
        img_node.extension = "REPEAT"
        img_node.interpolation = "Linear"
        img = bpy.data.images.load(str(pano_path), check_existing=True)
        img.colorspace_settings.name = "sRGB"
        img_node.image = img
        nt.links.new(n_uv.outputs["Vector"], img_node.inputs["Vector"])

        n_tint = nt.nodes.new("ShaderNodeRGB")
        n_tint.name = "CascadeTint"
        n_tint.location = (-100, -520)
        n_tint.outputs[0].default_value = (1.0, 1.0, 1.0, 1.0)

        n_mul_col = nt.nodes.new("ShaderNodeMix")
        n_mul_col.data_type = "RGBA"
        n_mul_col.blend_type = "MULTIPLY"
        n_mul_col.location = (160, -300)
        n_mul_col.inputs["Factor"].default_value = 1.0
        nt.links.new(img_node.outputs["Color"], n_mul_col.inputs[6])
        nt.links.new(n_tint.outputs[0], n_mul_col.inputs[7])

        bg_casc = nt.nodes.new("ShaderNodeBackground")
        bg_casc.name = "CascadePanorama"
        bg_casc.location = (360, -260)
        bg_casc.inputs["Strength"].default_value = 1.95
        nt.links.new(n_mul_col.outputs[2], bg_casc.inputs["Color"])

        cam_mask = nt.nodes.new("ShaderNodeMath")
        cam_mask.operation = "MULTIPLY"
        cam_mask.location = (220, 40)
        nt.links.new(img_node.outputs["Alpha"], cam_mask.inputs[0])
        nt.links.new(vis_ray.outputs["Value"], cam_mask.inputs[1])

        mix_bg = nt.nodes.new("ShaderNodeMixShader")
        mix_bg.location = (560, 40)
        nt.links.new(cam_mask.outputs["Value"], mix_bg.inputs["Fac"])
        nt.links.new(bg_sky.outputs["Background"], mix_bg.inputs[1])
        nt.links.new(bg_casc.outputs["Background"], mix_bg.inputs[2])
        final_bg = mix_bg
        pano_alpha_sock = img_node.outputs["Alpha"]
    else:
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.location = (-340, -160)
        mr.interpolation_type = "SMOOTHSTEP"
        mr.clamp = True
        mr.inputs["From Min"].default_value = -0.045
        mr.inputs["From Max"].default_value = 0.006
        mr.inputs["To Min"].default_value = 1.0
        mr.inputs["To Max"].default_value = 0.0
        nt.links.new(sep.outputs["Z"], mr.inputs["Value"])

        cam_below = nt.nodes.new("ShaderNodeMath")
        cam_below.operation = "MULTIPLY"
        cam_below.location = (-80, -100)
        nt.links.new(mr.outputs["Result"], cam_below.inputs[0])
        nt.links.new(vis_ray.outputs["Value"], cam_below.inputs[1])

        bg_mist = nt.nodes.new("ShaderNodeBackground")
        bg_mist.name = "ValleyHorizonMist"
        bg_mist.location = (-40, -280)
        bg_mist.inputs["Color"].default_value = (0.64, 0.74, 0.84, 1.0)
        bg_mist.inputs["Strength"].default_value = 1.65

        mix_bg = nt.nodes.new("ShaderNodeMixShader")
        mix_bg.location = (220, 40)
        nt.links.new(cam_below.outputs["Value"], mix_bg.inputs["Fac"])
        nt.links.new(bg_sky.outputs["Background"], mix_bg.inputs[1])
        nt.links.new(bg_mist.outputs["Background"], mix_bg.inputs[2])
        final_bg = mix_bg
        pano_alpha_sock = None

    # --- Velvet Midnight-Indigo Night Airglow & Two-Layer Procedural Astronomical Starfield ---
    # Both default to Strength=0.0 during daylight (alt_deg > -2 deg) for zero daytime overhead.
    n_night_z = nt.nodes.new("ShaderNodeMapRange")
    n_night_z.clamp = True
    n_night_z.interpolation_type = "SMOOTHSTEP"
    n_night_z.inputs["From Min"].default_value = -0.02
    n_night_z.inputs["From Max"].default_value = 0.48
    n_night_z.inputs["To Min"].default_value = 0.0
    n_night_z.inputs["To Max"].default_value = 1.0
    nt.links.new(sep.outputs["Z"], n_night_z.inputs["Value"])

    n_night_ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr_n = n_night_ramp.color_ramp
    cr_n.elements[0].position = 0.0
    cr_n.elements[0].color = (0.032, 0.056, 0.122, 1.0)
    cr_n.elements[1].position = 1.0
    cr_n.elements[1].color = (0.003, 0.007, 0.024, 1.0)
    el_mid = cr_n.elements.new(0.28)
    el_mid.color = (0.011, 0.022, 0.058, 1.0)
    nt.links.new(n_night_z.outputs["Result"], n_night_ramp.inputs["Fac"])

    bg_night = nt.nodes.new("ShaderNodeBackground")
    bg_night.name = "NightSkyGlow"
    bg_night.inputs["Strength"].default_value = 0.0
    nt.links.new(n_night_ramp.outputs["Color"], bg_night.inputs["Color"])

    n_night_mask = nt.nodes.new("ShaderNodeMath")
    n_night_mask.operation = "MULTIPLY"
    nt.links.new(vis_ray.outputs["Value"], n_night_mask.inputs[0])
    n_above_hor = nt.nodes.new("ShaderNodeMapRange")
    n_above_hor.clamp = True
    n_above_hor.interpolation_type = "SMOOTHSTEP"
    n_above_hor.inputs["From Min"].default_value = -0.03
    n_above_hor.inputs["From Max"].default_value = 0.04
    n_above_hor.inputs["To Min"].default_value = 0.15
    n_above_hor.inputs["To Max"].default_value = 1.0
    nt.links.new(sep.outputs["Z"], n_above_hor.inputs["Value"])
    nt.links.new(n_above_hor.outputs["Result"], n_night_mask.inputs[1])

    bg_zero = nt.nodes.new("ShaderNodeBackground")
    bg_zero.inputs["Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    bg_zero.inputs["Strength"].default_value = 0.0

    mix_night = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(n_night_mask.outputs["Value"], mix_night.inputs["Fac"])
    nt.links.new(bg_zero.outputs["Background"], mix_night.inputs[1])
    nt.links.new(bg_night.outputs["Background"], mix_night.inputs[2])

    # Layer A: Hero 1st-2nd magnitude stars (spectral color-tinted, OIDN-stable 2-3 px QHD cores)
    n_vor_hi = nt.nodes.new("ShaderNodeTexVoronoi")
    n_vor_hi.voronoi_dimensions = "3D"
    n_vor_hi.feature = "F1"
    n_vor_hi.inputs["Scale"].default_value = 62.0
    n_vor_hi.inputs["Randomness"].default_value = 1.0
    nt.links.new(tc.outputs["Generated"], n_vor_hi.inputs["Vector"])

    n_hi_d = nt.nodes.new("ShaderNodeMapRange")
    n_hi_d.clamp = True
    n_hi_d.interpolation_type = "SMOOTHSTEP"
    n_hi_d.inputs["From Min"].default_value = 0.0
    n_hi_d.inputs["From Max"].default_value = 0.062
    n_hi_d.inputs["To Min"].default_value = 1.0
    n_hi_d.inputs["To Max"].default_value = 0.0
    nt.links.new(n_vor_hi.outputs["Distance"], n_hi_d.inputs["Value"])

    n_hi_p = nt.nodes.new("ShaderNodeMath")
    n_hi_p.operation = "POWER"
    n_hi_p.inputs[1].default_value = 2.6
    nt.links.new(n_hi_d.outputs["Result"], n_hi_p.inputs[0])

    n_hi_sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(n_vor_hi.outputs["Color"], n_hi_sep.inputs["Color"])

    n_hi_mag = nt.nodes.new("ShaderNodeMapRange")
    n_hi_mag.clamp = True
    n_hi_mag.inputs["From Min"].default_value = 0.72
    n_hi_mag.inputs["From Max"].default_value = 0.99
    n_hi_mag.inputs["To Min"].default_value = 0.0
    n_hi_mag.inputs["To Max"].default_value = 5.5
    nt.links.new(n_hi_sep.outputs["Red"], n_hi_mag.inputs["Value"])

    n_hi_val = nt.nodes.new("ShaderNodeMath")
    n_hi_val.operation = "MULTIPLY"
    nt.links.new(n_hi_p.outputs["Value"], n_hi_val.inputs[0])
    nt.links.new(n_hi_mag.outputs["Result"], n_hi_val.inputs[1])

    n_star_temp = nt.nodes.new("ShaderNodeValToRGB")
    cr_s = n_star_temp.color_ramp
    cr_s.elements[0].position = 0.0
    cr_s.elements[0].color = (0.68, 0.82, 1.00, 1.0)
    cr_s.elements[1].position = 1.0
    cr_s.elements[1].color = (1.00, 0.76, 0.50, 1.0)
    el_s1 = cr_s.elements.new(0.48)
    el_s1.color = (0.98, 0.98, 1.00, 1.0)
    el_s2 = cr_s.elements.new(0.82)
    el_s2.color = (1.00, 0.92, 0.76, 1.0)
    nt.links.new(n_hi_sep.outputs["Green"], n_star_temp.inputs["Fac"])

    n_hi_col = nt.nodes.new("ShaderNodeVectorMath")
    n_hi_col.operation = "SCALE"
    nt.links.new(n_star_temp.outputs["Color"], n_hi_col.inputs[0])
    nt.links.new(n_hi_val.outputs["Value"], n_hi_col.inputs["Scale"])

    # Layer B: Medium 3rd-4th magnitude field stars (offset 3D Voronoi sphere)
    n_vec_off = nt.nodes.new("ShaderNodeVectorMath")
    n_vec_off.operation = "ADD"
    n_vec_off.inputs[1].default_value = (13.7, 29.3, 41.1)
    nt.links.new(tc.outputs["Generated"], n_vec_off.inputs[0])

    n_vor_md = nt.nodes.new("ShaderNodeTexVoronoi")
    n_vor_md.voronoi_dimensions = "3D"
    n_vor_md.feature = "F1"
    n_vor_md.inputs["Scale"].default_value = 155.0
    n_vor_md.inputs["Randomness"].default_value = 1.0
    nt.links.new(n_vec_off.outputs["Vector"], n_vor_md.inputs["Vector"])

    n_md_d = nt.nodes.new("ShaderNodeMapRange")
    n_md_d.clamp = True
    n_md_d.interpolation_type = "SMOOTHSTEP"
    n_md_d.inputs["From Min"].default_value = 0.0
    n_md_d.inputs["From Max"].default_value = 0.105
    n_md_d.inputs["To Min"].default_value = 1.0
    n_md_d.inputs["To Max"].default_value = 0.0
    nt.links.new(n_vor_md.outputs["Distance"], n_md_d.inputs["Value"])

    n_md_p = nt.nodes.new("ShaderNodeMath")
    n_md_p.operation = "POWER"
    n_md_p.inputs[1].default_value = 2.4
    nt.links.new(n_md_d.outputs["Result"], n_md_p.inputs[0])

    n_md_sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(n_vor_md.outputs["Color"], n_md_sep.inputs["Color"])

    n_md_mag = nt.nodes.new("ShaderNodeMapRange")
    n_md_mag.clamp = True
    n_md_mag.inputs["From Min"].default_value = 0.58
    n_md_mag.inputs["From Max"].default_value = 0.99
    n_md_mag.inputs["To Min"].default_value = 0.0
    n_md_mag.inputs["To Max"].default_value = 1.9
    nt.links.new(n_md_sep.outputs["Red"], n_md_mag.inputs["Value"])

    n_md_val = nt.nodes.new("ShaderNodeMath")
    n_md_val.operation = "MULTIPLY"
    nt.links.new(n_md_p.outputs["Value"], n_md_val.inputs[0])
    nt.links.new(n_md_mag.outputs["Result"], n_md_val.inputs[1])

    n_md_col = nt.nodes.new("ShaderNodeVectorMath")
    n_md_col.operation = "SCALE"
    n_md_col.inputs[0].default_value = (0.84, 0.90, 1.00)
    nt.links.new(n_md_val.outputs["Value"], n_md_col.inputs["Scale"])

    n_stars_sum = nt.nodes.new("ShaderNodeVectorMath")
    n_stars_sum.operation = "ADD"
    nt.links.new(n_hi_col.outputs["Vector"], n_stars_sum.inputs[0])
    nt.links.new(n_md_col.outputs["Vector"], n_stars_sum.inputs[1])

    # Atmospheric extinction mask (fade stars gently near the horizon & zero behind Cascade ridge)
    n_star_elev = nt.nodes.new("ShaderNodeMapRange")
    n_star_elev.clamp = True
    n_star_elev.interpolation_type = "SMOOTHSTEP"
    n_star_elev.inputs["From Min"].default_value = 0.015
    n_star_elev.inputs["From Max"].default_value = 0.22
    n_star_elev.inputs["To Min"].default_value = 0.0
    n_star_elev.inputs["To Max"].default_value = 1.0
    nt.links.new(sep.outputs["Z"], n_star_elev.inputs["Value"])

    n_star_mask = nt.nodes.new("ShaderNodeMath")
    n_star_mask.operation = "MULTIPLY"
    nt.links.new(n_star_elev.outputs["Result"], n_star_mask.inputs[0])
    nt.links.new(lp.outputs["Is Camera Ray"], n_star_mask.inputs[1])

    if pano_alpha_sock is not None:
        n_inv_a = nt.nodes.new("ShaderNodeMath")
        n_inv_a.operation = "SUBTRACT"
        n_inv_a.use_clamp = True
        n_inv_a.inputs[0].default_value = 1.0
        nt.links.new(pano_alpha_sock, n_inv_a.inputs[1])

        n_star_mask2 = nt.nodes.new("ShaderNodeMath")
        n_star_mask2.operation = "MULTIPLY"
        nt.links.new(n_star_mask.outputs["Value"], n_star_mask2.inputs[0])
        nt.links.new(n_inv_a.outputs["Value"], n_star_mask2.inputs[1])
        star_mask_sock = n_star_mask2.outputs["Value"]
    else:
        star_mask_sock = n_star_mask.outputs["Value"]

    n_stars_masked = nt.nodes.new("ShaderNodeVectorMath")
    n_stars_masked.operation = "SCALE"
    nt.links.new(n_stars_sum.outputs["Vector"], n_stars_masked.inputs[0])
    nt.links.new(star_mask_sock, n_stars_masked.inputs["Scale"])

    bg_stars = nt.nodes.new("ShaderNodeBackground")
    bg_stars.name = "StarfieldBackground"
    bg_stars.inputs["Strength"].default_value = 0.0
    nt.links.new(n_stars_masked.outputs["Vector"], bg_stars.inputs["Color"])

    add_night = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(final_bg.outputs["Shader"], add_night.inputs[0])
    nt.links.new(mix_night.outputs["Shader"], add_night.inputs[1])

    add_stars = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(add_night.outputs["Shader"], add_stars.inputs[0])
    nt.links.new(bg_stars.outputs["Background"], add_stars.inputs[1])

    out = nt.nodes.new("ShaderNodeOutputWorld")
    out.location = (980, 40)
    nt.links.new(add_stars.outputs["Shader"], out.inputs["Surface"])

    scene.world = world
    return (sky,), bg_sky


def configure_cycles_device(scene: bpy.types.Scene, device: str = "auto") -> str:
    """Configure Cycles compute device (`auto`, `optix`, `cuda`, or `cpu`).

    When an NVIDIA GPU is detected, enables GPU-only execution (disabling CPU
    tiles so the GPU is never stalled waiting on slower CPU threads) and turns
    on GPU-accelerated OpenImageDenoise.
    """
    req = (device or "auto").strip().lower()
    if req == "cpu":
        scene.cycles.device = "CPU"
        print("[cycles] Compute device: CPU (requested)", flush=True)
        return "CPU"

    backends = ("OPTIX", "CUDA") if req == "auto" else (req.upper(),)
    try:
        cycles_addon = bpy.context.preferences.addons.get("cycles")
        cycles_prefs = cycles_addon.preferences if cycles_addon is not None else None
    except (AttributeError, KeyError, RuntimeError, TypeError):
        cycles_prefs = None

    if cycles_prefs is not None:
        for backend in backends:
            try:
                cycles_prefs.compute_device_type = backend
                cycles_prefs.get_devices()
                gpu_devs = [d for d in cycles_prefs.devices if d.type == backend]
                if gpu_devs:
                    for d in cycles_prefs.devices:
                        d.use = d.type == backend
                    scene.cycles.device = "GPU"
                    with contextlib.suppress(AttributeError, TypeError, ValueError):
                        scene.cycles.denoising_use_gpu = True
                    names = ", ".join(d.name for d in gpu_devs)
                    print(f"[cycles] Compute device: GPU ({backend}) -> {names}", flush=True)
                    return backend
            except (AttributeError, KeyError, RuntimeError, TypeError, ValueError) as exc:
                print(f"[cycles] Backend {backend} unavailable: {exc}", flush=True)

    scene.cycles.device = "CPU"
    print(f"[cycles] Compute device: CPU (fallback from '{req}')", flush=True)
    return "CPU"


def configure_cycles(
    scene: bpy.types.Scene,
    width: int,
    height: int,
    samples: int,
    *,
    device: str = "auto",
    adaptive_threshold: float = 0.035,
    diffuse_bounces: int = 6,
    max_bounces: int = 8,
    transparent_max_bounces: int = 32,
) -> None:
    scene.render.engine = "CYCLES"
    configure_cycles_device(scene, device=device)
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = adaptive_threshold
    scene.cycles.adaptive_min_samples = min(20, max(12, samples // 2))
    if hasattr(scene.cycles, "use_light_tree"):
        scene.cycles.use_light_tree = True

    scene.cycles.use_denoising = True
    with contextlib.suppress(AttributeError, TypeError, ValueError):
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
    with contextlib.suppress(AttributeError, TypeError, ValueError):
        scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"

    scene.cycles.max_bounces = max_bounces
    scene.cycles.diffuse_bounces = diffuse_bounces
    scene.cycles.glossy_bounces = 3
    scene.cycles.transmission_bounces = 4
    scene.cycles.volume_bounces = 0
    scene.cycles.transparent_max_bounces = transparent_max_bounces
    scene.cycles.sample_clamp_direct = 18.0
    scene.cycles.sample_clamp_indirect = 10.0
    scene.cycles.caustics_reflective = False
    scene.cycles.caustics_refractive = False

    scene.render.use_persistent_data = True
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"

    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Base Contrast"
    except (AttributeError, TypeError, ValueError) as exc:
        print(f"[warn] AgX fallback: {exc}")
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0


def _build_npz_terrain_object(
    name: str,
    npz_path: Path,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    earth_mat: bpy.types.Material | None = None,
) -> bpy.types.Object:
    """Load a compressed `.npz` quad terrain mesh with dual UVs and vertex attributes into Blender."""
    data = np.load(npz_path)
    verts = np.asarray(data["verts"], dtype=np.float32)
    quads = np.asarray(data["quads"], dtype=np.int32)
    n_verts = len(verts)
    n_quads = len(quads)
    loop_verts = quads.ravel()

    me = bpy.data.meshes.new(name)
    me.vertices.add(n_verts)
    me.vertices.foreach_set("co", verts.ravel())

    me.loops.add(len(loop_verts))
    me.loops.foreach_set("vertex_index", loop_verts)

    me.polygons.add(n_quads)
    me.polygons.foreach_set("loop_start", np.arange(0, len(loop_verts), 4, dtype=np.int32))
    me.polygons.foreach_set("loop_total", np.full(n_quads, 4, dtype=np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(n_quads, dtype=bool))
    me.update(calc_edges=True)

    if "uv_osip" in data:
        uv_o = np.asarray(data["uv_osip"], dtype=np.float32)
        uv_layer_o = me.uv_layers.new(name="UV_OSIP")
        uv_layer_o.data.foreach_set("uv", uv_o[loop_verts].ravel())

    if "uv_esri" in data:
        uv_e = np.asarray(data["uv_esri"], dtype=np.float32)
        uv_layer_e = me.uv_layers.new(name="UV_ESRI")
        uv_layer_e.data.foreach_set("uv", uv_e[loop_verts].ravel())

    if "osip_weight" in data:
        w = np.asarray(data["osip_weight"], dtype=np.float32)
        w_attr = me.attributes.new(name="osip_weight", type="FLOAT", domain="POINT")
        w_attr.data.foreach_set("value", w)

    if "ring_t" in data:
        rt = np.asarray(data["ring_t"], dtype=np.float32)
        rt_attr = me.attributes.new(name="ring_t", type="FLOAT", domain="POINT")
        rt_attr.data.foreach_set("value", rt)

    if "edge_rgb" in data:
        rgb = np.asarray(data["edge_rgb"], dtype=np.float32)
        lin = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
        rgba = np.concatenate([lin, np.ones((n_verts, 1), dtype=np.float32)], axis=1)
        col_attr = me.color_attributes.new(name="edge_rgb", type="FLOAT_COLOR", domain="POINT")
        col_attr.data.foreach_set("color", rgba.ravel())

    me.materials.append(mat)
    if earth_mat is not None and "in_l2_pit" in data:
        me.materials.append(earth_mat)
        in_pit = np.asarray(data["in_l2_pit"], dtype=np.uint8)
        pit_quads = np.any(in_pit[quads] > 0, axis=1).astype(np.int32)
        me.polygons.foreach_set("material_index", pit_quads)

    obj = bpy.data.objects.new(name, me)
    obj.shadow_terminator_geometry_offset = 0.08
    obj.shadow_terminator_shading_offset = 0.05
    col.objects.link(obj)
    return obj


def populate_cycles_broad_site_trees(
    scene: bpy.types.Scene,
    broad_scene_dir: Path,
    tree_mode: str = "hero",
) -> int:
    """Populate all ~1,000+ 3-ring broad-site trees (hero / mid / far LOD) with linked datablocks."""
    trees_path = broad_scene_dir / "broad_trees_meta.json"
    if tree_mode == "off" or not trees_path.is_file():
        return 0

    from ingetrazo_3d.components.tree_prototypes import (
        BROAD_SPECIES_LIST,
        build_approach_b_prototype,
        build_approach_c_prototype,
        build_approach_d_hero_prototype,
        build_far_lod_tree_prototype,
    )
    from scripts.materials_pbr import wrap_tree_materials_with_aerial_perspective

    meta = json.loads(trees_path.read_text(encoding="utf-8"))
    trees = meta.get("trees", [])
    if not trees:
        return 0

    col = bpy.data.collections.new(f"9_Broad_Site_Trees_{tree_mode}")
    scene.collection.children.link(col)

    tree_mats = build_cycles_tree_materials(tree_mode)
    wrap_tree_materials_with_aerial_perspective(tree_mats)

    proto_meshes: dict[tuple[str, str, int], bpy.types.Mesh] = {}
    for sp in BROAD_SPECIES_LIST:
        if tree_mode == "hero":
            for var in (0, 1):
                proto_meshes[(sp, "hero", var)] = _tree_data_to_blender_mesh(
                    build_approach_d_hero_prototype(sp, variant=var), tree_mats
                )
            proto_meshes[(sp, "mid", 0)] = _tree_data_to_blender_mesh(
                build_approach_c_prototype(sp), tree_mats
            )
            proto_meshes[(sp, "far", 0)] = _tree_data_to_blender_mesh(
                build_far_lod_tree_prototype(sp), tree_mats
            )
        elif tree_mode == "cards":
            mc = _tree_data_to_blender_mesh(build_approach_c_prototype(sp), tree_mats)
            proto_meshes[(sp, "hero", 0)] = mc
            proto_meshes[(sp, "mid", 0)] = mc
            proto_meshes[(sp, "far", 0)] = _tree_data_to_blender_mesh(
                build_far_lod_tree_prototype(sp), tree_mats
            )
        elif tree_mode == "maquette":
            mb = _tree_data_to_blender_mesh(build_approach_b_prototype(sp), tree_mats)
            proto_meshes[(sp, "hero", 0)] = mb
            proto_meshes[(sp, "mid", 0)] = mb
            proto_meshes[(sp, "far", 0)] = mb

    for row in trees:
        sp = row["species"]
        lod = row.get("lod", "mid")
        var = int(row.get("variant", 0)) if (tree_mode == "hero" and lod == "hero") else 0
        key = (sp, lod, var)
        if key not in proto_meshes:
            key = (sp, "mid", 0)
        me = proto_meshes[key]
        obj = bpy.data.objects.new(f"BroadTree_{row['id']:04d}_{lod}_{sp}", me)
        obj.location = (float(row["x_m"]), float(row["y_m"]), float(row["z_m"]))
        obj.rotation_euler = (0.0, 0.0, float(row["rot_rad"]))
        obj.scale = (float(row["sx"]), float(row["sy"]), float(row["sz"]))
        col.objects.link(obj)

    return len(trees)


def import_broad_site_overlay(
    scene: bpy.types.Scene,
    broad_scene_dir: Path,
    tree_mode: str = "hero",
) -> dict[str, int]:
    """Import compiled Phase 2 LiDAR Butte, 18 km Valley Apron, 29 buildings & 3-ring forest."""
    from scripts.materials_pbr import (
        build_butte_terrain_material,
        build_earth_pit_material,
        build_valley_apron_material,
    )

    manifest_path = broad_scene_dir / "broad_site_manifest.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(
            f"Broad-site bundle not found at {manifest_path}. "
            "Run `broad_site/build_broad_site.py` first."
        )

    b_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    counts = {"layers": 0, "objects": 0, "trees": 0}

    # 1. 1 m DOGAMI LiDAR Butte Terrain + Seamless 18 km Willamette Valley Apron
    col_ter = bpy.data.collections.new("1_Broad_Site_Terrain")
    scene.collection.children.link(col_ter)
    counts["layers"] += 1

    mat_butte = build_butte_terrain_material(broad_scene_dir / "textures")
    mat_earth = build_earth_pit_material()
    mat_apron = build_valley_apron_material()
    _build_npz_terrain_object(
        "MountAngel_Butte_LiDAR",
        broad_scene_dir / "terrain_butte.npz",
        mat_butte,
        col_ter,
        earth_mat=mat_earth,
    )
    _build_npz_terrain_object(
        "Willamette_Valley_Apron_18km",
        broad_scene_dir / "terrain_valley_apron.npz",
        mat_apron,
        col_ter,
    )
    counts["objects"] += 2

    # 2. Architectural Broad-Site Layers (`1a_Library_Sitework`, `1b_Campus_Roads_Walks`, `1c_Campus_Buildings_LOD25`)
    for lmeta in b_manifest.get("layers", []):
        lname = lmeta["name"]
        lpath = broad_scene_dir / lmeta["file"]
        ldata = json.loads(lpath.read_text(encoding="utf-8"))

        col = bpy.data.collections.new(lname)
        scene.collection.children.link(col)
        counts["layers"] += 1

        if ldata.get("opaque_pos"):
            omesh = build_tri_soup_mesh(
                name=f"{lname}_Opaque",
                pos_flat=ldata["opaque_pos"],
                nrm_flat=ldata["opaque_nrm"],
                col_flat=ldata["opaque_col"],
                alpha_mode_default="opaque",
                layer_hint=lname,
            )
            if omesh is not None:
                oobj = bpy.data.objects.new(f"{lname}_Opaque", omesh)
                # Flat architectural walls/roofs/roads must keep terminator offset = 0.0 so thin boxes never flash black!
                oobj.shadow_terminator_geometry_offset = 0.0
                oobj.shadow_terminator_shading_offset = 0.0
                col.objects.link(oobj)
                counts["objects"] += 1

        if ldata.get("trans_pos"):
            tmesh = build_tri_soup_mesh(
                name=f"{lname}_Glass",
                pos_flat=ldata["trans_pos"],
                nrm_flat=ldata["trans_nrm"],
                col_flat=ldata["trans_col"],
                alpha_mode_default="glass",
                layer_hint=lname,
            )
            if tmesh is not None:
                tobj = bpy.data.objects.new(f"{lname}_Glass", tmesh)
                col.objects.link(tobj)
                counts["objects"] += 1

    # 3. 3-Ring LiDAR + Curated Specimen Forest
    n_trees = populate_cycles_broad_site_trees(scene, broad_scene_dir, tree_mode=tree_mode)
    if n_trees > 0:
        counts["layers"] += 1
        counts["trees"] = n_trees

    return counts


def import_mount_angel_scene(
    scene: bpy.types.Scene,
    *,
    tree_mode: str = "hero",
    site_mode: str = "legacy",
    broad_scene_dir: Path = BROAD_SITE_SCENE_DIR,
) -> tuple[dict, list[tuple[str, float, float, float, float]]]:
    """Import componentized JSON manifest into organized Blender Collections + Approach D/C/B trees."""
    global _ACTIVE_SITE_MODE
    _ACTIVE_SITE_MODE = site_mode
    t0 = time.perf_counter()
    with open(MANIFEST_PATH, "r", encoding="utf-8") as fh:
        manifest = json.load(fh)

    palette = manifest.get("palette", [])
    skip_layers = set(SKIP_LAYERS)
    if site_mode == "broad_lidar":
        skip_layers.add("1_Abbey_Hillside_Site")

    comp_meshes: dict[str, bpy.types.Mesh] = {}
    for comp_meta in manifest.get("components", []):
        cid = comp_meta["id"]
        if cid == "unit_box" or cid.startswith(("tree_b_", "tree_c_")):
            continue
        cpath = SCENE_DIR / comp_meta["file"]
        with open(cpath, "r", encoding="utf-8") as fh:
            cdata = json.load(fh)
        mesh = build_tri_soup_mesh(
            name=f"Proto_{cid}",
            pos_flat=cdata.get("opaque_pos", []),
            nrm_flat=cdata.get("opaque_nrm", []),
            col_flat=cdata.get("opaque_col", []),
            alpha_mode_default="opaque",
            layer_hint=cid,
        )
        if mesh is not None:
            comp_meshes[cid] = mesh

    stats = {"layers": 0, "objects": 0, "linked_instances": 0, "unit_boxes": 0, "trees": 0}
    lamp_instances: list[tuple[str, float, float, float, float]] = []

    for layer_meta in manifest.get("layers", []):
        lname = layer_meta["name"]
        if lname in skip_layers or lname == "9_Campus_Trees":
            continue
        lpath = SCENE_DIR / layer_meta["file"]
        with open(lpath, "r", encoding="utf-8") as fh:
            ldata = json.load(fh)

        col = bpy.data.collections.new(lname)
        scene.collection.children.link(col)
        stats["layers"] += 1

        if ldata.get("opaque_pos"):
            omesh = build_tri_soup_mesh(
                name=f"{lname}_Opaque",
                pos_flat=ldata["opaque_pos"],
                nrm_flat=ldata["opaque_nrm"],
                col_flat=ldata["opaque_col"],
                alpha_mode_default="opaque",
                layer_hint=lname,
            )
            if omesh is not None:
                oobj = bpy.data.objects.new(f"{lname}_Opaque", omesh)
                if site_mode == "broad_lidar":
                    oobj.shadow_terminator_geometry_offset = 0.0
                    oobj.shadow_terminator_shading_offset = 0.0
                else:
                    oobj.shadow_terminator_geometry_offset = 0.08
                    oobj.shadow_terminator_shading_offset = 0.05
                col.objects.link(oobj)
                stats["objects"] += 1

        if ldata.get("trans_pos"):
            tmesh = build_tri_soup_mesh(
                name=f"{lname}_Glass",
                pos_flat=ldata["trans_pos"],
                nrm_flat=ldata["trans_nrm"],
                col_flat=ldata["trans_col"],
                alpha_mode_default="glass",
                layer_hint=lname,
            )
            if tmesh is not None:
                tobj = bpy.data.objects.new(f"{lname}_Glass", tmesh)
                col.objects.link(tobj)
                stats["objects"] += 1

        instances_map = ldata.get("instances") or {}
        for cid, items in instances_map.items():
            if not items:
                continue
            if cid == "unit_box":
                bmesh = build_batched_unit_boxes_mesh(
                    name=f"{lname}_Stacks_Batched",
                    items=items,
                    palette=palette,
                    subdivide_books=(site_mode == "broad_lidar"),
                )
                if bmesh is not None:
                    bobj = bpy.data.objects.new(f"{lname}_Stacks_Batched", bmesh)
                    col.objects.link(bobj)
                    stats["objects"] += 1
                    stats["unit_boxes"] += len(items)
            elif cid in comp_meshes:
                proto = comp_meshes[cid]
                for idx, it in enumerate(items):
                    tx, ty, tz = float(it[0]), float(it[1]), float(it[2])
                    rot = float(it[3]) if len(it) >= 4 else 0.0
                    sx = float(it[4]) if len(it) >= 7 else 1.0
                    sy = float(it[5]) if len(it) >= 7 else 1.0
                    sz = float(it[6]) if len(it) >= 7 else 1.0
                    iobj = bpy.data.objects.new(f"{lname}_{cid}_{idx:03d}", proto)
                    iobj.location = (tx, ty, tz)
                    iobj.rotation_euler = (0.0, 0.0, rot)
                    iobj.scale = (sx, sy, sz)
                    col.objects.link(iobj)
                    stats["linked_instances"] += 1
                    if cid in ("aalto_parapet_lamp", "aalto_linear_parapet_lamp"):
                        lamp_instances.append((cid, tx, ty, tz, rot))

    # Populate either Phase 2 Broad-Site GIS/LiDAR overlay or v1.0 legacy campus trees
    if site_mode == "broad_lidar":
        bs_counts = import_broad_site_overlay(scene, broad_scene_dir, tree_mode=tree_mode)
        stats["layers"] += bs_counts["layers"]
        stats["objects"] += bs_counts["objects"]
        stats["trees"] = bs_counts["trees"]
    else:
        n_trees = populate_cycles_campus_trees(scene, tree_mode=tree_mode)
        if n_trees > 0:
            stats["layers"] += 1
            stats["trees"] = n_trees

    stats["import_sec"] = round(time.perf_counter() - t0, 2)
    stats["materials"] = len(_MATERIAL_CACHE)
    stats["site_mode"] = site_mode
    return stats, lamp_instances


def set_camera_from_orbit(
    cam_obj: bpy.types.Object,
    target: tuple[float, float, float],
    yaw: float,
    pitch: float,
    dist: float,
    fov_deg: float,
) -> tuple[mathutils.Vector, mathutils.Euler]:
    """Place a Blender camera from exact WebGL2 orbit math (Z-up, vertical FOV)."""
    tx, ty, tz = target
    cp = math.cos(pitch)
    sp = math.sin(pitch)
    eye = mathutils.Vector(
        (
            tx + dist * cp * math.cos(yaw),
            ty + dist * cp * math.sin(yaw),
            tz + dist * sp,
        )
    )
    tgt = mathutils.Vector((tx, ty, tz))
    direction = (tgt - eye).normalized()
    euler = direction.to_track_quat("-Z", "Y").to_euler()

    cam_obj.location = eye
    cam_obj.rotation_euler = euler
    cam_obj.data.lens_unit = "FOV"
    cam_obj.data.sensor_fit = "VERTICAL"
    cam_obj.data.angle = math.radians(fov_deg)
    cam_obj.data.clip_start = 0.08
    cam_obj.data.clip_end = 25000.0 if _ACTIVE_SITE_MODE == "broad_lidar" else 1500.0
    return eye, euler


def create_preset_cameras(scene: bpy.types.Scene) -> dict[int, bpy.types.Object]:
    cam_col = bpy.data.collections.new("Cameras")
    scene.collection.children.link(cam_col)

    cameras: dict[int, bpy.types.Object] = {}
    for shot in SHOWCASE_SHOTS:
        cam_data = bpy.data.cameras.new(shot["cam_name"])
        cam_obj = bpy.data.objects.new(shot["cam_name"], cam_data)
        set_camera_from_orbit(
            cam_obj,
            shot["target"],
            shot["yaw"],
            shot["pitch"],
            shot["dist"],
            shot["fov"],
        )
        cam_col.objects.link(cam_obj)
        cameras[shot["id"]] = cam_obj

    return cameras


def apply_shot_lighting(scene: bpy.types.Scene, sky_nodes, shot: dict) -> tuple[float, float]:
    elev_rad, az_rad = solar_angles_at(shot["sun_doy"], shot["sun_hour"])
    for sn in sky_nodes:
        sn.sun_elevation = elev_rad
        sn.sun_rotation = az_rad
    if _ACTIVE_SITE_MODE == "broad_lidar":
        update_cascade_horizon_for_sun(scene, elev_rad)
    scene.view_settings.exposure = shot["exposure"]
    return math.degrees(elev_rad), math.degrees(az_rad)


# =============================================================================
# CLI ENTRYPOINT
# =============================================================================


def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Render Mount Angel Abbey Library in Blender 5.2 Cycles.")
    parser.add_argument("--shots", default="1,2,3,4", help="Comma-separated shot IDs (1..5)")
    parser.add_argument("--samples", type=int, default=64, help="Cycles max adaptive samples")
    parser.add_argument("--device", default="auto", choices=["auto", "optix", "cuda", "cpu"], help="Cycles compute device")
    parser.add_argument("--width", type=int, default=1280, help="Render width in pixels")
    parser.add_argument("--height", type=int, default=720, help="Render height in pixels")
    parser.add_argument("--lights", default="day_all", choices=["on", "off", "day_all"], help="Interior artificial lighting mode")
    parser.add_argument("--light-groups", default="ceiling,carrel,fixtures", help="Enabled light groups when lights are on")
    parser.add_argument("--trees", default="hero", choices=["hero", "cards", "maquette", "off"], help="Campus tree mode (default: Approach D hero)")
    parser.add_argument("--site-mode", default="broad_lidar", choices=["broad_lidar", "legacy"], help="Site geometry mode (default: Phase 2 broad_lidar; legacy v1.0 archived)")
    parser.add_argument("--broad-scene-dir", type=Path, default=BROAD_SITE_SCENE_DIR, help="Path to compiled broad_site/scene directory")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR, help="Output directory for PNGs & .blend")
    parser.add_argument("--suffix", default="", help="Optional suffix appended before .png")
    parser.add_argument("--skip-save", action="store_true", help="Skip saving .blend file")
    parser.add_argument("--exp-overrides", default="", help="Optional id:exp pairs, e.g. '1:0.6,3:1.2'")
    return parser.parse_args(argv)


def main() -> None:
    args = parse_args()
    out_dir: Path = args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    blend_path = out_dir / "mount_angel_cycles.blend"

    shot_ids = [int(s.strip()) for s in args.shots.split(",") if s.strip()]
    exp_overrides: dict[int, float] = {}
    if args.exp_overrides.strip():
        for pair in args.exp_overrides.split(","):
            k, v = pair.split(":")
            exp_overrides[int(k.strip())] = float(v.strip())

    clear_scene()
    scene = bpy.context.scene
    configure_cycles(scene, args.width, args.height, args.samples, device=args.device)
    sky_nodes, _ = setup_world_sky(scene)

    stats, lamp_instances = import_mount_angel_scene(
        scene,
        tree_mode=args.trees,
        site_mode=args.site_mode,
        broad_scene_dir=args.broad_scene_dir,
    )
    print(
        f"[import] ({args.site_mode}) {stats['layers']} layers, {stats['objects']} mesh objs, "
        f"{stats['linked_instances']} linked component instances, "
        f"{stats['unit_boxes']} batched unit_boxes, {stats['trees']} trees ({args.trees}), "
        f"{stats['materials']} materials in {stats['import_sec']:.2f}s"
    )

    light_cols = create_daytime_lighting(scene, lamp_instances)
    enabled_groups = {g.strip() for g in args.light_groups.split(",") if g.strip()}
    set_lighting_mode(light_cols, mode=args.lights, enabled_groups=enabled_groups)

    cameras = create_preset_cameras(scene)
    scene.camera = cameras[1]
    apply_shot_lighting(scene, sky_nodes, SHOWCASE_SHOTS[0])

    if not args.skip_save:
        bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
        blend_mb = blend_path.stat().st_size / (1024 * 1024)
        print(f"[save] {blend_path} ({blend_mb:.2f} MB) [lights={args.lights}, trees={args.trees}]")

    total_t0 = time.perf_counter()
    for shot in SHOWCASE_SHOTS:
        sid = shot["id"]
        if sid not in shot_ids:
            continue
        shot_cfg = dict(shot)
        if sid in exp_overrides:
            shot_cfg["exposure"] = exp_overrides[sid]

        scene.camera = cameras[sid]
        elev_deg, az_deg = apply_shot_lighting(scene, sky_nodes, shot_cfg)

        stem = Path(shot_cfg["filename"]).stem
        out_png = out_dir / f"{stem}{args.suffix}.png"
        scene.render.filepath = str(out_png)

        t0 = time.perf_counter()
        bpy.ops.render.render(write_still=True)
        dt = time.perf_counter() - t0
        print(
            f"[render] Shot {sid} ({shot_cfg['preset']}, lights={args.lights}, trees={args.trees}) -> {out_png.name} "
            f"| sun alt={elev_deg:.1f} deg model_az={az_deg:.1f} deg "
            f"(true_az={(az_deg + REF_NORTH_CW_DEG) % 360.0:.1f} deg) exp={shot_cfg['exposure']:+.2f} "
            f"| {dt:.1f}s"
        )

    print(f"[done] Total render wall time: {time.perf_counter() - total_t0:.1f}s")


if __name__ == "__main__":
    main()
