#!/usr/bin/env python3
"""Blender 5.2 Cycles Tectonic Unfolding & Aalto Regulating Geometry FX Engine.

Ports the WebGL2 unfolding effects from `docs/library-3d.js` into physically shaded Cycles 5.2:
  1. `8_PreConstruction_Hill` (`bareHill`): pristine untouched Mount Angel hillside toggled cleanly.
  2. Structural Concrete vs Cladding Split (`concrete_verts` prefix per building layer):
     - `structureOnly` hides cladding/interiors/furniture & dims interior artificial lights to zero.
     - `buildClipZ` slices concrete structure cleanly at world `Z > buildClipZ` via a transparent
       shader node group with a subtle warm amber/terracotta tectonic slice rim.
     - `cladMode == "y"` (`cladD`, `cladFlip`) sweeps brick, birch, glass & roof along Y cleanly
       (peeling away from inside the Reading Room at Scene 2 start, and sweeping back at the end).
  3. Aalto Constructive Regulating Geometry (`regActive`, `regAlpha`, `regWp`, `regSweepDeg`,
     `regArc`, `regDrape`): crossed 3D luminous ribbons for WP #3 beacon, surveyor plumb staff,
     Grid Line 6, sweeping golden sightline beam, locking Rays E/D/C/B/A, WP #2 & WP #3A hubs,
     concentric Reading Well arcs, and faceted outer fan chords draped onto the hillside.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import bpy

FT_TO_M = 0.3048
BUILDING_LAYERS = {
    "2_Level_1_Base",
    "3_Level_2_Middle",
    "4_Level_3_Reading_Room",
    "5_Structural_Frame",
    "6_Envelope_And_South_Wing",
    "7_Roof_And_Daylight_Scoop",
}


def _smoothstep(a: float, b: float, x: float) -> float:
    t = max(0.0, min(1.0, (x - a) / max(1e-6, b - a)))
    return t * t * (3.0 - 2.0 * t)


def natural_hillside_z_m(x_ft: float, y_ft: float) -> float:
    """Exact match to `naturalHillsideZ_m` in `docs/library-3d.js` / `site_terrain.py`."""
    if -140.0 <= x_ft <= 115.0 and -70.0 <= y_ft <= 110.0:
        if y_ft <= -42.0:
            return 0.32 - 0.002 * max(0.0, -42.0 - y_ft) - 0.0008 * max(0.0, abs(x_ft) - 70.0)
        if y_ft <= 88.0:
            t = (y_ft - (-42.0)) / (88.0 - (-42.0))
            s = t * t * (3.0 - 2.0 * t)
            z = 0.32 * (1.0 - s) + (-9.85) * s
        else:
            t2 = (y_ft - 88.0) / 54.0
            z = -9.85 - 2.35 * t2
        return z - 0.000045 * (x_ft * x_ft)

    if x_ft < -140.0:
        w = _smoothstep(-140.0, -240.0, x_ft)
        y_crest = -42.0 * (1.0 - w) + 12.0 * w
    elif x_ft > 115.0:
        w = _smoothstep(115.0, 195.0, x_ft)
        y_crest = -42.0 * (1.0 - w) + 18.0 * w
    else:
        y_crest = -42.0

    if y_ft <= y_crest:
        z = 0.30 - 0.0003 * max(0.0, y_crest - y_ft)
        if y_ft < -455.0:
            z -= 0.065 * (-455.0 - y_ft)
        if x_ft < -500.0:
            z -= 0.030 * (-500.0 - x_ft)
        elif x_ft > 510.0:
            z -= 0.030 * (x_ft - 510.0)
        return z

    dy = y_ft - y_crest
    if dy <= 130.0:
        t = dy / 130.0
        s = t * t * (3.0 - 2.0 * t)
        return 0.30 * (1.0 - s) + (-9.85) * s
    return -9.85 - 2.35 * ((dy - 130.0) / 54.0)


def motion_uses_unfolding(cfg: dict) -> bool:
    """Return True if a motion.json drives bareHill / structureOnly / buildClipZ / clad / reg."""
    keys = {"bareHill", "structureOnly", "buildClipZ", "cladMode", "regActive"}
    if any(k in cfg for k in keys):
        return True
    for kf in cfg.get("keyframes", []):
        if any(k in kf for k in keys):
            return True
    return False


# =============================================================================
# 1. CYCLES SHADER CLIP NODE GROUPS (`buildClipZ` & `cladY`)
# =============================================================================


def _get_or_create_clip_group(name: str, *, include_clad_y: bool) -> tuple[bpy.types.NodeTree, dict]:
    """Create a shared Cycles ShaderNodeTree that clips world Z > clipZ (and optional Y curtain)."""
    ng = bpy.data.node_groups.get(name)
    if ng is not None:
        bpy.data.node_groups.remove(ng)

    ng = bpy.data.node_groups.new(name, "ShaderNodeTree")
    ng.interface.new_socket(name="Shader", in_out="INPUT", socket_type="NodeSocketShader")
    ng.interface.new_socket(name="Shader", in_out="OUTPUT", socket_type="NodeSocketShader")

    nodes = ng.nodes
    links = ng.links
    n_in = nodes.new("NodeGroupInput")
    n_out = nodes.new("NodeGroupOutput")
    n_geom = nodes.new("ShaderNodeNewGeometry")
    n_sep = nodes.new("ShaderNodeSeparateXYZ")
    links.new(n_geom.outputs["Position"], n_sep.inputs["Vector"])

    # Global driven Value nodes (updated per frame in Python -> affects every material simultaneously!)
    val_clip_z = nodes.new("ShaderNodeValue")
    val_clip_z.name = "CLIP_Z"
    val_clip_z.outputs[0].default_value = 1000.0

    # Z > CLIP_Z -> clip mask = 1.0
    n_gt_z = nodes.new("ShaderNodeMath")
    n_gt_z.operation = "GREATER_THAN"
    links.new(n_sep.outputs["Z"], n_gt_z.inputs[0])
    links.new(val_clip_z.outputs[0], n_gt_z.inputs[1])

    # Subtle glowing terracotta/amber rim band right at |Z - CLIP_Z| < 0.045 m (when CLIP_Z < 7.8 m)
    val_rim_on = nodes.new("ShaderNodeValue")
    val_rim_on.name = "RIM_ON"
    val_rim_on.outputs[0].default_value = 0.0

    n_sub_z = nodes.new("ShaderNodeMath")
    n_sub_z.operation = "SUBTRACT"
    links.new(val_clip_z.outputs[0], n_sub_z.inputs[0])
    links.new(n_sep.outputs["Z"], n_sub_z.inputs[1])

    n_in_band_hi = nodes.new("ShaderNodeMath")
    n_in_band_hi.operation = "LESS_THAN"
    links.new(n_sub_z.outputs[0], n_in_band_hi.inputs[0])
    n_in_band_hi.inputs[1].default_value = 0.055

    n_in_band_lo = nodes.new("ShaderNodeMath")
    n_in_band_lo.operation = "GREATER_THAN"
    links.new(n_sub_z.outputs[0], n_in_band_lo.inputs[0])
    n_in_band_lo.inputs[1].default_value = 0.0

    n_band = nodes.new("ShaderNodeMath")
    n_band.operation = "MULTIPLY"
    links.new(n_in_band_hi.outputs[0], n_band.inputs[0])
    links.new(n_in_band_lo.outputs[0], n_band.inputs[1])

    n_band_fac = nodes.new("ShaderNodeMath")
    n_band_fac.operation = "MULTIPLY"
    links.new(n_band.outputs[0], n_band_fac.inputs[0])
    links.new(val_rim_on.outputs[0], n_band_fac.inputs[1])

    n_rim_em = nodes.new("ShaderNodeEmission")
    n_rim_em.inputs["Color"].default_value = (0.95, 0.56, 0.22, 1.0)
    n_rim_em.inputs["Strength"].default_value = 2.8

    n_mix_rim = nodes.new("ShaderNodeMixShader")
    links.new(n_band_fac.outputs[0], n_mix_rim.inputs["Fac"])
    links.new(n_in.outputs["Shader"], n_mix_rim.inputs[1])
    links.new(n_rim_em.outputs["Emission"], n_mix_rim.inputs[2])

    clip_mask_out = n_gt_z.outputs[0]
    controls: dict[str, bpy.types.Node] = {"clip_z": val_clip_z, "rim_on": val_rim_on}

    if include_clad_y:
        val_clad_on = nodes.new("ShaderNodeValue")
        val_clad_on.name = "CLAD_ON"
        val_clad_on.outputs[0].default_value = 0.0

        val_clad_d = nodes.new("ShaderNodeValue")
        val_clad_d.name = "CLAD_D"
        val_clad_d.outputs[0].default_value = 1000.0

        val_clad_flip = nodes.new("ShaderNodeValue")
        val_clad_flip.name = "CLAD_FLIP"
        val_clad_flip.outputs[0].default_value = 1.0

        # WebGL2 formula: dot(pos, n) > d  where n=(0, flip, 0), d = cladD * flip  <=> (Y - cladD) * flip > 0
        n_dy = nodes.new("ShaderNodeMath")
        n_dy.operation = "SUBTRACT"
        links.new(n_sep.outputs["Y"], n_dy.inputs[0])
        links.new(val_clad_d.outputs[0], n_dy.inputs[1])

        n_dy_f = nodes.new("ShaderNodeMath")
        n_dy_f.operation = "MULTIPLY"
        links.new(n_dy.outputs[0], n_dy_f.inputs[0])
        links.new(val_clad_flip.outputs[0], n_dy_f.inputs[1])

        n_gt_y = nodes.new("ShaderNodeMath")
        n_gt_y.operation = "GREATER_THAN"
        links.new(n_dy_f.outputs[0], n_gt_y.inputs[0])
        n_gt_y.inputs[1].default_value = 0.0

        n_clad_mask = nodes.new("ShaderNodeMath")
        n_clad_mask.operation = "MULTIPLY"
        links.new(n_gt_y.outputs[0], n_clad_mask.inputs[0])
        links.new(val_clad_on.outputs[0], n_clad_mask.inputs[1])

        n_or = nodes.new("ShaderNodeMath")
        n_or.operation = "MAXIMUM"
        links.new(clip_mask_out, n_or.inputs[0])
        links.new(n_clad_mask.outputs[0], n_or.inputs[1])
        clip_mask_out = n_or.outputs[0]

        controls["clad_on"] = val_clad_on
        controls["clad_d"] = val_clad_d
        controls["clad_flip"] = val_clad_flip

    n_trans = nodes.new("ShaderNodeBsdfTransparent")
    n_mix_clip = nodes.new("ShaderNodeMixShader")
    links.new(clip_mask_out, n_mix_clip.inputs["Fac"])
    links.new(n_mix_rim.outputs["Shader"], n_mix_clip.inputs[1])
    links.new(n_trans.outputs["BSDF"], n_mix_clip.inputs[2])
    links.new(n_mix_clip.outputs["Shader"], n_out.inputs["Shader"])

    return ng, controls


def _wrap_object_materials_with_group(
    obj: bpy.types.Object,
    ng: bpy.types.NodeTree,
    tag: str,
    cloned_cache: dict[tuple[str, str], bpy.types.Material],
) -> None:
    """Clone materials on `obj` and insert `ng` before Material Output so site/trees stay untouched."""
    if obj.type != "MESH" or not obj.data.materials:
        return
    for slot_idx in range(len(obj.data.materials)):
        mat = obj.data.materials[slot_idx]
        if mat is None or not mat.use_nodes:
            continue
        key = (mat.name, tag)
        if key not in cloned_cache:
            cmat = mat.copy()
            cmat.name = f"{mat.name}__{tag}"
            nt = cmat.node_tree
            out_node = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
            if out_node is not None and out_node.inputs["Surface"].is_linked:
                src_sock = out_node.inputs["Surface"].links[0].from_socket
                grp_node = nt.nodes.new("ShaderNodeGroup")
                grp_node.node_tree = ng
                nt.links.new(src_sock, grp_node.inputs["Shader"])
                nt.links.new(grp_node.outputs["Shader"], out_node.inputs["Surface"])
            cloned_cache[key] = cmat
        obj.data.materials[slot_idx] = cloned_cache[key]


# =============================================================================
# 2. SCENE PREPARATION FOR UNFOLDING (`bareHill` + Concrete/Cladding Split)
# =============================================================================


def setup_unfolding_scene(
    scene: bpy.types.Scene,
    mab_mod,
    light_cols: dict,
) -> dict:
    """
    Prepare an already-imported Mount Angel Cycles scene for Scene 2 unfolding:
      1. Imports `8_PreConstruction_Hill.json` into a toggleable collection.
      2. Splits building layers `2..7` into `STRUCTURE` (`concrete_verts` prefix) vs `CLADDING`
         (finishes, glass, furniture, stacks) so `structureOnly`, `buildClipZ`, and `cladMode`
         match `docs/library-3d.js` 1:1.
      3. Wraps structure & cladding materials with shared Cycles clip node groups (leaving site,
         bare hill, and all 52 Approach D campus trees completely untouched!).
      4. Captures baseline interior light energies so interior lights fade cleanly to zero
         when the building dissolves to bare hill or concrete skeleton.
      5. Creates the dynamic `Regulating_Sweep` holographic geometry object & emissive materials.
    """
    manifest = json.loads(mab_mod.MANIFEST_PATH.read_text(encoding="utf-8"))
    scene_dir: Path = mab_mod.SCENE_DIR

    # 1. Load `8_PreConstruction_Hill`
    bare_objs: list[bpy.types.Object] = []
    bare_col = bpy.data.collections.new("8_PreConstruction_Hill")
    scene.collection.children.link(bare_col)
    for lmeta in manifest.get("layers", []):
        if lmeta["name"] == "8_PreConstruction_Hill":
            ldata = json.loads((scene_dir / lmeta["file"]).read_text(encoding="utf-8"))
            if ldata.get("opaque_pos"):
                bmesh_data = mab_mod.build_tri_soup_mesh(
                    name="8_PreConstruction_Hill_Opaque",
                    pos_flat=ldata["opaque_pos"],
                    nrm_flat=ldata["opaque_nrm"],
                    col_flat=ldata["opaque_col"],
                    alpha_mode_default="opaque",
                    layer_hint="8_PreConstruction_Hill",
                )
                if bmesh_data is not None:
                    # In Phase 2 Broad-Site mode, match `MountAngel_Butte_Terrain_PBR`'s exact Oregon meadow
                    # turf so the pre-construction bare hill blends seamlessly into the 1 m LiDAR Butte!
                    if bpy.data.objects.get("MountAngel_Butte_LiDAR") is not None:
                        from scripts.materials_pbr import (
                            build_preconstruction_meadow_material,
                        )

                        m_meadow = build_preconstruction_meadow_material()
                        bmesh_data.materials.clear()
                        bmesh_data.materials.append(m_meadow)
                    bobj = bpy.data.objects.new("8_PreConstruction_Hill_Opaque", bmesh_data)
                    bobj.hide_render = True
                    bobj.hide_viewport = True
                    bare_col.objects.link(bobj)
                    bare_objs.append(bobj)

    # 1b. Split `1_Abbey_Hillside_Site` on `poche_verts` so Library excavation walls & site stairs
    #     hide cleanly during `bareHill` (matching WebGL2 `siteVertCount`) while keeping campus buildings!
    site_excav_objs: list[bpy.types.Object] = []
    site_col = bpy.data.collections.get("1_Abbey_Hillside_Site")
    site_meta = next((m for m in manifest.get("layers", []) if m["name"] == "1_Abbey_Hillside_Site"), None)
    if site_col is not None and site_meta is not None:
        sdata = json.loads((scene_dir / site_meta["file"]).read_text(encoding="utf-8"))
        p_verts = int(sdata.get("poche_verts", 0))
        sp_pos = sdata.get("opaque_pos", [])
        sp_nrm = sdata.get("opaque_nrm", [])
        sp_col = sdata.get("opaque_col", [])
        s_total = len(sp_pos) // 3
        old_site = bpy.data.objects.get("1_Abbey_Hillside_Site_Opaque")
        if old_site is not None and 0 < p_verts < s_total:
            bpy.data.objects.remove(old_site, do_unlink=True)
            pre_mesh = mab_mod.build_tri_soup_mesh(
                name="1_Abbey_Hillside_Site_PreBuild",
                pos_flat=sp_pos[: p_verts * 3],
                nrm_flat=sp_nrm[: p_verts * 3],
                col_flat=sp_col[: p_verts * 4],
                alpha_mode_default="opaque",
                layer_hint="1_Abbey_Hillside_Site",
            )
            if pre_mesh is not None:
                pre_obj = bpy.data.objects.new("1_Abbey_Hillside_Site_PreBuild", pre_mesh)
                pre_obj.shadow_terminator_geometry_offset = 0.08
                pre_obj.shadow_terminator_shading_offset = 0.05
                site_col.objects.link(pre_obj)

            exc_mesh = mab_mod.build_tri_soup_mesh(
                name="1_Abbey_Hillside_Site_Excavation",
                pos_flat=sp_pos[p_verts * 3 :],
                nrm_flat=sp_nrm[p_verts * 3 :],
                col_flat=sp_col[p_verts * 4 :],
                alpha_mode_default="opaque",
                layer_hint="1_Abbey_Hillside_Site",
            )
            if exc_mesh is not None:
                exc_obj = bpy.data.objects.new("1_Abbey_Hillside_Site_Excavation", exc_mesh)
                exc_obj.shadow_terminator_geometry_offset = 0.08
                exc_obj.shadow_terminator_shading_offset = 0.05
                site_col.objects.link(exc_obj)
                site_excav_objs.append(exc_obj)

    # Phase 2 Broad-Site (`broad_lidar`): `1a_Library_Sitework` holds the library excavation walls,
    # site stairs & forecourt aprons — hide cleanly during `bareHill` while keeping the 1 m LiDAR
    # Butte, 29 campus buildings, roads, and 1,039 trees visible!
    broad_sitework_col = bpy.data.collections.get("1a_Library_Sitework")
    if broad_sitework_col is not None:
        site_excav_objs.extend(broad_sitework_col.all_objects)

    # All 52 surveyed Mount Angel campus trees remain 100% real and untouched (Scene 2's East-flank
    # choreography clears every single tree crown naturally with zero collisions or occlusion!).
    fg_tree_objs: list[bpy.types.Object] = []

    # 2. Split building layers into exact STRUCTURE (concrete_verts) vs CLADDING objects
    struct_objs: list[bpy.types.Object] = []
    clad_objs: list[bpy.types.Object] = []
    layer_file_map = {m["name"]: m["file"] for m in manifest.get("layers", [])}

    for lname in sorted(BUILDING_LAYERS):
        col = bpy.data.collections.get(lname)
        if col is None or lname not in layer_file_map:
            continue
        ldata = json.loads((scene_dir / layer_file_map[lname]).read_text(encoding="utf-8"))
        c_verts = int(ldata.get("concrete_verts", 0))
        op_pos = ldata.get("opaque_pos", [])
        op_nrm = ldata.get("opaque_nrm", [])
        op_col = ldata.get("opaque_col", [])
        total_verts = len(op_pos) // 3

        # Replace monolithic `{lname}_Opaque` with exact `{lname}_Concrete` + `{lname}_Finish`
        old_opaque = bpy.data.objects.get(f"{lname}_Opaque")
        if old_opaque is not None and 0 < c_verts < total_verts:
            bpy.data.objects.remove(old_opaque, do_unlink=True)

            cmesh = mab_mod.build_tri_soup_mesh(
                name=f"{lname}_Concrete",
                pos_flat=op_pos[: c_verts * 3],
                nrm_flat=op_nrm[: c_verts * 3],
                col_flat=op_col[: c_verts * 4],
                alpha_mode_default="opaque",
                layer_hint=lname,
            )
            if cmesh is not None:
                cobj = bpy.data.objects.new(f"{lname}_Concrete", cmesh)
                cobj.shadow_terminator_geometry_offset = 0.08
                cobj.shadow_terminator_shading_offset = 0.05
                col.objects.link(cobj)
                struct_objs.append(cobj)

            fmesh = mab_mod.build_tri_soup_mesh(
                name=f"{lname}_Finish",
                pos_flat=op_pos[c_verts * 3 :],
                nrm_flat=op_nrm[c_verts * 3 :],
                col_flat=op_col[c_verts * 4 :],
                alpha_mode_default="opaque",
                layer_hint=lname,
            )
            if fmesh is not None:
                fobj = bpy.data.objects.new(f"{lname}_Finish", fmesh)
                fobj.shadow_terminator_geometry_offset = 0.08
                fobj.shadow_terminator_shading_offset = 0.05
                col.objects.link(fobj)
                clad_objs.append(fobj)
        elif old_opaque is not None:
            if c_verts >= total_verts > 0:
                struct_objs.append(old_opaque)
            else:
                clad_objs.append(old_opaque)

        # All Glass, Batched Stacks & Instanced Furniture in building layers belong to CLADDING
        for obj in list(col.objects):
            if obj in struct_objs or obj in clad_objs:
                continue
            clad_objs.append(obj)

    # 3. Inject shared Cycles clip node groups onto STRUCTURE & CLADDING materials
    ng_struct, ctrl_struct = _get_or_create_clip_group("MA_StructClip", include_clad_y=False)
    ng_clad, ctrl_clad = _get_or_create_clip_group("MA_CladSweep", include_clad_y=True)
    cloned_cache: dict[tuple[str, str], bpy.types.Material] = {}
    for obj in struct_objs:
        _wrap_object_materials_with_group(obj, ng_struct, "STRUCT", cloned_cache)
    for obj in clad_objs:
        _wrap_object_materials_with_group(obj, ng_clad, "CLAD", cloned_cache)

    # Ensure sufficient transparent ray bounces so dense 8x bookshelves, 13-batten end screens,
    # and glazing remain completely free of black ray-termination bands during cladY curtain peels.
    if getattr(scene.cycles, "transparent_max_bounces", 32) < 256:
        scene.cycles.transparent_max_bounces = 256

    # 4. Snapshot interior light energies so lights turn off cleanly during bareHill / structureOnly
    base_light_energies: list[tuple[bpy.types.Light, float]] = []
    for col_l in light_cols.values():
        if hasattr(col_l, "objects"):
            for lobj in col_l.objects:
                if lobj.type == "LIGHT":
                    base_light_energies.append((lobj.data, float(lobj.data.energy)))

    # 5. Create dynamic Regulating Geometry mesh & 4 glowing architectural hologram shaders
    reg_col = bpy.data.collections.new("Regulating_Geometry_FX")
    scene.collection.children.link(reg_col)
    reg_mesh = bpy.data.meshes.new("Regulating_Sweep_Mesh")
    reg_obj = bpy.data.objects.new("Regulating_Sweep", reg_mesh)
    reg_obj.visible_shadow = False
    reg_obj.visible_diffuse = False
    reg_obj.visible_glossy = False
    reg_obj.hide_render = True
    reg_col.objects.link(reg_obj)

    reg_palette = [
        ("Reg_Cyan", (0.12, 0.86, 1.00, 1.0)),
        ("Reg_Amber", (1.00, 0.65, 0.14, 1.0)),
        ("Reg_Violet", (0.76, 0.44, 1.00, 1.0)),
        ("Reg_Gold", (1.00, 0.92, 0.48, 1.0)),
        ("Reg_Teal", (0.18, 0.92, 0.66, 1.0)),
    ]
    reg_mats: list[bpy.types.Material] = []
    reg_strength_inputs = []
    for mname, rgba in reg_palette:
        m = bpy.data.materials.new(mname)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = rgba
        em.inputs["Strength"].default_value = 3.5
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
        reg_mats.append(m)
        reg_strength_inputs.append(em.inputs["Strength"])
        reg_mesh.materials.append(m)

    print(
        f"[unfolding-fx] Ready: bare_hill={len(bare_objs)}, site_excav={len(site_excav_objs)}, "
        f"fg_trees={len(fg_tree_objs)}, struct_objs={len(struct_objs)}, "
        f"clad_objs={len(clad_objs)}, wrapped_mats={len(cloned_cache)}, lights={len(base_light_energies)}",
        flush=True,
    )
    return {
        "bare_objs": bare_objs,
        "site_excav_objs": site_excav_objs,
        "fg_tree_objs": fg_tree_objs,
        "struct_objs": struct_objs,
        "clad_objs": clad_objs,
        "ctrl_struct": ctrl_struct,
        "ctrl_clad": ctrl_clad,
        "base_light_energies": base_light_energies,
        "reg_obj": reg_obj,
        "reg_mesh": reg_mesh,
        "reg_strength_inputs": reg_strength_inputs,
    }


# =============================================================================
# 3. PER-FRAME REGULATING GEOMETRY BUILDER + STATE APPLIER
# =============================================================================


def _rebuild_reg_sweep_mesh(
    reg_mesh: bpy.types.Mesh,
    *,
    wp_t: float,
    sweep_deg: float,
    arc_t: float,
    drape: float,
) -> int:
    """Exact Python port of `rebuildRegSweepGeometry()` producing crossed 3D luminous ribbons."""
    verts: list[tuple[float, float, float]] = []
    faces: list[tuple[int, int, int, int]] = []
    mat_indices: list[int] = []

    def pt3(x_ft: float, y_ft: float, z_lift: float = 0.0) -> tuple[float, float, float]:
        z_hill = natural_hillside_z_m(x_ft, y_ft) + 0.16
        z_flat = 0.08
        z = z_flat + (z_hill - z_flat) * drape + z_lift
        return (x_ft * FT_TO_M, y_ft * FT_TO_M, z)

    def push_ribbon(p0: tuple[float, float, float], p1: tuple[float, float, float], half_w: float, mat_idx: int) -> None:
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        length = math.hypot(dx, dy)
        if length < 1e-4:
            return
        nx, ny = (-dy / length) * half_w, (dx / length) * half_w
        i0 = len(verts)
        verts.extend(
            [
                (p0[0] - nx, p0[1] - ny, p0[2]),
                (p0[0] + nx, p0[1] + ny, p0[2]),
                (p1[0] + nx, p1[1] + ny, p1[2]),
                (p1[0] - nx, p1[1] - ny, p1[2]),
            ]
        )
        faces.append((i0, i0 + 1, i0 + 2, i0 + 3))
        mat_indices.append(mat_idx)

        hz = half_w * 0.72
        i1 = len(verts)
        verts.extend(
            [
                (p0[0], p0[1], p0[2] - hz * 0.35),
                (p0[0], p0[1], p0[2] + hz),
                (p1[0], p1[1], p1[2] + hz),
                (p1[0], p1[1], p1[2] - hz * 0.35),
            ]
        )
        faces.append((i1, i1 + 1, i1 + 2, i1 + 3))
        mat_indices.append(mat_idx)

    def push_draped_line(
        x0: float, y0: float, x1: float, y1: float, half_w: float, mat_idx: int, segs: int = 22, z_lift: float = 0.0
    ) -> None:
        for i in range(segs):
            t0, t1 = i / segs, (i + 1) / segs
            p0 = pt3(x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0, z_lift)
            p1 = pt3(x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1, z_lift)
            push_ribbon(p0, p1, half_w, mat_idx)

    def push_ring(
        cx: float,
        cy: float,
        r_ft: float,
        half_w: float,
        mat_idx: int,
        deg0: float = 0.0,
        deg1: float = 360.0,
        segs: int = 40,
        z_lift: float = 0.0,
    ) -> None:
        for i in range(segs):
            a0 = math.radians(deg0 + (deg1 - deg0) * (i / segs))
            a1 = math.radians(deg0 + (deg1 - deg0) * ((i + 1) / segs))
            p0 = pt3(cx + r_ft * math.cos(a0), cy + r_ft * math.sin(a0), z_lift)
            p1 = pt3(cx + r_ft * math.cos(a1), cy + r_ft * math.sin(a1), z_lift)
            push_ribbon(p0, p1, half_w, mat_idx)

    def push_post(cx: float, cy: float, h_m: float, half_w: float, mat_idx: int) -> None:
        pb = pt3(cx, cy, 0.0)
        pt = (pb[0], pb[1], pb[2] + h_m)
        for ang in (0.0, math.pi * 0.5):
            ox, oy = math.cos(ang) * half_w, math.sin(ang) * half_w
            i0 = len(verts)
            verts.extend(
                [
                    (pb[0] - ox, pb[1] - oy, pb[2]),
                    (pb[0] + ox, pb[1] + oy, pb[2]),
                    (pt[0] + ox, pt[1] + oy, pt[2]),
                    (pt[0] - ox, pt[1] - oy, pt[2]),
                ]
            )
            faces.append((i0, i0 + 1, i0 + 2, i0 + 3))
            mat_indices.append(mat_idx)

    # Material indices: 0=Cyan, 1=Amber, 2=Violet, 3=Gold, 4=Teal
    wp3 = (0.0, 0.0)
    wp2 = (2.8333333, -5.25)
    wp3a = (1.6123734, 3.3856686)

    # 1. WP #3 Beacon, Surveyor Plumb Staff & East-West Grid Line 6
    if wp_t > 0.005:
        sr = min(1.0, wp_t * 2.2)
        push_ring(wp3[0], wp3[1], 1.15 * sr, 0.10, 0, 0.0, 360.0, 24, 0.04)
        push_ring(wp3[0], wp3[1], 2.85 * sr, 0.06, 0, 0.0, 360.0, 32, 0.02)
        if drape > 0.05:
            push_post(wp3[0], wp3[1], 2.10 * sr * drape, 0.065, 3)
        g6_t = max(0.0, min(1.0, (wp_t - 0.18) / 0.82))
        if g6_t > 0.005:
            push_draped_line(0.0, 0.0, -134.0 * g6_t, 0.0, 0.07, 0, 24)
            push_draped_line(0.0, 0.0, 80.0 * g6_t, 0.0, 0.07, 0, 18)

    # 2. Sweeping Radial Sightline & Locking of Archival Rays E, D, C, B, A
    if sweep_deg >= 30.0:
        rays = [
            (40.2844, wp2, 124.0, 1),
            (64.5346, wp3, 103.0, 0),
            (99.3670, wp3, 96.0, 0),
            (136.9803, wp3, 93.0, 0),
            (168.2784, wp2, 96.0, 1),
        ]
        beam_vis = _smoothstep(30.0, 36.0, sweep_deg) * (1.0 - _smoothstep(173.0, 180.0, sweep_deg))
        if beam_vis > 0.02:
            b_rad = math.radians(sweep_deg)
            bx = wp3[0] + 108.0 * math.cos(b_rad)
            by = wp3[1] + 108.0 * math.sin(b_rad)
            push_draped_line(wp3[0], wp3[1], bx, by, 0.15, 3, 28, 0.08)

        arc_end = min(sweep_deg, 171.0)
        if arc_end > 38.0:
            push_ring(wp3[0], wp3[1], 66.0, 0.055, 3, 38.0, arc_end, 44)

        for r_deg, hub, r_len, m_idx in rays:
            if sweep_deg >= r_deg:
                frac = min(1.0, (sweep_deg - r_deg) / 9.5)
                ease = 1.0 - (1.0 - frac) * (1.0 - frac)
                rad = math.radians(r_deg)
                ex = hub[0] + r_len * ease * math.cos(rad)
                ey = hub[1] + r_len * ease * math.sin(rad)
                push_draped_line(hub[0], hub[1], ex, ey, 0.095, m_idx, 24)
                if ease > 0.85:
                    push_ring(ex, ey, 1.40, 0.075, m_idx, 0.0, 360.0, 18, 0.04)

    # 3. Polycentric Hubs (WP #2, WP #3A), Concentric Reading Well Arcs & Outer Fan Chords
    if arc_t > 0.005:
        hub_t = min(1.0, arc_t * 2.5)
        push_draped_line(wp3[0], wp3[1], wp2[0], wp2[1], 0.075, 1, 6, 0.03)
        push_ring(wp2[0], wp2[1], 0.95 * hub_t, 0.085, 1, 0.0, 360.0, 20, 0.04)
        push_draped_line(wp3[0], wp3[1], wp3a[0], wp3a[1], 0.075, 2, 6, 0.03)
        push_ring(wp3a[0], wp3a[1], 0.95 * hub_t, 0.085, 2, 0.0, 360.0, 20, 0.04)

        w_span = 38.0 + (162.0 - 38.0) * arc_t
        push_ring(wp3a[0], wp3a[1], 31.8333, 0.09, 2, 38.0, w_span, 40, 0.03)
        push_ring(wp3a[0], wp3a[1], 43.8333, 0.07, 2, 41.8, 41.8 + (161.5 - 41.8) * arc_t, 40, 0.02)

        fan_pts = [
            (52.167, 36.565),
            (96.333, 74.000),
            (41.988, 88.166),
            (42.583, 89.417),
            (-14.525, 88.050),
            (-14.750, 89.417),
            (-63.583, 59.333),
            (-89.042, 13.813),
            (-80.833, 12.109),
        ]
        n_segs = len(fan_pts) - 1
        prog = arc_t * n_segs
        for k in range(n_segs):
            sf = max(0.0, min(1.0, prog - k))
            if sf <= 0.001:
                break
            a, b = fan_pts[k], fan_pts[k + 1]
            push_draped_line(a[0], a[1], a[0] + (b[0] - a[0]) * sf, a[1] + (b[1] - a[1]) * sf, 0.085, 4, 12, 0.03)

    reg_mesh.clear_geometry()
    if faces:
        reg_mesh.from_pydata(verts, [], faces)
        reg_mesh.polygons.foreach_set("material_index", mat_indices)
        reg_mesh.update()
    return len(faces)


def apply_unfolding_state(fx_ctx: dict, state: dict) -> None:
    """Apply per-frame unfolding state (`bareHill`, `structureOnly`, `buildClipZ`, `clad`, `reg`)."""
    bare_on = bool(state.get("bareHill", False))
    struct_only = bool(state.get("structureOnly", False))
    clip_z = float(state.get("buildClipZ", 1000.0))
    clad_mode = str(state.get("cladMode", "off"))
    clad_d = float(state.get("cladD", 1000.0))
    clad_flip = float(state.get("cladFlip", 1.0))

    # 1. Bare Hill toggle + hide excavation site stairs/aprons during bareHill
    for obj in fx_ctx["bare_objs"]:
        obj.hide_render = not bare_on
        obj.hide_viewport = not bare_on
    for obj in fx_ctx.get("site_excav_objs", []):
        obj.hide_render = bare_on
        obj.hide_viewport = bare_on

    # 2. Structure visibility & buildClipZ slice
    hide_struct = bare_on or clip_z <= -12.5
    for obj in fx_ctx["struct_objs"]:
        obj.hide_render = hide_struct
        obj.hide_viewport = hide_struct

    rim_on = 1.0 if (not hide_struct and -11.5 < clip_z < 7.6) else 0.0
    fx_ctx["ctrl_struct"]["clip_z"].outputs[0].default_value = clip_z
    fx_ctx["ctrl_struct"]["rim_on"].outputs[0].default_value = rim_on

    # 3. Cladding visibility & Y-curtain sweep
    hide_clad = bare_on or struct_only
    for obj in fx_ctx["clad_objs"]:
        obj.hide_render = hide_clad
        obj.hide_viewport = hide_clad

    clad_y_on = 1.0 if (not hide_clad and clad_mode == "y") else 0.0
    fx_ctx["ctrl_clad"]["clip_z"].outputs[0].default_value = clip_z
    fx_ctx["ctrl_clad"]["rim_on"].outputs[0].default_value = 0.0
    fx_ctx["ctrl_clad"]["clad_on"].outputs[0].default_value = clad_y_on
    fx_ctx["ctrl_clad"]["clad_d"].outputs[0].default_value = clad_d
    fx_ctx["ctrl_clad"]["clad_flip"].outputs[0].default_value = clad_flip

    # 4. Dim interior artificial lights cleanly whenever building is peeled/bare/skeleton
    light_scale = 0.0 if (bare_on or struct_only) else 1.0
    if light_scale > 0.0 and clad_mode == "y":
        # Fade interior lamps cleanly as the peel curtain moves across the Reading Room
        if clad_flip < 0:
            light_scale = 1.0 - _smoothstep(-10.0, 15.0, clad_d)
        else:
            light_scale = _smoothstep(-10.0, 20.0, clad_d)
    for ldata, base_e in fx_ctx["base_light_energies"]:
        ldata.energy = base_e * light_scale

    # 5. Regulating Geometry hologram ribbons
    reg_on = bool(state.get("regActive", False))
    reg_alpha = max(0.0, min(1.0, float(state.get("regAlpha", 0.0))))
    reg_obj = fx_ctx["reg_obj"]
    if reg_on and reg_alpha > 0.01:
        n_faces = _rebuild_reg_sweep_mesh(
            fx_ctx["reg_mesh"],
            wp_t=float(state.get("regWp", 0.0)),
            sweep_deg=float(state.get("regSweepDeg", 30.0)),
            arc_t=float(state.get("regArc", 0.0)),
            drape=float(state.get("regDrape", 1.0)),
        )
        reg_obj.hide_render = n_faces == 0
        reg_obj.hide_viewport = n_faces == 0
        for s_in in fx_ctx["reg_strength_inputs"]:
            s_in.default_value = 4.2 * reg_alpha
    else:
        reg_obj.hide_render = True
        reg_obj.hide_viewport = True
