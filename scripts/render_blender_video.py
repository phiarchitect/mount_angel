#!/usr/bin/env python3
"""
Blender 5.2.2 LTS Cycles Animated Choreography Renderer
for Alvar Aalto's Mount Angel Abbey Library (Unfolding Video Sequences).

Ports the exact Fritsch-Carlson monotonic cubic Hermite (PCHIP) choreography
interpolator from `videos/library_choreography.js`, animates both the Blender
camera (`location`, `rotation_euler`, vertical `fov`) and Blender 5.2's
`MULTIPLE_SCATTERING` Nishita sky (`sun_elevation`, `sun_rotation`, `exposure`),
swaps campus trees to Approach D linked-datablock hero trees (`--trees hero`),
bakes timeline keyframes into `renders_blender/video/mount_angel_video.blend`,
renders Cycles frame sequences, and optionally encodes H.264 MP4s (`--encode`).

Usage:
  /home/phi/.local/bin/blender-5.2 --background --python scripts/render_blender_video.py -- \
      [--clips B,C] [--width 960] [--height 540] [--samples 24] \
      [--trees hero|cards|maquette|off] [--frames-a 24] [--frames-b 24] [--frames-c 24] \
      [--fps 12] [--out-dir renders_blender/video] [--encode] [--skip-save]
"""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
import time
from pathlib import Path

import bpy

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
for _p in (str(SCRIPT_DIR), str(REPO_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import render_blender_cycles as mab

UNFOLDING_DIR = REPO_ROOT / "videos" / "unfolding"
DEFAULT_VIDEO_OUT_DIR = REPO_ROOT / "renders_blender" / "video"

CLIP_SPECS = {
    "A": {
        "name": "clipA_seg01_dawn_circuit",
        "segment": "seg01_dawn_circuit",
        "motion_json": UNFOLDING_DIR / "seg01_dawn_circuit" / "motion.json",
        "lights": "day_all",
        "exposure_mode": "exterior_auto",
        "t_start": 4.0,
        "t_end": 36.0,
        "default_frames": 24,
        "fps": 12,
    },
    "B": {
        "name": "clipB_seg07_reading_well",
        "segment": "seg07_the_reading_well",
        "motion_json": UNFOLDING_DIR / "seg07_the_reading_well" / "motion.json",
        "lights": "day_all",
        "exposure_mode": "interior_well",
        "t_start": 0.0,
        "t_end": 32.0,
        "default_frames": 24,
        "fps": 12,
    },
    "C": {
        "name": "clipC_seg08_ascent_and_dusk",
        "segment": "seg08_ascent_and_dusk",
        "motion_json": UNFOLDING_DIR / "seg08_ascent_and_dusk" / "motion.json",
        "lights": "day_all",
        "exposure_mode": "exterior_auto",
        "t_start": 11.5,
        "t_end": 28.0,
        "default_frames": 24,
        "fps": 12,
    },
}


# =============================================================================
# EXACT PORT OF `videos/library_choreography.js` PCHIP INTERPOLATOR
# =============================================================================


def prepare_keyframes(raw_kfs: list[dict]) -> list[dict]:
    """Sort keyframes by time and unwrap yaw sequence so cubic splines never spin 360 deg."""
    if not raw_kfs:
        return []
    kfs = sorted((dict(k) for k in raw_kfs), key=lambda k: float(k["t"]))
    for i in range(1, len(kfs)):
        if "yaw" in kfs[i] and "yaw" in kfs[i - 1]:
            dy = float(kfs[i]["yaw"]) - float(kfs[i - 1]["yaw"])
            while dy > math.pi:
                kfs[i]["yaw"] = float(kfs[i]["yaw"]) - 2.0 * math.pi
                dy -= 2.0 * math.pi
            while dy < -math.pi:
                kfs[i]["yaw"] = float(kfs[i]["yaw"]) + 2.0 * math.pi
                dy += 2.0 * math.pi
    return kfs


def eval_pchip(ts: list[float], ys: list[float], t: float) -> float:
    """Fritsch-Carlson Monotonic Cubic Hermite (PCHIP) 1D interpolator (zero overshoot)."""
    n = len(ts)
    if n == 0:
        return 0.0
    if n == 1 or t <= ts[0]:
        return float(ys[0])
    if t >= ts[n - 1]:
        return float(ys[n - 1])

    h = [max(1e-6, ts[i + 1] - ts[i]) for i in range(n - 1)]
    delta = [(ys[i + 1] - ys[i]) / h[i] for i in range(n - 1)]

    m = [0.0] * n
    if n == 2:
        m[0] = delta[0]
        m[1] = delta[0]
    else:
        for i in range(1, n - 1):
            if delta[i - 1] * delta[i] > 0.0:
                w1 = 2.0 * h[i] + h[i - 1]
                w2 = h[i] + 2.0 * h[i - 1]
                m[i] = (w1 + w2) / (w1 / delta[i - 1] + w2 / delta[i])
            else:
                m[i] = 0.0

        m0 = ((2.0 * h[0] + h[1]) * delta[0] - h[0] * delta[1]) / (h[0] + h[1])
        if m0 * delta[0] <= 0.0:
            m0 = 0.0
        elif delta[0] * delta[1] < 0.0 and abs(m0) > abs(3.0 * delta[0]):
            m0 = 3.0 * delta[0]
        m[0] = m0

        mn = ((2.0 * h[n - 2] + h[n - 3]) * delta[n - 2] - h[n - 2] * delta[n - 3]) / (h[n - 2] + h[n - 3])
        if mn * delta[n - 2] <= 0.0:
            mn = 0.0
        elif delta[n - 2] * delta[n - 3] < 0.0 and abs(mn) > abs(3.0 * delta[n - 2]):
            mn = 3.0 * delta[n - 2]
        m[n - 1] = mn

    seg = 0
    for i in range(n - 1):
        if ts[i] <= t <= ts[i + 1]:
            seg = i
            break

    dt = h[seg]
    s = (t - ts[seg]) / dt
    s2 = s * s
    s3 = s2 * s
    h00 = 2.0 * s3 - 3.0 * s2 + 1.0
    h10 = s3 - 2.0 * s2 + s
    h01 = -2.0 * s3 + 3.0 * s2
    h11 = s3 - s2
    return h00 * ys[seg] + h10 * dt * m[seg] + h01 * ys[seg + 1] + h11 * dt * m[seg + 1]


def sample_prop(kfs: list[dict], prop: str, fallback: float, t: float) -> float:
    sub = [k for k in kfs if isinstance(k.get(prop), (int, float))]
    if not sub:
        return fallback
    return eval_pchip([float(k["t"]) for k in sub], [float(k[prop]) for k in sub], t)


def evaluate_clip_trajectory(
    motion_path: Path,
    t_start: float,
    t_end: float,
    n_frames: int,
    exposure_mode: str,
) -> list[dict]:
    """Sample `n_frames` deterministic poses (camera + sun + smooth exposure) along a motion.json."""
    with open(motion_path, "r", encoding="utf-8") as fh:
        cfg = json.load(fh)
    kfs = prepare_keyframes(cfg.get("keyframes", []))
    t0 = max(float(kfs[0]["t"]), t_start) if kfs else t_start
    t1 = min(float(kfs[-1]["t"]), t_end) if kfs else t_end

    samples: list[dict] = []
    for idx in range(n_frames):
        frac = idx / max(1, n_frames - 1)
        t_sec = t0 + (t1 - t0) * frac

        tx = sample_prop(kfs, "tx", 0.0, t_sec)
        ty = sample_prop(kfs, "ty", 0.0, t_sec)
        tz = sample_prop(kfs, "tz", 0.0, t_sec)
        yaw = sample_prop(kfs, "yaw", 0.0, t_sec)
        pitch = sample_prop(kfs, "pitch", 0.1, t_sec)
        dist = sample_prop(kfs, "dist", 20.0, t_sec)
        fov = sample_prop(kfs, "fov", 45.0, t_sec)
        doy = sample_prop(kfs, "doy", 172.0, t_sec)
        hour = sample_prop(kfs, "hour", 10.0, t_sec)

        elev_rad, az_rad = mab.solar_angles_at(doy, hour)
        elev_deg = math.degrees(elev_rad)
        az_deg = math.degrees(az_rad)

        if exposure_mode == "exterior_auto":
            u = max(0.0, min(1.0, (elev_deg - 4.0) / 36.0))
            u_sm = u * u * (3.0 - 2.0 * u)
            exposure = -0.35 * (1.0 - u_sm) + (-1.75) * u_sm
        else:
            if frac <= 0.55:
                u = frac / 0.55
                exposure = 0.50 + 0.18 * (u * u * (3.0 - 2.0 * u))
            else:
                u = (frac - 0.55) / 0.45
                exposure = 0.68 - 0.30 * (u * u * (3.0 - 2.0 * u))

        samples.append(
            {
                "frame": idx + 1,
                "t_sec": t_sec,
                "target": (tx, ty, tz),
                "yaw": yaw,
                "pitch": pitch,
                "dist": dist,
                "fov": fov,
                "doy": doy,
                "hour": hour,
                "elev_rad": elev_rad,
                "az_rad": az_rad,
                "elev_deg": elev_deg,
                "az_deg": az_deg,
                "exposure": exposure,
            }
        )
    return samples


def bake_clip_keyframes(
    scene: bpy.types.Scene,
    cam_obj: bpy.types.Object,
    sky_nodes,
    samples: list[dict],
    *,
    bake_world: bool = True,
) -> None:
    """Bake per-frame camera + optional sky/exposure keyframes onto Blender's timeline."""
    prev_euler = None
    for smp in samples:
        f = smp["frame"]
        scene.frame_set(f)
        _, euler = mab.set_camera_from_orbit(
            cam_obj,
            smp["target"],
            smp["yaw"],
            smp["pitch"],
            smp["dist"],
            smp["fov"],
        )
        if prev_euler is not None:
            euler.make_compatible(prev_euler)
            cam_obj.rotation_euler = euler
        prev_euler = euler.copy()

        cam_obj.keyframe_insert(data_path="location", frame=f)
        cam_obj.keyframe_insert(data_path="rotation_euler", frame=f)
        cam_obj.data.keyframe_insert(data_path="lens", frame=f)

        if bake_world:
            for sn in sky_nodes:
                sn.sun_elevation = smp["elev_rad"]
                sn.sun_rotation = smp["az_rad"]
                sn.keyframe_insert(data_path="sun_elevation", frame=f)
                sn.keyframe_insert(data_path="sun_rotation", frame=f)
            scene.view_settings.exposure = smp["exposure"]
            scene.view_settings.keyframe_insert(data_path="exposure", frame=f)


def encode_clip_mp4(clip_dir: Path, out_dir: Path, fps: int = 12) -> Path | None:
    """Encode rendered PNG frame sequence into H.264 MP4 via ffmpeg."""
    frames_dir = clip_dir / "frames"
    frames = sorted(frames_dir.glob("frame_*.png"))
    if not frames:
        return None

    mp4_path = out_dir / f"{clip_dir.name}.mp4"
    cmd = [
        "ffmpeg",
        "-y",
        "-framerate",
        str(fps),
        "-i",
        str(frames_dir / "frame_%04d.png"),
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-crf",
        "18",
        "-movflags",
        "+faststart",
        str(mp4_path),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    mp4_mb = mp4_path.stat().st_size / (1024 * 1024)
    print(f"[mp4] {mp4_path} ({len(frames)} frames @ {fps}fps, {mp4_mb:.2f} MB)", flush=True)
    return mp4_path


# =============================================================================
# CLI ENTRYPOINT
# =============================================================================


def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(
        description="Render animated Mount Angel PCHIP choreography clips in Blender 5.2 Cycles."
    )
    parser.add_argument("--clips", default="B,C", help="Comma-separated clip keys (A,B,C)")
    parser.add_argument("--width", type=int, default=960, help="Frame width")
    parser.add_argument("--height", type=int, default=540, help="Frame height")
    parser.add_argument("--samples", type=int, default=24, help="Cycles adaptive max samples per frame")
    parser.add_argument("--trees", default="hero", choices=["hero", "cards", "maquette", "off"], help="Campus tree mode")
    parser.add_argument("--frames-a", type=int, default=24, help="Frame count for Clip A (seg01_dawn_circuit)")
    parser.add_argument("--frames-b", type=int, default=24, help="Frame count for Clip B (seg07_the_reading_well)")
    parser.add_argument("--frames-c", type=int, default=24, help="Frame count for Clip C (seg08_ascent_and_dusk)")
    parser.add_argument("--fps", type=int, default=12, help="Output frame rate")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_VIDEO_OUT_DIR, help="Output directory")
    parser.add_argument("--encode", action="store_true", help="Encode frames to H.264 MP4 via ffmpeg")
    parser.add_argument("--skip-save", action="store_true", help="Skip saving animated .blend file")
    return parser.parse_args(argv)


def main() -> None:
    args = parse_args()
    out_dir: Path = args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    anim_blend_path = out_dir / "mount_angel_video.blend"
    clip_keys = [k.strip().upper() for k in args.clips.split(",") if k.strip()]

    mab.clear_scene()
    scene = bpy.context.scene
    mab.configure_cycles(
        scene,
        args.width,
        args.height,
        args.samples,
        adaptive_threshold=0.05,
        diffuse_bounces=4,
        max_bounces=6,
        transparent_max_bounces=32,
    )
    scene.cycles.glossy_bounces = 2
    scene.cycles.adaptive_min_samples = min(12, args.samples)
    scene.render.fps = args.fps
    sky_nodes, _ = mab.setup_world_sky(scene)

    stats, lamp_instances = mab.import_mount_angel_scene(scene, tree_mode=args.trees)
    print(
        f"[import] {stats['layers']} layers, {stats['objects']} mesh objs, "
        f"{stats['linked_instances']} linked instances, {stats['unit_boxes']} unit_boxes, "
        f"{stats['trees']} trees ({args.trees}) in {stats['import_sec']:.2f}s"
    )
    light_cols = mab.create_daytime_lighting(scene, lamp_instances)
    mab.set_lighting_mode(light_cols, mode="day_all")

    cam_col = bpy.data.collections.new("Choreography_Cameras")
    scene.collection.children.link(cam_col)

    frame_counts = {"A": args.frames_a, "B": args.frames_b, "C": args.frames_c}
    trajectories: dict[str, list[dict]] = {}
    cam_objs: dict[str, bpy.types.Object] = {}

    for key, spec in CLIP_SPECS.items():
        n_f = frame_counts[key]
        traj = evaluate_clip_trajectory(
            spec["motion_json"], spec["t_start"], spec["t_end"], n_f, spec["exposure_mode"]
        )
        trajectories[key] = traj

        cdata = bpy.data.cameras.new(f"Cam_{spec['name']}")
        cobj = bpy.data.objects.new(f"Cam_{spec['name']}", cdata)
        cam_col.objects.link(cobj)
        cam_objs[key] = cobj

        bake_clip_keyframes(scene, cobj, sky_nodes, traj, bake_world=(key == "B"))

    scene.camera = cam_objs["B"]
    scene.frame_start = 1
    scene.frame_end = frame_counts["B"]
    scene.frame_set(1)

    if not args.skip_save:
        bpy.ops.wm.save_as_mainfile(filepath=str(anim_blend_path))
        mb = anim_blend_path.stat().st_size / (1024 * 1024)
        print(f"[save] Animated .blend saved: {anim_blend_path} ({mb:.2f} MB)")

    if scene.world and scene.world.node_tree and scene.world.node_tree.animation_data:
        scene.world.node_tree.animation_data_clear()
    if scene.animation_data:
        scene.animation_data_clear()

    summary = {}
    for key in clip_keys:
        if key not in CLIP_SPECS:
            continue
        spec = CLIP_SPECS[key]
        traj = trajectories[key]
        cobj = cam_objs[key]
        scene.camera = cobj
        mab.set_lighting_mode(light_cols, mode=spec["lights"])

        clip_dir = out_dir / spec["name"]
        frames_dir = clip_dir / "frames"
        frames_dir.mkdir(parents=True, exist_ok=True)

        meta_path = clip_dir / "trajectory.json"
        with open(meta_path, "w", encoding="utf-8") as fh:
            json.dump({"spec": {k: str(v) for k, v in spec.items()}, "frames": traj}, fh, indent=2)

        t_clip0 = time.perf_counter()
        frame_times: list[float] = []
        for smp in traj:
            f = smp["frame"]
            scene.frame_set(f)
            mab.set_camera_from_orbit(
                cobj, smp["target"], smp["yaw"], smp["pitch"], smp["dist"], smp["fov"]
            )
            for sn in sky_nodes:
                sn.sun_elevation = smp["elev_rad"]
                sn.sun_rotation = smp["az_rad"]
            scene.view_settings.exposure = smp["exposure"]

            out_png = frames_dir / f"frame_{f:04d}.png"
            scene.render.filepath = str(out_png)
            tf0 = time.perf_counter()
            bpy.ops.render.render(write_still=True)
            dt = time.perf_counter() - tf0
            frame_times.append(dt)
            print(
                f"[{spec['name']}] frame {f:02d}/{len(traj):02d} "
                f"(t={smp['t_sec']:4.1f}s, hr={smp['hour']:5.2f}, alt={smp['elev_deg']:4.1f} deg, "
                f"exp={smp['exposure']:+.2f}) -> {dt:.1f}s",
                flush=True,
            )

        clip_dt = time.perf_counter() - t_clip0
        avg_dt = sum(frame_times) / max(1, len(frame_times))
        summary[spec["name"]] = {
            "frames": len(traj),
            "total_sec": round(clip_dt, 1),
            "avg_sec_per_frame": round(avg_dt, 2),
        }
        print(
            f"[clip done] {spec['name']}: {len(traj)} frames in {clip_dt:.1f}s "
            f"(avg {avg_dt:.2f}s/frame)",
            flush=True,
        )
        if args.encode:
            encode_clip_mp4(clip_dir, out_dir, fps=args.fps)

    print("[summary]", json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
