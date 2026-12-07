#!/usr/bin/env python3
"""
Procedural Pacific Northwest Botanical Foliage Sprite Atlas Generator
for Alvar Aalto's Mount Angel Abbey Library (WebGL2 & Blender 5.2 Cycles).

Generates a 1024x1024 RGBA atlas (`docs/overlays/scene/textures/foliage_atlas.webp`,
2x2 tiles of 512x512, rendered at 2x supersampling = 2048x2048 and Lanczos-downsampled
with RGB color dilation into alpha==0 pixels for halo-free mipmaps):

  Tile (0, 0) [UV u:0.0..0.5, v:0.5..1.0] — Giant Sequoia (*Sequoiadendron giganteum*) lush bough plume
  Tile (1, 0) [UV u:0.5..1.0, v:0.5..1.0] — Cedar of Lebanon (*Cedrus libani*) wide lacy glaucous spray
  Tile (0, 1) [UV u:0.0..0.5, v:0.0..0.5] — Copper Beech (*Fagus sylvatica* 'Purpurea') dense leaf cluster
  Tile (1, 1) [UV u:0.5..1.0, v:0.0..0.5] — Oregon White Oak (*Quercus garryana*) lobed leaf cluster

Usage:
  python3 scripts/generate_foliage_atlas.py [--out-dir DIR] [--png] [--preview]
"""

from __future__ import annotations

import argparse
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUT_DIR = REPO_ROOT / "docsrc" / "_extra" / "overlays" / "scene" / "textures"
TILE_SS = 1024  # 2x supersampled per-tile resolution
TILE_OUT = 512  # Final per-tile resolution (2x2 atlas = 1024x1024)


def _lerp_rgb(
    c0: tuple[int, int, int],
    c1: tuple[int, int, int],
    t: float,
) -> tuple[int, int, int]:
    t = max(0.0, min(1.0, t))
    return (
        round(c0[0] + (c1[0] - c0[0]) * t),
        round(c0[1] + (c1[1] - c0[1]) * t),
        round(c0[2] + (c1[2] - c0[2]) * t),
    )


def _jitter_rgb(
    c: tuple[int, int, int],
    rng: random.Random,
    amt: int = 10,
) -> tuple[int, int, int]:
    return (
        max(0, min(255, c[0] + rng.randint(-amt, amt))),
        max(0, min(255, c[1] + rng.randint(-amt, amt))),
        max(0, min(255, c[2] + rng.randint(-amt, amt))),
    )


def _draw_tapered_twig(
    draw: ImageDraw.ImageDraw,
    pts: list[tuple[float, float]],
    w0: float,
    w1: float,
    color: tuple[int, int, int, int],
) -> None:
    n = len(pts) - 1
    if n <= 0:
        return
    for i in range(n):
        t0 = i / n
        t1 = (i + 1) / n
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        dx, dy = x1 - x0, y1 - y0
        seg_len = math.hypot(dx, dy)
        if seg_len < 1e-3:
            continue
        nx, ny = -dy / seg_len, dx / seg_len
        r0 = 0.5 * (w0 + (w1 - w0) * t0)
        r1 = 0.5 * (w0 + (w1 - w0) * t1)
        poly = [
            (x0 + nx * r0, y0 + ny * r0),
            (x1 + nx * r1, y1 + ny * r1),
            (x1 - nx * r1, y1 - ny * r1),
            (x0 - nx * r0, y0 - ny * r0),
        ]
        draw.polygon(poly, fill=color)
        draw.ellipse((x1 - r1, y1 - r1, x1 + r1, y1 + r1), fill=color)


def _dilate_rgb_into_alpha(rgba: np.ndarray, iterations: int = 14) -> np.ndarray:
    """Bleed opaque RGB into alpha==0 pixels to prevent dark mipmap fringes."""
    out = rgba.copy().astype(np.float32)
    alpha = out[:, :, 3]
    valid = alpha > 16.0
    rgb = out[:, :, :3].copy()

    for _ in range(iterations):
        if np.all(valid):
            break
        acc_rgb = np.zeros_like(rgb)
        acc_cnt = np.zeros(valid.shape, dtype=np.float32)
        for dy, dx in (
            (-1, 0),
            (1, 0),
            (0, -1),
            (0, 1),
            (-1, -1),
            (1, 1),
            (-1, 1),
            (1, -1),
        ):
            shifted_valid = np.roll(np.roll(valid, dy, axis=0), dx, axis=1)
            shifted_rgb = np.roll(np.roll(rgb, dy, axis=0), dx, axis=1)
            if dy == 1:
                shifted_valid[0, :] = False
            elif dy == -1:
                shifted_valid[-1, :] = False
            if dx == 1:
                shifted_valid[:, 0] = False
            elif dx == -1:
                shifted_valid[:, -1] = False
            w = shifted_valid.astype(np.float32)
            acc_rgb += shifted_rgb * w[:, :, None]
            acc_cnt += w
        fill_mask = (~valid) & (acc_cnt > 0.0)
        rgb[fill_mask] = acc_rgb[fill_mask] / acc_cnt[fill_mask, None]
        valid = valid | fill_mask

    out[:, :, :3] = np.clip(rgb, 0.0, 255.0)
    return out.astype(np.uint8)


# =============================================================================
# 1. GIANT SEQUOIA LUSH BOUGH PLUME (Tile 0, 0)
# =============================================================================


def render_sequoia_tile() -> Image.Image:
    rng = random.Random(107)
    img = Image.new("RGBA", (TILE_SS, TILE_SS), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")

    # Deep rich Pacific Northwest Giant Sequoia tones
    c_bark = (70, 44, 31)
    c_bark_hi = (92, 58, 41)
    c_deep = (15, 30, 18)
    c_mid = (28, 51, 30)
    c_bright = (47, 77, 43)
    c_tip = (68, 98, 55)

    spine: list[tuple[float, float]] = []
    for k in range(13):
        t = k / 12.0
        x = TILE_SS * (0.50 + 0.020 * math.sin(t * 3.8))
        y = TILE_SS * (0.91 - 0.72 * t)
        spine.append((x, y))

    branchlets: list[tuple[list[tuple[float, float]], float, float]] = []
    for k in range(1, 12):
        t = k / 12.0
        bx, by = spine[k]
        span = TILE_SS * (
            0.33 * math.sin(min(1.0, (t + 0.14) * 0.96) * math.pi * 0.88) + 0.06
        )
        for side in (-1.0, 1.0):
            ang_base = -math.pi * 0.5 + side * (
                0.85 + 0.42 * (1.0 - t) + rng.uniform(-0.08, 0.08)
            )
            length = span * rng.uniform(0.84, 1.04)
            bpts = []
            for s in range(7):
                u = s / 6.0
                ang = ang_base - side * 0.28 * (u * u)
                px = bx + math.cos(ang) * length * u + rng.uniform(-4, 4) * u
                py = by + math.sin(ang) * length * u - 22.0 * (u * u)
                bpts.append((px, py))
            branchlets.append((bpts, t, side))

    def draw_plume(
        cx: float,
        cy: float,
        angle: float,
        length: float,
        width: float,
        shade: float,
    ) -> None:
        s = max(0.0, min(1.0, shade))
        if s < 0.42:
            col = _lerp_rgb(c_deep, c_mid, s / 0.42)
        elif s < 0.80:
            col = _lerp_rgb(c_mid, c_bright, (s - 0.42) / 0.38)
        else:
            col = _lerp_rgb(c_bright, c_tip, (s - 0.80) / 0.20)
        col = _jitter_rgb(col, rng, 7)
        ca, sa = math.cos(angle), math.sin(angle)
        nx, ny = -sa, ca
        steps = 8
        for i in range(steps):
            u = i / (steps - 1)
            px = cx + ca * length * u
            py = cy + sa * length * u
            w_loc = width * (0.52 + 0.78 * math.sin(u * math.pi * 0.92))
            for sgn in (-1.0, 1.0):
                la = angle + sgn * (0.44 + rng.uniform(-0.10, 0.10))
                llen = w_loc * rng.uniform(0.88, 1.28)
                tx = px + math.cos(la) * llen
                ty = py + math.sin(la) * llen
                bw = max(4.0, width * 0.28)
                poly = [
                    (px - sa * bw, py + ca * bw),
                    (px + sa * bw, py - ca * bw),
                    (tx, ty),
                ]
                draw.polygon(poly, fill=(*_jitter_rgb(col, rng, 6), 255))
        tx = cx + ca * length * 1.14
        ty = cy + sa * length * 1.14
        bw = max(4.5, width * 0.34)
        draw.polygon(
            [
                (cx + ca * length * 0.72 + nx * bw, cy + sa * length * 0.72 + ny * bw),
                (cx + ca * length * 0.72 - nx * bw, cy + sa * length * 0.72 - ny * bw),
                (tx, ty),
            ],
            fill=(*_jitter_rgb(col, rng, 7), 255),
        )

    # Pass 1: Lush dark inner shadow plumes
    for bpts, t, _side in branchlets:
        for i in range(len(bpts) - 1):
            u = i / (len(bpts) - 1)
            x0, y0 = bpts[i]
            x1, y1 = bpts[i + 1]
            ang = math.atan2(y1 - y0, x1 - x0)
            for _ in range(5):
                f = rng.uniform(0.0, 1.0)
                px = x0 + (x1 - x0) * f + rng.uniform(-16, 16)
                py = y0 + (y1 - y0) * f + rng.uniform(-16, 16)
                sa = ang + rng.uniform(-0.90, 0.90)
                slen = (
                    rng.uniform(62.0, 108.0)
                    * (1.05 - 0.24 * u)
                    * (1.05 - 0.22 * t)
                )
                draw_plume(px, py, sa, slen, slen * 0.34, shade=0.08 + 0.24 * u + 0.14 * t)

    # Pass 2: Central reddish-brown spine & branchlets peeking softly through
    _draw_tapered_twig(draw, spine, 16.0, 4.0, (*c_bark, 255))
    for bpts, t, _ in branchlets:
        _draw_tapered_twig(draw, bpts, 7.5 * (1.0 - 0.45 * t), 2.2, (*c_bark_hi, 255))

    # Pass 3: Mid & sunlit upper feathery plumes along spine & branchlets
    for bpts, t, side in branchlets:
        for i in range(len(bpts) - 1):
            u = i / (len(bpts) - 1)
            x0, y0 = bpts[i]
            x1, y1 = bpts[i + 1]
            ang = math.atan2(y1 - y0, x1 - x0)
            for sgn in (-1.0, 1.0):
                for _ in range(2):
                    f = rng.uniform(0.10, 0.98)
                    px = x0 + (x1 - x0) * f + rng.uniform(-12, 12)
                    py = y0 + (y1 - y0) * f + rng.uniform(-12, 12)
                    sa = ang + sgn * rng.uniform(0.24, 0.78)
                    slen = (
                        rng.uniform(54.0, 96.0)
                        * (1.05 - 0.25 * u)
                        * (1.05 - 0.20 * t)
                    )
                    sun = (
                        0.28
                        + 0.38 * u
                        + 0.26 * t
                        + (0.08 if side > 0 else -0.05)
                        + rng.uniform(-0.08, 0.12)
                    )
                    draw_plume(px, py, sa, slen, slen * 0.33, shade=sun)
        tx, ty = bpts[-1]
        ang = math.atan2(bpts[-1][1] - bpts[-2][1], bpts[-1][0] - bpts[-2][0])
        for d_ang in (-0.42, 0.0, 0.42):
            draw_plume(
                tx,
                ty,
                ang + d_ang,
                rng.uniform(56, 82),
                24.0,
                shade=0.68 + 0.24 * t + rng.uniform(-0.08, 0.10),
            )

    for k in range(2, len(spine)):
        t = k / (len(spine) - 1)
        sx, sy = spine[k]
        for d_ang in (-0.55, 0.0, 0.55):
            draw_plume(
                sx + rng.uniform(-10, 10),
                sy + rng.uniform(-10, 10),
                -math.pi * 0.5 + d_ang,
                rng.uniform(56, 86),
                24.0,
                shade=0.42 + 0.48 * t,
            )

    return img


# =============================================================================
# 2. CEDAR OF LEBANON WIDE LACY GLAUCOUS SPRAY (Tile 1, 0)
# =============================================================================


def render_cedar_tile() -> Image.Image:
    rng = random.Random(209)
    img = Image.new("RGBA", (TILE_SS, TILE_SS), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")

    c_twig = (52, 43, 35)
    c_deep = (22, 37, 33)
    c_mid = (42, 66, 58)
    c_glaucous = (67, 97, 86)
    c_silver = (94, 125, 112)

    ox, oy = TILE_SS * 0.50, TILE_SS * 0.92
    twigs: list[tuple[list[tuple[float, float]], float]] = []

    main_angles = [-2.68, -2.35, -2.02, -1.72, -1.42, -1.12, -0.78, -0.45]
    for idx, base_a in enumerate(main_angles):
        dist_f = (
            0.78
            + 0.22 * math.sin((idx / (len(main_angles) - 1)) * math.pi)
            + rng.uniform(-0.05, 0.05)
        )
        length = TILE_SS * 0.76 * dist_f
        pts = [(ox, oy)]
        cur_x, cur_y = ox, oy
        cur_a = base_a + rng.uniform(-0.05, 0.05)
        segs = 8
        for s in range(1, segs + 1):
            cur_a += rng.uniform(-0.09, 0.09)
            step = length / segs
            cur_x += math.cos(cur_a) * step
            cur_y += math.sin(cur_a) * step
            pts.append((cur_x, cur_y))
            if 2 <= s <= 6:
                for sgn in (-1.0, 1.0):
                    if rng.random() < 0.86:
                        sub_a = cur_a + sgn * rng.uniform(0.30, 0.65)
                        sub_len = length * (0.42 - 0.04 * s) * rng.uniform(0.85, 1.18)
                        spts = [(cur_x, cur_y)]
                        sx, sy = cur_x, cur_y
                        for _ in range(4):
                            sub_a += rng.uniform(-0.09, 0.09)
                            sx += math.cos(sub_a) * (sub_len / 4.0)
                            sy += math.sin(sub_a) * (sub_len / 4.0)
                            spts.append((sx, sy))
                        twigs.append((spts, 0.35 + 0.10 * s))
        twigs.append((pts, 0.16))

    def draw_cedar_rosette(
        cx: float,
        cy: float,
        radius: float,
        shade: float,
        n_needles: int = 24,
    ) -> None:
        s = max(0.0, min(1.0, shade))
        if s < 0.38:
            base = _lerp_rgb(c_deep, c_mid, s / 0.38)
        elif s < 0.76:
            base = _lerp_rgb(c_mid, c_glaucous, (s - 0.38) / 0.38)
        else:
            base = _lerp_rgb(c_glaucous, c_silver, (s - 0.76) / 0.24)
        core_r = radius * 0.28
        draw.ellipse(
            (cx - core_r, cy - core_r, cx + core_r, cy + core_r),
            fill=(*_jitter_rgb(base, rng, 6), 255),
        )
        for _ in range(n_needles):
            a = rng.uniform(0.0, 2.0 * math.pi)
            r = radius * rng.uniform(0.58, 1.18)
            x1 = cx + math.cos(a) * r
            y1 = cy + math.sin(a) * r
            col = _jitter_rgb(base, rng, 10)
            nx, ny = -math.sin(a) * 2.7, math.cos(a) * 2.7
            draw.polygon(
                [(cx + nx, cy + ny), (cx - nx, cy - ny), (x1, y1)],
                fill=(*col, 255),
            )

    for pts, _level in twigs:
        for i in range(1, len(pts)):
            u = i / (len(pts) - 1)
            x0, y0 = pts[i - 1]
            x1, y1 = pts[i]
            for f in (0.20, 0.55, 0.90):
                px = x0 + (x1 - x0) * f + rng.uniform(-14, 14)
                py = y0 + (y1 - y0) * f + rng.uniform(-14, 14)
                rad = rng.uniform(26.0, 44.0) * (1.06 - 0.22 * u)
                draw_cedar_rosette(px, py, rad, shade=0.06 + 0.22 * u, n_needles=20)

    for pts, level in twigs:
        w0 = 10.5 if level < 0.25 else 4.8
        w1 = 2.4 if level < 0.25 else 1.6
        _draw_tapered_twig(draw, pts, w0, w1, (*c_twig, 255))

    for pts, _level in twigs:
        for i in range(1, len(pts)):
            u = i / (len(pts) - 1)
            x0, y0 = pts[i - 1]
            x1, y1 = pts[i]
            for f in (0.16, 0.48, 0.78, 1.0):
                if rng.random() < 0.16:
                    continue
                px = x0 + (x1 - x0) * f + rng.uniform(-12, 12)
                py = y0 + (y1 - y0) * f + rng.uniform(-12, 12)
                sun = (
                    0.26
                    + 0.42 * u
                    + 0.26 * (1.0 - py / TILE_SS)
                    + rng.uniform(-0.10, 0.14)
                )
                rad = rng.uniform(25.0, 42.0) * (1.02 - 0.20 * u)
                draw_cedar_rosette(px, py, rad, shade=sun, n_needles=24)

    return img


# =============================================================================
# 3. COPPER BEECH DENSE LEAF CLUSTER (Tile 0, 1)
# =============================================================================


def _draw_beech_leaf(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    angle: float,
    length: float,
    width: float,
    col_l: tuple[int, int, int],
    col_r: tuple[int, int, int],
    vein_col: tuple[int, int, int],
) -> None:
    ca, sa = math.cos(angle), math.sin(angle)
    nx, ny = -sa, ca

    def pt(u: float, v: float) -> tuple[float, float]:
        return (
            cx + ca * (u * length) + nx * (v * width),
            cy + sa * (u * length) + ny * (v * width),
        )

    profile = [
        (0.0, 0.0),
        (0.18, 0.35),
        (0.42, 0.52),
        (0.68, 0.44),
        (0.86, 0.21),
        (1.0, 0.0),
    ]
    left_poly = [pt(u, v) for u, v in profile] + [pt(0.0, 0.0)]
    right_poly = [pt(u, -v) for u, v in profile] + [pt(0.0, 0.0)]
    draw.polygon(left_poly, fill=(*col_l, 255))
    draw.polygon(right_poly, fill=(*col_r, 255))
    draw.line([pt(0.04, 0.0), pt(0.92, 0.0)], fill=(*vein_col, 255), width=2)


def render_beech_tile() -> Image.Image:
    rng = random.Random(311)
    img = Image.new("RGBA", (TILE_SS, TILE_SS), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")

    c_twig = (48, 36, 35)
    c_deep = (34, 18, 24)
    c_mid = (62, 31, 39)
    c_copper = (96, 48, 43)
    c_sun = (128, 70, 54)

    ox, oy = TILE_SS * 0.50, TILE_SS * 0.88
    stems: list[list[tuple[float, float]]] = []
    for base_a, rel_len in (
        (-2.42, 0.48),
        (-2.08, 0.60),
        (-1.74, 0.66),
        (-1.42, 0.66),
        (-1.08, 0.59),
        (-0.74, 0.47),
    ):
        pts = [(ox, oy)]
        x, y, a = ox, oy, base_a + rng.uniform(-0.06, 0.06)
        stem_len = TILE_SS * rel_len
        for s in range(1, 7):
            a += rng.uniform(-0.12, 0.12)
            x += math.cos(a) * (stem_len / 6.0)
            y += math.sin(a) * (stem_len / 6.0)
            pts.append((x, y))
            if 1 <= s <= 5:
                for sgn in (-1.0, 1.0):
                    if rng.random() < 0.72:
                        sa = a + sgn * rng.uniform(0.32, 0.72)
                        spts = [(x, y)]
                        sx, sy = x, y
                        for _ in range(3):
                            sa += rng.uniform(-0.10, 0.10)
                            sx += math.cos(sa) * (stem_len * 0.115)
                            sy += math.sin(sa) * (stem_len * 0.115)
                            spts.append((sx, sy))
                        stems.append(spts)
        stems.append(pts)

    leaves: list[tuple[float, float, float, float, float, float]] = []
    for pts in stems:
        for i in range(1, len(pts)):
            u = i / (len(pts) - 1)
            x0, y0 = pts[i - 1]
            x1, y1 = pts[i]
            ang = math.atan2(y1 - y0, x1 - x0)
            for sgn in (-1.0, 1.0):
                for _ in range(2):
                    if rng.random() < 0.18:
                        continue
                    f = rng.uniform(0.15, 0.98)
                    lx = x0 + (x1 - x0) * f + rng.uniform(-18, 18)
                    ly = y0 + (y1 - y0) * f + rng.uniform(-18, 18)
                    la = ang + sgn * rng.uniform(0.30, 1.15)
                    llen = rng.uniform(72.0, 118.0) * (1.02 - 0.15 * u)
                    lwid = llen * rng.uniform(0.52, 0.65)
                    shade = (
                        0.08
                        + 0.48 * (1.0 - ly / TILE_SS)
                        + 0.24 * u
                        + rng.uniform(-0.18, 0.22)
                    )
                    leaves.append((shade, lx, ly, la, llen, lwid))
        tx, ty = pts[-1]
        ang = math.atan2(pts[-1][1] - pts[-2][1], pts[-1][0] - pts[-2][0])
        for da in (-0.38, 0.0, 0.38):
            leaves.append(
                (
                    0.72 + rng.uniform(-0.12, 0.22),
                    tx + rng.uniform(-8, 8),
                    ty + rng.uniform(-8, 8),
                    ang + da,
                    rng.uniform(68, 98),
                    rng.uniform(38, 56),
                )
            )

    leaves.sort(key=lambda item: item[0])
    split = int(len(leaves) * 0.44)
    for idx, (shade, lx, ly, la, llen, lwid) in enumerate(leaves):
        if idx == split:
            for pts in stems:
                _draw_tapered_twig(
                    draw, pts, 7.0 if len(pts) > 5 else 3.8, 1.8, (*c_twig, 255)
                )
        s = max(0.0, min(1.0, shade))
        if s < 0.40:
            base = _lerp_rgb(c_deep, c_mid, s / 0.40)
        elif s < 0.76:
            base = _lerp_rgb(c_mid, c_copper, (s - 0.40) / 0.36)
        else:
            base = _lerp_rgb(c_copper, c_sun, (s - 0.76) / 0.24)
        col_l = _jitter_rgb(base, rng, 8)
        col_r = _jitter_rgb(_lerp_rgb(base, c_deep, 0.24), rng, 8)
        vein = _lerp_rgb(base, c_sun, 0.32)
        _draw_beech_leaf(draw, lx, ly, la, llen, lwid, col_l, col_r, vein)

    return img


# =============================================================================
# 4. OREGON WHITE OAK DENSE LOBED LEAF CLUSTER (Tile 1, 1)
# =============================================================================


def _draw_oak_leaf(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    angle: float,
    length: float,
    width: float,
    col_l: tuple[int, int, int],
    col_r: tuple[int, int, int],
    vein_col: tuple[int, int, int],
) -> None:
    ca, sa = math.cos(angle), math.sin(angle)
    nx, ny = -sa, ca

    def pt(u: float, v: float) -> tuple[float, float]:
        return (
            cx + ca * (u * length) + nx * (v * width),
            cy + sa * (u * length) + ny * (v * width),
        )

    half_profile = [
        (0.00, 0.00),
        (0.10, 0.06),
        (0.18, 0.24),
        (0.24, 0.29),
        (0.29, 0.16),
        (0.37, 0.43),
        (0.46, 0.50),
        (0.52, 0.24),
        (0.61, 0.52),
        (0.71, 0.48),
        (0.75, 0.22),
        (0.83, 0.32),
        (0.91, 0.23),
        (0.97, 0.09),
        (1.00, 0.00),
    ]
    left_poly = [pt(u, v) for u, v in half_profile] + [pt(0.0, 0.0)]
    right_poly = [pt(u, -v) for u, v in half_profile] + [pt(0.0, 0.0)]
    draw.polygon(left_poly, fill=(*col_l, 255))
    draw.polygon(right_poly, fill=(*col_r, 255))
    draw.line([pt(0.03, 0.0), pt(0.92, 0.0)], fill=(*vein_col, 255), width=2)


def render_oak_tile() -> Image.Image:
    rng = random.Random(419)
    img = Image.new("RGBA", (TILE_SS, TILE_SS), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")

    c_twig = (60, 50, 41)
    c_deep = (26, 40, 21)
    c_mid = (50, 71, 36)
    c_sage = (78, 99, 50)
    c_sun = (104, 122, 65)

    ox, oy = TILE_SS * 0.50, TILE_SS * 0.88
    stems: list[list[tuple[float, float]]] = []
    for base_a, rel_len in (
        (-2.42, 0.48),
        (-2.05, 0.60),
        (-1.72, 0.66),
        (-1.38, 0.65),
        (-1.05, 0.58),
        (-0.72, 0.46),
    ):
        pts = [(ox, oy)]
        x, y, a = ox, oy, base_a + rng.uniform(-0.07, 0.07)
        stem_len = TILE_SS * rel_len
        for s in range(1, 6):
            a += rng.uniform(-0.16, 0.16)
            x += math.cos(a) * (stem_len / 5.0)
            y += math.sin(a) * (stem_len / 5.0)
            pts.append((x, y))
            if 1 <= s <= 4:
                for sgn in (-1.0, 1.0):
                    if rng.random() < 0.74:
                        sa = a + sgn * rng.uniform(0.36, 0.78)
                        spts = [(x, y)]
                        sx, sy = x, y
                        for _ in range(3):
                            sa += rng.uniform(-0.12, 0.12)
                            sx += math.cos(sa) * (stem_len * 0.115)
                            sy += math.sin(sa) * (stem_len * 0.115)
                            spts.append((sx, sy))
                        stems.append(spts)
        stems.append(pts)

    leaves: list[tuple[float, float, float, float, float, float]] = []
    for pts in stems:
        for i in range(1, len(pts)):
            u = i / (len(pts) - 1)
            px, py = pts[i]
            ang = math.atan2(pts[i][1] - pts[i - 1][1], pts[i][0] - pts[i - 1][0])
            n_cl = 5 if i == len(pts) - 1 else 3
            for k in range(n_cl):
                la = ang + (k - 0.5 * (n_cl - 1)) * 0.62 + rng.uniform(-0.24, 0.24)
                llen = rng.uniform(82.0, 126.0) * (1.02 - 0.12 * u)
                lwid = llen * rng.uniform(0.58, 0.70)
                shade = (
                    0.08
                    + 0.48 * (1.0 - py / TILE_SS)
                    + 0.24 * u
                    + rng.uniform(-0.18, 0.22)
                )
                leaves.append(
                    (
                        shade,
                        px + rng.uniform(-14, 14),
                        py + rng.uniform(-14, 14),
                        la,
                        llen,
                        lwid,
                    )
                )

    leaves.sort(key=lambda item: item[0])
    split = int(len(leaves) * 0.42)
    for idx, (shade, lx, ly, la, llen, lwid) in enumerate(leaves):
        if idx == split:
            for pts in stems:
                _draw_tapered_twig(
                    draw, pts, 8.0 if len(pts) > 4 else 4.2, 2.0, (*c_twig, 255)
                )
        s = max(0.0, min(1.0, shade))
        if s < 0.38:
            base = _lerp_rgb(c_deep, c_mid, s / 0.38)
        elif s < 0.76:
            base = _lerp_rgb(c_mid, c_sage, (s - 0.38) / 0.38)
        else:
            base = _lerp_rgb(c_sage, c_sun, (s - 0.76) / 0.24)
        col_l = _jitter_rgb(base, rng, 8)
        col_r = _jitter_rgb(_lerp_rgb(base, c_deep, 0.24), rng, 8)
        vein = _lerp_rgb(base, c_sun, 0.34)
        _draw_oak_leaf(draw, lx, ly, la, llen, lwid, col_l, col_r, vein)

    return img


def generate_atlas(
    out_dir: Path = DEFAULT_OUT_DIR,
    *,
    write_png: bool = False,
    write_preview: bool = False,
) -> Path:
    """Build and write the 1024x1024 botanical foliage atlas WebP."""
    out_dir.mkdir(parents=True, exist_ok=True)
    tiles = {
        "sequoia": render_sequoia_tile(),
        "cedar": render_cedar_tile(),
        "beech": render_beech_tile(),
        "oak": render_oak_tile(),
    }

    atlas_ss = Image.new("RGBA", (TILE_SS * 2, TILE_SS * 2), (0, 0, 0, 0))
    atlas_ss.paste(tiles["sequoia"], (0, 0))
    atlas_ss.paste(tiles["cedar"], (TILE_SS, 0))
    atlas_ss.paste(tiles["beech"], (0, TILE_SS))
    atlas_ss.paste(tiles["oak"], (TILE_SS, TILE_SS))

    atlas = atlas_ss.resize((TILE_OUT * 2, TILE_OUT * 2), Image.Resampling.LANCZOS)
    arr = np.array(atlas)
    arr_bleed = _dilate_rgb_into_alpha(arr, iterations=14)
    atlas_out = Image.fromarray(arr_bleed, mode="RGBA")

    atlas_webp = out_dir / "foliage_atlas.webp"
    atlas_out.save(atlas_webp, format="WEBP", quality=86, method=6)

    if write_png:
        atlas_png = out_dir / "foliage_atlas.png"
        atlas_out.save(atlas_png, optimize=True)
        print(f"Wrote {atlas_png} ({atlas_png.stat().st_size / 1024:.1f} KB)")

    for name, (tx, ty) in (
        ("sequoia", (0, 0)),
        ("cedar", (1, 0)),
        ("beech", (0, 1)),
        ("oak", (1, 1)),
    ):
        sub = arr_bleed[
            ty * TILE_OUT : (ty + 1) * TILE_OUT,
            tx * TILE_OUT : (tx + 1) * TILE_OUT,
            3,
        ]
        cov = float(np.mean(sub > 115)) * 100.0
        print(
            f"  tile {name:8s}: opaque coverage = {cov:5.1f}% "
            f"(open sky porosity = {100.0 - cov:5.1f}%)"
        )

    if write_preview:
        bg = Image.new("RGBA", atlas_out.size, (198, 214, 228, 255))
        preview = Image.alpha_composite(bg, atlas_out)
        pdraw = ImageDraw.Draw(preview)
        pdraw.line(
            [(TILE_OUT, 0), (TILE_OUT, TILE_OUT * 2)],
            fill=(90, 100, 110, 255),
            width=2,
        )
        pdraw.line(
            [(0, TILE_OUT), (TILE_OUT * 2, TILE_OUT)],
            fill=(90, 100, 110, 255),
            width=2,
        )
        preview_path = out_dir / "foliage_atlas_preview.png"
        preview.convert("RGB").save(preview_path)
        print(f"Wrote {preview_path}")

    print(f"Wrote {atlas_webp} ({atlas_webp.stat().st_size / 1024:.1f} KB)")
    return atlas_webp


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate Mount Angel 1024x1024 botanical foliage sprite atlas."
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=DEFAULT_OUT_DIR,
        help="Destination directory for foliage_atlas.webp",
    )
    parser.add_argument(
        "--png",
        action="store_true",
        help="Also write lossless foliage_atlas.png",
    )
    parser.add_argument(
        "--preview",
        action="store_true",
        help="Also write sky-composited foliage_atlas_preview.png",
    )
    args = parser.parse_args()
    generate_atlas(args.out_dir, write_png=args.png, write_preview=args.preview)


if __name__ == "__main__":
    main()
