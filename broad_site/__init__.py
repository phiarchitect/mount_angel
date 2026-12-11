"""Phase 2 Broad-Site GIS & 1 m DOGAMI LiDAR Integration for Mount Angel Abbey Library.

Strictly additive to the frozen v1.0 library model (`--site-mode legacy`):
reads 1 m DOGAMI LiDAR DTM/DSM/CHM, 20 cm Oregon OSIP aerial imagery, 1 m Esri
orthoimagery, 29 DOGAMI building footprints, and Marion County GIS roads purely
read-only from ``phiarchitect/fabrica/projects/mount-angel-site`` and compiles
a sub-foot-registered Reference-North broad-site bundle for Blender 5.2 Cycles
(`--site-mode broad_lidar`) and interactive WebGL2 viewing.
"""

from __future__ import annotations

from .geodesy import (
    DATUM_LIBRARY_UTM10N,
    DEFAULT_FABRICA_SITE_DIR,
    FT_TO_M,
    REF_NORTH_CW_DEG,
    Z_ORIGIN_NAVD88_M,
    BroadSiteGIS,
    lib_ft_to_utm,
    lib_m_to_utm,
    utm_to_lib_ft,
    utm_to_lib_m,
    wgs84_to_utm10n,
)

__all__ = [
    "DATUM_LIBRARY_UTM10N",
    "DEFAULT_FABRICA_SITE_DIR",
    "FT_TO_M",
    "REF_NORTH_CW_DEG",
    "Z_ORIGIN_NAVD88_M",
    "BroadSiteGIS",
    "lib_ft_to_utm",
    "lib_m_to_utm",
    "utm_to_lib_ft",
    "utm_to_lib_m",
    "wgs84_to_utm10n",
]
