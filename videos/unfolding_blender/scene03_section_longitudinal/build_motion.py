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
            "t": 2.5,
            "tx": -3.41,
            "ty": 4.2,
            "tz": -2.1,
            "yaw": 0.0,
            "pitch": 0.03,
            "dist": 47.0,
            "fov": 44.0,
            "doy": 172,
            "hour": 12.0,
            "exposure": -1.05,
            "sectionMode": "x",
            "sectionD": 24.0,
            "sectionFlip": 1,
            "sunCaster": "envelope",
            "heliodon": False,
            "treeMode": "off",
            "beat": "2. Engage Section Plane",
            "comment": "Leveling cleanly with minimal pull-back as the Sheet 13 longitudinal cut plane enters from the East",
        },
        {
            "t": 6.5,
            "tx": -3.41,
            "ty": 4.2,
            "tz": -2.2,
            "yaw": 0.0,
            "pitch": 0.02,
            "dist": 44.5,
            "fov": 42.0,
            "doy": 172,
            "hour": 12.0,
            "exposure": -0.42,
            "sectionMode": "x",
            "sectionD": -3.41,
            "sectionFlip": 1,
            "sunCaster": "envelope",
            "heliodon": False,
            "treeMode": "off",
            "beat": "3. Section A-A Cut",
            "comment": "Rock-steady Sheet 13 Longitudinal Section A-A at X = -11'-2\" (-3.41 m) with sealed-envelope skylight shadows",
        },
        {
            "t": 8.8,
            "tx": -3.41,
            "ty": 4.6,
            "tz": -2.0,
            "yaw": 0.0,
            "pitch": 0.02,
            "dist": 41.5,
            "fov": 42.0,
            "doy": 172,
            "hour": 12.0,
            "exposure": -0.38,
            "sectionMode": "x",
            "sectionD": -3.41,
            "sectionFlip": 1,
            "sunCaster": "envelope",
            "heliodon": False,
            "treeMode": "off",
            "beat": "4. Terraced Silhouette",
            "comment": "Calm straight-on push reading all three hillside levels before rising to the skylight vault",
        },
        {
            "t": 12.5,
            "tx": -3.6,
            "ty": 9.6,
            "tz": 4.35,
            "yaw": 0.44,
            "pitch": -0.04,
            "dist": 9.4,
            "fov": 46.0,
            "doy": 172,
            "hour": 12.0,
            "exposure": -0.14,
            "sectionMode": "x",
            "sectionD": -3.41,
            "sectionFlip": 1,
            "sunCaster": "envelope",
            "heliodon": False,
            "treeMode": "off",
            "beat": "5. Close Into Scoop Curve",
            "comment": "Pushing closely into Aalto's 52.4-deg Daylight Scoop while gliding North, looking gently up inside the curved white plaster reflector",
        },
        {
            "t": 15.8,
            "tx": -4.2,
            "ty": 9.4,
            "tz": 4.45,
            "yaw": 0.66,
            "pitch": -0.06,
            "dist": 8.0,
            "fov": 46.0,
            "doy": 172,
            "hour": 12.2,
            "exposure": -0.12,
            "sectionMode": "x",
            "sectionD": -3.41,
            "sectionFlip": 1,
            "sunCaster": "envelope",
            "heliodon": False,
            "treeMode": "off",
            "beat": "6. Inside Scoop Crescent",
            "comment": "Continuing North close to the cut plane looking back WSW deep inside the curved reflector vault, radial mullions & recessed light cove",
        },
        {
            "t": 19.5,
            "tx": -3.5,
            "ty": 9.4,
            "tz": -1.25,
            "yaw": 0.44,
            "pitch": 0.09,
            "dist": 10.6,
            "fov": 44.0,
            "doy": 172,
            "hour": 12.0,
            "exposure": -0.08,
            "sectionMode": "x",
            "sectionD": -3.41,
            "sectionFlip": 1,
            "sunCaster": "envelope",
            "heliodon": False,
            "treeMode": "off",
            "beat": "7. Drop to Floating Mezzanine",
            "comment": "Dropping closely DOWN from the skylight vault onto the -5'-4\" floating Mezzanine desk, steel pipe brackets, bookwall & mushroom lamps",
        },
        {
            "t": 22.2,
            "tx": -3.5,
            "ty": 9.6,
            "tz": -1.35,
            "yaw": 0.50,
            "pitch": 0.09,
            "dist": 10.0,
            "fov": 44.0,
            "doy": 172,
            "hour": 12.0,
            "exposure": -0.08,
            "sectionMode": "x",
            "sectionD": -3.41,
            "sectionFlip": 1,
            "sunCaster": "envelope",
            "heliodon": False,
            "treeMode": "off",
            "beat": "8. Mezzanine Curve & Well",
            "comment": "Close oblique parallax tracing the curved floating desk & parapet above the sunken Reading Well before soaring North & Up",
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
