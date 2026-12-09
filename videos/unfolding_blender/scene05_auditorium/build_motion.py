#!/usr/bin/env python3
"""Author Scene 05 — The Hidden Acoustic Room: Auditorium 327 (24.0s).

Slow, meditative architectural portrait of Alvar Aalto's Rare Book & Meeting Room 327
tucked behind the South Wing brick facade (Sheets 10-a10 & 16-a16):
  - Opens at the NW entry threshold beside the splayed fluted-concrete wall & curved
    vertical-batten birch AV Booth wall looking SE down the open 135-deg center aisle.
  - Glides effortlessly between concentric rows of Artek bent-birch woven-webbing chairs
    beneath the floating dark-hemlock slatted acoustic ceiling canopy & 9 white flat-ring pendants.
  - Curves around the black grand piano & birch lectern to study the 18-band cantilevered
    horizontal-slat acoustic stage shell flaring overhead, finishing gently upward into the canopy.

Usage:
  uv run --offline --no-project python3 videos/unfolding_blender/scene05_auditorium/build_motion.py
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

FT_TO_M = 0.3048
Z_LOBBY = 1.3333333333 * FT_TO_M  # +0.4064 m
OUT_PATH = Path(__file__).resolve().parent / "motion.json"


def eye_target_to_orbit(
    eye_ft: tuple[float, float, float],
    look_ft: tuple[float, float, float],
    nodal_dist_m: float = 0.85,
) -> dict[str, float]:
    ex, ey, ez = eye_ft[0] * FT_TO_M, eye_ft[1] * FT_TO_M, eye_ft[2]
    lx, ly, lz = look_ft[0] * FT_TO_M, look_ft[1] * FT_TO_M, look_ft[2]
    vx, vy, vz = lx - ex, ly - ey, lz - ez
    vlen = math.sqrt(vx * vx + vy * vy + vz * vz)
    ux, uy, uz = vx / vlen, vy / vlen, vz / vlen
    dist = min(float(nodal_dist_m), vlen * 0.85)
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
            "eye": (24.5, -32.2, Z_LOBBY + 1.56),
            "look": (52.5, -52.0, Z_LOBBY + 1.96),
            "fov": 56.0,
            "doy": 264,
            "hour": 10.5,
            "exposure": 0.96,
            "beat": "1. Hidden Acoustic Chamber",
            "comment": "Entering Auditorium 327 from the NW fluted-concrete threshold looking down the open center aisle toward the flared wood stage shell",
        },
        {
            "t": 6.0,
            "eye": (31.0, -37.5, Z_LOBBY + 1.62),
            "look": (54.5, -52.8, Z_LOBBY + 2.10),
            "fov": 55.0,
            "doy": 264,
            "hour": 10.52,
            "exposure": 0.94,
            "beat": "2. Center Aisle & Pendants",
            "comment": "Serene forward glide between concentric Artek bent-birch chairs beneath Aalto's floating slatted canopy & 9 white flat-ring luminaires",
        },
        {
            "t": 12.0,
            "eye": (38.2, -35.2, Z_LOBBY + 1.72),
            "look": (53.2, -51.8, Z_LOBBY + 1.98),
            "fov": 54.0,
            "doy": 264,
            "hour": 10.54,
            "exposure": 0.92,
            "beat": "3. Curved Birch Wall & Piano",
            "comment": "Gentle arc past the sweeping vertical-batten AV Booth wall framing the black grand piano, birch lectern & stage dais",
        },
        {
            "t": 18.0,
            "eye": (43.2, -40.2, Z_LOBBY + 1.62),
            "look": (56.8, -54.8, Z_LOBBY + 2.18),
            "fov": 54.0,
            "doy": 264,
            "hour": 10.56,
            "exposure": 0.94,
            "beat": "4. Flared Acoustic Stage Shell",
            "comment": "Intimate study of Aalto's 18-band cantilevered horizontal-slat wooden trumpet reflector crowning the quarter-circle stage",
        },
        {
            "t": 24.0,
            "eye": (44.8, -42.5, Z_LOBBY + 1.54),
            "look": (40.5, -38.0, Z_LOBBY + 3.45),
            "fov": 56.0,
            "doy": 264,
            "hour": 10.58,
            "exposure": 0.90,
            "beat": "5. Floating Canopy & Rings",
            "comment": "Quiet upward exhale resting on the glowing flat-ring stem pendants suspended through the sculpted dark-hemlock acoustic ceiling",
        },
    ]

    keyframes = []
    for b in beats:
        orb = eye_target_to_orbit(b["eye"], b["look"], nodal_dist_m=0.85)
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

    return {
        "prefix": "scene05_auditorium",
        "title": "Scene 05 — The Hidden Acoustic Room: Auditorium 327 (24s)",
        "width": 2560,
        "height": 1440,
        "fps": 30,
        "duration_sec": 24.0,
        "lights": "day_all",
        "lights_boost": 1.35,
        "exposure_mode": "keyframed",
        "hideLayers": ["0_Regulating_Grid"],
        "keyframes": keyframes,
    }


def main() -> int:
    spec = build_spec()
    OUT_PATH.write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")
    print(f"[scene05] wrote {OUT_PATH} ({len(spec['keyframes'])} beats, {spec['duration_sec']}s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
