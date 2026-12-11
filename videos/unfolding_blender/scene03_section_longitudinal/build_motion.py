#!/usr/bin/env python3
"""Author Scene 03 — Longitudinal Section A-A: Skylight Scoop, Floating Mezzanine & North Ascent (26.0s).

Picks up pixel-for-pixel from Scene 02 Beat 12 (`yaw = 0.0 deg`, due East looking West):
  1. Backs out only slightly (`dist 44.6 -> 47.0 m`) and slices Sheet 13 Section A-A (`X = -3.41 m`)
     with rock-steady yaw (`0.0 deg`, zero camera wagging).
  2. Glides straight UP to fill the entire 16:9 view with Aalto's 52.4-degree North Daylight Monitor
     Scoop, concave white reflector vault, indirect cove, and flaring conical skylight throats.
  3. Glides smoothly DOWN into the floating Mezzanine (`-5'-4"`), showcasing the cantilevered desk,
     white steel pipe brackets, 3-shelf curved bookwall, Level 3 mushroom lamps & sunken Reading Well.
  4. Sweeps cleanly out to the NORTH and UP while restoring the intact roof & building — arriving
     at the elevated North vantage overlooking the entire fan roof & 3D Sun Dome for Scene 04!

Usage:
  uv run --offline --no-project python3 videos/unfolding_blender/scene03_section_longitudinal/build_motion.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

OUT_PATH = Path(__file__).resolve().parent / "motion.json"


def build_spec() -> dict:
    keyframes = [
        {
            "t": 0.0,
            "tx": -3.2395,
            "ty": 4.2062,
            "tz": -1.3732,
            "yaw": 0.0,
            "pitch": 0.15246,
            "dist": 44.6,
            "fov": 48.0,
            "doy": 152,
            "hour": 11.4,
            "exposure": -1.35,
            "sectionMode": "off",
            "sectionD": 24.0,
            "sectionFlip": 1,
            "sunCaster": "envelope",
            "heliodon": False,
            "treeMode": "solid",
            "beat": "1. East Handoff",
            "comment": "Exact continuation of Scene 02 Beat 12 due East overlooking the East Lounge prow & roof lanterns",
        },
        {
            "t": 1.8,
            "tx": -3.41,
            "ty": 5.2,
            "tz": 0.2,
            "yaw": 0.04,
            "pitch": 0.04,
            "dist": 33.0,
            "fov": 45.0,
            "doy": 172,
            "hour": 12.0,
            "exposure": -0.90,
            "sectionMode": "x",
            "sectionD": 14.0,
            "sectionFlip": 1,
            "sunCaster": "envelope",
            "heliodon": False,
            "treeMode": "off",
            "beat": "2. Engage Section & Push In",
            "comment": "Push in immediately alongside the advancing longitudinal cut plane toward the Scoop",
        },
        {
            "t": 5.2,
            "tx": -3.55,
            "ty": 8.2,
            "tz": 3.65,
            "yaw": 0.26,
            "pitch": -0.02,
            "dist": 15.0,
            "fov": 45.0,
            "doy": 172,
            "hour": 12.0,
            "exposure": -0.28,
            "sectionMode": "x",
            "sectionD": -3.41,
            "sectionFlip": 1,
            "sunCaster": "envelope",
            "heliodon": False,
            "treeMode": "off",
            "beat": "3. Section A-A Cut Arrival",
            "comment": "Cut lands at Sheet 13 X = -3.41 m already closing toward Aalto's 52.4-deg North Daylight Scoop",
        },
        {
            "t": 8.5,
            "tx": -3.75,
            "ty": 9.6,
            "tz": 4.50,
            "yaw": 0.48,
            "pitch": -0.06,
            "dist": 6.8,
            "fov": 47.0,
            "doy": 172,
            "hour": 12.0,
            "exposure": -0.12,
            "sectionMode": "x",
            "sectionD": -3.41,
            "sectionFlip": 1,
            "sunCaster": "envelope",
            "heliodon": False,
            "treeMode": "off",
            "beat": "4. Tight Into Scoop Vault",
            "comment": "Up close under the North Daylight Scoop reflector curve, recessed light cove, and conical lanterns",
        },
        {
            "t": 12.2,
            "tx": -4.35,
            "ty": 9.3,
            "tz": 4.40,
            "yaw": 0.70,
            "pitch": -0.07,
            "dist": 6.2,
            "fov": 47.0,
            "doy": 172,
            "hour": 12.2,
            "exposure": -0.10,
            "sectionMode": "x",
            "sectionD": -3.41,
            "sectionFlip": 1,
            "sunCaster": "envelope",
            "heliodon": False,
            "treeMode": "off",
            "beat": "5. Inside Scoop Crescent",
            "comment": "Intimate linger deep inside the concave white plaster reflector & radial skylight mullions",
        },
        {
            "t": 15.6,
            "tx": -3.65,
            "ty": 9.5,
            "tz": -1.10,
            "yaw": 0.44,
            "pitch": 0.08,
            "dist": 7.6,
            "fov": 45.0,
            "doy": 172,
            "hour": 12.0,
            "exposure": -0.06,
            "sectionMode": "x",
            "sectionD": -3.41,
            "sectionFlip": 1,
            "sunCaster": "envelope",
            "heliodon": False,
            "treeMode": "off",
            "beat": "6. Close Floating Mezzanine",
            "comment": "Dropping closely onto the -5'-4\" cantilevered mezzanine desk, white steel pipe brackets & v2 books",
        },
        {
            "t": 19.4,
            "tx": -3.70,
            "ty": 9.8,
            "tz": -1.30,
            "yaw": 0.54,
            "pitch": 0.10,
            "dist": 6.6,
            "fov": 45.0,
            "doy": 172,
            "hour": 12.0,
            "exposure": -0.06,
            "sectionMode": "x",
            "sectionD": -3.41,
            "sectionFlip": 1,
            "sunCaster": "envelope",
            "heliodon": False,
            "treeMode": "off",
            "beat": "7. Mezzanine Desk & Bookwall",
            "comment": "Intimate detail glide along the curved parapet, mushroom lamps & reference bookwall",
        },
        {
            "t": 22.6,
            "tx": -3.20,
            "ty": 8.4,
            "tz": 0.80,
            "yaw": 0.72,
            "pitch": 0.14,
            "dist": 18.5,
            "fov": 46.0,
            "doy": 172,
            "hour": 12.0,
            "exposure": -0.20,
            "sectionMode": "x",
            "sectionD": -3.41,
            "sectionFlip": 1,
            "sunCaster": "envelope",
            "heliodon": False,
            "treeMode": "off",
            "beat": "8. Three Tiers Pullback",
            "comment": "Pulling cleanly back across the three stepped levels before soaring North & restoring the roof",
        },
        {
            "t": 26.0,
            "tx": -1.5,
            "ty": 5.0,
            "tz": 13.5,
            "yaw": 1.48,
            "pitch": 0.35,
            "dist": 122.0,
            "fov": 50.0,
            "doy": 172,
            "hour": 12.0,
            "exposure": -1.15,
            "sectionMode": "off",
            "sectionD": 28.0,
            "sectionFlip": 1,
            "sunCaster": "envelope",
            "heliodon": False,
            "treeMode": "off",
            "beat": "9. Ascend North & Restore Roof",
            "comment": "Heading smoothly out to the NORTH and UP while restoring the full roof & skylight scoop (trees cleared for pure Sun Dome clarity)",
        },
    ]
    return {
        "prefix": "scene03_section_longitudinal",
        "title": "Scene 03 — Longitudinal Section A–A: Skylight, Floating Mezzanine & North Ascent (26s)",
        "width": 2560,
        "height": 1440,
        "fps": 30,
        "duration_sec": 26.0,
        "lights": "day_all",
        "lights_boost": 1.65,
        "exposure_mode": "keyframed",
        "hideLayers": ["0_Regulating_Grid"],
        "keyframes": keyframes,
    }


def main() -> int:
    spec = build_spec()
    OUT_PATH.write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")
    print(f"[scene03] wrote {OUT_PATH} ({len(spec['keyframes'])} beats, {spec['duration_sec']}s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
