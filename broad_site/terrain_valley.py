"""1 m DOGAMI LiDAR Butte Terrain & Seamless 18 km Willamette Valley Apron Generator.

Generates a 100% crack-free, single-surface 3-zone terrain representation in
Library Reference-North metres (`WP #3 = (0, 0, 0)`, Level 3 FFE = `0.00 m`):

1. **Butte LiDAR Mesh (`terrain_butte.npz`)**:
   - Axis-aligned to UTM 10N `[e0..e1] x [n0..n1]` (`1,399 m x 1,204 m`) with dense
     `2.5 m` spacing across the campus core (`[e_lib-220..+260] x [n_lib-220..+180]`)
     grading cleanly to `10.0 m` out to the exact valley boundary (zero T-junctions).
   - Carves the exact Library Level 1/2 excavation pit (`-9.14 m`), South Wing
     crawlspace, and Post-Knox hillside terrace cut, and softly seats the South
     Entrance Forecourt Plaza collar onto the real LiDAR crest (`+0.30 m`).
   - Exports dual UV channels: `uv_esri` (1 m Esri Butte+Valley) and `uv_osip`
     (20 cm Oregon OSIP campus aerial) plus a smooth `osip_weight` blend mask.

2. **Seamless Radial Willamette Valley Apron (`terrain_valley_apron.npz`)**:
   - Directly stitches onto all `1,072` perimeter boundary vertices of the LiDAR
     Butte mesh (exact `(x, y, z)` vertex continuity — zero vertical plinth cliff!).
   - Expands `16` smooth logarithmic rings outward to `18 km`, easing onto the flat
     Willamette Valley floor (`z_lib = -88.0 m`) with subtle Earth curvature drop
     (`-r^2 / (2 R_earth)`) and gentle eastern foothills relief, carrying per-vertex
     boundary ortho RGB & radial blend factor `ring_t` so Cycles/WebGL dissolve the
     distant valley smoothly into `cascade_horizon_band.png` at `elev = 0 deg`.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import numpy as np
from ingetrazo_3d.components.site_terrain import get_post_knox_spec
from phiarchitect.mountangel.vectors import (
    AaltoGeometry,
    get_level1_envelope_ft,
    get_level2_envelope_ft,
    get_level3_envelope_ft,
)
from PIL import Image

from .geodesy import (
    FT_TO_M,
    Z_VALLEY_FLOOR_LIB_M,
    BroadSiteGIS,
    utm_to_lib_m,
)

EARTH_RADIUS_M = 6_371_000.0


def _dist_to_poly_edges_vec(
    xs: np.ndarray,
    ys: np.ndarray,
    poly: list[tuple[float, float]],
) -> np.ndarray:
    """Vectorized 2D Euclidean distance from grid `(xs, ys)` to polygon edges."""
    best_sq = np.full(xs.shape, 1e18, dtype=np.float64)
    n = len(poly)
    for k in range(n):
        ax, ay = poly[k]
        bx, by = poly[(k + 1) % n]
        dx, dy = bx - ax, by - ay
        l2 = dx * dx + dy * dy
        if l2 < 1e-8:
            dsq = (xs - ax) ** 2 + (ys - ay) ** 2
        else:
            t = np.clip(((xs - ax) * dx + (ys - ay) * dy) / l2, 0.0, 1.0)
            qx = ax + t * dx
            qy = ay + t * dy
            dsq = (xs - qx) ** 2 + (ys - qy) ** 2
        best_sq = np.minimum(best_sq, dsq)
    return np.sqrt(best_sq)


def _points_in_poly_vec(
    xs: np.ndarray,
    ys: np.ndarray,
    poly: list[tuple[float, float]],
) -> np.ndarray:
    """Vectorized ray-casting point-in-polygon check for 2D grids `(xs, ys)`."""
    inside = np.zeros(xs.shape, dtype=bool)
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        cond_y = (yi > ys) != (yj > ys)
        x_int = (xj - xi) * (ys - yi) / ((yj - yi) + 1e-12) + xi
        inside ^= cond_y & (xs < x_int)
        j = i
    return inside


def _smoothstep_arr(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - edge0) / max(1e-9, edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _graded_1d_grid(
    vmin: float,
    vmax: float,
    core_min: float,
    core_max: float,
    step_core: float = 2.5,
    step_outer: float = 10.0,
) -> np.ndarray:
    """Build strictly increasing 1D coordinate array dense in `[core_min, core_max]`."""
    c0 = max(vmin + step_outer, core_min)
    c1 = min(vmax - step_outer, core_max)

    # Outer low segment with smooth step ramp
    low: list[float] = [vmin]
    cur = vmin
    while cur < c0 - 1e-3:
        dist_to_core = c0 - cur
        t = min(1.0, dist_to_core / 90.0)
        step = step_core + (step_outer - step_core) * (t * t * (3.0 - 2.0 * t))
        cur = min(c0, cur + step)
        if cur - low[-1] > 0.5:
            low.append(cur)

    # Dense core
    n_core = max(2, round((c1 - c0) / step_core))
    core = list(np.linspace(c0, c1, n_core + 1))[1:]

    # Outer high segment with smooth step ramp
    high: list[float] = []
    cur = c1
    while cur < vmax - 1e-3:
        dist_from_core = cur - c1
        t = min(1.0, dist_from_core / 90.0)
        step = step_core + (step_outer - step_core) * (t * t * (3.0 - 2.0 * t))
        nxt = min(vmax, cur + step)
        if nxt - cur > 0.5:
            high.append(nxt)
        cur = nxt

    arr = np.array(low + core + high, dtype=np.float64)
    arr[0] = vmin
    arr[-1] = vmax
    return arr


def build_butte_and_valley_meshes(
    gis: BroadSiteGIS,
    out_dir: Path,
    *,
    step_core_m: float = 2.5,
    step_outer_m: float = 10.0,
    valley_outer_radius_m: float = 18_000.0,
    valley_rings: int = 18,
) -> dict[str, Any]:
    """Build `terrain_butte.npz` and `terrain_valley_apron.npz` under `out_dir`."""
    out_dir.mkdir(parents=True, exist_ok=True)
    lib_e, lib_n = gis.datum_utm

    # 1. Graded UTM 10N grid dense across OSIP campus core (including Library, Quad, Track, Monastery)
    e_vals = _graded_1d_grid(
        gis.e0,
        gis.e1,
        core_min=lib_e - 230.0,
        core_max=lib_e + 290.0,
        step_core=step_core_m,
        step_outer=step_outer_m,
    )
    n_vals = _graded_1d_grid(
        gis.n0,
        gis.n1,
        core_min=lib_n - 250.0,
        core_max=lib_n + 160.0,
        step_core=step_core_m,
        step_outer=step_outer_m,
    )
    e_grid, n_grid = np.meshgrid(e_vals, n_vals)  # shape (Ny, Nx)
    ny, nx = e_grid.shape

    # Sample exact 1 m DOGAMI bare-earth LiDAR in Library local metres
    z_grid = gis.ground_z_array_utm(e_grid, n_grid).astype(np.float64)

    # Convert grid vertices to Library Reference-North metres and feet
    dx_u = e_grid - lib_e
    dy_u = n_grid - lib_n
    th = math.radians(26.81)
    ct, st = math.cos(th), math.sin(th)
    x_lib_m = dx_u * ct - dy_u * st
    y_lib_m = dx_u * st + dy_u * ct
    x_lib_ft = x_lib_m / FT_TO_M
    y_lib_ft = y_lib_m / FT_TO_M

    # 2. Apply surgical stepped architectural excavation & plaza collar smoothing (strictly local!)
    G = AaltoGeometry
    l1_env = get_level1_envelope_ft()
    l2_env = get_level2_envelope_ft()
    l3_env = get_level3_envelope_ft()
    _, _, _, _, pk_cut_poly, pk_z_roof = get_post_knox_spec()
    excav_l1_z = G.Z_L1_FT * FT_TO_M - 0.96  # -9.65 m deep L1 footing/grade-beam bench
    excav_l2_z = G.Z_L2_FT * FT_TO_M - 0.45  # -4.72 m stepped Level 2 hillside cut
    crawl_z = G.Z_LOBBY_FT * FT_TO_M - 0.45   # -0.04 m shallow crawl cut under South Wing

    in_l1 = _points_in_poly_vec(x_lib_ft, y_lib_ft, l1_env)
    in_l2 = _points_in_poly_vec(x_lib_ft, y_lib_ft, l2_env)
    in_l3 = _points_in_poly_vec(x_lib_ft, y_lib_ft, l3_env)
    in_pk = _points_in_poly_vec(x_lib_ft, y_lib_ft, pk_cut_poly)

    # Gently seat the immediate South Entrance Forecourt Plaza collar to flush (+0.22 m)
    # so zero LiDAR grass pokes through the +0.36 m slab AND the SW corner sits flush in earth
    plaza_dx = np.maximum(0.0, np.maximum(-100.0 - x_lib_ft, x_lib_ft - 24.0))
    plaza_dy = np.maximum(0.0, np.maximum(-80.0 - y_lib_ft, y_lib_ft - (-46.0)))
    plaza_dist_ft = np.hypot(plaza_dx, plaza_dy)
    plaza_w = 1.0 - _smoothstep_arr(0.0, 16.0, plaza_dist_ft)
    z_grid = z_grid * (1.0 - plaza_w) + 0.22 * plaza_w
    z_orig = z_grid.copy()

    # Keep Post-Knox hillside cut cleanly below Post-Knox flat roof (-2.85 m)
    z_grid = np.where(in_pk, np.minimum(z_grid, pk_z_roof - 0.85), z_grid)
    # Carve South Wing crawlspace & stepped Level 2 / Level 1 foundation pits with sloped earth banks
    d_l3 = np.where(in_l3, 0.0, _dist_to_poly_edges_vec(x_lib_ft, y_lib_ft, l3_env))
    z_grid = np.where(d_l3 <= 1.0, np.minimum(z_grid, crawl_z), z_grid)

    d_l2 = np.where(in_l2, 0.0, _dist_to_poly_edges_vec(x_lib_ft, y_lib_ft, l2_env))
    s2 = _smoothstep_arr(2.5, 8.5, d_l2)
    z_l2_cut = excav_l2_z + (z_orig - excav_l2_z) * s2
    z_grid = np.where(d_l2 <= 2.5, np.minimum(z_grid, excav_l2_z), np.where(d_l2 < 8.5, np.minimum(z_grid, z_l2_cut), z_grid))

    d_l1 = np.where(in_l1, 0.0, _dist_to_poly_edges_vec(x_lib_ft, y_lib_ft, l1_env))
    s1 = _smoothstep_arr(3.5, 10.5, d_l1)
    z_l1_cut = excav_l1_z + (z_grid - excav_l1_z) * s1
    z_grid = np.where(d_l1 <= 3.5, np.minimum(z_grid, excav_l1_z), np.where(d_l1 < 10.5, np.minimum(z_grid, z_l1_cut), z_grid))

    is_cut = (z_grid < (z_orig - 0.12)) & (~in_pk)
    # Dual UV coordinates + smooth OSIP blend weight (`1.0` inside OSIP interior, `0.0` outside)
    u_esri = (e_grid - gis.e0) / (gis.e1 - gis.e0)
    v_esri = (n_grid - gis.n0) / (gis.n1 - gis.n0)
    u_osip = (e_grid - gis.osip_e0) / (gis.osip_e1 - gis.osip_e0)
    v_osip = (n_grid - gis.osip_n0) / (gis.osip_n1 - gis.osip_n0)

    # Smooth 18 m interior feather mask inside OSIP bounding box so OSIP -> Esri has zero seam
    margin_e = np.minimum(e_grid - gis.osip_e0, gis.osip_e1 - e_grid)
    margin_n = np.minimum(n_grid - gis.osip_n0, gis.osip_n1 - n_grid)
    margin_min = np.minimum(margin_e, margin_n)
    osip_weight = _smoothstep_arr(2.0, 22.0, margin_min)

    # Build vertex & quad index buffers for terrain_butte.npz
    verts = np.stack([x_lib_m, y_lib_m, z_grid], axis=-1).reshape(-1, 3).astype(np.float32)
    uv_esri_flat = np.stack([u_esri, v_esri], axis=-1).reshape(-1, 2).astype(np.float32)
    uv_osip_flat = np.stack([u_osip, v_osip], axis=-1).reshape(-1, 2).astype(np.float32)
    osip_w_flat = osip_weight.reshape(-1).astype(np.float32)
    excav_flat = is_cut.reshape(-1).astype(np.uint8)

    jj, ii = np.meshgrid(np.arange(ny - 1, dtype=np.int32), np.arange(nx - 1, dtype=np.int32), indexing="ij")
    v00 = jj * nx + ii
    v10 = jj * nx + (ii + 1)
    v11 = (jj + 1) * nx + (ii + 1)
    v01 = (jj + 1) * nx + ii
    # Note: n_vals increases with row index jj, e_vals increases with col index ii -> CCW (+Z normal) is (v00, v10, v11, v01)
    quads = np.stack([v00, v10, v11, v01], axis=-1).reshape(-1, 4).astype(np.int32)

    butte_path = out_dir / "terrain_butte.npz"
    np.savez_compressed(
        butte_path,
        verts=verts,
        quads=quads,
        uv_esri=uv_esri_flat,
        uv_osip=uv_osip_flat,
        osip_weight=osip_w_flat,
        in_l2_pit=excav_flat,
        z_orig=z_orig.reshape(-1).astype(np.float32),
    )

    # 3. Seamless Radial Willamette Valley Apron stitched vertex-for-vertex onto Butte perimeter!
    # Ordered CCW perimeter loop in UTM (e, n):
    #   South edge (j=0, i=0..nx-2), East edge (i=nx-1, j=0..ny-2),
    #   North edge (j=ny-1, i=nx-1..1), West edge (i=0, j=ny-1..1)
    perim_idx: list[tuple[int, int]] = []
    for i in range(nx - 1):
        perim_idx.append((0, i))
    for j in range(ny - 1):
        perim_idx.append((j, nx - 1))
    for i in range(nx - 1, 0, -1):
        perim_idx.append((ny - 1, i))
    for j in range(ny - 1, 0, -1):
        perim_idx.append((j, 0))

    n_perim = len(perim_idx)
    esri_img = np.asarray(Image.open(gis.esri_ortho_path).convert("RGB"), dtype=np.float32) / 255.0
    eh, ew, _ = esri_img.shape

    p_e = np.array([e_grid[j, i] for j, i in perim_idx], dtype=np.float64)
    p_n = np.array([n_grid[j, i] for j, i in perim_idx], dtype=np.float64)
    p_z = np.array([z_grid[j, i] for j, i in perim_idx], dtype=np.float64)

    # Sample perimeter RGB from Esri ortho so ring 0 matches the Butte edge pixel-for-pixel
    px_c = np.clip(np.round((p_e - gis.e0) / (gis.e1 - gis.e0) * (ew - 1)).astype(np.int32), 0, ew - 1)
    px_r = np.clip(np.round((gis.n1 - p_n) / (gis.n1 - gis.n0) * (eh - 1)).astype(np.int32), 0, eh - 1)
    perim_rgb = esri_img[px_r, px_c]  # (n_perim, 3)

    # Center of UTM LiDAR box for smooth radial expansion
    ce = 0.5 * (gis.e0 + gis.e1)
    cn = 0.5 * (gis.n0 + gis.n1)
    re_vec = p_e - ce
    rn_vec = p_n - cn
    r0 = np.hypot(re_vec, rn_vec)
    ux = re_vec / np.maximum(1e-6, r0)
    uy = rn_vec / np.maximum(1e-6, r0)
    az_true_rad = np.arctan2(ux, uy)  # 0 = True North, +pi/2 = True East

    # Logarithmic radial ring factors from 0.0 (exact Butte perimeter) -> 1.0 (18 km horizon)
    # Extra density in the near 0..1.5 km transition band for buttery slope blending
    ring_s = np.geomspace(1.0, 1.0 + valley_outer_radius_m / 600.0, valley_rings + 1) - 1.0
    ring_s = ring_s / ring_s[-1]  # normalized [0.0 .. 1.0], ring_s[0] == 0.0

    apron_verts_list: list[np.ndarray] = []
    apron_rgb_list: list[np.ndarray] = []
    apron_t_list: list[np.ndarray] = []

    # Precompute circularly-smoothed perimeter elevations & colors so outer rings eliminate rectangular corner creases
    def _circ_smooth(arr: np.ndarray, half_win: int) -> np.ndarray:
        win = 2 * half_win + 1
        pad = np.concatenate([arr[-half_win:], arr, arr[:half_win]])
        csum = np.cumsum(np.insert(pad, 0, 0.0))
        return (csum[win:] - csum[:-win]) / float(win)

    p_z_soft = _circ_smooth(_circ_smooth(p_z, 32), 32)
    p_rgb_soft = np.stack([_circ_smooth(perim_rgb[:, c], 18) for c in range(3)], axis=-1)

    for k, s in enumerate(ring_s):
        # Distance beyond perimeter: 0 m at k=0 up to ~18,000 m at k=valley_rings
        extra_r = (valley_outer_radius_m - r0) * (s**1.65)
        r_cur = r0 + extra_r
        e_cur = ce + ux * r_cur
        n_cur = cn + uy * r_cur

        if k == 0:
            z_cur = p_z.copy()
        else:
            # Gentle 1.4 km valley-toe descent + azimuthal corner rounding (zero angular facet shadow!)
            soft_w = _smoothstep_arr(0.0, 950.0, extra_r)
            p_z_blend = p_z * (1.0 - soft_w) + p_z_soft * soft_w
            valley_w = _smoothstep_arr(0.0, 1450.0, extra_r)
            z_base = p_z_blend * (1.0 - valley_w) + Z_VALLEY_FLOOR_LIB_M * valley_w

            # Subtle gentle rolling foothills toward East/SE (Silverton / Abiqua foothills beyond 4.5 km)
            east_env = np.clip(np.cos(az_true_rad - math.radians(108.0)), 0.0, 1.0) ** 2.2
            hill_ramp = _smoothstep_arr(4500.0, 15000.0, r_cur)
            wave = (
                0.55 * np.sin(az_true_rad * 7.0 + r_cur * 0.00045)
                + 0.45 * np.cos(az_true_rad * 13.0 - r_cur * 0.00028)
            )
            foothills_m = east_env * hill_ramp * (42.0 + 26.0 * wave)

            # Real Earth curvature drop (-r^2 / 2R) so 18 km horizon kisses elev = 0 deg cleanly
            curv_drop = -(r_cur * r_cur) / (2.0 * EARTH_RADIUS_M)
            z_cur = z_base + foothills_m + curv_drop

        # Transform to Library Ref-North metres
        lx = (e_cur - lib_e) * ct - (n_cur - lib_n) * st
        ly = (e_cur - lib_e) * st + (n_cur - lib_n) * ct
        apron_verts_list.append(np.stack([lx, ly, z_cur], axis=-1))

        # Exact Esri pixel match at ring 0, softening & melting cleanly into valley mosaic within 280 m
        soft_c = _smoothstep_arr(0.0, 160.0, extra_r)
        rgb_base = perim_rgb * (1.0 - soft_c[:, None]) + p_rgb_soft * soft_c[:, None]
        patch_w = _smoothstep_arr(0.0, 320.0, extra_r)
        v_col = np.array([0.36, 0.43, 0.32], dtype=np.float32)
        rgb_cur = rgb_base * (1.0 - patch_w[:, None]) + v_col[None, :] * patch_w[:, None]
        apron_rgb_list.append(rgb_cur)
        apron_t_list.append(np.full(n_perim, float(s), dtype=np.float32))

    apron_verts = np.concatenate(apron_verts_list, axis=0).astype(np.float32)
    apron_rgb = np.concatenate(apron_rgb_list, axis=0).astype(np.float32)
    apron_t = np.concatenate(apron_t_list, axis=0).astype(np.float32)

    apron_quads_list: list[np.ndarray] = []
    idx_ring = np.arange(n_perim, dtype=np.int32)
    idx_next = (idx_ring + 1) % n_perim
    for k in range(valley_rings):
        base0 = k * n_perim
        base1 = (k + 1) * n_perim
        # Outward expansion from CCW loop: (+Z normal) is (b0+i, b1+i, b1+i_next, b0+i_next)
        q = np.stack([base0 + idx_ring, base1 + idx_ring, base1 + idx_next, base0 + idx_next], axis=-1)
        apron_quads_list.append(q)
    apron_quads = np.concatenate(apron_quads_list, axis=0).astype(np.int32)

    apron_path = out_dir / "terrain_valley_apron.npz"
    np.savez_compressed(
        apron_path,
        verts=apron_verts,
        quads=apron_quads,
        edge_rgb=apron_rgb,
        ring_t=apron_t,
    )

    # 4. Copy compact high-quality JPEG versions of OSIP 20 cm and Esri 1 m orthos for Blender/Colab portability
    tex_dir = out_dir / "textures"
    tex_dir.mkdir(parents=True, exist_ok=True)
    osip_jpg = tex_dir / "campus_osip_20cm_ortho.jpg"
    esri_jpg = tex_dir / "mount_angel_ortho_1m.jpg"
    with Image.open(gis.osip_ortho_path) as im:
        im.convert("RGB").save(osip_jpg, format="JPEG", quality=92, optimize=True)
    with Image.open(gis.esri_ortho_path) as im:
        im.convert("RGB").save(esri_jpg, format="JPEG", quality=92, optimize=True)

    # Compute verification metrics on the seam and Library elevations
    lib_crest_z = gis.ground_z_lib_ft_to_m(0.0, -42.0)
    lib_north_z = gis.ground_z_lib_ft_to_m(0.0, 88.0)
    valley_far_z = float(apron_verts[-n_perim:, 2].mean())

    return {
        "butte_npz": str(butte_path),
        "apron_npz": str(apron_path),
        "osip_jpg": str(osip_jpg),
        "esri_jpg": str(esri_jpg),
        "butte_grid_shape": [int(ny), int(nx)],
        "butte_verts": len(verts),
        "butte_quads": len(quads),
        "apron_verts": len(apron_verts),
        "apron_quads": len(apron_quads),
        "apron_outer_radius_m": float(valley_outer_radius_m),
        "lib_crest_z_m": round(lib_crest_z, 3),
        "lib_north_foot_z_m": round(lib_north_z, 3),
        "valley_outer_mean_z_m": round(valley_far_z, 2),
        "osip_kb": round(osip_jpg.stat().st_size / 1024.0, 1),
        "esri_kb": round(esri_jpg.stat().st_size / 1024.0, 1),
    }


def make_athletic_track_and_roads_extras(
    gis: BroadSiteGIS,
) -> dict[str, Any]:
    """Export draped Marion County roads + South Athletic Track polygon in Library Ref-North metres."""
    roads = gis.load_marion_roads_lib_m()
    # South Athletic Track & Field oval center calibrated directly on 20 cm OSIP aerial
    # (visible SW of Annunciation Hall in osip_full_campus_fit.png)
    track_center_utm = (517565.0, 4989265.0)
    tx_m, ty_m = utm_to_lib_m(*track_center_utm, gis.datum_utm)
    return {
        "marion_roads": [
            {
                "name": rd["name"],
                "pts_xyz_m": [
                    [round(px, 2), round(py, 2), round(gis.ground_z_lib_m(px, py) + 0.14, 3)]
                    for px, py in rd["pts_lib_m"]
                ],
            }
            for rd in roads
        ],
        "athletic_track_center_lib_m": [round(tx_m, 2), round(ty_m, 2)],
    }
