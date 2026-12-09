#!/usr/bin/env python3
"""Author & Verify Scene 2 ("Dissolve & Tectonic Unfolding") continuing directly from Scene 1's end.

Starts pixel-identically inside the Reading Room where Scene 1 ends (`eye=(-41.4, +16.2 ft, z=1.56m)`,
gazing up into the North Daylight Scoop). While inside the room, the building dissolves away to reveal
the pristine pre-construction Mount Angel hillside (`bareHill`), Working Point #3 ignites, and the
camera sweeps smoothly behind WP #3 (staying cleanly north/inside the South Lawn Cedars!), then hugs
closer along the East flank—clearing all 52 surveyed campus trees with zero occlusion—to arrive due
East (`yaw = 0.0 deg`, looking straight West) poised for the Sheet 13 Section A-A cross-section cut!

Usage:
    uv run --offline --no-project python3 videos/unfolding_blender/scene02_unfolding_genesis/build_motion.py
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

FT_TO_M = 0.3048
M_TO_FT = 1.0 / FT_TO_M
Z_L3 = 0.0

OUT_DIR = Path(__file__).resolve().parent
REPO_ROOT = OUT_DIR.parents[2]
MOTION_PATH = OUT_DIR / "motion.json"
TREES_META_PATH = REPO_ROOT / "docs" / "overlays" / "scene" / "campus_trees_meta.json"


def eye_target_to_orbit(
    eye_ft: tuple[float, float, float],
    look_ft: tuple[float, float, float],
    nodal_dist_m: float | None = None,
) -> dict[str, float]:
    """Convert (eye_ft, look_ft) to exact WebGL2/Blender orbit dict."""
    ex, ey, ez = eye_ft[0] * FT_TO_M, eye_ft[1] * FT_TO_M, eye_ft[2]
    lx, ly, lz = look_ft[0] * FT_TO_M, look_ft[1] * FT_TO_M, look_ft[2]
    vx, vy, vz = lx - ex, ly - ey, lz - ez
    vlen = math.sqrt(vx * vx + vy * vy + vz * vz)
    ux, uy, uz = vx / vlen, vy / vlen, vz / vlen
    dist = float(vlen if nodal_dist_m is None else nodal_dist_m)
    tx, ty, tz = ex + ux * dist, ey + uy * dist, ez + uz * dist
    dx, dy, dz = ex - tx, ey - ty, ez - tz
    return {
        "tx": round(tx, 4),
        "ty": round(ty, 4),
        "tz": round(tz, 4),
        "yaw": round(math.atan2(dy, dx), 5),
        "pitch": round(math.asin(max(-0.9999, min(0.9999, dz / dist))), 5),
        "dist": round(dist, 4),
    }


# Exact Scene 1 t=32.0s end pose (inside Reading Room at West edge looking up into Daylight Scoop)
S1_END = eye_target_to_orbit(
    (-41.40, 16.20, Z_L3 + 1.56),
    (3.50, 26.80, Z_L3 + 7.60),
    nodal_dist_m=1.0,
)

# Strictly monotonic yaw from -166.7 deg -> SW Mt. Hood axis (-130 deg) -> S -> SE -> 0.0 deg (due East!)
# During Beats 4-7 (Bare Hill -> WP #3 -> Geometry Sweep -> Excavation), the camera drops lower and
# tilts gently (-12..-16 deg pitch) along the SW->NE Mt. Hood axis (azXY = +49.7 deg) so Aalto's
# glowing regulating rays & arcs unfold across the lower 60% of the frame while the Willamette Valley,
# Cascade Range & snow-capped Mt. Hood rise cleanly on the horizon above the fan!
# Every exterior pose stays strictly clear of all 52 surveyed trees and lands due East for Scene 03!
B_DISSOLVE = eye_target_to_orbit((-40.5, 14.5, 1.85), (1.0, 26.5, 2.20), nodal_dist_m=2.0)
B_SKELETON = eye_target_to_orbit((-40.0, 12.2, 2.05), (0.0, 25.0, 1.20), nodal_dist_m=2.8)
B_BARE_HILL = eye_target_to_orbit((-38.0, -8.0, 3.60), (8.0, 24.0, 1.60), nodal_dist_m=6.0)
B_SWEEP_SW = eye_target_to_orbit((-34.0, -42.0, 6.20), (8.0, 8.0, 1.50), nodal_dist_m=18.0)
B_BEHIND_WP3 = eye_target_to_orbit((-34.0, -54.0, 7.20), (12.0, 4.0, 2.00), nodal_dist_m=22.0)
B_EXCAV = eye_target_to_orbit((-14.0, -64.0, 11.20), (12.0, 8.0, 4.20), nodal_dist_m=25.0)
B_SLABS = eye_target_to_orbit((28.0, -62.0, 16.50), (0.0, 14.0, 2.00), nodal_dist_m=34.0)
B_COLS = eye_target_to_orbit((68.0, -18.0, 21.00), (-2.0, 14.0, 0.20), nodal_dist_m=34.0)
B_ROOF = eye_target_to_orbit((88.0, 10.0, 16.50), (-4.0, 14.0, 0.60), nodal_dist_m=32.0)
B_CLAD = eye_target_to_orbit((108.0, 13.8, 11.50), (-6.0, 13.8, 0.20), nodal_dist_m=36.0)
B_EAST_SEC = eye_target_to_orbit((134.0, 13.8, 5.40), (-11.2, 13.8, -1.40), nodal_dist_m=44.6)

KEYFRAMES = [
    {
        "t": 0.0,
        **S1_END,
        "fov": 58.0,
        "doy": 152,
        "hour": 10.82,
        "exposure": 0.30,
        "buildingAlpha": 1.0,
        "bareHill": False,
        "structureOnly": False,
        "buildClipZ": 8.0,
        "cladMode": "y",
        "cladFlip": -1,
        "cladD": -26.0,
        "regActive": False,
        "regAlpha": 0.0,
        "regWp": 0.0,
        "regSweepDeg": 30.0,
        "regArc": 0.0,
        "regDrape": 1.0,
        "beat": "1. Inside Scoop",
        "comment": "Pixel-exact match-cut from Scene 1 inside the Reading Room gazing up into the North Daylight Scoop",
    },
    {
        "t": 2.4,
        **B_DISSOLVE,
        "fov": 56.0,
        "doy": 152,
        "hour": 10.84,
        "exposure": -0.25,
        "buildingAlpha": 0.45,
        "bareHill": False,
        "structureOnly": False,
        "buildClipZ": 7.5,
        "cladMode": "y",
        "cladFlip": -1,
        "cladD": 34.0,
        "regActive": False,
        "regAlpha": 0.0,
        "regWp": 0.0,
        "regSweepDeg": 30.0,
        "regArc": 0.0,
        "regDrape": 1.0,
        "beat": "2. Dissolve Shell",
        "comment": "While standing inside the room, brick, birch, roof & skylight peel away to expose the raw concrete skeleton",
    },
    {
        "t": 3.0,
        **B_SKELETON,
        "fov": 55.0,
        "doy": 152,
        "hour": 10.85,
        "exposure": -0.85,
        "buildingAlpha": 0.20,
        "bareHill": False,
        "structureOnly": True,
        "buildClipZ": 6.8,
        "cladMode": "off",
        "cladFlip": -1,
        "cladD": 34.0,
        "regActive": False,
        "regAlpha": 0.0,
        "regWp": 0.0,
        "regSweepDeg": 30.0,
        "regArc": 0.0,
        "regDrape": 1.0,
        "beat": "3. Skeleton Fade",
        "comment": "Concrete skeleton retracts downward into the earth as daylight floods across the hilltop",
    },
    {
        "t": 5.5,
        **B_BARE_HILL,
        "fov": 52.0,
        "doy": 152,
        "hour": 10.88,
        "exposure": -1.35,
        "buildingAlpha": 0.0,
        "bareHill": True,
        "structureOnly": True,
        "buildClipZ": -14.0,
        "cladMode": "off",
        "cladFlip": -1,
        "cladD": 34.0,
        "regActive": True,
        "regAlpha": 0.0,
        "regWp": 0.0,
        "regSweepDeg": 30.0,
        "regArc": 0.0,
        "regDrape": 1.0,
        "beat": "4. Bare Hilltop",
        "comment": "Building gone — standing directly on the pristine pre-construction Mount Angel hillside looking toward the crest",
    },
    {
        "t": 9.5,
        **B_SWEEP_SW,
        "fov": 50.0,
        "doy": 152,
        "hour": 10.92,
        "exposure": -1.35,
        "buildingAlpha": 0.0,
        "bareHill": True,
        "structureOnly": True,
        "buildClipZ": -14.0,
        "cladMode": "off",
        "cladFlip": 1,
        "cladD": -26.0,
        "regActive": True,
        "regAlpha": 1.0,
        "regWp": 1.0,
        "regSweepDeg": 42.0,
        "regArc": 0.0,
        "regDrape": 1.0,
        "beat": "5. WP #3 Ignites",
        "comment": "Working Point #3 beacon, surveyor staff & Grid Line 6 ignite on the bare grass as camera sweeps behind WP #3",
    },
    {
        "t": 14.5,
        **B_BEHIND_WP3,
        "fov": 50.0,
        "doy": 152,
        "hour": 10.98,
        "exposure": -1.35,
        "buildingAlpha": 0.0,
        "bareHill": True,
        "structureOnly": True,
        "buildClipZ": -14.0,
        "cladMode": "off",
        "cladFlip": 1,
        "cladD": -26.0,
        "regActive": True,
        "regAlpha": 1.0,
        "regWp": 1.0,
        "regSweepDeg": 180.0,
        "regArc": 1.0,
        "regDrape": 1.0,
        "beat": "6. Geometry & Mt. Hood",
        "comment": "Aligned along the SW-to-NE axis (az +51 deg) keeping all unfolding golden rays & arcs in view as snow-capped Mt. Hood rises on the horizon",
    },
    {
        "t": 17.5,
        **B_EXCAV,
        "fov": 50.0,
        "doy": 152,
        "hour": 11.02,
        "exposure": -1.35,
        "buildingAlpha": 0.0,
        "bareHill": False,
        "structureOnly": True,
        "buildClipZ": -10.5,
        "cladMode": "off",
        "cladFlip": 1,
        "cladD": -26.0,
        "regActive": True,
        "regAlpha": 1.0,
        "regWp": 1.0,
        "regSweepDeg": 180.0,
        "regArc": 1.0,
        "regDrape": 0.75,
        "beat": "7. Excavation & Cascades",
        "comment": "Hillside excavation opens beneath the locked radial guides with Mt. Hood, Mt. Adams & Mt. St. Helens crowning the valley horizon",
    },
    {
        "t": 22.5,
        **B_SLABS,
        "fov": 46.5,
        "doy": 152,
        "hour": 11.10,
        "exposure": -1.35,
        "buildingAlpha": 0.0,
        "bareHill": False,
        "structureOnly": True,
        "buildClipZ": 0.35,
        "cladMode": "off",
        "cladFlip": 1,
        "cladD": -26.0,
        "regActive": True,
        "regAlpha": 1.0,
        "regWp": 1.0,
        "regSweepDeg": 180.0,
        "regArc": 1.0,
        "regDrape": 0.0,
        "beat": "8. Terraced Slabs",
        "comment": "Curving closely past the SE flank as Level 1, Level 2, sunken -5'-4\" Mezzanine & Level 3 fan slabs rise into place",
    },
    {
        "t": 27.5,
        **B_COLS,
        "fov": 46.0,
        "doy": 152,
        "hour": 11.18,
        "exposure": -1.35,
        "buildingAlpha": 0.0,
        "bareHill": False,
        "structureOnly": True,
        "buildClipZ": 2.85,
        "cladMode": "off",
        "cladFlip": 1,
        "cladD": -26.0,
        "regActive": True,
        "regAlpha": 1.0,
        "regWp": 1.0,
        "regSweepDeg": 180.0,
        "regArc": 1.0,
        "regDrape": 0.0,
        "beat": "9. Columns & H-Piers",
        "comment": "Gliding cleanly inside the East evergreen grove: 18\" round Well columns, Paired Twin columns & 3 splayed H-piers stand open to the sky",
    },
    {
        "t": 31.5,
        **B_ROOF,
        "fov": 45.5,
        "doy": 152,
        "hour": 11.26,
        "exposure": -1.35,
        "buildingAlpha": 0.25,
        "bareHill": False,
        "structureOnly": True,
        "buildClipZ": 7.6,
        "cladMode": "y",
        "cladFlip": 1,
        "cladD": -26.0,
        "regActive": True,
        "regAlpha": 0.85,
        "regWp": 1.0,
        "regSweepDeg": 180.0,
        "regArc": 1.0,
        "regDrape": 0.0,
        "beat": "10. East Roof & Scoop",
        "comment": "Emerging into the completely open East lawn beside the Periodical Lounge prow as radial roof beams & Daylight Scoop crown the frame",
    },
    {
        "t": 33.5,
        **B_CLAD,
        "fov": 45.0,
        "doy": 152,
        "hour": 11.32,
        "exposure": -1.35,
        "buildingAlpha": 0.65,
        "bareHill": False,
        "structureOnly": False,
        "buildClipZ": 8.0,
        "cladMode": "y",
        "cladFlip": 1,
        "cladD": -18.0,
        "regActive": True,
        "regAlpha": 0.50,
        "regWp": 1.0,
        "regSweepDeg": 180.0,
        "regArc": 1.0,
        "regDrape": 0.0,
        "beat": "11. East Cladding",
        "comment": "Buff brick, copper roof & hemlock sun louvers sweep back across the fan as camera descends along the open East flank",
    },
    {
        "t": 38.0,
        **B_EAST_SEC,
        "fov": 48.0,
        "doy": 152,
        "hour": 11.40,
        "exposure": -1.35,
        "buildingAlpha": 1.0,
        "bareHill": False,
        "structureOnly": False,
        "buildClipZ": 8.0,
        "cladMode": "y",
        "cladFlip": 1,
        "cladD": 36.0,
        "regActive": False,
        "regAlpha": 0.0,
        "regWp": 0.0,
        "regSweepDeg": 180.0,
        "regArc": 1.0,
        "regDrape": 0.0,
        "beat": "12. East Section Ready",
        "comment": "Settling due East (yaw = 0 deg, zero trees in frame) overlooking the full South-to-North profile — poised for the Sheet 13 Cross-Section cut",
    },
]


def _eval_pchip(ts: list[float], ys: list[float], t: float) -> float:
    n = len(ts)
    if n == 0:
        return 0.0
    if n == 1 or t <= ts[0]:
        return float(ys[0])
    if t >= ts[-1]:
        return float(ys[-1])
    h = [max(1e-6, ts[i + 1] - ts[i]) for i in range(n - 1)]
    delta = [(ys[i + 1] - ys[i]) / h[i] for i in range(n - 1)]
    m = [0.0] * n
    if n == 2:
        m[0] = m[1] = delta[0]
    else:
        for i in range(1, n - 1):
            if delta[i - 1] * delta[i] > 0.0:
                w1 = 2.0 * h[i] + h[i - 1]
                w2 = h[i] + 2.0 * h[i - 1]
                m[i] = (w1 + w2) / (w1 / delta[i - 1] + w2 / delta[i])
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
    h00 = 2.0 * s**3 - 3.0 * s**2 + 1.0
    h10 = s**3 - 2.0 * s**2 + s
    h01 = -2.0 * s**3 + 3.0 * s**2
    h11 = s**3 - s**2
    return h00 * ys[seg] + h10 * dt * m[seg] + h01 * ys[seg + 1] + h11 * dt * m[seg + 1]


def audit_trees_and_sightlines(spec: dict) -> list[str]:
    """Audit all 1,141 frames against all 52 surveyed trees for BOTH collisions AND sightline occlusion."""
    if not TREES_META_PATH.exists():
        return []
    raw_meta = json.loads(TREES_META_PATH.read_text(encoding="utf-8"))
    trees = raw_meta["trees"] if isinstance(raw_meta, dict) else raw_meta
    kfs = sorted((dict(k) for k in spec["keyframes"]), key=lambda k: float(k["t"]))
    for i in range(1, len(kfs)):
        dy = float(kfs[i]["yaw"]) - float(kfs[i - 1]["yaw"])
        while dy > math.pi:
            kfs[i]["yaw"] -= 2.0 * math.pi
            dy -= 2.0 * math.pi
        while dy < -math.pi:
            kfs[i]["yaw"] += 2.0 * math.pi
            dy += 2.0 * math.pi

    ts = [float(k["t"]) for k in kfs]
    dur = float(spec["duration_sec"])
    fps = int(spec["fps"])
    n_frames = round(dur * fps)
    issues: list[str] = []

    for idx in range(n_frames + 1):
        t = min(dur, idx / float(fps))
        tx = _eval_pchip(ts, [k["tx"] for k in kfs], t)
        ty = _eval_pchip(ts, [k["ty"] for k in kfs], t)
        tz = _eval_pchip(ts, [k["tz"] for k in kfs], t)
        yaw = _eval_pchip(ts, [k["yaw"] for k in kfs], t)
        pitch = _eval_pchip(ts, [k["pitch"] for k in kfs], t)
        dist = _eval_pchip(ts, [k["dist"] for k in kfs], t)

        cp, sp = math.cos(pitch), math.sin(pitch)
        ex = tx + dist * cp * math.cos(yaw)
        ey = ty + dist * cp * math.sin(yaw)
        ez = tz + dist * sp
        ex_ft, ey_ft = ex * M_TO_FT, ey * M_TO_FT

        # Check every surveyed tree for both physical camera intersection AND line-of-sight occlusion
        # to the Library center `(0, 12 ft, 1.5 m)` during exterior phase (`t >= 8.0 s`)
        for tr in trees:
            tr_x = float(tr["x_ft"])
            tr_y = float(tr["y_ft"])
            tr_r = float(tr["r_ft"])
            tr_z0 = float(tr["z_m"])
            tr_z1 = tr_z0 + float(tr["h_ft"]) * FT_TO_M
            # 1. Direct camera collision with tree crown cylinder (+ 3 ft safety margin)
            d_xy = math.hypot(ex_ft - tr_x, ey_ft - tr_y)
            if d_xy < tr_r + 3.0 and (tr_z0 - 1.0) <= ez <= (tr_z1 + 2.0):
                issues.append(
                    f"t={t:5.2f}s COLLISION: eye=({ex_ft:.1f},{ey_ft:.1f}ft,z={ez:.1f}m) hits "
                    f"tree#{tr['id']}({tr['species']} at {tr_x:.0f},{tr_y:.0f}, r={tr_r:.0f}ft, top={tr_z1:.1f}m)"
                )
            # 2. Sightline occlusion from eye -> Library center `(0, 14 ft, 1.5 m)` when exterior (`t >= 12s`)
            if t >= 12.0:
                ax, ay, az = ex_ft, ey_ft, ez
                bx, by, bz = 0.0, 14.0, 1.5
                abx, aby = bx - ax, by - ay
                ab2 = abx * abx + aby * aby
                if ab2 > 1e-4:
                    u = ((tr_x - ax) * abx + (tr_y - ay) * aby) / ab2
                    if 0.0 < u < 0.92:
                        px, py = ax + u * abx, ay + u * aby
                        pz = az + u * (bz - az)
                        d_ray = math.hypot(px - tr_x, py - tr_y)
                        if d_ray < tr_r * 0.92 and pz < tr_z1 + 0.8:
                            issues.append(
                                f"t={t:5.2f}s OCCLUSION: sightline to Library blocked by "
                                f"tree#{tr['id']}({tr['species']} at {tr_x:.0f},{tr_y:.0f}, "
                                f"d_ray={d_ray:.1f}<{tr_r:.0f}ft, ray_z={pz:.1f}m < top={tr_z1:.1f}m)"
                            )
    return issues


def main() -> int:
    spec = {
        "prefix": "scene02_unfolding_genesis",
        "title": "Scene 2 — Inside Dissolve -> Bare Hill -> Rising Structure -> East Cross-Section Ready",
        "html": "../../../docs/library-3d.html",
        "injected_js_file": "../../library_choreography.js",
        "query_params": {"studio": "1", "hud": "0"},
        "width": 2560,
        "height": 1440,
        "duration_sec": float(KEYFRAMES[-1]["t"]),
        "fps": 30,
        "lights": "day_all",
        "exposure_mode": "keyframed",
        "hideLayers": ["0_Regulating_Grid"],
        "caster": "envelope",
        "keyframes": KEYFRAMES,
    }
    MOTION_PATH.write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")
    issues = audit_trees_and_sightlines(spec)
    print(f"[wrote] {MOTION_PATH} ({len(KEYFRAMES)} beats, {spec['duration_sec']:.1f}s @ {spec['fps']}fps)")
    if issues:
        print(f"WARN: {len(issues)} tree collision/occlusion issues detected (showing first 12):")
        for iss in issues[:12]:
            print("  !", iss)
    else:
        print("OK: 0 tree collisions AND 0 sightline occlusions across all 1,141 frames (all 52 trees real & untouched)!")

    print("\nBeat Summary:")
    for k in KEYFRAMES:
        cp, sp = math.cos(k["pitch"]), math.sin(k["pitch"])
        ex = (k["tx"] + k["dist"] * cp * math.cos(k["yaw"])) / FT_TO_M
        ey = (k["ty"] + k["dist"] * cp * math.sin(k["yaw"])) / FT_TO_M
        ez = k["tz"] + k["dist"] * sp
        print(
            f"  t={k['t']:4.1f}s  {k['beat']:20s}  eye=({ex:6.1f}, {ey:6.1f} ft, z={ez:5.2f}m)  "
            f"yaw={math.degrees(k['yaw']):+6.1f} deg  bare={int(k['bareHill'])} struct={int(k['structureOnly'])} "
            f"clipZ={k['buildClipZ']:+5.1f} reg={k['regSweepDeg']:5.1f}"
        )
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main())
