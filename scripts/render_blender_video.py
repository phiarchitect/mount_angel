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

import bmesh
import bpy
from mathutils import Vector

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
for _p in (str(SCRIPT_DIR), str(REPO_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import blender_section_fx as sfx
import blender_unfolding_fx as ufx
import render_blender_cycles as mab

FT_TO_M = 0.3048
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
    sub = [k for k in kfs if isinstance(k.get(prop), (int, float)) and not isinstance(k.get(prop), bool)]
    if not sub:
        return fallback
    return eval_pchip([float(k["t"]) for k in sub], [float(k[prop]) for k in sub], t)


def sample_step(kfs: list[dict], prop: str, fallback, t: float):
    val = fallback
    for k in kfs:
        if float(k["t"]) <= t + 1e-5 and prop in k:
            val = k[prop]
    return val


def _smooth01(a: float, b: float, x: float) -> float:
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3.0 - 2.0 * t)


def _compute_auto_bones_exposure(elev_deg: float, pitch: float, dist: float, sec_mode: str) -> float:
    """Nishita sky auto-exposure with shaded-underside & Section-Match skylight compensation."""
    u_sm = _smooth01(4.0, 40.0, elev_deg)
    base = -0.35 * (1.0 - u_sm) + (-1.60) * u_sm
    up_pitch = _smooth01(-0.02, -0.22, pitch)
    up_dist = _smooth01(22.0, 9.0, dist)
    boost_up = 2.85 * up_pitch * up_dist
    boost_sec = 0.55 if sec_mode.lower() == "radial" else 0.0
    return base + boost_up + boost_sec


def _sample_unfolding_dict(cfg: dict, kfs: list[dict], t_sec: float) -> dict:
    if not ufx.motion_uses_unfolding(cfg):
        return {}
    clad_mode = str(sample_step(kfs, "cladMode", str(cfg.get("cladMode", "off")), t_sec))
    clad_d_default = float(cfg.get("cladD", 0.0 if clad_mode.lower() == "radial" else 1000.0))
    return {
        "bareHill": bool(sample_step(kfs, "bareHill", bool(cfg.get("bareHill", False)), t_sec)),
        "structureOnly": bool(sample_step(kfs, "structureOnly", bool(cfg.get("structureOnly", False)), t_sec)),
        "structureMode": str(sample_step(kfs, "structureMode", str(cfg.get("structureMode", "")), t_sec)),
        "preserveSite": bool(sample_step(kfs, "preserveSite", bool(cfg.get("preserveSite", False)), t_sec)),
        "buildClipZ": float(sample_prop(kfs, "buildClipZ", float(cfg.get("buildClipZ", 1000.0)), t_sec)),
        "cladMode": clad_mode,
        "cladD": float(sample_prop(kfs, "cladD", clad_d_default, t_sec)),
        "cladFlip": float(sample_step(kfs, "cladFlip", float(cfg.get("cladFlip", 1.0)), t_sec)),
        "cladDeg": float(sample_prop(kfs, "cladDeg", float(cfg.get("cladDeg", 0.0)), t_sec)),
        "regActive": bool(sample_step(kfs, "regActive", bool(cfg.get("regActive", False)), t_sec)),
        "regAlpha": float(sample_prop(kfs, "regAlpha", float(cfg.get("regAlpha", 0.0)), t_sec)),
        "regWp": float(sample_prop(kfs, "regWp", float(cfg.get("regWp", 0.0)), t_sec)),
        "regSweepDeg": float(sample_prop(kfs, "regSweepDeg", float(cfg.get("regSweepDeg", 30.0)), t_sec)),
        "regArc": float(sample_prop(kfs, "regArc", float(cfg.get("regArc", 0.0)), t_sec)),
        "regDrape": float(sample_prop(kfs, "regDrape", float(cfg.get("regDrape", 1.0)), t_sec)),
    }


def _sample_section_dict(cfg: dict, kfs: list[dict], t_sec: float) -> dict:
    if not sfx.motion_uses_section_or_heliodon(cfg):
        return {}
    has_sec_alias = any("secMode" in k for k in kfs) or "secMode" in cfg
    sec_mode_key = "secMode" if has_sec_alias else "sectionMode"
    sec_d_key = "secD" if (any("secD" in k for k in kfs) or "secD" in cfg) else "sectionD"
    sec_flip_key = "secFlip" if (any("secFlip" in k for k in kfs) or "secFlip" in cfg) else "sectionFlip"
    sec_radial_deg = float(sample_prop(kfs, "secRadialDeg", float(cfg.get("secRadialDeg", 90.0)), t_sec))
    return {
        "sectionMode": str(sample_step(kfs, sec_mode_key, str(cfg.get(sec_mode_key, "off")), t_sec)),
        "sectionD": float(sample_prop(kfs, sec_d_key, float(cfg.get(sec_d_key, 1000.0)), t_sec)),
        "sectionFlip": float(sample_step(kfs, sec_flip_key, float(cfg.get(sec_flip_key, 1.0)), t_sec)),
        "secRadialDeg": sec_radial_deg,
        "pocheTone": str(sample_step(kfs, "pocheTone", str(cfg.get("pocheTone", "terracotta")), t_sec)),
        "secOverlayId": str(sample_step(kfs, "secOverlayId", str(cfg.get("secOverlayId", "off")), t_sec)),
        "secOverlayAlpha": float(sample_prop(kfs, "secOverlayAlpha", float(cfg.get("secOverlayAlpha", 0.0)), t_sec)),
        "secOverlayDeg": float(sample_prop(kfs, "secOverlayDeg", float(cfg.get("secOverlayDeg", sec_radial_deg)), t_sec)),
        "sunCaster": str(sample_step(kfs, "sunCaster", str(cfg.get("sunCaster", "envelope")), t_sec)),
        "heliodon": bool(sample_step(kfs, "heliodon", bool(cfg.get("heliodon", False)), t_sec)),
        "treeMode": str(sample_step(kfs, "treeMode", str(cfg.get("treeMode", "solid")), t_sec)),
    }


def _sample_lights_schedule(cfg: dict, t_sec: float) -> dict[str, float]:
    """Sample optional per-group interior light energy schedule (`ceiling`, `carrel`, `fixtures`)."""
    sched = cfg.get("lights_schedule")
    if not isinstance(sched, dict) or not sched:
        return {}
    out: dict[str, float] = {}
    for grp in ("ceiling", "carrel", "fixtures"):
        pts = sched.get(grp)
        if isinstance(pts, list) and pts:
            ts = [float(p[0]) for p in pts]
            ys = [float(p[1]) for p in pts]
            out[grp] = max(0.0, eval_pchip(ts, ys, t_sec))
    return out


def evaluate_clip_trajectory(
    motion_path: Path,
    t_start: float | None,
    t_end: float | None,
    n_frames: int,
    exposure_mode: str,
) -> tuple[dict, list[dict]]:
    """Sample `n_frames` deterministic poses (camera + sun + exposure + doors) along a motion.json."""
    with open(motion_path, "r", encoding="utf-8") as fh:
        cfg = json.load(fh)
    kfs = prepare_keyframes(cfg.get("keyframes", []))
    t_min_kf = float(kfs[0]["t"]) if kfs else 0.0
    t_max_kf = float(kfs[-1]["t"]) if kfs else float(cfg.get("duration_sec", 28.0))
    t0 = max(t_min_kf, t_start) if t_start is not None else t_min_kf
    t1 = min(t_max_kf, t_end) if t_end is not None else t_max_kf
    door_channels = [str(d["channel"]) for d in cfg.get("doors", []) if "channel" in d]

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

        doors_state = {
            ch: max(0.0, min(1.0, sample_prop(kfs, ch, 0.0, t_sec)))
            for ch in door_channels
        }
        unfolding_state = _sample_unfolding_dict(cfg, kfs, t_sec)
        section_state = _sample_section_dict(cfg, kfs, t_sec)

        if exposure_mode == "keyframed":
            exposure = sample_prop(kfs, "exposure", 0.0, t_sec)
        elif exposure_mode == "auto_bones":
            exposure = _compute_auto_bones_exposure(
                elev_deg,
                pitch,
                dist,
                str(section_state.get("sectionMode", "off")),
            )
        elif exposure_mode == "exterior_auto":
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

        lights_groups = _sample_lights_schedule(cfg, t_sec)
        star_boost = float(sample_prop(kfs, "starBoost", float(cfg.get("star_boost", 1.0)), t_sec))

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
                "doors": doors_state,
                "unfolding": unfolding_state,
                "section": section_state,
                "lights_groups": lights_groups,
                "star_boost": star_boost,
            }
        )
    return cfg, samples


def extract_hinged_doors(scene: bpy.types.Scene, door_specs: list[dict]) -> list[dict]:
    """Split physical door-leaf triangles from static layer meshes into hinged Blender objects."""
    if not door_specs:
        return []

    door_col = bpy.data.collections.get("Doors_Animated")
    if door_col is None:
        door_col = bpy.data.collections.new("Doors_Animated")
        scene.collection.children.link(door_col)

    rigs: list[dict] = []
    for spec in door_specs:
        x0 = float(spec["x_min_ft"]) * FT_TO_M
        x1 = float(spec["x_max_ft"]) * FT_TO_M
        y0 = float(spec["y_min_ft"]) * FT_TO_M
        y1 = float(spec["y_max_ft"]) * FT_TO_M
        z0 = float(spec["z_min_m"])
        z1 = float(spec["z_max_m"])
        hx = float(spec["hinge_ft"][0]) * FT_TO_M
        hy = float(spec["hinge_ft"][1]) * FT_TO_M
        hinge_origin = Vector((hx, hy, z0))

        hinge_obj = bpy.data.objects.new(spec["name"], None)
        hinge_obj.empty_display_type = "ARROWS"
        hinge_obj.empty_display_size = 0.25
        hinge_obj.location = hinge_origin
        door_col.objects.link(hinge_obj)

        total_extracted = 0
        layer_prefix = str(spec["source_layer"])
        for suffix in ("_Opaque", "_Glass"):
            src_obj = bpy.data.objects.get(f"{layer_prefix}{suffix}")
            if src_obj is None or src_obj.type != "MESH":
                continue

            src_bm = bmesh.new()
            src_bm.from_mesh(src_obj.data)
            src_bm.faces.ensure_lookup_table()

            hit_faces = []
            for f in src_bm.faces:
                # Require ALL vertices of a triangle to lie inside the door-leaf volume so
                # full-width thresholds, transom bars, and adjacent mullions are never clipped.
                if not all(
                    x0 <= v.co.x <= x1 and y0 <= v.co.y <= y1 and z0 <= v.co.z <= z1
                    for v in f.verts
                ):
                    continue
                c = f.calc_center_median()
                # Reject any coplanar inward-facing side cap belonging to an adjacent static jamb mullion
                if (c.x > x1 - 0.005 and f.normal.x < -0.5) or (c.x < x0 + 0.005 and f.normal.x > 0.5):
                    continue
                hit_faces.append(f)

            if not hit_faces:
                src_bm.free()
                continue

            dst_bm = bmesh.new()
            vert_map: dict[int, bmesh.types.BMVert] = {}
            for f in hit_faces:
                new_verts = []
                for v in f.verts:
                    if v.index not in vert_map:
                        vert_map[v.index] = dst_bm.verts.new(v.co - hinge_origin)
                    new_verts.append(vert_map[v.index])
                try:
                    nf = dst_bm.faces.new(new_verts)
                    nf.material_index = f.material_index
                    nf.smooth = f.smooth
                except ValueError:
                    pass

            bmesh.ops.delete(src_bm, geom=hit_faces, context="FACES")
            loose_verts = [v for v in src_bm.verts if not v.link_faces]
            if loose_verts:
                bmesh.ops.delete(src_bm, geom=loose_verts, context="VERTS")
            src_bm.to_mesh(src_obj.data)
            src_obj.data.update()
            src_bm.free()

            part_name = f"{spec['name']}{suffix}"
            dst_mesh = bpy.data.meshes.new(part_name)
            dst_bm.to_mesh(dst_mesh)
            dst_bm.free()
            for mat in src_obj.data.materials:
                dst_mesh.materials.append(mat)
            dst_mesh.update()

            part_obj = bpy.data.objects.new(part_name, dst_mesh)
            part_obj.parent = hinge_obj
            if suffix == "_Opaque":
                part_obj.shadow_terminator_geometry_offset = 0.08
                part_obj.shadow_terminator_shading_offset = 0.05
            door_col.objects.link(part_obj)
            total_extracted += len(hit_faces)

        rigs.append(
            {
                "name": spec["name"],
                "channel": str(spec["channel"]),
                "hinge": hinge_obj,
                "max_angle_rad": math.radians(float(spec.get("max_angle_deg", 92.0))),
                "extracted_faces": total_extracted,
            }
        )
        print(
            f"[door] {spec['name']}: extracted {total_extracted} faces, "
            f"hinge=({hx:.3f}, {hy:.3f}, {z0:.3f}m), max={spec.get('max_angle_deg', 92.0)} deg",
            flush=True,
        )

    return rigs


def apply_door_angles(door_rigs: list[dict], doors_state: dict[str, float], frame: int | None = None) -> None:
    """Apply door-swing angles (`0..1 -> 0..max_angle_rad` around local +Z) and optionally keyframe."""
    for rig in door_rigs:
        open_frac = max(0.0, min(1.0, float(doors_state.get(rig["channel"], 0.0))))
        hinge = rig["hinge"]
        hinge.rotation_euler = (0.0, 0.0, open_frac * rig["max_angle_rad"])
        if frame is not None:
            hinge.keyframe_insert(data_path="rotation_euler", frame=frame)


def configure_render_engine(
    scene: bpy.types.Scene,
    *,
    engine: str,
    width: int,
    height: int,
    samples: int,
    adaptive_threshold: float,
    device: str,
    site_mode: str = "legacy",
) -> None:
    """Configure Cycles (OptiX/CUDA/CPU), Workbench, or EEVEE for fast pre-viz or final QHD renders."""
    eff_thresh = min(adaptive_threshold, 0.025) if site_mode == "broad_lidar" else adaptive_threshold
    mab.configure_cycles(
        scene,
        width,
        height,
        samples,
        adaptive_threshold=eff_thresh,
        diffuse_bounces=4,
        max_bounces=6,
        transparent_max_bounces=32,
        device=device,
    )
    scene.cycles.glossy_bounces = 2
    if site_mode == "broad_lidar":
        # Temporal anti-flicker profile for outdoor broad-site animations:
        # animated deterministic seed + deeper min samples + Blackman-Harris filter
        # prevents louver/brick shimmer and screen-locked OIDN crawl across frames.
        scene.cycles.use_animated_seed = True
        scene.cycles.adaptive_min_samples = min(samples, max(16, samples // 2))
        scene.cycles.pixel_filter_type = "BLACKMAN_HARRIS"
        scene.cycles.filter_width = 1.65
    else:
        scene.cycles.adaptive_min_samples = min(8, samples)

    if engine == "workbench":
        scene.render.engine = "BLENDER_WORKBENCH"
        scene.display.shading.light = "STUDIO"
        scene.display.shading.color_type = "MATERIAL"
        scene.display.shading.show_shadows = True
        scene.display.shading.show_cavity = True
    elif engine == "eevee":
        scene.render.engine = "BLENDER_EEVEE"
        if hasattr(scene, "eevee") and hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = max(8, samples)


def bake_clip_keyframes(
    scene: bpy.types.Scene,
    cam_obj: bpy.types.Object,
    sky_nodes,
    samples: list[dict],
    *,
    bake_world: bool = True,
    door_rigs: list[dict] | None = None,
) -> None:
    """Bake per-frame camera + doors + optional sky/exposure keyframes onto Blender's timeline."""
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

        if door_rigs:
            apply_door_angles(door_rigs, smp.get("doors", {}), frame=f)

        if bake_world:
            for sn in sky_nodes:
                sn.sun_elevation = smp["elev_rad"]
                sn.sun_rotation = smp["az_rad"]
                sn.keyframe_insert(data_path="sun_elevation", frame=f)
                sn.keyframe_insert(data_path="sun_rotation", frame=f)
            scene.view_settings.exposure = smp["exposure"]
            scene.view_settings.keyframe_insert(data_path="exposure", frame=f)


def encode_clip_mp4(clip_dir: Path, out_dir: Path, fps: float = 12.0, suffix: str = "") -> Path | None:
    """Encode rendered PNG frame sequence (including strided progressive waves) into H.264 MP4."""
    frames_dir = clip_dir / "frames"
    frames = sorted(frames_dir.glob("frame_*.png"))
    if not frames:
        return None

    mp4_name = f"{clip_dir.name}{suffix}.mp4"
    mp4_path = out_dir / mp4_name
    cmd = [
        "ffmpeg",
        "-y",
        "-framerate",
        f"{fps:.4f}",
        "-pattern_type",
        "glob",
        "-i",
        str(frames_dir / "frame_*.png"),
        "-r",
        "30",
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
    print(f"[mp4] {mp4_path} ({len(frames)} frames @ {fps:.2f} src fps -> 30fps, {mp4_mb:.2f} MB)", flush=True)
    return mp4_path


# =============================================================================
# CLI ENTRYPOINT
# =============================================================================


def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(
        description="Render animated Mount Angel PCHIP choreography clips in Blender 5.2 (Cycles/Workbench/EEVEE)."
    )
    parser.add_argument("--motion-json", type=Path, default=None, help="Path to a motion.json choreography file")
    parser.add_argument("--clips", default="B,C", help="Legacy comma-separated clip keys (A,B,C) when --motion-json is omitted")
    parser.add_argument("--engine", default="cycles", choices=["cycles", "workbench", "eevee"], help="Blender render engine")
    parser.add_argument("--device", default="auto", choices=["auto", "optix", "cuda", "cpu"], help="Cycles compute device")
    parser.add_argument("--width", type=int, default=960, help="Frame width")
    parser.add_argument("--height", type=int, default=540, help="Frame height")
    parser.add_argument("--samples", type=int, default=24, help="Cycles adaptive max samples per frame")
    parser.add_argument("--adaptive-threshold", type=float, default=0.04, help="Cycles adaptive noise threshold")
    parser.add_argument("--trees", default="hero", choices=["hero", "cards", "maquette", "off"], help="Campus tree mode")
    parser.add_argument("--site-mode", default="broad_lidar", choices=["broad_lidar", "legacy"], help="Site geometry mode (default: Phase 2 broad_lidar; legacy v1.0 archived)")
    parser.add_argument("--broad-scene-dir", type=Path, default=mab.BROAD_SITE_SCENE_DIR, help="Path to compiled broad_site/scene directory")
    parser.add_argument("--frames", type=int, default=0, help="Total timeline frames for --motion-json (0 = duration*fps)")
    parser.add_argument("--stride", type=int, default=1, help="Render every Nth frame (progressive wave preview)")
    parser.add_argument("--frame-start", type=int, default=1, help="Inclusive 1-based start frame for parallel worker sharding")
    parser.add_argument("--frame-end", type=int, default=0, help="Inclusive 1-based end frame for parallel worker sharding (0 = all)")
    parser.add_argument("--keyframes-only", action="store_true", help="Render only the beat/keyframe timestamps as a fast storyboard strip")
    parser.add_argument("--resume", action="store_true", help="Skip frames already rendered on disk")
    parser.add_argument("--frames-a", type=int, default=24, help="Frame count for legacy Clip A")
    parser.add_argument("--frames-b", type=int, default=24, help="Frame count for legacy Clip B")
    parser.add_argument("--frames-c", type=int, default=24, help="Frame count for legacy Clip C")
    parser.add_argument("--fps", type=int, default=30, help="Timeline frame rate")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_VIDEO_OUT_DIR, help="Output directory")
    parser.add_argument("--encode", action="store_true", help="Encode frames to H.264 MP4 via ffmpeg")
    parser.add_argument("--skip-save", action="store_true", help="Skip saving animated .blend file")
    return parser.parse_args(argv)


def _select_render_samples(traj: list[dict], stride: int) -> list[dict]:
    """Select progressive-wave subset (`idx % stride == 0` plus final frame)."""
    if stride <= 1:
        return traj
    n = len(traj)
    return [smp for i, smp in enumerate(traj) if (i % stride == 0 or i == n - 1)]


def _evaluate_beat_stills(motion_path: Path, exposure_mode: str) -> tuple[dict, list[dict]]:
    """Evaluate exact poses at every keyframe beat timestamp for rapid storyboard inspection."""
    with open(motion_path, "r", encoding="utf-8") as fh:
        cfg = json.load(fh)
    kfs = prepare_keyframes(cfg.get("keyframes", []))
    door_channels = [str(d["channel"]) for d in cfg.get("doors", []) if "channel" in d]
    samples: list[dict] = []
    for idx, kf in enumerate(kfs):
        t_sec = float(kf["t"])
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
        doors_state = {ch: max(0.0, min(1.0, sample_prop(kfs, ch, 0.0, t_sec))) for ch in door_channels}
        unfolding_state = _sample_unfolding_dict(cfg, kfs, t_sec)
        section_state = _sample_section_dict(cfg, kfs, t_sec)
        if exposure_mode == "auto_bones":
            exposure = _compute_auto_bones_exposure(
                math.degrees(elev_rad),
                pitch,
                dist,
                str(section_state.get("sectionMode", "off")),
            )
        elif exposure_mode == "keyframed":
            exposure = sample_prop(kfs, "exposure", 0.0, t_sec)
        else:
            exposure = 0.0
        lights_groups = _sample_lights_schedule(cfg, t_sec)
        star_boost = float(sample_prop(kfs, "starBoost", float(cfg.get("star_boost", 1.0)), t_sec))
        samples.append(
            {
                "frame": idx + 1,
                "t_sec": t_sec,
                "beat": str(kf.get("beat", f"beat_{idx + 1:02d}")),
                "target": (tx, ty, tz),
                "yaw": yaw,
                "pitch": pitch,
                "dist": dist,
                "fov": fov,
                "doy": doy,
                "hour": hour,
                "elev_rad": elev_rad,
                "az_rad": az_rad,
                "elev_deg": math.degrees(elev_rad),
                "az_deg": math.degrees(az_rad),
                "exposure": exposure,
                "doors": doors_state,
                "unfolding": unfolding_state,
                "section": section_state,
                "lights_groups": lights_groups,
                "star_boost": star_boost,
            }
        )
    return cfg, samples


def main() -> None:
    args = parse_args()
    out_dir: Path = args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    anim_blend_path = out_dir / "mount_angel_video.blend"

    mab.clear_scene()
    scene = bpy.context.scene
    configure_render_engine(
        scene,
        engine=args.engine,
        width=args.width,
        height=args.height,
        samples=args.samples,
        adaptive_threshold=args.adaptive_threshold,
        device=args.device,
        site_mode=args.site_mode,
    )
    scene.render.fps = args.fps
    sky_nodes, _ = mab.setup_world_sky(scene)

    stats, lamp_instances = mab.import_mount_angel_scene(
        scene,
        tree_mode=args.trees,
        site_mode=args.site_mode,
        broad_scene_dir=args.broad_scene_dir,
    )
    print(
        f"[import] ({args.site_mode}) {stats['layers']} layers, {stats['objects']} mesh objs, "
        f"{stats['linked_instances']} linked instances, {stats['unit_boxes']} unit_boxes, "
        f"{stats['trees']} trees ({args.trees}) in {stats['import_sec']:.2f}s"
    )
    light_cols = mab.create_daytime_lighting(scene, lamp_instances)
    mab.set_lighting_mode(light_cols, mode="day_all")

    cam_col = bpy.data.collections.new("Choreography_Cameras")
    scene.collection.children.link(cam_col)

    # Build unified render job list (either single --motion-json or legacy CLIP_SPECS)
    jobs: list[dict] = []
    door_rigs: list[dict] = []
    fx_ctx: dict | None = None
    sec_ctx: dict | None = None

    if args.motion_json is not None:
        mpath = args.motion_json.resolve()
        raw_cfg = json.loads(mpath.read_text(encoding="utf-8"))
        default_exp_mode = "auto_bones" if mpath.parent.parent.name == "bones_of_light" else "keyframed"
        exp_mode = str(raw_cfg.get("exposure_mode", default_exp_mode))
        lights_mode = str(raw_cfg.get("lights", "day_all"))
        lights_boost = float(raw_cfg.get("lights_boost", 1.0))
        clip_name = str(raw_cfg.get("prefix", mpath.parent.name))
        dur = float(raw_cfg.get("duration_sec", 28.0))
        fps_cfg = int(raw_cfg.get("fps", args.fps))
        n_frames = args.frames if args.frames > 0 else max(2, round(dur * fps_cfg) + 1)

        if raw_cfg.get("doors"):
            door_rigs = extract_hinged_doors(scene, raw_cfg["doors"])
        if ufx.motion_uses_unfolding(raw_cfg):
            fx_ctx = ufx.setup_unfolding_scene(scene, mab, light_cols)
        if sfx.motion_uses_section_or_heliodon(raw_cfg):
            sec_ctx = sfx.setup_section_scene(scene, light_cols)

        if args.keyframes_only:
            _cfg, traj = _evaluate_beat_stills(mpath, exp_mode)
            clip_name = f"{clip_name}_beats"
        else:
            _cfg, traj = evaluate_clip_trajectory(mpath, None, None, n_frames, exp_mode)

        cdata = bpy.data.cameras.new(f"Cam_{clip_name}")
        cobj = bpy.data.objects.new(f"Cam_{clip_name}", cdata)
        cam_col.objects.link(cobj)
        if not args.skip_save:
            bake_clip_keyframes(scene, cobj, sky_nodes, traj, bake_world=True, door_rigs=door_rigs)
        scene.camera = cobj
        scene.frame_start = 1
        scene.frame_end = len(traj)
        scene.frame_set(1)
        jobs.append(
            {
                "name": clip_name,
                "motion_json": str(mpath),
                "lights": lights_mode,
                "lights_boost": lights_boost,
                "fps": fps_cfg,
                "duration_sec": dur,
                "traj": traj,
                "cam": cobj,
            }
        )
    else:
        clip_keys = [k.strip().upper() for k in args.clips.split(",") if k.strip()]
        frame_counts = {"A": args.frames_a, "B": args.frames_b, "C": args.frames_c}
        for key, spec in CLIP_SPECS.items():
            n_f = frame_counts[key]
            _, traj = evaluate_clip_trajectory(
                spec["motion_json"], spec["t_start"], spec["t_end"], n_f, spec["exposure_mode"]
            )
            cdata = bpy.data.cameras.new(f"Cam_{spec['name']}")
            cobj = bpy.data.objects.new(f"Cam_{spec['name']}", cdata)
            cam_col.objects.link(cobj)
            if not args.skip_save:
                bake_clip_keyframes(scene, cobj, sky_nodes, traj, bake_world=(key == "B"))
            if key == "B":
                scene.camera = cobj
                scene.frame_start = 1
                scene.frame_end = n_f
            if key in clip_keys:
                jobs.append(
                    {
                        "name": spec["name"],
                        "motion_json": str(spec["motion_json"]),
                        "lights": spec["lights"],
                        "fps": args.fps,
                        "duration_sec": float(spec["t_end"] - spec["t_start"]),
                        "traj": traj,
                        "cam": cobj,
                    }
                )
        scene.frame_set(1)

    if not args.skip_save:
        bpy.ops.wm.save_as_mainfile(filepath=str(anim_blend_path))
        mb = anim_blend_path.stat().st_size / (1024 * 1024)
        print(f"[save] Animated .blend saved: {anim_blend_path} ({mb:.2f} MB)")

    # Clear baked world/scene fcurves before manual frame loop so per-frame values never fight fcurves
    if scene.world and scene.world.node_tree and scene.world.node_tree.animation_data:
        scene.world.node_tree.animation_data_clear()
    if scene.animation_data:
        scene.animation_data_clear()
    for rig in door_rigs:
        if rig["hinge"].animation_data:
            rig["hinge"].animation_data_clear()

    summary = {}
    for job in jobs:
        cobj = job["cam"]
        scene.camera = cobj
        mab.set_lighting_mode(
            light_cols,
            mode=job["lights"],
            energy_scale=float(job.get("lights_boost", 1.0)),
        )

        clip_dir = out_dir / job["name"]
        frames_dir = clip_dir / "frames"
        frames_dir.mkdir(parents=True, exist_ok=True)

        full_traj = job["traj"]
        render_list = full_traj if args.keyframes_only else _select_render_samples(full_traj, args.stride)
        if not args.keyframes_only and (args.frame_start > 1 or args.frame_end > 0):
            f_lo = max(1, args.frame_start)
            f_hi = args.frame_end if args.frame_end > 0 else 10**9
            render_list = [s for s in render_list if f_lo <= s["frame"] <= f_hi]

        meta_path = clip_dir / "trajectory.json"
        with open(meta_path, "w", encoding="utf-8") as fh:
            json.dump(
                {
                    "name": job["name"],
                    "motion_json": job["motion_json"],
                    "engine": args.engine,
                    "width": args.width,
                    "height": args.height,
                    "samples": args.samples,
                    "stride": args.stride,
                    "total_timeline_frames": len(full_traj),
                    "rendered_frames": len(render_list),
                    "frames": render_list,
                },
                fh,
                indent=2,
            )

        t_clip0 = time.perf_counter()
        frame_times: list[float] = []
        skipped = 0
        for idx_r, smp in enumerate(render_list, start=1):
            f = smp["frame"]
            out_png = frames_dir / f"frame_{f:04d}.png"
            if args.resume and out_png.exists() and out_png.stat().st_size > 1024:
                skipped += 1
                continue

            scene.frame_set(f)
            mab.set_camera_from_orbit(
                cobj, smp["target"], smp["yaw"], smp["pitch"], smp["dist"], smp["fov"]
            )
            if door_rigs:
                apply_door_angles(door_rigs, smp.get("doors", {}))
            if fx_ctx is not None and smp.get("unfolding"):
                ufx.apply_unfolding_state(fx_ctx, smp["unfolding"])
            if sec_ctx is not None and smp.get("section"):
                sfx.apply_section_state(
                    sec_ctx,
                    smp["section"],
                    smp["doy"],
                    smp["hour"],
                    cam_eye=tuple(cobj.location),
                )
            if smp.get("lights_groups"):
                mab.set_lighting_mode(
                    light_cols,
                    mode=job["lights"],
                    group_scales=smp["lights_groups"],
                )
            for sn in sky_nodes:
                sn.sun_elevation = smp["elev_rad"]
                sn.sun_rotation = smp["az_rad"]
            mab.update_cascade_horizon_for_sun(
                scene,
                smp["elev_rad"],
                star_boost=float(smp.get("star_boost", 1.0)),
            )
            scene.view_settings.exposure = smp["exposure"]

            scene.render.filepath = str(out_png)
            tf0 = time.perf_counter()
            bpy.ops.render.render(write_still=True)
            dt = time.perf_counter() - tf0
            frame_times.append(dt)
            d_str = ""
            if smp.get("doors"):
                d_str = " doors=" + ",".join(f"{v:.2f}" for v in smp["doors"].values())
            print(
                f"[{job['name']}] [{idx_r:03d}/{len(render_list):03d}] frame_{f:04d} "
                f"(t={smp['t_sec']:5.2f}s, exp={smp['exposure']:+.2f}{d_str}) -> {dt:.2f}s",
                flush=True,
            )

        clip_dt = time.perf_counter() - t_clip0
        avg_dt = sum(frame_times) / max(1, len(frame_times))
        summary[job["name"]] = {
            "rendered": len(frame_times),
            "skipped": skipped,
            "total_in_wave": len(render_list),
            "total_sec": round(clip_dt, 1),
            "avg_sec_per_frame": round(avg_dt, 2),
        }
        print(
            f"[clip done] {job['name']}: {len(frame_times)} rendered ({skipped} resumed) in {clip_dt:.1f}s "
            f"(avg {avg_dt:.2f}s/frame)",
            flush=True,
        )
        if args.encode and not args.keyframes_only:
            eff_fps = len(list(frames_dir.glob("frame_*.png"))) / max(0.5, float(job["duration_sec"]))
            suffix = f"_s{args.stride}" if args.stride > 1 else ""
            encode_clip_mp4(clip_dir, out_dir, fps=eff_fps, suffix=suffix)

    print("[summary]", json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
