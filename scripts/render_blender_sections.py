#!/usr/bin/env python3
"""
Blender 5.2.2 LTS Cycles Cross-Section & Structural Skeleton Renderer
for Alvar Aalto's Mount Angel Abbey Library (1970).

Builds the full Cycles architectural scene plus isolated Reinforced Concrete
(`Struct_Concrete_Only`) and Structural Steel (`Struct_Steel_Only`) collections
from `docs/overlays/scene/layers/*.json`, wraps every building/terrain material
with `blender_section_fx.setup_section_scene`, and renders 6 1920x1080 plates:
  1. sec_01_aa_arch          - Section A-A Full Architectural Sealed-Envelope Cut
  2. sec_02_aa_structure     - Section A-A Concrete vs. Steel Structural Cut (pixel-locked)
  3. sec_03_bb_arch          - Section B-B Transverse East-West Architectural Cut
  4. sec_04_well_mezz_arch   - Reading Well, Mezzanine & Daylight Scoop Perspective Cut
  5. sec_05_l2_mezz_concrete - Mid-Level (Level 2) & Mezzanine Pure Concrete Structure
  6. sec_06_l2_mezz_full_cut - Mid-Level (Level 2) & Mezzanine Full Architectural Cutaway

Usage:
  blender-5.2 --background --python scripts/render_blender_sections.py -- \
      [--shots all] [--samples 80] [--width 1920] [--height 1080] \
      [--device optix] [--out-dir renders_blender/sections_6shot]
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
import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
for _p in (str(SCRIPT_DIR), str(REPO_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import blender_section_fx as sfx
import render_blender_cycles as mab

DEFAULT_OUT_DIR = REPO_ROOT / "renders_blender" / "sections_6shot"

BUILDING_LAYER_NAMES: tuple[str, ...] = (
    "2_Level_1_Base",
    "3_Level_2_Middle",
    "4_Level_3_Reading_Room",
    "5_Structural_Frame",
    "5b_Structural_Steel_Frame",
    "6_Envelope_And_South_Wing",
    "7_Roof_And_Daylight_Scoop",
)

SECTION_SHOTS: list[dict] = [
    {
        "id": "sec_01_aa_arch",
        "title": "Section A-A — Full Architectural Sealed-Envelope Cut",
        "ortho": True,
        "ortho_scale": 50.0,
        "target": (-3.41, 3.2, -1.6),
        "yaw": 0.0,
        "pitch": 0.0,
        "dist": 90.0,
        "fov": 35.0,
        "sectionMode": "x",
        "sectionD": -3.41,
        "sectionFlip": 1,
        "sunCaster": "envelope",
        "mode": "full",
        "doy": 172,
        "hour": 11.0,
        "exposure": 0.35,
    },
    {
        "id": "sec_02_aa_structure",
        "title": "Section A-A — Concrete vs. Steel Structural Cut",
        "ortho": True,
        "ortho_scale": 50.0,
        "target": (-3.41, 3.2, -1.6),
        "yaw": 0.0,
        "pitch": 0.0,
        "dist": 90.0,
        "fov": 35.0,
        "sectionMode": "x",
        "sectionD": -3.41,
        "sectionFlip": 1,
        "sunCaster": "cutaway",
        "mode": "skeleton",
        "doy": 172,
        "hour": 10.5,
        "exposure": -0.65,
    },
    {
        "id": "sec_03_bb_arch",
        "title": "Section B-B — Transverse East-West Architectural Cut",
        "ortho": True,
        "ortho_scale": 52.0,
        "target": (-7.0, -8.05, -1.8),
        "yaw": math.pi / 2.0,
        "pitch": 0.0,
        "dist": 90.0,
        "fov": 35.0,
        "sectionMode": "y",
        "sectionD": -8.05,
        "sectionFlip": 1,
        "sunCaster": "envelope",
        "mode": "full",
        "doy": 172,
        "hour": 11.0,
        "exposure": 0.35,
    },
    {
        "id": "sec_04_well_mezz_arch",
        "title": "Reading Well, Mezzanine & Daylight Scoop Section-Perspective",
        "ortho": False,
        "ortho_scale": 40.0,
        "target": (-1.5, 11.5, -1.0),
        "yaw": -math.pi / 2.0 - 0.14,
        "pitch": 0.14,
        "dist": 28.0,
        "fov": 44.0,
        "sectionMode": "y",
        "sectionD": 5.20,
        "sectionFlip": -1,
        "sunCaster": "envelope",
        "mode": "full",
        "doy": 172,
        "hour": 10.5,
        "exposure": 0.35,
    },
    {
        "id": "sec_05_l2_mezz_concrete",
        "title": "Mid-Level (Level 2) & Mezzanine — Pure Concrete Structure Isometric",
        "ortho": False,
        "ortho_scale": 40.0,
        "target": (-2.0, 6.5, -3.5),
        "yaw": -2.15,
        "pitch": 0.68,
        "dist": 44.0,
        "fov": 38.0,
        "sectionMode": "z",
        "sectionD": -0.45,
        "sectionFlip": 1,
        "sunCaster": "cutaway",
        "mode": "concrete",
        "doy": 172,
        "hour": 10.0,
        "exposure": -0.65,
    },
    {
        "id": "sec_06_l2_mezz_full_cut",
        "title": "Mid-Level (Level 2) & Mezzanine — Full Architectural Cutaway",
        "ortho": False,
        "ortho_scale": 40.0,
        "target": (-2.0, 6.5, -3.5),
        "yaw": -2.15,
        "pitch": 0.68,
        "dist": 44.0,
        "fov": 38.0,
        "sectionMode": "z",
        "sectionD": -0.45,
        "sectionFlip": 1,
        "sunCaster": "cutaway",
        "mode": "full",
        "doy": 172,
        "hour": 10.0,
        "exposure": -0.25,
    },
]


def _make_principled_mat(
    name: str,
    rgba_lin: tuple[float, float, float, float],
    *,
    metallic: float = 0.0,
    roughness: float = 0.6,
    specular: float = 0.35,
) -> bpy.types.Material:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    n_out = nt.nodes.new("ShaderNodeOutputMaterial")
    n_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    n_bsdf.inputs["Base Color"].default_value = rgba_lin
    n_bsdf.inputs["Metallic"].default_value = metallic
    n_bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in n_bsdf.inputs:
        n_bsdf.inputs["Specular IOR Level"].default_value = specular
    nt.links.new(n_bsdf.outputs["BSDF"], n_out.inputs["Surface"])
    return mat


def _build_single_mat_mesh(
    name: str,
    pos_chunks: list[np.ndarray],
    nrm_chunks: list[np.ndarray],
    mat: bpy.types.Material,
) -> bpy.types.Mesh | None:
    if not pos_chunks:
        return None
    pos = np.concatenate(pos_chunks).astype(np.float32)
    n_verts = len(pos) // 3
    n_tris = n_verts // 3
    if n_tris == 0:
        return None

    nrm = np.concatenate(nrm_chunks).astype(np.float32).reshape((n_verts, 3))
    lens = np.linalg.norm(nrm, axis=1, keepdims=True)
    safe_nrm = np.where(lens > 1e-6, nrm / np.maximum(lens, 1e-6), np.array([0.0, 0.0, 1.0], dtype=np.float32))

    mesh = bpy.data.meshes.new(name)
    mesh.vertices.add(n_verts)
    mesh.vertices.foreach_set("co", pos)
    mesh.loops.add(n_verts)
    mesh.loops.foreach_set("vertex_index", np.arange(n_verts, dtype=np.int32))
    mesh.polygons.add(n_tris)
    mesh.polygons.foreach_set("loop_start", np.arange(0, n_verts, 3, dtype=np.int32))
    mesh.polygons.foreach_set("loop_total", np.full(n_tris, 3, dtype=np.int32))
    mesh.polygons.foreach_set("use_smooth", np.zeros(n_tris, dtype=bool))
    mesh.materials.append(mat)
    mesh.polygons.foreach_set("material_index", np.zeros(n_tris, dtype=np.int32))
    mesh.update(calc_edges=True)
    mesh.normals_split_custom_set(safe_nrm.tolist())
    return mesh


def build_isolated_structural_collections(scene: bpy.types.Scene) -> tuple[bpy.types.Collection, bpy.types.Collection]:
    """Create Struct_Concrete_Only and Struct_Steel_Only collections from compiled layer JSON slices."""
    layers_dir = mab.SCENE_DIR / "scene" / "layers"
    conc_pos, conc_nrm = [], []
    steel_pos, steel_nrm = [], []

    for lname in BUILDING_LAYER_NAMES:
        lpath = layers_dir / f"{lname}.json"
        if not lpath.is_file():
            continue
        ldata = json.loads(lpath.read_text(encoding="utf-8"))
        pos = np.asarray(ldata.get("opaque_pos", []), dtype=np.float32)
        nrm = np.asarray(ldata.get("opaque_nrm", []), dtype=np.float32)
        c_floats = int(ldata.get("concrete_verts", 0)) * 3
        s_floats = int(ldata.get("steel_verts", 0)) * 3
        if c_floats > 0:
            conc_pos.append(pos[:c_floats])
            conc_nrm.append(nrm[:c_floats])
        if s_floats > 0:
            steel_pos.append(pos[c_floats : c_floats + s_floats])
            steel_nrm.append(nrm[c_floats : c_floats + s_floats])

    mat_conc = _make_principled_mat(
        "MA_StructConcrete",
        (0.28, 0.38, 0.52, 1.0),  # crisp architectural slate-blue concrete
        metallic=0.0,
        roughness=0.68,
        specular=0.35,
    )
    mat_steel = _make_principled_mat(
        "MA_StructSteel",
        (0.74, 0.14, 0.025, 1.0),  # high-contrast ASTM A36 steel orange
        metallic=0.45,
        roughness=0.40,
        specular=0.50,
    )

    col_conc = bpy.data.collections.new("Struct_Concrete_Only")
    scene.collection.children.link(col_conc)
    mesh_conc = _build_single_mat_mesh("Struct_Concrete_Only_Mesh", conc_pos, conc_nrm, mat_conc)
    if mesh_conc is not None:
        obj_conc = bpy.data.objects.new("Struct_Concrete_Only_Obj", mesh_conc)
        obj_conc.shadow_terminator_geometry_offset = 0.0
        obj_conc.shadow_terminator_shading_offset = 0.0
        col_conc.objects.link(obj_conc)

    col_steel = bpy.data.collections.new("Struct_Steel_Only")
    scene.collection.children.link(col_steel)
    mesh_steel = _build_single_mat_mesh("Struct_Steel_Only_Mesh", steel_pos, steel_nrm, mat_steel)
    if mesh_steel is not None:
        obj_steel = bpy.data.objects.new("Struct_Steel_Only_Obj", mesh_steel)
        obj_steel.shadow_terminator_geometry_offset = 0.0
        obj_steel.shadow_terminator_shading_offset = 0.0
        col_steel.objects.link(obj_steel)

    c_tris = sum(len(x) for x in conc_pos) // 9
    s_tris = sum(len(x) for x in steel_pos) // 9
    print(f"[import] Built isolated structure: concrete={c_tris:,} tris, steel={s_tris:,} tris", flush=True)
    return col_conc, col_steel


def _set_collection_hidden(col: bpy.types.Collection, hidden: bool) -> None:
    col.hide_render = hidden
    col.hide_viewport = hidden
    for obj in col.all_objects:
        obj.hide_render = hidden
        obj.hide_viewport = hidden


def _set_structure_visibility(
    mode: str,
    col_conc: bpy.types.Collection,
    col_steel: bpy.types.Collection,
    standard_cols: list[bpy.types.Collection],
    light_cols: dict[str, bpy.types.Collection],
) -> None:
    if mode == "full":
        _set_collection_hidden(col_conc, True)
        _set_collection_hidden(col_steel, True)
        for col in standard_cols:
            _set_collection_hidden(col, False)
        mab.set_lighting_mode(light_cols, mode="day_all")
    elif mode == "skeleton":
        _set_collection_hidden(col_conc, False)
        _set_collection_hidden(col_steel, False)
        for col in standard_cols:
            _set_collection_hidden(col, True)
        mab.set_lighting_mode(light_cols, mode="off")
    elif mode == "concrete":
        _set_collection_hidden(col_conc, False)
        _set_collection_hidden(col_steel, True)
        for col in standard_cols:
            _set_collection_hidden(col, True)
        mab.set_lighting_mode(light_cols, mode="off")
    else:
        raise ValueError(f"Unknown structure visibility mode: {mode!r}")


def _configure_camera(cam_obj: bpy.types.Object, shot: dict) -> None:
    mab.set_camera_from_orbit(
        cam_obj,
        shot["target"],
        shot["yaw"],
        shot["pitch"],
        shot["dist"],
        shot["fov"],
    )
    if shot["ortho"]:
        cam_obj.data.type = "ORTHO"
        cam_obj.data.sensor_fit = "HORIZONTAL"
        cam_obj.data.ortho_scale = float(shot["ortho_scale"])
        cam_obj.data.clip_start = 0.5
        cam_obj.data.clip_end = 500.0
    else:
        cam_obj.data.type = "PERSP"
        cam_obj.data.sensor_fit = "VERTICAL"
        cam_obj.data.angle = math.radians(float(shot["fov"]))


def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Render 6 Mount Angel Cycles section & structure plates.")
    parser.add_argument("--shots", default="all", help="Comma-separated shot IDs or 'all'")
    parser.add_argument("--samples", type=int, default=80, help="Cycles max adaptive samples")
    parser.add_argument("--width", type=int, default=1920, help="Render width in pixels")
    parser.add_argument("--height", type=int, default=1080, help="Render height in pixels")
    parser.add_argument("--device", default="optix", choices=["auto", "optix", "cuda", "cpu"], help="Cycles device")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR, help="Output directory for PNG plates")
    return parser.parse_args(argv)


def main() -> int:
    args = parse_args()
    out_dir: Path = args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    raw_sel = {s.strip() for s in args.shots.split(",") if s.strip()}
    select_all = "all" in raw_sel or not raw_sel
    selected_shots = [s for s in SECTION_SHOTS if select_all or s["id"] in raw_sel]
    if not selected_shots:
        raise ValueError(f"No matching section shots for --shots={args.shots!r}")

    mab.clear_scene()
    scene = bpy.context.scene
    mab.configure_cycles(scene, args.width, args.height, args.samples, device=args.device)
    scene.render.use_persistent_data = False
    with contextlib.suppress(AttributeError, TypeError, ValueError):
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"

    sky_nodes, _ = mab.setup_world_sky(scene)
    stats, lamp_instances = mab.import_mount_angel_scene(
        scene,
        tree_mode="off",
        site_mode="legacy",
    )
    print(
        f"[import] (legacy, trees=off) {stats['layers']} layers, {stats['objects']} mesh objs, "
        f"{stats['linked_instances']} linked instances in {stats['import_sec']:.2f}s",
        flush=True,
    )

    light_cols = mab.create_daytime_lighting(scene, lamp_instances)
    mab.set_lighting_mode(light_cols, mode="day_all")

    col_conc, col_steel = build_isolated_structural_collections(scene)
    sec_ctx = sfx.setup_section_scene(scene, light_cols)

    std_layer_names = (sfx.SECTION_BUILDING_LAYERS - {"Struct_Concrete_Only", "Struct_Steel_Only"}) | sfx.SECTION_TERRAIN_LAYERS
    standard_cols = [col for col in bpy.data.collections if col.name in std_layer_names]

    cam_col = bpy.data.collections.new("Section_Cameras")
    scene.collection.children.link(cam_col)
    cam_data = bpy.data.cameras.new("SectionCam")
    cam_obj = bpy.data.objects.new("SectionCam", cam_data)
    cam_col.objects.link(cam_obj)
    scene.camera = cam_obj

    t_all = time.perf_counter()
    for shot in selected_shots:
        sid = shot["id"]
        print(f"[render] {sid} ({shot['mode']}, {shot['sectionMode']}={shot['sectionD']}) ...", flush=True)
        _configure_camera(cam_obj, shot)
        _set_structure_visibility(shot["mode"], col_conc, col_steel, standard_cols, light_cols)

        elev_rad, az_rad = mab.solar_angles_at(shot["doy"], shot["hour"])
        for sn in sky_nodes:
            sn.sun_elevation = elev_rad
            sn.sun_rotation = az_rad
        scene.view_settings.exposure = float(shot["exposure"])

        sfx.apply_section_state(
            sec_ctx,
            {
                "sectionMode": shot["sectionMode"],
                "sectionD": shot["sectionD"],
                "sectionFlip": shot["sectionFlip"],
                "sunCaster": shot["sunCaster"],
                "heliodon": False,
                "treeMode": "off",
            },
            float(shot["doy"]),
            float(shot["hour"]),
        )
        # Keep hidden collections strictly off after apply_section_state
        _set_structure_visibility(shot["mode"], col_conc, col_steel, standard_cols, light_cols)
        bpy.context.view_layer.update()

        out_path = out_dir / f"{sid}.png"
        scene.render.filepath = str(out_path)
        t0 = time.perf_counter()
        bpy.ops.render.render(write_still=True)
        dt = time.perf_counter() - t0
        print(f"[done] {sid} {dt:.1f}s -> {out_path}", flush=True)

    print(f"[done] All {len(selected_shots)} section plates rendered in {time.perf_counter() - t_all:.1f}s", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
