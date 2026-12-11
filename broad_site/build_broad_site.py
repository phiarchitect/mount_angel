#!/usr/bin/env python3
"""Master compiler for the Phase 2 Mount Angel Broad-Site GIS/LiDAR Scene Bundle.

Reads 1 m DOGAMI LiDAR DTM/DSM/CHM, 20 cm Oregon OSIP aerial, 1 m Esri ortho,
29 DOGAMI building footprints, and Marion County GIS roads purely read-only from
`phiarchitect/fabrica/projects/mount-angel-site` and outputs a self-contained,
fast-loading scene bundle under `broad_site/scene/` (~7–9 MB total) consumed by:
  - Blender 5.2 Cycles (`scripts/render_blender_cycles.py --site-mode broad_lidar`)
  - Interactive WebGL2 broad-site viewer
  - Automated Colab L4 render dispatch (`scripts/colab_dispatch.py`)

Usage:
    /home/phi/PROJECTS/phi-WORKS/ingetrazo/.venv/bin/python broad_site/build_broad_site.py
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

REPO_ROOT = Path(__file__).resolve().parent.parent
INGETRAZO_ROOT = Path("/home/phi/PROJECTS/phi-WORKS/ingetrazo")
for p in (str(REPO_ROOT), str(REPO_ROOT / "src"), str(INGETRAZO_ROOT), str(INGETRAZO_ROOT / "scripts")):
    if p not in sys.path:
        sys.path.insert(0, p)

from broad_site.broad_trees import build_broad_trees_catalog
from broad_site.campus_buildings import build_broad_site_architectural_groups
from broad_site.geodesy import (
    DATUM_LIBRARY_UTM10N,
    DEFAULT_FABRICA_SITE_DIR,
    REF_NORTH_CW_DEG,
    Z_ORIGIN_NAVD88_M,
    Z_VALLEY_FLOOR_LIB_M,
    BroadSiteGIS,
)
from broad_site.terrain_valley import build_butte_and_valley_meshes


def _audit_solids(scene) -> dict[str, dict[str, int]]:
    """Verify watertight 2-manifold topology across compiled architectural groups."""
    from core.solids import solid_report

    out: dict[str, dict[str, int]] = {}
    for grp in scene.groups:
        open_edges = 0
        shared_edges = 0
        for e in grp.mesh.edges:
            n_faces = sum(1 for f in e.faces if not getattr(f, "interior", False))
            if n_faces < 2:
                open_edges += 1
            elif n_faces > 2:
                shared_edges += 1
        is_solid, _vol = solid_report(grp.mesh)
        out[grp.name] = {
            "faces": len(grp.mesh.faces),
            "is_solid": int(bool(is_solid)),
            "open": open_edges,
            "shared": shared_edges,
            "unpaired": open_edges + shared_edges,
        }
    return out


def build_broad_site_bundle(
    fabrica_site_dir: Path = DEFAULT_FABRICA_SITE_DIR,
    out_dir: Path = REPO_ROOT / "broad_site" / "scene",
    *,
    export_igz: bool = False,
) -> dict:
    """Compile all Phase 2 broad-site meshes, buildings, roads, orthos, and trees."""
    t0 = time.perf_counter()
    from core.scene import Scene
    from ingetrazo_3d.build_ingetrazo_library import _extract_mesh_buffers

    out_dir.mkdir(parents=True, exist_ok=True)
    layers_dir = out_dir / "layers"
    layers_dir.mkdir(parents=True, exist_ok=True)

    gis = BroadSiteGIS(site_dir=fabrica_site_dir)

    # 1. 1 m DOGAMI LiDAR Butte Terrain + Seamless 18 km Willamette Valley Apron + Ortho JPEGs
    terrain_info = build_butte_and_valley_meshes(gis, out_dir)
    print(
        f"[terrain] Butte {terrain_info['butte_quads']:,} quads + "
        f"18 km Valley Apron {terrain_info['apron_quads']:,} quads | "
        f"OSIP {terrain_info['osip_kb']} KB, Esri {terrain_info['esri_kb']} KB"
    )

    # 2. Library Sitework + Draped Roads/Walks/Track + All 29 Campus & Valley Buildings
    sc = Scene()
    arch_info = build_broad_site_architectural_groups(sc, gis)
    solids_audit = _audit_solids(sc)
    print(
        f"[buildings] {arch_info['total_dogami_buildings']} DOGAMI footprints -> "
        f"{arch_info['tier_counts']} | solids={solids_audit}"
    )

    layer_manifest = []
    for grp in sc.groups:
        bufs = _extract_mesh_buffers(grp.mesh, skip_web_instanced=False, extract_edges=False)
        payload = {"name": grp.name, **bufs, "instances": {}}
        lfile = layers_dir / f"{grp.name}.json"
        lfile.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
        tris = (len(bufs["opaque_pos"]) + len(bufs["trans_pos"])) // 9
        layer_manifest.append(
            {
                "name": grp.name,
                "file": f"layers/{lfile.name}",
                "tris": tris,
                "bytes": lfile.stat().st_size,
            }
        )
        print(f"  [layer] {grp.name:28s} {tris:7,} tris  ({lfile.stat().st_size / 1024:7.1f} KB)")

    if export_igz:
        from formats.igz import save_scene

        igz_path = out_dir.parent / "mount_angel_broad_arch.igz"
        save_scene(sc, igz_path)
        print(f"[igz] Saved {igz_path} ({igz_path.stat().st_size / 1024:.1f} KB)")

    # 3. 3-Ring Hybrid Hero Specimen + 1 m DOGAMI LiDAR CHM Forest (~950-1050 trees)
    trees_path = out_dir / "broad_trees_meta.json"
    trees_summary = build_broad_trees_catalog(gis, trees_path, max_lidar_trees=1000)
    print(
        f"[trees] {trees_summary['total']} total ({trees_summary['hero_specimens']} hero + "
        f"{trees_summary['lidar_chm']} LiDAR, suppressed {trees_summary['suppressed_duplicates']} dups) | "
        f"species={trees_summary['by_species']} | lod={trees_summary['by_lod']}"
    )

    # 4. Write Master Manifest (`broad_site/scene/broad_site_manifest.json`)
    manifest = {
        "schema": "mount-angel-broad-site-v1",
        "units": "metres",
        "origin": "Working Point #3 on Level 3 Finished Floor (Ref-North 26.81 deg CW)",
        "geodesy": {
            "datum_library_utm10n": list(DATUM_LIBRARY_UTM10N),
            "ref_north_cw_deg": REF_NORTH_CW_DEG,
            "z_origin_navd88_m": Z_ORIGIN_NAVD88_M,
            "z_valley_floor_lib_m": round(Z_VALLEY_FLOOR_LIB_M, 3),
        },
        "terrain": {
            "butte_npz": "terrain_butte.npz",
            "apron_npz": "terrain_valley_apron.npz",
            "osip_tex": "textures/campus_osip_20cm_ortho.jpg",
            "esri_tex": "textures/mount_angel_ortho_1m.jpg",
            "stats": terrain_info,
        },
        "layers": layer_manifest,
        "trees_meta": "broad_trees_meta.json",
        "trees_summary": trees_summary,
        "buildings_summary": {
            "total": arch_info["total_dogami_buildings"],
            "tier_counts": arch_info["tier_counts"],
            "road_stats": arch_info["road_stats"],
            "solids_audit": solids_audit,
        },
        "campus_catalog": arch_info["catalog"],
        "build_sec": round(time.perf_counter() - t0, 2),
    }
    manifest_path = out_dir / "broad_site_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"[done] Built {manifest_path} in {manifest['build_sec']:.2f}s")
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description="Compile Mount Angel Phase 2 Broad-Site GIS/LiDAR bundle.")
    parser.add_argument(
        "--fabrica-site-dir",
        type=Path,
        default=DEFAULT_FABRICA_SITE_DIR,
        help="Read-only path to fabrica/projects/mount-angel-site",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=REPO_ROOT / "broad_site" / "scene",
        help="Output bundle directory",
    )
    parser.add_argument("--export-igz", action="store_true", help="Also emit IngeTrazo .igz snapshot")
    args = parser.parse_args()
    build_broad_site_bundle(args.fabrica_site_dir, args.out_dir, export_igz=args.export_igz)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
