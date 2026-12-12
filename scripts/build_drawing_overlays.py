"""
3D-Model-to-Archival-Drawing Orthographic Slicer & Overlay Generator.

Slices and projects the compiled Mount Angel Abbey Library 3D model
(`docs/overlays/scene/layers/*.json`) onto the original Alvar Aalto &
Stefan J. Medwadowski architectural/structural scans (`docsrc/_static/drawings/`),
separating every view into toggleable SVG layers:

  - `grid`     : Working Points (WP #1..#10) & Structural Rays A..E / Grids 1..6
  - `arch`     : Architectural walls, brick, roofs, glazing & millwork (#dc2626)
  - `concrete` : Reinforced concrete frame (`concrete_verts`) (#0284c7)
  - `steel`    : ASTM A36 structural steel (`steel_verts`) (#ea580c)

Usage:
  /home/phi/PROJECTS/geometor/.venv/bin/python3 scripts/build_drawing_overlays.py
"""

from __future__ import annotations

import json
import math
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from phiarchitect.mountangel.vectors import AaltoGeometry as G

FT_TO_M = 0.3048
LAYERS_DIR = REPO_ROOT / "docs" / "overlays" / "scene" / "layers"
DRAWINGS_DIR = REPO_ROOT / "docsrc" / "_static" / "drawings"
OUT_DIR = REPO_ROOT / "docsrc" / "_static" / "drawing_overlays"
PROOFS_DIR = OUT_DIR / "proofs"
CROPS_DIR = OUT_DIR / "crops"

BUILDING_LAYERS = [
    "2_Level_1_Base",
    "3_Level_2_Middle",
    "4_Level_3_Reading_Room",
    "5_Structural_Frame",
    "5b_Structural_Steel_Frame",
    "6_Envelope_And_South_Wing",
    "7_Roof_And_Daylight_Scoop",
]
ENV_SHELL_LAYERS = {
    "2_Level_1_Base",
    "5_Structural_Frame",
    "6_Envelope_And_South_Wing",
    "7_Roof_And_Daylight_Scoop",
}

SYSTEM_COLORS = {
    "grid": "#16a34a",
    "arch": "#dc2626",
    "concrete": "#0284c7",
    "steel": "#ea580c",
}


@dataclass(frozen=True)
class ViewSpec:
    view_id: str
    sheet_label: str
    title: str
    category: str  # "plan" | "elevation" | "section" | "structural"
    drawing_file: str
    width_px: int
    height_px: int
    mode: str  # "plan_cut" | "plan_proj" | "section_x" | "section_y" | "elev_east" | "elev_west" | "elev_south" | "elev_north"
    scale_x: float
    scale_y: float
    origin_x: float
    origin_y: float
    rot_deg: float = 0.0
    cut_val_m: float = 0.0
    z_min_m: float = -20.0
    z_max_m: float = 20.0
    slab_half_m: float = 8.0
    crop_box: tuple[int, int, int, int] | None = None
    default_preset: str = "all"
    cam_preset: str = "section_plan_l3"
    focus_note: str = ""


VIEW_SPECS: list[ViewSpec] = [
    ViewSpec(
        view_id="03-a3",
        sheet_label="Sheet 03-a3",
        title="Floor Plan Level #1 (Architectural)",
        category="plan",
        drawing_file="03-a3_gm-1135x700.jpg",
        width_px=1135,
        height_px=700,
        mode="plan_cut",
        scale_x=3.3680,
        scale_y=3.3450,
        origin_x=621.80,
        origin_y=419.50,
        rot_deg=-0.120,
        cut_val_m=-7.40,
        z_min_m=-8.8,
        z_max_m=-4.5,
        cam_preset="section_plan_l3",
        focus_note="Level 1 retaining walls, lower stacks & hillside caisson piers against Sheet 03-a3.",
    ),
    ViewSpec(
        view_id="04-a4",
        sheet_label="Sheet 04-a4",
        title="Floor Plan Level #2 (Architectural)",
        category="plan",
        drawing_file="04-a4_gm-1144x700.jpg",
        width_px=1144,
        height_px=700,
        mode="plan_cut",
        scale_x=3.3800,
        scale_y=3.3450,
        origin_x=622.20,
        origin_y=420.50,
        rot_deg=-0.100,
        cut_val_m=-2.90,
        z_min_m=-4.4,
        z_max_m=-0.2,
        cam_preset="section_plan_l3",
        focus_note="Level 2 H-piers, Reading Well curved wall, carrels & stairs against Sheet 04-a4.",
    ),
    ViewSpec(
        view_id="05-a5",
        sheet_label="Sheet 05-a5",
        title="Floor Plan Level #3 — East Wall & Fan Check",
        category="plan",
        drawing_file="05-a5_gm-1145x700.jpg",
        width_px=1145,
        height_px=700,
        mode="plan_cut",
        scale_x=3.3800,
        scale_y=3.3380,
        origin_x=623.00,
        origin_y=419.50,
        rot_deg=0.020,
        cut_val_m=1.35,
        z_min_m=-0.1,
        z_max_m=3.4,
        cam_preset="section_plan_l3",
        focus_note="Primary East Wall focus: Ray E Diagonal, Periodical Lounge #324, East wall step into Auditorium & Lobby.",
    ),
    ViewSpec(
        view_id="07-a7",
        sheet_label="Sheet 07-a7",
        title="Roof Plan & Skylights — Roof Geometry Check",
        category="plan",
        drawing_file="07-a7_gm-1145x700.jpg",
        width_px=1145,
        height_px=700,
        mode="plan_proj",
        scale_x=3.3850,
        scale_y=3.3450,
        origin_x=623.00,
        origin_y=419.20,
        rot_deg=0.050,
        z_min_m=3.10,
        z_max_m=8.0,
        cam_preset="elev_east",
        focus_note="Primary Roof focus: North Daylight Scoop arc, 14 Conical Lanterns, Fan parapet & Auditorium step vs. Sheet 07-a7.",
    ),
    ViewSpec(
        view_id="10-a10",
        sheet_label="Sheet 10-a10",
        title="Reflected Ceiling Plan Level #3",
        category="plan",
        drawing_file="10-a10_gm-1145x700.jpg",
        width_px=1145,
        height_px=700,
        mode="plan_proj",
        scale_x=3.040,
        scale_y=2.866,
        origin_x=595.0,
        origin_y=378.0,
        rot_deg=0.0,
        z_min_m=2.70,
        z_max_m=4.65,
        cam_preset="control_plaza",
        focus_note="Slatted R=22'-0\" drum, WP #3A oculus, daylight scoop coffer opening & South Lobby ceilings vs. Sheet 10-a10.",
    ),
    ViewSpec(
        view_id="33-s2",
        sheet_label="Sheet 33-s2",
        title="Level 1 Foundation & Framing Plan (Concrete)",
        category="structural",
        drawing_file="33-s2_gm-1142x700.jpg",
        width_px=1142,
        height_px=700,
        mode="plan_proj",
        scale_x=3.3680,
        scale_y=3.3520,
        origin_x=622.5,
        origin_y=420.0,
        rot_deg=-0.10,
        cut_val_m=-7.40,
        z_min_m=-11.5,
        z_max_m=-4.5,
        default_preset="conc",
        cam_preset="section_plan_l3",
        focus_note="Belled caissons, spread footings, Level 1 retaining walls & radial slabs against Sheet 33-s2.",
    ),
    ViewSpec(
        view_id="34-s3",
        sheet_label="Sheet 34-s3",
        title="Level 2 Framing & Foundation Plan (Concrete)",
        category="structural",
        drawing_file="34-s3_gm-1139x700.jpg",
        width_px=1139,
        height_px=700,
        mode="plan_proj",
        scale_x=3.3680,
        scale_y=3.3520,
        origin_x=622.0,
        origin_y=420.0,
        rot_deg=-0.10,
        cut_val_m=-4.40,
        z_min_m=-5.2,
        z_max_m=-1.5,
        default_preset="conc",
        cam_preset="section_plan_l3",
        focus_note="Level 2 concrete radial G2.x girders, ring girder, H-piers & Well columns against Sheet 34-s3.",
    ),
    ViewSpec(
        view_id="35-s4",
        sheet_label="Sheet 35-s4",
        title="Level 3 Framing Plan (Concrete)",
        category="structural",
        drawing_file="35-s4_gm-1140x700.jpg",
        width_px=1140,
        height_px=700,
        mode="plan_proj",
        scale_x=3.3683,
        scale_y=3.3560,
        origin_x=622.50,
        origin_y=419.50,
        rot_deg=-0.095,
        cut_val_m=-0.20,
        z_min_m=-1.2,
        z_max_m=2.8,
        default_preset="conc",
        cam_preset="section_plan_l3",
        focus_note="Level 3 concrete radial G3.x beams, Mezzanine opening & South beams against Sheet 35-s4.",
    ),
    ViewSpec(
        view_id="36-s5",
        sheet_label="Sheet 36-s5",
        title="Roof Level Framing Plan (Steel Superstructure)",
        category="structural",
        drawing_file="36-s5_gm-1140x700.jpg",
        width_px=1140,
        height_px=700,
        mode="plan_proj",
        scale_x=3.368,
        scale_y=3.356,
        origin_x=622.5,
        origin_y=419.5,
        rot_deg=-0.095,
        z_min_m=3.15,
        z_max_m=7.5,
        default_preset="conc_steel",
        cam_preset="elev_north",
        focus_note="Primary Steel Roof Plan: 24WF68 radial fan girders, F/S17 ring, D/S17 scoop trusses, AUD 21WF68 & South joists.",
    ),
    ViewSpec(
        view_id="13-a13_aa",
        sheet_label="Sheet 13-a13 (A-A)",
        title="Section A-A — Longitudinal North–South Cut",
        category="section",
        drawing_file="13-a13_gm-1150x700.jpg",
        width_px=1150,
        height_px=700,
        mode="section_x",
        scale_x=3.3950,
        scale_y=3.3780,
        origin_x=425.50,
        origin_y=523.75,
        rot_deg=-0.100,
        cut_val_m=-3.41,
        slab_half_m=10.0,
        crop_box=(120, 420, 885, 685),
        cam_preset="section_aa",
        focus_note="Full Concrete-to-Steel vertical section cut (X = -11'-2\") overlaid on Aalto's Section A-A.",
    ),
    ViewSpec(
        view_id="13-a13_bb",
        sheet_label="Sheet 13-a13 (B-B)",
        title="Section B-B — Transverse East–West Cut",
        category="section",
        drawing_file="13-a13_gm-1150x700.jpg",
        width_px=1150,
        height_px=700,
        mode="section_y",
        scale_x=3.395,
        scale_y=3.380,
        origin_x=416.0,
        origin_y=185.0,
        rot_deg=-0.100,
        cut_val_m=-8.05,
        slab_half_m=10.0,
        crop_box=(110, 68, 920, 285),
        cam_preset="section_bb",
        focus_note="East-to-West section (Y = -26'-5\") slicing Auditorium, Lobby, South conical lanterns & East Wall.",
    ),
    ViewSpec(
        view_id="11-a11_east",
        sheet_label="Sheet 11-a11 (East)",
        title="East Exterior Elevation — East Wall & Roof Focus",
        category="elevation",
        drawing_file="11-a11_gm-1142x700.jpg",
        width_px=1142,
        height_px=700,
        mode="elev_east",
        scale_x=3.050,
        scale_y=3.050,
        origin_x=475.0,
        origin_y=146.0,
        rot_deg=0.0,
        crop_box=(165, 25, 865, 270),
        cam_preset="elev_east",
        focus_note="CRITICAL: Direct East Wall & Roof parapet silhouette vs. Periodical Lounge window & Auditorium step.",
    ),
    ViewSpec(
        view_id="11-a11_west",
        sheet_label="Sheet 11-a11 (West)",
        title="West Exterior Elevation",
        category="elevation",
        drawing_file="11-a11_gm-1142x700.jpg",
        width_px=1142,
        height_px=700,
        mode="elev_west",
        scale_x=3.050,
        scale_y=3.050,
        origin_x=562.0,
        origin_y=368.0,
        rot_deg=0.0,
        crop_box=(165, 245, 845, 495),
        cam_preset="elev_west",
        focus_note="West hillside massing, stair/elevator core & stepped West Fan curtain walls vs. Sheet 11-a11.",
    ),
    ViewSpec(
        view_id="12-a12_south",
        sheet_label="Sheet 12-a12 (South)",
        title="South Entry Plaza Elevation",
        category="elevation",
        drawing_file="12-a12_gm-1143x700.jpg",
        width_px=1143,
        height_px=700,
        mode="elev_south",
        scale_x=3.050,
        scale_y=3.050,
        origin_x=588.0,
        origin_y=148.0,
        rot_deg=0.0,
        crop_box=(125, 45, 910, 235),
        cam_preset="elev_south",
        focus_note="Entry Plaza marquee, West Cataloging wing, Auditorium brick corner & roof coping levels vs. Sheet 12-a12.",
    ),
    ViewSpec(
        view_id="12-a12_north",
        sheet_label="Sheet 12-a12 (North)",
        title="North Panoramic Facade Elevation",
        category="elevation",
        drawing_file="12-a12_gm-1143x700.jpg",
        width_px=1143,
        height_px=700,
        mode="elev_north",
        scale_x=3.050,
        scale_y=3.050,
        origin_x=442.0,
        origin_y=334.0,
        rot_deg=0.0,
        crop_box=(85, 225, 945, 475),
        cam_preset="elev_north",
        focus_note="4 North facade bays, exposed H-columns, timber slat screens & North Daylight Scoop silhouette.",
    ),
]


def _world_to_px(spec: ViewSpec, u_ft: float, v_ft: float) -> tuple[float, float]:
    """Map 2D drawing coordinates (in feet) to sheet pixel coordinates."""
    ang = math.radians(spec.rot_deg)
    ca, sa = math.cos(ang), math.sin(ang)
    sx = u_ft * spec.scale_x
    sy = -v_ft * spec.scale_y
    return (ca * sx - sa * sy + spec.origin_x, sa * sx + ca * sy + spec.origin_y)


def _world3_to_uv_ft(spec: ViewSpec, x_m: np.ndarray, y_m: np.ndarray, z_m: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    x_ft = x_m / FT_TO_M
    y_ft = y_m / FT_TO_M
    z_ft = z_m / FT_TO_M
    if spec.mode in ("plan_cut", "plan_proj"):
        return x_ft, y_ft
    if spec.mode == "section_x":
        return y_ft, z_ft
    if spec.mode == "section_y":
        return -x_ft, z_ft
    if spec.mode == "elev_east":
        return y_ft, z_ft
    if spec.mode == "elev_west":
        return -y_ft, z_ft
    if spec.mode == "elev_south":
        return x_ft, z_ft
    if spec.mode == "elev_north":
        return -x_ft, z_ft
    return x_ft, y_ft


def _slice_triangles_plane(tris_m: np.ndarray, axis_idx: int, plane_val: float) -> np.ndarray:
    """
    Exact triangle-plane intersection returning (N_seg, 2, 3) segment endpoints in metres.
    `tris_m` has shape (N_tri, 3, 3).
    """
    if len(tris_m) == 0:
        return np.zeros((0, 2, 3), dtype=np.float32)
    coords = tris_m[:, :, axis_idx] - plane_val
    # Keep triangles where vertices lie on both sides (strict or touching)
    cmin = coords.min(axis=1)
    cmax = coords.max(axis=1)
    mask = (cmin <= 1e-4) & (cmax >= -1e-4) & ((cmax - cmin) > 1e-5)
    t_hit = tris_m[mask]
    d_hit = coords[mask]
    if len(t_hit) == 0:
        return np.zeros((0, 2, 3), dtype=np.float32)

    # Identify triangles splitting as 1-vs-2 vertices; use tiny deterministic jitter on exact zeros
    d = np.where(np.abs(d_hit) < 1e-5, 1e-5, d_hit)
    pos = d > 0.0
    pos_cnt = pos.sum(axis=1)
    keep = (pos_cnt == 1) | (pos_cnt == 2)
    t_hit = t_hit[keep]
    d = d[keep]
    pos = pos[keep]
    pos_cnt = pos_cnt[keep]
    if len(t_hit) == 0:
        return np.zeros((0, 2, 3), dtype=np.float32)

    # Isolate the lone vertex index (0, 1, or 2) in each triangle
    lone_mask = np.where(pos_cnt[:, None] == 1, pos, ~pos)
    lone_idx = np.argmax(lone_mask, axis=1)
    idx_a = lone_idx
    idx_b = (lone_idx + 1) % 3
    idx_c = (lone_idx + 2) % 3
    ar = np.arange(len(t_hit))

    va, vb, vc = t_hit[ar, idx_a], t_hit[ar, idx_b], t_hit[ar, idx_c]
    da, db, dc = d[ar, idx_a], d[ar, idx_b], d[ar, idx_c]
    tab = (da / (da - db))[:, None]
    tac = (da / (da - dc))[:, None]
    p_ab = va + tab * (vb - va)
    p_ac = va + tac * (vc - va)
    return np.stack([p_ab, p_ac], axis=1)


def _view_depth_m(spec: ViewSpec, pts_m: np.ndarray) -> np.ndarray:
    """Smaller depth = closer to exterior elevation camera."""
    if spec.mode == "elev_east":
        return -pts_m[..., 0]
    if spec.mode == "elev_west":
        return pts_m[..., 0]
    if spec.mode == "elev_south":
        return pts_m[..., 1]
    if spec.mode == "elev_north":
        return -pts_m[..., 1]
    return -pts_m[..., 2]


def _proj_uv_to_px(spec: ViewSpec, u_ft: np.ndarray, v_ft: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    ang = math.radians(spec.rot_deg)
    ca, sa = math.cos(ang), math.sin(ang)
    sx = u_ft * spec.scale_x
    sy = -v_ft * spec.scale_y
    return ca * sx - sa * sy + spec.origin_x, sa * sx + ca * sy + spec.origin_y


def _build_hlr_depth_buffer(spec: ViewSpec, occluder_tris: list[np.ndarray]) -> np.ndarray:
    """Rasterize orthographic Z-buffer (full-sheet pixel space) for exterior HLR edge culling."""
    zbuf = np.full((spec.height_px, spec.width_px), 1e9, dtype=np.float32)
    tris = np.concatenate([t for t in occluder_tris if len(t)], axis=0)
    if len(tris) == 0:
        return zbuf

    x_m, y_m, z_m = tris[:, :, 0], tris[:, :, 1], tris[:, :, 2]
    u_ft, v_ft = _world3_to_uv_ft(spec, x_m, y_m, z_m)
    px, py = _proj_uv_to_px(spec, u_ft, v_ft)
    depth = _view_depth_m(spec, tris)

    # Filter non-degenerate triangles overlapping the viewport
    ix0 = np.floor(px.min(axis=1)).astype(np.int32)
    ix1 = np.ceil(px.max(axis=1)).astype(np.int32)
    iy0 = np.floor(py.min(axis=1)).astype(np.int32)
    iy1 = np.ceil(py.max(axis=1)).astype(np.int32)
    area2 = (px[:, 1] - px[:, 0]) * (py[:, 2] - py[:, 0]) - (px[:, 2] - px[:, 0]) * (py[:, 1] - py[:, 0])
    keep = (np.abs(area2) >= 0.4) & (ix1 >= 0) & (ix0 < spec.width_px) & (iy1 >= 0) & (iy0 < spec.height_px)
    if not np.any(keep):
        return zbuf

    px_k, py_k, d_k, area_k = px[keep], py[keep], depth[keep], area2[keep]
    ix0_k = np.maximum(0, ix0[keep])
    ix1_k = np.minimum(spec.width_px - 1, ix1[keep])
    iy0_k = np.maximum(0, iy0[keep])
    iy1_k = np.minimum(spec.height_px - 1, iy1[keep])

    for i in range(len(px_k)):
        x0, x1, y0, y1 = int(ix0_k[i]), int(ix1_k[i]), int(iy0_k[i]), int(iy1_k[i])
        if x1 < x0 or y1 < y0:
            continue
        ax, bx, cx = float(px_k[i, 0]), float(px_k[i, 1]), float(px_k[i, 2])
        ay, by, cy = float(py_k[i, 0]), float(py_k[i, 1]), float(py_k[i, 2])
        da, db, dc = float(d_k[i, 0]), float(d_k[i, 1]), float(d_k[i, 2])
        inv_a = 1.0 / float(area_k[i])

        gx = np.arange(x0, x1 + 1, dtype=np.float32)[None, :] + 0.5
        gy = np.arange(y0, y1 + 1, dtype=np.float32)[:, None] + 0.5
        w0 = ((bx - gx) * (cy - gy) - (cx - gx) * (by - gy)) * inv_a
        w1 = ((cx - gx) * (ay - gy) - (ax - gx) * (cy - gy)) * inv_a
        w2 = 1.0 - w0 - w1
        inside = (w0 >= -0.02) & (w1 >= -0.02) & (w2 >= -0.02)
        if np.any(inside):
            dz = w0 * da + w1 * db + w2 * dc
            sub = zbuf[y0 : y1 + 1, x0 : x1 + 1]
            sub[inside] = np.minimum(sub[inside], dz[inside])

    # Apply a 3x3 minimum filter tolerance so silhouette edges cleanly survive sub-pixel rasterization
    padded = np.pad(zbuf, 1, mode="edge")
    zmin = np.minimum.reduce([
        padded[:-2, :-2], padded[:-2, 1:-1], padded[:-2, 2:],
        padded[1:-1, :-2], padded[1:-1, 1:-1], padded[1:-1, 2:],
        padded[2:, :-2], padded[2:, 1:-1], padded[2:, 2:],
    ])
    return zmin


def _filter_edges_hlr(spec: ViewSpec, edges_m: np.ndarray, zbuf: np.ndarray, tol_m: float = 0.45) -> np.ndarray:
    """Keep exterior visible edges using Z-buffer test along 3 sample points per segment."""
    if len(edges_m) == 0:
        return edges_m
    vis = np.zeros(len(edges_m), dtype=bool)
    p0, p1 = edges_m[:, 0, :], edges_m[:, 1, :]
    for t in (0.20, 0.50, 0.80):
        pts = p0 + t * (p1 - p0)
        u, v = _world3_to_uv_ft(spec, pts[:, 0], pts[:, 1], pts[:, 2])
        px, py = _proj_uv_to_px(spec, u, v)
        d = _view_depth_m(spec, pts)
        ix = np.clip(np.round(px).astype(np.int32), 0, spec.width_px - 1)
        iy = np.clip(np.round(py).astype(np.int32), 0, spec.height_px - 1)
        in_vp = (px >= 0) & (px < spec.width_px) & (py >= 0) & (py < spec.height_px)
        vis |= in_vp & (d <= zbuf[iy, ix] + tol_m)
    return edges_m[vis]


def load_building_geometry() -> dict[str, dict[str, np.ndarray]]:
    """
    Load all building layer JSONs partitioned by semantic system: `arch`, `arch_env`, `concrete`, `steel`.
    Returns:
      {
        system: {
          "tris":  (M, 3, 3) float32 metres,
          "edges": (K, 2, 3) float32 metres,
        }
      }
    """
    buckets: dict[str, dict[str, list[np.ndarray]]] = {
        "arch": {"tris": [], "edges": []},
        "arch_env": {"tris": [], "edges": []},
        "concrete": {"tris": [], "edges": []},
        "steel": {"tris": [], "edges": []},
    }
    for lname in BUILDING_LAYERS:
        fpath = LAYERS_DIR / f"{lname}.json"
        if not fpath.is_file():
            continue
        data = json.loads(fpath.read_text(encoding="utf-8"))
        pos = np.asarray(data.get("opaque_pos", []), dtype=np.float32).reshape(-1, 3)
        c_v = int(data.get("concrete_verts", 0))
        s_v = int(data.get("steel_verts", 0))

        # Partition triangles strictly matching library-3d.js vertex layout
        if c_v > 0:
            buckets["concrete"]["tris"].append(pos[:c_v].reshape(-1, 3, 3))
        if s_v > 0:
            buckets["steel"]["tris"].append(pos[c_v : c_v + s_v].reshape(-1, 3, 3))
        if len(pos) > c_v + s_v:
            arch_tris = pos[c_v + s_v :].reshape(-1, 3, 3)
            buckets["arch"]["tris"].append(arch_tris)
            if lname in ENV_SHELL_LAYERS:
                buckets["arch_env"]["tris"].append(arch_tris)

        # Edge lists
        ed_all = np.asarray(data.get("edge_pos", []), dtype=np.float32).reshape(-1, 2, 3)
        ed_conc = np.asarray(data.get("concrete_edge_pos", []), dtype=np.float32).reshape(-1, 2, 3)
        if lname == "5b_Structural_Steel_Frame":
            if len(ed_all):
                buckets["steel"]["edges"].append(ed_all)
        else:
            if len(ed_conc):
                buckets["concrete"]["edges"].append(ed_conc)
            if len(ed_all):
                buckets["arch"]["edges"].append(ed_all)
                if lname in ENV_SHELL_LAYERS:
                    buckets["arch_env"]["edges"].append(ed_all)

    out: dict[str, dict[str, np.ndarray]] = {}
    for sys_name, b in buckets.items():
        tris = np.concatenate(b["tris"], axis=0) if b["tris"] else np.zeros((0, 3, 3), dtype=np.float32)
        edges = np.concatenate(b["edges"], axis=0) if b["edges"] else np.zeros((0, 2, 3), dtype=np.float32)
        out[sys_name] = {"tris": tris, "edges": edges}
    return out


def _dedup_and_project(spec: ViewSpec, segs_m: np.ndarray) -> list[tuple[float, float, float, float]]:
    """Project (N, 2, 3) metre segments onto sheet/crop pixels and deduplicate coincident segments."""
    if len(segs_m) == 0:
        return []
    u0, v0 = _world3_to_uv_ft(spec, segs_m[:, 0, 0], segs_m[:, 0, 1], segs_m[:, 0, 2])
    u1, v1 = _world3_to_uv_ft(spec, segs_m[:, 1, 0], segs_m[:, 1, 1], segs_m[:, 1, 2])
    x0, y0 = _proj_uv_to_px(spec, u0, v0)
    x1, y1 = _proj_uv_to_px(spec, u1, v1)

    if spec.crop_box is not None:
        cx0, cy0, cx1, cy1 = spec.crop_box
        x0 = x0 - cx0
        x1 = x1 - cx0
        y0 = y0 - cy0
        y1 = y1 - cy0
        out_w, out_h = cx1 - cx0, cy1 - cy0
    else:
        out_w, out_h = spec.width_px, spec.height_px

    # Discard degenerate (<0.35 px) or completely out-of-frame segments
    lens = np.hypot(x1 - x0, y1 - y0)
    in_bounds = (
        (lens >= 0.35)
        & (np.maximum(x0, x1) >= -20)
        & (np.minimum(x0, x1) <= out_w + 20)
        & (np.maximum(y0, y1) >= -20)
        & (np.minimum(y0, y1) <= out_h + 20)
    )
    x0, y0, x1, y1 = x0[in_bounds], y0[in_bounds], x1[in_bounds], y1[in_bounds]

    seen: set[tuple[int, int, int, int]] = set()
    lines: list[tuple[float, float, float, float]] = []
    for a, b, c, d in zip(x0.tolist(), y0.tolist(), x1.tolist(), y1.tolist()):
        ka, kb, kc, kd = round(a * 2), round(b * 2), round(c * 2), round(d * 2)
        key = (ka, kb, kc, kd) if (ka, kb) <= (kc, kd) else (kc, kd, ka, kb)
        if key in seen:
            continue
        seen.add(key)
        lines.append((round(a, 1), round(b, 1), round(c, 1), round(d, 1)))
    return lines


def _extract_view_layers(spec: ViewSpec, geom: dict[str, dict[str, np.ndarray]]) -> dict[str, dict[str, list[tuple[float, float, float, float]]]]:
    """Return {system: {'cut': [...], 'proj': [...]}} pixel line lists for `spec`."""
    out: dict[str, dict[str, list[tuple[float, float, float, float]]]] = {}

    # 1. Working Points & Radial Axes (`grid` overlay)
    grid_segs_ft: list[tuple[tuple[float, float, float], tuple[float, float, float]]] = []
    if spec.mode in ("plan_cut", "plan_proj"):
        z_g = spec.cut_val_m / FT_TO_M
        wp_rays = [
            (G.WP2, G.PT_A),
            (G.WP3, G.PT_B),
            (G.WP3, G.PT_C),
            (G.WP3, G.PT_D),
            (G.WP2, G.PT_E),
        ]
        for p0, p1 in wp_rays:
            grid_segs_ft.append(((p0[0], p0[1], z_g), (p1[0], p1[1], z_g)))
        for gy in G.GRID_Y.values():
            grid_segs_ft.append(((-135.0, gy, z_g), (70.0, gy, z_g)))
        grid_arr = np.asarray(grid_segs_ft, dtype=np.float32) * FT_TO_M
        out["grid"] = {"cut": [], "proj": _dedup_and_project(spec, grid_arr)}
    elif spec.mode in ("section_x", "section_y"):
        u_min, u_max = (-135.0, 75.0) if spec.mode == "section_y" else (-75.0, 100.0)
        for z_ft in (G.Z_L1_FT, G.Z_L2_FT, G.Z_REF_GALLERY_FT, G.Z_L3_FT, G.Z_FAN_CEIL_FT, G.Z_SCOOP_RIDGE_FT):
            if spec.mode == "section_x":
                grid_segs_ft.append(((0.0, u_min, z_ft), (0.0, u_max, z_ft)))
            else:
                grid_segs_ft.append(((u_min, 0.0, z_ft), (u_max, 0.0, z_ft)))
        grid_arr = np.asarray(grid_segs_ft, dtype=np.float32) * FT_TO_M
        out["grid"] = {"cut": [], "proj": _dedup_and_project(spec, grid_arr)}
    else:
        for z_ft in (G.Z_L1_FT, G.Z_L2_FT, G.Z_L3_FT, G.Z_SCOOP_RIDGE_FT):
            grid_segs_ft.append(((-135.0, -70.0, z_ft), (105.0, 105.0, z_ft)))
        grid_arr = np.asarray(grid_segs_ft, dtype=np.float32) * FT_TO_M
        out["grid"] = {"cut": [], "proj": _dedup_and_project(spec, grid_arr)}

    # 2. Architectural / Concrete / Steel systems
    is_elev = spec.mode in ("elev_east", "elev_west", "elev_south", "elev_north")
    zbuf = (
        _build_hlr_depth_buffer(spec, [geom["arch_env"]["tris"], geom["concrete"]["tris"]])
        if is_elev
        else None
    )
    for sys_name in ("arch", "concrete", "steel"):
        arch_src = geom["arch_env"] if (sys_name == "arch" and (spec.category == "structural" or is_elev)) else geom[sys_name]
        tris = arch_src["tris"]
        edges = arch_src["edges"]
        cut_segs = np.zeros((0, 2, 3), dtype=np.float32)
        proj_segs = np.zeros((0, 2, 3), dtype=np.float32)

        if spec.mode == "plan_cut":
            cut_segs = _slice_triangles_plane(tris, 2, spec.cut_val_m)
        elif spec.mode == "plan_proj":
            if len(edges):
                zm = edges[:, :, 2]
                mask = (zm[:, 0] >= spec.z_min_m) & (zm[:, 1] >= spec.z_min_m) & (zm[:, 0] <= spec.z_max_m) & (zm[:, 1] <= spec.z_max_m)
                proj_segs = edges[mask]
            if spec.cut_val_m != 0.0:
                cut_segs = _slice_triangles_plane(tris, 2, spec.cut_val_m)
        elif spec.mode == "section_x":
            cut_segs = _slice_triangles_plane(tris, 0, spec.cut_val_m)
            if len(edges) and sys_name in ("concrete", "steel"):
                xm = edges[:, :, 0]
                mask = (xm.min(axis=1) <= spec.cut_val_m + 3.0) & (xm.max(axis=1) >= spec.cut_val_m - spec.slab_half_m)
                proj_segs = edges[mask]
        elif spec.mode == "section_y":
            cut_segs = _slice_triangles_plane(tris, 1, spec.cut_val_m)
            if len(edges) and sys_name in ("concrete", "steel"):
                ym = edges[:, :, 1]
                mask = (ym.min(axis=1) <= spec.cut_val_m + spec.slab_half_m) & (ym.max(axis=1) >= spec.cut_val_m - 3.0)
                proj_segs = edges[mask]
        elif is_elev and len(edges):
            proj_segs = _filter_edges_hlr(spec, edges, zbuf) if (sys_name == "arch" and zbuf is not None) else edges

        out[sys_name] = {
            "cut": _dedup_and_project(spec, cut_segs),
            "proj": _dedup_and_project(spec, proj_segs),
        }
    return out


def _out_dims(spec: ViewSpec) -> tuple[int, int]:
    if spec.crop_box is not None:
        return spec.crop_box[2] - spec.crop_box[0], spec.crop_box[3] - spec.crop_box[1]
    return spec.width_px, spec.height_px


def _write_svg(spec: ViewSpec, layers_data: dict[str, dict[str, list[tuple[float, float, float, float]]]], svg_path: Path) -> None:
    ow, oh = _out_dims(spec)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {ow} {oh}" width="{ow}" height="{oh}">'
    ]
    for sys_name in ("grid", "arch", "concrete", "steel"):
        col = SYSTEM_COLORS[sys_name]
        cut_lines = layers_data[sys_name]["cut"]
        proj_lines = layers_data[sys_name]["proj"]
        parts.append(f'  <g data-layer="{sys_name}" fill="none" stroke="{col}" stroke-linecap="round">')
        if proj_lines:
            sw = 0.7 if sys_name == "grid" else (0.9 if spec.mode.startswith("elev_") else 0.75)
            op = 0.42 if sys_name == "grid" else (0.72 if spec.mode.startswith("elev_") or spec.mode == "plan_proj" else 0.50)
            d_proj = " ".join(f"M{a},{b}L{c},{d}" for a, b, c, d in proj_lines)
            parts.append(f'    <path d="{d_proj}" stroke-width="{sw}" stroke-opacity="{op}"/>')
        if cut_lines:
            sw = 1.9 if sys_name in ("concrete", "steel") else 1.5
            d_cut = " ".join(f"M{a},{b}L{c},{d}" for a, b, c, d in cut_lines)
            parts.append(f'    <path d="{d_cut}" stroke-width="{sw}" stroke-opacity="0.95"/>')
        parts.append("  </g>")
    parts.append("</svg>\n")
    svg_path.write_text("\n".join(parts), encoding="utf-8")


def _write_proof_png(spec: ViewSpec, layers_data: dict[str, dict[str, list[tuple[float, float, float, float]]]], png_path: Path) -> str:
    scan_path = DRAWINGS_DIR / spec.drawing_file
    ow, oh = _out_dims(spec)
    with Image.open(scan_path) as im:
        base = im.convert("RGB")
        if spec.crop_box is not None:
            base = base.crop(spec.crop_box)
            crop_out = CROPS_DIR / f"{spec.view_id}.jpg"
            base.save(crop_out, quality=93)
            drawing_rel = f"drawing_overlays/crops/{spec.view_id}.jpg"
        else:
            drawing_rel = f"drawings/{spec.drawing_file}"
        # Gently lift scan brightness slightly so RGB overlays read crisply
        arr = np.asarray(base, dtype=np.float32)
        arr = 255.0 - (255.0 - arr) * 0.68
        canvas = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).resize((ow * 2, oh * 2), Image.Resampling.BILINEAR)
    draw = ImageDraw.Draw(canvas, "RGBA")
    rgba_map = {
        "grid": (22, 163, 74, 145),
        "arch": (220, 38, 38, 210),
        "concrete": (2, 132, 199, 225),
        "steel": (234, 88, 12, 240),
    }
    for sys_name in ("grid", "arch", "concrete", "steel"):
        col = rgba_map[sys_name]
        for a, b, c, d in layers_data[sys_name]["proj"]:
            draw.line([(a * 2, b * 2), (c * 2, d * 2)], fill=(col[0], col[1], col[2], int(col[3] * 0.65)), width=2)
        for a, b, c, d in layers_data[sys_name]["cut"]:
            draw.line([(a * 2, b * 2), (c * 2, d * 2)], fill=col, width=4)
    # Compact legend banner at bottom-left
    draw.rectangle([12, oh * 2 - 42, min(ow * 2 - 12, 980), oh * 2 - 8], fill=(15, 23, 42, 225))
    draw.text(
        (22, oh * 2 - 33),
        f"{spec.sheet_label} | {spec.title}   [RED=Arch  BLUE=Concrete  ORANGE=Steel]",
        fill=(248, 250, 252, 255),
    )
    canvas.save(png_path, quality=92)
    return drawing_rel


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    PROOFS_DIR.mkdir(parents=True, exist_ok=True)
    CROPS_DIR.mkdir(parents=True, exist_ok=True)
    geom = load_building_geometry()
    print(
        "[load] tris:",
        {k: len(v["tris"]) for k, v in geom.items()},
        "edges:",
        {k: len(v["edges"]) for k, v in geom.items()},
    )

    manifest_items: list[dict] = []
    for spec in VIEW_SPECS:
        layers_data = _extract_view_layers(spec, geom)
        svg_path = OUT_DIR / f"{spec.view_id}.svg"
        proof_path = PROOFS_DIR / f"{spec.view_id}_proof.png"
        _write_svg(spec, layers_data, svg_path)
        drawing_rel = _write_proof_png(spec, layers_data, proof_path)
        ow, oh = _out_dims(spec)
        ox_eff = spec.origin_x - (spec.crop_box[0] if spec.crop_box else 0.0)
        oy_eff = spec.origin_y - (spec.crop_box[1] if spec.crop_box else 0.0)

        counts = {
            k: {"cut": len(layers_data[k]["cut"]), "proj": len(layers_data[k]["proj"])}
            for k in ("arch", "concrete", "steel")
        }
        print(
            f"[ok] {spec.view_id:12s} | arch={counts['arch']['cut']}/{counts['arch']['proj']} "
            f"conc={counts['concrete']['cut']}/{counts['concrete']['proj']} "
            f"steel={counts['steel']['cut']}/{counts['steel']['proj']} -> {svg_path.name}"
        )
        manifest_items.append(
            {
                "id": spec.view_id,
                "sheet": spec.sheet_label,
                "title": spec.title,
                "category": spec.category,
                "mode": spec.mode,
                "default_preset": spec.default_preset,
                "drawing": drawing_rel,
                "svg": f"drawing_overlays/{svg_path.name}",
                "proof": f"drawing_overlays/proofs/{proof_path.name}",
                "width": ow,
                "height": oh,
                "scale_x": spec.scale_x,
                "scale_y": spec.scale_y,
                "origin_x": ox_eff,
                "origin_y": oy_eff,
                "rot_deg": spec.rot_deg,
                "cam_preset": spec.cam_preset,
                "focus_note": spec.focus_note,
                "counts": counts,
            }
        )

    manifest_path = OUT_DIR / "manifest.json"
    manifest_path.write_text(json.dumps({"views": manifest_items}, indent=2) + "\n", encoding="utf-8")
    print(f"[done] Exported {len(manifest_items)} multi-layer overlays -> {manifest_path}")


if __name__ == "__main__":
    main()
