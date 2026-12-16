"""
Phase 2 Broad-Site PBR Material Suite & Zero-Noise Analytical Valley-Horizon Atmosphere
for Alvar Aalto's Mount Angel Abbey Library (Blender 5.2.2 LTS Cycles).

Design principles:
  1. Zero-Regression Isolation: Only invoked when `--site-mode broad_lidar` is active;
     legacy v1.0 renders remain 100% untouched.
  2. Zero-Noise Analytical Aerial Perspective (`MountAngel_AerialPerspective` node group):
     Replicates WebGL's smooth Butte-to-Willamette-Valley atmospheric transition in Cycles
     with ZERO volumetric Monte Carlo noise by mixing an analytical distance + height-
     stratified valley-basin mist emission strictly on Camera & Transmission rays.
  3. Synchronized Solar Ephemeris: `update_broad_site_atmosphere()` updates the shared
     node-group uniforms whenever the sun moves (dawn alpenglow, midday azure-silver,
     sunset gold, midnight indigo) so the 18 km Valley Apron dissolves seamlessly into
     `assets/cascade_horizon_band.png`.
  4. Upgraded Architectural PBR: Running-bond buff brick, corrugated Spanish terracotta
     tiles, standing-seam oxidized copper, board-formed architectural concrete, coursed
     Oregon volcanic basalt fieldstone, and distance-blended 20 cm OSIP / 1 m Esri terrain.
"""

from __future__ import annotations

import math
from pathlib import Path

import bpy

AERIAL_GROUP_NAME = "MountAngel_AerialPerspective"
REF_NORTH_CW_RAD = math.radians(26.81)


def _set_input(node, name: str, value) -> None:
    if name in node.inputs:
        node.inputs[name].default_value = value


def _new_mix_rgba(
    nt: bpy.types.NodeTree,
    *,
    blend_type: str = "MIX",
    clamp_factor: bool = True,
    location: tuple[int, int] = (0, 0),
):
    """Create a Blender 5.2 `ShaderNodeMix` (RGBA) and return `(node, fac, A_rgba, B_rgba, Result_rgba)`.

    Explicitly resolves the RGBA sockets (`inputs[6]`, `inputs[7]`, `outputs[2]`) so duplicate
    float/vector socket names (`"A"`, `"B"`, `"Result"`) never silently bind to float sockets.
    """
    node = nt.nodes.new("ShaderNodeMix")
    node.data_type = "RGBA"
    node.blend_type = blend_type
    node.clamp_factor = clamp_factor
    node.location = location
    rgba_ins = [s for s in node.inputs if s.type == "RGBA"]
    rgba_out = next(s for s in node.outputs if s.type == "RGBA")
    return node, node.inputs[0], rgba_ins[0], rgba_ins[1], rgba_out


def _smoothstep(e0: float, e1: float, x: float) -> float:
    t = max(0.0, min(1.0, (x - e0) / max(1e-6, e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


# =============================================================================
# 1. ZERO-NOISE ANALYTICAL AERIAL PERSPECTIVE & VALLEY-BASIN MIST NODE GROUP
# =============================================================================


def get_or_create_aerial_perspective_group() -> bpy.types.ShaderNodeTree:
    """Create (or return existing) shared `MountAngel_AerialPerspective` Cycles node group."""
    existing = bpy.data.node_groups.get(AERIAL_GROUP_NAME)
    if existing is not None:
        return existing

    ng = bpy.data.node_groups.new(AERIAL_GROUP_NAME, "ShaderNodeTree")
    ng.interface.new_socket(name="Surface", in_out="INPUT", socket_type="NodeSocketShader")
    s_fade = ng.interface.new_socket(name="ExtraFade", in_out="INPUT", socket_type="NodeSocketFloat")
    s_fade.default_value = 0.0
    s_fade.min_value = 0.0
    s_fade.max_value = 1.0
    ng.interface.new_socket(name="Shader", in_out="OUTPUT", socket_type="NodeSocketShader")

    n_in = ng.nodes.new("NodeGroupInput")
    n_in.location = (-900, 120)
    n_out = ng.nodes.new("NodeGroupOutput")
    n_out.location = (820, 120)

    # Shared dynamically-updated solar-atmosphere uniforms
    n_mist_col = ng.nodes.new("ShaderNodeRGB")
    n_mist_col.name = "MistColor"
    n_mist_col.location = (-260, -340)
    n_mist_col.outputs[0].default_value = (0.62, 0.73, 0.85, 1.0)

    n_mist_str = ng.nodes.new("ShaderNodeValue")
    n_mist_str.name = "MistRadiance"
    n_mist_str.location = (-260, -520)
    n_mist_str.outputs[0].default_value = 2.05

    n_basin_str = ng.nodes.new("ShaderNodeValue")
    n_basin_str.name = "BasinMistStrength"
    n_basin_str.location = (-540, -460)
    n_basin_str.outputs[0].default_value = 0.24

    n_haze_start = ng.nodes.new("ShaderNodeValue")
    n_haze_start.name = "HazeStartDist"
    n_haze_start.location = (-900, -120)
    n_haze_start.outputs[0].default_value = 170.0

    n_haze_range = ng.nodes.new("ShaderNodeValue")
    n_haze_range.name = "HazeRangeDist"
    n_haze_range.location = (-900, -240)
    n_haze_range.outputs[0].default_value = 9800.0

    # Camera depth & world Z
    n_cam = ng.nodes.new("ShaderNodeCameraData")
    n_cam.location = (-900, 0)

    n_geom = ng.nodes.new("ShaderNodeNewGeometry")
    n_geom.location = (-900, -380)
    n_sep = ng.nodes.new("ShaderNodeSeparateXYZ")
    n_sep.location = (-720, -380)
    ng.links.new(n_geom.outputs["Position"], n_sep.inputs["Vector"])

    # --- A. Distance exponential aerial haze (zero inside 170 m!) ---
    n_d_sub = ng.nodes.new("ShaderNodeMath")
    n_d_sub.operation = "SUBTRACT"
    n_d_sub.location = (-680, -40)
    ng.links.new(n_cam.outputs["View Z Depth"], n_d_sub.inputs[0])
    ng.links.new(n_haze_start.outputs[0], n_d_sub.inputs[1])

    n_d_pos = ng.nodes.new("ShaderNodeMath")
    n_d_pos.operation = "MAXIMUM"
    n_d_pos.location = (-500, -40)
    n_d_pos.inputs[1].default_value = 0.0
    ng.links.new(n_d_sub.outputs["Value"], n_d_pos.inputs[0])

    n_d_div = ng.nodes.new("ShaderNodeMath")
    n_d_div.operation = "DIVIDE"
    n_d_div.location = (-320, -40)
    ng.links.new(n_d_pos.outputs["Value"], n_d_div.inputs[0])
    ng.links.new(n_haze_range.outputs[0], n_d_div.inputs[1])

    n_d_neg = ng.nodes.new("ShaderNodeMath")
    n_d_neg.operation = "MULTIPLY"
    n_d_neg.location = (-140, -40)
    n_d_neg.inputs[1].default_value = -2.65
    ng.links.new(n_d_div.outputs["Value"], n_d_neg.inputs[0])

    n_d_exp = ng.nodes.new("ShaderNodeMath")
    n_d_exp.operation = "EXPONENT"
    n_d_exp.location = (30, -40)
    ng.links.new(n_d_neg.outputs["Value"], n_d_exp.inputs[0])

    n_d_haze = ng.nodes.new("ShaderNodeMath")
    n_d_haze.operation = "SUBTRACT"
    n_d_haze.use_clamp = True
    n_d_haze.location = (190, -40)
    n_d_haze.inputs[0].default_value = 1.0
    ng.links.new(n_d_exp.outputs["Value"], n_d_haze.inputs[1])

    # Cap pure distance haze slightly below 1.0; ExtraFade (Valley outer rim) drives all the way to 1.0
    n_d_cap = ng.nodes.new("ShaderNodeMath")
    n_d_cap.operation = "MULTIPLY"
    n_d_cap.location = (350, -40)
    n_d_cap.inputs[1].default_value = 0.90
    ng.links.new(n_d_haze.outputs["Value"], n_d_cap.inputs[0])

    n_base_haze = ng.nodes.new("ShaderNodeMath")
    n_base_haze.operation = "MAXIMUM"
    n_base_haze.use_clamp = True
    n_base_haze.location = (510, -40)
    ng.links.new(n_d_cap.outputs["Value"], n_base_haze.inputs[0])
    ng.links.new(n_in.outputs["ExtraFade"], n_base_haze.inputs[1])

    # --- B. Height-stratified Willamette Valley basin mist (pools below -20 m) ---
    n_z_basin = ng.nodes.new("ShaderNodeMapRange")
    n_z_basin.clamp = True
    n_z_basin.interpolation_type = "SMOOTHSTEP"
    n_z_basin.location = (-520, -280)
    n_z_basin.inputs["From Min"].default_value = -92.0
    n_z_basin.inputs["From Max"].default_value = -16.0
    n_z_basin.inputs["To Min"].default_value = 1.0
    n_z_basin.inputs["To Max"].default_value = 0.0
    ng.links.new(n_sep.outputs["Z"], n_z_basin.inputs["Value"])

    n_d_basin = ng.nodes.new("ShaderNodeMapRange")
    n_d_basin.clamp = True
    n_d_basin.interpolation_type = "SMOOTHSTEP"
    n_d_basin.location = (-520, -560)
    n_d_basin.inputs["From Min"].default_value = 210.0
    n_d_basin.inputs["From Max"].default_value = 1850.0
    n_d_basin.inputs["To Min"].default_value = 0.0
    n_d_basin.inputs["To Max"].default_value = 1.0
    ng.links.new(n_cam.outputs["View Z Depth"], n_d_basin.inputs["Value"])

    n_b_mul1 = ng.nodes.new("ShaderNodeMath")
    n_b_mul1.operation = "MULTIPLY"
    n_b_mul1.location = (-320, -280)
    ng.links.new(n_z_basin.outputs["Result"], n_b_mul1.inputs[0])
    ng.links.new(n_d_basin.outputs["Result"], n_b_mul1.inputs[1])

    n_b_fac = ng.nodes.new("ShaderNodeMath")
    n_b_fac.operation = "MULTIPLY"
    n_b_fac.location = (-120, -280)
    ng.links.new(n_b_mul1.outputs["Value"], n_b_fac.inputs[0])
    ng.links.new(n_basin_str.outputs[0], n_b_fac.inputs[1])

    # Screen-combine base_haze and basin_fac: base + basin * (1 - base)
    n_inv_base = ng.nodes.new("ShaderNodeMath")
    n_inv_base.operation = "SUBTRACT"
    n_inv_base.use_clamp = True
    n_inv_base.location = (180, -220)
    n_inv_base.inputs[0].default_value = 1.0
    ng.links.new(n_base_haze.outputs["Value"], n_inv_base.inputs[1])

    n_b_rem = ng.nodes.new("ShaderNodeMath")
    n_b_rem.operation = "MULTIPLY"
    n_b_rem.location = (350, -220)
    ng.links.new(n_b_fac.outputs["Value"], n_b_rem.inputs[0])
    ng.links.new(n_inv_base.outputs["Value"], n_b_rem.inputs[1])

    n_tot_mist = ng.nodes.new("ShaderNodeMath")
    n_tot_mist.operation = "ADD"
    n_tot_mist.use_clamp = True
    n_tot_mist.location = (510, -180)
    ng.links.new(n_base_haze.outputs["Value"], n_tot_mist.inputs[0])
    ng.links.new(n_b_rem.outputs["Value"], n_tot_mist.inputs[1])

    # --- C. Strict Camera + Transmission Ray Mask (NEVER pollutes shadows or GI!) ---
    n_lp = ng.nodes.new("ShaderNodeLightPath")
    n_lp.location = (160, 260)
    n_vis = ng.nodes.new("ShaderNodeMath")
    n_vis.operation = "MAXIMUM"
    n_vis.location = (360, 240)
    ng.links.new(n_lp.outputs["Is Camera Ray"], n_vis.inputs[0])
    ng.links.new(n_lp.outputs["Is Transmission Ray"], n_vis.inputs[1])

    n_final_fac = ng.nodes.new("ShaderNodeMath")
    n_final_fac.operation = "MULTIPLY"
    n_final_fac.use_clamp = True
    n_final_fac.location = (540, 200)
    ng.links.new(n_tot_mist.outputs["Value"], n_final_fac.inputs[0])
    ng.links.new(n_vis.outputs["Value"], n_final_fac.inputs[1])

    # Atmospheric mist emission matched to horizon radiance
    n_em = ng.nodes.new("ShaderNodeEmission")
    n_em.location = (360, -400)
    ng.links.new(n_mist_col.outputs[0], n_em.inputs["Color"])
    ng.links.new(n_mist_str.outputs[0], n_em.inputs["Strength"])

    n_mix = ng.nodes.new("ShaderNodeMixShader")
    n_mix.location = (660, 120)
    ng.links.new(n_final_fac.outputs["Value"], n_mix.inputs["Fac"])
    ng.links.new(n_in.outputs["Surface"], n_mix.inputs[1])
    ng.links.new(n_em.outputs["Emission"], n_mix.inputs[2])
    ng.links.new(n_mix.outputs["Shader"], n_out.inputs["Shader"])

    return ng


def update_broad_site_atmosphere(
    sun_elev_rad: float,
    sun_az_rad: float | None = None,
) -> None:
    """Sync the shared valley-horizon mist color, radiance & basin density to solar elevation."""
    ng = bpy.data.node_groups.get(AERIAL_GROUP_NAME)
    if ng is None:
        return

    alt_deg = math.degrees(sun_elev_rad)
    day_t = _smoothstep(-5.0, 22.0, alt_deg)
    gold_t = _smoothstep(-3.0, 6.0, alt_deg) * (1.0 - _smoothstep(8.0, 24.0, alt_deg))
    night_t = 1.0 - _smoothstep(-9.0, -2.0, alt_deg)

    # Matches `cascade_horizon_band.png` horizon haze band & Nishita sky * WORLD_SKY_STRENGTH
    # Warm golden-rose valley mist at sunrise/sunset, luminous Oregon silver-blue at midday,
    # deep twilight indigo at night.
    r = (0.045 * night_t) + (0.61 * day_t + 0.14 * (1.0 - night_t) * (1.0 - day_t)) + 0.24 * gold_t
    g = (0.072 * night_t) + (0.72 * day_t + 0.17 * (1.0 - night_t) * (1.0 - day_t)) + 0.04 * gold_t
    b = (0.165 * night_t) + (0.86 * day_t + 0.26 * (1.0 - night_t) * (1.0 - day_t)) - 0.18 * gold_t

    # Slight azimuth warmth shift when sun sits low near horizon
    _ = sun_az_rad
    r = max(0.01, min(1.0, r))
    g = max(0.01, min(1.0, g))
    b = max(0.01, min(1.0, b))

    # Radiance tracks CascadePanorama bg_casc strength so the 18 km apron dissolves invisibly
    radiance = 0.014 + 0.060 * (1.0 - night_t) + 1.88 * day_t + 0.42 * gold_t

    # Valley basin mist is lusher in golden dawn/dusk and calmer at dry midday
    basin_str = 0.06 * night_t + 0.20 * day_t + 0.34 * gold_t

    n_col = ng.nodes.get("MistColor")
    if n_col is not None:
        n_col.outputs[0].default_value = (r, g, b, 1.0)
    n_str = ng.nodes.get("MistRadiance")
    if n_str is not None:
        n_str.outputs[0].default_value = radiance
    n_bas = ng.nodes.get("BasinMistStrength")
    if n_bas is not None:
        n_bas.outputs[0].default_value = basin_str


def attach_aerial_perspective(
    nt: bpy.types.NodeTree,
    surface_socket,
    out_node,
    *,
    extra_fade_socket=None,
) -> bpy.types.ShaderNodeGroup:
    """Wrap any Cycles shader output socket with `MountAngel_AerialPerspective`."""
    ng = get_or_create_aerial_perspective_group()
    grp = nt.nodes.new("ShaderNodeGroup")
    grp.node_tree = ng
    grp.name = "AerialPerspective"
    grp.location = (out_node.location.x - 190, out_node.location.y)
    nt.links.new(surface_socket, grp.inputs["Surface"])
    if extra_fade_socket is not None:
        nt.links.new(extra_fade_socket, grp.inputs["ExtraFade"])
    nt.links.new(grp.outputs["Shader"], out_node.inputs["Surface"])
    return grp


# =============================================================================
# 2. DISTANCE-BLENDED 1 M LIDAR BUTTE TERRAIN MATERIAL (OSIP 20 CM + ESRI 1 M)
# =============================================================================


def build_butte_terrain_material(textures_dir: Path) -> bpy.types.Material:
    """Build dual-UV OSIP 20 cm + Esri 1 m Butte terrain shader with close-range micro-turf."""
    mat = bpy.data.materials.new("MountAngel_Butte_Terrain_PBR")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (960, 0)

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (440, 0)
    _set_input(bsdf, "Roughness", 0.92)
    _set_input(bsdf, "Specular IOR Level", 0.22)
    _set_input(bsdf, "Metallic", 0.0)

    # Dual UV samplers
    uv_osip = nt.nodes.new("ShaderNodeUVMap")
    uv_osip.uv_map = "UV_OSIP"
    uv_osip.location = (-860, 260)

    uv_esri = nt.nodes.new("ShaderNodeUVMap")
    uv_esri.uv_map = "UV_ESRI"
    uv_esri.location = (-860, 40)

    tex_osip = nt.nodes.new("ShaderNodeTexImage")
    tex_osip.location = (-600, 260)
    tex_osip.extension = "EXTEND"
    osip_img = bpy.data.images.load(str(textures_dir / "campus_osip_20cm_ortho.jpg"), check_existing=True)
    osip_img.colorspace_settings.name = "sRGB"
    tex_osip.image = osip_img
    nt.links.new(uv_osip.outputs["UV"], tex_osip.inputs["Vector"])

    tex_esri = nt.nodes.new("ShaderNodeTexImage")
    tex_esri.location = (-600, -20)
    tex_esri.extension = "EXTEND"
    esri_img = bpy.data.images.load(str(textures_dir / "mount_angel_ortho_1m.jpg"), check_existing=True)
    esri_img.colorspace_settings.name = "sRGB"
    tex_esri.image = esri_img
    nt.links.new(uv_esri.outputs["UV"], tex_esri.inputs["Vector"])

    # Feather weight attribute (1.0 inside core campus OSIP, cosine-feathered to 0.0 outside)
    attr_w = nt.nodes.new("ShaderNodeAttribute")
    attr_w.attribute_name = "osip_weight"
    attr_w.location = (-600, 460)

    _, m_fac, m_a, m_b, m_res = _new_mix_rgba(nt, blend_type="MIX", clamp_factor=True, location=(-280, 180))
    nt.links.new(attr_w.outputs["Fac"], m_fac)
    nt.links.new(tex_esri.outputs["Color"], m_a)
    nt.links.new(tex_osip.outputs["Color"], m_b)

    # AgX-calibrated albedo balance (tames dry late-August OSIP glare & lifts lush Oregon greens)
    hsv_bal = nt.nodes.new("ShaderNodeHueSaturation")
    hsv_bal.location = (-80, 180)
    hsv_bal.inputs["Hue"].default_value = 0.50
    hsv_bal.inputs["Saturation"].default_value = 1.04
    hsv_bal.inputs["Value"].default_value = 0.88
    nt.links.new(m_res, hsv_bal.inputs["Color"])

    # Close-range procedural Willamette Valley meadow/lawn turf (< 68 m from camera)
    # Replaces blurry 20 cm aerial texels with crisp multi-scale grass blades, clover & earth
    # while letting the real 3D concrete walkways/plaza/roads sit sharply on top!
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-860, -340)

    noise_macro = nt.nodes.new("ShaderNodeTexNoise")
    noise_macro.location = (-640, -240)
    noise_macro.inputs["Scale"].default_value = 0.28
    noise_macro.inputs["Detail"].default_value = 6.0
    noise_macro.inputs["Roughness"].default_value = 0.65
    nt.links.new(geom.outputs["Position"], noise_macro.inputs["Vector"])

    noise_fine = nt.nodes.new("ShaderNodeTexNoise")
    noise_fine.location = (-640, -420)
    noise_fine.inputs["Scale"].default_value = 3.8
    noise_fine.inputs["Detail"].default_value = 9.0
    noise_fine.inputs["Roughness"].default_value = 0.74
    nt.links.new(geom.outputs["Position"], noise_fine.inputs["Vector"])

    noise_blades = nt.nodes.new("ShaderNodeTexNoise")
    noise_blades.location = (-640, -600)
    noise_blades.inputs["Scale"].default_value = 44.0
    noise_blades.inputs["Detail"].default_value = 8.0
    noise_blades.inputs["Roughness"].default_value = 0.82
    nt.links.new(geom.outputs["Position"], noise_blades.inputs["Vector"])

    # Procedural Oregon lawn/meadow color (lush deep clover green <-> warm sunlit summer turf)
    _, tg_fac, tg_a, tg_b, tg_res = _new_mix_rgba(nt, blend_type="MIX", clamp_factor=True, location=(-340, -280))
    tg_a.default_value = (0.068, 0.118, 0.044, 1.0)  # lush shaded Pacific Northwest lawn
    tg_b.default_value = (0.148, 0.175, 0.072, 1.0)  # sunlit Willamette summer grass
    nt.links.new(noise_macro.outputs["Fac"], tg_fac)

    _, tb_fac, tb_a, tb_b, tb_res = _new_mix_rgba(nt, blend_type="MIX", clamp_factor=True, location=(-140, -320))
    tb_b.default_value = (0.052, 0.092, 0.036, 1.0)  # fine dark grass blade crevices
    nt.links.new(noise_blades.outputs["Fac"], tb_fac)
    nt.links.new(tg_res, tb_a)

    # Subtly tint the procedural turf with 20% of local OSIP aerial so garden beds & soil retain true site hue
    _, to_fac, to_a, to_b, to_res = _new_mix_rgba(nt, blend_type="MIX", clamp_factor=True, location=(40, -180))
    to_fac.default_value = 0.20
    nt.links.new(tb_res, to_a)
    nt.links.new(hsv_bal.outputs["Color"], to_b)

    cam_d = nt.nodes.new("ShaderNodeCameraData")
    cam_d.location = (-640, -780)
    near_mask = nt.nodes.new("ShaderNodeMapRange")
    near_mask.clamp = True
    near_mask.interpolation_type = "SMOOTHSTEP"
    near_mask.location = (-380, -780)
    near_mask.inputs["From Min"].default_value = 52.0
    near_mask.inputs["From Max"].default_value = 155.0
    near_mask.inputs["To Min"].default_value = 0.94
    near_mask.inputs["To Max"].default_value = 0.0
    nt.links.new(cam_d.outputs["View Z Depth"], near_mask.inputs["Value"])

    # Smooth distance cross-fade: crisp procedural turf up close -> sharp 20 cm/1 m aerial from mid/high altitude!
    _, cm_fac, cm_a, cm_b, cm_res = _new_mix_rgba(nt, blend_type="MIX", clamp_factor=True, location=(220, 140))
    nt.links.new(near_mask.outputs["Result"], cm_fac)
    nt.links.new(hsv_bal.outputs["Color"], cm_a)
    nt.links.new(to_res, cm_b)
    nt.links.new(cm_res, bsdf.inputs["Base Color"])

    # Tactile close-range roughness & crisp grass-blade bump (zero bump noise at aerial distances!)
    r_map = nt.nodes.new("ShaderNodeMapRange")
    r_map.clamp = True
    r_map.location = (180, -80)
    r_map.inputs["From Min"].default_value = 0.2
    r_map.inputs["From Max"].default_value = 0.8
    r_map.inputs["To Min"].default_value = 0.84
    r_map.inputs["To Max"].default_value = 0.97
    nt.links.new(noise_fine.outputs["Fac"], r_map.inputs["Value"])
    nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])

    b_blend = nt.nodes.new("ShaderNodeMath")
    b_blend.operation = "MULTIPLY_ADD"
    b_blend.location = (-220, -560)
    nt.links.new(noise_blades.outputs["Fac"], b_blend.inputs[0])
    b_blend.inputs[1].default_value = 0.72
    nt.links.new(noise_fine.outputs["Fac"], b_blend.inputs[2])

    bump_str = nt.nodes.new("ShaderNodeMath")
    bump_str.operation = "MULTIPLY"
    bump_str.location = (-40, -700)
    nt.links.new(near_mask.outputs["Result"], bump_str.inputs[0])
    bump_str.inputs[1].default_value = 0.34

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (200, -340)
    bump.inputs["Distance"].default_value = 0.04
    nt.links.new(bump_str.outputs["Value"], bump.inputs["Strength"])
    nt.links.new(b_blend.outputs["Value"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    attach_aerial_perspective(nt, bsdf.outputs["BSDF"], out)
    return mat


def build_preconstruction_meadow_material() -> bpy.types.Material:
    """Build seamless Oregon meadow/turf shader for Scene 02's `8_PreConstruction_Hill` in Broad-Site mode.

    Matches `MountAngel_Butte_Terrain_PBR`'s exact close-range procedural meadow palette, multi-scale
    noise, roughness, and bump — without projecting the modern aerial roof onto the pre-1968 bare hill!
    """
    existing = bpy.data.materials.get("MountAngel_PreConstruction_Meadow_PBR")
    if existing is not None:
        return existing

    mat = bpy.data.materials.new("MountAngel_PreConstruction_Meadow_PBR")
    if mat.node_tree is None:
        mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (860, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (380, 0)
    _set_input(bsdf, "Roughness", 0.92)
    _set_input(bsdf, "Specular IOR Level", 0.22)
    _set_input(bsdf, "Metallic", 0.0)

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-860, 0)

    noise_macro = nt.nodes.new("ShaderNodeTexNoise")
    noise_macro.location = (-600, 140)
    noise_macro.inputs["Scale"].default_value = 0.28
    noise_macro.inputs["Detail"].default_value = 6.0
    noise_macro.inputs["Roughness"].default_value = 0.65
    nt.links.new(geom.outputs["Position"], noise_macro.inputs["Vector"])

    noise_blades = nt.nodes.new("ShaderNodeTexNoise")
    noise_blades.location = (-600, -140)
    noise_blades.inputs["Scale"].default_value = 44.0
    noise_blades.inputs["Detail"].default_value = 8.0
    noise_blades.inputs["Roughness"].default_value = 0.82
    nt.links.new(geom.outputs["Position"], noise_blades.inputs["Vector"])

    _, tg_fac, tg_a, tg_b, tg_res = _new_mix_rgba(nt, blend_type="MIX", clamp_factor=True, location=(-280, 120))
    tg_a.default_value = (0.068, 0.118, 0.044, 1.0)
    tg_b.default_value = (0.148, 0.175, 0.072, 1.0)
    nt.links.new(noise_macro.outputs["Fac"], tg_fac)

    _, tb_fac, tb_a, tb_b, tb_res = _new_mix_rgba(nt, blend_type="MIX", clamp_factor=True, location=(-40, 100))
    tb_b.default_value = (0.052, 0.092, 0.036, 1.0)
    nt.links.new(noise_blades.outputs["Fac"], tb_fac)
    nt.links.new(tg_res, tb_a)
    nt.links.new(tb_res, bsdf.inputs["Base Color"])

    mip_t = _add_mip_distance_fade(nt, 24.0, 90.0, location=(-280, -240))
    b_str = _math_op(nt, "MULTIPLY", mip_t, 0.22, clamp=True, location=(-20, -240))
    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (180, -200)
    bump.inputs["Distance"].default_value = 0.015
    nt.links.new(b_str, bump.inputs["Strength"])
    nt.links.new(noise_blades.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    attach_aerial_perspective(nt, bsdf.outputs["BSDF"], out)
    return mat


def build_earth_pit_material() -> bpy.types.Material:
    """Build compacted Oregon basalt-clay soil shader for excavated foundation cuts."""
    existing = bpy.data.materials.get("MountAngel_Excavated_Earth_PBR")
    if existing is not None:
        return existing

    mat = bpy.data.materials.new("MountAngel_Excavated_Earth_PBR")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (840, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (380, 0)
    _set_input(bsdf, "Metallic", 0.0)
    _set_input(bsdf, "Roughness", 0.92)
    _set_input(bsdf, "Specular IOR Level", 0.18)

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-820, 0)

    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.location = (-560, 120)
    n_macro.inputs["Scale"].default_value = 0.45
    n_macro.inputs["Detail"].default_value = 6.0
    n_macro.inputs["Roughness"].default_value = 0.72
    nt.links.new(geom.outputs["Position"], n_macro.inputs["Vector"])

    n_grit = nt.nodes.new("ShaderNodeTexNoise")
    n_grit.location = (-560, -140)
    n_grit.inputs["Scale"].default_value = 8.5
    n_grit.inputs["Detail"].default_value = 8.0
    n_grit.inputs["Roughness"].default_value = 0.80
    nt.links.new(geom.outputs["Position"], n_grit.inputs["Vector"])

    _, m_fac, m_a, m_b, m_res = _new_mix_rgba(nt, blend_type="MIX", clamp_factor=True, location=(-200, 100))
    m_a.default_value = (0.145, 0.105, 0.072, 1.0)
    m_b.default_value = (0.265, 0.195, 0.138, 1.0)
    nt.links.new(n_macro.outputs["Fac"], m_fac)

    _, g_fac, g_a, g_b, g_res = _new_mix_rgba(nt, blend_type="MIX", clamp_factor=True, location=(40, 100))
    g_b.default_value = (0.110, 0.078, 0.055, 1.0)
    nt.links.new(n_grit.outputs["Fac"], g_fac)
    nt.links.new(m_res, g_a)
    nt.links.new(g_res, bsdf.inputs["Base Color"])

    mip_e = _add_mip_distance_fade(nt, 28.0, 95.0, location=(-260, -240))
    b_str = _math_op(nt, "MULTIPLY", mip_e, 0.28, clamp=True, location=(0, -240))
    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (180, -200)
    bump.inputs["Distance"].default_value = 0.022
    nt.links.new(b_str, bump.inputs["Strength"])
    nt.links.new(n_grit.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    attach_aerial_perspective(nt, bsdf.outputs["BSDF"], out)
    return mat


# =============================================================================
# 3. SEAMLESS 18 KM WILLAMETTE VALLEY APRON MATERIAL
# =============================================================================


def build_valley_apron_material() -> bpy.types.Material:
    """Build seamless 18 km Willamette Valley radial apron matching Butte edge -> Cascade mist."""
    mat = bpy.data.materials.new("Willamette_Valley_Apron_PBR")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (1040, 0)

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (520, 0)
    _set_input(bsdf, "Roughness", 0.95)
    _set_input(bsdf, "Specular IOR Level", 0.16)
    _set_input(bsdf, "Metallic", 0.0)

    # Vertex attributes baked by terrain_valley.py
    attr_edge = nt.nodes.new("ShaderNodeAttribute")
    attr_edge.attribute_name = "edge_rgb"
    attr_edge.location = (-780, 320)

    attr_ring = nt.nodes.new("ShaderNodeAttribute")
    attr_ring.attribute_name = "ring_t"
    attr_ring.location = (-780, -420)

    # World coordinates rotated -26.81 deg back to True Geographic N-S/E-W Marion County section lines!
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1040, 0)

    mp_sec = nt.nodes.new("ShaderNodeMapping")
    mp_sec.location = (-840, 0)
    mp_sec.inputs["Rotation"].default_value = (0.0, 0.0, -REF_NORTH_CW_RAD)
    mp_sec.inputs["Scale"].default_value = (0.0022, 0.0022, 0.0022)
    nt.links.new(geom.outputs["Position"], mp_sec.inputs["Vector"])

    # Macro Marion County rectangular agricultural parcel patchwork (Brick + low-randomness Voronoi)
    vor_fields = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_fields.voronoi_dimensions = "2D"
    vor_fields.feature = "F1"
    vor_fields.distance = "CHEBYCHEV"
    vor_fields.location = (-580, 60)
    vor_fields.inputs["Scale"].default_value = 1.65
    vor_fields.inputs["Randomness"].default_value = 0.28
    nt.links.new(mp_sec.outputs["Vector"], vor_fields.inputs["Vector"])

    sep_vcol = nt.nodes.new("ShaderNodeSeparateColor")
    sep_vcol.location = (-380, 60)
    nt.links.new(vor_fields.outputs["Color"], sep_vcol.inputs["Color"])

    # Willamette Valley rural palette: deep conifer woodlot -> orchard green -> sage pasture -> golden hay -> warm loam
    ramp_val = nt.nodes.new("ShaderNodeValToRGB")
    ramp_val.location = (-180, 80)
    cr = ramp_val.color_ramp
    cr.elements[0].position = 0.08
    cr.elements[0].color = (0.055, 0.088, 0.048, 1.0)  # riparian Douglas-fir woodlot
    cr.elements[1].position = 0.92
    cr.elements[1].color = (0.245, 0.215, 0.132, 1.0)  # late-summer golden wheat/hay
    e1 = cr.elements.new(0.32)
    e1.color = (0.095, 0.145, 0.072, 1.0)              # hazelnut / hop orchard
    e2 = cr.elements.new(0.58)
    e2.color = (0.148, 0.188, 0.102, 1.0)              # irrigated sage meadow
    e3 = cr.elements.new(0.78)
    e3.color = (0.165, 0.142, 0.104, 1.0)              # tilled Marion silt-loam
    nt.links.new(sep_vcol.outputs["Red"], ramp_val.inputs["Fac"])

    # Organic creek / hedgerow / windbreak woodlot modulation
    noise_org = nt.nodes.new("ShaderNodeTexNoise")
    noise_org.location = (-580, -180)
    noise_org.inputs["Scale"].default_value = 2.8
    noise_org.inputs["Detail"].default_value = 6.0
    noise_org.inputs["Roughness"].default_value = 0.65
    nt.links.new(mp_sec.outputs["Vector"], noise_org.inputs["Vector"])

    _, mr_fac, mr_a, mr_b, mr_res = _new_mix_rgba(nt, blend_type="MIX", clamp_factor=True, location=(80, 40))
    mr_b.default_value = (0.045, 0.072, 0.042, 1.0)
    rip_ramp = nt.nodes.new("ShaderNodeMapRange")
    rip_ramp.clamp = True
    rip_ramp.location = (-260, -180)
    rip_ramp.inputs["From Min"].default_value = 0.56
    rip_ramp.inputs["From Max"].default_value = 0.78
    rip_ramp.inputs["To Min"].default_value = 0.0
    rip_ramp.inputs["To Max"].default_value = 0.58
    nt.links.new(noise_org.outputs["Fac"], rip_ramp.inputs["Value"])
    nt.links.new(rip_ramp.outputs["Result"], mr_fac)
    nt.links.new(ramp_val.outputs["Color"], mr_a)

    # Seamless perimeter stitch: 100% edge_rgb at ring_t=0.0, transitioning rapidly & organically
    # into Marion County fields by ring_t=0.055 so bright Esri perimeter fields never streak radially!
    blend_seam = nt.nodes.new("ShaderNodeMapRange")
    blend_seam.clamp = True
    blend_seam.interpolation_type = "SMOOTHSTEP"
    blend_seam.location = (-360, 280)
    blend_seam.inputs["From Min"].default_value = 0.0
    blend_seam.inputs["From Max"].default_value = 0.055
    blend_seam.inputs["To Min"].default_value = 0.0
    blend_seam.inputs["To Max"].default_value = 1.0
    nt.links.new(attr_ring.outputs["Fac"], blend_seam.inputs["Value"])

    _, ms_fac, ms_a, ms_b, ms_res = _new_mix_rgba(nt, blend_type="MIX", clamp_factor=True, location=(300, 140))
    nt.links.new(blend_seam.outputs["Result"], ms_fac)
    nt.links.new(attr_edge.outputs["Color"], ms_a)
    nt.links.new(mr_res, ms_b)
    nt.links.new(ms_res, bsdf.inputs["Base Color"])

    # Smooth outer-rim horizon dissolve (ring_t 0.48 -> 0.94 => 0.0 -> 1.0 into CascadePanorama)
    rim_fade = nt.nodes.new("ShaderNodeMapRange")
    rim_fade.clamp = True
    rim_fade.interpolation_type = "SMOOTHSTEP"
    rim_fade.location = (300, -340)
    rim_fade.inputs["From Min"].default_value = 0.46
    rim_fade.inputs["From Max"].default_value = 0.94
    rim_fade.inputs["To Min"].default_value = 0.0
    rim_fade.inputs["To Max"].default_value = 1.0
    nt.links.new(attr_ring.outputs["Fac"], rim_fade.inputs["Value"])

    attach_aerial_perspective(
        nt,
        bsdf.outputs["BSDF"],
        out,
        extra_fade_socket=rim_fade.outputs["Result"],
    )
    return mat


# =============================================================================
# 4. UPGRADED ARCHITECTURAL PBR MATERIALS (PHOTO-MATCHED CRAFT)
# =============================================================================


def _is_basalt_color(rgb: tuple[float, float, float]) -> bool:
    r, g, b = rgb
    return 0.18 <= r <= 0.39 and 0.18 <= g <= 0.37 and 0.17 <= b <= 0.35 and abs(r - b) < 0.06


def _is_terracotta_color(rgb: tuple[float, float, float]) -> bool:
    r, g, b = rgb
    return r >= 0.48 and (r - g) >= 0.16 and (r - b) >= 0.24


def _is_campus_metal_roof_color(rgb: tuple[float, float, float]) -> bool:
    """Detect cool grey/slate/galvanized standing-seam metal roofs on Tier 2 & Tier 3 buildings."""
    r, g, b = rgb
    return 0.32 <= r <= 0.86 and (b - r) >= 0.02 and (g - r) >= 0.01 and abs(b - g) <= 0.06


def _is_campus_stucco_wall_color(rgb: tuple[float, float, float]) -> bool:
    """Detect warm cream/sand/off-white monastic stucco & rural clapboard walls (`mat_*`)."""
    r, g, b = rgb
    return r >= 0.68 and g >= 0.66 and b >= 0.60 and (r - b) >= 0.02 and (r - b) <= 0.18


def _is_weathered_timber_color(rgb: tuple[float, float, float]) -> bool:
    """Detect cedar / barn-red / warm timber siding on rural East Ridge & valley barns (`B18`, `V*`)."""
    r, g, b = rgb
    return 0.40 <= r <= 0.68 and 0.28 <= g <= 0.56 and 0.24 <= b <= 0.46 and (r - b) >= 0.10


def _add_mip_distance_fade(
    nt: bpy.types.NodeTree,
    d_near: float,
    d_far: float,
    *,
    location: tuple[int, int] = (-560, -420),
):
    """Return a smooth [1.0 -> 0.0] camera-distance MIP factor to kill distant procedural moiré."""
    cam = nt.nodes.new("ShaderNodeCameraData")
    cam.location = (location[0] - 200, location[1])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.interpolation_type = "SMOOTHSTEP"
    mr.location = location
    mr.inputs["From Min"].default_value = d_near
    mr.inputs["From Max"].default_value = d_far
    mr.inputs["To Min"].default_value = 1.0
    mr.inputs["To Max"].default_value = 0.0
    nt.links.new(cam.outputs["View Z Depth"], mr.inputs["Value"])
    return mr.outputs["Result"]


def _math_op(
    nt: bpy.types.NodeTree,
    op: str,
    a,
    b=None,
    *,
    clamp: bool = False,
    location: tuple[int, int] = (0, 0),
):
    """Create a `ShaderNodeMath` node wiring socket or float constants cleanly."""
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = op
    n.use_clamp = clamp
    n.location = location
    if isinstance(a, (int, float)):
        n.inputs[0].default_value = float(a)
    else:
        nt.links.new(a, n.inputs[0])
    if b is not None:
        if isinstance(b, (int, float)):
            n.inputs[1].default_value = float(b)
        else:
            nt.links.new(b, n.inputs[1])
    return n.outputs["Value"]


def _band_mask(
    nt: bpy.types.NodeTree,
    val_sock,
    lo,
    hi,
    *,
    location: tuple[int, int] = (0, 0),
):
    """Return crisp `[0, 1]` mask where `lo < val_sock < hi`."""
    x, y = location
    gt = _math_op(nt, "GREATER_THAN", val_sock, lo, location=(x, y + 40))
    lt = _math_op(nt, "LESS_THAN", val_sock, hi, location=(x, y - 40))
    return _math_op(nt, "MULTIPLY", gt, lt, clamp=True, location=(x + 150, y))


def _build_procedural_book_material(
    nt: bpy.types.NodeTree,
    base_lin: tuple[float, float, float],
) -> None:
    """Build a high-craft procedural Benedictine Library Book-Spine Cycles shader.

    Drives individual book variety directly from mesh attributes stamped during batched
    `unit_box` import (`BookUV`, `BookFaceRole`, `BookSeed`) with zero image textures:
      - 12-color monastic bookbinding palette (oxblood leather, Prussian navy, forest green,
        aged vellum, charcoal buckram, ochre, dusty slate, terracotta, saddle tan, sage,
        deep plum, ivory paperback) + multi-volume Abbey theology set grouping.
      - Rounded cylindrical spine curvature + pressed French hinge grooves & contact shadows.
      - Metallic gold/brass foil horizontal spine bands & raised leather hubs (`Metallic=0.88`).
      - Contrasting spine title panels with subtle horizontal lettering micro-striations.
      - Crisp off-white Library of Congress call-number stickers near the spine base.
      - Top page-block face (`BookFaceRole == 1`) with warm aged ivory paper-leaf striations
        flanked by exact-matching hardcover board edges.
      - Distance-attenuated MIP fade (8 m -> 26 m) for flicker-free wide interior pans.
    """
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (1280, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (760, 0)
    _set_input(bsdf, "Specular IOR Level", 0.42)
    _set_input(bsdf, "Sheen Weight", 0.18)
    _set_input(bsdf, "Sheen Roughness", 0.62)

    # --- 1. Geometry & Per-Book Attributes ---
    uv_node = nt.nodes.new("ShaderNodeUVMap")
    uv_node.uv_map = "BookUV"
    uv_node.location = (-1300, 320)
    sep_uv = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_uv.location = (-1100, 320)
    nt.links.new(uv_node.outputs["UV"], sep_uv.inputs["Vector"])
    u_sock = sep_uv.outputs["X"]  # 0..1 across spine / book thickness
    v_sock = sep_uv.outputs["Y"]  # 0..1 shelf-bottom -> book top (or back -> front on top pages)

    role_attr = nt.nodes.new("ShaderNodeAttribute")
    role_attr.attribute_name = "BookFaceRole"
    role_attr.location = (-1300, 80)
    role_val = role_attr.outputs["Fac"]
    is_spine = _math_op(nt, "LESS_THAN", role_val, 0.5, location=(-1080, 120))
    is_top = _band_mask(nt, role_val, 0.5, 1.5, location=(-1080, -20))

    seed_attr = nt.nodes.new("ShaderNodeAttribute")
    seed_attr.attribute_name = "BookSeed"
    seed_attr.location = (-1300, -260)
    sep_seed = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_seed.location = (-1100, -260)
    nt.links.new(seed_attr.outputs["Vector"], sep_seed.inputs["Vector"])
    s_col = sep_seed.outputs["X"]  # Palette color hash (shared across multi-volume sets)
    s_sty = sep_seed.outputs["Y"]  # Graphic style hash (gold bands / title block / minimalist)
    s_wr = sep_seed.outputs["Z"]   # Per-book roughness, brightness jitter & LC sticker selector

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1300, -520)

    # --- 2. 12-Color Monastic Abbey Library Bookbinding Palette ---
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-860, 440)
    cr = ramp.color_ramp
    cr.interpolation = "CONSTANT"
    palette_stops = [
        (0.000, (0.165, 0.022, 0.024, 1.0)),  # Oxblood Burgundy Leather
        (0.085, (0.022, 0.048, 0.135, 1.0)),  # Prussian Abbey Navy
        (0.170, (0.026, 0.088, 0.045, 1.0)),  # Monastic Forest Green
        (0.255, (0.540, 0.460, 0.325, 1.0)),  # Warm Aged Vellum / Parchment
        (0.340, (0.042, 0.045, 0.052, 1.0)),  # Charcoal Linen Buckram
        (0.425, (0.330, 0.185, 0.038, 1.0)),  # Burnt Ochre Cloth
        (0.510, (0.075, 0.132, 0.200, 1.0)),  # Dusty Slate Blue
        (0.595, (0.265, 0.070, 0.040, 1.0)),  # Terracotta Clay Buckram
        (0.680, (0.225, 0.120, 0.050, 1.0)),  # Saddle Tan Leather
        (0.765, (0.102, 0.152, 0.095, 1.0)),  # Muted Sage Linen
        (0.850, (0.132, 0.028, 0.066, 1.0)),  # Deep Plum / Maroon
        (0.925, (0.600, 0.550, 0.445, 1.0)),  # Ivory Cream Paperback
    ]
    cr.elements[0].position = palette_stops[0][0]
    cr.elements[0].color = palette_stops[0][1]
    cr.elements[1].position = palette_stops[-1][0]
    cr.elements[1].color = palette_stops[-1][1]
    for pos, col in palette_stops[1:-1]:
        el = cr.elements.new(pos)
        el.color = col
    nt.links.new(s_col, ramp.inputs["Fac"])

    # Gentle 5% harmony blend toward shelf base color so deep navy/burgundy/forest/parchment pop!
    _, mh_fac, mh_a, mh_b, bind_harm = _new_mix_rgba(nt, blend_type="MIX", clamp_factor=True, location=(-560, 440))
    mh_fac.default_value = 0.05
    nt.links.new(ramp.outputs["Color"], mh_a)
    mh_b.default_value = (base_lin[0], base_lin[1], base_lin[2], 1.0)

    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.location = (-360, 440)
    val_map = nt.nodes.new("ShaderNodeMapRange")
    val_map.clamp = True
    val_map.location = (-560, 260)
    val_map.inputs["To Min"].default_value = 0.84
    val_map.inputs["To Max"].default_value = 1.16
    nt.links.new(s_wr, val_map.inputs["Value"])
    nt.links.new(val_map.outputs["Result"], hsv.inputs["Value"])
    nt.links.new(bind_harm, hsv.inputs["Color"])

    # Fine cloth buckram / pebbled leather micro-weave
    n_cloth = nt.nodes.new("ShaderNodeTexNoise")
    n_cloth.location = (-860, -520)
    n_cloth.inputs["Scale"].default_value = 160.0
    n_cloth.inputs["Detail"].default_value = 6.0
    n_cloth.inputs["Roughness"].default_value = 0.72
    nt.links.new(geom.outputs["Position"], n_cloth.inputs["Vector"])

    _, mc_fac, mc_a, mc_b, bind_col = _new_mix_rgba(nt, blend_type="MULTIPLY", clamp_factor=True, location=(-160, 440))
    mc_fac.default_value = 0.14
    nt.links.new(hsv.outputs["Color"], mc_a)
    nt.links.new(n_cloth.outputs["Fac"], mc_b)

    # --- 3. Spine Profile: Rounded Curvature + Pressed French Hinge Grooves ---
    u_off = _math_op(nt, "SUBTRACT", u_sock, 0.5, location=(-860, 220))
    d_center = _math_op(nt, "ABSOLUTE", u_off, location=(-700, 220))
    # Rounded spine height `cyl = max(0, 1 - (2*d)^2)`
    d2 = _math_op(nt, "MULTIPLY", d_center, 2.0, location=(-540, 220))
    d2_sq = _math_op(nt, "MULTIPLY", d2, d2, location=(-380, 220))
    cyl_curve = _math_op(nt, "SUBTRACT", 1.0, d2_sq, clamp=True, location=(-220, 220))

    # Pressed French joint hinge indentation around `d_center in [0.385, 0.435]`
    hinge_mask = _band_mask(nt, d_center, 0.385, 0.435, location=(-540, 60))
    hinge_spine = _math_op(nt, "MULTIPLY", hinge_mask, is_spine, clamp=True, location=(-220, 60))

    # Subtle edge/hinge darkening on spine
    edge_dark = _math_op(nt, "MULTIPLY", hinge_spine, 0.28, clamp=True, location=(-40, 120))
    _, me_fac, me_a, me_b, spine_base = _new_mix_rgba(nt, blend_type="MIX", clamp_factor=True, location=(120, 380))
    nt.links.new(edge_dark, me_fac)
    nt.links.new(bind_col, me_a)
    me_b.default_value = (0.012, 0.010, 0.010, 1.0)

    # --- 4. Contrasting Spine Title Panel + Organic Broken-Line Lettering (`s_sty < 0.48`) ---
    in_title_u = _math_op(nt, "LESS_THAN", d_center, 0.37, location=(-540, -140))
    # Subtle vertical variation per style so adjacent non-set titles stagger organically
    title_jit = _math_op(nt, "MULTIPLY_ADD", s_sty, 0.08, location=(-700, -240))
    title_jit_node = title_jit.node
    title_jit_node.inputs[2].default_value = -0.04
    t_lo = _math_op(nt, "ADD", 0.65, title_jit, location=(-540, -240))
    t_hi = _math_op(nt, "ADD", 0.80, title_jit, location=(-540, -320))
    in_title_v = _band_mask(nt, v_sock, t_lo, t_hi, location=(-360, -260))
    has_title_sty = _math_op(nt, "LESS_THAN", s_sty, 0.48, location=(-360, -400))
    title_mask = _math_op(
        nt,
        "MULTIPLY",
        _math_op(nt, "MULTIPLY", in_title_u, in_title_v, location=(-180, -220)),
        _math_op(nt, "MULTIPLY", has_title_sty, is_spine, location=(-180, -340)),
        clamp=True,
        location=(-20, -260),
    )

    # Alternate dark leather title plate vs warm cream title plate + organic broken letter-strokes
    is_cream_title = _math_op(nt, "GREATER_THAN", s_sty, 0.28, location=(-360, -520))
    w_text = nt.nodes.new("ShaderNodeTexWave")
    w_text.wave_type = "BANDS"
    w_text.bands_direction = "Y"
    w_text.wave_profile = "SIN"
    w_text.location = (-540, -640)
    w_text.inputs["Scale"].default_value = 18.0
    w_text.inputs["Distortion"].default_value = 0.15
    nt.links.new(uv_node.outputs["UV"], w_text.inputs["Vector"])

    # Break horizontal stripes with organic word-gap noise so macro close-ups read as typography, not barcodes!
    n_words = nt.nodes.new("ShaderNodeTexNoise")
    n_words.noise_dimensions = "2D"
    n_words.location = (-540, -760)
    n_words.inputs["Scale"].default_value = 22.0
    n_words.inputs["Detail"].default_value = 4.0
    n_words.inputs["Roughness"].default_value = 0.65
    nt.links.new(uv_node.outputs["UV"], n_words.inputs["Vector"])
    word_mask = _math_op(nt, "GREATER_THAN", n_words.outputs["Fac"], 0.47, location=(-360, -760))

    text_line = _math_op(
        nt,
        "MULTIPLY",
        _math_op(nt, "GREATER_THAN", w_text.outputs["Fac"], 0.72, location=(-360, -640)),
        word_mask,
        clamp=True,
        location=(-240, -640),
    )
    in_text_u = _math_op(nt, "LESS_THAN", d_center, 0.26, location=(-360, -840))
    text_ink = _math_op(
        nt,
        "MULTIPLY",
        _math_op(nt, "MULTIPLY", text_line, in_text_u, clamp=True, location=(-180, -680)),
        0.58,
        clamp=True,
        location=(-100, -680),
    )

    # Dark plate w/ warm gilt lettering vs cream plate w/ charcoal lettering
    _, mtd_fac, mtd_a, mtd_b, plate_dark = _new_mix_rgba(nt, blend_type="MIX", clamp_factor=True, location=(-20, -560))
    nt.links.new(text_ink, mtd_fac)
    mtd_a.default_value = (0.022, 0.018, 0.020, 1.0)
    mtd_b.default_value = (0.64, 0.48, 0.19, 1.0)

    _, mtc_fac, mtc_a, mtc_b, plate_cream = _new_mix_rgba(nt, blend_type="MIX", clamp_factor=True, location=(-20, -720))
    nt.links.new(text_ink, mtc_fac)
    mtc_a.default_value = (0.66, 0.61, 0.50, 1.0)
    mtc_b.default_value = (0.06, 0.055, 0.055, 1.0)

    _, mtp_fac, mtp_a, mtp_b, title_plate = _new_mix_rgba(nt, blend_type="MIX", clamp_factor=True, location=(140, -620))
    nt.links.new(is_cream_title, mtp_fac)
    nt.links.new(plate_dark, mtp_a)
    nt.links.new(plate_cream, mtp_b)

    _, msp1_fac, msp1_a, msp1_b, spine_t = _new_mix_rgba(nt, blend_type="MIX", clamp_factor=True, location=(260, 320))
    nt.links.new(title_mask, msp1_fac)
    nt.links.new(spine_base, msp1_a)
    nt.links.new(title_plate, msp1_b)

    # --- 5. Metallic Gold / Brass Foil Spine Bands & Raised Leather Hubs (`s_sty < 0.44`) ---
    in_band_u = _math_op(nt, "LESS_THAN", d_center, 0.44, location=(-540, -860))
    b1 = _band_mask(nt, v_sock, 0.215, 0.230, location=(-540, -980))
    b2 = _band_mask(nt, v_sock, 0.585, 0.600, location=(-540, -1100))
    b3 = _band_mask(nt, v_sock, 0.848, 0.862, location=(-540, -1220))
    b4 = _band_mask(nt, v_sock, 0.892, 0.906, location=(-540, -1340))
    bands_v = _math_op(
        nt,
        "MAXIMUM",
        _math_op(nt, "MAXIMUM", b1, b2, location=(-240, -1040)),
        _math_op(nt, "MAXIMUM", b3, b4, location=(-240, -1280)),
        clamp=True,
        location=(-80, -1140),
    )
    has_gold_sty = _math_op(nt, "LESS_THAN", s_sty, 0.44, location=(-240, -900))
    gold_mask = _math_op(
        nt,
        "MULTIPLY",
        _math_op(nt, "MULTIPLY", bands_v, in_band_u, location=(60, -1060)),
        _math_op(nt, "MULTIPLY", has_gold_sty, is_spine, location=(60, -940)),
        clamp=True,
        location=(220, -1000),
    )

    _, msp2_fac, msp2_a, msp2_b, spine_tg = _new_mix_rgba(nt, blend_type="MIX", clamp_factor=True, location=(400, 260))
    nt.links.new(gold_mask, msp2_fac)
    nt.links.new(spine_t, msp2_a)
    msp2_b.default_value = (0.76, 0.56, 0.18, 1.0)

    # --- 6. Iconic White Library of Congress Call-Number Sticker (`s_wr < 0.78`) ---
    in_lc_u = _math_op(nt, "LESS_THAN", d_center, 0.34, location=(-360, -1480))
    lc_jit = _math_op(nt, "MULTIPLY_ADD", s_sty, 0.024, location=(-540, -1580))
    lc_jit.node.inputs[2].default_value = -0.012
    lc_lo = _math_op(nt, "ADD", 0.068, lc_jit, location=(-360, -1580))
    lc_hi = _math_op(nt, "ADD", 0.168, lc_jit, location=(-360, -1680))
    in_lc_v = _band_mask(nt, v_sock, lc_lo, lc_hi, location=(-180, -1620))
    has_lc = _math_op(nt, "LESS_THAN", s_wr, 0.78, location=(-180, -1760))
    lc_mask = _math_op(
        nt,
        "MULTIPLY",
        _math_op(nt, "MULTIPLY", in_lc_u, in_lc_v, location=(20, -1560)),
        _math_op(nt, "MULTIPLY", has_lc, is_spine, location=(20, -1700)),
        clamp=True,
        location=(180, -1620),
    )

    # Soft understated call-number type inside the white Library of Congress tag (32% ink opacity!)
    in_lc_ink = _math_op(
        nt,
        "MULTIPLY",
        _math_op(
            nt,
            "MULTIPLY",
            _math_op(nt, "LESS_THAN", d_center, 0.22, location=(20, -1840)),
            text_line,
            clamp=True,
            location=(140, -1840),
        ),
        0.32,
        clamp=True,
        location=(240, -1840),
    )
    _, mlc_fac, mlc_a, mlc_b, lc_col = _new_mix_rgba(nt, blend_type="MIX", clamp_factor=True, location=(340, -1760))
    nt.links.new(in_lc_ink, mlc_fac)
    mlc_a.default_value = (0.78, 0.76, 0.70, 1.0)
    mlc_b.default_value = (0.12, 0.12, 0.13, 1.0)

    _, msp3_fac, msp3_a, msp3_b, spine_final = _new_mix_rgba(nt, blend_type="MIX", clamp_factor=True, location=(520, 220))
    nt.links.new(lc_mask, msp3_fac)
    nt.links.new(spine_tg, msp3_a)
    nt.links.new(lc_col, msp3_b)

    # --- 7. Top Page-Block Face (`BookFaceRole == 1`): Ivory Paper Pages + Matching Cover Boards ---
    is_page_area = _math_op(nt, "LESS_THAN", d_center, 0.39, location=(-180, 620))
    page_mask = _math_op(nt, "MULTIPLY", is_top, is_page_area, clamp=True, location=(0, 620))

    w_pages = nt.nodes.new("ShaderNodeTexWave")
    w_pages.wave_type = "BANDS"
    w_pages.bands_direction = "X"
    w_pages.wave_profile = "SIN"
    w_pages.location = (-360, 760)
    w_pages.inputs["Scale"].default_value = 26.0
    w_pages.inputs["Distortion"].default_value = 0.15
    nt.links.new(uv_node.outputs["UV"], w_pages.inputs["Vector"])

    # Aged parchment vs bright newer cream paper per book
    _, mp1_fac, mp1_a, mp1_b, paper_tone = _new_mix_rgba(nt, blend_type="MIX", clamp_factor=True, location=(-120, 760))
    nt.links.new(s_wr, mp1_fac)
    mp1_a.default_value = (0.50, 0.43, 0.31, 1.0)
    mp1_b.default_value = (0.70, 0.66, 0.56, 1.0)

    _, mp2_fac, mp2_a, mp2_b, page_col = _new_mix_rgba(nt, blend_type="MULTIPLY", clamp_factor=True, location=(100, 760))
    mp2_fac.default_value = 0.22
    nt.links.new(paper_tone, mp2_a)
    nt.links.new(w_pages.outputs["Fac"], mp2_b)

    # Combine spine/cover surface with top page-block face
    _, mfin_fac, mfin_a, mfin_b, surf_col = _new_mix_rgba(nt, blend_type="MIX", clamp_factor=True, location=(520, 520))
    nt.links.new(page_mask, mfin_fac)
    nt.links.new(spine_final, mfin_a)
    nt.links.new(page_col, mfin_b)

    # Soft shelf-recess Ambient Occlusion so stepped tops & tight stacks cast rich contact shadows
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.18
    ao.location = (520, 360)
    nt.links.new(surf_col, ao.inputs["Color"])

    _, mao_fac, mao_a, mao_b, final_col = _new_mix_rgba(nt, blend_type="MULTIPLY", clamp_factor=True, location=(640, 260))
    mao_fac.default_value = 0.36
    nt.links.new(surf_col, mao_a)
    nt.links.new(ao.outputs["AO"], mao_b)
    nt.links.new(final_col, bsdf.inputs["Base Color"])

    # --- 8. Metallic & Roughness Variation (Glossy Jackets, Matte Linen, Glinting Gold Foil!) ---
    met_gold = _math_op(nt, "MULTIPLY", gold_mask, 0.88, clamp=True, location=(560, -80))
    nt.links.new(met_gold, bsdf.inputs["Metallic"])

    r_bind = nt.nodes.new("ShaderNodeMapRange")
    r_bind.clamp = True
    r_bind.location = (380, -240)
    r_bind.inputs["To Min"].default_value = 0.36  # Glossy laminated dust jacket
    r_bind.inputs["To Max"].default_value = 0.82  # Raw matte woven buckram
    nt.links.new(s_wr, r_bind.inputs["Value"])

    # Override roughness to matte paper (0.78) on call-number tags & top pages, and 0.24 on gold foil
    paper_rough_mask = _math_op(nt, "MAXIMUM", lc_mask, page_mask, clamp=True, location=(420, -380))
    r_mix1 = nt.nodes.new("ShaderNodeMix")
    r_mix1.data_type = "FLOAT"
    r_mix1.clamp_factor = True
    r_mix1.location = (540, -260)
    nt.links.new(paper_rough_mask, r_mix1.inputs[0])
    nt.links.new(r_bind.outputs["Result"], r_mix1.inputs[2])
    r_mix1.inputs[3].default_value = 0.78

    r_mix2 = nt.nodes.new("ShaderNodeMix")
    r_mix2.data_type = "FLOAT"
    r_mix2.clamp_factor = True
    r_mix2.location = (640, -260)
    nt.links.new(gold_mask, r_mix2.inputs[0])
    nt.links.new(r_mix1.outputs[0], r_mix2.inputs[2])
    r_mix2.inputs[3].default_value = 0.24
    nt.links.new(r_mix2.outputs[0], bsdf.inputs["Roughness"])

    # --- 9. Multi-Scale Bump (Rounded Spine Curvature + Hinge Groove + Gold Hubs + Cloth/Page Weave) ---
    mip_b = _add_mip_distance_fade(nt, 8.0, 26.0, location=(200, -520))

    # Rounded cylindrical spine relief (only on spine faces) minus French hinge groove + raised hubs
    spine_h = _math_op(
        nt,
        "ADD",
        _math_op(nt, "MULTIPLY", cyl_curve, 0.70, location=(200, -400)),
        _math_op(nt, "MULTIPLY", gold_mask, 0.24, location=(200, -480)),
        location=(340, -440),
    )
    spine_h2 = _math_op(
        nt,
        "SUBTRACT",
        spine_h,
        _math_op(nt, "MULTIPLY", hinge_spine, 0.35, location=(200, -560)),
        location=(440, -460),
    )
    spine_h_masked = _math_op(nt, "MULTIPLY", spine_h2, is_spine, location=(520, -460))

    # Fine cloth weave & top page striations (distance MIP-attenuated)
    micro_h = _math_op(
        nt,
        "ADD",
        _math_op(nt, "MULTIPLY", n_cloth.outputs["Fac"], 0.14, location=(340, -640)),
        _math_op(
            nt,
            "MULTIPLY",
            _math_op(nt, "MULTIPLY", w_pages.outputs["Fac"], page_mask, location=(200, -720)),
            0.22,
            location=(340, -720),
        ),
        location=(480, -680),
    )
    total_h = _math_op(nt, "ADD", spine_h_masked, micro_h, location=(580, -540))

    b_str = _math_op(nt, "MULTIPLY", mip_b, 0.28, clamp=True, location=(540, -660))
    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (660, -540)
    bump.inputs["Distance"].default_value = 0.0045
    nt.links.new(b_str, bump.inputs["Strength"])
    nt.links.new(total_h, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    attach_aerial_perspective(nt, bsdf.outputs["BSDF"], out)


def upgrade_material_for_broad_site(
    mat: bpy.types.Material,
    mat_name: str,
    spec: dict,
    base_lin: tuple[float, float, float],
) -> None:
    """Upgrade an opaque architectural material to Phase 2 high-craft PBR + aerial perspective."""
    kind = spec.get("kind", "plaster")
    if kind in ("emissive", "emissive_stack", "glass", "glass_skylight"):
        return

    nt = mat.node_tree
    if nt is None:
        return

    out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if out is None or bsdf is None:
        return

    if kind == "book":
        _build_procedural_book_material(nt, base_lin)
        return

    rgb = spec.get("color", (0.7, 0.7, 0.7))
    rough = float(spec.get("roughness", 0.72))

    # --- A. Running-Bond Buff Brick (Aalto Library + Abbey Masonry) ---
    if mat_name in ("buff_brick", "buff_brick_dark") or (kind == "brick" and not _is_terracotta_color(rgb)):
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        out.location = (860, 0)
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.location = (380, 0)
        _set_input(bsdf, "Metallic", 0.03)
        _set_input(bsdf, "Specular IOR Level", 0.44)

        geom = nt.nodes.new("ShaderNodeNewGeometry")
        geom.location = (-920, 0)
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        sep.location = (-740, 80)
        nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])

        # Project horizontal distance (X + Y) vs Z so ALL wall azimuths (incl. faceted North Fan!)
        # exhibit clean running-bond horizontal brick courses with zero UV distortion!
        u_sum = nt.nodes.new("ShaderNodeMath")
        u_sum.operation = "ADD"
        u_sum.location = (-560, 120)
        nt.links.new(sep.outputs["X"], u_sum.inputs[0])
        nt.links.new(sep.outputs["Y"], u_sum.inputs[1])

        comb = nt.nodes.new("ShaderNodeCombineXYZ")
        comb.location = (-380, 80)
        nt.links.new(u_sum.outputs["Value"], comb.inputs["X"])
        nt.links.new(sep.outputs["Z"], comb.inputs["Y"])

        brick = nt.nodes.new("ShaderNodeTexBrick")
        brick.location = (-180, 160)
        brick.offset = 0.5
        brick.offset_frequency = 2
        brick.inputs["Scale"].default_value = 1.0
        brick.inputs["Mortar Size"].default_value = 0.011
        brick.inputs["Mortar Smooth"].default_value = 0.25
        brick.inputs["Bias"].default_value = 0.0
        brick.inputs["Brick Width"].default_value = 0.245
        brick.inputs["Row Height"].default_value = 0.074
        c1 = (min(0.92, base_lin[0] * 1.08), min(0.92, base_lin[1] * 1.06), min(0.92, base_lin[2] * 1.02), 1.0)
        c2 = (base_lin[0] * 0.86, base_lin[1] * 0.84, base_lin[2] * 0.80, 1.0)
        cm = (base_lin[0] * 0.68, base_lin[1] * 0.69, base_lin[2] * 0.68, 1.0)
        brick.inputs["Color1"].default_value = c1
        brick.inputs["Color2"].default_value = c2
        brick.inputs["Mortar"].default_value = cm
        nt.links.new(comb.outputs["Vector"], brick.inputs["Vector"])

        # Macro kiln-variation weathering + AO crevice depth
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.location = (-380, -140)
        noise.inputs["Scale"].default_value = 1.4
        noise.inputs["Detail"].default_value = 6.0
        noise.inputs["Roughness"].default_value = 0.68
        nt.links.new(geom.outputs["Position"], noise.inputs["Vector"])

        # Smooth distance MIP-fade: razor-sharp brick courses < 30 m, smooth kiln-buff > 95 m (zero video moiré!)
        mip_fac = _add_mip_distance_fade(nt, 30.0, 95.0, location=(-260, -420))
        avg_brick = (base_lin[0] * 0.94, base_lin[1] * 0.92, base_lin[2] * 0.89, 1.0)
        _, mb_fac, mb_a, mb_b, mb_res = _new_mix_rgba(nt, blend_type="MIX", clamp_factor=True, location=(-20, 140))
        mb_a.default_value = avg_brick
        nt.links.new(mip_fac, mb_fac)
        nt.links.new(brick.outputs["Color"], mb_b)

        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = 0.45
        ao.location = (-180, -240)
        nt.links.new(mb_res, ao.inputs["Color"])

        _, mao_fac, mao_a, mao_b, mao_res = _new_mix_rgba(nt, blend_type="MULTIPLY", clamp_factor=True, location=(140, 120))
        mao_fac.default_value = 0.20
        nt.links.new(mb_res, mao_a)
        nt.links.new(ao.outputs["AO"], mao_b)
        nt.links.new(mao_res, bsdf.inputs["Base Color"])

        # Brick slightly smoother (0.76) than matte lime mortar (0.94)
        r_map = nt.nodes.new("ShaderNodeMapRange")
        r_map.clamp = True
        r_map.location = (80, -80)
        r_map.inputs["To Min"].default_value = max(0.72, rough - 0.10)
        r_map.inputs["To Max"].default_value = min(0.95, rough + 0.08)
        nt.links.new(brick.outputs["Fac"], r_map.inputs["Value"])
        nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])

        # Recessed mortar joints + micro clay surface bump (MIP-attenuated at aerial distances!)
        b_add = nt.nodes.new("ShaderNodeMath")
        b_add.operation = "MULTIPLY_ADD"
        b_add.location = (-20, -260)
        nt.links.new(noise.outputs["Fac"], b_add.inputs[0])
        b_add.inputs[1].default_value = 0.22
        nt.links.new(brick.outputs["Fac"], b_add.inputs[2])

        b_str = nt.nodes.new("ShaderNodeMath")
        b_str.operation = "MULTIPLY_ADD"
        b_str.location = (40, -400)
        nt.links.new(mip_fac, b_str.inputs[0])
        b_str.inputs[1].default_value = 0.18
        b_str.inputs[2].default_value = 0.02

        bump = nt.nodes.new("ShaderNodeBump")
        bump.location = (200, -240)
        bump.inputs["Distance"].default_value = 0.008
        nt.links.new(b_str.outputs["Value"], bump.inputs["Strength"])
        nt.links.new(b_add.outputs["Value"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

        attach_aerial_perspective(nt, bsdf.outputs["BSDF"], out)
        return

    # --- B. Corrugated Spanish Terracotta Tile Roofs (Abbey Church, Monastery, Aquinas, Anselm) ---
    if mat_name == "campus_terracotta" or (
        _is_terracotta_color(rgb)
        and mat_name not in ("builtup_roof", "post_knox_roof", "track_cinder")
        and kind != "book"
    ):
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        out.location = (860, 0)
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.location = (380, 0)
        _set_input(bsdf, "Metallic", 0.02)
        _set_input(bsdf, "Specular IOR Level", 0.46)

        geom = nt.nodes.new("ShaderNodeNewGeometry")
        geom.location = (-860, 0)

        # Barrel-tile sinusoidal flute relief + cross-course lap steps
        wave_flute = nt.nodes.new("ShaderNodeTexWave")
        wave_flute.wave_type = "BANDS"
        wave_flute.bands_direction = "X"
        wave_flute.wave_profile = "SIN"
        wave_flute.location = (-560, 140)
        wave_flute.inputs["Scale"].default_value = 1.65
        wave_flute.inputs["Distortion"].default_value = 0.15
        nt.links.new(geom.outputs["Position"], wave_flute.inputs["Vector"])

        noise_clay = nt.nodes.new("ShaderNodeTexNoise")
        noise_clay.location = (-560, -100)
        noise_clay.inputs["Scale"].default_value = 0.85
        noise_clay.inputs["Detail"].default_value = 6.0
        noise_clay.inputs["Roughness"].default_value = 0.65
        nt.links.new(geom.outputs["Position"], noise_clay.inputs["Vector"])

        c_lo = (base_lin[0] * 0.72, base_lin[1] * 0.70, base_lin[2] * 0.66, 1.0)
        c_hi = (min(0.92, base_lin[0] * 1.18), min(0.92, base_lin[1] * 1.14), min(0.92, base_lin[2] * 1.08), 1.0)
        _, mc_fac, mc_a, mc_b, mc_res = _new_mix_rgba(nt, blend_type="MIX", clamp_factor=True, location=(-260, 80))
        mc_a.default_value = c_lo
        mc_b.default_value = c_hi
        nt.links.new(noise_clay.outputs["Fac"], mc_fac)

        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = 0.85
        ao.location = (-120, -120)
        nt.links.new(mc_res, ao.inputs["Color"])

        _, mao_fac, mao_a, mao_b, mao_res = _new_mix_rgba(nt, blend_type="MULTIPLY", clamp_factor=True, location=(100, 100))
        mao_fac.default_value = 0.24
        nt.links.new(mc_res, mao_a)
        nt.links.new(ao.outputs["AO"], mao_b)
        nt.links.new(mao_res, bsdf.inputs["Base Color"])

        r_map = nt.nodes.new("ShaderNodeMapRange")
        r_map.clamp = True
        r_map.location = (80, -40)
        r_map.inputs["From Min"].default_value = 0.25
        r_map.inputs["From Max"].default_value = 0.75
        r_map.inputs["To Min"].default_value = 0.64
        r_map.inputs["To Max"].default_value = 0.86
        nt.links.new(noise_clay.outputs["Fac"], r_map.inputs["Value"])
        nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])

        b_sum = nt.nodes.new("ShaderNodeMath")
        b_sum.operation = "MULTIPLY_ADD"
        b_sum.location = (-100, -220)
        nt.links.new(wave_flute.outputs["Fac"], b_sum.inputs[0])
        b_sum.inputs[1].default_value = 0.75
        nt.links.new(noise_clay.outputs["Fac"], b_sum.inputs[2])

        mip_t = _add_mip_distance_fade(nt, 32.0, 105.0, location=(-260, -380))
        bt_str = nt.nodes.new("ShaderNodeMath")
        bt_str.operation = "MULTIPLY_ADD"
        bt_str.location = (-20, -360)
        nt.links.new(mip_t, bt_str.inputs[0])
        bt_str.inputs[1].default_value = 0.28
        bt_str.inputs[2].default_value = 0.02

        bump = nt.nodes.new("ShaderNodeBump")
        bump.location = (160, -220)
        bump.inputs["Distance"].default_value = 0.022
        nt.links.new(bt_str.outputs["Value"], bump.inputs["Strength"])
        nt.links.new(b_sum.outputs["Value"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

        attach_aerial_perspective(nt, bsdf.outputs["BSDF"], out)
        return

    # --- C. Standing-Seam Oxidized Copper Roofs & Flashings ---
    if kind == "copper":
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        out.location = (860, 0)
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.location = (380, 0)
        _set_input(bsdf, "Metallic", float(spec.get("metallic", 0.80)))
        _set_input(bsdf, "Specular IOR Level", 0.55)

        geom = nt.nodes.new("ShaderNodeNewGeometry")
        geom.location = (-860, 0)

        wave_seam = nt.nodes.new("ShaderNodeTexWave")
        wave_seam.wave_type = "BANDS"
        wave_seam.bands_direction = "X"
        wave_seam.wave_profile = "SAW"
        wave_seam.location = (-560, 160)
        wave_seam.inputs["Scale"].default_value = 0.65
        nt.links.new(geom.outputs["Position"], wave_seam.inputs["Vector"])

        seam_ramp = nt.nodes.new("ShaderNodeValToRGB")
        seam_ramp.location = (-340, 160)
        seam_ramp.color_ramp.elements[0].position = 0.0
        seam_ramp.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
        seam_ramp.color_ramp.elements[1].position = 0.08
        seam_ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
        nt.links.new(wave_seam.outputs["Fac"], seam_ramp.inputs["Fac"])

        noise_pat = nt.nodes.new("ShaderNodeTexNoise")
        noise_pat.location = (-560, -120)
        noise_pat.inputs["Scale"].default_value = 0.85
        noise_pat.inputs["Detail"].default_value = 8.0
        noise_pat.inputs["Roughness"].default_value = 0.65
        nt.links.new(geom.outputs["Position"], noise_pat.inputs["Vector"])

        c_base = (*base_lin, 1.0)
        c_oxid = (base_lin[0] * 0.72, min(0.85, base_lin[1] * 1.15), min(0.85, base_lin[2] * 1.18), 1.0)
        _, mp_fac, mp_a, mp_b, mp_res = _new_mix_rgba(nt, blend_type="MIX", clamp_factor=True, location=(-80, 40))
        mp_a.default_value = c_base
        mp_b.default_value = c_oxid
        nt.links.new(noise_pat.outputs["Fac"], mp_fac)
        nt.links.new(mp_res, bsdf.inputs["Base Color"])

        r_map = nt.nodes.new("ShaderNodeMapRange")
        r_map.clamp = True
        r_map.location = (80, -80)
        r_map.inputs["From Min"].default_value = 0.25
        r_map.inputs["From Max"].default_value = 0.75
        r_map.inputs["To Min"].default_value = max(0.24, rough - 0.12)
        r_map.inputs["To Max"].default_value = min(0.68, rough + 0.14)
        nt.links.new(noise_pat.outputs["Fac"], r_map.inputs["Value"])
        nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])

        mip_c = _add_mip_distance_fade(nt, 35.0, 105.0, location=(-260, -380))
        bc_str = nt.nodes.new("ShaderNodeMath")
        bc_str.operation = "MULTIPLY_ADD"
        bc_str.location = (-20, -360)
        nt.links.new(mip_c, bc_str.inputs[0])
        bc_str.inputs[1].default_value = 0.21
        bc_str.inputs[2].default_value = 0.02

        bump = nt.nodes.new("ShaderNodeBump")
        bump.location = (140, -240)
        bump.inputs["Distance"].default_value = 0.015
        nt.links.new(bc_str.outputs["Value"], bump.inputs["Strength"])
        nt.links.new(seam_ramp.outputs["Color"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

        attach_aerial_perspective(nt, bsdf.outputs["BSDF"], out)
        return

    # --- D. Oregon Coursed Volcanic Basalt Stone (Post-Knox Foundation & Walls) ---
    if kind in ("concrete", "plaster") and _is_basalt_color(rgb) and mat_name.startswith("mat_"):
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        out.location = (860, 0)
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.location = (380, 0)
        _set_input(bsdf, "Metallic", 0.02)
        _set_input(bsdf, "Specular IOR Level", 0.36)

        geom = nt.nodes.new("ShaderNodeNewGeometry")
        geom.location = (-900, 0)
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.location = (-700, 0)
        mp.inputs["Scale"].default_value = (1.6, 1.6, 3.2)
        nt.links.new(geom.outputs["Position"], mp.inputs["Vector"])

        vor = nt.nodes.new("ShaderNodeTexVoronoi")
        vor.feature = "DISTANCE_TO_EDGE"
        vor.location = (-460, 120)
        vor.inputs["Scale"].default_value = 2.4
        vor.inputs["Randomness"].default_value = 0.72
        nt.links.new(mp.outputs["Vector"], vor.inputs["Vector"])

        vor_c = nt.nodes.new("ShaderNodeTexVoronoi")
        vor_c.feature = "F1"
        vor_c.location = (-460, -140)
        vor_c.inputs["Scale"].default_value = 2.4
        vor_c.inputs["Randomness"].default_value = 0.72
        nt.links.new(mp.outputs["Vector"], vor_c.inputs["Vector"])

        mortar_r = nt.nodes.new("ShaderNodeValToRGB")
        mortar_r.location = (-220, 140)
        mortar_r.color_ramp.elements[0].position = 0.0
        mortar_r.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
        mortar_r.color_ramp.elements[1].position = 0.07
        mortar_r.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
        nt.links.new(vor.outputs["Distance"], mortar_r.inputs["Fac"])

        sep_c = nt.nodes.new("ShaderNodeSeparateColor")
        sep_c.location = (-240, -140)
        nt.links.new(vor_c.outputs["Color"], sep_c.inputs["Color"])

        _, sm_fac, sm_a, sm_b, sm_res = _new_mix_rgba(nt, blend_type="MIX", clamp_factor=True, location=(-20, -100))
        sm_a.default_value = (base_lin[0] * 0.72, base_lin[1] * 0.72, base_lin[2] * 0.74, 1.0)
        sm_b.default_value = (base_lin[0] * 1.28, base_lin[1] * 1.26, base_lin[2] * 1.24, 1.0)
        nt.links.new(sep_c.outputs["Red"], sm_fac)

        _, fc_fac, fc_a, fc_b, fc_res = _new_mix_rgba(nt, blend_type="MIX", clamp_factor=True, location=(160, 80))
        fc_a.default_value = (0.28, 0.27, 0.25, 1.0)  # lime mortar
        nt.links.new(mortar_r.outputs["Color"], fc_fac)
        nt.links.new(sm_res, fc_b)
        nt.links.new(fc_res, bsdf.inputs["Base Color"])

        _set_input(bsdf, "Roughness", 0.88)
        mip_b = _add_mip_distance_fade(nt, 30.0, 95.0, location=(-260, -340))
        bb_str = nt.nodes.new("ShaderNodeMath")
        bb_str.operation = "MULTIPLY_ADD"
        bb_str.location = (-20, -320)
        nt.links.new(mip_b, bb_str.inputs[0])
        bb_str.inputs[1].default_value = 0.28
        bb_str.inputs[2].default_value = 0.04

        bump = nt.nodes.new("ShaderNodeBump")
        bump.location = (160, -200)
        bump.inputs["Distance"].default_value = 0.018
        nt.links.new(bb_str.outputs["Value"], bump.inputs["Strength"])
        nt.links.new(mortar_r.outputs["Color"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

        attach_aerial_perspective(nt, bsdf.outputs["BSDF"], out)
        return

    # --- E. Mineral-Aggregate Built-Up Roofs & Cinder Track ---
    if mat_name in ("builtup_roof", "auditorium_roof", "post_knox_roof", "campus_gravel_roof", "track_cinder"):
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        out.location = (880, 0)
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.location = (380, 0)
        _set_input(bsdf, "Metallic", 0.01)
        _set_input(bsdf, "Specular IOR Level", 0.34)

        geom = nt.nodes.new("ShaderNodeNewGeometry")
        geom.location = (-900, 0)

        # Macro rainwater/sun-weathering variation across roof bays
        n_mac = nt.nodes.new("ShaderNodeTexNoise")
        n_mac.location = (-640, 140)
        n_mac.inputs["Scale"].default_value = 0.24
        n_mac.inputs["Detail"].default_value = 6.0
        n_mac.inputs["Roughness"].default_value = 0.68
        nt.links.new(geom.outputs["Position"], n_mac.inputs["Vector"])

        # Fine mineral-gravel crushed aggregate speckle (MIP-attenuated at high altitude)
        n_grit = nt.nodes.new("ShaderNodeTexNoise")
        n_grit.location = (-640, -140)
        n_grit.inputs["Scale"].default_value = 18.0
        n_grit.inputs["Detail"].default_value = 9.0
        n_grit.inputs["Roughness"].default_value = 0.80
        nt.links.new(geom.outputs["Position"], n_grit.inputs["Vector"])

        # Deepen warm mineral terracotta slightly so Fan/Post-Knox roofs read earthy gravel rather than pastel
        tint_scale = 0.84 if mat_name in ("builtup_roof", "post_knox_roof") else 0.92
        c_lo = (base_lin[0] * tint_scale * 0.78, base_lin[1] * tint_scale * 0.74, base_lin[2] * tint_scale * 0.70, 1.0)
        c_hi = (min(0.88, base_lin[0] * tint_scale * 1.14), min(0.88, base_lin[1] * tint_scale * 1.10), min(0.88, base_lin[2] * tint_scale * 1.04), 1.0)
        _, mm_fac, mm_a, mm_b, mm_res = _new_mix_rgba(nt, blend_type="MIX", clamp_factor=True, location=(-280, 140))
        mm_a.default_value = c_lo
        mm_b.default_value = c_hi
        nt.links.new(n_mac.outputs["Fac"], mm_fac)

        mip_r = _add_mip_distance_fade(nt, 30.0, 110.0, location=(-320, -340))
        _, mg_fac, mg_a, mg_b, mg_res = _new_mix_rgba(nt, blend_type="MULTIPLY", clamp_factor=True, location=(-60, 120))
        grit_mul = nt.nodes.new("ShaderNodeMath")
        grit_mul.operation = "MULTIPLY"
        grit_mul.location = (-160, -140)
        nt.links.new(mip_r, grit_mul.inputs[0])
        grit_mul.inputs[1].default_value = 0.24
        nt.links.new(grit_mul.outputs["Value"], mg_fac)
        nt.links.new(mm_res, mg_a)
        nt.links.new(n_grit.outputs["Fac"], mg_b)

        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = 0.85
        ao.location = (-60, -100)
        nt.links.new(mg_res, ao.inputs["Color"])

        _, mao_fac, mao_a, mao_b, mao_res = _new_mix_rgba(nt, blend_type="MULTIPLY", clamp_factor=True, location=(160, 100))
        mao_fac.default_value = 0.30
        nt.links.new(mg_res, mao_a)
        nt.links.new(ao.outputs["AO"], mao_b)
        nt.links.new(mao_res, bsdf.inputs["Base Color"])

        r_map = nt.nodes.new("ShaderNodeMapRange")
        r_map.clamp = True
        r_map.location = (140, -80)
        r_map.inputs["To Min"].default_value = 0.84
        r_map.inputs["To Max"].default_value = 0.96
        nt.links.new(n_mac.outputs["Fac"], r_map.inputs["Value"])
        nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])

        br_str = nt.nodes.new("ShaderNodeMath")
        br_str.operation = "MULTIPLY_ADD"
        br_str.location = (-20, -320)
        nt.links.new(mip_r, br_str.inputs[0])
        br_str.inputs[1].default_value = 0.24
        br_str.inputs[2].default_value = 0.03

        bump = nt.nodes.new("ShaderNodeBump")
        bump.location = (180, -260)
        bump.inputs["Distance"].default_value = 0.012
        nt.links.new(br_str.outputs["Value"], bump.inputs["Strength"])
        nt.links.new(n_grit.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

        attach_aerial_perspective(nt, bsdf.outputs["BSDF"], out)
        return

    # --- F. Scored Architectural Concrete Plaza & Walkways (`plaza_paving`) ---
    if mat_name == "plaza_paving":
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        out.location = (880, 0)
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.location = (380, 0)
        _set_input(bsdf, "Metallic", 0.01)
        _set_input(bsdf, "Specular IOR Level", 0.40)

        geom = nt.nodes.new("ShaderNodeNewGeometry")
        geom.location = (-920, 0)

        # Crisp 2.45 m x 2.45 m architectural expansion-joint grid (offset=0.0 -> square scored panels)
        grid = nt.nodes.new("ShaderNodeTexBrick")
        grid.location = (-520, 160)
        grid.offset = 0.0
        grid.inputs["Scale"].default_value = 1.0
        grid.inputs["Brick Width"].default_value = 2.45
        grid.inputs["Row Height"].default_value = 2.45
        grid.inputs["Mortar Size"].default_value = 0.014
        grid.inputs["Mortar Smooth"].default_value = 0.35
        c_p1 = (base_lin[0] * 0.98, base_lin[1] * 0.97, base_lin[2] * 0.95, 1.0)
        c_p2 = (base_lin[0] * 0.92, base_lin[1] * 0.91, base_lin[2] * 0.89, 1.0)
        c_jt = (base_lin[0] * 0.56, base_lin[1] * 0.56, base_lin[2] * 0.54, 1.0)
        grid.inputs["Color1"].default_value = c_p1
        grid.inputs["Color2"].default_value = c_p2
        grid.inputs["Mortar"].default_value = c_jt
        nt.links.new(geom.outputs["Position"], grid.inputs["Vector"])

        n_trowel = nt.nodes.new("ShaderNodeTexNoise")
        n_trowel.location = (-520, -140)
        n_trowel.inputs["Scale"].default_value = 4.2
        n_trowel.inputs["Detail"].default_value = 8.0
        n_trowel.inputs["Roughness"].default_value = 0.72
        nt.links.new(geom.outputs["Position"], n_trowel.inputs["Vector"])

        mip_p = _add_mip_distance_fade(nt, 26.0, 90.0, location=(-300, -380))
        _, mp_fac, mp_a, mp_b, mp_res = _new_mix_rgba(nt, blend_type="MIX", clamp_factor=True, location=(-180, 140))
        mp_a.default_value = (base_lin[0] * 0.95, base_lin[1] * 0.94, base_lin[2] * 0.92, 1.0)
        nt.links.new(mip_p, mp_fac)
        nt.links.new(grid.outputs["Color"], mp_b)

        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = 0.65
        ao.location = (-80, -100)
        nt.links.new(mp_res, ao.inputs["Color"])

        _, mao_fac, mao_a, mao_b, mao_res = _new_mix_rgba(nt, blend_type="MULTIPLY", clamp_factor=True, location=(140, 120))
        mao_fac.default_value = 0.24
        nt.links.new(mp_res, mao_a)
        nt.links.new(ao.outputs["AO"], mao_b)
        nt.links.new(mao_res, bsdf.inputs["Base Color"])

        r_map = nt.nodes.new("ShaderNodeMapRange")
        r_map.clamp = True
        r_map.location = (120, -80)
        r_map.inputs["To Min"].default_value = 0.72
        r_map.inputs["To Max"].default_value = 0.90
        nt.links.new(n_trowel.outputs["Fac"], r_map.inputs["Value"])
        nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])

        bp_h = nt.nodes.new("ShaderNodeMath")
        bp_h.operation = "MULTIPLY_ADD"
        bp_h.location = (-40, -280)
        nt.links.new(n_trowel.outputs["Fac"], bp_h.inputs[0])
        bp_h.inputs[1].default_value = 0.35
        nt.links.new(grid.outputs["Fac"], bp_h.inputs[2])

        bp_str = nt.nodes.new("ShaderNodeMath")
        bp_str.operation = "MULTIPLY_ADD"
        bp_str.location = (-20, -400)
        nt.links.new(mip_p, bp_str.inputs[0])
        bp_str.inputs[1].default_value = 0.14
        bp_str.inputs[2].default_value = 0.02

        bump = nt.nodes.new("ShaderNodeBump")
        bump.location = (180, -260)
        bump.inputs["Distance"].default_value = 0.008
        nt.links.new(bp_str.outputs["Value"], bump.inputs["Strength"])
        nt.links.new(bp_h.outputs["Value"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

        attach_aerial_perspective(nt, bsdf.outputs["BSDF"], out)
        return

    # --- G. Board-Formed Concrete, Plinths, Charcoal Retaining Walls & Asphalt Roads ---
    if mat_name in ("concrete", "concrete_dark", "concrete_fluted", "charcoal_concrete", "campus_plinth_concrete"):
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        out.location = (880, 0)
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.location = (380, 0)
        _set_input(bsdf, "Metallic", 0.01)
        _set_input(bsdf, "Specular IOR Level", 0.36 if mat_name != "concrete_dark" else 0.30)

        geom = nt.nodes.new("ShaderNodeNewGeometry")
        geom.location = (-920, 0)
        mp_form = nt.nodes.new("ShaderNodeMapping")
        mp_form.location = (-720, 60)
        # Isotropic weathered aggregate for Abbey Drive asphalt (`concrete_dark`); horizontal formwork for walls/plinths
        if mat_name == "concrete_dark":
            mp_form.inputs["Scale"].default_value = (1.1, 1.1, 1.1)
        else:
            mp_form.inputs["Scale"].default_value = (0.55, 0.55, 4.2)
        nt.links.new(geom.outputs["Position"], mp_form.inputs["Vector"])

        n_form = nt.nodes.new("ShaderNodeTexNoise")
        n_form.location = (-480, 80)
        n_form.inputs["Scale"].default_value = 1.6
        n_form.inputs["Detail"].default_value = 8.0
        n_form.inputs["Roughness"].default_value = 0.72
        nt.links.new(mp_form.outputs["Vector"], n_form.inputs["Vector"])

        c_lo = (base_lin[0] * 0.84, base_lin[1] * 0.84, base_lin[2] * 0.82, 1.0)
        c_hi = (min(0.90, base_lin[0] * 1.09), min(0.90, base_lin[1] * 1.09), min(0.90, base_lin[2] * 1.07), 1.0)
        _, mc_fac, mc_a, mc_b, mc_res = _new_mix_rgba(nt, blend_type="MIX", clamp_factor=True, location=(-180, 100))
        mc_a.default_value = c_lo
        mc_b.default_value = c_hi
        nt.links.new(n_form.outputs["Fac"], mc_fac)

        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = 0.70
        ao.location = (-80, -100)
        nt.links.new(mc_res, ao.inputs["Color"])

        _, mao_fac, mao_a, mao_b, mao_res = _new_mix_rgba(nt, blend_type="MULTIPLY", clamp_factor=True, location=(140, 100))
        mao_fac.default_value = 0.28
        nt.links.new(mc_res, mao_a)
        nt.links.new(ao.outputs["AO"], mao_b)
        nt.links.new(mao_res, bsdf.inputs["Base Color"])

        r_map = nt.nodes.new("ShaderNodeMapRange")
        r_map.clamp = True
        r_map.location = (120, -80)
        r_map.inputs["To Min"].default_value = max(0.74, rough - 0.08)
        r_map.inputs["To Max"].default_value = min(0.96, rough + 0.06)
        nt.links.new(n_form.outputs["Fac"], r_map.inputs["Value"])
        nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])

        mip_g = _add_mip_distance_fade(nt, 28.0, 95.0, location=(-260, -340))
        bg_str = nt.nodes.new("ShaderNodeMath")
        bg_str.operation = "MULTIPLY_ADD"
        bg_str.location = (-20, -320)
        nt.links.new(mip_g, bg_str.inputs[0])
        bg_str.inputs[1].default_value = 0.14
        bg_str.inputs[2].default_value = 0.02

        bump = nt.nodes.new("ShaderNodeBump")
        bump.location = (180, -240)
        bump.inputs["Distance"].default_value = 0.008
        nt.links.new(bg_str.outputs["Value"], bump.inputs["Strength"])
        nt.links.new(n_form.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

        attach_aerial_perspective(nt, bsdf.outputs["BSDF"], out)
        return

    # --- H. Brushed Oil-Rubbed Architectural Bronze & ASTM A36 Structural Steel (`mullion_bronze`, `railing_bronze`, `structural_steel`) ---
    if mat_name in ("mullion_bronze", "railing_bronze", "structural_steel"):
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        out.location = (880, 0)
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.location = (380, 0)
        _set_input(bsdf, "Metallic", 0.86)
        _set_input(bsdf, "Specular IOR Level", 0.55)

        geom = nt.nodes.new("ShaderNodeNewGeometry")
        geom.location = (-860, 0)
        n_brush = nt.nodes.new("ShaderNodeTexNoise")
        n_brush.location = (-560, 60)
        n_brush.inputs["Scale"].default_value = 14.0
        n_brush.inputs["Detail"].default_value = 8.0
        n_brush.inputs["Roughness"].default_value = 0.65
        nt.links.new(geom.outputs["Position"], n_brush.inputs["Vector"])

        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = 0.18
        ao.location = (-560, -180)

        # Warm rubbed bronze edge sheen vs deep oxidized oil-bronze crevices
        c_deep = (base_lin[0] * 0.65, base_lin[1] * 0.58, base_lin[2] * 0.52, 1.0)
        c_rub = (min(0.65, base_lin[0] * 1.42), min(0.55, base_lin[1] * 1.28), min(0.45, base_lin[2] * 1.05), 1.0)
        _, mb_fac, mb_a, mb_b, mb_res = _new_mix_rgba(nt, blend_type="MIX", clamp_factor=True, location=(-140, 60))
        mb_a.default_value = c_deep
        mb_b.default_value = c_rub
        nt.links.new(ao.outputs["AO"], mb_fac)
        nt.links.new(mb_res, bsdf.inputs["Base Color"])

        r_map = nt.nodes.new("ShaderNodeMapRange")
        r_map.clamp = True
        r_map.location = (120, -80)
        r_map.inputs["From Min"].default_value = 0.25
        r_map.inputs["From Max"].default_value = 0.75
        r_map.inputs["To Min"].default_value = 0.26
        r_map.inputs["To Max"].default_value = 0.44
        nt.links.new(n_brush.outputs["Fac"], r_map.inputs["Value"])
        nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.location = (160, -240)
        bump.inputs["Strength"].default_value = 0.035
        bump.inputs["Distance"].default_value = 0.002
        nt.links.new(n_brush.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

        attach_aerial_perspective(nt, bsdf.outputs["BSDF"], out)
        return

    # --- I. Directional Vertical Oregon Hemlock (`louver_wood`, `hemlock_slat`) ---
    if mat_name in ("louver_wood", "hemlock_slat"):
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        out.location = (880, 0)
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.location = (380, 0)
        _set_input(bsdf, "Metallic", 0.0)
        _set_input(bsdf, "Specular IOR Level", 0.42)
        _set_input(bsdf, "Coat Weight", 0.14)
        _set_input(bsdf, "Coat Roughness", 0.34)

        geom = nt.nodes.new("ShaderNodeNewGeometry")
        geom.location = (-900, 0)
        mp_w = nt.nodes.new("ShaderNodeMapping")
        mp_w.location = (-700, 60)
        mp_w.inputs["Scale"].default_value = (6.0, 6.0, 0.85)
        nt.links.new(geom.outputs["Position"], mp_w.inputs["Vector"])

        n_grain = nt.nodes.new("ShaderNodeTexNoise")
        n_grain.location = (-460, 80)
        n_grain.inputs["Scale"].default_value = 3.2
        n_grain.inputs["Detail"].default_value = 9.0
        n_grain.inputs["Roughness"].default_value = 0.64
        n_grain.inputs["Distortion"].default_value = 0.95
        nt.links.new(mp_w.outputs["Vector"], n_grain.inputs["Vector"])

        c_lo = (base_lin[0] * 0.74, base_lin[1] * 0.70, base_lin[2] * 0.64, 1.0)
        c_hi = (min(0.90, base_lin[0] * 1.18), min(0.90, base_lin[1] * 1.14), min(0.90, base_lin[2] * 1.06), 1.0)
        _, mw_fac, mw_a, mw_b, mw_res = _new_mix_rgba(nt, blend_type="MIX", clamp_factor=True, location=(-140, 100))
        mw_a.default_value = c_lo
        mw_b.default_value = c_hi
        nt.links.new(n_grain.outputs["Fac"], mw_fac)
        nt.links.new(mw_res, bsdf.inputs["Base Color"])

        r_map = nt.nodes.new("ShaderNodeMapRange")
        r_map.clamp = True
        r_map.location = (120, -80)
        r_map.inputs["From Min"].default_value = 0.25
        r_map.inputs["From Max"].default_value = 0.75
        r_map.inputs["To Min"].default_value = max(0.38, rough - 0.10)
        r_map.inputs["To Max"].default_value = min(0.72, rough + 0.10)
        nt.links.new(n_grain.outputs["Fac"], r_map.inputs["Value"])
        nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])

        mip_w = _add_mip_distance_fade(nt, 24.0, 85.0, location=(-260, -340))
        bw_str = nt.nodes.new("ShaderNodeMath")
        bw_str.operation = "MULTIPLY_ADD"
        bw_str.location = (-20, -320)
        nt.links.new(mip_w, bw_str.inputs[0])
        bw_str.inputs[1].default_value = 0.08
        bw_str.inputs[2].default_value = 0.01

        bump = nt.nodes.new("ShaderNodeBump")
        bump.location = (180, -240)
        bump.inputs["Distance"].default_value = 0.003
        nt.links.new(bw_str.outputs["Value"], bump.inputs["Strength"])
        nt.links.new(n_grain.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

        attach_aerial_perspective(nt, bsdf.outputs["BSDF"], out)
        return

    # --- K. Adjacent Campus Architectural Window Glazing (`campus_window_glass`) ---
    # Deep tinted architectural glass with smooth Fresnel sky reflections, recessed AO & ZERO bump noise
    # (replaces matte dark steel/plaster windows across Anselm, Aquinas, Church, Monastery, Damian, etc.)
    if mat_name == "campus_window_glass":
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        out.location = (880, 0)
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.location = (380, 0)
        _set_input(bsdf, "Metallic", 0.08)
        _set_input(bsdf, "Roughness", 0.065)
        _set_input(bsdf, "Specular IOR Level", 0.72)
        _set_input(bsdf, "Coat Weight", 0.85)
        _set_input(bsdf, "Coat Roughness", 0.04)

        geom = nt.nodes.new("ShaderNodeNewGeometry")
        geom.location = (-860, 0)
        # Subtle room-to-room depth variation (very low frequency -> zero aliasing or video flicker!)
        n_room = nt.nodes.new("ShaderNodeTexNoise")
        n_room.location = (-560, 100)
        n_room.inputs["Scale"].default_value = 0.42
        n_room.inputs["Detail"].default_value = 2.0
        n_room.inputs["Roughness"].default_value = 0.50
        nt.links.new(geom.outputs["Position"], n_room.inputs["Vector"])

        c_deep = (base_lin[0] * 0.35, base_lin[1] * 0.42, base_lin[2] * 0.52, 1.0)
        c_lit = (base_lin[0] * 0.78, base_lin[1] * 0.88, base_lin[2] * 1.05, 1.0)
        _, mw_fac, mw_a, mw_b, mw_res = _new_mix_rgba(nt, blend_type="MIX", clamp_factor=True, location=(-240, 100))
        mw_a.default_value = c_deep
        mw_b.default_value = c_lit
        nt.links.new(n_room.outputs["Fac"], mw_fac)

        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = 0.35
        ao.location = (-160, -120)
        nt.links.new(mw_res, ao.inputs["Color"])

        _, mao_fac, mao_a, mao_b, mao_res = _new_mix_rgba(nt, blend_type="MULTIPLY", clamp_factor=True, location=(120, 80))
        mao_fac.default_value = 0.42
        nt.links.new(mw_res, mao_a)
        nt.links.new(ao.outputs["AO"], mao_b)
        nt.links.new(mao_res, bsdf.inputs["Base Color"])

        attach_aerial_perspective(nt, bsdf.outputs["BSDF"], out)
        return

    # --- L. Honed Oregon Limestone Trim, Monastic Stucco & Rural Cream Walls ---
    if mat_name in ("campus_limestone", "campus_stucco") or (
        mat_name.startswith("mat_") and _is_campus_stucco_wall_color(rgb)
    ):
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        out.location = (880, 0)
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.location = (380, 0)
        _set_input(bsdf, "Metallic", 0.01)
        _set_input(bsdf, "Specular IOR Level", 0.38)

        geom = nt.nodes.new("ShaderNodeNewGeometry")
        geom.location = (-900, 0)

        # Macro soft limestone/stucco mineral patina (low frequency -> completely flicker-free!)
        n_mac = nt.nodes.new("ShaderNodeTexNoise")
        n_mac.location = (-620, 140)
        n_mac.inputs["Scale"].default_value = 0.55
        n_mac.inputs["Detail"].default_value = 5.0
        n_mac.inputs["Roughness"].default_value = 0.62
        nt.links.new(geom.outputs["Position"], n_mac.inputs["Vector"])

        # Fine mineral trowel/ashlar pore texture (strictly MIP-attenuated beyond 24 m!)
        n_fine = nt.nodes.new("ShaderNodeTexNoise")
        n_fine.location = (-620, -140)
        n_fine.inputs["Scale"].default_value = 7.5
        n_fine.inputs["Detail"].default_value = 6.0
        n_fine.inputs["Roughness"].default_value = 0.68
        nt.links.new(geom.outputs["Position"], n_fine.inputs["Vector"])

        c_lo = (base_lin[0] * 0.88, base_lin[1] * 0.87, base_lin[2] * 0.84, 1.0)
        c_hi = (min(0.90, base_lin[0] * 1.06), min(0.90, base_lin[1] * 1.05), min(0.90, base_lin[2] * 1.03), 1.0)
        _, ms_fac, ms_a, ms_b, ms_res = _new_mix_rgba(nt, blend_type="MIX", clamp_factor=True, location=(-240, 120))
        ms_a.default_value = c_lo
        ms_b.default_value = c_hi
        nt.links.new(n_mac.outputs["Fac"], ms_fac)

        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = 0.55
        ao.location = (-140, -100)
        nt.links.new(ms_res, ao.inputs["Color"])

        _, mao_fac, mao_a, mao_b, mao_res = _new_mix_rgba(nt, blend_type="MULTIPLY", clamp_factor=True, location=(120, 100))
        mao_fac.default_value = 0.26
        nt.links.new(ms_res, mao_a)
        nt.links.new(ao.outputs["AO"], mao_b)
        nt.links.new(mao_res, bsdf.inputs["Base Color"])

        r_map = nt.nodes.new("ShaderNodeMapRange")
        r_map.clamp = True
        r_map.location = (120, -80)
        r_map.inputs["From Min"].default_value = 0.25
        r_map.inputs["From Max"].default_value = 0.75
        r_map.inputs["To Min"].default_value = max(0.68, rough - 0.08)
        r_map.inputs["To Max"].default_value = min(0.94, rough + 0.08)
        nt.links.new(n_mac.outputs["Fac"], r_map.inputs["Value"])
        nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])

        mip_s = _add_mip_distance_fade(nt, 22.0, 75.0, location=(-280, -340))
        bs_str = nt.nodes.new("ShaderNodeMath")
        bs_str.operation = "MULTIPLY"
        bs_str.location = (-20, -320)
        nt.links.new(mip_s, bs_str.inputs[0])
        bs_str.inputs[1].default_value = 0.075

        bump = nt.nodes.new("ShaderNodeBump")
        bump.location = (180, -240)
        bump.inputs["Distance"].default_value = 0.005
        nt.links.new(bs_str.outputs["Value"], bump.inputs["Strength"])
        nt.links.new(n_fine.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

        attach_aerial_perspective(nt, bsdf.outputs["BSDF"], out)
        return

    # --- M. Architectural Slate & Standing-Seam Metal Campus Roofs (`campus_roof_slate`, Brewery/Barn Metal) ---
    if mat_name == "campus_roof_slate" or (mat_name.startswith("mat_") and _is_campus_metal_roof_color(rgb)):
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        out.location = (880, 0)
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.location = (380, 0)
        is_bright_galv = rgb[0] >= 0.52
        _set_input(bsdf, "Metallic", 0.62 if is_bright_galv else 0.16)
        _set_input(bsdf, "Specular IOR Level", 0.52 if is_bright_galv else 0.44)

        geom = nt.nodes.new("ShaderNodeNewGeometry")
        geom.location = (-900, 0)

        # Standing-seam rib cadence (strictly MIP-attenuated beyond 32 m so aerial roofs never shimmer!)
        wave_r = nt.nodes.new("ShaderNodeTexWave")
        wave_r.wave_type = "BANDS"
        wave_r.bands_direction = "X"
        wave_r.wave_profile = "SAW"
        wave_r.location = (-580, 160)
        wave_r.inputs["Scale"].default_value = 0.72
        nt.links.new(geom.outputs["Position"], wave_r.inputs["Vector"])

        n_weath = nt.nodes.new("ShaderNodeTexNoise")
        n_weath.location = (-580, -100)
        n_weath.inputs["Scale"].default_value = 0.40
        n_weath.inputs["Detail"].default_value = 5.0
        n_weath.inputs["Roughness"].default_value = 0.65
        nt.links.new(geom.outputs["Position"], n_weath.inputs["Vector"])

        c_lo = (base_lin[0] * 0.80, base_lin[1] * 0.81, base_lin[2] * 0.82, 1.0)
        c_hi = (min(0.88, base_lin[0] * 1.14), min(0.88, base_lin[1] * 1.14), min(0.88, base_lin[2] * 1.15), 1.0)
        _, mr_fac, mr_a, mr_b, mr_res = _new_mix_rgba(nt, blend_type="MIX", clamp_factor=True, location=(-240, 100))
        mr_a.default_value = c_lo
        mr_b.default_value = c_hi
        nt.links.new(n_weath.outputs["Fac"], mr_fac)

        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = 0.75
        ao.location = (-120, -100)
        nt.links.new(mr_res, ao.inputs["Color"])

        _, mao_fac, mao_a, mao_b, mao_res = _new_mix_rgba(nt, blend_type="MULTIPLY", clamp_factor=True, location=(120, 100))
        mao_fac.default_value = 0.25
        nt.links.new(mr_res, mao_a)
        nt.links.new(ao.outputs["AO"], mao_b)
        nt.links.new(mao_res, bsdf.inputs["Base Color"])

        r_map = nt.nodes.new("ShaderNodeMapRange")
        r_map.clamp = True
        r_map.location = (120, -80)
        r_map.inputs["From Min"].default_value = 0.25
        r_map.inputs["From Max"].default_value = 0.75
        r_map.inputs["To Min"].default_value = 0.34 if is_bright_galv else 0.56
        r_map.inputs["To Max"].default_value = 0.56 if is_bright_galv else 0.78
        nt.links.new(n_weath.outputs["Fac"], r_map.inputs["Value"])
        nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])

        mip_m = _add_mip_distance_fade(nt, 32.0, 105.0, location=(-280, -340))
        bm_str = nt.nodes.new("ShaderNodeMath")
        bm_str.operation = "MULTIPLY"
        bm_str.location = (-20, -320)
        nt.links.new(mip_m, bm_str.inputs[0])
        bm_str.inputs[1].default_value = 0.16

        bump = nt.nodes.new("ShaderNodeBump")
        bump.location = (180, -240)
        bump.inputs["Distance"].default_value = 0.012
        nt.links.new(bm_str.outputs["Value"], bump.inputs["Strength"])
        nt.links.new(wave_r.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

        attach_aerial_perspective(nt, bsdf.outputs["BSDF"], out)
        return

    # --- N. Frosted Acrylic Skylight Monitors (Post-Knox Domes & Annunciation Sawtooths) ---
    if mat_name == "campus_skylight":
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        out.location = (820, 0)
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.location = (360, 0)
        _set_input(bsdf, "Base Color", (*base_lin, 1.0))
        _set_input(bsdf, "Metallic", 0.04)
        _set_input(bsdf, "Roughness", 0.16)
        _set_input(bsdf, "Specular IOR Level", 0.62)
        _set_input(bsdf, "Coat Weight", 0.75)
        _set_input(bsdf, "Coat Roughness", 0.08)
        attach_aerial_perspective(nt, bsdf.outputs["BSDF"], out)
        return

    # --- O. Weathered Oregon Barn Timber & Farmstead Siding (`B18` & Valley Barns) ---
    if mat_name.startswith("mat_") and _is_weathered_timber_color(rgb):
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        out.location = (880, 0)
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.location = (380, 0)
        _set_input(bsdf, "Metallic", 0.0)
        _set_input(bsdf, "Specular IOR Level", 0.30)

        geom = nt.nodes.new("ShaderNodeNewGeometry")
        geom.location = (-900, 0)
        mp_b = nt.nodes.new("ShaderNodeMapping")
        mp_b.location = (-700, 60)
        mp_b.inputs["Scale"].default_value = (4.5, 4.5, 0.55)
        nt.links.new(geom.outputs["Position"], mp_b.inputs["Vector"])

        n_wood = nt.nodes.new("ShaderNodeTexNoise")
        n_wood.location = (-480, 80)
        n_wood.inputs["Scale"].default_value = 1.8
        n_wood.inputs["Detail"].default_value = 6.0
        n_wood.inputs["Roughness"].default_value = 0.68
        nt.links.new(mp_b.outputs["Vector"], n_wood.inputs["Vector"])

        c_lo = (base_lin[0] * 0.78, base_lin[1] * 0.76, base_lin[2] * 0.74, 1.0)
        c_hi = (min(0.86, base_lin[0] * 1.16), min(0.86, base_lin[1] * 1.14), min(0.86, base_lin[2] * 1.10), 1.0)
        _, mt_fac, mt_a, mt_b, mt_res = _new_mix_rgba(nt, blend_type="MIX", clamp_factor=True, location=(-180, 100))
        mt_a.default_value = c_lo
        mt_b.default_value = c_hi
        nt.links.new(n_wood.outputs["Fac"], mt_fac)
        nt.links.new(mt_res, bsdf.inputs["Base Color"])
        _set_input(bsdf, "Roughness", 0.86)

        mip_o = _add_mip_distance_fade(nt, 30.0, 95.0, location=(-260, -340))
        bo_str = nt.nodes.new("ShaderNodeMath")
        bo_str.operation = "MULTIPLY"
        bo_str.location = (-20, -320)
        nt.links.new(mip_o, bo_str.inputs[0])
        bo_str.inputs[1].default_value = 0.14

        bump = nt.nodes.new("ShaderNodeBump")
        bump.location = (180, -240)
        bump.inputs["Distance"].default_value = 0.008
        nt.links.new(bo_str.outputs["Value"], bump.inputs["Strength"])
        nt.links.new(n_wood.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

        attach_aerial_perspective(nt, bsdf.outputs["BSDF"], out)
        return

    # --- J. All Other Opaque Materials: MIP-attenuate any Bump + Wrap with Aerial Perspective ---
    if nt.nodes.get("AerialPerspective") is not None:
        return
    # Guarantee NO un-MIP'd procedural bump survives on any distant exterior mesh
    bump_nodes = [n for n in nt.nodes if n.type == "BUMP" and not n.inputs["Strength"].is_linked]
    if bump_nodes:
        mip_j = _add_mip_distance_fade(nt, 26.0, 90.0, location=(-260, -380))
        for b_idx, bn in enumerate(bump_nodes):
            orig_str = float(bn.inputs["Strength"].default_value)
            if orig_str > 0.0:
                m_mul = nt.nodes.new("ShaderNodeMath")
                m_mul.operation = "MULTIPLY"
                m_mul.location = (bn.location.x - 160, bn.location.y - 120 - b_idx * 80)
                nt.links.new(mip_j, m_mul.inputs[0])
                m_mul.inputs[1].default_value = orig_str
                nt.links.new(m_mul.outputs["Value"], bn.inputs["Strength"])

    surf_in = out.inputs["Surface"]
    if not surf_in.is_linked:
        return
    src_sock = surf_in.links[0].from_socket
    nt.links.remove(surf_in.links[0])
    attach_aerial_perspective(nt, src_sock, out)


def wrap_tree_materials_with_aerial_perspective(tree_mats: dict[str, bpy.types.Material]) -> None:
    """Apply `MountAngel_AerialPerspective` to tree bark & foliage (strictly BEFORE alpha cutout!)."""
    # 1. Bark & opaque foliage & maquette: wrap final output
    for key in ("tree_0_bark", "tree_1_foliage", "tree_3_maquette"):
        mat = tree_mats.get(key)
        if mat is None or mat.node_tree is None:
            continue
        nt = mat.node_tree
        if nt.nodes.get("AerialPerspective") is not None:
            continue
        out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
        if out is None or not out.inputs["Surface"].is_linked:
            continue
        src = out.inputs["Surface"].links[0].from_socket
        nt.links.remove(out.inputs["Surface"].links[0])
        attach_aerial_perspective(nt, src, out)

    # 2. Alpha-cutout foliage cards: insert AerialPerspective on the OPAQUE leaf branch BEFORE n_cut
    #    so transparent cutout pixels around sprigs remain 100% transparent!
    m_card = tree_mats.get("tree_2_card")
    if m_card is None or m_card.node_tree is None:
        return
    nt = m_card.node_tree
    if nt.nodes.get("AerialPerspective") is not None:
        return
    out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if out is None or not out.inputs["Surface"].is_linked:
        return
    n_cut = out.inputs["Surface"].links[0].from_node
    if n_cut.type != "MIX_SHADER" or not n_cut.inputs[2].is_linked:
        return
    opaque_leaf_sock = n_cut.inputs[2].links[0].from_socket
    nt.links.remove(n_cut.inputs[2].links[0])

    ng = get_or_create_aerial_perspective_group()
    grp = nt.nodes.new("ShaderNodeGroup")
    grp.node_tree = ng
    grp.name = "AerialPerspective"
    grp.location = (n_cut.location.x - 160, n_cut.location.y - 120)
    nt.links.new(opaque_leaf_sock, grp.inputs["Surface"])
    nt.links.new(grp.outputs["Shader"], n_cut.inputs[2])
