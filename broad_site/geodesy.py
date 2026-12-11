"""Geodetic registration and read-only GIS/LiDAR loader for Mount Angel Abbey Butte.

Calibrated pixel-for-pixel (< 20 cm) against the 20 cm Oregon OSIP 2024 orthophoto
(`campus_osip_20cm_ortho.png`) and 1 m DOGAMI bare-earth LiDAR DTM (`NAVD88`):

- Anchor (`WP #3`, Library origin `(0, 0, 0)`):
  - UTM 10N (`EPSG:26910`): ``E = 517682.6 m``, ``N = 4989408.3 m``
  - Reference North rotation: ``+26.81 deg`` CW from UTM Grid North
  - Vertical datum lock: ``Z_navd88 = 147.54 m + Z_lib`` (Level 3 FFE = `0.00 m`,
    South Crest `-42 ft` = `+0.32 m` matching DOGAMI DTM `147.86 m`, North Footing
    `+88 ft` = `-9.67 m` matching DOGAMI DTM `137.87 m` within `18 cm`).
"""

from __future__ import annotations

import json
import math
import os
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

FT_TO_M = 0.3048
REF_NORTH_CW_DEG = 26.81
_THETA_RAD = math.radians(REF_NORTH_CW_DEG)
_COS_T = math.cos(_THETA_RAD)
_SIN_T = math.sin(_THETA_RAD)

# Sub-pixel calibrated WP #3 anchor against 20 cm Oregon OSIP 2024 orthophoto
DATUM_LIBRARY_UTM10N: tuple[float, float] = (517682.6, 4989408.3)
# DOGAMI statewide building footprint systematic offset relative to 2024 OSIP 20 cm aerial
DOGAMI_TO_OSIP_SHIFT_UTM_M: tuple[float, float] = (2.4, -2.0)

# Vertical lock: Level 3 Finished Floor (z_lib = 0.00 m) in NAVD88 metres
Z_ORIGIN_NAVD88_M = 147.54
# Representative Willamette Valley floor elevation (NAVD88 metres -> z_lib = -88.04 m)
Z_VALLEY_FLOOR_NAVD88_M = 59.50
Z_VALLEY_FLOOR_LIB_M = Z_VALLEY_FLOOR_NAVD88_M - Z_ORIGIN_NAVD88_M

DEFAULT_FABRICA_SITE_DIR = Path(
    os.environ.get(
        "MOUNTANGEL_FABRICA_SITE_DIR",
        "/home/phi/PROJECTS/phiarchitect/fabrica/projects/mount-angel-site",
    )
)


def wgs84_to_utm10n(lon_deg: float, lat_deg: float) -> tuple[float, float]:
    """Convert WGS84 `(lon_deg, lat_deg)` to UTM Zone 10N `(easting_m, northing_m)`."""
    a = 6378137.0
    f = 1.0 / 298.257223563
    e2 = f * (2.0 - f)
    ep2 = e2 / (1.0 - e2)
    k0 = 0.9996
    lon0 = math.radians(-123.0)

    lat = math.radians(lat_deg)
    lon = math.radians(lon_deg)
    sin_lat = math.sin(lat)
    cos_lat = math.cos(lat)
    tan_lat = math.tan(lat)

    n_rad = a / math.sqrt(1.0 - e2 * sin_lat * sin_lat)
    t_val = tan_lat * tan_lat
    c_val = ep2 * cos_lat * cos_lat
    a_val = cos_lat * (lon - lon0)

    m_val = a * (
        (1.0 - e2 / 4.0 - 3.0 * e2**2 / 64.0 - 5.0 * e2**3 / 256.0) * lat
        - (3.0 * e2 / 8.0 + 3.0 * e2**2 / 32.0 + 45.0 * e2**3 / 1024.0) * math.sin(2.0 * lat)
        + (15.0 * e2**2 / 256.0 + 45.0 * e2**3 / 1024.0) * math.sin(4.0 * lat)
        - (35.0 * e2**3 / 3072.0) * math.sin(6.0 * lat)
    )

    easting = 500000.0 + k0 * n_rad * (
        a_val
        + (1.0 - t_val + c_val) * a_val**3 / 6.0
        + (5.0 - 18.0 * t_val + t_val**2 + 72.0 * c_val - 58.0 * ep2) * a_val**5 / 120.0
    )
    northing = k0 * (
        m_val
        + n_rad
        * tan_lat
        * (
            a_val**2 / 2.0
            + (5.0 - t_val + 9.0 * c_val + 4.0 * c_val**2) * a_val**4 / 24.0
            + (61.0 - 58.0 * t_val + t_val**2 + 600.0 * c_val - 330.0 * ep2) * a_val**6 / 720.0
        )
    )
    return easting, northing


def lib_m_to_utm(
    x_m: float,
    y_m: float,
    datum_utm: tuple[float, float] = DATUM_LIBRARY_UTM10N,
) -> tuple[float, float]:
    """Convert Library Reference-North metres `(x_m, y_m)` -> UTM 10N `(easting_m, northing_m)`."""
    e = datum_utm[0] + x_m * _COS_T + y_m * _SIN_T
    n = datum_utm[1] - x_m * _SIN_T + y_m * _COS_T
    return e, n


def utm_to_lib_m(
    easting_m: float,
    northing_m: float,
    datum_utm: tuple[float, float] = DATUM_LIBRARY_UTM10N,
) -> tuple[float, float]:
    """Convert UTM 10N `(easting_m, northing_m)` -> Library Reference-North metres `(x_m, y_m)`."""
    dx = easting_m - datum_utm[0]
    dy = northing_m - datum_utm[1]
    x_m = dx * _COS_T - dy * _SIN_T
    y_m = dx * _SIN_T + dy * _COS_T
    return x_m, y_m


def lib_ft_to_utm(
    x_ft: float,
    y_ft: float,
    datum_utm: tuple[float, float] = DATUM_LIBRARY_UTM10N,
) -> tuple[float, float]:
    """Convert Library Reference-North feet -> UTM 10N `(easting_m, northing_m)`."""
    return lib_m_to_utm(x_ft * FT_TO_M, y_ft * FT_TO_M, datum_utm=datum_utm)


def utm_to_lib_ft(
    easting_m: float,
    northing_m: float,
    datum_utm: tuple[float, float] = DATUM_LIBRARY_UTM10N,
) -> tuple[float, float]:
    """Convert UTM 10N `(easting_m, northing_m)` -> Library Reference-North feet."""
    xm, ym = utm_to_lib_m(easting_m, northing_m, datum_utm=datum_utm)
    return xm / FT_TO_M, ym / FT_TO_M


class BroadSiteGIS:
    """Read-only loader for Fabrica's 1 m DOGAMI LiDAR rasters, orthos & GIS vectors."""

    def __init__(
        self,
        site_dir: Path | str = DEFAULT_FABRICA_SITE_DIR,
        datum_utm: tuple[float, float] = DATUM_LIBRARY_UTM10N,
        z_origin_navd88_m: float = Z_ORIGIN_NAVD88_M,
    ) -> None:
        self.site_dir = Path(site_dir)
        self.data_dir = self.site_dir / "data"
        self.tracing_dir = self.site_dir / "tracing_pack"
        self.datum_utm = datum_utm
        self.z_origin_navd88_m = z_origin_navd88_m

        self.bbox_meta: dict[str, Any] = json.loads(
            (self.data_dir / "bbox_meta.json").read_text(encoding="utf-8")
        )
        self.e0, self.n0, self.e1, self.n1 = [float(v) for v in self.bbox_meta["utm10n_bbox"]]
        self.px_m = float(self.bbox_meta.get("pixel_size_m", 1.0))

        self.tracing_meta: dict[str, Any] = json.loads(
            (self.tracing_dir / "tracing_pack_meta.json").read_text(encoding="utf-8")
        )
        self.osip_e0, self.osip_n0, self.osip_e1, self.osip_n1 = [
            float(v) for v in self.tracing_meta["core_utm10n_bbox"]
        ]
        self.osip_px_m = float(self.tracing_meta.get("pixel_size_m", 0.2))

        dtm_ft = np.array(
            Image.open(self.data_dir / "mount_angel_dogami_dtm_1m.tif"), dtype=np.float32
        )
        dsm_ft = np.array(
            Image.open(self.data_dir / "mount_angel_dogami_dsm_1m.tif"), dtype=np.float32
        )
        self.dtm_navd88_m: np.ndarray = dtm_ft * FT_TO_M
        self.dsm_navd88_m: np.ndarray = dsm_ft * FT_TO_M
        self.chm_m: np.ndarray = np.maximum(0.0, self.dsm_navd88_m - self.dtm_navd88_m)
        self.dtm_lib_m: np.ndarray = self.dtm_navd88_m - self.z_origin_navd88_m
        self.rows, self.cols = self.dtm_lib_m.shape

    @property
    def osip_ortho_path(self) -> Path:
        return self.tracing_dir / "campus_osip_20cm_ortho.png"

    @property
    def esri_ortho_path(self) -> Path:
        return self.data_dir / "mount_angel_ortho_utm10n_1m.png"

    def sample_utm_z_lib_m(self, e: float, n: float) -> float:
        """Bilinear bare-earth DTM elevation in Library local metres (`Z=0` at Level 3 FFE)."""
        cf = (e - self.e0) / self.px_m - 0.5
        rf = (self.n1 - n) / self.px_m - 0.5
        c0 = max(0, min(self.cols - 2, math.floor(cf)))
        r0 = max(0, min(self.rows - 2, math.floor(rf)))
        tx = max(0.0, min(1.0, cf - c0))
        ty = max(0.0, min(1.0, rf - r0))
        z00 = float(self.dtm_lib_m[r0, c0])
        z10 = float(self.dtm_lib_m[r0, c0 + 1])
        z01 = float(self.dtm_lib_m[r0 + 1, c0])
        z11 = float(self.dtm_lib_m[r0 + 1, c0 + 1])
        return (
            z00 * (1.0 - tx) * (1.0 - ty)
            + z10 * tx * (1.0 - ty)
            + z01 * (1.0 - tx) * ty
            + z11 * tx * ty
        )

    def sample_utm_chm_m(self, e: float, n: float) -> float:
        """Bilinear LiDAR CHM above-ground height in metres."""
        cf = (e - self.e0) / self.px_m - 0.5
        rf = (self.n1 - n) / self.px_m - 0.5
        c0 = max(0, min(self.cols - 2, math.floor(cf)))
        r0 = max(0, min(self.rows - 2, math.floor(rf)))
        tx = max(0.0, min(1.0, cf - c0))
        ty = max(0.0, min(1.0, rf - r0))
        h00 = float(self.chm_m[r0, c0])
        h10 = float(self.chm_m[r0, c0 + 1])
        h01 = float(self.chm_m[r0 + 1, c0])
        h11 = float(self.chm_m[r0 + 1, c0 + 1])
        return (
            h00 * (1.0 - tx) * (1.0 - ty)
            + h10 * tx * (1.0 - ty)
            + h01 * (1.0 - tx) * ty
            + h11 * tx * ty
        )

    def ground_z_lib_m(self, x_m: float, y_m: float) -> float:
        """Bilinear 1 m DOGAMI LiDAR ground elevation in Library Ref-North metres."""
        e, n = lib_m_to_utm(x_m, y_m, self.datum_utm)
        return self.sample_utm_z_lib_m(e, n)

    def ground_z_lib_ft_to_m(self, x_ft: float, y_ft: float) -> float:
        """Bilinear 1 m DOGAMI LiDAR elevation (metres) queried in Library Ref-North feet."""
        return self.ground_z_lib_m(x_ft * FT_TO_M, y_ft * FT_TO_M)

    def ground_z_array_utm(self, e_arr: np.ndarray, n_arr: np.ndarray) -> np.ndarray:
        """Vectorized bilinear 1 m DOGAMI LiDAR lookup returning Library metres."""
        cf = (e_arr - self.e0) / self.px_m - 0.5
        rf = (self.n1 - n_arr) / self.px_m - 0.5
        c0 = np.clip(np.floor(cf).astype(np.int32), 0, self.cols - 2)
        r0 = np.clip(np.floor(rf).astype(np.int32), 0, self.rows - 2)
        tx = np.clip(cf - c0, 0.0, 1.0)
        ty = np.clip(rf - r0, 0.0, 1.0)
        z00 = self.dtm_lib_m[r0, c0]
        z10 = self.dtm_lib_m[r0, c0 + 1]
        z01 = self.dtm_lib_m[r0 + 1, c0]
        z11 = self.dtm_lib_m[r0 + 1, c0 + 1]
        return (
            z00 * (1.0 - tx) * (1.0 - ty)
            + z10 * tx * (1.0 - ty)
            + z01 * (1.0 - tx) * ty
            + z11 * tx * ty
        )

    def utm_to_esri_uv(self, e: float, n: float) -> tuple[float, float]:
        """Map UTM 10N `(e, n)` to Blender image UV `(u, v)` (`v=0` south, `v=1` north)."""
        u = (e - self.e0) / (self.e1 - self.e0)
        v = (n - self.n0) / (self.n1 - self.n0)
        return u, v

    def utm_to_osip_uv(self, e: float, n: float) -> tuple[float, float]:
        """Map UTM 10N `(e, n)` to 20 cm OSIP Blender image UV `(u, v)`."""
        u = (e - self.osip_e0) / (self.osip_e1 - self.osip_e0)
        v = (n - self.osip_n0) / (self.osip_n1 - self.osip_n0)
        return u, v

    def load_dogami_buildings(self) -> list[dict[str, Any]]:
        """Load all 29 DOGAMI building footprints in both UTM 10N and Library Ref-North frames."""
        raw = json.loads((self.data_dir / "gis_building_footprints.geojson").read_text(encoding="utf-8"))
        out: list[dict[str, Any]] = []
        sx, sy = DOGAMI_TO_OSIP_SHIFT_UTM_M
        for feat in raw.get("features", []):
            props = feat.get("properties", {})
            geom = feat.get("geometry", {})
            ring_ll = (
                geom["coordinates"][0][0]
                if geom.get("type") == "MultiPolygon"
                else geom["coordinates"][0]
            )
            ring_utm: list[tuple[float, float]] = []
            ring_lib_m: list[tuple[float, float]] = []
            for lon, lat in ring_ll[:-1]:
                ue, un = wgs84_to_utm10n(lon, lat)
                ue += sx
                un += sy
                ring_utm.append((ue, un))
                ring_lib_m.append(utm_to_lib_m(ue, un, self.datum_utm))
            if len(ring_lib_m) < 3:
                continue
            cx = sum(p[0] for p in ring_lib_m) / len(ring_lib_m)
            cy = sum(p[1] for p in ring_lib_m) / len(ring_lib_m)
            ce = sum(p[0] for p in ring_utm) / len(ring_utm)
            cn = sum(p[1] for p in ring_utm) / len(ring_utm)
            z_samples = [self.sample_utm_z_lib_m(ue, un) for ue, un in ring_utm]
            z_min = min(z_samples)
            z_mean = sum(z_samples) / len(z_samples)
            roof_mean_m = max(2.8, float(props.get("ROOF_MEAN") or 12.0) * FT_TO_M)
            roof_max_m = max(roof_mean_m + 0.5, float(props.get("ROOF_MAX") or 16.0) * FT_TO_M)
            dist_m = math.hypot(cx, cy)
            eave_h_m = min(roof_mean_m, 16.0)
            ridge_h_m = min(roof_max_m, eave_h_m + (14.0 if dist_m < 140.0 else 7.0))
            out.append(
                {
                    "id": str(props.get("ORBLD_ID") or props.get("OBJECTID")),
                    "sq_ft": int(props.get("SQ_FT") or 0),
                    "year_built": str(props.get("YEAR_BUILT") or ""),
                    "ring_utm": ring_utm,
                    "ring_lib_m": ring_lib_m,
                    "centroid_lib_m": (cx, cy),
                    "centroid_lib_ft": (cx / FT_TO_M, cy / FT_TO_M),
                    "centroid_utm": (ce, cn),
                    "dist_from_lib_m": dist_m,
                    "z_ground_min_lib_m": z_min,
                    "z_ground_mean_lib_m": z_mean,
                    "eave_h_m": eave_h_m,
                    "ridge_h_m": ridge_h_m,
                    "roof_mean_ft": float(props.get("ROOF_MEAN") or 0.0),
                    "roof_max_ft": float(props.get("ROOF_MAX") or 0.0),
                    "is_hilltop_campus": dist_m < 380.0 and (z_mean + self.z_origin_navd88_m) > 120.0,
                }
            )
        return out

    def load_marion_roads_lib_m(self) -> list[dict[str, Any]]:
        """Load Marion County roadway centerlines converted to Library Ref-North metres."""
        rd_path = self.data_dir / "gis_marion_roads_0_roadways.geojson"
        if not rd_path.exists():
            return []
        raw = json.loads(rd_path.read_text(encoding="utf-8"))
        roads: list[dict[str, Any]] = []
        for feat in raw.get("features", []):
            props = feat.get("properties", {})
            geom = feat.get("geometry", {})
            name = str(props.get("ST_ADDR") or props.get("FULLNAME") or "Road")
            lines = (
                geom["coordinates"]
                if geom.get("type") == "MultiLineString"
                else [geom["coordinates"]]
            )
            for line in lines:
                pts_m: list[tuple[float, float]] = []
                for lon, lat in line:
                    ue, un = wgs84_to_utm10n(lon, lat)
                    if self.e0 - 25.0 <= ue <= self.e1 + 25.0 and self.n0 - 25.0 <= un <= self.n1 + 25.0:
                        pts_m.append(utm_to_lib_m(ue, un, self.datum_utm))
                if len(pts_m) >= 2:
                    roads.append({"name": name, "pts_lib_m": pts_m})
        return roads
