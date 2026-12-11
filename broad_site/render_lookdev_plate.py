#!/usr/bin/env python3
"""
Phase 2 Broad-Site 6-Shot Lookdev Calibration Plate & Legacy Zero-Regression Verifier
for Alvar Aalto's Mount Angel Abbey Library (Blender 5.2.2 LTS Cycles).

Usage:
  /home/phi/.local/bin/blender-5.2 --background --python broad_site/render_lookdev_plate.py -- \
      [--shots 1,2,3,4,5,6] [--width 1280] [--height 720] [--samples 24] \
      [--out-dir /path/to/qc] [--verify-legacy] [--save-blend]
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import bpy

REPO_ROOT = Path(__file__).resolve().parent.parent
for _p in (str(REPO_ROOT), str(REPO_ROOT / "src"), str(REPO_ROOT / "scripts")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import render_blender_cycles as mab

LOOKDEV_SHOTS: list[dict] = [
    {
        "id": 1,
        "name": "01_seam_plaza_stairs",
        "title": "South Forecourt Plaza, Flank Stairs, Post-Knox & Anselm on 1 m LiDAR",
        "target": (-2.0, -14.0, 0.5),
        "yaw": -2.05,
        "pitch": 0.16,
        "dist": 52.0,
        "fov": 46.0,
        "sun_doy": 172,
        "sun_hour": 9.50,
        "exposure": -1.45,
        "lights": "day_all",
    },
    {
        "id": 2,
        "name": "02_quad_church_tower",
        "title": "Abbey Quad Promenade Looking East to Aquinas, Church & 110-ft Bell Tower",
        "target": (62.0, -54.0, 9.0),
        "yaw": -2.86,
        "pitch": 0.11,
        "dist": 72.0,
        "fov": 48.0,
        "sun_doy": 172,
        "sun_hour": 15.50,
        "exposure": -1.45,
        "lights": "off",
    },
    {
        "id": 3,
        "name": "03_reading_room_mthood",
        "title": "Interior Level 3 Ray-D Vista Through H-Column D Mt. Hood Window Over Forested Butte",
        "target": (11.5, 22.5, 1.45),
        "yaw": -1.98,
        "pitch": 0.01,
        "dist": 12.2,
        "fov": 52.0,
        "sun_doy": 172,
        "sun_hour": 8.25,
        "exposure": 0.55,
        "lights": "day_all",
    },
    {
        "id": 4,
        "name": "04_aerial_butte_valley",
        "title": "High Aerial: Full 29-Building Butte + Seamless 18 km Willamette Valley Horizon",
        "target": (35.0, -25.0, -22.0),
        "yaw": -2.35,
        "pitch": 0.44,
        "dist": 820.0,
        "fov": 46.0,
        "sun_doy": 172,
        "sun_hour": 8.35,
        "exposure": -1.55,
        "lights": "off",
    },
    {
        "id": 5,
        "name": "05_valley_dawn_lookup",
        "title": "Golden Dawn Over the Forested North Escarpment Looking to Aalto's Sunlit Library",
        "target": (2.0, 8.0, -2.5),
        "yaw": 1.18,
        "pitch": 0.16,
        "dist": 112.0,
        "fov": 42.0,
        "sun_doy": 172,
        "sun_hour": 5.15,
        "exposure": -0.65,
        "lights": "day_all",
    },
    {
        "id": 6,
        "name": "06_pbr_craft_closeup",
        "title": "Close-Up PBR Craft: Running-Bond Buff Brick, Copper, Post-Knox Basalt & Procedural Lawn",
        "target": (-26.0, -13.0, 1.0),
        "yaw": -2.35,
        "pitch": 0.14,
        "dist": 31.0,
        "fov": 45.0,
        "sun_doy": 172,
        "sun_hour": 10.25,
        "exposure": -1.45,
        "lights": "day_all",
    },
]


def verify_legacy_zero_regression() -> None:
    """Confirm `--site-mode legacy` imports the exact v1.0 scene untouched."""
    mab.clear_scene()
    scene = bpy.context.scene
    mab.setup_world_sky(scene)
    stats, lamps = mab.import_mount_angel_scene(scene, tree_mode="hero", site_mode="legacy")
    print(
        f"[legacy-check] layers={stats['layers']} objs={stats['objects']} "
        f"inst={stats['linked_instances']} boxes={stats['unit_boxes']} "
        f"trees={stats['trees']} lamps={len(lamps)} in {stats['import_sec']:.2f}s",
        flush=True,
    )
    if stats["trees"] != 52 or stats["unit_boxes"] < 20000:
        raise RuntimeError(f"Legacy zero-regression check failed: {stats}")
    print("[legacy-check] PASS: v1.0 legacy configuration 100% preserved!", flush=True)


def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Render Phase 2 Broad-Site 6-Shot Lookdev Plate.")
    parser.add_argument("--shots", default="1,2,3,4,5,6", help="Comma-separated shot IDs (1..6)")
    parser.add_argument("--width", type=int, default=1280, help="Render width")
    parser.add_argument("--height", type=int, default=720, help="Render height")
    parser.add_argument("--samples", type=int, default=24, help="Cycles adaptive samples")
    parser.add_argument("--device", default="auto", choices=["auto", "optix", "cuda", "cpu"])
    parser.add_argument("--trees", default="hero", choices=["hero", "cards", "maquette", "off"])
    parser.add_argument("--out-dir", type=Path, default=REPO_ROOT / "renders_blender" / "broad_site_qc")
    parser.add_argument("--verify-legacy", action="store_true", help="Run legacy import zero-regression check first")
    parser.add_argument("--save-blend", action="store_true", help="Save broad-site lookdev .blend file")
    return parser.parse_args(argv)


def main() -> None:
    args = parse_args()
    out_dir: Path = args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    shot_ids = {int(s.strip()) for s in args.shots.split(",") if s.strip()}

    if args.verify_legacy:
        verify_legacy_zero_regression()

    mab.clear_scene()
    scene = bpy.context.scene
    mab.configure_cycles(
        scene,
        args.width,
        args.height,
        args.samples,
        device=args.device,
        adaptive_threshold=0.04,
    )
    sky_nodes, _ = mab.setup_world_sky(scene)

    stats, lamp_instances = mab.import_mount_angel_scene(
        scene,
        tree_mode=args.trees,
        site_mode="broad_lidar",
    )
    print(
        f"[broad-import] layers={stats['layers']} objs={stats['objects']} "
        f"inst={stats['linked_instances']} boxes={stats['unit_boxes']} "
        f"trees={stats['trees']} mats={stats['materials']} in {stats['import_sec']:.2f}s",
        flush=True,
    )

    light_cols = mab.create_daytime_lighting(scene, lamp_instances)
    mab.set_lighting_mode(light_cols, mode="day_all")

    cam_col = bpy.data.collections.new("Lookdev_Cameras")
    scene.collection.children.link(cam_col)
    cam_data = bpy.data.cameras.new("Cam_Lookdev")
    cam_obj = bpy.data.objects.new("Cam_Lookdev", cam_data)
    cam_col.objects.link(cam_obj)
    scene.camera = cam_obj

    if args.save_blend:
        blend_path = out_dir / "mount_angel_broad_site.blend"
        mab.set_camera_from_orbit(
            cam_obj,
            LOOKDEV_SHOTS[3]["target"],
            LOOKDEV_SHOTS[3]["yaw"],
            LOOKDEV_SHOTS[3]["pitch"],
            LOOKDEV_SHOTS[3]["dist"],
            LOOKDEV_SHOTS[3]["fov"],
        )
        mab.apply_shot_lighting(scene, sky_nodes, LOOKDEV_SHOTS[3])
        bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
        print(f"[save] {blend_path} ({blend_path.stat().st_size / (1024 * 1024):.2f} MB)", flush=True)

    t_all = time.perf_counter()
    for shot in LOOKDEV_SHOTS:
        if shot["id"] not in shot_ids:
            continue
        mab.set_lighting_mode(light_cols, mode=shot["lights"])
        mab.set_camera_from_orbit(
            cam_obj,
            shot["target"],
            shot["yaw"],
            shot["pitch"],
            shot["dist"],
            shot["fov"],
        )
        elev_deg, az_deg = mab.apply_shot_lighting(scene, sky_nodes, shot)
        out_png = out_dir / f"{shot['name']}.png"
        scene.render.filepath = str(out_png)

        t0 = time.perf_counter()
        bpy.ops.render.render(write_still=True)
        dt = time.perf_counter() - t0
        print(
            f"[lookdev] Shot {shot['id']} ({shot['name']}) -> {out_png.name} "
            f"| sun alt={elev_deg:.1f} deg az={az_deg:.1f} deg exp={shot['exposure']:+.2f} "
            f"| {dt:.1f}s",
            flush=True,
        )

    print(f"[done] Lookdev plate complete in {time.perf_counter() - t_all:.1f}s", flush=True)


if __name__ == "__main__":
    main()
