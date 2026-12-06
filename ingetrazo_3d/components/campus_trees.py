"""
Mount Angel Abbey Hilltop Monumental Campus Trees (Layer 9: `9_Campus_Trees`).

Hybrid C + B + D Architectural Tree Pipeline calibrated directly to the
Reference-North zoom-19 satellite ortho-aerial (`mount_angel_abbey_ortho_z19.png`),
archival Sheet 02-A2 ("Preserve Existing Trees"), and `campus_quad_aerial.jpg`:

  - **WebGL2 `Solid` mode (Approach C)**: 4 hardware-instanced isotropic canonical
    species prototypes (`tree_c_{giant_sequoia,cedar_lebanon,copper_beech,oak}`)
    using alpha-cutout botanical sprig cards sampling one shared `1024x1024`
    `docs/overlays/scene/textures/foliage_atlas.webp` with dappled solar shadows.
  - **WebGL2 `Ghost` mode (Approach B)** & **Native IngeTrazo `.igz`/`.obj`**:
    4 hardware-instanced museum frosted-celadon contour-wafer maquette prototypes
    (`tree_b_{...}`) anchored on turned-walnut architectural spines — 100% closed
    2-manifold solids (`unpaired = 0`) with zero textures required.
  - **Blender 5.2 Cycles Hero / Video Renders (Approach D)**:
    `build_campus_trees_metadata()` exports the 52 surveyed tree transforms to
    `docs/overlays/scene/campus_trees_meta.json` (~5.5 KB) so Cycles swaps them
    automatically for 8 linked-datablock botanical hero variants.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from .primitives import add_tri, create_scene_group, m_ft, mark_web_instance, xy_m
from .site_terrain import natural_hillside_z_m
from .tree_prototypes import (
    SPECIES_CANONICAL_HR,
    SPECIES_LIST,
    TreeMeshData,
    build_approach_b_prototype,
)


@dataclass(frozen=True)
class TreeSpec:
    x_ft: float
    y_ft: float
    height_ft: float
    radius_ft: float
    species: str  # "cedar_lebanon" | "giant_sequoia" | "copper_beech" | "oak"
    note: str = ""


def hash_seed(x_ft: float, y_ft: float) -> float:
    """Deterministic pseudo-random phase in [0, 2*pi) from trunk coordinates."""
    v = math.sin(x_ft * 12.9898 + y_ft * 78.233) * 43758.5453
    return (v - math.floor(v)) * 2.0 * math.pi


# =============================================================================
# SURVEYED MOUNT ANGEL ABBEY CAMPUS TREE CATALOG (WP #3 FEET)
# =============================================================================
# Verified against the 25-ft Reference-North ortho-aerial maps, Sheet 02-A2,
# and `docs/photos/campus_quad_aerial.jpg` (spring deciduous vs evergreen ID).

CAMPUS_TREES: tuple[TreeSpec, ...] = (
    # --- A. ICONIC CEDARS OF LEBANON (*Cedrus libani*) — Silvery Blue-Sage Spreading Crowns ---
    TreeSpec(-18.0, -116.0, 68.0, 26.0, "cedar_lebanon", "Library South Lawn West Cedar of Lebanon"),
    TreeSpec(38.0, -112.0, 78.0, 32.0, "cedar_lebanon", "Library South Lawn Monumental Cedar of Lebanon"),
    TreeSpec(150.0, -56.0, 74.0, 23.0, "cedar_lebanon", "Aquinas SW Historic Cedar of Lebanon"),
    TreeSpec(34.0, -285.0, 82.0, 29.0, "cedar_lebanon", "South-Central Quad Monumental Cedar of Lebanon"),
    TreeSpec(-56.0, -298.0, 72.0, 24.0, "cedar_lebanon", "SW Crescent Walk Cedar of Lebanon"),
    TreeSpec(-24.0, -268.0, 54.0, 16.0, "cedar_lebanon", "SW Quad Companion Cedar of Lebanon"),

    # --- B. SOUTH QUAD 100-FT GIANT SEQUOIA CATHEDRAL WALL (Retreat Center / South Rim) ---
    TreeSpec(-98.0, -342.0, 96.0, 22.0, "giant_sequoia", "SW Crescent Giant Sequoia"),
    TreeSpec(-38.0, -365.0, 100.0, 24.0, "giant_sequoia", "South Quad Sequoia #1"),
    TreeSpec(-8.0, -369.0, 106.0, 23.0, "giant_sequoia", "South Quad Sequoia #2"),
    TreeSpec(32.0, -366.0, 112.0, 25.0, "giant_sequoia", "South Quad Sequoia #3 (Tallest)"),
    TreeSpec(74.0, -368.0, 108.0, 25.0, "giant_sequoia", "South Quad Sequoia #4"),
    TreeSpec(115.0, -366.0, 104.0, 24.0, "giant_sequoia", "South Quad Sequoia #5"),
    TreeSpec(150.0, -366.0, 100.0, 24.0, "giant_sequoia", "South Quad Sequoia #6"),
    TreeSpec(178.0, -368.0, 95.0, 21.0, "giant_sequoia", "South Quad Sequoia #7"),

    # --- C. SHEET 02-A2 PRESERVED LIBRARY-AQUINAS EVERGREEN GROVE ---
    TreeSpec(102.0, -24.0, 96.0, 21.0, "giant_sequoia", "Sheet 02-A2 Preserved Grove North Conifer"),
    TreeSpec(126.0, -34.0, 84.0, 18.0, "giant_sequoia", "Sheet 02-A2 Preserved Grove East Conifer"),
    TreeSpec(88.0, -48.0, 58.0, 14.0, "giant_sequoia", "Sheet 02-A2 Preserved Grove South Conifer"),

    # --- D. ABBEY CHURCH, BELL TOWER & EAST MONASTERY BACKDROP SEQUOIA SPIRES ---
    TreeSpec(516.0, -268.0, 114.0, 28.0, "giant_sequoia", "East Monastery Giant Sequoia Spire #1"),
    TreeSpec(476.0, -312.0, 108.0, 24.0, "giant_sequoia", "East Monastery Giant Sequoia Spire #2"),
    TreeSpec(496.0, -346.0, 102.0, 23.0, "giant_sequoia", "East Monastery Giant Sequoia Spire #3"),
    TreeSpec(538.0, -322.0, 108.0, 25.0, "giant_sequoia", "East Monastery Giant Sequoia Spire #4"),
    TreeSpec(492.0, -396.0, 96.0, 23.0, "giant_sequoia", "SE Bluff Giant Sequoia"),
    TreeSpec(524.0, -110.0, 96.0, 24.0, "giant_sequoia", "NE Monastery Backdrop Conifer"),
    TreeSpec(502.0, -184.0, 86.0, 20.0, "giant_sequoia", "East Apse Garden Conifer"),
    TreeSpec(382.0, -388.0, 88.0, 21.0, "giant_sequoia", "Retreat-Monastery Framing Conifer"),

    # --- E. WEST BLUFF, POST-KNOX & DAMIAN CENTER MONUMENTAL CONIFERS ---
    TreeSpec(-252.0, 38.0, 90.0, 23.0, "giant_sequoia", "Post-Knox / Anselm Courtyard Conifer"),
    TreeSpec(-136.0, 82.0, 82.0, 19.0, "giant_sequoia", "Post-Knox NE Bluff Conifer"),
    TreeSpec(-216.0, 114.0, 94.0, 24.0, "giant_sequoia", "North Abbey Drive West Bluff Sequoia"),
    TreeSpec(-392.0, -88.0, 78.0, 20.0, "giant_sequoia", "NW Quad Gateway Conifer"),
    TreeSpec(-496.0, -162.0, 96.0, 22.0, "giant_sequoia", "Damian Center NW Giant Sequoia"),
    TreeSpec(-496.0, -238.0, 88.0, 21.0, "giant_sequoia", "Damian Center SW Giant Sequoia"),

    # --- F. TWO ICONIC QUAD COPPER BEECHES (*Fagus sylvatica* 'Purpurea') ---
    TreeSpec(148.0, -142.0, 74.0, 30.0, "copper_beech", "North Quad Grand Copper Beech"),
    TreeSpec(116.0, -276.0, 62.0, 20.0, "copper_beech", "South Quad Specimen Copper Beech"),

    # --- G. QUAD & PERIMETER SPECIMEN DECIDUOUS OAKS / MAPLES (Verified via Spring Aerial) ---
    TreeSpec(-92.0, -138.0, 54.0, 21.0, "oak", "Anselm-Library SW Quad Specimen Oak"),
    TreeSpec(-122.0, -104.0, 48.0, 18.0, "oak", "Anselm East Wing Courtyard Oak"),
    TreeSpec(-84.0, -252.0, 56.0, 20.0, "oak", "SW Crescent Walk Specimen Oak"),
    TreeSpec(232.0, -108.0, 58.0, 20.0, "oak", "Abbey Church NW Forecourt Oak"),
    TreeSpec(228.0, -280.0, 52.0, 18.0, "oak", "Abbey Church SW Forecourt Oak"),
    TreeSpec(232.0, -322.0, 48.0, 16.0, "oak", "Abbey Church SW Companion Maple"),
    TreeSpec(-268.0, -148.0, 56.0, 21.0, "oak", "Anselm Hall South Lawn Oak"),
    TreeSpec(-292.0, -268.0, 48.0, 18.0, "oak", "SW Quad Specimen Oak West"),
    TreeSpec(-268.0, -284.0, 44.0, 15.0, "oak", "SW Quad Specimen Oak East"),
    TreeSpec(-370.0, -28.0, 60.0, 23.0, "oak", "Anselm NW Arrival Oak"),
    TreeSpec(-460.0, -76.0, 56.0, 21.0, "oak", "Damian North Arrival Oak"),
    TreeSpec(-425.0, -356.0, 58.0, 23.0, "oak", "SW Bluff Annunciation Oak"),
    TreeSpec(-336.0, 112.0, 62.0, 23.0, "oak", "NW Bluff Roadway Oak"),

    # --- H. FAR NORTH BLUFF MARGIN FRAMING (Keeping Library North View Corridor 100% Open) ---
    TreeSpec(-355.0, 194.0, 86.0, 22.0, "giant_sequoia", "Far NW Bluff Rim Conifer"),
    TreeSpec(-265.0, 196.0, 92.0, 23.0, "giant_sequoia", "NW Bluff Rim Conifer"),
    TreeSpec(-185.0, 196.0, 80.0, 21.0, "oak", "NW Bluff Rim Broadleaf"),
    TreeSpec(255.0, 166.0, 86.0, 22.0, "giant_sequoia", "NE Bluff Rim Conifer"),
    TreeSpec(355.0, 162.0, 88.0, 23.0, "giant_sequoia", "NE Bluff Rim Conifer East"),
    TreeSpec(455.0, 154.0, 82.0, 22.0, "oak", "Far NE Bluff Rim Broadleaf"),
)


def tree_instance_transform(spec: TreeSpec) -> tuple[float, float, float, float, float, float, float]:
    """
    Compute canonical isotropic world transform `(tx_m, ty_m, tz_m, rot_rad, rx_m, ry_m, sz_m)`
    for a surveyed `TreeSpec`.
    """
    tx, ty = xy_m((spec.x_ft, spec.y_ft))
    tz = natural_hillside_z_m(spec.x_ft, spec.y_ft)
    sd = hash_seed(spec.x_ft, spec.y_ft)
    rx = m_ft(spec.radius_ft)
    ry = rx * (0.94 + 0.12 * math.sin(sd * 3.1))
    sz = m_ft(spec.height_ft) / SPECIES_CANONICAL_HR[spec.species]
    return (tx, ty, tz, sd, rx, ry, sz)


def build_campus_trees_metadata() -> list[dict]:
    """Export compact JSON-serializable catalog of all 52 surveyed trees for Blender Cycles Approach D."""
    records: list[dict] = []
    for idx, spec in enumerate(CAMPUS_TREES):
        tx, ty, tz, sd, rx, ry, sz = tree_instance_transform(spec)
        records.append(
            {
                "id": idx,
                "species": spec.species,
                "x_ft": spec.x_ft,
                "y_ft": spec.y_ft,
                "h_ft": spec.height_ft,
                "r_ft": spec.radius_ft,
                "x_m": round(tx, 4),
                "y_m": round(ty, 4),
                "z_m": round(tz, 4),
                "rot_rad": round(sd, 5),
                "sx": round(rx, 4),
                "sy": round(ry, 4),
                "sz": round(sz, 4),
                "variant": idx % 2,
                "note": spec.note,
            }
        )
    return records


def _stamp_closed_tree_into_ingetrazo(
    mesh,
    proto: TreeMeshData,
    tx: float,
    ty: float,
    tz: float,
    rot: float,
    sx: float,
    sy: float,
    sz: float,
) -> None:
    """
    Stamp a closed 2-manifold Approach B prototype into the native IngeTrazo `.igz`/`.obj`
    mesh with world transforms so CAD exports remain 100% watertight (`unpaired = 0`).
    """
    cr, sr = math.cos(rot), math.sin(rot)
    pos = proto.pos
    col = proto.col
    n_tris = proto.tri_count

    for t in range(n_tris):
        pi = t * 9
        ci = t * 12
        pts = []
        for v in range(3):
            lx = pos[pi + v * 3] * sx
            ly = pos[pi + v * 3 + 1] * sy
            lz = pos[pi + v * 3 + 2] * sz
            wx = tx + cr * lx - sr * ly
            wy = ty + sr * lx + cr * ly
            wz = tz + lz
            pts.append((wx, wy, wz))
        rgb = (
            round(col[ci], 3),
            round(col[ci + 1], 3),
            round(col[ci + 2], 3),
        )
        add_tri(mesh, pts[0], pts[1], pts[2], {"color": rgb, "roughness": 0.85, "metallic": 0.02})


def build_campus_trees(scene):
    """
    Build Layer 9 (`9_Campus_Trees`):
      - Native IngeTrazo `.igz`/`.obj`: watertight Approach B contour-wafer maquettes (tagged `web_instanced=True`)
      - WebGL2 JSON: paired hardware-instanced Approach C (`tree_c_*`, Solid) + Approach B (`tree_b_*`, Ghost)
    """
    grp = create_scene_group(scene, "9_Campus_Trees")
    mesh = grp.mesh

    # Cache closed 2-manifold Approach B prototypes once per species
    proto_b = {sp: build_approach_b_prototype(sp) for sp in SPECIES_LIST}

    for spec in CAMPUS_TREES:
        tx, ty, tz, rot, rx, ry, sz = tree_instance_transform(spec)
        start_idx = len(mesh.faces)
        _stamp_closed_tree_into_ingetrazo(mesh, proto_b[spec.species], tx, ty, tz, rot, rx, ry, sz)

        # Register BOTH WebGL2 modes as zero-overhead hardware instances:
        #   1. `tree_b_<species>` marks the native `.igz` faces `web_instanced=True` (Ghost mode maquette)
        #   2. `tree_c_<species>` registers the paired alpha-cutout botanical sprig instance (Solid mode)
        mark_web_instance(mesh, start_idx, f"tree_b_{spec.species}", tx, ty, tz, rot, rx, ry, sz)
        mark_web_instance(mesh, len(mesh.faces), f"tree_c_{spec.species}", tx, ty, tz, rot, rx, ry, sz)

    return grp
