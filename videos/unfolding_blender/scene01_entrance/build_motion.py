#!/usr/bin/env python3
"""Author & Verify Scene 1 ("Entrance Arrival") PCHIP Choreography for Mount Angel Blender Remake.

Defines every beat in intuitive architectural coordinates (eye & look-at in WP #3 feet/metres),
converts to the exact WebGL2 / Blender 5.2 orbit parameterization (`tx, ty, tz, yaw, pitch, dist, fov`),
adds smooth physical door-swing channels (`door_outer`, `door_inner`, `door_grid4` in 0.0..1.0)
and exterior-to-interior exposure choreography, writes `motion.json`, and verifies every single
30 fps frame against exact Mount Angel architectural clearances.

Usage:
    uv run --offline --no-project python3 videos/unfolding_blender/scene01_entrance/build_motion.py
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

FT_TO_M = 0.3048
M_TO_FT = 1.0 / FT_TO_M

# Canonical architectural elevations (metres)
Z_LOBBY = 1.3333333333 * FT_TO_M   # +1'-4" = +0.4064 m (Plaza, Vestibule 316, Lobby 317, Entry 318)
Z_L3 = 0.0                         #  0'-0" =  0.0000 m (Level 3 Main Reading Room)
Z_MEZZ = -5.3333333333 * FT_TO_M   # -5'-4" = -1.6256 m (Sunken Mezzanine)

OUT_DIR = Path(__file__).resolve().parent
MOTION_PATH = OUT_DIR / "motion.json"

# Exact door hinge & leaf extraction specs shared by Blender door animator (`render_blender_video.py`)
# Reconciled against Nov 20, 2026 field-survey photos (`20261120_121148`, `121150`, `121159`, `121202`):
#   - Outer Vestibule Center (`X = -10.85..-7.65`, `Y = -51.67`): hinged EAST (`-7.77`), Aalto bronze pull WEST,
#     swings OUTWARD South (`+92 deg` CCW around `+Z`, authentic life-safety egress!).
#   - Inner Vestibule Center (`X = -10.85..-7.65`, `Y = -44.17`): hinged EAST (`-7.77`), back-to-back Aalto bronze
#     pulls WEST, swings INWARD North (`-92 deg` CW around `+Z`) into Lobby 317.
#   - Grid 4 Door 2 (Bay 2, immediately LEFT of centered rare-book display case: `X = -7.28..-4.24`, `Y = -21.50`):
#     hinged WEST (`-7.28`), back-to-back Aalto bronze pulls + round brass lock cylinder EAST, swings INWARD North
#     (`+92 deg` CCW around `+Z`) into Entry Area 318.
DOOR_SPECS = [
    {
        "channel": "door_outer",
        "name": "Door_Vestibule_Outer_Center",
        "source_layer": "6_Envelope_And_South_Wing",
        "x_min_ft": -10.735,
        "x_max_ft": -7.765,
        "y_min_ft": -52.10,
        "y_max_ft": -51.20,
        "z_min_m": Z_LOBBY + 0.030,
        "z_max_m": Z_LOBBY + 2.135,
        "hinge_ft": [-7.77, -51.6667],
        "max_angle_deg": 92.0,
        "label": "Outer Vestibule Door (Grid 2)",
    },
    {
        "channel": "door_inner",
        "name": "Door_Vestibule_Inner_Center",
        "source_layer": "4_Level_3_Reading_Room",
        "x_min_ft": -10.735,
        "x_max_ft": -7.765,
        "y_min_ft": -44.60,
        "y_max_ft": -43.70,
        "z_min_m": Z_LOBBY + 0.030,
        "z_max_m": Z_LOBBY + 2.135,
        "hinge_ft": [-7.77, -44.1667],
        "max_angle_deg": -92.0,
        "label": "Inner Vestibule Door",
    },
    {
        "channel": "door_grid4",
        "name": "Door_Grid4_Lobby_CenterWest",
        "source_layer": "4_Level_3_Reading_Room",
        "x_min_ft": -7.285,
        "x_max_ft": -4.235,
        "y_min_ft": -21.95,
        "y_max_ft": -21.05,
        "z_min_m": Z_LOBBY + 0.030,
        "z_max_m": Z_LOBBY + 2.135,
        "hinge_ft": [-7.28, -21.50],
        "max_angle_deg": 92.0,
        "label": "Grid 4 Door 2 (Left of Display Case)",
    },
]


def eye_target_to_orbit(
    eye_ft: tuple[float, float, float],
    look_ft: tuple[float, float, float],
    nodal_dist_m: float = 1.0,
) -> dict[str, float]:
    """Convert intuitive (eye_ft, look_ft) in architectural feet (z in metres) to WebGL2/Blender orbit dict.

    Normalizes the orbit pivot to `nodal_dist_m` (1.0 m) ahead of `eye` along the exact `eye -> look`
    sightline so PCHIP yaw/pitch pans rotate cleanly like a Steadicam around the lens nodal point
    instead of swinging the camera sideways into columns or walls.
    """
    ex, ey, ez = eye_ft[0] * FT_TO_M, eye_ft[1] * FT_TO_M, eye_ft[2]
    lx, ly, lz = look_ft[0] * FT_TO_M, look_ft[1] * FT_TO_M, look_ft[2]
    vx, vy, vz = lx - ex, ly - ey, lz - ez
    vlen = math.sqrt(vx * vx + vy * vy + vz * vz)
    if vlen < 1e-6:
        raise ValueError("eye and target must be distinct")
    ux, uy, uz = vx / vlen, vy / vlen, vz / vlen

    # Place orbit target `nodal_dist_m` in front of eye -> eye = target - nodal_dist_m * u
    dist = float(nodal_dist_m)
    tx = ex + ux * dist
    ty = ey + uy * dist
    tz = ez + uz * dist
    dx, dy, dz = ex - tx, ey - ty, ez - tz
    pitch = math.asin(max(-0.9999, min(0.9999, dz / dist)))
    yaw = math.atan2(dy, dx)
    return {
        "tx": round(tx, 4),
        "ty": round(ty, 4),
        "tz": round(tz, 4),
        "yaw": round(yaw, 5),
        "pitch": round(pitch, 5),
        "dist": round(dist, 4),
    }


# =============================================================================
# SCENE 1 BEAT SHEET — "ENTRANCE ARRIVAL" (28.0 seconds @ 30 fps)
# =============================================================================
# Every beat specifies:
#   t        : timestamp in seconds
#   eye      : (x_ft, y_ft, z_m) — camera eye position
#   look     : (x_ft, y_ft, z_m) — camera look-at point (kept ~8-16 ft ahead through doorways for zero spline sway!)
#   fov      : vertical FOV in degrees
#   doy, hour: solar ephemeris (clear late-morning May/June daylight sculpting South Canopy & glowing North Scoop)
#   exposure : Cycles AgX exposure EV (smooth exterior -> shaded Lobby -> birch Control Desk -> bright Scoop)
#   doors    : (door_outer, door_inner, door_grid4) in 0.0 (closed) .. 1.0 (fully open 92 deg)
#   beat     : short UI beat label
#   comment  : architectural note
BEATS = [
    {
        "t": 0.0,
        "eye": (-15.0, -80.0, Z_LOBBY + 1.65),
        "look": (-10.0, -51.5, Z_LOBBY + 1.66),
        "fov": 48.0,
        "doy": 152,
        "hour": 10.6,
        "exposure": -1.35,
        "doors": (0.0, 0.0, 0.0),
        "beat": "1. South Plaza",
        "comment": "Abbey South Plaza approach left of the center canopy column: framing the copper marquee, timber-stave columns, campus trees & glazed Vestibule",
    },
    {
        "t": 3.2,
        "eye": (-13.2, -62.5, Z_LOBBY + 1.60),
        "look": (-9.25, -49.0, Z_LOBBY + 1.52),
        "fov": 50.0,
        "doy": 152,
        "hour": 10.62,
        "exposure": -1.05,
        "doors": (0.42, 0.0, 0.0),
        "beat": "2. Under Canopy",
        "comment": "Gliding cleanly through the West canopy bay as the Outer Vestibule door swings outward showing Aalto's cast-bronze wing pull",
    },
    {
        "t": 5.4,
        "eye": (-9.25, -52.5, Z_LOBBY + 1.56),
        "look": (-9.25, -40.5, Z_LOBBY + 1.50),
        "fov": 52.0,
        "doy": 152,
        "hour": 10.64,
        "exposure": -0.35,
        "doors": (1.0, 0.35, 0.0),
        "beat": "3. Outer Door",
        "comment": "Outer Vestibule glazed door swung cleanly open (92 deg outward); gliding across Grid 2 threshold into Vestibule 316",
    },
    {
        "t": 7.6,
        "eye": (-9.25, -43.0, Z_LOBBY + 1.56),
        "look": (-6.40, -25.0, Z_LOBBY + 1.48),
        "fov": 54.0,
        "doy": 152,
        "hour": 10.66,
        "exposure": 0.28,
        "doors": (1.0, 1.0, 0.0),
        "beat": "4. Inner Door",
        "comment": "Inner Vestibule door open; emerging onto Lobby 317 quarry tile framing both Grid 4 West doors & centered rare-book display case",
    },
    {
        "t": 10.4,
        "eye": (-6.40, -28.5, Z_LOBBY + 1.56),
        "look": (-5.76, -13.5, Z_LOBBY + 1.38),
        "fov": 54.0,
        "doy": 152,
        "hour": 10.68,
        "exposure": 0.48,
        "doors": (0.35, 1.0, 0.78),
        "beat": "5. Lobby 317",
        "comment": "Gliding across Lobby 317 past the centered sloped birch rare-book vitrine right as Grid 4 Door 2 swings open into Entry Area 318",
    },
    {
        "t": 12.6,
        "eye": (-5.76, -19.5, Z_LOBBY + 1.54),
        "look": (-6.20, 14.0, Z_L3 + 1.48),
        "fov": 55.0,
        "doy": 152,
        "hour": 10.70,
        "exposure": 0.56,
        "doors": (0.0, 0.4, 1.0),
        "beat": "6. Grid 4 & Steps",
        "comment": "Through Grid 4 Door 2 (left of display case) onto oatmeal-carpeted Entry landing; gaze locks onto the Reading Well center beyond Control Desk",
    },
    {
        "t": 15.6,
        "eye": (-14.55, -8.5, Z_L3 + 1.66),
        "look": (-5.00, 18.0, Z_L3 + 1.46),
        "fov": 55.0,
        "doy": 152,
        "hour": 10.72,
        "exposure": 0.62,
        "doors": (0.0, 0.0, 1.0),
        "beat": "7. Desk Left",
        "comment": "Descending the 3 carpeted steps and flowing smoothly left of the Control Desk while keeping gaze locked on the Reading Well focal center",
    },
    {
        "t": 18.6,
        "eye": (-17.80, 4.0, Z_L3 + 1.66),
        "look": (-3.50, 20.0, Z_L3 + 1.05),
        "fov": 55.0,
        "doy": 152,
        "hour": 10.74,
        "exposure": 0.58,
        "doors": (0.0, 0.0, 0.35),
        "beat": "8. Parallax Left",
        "comment": "Bearing left past the Control Desk beneath the slatted wood ceiling drum — steady parallax arc locked onto the glowing Reading Well",
    },
    {
        "t": 21.8,
        "eye": (-28.40, 9.8, Z_L3 + 1.68),
        "look": (-3.00, 21.0, Z_MEZZ + 0.85),
        "fov": 55.0,
        "doy": 152,
        "hour": 10.76,
        "exposure": 0.54,
        "doors": (0.0, 0.0, 0.0),
        "beat": "9. Well Bookcase",
        "comment": "Gliding cleanly along the counter-height birch stairwell bookcase & white mushroom lamps, gaze descending into the sunken Mezzanine",
    },
    {
        "t": 25.2,
        "eye": (-39.20, 13.9, Z_L3 + 1.68),
        "look": (-2.00, 22.0, Z_MEZZ + 0.55),
        "fov": 55.0,
        "doy": 152,
        "hour": 10.78,
        "exposure": 0.50,
        "doors": (0.0, 0.0, 0.0),
        "beat": "10. Well Edge Down",
        "comment": "Reaching the outer West edge of the Reading Well overlooking the entire sunken -5'-4\" Mezzanine, Reference Bookwall & 40 mushroom lamps",
    },
    {
        "t": 28.4,
        "eye": (-40.90, 15.3, Z_L3 + 1.62),
        "look": (2.50, 25.2, Z_L3 + 2.35),
        "fov": 56.0,
        "doy": 152,
        "hour": 10.80,
        "exposure": 0.42,
        "doors": (0.0, 0.0, 0.0),
        "beat": "11. Well Horizon",
        "comment": "Slow sweeping lift along the exact central axis across the 18\" round Well columns & curved Level 3 reading workbench",
    },
    {
        "t": 32.0,
        "eye": (-41.40, 16.2, Z_L3 + 1.56),
        "look": (3.50, 26.8, Z_L3 + 7.60),
        "fov": 58.0,
        "doy": 152,
        "hour": 10.82,
        "exposure": 0.30,
        "doors": (0.0, 0.0, 0.0),
        "beat": "12. Skylight Form",
        "comment": "Reverent upward sweep revealing the full crescent form of Aalto's curved North Daylight Scoop, concave plaster vault & radial 24WF68 beams",
    },
]


# =============================================================================
# EXACT PCHIP EVALUATOR + INTERIOR CLEARANCE AUDITOR
# =============================================================================


def prepare_keyframes(raw_kfs: list[dict]) -> list[dict]:
    kfs = sorted((dict(k) for k in raw_kfs), key=lambda k: float(k["t"]))
    for i in range(1, len(kfs)):
        dy = float(kfs[i]["yaw"]) - float(kfs[i - 1]["yaw"])
        while dy > math.pi:
            kfs[i]["yaw"] -= 2.0 * math.pi
            dy -= 2.0 * math.pi
        while dy < -math.pi:
            kfs[i]["yaw"] += 2.0 * math.pi
            dy += 2.0 * math.pi
    return kfs


def eval_pchip(ts: list[float], ys: list[float], t: float) -> float:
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


def sample_prop(kfs: list[dict], prop: str, fallback: float, t: float) -> float:
    sub = [k for k in kfs if isinstance(k.get(prop), (int, float))]
    if not sub:
        return fallback
    return eval_pchip([float(k["t"]) for k in sub], [float(k[prop]) for k in sub], t)


def audit_entrance_path(spec: dict) -> list[str]:
    """Verify every 30 fps frame against exact Mount Angel doors, walls, desk, rails & ceilings."""
    kfs = prepare_keyframes(spec["keyframes"])
    dur = float(spec["duration_sec"])
    fps = int(spec["fps"])
    n_frames = round(dur * fps)
    issues: list[str] = []

    wp_desk = (-1.10, 2.35)
    wp3a = (1.6146, 3.3854)

    for idx in range(n_frames + 1):
        t = min(dur, idx / float(fps))
        tx = sample_prop(kfs, "tx", 0.0, t)
        ty = sample_prop(kfs, "ty", 0.0, t)
        tz = sample_prop(kfs, "tz", 0.0, t)
        yaw = sample_prop(kfs, "yaw", 0.0, t)
        pitch = sample_prop(kfs, "pitch", 0.0, t)
        dist = sample_prop(kfs, "dist", 4.0, t)
        d_out = sample_prop(kfs, "door_outer", 0.0, t)
        d_in = sample_prop(kfs, "door_inner", 0.0, t)
        d_g4 = sample_prop(kfs, "door_grid4", 0.0, t)

        cp, sp = math.cos(pitch), math.sin(pitch)
        ex = tx + dist * cp * math.cos(yaw)
        ey = ty + dist * cp * math.sin(yaw)
        ez = tz + dist * sp
        x_ft, y_ft = ex * M_TO_FT, ey * M_TO_FT

        # 1. Outer Vestibule Center Door jambs (X = -10.85..-7.65 at Y = -51.67 ft)
        if abs(y_ft - (-51.67)) < 1.2:
            if not (-10.35 <= x_ft <= -8.15):
                issues.append(f"t={t:5.2f}s: Outer Door X={x_ft:.2f}ft outside clear opening (-10.35..-8.15)")
            if d_out < 0.75:
                issues.append(f"t={t:5.2f}s: Crossing Outer Door with door_outer={d_out:.2f} (<0.75)")

        # 2. Inner Vestibule Center Door jambs (X = -10.85..-7.65 at Y = -44.17 ft)
        if abs(y_ft - (-44.17)) < 1.2:
            if not (-10.35 <= x_ft <= -8.15):
                issues.append(f"t={t:5.2f}s: Inner Door X={x_ft:.2f}ft outside clear opening (-10.35..-8.15)")
            if d_in < 0.75:
                issues.append(f"t={t:5.2f}s: Crossing Inner Door with door_inner={d_in:.2f} (<0.75)")

        # 3. Grid 4 Door 2 jambs (Bay 2, left of display case: X = -7.28..-4.24 at Y = -21.50 ft)
        if abs(y_ft - (-21.50)) < 1.2:
            if not (-6.85 <= x_ft <= -4.65):
                issues.append(f"t={t:5.2f}s: Grid 4 Door 2 X={x_ft:.2f}ft outside clear opening (-6.85..-4.65)")
            if d_g4 < 0.75:
                issues.append(f"t={t:5.2f}s: Crossing Grid 4 Door 2 with door_grid4={d_g4:.2f} (<0.75)")
        # 3b. Sloped birch rare-book display case (`vc_x = -0.50`, `vc_y = -23.80`, `5.3 x 2.2 ft`)
        if -25.6 <= y_ft <= -22.0 and -3.8 <= x_ft <= 2.8 and ez < Z_LOBBY + 1.45:
            issues.append(f"t={t:5.2f}s: Eye ({x_ft:.2f}, {y_ft:.2f}) clips rare-book display case")

        # 4. West Entry Wall (X = -17.50 ft, Y = -21.5..-4.35 ft) + bullnose pier (r=0.92 ft at -17.5, -4.35)
        if -21.5 <= y_ft <= -3.4 and x_ft < -16.1:
            issues.append(f"t={t:5.2f}s: Eye X={x_ft:.2f}ft too close to West Entry Wall (-17.5 ft)")

        # 5. Control Counter Main North Bulb (r_desk_out = 11.20 ft around WP_DESK) & West cheek
        r_desk = math.hypot(x_ft - wp_desk[0], y_ft - wp_desk[1])
        if y_ft > -5.5 and r_desk < 12.1 and ez < 1.20:
            issues.append(f"t={t:5.2f}s: Eye ({x_ft:.2f}, {y_ft:.2f}, z={ez:.2f}m) clips Control Desk (r={r_desk:.2f}ft)")
        # Security gate arches at X = -12.05, Y = -3.65 / -1.75 (height 1.58m)
        if -4.5 <= y_ft <= -1.0 and abs(x_ft - (-12.05)) < 1.25 and ez < 1.65:
            issues.append(f"t={t:5.2f}s: Eye ({x_ft:.2f}, {y_ft:.2f}, z={ez:.2f}m) near security gate arch")

        # 6. West Stairwell Bookcase (deg=161.5 around WP3A, R=22..44.3 ft, t=-0.15..+1.53 ft) & West Columns
        dx_w = x_ft - wp3a[0]
        dy_w = y_ft - wp3a[1]
        rad_w = math.radians(161.5)
        r_along_w = dx_w * math.cos(rad_w) + dy_w * math.sin(rad_w)
        t_perp_w = dx_w * (-math.sin(rad_w)) + dy_w * math.cos(rad_w)
        if 21.5 <= r_along_w <= 44.5 and -0.8 <= t_perp_w <= 2.0 and ez < 1.35:
            issues.append(
                f"t={t:5.2f}s: Eye ({x_ft:.2f}, {y_ft:.2f}, z={ez:.2f}m) clips West Stairwell Bookcase "
                f"(r={r_along_w:.1f}ft, t={t_perp_w:.2f}ft)"
            )
        for cname, cx_col, cy_col in (
            ("CanopyCol_West", -18.0, -65.97),
            ("CanopyCol_Center", -9.0, -65.97),
            ("CanopyCol_East", 0.0, -65.97),
            ("SouthCol(-19,0)", -19.0, 0.0),
            ("Well_W_South", -31.15, 1.80),
            ("SouthCol(-35.5,0)", -35.5, 0.0),
            ("South_W1", -56.17, 6.98),
        ):
            d_col = math.hypot(x_ft - cx_col, y_ft - cy_col)
            if d_col < 2.00:
                issues.append(f"t={t:5.2f}s: Eye ({x_ft:.2f}, {y_ft:.2f}) too close to {cname} (d={d_col:.2f}ft)")

        # 7. Ceiling & door head clearances
        if -52.5 <= y_ft <= -21.0 and ez > Z_LOBBY + 1.95:
            issues.append(f"t={t:5.2f}s: Eye Z={ez:.2f}m too close to doorway head ({Z_LOBBY + 2.13:.2f}m)")
        if -8.0 <= y_ft <= 12.0 and ez > 2.55:
            issues.append(f"t={t:5.2f}s: Eye Z={ez:.2f}m too close to slatted ceiling drum (2.82m)")

    return issues


def main() -> None:
    keyframes: list[dict] = []
    for b in BEATS:
        orb = eye_target_to_orbit(b["eye"], b["look"])
        kf = {
            "t": b["t"],
            **orb,
            "fov": b["fov"],
            "doy": b["doy"],
            "hour": b["hour"],
            "exposure": b["exposure"],
            "door_outer": b["doors"][0],
            "door_inner": b["doors"][1],
            "door_grid4": b["doors"][2],
            "beat": b["beat"],
            "comment": b["comment"],
        }
        keyframes.append(kf)

    spec = {
        "prefix": "scene01_entrance",
        "title": "Scene 1 — Entrance Arrival (Canopy -> Doors -> Control Desk Left -> Mezzanine -> Daylight Scoop)",
        "html": "../../../docs/library-3d.html",
        "injected_js_file": "../../library_choreography.js",
        "query_params": {"studio": "1", "hud": "0"},
        "width": 2560,
        "height": 1440,
        "duration_sec": float(BEATS[-1]["t"]),
        "fps": 30,
        "lights": "day_all",
        "exposure_mode": "keyframed",
        "hideLayers": ["0_Regulating_Grid"],
        "caster": "envelope",
        "doors": DOOR_SPECS,
        "keyframes": keyframes,
    }

    MOTION_PATH.write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")
    print(f"[wrote] {MOTION_PATH} ({len(keyframes)} beats, {spec['duration_sec']:.1f}s @ {spec['fps']}fps)")

    issues = audit_entrance_path(spec)
    if issues:
        print(f"FAIL: {len(issues)} clearance issues detected:")
        for msg in issues[:15]:
            print("  -", msg)
        sys.exit(1)

    total_checked = round(float(spec["duration_sec"]) * int(spec["fps"])) + 1
    print(f"OK: 0 architectural clearance issues across all {total_checked} sampled {spec['fps']}fps frames!")
    print("\nBeat Summary (Eye in WP #3 feet, Z in metres):")
    for b, kf in zip(BEATS, keyframes):
        print(
            f"  t={b['t']:4.1f}s  {b['beat']:18s}  eye=({b['eye'][0]:6.2f}, {b['eye'][1]:6.2f} ft, z={b['eye'][2]:.2f}m)  "
            f"yaw={math.degrees(kf['yaw']):+6.1f} deg  pitch={math.degrees(kf['pitch']):+5.1f} deg  fov={b['fov']:4.1f}"
        )


if __name__ == "__main__":
    main()
