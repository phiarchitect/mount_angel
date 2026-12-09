#!/usr/bin/env python3
"""Author & Verify 7 Ultra-Serene, Small-Move Architectural Detail B-Roll Vignettes (B1..B7).

Every vignette is a crisp 6.0-second (`181` frames @ 30 fps) contemplative documentary shot with
small, effortless slider/arc motion (~1.2–2.5 ft total travel = 0.20–0.42 ft/s) — just enough
movement to reveal rich 3D perspective depth and parallax, cutting right before lingering.

Usage:
  uv run --offline --no-project python3 videos/unfolding_blender/build_broll.py
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

FT_TO_M = 0.3048
M_TO_FT = 1.0 / FT_TO_M

Z_LOBBY = 1.3333333333 * FT_TO_M  # +1'-4" = +0.4064 m
Z_L3 = 0.0  # 0'-0" = 0.0000 m
Z_MEZZ = -5.3333333333 * FT_TO_M  # -5'-4" = -1.6256 m

WP3A = (1.6146, 3.3854)
BASE_DIR = Path(__file__).resolve().parent


def polar_wp3a(r_ft: float, deg: float) -> tuple[float, float]:
    rad = math.radians(deg)
    return (WP3A[0] + r_ft * math.cos(rad), WP3A[1] + r_ft * math.sin(rad))


def eye_target_to_orbit(
    eye_ft: tuple[float, float, float],
    look_ft: tuple[float, float, float],
    nodal_dist_m: float = 0.8,
) -> dict[str, float]:
    """Convert intuitive (eye_ft, look_ft) to nodal Steadicam WebGL2/Blender orbit dict."""
    ex, ey, ez = eye_ft[0] * FT_TO_M, eye_ft[1] * FT_TO_M, eye_ft[2]
    lx, ly, lz = look_ft[0] * FT_TO_M, look_ft[1] * FT_TO_M, look_ft[2]
    vx, vy, vz = lx - ex, ly - ey, lz - ez
    vlen = math.sqrt(vx * vx + vy * vy + vz * vz)
    if vlen < 1e-6:
        raise ValueError("eye and look must be distinct")
    ux, uy, uz = vx / vlen, vy / vlen, vz / vlen

    dist = min(float(nodal_dist_m), vlen * 0.85)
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


def _unwrap_kfs(kfs: list[dict]) -> list[dict]:
    out = sorted((dict(k) for k in kfs), key=lambda k: float(k["t"]))
    for i in range(1, len(out)):
        dy = float(out[i]["yaw"]) - float(out[i - 1]["yaw"])
        while dy > math.pi:
            out[i]["yaw"] -= 2.0 * math.pi
            dy -= 2.0 * math.pi
        while dy < -math.pi:
            out[i]["yaw"] += 2.0 * math.pi
            dy += 2.0 * math.pi
    return out


# =============================================================================
# 7 CRISP 6.0-SECOND SMALL-MOVE ARCHITECTURAL PARALLAX B-ROLL VIGNETTES
# =============================================================================


def build_broll_specs() -> list[dict]:
    # B2: Mezzanine Floating Desk — serene 3.6-deg slider (~1.7 ft over 6s = 0.28 ft/s)
    mz1 = polar_wp3a(25.9, 86.4)
    mz1_l = polar_wp3a(31.2, 102.6)
    mz2 = polar_wp3a(26.0, 88.2)
    mz2_l = polar_wp3a(31.3, 103.5)
    mz3 = polar_wp3a(26.1, 90.0)
    mz3_l = polar_wp3a(31.5, 104.4)

    # B3: Close-up intimate orbit around ONE hero Level 3 Parapet Mushroom Lamp (`i = 10`, deg = 118.5333 deg)
    hero_deg = 51.2 + 10 * (101.0 / 15.0)  # 118.5333 deg
    hero_dome = polar_wp3a(44.844, hero_deg)
    l3_e1 = polar_wp3a(47.30, hero_deg + 1.5)
    l3_e2 = polar_wp3a(47.60, hero_deg + 0.0)
    l3_e3 = polar_wp3a(47.20, hero_deg - 1.5)

    # B5: Radial Bookcases & 13-Batten Birch End-Screens — calm 2.4-deg slider (~2.0 ft over 6s = 0.34 ft/s)
    bk1 = polar_wp3a(48.5, 89.1)
    bk1_l = polar_wp3a(60.0, 79.3)
    bk2 = polar_wp3a(48.6, 87.9)
    bk2_l = polar_wp3a(60.0, 78.8)
    bk3 = polar_wp3a(48.7, 86.7)
    bk3_l = polar_wp3a(60.5, 78.3)

    return [
        {
            "dir": "broll01_door_handle",
            "title": "B1 — Alvar Aalto Cast-Bronze Door Handle (6s · Macro Slider)",
            "duration_sec": 6.0,
            "nodal_dist_m": 0.45,
            "beats": [
                {
                    "t": 0.0,
                    "eye": (-11.02, -53.83, Z_LOBBY + 1.01),
                    "look": (-10.30, -51.67, Z_LOBBY + 1.06),
                    "fov": 32.0,
                    "doy": 152,
                    "hour": 10.6,
                    "exposure": -0.65,
                    "beat": "1. Bronze Flange",
                    "comment": "Crisp macro slider showing 3 domed screws, brushed flange & scalloped cast-bronze lower U-bend",
                },
                {
                    "t": 3.0,
                    "eye": (-10.42, -53.75, Z_LOBBY + 1.06),
                    "look": (-10.28, -51.67, Z_LOBBY + 1.07),
                    "fov": 32.0,
                    "doy": 152,
                    "hour": 10.61,
                    "exposure": -0.62,
                    "beat": "2. Sculptural Wing",
                    "comment": "Delicate parallax across the pinched upper knuckle, hand-worn diagonal bronze bar & round brass lock cylinder",
                },
                {
                    "t": 6.0,
                    "eye": (-9.82, -53.85, Z_LOBBY + 1.11),
                    "look": (-10.26, -51.67, Z_LOBBY + 1.08),
                    "fov": 32.5,
                    "doy": 152,
                    "hour": 10.62,
                    "exposure": -0.65,
                    "beat": "3. Glass & Panic Bar",
                    "comment": "Gentle drift revealing the horizontal bronze panic push bar & warm Lobby ring luminaires behind the glass",
                },
            ],
        },
        {
            "dir": "broll02_floating_mezz_desk",
            "title": "B2 — Mezzanine Floating Curved Desk & Pipe Brackets (6s · Easy Slider)",
            "duration_sec": 6.0,
            "nodal_dist_m": 0.80,
            "beats": [
                {
                    "t": 0.0,
                    "eye": (mz1[0], mz1[1], Z_MEZZ + 0.90),
                    "look": (mz1_l[0], mz1_l[1], Z_MEZZ + 0.85),
                    "fov": 45.0,
                    "doy": 152,
                    "hour": 10.4,
                    "exposure": 0.60,
                    "beat": "1. Floating Shadow Gap",
                    "comment": "Quiet desk-height composition highlighting the 6.5 cm open gap & white steel pipe brackets under the floating desk",
                },
                {
                    "t": 3.0,
                    "eye": (mz2[0], mz2[1], Z_MEZZ + 0.94),
                    "look": (mz2_l[0], mz2_l[1], Z_MEZZ + 0.87),
                    "fov": 45.0,
                    "doy": 152,
                    "hour": 10.41,
                    "exposure": 0.58,
                    "beat": "2. Gentle Parallax",
                    "comment": "Easy 1.7-ft slider breathing depth across Artek 69 chairs, matte-black linoleum & floating 6\" birch rail",
                },
                {
                    "t": 6.0,
                    "eye": (mz3[0], mz3[1], Z_MEZZ + 0.98),
                    "look": (mz3_l[0], mz3_l[1], Z_MEZZ + 0.89),
                    "fov": 45.5,
                    "doy": 152,
                    "hour": 10.42,
                    "exposure": 0.56,
                    "beat": "3. Well Edge Depth",
                    "comment": "Settling cleanly across the white mushroom reading lamps & sunken Level 2 bookstacks glowing below",
                },
            ],
        },
        {
            "dir": "broll03_light_fixtures",
            "title": "B3 — Close-Up Orbit Around One Aalto Mushroom Lamp (6s · Hero Study)",
            "duration_sec": 6.0,
            "nodal_dist_m": 0.55,
            "beats": [
                {
                    "t": 0.0,
                    "eye": (l3_e1[0], l3_e1[1], Z_L3 + 1.20),
                    "look": (hero_dome[0], hero_dome[1], Z_L3 + 1.31),
                    "fov": 38.0,
                    "doy": 152,
                    "hour": 10.8,
                    "exposure": 0.50,
                    "beat": "1. Glowing Diffuser",
                    "comment": "Close oblique study under one hero mushroom lamp revealing its warm glowing diffuser, stepped collar & brass pull switch",
                },
                {
                    "t": 3.0,
                    "eye": (l3_e2[0], l3_e2[1], Z_L3 + 1.33),
                    "look": (hero_dome[0], hero_dome[1], Z_L3 + 1.31),
                    "fov": 38.0,
                    "doy": 152,
                    "hour": 10.81,
                    "exposure": 0.48,
                    "beat": "2. Spun-Aluminum Profile",
                    "comment": "Intimate look around the oblate white dome & angled steel arm bolted to the floating birch parapet rail",
                },
                {
                    "t": 6.0,
                    "eye": (l3_e3[0], l3_e3[1], Z_L3 + 1.42),
                    "look": (hero_dome[0], hero_dome[1], Z_L3 + 1.29),
                    "fov": 39.5,
                    "doy": 152,
                    "hour": 10.82,
                    "exposure": 0.46,
                    "beat": "3. Sister Lamps Beyond",
                    "comment": "Finishing cleanly above the hero dome looking along the curving arcade of mushroom lamps & sunlit North Daylight Scoop",
                },
            ],
        },
        {
            "dir": "broll04_slatted_ceiling",
            "title": "B4 — Parallel-to-Radial Slatted Ceiling Glide (6s · Floating Slider)",
            "duration_sec": 6.0,
            "nodal_dist_m": 0.85,
            "beats": [
                {
                    "t": 0.0,
                    "eye": (2.80, 4.25, Z_L3 + 1.72),
                    "look": (3.10, 23.75, Z_L3 + 3.42),
                    "fov": 50.0,
                    "doy": 152,
                    "hour": 11.2,
                    "exposure": 0.48,
                    "beat": "1. Parallel Slats Overhead",
                    "comment": "Floating at eye height (1.72 m) over the Control Desk looking down the parallel N–S hemlock slats toward the curved divider ring & Light Well",
                },
                {
                    "t": 3.0,
                    "eye": (3.60, 5.20, Z_L3 + 1.74),
                    "look": (3.90, 24.70, Z_L3 + 3.45),
                    "fov": 50.0,
                    "doy": 152,
                    "hour": 11.21,
                    "exposure": 0.46,
                    "beat": "2. Horizontal + Forward Glide",
                    "comment": "Crisp 2.5-ft diagonal glide shifting horizontally across the parallel battens while advancing into the outer 256-batten radial slat ring",
                },
                {
                    "t": 6.0,
                    "eye": (4.40, 6.15, Z_L3 + 1.76),
                    "look": (4.70, 25.65, Z_L3 + 3.48),
                    "fov": 50.0,
                    "doy": 152,
                    "hour": 11.22,
                    "exposure": 0.44,
                    "beat": "3. Radial Ring & Light Well",
                    "comment": "Radial sawtooth overhang expands overhead as the sunlit Reading Room Light Well, curved indirect cove & North Daylight Scoop open ahead",
                },
            ],
        },
        {
            "dir": "broll05_bookcases_stacks",
            "title": "B5 — Radial Bookcases & 13-Batten Birch End-Screens (6s · Easy Slider)",
            "duration_sec": 6.0,
            "nodal_dist_m": 0.85,
            "beats": [
                {
                    "t": 0.0,
                    "eye": (bk1[0], bk1[1], Z_L3 + 1.39),
                    "look": (bk1_l[0], bk1_l[1], Z_L3 + 1.28),
                    "fov": 45.0,
                    "doy": 152,
                    "hour": 10.2,
                    "exposure": 0.54,
                    "beat": "1. Birch Battens",
                    "comment": "Quiet oblique frame on Aalto's 13-batten OPEN vertical birch end-screens & crisp white call-number bars",
                },
                {
                    "t": 3.0,
                    "eye": (bk2[0], bk2[1], Z_L3 + 1.41),
                    "look": (bk2_l[0], bk2_l[1], Z_L3 + 1.28),
                    "fov": 45.0,
                    "doy": 152,
                    "hour": 10.21,
                    "exposure": 0.52,
                    "beat": "2. 7-Tier Steel Parallax",
                    "comment": "Easy 2.0-ft lateral slider opening perspective depth across the 7 tiers of cantilevered olive-grey steel shelves",
                },
                {
                    "t": 6.0,
                    "eye": (bk3[0], bk3[1], Z_L3 + 1.43),
                    "look": (bk3_l[0], bk3_l[1], Z_L3 + 1.29),
                    "fov": 45.5,
                    "doy": 152,
                    "hour": 10.22,
                    "exposure": 0.50,
                    "beat": "3. Clerestory Light",
                    "comment": "Subtle reveal of North clerestory sun-louver daylight washing softly over the dark steel canopies & colorful books",
                },
            ],
        },
        {
            "dir": "broll06_lobby_fixtures_screen",
            "title": "B6 — Lobby 3×3 Ring Luminaires & S-Curved Coat Screen (6s · Easy Slider)",
            "duration_sec": 6.0,
            "nodal_dist_m": 0.80,
            "beats": [
                {
                    "t": 0.0,
                    "eye": (-19.60, -42.55, Z_LOBBY + 1.44),
                    "look": (-27.35, -36.75, Z_LOBBY + 1.78),
                    "fov": 49.0,
                    "doy": 152,
                    "hour": 10.6,
                    "exposure": 0.46,
                    "beat": "1. Serpentine Birch",
                    "comment": "Serene Lobby frame on Aalto's freestanding 6'-6\" S-curved vertical birch coat-rack screen over dark quarry tile",
                },
                {
                    "t": 3.0,
                    "eye": (-19.10, -41.75, Z_LOBBY + 1.46),
                    "look": (-27.10, -36.50, Z_LOBBY + 1.92),
                    "fov": 49.0,
                    "doy": 152,
                    "hour": 10.61,
                    "exposure": 0.44,
                    "beat": "2. Batten Parallax",
                    "comment": "Easy 1.9-ft diagonal slider shifting depth across the 56 vertical birch battens & dark metal feet",
                },
                {
                    "t": 6.0,
                    "eye": (-18.60, -40.95, Z_LOBBY + 1.48),
                    "look": (-26.85, -36.25, Z_LOBBY + 2.06),
                    "fov": 49.5,
                    "doy": 152,
                    "hour": 10.62,
                    "exposure": 0.42,
                    "beat": "3. Tiered Ring Fixtures",
                    "comment": "Clean upward finish highlighting Aalto's glowing white tiered concentric-ring Lobby ceiling luminaires",
                },
            ],
        },
        {
            "dir": "broll07_control_and_louvers",
            "title": "B7 — Control Counter, 7 Birch Louvers & Bronze Rail (6s · Easy Slider)",
            "duration_sec": 6.0,
            "nodal_dist_m": 0.80,
            "beats": [
                {
                    "t": 0.0,
                    "eye": (-10.20, -12.90, Z_L3 + 1.47),
                    "look": (-2.75, -2.75, Z_L3 + 1.23),
                    "fov": 49.0,
                    "doy": 152,
                    "hour": 11.4,
                    "exposure": 0.58,
                    "beat": "1. South Nose & Fence",
                    "comment": "Calm architectural framing of the stepped birch Control Counter, matte-black top & open vertical-birch barrier fence",
                },
                {
                    "t": 3.0,
                    "eye": (-9.25, -13.10, Z_L3 + 1.49),
                    "look": (-2.40, -2.40, Z_L3 + 1.25),
                    "fov": 49.0,
                    "doy": 152,
                    "hour": 11.41,
                    "exposure": 0.56,
                    "beat": "2. Bronze Handrail Depth",
                    "comment": "Easy 1.9-ft slider letting the raised dark-bronze handrail on curved J-brackets subtly parallax across the slatted drum",
                },
                {
                    "t": 6.0,
                    "eye": (-8.30, -13.30, Z_L3 + 1.51),
                    "look": (-2.05, -2.05, Z_L3 + 1.27),
                    "fov": 49.5,
                    "doy": 152,
                    "hour": 11.42,
                    "exposure": 0.54,
                    "beat": "3. Drum & Counter Harmony",
                    "comment": "Settling cleanly on the curved harmony of the polycentric birch desk beneath the floating slatted ceiling drum",
                },
            ],
        },
    ]


def audit_broll(spec: dict) -> tuple[list[str], float]:
    """Audit every 30 fps frame against columns/ceilings and compute total eye travel (ft)."""
    kfs = _unwrap_kfs(spec["keyframes"])
    dur = float(spec["duration_sec"])
    fps = int(spec["fps"])
    n_frames = round(dur * fps)
    ts = [float(k["t"]) for k in kfs]
    issues: list[str] = []

    cols = [
        ("Well_W_South", -31.15, 1.80),
        ("Well_1_WNW", -21.96, 25.30),
        ("Well_2_NNW", -5.97, 34.47),
        ("Well_3_NNE", 14.43, 32.68),
        ("Well_4_ENE", 31.34, 24.44),
        ("SouthCol(-19,0)", -19.0, 0.0),
        ("Pair_D_L", 25.63, 59.98),
        ("Pair_D_R", 30.80, 58.31),
        ("CanopyCol_West", -18.0, -65.97),
        ("CanopyCol_Center", -9.0, -65.97),
        ("CanopyCol_East", 0.0, -65.97),
    ]

    prev_pt: tuple[float, float, float] | None = None
    total_ft = 0.0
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
        x_ft, y_ft, z_ft = ex * M_TO_FT, ey * M_TO_FT, ez * M_TO_FT
        if prev_pt is not None:
            total_ft += math.sqrt((x_ft - prev_pt[0]) ** 2 + (y_ft - prev_pt[1]) ** 2 + (z_ft - prev_pt[2]) ** 2)
        prev_pt = (x_ft, y_ft, z_ft)

        for cname, cx, cy in cols:
            d = math.hypot(x_ft - cx, y_ft - cy)
            if d < 1.65:
                issues.append(f"{spec['prefix']} t={t:5.2f}s: Eye ({x_ft:.2f},{y_ft:.2f}) too close to {cname} (d={d:.2f}ft)")
        if ez > 3.10:
            issues.append(f"{spec['prefix']} t={t:5.2f}s: Eye Z={ez:.2f}m too close to ceiling")
        if ez < Z_MEZZ + 0.45:
            issues.append(f"{spec['prefix']} t={t:5.2f}s: Eye Z={ez:.2f}m below safe floor height")
    return issues, total_ft


def main() -> int:
    total_issues = 0
    for item in build_broll_specs():
        shot_dir = BASE_DIR / item["dir"]
        shot_dir.mkdir(parents=True, exist_ok=True)
        kfs = []
        for b in item["beats"]:
            orb = eye_target_to_orbit(b["eye"], b["look"], nodal_dist_m=item["nodal_dist_m"])
            kfs.append(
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
        payload = {
            "prefix": item["dir"],
            "title": item["title"],
            "width": 2560,
            "height": 1440,
            "fps": 30,
            "duration_sec": float(item["duration_sec"]),
            "lights": "day_all",
            "exposure_mode": "keyframed",
            "keyframes": kfs,
        }
        issues, total_ft = audit_broll(payload)
        out_path = shot_dir / "motion.json"
        out_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        speed_fps = total_ft / float(item["duration_sec"])
        status = "OK (0 collisions)" if not issues else f"WARN ({len(issues)} issues)"
        print(
            f"[{item['dir']:28s}] {item['duration_sec']:4.1f}s | travel={total_ft:4.1f} ft "
            f"({speed_fps:.2f} ft/s) | {status}"
        )
        for iss in issues[:6]:
            print("  !", iss)
        total_issues += len(issues)
    return 1 if total_issues else 0


if __name__ == "__main__":
    sys.exit(main())
