#!/usr/bin/env python3
"""
Compact WebGL2 Broad-Site Packet Exporter for `docsrc/_extra/broad-site-3d.html`.

Downsamples the compiled Phase 2 broad-site LiDAR Butte + 18 km Valley Apron +
29 buildings + 1,039 trees into a fast, web-friendly packet (~1.5 MB total) under
`docsrc/_extra/overlays/broad_site/` so the interactive browser explorer can
display the real Mount Angel Butte, seamless Willamette Valley horizon transition,
and Alvar Aalto's Library at 60 fps.
"""

from __future__ import annotations

import json
import struct
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent
for _p in (str(REPO_ROOT), str(REPO_ROOT / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)


def _compute_vertex_normals(verts: np.ndarray, quads: np.ndarray) -> np.ndarray:
    """Fast area-weighted smooth vertex normals for a quad mesh."""
    v0 = verts[quads[:, 0]]
    v1 = verts[quads[:, 1]]
    v2 = verts[quads[:, 2]]
    v3 = verts[quads[:, 3]]
    fn = np.cross(v2 - v0, v3 - v1)
    nrm = np.zeros_like(verts, dtype=np.float64)
    for k in range(4):
        np.add.at(nrm, quads[:, k], fn)
    lens = np.linalg.norm(nrm, axis=1, keepdims=True)
    nrm = np.where(lens > 1e-8, nrm / np.maximum(lens, 1e-8), np.array([0.0, 0.0, 1.0]))
    return nrm.astype(np.float32)


def _stride_butte_grid(
    verts: np.ndarray,
    uv_esri: np.ndarray,
    uv_osip: np.ndarray,
    osip_w: np.ndarray,
    ny: int,
    nx: int,
    step: int = 3,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Subsample the structured Butte grid while keeping exact perimeter vertices."""
    ys = list(range(0, ny - 1, step)) + [ny - 1]
    xs = list(range(0, nx - 1, step)) + [nx - 1]
    ny2, nx2 = len(ys), len(xs)
    idx = np.array([[j * nx + i for i in xs] for j in ys], dtype=np.int32).ravel()

    v2 = verts[idx].astype(np.float32)
    ue2 = uv_esri[idx].astype(np.float32)
    uo2 = uv_osip[idx].astype(np.float32)
    ow2 = osip_w[idx].astype(np.float32)

    jj, ii = np.meshgrid(np.arange(ny2 - 1, dtype=np.int32), np.arange(nx2 - 1, dtype=np.int32), indexing="ij")
    v00 = jj * nx2 + ii
    v10 = jj * nx2 + (ii + 1)
    v11 = (jj + 1) * nx2 + (ii + 1)
    v01 = (jj + 1) * nx2 + ii
    quads = np.stack([v00, v10, v11, v01], axis=-1).reshape(-1, 4).astype(np.int32)
    return v2, quads, ue2, uo2, ow2


def export_web_broad_site(
    broad_scene_dir: Path = REPO_ROOT / "broad_site" / "scene",
    out_dir: Path = REPO_ROOT / "docsrc" / "_extra" / "overlays" / "broad_site",
) -> dict:
    """Compile compact binary + JSON broad-site assets for WebGL2 interactive viewing."""
    t0 = time.perf_counter()
    manifest_in = json.loads((broad_scene_dir / "broad_site_manifest.json").read_text(encoding="utf-8"))
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. Butte Terrain Binary Packet (decimated ~9,200 quads -> ~18,400 tris, interleaved floats + uint32 indices)
    butte = np.load(broad_scene_dir / "terrain_butte.npz")
    ny, nx = manifest_in["terrain"]["stats"]["butte_grid_shape"]
    b_v, b_q, b_ue, b_uo, b_ow = _stride_butte_grid(
        butte["verts"], butte["uv_esri"], butte["uv_osip"], butte["osip_weight"], ny, nx, step=3
    )
    b_n = _compute_vertex_normals(b_v, b_q)
    b_tris = np.concatenate([b_q[:, [0, 1, 2]], b_q[:, [0, 2, 3]]], axis=0).astype(np.uint32)
    # Interleaved: pos(3) + nrm(3) + uv_esri(2) + uv_osip(2) + osip_w(1) = 11 float32/vert
    b_inter = np.concatenate([b_v, b_n, b_ue, b_uo, b_ow[:, None]], axis=1).astype(np.float32)
    butte_bin = out_dir / "butte_terrain.bin"
    with open(butte_bin, "wb") as fh:
        fh.write(struct.pack("<II", len(b_v), len(b_tris) * 3))
        fh.write(b_inter.tobytes())
        fh.write(b_tris.ravel().tobytes())

    # 2. 18 km Willamette Valley Apron Binary Packet (subsampled azimuthally by 4x -> ~5,200 quads)
    apron = np.load(broad_scene_dir / "terrain_valley_apron.npz")
    a_v_full = apron["verts"]
    a_rgb_full = apron["edge_rgb"]
    a_t_full = apron["ring_t"]
    # Recover rings from ring_t transitions
    uniq_t = np.unique(np.round(a_t_full, 6))
    n_rings_v = len(uniq_t)
    n_perim = len(a_v_full) // n_rings_v
    step_p = 4
    p_idx = np.arange(0, n_perim, step_p, dtype=np.int32)
    n_p2 = len(p_idx)

    av_list, argb_list, at_list = [], [], []
    for k in range(n_rings_v):
        base = k * n_perim
        av_list.append(a_v_full[base + p_idx])
        argb_list.append(a_rgb_full[base + p_idx])
        at_list.append(a_t_full[base + p_idx])
    a_v = np.concatenate(av_list, axis=0).astype(np.float32)
    a_rgb = np.concatenate(argb_list, axis=0).astype(np.float32)
    a_t = np.concatenate(at_list, axis=0).astype(np.float32)

    q_list = []
    ir = np.arange(n_p2, dtype=np.int32)
    irn = (ir + 1) % n_p2
    for k in range(n_rings_v - 1):
        b0, b1 = k * n_p2, (k + 1) * n_p2
        q_list.append(np.stack([b0 + ir, b1 + ir, b1 + irn, b0 + irn], axis=-1))
    a_q = np.concatenate(q_list, axis=0).astype(np.int32)
    a_n = _compute_vertex_normals(a_v, a_q)
    a_tris = np.concatenate([a_q[:, [0, 1, 2]], a_q[:, [0, 2, 3]]], axis=0).astype(np.uint32)
    # Interleaved: pos(3) + nrm(3) + rgb(3) + ring_t(1) = 10 float32/vert
    a_inter = np.concatenate([a_v, a_n, a_rgb, a_t[:, None]], axis=1).astype(np.float32)
    apron_bin = out_dir / "valley_apron.bin"
    with open(apron_bin, "wb") as fh:
        fh.write(struct.pack("<II", len(a_v), len(a_tris) * 3))
        fh.write(a_inter.tobytes())
        fh.write(a_tris.ravel().tobytes())

    # 3. Compact Web Ortho JPEGs (1024px Esri + 1536px OSIP -> ~350 KB total)
    for src_name, dst_name, max_dim in (
        ("campus_osip_20cm_ortho.jpg", "osip_web.jpg", 1536),
        ("mount_angel_ortho_1m.jpg", "esri_web.jpg", 1024),
    ):
        with Image.open(broad_scene_dir / "textures" / src_name) as im:
            im = im.convert("RGB")
            im.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)
            im.save(out_dir / dst_name, format="JPEG", quality=84, optimize=True)

    # 4. Pack all 3 Broad-Site Architectural Layers (`1a`, `1b`, `1c`) into one binary triangle soup!
    #    Interleaved per vertex: pos(3) + nrm(3) + rgba(4) = 10 float32 -> fast 1-draw-call WebGL2!
    pos_all: list[np.ndarray] = []
    nrm_all: list[np.ndarray] = []
    col_all: list[np.ndarray] = []
    for lmeta in manifest_in["layers"]:
        ldata = json.loads((broad_scene_dir / lmeta["file"]).read_text(encoding="utf-8"))
        for prefix in ("opaque", "trans"):
            p = ldata.get(f"{prefix}_pos", [])
            if not p:
                continue
            pos_all.append(np.asarray(p, dtype=np.float32).reshape(-1, 3))
            nrm_all.append(np.asarray(ldata[f"{prefix}_nrm"], dtype=np.float32).reshape(-1, 3))
            col_all.append(np.asarray(ldata[f"{prefix}_col"], dtype=np.float32).reshape(-1, 4))

    # Also pack the complete Alvar Aalto Library shell & structure (Layers 2..7 from docs/overlays/scene)
    lib_manifest_path = REPO_ROOT / "docs" / "overlays" / "library_3d_scene.json"
    if lib_manifest_path.is_file():
        lib_man = json.loads(lib_manifest_path.read_text(encoding="utf-8"))
        keep_lib = {
            "2_Level_1_Base",
            "3_Level_2_Middle",
            "4_Level_3_Reading_Room",
            "5_Structural_Frame",
            "6_Envelope_And_South_Wing",
            "7_Roof_And_Daylight_Scoop",
        }
        for lm in lib_man.get("layers", []):
            if lm["name"] not in keep_lib:
                continue
            ldata = json.loads((REPO_ROOT / "docs" / "overlays" / lm["file"]).read_text(encoding="utf-8"))
            for prefix in ("opaque", "trans"):
                p = ldata.get(f"{prefix}_pos", [])
                if not p:
                    continue
                pos_all.append(np.asarray(p, dtype=np.float32).reshape(-1, 3))
                nrm_all.append(np.asarray(ldata[f"{prefix}_nrm"], dtype=np.float32).reshape(-1, 3))
                col_all.append(np.asarray(ldata[f"{prefix}_col"], dtype=np.float32).reshape(-1, 4))

    arch_v = np.concatenate([np.concatenate(pos_all), np.concatenate(nrm_all), np.concatenate(col_all)], axis=1).astype(
        np.float32
    )
    arch_bin = out_dir / "campus_arch.bin"
    with open(arch_bin, "wb") as fh:
        fh.write(struct.pack("<I", len(arch_v)))
        fh.write(arch_v.tobytes())

    # 5. Compact 1,039-tree instancing array (x, y, z, r_m, h_m, species_id)
    trees_meta = json.loads((broad_scene_dir / "broad_trees_meta.json").read_text(encoding="utf-8"))
    sp_to_id = {"giant_sequoia": 0, "cedar_lebanon": 1, "copper_beech": 2, "oak": 3, "douglas_fir": 4}
    t_rows = [
        [
            round(float(tr["x_m"]), 2),
            round(float(tr["y_m"]), 2),
            round(float(tr["z_m"]), 2),
            round(float(tr["r_ft"]) * 0.3048, 2),
            round(float(tr["h_ft"]) * 0.3048, 2),
            sp_to_id.get(tr["species"], 4),
        ]
        for tr in trees_meta["trees"]
    ]
    trees_json = out_dir / "broad_trees_web.json"
    trees_json.write_text(json.dumps({"species": list(sp_to_id.keys()), "trees": t_rows}, separators=(",", ":")))

    web_manifest = {
        "schema": "mountangel_broad_site_web_v1",
        "butte_bin": "butte_terrain.bin",
        "apron_bin": "valley_apron.bin",
        "arch_bin": "campus_arch.bin",
        "trees_json": "broad_trees_web.json",
        "osip_jpg": "osip_web.jpg",
        "esri_jpg": "esri_web.jpg",
        "counts": {
            "butte_tris": len(b_tris),
            "apron_tris": len(a_tris),
            "arch_tris": len(arch_v) // 3,
            "trees": len(t_rows),
        },
        "bytes": {
            "butte_bin": butte_bin.stat().st_size,
            "apron_bin": apron_bin.stat().st_size,
            "arch_bin": arch_bin.stat().st_size,
            "trees_json": trees_json.stat().st_size,
            "osip_jpg": (out_dir / "osip_web.jpg").stat().st_size,
            "esri_jpg": (out_dir / "esri_web.jpg").stat().st_size,
        },
    }
    (out_dir / "manifest.json").write_text(json.dumps(web_manifest, indent=2) + "\n", encoding="utf-8")
    total_mb = sum(web_manifest["bytes"].values()) / (1024 * 1024)
    print(
        f"[web-export] {out_dir} -> {web_manifest['counts']} | {total_mb:.2f} MB total "
        f"in {time.perf_counter() - t0:.2f}s"
    )
    return web_manifest


if __name__ == "__main__":
    export_web_broad_site()
