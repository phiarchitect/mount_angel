#!/usr/bin/env python3
"""
Blender 5.2.2 LTS Cycles Single-Camera Course-of-Light Sun Study Renderer
for Alvar Aalto's Mount Angel Abbey Library (1970).

Features:
  - Locked Hero Camera (`Cam_SunStudy_Hero`: 3 levels, Curved North Daylight Scoop,
    Floating Two-Zone Slatted Control Desk Drum & Indirect Cove, Radial Bookstacks & Clerestory)
  - Physically continuous Night -> Civil Twilight -> Dawn -> Daylight -> Dusk -> Night sky
    calibrated to exact Mount Angel Abbey Library coordinates (`45.0579 N, 122.7755 W`)
    and verified `+26.81 deg` NNE Plan/Reference North rotation
  - Distant 3D Cascade Range & Mt. Hood horizon backdrop ring (`azXY = 49.74 deg`, `R = 2600 m`,
    non-shadow-casting so dawn sunlight streams unimpeded behind Mt. Hood)
  - Scheduled Library-Hours architectural lighting controller (staggered warm awakening at
    `08:15-08:35 AM` Library Opening, full daytime + evening study hours, gentle closing dim)
  - Smooth logarithmic AgX exposure curve preserving pre-dawn stillness, midday brilliance,
    and blue-hour interior lantern warmth
  - Supports both `--test-shots` (4 full-res `2560x1440` diagnostic beats) and `--sequence`
    (30-36 s full diurnal time-lapse at `~2.0 s/hr`) with optional corner clock stamping!

Usage:
  /home/phi/.local/bin/blender-5.2 --background --python scripts/render_blender_sun_study.py -- \
      --test-shots --doy 172 --width 2560 --height 1440 --samples 56 \
      --out-dir renders_blender/sun_study_jun21
"""

from __future__ import annotations

import argparse
import itertools
import json
import math
import subprocess
import sys
import time
from pathlib import Path

import bpy
from mathutils import Vector

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
for _p in (str(SCRIPT_DIR), str(REPO_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import render_blender_cycles as mab

DEFAULT_OUT_DIR = REPO_ROOT / "renders_blender" / "sun_study"

# Locked Single Hero Camera (`sun_cam_hero_v2`, 16:9 QHD):
# West Mezzanine Rim looking ENE across Level 2 stacks, sunlit blue Mezzanine & curved bookwall,
# sweeping Level 3 curved desk + 16 mushroom lamps, radial stacks & clerestory, full Curved North
# Daylight Scoop + extended beams, and the Floating Slatted Wood Control Desk Drum & cove halo!
HERO_SUN_CAMERA = {
    "name": "Cam_SunStudy_Hero",
    "eye": (-9.80, 8.80, 2.05),
    "target": (5.20, 12.60, 1.35),
    "fov": 60.0,
}

# 4 Signature Full-Res Test Shots across the Diurnal Arc
TEST_BEATS: list[dict] = [
    {"tag": "01_predawn_0430", "hour": 4.50, "label": "Pre-Dawn Awakening (Lights OFF)"},
    {"tag": "02_opening_0830", "hour": 8.50, "label": "Library Opens (08:30 AM · Lights ON)"},
    {"tag": "03_midday_1230", "hour": 12.50, "label": "Solar Midday (High Zenith Scoop)"},
    {"tag": "04_bluehour_2015", "hour": 20.25, "label": "Blue-Hour Sanctuary (Evening Study)"},
]


def _smoothstep(edge0: float, edge1: float, x: float) -> float:
    if edge1 <= edge0:
        return 1.0 if x >= edge1 else 0.0
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def create_diurnal_world_sky(scene: bpy.types.Scene) -> dict:
    """
    Build a physically continuous 24-hour Midnight-to-Midnight Blender 5.2 World shader:
      - Diffuse / GI branch: smooth Nishita MULTIPLE_SCATTERING sky blended to deep
        moonlit cobalt-indigo night dome (zero firefly noise in Cycles interior GI)
      - Camera / Glossy branch: adds
          * True 45.0579 N sidereal starfield rotating around the North Celestial Pole
            (Polaris at alt 45.06 deg, True North = -26.81 deg from +Y)
          * Perspective-projected drifting wispy cirrus/altostratus clouds lit by
            silver moonlight at night, rose-gold at dawn/dusk, and soft white by day
          * Dynamic altitude-attenuated below-horizon Willamette Valley mist
    """
    world = bpy.data.worlds.new("MountAngel_Diurnal_Sky")
    if world.node_tree is None:
        world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    # Shared ray direction (world unit vector pointing toward sky) & light path
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-1600, 0)

    sep_ray = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_ray.location = (-1380, -80)
    nt.links.new(tc.outputs["Generated"], sep_ray.inputs["Vector"])

    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (-400, 620)

    is_vis = nt.nodes.new("ShaderNodeMath")
    is_vis.operation = "MAXIMUM"
    is_vis.location = (-140, 620)
    nt.links.new(lp.outputs["Is Camera Ray"], is_vis.inputs[0])
    nt.links.new(lp.outputs["Is Glossy Ray"], is_vis.inputs[1])

    # -------------------------------------------------------------------------
    # 1. BASE PHYSICAL SKY (Nishita Day + Moonlit Indigo Night Dome)
    # -------------------------------------------------------------------------
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.name = "NishitaSky"
    sky.location = (-740, 320)
    sky.sky_type = "MULTIPLE_SCATTERING"
    sky.sun_disc = True
    sky.sun_size = math.radians(0.545)
    sky.sun_intensity = 1.0
    sky.altitude = 150.0
    sky.air_density = 1.0
    sky.aerosol_density = 1.45
    sky.ozone_density = 1.25
    sky.ground_albedo = 0.38

    bg_day = nt.nodes.new("ShaderNodeBackground")
    bg_day.name = "DaySkyBackground"
    bg_day.location = (-440, 320)
    bg_day.inputs["Strength"].default_value = mab.WORLD_SKY_STRENGTH
    nt.links.new(sky.outputs["Color"], bg_day.inputs["Color"])

    bg_night = nt.nodes.new("ShaderNodeBackground")
    bg_night.name = "NightSkyBackground"
    bg_night.location = (-440, 140)
    bg_night.inputs["Color"].default_value = (0.014, 0.028, 0.068, 1.0)
    bg_night.inputs["Strength"].default_value = 0.24

    # Slightly lifted diffuse-GI night dome so the sleeping library architecture reads
    # in cool silver moonlight while keeping the direct night sky deep velvety sapphire
    bg_night_gi = nt.nodes.new("ShaderNodeBackground")
    bg_night_gi.name = "NightSkyGI"
    bg_night_gi.location = (-440, -10)
    bg_night_gi.inputs["Color"].default_value = (0.06, 0.11, 0.24, 1.0)
    bg_night_gi.inputs["Strength"].default_value = 0.78

    mix_day_night = nt.nodes.new("ShaderNodeMixShader")
    mix_day_night.name = "DayNightMix"
    mix_day_night.location = (-180, 240)
    mix_day_night.inputs["Fac"].default_value = 0.0  # 0 = night, 1 = day sky
    nt.links.new(bg_night.outputs["Background"], mix_day_night.inputs[1])
    nt.links.new(bg_day.outputs["Background"], mix_day_night.inputs[2])

    mix_day_night_gi = nt.nodes.new("ShaderNodeMixShader")
    mix_day_night_gi.name = "DayNightMixGI"
    mix_day_night_gi.location = (-180, 60)
    mix_day_night_gi.inputs["Fac"].default_value = 0.0
    nt.links.new(bg_night_gi.outputs["Background"], mix_day_night_gi.inputs[1])
    nt.links.new(bg_day.outputs["Background"], mix_day_night_gi.inputs[2])

    # -------------------------------------------------------------------------
    # 2. PERSPECTIVE-PROJECTED DRIFTING WISPY CLOUDS (Moonlit / Twilight / Cirrus)
    # -------------------------------------------------------------------------
    z_safe = nt.nodes.new("ShaderNodeMath")
    z_safe.operation = "MAXIMUM"
    z_safe.location = (-1160, -260)
    z_safe.inputs[1].default_value = 0.065
    nt.links.new(sep_ray.outputs["Z"], z_safe.inputs[0])

    u_proj = nt.nodes.new("ShaderNodeMath")
    u_proj.operation = "DIVIDE"
    u_proj.location = (-960, -200)
    nt.links.new(sep_ray.outputs["X"], u_proj.inputs[0])
    nt.links.new(z_safe.outputs["Value"], u_proj.inputs[1])

    v_proj = nt.nodes.new("ShaderNodeMath")
    v_proj.operation = "DIVIDE"
    v_proj.location = (-960, -360)
    nt.links.new(sep_ray.outputs["Y"], v_proj.inputs[0])
    nt.links.new(z_safe.outputs["Value"], v_proj.inputs[1])

    # Stretch along wind axis (2.3:1 cirrus filaments) + dynamic wind drift
    cloud_wind_u = nt.nodes.new("ShaderNodeValue")
    cloud_wind_u.name = "CloudWindU"
    cloud_wind_u.location = (-960, -520)
    cloud_wind_u.outputs[0].default_value = 0.0

    cloud_wind_v = nt.nodes.new("ShaderNodeValue")
    cloud_wind_v.name = "CloudWindV"
    cloud_wind_v.location = (-960, -620)
    cloud_wind_v.outputs[0].default_value = 0.0

    cloud_evol_z = nt.nodes.new("ShaderNodeValue")
    cloud_evol_z.name = "CloudEvolZ"
    cloud_evol_z.location = (-960, -720)
    cloud_evol_z.outputs[0].default_value = 0.0

    u_mul = nt.nodes.new("ShaderNodeMath")
    u_mul.operation = "MULTIPLY_ADD"
    u_mul.location = (-740, -220)
    u_mul.inputs[1].default_value = 0.34
    nt.links.new(u_proj.outputs["Value"], u_mul.inputs[0])
    nt.links.new(cloud_wind_u.outputs[0], u_mul.inputs[2])

    v_mul = nt.nodes.new("ShaderNodeMath")
    v_mul.operation = "MULTIPLY_ADD"
    v_mul.location = (-740, -380)
    v_mul.inputs[1].default_value = 0.15
    nt.links.new(v_proj.outputs["Value"], v_mul.inputs[0])
    nt.links.new(cloud_wind_v.outputs[0], v_mul.inputs[2])

    cloud_vec = nt.nodes.new("ShaderNodeCombineXYZ")
    cloud_vec.location = (-540, -320)
    nt.links.new(u_mul.outputs["Value"], cloud_vec.inputs["X"])
    nt.links.new(v_mul.outputs["Value"], cloud_vec.inputs["Y"])
    nt.links.new(cloud_evol_z.outputs[0], cloud_vec.inputs["Z"])

    # Two wispy cirrus octaves: sweeping mare's-tail veil + fine wind streaks
    noise_main = nt.nodes.new("ShaderNodeTexNoise")
    noise_main.noise_dimensions = "3D"
    noise_main.location = (-340, -240)
    noise_main.inputs["Scale"].default_value = 0.95
    noise_main.inputs["Detail"].default_value = 8.0
    noise_main.inputs["Roughness"].default_value = 0.62
    noise_main.inputs["Distortion"].default_value = 0.72
    nt.links.new(cloud_vec.outputs["Vector"], noise_main.inputs["Vector"])

    noise_fine = nt.nodes.new("ShaderNodeTexNoise")
    noise_fine.noise_dimensions = "3D"
    noise_fine.location = (-340, -480)
    noise_fine.inputs["Scale"].default_value = 2.60
    noise_fine.inputs["Detail"].default_value = 6.0
    noise_fine.inputs["Roughness"].default_value = 0.56
    noise_fine.inputs["Distortion"].default_value = 0.35
    nt.links.new(cloud_vec.outputs["Vector"], noise_fine.inputs["Vector"])

    cloud_blend = nt.nodes.new("ShaderNodeMix")
    cloud_blend.data_type = "FLOAT"
    cloud_blend.location = (-120, -320)
    cloud_blend.inputs["Factor"].default_value = 0.32
    nt.links.new(noise_main.outputs["Fac"], cloud_blend.inputs["A"])
    nt.links.new(noise_fine.outputs["Fac"], cloud_blend.inputs["B"])

    cloud_shape = nt.nodes.new("ShaderNodeMapRange")
    cloud_shape.interpolation_type = "SMOOTHSTEP"
    cloud_shape.clamp = True
    cloud_shape.location = (80, -320)
    cloud_shape.inputs["From Min"].default_value = 0.42
    cloud_shape.inputs["From Max"].default_value = 0.70
    cloud_shape.inputs["To Min"].default_value = 0.0
    cloud_shape.inputs["To Max"].default_value = 1.0
    nt.links.new(cloud_blend.outputs["Result"], cloud_shape.inputs["Value"])

    cloud_pow = nt.nodes.new("ShaderNodeMath")
    cloud_pow.operation = "POWER"
    cloud_pow.location = (260, -320)
    cloud_pow.inputs[1].default_value = 1.15
    nt.links.new(cloud_shape.outputs["Result"], cloud_pow.inputs[0])

    # Smooth horizon fade (clouds vanish cleanly below +1.5 deg)
    sky_horizon_mask = nt.nodes.new("ShaderNodeMapRange")
    sky_horizon_mask.interpolation_type = "SMOOTHSTEP"
    sky_horizon_mask.clamp = True
    sky_horizon_mask.location = (-1160, 80)
    sky_horizon_mask.inputs["From Min"].default_value = 0.015
    sky_horizon_mask.inputs["From Max"].default_value = 0.14
    sky_horizon_mask.inputs["To Min"].default_value = 0.0
    sky_horizon_mask.inputs["To Max"].default_value = 1.0
    nt.links.new(sep_ray.outputs["Z"], sky_horizon_mask.inputs["Value"])

    cloud_mask = nt.nodes.new("ShaderNodeMath")
    cloud_mask.operation = "MULTIPLY"
    cloud_mask.use_clamp = True
    cloud_mask.location = (440, -280)
    nt.links.new(cloud_pow.outputs["Value"], cloud_mask.inputs[0])
    nt.links.new(sky_horizon_mask.outputs["Result"], cloud_mask.inputs[1])

    cloud_opacity_val = nt.nodes.new("ShaderNodeValue")
    cloud_opacity_val.name = "CloudOpacity"
    cloud_opacity_val.location = (440, -460)
    cloud_opacity_val.outputs[0].default_value = 0.72

    cloud_mix_fac = nt.nodes.new("ShaderNodeMath")
    cloud_mix_fac.operation = "MULTIPLY"
    cloud_mix_fac.use_clamp = True
    cloud_mix_fac.location = (640, -340)
    nt.links.new(cloud_mask.outputs["Value"], cloud_mix_fac.inputs[0])
    nt.links.new(cloud_opacity_val.outputs[0], cloud_mix_fac.inputs[1])

    bg_cloud = nt.nodes.new("ShaderNodeBackground")
    bg_cloud.name = "CloudBackground"
    bg_cloud.location = (640, -160)
    bg_cloud.inputs["Color"].default_value = (0.50, 0.64, 0.88, 1.0)
    bg_cloud.inputs["Strength"].default_value = 0.14

    # -------------------------------------------------------------------------
    # 3. TRUE 45.06 N SIDEREAL STARFIELD (Rotating around North Celestial Pole)
    # -------------------------------------------------------------------------
    # Model +Y sits +26.81 deg CW from True North -> True North is (-sin, +cos, 0)
    ncp_axis = (
        -mab.SIN_REF_N * mab.COS_LAT,
        mab.COS_REF_N * mab.COS_LAT,
        mab.SIN_LAT,
    )
    star_rot = nt.nodes.new("ShaderNodeVectorRotate")
    star_rot.name = "StarSiderealRotate"
    star_rot.rotation_type = "AXIS_ANGLE"
    star_rot.location = (-1160, 480)
    star_rot.inputs["Center"].default_value = (0.0, 0.0, 0.0)
    star_rot.inputs["Axis"].default_value = ncp_axis
    star_rot.inputs["Angle"].default_value = 0.0
    nt.links.new(tc.outputs["Generated"], star_rot.inputs["Vector"])

    # Hero brighter stars (Voronoi F1 @ Scale 62 + OIDN-safe 2-3 px crisp soft core)
    vor_hero = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_hero.voronoi_dimensions = "3D"
    vor_hero.feature = "F1"
    vor_hero.location = (-940, 560)
    vor_hero.inputs["Scale"].default_value = 62.0
    nt.links.new(star_rot.outputs["Vector"], vor_hero.inputs["Vector"])

    hero_core = nt.nodes.new("ShaderNodeMapRange")
    hero_core.interpolation_type = "SMOOTHERSTEP"
    hero_core.clamp = True
    hero_core.location = (-720, 660)
    hero_core.inputs["From Min"].default_value = 0.0
    hero_core.inputs["From Max"].default_value = 0.088
    hero_core.inputs["To Min"].default_value = 1.0
    hero_core.inputs["To Max"].default_value = 0.0
    nt.links.new(vor_hero.outputs["Distance"], hero_core.inputs["Value"])

    hero_pow = nt.nodes.new("ShaderNodeMath")
    hero_pow.operation = "POWER"
    hero_pow.location = (-520, 660)
    hero_pow.inputs[1].default_value = 2.0
    nt.links.new(hero_core.outputs["Result"], hero_pow.inputs[0])

    sep_star_col = nt.nodes.new("ShaderNodeSeparateColor")
    sep_star_col.location = (-720, 460)
    nt.links.new(vor_hero.outputs["Color"], sep_star_col.inputs["Color"])

    hero_mag = nt.nodes.new("ShaderNodeMapRange")
    hero_mag.clamp = True
    hero_mag.location = (-520, 500)
    hero_mag.inputs["From Min"].default_value = 0.25
    hero_mag.inputs["From Max"].default_value = 1.0
    hero_mag.inputs["To Min"].default_value = 0.12
    hero_mag.inputs["To Max"].default_value = 1.0
    nt.links.new(sep_star_col.outputs["Red"], hero_mag.inputs["Value"])

    hero_int = nt.nodes.new("ShaderNodeMath")
    hero_int.operation = "MULTIPLY"
    hero_int.location = (-320, 580)
    nt.links.new(hero_pow.outputs["Value"], hero_int.inputs[0])
    nt.links.new(hero_mag.outputs["Result"], hero_int.inputs[1])

    # Secondary star field layer (Voronoi F1 @ Scale 130)
    vor_fine = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_fine.voronoi_dimensions = "3D"
    vor_fine.feature = "F1"
    vor_fine.location = (-940, 320)
    vor_fine.inputs["Scale"].default_value = 130.0
    nt.links.new(star_rot.outputs["Vector"], vor_fine.inputs["Vector"])

    fine_core = nt.nodes.new("ShaderNodeMapRange")
    fine_core.interpolation_type = "SMOOTHERSTEP"
    fine_core.clamp = True
    fine_core.location = (-720, 320)
    fine_core.inputs["From Min"].default_value = 0.0
    fine_core.inputs["From Max"].default_value = 0.080
    fine_core.inputs["To Min"].default_value = 0.55
    fine_core.inputs["To Max"].default_value = 0.0
    nt.links.new(vor_fine.outputs["Distance"], fine_core.inputs["Value"])

    fine_pow = nt.nodes.new("ShaderNodeMath")
    fine_pow.operation = "POWER"
    fine_pow.location = (-520, 320)
    fine_pow.inputs[1].default_value = 1.8
    nt.links.new(fine_core.outputs["Result"], fine_pow.inputs[0])

    stars_sum = nt.nodes.new("ShaderNodeMath")
    stars_sum.operation = "ADD"
    stars_sum.location = (-120, 480)
    nt.links.new(hero_int.outputs["Value"], stars_sum.inputs[0])
    nt.links.new(fine_pow.outputs["Value"], stars_sum.inputs[1])

    # Occlude stars behind wispy clouds: trans = 1.0 - 0.88 * cloud_mix_fac
    cloud_occ = nt.nodes.new("ShaderNodeMapRange")
    cloud_occ.clamp = True
    cloud_occ.location = (80, 480)
    cloud_occ.inputs["From Min"].default_value = 0.0
    cloud_occ.inputs["From Max"].default_value = 1.0
    cloud_occ.inputs["To Min"].default_value = 1.0
    cloud_occ.inputs["To Max"].default_value = 0.12
    nt.links.new(cloud_mix_fac.outputs["Value"], cloud_occ.inputs["Value"])

    stars_above = nt.nodes.new("ShaderNodeMath")
    stars_above.operation = "MULTIPLY"
    stars_above.location = (260, 480)
    nt.links.new(stars_sum.outputs["Value"], stars_above.inputs[0])
    nt.links.new(sky_horizon_mask.outputs["Result"], stars_above.inputs[1])

    stars_unoccluded = nt.nodes.new("ShaderNodeMath")
    stars_unoccluded.operation = "MULTIPLY"
    stars_unoccluded.location = (440, 480)
    nt.links.new(stars_above.outputs["Value"], stars_unoccluded.inputs[0])
    nt.links.new(cloud_occ.outputs["Result"], stars_unoccluded.inputs[1])

    star_vis_val = nt.nodes.new("ShaderNodeValue")
    star_vis_val.name = "StarVisibility"
    star_vis_val.location = (440, 640)
    star_vis_val.outputs[0].default_value = 0.0

    star_strength = nt.nodes.new("ShaderNodeMath")
    star_strength.operation = "MULTIPLY"
    star_strength.location = (640, 520)
    nt.links.new(stars_unoccluded.outputs["Value"], star_strength.inputs[0])
    nt.links.new(star_vis_val.outputs[0], star_strength.inputs[1])

    star_tint = nt.nodes.new("ShaderNodeMix")
    star_tint.data_type = "RGBA"
    star_tint.location = (440, 320)
    star_tint.inputs["A"].default_value = (1.0, 0.84, 0.66, 1.0)  # Warm golden star
    star_tint.inputs["B"].default_value = (0.72, 0.86, 1.0, 1.0)  # Blue-white star
    nt.links.new(sep_star_col.outputs["Green"], star_tint.inputs["Factor"])

    bg_stars = nt.nodes.new("ShaderNodeBackground")
    bg_stars.name = "StarBackground"
    bg_stars.location = (820, 440)
    nt.links.new(star_tint.outputs["Result"], bg_stars.inputs["Color"])
    nt.links.new(star_strength.outputs["Value"], bg_stars.inputs["Strength"])

    # Combine Visual Sky: (Day/Night Base + Stars) blended with Drifting Wispy Clouds
    add_stars = nt.nodes.new("ShaderNodeAddShader")
    add_stars.location = (1020, 260)
    nt.links.new(mix_day_night.outputs["Shader"], add_stars.inputs[0])
    nt.links.new(bg_stars.outputs["Background"], add_stars.inputs[1])

    mix_clouds = nt.nodes.new("ShaderNodeMixShader")
    mix_clouds.name = "CloudMix"
    mix_clouds.location = (1220, 140)
    nt.links.new(cloud_mix_fac.outputs["Value"], mix_clouds.inputs["Fac"])
    nt.links.new(add_stars.outputs["Shader"], mix_clouds.inputs[1])
    nt.links.new(bg_cloud.outputs["Background"], mix_clouds.inputs[2])

    # -------------------------------------------------------------------------
    # 4. BELOW-HORIZON VALLEY MIST (Camera rays only)
    # -------------------------------------------------------------------------
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.location = (-340, -760)
    mr.interpolation_type = "SMOOTHSTEP"
    mr.clamp = True
    mr.inputs["From Min"].default_value = -0.045
    mr.inputs["From Max"].default_value = 0.005
    mr.inputs["To Min"].default_value = 1.0
    mr.inputs["To Max"].default_value = 0.0
    nt.links.new(sep_ray.outputs["Z"], mr.inputs["Value"])

    cam_below = nt.nodes.new("ShaderNodeMath")
    cam_below.operation = "MULTIPLY"
    cam_below.location = (1020, -480)
    nt.links.new(mr.outputs["Result"], cam_below.inputs[0])
    nt.links.new(lp.outputs["Is Camera Ray"], cam_below.inputs[1])

    bg_mist = nt.nodes.new("ShaderNodeBackground")
    bg_mist.name = "ValleyHorizonMist"
    bg_mist.location = (1020, -640)
    bg_mist.inputs["Color"].default_value = (0.58, 0.68, 0.78, 1.0)
    bg_mist.inputs["Strength"].default_value = 1.4

    mix_mist = nt.nodes.new("ShaderNodeMixShader")
    mix_mist.location = (1440, 80)
    nt.links.new(cam_below.outputs["Value"], mix_mist.inputs["Fac"])
    nt.links.new(mix_clouds.outputs["Shader"], mix_mist.inputs[1])
    nt.links.new(bg_mist.outputs["Background"], mix_mist.inputs[2])

    # Final split: clean moonlit/daylight sky for diffuse GI, starry wispy sky for Camera & Glossy rays
    mix_cam_gi = nt.nodes.new("ShaderNodeMixShader")
    mix_cam_gi.location = (1660, 200)
    nt.links.new(is_vis.outputs["Value"], mix_cam_gi.inputs["Fac"])
    nt.links.new(mix_day_night_gi.outputs["Shader"], mix_cam_gi.inputs[1])
    nt.links.new(mix_mist.outputs["Shader"], mix_cam_gi.inputs[2])

    out = nt.nodes.new("ShaderNodeOutputWorld")
    out.location = (1880, 200)
    nt.links.new(mix_cam_gi.outputs["Shader"], out.inputs["Surface"])

    scene.world = world
    return {
        "sky": sky,
        "bg_day": bg_day,
        "bg_night": bg_night,
        "bg_night_gi": bg_night_gi,
        "mix_day_night": mix_day_night,
        "mix_day_night_gi": mix_day_night_gi,
        "bg_mist": bg_mist,
        "star_rot": star_rot,
        "star_vis": star_vis_val,
        "cloud_wind_u": cloud_wind_u,
        "cloud_wind_v": cloud_wind_v,
        "cloud_evol_z": cloud_evol_z,
        "cloud_opacity": cloud_opacity_val,
        "bg_cloud": bg_cloud,
    }


def create_moon_light(scene: bpy.types.Scene) -> bpy.types.Object:
    """Soft silver-blue physical directional moonlight illuminating the sleeping library at night."""
    ldata = bpy.data.lights.new("Moon_Light", type="SUN")
    ldata.energy = 0.0
    ldata.color = (0.66, 0.78, 1.0)
    ldata.angle = math.radians(2.8)
    lobj = bpy.data.objects.new("Moon_Light", ldata)
    lobj.location = (0.0, 0.0, 40.0)
    scene.collection.objects.link(lobj)
    return lobj


def add_cascade_horizon_ring(scene: bpy.types.Scene, radius_m: float = 2600.0) -> bpy.types.Object:
    """
    Create a lightweight distant 3D Cascade Range & Mt. Hood horizon ring (`R = 2600 m`)
    matching `docs/library-3d.js` exact True-North `+26.81 deg` volcano bearings:
      - Mt. Hood:       azXY = +49.74 deg (67.07 deg True ENE)
      - Mt. Jefferson:  azXY =  -1.90 deg (118.7 deg True ESE)
      - Mt. Adams:      azXY = +79.10 deg (37.7 deg True NE)
      - Mt. St. Helens: azXY = +97.30 deg (19.5 deg True NNE)
    Shadow casting is disabled (`visible_shadow = False`) so dawn sun rays pass freely!
    """
    n_az = 360
    verts: list[tuple[float, float, float]] = []
    faces: list[tuple[int, int, int, int]] = []

    def _ang_diff(a: float, b: float) -> float:
        return ((a - b + 180.0) % 360.0) - 180.0

    def _elev_deg_at(az_xy: float) -> float:
        d_casc = abs(_ang_diff(az_xy, 35.0))
        casc_env = max(0.0, min(1.0, 1.0 - (d_casc - 68.0) / 44.0))
        ridge = 0.25 + casc_env * (0.55 + 0.22 * math.sin(math.radians(az_xy * 7.0)) * math.cos(math.radians(az_xy * 3.0)))
        peak = 0.0
        # Mt. Hood (Wy'east)
        d_hood = _ang_diff(az_xy, 49.74)
        if abs(d_hood) < 9.5:
            w_h = 4.10 if d_hood > 0.0 else 5.35
            u_h = abs(d_hood) / w_h
            cone = (1.0 - u_h) ** 1.58 if u_h < 1.0 else 0.0
            apron = 0.42 * math.exp(-0.09 * d_hood * d_hood)
            horn = 0.22 * math.exp(-11.0 * d_hood * d_hood)
            peak = max(peak, 0.72 + 2.55 * max(cone, apron * 0.65) + horn)
        # Mt. Jefferson
        d_jeff = _ang_diff(az_xy, -1.9)
        if abs(d_jeff) < 8.0:
            u_j = abs(d_jeff) / 4.20
            cone_j = (1.0 - u_j) ** 1.62 if u_j < 1.0 else 0.0
            peak = max(peak, 0.66 + 2.28 * cone_j + 0.20 * math.exp(-14.0 * d_jeff * d_jeff))
        # Mt. Adams
        d_adams = _ang_diff(az_xy, 79.1)
        if abs(d_adams) < 6.0:
            u_a = abs(d_adams) / 3.80
            dome_a = (1.0 - (u_a ** 1.85)) ** 0.95 if u_a < 1.0 else 0.0
            peak = max(peak, 0.58 + 1.18 * dome_a)
        # Mt. St. Helens
        d_hel = _ang_diff(az_xy, 97.3)
        if abs(d_hel) < 5.0:
            u_s = abs(d_hel) / 3.10
            raw = (1.0 - (u_s ** 1.32)) if u_s < 1.0 else 0.0
            peak = max(peak, 0.50 + 0.88 * min(raw, 0.66) / 0.66)
        return max(ridge, peak)

    z_bot = -140.0
    for i in range(n_az):
        az_xy = float(i)
        rad = math.radians(az_xy)
        x = radius_m * math.cos(rad)
        y = radius_m * math.sin(rad)
        elev_deg = _elev_deg_at(az_xy)
        z_top = radius_m * math.tan(math.radians(elev_deg))
        verts.append((x, y, z_bot))
        verts.append((x, y, z_top))

    for i in range(n_az):
        j = (i + 1) % n_az
        b0, t0 = 2 * i, 2 * i + 1
        b1, t1 = 2 * j, 2 * j + 1
        # Inward-facing quad normal toward origin
        faces.append((b0, t0, t1, b1))

    mesh = bpy.data.meshes.new("Cascade_MtHood_Horizon")
    mesh.from_pydata(verts, [], faces)
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.update()

    # Soft misty aerial-perspective blue-slate ridge rising into snow-dusted alpine peaks
    mat = bpy.data.materials.new("CascadeHorizonMist")
    if mat.node_tree is None:
        mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    n_out = nt.nodes.new("ShaderNodeOutputMaterial")
    n_geo = nt.nodes.new("ShaderNodeNewGeometry")
    n_sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    n_map = nt.nodes.new("ShaderNodeMapRange")
    n_map.inputs["From Min"].default_value = 38.0
    n_map.inputs["From Max"].default_value = 110.0
    n_map.inputs["To Min"].default_value = 0.0
    n_map.inputs["To Max"].default_value = 1.0
    n_map.clamp = True

    n_mix_col = nt.nodes.new("ShaderNodeMix")
    n_mix_col.data_type = "RGBA"
    n_mix_col.inputs["A"].default_value = (0.20, 0.28, 0.38, 1.0)  # Foothill blue-slate haze
    n_mix_col.inputs["B"].default_value = (0.76, 0.82, 0.88, 1.0)  # Glaciated Mt. Hood snow cap

    n_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    n_bsdf.inputs["Roughness"].default_value = 0.92
    if "Specular IOR Level" in n_bsdf.inputs:
        n_bsdf.inputs["Specular IOR Level"].default_value = 0.05

    nt.links.new(n_geo.outputs["Position"], n_sep.inputs["Vector"])
    nt.links.new(n_sep.outputs["Z"], n_map.inputs["Value"])
    nt.links.new(n_map.outputs["Result"], n_mix_col.inputs["Factor"])
    nt.links.new(n_mix_col.outputs["Result"], n_bsdf.inputs["Base Color"])
    nt.links.new(n_bsdf.outputs["BSDF"], n_out.inputs["Surface"])

    mesh.materials.append(mat)
    obj = bpy.data.objects.new("Cascade_MtHood_Horizon", mesh)
    obj.visible_shadow = False
    obj.visible_diffuse = False
    obj.visible_glossy = False
    scene.collection.objects.link(obj)
    return obj


def capture_nominal_lights(light_cols: dict[str, bpy.types.Collection]) -> list[tuple[bpy.types.Object, str, float]]:
    """Snapshot every interior area light's nominal wattage and awakening group."""
    records: list[tuple[bpy.types.Object, str, float]] = []
    for col_key, col in light_cols.items():
        if col is None:
            continue
        col.hide_render = False
        col.hide_viewport = False
        for obj in col.objects:
            if obj.type != "LIGHT":
                continue
            name = obj.name
            if "Cove" in name:
                group = "cove"
            elif col_key == "ceiling" or "StackStrip" in name:
                group = "ceiling"
            else:
                group = "lamps"
            records.append((obj, group, float(obj.data.energy)))
    return records


def compute_diurnal_light_factors(
    hour: float,
    open_hour: float = 8.50,
    close_hour: float = 21.50,
    vespers_dip: bool = False,
) -> dict[str, float]:
    """
    Staggered warm architectural awakening schedule (0.0..1.0):
      - `cove`:    Concealed coves awaken first (`open - 0.25h .. open - 0.08h`)
      - `ceiling`: Ceiling downlights & stack bars next (`open - 0.16h .. open`)
      - `lamps`:   40 Aalto parapet mushroom lamps bloom last (`open - 0.08h .. open + 0.08h`)
      - Gentle reverse fade at `close_hour` (`21:30 PM`).
    """
    def _window(h: float, on0: float, on1: float, off0: float, off1: float) -> float:
        up = _smoothstep(on0, on1, h)
        down = 1.0 - _smoothstep(off0, off1, h)
        val = up * down
        if vespers_dip:
            # Optional authentic monastic Vespers/supper dim 17:00-18:30 (to 18%)
            dip_in = _smoothstep(16.90, 17.10, h)
            dip_out = 1.0 - _smoothstep(18.20, 18.40, h)
            val *= 1.0 - 0.82 * (dip_in * dip_out)
        return max(0.0, min(1.0, val))

    f_cove = _window(hour, open_hour - 0.25, open_hour - 0.08, close_hour - 0.10, close_hour + 0.12)
    f_ceil = _window(hour, open_hour - 0.16, open_hour, close_hour - 0.18, close_hour + 0.02)
    f_lamp = _window(hour, open_hour - 0.08, open_hour + 0.08, close_hour - 0.25, close_hour - 0.06)
    f_avg = (f_cove + f_ceil + f_lamp) / 3.0
    return {"cove": f_cove, "ceiling": f_ceil, "lamps": f_lamp, "avg": f_avg}


def _lerp_rgb(
    a: tuple[float, float, float], b: tuple[float, float, float], t: float
) -> tuple[float, float, float]:
    u = max(0.0, min(1.0, t))
    return (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u)


def apply_diurnal_state(
    scene: bpy.types.Scene,
    world_nodes: dict,
    light_records: list[tuple[bpy.types.Object, str, float]],
    doy: float,
    hour: float,
    open_hour: float = 8.50,
    close_hour: float = 21.50,
    vespers_dip: bool = False,
    moon_obj: bpy.types.Object | None = None,
    enable_stars: bool = True,
    enable_clouds: bool = True,
) -> dict:
    """Set 24-hour True-North sky, sidereal starfield, moonlit wispy clouds, moonlight, lights & AgX."""
    elev_rad, az_rad = mab.solar_angles_at(doy, hour)
    alt_deg = math.degrees(elev_rad)
    true_az_deg = (math.degrees(az_rad) + mab.REF_NORTH_CW_DEG) % 360.0

    # 1. Continuous Midnight -> Twilight -> Daylight -> Dusk -> Midnight World Sky
    sky = world_nodes["sky"]
    sky.sun_elevation = max(math.radians(-4.0), elev_rad)
    sky.sun_rotation = az_rad

    # Smooth day/twilight blend across alt = -5.5 deg .. +3.0 deg
    day_mix = _smoothstep(-5.5, 3.0, alt_deg)
    sun_disc_mix = _smoothstep(-1.0, 2.5, alt_deg)
    sky.sun_intensity = sun_disc_mix

    # Scale Nishita strength gently across low golden hour into full midday
    sky_str = mab.WORLD_SKY_STRENGTH * (0.18 + 0.82 * _smoothstep(-2.0, 12.0, alt_deg))
    world_nodes["bg_day"].inputs["Strength"].default_value = sky_str

    # Moonlit night dome: velvety sapphire-indigo sky visually; lifted silver-blue GI inside sleeping hall
    twilight_glow = _smoothstep(-12.0, -2.0, alt_deg)
    world_nodes["bg_night"].inputs["Strength"].default_value = 0.24 + 0.14 * twilight_glow
    world_nodes["bg_night"].inputs["Color"].default_value = (
        0.042 + 0.040 * twilight_glow,
        0.082 + 0.068 * twilight_glow,
        0.190 + 0.130 * twilight_glow,
        1.0,
    )
    if "bg_night_gi" in world_nodes:
        world_nodes["bg_night_gi"].inputs["Strength"].default_value = 0.78 + 0.25 * twilight_glow
        world_nodes["bg_night_gi"].inputs["Color"].default_value = (
            0.068 + 0.045 * twilight_glow,
            0.125 + 0.075 * twilight_glow,
            0.275 + 0.140 * twilight_glow,
            1.0,
        )
    world_nodes["mix_day_night"].inputs["Fac"].default_value = day_mix
    if "mix_day_night_gi" in world_nodes:
        world_nodes["mix_day_night_gi"].inputs["Fac"].default_value = day_mix

    # 1b. Sidereal Starfield rotating around Polaris (15.04107 deg/hr CCW around NCP)
    if "star_rot" in world_nodes and "star_vis" in world_nodes:
        world_nodes["star_rot"].inputs["Angle"].default_value = -math.radians(hour * 15.04107)
        # Stars emerge softly after alt = -3.0 deg and shine brilliantly below alt = -9.5 deg
        star_fac = (1.0 - _smoothstep(-9.5, -3.0, alt_deg)) if enable_stars else 0.0
        world_nodes["star_vis"].outputs[0].default_value = 11.0 * star_fac

    # 1c. Drifting Wispy Clouds (Moonlit silver-blue at night -> rose-gold at twilight -> delicate summer cirrus by day)
    if "cloud_wind_u" in world_nodes and "bg_cloud" in world_nodes:
        world_nodes["cloud_wind_u"].outputs[0].default_value = hour * 0.16
        world_nodes["cloud_wind_v"].outputs[0].default_value = hour * 0.052
        world_nodes["cloud_evol_z"].outputs[0].default_value = hour * 0.030

        night_fac = 1.0 - _smoothstep(-8.0, -1.0, alt_deg)
        twilight_band = _smoothstep(-7.5, -0.5, alt_deg) * (1.0 - _smoothstep(4.0, 16.0, alt_deg))
        full_day_fac = _smoothstep(4.0, 18.0, alt_deg)

        # Opacity: luminous silver moonlit wisps at night, rich rose-gold twilight, airy summer cirrus by day
        c_op = 0.78 * night_fac + 0.62 * twilight_band + 0.24 * full_day_fac
        c_op = max(0.0, min(0.84, c_op)) if enable_clouds else 0.0
        world_nodes["cloud_opacity"].outputs[0].default_value = c_op

        # Cloud color & luminance across night -> rose-gold dawn/dusk -> luminous day
        col_night = (0.50, 0.66, 0.94)
        col_twilight = (1.00, 0.56, 0.34)
        col_day = (0.96, 0.98, 1.00)
        c_rgb = _lerp_rgb(col_night, col_twilight, _smoothstep(-7.5, 0.5, alt_deg))
        c_rgb = _lerp_rgb(c_rgb, col_day, _smoothstep(2.0, 14.0, alt_deg))
        c_str = 0.42 + 0.45 * twilight_band + 0.95 * full_day_fac
        world_nodes["bg_cloud"].inputs["Color"].default_value = (*c_rgb, 1.0)
        world_nodes["bg_cloud"].inputs["Strength"].default_value = c_str

    # 1d. Soft Physical Moonlight (`Moon_Light` SUN lamp gliding across the night sky)
    moon_vis = 1.0 - _smoothstep(-7.0, -0.5, alt_deg)
    if moon_obj is not None:
        night_h = hour if hour <= 12.0 else hour - 24.0
        # Summer waxing/full moon arching across East-Southeast -> South -> Southwest
        moon_alt_deg = max(14.0, 34.0 - 0.85 * (night_h * night_h))
        moon_true_az_deg = (145.0 + night_h * 15.0) % 360.0
        m_alt = math.radians(moon_alt_deg)
        m_az = math.radians(moon_true_az_deg)
        e_m = math.cos(m_alt) * math.sin(m_az)
        n_m = math.cos(m_alt) * math.cos(m_az)
        z_m = math.sin(m_alt)
        mx = e_m * mab.COS_REF_N - n_m * mab.SIN_REF_N
        my = e_m * mab.SIN_REF_N + n_m * mab.COS_REF_N
        mz = z_m
        moon_obj.rotation_euler = Vector((-mx, -my, -mz)).to_track_quat("-Z", "Y").to_euler()
        moon_energy = 0.85 * moon_vis
        moon_obj.data.energy = moon_energy
        hide_moon = moon_energy < 1e-4
        moon_obj.hide_render = hide_moon
        moon_obj.hide_viewport = hide_moon

    # Attenuate below-horizon valley mist dynamically with daylight
    mist_fac = _smoothstep(-5.0, 14.0, alt_deg)
    world_nodes["bg_mist"].inputs["Strength"].default_value = 0.08 + 1.40 * mist_fac
    world_nodes["bg_mist"].inputs["Color"].default_value = (
        0.04 + 0.55 * mist_fac,
        0.07 + 0.62 * mist_fac,
        0.15 + 0.66 * mist_fac,
        1.0,
    )

    # 2. Staggered Architectural Interior Lights & Emissive Bulbs
    factors = compute_diurnal_light_factors(hour, open_hour=open_hour, close_hour=close_hour, vespers_dip=vespers_dip)
    for obj, group, nom_w in light_records:
        fac = factors[group]
        obj.data.energy = nom_w * fac
        hide = fac < 0.002
        obj.hide_render = hide
        obj.hide_viewport = hide

    for mat_name, grp_key in (("lamp_glow", "lamps"), ("lamp_glow_stack", "ceiling")):
        mat = mab._MATERIAL_CACHE.get(mat_name) or bpy.data.materials.get(mat_name)
        if mat is not None and mat.node_tree is not None:
            sw = mat.node_tree.nodes.get("LightPowerSwitch")
            if sw is not None:
                sw.inputs["Fac"].default_value = factors[grp_key]

    # 3. Filmic AgX Logarithmic Exposure Curve
    #    - Deep midnight (moonlight & stars, lights OFF): +1.68 EV (sleeping architecture softly luminous in moonlight)
    #    - Pre-dawn (lights OFF): +1.15 EV
    #    - Blue hour evening sanctuary (lights ON): +0.92 EV (rich cobalt sky vs warm amber interior)
    #    - Midday high zenith (alt ~68 deg, lights ON): +0.42 EV (crisp diffuse skylight, zero blown plaster)
    deep_night_lift = (1.0 - _smoothstep(-16.0, -4.0, alt_deg)) * (1.0 - factors["avg"])
    day_bright = _smoothstep(-2.0, 58.0, alt_deg)
    base_exp = 1.15 + 0.53 * deep_night_lift - 0.73 * day_bright
    # Slight trim when interior lights bloom on in twilight so warm coves stay richly saturated
    if alt_deg < 4.0 and factors["avg"] > 0.1:
        base_exp -= 0.22 * factors["avg"] * (1.0 - _smoothstep(-4.0, 4.0, alt_deg))
    scene.view_settings.exposure = base_exp

    return {
        "doy": doy,
        "hour": round(hour, 4),
        "sun_alt_deg": round(alt_deg, 2),
        "sun_true_az_deg": round(true_az_deg, 2),
        "sun_model_az_deg": round(math.degrees(az_rad), 2),
        "day_mix": round(day_mix, 3),
        "light_level": round(factors["avg"], 3),
        "light_groups": {k: round(v, 3) for k, v in factors.items()},
        "exposure": round(base_exp, 3),
    }


def create_hero_camera(scene: bpy.types.Scene) -> bpy.types.Object:
    cam_data = bpy.data.cameras.new(HERO_SUN_CAMERA["name"])
    cam_data.lens_unit = "FOV"
    cam_data.sensor_fit = "VERTICAL"
    cam_data.angle = math.radians(HERO_SUN_CAMERA["fov"])
    cam_data.clip_start = 0.08
    cam_data.clip_end = 5000.0

    cam_obj = bpy.data.objects.new(HERO_SUN_CAMERA["name"], cam_data)
    eye = Vector(HERO_SUN_CAMERA["eye"])
    tgt = Vector(HERO_SUN_CAMERA["target"])
    cam_obj.location = eye
    cam_obj.rotation_euler = (tgt - eye).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    return cam_obj


def stamp_clock_subprocess(
    raw_png: Path,
    stamped_png: Path,
    hour: float,
    doy: float,
    light_level: float,
    corner: str,
) -> None:
    """Invoke `stamp_sun_study_clock.py` via offline uv Pillow env (outside Blender's Python)."""
    uv_bin = str(Path.home() / ".local" / "bin" / "uv") if (Path.home() / ".local" / "bin" / "uv").exists() else "uv"
    cmd = [
        uv_bin,
        "run",
        "--offline",
        "--no-project",
        "--with",
        "pillow",
        "python3",
        str(SCRIPT_DIR / "stamp_sun_study_clock.py"),
        "--input",
        str(raw_png),
        "--output",
        str(stamped_png),
        "--hour",
        f"{hour:.4f}",
        "--doy",
        f"{doy:.1f}",
        "--light-level",
        f"{light_level:.3f}",
        "--corner",
        corner,
    ]
    subprocess.run(cmd, check=True)


def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    p = argparse.ArgumentParser(description="Blender 5.2 Cycles Single-Camera Course-of-Light Sun Study")
    p.add_argument("--test-shots", action="store_true", help="Render 4 signature full-res diurnal test shots")
    p.add_argument("--hours", type=str, default=None, help="Optional comma-separated custom solar hours (e.g. 4.5,8.5,12.5,20.25)")
    p.add_argument("--sequence", action="store_true", help="Render continuous time-lapse frame sequence")
    p.add_argument(
        "--wave-subdivide",
        action="store_true",
        help="Progressive refinement pass: render single midpoint frame halfway between every adjacent pair of existing raw/frame_XXXX.png slots",
    )
    p.add_argument(
        "--grid-total-frames",
        type=int,
        default=0,
        help="Canonical total timeline frame slots (e.g. 1080 for 36s @ 30fps = 1 slot/solar min); filenames use permanent slot index frame_{slot:04d}.png",
    )
    p.add_argument(
        "--stride",
        type=int,
        default=0,
        help="With --sequence and --grid-total-frames, render slots 0, stride, 2*stride, ..., grid_total_frames (e.g. 30 -> 37 Wave-1 frames)",
    )
    p.add_argument("--doy", type=float, default=172.0, help="Day of year (172=Jun21, 218=Aug6, 265=Sep22, 355=Dec21)")
    p.add_argument("--start-hour", type=float, default=4.0, help="Sequence start solar hour (default 4.0)")
    p.add_argument("--end-hour", type=float, default=22.0, help="Sequence end solar hour (default 22.0)")
    p.add_argument("--frames", type=int, default=90, help="Total sequence frames (default 90)")
    p.add_argument("--open-hour", type=float, default=8.5, help="Library opening hour (default 8.5 = 08:30 AM)")
    p.add_argument("--close-hour", type=float, default=21.5, help="Library closing hour (default 21.5 = 09:30 PM)")
    p.add_argument("--vespers-dip", action="store_true", help="Include 17:00-18:30 monastic Vespers light dip")
    p.add_argument("--width", type=int, default=2560, help="Render width (default 2560 QHD)")
    p.add_argument("--height", type=int, default=1440, help="Render height (default 1440 QHD)")
    p.add_argument("--samples", type=int, default=56, help="Cycles adaptive samples (default 56)")
    p.add_argument("--device", choices=("auto", "optix", "cuda", "cpu"), default="auto", help="Cycles compute device")
    p.add_argument("--adaptive-threshold", type=float, default=0.025, help="Cycles adaptive threshold (default 0.025)")
    p.add_argument("--trees", choices=("hero", "cards", "maquette", "off"), default="hero")
    p.add_argument("--no-stars", action="store_true", help="Disable night sidereal starfield")
    p.add_argument("--no-clouds", action="store_true", help="Disable drifting wispy moonlit/twilight clouds")
    p.add_argument("--clock-corner", choices=("top-left", "top-right", "bottom-left", "bottom-right", "none"), default="top-left")
    p.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    p.add_argument("--resume", action="store_true", help="Skip already-rendered raw PNGs when resuming a sequence")
    p.add_argument("--skip-save", action="store_true")
    return p.parse_args(argv)


def main() -> None:
    args = parse_args()
    out_dir: Path = args.out_dir if args.out_dir.is_absolute() else (REPO_ROOT / args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    raw_dir = out_dir / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    t0 = time.perf_counter()
    print("=" * 78)
    print("Mount Angel Abbey Library — Single-Camera Course-of-Light Sun Study (Cycles 5.2)")
    print(f"  DOY: {args.doy:.0f} | Res: {args.width}x{args.height} @ {args.samples} spp | Trees: {args.trees}")
    print("=" * 78)

    mab.clear_scene()
    scene = bpy.context.scene
    mab.configure_cycles(
        scene,
        width=args.width,
        height=args.height,
        samples=args.samples,
        device=args.device,
        adaptive_threshold=args.adaptive_threshold,
        diffuse_bounces=6,
        max_bounces=8,
        transparent_max_bounces=32,
    )
    scene.render.use_persistent_data = True
    scene.cycles.use_denoising = True
    for attr, val in (("denoiser", "OPENIMAGEDENOISE"), ("denoising_input_passes", "RGB_ALBEDO_NORMAL")):
        try:
            setattr(scene.cycles, attr, val)
        except (AttributeError, TypeError, ValueError):
            pass
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except (AttributeError, TypeError, ValueError):
        pass

    stats, lamp_instances = mab.import_mount_angel_scene(scene, tree_mode=args.trees)
    light_cols = mab.create_daytime_lighting(scene, lamp_instances)
    light_records = capture_nominal_lights(light_cols)
    world_nodes = create_diurnal_world_sky(scene)
    moon_obj = create_moon_light(scene)
    add_cascade_horizon_ring(scene, radius_m=2600.0)
    create_hero_camera(scene)

    print(
        f"[Scene] Ready in {time.perf_counter() - t0:.2f}s | {stats['objects']} objs, "
        f"{stats['trees']} trees ({args.trees}), {len(light_records)} controllable interior lights",
        flush=True,
    )

    if not args.skip_save:
        blend_path = out_dir / f"mount_angel_sun_study_doy{int(args.doy)}.blend"
        apply_diurnal_state(
            scene,
            world_nodes,
            light_records,
            args.doy,
            8.5,
            args.open_hour,
            args.close_hour,
            args.vespers_dip,
            moon_obj=moon_obj,
            enable_stars=not args.no_stars,
            enable_clouds=not args.no_clouds,
        )
        bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
        print(f"[Blend] Saved {blend_path}")

    manifest_path = out_dir / "sun_study_manifest.json"
    existing_by_tag: dict[str, dict] = {}
    if manifest_path.is_file():
        try:
            for rec in json.loads(manifest_path.read_text(encoding="utf-8")):
                if "tag" in rec:
                    existing_by_tag[rec["tag"]] = rec
        except (OSError, json.JSONDecodeError):
            pass

    def _slot_hour(slot: int, total_slots: int) -> float:
        return args.start_hour + (args.end_hour - args.start_hour) * (slot / float(total_slots))

    jobs: list[tuple[str, float, str, int | None]] = []
    if args.hours:
        for idx, tok in enumerate(args.hours.split(","), start=1):
            hr = float(tok.strip())
            jobs.append((f"shot_{idx:02d}_{int(hr):02d}{round((hr % 1) * 60):02d}", hr, f"Custom {hr:.2f}h", None))
    elif args.wave_subdivide:
        total_slots = args.grid_total_frames if args.grid_total_frames > 0 else 1080
        existing_slots: list[int] = []
        for p_raw in sorted(raw_dir.glob("frame_*.png")):
            stem = p_raw.stem.removeprefix("frame_")
            if stem.isdigit() and p_raw.stat().st_size > 10_000:
                existing_slots.append(int(stem))
        existing_slots = sorted(set(existing_slots))
        if len(existing_slots) < 2:
            raise RuntimeError(
                f"--wave-subdivide requires at least 2 existing raw/frame_XXXX.png slots in {raw_dir}"
            )
        new_slots: list[int] = []
        for a, b in itertools.pairwise(existing_slots):
            if b - a >= 2:
                mid = (a + b) // 2
                if mid not in existing_slots:
                    new_slots.append(mid)
        print(
            f"[Wave Subdivide] Found {len(existing_slots)} existing slots (0..{total_slots}); "
            f"queuing {len(new_slots)} midpoint frames -> {len(existing_slots) + len(new_slots)} total",
            flush=True,
        )
        for k_i, slot in enumerate(new_slots, start=1):
            hr = _slot_hour(slot, total_slots)
            jobs.append((f"frame_{slot:04d}", hr, f"Subdivide {k_i}/{len(new_slots)} (slot {slot}/{total_slots})", slot))
    elif args.sequence:
        if args.grid_total_frames > 0:
            total_slots = args.grid_total_frames
            stride = args.stride if args.stride > 0 else max(1, round(total_slots / max(1, args.frames - 1)))
            slots = list(range(0, total_slots + 1, stride))
            if slots[-1] != total_slots:
                slots.append(total_slots)
            for k_i, slot in enumerate(slots, start=1):
                hr = _slot_hour(slot, total_slots)
                jobs.append((f"frame_{slot:04d}", hr, f"Slot {slot}/{total_slots} ({k_i}/{len(slots)})", slot))
        else:
            n_f = max(2, args.frames)
            for i in range(n_f):
                hr = args.start_hour + (args.end_hour - args.start_hour) * (i / (n_f - 1))
                jobs.append((f"frame_{i:04d}", hr, f"Frame {i + 1}/{n_f}", i))
    else:
        for beat in TEST_BEATS:
            jobs.append((beat["tag"], beat["hour"], beat["label"], None))

    def _write_merged_manifest(records_by_tag: dict[str, dict]) -> None:
        ordered = sorted(records_by_tag.values(), key=lambda r: float(r["hour"]))
        manifest_path.write_text(json.dumps(ordered, indent=2), encoding="utf-8")

    # Preserve existing entries during progressive subdivision; fresh start for non-subdivide runs
    manifest_map: dict[str, dict] = dict(existing_by_tag) if args.wave_subdivide else {}

    for idx, (tag, hr, label, slot) in enumerate(jobs, start=1):
        state = apply_diurnal_state(
            scene,
            world_nodes,
            light_records,
            doy=args.doy,
            hour=hr,
            open_hour=args.open_hour,
            close_hour=args.close_hour,
            vespers_dip=args.vespers_dip,
            moon_obj=moon_obj,
            enable_stars=not args.no_stars,
            enable_clouds=not args.no_clouds,
        )
        raw_png = raw_dir / f"{tag}.png"
        final_png = out_dir / f"{tag}.png"
        scene.render.filepath = str(raw_png)

        tr0 = time.perf_counter()
        if args.resume and raw_png.is_file() and raw_png.stat().st_size > 10_000:
            dt = 0.0
            print(f"[{idx}/{len(jobs)}] Resume skip {tag} ({label}) -> already exists ({raw_png.name})", flush=True)
        else:
            print(
                f"[{idx}/{len(jobs)}] Rendering {tag} ({label}) | "
                f"alt={state['sun_alt_deg']:+.1f} deg, true_az={state['sun_true_az_deg']:.1f} deg, "
                f"lights={state['light_level']:.2f}, exp={state['exposure']:+.2f} EV...",
                flush=True,
            )
            bpy.ops.render.render(write_still=True)
            dt = time.perf_counter() - tr0

        if args.clock_corner != "none":
            stamp_clock_subprocess(raw_png, final_png, hr, args.doy, state["light_level"], args.clock_corner)
        elif not final_png.is_file() or dt > 0.0:
            import shutil

            shutil.copy2(raw_png, final_png)

        state["tag"] = tag
        if slot is not None:
            state["slot"] = slot
        state["label"] = label
        state["render_sec"] = round(dt, 2)
        state["raw_png"] = str(raw_png)
        state["final_png"] = str(final_png)
        manifest_map[tag] = state
        _write_merged_manifest(manifest_map)
        print(f"    -> Done in {dt:.1f}s -> {final_png.name}", flush=True)

    print(f"[Manifest] Wrote {manifest_path} ({len(manifest_map)} total frames)", flush=True)


if __name__ == "__main__":
    main()
