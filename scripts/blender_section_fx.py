#!/usr/bin/env python3
"""Blender 5.2 Cycles Sealed-Envelope Architectural Section & 3D True-North Sun Dome FX.

Ports Mount Angel's real-time WebGL2 section cuts (`sectionMode`, `sectionD`, `sectionFlip`,
`sunCaster`) and 45.06-deg N 3D True-North Heliodon (`heliodon`, `treeMode`) into Cycles 5.2:

  1. Sealed-Envelope Architectural Section (`MA_SectionClip` / `MA_TerrainSectionClip`):
     - Clips geometry where `dot(Position, n) > d` ONLY for `Is Camera Ray` when
       `sunCaster == "envelope"`, leaving Shadow/Diffuse/Glossy rays 100% sealed so sunlight
       enters strictly through Aalto's real 52.4-deg North Daylight Scoop, 14 conical roof
       lanterns, and perimeter windows (zero fake light leaks through the cut plane!).
     - Shades watertight cut wall/slab cavities (`Backfacing == 1`) in crisp architectural
       terracotta poché (`#8f2414`) and cut hillside earth in diagonal 45-deg drafted earth hatch.
     - Automatically hides camera visibility of cut-side area/point lights (`dot(loc, n) > d`)
       so no disembodied lamp squares float outside the cut plane.
  2. Shadow-Free 3D True-North Sun Dome / Heliodon (`Heliodon_Static` & `Heliodon_Dynamic`):
     - Exact mathematical port of `rebuildHeliodonGeometry()` from `docsrc/_extra/library-3d.js`
       (`HC = (-2.0, 3.0, 0.06)`, `HR = 50.0 m`, `LAT = 45.0579 N`, `REF_NORTH = +26.81 CW`).
     - Emissive tubular 3D curves with `visible_shadow = False`, `visible_diffuse = False`,
       `visible_glossy = False` so the celestial diagram never casts artificial shadows on the roof.
     - Dynamic per-frame active date arc, 3-ring glowing Sun Orb, ground azimuth line, altitude
       plumb line, and golden incidence beam aimed into the Reading Well.
  3. Clean Tree Visibility (`treeMode = "solid" | "off"`):
     - Toggles all `9_Campus_Trees` objects cleanly without rebuilding the scene.
"""

from __future__ import annotations

import math
from pathlib import Path

import bpy

LAT_DEG = 45.0579
SIN_LAT = math.sin(math.radians(LAT_DEG))
COS_LAT = math.cos(math.radians(LAT_DEG))
REF_NORTH_CW_DEG = 26.81
REF_NORTH_CW_RAD = math.radians(REF_NORTH_CW_DEG)
SIN_REF_N = math.sin(REF_NORTH_CW_RAD)
COS_REF_N = math.cos(REF_NORTH_CW_RAD)

HC = (-2.0, 3.0, 0.06)
HR = 50.0
WELL_FOCUS = (0.45, 2.2, 0.4)

REPO_ROOT = Path(__file__).resolve().parent.parent
SEC_OVERLAY_SPECS = {
    "scoop_18a18": {
        "path": REPO_ROOT / "docs" / "overlays" / "section_match_scoop_18a18.png",
        "r_min_ft": 20.05,
        "r_max_ft": 44.05,
        "z_min_ft": 9.70,
        "z_max_ft": 21.70,
    },
}

SECTION_BUILDING_LAYERS = {
    "2_Level_1_Base",
    "3_Level_2_Middle",
    "4_Level_3_Reading_Room",
    "5_Structural_Frame",
    "5b_Structural_Steel_Frame",
    "5c_Concrete_Formwork",
    "6_Envelope_And_South_Wing",
    "7_Roof_And_Daylight_Scoop",
    "Doors_Animated",
    "Struct_Concrete_Only",
    "Struct_Steel_Only",
}
SECTION_TERRAIN_LAYERS = {
    "1_Abbey_Hillside_Site",
    "1_Site_And_Campus",
    "8_PreConstruction_Hill",
    "1_Broad_Site_Terrain",
    "1a_Library_Sitework",
    "1b_Campus_Roads_Walks",
    "1c_Campus_Buildings_LOD25",
}


def motion_uses_section_or_heliodon(cfg: dict) -> bool:
    """Return True if a motion.json drives sectionMode / secMode / heliodon / treeMode / secOverlayId."""
    keys = {"sectionMode", "sectionD", "secMode", "secD", "secRadialDeg", "pocheTone", "secOverlayId", "heliodon", "treeMode"}
    if any(k in cfg for k in keys):
        return True
    for kf in cfg.get("keyframes", []):
        if any(k in kf for k in keys):
            return True
    return False


def solar_vector_at(doy: float, solar_hour: float) -> tuple[float, float, float, float]:
    """Exact port of `solarVectorAt(doy, solarHour)` returning `(sx, sy, sz, alt_deg)`."""
    decl = math.radians(23.44) * math.sin((2.0 * math.pi * (doy - 81.0)) / 365.0)
    ha = math.radians((solar_hour - 12.0) * 15.0)
    sin_d, cos_d = math.sin(decl), math.cos(decl)
    sin_h, cos_h = math.sin(ha), math.cos(ha)
    e_true = -cos_d * sin_h
    n_true = COS_LAT * sin_d - SIN_LAT * cos_d * cos_h
    sz = SIN_LAT * sin_d + COS_LAT * cos_d * cos_h
    sx = e_true * COS_REF_N - n_true * SIN_REF_N
    sy = e_true * SIN_REF_N + n_true * COS_REF_N
    alt_deg = math.degrees(math.asin(max(-1.0, min(1.0, sz))))
    return sx, sy, sz, alt_deg


# =============================================================================
# 1. CYCLES SEALED-ENVELOPE ARCHITECTURAL SECTION SHADER NODE GROUPS
# =============================================================================


def _create_section_clip_group(name: str, *, mode_kind: str) -> tuple[bpy.types.NodeTree, dict]:
    """Create shared Cycles section clip node group (`building`, `glass`, or `terrain`)."""
    ng = bpy.data.node_groups.get(name)
    if ng is not None:
        bpy.data.node_groups.remove(ng)

    ng = bpy.data.node_groups.new(name, "ShaderNodeTree")
    ng.interface.new_socket(name="Shader", in_out="INPUT", socket_type="NodeSocketShader")
    sock_cut_col = ng.interface.new_socket(name="CutColor", in_out="INPUT", socket_type="NodeSocketColor")
    sock_cut_col.default_value = (0.58, 0.54, 0.48, 1.0)
    ng.interface.new_socket(name="Shader", in_out="OUTPUT", socket_type="NodeSocketShader")

    nodes = ng.nodes
    links = ng.links
    n_in = nodes.new("NodeGroupInput")
    n_out = nodes.new("NodeGroupOutput")
    n_geom = nodes.new("ShaderNodeNewGeometry")
    n_lp = nodes.new("ShaderNodeLightPath")

    # Driven section plane uniforms: clip where dot(Position, (NX, NY, NZ)) > SEC_D
    val_on = nodes.new("ShaderNodeValue")
    val_on.name = "SEC_ON"
    val_on.outputs[0].default_value = 0.0

    val_nx = nodes.new("ShaderNodeValue")
    val_nx.name = "SEC_NX"
    val_nx.outputs[0].default_value = 1.0

    val_ny = nodes.new("ShaderNodeValue")
    val_ny.name = "SEC_NY"
    val_ny.outputs[0].default_value = 0.0

    val_nz = nodes.new("ShaderNodeValue")
    val_nz.name = "SEC_NZ"
    val_nz.outputs[0].default_value = 0.0

    val_d = nodes.new("ShaderNodeValue")
    val_d.name = "SEC_D"
    val_d.outputs[0].default_value = 1000.0

    val_env = nodes.new("ShaderNodeValue")
    val_env.name = "SEC_ENVELOPE"
    val_env.outputs[0].default_value = 1.0  # 1.0 = camera rays only (sealed shadows), 0.0 = cutaway

    n_comb_n = nodes.new("ShaderNodeCombineXYZ")
    links.new(val_nx.outputs[0], n_comb_n.inputs["X"])
    links.new(val_ny.outputs[0], n_comb_n.inputs["Y"])
    links.new(val_nz.outputs[0], n_comb_n.inputs["Z"])

    n_dot = nodes.new("ShaderNodeVectorMath")
    n_dot.operation = "DOT_PRODUCT"
    links.new(n_geom.outputs["Position"], n_dot.inputs[0])
    links.new(n_comb_n.outputs["Vector"], n_dot.inputs[1])

    # signed_dist = dot(pos, n) - d
    n_sdist = nodes.new("ShaderNodeMath")
    n_sdist.operation = "SUBTRACT"
    links.new(n_dot.outputs["Value"], n_sdist.inputs[0])
    links.new(val_d.outputs[0], n_sdist.inputs[1])

    # Raw clip mask = (signed_dist > 0) * SEC_ON
    n_gt = nodes.new("ShaderNodeMath")
    n_gt.operation = "GREATER_THAN"
    links.new(n_sdist.outputs[0], n_gt.inputs[0])
    n_gt.inputs[1].default_value = 0.0

    n_raw_clip = nodes.new("ShaderNodeMath")
    n_raw_clip.operation = "MULTIPLY"
    links.new(n_gt.outputs[0], n_raw_clip.inputs[0])
    links.new(val_on.outputs[0], n_raw_clip.inputs[1])

    # Envelope ray gate: ray_ok = mix(1.0, Is_Camera_Ray, SEC_ENVELOPE)
    # In Blender Math: ray_ok = (1 - env) + env * Is_Camera_Ray
    n_inv_env = nodes.new("ShaderNodeMath")
    n_inv_env.operation = "SUBTRACT"
    n_inv_env.inputs[0].default_value = 1.0
    links.new(val_env.outputs[0], n_inv_env.inputs[1])

    n_env_cam = nodes.new("ShaderNodeMath")
    n_env_cam.operation = "MULTIPLY"
    links.new(val_env.outputs[0], n_env_cam.inputs[0])
    links.new(n_lp.outputs["Is Camera Ray"], n_env_cam.inputs[1])

    n_ray_ok = nodes.new("ShaderNodeMath")
    n_ray_ok.operation = "ADD"
    links.new(n_inv_env.outputs[0], n_ray_ok.inputs[0])
    links.new(n_env_cam.outputs[0], n_ray_ok.inputs[1])

    n_clip_fac = nodes.new("ShaderNodeMath")
    n_clip_fac.operation = "MULTIPLY"
    links.new(n_raw_clip.outputs[0], n_clip_fac.inputs[0])
    links.new(n_ray_ok.outputs[0], n_clip_fac.inputs[1])

    # Base visible shader (optionally upgraded with poché backface + crisp cut-rim for camera rays)
    vis_shader_out = n_in.outputs["Shader"]
    val_poche_mat = None

    if mode_kind in ("building", "terrain"):
        # Backfacing interior of cut solids -> terracotta poché (building) or hatched earth (terrain)
        # Only on Camera rays so sealed interior diffuse bounce stays authentic!
        n_bf_on = nodes.new("ShaderNodeMath")
        n_bf_on.operation = "MULTIPLY"
        links.new(n_geom.outputs["Backfacing"], n_bf_on.inputs[0])
        links.new(val_on.outputs[0], n_bf_on.inputs[1])

        # Also catch crisp 4.5 cm cut-plane rim (-0.045 < signed_dist <= 0) on building cuts
        n_bf_cam = nodes.new("ShaderNodeMath")
        n_bf_cam.operation = "MULTIPLY"
        links.new(n_bf_on.outputs[0], n_bf_cam.inputs[0])
        links.new(n_lp.outputs["Is Camera Ray"], n_bf_cam.inputs[1])

        if mode_kind == "building":
            # Terracotta architectural poché matching Sheet 13 WebGL2 stencil red (#9e2b1c),
            # or real material-colored poché (`CutColor`) when `POCHE_MAT == 1.0`.
            val_poche_mat = nodes.new("ShaderNodeValue")
            val_poche_mat.name = "POCHE_MAT"
            val_poche_mat.outputs[0].default_value = 0.0

            n_poche_bsdf = nodes.new("ShaderNodeBsdfPrincipled")
            n_poche_bsdf.inputs["Base Color"].default_value = (0.36, 0.045, 0.025, 1.0)
            n_poche_bsdf.inputs["Roughness"].default_value = 0.88
            n_poche_bsdf.inputs["Emission Color"].default_value = (0.48, 0.065, 0.035, 1.0)
            n_poche_bsdf.inputs["Emission Strength"].default_value = 0.55

            n_mat_poche_bsdf = nodes.new("ShaderNodeBsdfPrincipled")
            n_mat_poche_bsdf.inputs["Roughness"].default_value = 0.88
            n_mat_poche_bsdf.inputs["Emission Strength"].default_value = 0.72
            links.new(n_in.outputs["CutColor"], n_mat_poche_bsdf.inputs["Base Color"])
            links.new(n_in.outputs["CutColor"], n_mat_poche_bsdf.inputs["Emission Color"])

            n_choose_poche = nodes.new("ShaderNodeMixShader")
            links.new(val_poche_mat.outputs[0], n_choose_poche.inputs["Fac"])
            links.new(n_poche_bsdf.outputs["BSDF"], n_choose_poche.inputs[1])
            links.new(n_mat_poche_bsdf.outputs["BSDF"], n_choose_poche.inputs[2])

            # Crisp rim band: (-0.055 < signed_dist <= 0.0) * SEC_ON * Is_Camera_Ray
            n_rim_hi = nodes.new("ShaderNodeMath")
            n_rim_hi.operation = "LESS_THAN"
            links.new(n_sdist.outputs[0], n_rim_hi.inputs[0])
            n_rim_hi.inputs[1].default_value = 0.0

            n_rim_lo = nodes.new("ShaderNodeMath")
            n_rim_lo.operation = "GREATER_THAN"
            links.new(n_sdist.outputs[0], n_rim_lo.inputs[0])
            n_rim_lo.inputs[1].default_value = -0.055

            n_rim_b = nodes.new("ShaderNodeMath")
            n_rim_b.operation = "MULTIPLY"
            links.new(n_rim_hi.outputs[0], n_rim_b.inputs[0])
            links.new(n_rim_lo.outputs[0], n_rim_b.inputs[1])

            n_rim_on = nodes.new("ShaderNodeMath")
            n_rim_on.operation = "MULTIPLY"
            links.new(n_rim_b.outputs[0], n_rim_on.inputs[0])
            links.new(val_on.outputs[0], n_rim_on.inputs[1])

            n_rim_cam = nodes.new("ShaderNodeMath")
            n_rim_cam.operation = "MULTIPLY"
            links.new(n_rim_on.outputs[0], n_rim_cam.inputs[0])
            links.new(n_lp.outputs["Is Camera Ray"], n_rim_cam.inputs[1])

            n_poche_fac = nodes.new("ShaderNodeMath")
            n_poche_fac.operation = "MAXIMUM"
            links.new(n_bf_cam.outputs[0], n_poche_fac.inputs[0])
            links.new(n_rim_cam.outputs[0], n_poche_fac.inputs[1])

            n_mix_poche = nodes.new("ShaderNodeMixShader")
            links.new(n_poche_fac.outputs[0], n_mix_poche.inputs["Fac"])
            links.new(vis_shader_out, n_mix_poche.inputs[1])
            links.new(n_choose_poche.outputs["Shader"], n_mix_poche.inputs[2])
            vis_shader_out = n_mix_poche.outputs["Shader"]
        else:
            # Drafted 45-degree diagonal hatched dark earth for cut hillside backfaces
            n_wave = nodes.new("ShaderNodeTexWave")
            n_wave.wave_type = "BANDS"
            n_wave.bands_direction = "DIAGONAL"
            n_wave.wave_profile = "SAW"
            n_wave.inputs["Scale"].default_value = 0.55
            n_wave.inputs["Distortion"].default_value = 0.0
            links.new(n_geom.outputs["Position"], n_wave.inputs["Vector"])

            n_earth_col = nodes.new("ShaderNodeMix")
            n_earth_col.data_type = "RGBA"
            links.new(n_wave.outputs["Fac"], n_earth_col.inputs["Factor"])
            n_earth_col.inputs[6].default_value = (0.045, 0.036, 0.028, 1.0)
            n_earth_col.inputs[7].default_value = (0.095, 0.078, 0.060, 1.0)

            n_earth_bsdf = nodes.new("ShaderNodeBsdfPrincipled")
            n_earth_bsdf.inputs["Roughness"].default_value = 0.92
            n_earth_bsdf.inputs["Emission Strength"].default_value = 0.35
            links.new(n_earth_col.outputs[2], n_earth_bsdf.inputs["Base Color"])
            links.new(n_earth_col.outputs[2], n_earth_bsdf.inputs["Emission Color"])

            n_mix_earth = nodes.new("ShaderNodeMixShader")
            links.new(n_bf_cam.outputs[0], n_mix_earth.inputs["Fac"])
            links.new(vis_shader_out, n_mix_earth.inputs[1])
            links.new(n_earth_bsdf.outputs["BSDF"], n_mix_earth.inputs[2])
            vis_shader_out = n_mix_earth.outputs["Shader"]

    n_trans = nodes.new("ShaderNodeBsdfTransparent")
    n_mix_clip = nodes.new("ShaderNodeMixShader")
    links.new(n_clip_fac.outputs[0], n_mix_clip.inputs["Fac"])
    links.new(vis_shader_out, n_mix_clip.inputs[1])
    links.new(n_trans.outputs["BSDF"], n_mix_clip.inputs[2])
    links.new(n_mix_clip.outputs["Shader"], n_out.inputs["Shader"])

    controls = {
        "on": val_on,
        "nx": val_nx,
        "ny": val_ny,
        "nz": val_nz,
        "d": val_d,
        "env": val_env,
    }
    if val_poche_mat is not None:
        controls["poche_mat"] = val_poche_mat
    return ng, controls


def _extract_mat_cut_color(mat: bpy.types.Material) -> tuple[float, float, float, float]:
    """Infer representative linear RGBA section cut color from a Cycles material."""
    nt = mat.node_tree
    if nt is not None:
        for n in nt.nodes:
            if n.type == "BSDF_PRINCIPLED":
                bc = n.inputs.get("Base Color")
                if bc is not None and not bc.is_linked:
                    c = tuple(bc.default_value)
                    return (float(c[0]), float(c[1]), float(c[2]), 1.0)
                if bc is not None and bc.is_linked:
                    src_node = bc.links[0].from_node
                    for sock in src_node.inputs:
                        if sock.type == "RGBA" and not sock.is_linked:
                            c = tuple(sock.default_value)
                            return (float(c[0]), float(c[1]), float(c[2]), 1.0)
    mlow = mat.name.lower()
    if "copper" in mlow:
        return (0.34, 0.16, 0.10, 1.0)
    if "brick" in mlow:
        return (0.44, 0.23, 0.14, 1.0)
    if "steel" in mlow or "mullion" in mlow or "dark" in mlow:
        return (0.16, 0.19, 0.22, 1.0)
    if "wood" in mlow or "birch" in mlow or "cedar" in mlow or "timber" in mlow:
        return (0.42, 0.24, 0.11, 1.0)
    if "plaster" in mlow:
        return (0.76, 0.72, 0.65, 1.0)
    return (0.56, 0.54, 0.50, 1.0)


def _wrap_obj_with_section_group(
    obj: bpy.types.Object,
    ng: bpy.types.NodeTree,
    ng_glass: bpy.types.NodeTree,
    tag: str,
    cache: dict[tuple[str, str], bpy.types.Material],
    seen_meshes: set[int],
) -> bool:
    if obj.type != "MESH" or obj.data is None or not obj.data.materials:
        return False
    mesh_id = id(obj.data)
    if mesh_id in seen_meshes:
        return False
    seen_meshes.add(mesh_id)
    for idx in range(len(obj.data.materials)):
        mat = obj.data.materials[idx]
        if mat is None or not mat.use_nodes:
            continue
        if "__sec_" in mat.name:
            continue
        is_glass = "glass" in mat.name.lower() or "window" in mat.name.lower() or "skylight" in mat.name.lower()
        target_ng = ng_glass if is_glass else ng
        sub_tag = f"{tag}_glass" if is_glass else tag
        key = (mat.name, sub_tag)
        if key not in cache:
            cmat = mat.copy()
            cmat.name = f"{mat.name}__{sub_tag}"
            nt = cmat.node_tree
            out_node = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
            if out_node is not None and out_node.inputs["Surface"].is_linked:
                src_sock = out_node.inputs["Surface"].links[0].from_socket
                grp = nt.nodes.new("ShaderNodeGroup")
                grp.node_tree = target_ng
                if "CutColor" in grp.inputs:
                    grp.inputs["CutColor"].default_value = _extract_mat_cut_color(mat)
                nt.links.new(src_sock, grp.inputs["Shader"])
                nt.links.new(grp.outputs["Shader"], out_node.inputs["Surface"])
            cache[key] = cmat
        obj.data.materials[idx] = cache[key]
    return True


# =============================================================================
# 2. SHADOW-FREE 3D TRUE-NORTH SUN DOME / HELIODON (BLENDER CURVES)
# =============================================================================


def _make_emissive_mat(name: str, rgba: tuple[float, float, float, float], strength: float) -> bpy.types.Material:
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    n_em = nt.nodes.new("ShaderNodeEmission")
    n_em.inputs["Color"].default_value = (rgba[0], rgba[1], rgba[2], 1.0)
    n_em.inputs["Strength"].default_value = strength
    n_tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    n_mix = nt.nodes.new("ShaderNodeMixShader")
    n_mix.inputs["Fac"].default_value = max(0.0, min(1.0, rgba[3]))
    n_out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(n_tr.outputs["BSDF"], n_mix.inputs[1])
    nt.links.new(n_em.outputs["Emission"], n_mix.inputs[2])
    nt.links.new(n_mix.outputs["Shader"], n_out.inputs["Surface"])
    return mat


def _build_curve_obj(
    name: str,
    polylines: list[list[tuple[float, float, float]]],
    bevel_depth: float,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
) -> bpy.types.Object:
    cdata = bpy.data.curves.new(name, type="CURVE")
    cdata.dimensions = "3D"
    cdata.bevel_depth = bevel_depth
    cdata.bevel_resolution = 2
    cdata.resolution_u = 1
    for pts in polylines:
        if len(pts) < 2:
            continue
        sp = cdata.splines.new("POLY")
        sp.points.add(len(pts) - 1)
        for i, (x, y, z) in enumerate(pts):
            sp.points[i].co = (x, y, z, 1.0)
    obj = bpy.data.objects.new(name, cdata)
    obj.data.materials.append(mat)
    # Shadow-free & bounce-free: pure architectural diagram visible to camera only!
    obj.visible_shadow = False
    obj.visible_diffuse = False
    obj.visible_glossy = False
    obj.visible_transmission = False
    obj.visible_volume_scatter = False
    col.objects.link(obj)
    return obj


def _update_curve_polylines(obj: bpy.types.Object, polylines: list[list[tuple[float, float, float]]]) -> None:
    cdata: bpy.types.Curve = obj.data
    cdata.splines.clear()
    for pts in polylines:
        if len(pts) < 2:
            continue
        sp = cdata.splines.new("POLY")
        sp.points.add(len(pts) - 1)
        for i, (x, y, z) in enumerate(pts):
            sp.points[i].co = (x, y, z, 1.0)


def _sun_arc_polyline(doy: float) -> list[tuple[float, float, float]]:
    pts: list[tuple[float, float, float]] = []
    h = 4.0
    while h <= 20.51:
        sx, sy, sz, _ = solar_vector_at(doy, h)
        if sz >= 0.0:
            pts.append((HC[0] + HR * sx, HC[1] + HR * sy, HC[2] + HR * sz))
        h += 0.1
    return pts


def _glyph_polylines(
    cx: float,
    cy: float,
    strokes: list[tuple[float, float, float, float]],
    cos_r: float = COS_REF_N,
    sin_r: float = SIN_REF_N,
    scale: float = 1.65,
) -> list[list[tuple[float, float, float]]]:
    z = HC[2] + 0.08
    out: list[list[tuple[float, float, float]]] = []
    for x0, y0, x1, y1 in strokes:
        ax = cx + (x0 * cos_r - y0 * sin_r) * scale
        ay = cy + (x0 * sin_r + y0 * cos_r) * scale
        bx = cx + (x1 * cos_r - y1 * sin_r) * scale
        by = cy + (x1 * sin_r + y1 * cos_r) * scale
        out.append([(ax, ay, z), (bx, by, z)])
    return out


def _setup_heliodon_objects(scene: bpy.types.Scene) -> dict:
    """Build static 3D True-North Sun Dome curves + reusable dynamic Sun Orb & rays."""
    hcol = bpy.data.collections.new("Heliodon_SunDome")
    scene.collection.children.link(hcol)

    # Emissive materials calibrated cleanly for exterior midday/winter exposure (-0.9..-1.2 EV)
    m_ring = _make_emissive_mat("Helio_Ring", (0.98, 0.78, 0.28, 0.88), 3.4)
    m_tn = _make_emissive_mat("Helio_TrueNorth", (0.10, 0.78, 1.00, 0.96), 4.8)
    m_pn = _make_emissive_mat("Helio_PlanNorth", (0.76, 0.86, 0.98, 0.84), 3.2)
    m_sum = _make_emissive_mat("Helio_Summer", (1.00, 0.36, 0.04, 0.94), 4.6)
    m_eq = _make_emissive_mat("Helio_Equinox", (0.98, 0.78, 0.14, 0.90), 4.0)
    m_win = _make_emissive_mat("Helio_Winter", (0.08, 0.68, 1.00, 0.96), 4.8)
    m_spoke = _make_emissive_mat("Helio_Spokes", (0.92, 0.95, 1.00, 0.38), 2.0)
    m_noon = _make_emissive_mat("Helio_NoonMeridian", (1.00, 0.88, 0.30, 0.92), 4.4)
    m_active = _make_emissive_mat("Helio_ActiveArc", (1.00, 0.94, 0.42, 0.98), 5.6)
    m_ray = _make_emissive_mat("Helio_Ray", (1.00, 0.88, 0.26, 0.92), 5.0)
    m_orb = _make_emissive_mat("Helio_SunOrb", (1.00, 0.92, 0.28, 1.00), 8.0)

    # 1. Compass horizon circle + 15-deg ticks + E/S/W glyphs
    ring_lines: list[list[tuple[float, float, float]]] = []
    n_seg = 144
    ring_lines.append(
        [
            (
                HC[0] + HR * math.sin(2.0 * math.pi * i / n_seg),
                HC[1] + HR * math.cos(2.0 * math.pi * i / n_seg),
                HC[2],
            )
            for i in range(n_seg + 1)
        ]
    )
    for deg in range(0, 360, 15):
        if deg == 0:
            continue
        r = math.radians(deg) - REF_NORTH_CW_RAD
        is_card = deg % 90 == 0
        r_in = HR - (2.8 if is_card else 1.2)
        r_out = HR + (1.8 if is_card else 0.0)
        ring_lines.append(
            [
                (HC[0] + r_in * math.sin(r), HC[1] + r_in * math.cos(r), HC[2]),
                (HC[0] + r_out * math.sin(r), HC[1] + r_out * math.cos(r), HC[2]),
            ]
        )

    def _card_xy(true_deg: float) -> tuple[float, float]:
        a = math.radians(true_deg) - REF_NORTH_CW_RAD
        r_c = HR + 4.8
        return (HC[0] + r_c * math.sin(a), HC[1] + r_c * math.cos(a))

    ex, ey = _card_xy(90.0)
    sx, sy = _card_xy(180.0)
    wx, wy = _card_xy(270.0)
    ring_lines.extend(_glyph_polylines(ex, ey, [(0.5, 0.8, -0.5, 0.8), (-0.5, 0.8, -0.5, -0.8), (-0.5, 0.0, 0.35, 0.0), (-0.5, -0.8, 0.5, -0.8)]))
    ring_lines.extend(_glyph_polylines(sx, sy, [(0.5, 0.8, -0.5, 0.8), (-0.5, 0.8, -0.5, 0.0), (-0.5, 0.0, 0.5, 0.0), (0.5, 0.0, 0.5, -0.8), (0.5, -0.8, -0.5, -0.8)]))
    ring_lines.extend(_glyph_polylines(wx, wy, [(-0.7, 0.8, -0.35, -0.8), (-0.35, -0.8, 0.0, 0.2), (0.0, 0.2, 0.35, -0.8), (0.35, -0.8, 0.7, 0.8)]))

    # True North arrow + 'N' glyph + 26.81-deg offset arc
    nx, ny = _card_xy(0.0)
    tn_lines: list[list[tuple[float, float, float]]] = [
        [
            (HC[0] + (HR - 2.8) * math.sin(-REF_NORTH_CW_RAD), HC[1] + (HR - 2.8) * math.cos(-REF_NORTH_CW_RAD), HC[2] + 0.04),
            (HC[0] + (HR + 2.6) * math.sin(-REF_NORTH_CW_RAD), HC[1] + (HR + 2.6) * math.cos(-REF_NORTH_CW_RAD), HC[2] + 0.04),
        ],
        [
            (HC[0] + (HR + 0.4) * math.sin(-REF_NORTH_CW_RAD - 0.026), HC[1] + (HR + 0.4) * math.cos(-REF_NORTH_CW_RAD - 0.026), HC[2] + 0.05),
            (HC[0] + (HR + 2.6) * math.sin(-REF_NORTH_CW_RAD), HC[1] + (HR + 2.6) * math.cos(-REF_NORTH_CW_RAD), HC[2] + 0.05),
            (HC[0] + (HR + 0.4) * math.sin(-REF_NORTH_CW_RAD + 0.026), HC[1] + (HR + 0.4) * math.cos(-REF_NORTH_CW_RAD + 0.026), HC[2] + 0.05),
        ],
        [
            (
                HC[0] + (HR - 1.6) * math.sin(-REF_NORTH_CW_RAD + REF_NORTH_CW_RAD * k / 16.0),
                HC[1] + (HR - 1.6) * math.cos(-REF_NORTH_CW_RAD + REF_NORTH_CW_RAD * k / 16.0),
                HC[2] + 0.04,
            )
            for k in range(17)
        ],
    ]
    tn_lines.extend(_glyph_polylines(nx, ny, [(-0.6, -0.8, -0.6, 0.8), (-0.6, 0.8, 0.6, -0.8), (0.6, -0.8, 0.6, 0.8)]))

    # Plan North (+Y) tick & 'PN' glyph
    pn_lines: list[list[tuple[float, float, float]]] = [
        [(HC[0], HC[1] + HR - 2.2, HC[2] + 0.04), (HC[0], HC[1] + HR + 2.0, HC[2] + 0.04)]
    ]
    pn_lines.extend(
        _glyph_polylines(
            HC[0],
            HC[1] + HR + 4.0,
            [
                (-1.1, -0.65, -1.1, 0.65),
                (-1.1, 0.65, -0.35, 0.65),
                (-0.35, 0.65, -0.35, 0.05),
                (-0.35, 0.05, -1.1, 0.05),
                (0.15, -0.65, 0.15, 0.65),
                (0.15, 0.65, 1.05, -0.65),
                (1.05, -0.65, 1.05, 0.65),
            ],
            cos_r=1.0,
            sin_r=0.0,
            scale=1.20,
        )
    )

    # Hourly declination spokes (6..18) + highlighted 12:00 Noon meridian
    spoke_lines: list[list[tuple[float, float, float]]] = []
    noon_lines: list[list[tuple[float, float, float]]] = []
    for hr in range(6, 19):
        pts: list[tuple[float, float, float]] = []
        for step in range(25):
            d = 355.0 - (183.0 * step) / 24.0
            sx_h, sy_h, sz_h, _ = solar_vector_at(d, float(hr))
            if sz_h >= 0.0:
                pts.append((HC[0] + HR * sx_h, HC[1] + HR * sy_h, HC[2] + HR * sz_h))
        if len(pts) >= 2:
            if hr == 12:
                noon_lines.append(pts)
            else:
                spoke_lines.append(pts)

    static_objs = [
        _build_curve_obj("Helio_CompassRing", ring_lines, 0.16, m_ring, hcol),
        _build_curve_obj("Helio_TrueNorth", tn_lines, 0.22, m_tn, hcol),
        _build_curve_obj("Helio_PlanNorth", pn_lines, 0.16, m_pn, hcol),
        _build_curve_obj("Helio_SummerArc", [_sun_arc_polyline(172.0)], 0.22, m_sum, hcol),
        _build_curve_obj("Helio_EquinoxArc", [_sun_arc_polyline(80.0)], 0.20, m_eq, hcol),
        _build_curve_obj("Helio_WinterArc", [_sun_arc_polyline(355.0)], 0.22, m_win, hcol),
        _build_curve_obj("Helio_HourlySpokes", spoke_lines, 0.09, m_spoke, hcol),
        _build_curve_obj("Helio_NoonMeridian", noon_lines, 0.18, m_noon, hcol),
    ]

    # Dynamic per-frame curves + glowing Sun Core Sphere
    dyn_arc = _build_curve_obj("Helio_ActiveArc", [_sun_arc_polyline(172.0)], 0.26, m_active, hcol)
    dyn_rays = _build_curve_obj("Helio_SolarRays", [[HC, WELL_FOCUS]], 0.14, m_ray, hcol)
    dyn_orb = _build_curve_obj("Helio_SunOrbRings", [[HC, (HC[0] + 1.0, HC[1], HC[2])]], 0.18, m_orb, hcol)

    # Small glowing sun core sphere at exact sunPt
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=0.85, location=HC)
    sun_core = bpy.context.active_object
    sun_core.name = "Helio_SunCore"
    for c in list(sun_core.users_collection):
        c.objects.unlink(sun_core)
    hcol.objects.link(sun_core)
    sun_core.data.materials.append(m_orb)
    sun_core.visible_shadow = False
    sun_core.visible_diffuse = False
    sun_core.visible_glossy = False
    sun_core.visible_transmission = False
    sun_core.visible_volume_scatter = False

    all_objs = [*static_objs, dyn_arc, dyn_rays, dyn_orb, sun_core]
    for o in all_objs:
        o.hide_render = True
        o.hide_viewport = True

    return {
        "all_objs": all_objs,
        "dyn_arc": dyn_arc,
        "dyn_rays": dyn_rays,
        "dyn_orb": dyn_orb,
        "sun_core": sun_core,
        "last_doy": None,
    }


def _update_heliodon_for_time(hctx: dict, active: bool, doy: float, hour: float) -> None:
    for o in hctx["all_objs"]:
        o.hide_render = not active
        o.hide_viewport = not active
    if not active:
        return

    if hctx["last_doy"] is None or abs(hctx["last_doy"] - doy) > 0.05:
        _update_curve_polylines(hctx["dyn_arc"], [_sun_arc_polyline(doy)])
        hctx["last_doy"] = doy

    sx, sy, sz, _ = solar_vector_at(doy, hour)
    sz_c = max(0.0, sz)
    sun_pt = (HC[0] + HR * sx, HC[1] + HR * sy, HC[2] + HR * sz_c)
    ground_proj = (sun_pt[0], sun_pt[1], HC[2])

    # Ground azimuth leg + vertical altitude plumb + golden direct ray into Reading Well
    _update_curve_polylines(
        hctx["dyn_rays"],
        [
            [HC, ground_proj],
            [ground_proj, sun_pt],
            [sun_pt, WELL_FOCUS],
        ],
    )

    # 3 orthogonal rings around sun_pt (R = 2.0 m) + glowing core sphere
    sr = 2.0
    n_r = 28
    ring_xy = [
        (sun_pt[0] + sr * math.cos(2.0 * math.pi * k / n_r), sun_pt[1] + sr * math.sin(2.0 * math.pi * k / n_r), sun_pt[2])
        for k in range(n_r + 1)
    ]
    ring_xz = [
        (sun_pt[0] + sr * math.cos(2.0 * math.pi * k / n_r), sun_pt[1], sun_pt[2] + sr * math.sin(2.0 * math.pi * k / n_r))
        for k in range(n_r + 1)
    ]
    ring_yz = [
        (sun_pt[0], sun_pt[1] + sr * math.cos(2.0 * math.pi * k / n_r), sun_pt[2] + sr * math.sin(2.0 * math.pi * k / n_r))
        for k in range(n_r + 1)
    ]
    _update_curve_polylines(hctx["dyn_orb"], [ring_xy, ring_xz, ring_yz])
    hctx["sun_core"].location = sun_pt


# =============================================================================
# 3. PUBLIC SETUP & PER-FRAME APPLY HOOKS
# =============================================================================


def setup_section_scene(scene: bpy.types.Scene, light_cols: dict) -> dict:
    """Wrap building & terrain materials with sealed-envelope section clippers and build 3D Sun Dome."""
    # Dense 1 m LiDAR terrain + 8x subdivided bookcases can cross 48+ transparent section hits on grazing rays
    scene.cycles.transparent_max_bounces = max(int(scene.cycles.transparent_max_bounces), 256)

    ng_bldg, ctrl_bldg = _create_section_clip_group("MA_SectionBldg", mode_kind="building")
    ng_glass, ctrl_glass = _create_section_clip_group("MA_SectionGlass", mode_kind="glass")
    ng_terr, ctrl_terr = _create_section_clip_group("MA_SectionTerrain", mode_kind="terrain")

    cloned_cache: dict[tuple[str, str], bpy.types.Material] = {}
    seen_meshes: set[int] = set()
    wrapped_bldg = 0
    wrapped_terr = 0
    tree_objs: list[bpy.types.Object] = []

    for col in bpy.data.collections:
        if col.name in SECTION_BUILDING_LAYERS:
            for obj in col.all_objects:
                if _wrap_obj_with_section_group(obj, ng_bldg, ng_glass, "sec_bldg", cloned_cache, seen_meshes):
                    wrapped_bldg += 1
        elif col.name in SECTION_TERRAIN_LAYERS:
            for obj in col.all_objects:
                if _wrap_obj_with_section_group(obj, ng_terr, ng_glass, "sec_terr", cloned_cache, seen_meshes):
                    wrapped_terr += 1
        elif col.name.startswith(("9_Campus_Trees", "9_Broad_Site_Trees")):
            tree_objs.extend(col.all_objects)

    # Capture interior lights so cut-side area/point lights hide from Camera rays (no floating squares!)
    light_objs: list[bpy.types.Object] = []
    for lcol in light_cols.values():
        if lcol is not None:
            for obj in lcol.objects:
                if obj.type == "LIGHT":
                    light_objs.append(obj)

    hctx = _setup_heliodon_objects(scene)
    ov_ctx = _setup_section_overlay_object(scene)
    print(
        f"[section-fx] Ready: bldg_objs={wrapped_bldg}, terr_objs={wrapped_terr}, "
        f"wrapped_mats={len(cloned_cache)}, trees={len(tree_objs)}, lights={len(light_objs)}, "
        f"heliodon_objs={len(hctx['all_objs'])}, overlay_ready={ov_ctx is not None}",
        flush=True,
    )
    return {
        "ctrls": (ctrl_bldg, ctrl_glass, ctrl_terr),
        "tree_objs": tree_objs,
        "light_objs": light_objs,
        "heliodon": hctx,
        "overlay": ov_ctx,
    }


def _setup_section_overlay_object(scene: bpy.types.Scene) -> dict:
    """Create unlit alpha-blended `SectionMatch_Overlay` plane matching WebGL2 `secImgVao`."""
    ov_col = bpy.data.collections.new("SectionMatch_Overlay_FX")
    scene.collection.children.link(ov_col)

    mesh = bpy.data.meshes.new("SectionMatch_Overlay_Mesh")
    mesh.from_pydata([(0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (1.0, 0.0, 1.0), (0.0, 0.0, 1.0)], [], [(0, 1, 2, 3)])
    uv_layer = mesh.uv_layers.new(name="UVMap")
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for loop_idx, uv in enumerate(uvs):
        uv_layer.data[loop_idx].uv = uv
    mesh.update()

    obj = bpy.data.objects.new("SectionMatch_Overlay", mesh)
    obj.visible_shadow = False
    obj.visible_diffuse = False
    obj.visible_glossy = False
    obj.visible_transmission = False
    obj.hide_render = True
    obj.hide_viewport = True
    ov_col.objects.link(obj)

    mat = bpy.data.materials.new("SectionMatch_Overlay_Mat")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    n_uv = nt.nodes.new("ShaderNodeUVMap")
    n_uv.uv_map = "UVMap"
    n_tex = nt.nodes.new("ShaderNodeTexImage")
    n_tex.extension = "CLIP"
    n_tex.interpolation = "Linear"
    nt.links.new(n_uv.outputs["UV"], n_tex.inputs["Vector"])

    val_alpha = nt.nodes.new("ShaderNodeValue")
    val_alpha.name = "OV_ALPHA"
    val_alpha.outputs[0].default_value = 0.0

    n_lp = nt.nodes.new("ShaderNodeLightPath")
    n_mul1 = nt.nodes.new("ShaderNodeMath")
    n_mul1.operation = "MULTIPLY"
    nt.links.new(n_tex.outputs["Alpha"], n_mul1.inputs[0])
    nt.links.new(val_alpha.outputs[0], n_mul1.inputs[1])

    n_mul_cam = nt.nodes.new("ShaderNodeMath")
    n_mul_cam.operation = "MULTIPLY"
    nt.links.new(n_mul1.outputs[0], n_mul_cam.inputs[0])
    nt.links.new(n_lp.outputs["Is Camera Ray"], n_mul_cam.inputs[1])

    n_em = nt.nodes.new("ShaderNodeEmission")
    n_em.inputs["Strength"].default_value = 1.0
    nt.links.new(n_tex.outputs["Color"], n_em.inputs["Color"])

    n_trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    n_mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(n_mul_cam.outputs[0], n_mix.inputs["Fac"])
    nt.links.new(n_trans.outputs["BSDF"], n_mix.inputs[1])
    nt.links.new(n_em.outputs["Emission"], n_mix.inputs[2])

    n_out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(n_mix.outputs["Shader"], n_out.inputs["Surface"])
    mesh.materials.append(mat)

    images_cache: dict[str, bpy.types.Image] = {}
    for oid, spec in SEC_OVERLAY_SPECS.items():
        img_path = spec["path"]
        if img_path.is_file():
            img = bpy.data.images.load(str(img_path), check_existing=True)
            img.colorspace_settings.name = "sRGB"
            images_cache[oid] = img

    return {
        "obj": obj,
        "mesh": mesh,
        "tex_node": n_tex,
        "alpha_val": val_alpha,
        "images": images_cache,
    }


def apply_section_state(
    ctx: dict,
    state: dict,
    doy: float,
    hour: float,
    cam_eye: tuple[float, float, float] | None = None,
) -> None:
    """Apply per-frame section plane, sealed-envelope shadows, Section-Match overlay, trees & 3D Sun Dome."""
    raw_mode = state.get("secMode", state.get("sectionMode", "off"))
    sec_mode = str(raw_mode).lower()
    sec_d = float(state.get("secD", state.get("sectionD", 1000.0)))
    sec_flip = float(state.get("secFlip", state.get("sectionFlip", 1.0)))
    sec_radial_deg = float(state.get("secRadialDeg", 90.0))
    poche_tone = str(state.get("pocheTone", "terracotta")).lower()
    sun_caster = str(state.get("sunCaster", "envelope")).lower()
    heliodon_on = bool(state.get("heliodon", False))
    tree_mode = str(state.get("treeMode", "solid")).lower()

    sec_on = 1.0 if sec_mode in ("x", "y", "z", "radial") else 0.0
    nx, ny, nz = 0.0, 0.0, 1.0
    d_base = sec_d
    if sec_mode == "x":
        nx, ny, nz = 1.0, 0.0, 0.0
    elif sec_mode == "y":
        nx, ny, nz = 0.0, 1.0, 0.0
    elif sec_mode == "z":
        nx, ny, nz = 0.0, 0.0, 1.0
    elif sec_mode == "radial":
        rad = math.radians(sec_radial_deg)
        nx, ny, nz = -math.sin(rad), math.cos(rad), 0.0
        d_base = sec_d

    nx *= sec_flip
    ny *= sec_flip
    nz *= sec_flip
    d_eff = d_base * sec_flip
    env_flag = 1.0 if sun_caster == "envelope" else 0.0
    poche_mat_flag = 1.0 if poche_tone == "material" else 0.0

    for ctrl in ctx["ctrls"]:
        ctrl["on"].outputs[0].default_value = sec_on
        ctrl["nx"].outputs[0].default_value = nx
        ctrl["ny"].outputs[0].default_value = ny
        ctrl["nz"].outputs[0].default_value = nz
        ctrl["d"].outputs[0].default_value = d_eff
        ctrl["env"].outputs[0].default_value = env_flag
        if "poche_mat" in ctrl:
            ctrl["poche_mat"].outputs[0].default_value = poche_mat_flag

    # Hide cut-side light squares from direct camera rays while keeping full room illumination
    for lobj in ctx["light_objs"]:
        if sec_on > 0.5:
            loc = lobj.location
            sdist = loc.x * nx + loc.y * ny + loc.z * nz - d_eff
            lobj.visible_camera = sdist <= 0.0
        else:
            lobj.visible_camera = True

    # Live Registered 3D Section-Match Archival Drawing Overlay on the radial cut plane
    ov = ctx.get("overlay")
    if ov is not None:
        ov_id = str(state.get("secOverlayId", "off"))
        ov_alpha = max(0.0, min(1.0, float(state.get("secOverlayAlpha", 0.0))))
        if ov_id != "off" and ov_alpha > 0.01 and ov_id in ov["images"]:
            spec = SEC_OVERLAY_SPECS[ov_id]
            ov_deg = float(state.get("secOverlayDeg", sec_radial_deg))
            rad = math.radians(ov_deg)
            rx_u, ry_u = math.cos(rad), math.sin(rad)
            n_x, n_y = -math.sin(rad), math.cos(rad)
            wp3a_x, wp3a_y = 1.6123734 * 0.3048, 3.3856686 * 0.3048
            if cam_eye is not None:
                eye_side_n = n_x * (cam_eye[0] - wp3a_x) + n_y * (cam_eye[1] - wp3a_y)
                off_sign = 1.0 if eye_side_n >= 0.0 else -1.0
            else:
                off_sign = -sec_flip
            ox, oy = n_x * (0.035 * off_sign), n_y * (0.035 * off_sign)
            r0_m = spec["r_min_ft"] * 0.3048
            r1_m = spec["r_max_ft"] * 0.3048
            z0_m = spec["z_min_ft"] * 0.3048
            z1_m = spec["z_max_ft"] * 0.3048
            x0, y0 = wp3a_x + r0_m * rx_u + ox, wp3a_y + r0_m * ry_u + oy
            x1, y1 = wp3a_x + r1_m * rx_u + ox, wp3a_y + r1_m * ry_u + oy
            coords = [(x0, y0, z0_m), (x1, y1, z0_m), (x1, y1, z1_m), (x0, y0, z1_m)]
            for vi, co in enumerate(coords):
                ov["mesh"].vertices[vi].co = co
            ov["mesh"].update()
            if ov["tex_node"].image != ov["images"][ov_id]:
                ov["tex_node"].image = ov["images"][ov_id]
            ov["alpha_val"].outputs[0].default_value = ov_alpha
            ov["obj"].hide_render = False
            ov["obj"].hide_viewport = False
        else:
            ov["alpha_val"].outputs[0].default_value = 0.0
            ov["obj"].hide_render = True
            ov["obj"].hide_viewport = True

    # Toggle campus trees cleanly (`solid` vs `off`)
    hide_trees = tree_mode == "off"
    for tobj in ctx["tree_objs"]:
        tobj.hide_render = hide_trees
        tobj.hide_viewport = hide_trees

    # Update 3D Sun Dome & moving Sun Orb / incidence rays
    _update_heliodon_for_time(ctx["heliodon"], heliodon_on, doy, hour)
