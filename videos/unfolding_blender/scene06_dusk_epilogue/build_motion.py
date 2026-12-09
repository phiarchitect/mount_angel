#!/usr/bin/env python3
"""Author Scene 06 — Blue-Hour Lantern, 9 PM Compline Lights-Out & Starlight Credits (34.0s).

Bookends Scene 00's South Quad dawn arrival with an unbroken 34-second twilight-to-starlight
meditation from the North bluff:
  - 0.0–14.0s: Blue-Hour Lantern Ascent — all 3 glass tiers & the curved crescent roof skylight
    glow warmly against cobalt-lavender twilight while the Abbey hilltop silhouettes behind.
  - 16.4–20.6s: 9:00 PM Compline Lights Out — staged three-step architectural closing cadence
    (desk lamps/coves -> lower bookstacks -> final main Reading Room ceiling & skylight crown).
  - 20.6–26.8s: Lift to the Horizon — serene upward tilt tucking the silhouetted Abbey Church,
    Bell Tower, library roofline, and Douglas firs cleanly along the lower quarter as crisp
    astronomical stars emerge across the deep midnight-indigo Oregon night sky.
  - 26.8–34.0s: Starlight Credits & YouTube End-Card Canvas (~12s dark-sky runway from 22s–34s).

Usage:
  uv run --offline --no-project python3 videos/unfolding_blender/scene06_dusk_epilogue/build_motion.py
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

FT_TO_M = 0.3048
OUT_PATH = Path(__file__).resolve().parent / "motion.json"


def eye_target_to_orbit(
    eye_ft: tuple[float, float, float],
    look_ft: tuple[float, float, float],
    nodal_dist_m: float | None = None,
) -> dict[str, float]:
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


def build_spec() -> dict:
    beats = [
        {
            "t": 0.0,
            "eye": (10.0, 134.0, 6.2),
            "look": (-2.0, 16.0, -0.8),
            "fov": 46.5,
            "doy": 172,
            "hour": 19.78,
            "exposure": 0.52,
            "beat": "1. Three-Tier Lantern Glow",
            "comment": "Opening in early blue hour above the North bluff as all three warmly lit glass tiers and the crescent skylight glow from within",
        },
        {
            "t": 7.0,
            "eye": (24.0, 154.0, 12.0),
            "look": (-3.0, 13.0, -0.4),
            "fov": 46.0,
            "doy": 172,
            "hour": 19.96,
            "exposure": 0.92,
            "beat": "2. Blue-Hour Bluff Ascent",
            "comment": "Unhurried rise across the hillside as lavender-cobalt blue hour deepens and warm amber light radiates out of all 3 bookstack levels & skylight scoop",
        },
        {
            "t": 14.0,
            "eye": (46.0, 186.0, 22.0),
            "look": (-4.0, 7.0, 0.8),
            "fov": 46.5,
            "doy": 172,
            "hour": 20.18,
            "exposure": 1.24,
            "beat": "3. Sanctuary on the Hill",
            "comment": "Gaining altitude above the illuminated fan as the Abbey Church & Bell Tower silhouette against deepening twilight and first bright stars emerge",
        },
        {
            "t": 18.8,
            "eye": (56.0, 202.0, 27.5),
            "look": (-5.0, 4.0, 2.2),
            "fov": 47.0,
            "doy": 172,
            "hour": 20.36,
            "exposure": 1.32,
            "beat": "4. 8:58 PM — Lower Tiers Dim",
            "comment": "Desk lamps and lower bookstacks switch off for the night, leaving only Aalto's luminous Reading Room ceiling and curved skylight crown aglow",
        },
        {
            "t": 21.0,
            "eye": (59.0, 208.0, 29.5),
            "look": (-5.5, 2.0, 4.5),
            "fov": 47.0,
            "doy": 172,
            "hour": 20.48,
            "exposure": 1.36,
            "beat": "5. 9:00 PM — Compline Lights Out",
            "comment": "Final Reading Room ceiling and skylight lights gently extinguish as monastic silence settles over the hilltop",
        },
        {
            "t": 27.0,
            "eye": (63.0, 214.0, 33.0),
            "look": (-6.0, -14.0, 32.0),
            "fov": 47.5,
            "doy": 172,
            "hour": 20.80,
            "exposure": 1.40,
            "beat": "6. Lift to the Horizon & Stars",
            "comment": "Smooth upward lift tucking the silhouetted Abbey Church, Bell Tower, library roofline, and Douglas fir crowns along the lower quarter as stars bloom",
        },
        {
            "t": 34.0,
            "eye": (66.0, 218.0, 35.5),
            "look": (-6.5, -18.0, 43.0),
            "fov": 48.0,
            "doy": 172,
            "hour": 20.96,
            "exposure": 1.44,
            "beat": "7. Starlight Credits & End Cards",
            "comment": "Serene midnight-indigo starfield micro-drift providing a clean 12-second canvas for closing credits and YouTube end cards",
        },
    ]

    keyframes = []
    for b in beats:
        orb = eye_target_to_orbit(b["eye"], b["look"])
        keyframes.append(
            {
                "t": float(b["t"]),
                **orb,
                "fov": float(b["fov"]),
                "doy": float(b["doy"]),
                "hour": float(b["hour"]),
                "exposure": float(b["exposure"]),
                "beat": b["beat"],
                "comment": b["comment"],
            }
        )

    # Organic three-wave 9:00 PM Compline lights-out schedule (PCHIP zero-overshoot)
    lights_schedule = {
        "fixtures": [[0.0, 3.0], [16.4, 3.0], [17.0, 0.0], [34.0, 0.0]],
        "carrel": [[0.0, 3.0], [17.9, 3.0], [18.5, 0.0], [34.0, 0.0]],
        "ceiling": [[0.0, 3.0], [19.8, 3.0], [20.6, 0.0], [34.0, 0.0]],
    }

    return {
        "prefix": "scene06_dusk_epilogue",
        "title": "Scene 06 — Blue-Hour Lantern, 9 PM Lights-Out & Starlight Credits (34s)",
        "width": 2560,
        "height": 1440,
        "fps": 30,
        "duration_sec": 34.0,
        "lights": "day_all",
        "lights_boost": 3.0,
        "lights_schedule": lights_schedule,
        "star_boost": 1.15,
        "exposure_mode": "keyframed",
        "hideLayers": ["0_Regulating_Grid"],
        "keyframes": keyframes,
    }


def main() -> int:
    spec = build_spec()
    OUT_PATH.write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")
    print(f"[scene06] wrote {OUT_PATH} ({len(spec['keyframes'])} beats, {spec['duration_sec']}s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
