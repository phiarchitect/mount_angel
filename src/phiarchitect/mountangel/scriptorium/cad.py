"""Reusable CAD geometry primitives, TraceBuilder, and WP calibration fitter for Scriptorium sheets."""

from __future__ import annotations

import math
from typing import Any

MAT_CONC = "concrete_board_formed"
MAT_BRICK = "brick_fired_clay"
MAT_STEEL = "steel_a36"
MAT_GLASS = "glass_architectural"
MAT_GYPSUM = "clt_plywood_laminated"
MAT_CASEWORK = "timber_douglas_fir"
MAT_WOOD_STRUCT = "timber_douglas_fir"
MAT_INSUL = "insulation_xps_rigid"


def _r(val: float) -> float:
    return round(float(val), 3)


def _pts_r(pts: list[tuple[float, float]]) -> list[list[float]]:
    return [[_r(x), _r(y)] for x, y in pts]


def _midpt(a: tuple[float, float], b: tuple[float, float]) -> tuple[float, float]:
    return ((a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5)


def _lerp_pt(a: tuple[float, float], b: tuple[float, float], t: float) -> tuple[float, float]:
    return (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))


def rect_poly(x0: float, y0: float, x1: float, y1: float) -> list[list[float]]:
    """Return rounded counter-clockwise rectangle vertices in feet."""
    return _pts_r([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])


def thick_wall_poly(
    p0: tuple[float, float],
    p1: tuple[float, float],
    thickness_ft: float,
    offset_ratio: float = 0.0,
) -> list[list[float]]:
    """Extrude segment p0->p1 into a closed wall polygon of given thickness (ft).

    ``offset_ratio=0.0`` centers on the segment; ``+0.5`` shifts left of p0->p1; ``-0.5`` shifts right.
    """
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    length = math.hypot(dx, dy)
    if length < 1e-6:
        return rect_poly(p0[0], p0[1], p0[0] + 0.1, p0[1] + 0.1)
    nx, ny = -dy / length, dx / length
    c = offset_ratio * thickness_ft
    d_lo = c - 0.5 * thickness_ft
    d_hi = c + 0.5 * thickness_ft
    return _pts_r([
        (p0[0] + nx * d_lo, p0[1] + ny * d_lo),
        (p1[0] + nx * d_lo, p1[1] + ny * d_lo),
        (p1[0] + nx * d_hi, p1[1] + ny * d_hi),
        (p0[0] + nx * d_hi, p0[1] + ny * d_hi),
    ])


def circle_poly(cx: float, cy: float, r_ft: float, n: int = 18) -> list[list[float]]:
    """Return rounded N-gon approximation of a circle of radius ``r_ft`` centered at ``(cx, cy)``."""
    pts: list[list[float]] = []
    for i in range(n):
        a = 2.0 * math.pi * i / n
        pts.append([_r(cx + r_ft * math.cos(a)), _r(cy + r_ft * math.sin(a))])
    return pts


def i_beam_poly(
    cx: float,
    y_bot: float,
    y_top: float,
    bf: float,
    tf: float,
    tw: float,
) -> list[list[float]]:
    """Return 12-vertex CCW wide-flange I-beam (``WF``) cross-section polygon."""
    hw = 0.5 * tw
    hf = 0.5 * bf
    return _pts_r([
        (cx - hf, y_bot),
        (cx + hf, y_bot),
        (cx + hf, y_bot + tf),
        (cx + hw, y_bot + tf),
        (cx + hw, y_top - tf),
        (cx + hf, y_top - tf),
        (cx + hf, y_top),
        (cx - hf, y_top),
        (cx - hf, y_top - tf),
        (cx - hw, y_top - tf),
        (cx - hw, y_bot + tf),
        (cx - hf, y_bot + tf),
    ])


def t_beam_poly(
    cx: float,
    y_bot: float,
    y_top: float,
    bf: float,
    tf: float,
    tw: float,
) -> list[list[float]]:
    """Return 8-vertex CCW steel T-section cross-section polygon (flange on top)."""
    hw = 0.5 * tw
    hf = 0.5 * bf
    return _pts_r([
        (cx - hw, y_bot),
        (cx + hw, y_bot),
        (cx + hw, y_top - tf),
        (cx + hf, y_top - tf),
        (cx + hf, y_top),
        (cx - hf, y_top),
        (cx - hf, y_top - tf),
        (cx - hw, y_top - tf),
    ])


def channel_poly(
    x0: float,
    y_bot: float,
    y_top: float,
    bf: float,
    tf: float,
    tw: float,
    *,
    open_right: bool = True,
) -> list[list[float]]:
    """Return 8-vertex CCW steel C-channel cross-section polygon."""
    if open_right:
        return _pts_r([
            (x0, y_bot),
            (x0 + bf, y_bot),
            (x0 + bf, y_bot + tf),
            (x0 + tw, y_bot + tf),
            (x0 + tw, y_top - tf),
            (x0 + bf, y_top - tf),
            (x0 + bf, y_top),
            (x0, y_top),
        ])
    return _pts_r([
        (x0 - bf, y_bot),
        (x0, y_bot),
        (x0, y_top),
        (x0 - bf, y_top),
        (x0 - bf, y_top - tf),
        (x0 - tw, y_top - tf),
        (x0 - tw, y_bot + tf),
        (x0 - bf, y_bot + tf),
    ])


def rot_rect_poly(
    cx: float,
    cy: float,
    width: float,
    height: float,
    angle_deg: float,
) -> list[list[float]]:
    """Return 4-vertex rotated rectangle polygon centered at ``(cx, cy)``."""
    hw, hh = 0.5 * width, 0.5 * height
    rad = math.radians(angle_deg)
    c_r, s_r = math.cos(rad), math.sin(rad)
    corners = [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)]
    return _pts_r([
        (cx + lx * c_r - ly * s_r, cy + lx * s_r + ly * c_r)
        for lx, ly in corners
    ])


def _clip_ray_to_box(
    p0: tuple[float, float],
    p1: tuple[float, float],
    xmin: float,
    ymin: float,
    xmax: float,
    ymax: float,
) -> list[list[float]] | None:
    """Liang-Barsky line clipping so rays stay cleanly within visible sheet margins."""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    t0, t1 = 0.0, 1.0
    for p, q in (
        (-dx, p0[0] - xmin),
        (dx, xmax - p0[0]),
        (-dy, p0[1] - ymin),
        (dy, ymax - p0[1]),
    ):
        if abs(p) < 1e-9:
            if q < 0:
                return None
        else:
            r = q / p
            if p < 0:
                if r > t1:
                    return None
                t0 = max(t0, r)
            else:
                if r < t0:
                    return None
                t1 = min(t1, r)
    return _pts_r([
        (p0[0] + t0 * dx, p0[1] + t0 * dy),
        (p0[0] + t1 * dx, p0[1] + t1 * dy),
    ])


class TraceBuilder:
    """Fluent builder for validated Scriptorium semantic primitives."""

    def __init__(self, prefix: str, detail_id: str) -> None:
        self.prefix = prefix
        self.detail_id = detail_id
        self.items: list[dict[str, Any]] = []
        self._seq = 0

    def add(
        self,
        slug: str,
        kind: str,
        points_ft: list[list[float]],
        *,
        closed: bool = False,
        thickness_in: float | None = None,
        fabrica_material_id: str | None = None,
        ingetrazo_layer: str = "L-ARCH-TRACED",
        notes: str = "",
        label: str | None = None,
    ) -> None:
        self._seq += 1
        self.items.append({
            "id": f"{self.prefix}-{self._seq:03d}-{slug}",
            "detail_id": self.detail_id,
            "kind": kind,
            "points_ft": points_ft,
            "closed": closed,
            "thickness_in": thickness_in,
            "material_id": None,
            "fabrica_material_id": fabrica_material_id,
            "ingetrazo_layer": ingetrazo_layer,
            "notes": notes,
            "label": label,
        })

    def wall_poly(
        self,
        slug: str,
        pts: list[list[float]],
        notes: str = "",
        mat: str = MAT_CONC,
        kind: str = "structural_wall",
        thick_in: float = 12.0,
    ) -> None:
        self.add(
            slug,
            kind,
            pts,
            closed=True,
            thickness_in=thick_in,
            fabrica_material_id=mat,
            ingetrazo_layer="L-WALL-CONC" if mat == MAT_CONC else "L-WALL-BRICK",
            notes=notes,
        )

    def part_seg(
        self,
        slug: str,
        p0: tuple[float, float],
        p1: tuple[float, float],
        thick_ft: float = 0.5,
        notes: str = "",
        mat: str = MAT_GYPSUM,
    ) -> None:
        self.add(
            slug,
            "interior_partition",
            thick_wall_poly(p0, p1, thick_ft),
            closed=True,
            thickness_in=round(thick_ft * 12, 1),
            fabrica_material_id=mat,
            ingetrazo_layer="L-WALL-INT",
            notes=notes,
        )


def fit_wp_calibration(
    pairs: list[tuple[tuple[float, float], tuple[float, float]]],
    *,
    anisotropic: bool = True,
) -> dict[str, Any]:
    """Fit 2D scan calibration from ``(world_ft, pixel_xy)`` landmark pairs.

    Matches the Scriptorium coordinate model:
    ``px_x = ox + px_per_ft_x * (u*cos(r) - v*sin(r))``
    ``px_y = oy - px_per_ft_y * (u*sin(r) + v*cos(r))``
    """
    if len(pairs) < 2:
        raise ValueError("fit_wp_calibration requires at least 2 (world_ft, pixel_xy) pairs")
    n = float(len(pairs))
    uc = sum(w[0] for w, _ in pairs) / n
    vc = sum(w[1] for w, _ in pairs) / n
    pxc = sum(p[0] for _, p in pairs) / n
    pyc = sum(p[1] for _, p in pairs) / n

    du_list = [w[0] - uc for w, _ in pairs]
    dv_list = [w[1] - vc for w, _ in pairs]
    dpx_list = [p[0] - pxc for _, p in pairs]
    dpy_list = [p[1] - pyc for _, p in pairs]

    sx = 1.0
    sy = 1.0
    r = 0.0
    ox = pxc
    oy = pyc

    n_iters = 6 if anisotropic else 1
    for _ in range(n_iters):
        num_cos = sum((dpx / sx) * du - (dpy / sy) * dv for dpx, dpy, du, dv in zip(dpx_list, dpy_list, du_list, dv_list))
        num_sin = sum(-(dpx / sx) * dv - (dpy / sy) * du for dpx, dpy, du, dv in zip(dpx_list, dpy_list, du_list, dv_list))
        r = math.atan2(num_sin, num_cos)
        cr, sr = math.cos(r), math.sin(r)
        xr = [w[0] * cr - w[1] * sr for w, _ in pairs]
        yr = [w[0] * sr + w[1] * cr for w, _ in pairs]
        xrc = sum(xr) / n
        yrc = sum(yr) / n
        sxx = sum((x - xrc) ** 2 for x in xr)
        syy = sum((y - yrc) ** 2 for y in yr)
        s_uni = (
            sum(dpx * (x - xrc) - dpy * (y - yrc) for dpx, dpy, x, y in zip(dpx_list, dpy_list, xr, yr))
            / max(sxx + syy, 1e-12)
        )
        if anisotropic and sxx > 1e-6 and syy > 1e-6:
            sx = sum(dpx * (x - xrc) for dpx, x in zip(dpx_list, xr)) / sxx
            sy = -sum(dpy * (y - yrc) for dpy, y in zip(dpy_list, yr)) / syy
        else:
            sx = sy = s_uni
        ox = pxc - sx * xrc
        oy = pyc + sy * yrc

    cr, sr = math.cos(r), math.sin(r)
    sq_err = 0.0
    for (u, v), (px, py) in pairs:
        pred_x = ox + sx * (u * cr - v * sr)
        pred_y = oy - sy * (u * sr + v * cr)
        sq_err += (pred_x - px) ** 2 + (pred_y - py) ** 2
    rms_px = math.sqrt(sq_err / n)
    return {
        "origin_px": [round(ox, 2), round(oy, 2)],
        "px_per_ft_x": round(sx, 4),
        "px_per_ft_y": round(sy, 4),
        "rot_deg": round(math.degrees(r), 4),
        "rms_px": round(rms_px, 6),
    }
