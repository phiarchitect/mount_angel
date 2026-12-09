#!/usr/bin/env python3
"""Author & Verify Scene 0 ("Dawn Circuit & Arrival") seamlessly landing at Scene 1's South Plaza start.

Choreography:
  1. Opens low on the Abbey Quad at golden June sunrise looking East toward the Abbey Church & 118-ft Bell Tower.
  2. Stays low across the wide-open Quad lawn curving cleanly AROUND the monumental oaks & Cedars of Lebanon
     while turning smoothly toward the Library.
  3. Rises and circles briskly around the East bluff, North cantilevered hillside & West bluff.
  4. Decelerates cleanly into a natural human walking pace (~3.5-5.0 ft/s) across the South Plaza,
     matching pixel-for-pixel into Scene 1 (`scene01_entrance` t=0.0s, left of the center canopy column).

Audits EVERY 30 fps frame against all 11 campus buildings, hillside terrain, Library envelope,
AND all 52 surveyed campus trees (trunks & spreading crowns).

Usage:
    uv run --offline --no-project python3 videos/unfolding_blender/scene00_dawn_arrival/build_motion.py
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

FT_TO_M = 0.3048
M_TO_FT = 1.0 / FT_TO_M
Z_LOBBY = 1.3333333333 * FT_TO_M  # +0.4064 m

OUT_DIR = Path(__file__).resolve().parent
REPO_ROOT = OUT_DIR.parents[2]
MOTION_PATH = OUT_DIR / "motion.json"

for _p in (str(REPO_ROOT / "videos"), str(REPO_ROOT), str(REPO_ROOT / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import check_clearance as cc
from ingetrazo_3d.components.campus_trees import CAMPUS_TREES


def eye_target_to_orbit(
    eye_ft: tuple[float, float, float],
    look_ft: tuple[float, float, float],
    nodal_dist_m: float = 1.0,
) -> dict[str, float]:
    """Convert intuitive (eye_ft, look_ft) to exact WebGL2/Blender orbit dict."""
    ex, ey, ez = eye_ft[0] * FT_TO_M, eye_ft[1] * FT_TO_M, eye_ft[2]
    lx, ly, lz = look_ft[0] * FT_TO_M, look_ft[1] * FT_TO_M, look_ft[2]
    vx, vy, vz = lx - ex, ly - ey, lz - ez
    vlen = math.sqrt(vx * vx + vy * vy + vz * vz)
    ux, uy, uz = vx / vlen, vy / vlen, vz / vlen
    dist = float(nodal_dist_m)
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


# Exact Scene 1 t=0.0s pose (South Plaza left of center canopy column)
S1_START = eye_target_to_orbit(
    (-15.0, -80.0, Z_LOBBY + 1.65),
    (-10.0, -51.5, Z_LOBBY + 1.66),
    nodal_dist_m=1.0,
)

# Author exterior beats in intuitive (eye_ft, look_ft) so camera clears every tree & building cleanly,
# then unwrap yaw continuously CCW (+2*pi full 360-deg circuit) around the Library!
# Note on yaw:
#   Looking East (+X)   -> yaw ~ +pi (3.14 rad)
#   Looking NNE (+X,+Y) -> yaw ~ +4.1 rad
#   Looking NNW (-X,+Y) -> yaw ~ +5.3 rad
#   Looking West (-X)   -> yaw ~ +6.28 rad
#   Looking South (-Y)  -> yaw ~ +7.85 rad
#   Looking East (+X)   -> yaw ~ +9.42 rad
#   Looking North (+Y)  -> yaw ~ +10.82 rad (matches S1_START yaw = -1.7453 + 4*pi!)
RAW_BEATS = [
    {
        "t": 0.0,
        "eye": (-132.0, -184.0, 3.40),
        "look": (270.0, -210.0, 14.50),
        "fov": 44.0,
        "doy": 152,
        "hour": 5.35,
        "exposure": -0.45,
        "beat": "1. Abbey Dawn",
        "comment": "Low on open Abbey Quad looking straight East: golden June sunrise glowing behind Abbey Church & 118-ft Bell Tower",
    },
    {
        "t": 4.2,
        "eye": (-42.0, -196.0, 4.10),
        "look": (85.0, -90.0, 6.20),
        "fov": 44.5,
        "doy": 152,
        "hour": 5.85,
        "exposure": -0.75,
        "beat": "2. Around Big Trees",
        "comment": "Staying low across the open Quad lawn, curving cleanly around the monumental Oaks & Cedars of Lebanon as gaze turns toward the Library",
    },
    {
        "t": 8.0,
        "eye": (64.0, -172.0, 9.20),
        "look": (-4.0, -22.0, 3.80),
        "fov": 45.0,
        "doy": 152,
        "hour": 6.60,
        "exposure": -1.05,
        "beat": "3. Turn to Library",
        "comment": "Rounding the South Lawn Cedars of Lebanon & beginning to climb, revealing Aalto's low South Entrance & pergolas in morning light",
    },
    {
        "t": 12.2,
        "eye": (175.0, -2.0, 31.50),
        "look": (2.0, 12.0, 1.50),
        "fov": 45.0,
        "doy": 152,
        "hour": 7.65,
        "exposure": -1.25,
        "beat": "4. Brisk East Bluff",
        "comment": "Briskly rising clear above Aquinas Cedar & the East conifer grove, revealing the glowing curved North Daylight Scoop",
    },
    {
        "t": 16.5,
        "eye": (24.0, 178.0, 17.50),
        "look": (-2.0, 32.0, -1.50),
        "fov": 45.0,
        "doy": 152,
        "hour": 8.80,
        "exposure": -1.30,
        "beat": "5. North Hillside",
        "comment": "Brisk North hillside hero sweep: three cantilevered buff-brick tiers, splayed H-columns, vertical hemlock louvers & valley bluff",
    },
    {
        "t": 20.8,
        "eye": (-168.0, 52.0, 26.50),
        "look": (-18.0, -8.0, 2.50),
        "fov": 45.5,
        "doy": 152,
        "hour": 9.65,
        "exposure": -1.35,
        "beat": "6. West Bluff Bank",
        "comment": "Sweeping briskly high around the West bluff clear above Anselm Hall and West Cataloging courtyard",
    },
    {
        "t": 25.0,
        "eye": (-62.0, -90.0, 6.20),
        "look": (-11.0, -52.0, 2.20),
        "fov": 46.5,
        "doy": 152,
        "hour": 10.20,
        "exposure": -1.35,
        "beat": "7. Plaza Descent",
        "comment": "Gliding down smoothly clear north of the West Cedar & east of Anselm Courtyard Oak, decelerating toward the South Entrance marquee",
    },
    {
        "t": 29.0,
        "eye": (-27.0, -84.0, 2.55),
        "look": (-10.5, -51.5, 2.08),
        "fov": 47.5,
        "doy": 152,
        "hour": 10.48,
        "exposure": -1.35,
        "beat": "8. Natural Pace",
        "comment": "Slowing to a calm human walking pace across the South Plaza, aligning left of the center canopy column",
    },
    {
        "t": 32.0,
        "eye": (-15.0, -80.0, Z_LOBBY + 1.65),
        "look": (-10.0, -51.5, Z_LOBBY + 1.66),
        "fov": 48.0,
        "doy": 152,
        "hour": 10.60,
        "exposure": -1.35,
        "beat": "9. Walk-Thru Handoff",
        "comment": "Pixel-exact match-cut landing at Scene 1 Walk-Thru start on South Plaza left of center canopy column",
    },
]


def build_keyframes() -> list[dict]:
    kfs: list[dict] = []
    prev_yaw: float | None = None
    for b in RAW_BEATS:
        # Compact nodal pivot (1.5 m -> 1.0 m at handoff) keeps eye tightly locked to the exact tree-free flight path!
        nd = 1.0 if b["t"] >= 31.9 else 1.5
        orb = eye_target_to_orbit(b["eye"], b["look"], nodal_dist_m=nd)
        y = orb["yaw"]
        if prev_yaw is None:
            # Start looking East (+pi)
            if y < 0.0:
                y += 2.0 * math.pi
        else:
            # Force strictly CCW (increasing yaw) through the 360-deg circuit
            while y < prev_yaw - 0.15:
                y += 2.0 * math.pi
            while y > prev_yaw + 2.0 * math.pi - 0.15:
                y -= 2.0 * math.pi
        prev_yaw = y
        kfs.append(
            {
                "t": b["t"],
                "tx": orb["tx"],
                "ty": orb["ty"],
                "tz": orb["tz"],
                "yaw": round(y, 5),
                "pitch": orb["pitch"],
                "dist": orb["dist"],
                "fov": b["fov"],
                "doy": b["doy"],
                "hour": b["hour"],
                "exposure": b["exposure"],
                "beat": b["beat"],
                "comment": b["comment"],
            }
        )
    return kfs


def audit_trees(spec: dict) -> list[str]:
    """Audit every 30 fps frame against all 52 surveyed campus tree trunks and crowns."""
    kfs = cc.prepare_keyframes(spec["keyframes"])
    dur = float(spec["duration_sec"])
    fps = int(spec["fps"])
    n_frames = round(dur * fps)
    issues: list[str] = []

    for idx in range(n_frames + 1):
        t = min(dur, idx / float(fps))
        tx = cc.sample_prop(kfs, "tx", 0.0, t)
        ty = cc.sample_prop(kfs, "ty", 0.0, t)
        tz = cc.sample_prop(kfs, "tz", 0.0, t)
        yaw = cc.sample_prop(kfs, "yaw", 0.0, t)
        pitch = cc.sample_prop(kfs, "pitch", 0.0, t)
        dist = cc.sample_prop(kfs, "dist", 1.5, t)

        cp, sp = math.cos(pitch), math.sin(pitch)
        ex = tx + dist * cp * math.cos(yaw)
        ey = ty + dist * cp * math.sin(yaw)
        ez = tz + dist * sp
        x_ft, y_ft = ex * M_TO_FT, ey * M_TO_FT

        for tr in CAMPUS_TREES:
            gz = cc.natural_hillside_z_m(tr.x_ft, tr.y_ft)
            z_top = gz + tr.height_ft * FT_TO_M + 1.5
            if ez > z_top:
                continue
            d_xy = math.hypot(x_ft - tr.x_ft, y_ft - tr.y_ft)
            # Crown clearance: full canopy radius + 4 ft margin above 3.5 m, tighter 8 ft trunk zone below 3.5 m
            z_rel = ez - gz
            req_r = (tr.radius_ft + 4.0) if z_rel > 3.2 else max(8.0, tr.radius_ft * 0.55)
            if d_xy < req_r:
                issues.append(
                    f"Frame {idx:04d} (t={t:5.2f}s): Eye ({x_ft:.1f}, {y_ft:.1f} ft, z={ez:.2f}m) "
                    f"hits '{tr.note}' at ({tr.x_ft:.0f}, {tr.y_ft:.0f} ft, r={tr.radius_ft:.0f}ft, h={tr.height_ft:.0f}ft) "
                    f"[d={d_xy:.1f}ft < {req_r:.1f}ft]"
                )
    return issues


def main() -> None:
    keyframes = build_keyframes()
    spec = {
        "prefix": "scene00_dawn_arrival",
        "title": "Scene 0 — Abbey Dawn, Low Quad Sweep & Brisk 360° Fly-Around Landing at Walk-Thru Start",
        "html": "../../../docs/library-3d.html",
        "injected_js_file": "../../library_choreography.js",
        "query_params": {"studio": "1", "hud": "0"},
        "width": 2560,
        "height": 1440,
        "duration_sec": float(keyframes[-1]["t"]),
        "fps": 30,
        "lights": "day_all",
        "exposure_mode": "keyframed",
        "hideLayers": ["0_Regulating_Grid"],
        "caster": "envelope",
        "keyframes": keyframes,
    }
    MOTION_PATH.write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")
    print(f"[wrote] {MOTION_PATH} ({len(keyframes)} beats, {spec['duration_sec']:.1f}s @ {spec['fps']}fps)")

    rc = cc.audit_motion_file(MOTION_PATH, interior=False)
    tree_issues = audit_trees(spec)
    if tree_issues:
        print(f"FAIL: {len(tree_issues)} tree collision frames:")
        for msg in tree_issues[:12]:
            print("  -", msg)
        sys.exit(1)
    if rc != 0:
        sys.exit(rc)

    print("OK: 0 tree collisions across all 52 surveyed campus trees!")
    print("\nBeat Summary:")
    for b, k in zip(RAW_BEATS, keyframes):
        print(
            f"  t={b['t']:4.1f}s  {b['beat']:20s}  eye=({b['eye'][0]:6.1f}, {b['eye'][1]:6.1f} ft, z={b['eye'][2]:5.2f}m)  "
            f"yaw={math.degrees(k['yaw']):+6.1f} deg  pitch={math.degrees(k['pitch']):+5.1f} deg"
        )


if __name__ == "__main__":
    main()
