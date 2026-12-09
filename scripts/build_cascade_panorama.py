#!/usr/bin/env python3
"""Generate the surveyed 360-degree Cascade Range & Mt. Hood horizon panorama for Blender Cycles.

Faithfully ports the exact surveyed Pacific Northwest mountain equations from
`docsrc/_extra/library-3d.js` (`FS_SKY`, calibrated to Mount Angel Abbey at
45.0579 deg N, 122.7755 deg W with Plan/Reference North +26.81 deg CW from True North):

  - Mt. Hood (Wy'east):          91.6 km, True  67.1 deg ENE -> XY = +49.7 deg
  - Mt. Jefferson (Seekseekqua): 87.9 km, True 118.7 deg ESE -> XY =  -1.9 deg
  - Mt. Adams (Pahto):          161.8 km, True  37.7 deg NE  -> XY = +79.1 deg
  - Mt. St. Helens:             133.9 km, True  19.5 deg NNE -> XY = +97.3 deg
  - Three Sisters:              128.0 km, True 141.8 deg SE  -> XY = -25.0 deg
  - Mid-Distance Western Cascade Crest (40-65 km)
  - Near Foothills: Silverton/Abiqua Hills (East) & Oregon Coast Range (West)
  - Below-Horizon Willamette Valley floor + soft valley mist

Outputs a razor-sharp 6144x768 RGBA horizon band (`assets/cascade_horizon_band.png`)
spanning elevation [-14.0 deg, +8.0 deg] (`v=0` at -14 deg bottom, `v=1` at +8 deg top,
`u=0..1` mapped to `azXY = atan2(ry, rx) in [-180 deg, +180 deg]`).

Usage:
    uv run --offline --no-project --with numpy --with pillow python3 scripts/build_cascade_panorama.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent
OUT_PNG = REPO_ROOT / "assets" / "cascade_horizon_band.png"

WIDTH = 6144
HEIGHT = 768
ELEV_MIN_DEG = -14.0
ELEV_MAX_DEG = 8.0


def _ang_diff(a: np.ndarray, b: float) -> np.ndarray:
    return np.mod(a - b + 540.0, 360.0) - 180.0


def _smoothstep(edge0: float | np.ndarray, edge1: float | np.ndarray, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - edge0) / np.maximum(1e-6, edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _hash2(px: np.ndarray, py: np.ndarray) -> np.ndarray:
    s = np.sin(px * 127.1 + py * 311.7) * 43758.5453123
    return s - np.floor(s)


def _vnoise2(px: np.ndarray, py: np.ndarray) -> np.ndarray:
    ix = np.floor(px)
    iy = np.floor(py)
    fx = px - ix
    fy = py - iy
    ux = fx * fx * (3.0 - 2.0 * fx)
    uy = fy * fy * (3.0 - 2.0 * fy)
    a = _hash2(ix, iy)
    b = _hash2(ix + 1.0, iy)
    c = _hash2(ix, iy + 1.0)
    d = _hash2(ix + 1.0, iy + 1.0)
    return (a * (1.0 - ux) + b * ux) * (1.0 - uy) + (c * (1.0 - ux) + d * ux) * uy


def _fbm_circle(dx: np.ndarray, dy: np.ndarray, freq: float, seed: float) -> np.ndarray:
    px = dx * freq + seed
    py = dy * freq + seed * 1.37
    return (
        0.56 * _vnoise2(px, py)
        + 0.29 * _vnoise2(px * 2.07 + 13.1, py * 2.07 + 13.1)
        + 0.15 * _vnoise2(px * 4.19 + 29.7, py * 4.19 + 29.7)
    )


def generate_horizon_band(out_path: Path = OUT_PNG) -> Path:
    """Render 6144x768 RGBA Cascade Range & Willamette Valley horizon band."""
    # u in [0, 1] -> azXY in [-180, +180) degrees (matching atan2(ry, rx) / (2*pi) + 0.5)
    u = (np.arange(WIDTH, dtype=np.float64) + 0.5) / WIDTH
    az_deg = (u - 0.5) * 360.0  # (W,)
    az_rad = np.deg2rad(az_deg)
    dir_x = np.cos(az_rad)
    dir_y = np.sin(az_rad)

    # PNG row 0 = top (v = 1 -> ELEV_MAX_DEG), row H-1 = bottom (v = 0 -> ELEV_MIN_DEG)
    v = 1.0 - (np.arange(HEIGHT, dtype=np.float64) + 0.5) / HEIGHT
    elev_1d = ELEV_MIN_DEG + v * (ELEV_MAX_DEG - ELEV_MIN_DEG)  # (H,)
    px_deg = (ELEV_MAX_DEG - ELEV_MIN_DEG) / HEIGHT * 1.35  # crisp ~0.04 deg antialiasing

    # Broadcast 2D grids (H, W)
    elev = elev_1d[:, None]
    az = az_deg[None, :]
    dx2 = np.broadcast_to(dir_x[None, :], (HEIGHT, WIDTH))
    dy2 = np.broadcast_to(dir_y[None, :], (HEIGHT, WIDTH))

    # Crisp daytime Cascade atmospheric palette (modulated dynamically by Cycles sky/sun tint)
    horizon_col = np.array([0.84, 0.89, 0.94], dtype=np.float64)

    # Representative Mount Angel late-morning sun direction for subtle 3D snow/ridge relief
    # (True ~140 deg SE -> azXY ~ -23 deg, alt ~ 50 deg)
    s_az = math.radians(-23.0)
    s_alt = math.radians(50.0)
    s_dir = np.array([
        math.cos(s_alt) * math.cos(s_az),
        math.cos(s_alt) * math.sin(s_az),
        math.sin(s_alt),
    ])

    # Initialize RGB + Alpha (0.0 above horizon sky, 1.0 below horizon valley)
    rgb = np.broadcast_to(horizon_col[None, None, :], (HEIGHT, WIDTH, 3)).copy()
    alpha = np.zeros((HEIGHT, WIDTH), dtype=np.float64)

    # 1. Below-Horizon Willamette Valley Floor + Rolling Mist & Soft Agricultural Patchwork (elev <= +0.2 deg)
    valley_mask = 1.0 - _smoothstep(-0.10, 0.14, elev)
    valley_depth = np.clip(-elev / 14.0, 0.0, 1.0)
    # Perspective-foreshortened distant valley meadows, conifer belts & river mist bands
    persp_dist = 1.0 / np.maximum(0.035, np.abs(np.minimum(elev, -0.05)) * 0.085)
    gx = dx2 * persp_dist * 0.85
    gy = dy2 * persp_dist * 0.85
    field_macro = _vnoise2(gx * 0.35 + 4.2, gy * 0.35 + 1.9)
    field_fine = _vnoise2(gx * 1.45 + 11.7, gy * 1.45 + 7.3)
    meadow_col = np.array([0.52, 0.59, 0.46])[None, None, :]
    forest_col = np.array([0.32, 0.43, 0.36])[None, None, :]
    valley_rgb = (
        forest_col * (1.0 - field_macro[:, :, None]) + meadow_col * field_macro[:, :, None]
    ) * (0.90 + 0.16 * field_fine[:, :, None])
    # Soft atmospheric horizon mist fades distant valley smoothly into Cascade horizon
    valley_haze = np.power(valley_depth, 0.52)
    valley_col = horizon_col[None, None, :] * (1.0 - valley_haze[:, :, None]) + valley_rgb * valley_haze[:, :, None]
    rgb = rgb * (1.0 - valley_mask[:, :, None]) + valley_col * valley_mask[:, :, None]
    alpha = np.maximum(alpha, valley_mask)

    # 2. High Glaciated Cascade Stratovolcanoes (evaluated 1D along azimuth -> fast & exact!)
    peak_h = np.full(WIDTH, -10.0, dtype=np.float64)
    peak_center = np.full(WIDTH, 49.7, dtype=np.float64)
    peak_dist_km = np.full(WIDTH, 91.6, dtype=np.float64)
    snow_line = np.full(WIDTH, 1.25, dtype=np.float64)

    # A) Mt. Hood (Wy'east): 91.6 km, True 67.1 deg ENE -> XY = +49.7 deg
    d_hood = _ang_diff(az_deg, 49.7)
    m_hood = np.abs(d_hood) < 9.5
    w_h = np.where(d_hood > 0.0, 4.10, 5.35)
    u_h = np.abs(d_hood) / w_h
    cone_h = np.where(u_h < 1.0, np.power(np.maximum(0.0, 1.0 - u_h), 1.58), 0.0)
    apron_h = 0.42 * np.exp(-0.09 * d_hood * d_hood)
    horn_h = 0.22 * np.exp(-11.0 * d_hood * d_hood)
    barrett_n = 0.085 * np.exp(-5.5 * (d_hood - 0.95) ** 2)
    crater_s = -0.065 * np.exp(-14.0 * (d_hood + 0.52) ** 2) + 0.052 * np.exp(-18.0 * (d_hood + 0.85) ** 2)
    h_hood = 0.72 + 2.55 * np.maximum(cone_h, apron_h * 0.65) + horn_h + barrett_n + crater_s
    upd = m_hood & (h_hood > peak_h)
    peak_h = np.where(upd, h_hood, peak_h)
    peak_center = np.where(upd, 49.7, peak_center)
    peak_dist_km = np.where(upd, 91.6, peak_dist_km)
    snow_line = np.where(upd, 1.32, snow_line)

    # B) Mt. Jefferson (Seekseekqua): 87.9 km, True 118.7 deg ESE -> XY = -1.9 deg
    d_jeff = _ang_diff(az_deg, -1.9)
    m_jeff = np.abs(d_jeff) < 8.0
    u_j = np.abs(d_jeff) / 4.20
    cone_j = np.where(u_j < 1.0, np.power(np.maximum(0.0, 1.0 - u_j), 1.62), 0.0)
    apron_j = 0.36 * np.exp(-0.11 * d_jeff * d_jeff)
    pinnacle_j = 0.22 * np.exp(-15.0 * d_jeff * d_jeff) + 0.08 * np.exp(-9.0 * (d_jeff - 0.68) ** 2)
    h_jeff = 0.66 + 2.28 * np.maximum(cone_j, apron_j * 0.60) + pinnacle_j
    upd = m_jeff & (h_jeff > peak_h)
    peak_h = np.where(upd, h_jeff, peak_h)
    peak_center = np.where(upd, -1.9, peak_center)
    peak_dist_km = np.where(upd, 87.9, peak_dist_km)
    snow_line = np.where(upd, 1.30, snow_line)

    # C) Mt. Adams (Pahto): 161.8 km, True 37.7 deg NE -> XY = +79.1 deg
    d_adams = _ang_diff(az_deg, 79.1)
    m_adams = np.abs(d_adams) < 6.0
    u_a = np.abs(d_adams) / 3.80
    dome_a = np.where(u_a < 1.0, np.power(np.maximum(0.0, 1.0 - np.power(np.minimum(u_a, 1.0), 1.85)), 0.95), 0.0)
    h_adams = 0.58 + 1.18 * dome_a
    upd = m_adams & (h_adams > peak_h)
    peak_h = np.where(upd, h_adams, peak_h)
    peak_center = np.where(upd, 79.1, peak_center)
    peak_dist_km = np.where(upd, 161.8, peak_dist_km)
    snow_line = np.where(upd, 0.98, snow_line)

    # D) Mt. St. Helens (Lawetlat'la): 133.9 km, True 19.5 deg NNE -> XY = +97.3 deg
    d_hel = _ang_diff(az_deg, 97.3)
    m_hel = np.abs(d_hel) < 5.0
    u_s = np.abs(d_hel) / 3.10
    raw_cone = np.where(u_s < 1.0, 1.0 - np.power(np.minimum(u_s, 1.0), 1.32), 0.0)
    rim_flat = np.minimum(raw_cone, 0.66) / 0.66
    crater_dip = -0.05 * np.exp(-4.5 * d_hel * d_hel)
    h_hel = 0.50 + 0.88 * rim_flat + crater_dip
    upd = m_hel & (h_hel > peak_h)
    peak_h = np.where(upd, h_hel, peak_h)
    peak_center = np.where(upd, 97.3, peak_center)
    peak_dist_km = np.where(upd, 133.9, peak_dist_km)
    snow_line = np.where(upd, 0.88, snow_line)

    # E) Three Sisters: 128.0 km, True 141.8 deg SE -> XY = -25.0 deg
    d_sis = _ang_diff(az_deg, -25.0)
    m_sis = np.abs(d_sis) < 5.5
    h_sis = (
        0.58
        + 0.88 * np.exp(-0.85 * (d_sis + 1.0) ** 2)
        + 0.78 * np.exp(-1.10 * (d_sis - 0.35) ** 2)
        + 0.82 * np.exp(-0.95 * (d_sis - 1.55) ** 2)
    )
    upd = m_sis & (h_sis > peak_h)
    peak_h = np.where(upd, h_sis, peak_h)
    peak_center = np.where(upd, -25.0, peak_center)
    peak_dist_km = np.where(upd, 128.0, peak_dist_km)
    snow_line = np.where(upd, 0.96, snow_line)

    # Shade Volcano Peaks (glaciated snowcaps + rock ridge flutes + aerial perspective)
    peak_h_2d = peak_h[None, :]
    mask_peak = np.where(peak_h_2d > 0.05, 1.0 - _smoothstep(peak_h_2d - px_deg, peak_h_2d + px_deg, elev), 0.0)
    d_rel = _ang_diff(az, peak_center[None, :])
    ridge_flutes = 0.14 * (_fbm_circle(dir_x, dir_y, 42.0, 11.2)[None, :] - 0.5)
    flank = np.clip(d_rel / 2.6 + ridge_flutes, -1.0, 1.0)
    # Approximate mountain normal facing viewer with side flank tilt
    to_vx, to_vy = -dx2, -dy2
    left_x, left_y = -dy2, dx2
    hnx = to_vx * 0.72 + left_x * (flank * 0.85)
    hny = to_vy * 0.72 + left_y * (flank * 0.85)
    hlen = np.maximum(1e-6, np.hypot(hnx, hny))
    pnx, pny, pnz = (hnx / hlen) * 0.82, (hny / hlen) * 0.82, np.full_like(hnx, 0.57)
    n_dot_l = np.maximum(0.0, pnx * s_dir[0] + pny * s_dir[1] + pnz * s_dir[2])

    glacier_lobe = 0.18 * (_fbm_circle(dir_x, dir_y, 26.0, 3.4)[None, :] - 0.48)
    snow_mask = _smoothstep(snow_line[None, :] - 0.18, snow_line[None, :] + 0.30, elev + glacier_lobe)

    rock_albedo = np.array([0.28, 0.34, 0.48])
    snow_shadow = np.array([0.64, 0.75, 0.91])
    snow_lit = np.array([1.00, 1.00, 1.00])
    lit_t = np.clip(n_dot_l * 1.30 + 0.24, 0.0, 1.0)[:, :, None]
    surf_snow = snow_shadow[None, None, :] * (1.0 - lit_t) + snow_lit[None, None, :] * lit_t
    surf_rock = rock_albedo[None, None, :] * (0.76 + 0.46 * n_dot_l[:, :, None])
    peak_lit = surf_rock * (1.0 - snow_mask[:, :, None]) + surf_snow * snow_mask[:, :, None]

    base_haze = np.clip(0.24 + (peak_dist_km[None, :] - 90.0) * 0.0030, 0.20, 0.64)
    haze_amt = np.clip(base_haze + 0.24, 0.0, 0.80) * (1.0 - snow_mask) + base_haze * snow_mask
    peak_final = peak_lit * (1.0 - haze_amt[:, :, None]) + horizon_col[None, None, :] * haze_amt[:, :, None]

    rgb = rgb * (1.0 - mask_peak[:, :, None]) + peak_final * mask_peak[:, :, None]
    alpha = np.maximum(alpha, mask_peak)

    # 3. Mid-Distance Western Cascade Crest (40-65 km, seamless 360)
    d_casc_c = np.abs(_ang_diff(az_deg, 35.0))
    casc_env = 1.0 - _smoothstep(68.0, 112.0, d_casc_c)
    casc_h = (0.22 + casc_env * (0.62 + 0.62 * _fbm_circle(dir_x, dir_y, 9.5, 5.7)))[None, :]
    mask_casc = 1.0 - _smoothstep(casc_h - px_deg, casc_h + px_deg, elev)
    casc_shade = np.array([0.42, 0.53, 0.69])[None, None, :]
    base_mist = _smoothstep(casc_h, casc_h - 0.52, elev) * 0.32
    casc_haze = np.clip(0.60 + base_mist * 0.22, 0.0, 0.88)[:, :, None]
    casc_final = casc_shade * (1.0 - casc_haze) + horizon_col[None, None, :] * casc_haze
    rgb = rgb * (1.0 - mask_casc[:, :, None]) + casc_final * mask_casc[:, :, None]
    alpha = np.maximum(alpha, mask_casc)

    # 4. Near Foothills: Silverton/Abiqua Hills (East) & Oregon Coast Range (West)
    east_hills = 1.0 - _smoothstep(55.0, 105.0, np.abs(_ang_diff(az_deg, 25.0)))
    coast_range = 1.0 - _smoothstep(42.0, 88.0, np.abs(_ang_diff(az_deg, 185.0)))
    near_h = (
        0.16
        + east_hills * (0.26 + 0.34 * _fbm_circle(dir_x, dir_y, 12.5, 19.4))
        + coast_range * (0.26 + 0.34 * _fbm_circle(dir_x, dir_y, 10.5, 63.1))
    )[None, :]
    mask_near = 1.0 - _smoothstep(near_h - px_deg, near_h + px_deg, elev)
    fir_shadow = np.array([0.33, 0.43, 0.49])[None, None, :]
    ridge_crest = _smoothstep(near_h - 0.24, near_h, elev)
    near_haze = (0.50 + 0.16 * (1.0 - ridge_crest))[:, :, None]
    near_final = fir_shadow * (1.0 - near_haze) + horizon_col[None, None, :] * near_haze
    rgb = rgb * (1.0 - mask_near[:, :, None]) + near_final * mask_near[:, :, None]
    alpha = np.maximum(alpha, mask_near)

    rgba = np.zeros((HEIGHT, WIDTH, 4), dtype=np.uint8)
    rgba[:, :, :3] = np.clip(np.round(rgb * 255.0), 0, 255).astype(np.uint8)
    rgba[:, :, 3] = np.clip(np.round(alpha * 255.0), 0, 255).astype(np.uint8)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(rgba, mode="RGBA").save(out_path, optimize=True)
    print(f"[cascade-panorama] wrote {out_path} ({WIDTH}x{HEIGHT} RGBA, {out_path.stat().st_size / 1024:.1f} KB)")
    return out_path


if __name__ == "__main__":
    generate_horizon_band()
    sys.exit(0)
