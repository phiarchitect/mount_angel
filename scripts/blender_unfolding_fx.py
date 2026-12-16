#!/usr/bin/env python3
"""Blender 5.2 Cycles Tectonic Unfolding & Aalto Regulating Geometry FX Engine.

Ports the WebGL2 unfolding effects from `docs/library-3d.js` into physically shaded Cycles 5.2:
  1. `8_PreConstruction_Hill` (`bareHill`): pristine untouched Mount Angel hillside toggled cleanly.
  2. Structural Concrete vs Cladding Split (`concrete_verts` prefix per building layer):
     - `structureOnly` hides cladding/interiors/furniture & dims interior artificial lights to zero.
     - `buildClipZ` slices concrete structure cleanly at world `Z > buildClipZ` via a transparent
       shader node group with a subtle warm amber/terracotta tectonic slice rim.
     - `cladMode == "y"` (`cladD`, `cladFlip`) sweeps brick, birch, glass & roof along Y cleanly
       (peeling away from inside the Reading Room at Scene 2 start, and sweeping back at the end).
  3. Aalto Constructive Regulating Geometry (`regActive`, `regAlpha`, `regWp`, `regSweepDeg`,
     `regArc`, `regDrape`): crossed 3D luminous ribbons for WP #3 beacon, surveyor plumb staff,
     Grid Line 6, sweeping golden sightline beam, locking Rays E/D/C/B/A, WP #2 & WP #3A hubs,
     concentric Reading Well arcs, and faceted outer fan chords draped onto the hillside.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import bpy
import numpy as np

FT_TO_M = 0.3048
WP3_M = (0.0, 0.0)
BUILDING_LAYERS = {
    "2_Level_1_Base",
    "3_Level_2_Middle",
    "4_Level_3_Reading_Room",
    "5_Structural_Frame",
    "5b_Structural_Steel_Frame",
    "5c_Concrete_Formwork",
    "6_Envelope_And_South_Wing",
    "7_Roof_And_Daylight_Scoop",
}


def _smoothstep(a: float, b: float, x: float) -> float:
    t = max(0.0, min(1.0, (x - a) / max(1e-6, b - a)))
    return t * t * (3.0 - 2.0 * t)


def natural_hillside_z_m(x_ft: float, y_ft: float) -> float:
    """Exact match to `naturalHillsideZ_m` in `docs/library-3d.js` / `site_terrain.py`."""
    if -140.0 <= x_ft <= 115.0 and -70.0 <= y_ft <= 110.0:
        if y_ft <= -42.0:
            return 0.32 - 0.002 * max(0.0, -42.0 - y_ft) - 0.0008 * max(0.0, abs(x_ft) - 70.0)
        if y_ft <= 88.0:
            t = (y_ft - (-42.0)) / (88.0 - (-42.0))
            s = t * t * (3.0 - 2.0 * t)
            z = 0.32 * (1.0 - s) + (-9.85) * s
        else:
            t2 = (y_ft - 88.0) / 54.0
            z = -9.85 - 2.35 * t2
        return z - 0.000045 * (x_ft * x_ft)

    if x_ft < -140.0:
        w = _smoothstep(-140.0, -240.0, x_ft)
        y_crest = -42.0 * (1.0 - w) + 12.0 * w
    elif x_ft > 115.0:
        w = _smoothstep(115.0, 195.0, x_ft)
        y_crest = -42.0 * (1.0 - w) + 18.0 * w
    else:
        y_crest = -42.0

    if y_ft <= y_crest:
        z = 0.30 - 0.0003 * max(0.0, y_crest - y_ft)
        if y_ft < -455.0:
            z -= 0.065 * (-455.0 - y_ft)
        if x_ft < -500.0:
            z -= 0.030 * (-500.0 - x_ft)
        elif x_ft > 510.0:
            z -= 0.030 * (x_ft - 510.0)
        return z

    dy = y_ft - y_crest
    if dy <= 130.0:
        t = dy / 130.0
        s = t * t * (3.0 - 2.0 * t)
        return 0.30 * (1.0 - s) + (-9.85) * s
    return -9.85 - 2.35 * ((dy - 130.0) / 54.0)


def motion_uses_unfolding(cfg: dict) -> bool:
    """Return True if a motion.json drives bareHill / structure / buildClipZ / clad / reg."""
    keys = {"bareHill", "structureOnly", "structureMode", "preserveSite", "buildClipZ", "cladMode", "cladDeg", "regActive"}
    if any(k in cfg for k in keys):
        return True
    for kf in cfg.get("keyframes", []):
        if any(k in kf for k in keys):
            return True
    return False


def _clamp01(v: float) -> float:
    return max(0.0, min(1.0, v))


def _eval_build_threshold(x: float, y: float, z: float, z_start: float, z_end: float, mode: float, pw: float) -> float:
    """Exact port of WebGL2 `buildThreshold(p, bp)` for non-window/non-hill modes."""
    if mode < -0.5:
        return z_start
    if mode < 0.5:
        return z
    if mode < 1.5:
        t = _clamp01(pw)
        return z_start * (1.0 - t) + z_end * t
    if mode < 2.5:
        ang = math.atan2(y, x)
        u_fan = max(0.0, min(0.9999, (2.98 - ang) / 2.82))
        n_sec = max(1.0, abs(pw))
        bay_idx = math.floor(u_fan * n_sec)
        bay_local = (u_fan * n_sec) - bay_idx
        if pw > 0.0:
            r_norm = _clamp01((math.hypot(x, y) - 3.5) / 25.0)
            t_slab = (bay_idx + 0.18 * bay_local + 0.82 * r_norm) / n_sec
        else:
            t_slab = (bay_idx + bay_local) / n_sec
        t_c = _clamp01(t_slab)
        return z_start * (1.0 - t_c) + z_end * t_c
    u_x = max(0.0, min(0.9999, (x + 30.0) / 52.0))
    n_sec_r = max(1.0, abs(pw))
    bay_idx_r = math.floor(u_x * n_sec_r)
    bay_local_r = (u_x * n_sec_r) - bay_idx_r
    y_norm = _clamp01((y + 19.0) / 20.0)
    t_slab_r = (bay_idx_r + 0.18 * bay_local_r + 0.82 * y_norm) / n_sec_r
    t_cr = _clamp01(t_slab_r)
    return z_start * (1.0 - t_cr) + z_end * t_cr


def _compute_build_window_vectors(
    layer_name: str,
    pos_flat: list[float],
    concrete_verts: int,
    steel_verts: int,
    col_flat: list[float] | None = None,
) -> np.ndarray:
    """Port `computeStructuralBuildParams` to per-vertex `(t_appear, t_remove, mode_flag)` vectors."""
    tot_verts = len(pos_flat) // 3
    out = np.empty((tot_verts, 3), dtype=np.float32)
    out[:, 0] = pos_flat[2::3] if tot_verts else 0.0
    out[:, 1] = 9999.0
    out[:, 2] = 1.0

    is_all_verts = layer_name in ("5c_Concrete_Formwork", "8_PreConstruction_Hill")
    struct_verts = tot_verts if is_all_verts else min(tot_verts, concrete_verts + steel_verts)
    n_tris = struct_verts // 3
    if n_tris <= 0 or (layer_name not in BUILDING_LAYERS and layer_name != "8_PreConstruction_Hill"):
        return out

    # Union-Find connected solids by quantized 1 mm vertex position
    parent = list(range(n_tris))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: int, b: int) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    first_tri: dict[tuple[int, int, int], int] = {}
    for ti in range(n_tris):
        base_v = ti * 3
        for k in range(3):
            p3 = (base_v + k) * 3
            key = (
                round(pos_flat[p3] * 1000.0),
                round(pos_flat[p3 + 1] * 1000.0),
                round(pos_flat[p3 + 2] * 1000.0),
            )
            prev = first_tri.get(key)
            if prev is not None:
                union(ti, prev)
            else:
                first_tri[key] = ti

    comps: dict[int, list[int]] = {}
    for ti in range(n_tris):
        comps.setdefault(find(ti), []).append(ti)

    for tis in comps.values():
        nv = len(tis) * 3
        min_x = min_y = min_z = math.inf
        max_x = max_y = max_z = -math.inf
        sum_x = sum_y = sum_z = 0.0

        for ti in tis:
            for k in range(3):
                p3 = (ti * 3 + k) * 3
                x, y, z = pos_flat[p3], pos_flat[p3 + 1], pos_flat[p3 + 2]
                min_x = min(min_x, x)
                max_x = max(max_x, x)
                min_y = min(min_y, y)
                max_y = max(max_y, y)
                min_z = min(min_z, z)
                max_z = max(max_z, z)
                sum_x += x
                sum_y += y
                sum_z += z

        cx, cy, cz = sum_x / nv, sum_y / nv, sum_z / nv
        dz = max_z - min_z

        axx = axy = ayy = axz = ayz = azz = 0.0
        for ti in tis:
            for k in range(3):
                p3 = (ti * 3 + k) * 3
                dx, dy, dzp = pos_flat[p3] - cx, pos_flat[p3 + 1] - cy, pos_flat[p3 + 2] - cz
                axx += dx * dx
                axy += dx * dy
                ayy += dy * dy
                axz += dx * dzp
                ayz += dy * dzp
                azz += dzp * dzp

        trace2 = axx + ayy
        disc2 = math.hypot(axx - ayy, 2.0 * axy)
        lam2 = 0.5 * (trace2 + disc2)
        v1x, v1y = lam2 - ayy, axy
        v2x, v2y = axy, lam2 - axx
        ux, uy = 1.0, 0.0
        l1 = math.hypot(v1x, v1y)
        l2 = math.hypot(v2x, v2y)
        if l1 >= l2 and l1 > 1e-9:
            ux, uy = v1x / l1, v1y / l1
        elif l2 > 1e-9:
            ux, uy = v2x / l2, v2y / l2

        vx, vy, vz = ux, uy, (1.0 if azz > (axx + ayy) else 0.05)
        vn0 = math.hypot(vx, vy, vz) or 1.0
        vx /= vn0
        vy /= vn0
        vz /= vn0
        for _ in range(8):
            nx = axx * vx + axy * vy + axz * vz
            ny = axy * vx + ayy * vy + ayz * vz
            nz = axz * vx + ayz * vy + azz * vz
            nl = math.hypot(nx, ny, nz)
            if nl > 1e-9:
                vx, vy, vz = nx / nl, ny / nl, nz / nl

        r = math.hypot(cx, cy)
        rx = cx / r if r > 1e-4 else 1.0
        ry = cy / r if r > 1e-4 else 0.0
        rdot = ux * rx + uy * ry
        if abs(rdot) >= 0.766:
            if rdot < 0.0:
                ux, uy = -ux, -uy
            if vx * rx + vy * ry < 0.0:
                vx, vy, vz = -vx, -vy, -vz
        else:
            if ux < 0.0 if abs(ux) >= 0.18 else uy < 0.0:
                ux, uy = -ux, -uy
            if vx < 0.0 if abs(vx) >= 0.18 else (vy < 0.0 if abs(vy) >= 0.18 else vz < 0.0):
                vx, vy, vz = -vx, -vy, -vz

        p_min = w_min = p3_min = math.inf
        p_max = w_max = p3_max = -math.inf
        for ti in tis:
            for k in range(3):
                p3 = (ti * 3 + k) * 3
                x, y, z = pos_flat[p3], pos_flat[p3 + 1], pos_flat[p3 + 2]
                dx, dy = x - cx, y - cy
                pr = dx * ux + dy * uy
                pw = -dx * uy + dy * ux
                pr3 = x * vx + y * vy + z * vz
                p_min = min(p_min, pr)
                p_max = max(p_max, pr)
                w_min = min(w_min, pw)
                w_max = max(w_max, pw)
                p3_min = min(p3_min, pr3)
                p3_max = max(p3_max, pr3)

        length = p_max - p_min
        width = w_max - w_min
        span2 = max(1e-4, length)
        span3 = max(1e-4, p3_max - p3_min)

        mode = 0.0
        z_start = 0.0
        z_end = 0.0
        fixed_w = 1.0
        proj_kind = "std"

        if layer_name == "8_PreConstruction_Hill":
            mode = 5.0
            z_start = -14.20
            z_end = -12.40
        elif layer_name == "5c_Concrete_Formwork":
            mode = 4.0
            fixed_w = 0.0
            r0 = col_flat[(tis[0] * 3) * 4] if col_flat else 0.7
            is_l2 = cz < -3.6
            u_fan = _clamp01((2.98 - math.atan2(cy, cx)) / 2.82)
            u_rad = _clamp01((math.hypot(cx, cy) - 9.0) / 18.0)
            u_order = _clamp01(0.84 * u_fan + 0.16 * u_rad)
            u_rev = 1.0 - u_order
            if r0 < 0.45:
                is_beam_cage = (min_z < -4.65) if is_l2 else (min_z < -0.35)
                if is_l2:
                    z_start = (-4.60 + u_order * 0.07) if is_beam_cage else (-4.54 + u_order * 0.07)
                    z_end = -3.33
                else:
                    z_start = (-1.08 + u_order * 0.06) if is_beam_cage else (-1.02 + u_order * 0.06)
                    z_end = 0.27
            elif r0 < 0.61:
                if is_l2:
                    z_start, z_end = -4.98 + u_order * 0.10, -2.92 + u_rev * 0.09
                else:
                    z_start, z_end = -1.44 + u_order * 0.09, 0.72 + u_rev * 0.09
            elif r0 < 0.70:
                if is_l2:
                    z_start, z_end = -4.91 + u_order * 0.11, -3.02 + u_rev * 0.10
                else:
                    z_start, z_end = -1.37 + u_order * 0.10, 0.60 + u_rev * 0.12
            elif r0 < 0.79:
                if is_l2:
                    z_start, z_end = -4.81 + u_order * 0.11, -3.26 + u_rev * 0.12
                else:
                    z_start, z_end = -1.27 + u_order * 0.10, 0.34 + u_rev * 0.13
            else:
                if is_l2:
                    z_start, z_end = -4.70 + u_order * 0.10, -3.14 + u_rev * 0.12
                else:
                    z_start, z_end = -1.17 + u_order * 0.09, 0.47 + u_rev * 0.13
        elif layer_name == "2_Level_1_Base":
            if dz > 2.0 and length < 2.0:
                mode, z_start, z_end, proj_kind = 1.0, -12.30, -10.20, "vert"
            elif dz <= 0.85 and length >= 2.0 and length > width * 2.5:
                mode, z_start, z_end, proj_kind = 1.0, -10.20, -9.50, "line2"
            elif dz > 2.0 and length >= 5.0:
                mode, z_start, z_end, proj_kind = 1.0, -9.50, -8.60, "vert"
            elif dz <= 0.65 and width >= 1.8 and length >= 3.5:
                mode, z_start, z_end, fixed_w, proj_kind = 2.0, -8.60, -7.50, 5.0, "slab"
        elif layer_name == "5_Structural_Frame":
            if max_z < -4.2:
                mode, z_start, z_end, proj_kind = 1.0, -7.44, -6.10, "vert"
            elif min_z >= -4.8 and max_z <= 0.15 and cy > 0.5:
                mode, z_start, z_end, proj_kind = 1.0, -2.80, -1.90, "vert"
            elif min_z < -4.55 and max_z > 0.0:
                mode, z_start = -1.0, -7.44
        elif layer_name == "6_Envelope_And_South_Wing":
            if max_z < -5.0 and cy > 14.0 and -18.0 < cx < 12.0:
                mode, z_start, z_end, proj_kind = 1.0, -5.60, -5.00, "vert"
            elif dz <= 0.6 and length > 4.0 and min_z < -4.6 and max_z < -4.4:
                mode, z_start, z_end, proj_kind = 1.0, -4.45, -3.35, "line2"
            elif max_z < -4.0 and not (dz < 0.15 and width >= 1.8 and length >= 3.5):
                mode, z_start, z_end, proj_kind = 1.0, -9.40, -8.50, "vert"
            elif dz < 0.15 and width >= 1.8 and length >= 3.5:
                mode, z_start, z_end, fixed_w, proj_kind = 2.0, -4.45, -3.35, 5.0, "slab"
            elif min_z >= -4.6 and max_z <= 0.25 and cy < 26.0:
                mode, z_start, z_end, proj_kind = 1.0, -2.80, -1.75, "vert"
        elif layer_name == "3_Level_2_Middle":
            if max_z < -4.0 and (dz <= 0.85 and (width >= 1.8 or length >= 2.0)):
                mode, z_start, z_end, fixed_w, proj_kind = 2.0, -4.45, -3.35, 5.0, "slab"
            elif -2.2 < min_z and max_z < -1.4 and dz <= 0.65 and width >= 1.8:
                mode, z_start, z_end, fixed_w, proj_kind = 2.0, -1.95, -1.45, -4.0, "slab"
            elif min_z > -1.0 and (dz <= 0.85 and (width >= 1.8 or length >= 2.0)):
                mode, z_start, z_end, fixed_w, proj_kind = 2.0, -0.95, 0.25, 5.0, "slab"
        elif layer_name == "4_Level_3_Reading_Room":
            if cy > 1.0 and dz <= 0.65 and width >= 1.8 and length >= 3.5:
                mode, z_start, z_end, fixed_w, proj_kind = 2.0, -0.95, 0.25, 5.0, "slab"
            elif cy <= 1.0 and dz <= 0.65 and width >= 1.8 and length >= 3.5:
                mode, z_start, z_end, fixed_w, proj_kind = 3.0, -0.35, 0.25, 4.0, "slab"
        elif layer_name == "5b_Structural_Steel_Frame":
            mode, proj_kind = 1.0, "const"
            r3a = math.hypot(cx - 0.49145, cy - 1.03195)
            u_fan = _clamp01((2.98 - math.atan2(cy, cx)) / 2.82)
            if cy < -15.0 and max_z < 3.6:
                u_can = _clamp01((cx + 6.0) / 8.0)
                z_start = (5.95 + u_can * 0.18) if dz > 1.0 else (6.16 + u_can * 0.18)
            elif cy > 5.0 and r > 16.0 and 3.40 <= min_z and max_z <= 4.10 and dz > 0.25 and length < 4.0:
                z_start = 3.58 + u_fan * 0.40
            elif cy > 2.0 and min_z >= 3.90 and max_z <= 4.70 and dz > 0.45:
                z_start = 4.03 + u_fan * 0.48
            elif cy > 2.0 and 6.8 <= r3a <= 9.0 and min_z >= 4.15 and max_z <= 4.65 and dz >= 0.24:
                ang_r = math.atan2(cy - 1.03195, cx - 0.49145)
                u_ang_r = _clamp01((2.78 - ang_r) / 2.02)
                z_start = 4.56 + u_ang_r * 0.42
            elif cy < 3.0 and dz < 0.16 and length < 2.0:
                u_x = _clamp01((cx + 28.0) / 36.0)
                z_start = 5.55 + u_x * 0.45
            elif cy > 3.0 and r > 12.0 and max_z <= 5.20 and dz <= 0.52:
                z_start = 4.56 + u_fan * 0.46
            elif cy < -5.0 and min_z >= 4.60:
                u_aud = _clamp01((cx - 6.0) / 13.0)
                z_start = 5.30 + u_aud * 0.65
            elif cy <= 3.0 and max_z < 4.60:
                u_s = _clamp01((cx + 39.0) / 56.0)
                z_start = 5.30 + u_s * 0.65
            else:
                ang_c = math.atan2(cy - 1.03195, cx - 0.49145)
                u_ang = _clamp01((2.78 - ang_c) / 2.02)
                z_start = 5.08 + u_ang * 0.68
            z_end = z_start

        for ti in tis:
            for k in range(3):
                vi = ti * 3 + k
                p3 = vi * 3
                x, y, z = pos_flat[p3], pos_flat[p3 + 1], pos_flat[p3 + 2]
                if mode == 5.0:
                    out[vi, 0] = -9999.0
                    out[vi, 1] = z_start + (z_end - z_start) * _clamp01((5.5 - z) / 18.5)
                    out[vi, 2] = 1.0
                elif mode == 4.0:
                    out[vi, 0] = z_start
                    out[vi, 1] = z_end
                    out[vi, 2] = 1.0
                elif proj_kind == "const":
                    out[vi, 0] = z_start
                    out[vi, 1] = 5000.0
                    out[vi, 2] = 1.0
                else:
                    pw = fixed_w
                    if proj_kind == "vert":
                        pw = _clamp01((z - min_z) / max(1e-4, dz))
                    elif proj_kind == "line2":
                        pw = _clamp01((((x - cx) * ux + (y - cy) * uy) - p_min) / span2)
                    elif proj_kind == "line3":
                        pw = _clamp01(((x * vx + y * vy + z * vz) - p3_min) / span3)
                    out[vi, 0] = _eval_build_threshold(x, y, z, z_start, z_end, mode, pw)
                    out[vi, 1] = 9999.0
                    out[vi, 2] = 2.0 if mode < -0.5 else 1.0

    return out


def _attach_build_window_attr(mesh: bpy.types.Mesh | None, vecs: np.ndarray) -> None:
    """Attach `MA_BuildWindow` POINT FLOAT_VECTOR attribute `(t_appear, t_remove, mode_flag)`."""
    if mesh is None or len(mesh.vertices) != len(vecs):
        return
    old = mesh.attributes.get("MA_BuildWindow")
    if old is not None:
        mesh.attributes.remove(old)
    attr = mesh.attributes.new(name="MA_BuildWindow", type="FLOAT_VECTOR", domain="POINT")
    attr.data.foreach_set("vector", vecs.astype(np.float32, copy=False).ravel())


# =============================================================================
# 1. CYCLES SHADER CLIP NODE GROUPS (`MA_StructClip`, `MA_CladSweep`, `MA_HillPeel`)
# =============================================================================


def _build_pier_lift_threshold(
    nodes: bpy.types.Nodes,
    links: bpy.types.NodeLinks,
    z_sock: bpy.types.NodeSocket,
) -> bpy.types.NodeSocket:
    """Map world Z to brisk per-story t_appear so continuous piers reach overhead beam soffits cleanly."""

    def _map_z(f_lo: float, f_hi: float, t_lo: float, t_hi: float) -> bpy.types.NodeSocket:
        mr = nodes.new("ShaderNodeMapRange")
        mr.clamp = True
        mr.inputs["From Min"].default_value = f_lo
        mr.inputs["From Max"].default_value = f_hi
        mr.inputs["To Min"].default_value = t_lo
        mr.inputs["To Max"].default_value = t_hi
        links.new(z_sock, mr.inputs["Value"])
        return mr.outputs["Result"]

    # Monotonic piecewise curve (top-down fallback selection):
    # z <= -4.45 -> [-7.44..-6.10]; <= -3.35 -> z; <= -0.95 -> [-2.80..-1.90]; <= 0.25 -> z; > 0.25 -> [0.25..3.50]
    res = _map_z(0.25, 3.85, 0.25, 3.50)
    for hi_z, seg_out in (
        (0.25, z_sock),
        (-0.95, _map_z(-3.35, -0.95, -2.80, -1.90)),
        (-3.35, z_sock),
        (-4.45, _map_z(-7.45, -4.45, -7.44, -6.10)),
    ):
        lt = nodes.new("ShaderNodeMath")
        lt.operation = "LESS_THAN"
        links.new(z_sock, lt.inputs[0])
        lt.inputs[1].default_value = hi_z
        mx = nodes.new("ShaderNodeMix")
        mx.data_type = "FLOAT"
        links.new(lt.outputs[0], mx.inputs["Factor"])
        links.new(res, mx.inputs["A"])
        links.new(seg_out, mx.inputs["B"])
        res = mx.outputs["Result"]
    return res


def _get_or_create_clip_group(
    name: str,
    *,
    include_clad_plane: bool = False,
    use_build_window: bool = False,
    is_hill_peel: bool = False,
) -> tuple[bpy.types.NodeTree, dict]:
    """Create shared Cycles ShaderNodeTree for directional structural build, radial clad sweep, or hill peel."""
    ng = bpy.data.node_groups.get(name)
    if ng is not None:
        bpy.data.node_groups.remove(ng)

    ng = bpy.data.node_groups.new(name, "ShaderNodeTree")
    ng.interface.new_socket(name="Shader", in_out="INPUT", socket_type="NodeSocketShader")
    ng.interface.new_socket(name="Shader", in_out="OUTPUT", socket_type="NodeSocketShader")

    nodes = ng.nodes
    links = ng.links
    n_in = nodes.new("NodeGroupInput")
    n_out = nodes.new("NodeGroupOutput")
    n_geom = nodes.new("ShaderNodeNewGeometry")
    n_sep = nodes.new("ShaderNodeSeparateXYZ")
    links.new(n_geom.outputs["Position"], n_sep.inputs["Vector"])

    val_clip_z = nodes.new("ShaderNodeValue")
    val_clip_z.name = "CLIP_Z"
    val_clip_z.outputs[0].default_value = 1000.0

    val_rim_on = nodes.new("ShaderNodeValue")
    val_rim_on.name = "RIM_ON"
    val_rim_on.outputs[0].default_value = 0.0

    n_gt_z = nodes.new("ShaderNodeMath")
    n_gt_z.operation = "GREATER_THAN"
    links.new(n_sep.outputs["Z"], n_gt_z.inputs[0])
    links.new(val_clip_z.outputs[0], n_gt_z.inputs[1])

    controls: dict[str, bpy.types.Node] = {"clip_z": val_clip_z, "rim_on": val_rim_on}

    if use_build_window:
        n_bw = nodes.new("ShaderNodeAttribute")
        n_bw.attribute_name = "MA_BuildWindow"
        n_bw_sep = nodes.new("ShaderNodeSeparateXYZ")
        links.new(n_bw.outputs["Vector"], n_bw_sep.inputs["Vector"])

        # t_appear = MAXIMUM(bw.X, pier_thresh(Pos.Z)) when bw.Z > 1.5 (continuous pier mode == -1) else bw.X
        n_is_hcol = nodes.new("ShaderNodeMath")
        n_is_hcol.operation = "GREATER_THAN"
        links.new(n_bw_sep.outputs["Z"], n_is_hcol.inputs[0])
        n_is_hcol.inputs[1].default_value = 1.5

        pier_thresh = _build_pier_lift_threshold(nodes, links, n_sep.outputs["Z"])
        n_max_xz = nodes.new("ShaderNodeMath")
        n_max_xz.operation = "MAXIMUM"
        links.new(n_bw_sep.outputs["X"], n_max_xz.inputs[0])
        links.new(pier_thresh, n_max_xz.inputs[1])

        n_t_app = nodes.new("ShaderNodeMix")
        n_t_app.data_type = "FLOAT"
        links.new(n_is_hcol.outputs[0], n_t_app.inputs["Factor"])
        links.new(n_bw_sep.outputs["X"], n_t_app.inputs["A"])
        links.new(n_max_xz.outputs[0], n_t_app.inputs["B"])

        # Clip when CLIP_Z < t_appear OR CLIP_Z > t_remove
        n_lt_app = nodes.new("ShaderNodeMath")
        n_lt_app.operation = "LESS_THAN"
        links.new(val_clip_z.outputs[0], n_lt_app.inputs[0])
        links.new(n_t_app.outputs["Result"], n_lt_app.inputs[1])

        n_gt_rem = nodes.new("ShaderNodeMath")
        n_gt_rem.operation = "GREATER_THAN"
        links.new(val_clip_z.outputs[0], n_gt_rem.inputs[0])
        links.new(n_bw_sep.outputs["Y"], n_gt_rem.inputs[1])

        n_win_clip = nodes.new("ShaderNodeMath")
        n_win_clip.operation = "MAXIMUM"
        links.new(n_lt_app.outputs[0], n_win_clip.inputs[0])
        links.new(n_gt_rem.outputs[0], n_win_clip.inputs[1])

        # Fall back to Pos.Z > CLIP_Z if attribute absent (bw.Z <= 0.5)
        n_has_attr = nodes.new("ShaderNodeMath")
        n_has_attr.operation = "GREATER_THAN"
        links.new(n_bw_sep.outputs["Z"], n_has_attr.inputs[0])
        n_has_attr.inputs[1].default_value = 0.5

        n_mix_clip_mode = nodes.new("ShaderNodeMix")
        n_mix_clip_mode.data_type = "FLOAT"
        links.new(n_has_attr.outputs[0], n_mix_clip_mode.inputs["Factor"])
        links.new(n_gt_z.outputs[0], n_mix_clip_mode.inputs["A"])
        links.new(n_win_clip.outputs[0], n_mix_clip_mode.inputs["B"])

        clip_mask_out = n_mix_clip_mode.outputs["Result"]
        rim_target_sock = n_t_app.outputs["Result"]

        # Suppress construction rim glow on whole-drop steel (t_remove == 5000) and temporary formwork/hill (t_remove <= 100)
        n_perm_only = nodes.new("ShaderNodeMath")
        n_perm_only.operation = "GREATER_THAN"
        links.new(n_bw_sep.outputs["Y"], n_perm_only.inputs[0])
        n_perm_only.inputs[1].default_value = 6000.0
    else:
        clip_mask_out = n_gt_z.outputs[0]
        rim_target_sock = n_sep.outputs["Z"]
        n_perm_only = None

    if is_hill_peel:
        val_peel_on = nodes.new("ShaderNodeValue")
        val_peel_on.name = "HILL_PEEL_ON"
        val_peel_on.outputs[0].default_value = 0.0
        n_peel_gate = nodes.new("ShaderNodeMath")
        n_peel_gate.operation = "MULTIPLY"
        links.new(clip_mask_out, n_peel_gate.inputs[0])
        links.new(val_peel_on.outputs[0], n_peel_gate.inputs[1])
        clip_mask_out = n_peel_gate.outputs[0]
        controls["peel_on"] = val_peel_on

    # Subtle glowing terracotta/amber rim band right at 0 < (CLIP_Z - t_appear) < 0.055 m
    n_sub_z = nodes.new("ShaderNodeMath")
    n_sub_z.operation = "SUBTRACT"
    links.new(val_clip_z.outputs[0], n_sub_z.inputs[0])
    links.new(rim_target_sock, n_sub_z.inputs[1])

    n_in_band_hi = nodes.new("ShaderNodeMath")
    n_in_band_hi.operation = "LESS_THAN"
    links.new(n_sub_z.outputs[0], n_in_band_hi.inputs[0])
    n_in_band_hi.inputs[1].default_value = 0.055

    n_in_band_lo = nodes.new("ShaderNodeMath")
    n_in_band_lo.operation = "GREATER_THAN"
    links.new(n_sub_z.outputs[0], n_in_band_lo.inputs[0])
    n_in_band_lo.inputs[1].default_value = 0.0

    n_band = nodes.new("ShaderNodeMath")
    n_band.operation = "MULTIPLY"
    links.new(n_in_band_hi.outputs[0], n_band.inputs[0])
    links.new(n_in_band_lo.outputs[0], n_band.inputs[1])

    n_band_fac = nodes.new("ShaderNodeMath")
    n_band_fac.operation = "MULTIPLY"
    links.new(n_band.outputs[0], n_band_fac.inputs[0])
    links.new(val_rim_on.outputs[0], n_band_fac.inputs[1])

    if n_perm_only is not None:
        n_band_perm = nodes.new("ShaderNodeMath")
        n_band_perm.operation = "MULTIPLY"
        links.new(n_band_fac.outputs[0], n_band_perm.inputs[0])
        links.new(n_perm_only.outputs[0], n_band_perm.inputs[1])
        band_fac_sock = n_band_perm.outputs[0]
    else:
        band_fac_sock = n_band_fac.outputs[0]

    n_rim_em = nodes.new("ShaderNodeEmission")
    n_rim_em.inputs["Color"].default_value = (0.95, 0.56, 0.22, 1.0)
    n_rim_em.inputs["Strength"].default_value = 2.8

    n_mix_rim = nodes.new("ShaderNodeMixShader")
    links.new(band_fac_sock, n_mix_rim.inputs["Fac"])
    links.new(n_in.outputs["Shader"], n_mix_rim.inputs[1])
    links.new(n_rim_em.outputs["Emission"], n_mix_rim.inputs[2])

    if include_clad_plane:
        val_clad_on = nodes.new("ShaderNodeValue")
        val_clad_on.name = "CLAD_ON"
        val_clad_on.outputs[0].default_value = 0.0

        val_clad_nx = nodes.new("ShaderNodeValue")
        val_clad_nx.name = "CLAD_NX"
        val_clad_nx.outputs[0].default_value = 0.0

        val_clad_ny = nodes.new("ShaderNodeValue")
        val_clad_ny.name = "CLAD_NY"
        val_clad_ny.outputs[0].default_value = 1.0

        val_clad_nz = nodes.new("ShaderNodeValue")
        val_clad_nz.name = "CLAD_NZ"
        val_clad_nz.outputs[0].default_value = 0.0

        val_clad_d_eff = nodes.new("ShaderNodeValue")
        val_clad_d_eff.name = "CLAD_D_EFF"
        val_clad_d_eff.outputs[0].default_value = 1000.0

        n_comb_c = nodes.new("ShaderNodeCombineXYZ")
        links.new(val_clad_nx.outputs[0], n_comb_c.inputs["X"])
        links.new(val_clad_ny.outputs[0], n_comb_c.inputs["Y"])
        links.new(val_clad_nz.outputs[0], n_comb_c.inputs["Z"])

        n_dot_c = nodes.new("ShaderNodeVectorMath")
        n_dot_c.operation = "DOT_PRODUCT"
        links.new(n_geom.outputs["Position"], n_dot_c.inputs[0])
        links.new(n_comb_c.outputs["Vector"], n_dot_c.inputs[1])

        n_gt_c = nodes.new("ShaderNodeMath")
        n_gt_c.operation = "GREATER_THAN"
        links.new(n_dot_c.outputs["Value"], n_gt_c.inputs[0])
        links.new(val_clad_d_eff.outputs[0], n_gt_c.inputs[1])

        n_clad_mask = nodes.new("ShaderNodeMath")
        n_clad_mask.operation = "MULTIPLY"
        links.new(n_gt_c.outputs[0], n_clad_mask.inputs[0])
        links.new(val_clad_on.outputs[0], n_clad_mask.inputs[1])

        n_or = nodes.new("ShaderNodeMath")
        n_or.operation = "MAXIMUM"
        links.new(clip_mask_out, n_or.inputs[0])
        links.new(n_clad_mask.outputs[0], n_or.inputs[1])
        clip_mask_out = n_or.outputs[0]

        controls["clad_on"] = val_clad_on
        controls["clad_nx"] = val_clad_nx
        controls["clad_ny"] = val_clad_ny
        controls["clad_nz"] = val_clad_nz
        controls["clad_d_eff"] = val_clad_d_eff

    n_trans = nodes.new("ShaderNodeBsdfTransparent")
    n_mix_clip = nodes.new("ShaderNodeMixShader")
    links.new(clip_mask_out, n_mix_clip.inputs["Fac"])
    links.new(n_mix_rim.outputs["Shader"], n_mix_clip.inputs[1])
    links.new(n_trans.outputs["BSDF"], n_mix_clip.inputs[2])
    links.new(n_mix_clip.outputs["Shader"], n_out.inputs["Shader"])

    return ng, controls


def _wrap_object_materials_with_group(
    obj: bpy.types.Object,
    ng: bpy.types.NodeTree,
    tag: str,
    cloned_cache: dict[tuple[str, str], bpy.types.Material],
) -> None:
    """Clone materials on `obj` and insert `ng` before Material Output so site/trees stay untouched."""
    if obj.type != "MESH" or not obj.data.materials:
        return
    for slot_idx in range(len(obj.data.materials)):
        mat = obj.data.materials[slot_idx]
        if mat is None or not mat.use_nodes:
            continue
        key = (mat.name, tag)
        if key not in cloned_cache:
            cmat = mat.copy()
            cmat.name = f"{mat.name}__{tag}"
            nt = cmat.node_tree
            out_node = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
            if out_node is not None and out_node.inputs["Surface"].is_linked:
                src_sock = out_node.inputs["Surface"].links[0].from_socket
                grp_node = nt.nodes.new("ShaderNodeGroup")
                grp_node.node_tree = ng
                nt.links.new(src_sock, grp_node.inputs["Shader"])
                nt.links.new(grp_node.outputs["Shader"], out_node.inputs["Surface"])
            cloned_cache[key] = cmat
        obj.data.materials[slot_idx] = cloned_cache[key]


# =============================================================================
# 2. SCENE PREPARATION FOR UNFOLDING (`bareHill` + Concrete/Cladding Split)
# =============================================================================


def _build_lidar_preconstruction_cap(
    mab_mod,
    bare_col: bpy.types.Collection,
) -> bpy.types.Object | None:
    """Build a seamless 1 m LiDAR cap covering only the excavated `in_l2_pit` quads."""
    butte_obj = bpy.data.objects.get("MountAngel_Butte_LiDAR")
    npz_path = Path(getattr(mab_mod, "BROAD_SITE_SCENE_DIR", "")) / "terrain_butte.npz"
    if butte_obj is None or not npz_path.is_file() or not butte_obj.data.materials:
        return None
    data = np.load(npz_path)
    if "z_orig" not in data or "in_l2_pit" not in data:
        return None

    in_pit = np.asarray(data["in_l2_pit"], dtype=np.uint8)
    quads = np.asarray(data["quads"], dtype=np.int32)
    pit_mask = np.any(in_pit[quads] > 0, axis=1)
    if not np.any(pit_mask):
        return None

    pit_quads = quads[pit_mask]
    uniq_v, inv = np.unique(pit_quads, return_inverse=True)
    sub_quads = inv.reshape(-1, 4).astype(np.int32)
    verts = np.asarray(data["verts"], dtype=np.float32)[uniq_v].copy()
    z_orig = np.asarray(data["z_orig"], dtype=np.float32)[uniq_v]
    sub_in_pit = in_pit[uniq_v] > 0
    verts[:, 2] = np.where(sub_in_pit, z_orig + 0.055, z_orig + 0.005)

    n_verts = len(verts)
    n_quads = len(sub_quads)
    loop_verts = sub_quads.ravel()

    me = bpy.data.meshes.new("8_PreConstruction_Hill_Opaque")
    me.vertices.add(n_verts)
    me.vertices.foreach_set("co", verts.ravel())
    me.loops.add(len(loop_verts))
    me.loops.foreach_set("vertex_index", loop_verts)
    me.polygons.add(n_quads)
    me.polygons.foreach_set("loop_start", np.arange(0, len(loop_verts), 4, dtype=np.int32))
    me.polygons.foreach_set("loop_total", np.full(n_quads, 4, dtype=np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(n_quads, dtype=bool))
    me.update(calc_edges=True)

    from scripts.materials_pbr import build_preconstruction_meadow_material

    me.materials.append(build_preconstruction_meadow_material())
    t_app = np.full(n_verts, -9999.0, dtype=np.float32)
    t_rem = (-14.20 + 1.80 * np.clip((5.5 - verts[:, 2]) / 18.5, 0.0, 1.0)).astype(np.float32)
    mode_f = np.ones(n_verts, dtype=np.float32)
    _attach_build_window_attr(me, np.stack([t_app, t_rem, mode_f], axis=1))

    bobj = bpy.data.objects.new("8_PreConstruction_Hill_Opaque", me)
    bobj.shadow_terminator_geometry_offset = 0.08
    bobj.shadow_terminator_shading_offset = 0.05
    bobj.hide_render = True
    bobj.hide_viewport = True
    bare_col.objects.link(bobj)
    return bobj


def setup_unfolding_scene(
    scene: bpy.types.Scene,
    mab_mod,
    light_cols: dict,
) -> dict:
    """
    Prepare an already-imported Mount Angel Cycles scene for Scene 2 unfolding:
      1. Imports `8_PreConstruction_Hill.json` into a toggleable collection.
      2. Splits building layers `2..7` into `STRUCTURE` (`concrete_verts` prefix) vs `CLADDING`
         (finishes, glass, furniture, stacks) so `structureOnly`, `buildClipZ`, and `cladMode`
         match `docs/library-3d.js` 1:1.
      3. Wraps structure & cladding materials with shared Cycles clip node groups (leaving site,
         bare hill, and all 52 Approach D campus trees completely untouched!).
      4. Captures baseline interior light energies so interior lights fade cleanly to zero
         when the building dissolves to bare hill or concrete skeleton.
      5. Creates the dynamic `Regulating_Sweep` holographic geometry object & emissive materials.
    """
    manifest = json.loads(mab_mod.MANIFEST_PATH.read_text(encoding="utf-8"))
    scene_dir: Path = mab_mod.SCENE_DIR

    # 1. Load `8_PreConstruction_Hill` (use seamless 1 m LiDAR pit cap in broad_lidar mode)
    bare_objs: list[bpy.types.Object] = []
    bare_col = bpy.data.collections.new("8_PreConstruction_Hill")
    scene.collection.children.link(bare_col)
    lidar_cap = _build_lidar_preconstruction_cap(mab_mod, bare_col)
    if lidar_cap is not None:
        bare_objs.append(lidar_cap)
    else:
        for lmeta in manifest.get("layers", []):
            if lmeta["name"] == "8_PreConstruction_Hill":
                ldata = json.loads((scene_dir / lmeta["file"]).read_text(encoding="utf-8"))
                if ldata.get("opaque_pos"):
                    bmesh_data = mab_mod.build_tri_soup_mesh(
                        name="8_PreConstruction_Hill_Opaque",
                        pos_flat=ldata["opaque_pos"],
                        nrm_flat=ldata["opaque_nrm"],
                        col_flat=ldata["opaque_col"],
                        alpha_mode_default="opaque",
                        layer_hint="8_PreConstruction_Hill",
                    )
                    if bmesh_data is not None:
                        bw_hill = _compute_build_window_vectors(
                            "8_PreConstruction_Hill",
                            ldata["opaque_pos"],
                            0,
                            0,
                            ldata.get("opaque_col"),
                        )
                        _attach_build_window_attr(bmesh_data, bw_hill)
                        bobj = bpy.data.objects.new("8_PreConstruction_Hill_Opaque", bmesh_data)
                        bobj.hide_render = True
                        bobj.hide_viewport = True
                        bare_col.objects.link(bobj)
                        bare_objs.append(bobj)

    # 1b. Split `1_Abbey_Hillside_Site` on `poche_verts` so Library excavation walls & site stairs
    #     hide cleanly during `bareHill` (matching WebGL2 `siteVertCount`) while keeping campus buildings!
    site_excav_objs: list[bpy.types.Object] = []
    site_col = bpy.data.collections.get("1_Abbey_Hillside_Site")
    site_meta = next((m for m in manifest.get("layers", []) if m["name"] == "1_Abbey_Hillside_Site"), None)
    if site_col is not None and site_meta is not None:
        sdata = json.loads((scene_dir / site_meta["file"]).read_text(encoding="utf-8"))
        p_verts = int(sdata.get("poche_verts", 0))
        sp_pos = sdata.get("opaque_pos", [])
        sp_nrm = sdata.get("opaque_nrm", [])
        sp_col = sdata.get("opaque_col", [])
        s_total = len(sp_pos) // 3
        old_site = bpy.data.objects.get("1_Abbey_Hillside_Site_Opaque")
        if old_site is not None and 0 < p_verts < s_total:
            bpy.data.objects.remove(old_site, do_unlink=True)
            pre_mesh = mab_mod.build_tri_soup_mesh(
                name="1_Abbey_Hillside_Site_PreBuild",
                pos_flat=sp_pos[: p_verts * 3],
                nrm_flat=sp_nrm[: p_verts * 3],
                col_flat=sp_col[: p_verts * 4],
                alpha_mode_default="opaque",
                layer_hint="1_Abbey_Hillside_Site",
            )
            if pre_mesh is not None:
                pre_obj = bpy.data.objects.new("1_Abbey_Hillside_Site_PreBuild", pre_mesh)
                pre_obj.shadow_terminator_geometry_offset = 0.08
                pre_obj.shadow_terminator_shading_offset = 0.05
                site_col.objects.link(pre_obj)

            exc_mesh = mab_mod.build_tri_soup_mesh(
                name="1_Abbey_Hillside_Site_Excavation",
                pos_flat=sp_pos[p_verts * 3 :],
                nrm_flat=sp_nrm[p_verts * 3 :],
                col_flat=sp_col[p_verts * 4 :],
                alpha_mode_default="opaque",
                layer_hint="1_Abbey_Hillside_Site",
            )
            if exc_mesh is not None:
                exc_obj = bpy.data.objects.new("1_Abbey_Hillside_Site_Excavation", exc_mesh)
                exc_obj.shadow_terminator_geometry_offset = 0.08
                exc_obj.shadow_terminator_shading_offset = 0.05
                site_col.objects.link(exc_obj)
                site_excav_objs.append(exc_obj)

    # Phase 2 Broad-Site (`broad_lidar`): `1a_Library_Sitework` holds the library excavation walls,
    # site stairs & forecourt aprons — hide cleanly during `bareHill` while keeping the 1 m LiDAR
    # Butte, 29 campus buildings, roads, and 1,039 trees visible!
    broad_sitework_col = bpy.data.collections.get("1a_Library_Sitework")
    if broad_sitework_col is not None:
        site_excav_objs.extend(broad_sitework_col.all_objects)

    # All 52 surveyed Mount Angel campus trees remain 100% real and untouched (Scene 2's East-flank
    # choreography clears every single tree crown naturally with zero collisions or occlusion!).
    fg_tree_objs: list[bpy.types.Object] = []

    # 2. Split building layers into exact CONCRETE, STEEL, FORMWORK, and CLADDING objects
    concrete_objs: list[bpy.types.Object] = []
    steel_objs: list[bpy.types.Object] = []
    formwork_objs: list[bpy.types.Object] = []
    clad_objs: list[bpy.types.Object] = []
    layer_file_map = {m["name"]: m["file"] for m in manifest.get("layers", [])}

    for lname in sorted(BUILDING_LAYERS):
        col = bpy.data.collections.get(lname)
        if col is None or lname not in layer_file_map:
            continue
        ldata = json.loads((scene_dir / layer_file_map[lname]).read_text(encoding="utf-8"))
        c_verts = int(ldata.get("concrete_verts", 0))
        s_verts = int(ldata.get("steel_verts", 0))
        op_pos = ldata.get("opaque_pos", [])
        op_nrm = ldata.get("opaque_nrm", [])
        op_col = ldata.get("opaque_col", [])
        total_verts = len(op_pos) // 3
        bw_all = _compute_build_window_vectors(lname, op_pos, c_verts, s_verts, op_col)

        old_opaque = bpy.data.objects.get(f"{lname}_Opaque")
        if old_opaque is not None:
            if lname == "5c_Concrete_Formwork":
                _attach_build_window_attr(old_opaque.data, bw_all)
                formwork_objs.append(old_opaque)
            elif lname == "5b_Structural_Steel_Frame":
                _attach_build_window_attr(old_opaque.data, bw_all)
                steel_objs.append(old_opaque)
            elif c_verts > 0 or s_verts > 0:
                if c_verts > 0 and s_verts == 0 and c_verts >= total_verts:
                    _attach_build_window_attr(old_opaque.data, bw_all)
                    concrete_objs.append(old_opaque)
                elif s_verts > 0 and c_verts == 0 and s_verts >= total_verts:
                    _attach_build_window_attr(old_opaque.data, bw_all)
                    steel_objs.append(old_opaque)
                else:
                    bpy.data.objects.remove(old_opaque, do_unlink=True)
                    if c_verts > 0:
                        cmesh = mab_mod.build_tri_soup_mesh(
                            name=f"{lname}_Concrete",
                            pos_flat=op_pos[: c_verts * 3],
                            nrm_flat=op_nrm[: c_verts * 3],
                            col_flat=op_col[: c_verts * 4],
                            alpha_mode_default="opaque",
                            layer_hint=lname,
                        )
                        if cmesh is not None:
                            _attach_build_window_attr(cmesh, bw_all[:c_verts])
                            cobj = bpy.data.objects.new(f"{lname}_Concrete", cmesh)
                            cobj.shadow_terminator_geometry_offset = 0.08
                            cobj.shadow_terminator_shading_offset = 0.05
                            col.objects.link(cobj)
                            concrete_objs.append(cobj)
                    if s_verts > 0:
                        s_end = c_verts + s_verts
                        smesh = mab_mod.build_tri_soup_mesh(
                            name=f"{lname}_Steel",
                            pos_flat=op_pos[c_verts * 3 : s_end * 3],
                            nrm_flat=op_nrm[c_verts * 3 : s_end * 3],
                            col_flat=op_col[c_verts * 4 : s_end * 4],
                            alpha_mode_default="opaque",
                            layer_hint=lname,
                        )
                        if smesh is not None:
                            _attach_build_window_attr(smesh, bw_all[c_verts:s_end])
                            sobj = bpy.data.objects.new(f"{lname}_Steel", smesh)
                            sobj.shadow_terminator_geometry_offset = 0.08
                            sobj.shadow_terminator_shading_offset = 0.05
                            col.objects.link(sobj)
                            steel_objs.append(sobj)
                    f_start = c_verts + s_verts
                    if f_start < total_verts:
                        fmesh = mab_mod.build_tri_soup_mesh(
                            name=f"{lname}_Finish",
                            pos_flat=op_pos[f_start * 3 :],
                            nrm_flat=op_nrm[f_start * 3 :],
                            col_flat=op_col[f_start * 4 :],
                            alpha_mode_default="opaque",
                            layer_hint=lname,
                        )
                        if fmesh is not None:
                            fobj = bpy.data.objects.new(f"{lname}_Finish", fmesh)
                            fobj.shadow_terminator_geometry_offset = 0.08
                            fobj.shadow_terminator_shading_offset = 0.05
                            col.objects.link(fobj)
                            clad_objs.append(fobj)
            else:
                clad_objs.append(old_opaque)

        # All Glass, Batched Stacks & Instanced Furniture in building layers belong to CLADDING
        for obj in list(col.objects):
            if obj in concrete_objs or obj in steel_objs or obj in formwork_objs or obj in clad_objs:
                continue
            clad_objs.append(obj)

    struct_objs = [*concrete_objs, *steel_objs, *formwork_objs]

    # 3. Inject shared Cycles clip node groups onto STRUCTURE, CLADDING & BARE HILL materials
    ng_struct, ctrl_struct = _get_or_create_clip_group("MA_StructClip", include_clad_plane=False, use_build_window=True)
    ng_clad, ctrl_clad = _get_or_create_clip_group("MA_CladSweep", include_clad_plane=True, use_build_window=False)
    ng_hill, ctrl_hill = _get_or_create_clip_group(
        "MA_HillPeel",
        include_clad_plane=False,
        use_build_window=True,
        is_hill_peel=True,
    )
    cloned_cache: dict[tuple[str, str], bpy.types.Material] = {}
    for obj in struct_objs:
        _wrap_object_materials_with_group(obj, ng_struct, "STRUCT", cloned_cache)
    for obj in clad_objs:
        _wrap_object_materials_with_group(obj, ng_clad, "CLAD", cloned_cache)
    for obj in bare_objs:
        _wrap_object_materials_with_group(obj, ng_hill, "HILL", cloned_cache)

    # Ensure sufficient transparent ray bounces so dense 8x bookshelves, 13-batten end screens,
    # formwork shores/rebar, and glazing remain completely free of black ray-termination bands.
    if getattr(scene.cycles, "transparent_max_bounces", 32) < 256:
        scene.cycles.transparent_max_bounces = 256

    # 4. Snapshot interior light energies so lights turn off cleanly during bareHill / structure
    base_light_energies: list[tuple[bpy.types.Light, float]] = []
    for col_l in light_cols.values():
        if hasattr(col_l, "objects"):
            for lobj in col_l.objects:
                if lobj.type == "LIGHT":
                    base_light_energies.append((lobj.data, float(lobj.data.energy)))

    # 5. Create dynamic Regulating Geometry mesh & 4 glowing architectural hologram shaders
    reg_col = bpy.data.collections.new("Regulating_Geometry_FX")
    scene.collection.children.link(reg_col)
    reg_mesh = bpy.data.meshes.new("Regulating_Sweep_Mesh")
    reg_obj = bpy.data.objects.new("Regulating_Sweep", reg_mesh)
    reg_obj.visible_shadow = False
    reg_obj.visible_diffuse = False
    reg_obj.visible_glossy = False
    reg_obj.hide_render = True
    reg_col.objects.link(reg_obj)

    reg_palette = [
        ("Reg_Cyan", (0.12, 0.86, 1.00, 1.0)),
        ("Reg_Amber", (1.00, 0.65, 0.14, 1.0)),
        ("Reg_Violet", (0.76, 0.44, 1.00, 1.0)),
        ("Reg_Gold", (1.00, 0.92, 0.48, 1.0)),
        ("Reg_Teal", (0.18, 0.92, 0.66, 1.0)),
    ]
    reg_mats: list[bpy.types.Material] = []
    reg_strength_inputs = []
    for mname, rgba in reg_palette:
        m = bpy.data.materials.new(mname)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = rgba
        em.inputs["Strength"].default_value = 3.5
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
        reg_mats.append(m)
        reg_strength_inputs.append(em.inputs["Strength"])
        reg_mesh.materials.append(m)

    print(
        f"[unfolding-fx] Ready: bare_hill={len(bare_objs)}, site_excav={len(site_excav_objs)}, "
        f"concrete={len(concrete_objs)}, steel={len(steel_objs)}, formwork={len(formwork_objs)}, "
        f"clad_objs={len(clad_objs)}, wrapped_mats={len(cloned_cache)}, lights={len(base_light_energies)}",
        flush=True,
    )
    return {
        "bare_objs": bare_objs,
        "site_excav_objs": site_excav_objs,
        "fg_tree_objs": fg_tree_objs,
        "concrete_objs": concrete_objs,
        "steel_objs": steel_objs,
        "formwork_objs": formwork_objs,
        "struct_objs": struct_objs,
        "clad_objs": clad_objs,
        "ctrl_struct": ctrl_struct,
        "ctrl_clad": ctrl_clad,
        "ctrl_hill": ctrl_hill,
        "base_light_energies": base_light_energies,
        "reg_obj": reg_obj,
        "reg_mesh": reg_mesh,
        "reg_strength_inputs": reg_strength_inputs,
    }


# =============================================================================
# 3. PER-FRAME REGULATING GEOMETRY BUILDER + STATE APPLIER
# =============================================================================


def _rebuild_reg_sweep_mesh(
    reg_mesh: bpy.types.Mesh,
    *,
    wp_t: float,
    sweep_deg: float,
    arc_t: float,
    drape: float,
) -> int:
    """Exact Python port of `rebuildRegSweepGeometry()` producing crossed 3D luminous ribbons."""
    verts: list[tuple[float, float, float]] = []
    faces: list[tuple[int, int, int, int]] = []
    mat_indices: list[int] = []

    def pt3(x_ft: float, y_ft: float, z_lift: float = 0.0) -> tuple[float, float, float]:
        z_hill = natural_hillside_z_m(x_ft, y_ft) + 0.16
        z_flat = 0.08
        z = z_flat + (z_hill - z_flat) * drape + z_lift
        return (x_ft * FT_TO_M, y_ft * FT_TO_M, z)

    def push_ribbon(p0: tuple[float, float, float], p1: tuple[float, float, float], half_w: float, mat_idx: int) -> None:
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        length = math.hypot(dx, dy)
        if length < 1e-4:
            return
        nx, ny = (-dy / length) * half_w, (dx / length) * half_w
        i0 = len(verts)
        verts.extend(
            [
                (p0[0] - nx, p0[1] - ny, p0[2]),
                (p0[0] + nx, p0[1] + ny, p0[2]),
                (p1[0] + nx, p1[1] + ny, p1[2]),
                (p1[0] - nx, p1[1] - ny, p1[2]),
            ]
        )
        faces.append((i0, i0 + 1, i0 + 2, i0 + 3))
        mat_indices.append(mat_idx)

        hz = half_w * 0.72
        i1 = len(verts)
        verts.extend(
            [
                (p0[0], p0[1], p0[2] - hz * 0.35),
                (p0[0], p0[1], p0[2] + hz),
                (p1[0], p1[1], p1[2] + hz),
                (p1[0], p1[1], p1[2] - hz * 0.35),
            ]
        )
        faces.append((i1, i1 + 1, i1 + 2, i1 + 3))
        mat_indices.append(mat_idx)

    def push_draped_line(
        x0: float, y0: float, x1: float, y1: float, half_w: float, mat_idx: int, segs: int = 22, z_lift: float = 0.0
    ) -> None:
        for i in range(segs):
            t0, t1 = i / segs, (i + 1) / segs
            p0 = pt3(x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0, z_lift)
            p1 = pt3(x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1, z_lift)
            push_ribbon(p0, p1, half_w, mat_idx)

    def push_ring(
        cx: float,
        cy: float,
        r_ft: float,
        half_w: float,
        mat_idx: int,
        deg0: float = 0.0,
        deg1: float = 360.0,
        segs: int = 40,
        z_lift: float = 0.0,
    ) -> None:
        for i in range(segs):
            a0 = math.radians(deg0 + (deg1 - deg0) * (i / segs))
            a1 = math.radians(deg0 + (deg1 - deg0) * ((i + 1) / segs))
            p0 = pt3(cx + r_ft * math.cos(a0), cy + r_ft * math.sin(a0), z_lift)
            p1 = pt3(cx + r_ft * math.cos(a1), cy + r_ft * math.sin(a1), z_lift)
            push_ribbon(p0, p1, half_w, mat_idx)

    def push_post(cx: float, cy: float, h_m: float, half_w: float, mat_idx: int) -> None:
        pb = pt3(cx, cy, 0.0)
        pt = (pb[0], pb[1], pb[2] + h_m)
        for ang in (0.0, math.pi * 0.5):
            ox, oy = math.cos(ang) * half_w, math.sin(ang) * half_w
            i0 = len(verts)
            verts.extend(
                [
                    (pb[0] - ox, pb[1] - oy, pb[2]),
                    (pb[0] + ox, pb[1] + oy, pb[2]),
                    (pt[0] + ox, pt[1] + oy, pt[2]),
                    (pt[0] - ox, pt[1] - oy, pt[2]),
                ]
            )
            faces.append((i0, i0 + 1, i0 + 2, i0 + 3))
            mat_indices.append(mat_idx)

    # Material indices: 0=Cyan, 1=Amber, 2=Violet, 3=Gold, 4=Teal
    wp3 = (0.0, 0.0)
    wp2 = (2.8333333, -5.25)
    wp3a = (1.6123734, 3.3856686)

    # 1. WP #3 Beacon, Surveyor Plumb Staff & East-West Grid Line 6
    if wp_t > 0.005:
        sr = min(1.0, wp_t * 2.2)
        push_ring(wp3[0], wp3[1], 1.15 * sr, 0.10, 0, 0.0, 360.0, 24, 0.04)
        push_ring(wp3[0], wp3[1], 2.85 * sr, 0.06, 0, 0.0, 360.0, 32, 0.02)
        if drape > 0.05:
            push_post(wp3[0], wp3[1], 2.10 * sr * drape, 0.065, 3)
        g6_t = max(0.0, min(1.0, (wp_t - 0.18) / 0.82))
        if g6_t > 0.005:
            push_draped_line(0.0, 0.0, -134.0 * g6_t, 0.0, 0.07, 0, 24)
            push_draped_line(0.0, 0.0, 80.0 * g6_t, 0.0, 0.07, 0, 18)

    # 2. Sweeping Radial Sightline & Locking of Archival Rays E, D, C, B, A
    if sweep_deg >= 30.0:
        rays = [
            (40.2844, wp2, 124.0, 1),
            (64.5346, wp3, 103.0, 0),
            (99.3670, wp3, 96.0, 0),
            (136.9803, wp3, 93.0, 0),
            (168.2784, wp2, 96.0, 1),
        ]
        beam_vis = _smoothstep(30.0, 36.0, sweep_deg) * (1.0 - _smoothstep(173.0, 180.0, sweep_deg))
        if beam_vis > 0.02:
            b_rad = math.radians(sweep_deg)
            bx = wp3[0] + 108.0 * math.cos(b_rad)
            by = wp3[1] + 108.0 * math.sin(b_rad)
            push_draped_line(wp3[0], wp3[1], bx, by, 0.15, 3, 28, 0.08)

        arc_end = min(sweep_deg, 171.0)
        if arc_end > 38.0:
            push_ring(wp3[0], wp3[1], 66.0, 0.055, 3, 38.0, arc_end, 44)

        for r_deg, hub, r_len, m_idx in rays:
            if sweep_deg >= r_deg:
                frac = min(1.0, (sweep_deg - r_deg) / 9.5)
                ease = 1.0 - (1.0 - frac) * (1.0 - frac)
                rad = math.radians(r_deg)
                ex = hub[0] + r_len * ease * math.cos(rad)
                ey = hub[1] + r_len * ease * math.sin(rad)
                push_draped_line(hub[0], hub[1], ex, ey, 0.095, m_idx, 24)
                if ease > 0.85:
                    push_ring(ex, ey, 1.40, 0.075, m_idx, 0.0, 360.0, 18, 0.04)

    # 3. Polycentric Hubs (WP #2, WP #3A), Concentric Reading Well Arcs & Outer Fan Chords
    if arc_t > 0.005:
        hub_t = min(1.0, arc_t * 2.5)
        push_draped_line(wp3[0], wp3[1], wp2[0], wp2[1], 0.075, 1, 6, 0.03)
        push_ring(wp2[0], wp2[1], 0.95 * hub_t, 0.085, 1, 0.0, 360.0, 20, 0.04)
        push_draped_line(wp3[0], wp3[1], wp3a[0], wp3a[1], 0.075, 2, 6, 0.03)
        push_ring(wp3a[0], wp3a[1], 0.95 * hub_t, 0.085, 2, 0.0, 360.0, 20, 0.04)

        w_span = 38.0 + (162.0 - 38.0) * arc_t
        push_ring(wp3a[0], wp3a[1], 31.8333, 0.09, 2, 38.0, w_span, 40, 0.03)
        push_ring(wp3a[0], wp3a[1], 43.8333, 0.07, 2, 41.8, 41.8 + (161.5 - 41.8) * arc_t, 40, 0.02)

        fan_pts = [
            (52.167, 36.565),
            (96.333, 74.000),
            (41.988, 88.166),
            (42.583, 89.417),
            (-14.525, 88.050),
            (-14.750, 89.417),
            (-63.583, 59.333),
            (-89.042, 13.813),
            (-80.833, 12.109),
        ]
        n_segs = len(fan_pts) - 1
        prog = arc_t * n_segs
        for k in range(n_segs):
            sf = max(0.0, min(1.0, prog - k))
            if sf <= 0.001:
                break
            a, b = fan_pts[k], fan_pts[k + 1]
            push_draped_line(a[0], a[1], a[0] + (b[0] - a[0]) * sf, a[1] + (b[1] - a[1]) * sf, 0.085, 4, 12, 0.03)

    reg_mesh.clear_geometry()
    if faces:
        reg_mesh.from_pydata(verts, [], faces)
        reg_mesh.polygons.foreach_set("material_index", mat_indices)
        reg_mesh.update()
    return len(faces)


def _set_objs_hidden(objs: list[bpy.types.Object], hide: bool) -> None:
    for obj in objs:
        obj.hide_render = hide
        obj.hide_viewport = hide


def apply_unfolding_state(fx_ctx: dict, state: dict) -> None:
    """Apply per-frame unfolding state (`bareHill`, `structureMode`, `buildClipZ`, `cladMode`, `reg`)."""
    bare_on = bool(state.get("bareHill", False))
    struct_only = bool(state.get("structureOnly", False))
    raw_mode = str(state.get("structureMode", "")).lower()
    structure_mode = raw_mode if raw_mode else ("skeleton" if struct_only else "off")
    preserve_site = bool(state.get("preserveSite", False))
    clip_z = float(state.get("buildClipZ", 1000.0))
    clad_mode = str(state.get("cladMode", "off")).lower()
    clad_d = float(state.get("cladD", 1000.0))
    clad_flip = float(state.get("cladFlip", 1.0))
    clad_deg = float(state.get("cladDeg", 0.0))

    # 1. Bare Hill toggle + live hillside excavation peel + hide sitework until pit is excavated
    has_struct_mode = bool(raw_mode)
    show_bare_solid = bare_on and (not has_struct_mode)
    show_bare_peeling = has_struct_mode and (bare_on or preserve_site) and (clip_z < -12.38)
    _set_objs_hidden(fx_ctx["bare_objs"], not (show_bare_solid or show_bare_peeling))
    if "ctrl_hill" in fx_ctx:
        fx_ctx["ctrl_hill"]["clip_z"].outputs[0].default_value = clip_z
        fx_ctx["ctrl_hill"]["peel_on"].outputs[0].default_value = 1.0 if show_bare_peeling else 0.0

    hide_site_excav = (bare_on and not has_struct_mode) or (preserve_site and clip_z < -12.40)
    _set_objs_hidden(fx_ctx.get("site_excav_objs", []), hide_site_excav)

    # 2. Structural layer visibility & buildClipZ window
    active_struct = has_struct_mode or (not bare_on)
    show_conc = active_struct and (structure_mode in ("concrete", "skeleton", "off")) and (clip_z > -12.35)
    show_fw = active_struct and (raw_mode in ("concrete", "skeleton")) and (-5.05 <= clip_z <= 0.90)
    show_steel = active_struct and (structure_mode in ("skeleton", "steel", "off")) and (clip_z > 3.45 or clip_z > 50.0)
    show_clad = active_struct and (structure_mode == "off")

    _set_objs_hidden(fx_ctx.get("concrete_objs", fx_ctx["struct_objs"]), not show_conc)
    _set_objs_hidden(fx_ctx.get("formwork_objs", []), not show_fw)
    _set_objs_hidden(fx_ctx.get("steel_objs", []), not show_steel)

    rim_on = 1.0 if (not bare_on and -12.35 < clip_z < 7.6) else 0.0
    fx_ctx["ctrl_struct"]["clip_z"].outputs[0].default_value = clip_z
    fx_ctx["ctrl_struct"]["rim_on"].outputs[0].default_value = rim_on

    # 3. Cladding visibility & unified planar/radial curtain sweep (`getCladPlaneVec4`)
    _set_objs_hidden(fx_ctx["clad_objs"], not show_clad)

    clad_active = 1.0 if (show_clad and clad_mode in ("x", "y", "z", "radial")) else 0.0
    nx, ny, nz, d_base = 0.0, 0.0, 1.0, 1000.0
    if clad_mode == "x":
        nx, ny, nz, d_base = 1.0, 0.0, 0.0, clad_d
    elif clad_mode == "y":
        nx, ny, nz, d_base = 0.0, 1.0, 0.0, clad_d
    elif clad_mode == "z":
        nx, ny, nz, d_base = 0.0, 0.0, 1.0, clad_d
    elif clad_mode == "radial":
        rad = math.radians(clad_deg)
        nx, ny, nz = -math.sin(rad), math.cos(rad), 0.0
        d_base = nx * WP3_M[0] + ny * WP3_M[1] + clad_d

    fx_ctx["ctrl_clad"]["clip_z"].outputs[0].default_value = clip_z
    fx_ctx["ctrl_clad"]["rim_on"].outputs[0].default_value = 0.0
    fx_ctx["ctrl_clad"]["clad_on"].outputs[0].default_value = clad_active
    fx_ctx["ctrl_clad"]["clad_nx"].outputs[0].default_value = nx * clad_flip
    fx_ctx["ctrl_clad"]["clad_ny"].outputs[0].default_value = ny * clad_flip
    fx_ctx["ctrl_clad"]["clad_nz"].outputs[0].default_value = nz * clad_flip
    fx_ctx["ctrl_clad"]["clad_d_eff"].outputs[0].default_value = d_base * clad_flip

    # 4. Dim interior artificial lights cleanly whenever building is peeled/bare/structure
    light_scale = 1.0 if show_clad else 0.0
    if light_scale > 0.0:
        if clad_mode == "y":
            if clad_flip < 0:
                light_scale = 1.0 - _smoothstep(-10.0, 15.0, clad_d)
            else:
                light_scale = _smoothstep(-10.0, 20.0, clad_d)
        elif clad_mode == "radial":
            light_scale = _smoothstep(10.0, 165.0, clad_deg)
    for ldata, base_e in fx_ctx["base_light_energies"]:
        ldata.energy = base_e * light_scale

    # 5. Regulating Geometry hologram ribbons
    reg_on = bool(state.get("regActive", False))
    reg_alpha = max(0.0, min(1.0, float(state.get("regAlpha", 0.0))))
    reg_obj = fx_ctx["reg_obj"]
    if reg_on and reg_alpha > 0.01:
        n_faces = _rebuild_reg_sweep_mesh(
            fx_ctx["reg_mesh"],
            wp_t=float(state.get("regWp", 0.0)),
            sweep_deg=float(state.get("regSweepDeg", 30.0)),
            arc_t=float(state.get("regArc", 0.0)),
            drape=float(state.get("regDrape", 1.0)),
        )
        reg_obj.hide_render = n_faces == 0
        reg_obj.hide_viewport = n_faces == 0
        for s_in in fx_ctx["reg_strength_inputs"]:
            s_in.default_value = 4.2 * reg_alpha
    else:
        reg_obj.hide_render = True
        reg_obj.hide_viewport = True
