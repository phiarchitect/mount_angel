#!/usr/bin/env python3
"""Author Scene 04 — North Elevated Full Sun Dome & Roof Light-Well Shadow Sundial (28.0s).

Picks up pixel-for-pixel from Scene 03 Beat 9 (`yaw = +1.48 rad`, North elevated looking South
across the restored library roof, 14 conical skylights & curved copper North Daylight Monitor Scoop):
  - Trees cleanly hidden (`treeMode = "off"`) so roof shadows and solar geometry read with total clarity.
  - Keeps the ENTIRE 45.06-deg N 3D True-North Sun Dome (`HR = 50 m`, compass ring through +68.4 zenith)
    completely inside the 16:9 frame from start to finish (`dist = 116..124 m, pitch = 0.34..0.38`).
  - Sweeps Solar Noon smoothly down the meridian (`Jun 21 +68.4 -> Sep 21 +44.9 -> Dec 21 +21.5`)
    and then sweeps a winter diurnal sundial arc (`09:30 AM -> 15:00 PM`) showing the curved scoop
    shadow lengthen and pivot across the restored roof beneath the full celestial dome.

Usage:
  uv run --offline --no-project python3 videos/unfolding_blender/scene04_sundome_transverse/build_motion.py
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
            "heliodon": True,
            "treeMode": "off",
            "beat": "1. Entire Sun Dome",
            "comment": "Exact handoff from Scene 03 Beat 9: entire 3D True-North Sun Dome illuminates over the restored roof (trees cleared)",
        },
        {
            "t": 4.0,
            "tx": -1.5,
            "ty": 5.0,
            "tz": 13.5,
            "yaw": 1.52,
            "pitch": 0.36,
            "dist": 120.0,
            "fov": 50.0,
            "doy": 172,
            "hour": 12.0,
            "exposure": -1.15,
            "sectionMode": "off",
            "sectionD": 28.0,
            "sectionFlip": 1,
            "sunCaster": "envelope",
            "heliodon": True,
            "treeMode": "off",
            "beat": "2. Summer Noon (+68.4 deg)",
            "comment": "June 21 Solar Noon: high +68.4-deg orb crowns the dome while casting a tight crescent shadow directly behind the copper scoop",
        },
        {
            "t": 9.0,
            "tx": -1.5,
            "ty": 5.0,
            "tz": 13.0,
            "yaw": 1.56,
            "pitch": 0.37,
            "dist": 116.0,
            "fov": 50.0,
            "doy": 264,
            "hour": 12.0,
            "exposure": -1.12,
            "sectionMode": "off",
            "sectionD": 28.0,
            "sectionFlip": 1,
            "sunCaster": "envelope",
            "heliodon": True,
            "treeMode": "off",
            "beat": "3. Equinox Noon (+44.9 deg)",
            "comment": "Sun descends cleanly down the meridian to Sep 21 Equinox (+44.9 deg) as the light-well roof shadow stretches northward",
        },
        {
            "t": 14.0,
            "tx": -1.5,
            "ty": 5.0,
            "tz": 12.8,
            "yaw": 1.58,
            "pitch": 0.38,
            "dist": 115.0,
            "fov": 50.0,
            "doy": 355,
            "hour": 12.0,
            "exposure": -1.05,
            "sectionMode": "off",
            "sectionD": 28.0,
            "sectionFlip": 1,
            "sunCaster": "envelope",
            "heliodon": True,
            "treeMode": "off",
            "beat": "4. Winter Noon (+21.5 deg)",
            "comment": "Dec 21 Solar Noon: low +21.5-deg beam throws a sweeping crescent shadow across the entire North fan roof inside the full dome",
        },
        {
            "t": 17.5,
            "tx": -1.5,
            "ty": 5.0,
            "tz": 13.0,
            "yaw": 1.53,
            "pitch": 0.37,
            "dist": 117.0,
            "fov": 50.0,
            "doy": 355,
            "hour": 9.5,
            "exposure": -1.00,
            "sectionMode": "off",
            "sectionD": 28.0,
            "sectionFlip": 1,
            "sunCaster": "envelope",
            "heliodon": True,
            "treeMode": "off",
            "beat": "5. Winter Morning Sundial",
            "comment": "Winter morning (9:30 AM): SE sun casts the curved light-well shadow long across the West roof wing",
        },
        {
            "t": 22.5,
            "tx": -1.5,
            "ty": 5.0,
            "tz": 13.2,
            "yaw": 1.62,
            "pitch": 0.36,
            "dist": 119.0,
            "fov": 50.0,
            "doy": 355,
            "hour": 14.75,
            "exposure": -0.95,
            "sectionMode": "off",
            "sectionD": 28.0,
            "sectionFlip": 1,
            "sunCaster": "envelope",
            "heliodon": True,
            "treeMode": "off",
            "beat": "6. Afternoon Sundial Sweep",
            "comment": "Sweeping cleanly across midday to 2:45 PM: the scoop shadow pivots clockwise across the roof like a grand sundial",
        },
        {
            "t": 25.8,
            "tx": -1.5,
            "ty": 5.0,
            "tz": 13.5,
            "yaw": 1.52,
            "pitch": 0.35,
            "dist": 122.0,
            "fov": 50.0,
            "doy": 172,
            "hour": 15.2,
            "exposure": -1.10,
            "sectionMode": "off",
            "sectionD": 28.0,
            "sectionFlip": 1,
            "sunCaster": "envelope",
            "heliodon": True,
            "treeMode": "off",
            "beat": "7. Full Sun Dome Synthesis",
            "comment": "Calm orbital breath framing the complete 3-season Sun Dome & restored Abbey Library from the North",
        },
        {
            "t": 28.0,
            "tx": -1.5,
            "ty": 5.0,
            "tz": 13.5,
            "yaw": 1.48,
            "pitch": 0.35,
            "dist": 124.0,
            "fov": 50.0,
            "doy": 172,
            "hour": 15.8,
            "exposure": -1.08,
            "sectionMode": "off",
            "sectionD": 28.0,
            "sectionFlip": 1,
            "sunCaster": "envelope",
            "heliodon": True,
            "treeMode": "off",
            "beat": "8. Hilltop Finale",
            "comment": "Quiet closing hold over the sunlit copper roof & complete celestial Sun Dome",
        },
    ]
    return {
        "prefix": "scene04_sundome_transverse",
        "title": "Scene 04 — North Full Sun Dome & Roof Light-Well Shadow Sundial (28s)",
        "width": 2560,
        "height": 1440,
        "fps": 30,
        "duration_sec": 28.0,
        "lights": "day_all",
        "exposure_mode": "keyframed",
        "hideLayers": ["0_Regulating_Grid"],
        "keyframes": keyframes,
    }


def main() -> int:
    spec = build_spec()
    OUT_PATH.write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")
    print(f"[scene04] wrote {OUT_PATH} ({len(spec['keyframes'])} beats, {spec['duration_sec']}s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
