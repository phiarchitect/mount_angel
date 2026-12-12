#!/usr/bin/env python3
"""
Blender 5.2.2 LTS Cycles Photo-vs-Model Renderer
for Alvar Aalto's Mount Angel Abbey Library (1970).

Builds the full Cycles scene once (Approach D hero trees + toggleable daytime
architectural lighting + Blender 5.2 MULTIPLE_SCATTERING Nishita sky with
True-North +26.81 deg NNE solar ephemeris) and renders all 7 calibrated
`PHOTO_MATCH_SHOTS` from `scripts/capture_photo_matches.py` (`1, 2, 3, 5, 6, 7, 8`)
at exact archival aspect ratios with AgX Medium High Contrast and per-shot exposure.

Usage:
  /home/phi/.local/bin/blender-5.2 --background --python scripts/render_blender_photo_matches.py -- \
      [--shots 1,2,3,5,6,7,8] [--shot 3] [--samples 80] \
      [--trees hero|cards|maquette|off] [--lights day_all|on|off] \
      [--exp-overrides "3:0.75,7:0.90"] [--out-dir renders_blender/photo_matches] \
      [--skip-save]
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

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
for _p in (str(SCRIPT_DIR), str(REPO_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import capture_photo_matches as cpm
import render_blender_cycles as mab

DEFAULT_OUT_DIR = REPO_ROOT / "renders_blender" / "photo_matches"

# Per-shot Cycles resolution, solar time, and AgX Medium High Contrast exposure tuning.
# Shot 02 uses True-North-corrected solar hour 11.60 (doy 172) to match the Google satellite shadow azimuth.
CYCLES_SHOT_TUNING: dict[int, dict] = {
    1: {
        "kind": "exterior",
        "width": 1600,
        "height": 1040,
        "doy": 264,
        "hour": 15.25,
        "exposure": -1.40,
    },
    2: {
        "kind": "exterior",
        "width": 1600,
        "height": 1106,
        "doy": 172,
        "hour": 11.60,
        "exposure": -1.55,
    },
    3: {
        "kind": "interior",
        "width": 1600,
        "height": 800,
        "doy": 172,
        "hour": 9.50,
        "exposure": 0.65,
    },
    5: {
        "kind": "interior",
        "width": 1600,
        "height": 800,
        "doy": 172,
        "hour": 9.00,
        "exposure": 0.65,
    },
    6: {
        "kind": "interior",
        "width": 1600,
        "height": 800,
        "doy": 172,
        "hour": 10.50,
        "exposure": 0.55,
    },
    7: {
        "kind": "interior",
        "width": 1600,
        "height": 800,
        "doy": 172,
        "hour": 10.00,
        "exposure": 0.80,
    },
    8: {
        "kind": "interior",
        "width": 1600,
        "height": 800,
        "doy": 172,
        "hour": 11.50,
        "exposure": 0.40,
    },
}


def _shot_key(shot_val: int | str) -> str:
    return f"{shot_val:02d}" if isinstance(shot_val, int) else str(shot_val)


def build_shot_specs(
    scale: float = 1.0,
    exp_overrides: dict[str, float] | None = None,
    hour_overrides: dict[str, float] | None = None,
) -> list[dict]:
    """Build Cycles rendering specs directly from live `photo_match_shots.json` via `capture_photo_matches`."""
    exp_overrides = exp_overrides or {}
    hour_overrides = hour_overrides or {}
    raw_shots = cpm.load_photo_match_shots()
    specs: list[dict] = []
    for raw in raw_shots:
        sid = str(raw.get("id") or _shot_key(raw["shot"]))
        legacy_tune = CYCLES_SHOT_TUNING.get(raw["shot"]) if isinstance(raw["shot"], int) else None
        base_w = int(raw.get("cycles_width") or (legacy_tune["width"] if legacy_tune else raw["width"]))
        base_h = int(raw.get("cycles_height") or (legacy_tune["height"] if legacy_tune else raw["height"]))
        w = max(64, round(base_w * scale / 2.0) * 2)
        h = max(64, round(base_h * scale / 2.0) * 2)
        kind = str(raw.get("kind") or (legacy_tune["kind"] if legacy_tune else "interior"))
        default_exp = float(raw.get("exposure", legacy_tune["exposure"] if legacy_tune else 0.5))
        default_hour = float(raw.get("hour", legacy_tune["hour"] if legacy_tune else 12.0))
        norm_key = sid.lstrip("0") or "0"
        exp_val = exp_overrides.get(sid, exp_overrides.get(norm_key, default_exp))
        hr_val = hour_overrides.get(sid, hour_overrides.get(norm_key, default_hour))
        slug = sid.lower().replace("-", "")
        spec = {
            "id": sid,
            "shot": raw["shot"],
            "group": str(raw.get("group", "archival")),
            "name": raw["name"],
            "photo": raw["photo"],
            "cam_name": f"Cam_PM_{sid}",
            "filename": f"blender_pm_{slug}.png",
            "kind": kind,
            "width": w,
            "height": h,
            "target": (float(raw["tx"]), float(raw["ty"]), float(raw["tz"])),
            "yaw": float(raw["yaw"]),
            "pitch": float(raw["pitch"]),
            "dist": float(raw["dist"]),
            "fov": float(raw["fov"]),
            "shiftx": float(raw.get("shiftx", 0.0)),
            "shifty": float(raw.get("shifty", 0.0)),
            "doy": float(raw.get("doy", 172)),
            "hour": float(hr_val),
            "exposure": float(exp_val),
            "wb_temp": float(raw.get("wb_temp", 6500)),
            "wb_tint": float(raw.get("wb_tint", 0)),
            "sky_mode": str(raw.get("sky_mode", "clear")),
            "cove_lights": bool(raw.get("cove_lights", True)),
            "look": str(raw.get("look", "AgX - Medium High Contrast")),
        }
        specs.append(spec)
    return specs


def create_photo_match_cameras(
    scene: bpy.types.Scene,
    specs: list[dict],
) -> dict[str, bpy.types.Object]:
    """Create Blender cameras matching `photo_match_shots.json` (including shiftx/shifty)."""
    cam_col = bpy.data.collections.new("Photo_Match_Cameras")
    scene.collection.children.link(cam_col)

    cameras: dict[str, bpy.types.Object] = {}
    for spec in specs:
        cam_data = bpy.data.cameras.new(spec["cam_name"])
        cam_obj = bpy.data.objects.new(spec["cam_name"], cam_data)
        mab.set_camera_from_orbit(
            cam_obj,
            spec["target"],
            spec["yaw"],
            spec["pitch"],
            spec["dist"],
            spec["fov"],
        )
        aspect = spec["width"] / max(1, spec["height"])
        # Match WebGL2 perspective() NDC shift under Blender sensor_fit="VERTICAL"
        cam_data.shift_x = 0.5 * spec["shiftx"] * aspect if abs(spec["shiftx"]) > 1e-6 else 0.0
        cam_data.shift_y = 0.5 * spec["shifty"] if abs(spec["shifty"]) > 1e-6 else 0.0
        cam_col.objects.link(cam_obj)
        cameras[spec["id"]] = cam_obj
    return cameras


def parse_float_map(raw: str) -> dict[str, float]:
    out: dict[str, float] = {}
    if not raw.strip():
        return out
    for pair in raw.split(","):
        if not pair.strip():
            continue
        k_str, v_str = pair.split(":")
        out[k_str.strip()] = float(v_str.strip())
    return out


def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(
        description="Render calibrated Mount Angel Photo-vs-Model shots in Blender 5.2 Cycles from photo_match_shots.json."
    )
    parser.add_argument(
        "--shots",
        default="archival",
        help="Comma-separated shot IDs (e.g. 1,3,CD-13) or preset 'archival', 'visit', 'all'",
    )
    parser.add_argument(
        "--shot",
        type=str,
        action="append",
        help="Repeatable single shot selector (overrides --shots if specified)",
    )
    parser.add_argument(
        "--site-mode",
        default="broad_lidar",
        choices=["broad_lidar", "legacy"],
        help="Site geometry mode (default: broad_lidar; falls back to legacy if manifest absent)",
    )
    parser.add_argument(
        "--broad-scene-dir",
        type=Path,
        default=mab.BROAD_SITE_SCENE_DIR,
        help="Path to compiled broad_site/scene directory",
    )
    parser.add_argument("--samples", type=int, default=80, help="Cycles adaptive max samples (default: 80)")
    parser.add_argument(
        "--device",
        default="auto",
        choices=["auto", "optix", "cuda", "cpu"],
        help="Cycles compute device (default: auto)",
    )
    parser.add_argument(
        "--adaptive-threshold",
        type=float,
        default=0.025,
        help="Cycles adaptive sampling noise threshold (default: 0.025)",
    )
    parser.add_argument("--scale", type=float, default=1.0, help="Resolution scale multiplier (default: 1.0)")
    parser.add_argument(
        "--lights",
        default="day_all",
        choices=["day_all", "on", "off"],
        help="Interior artificial lighting mode (default: day_all)",
    )
    parser.add_argument(
        "--light-groups",
        default="ceiling,carrel,fixtures",
        help="Enabled interior light groups when lights are on",
    )
    parser.add_argument(
        "--trees",
        default="hero",
        choices=["hero", "cards", "maquette", "off"],
        help="Campus tree mode (default: hero Approach D)",
    )
    parser.add_argument(
        "--look",
        default="AgX - Medium High Contrast",
        help="Blender AgX color management look (default: 'AgX - Medium High Contrast')",
    )
    parser.add_argument(
        "--exp-overrides",
        default="",
        help="Optional per-shot exposure overrides, e.g. '3:0.75,7:0.95'",
    )
    parser.add_argument(
        "--hour-overrides",
        default="",
        help="Optional per-shot solar hour overrides, e.g. '2:11.60'",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=DEFAULT_OUT_DIR,
        help="Output directory for PNG renders, manifest JSON, and .blend",
    )
    parser.add_argument("--skip-save", action="store_true", help="Skip saving mount_angel_photo_matches.blend")
    return parser.parse_args(argv)


def main() -> None:
    args = parse_args()
    out_dir: Path = args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    blend_path = out_dir / "mount_angel_photo_matches.blend"
    manifest_path = out_dir / "render_manifest.json"

    if args.shot:
        raw_sel = args.shot
    elif args.shots.strip().lower() == "all":
        raw_sel = [str(s["id"]) for s in build_shot_specs(scale=args.scale)]
    elif args.shots.strip().lower() in ("archival", "visit"):
        grp = args.shots.strip().lower()
        raw_sel = [str(s["id"]) for s in build_shot_specs(scale=args.scale) if s["group"] == grp]
    else:
        raw_sel = [s.strip() for s in args.shots.split(",") if s.strip()]
    selected_norm = {x.lstrip("0") or "0" for x in raw_sel}

    exp_overrides = parse_float_map(args.exp_overrides)
    hour_overrides = parse_float_map(args.hour_overrides)
    specs = build_shot_specs(
        scale=args.scale,
        exp_overrides=exp_overrides,
        hour_overrides=hour_overrides,
    )

    site_mode = args.site_mode
    broad_manifest = args.broad_scene_dir / "broad_site_manifest.json"
    if site_mode == "broad_lidar" and not broad_manifest.is_file():
        print(
            f"[warn] Broad-site manifest missing at {broad_manifest}; falling back to legacy plinth.",
            flush=True,
        )
        site_mode = "legacy"

    mab.clear_scene()
    scene = bpy.context.scene
    mab.configure_cycles(
        scene,
        width=specs[0]["width"],
        height=specs[0]["height"],
        samples=args.samples,
        adaptive_threshold=args.adaptive_threshold,
        diffuse_bounces=6,
        max_bounces=8,
        transparent_max_bounces=256,
        device=args.device,
    )
    scene.cycles.use_denoising = True
    with contextlib.suppress(AttributeError, TypeError, ValueError):
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
    with contextlib.suppress(AttributeError, TypeError, ValueError):
        scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"

    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = args.look
    except (AttributeError, TypeError, ValueError) as exc:
        print(f"[warn] Could not apply AgX look '{args.look}': {exc}", flush=True)
    print(
        f"[color] site_mode={site_mode}, view_transform={scene.view_settings.view_transform!r}, "
        f"look={scene.view_settings.look!r}, samples={args.samples}, "
        f"adaptive_threshold={args.adaptive_threshold}, transparent_max_bounces=256",
        flush=True,
    )

    sky_nodes, _ = mab.setup_world_sky(scene)
    nt_world = scene.world.node_tree
    bg_sky = nt_world.nodes.get("SkyBackground") if nt_world else None
    sat_node = None
    if nt_world and sky_nodes and bg_sky:
        sat_node = nt_world.nodes.new("ShaderNodeHueSaturation")
        sat_node.name = "SkyOvercastSat"
        sat_node.location = (-180, 140)
        nt_world.links.new(sky_nodes[0].outputs["Color"], sat_node.inputs["Color"])
        nt_world.links.new(sat_node.outputs["Color"], bg_sky.inputs["Color"])
    stats, lamp_instances = mab.import_mount_angel_scene(
        scene,
        tree_mode=args.trees,
        site_mode=site_mode,
        broad_scene_dir=args.broad_scene_dir,
    )
    print(
        f"[import] ({site_mode}) {stats['layers']} layers, {stats['objects']} mesh objs, "
        f"{stats['linked_instances']} linked instances, {stats['unit_boxes']} unit_boxes, "
        f"{stats['trees']} trees ({args.trees}), {stats['materials']} materials in {stats['import_sec']:.2f}s",
        flush=True,
    )

    light_cols = mab.create_daytime_lighting(scene, lamp_instances)
    enabled_groups = {g.strip() for g in args.light_groups.split(",") if g.strip()}
    mab.set_lighting_mode(light_cols, mode=args.lights, enabled_groups=enabled_groups)

    cameras = create_photo_match_cameras(scene, specs)
    first_spec = next(
        (s for s in specs if s["id"].lstrip("0") in selected_norm or s["id"] in raw_sel),
        specs[0],
    )
    scene.camera = cameras[first_spec["id"]]
    elev_rad, az_rad = mab.solar_angles_at(first_spec["doy"], first_spec["hour"])
    for sn in sky_nodes:
        sn.sun_elevation = elev_rad
        sn.sun_rotation = az_rad
    scene.view_settings.exposure = first_spec["exposure"]

    if not args.skip_save:
        bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
        blend_mb = blend_path.stat().st_size / (1024 * 1024)
        print(f"[save] {blend_path} ({blend_mb:.2f} MB)", flush=True)

    # Load existing render manifest so single-shot re-renders preserve other shots' metadata
    manifest_data: dict[str, dict] = {}
    if manifest_path.is_file():
        with contextlib.suppress(OSError, json.JSONDecodeError):
            manifest_data = json.loads(manifest_path.read_text(encoding="utf-8"))

    total_t0 = time.perf_counter()
    for spec in specs:
        sid = spec["id"]
        if sid.lstrip("0") not in selected_norm and sid not in raw_sel:
            continue

        scene.camera = cameras[sid]
        scene.render.resolution_x = spec["width"]
        scene.render.resolution_y = spec["height"]

        elev_rad, az_rad = mab.solar_angles_at(spec["doy"], spec["hour"])
        is_overcast = spec.get("sky_mode", "clear") == "overcast"
        for sn in sky_nodes:
            sn.sun_elevation = elev_rad
            sn.sun_rotation = az_rad
            sn.sun_disc = not is_overcast
            sn.sun_intensity = 0.0 if is_overcast else 1.0
            sn.aerosol_density = 3.0 if is_overcast else 1.45
        if sat_node is not None:
            sat_node.inputs["Saturation"].default_value = 0.10 if is_overcast else 1.0
        if bg_sky is not None:
            bg_sky.inputs["Strength"].default_value = mab.WORLD_SKY_STRENGTH * (1.55 if is_overcast else 1.0)
        cove_on = bool(spec.get("cove_lights", True))
        for obj in bpy.data.objects:
            if obj.name.startswith("SkylightCoveWash_"):
                obj.hide_render = not cove_on
                obj.hide_viewport = not cove_on
        scene.view_settings.exposure = spec["exposure"]
        with contextlib.suppress(AttributeError, TypeError, ValueError):
            scene.view_settings.look = spec["look"]
        with contextlib.suppress(AttributeError, TypeError, ValueError):
            scene.view_settings.use_white_balance = True
            scene.view_settings.white_balance_temperature = spec["wb_temp"]
            scene.view_settings.white_balance_tint = spec["wb_tint"]

        out_png = out_dir / spec["filename"]
        scene.render.filepath = str(out_png)

        t0 = time.perf_counter()
        bpy.ops.render.render(write_still=True)
        dt = time.perf_counter() - t0

        elev_deg = math.degrees(elev_rad)
        az_deg = math.degrees(az_rad)
        true_az_deg = (az_deg + mab.REF_NORTH_CW_DEG) % 360.0
        print(
            f"[render] Shot {sid} ({spec['kind']}, {spec['width']}x{spec['height']}, "
            f"samples={args.samples}, lights={args.lights}, trees={args.trees}, "
            f"sky={spec['sky_mode']}, cove={spec['cove_lights']}) -> {out_png.name} "
            f"| doy={spec['doy']:.0f} hr={spec['hour']:.2f} alt={elev_deg:.1f} deg "
            f"model_az={az_deg:.1f} deg true_az={true_az_deg:.1f} deg exp={spec['exposure']:+.2f} "
            f"wb={spec['wb_temp']:.0f}K | {dt:.1f}s",
            flush=True,
        )

        manifest_data[sid] = {
            "id": sid,
            "shot": spec["shot"],
            "name": spec["name"],
            "kind": spec["kind"],
            "site_mode": site_mode,
            "photo": spec["photo"],
            "render": str(out_png),
            "width": spec["width"],
            "height": spec["height"],
            "samples": args.samples,
            "look": scene.view_settings.look,
            "wb_temp": spec["wb_temp"],
            "wb_tint": spec["wb_tint"],
            "lights": args.lights,
            "trees": args.trees,
            "doy": spec["doy"],
            "hour": spec["hour"],
            "sun_alt_deg": round(elev_deg, 2),
            "sun_model_az_deg": round(az_deg, 2),
            "sun_true_az_deg": round(true_az_deg, 2),
            "exposure": spec["exposure"],
            "render_sec": round(dt, 2),
        }

    manifest_path.write_text(json.dumps(manifest_data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"[done] Total photo-match render wall time: {time.perf_counter() - total_t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
