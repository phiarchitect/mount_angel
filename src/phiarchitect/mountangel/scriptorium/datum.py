"""Canonical scan-verified datum constants and vertical stack geometry tables."""

from __future__ import annotations

from typing import Any

from phiarchitect.mountangel.vectors import AaltoGeometry as G

SCAN_CONICAL_SKYLIGHTS_FT: list[tuple[float, float]] = [
    (-110.5, -26.5),
    (-93.5, -26.5),
    (-76.5, -12.5),
    (-59.5, -12.5),
    (-43.0, -12.5),
    (-28.0, -12.5),
    (-13.0, -14.2),
    (3.5, -14.2),
    (-76.5, -27.5),
    (-59.5, -27.5),
    (-13.0, -27.5),
    (3.5, -27.5),
    (-9.5, 6.0),
    (4.5, 6.0),
]

SCAN_ROOF_OPENINGS_FT: list[tuple[float, float, float]] = [
    (-53.0, 36.5, 4.0),
    (-19.5, 62.5, 4.2),
    (23.0, 68.5, 4.2),
    (55.0, 48.0, 4.2),
    (1.5, -3.5, 4.2),
    (-64.5, -34.5, 4.0),
    (44.0, -35.5, 4.2),
]

PARALLEL_BAY_SPECS: tuple[tuple[float, tuple[float, ...]], ...] = (
    (150.78, (9.5, 17.5, 25.5, 33.5)),
    (118.0, (7.8, 15.6, 23.4, 31.2, 39.0)),
    (81.33, (9.5, 16.6, 23.7, 30.8, 37.9)),
    (61.5, (6.8, 15.6, 24.4, 33.2, 41.2)),
)

# Single canonical plumb geometry table anchored to double-scale 06-a6 + AaltoGeometry
VERTICAL_STACK: dict[str, Any] = {
    "x_west_wing": G.X_WEST_WING,     # -129.417 ft
    "x_south_step": G.X_SOUTH_STEP,   # -91.167 ft
    "x_elev_e": G.X_ELEV_E,           # -80.833 ft
    "x_lounge_e": G.X_LOUNGE_E,       # +52.167 ft
    "x_aud_e": G.X_AUD_E,             # +62.417 ft
    "y_grid5_wall": -7.8,
    "y_grid4_wall": -21.8,
    "y_grid3_wall": -30.7,
    "y_grid2_wall": G.GRID_Y["2"],    # -51.667 ft
    "y_grid1_wall": G.GRID_Y["1"],    # -61.000 ft
    "elev": {
        "x_w": -87.2,
        "x_e": G.X_ELEV_E,
        "y_n": 0.4,
        "y_s": -8.0,
        "thick": 0.85,
    },
    "stair14": {
        "x_w": -74.8,
        "x_mid": -70.8,
        "x_e": -66.5,
        "y_n": 0.4,
        "y_s": -21.8,
    },
    "west_stair_walls": [
        ("sw2-w-nw", (-46.0, 23.1), (-38.0, 20.1)),
        ("sw2-w-ne", (-35.0, 18.9), (-26.5, 15.7)),
        ("sw2-w-end", (-46.0, 23.1), (-47.8, 18.0)),
        ("sw2-w-mid", (-47.8, 18.0), (-32.0, 12.1)),
        ("sw2-w-s", (-49.2, 13.2), (-33.5, 7.3)),
    ],
    "east_stair_walls": [
        ("sw2-e-nw", (21.0, 28.7), (29.0, 36.1)),
        ("sw2-e-ne", (31.5, 38.5), (38.0, 45.0)),
        ("sw2-e-end", (37.6, 45.4), (41.6, 41.7)),
        ("sw2-e-mid", (29.4, 30.7), (41.6, 41.7)),
        ("sw2-e-s", (33.1, 27.1), (44.9, 38.1)),
    ],
    "inner_well_piers": [
        ((-18.5, 10.6), (-15.7, 9.6)),
        ((-11.8, 20.1), (-10.0, 17.8)),
        ((-1.9, 24.5), (-1.5, 21.5)),
        ((8.8, 23.6), (7.9, 20.7)),
        ((17.6, 17.5), (15.4, 15.6)),
    ],
    "l2_inner_cols": [
        ("well-bot-w", (-3.0, 2.2)),
        ("well-bot-e", (11.6, 2.2)),
    ],
}
