"""Canonical scan-verified datum constants and vertical stack geometry tables."""

from __future__ import annotations

import math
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

BOOKCASE_MODULE_FT: float = 3.0

# Canonical scan-locked bookcase centerline dataset across Levels 1 (31-f3), 2 (29-f1), and 3 (30-f2).
# Each range stores (p0_ft, p1_ft) centerline endpoints in world feet, modular 3'-0" unit count,
# nominal length, facedness ("double" or "single"), ring/zone tag, and structural bay index (0=vault).
BOOKCASE_CENTERLINES: dict[str, tuple[dict[str, Any], ...]] = {
    "level_1": (
        {"id": "stk-l1-in-01", "p0_ft": (-28.85, 25.1), "p1_ft": (-39.64, 30.34), "units": 4, "length_ft": 12.0, "faced": "double", "ring": "inner", "bay": 1},
        {"id": "stk-l1-in-02", "p0_ft": (-26.09, 28.84), "p1_ft": (-35.16, 36.69), "units": 4, "length_ft": 12.0, "faced": "double", "ring": "inner", "bay": 1},
        {"id": "stk-l1-in-03", "p0_ft": (-21.89, 31.53), "p1_ft": (-29.49, 40.82), "units": 4, "length_ft": 12.0, "faced": "double", "ring": "inner", "bay": 2},
        {"id": "stk-l1-in-04", "p0_ft": (-17.53, 34.54), "p1_ft": (-23.88, 44.73), "units": 4, "length_ft": 12.0, "faced": "double", "ring": "inner", "bay": 2},
        {"id": "stk-l1-in-05", "p0_ft": (-12.74, 37.44), "p1_ft": (-18.6, 47.92), "units": 4, "length_ft": 12.0, "faced": "double", "ring": "inner", "bay": 2},
        {"id": "stk-l1-in-06", "p0_ft": (-7.63, 39.63), "p1_ft": (-12.43, 50.63), "units": 4, "length_ft": 12.0, "faced": "double", "ring": "inner", "bay": 2},
        {"id": "stk-l1-in-07", "p0_ft": (-2.65, 41.64), "p1_ft": (-4.99, 53.41), "units": 4, "length_ft": 12.0, "faced": "double", "ring": "inner", "bay": 2},
        {"id": "stk-l1-in-08", "p0_ft": (3.08, 42.88), "p1_ft": (3.05, 54.88), "units": 4, "length_ft": 12.0, "faced": "double", "ring": "inner", "bay": 3},
        {"id": "stk-l1-in-09", "p0_ft": (8.91, 40.32), "p1_ft": (10.02, 55.28), "units": 5, "length_ft": 15.0, "faced": "double", "ring": "inner", "bay": 3},
        {"id": "stk-l1-in-10", "p0_ft": (14.48, 39.96), "p1_ft": (18.53, 54.4), "units": 5, "length_ft": 15.0, "faced": "double", "ring": "inner", "bay": 3},
        {"id": "stk-l1-in-11", "p0_ft": (20.27, 39.96), "p1_ft": (25.35, 50.83), "units": 4, "length_ft": 12.0, "faced": "double", "ring": "inner", "bay": 4},
        {"id": "stk-l1-in-12", "p0_ft": (25.12, 37.55), "p1_ft": (32.63, 46.91), "units": 4, "length_ft": 12.0, "faced": "double", "ring": "inner", "bay": 4},
        {"id": "stk-l1-out-01", "p0_ft": (-56.28, 17.62), "p1_ft": (-70.88, 21.05), "units": 5, "length_ft": 15.0, "faced": "double", "ring": "outer", "bay": 1},
        {"id": "stk-l1-out-02", "p0_ft": (-54.5, 21.85), "p1_ft": (-68.58, 27.03), "units": 5, "length_ft": 15.0, "faced": "double", "ring": "outer", "bay": 1},
        {"id": "stk-l1-out-03", "p0_ft": (-52.23, 26.19), "p1_ft": (-65.84, 32.49), "units": 5, "length_ft": 15.0, "faced": "double", "ring": "outer", "bay": 1},
        {"id": "stk-l1-out-04", "p0_ft": (-49.85, 30.5), "p1_ft": (-63.02, 37.69), "units": 5, "length_ft": 15.0, "faced": "double", "ring": "outer", "bay": 1},
        {"id": "stk-l1-out-05", "p0_ft": (-47.24, 34.59), "p1_ft": (-60.09, 42.34), "units": 5, "length_ft": 15.0, "faced": "double", "ring": "outer", "bay": 1},
        {"id": "stk-l1-out-06", "p0_ft": (-45.93, 39.36), "p1_ft": (-55.59, 46.48), "units": 4, "length_ft": 12.0, "faced": "double", "ring": "outer", "bay": 1},
        {"id": "stk-l1-out-07", "p0_ft": (-42.39, 43.32), "p1_ft": (-51.17, 51.5), "units": 4, "length_ft": 12.0, "faced": "double", "ring": "outer", "bay": 2},
        {"id": "stk-l1-out-08", "p0_ft": (-36.22, 44.7), "p1_ft": (-46.22, 55.88), "units": 5, "length_ft": 15.0, "faced": "double", "ring": "outer", "bay": 2},
        {"id": "stk-l1-out-09", "p0_ft": (-32.38, 47.47), "p1_ft": (-41.54, 59.35), "units": 5, "length_ft": 15.0, "faced": "double", "ring": "outer", "bay": 2},
        {"id": "stk-l1-out-10", "p0_ft": (-28.37, 49.82), "p1_ft": (-36.76, 62.25), "units": 5, "length_ft": 15.0, "faced": "double", "ring": "outer", "bay": 2},
        {"id": "stk-l1-out-11", "p0_ft": (-24.29, 52.46), "p1_ft": (-32.2, 65.21), "units": 5, "length_ft": 15.0, "faced": "double", "ring": "outer", "bay": 2},
        {"id": "stk-l1-out-12", "p0_ft": (-20.41, 55.02), "p1_ft": (-27.09, 68.45), "units": 5, "length_ft": 15.0, "faced": "double", "ring": "outer", "bay": 2},
        {"id": "stk-l1-out-13", "p0_ft": (-15.75, 57.42), "p1_ft": (-21.67, 71.2), "units": 5, "length_ft": 15.0, "faced": "double", "ring": "outer", "bay": 2},
        {"id": "stk-l1-out-14", "p0_ft": (-12.41, 62.15), "p1_ft": (-15.51, 73.75), "units": 4, "length_ft": 12.0, "faced": "double", "ring": "outer", "bay": 2},
        {"id": "stk-l1-out-15", "p0_ft": (-7.0, 63.29), "p1_ft": (-9.4, 75.05), "units": 4, "length_ft": 12.0, "faced": "double", "ring": "outer", "bay": 2},
        {"id": "stk-l1-out-16", "p0_ft": (-1.84, 61.43), "p1_ft": (-3.96, 76.27), "units": 5, "length_ft": 15.0, "faced": "double", "ring": "outer", "bay": 3},
        {"id": "stk-l1-out-17", "p0_ft": (2.8, 61.8), "p1_ft": (2.31, 76.79), "units": 5, "length_ft": 15.0, "faced": "double", "ring": "outer", "bay": 3},
        {"id": "stk-l1-out-18", "p0_ft": (7.84, 62.74), "p1_ft": (8.17, 77.74), "units": 5, "length_ft": 15.0, "faced": "double", "ring": "outer", "bay": 3},
        {"id": "stk-l1-out-19", "p0_ft": (12.88, 62.29), "p1_ft": (14.64, 77.19), "units": 5, "length_ft": 15.0, "faced": "double", "ring": "outer", "bay": 3},
        {"id": "stk-l1-out-20", "p0_ft": (17.58, 61.91), "p1_ft": (20.95, 76.53), "units": 5, "length_ft": 15.0, "faced": "double", "ring": "outer", "bay": 3},
        {"id": "stk-l1-out-21", "p0_ft": (23.24, 63.01), "p1_ft": (27.15, 77.49), "units": 5, "length_ft": 15.0, "faced": "double", "ring": "outer", "bay": 3},
        {"id": "stk-l1-out-22", "p0_ft": (27.42, 61.59), "p1_ft": (31.62, 72.83), "units": 4, "length_ft": 12.0, "faced": "double", "ring": "outer", "bay": 4},
        {"id": "stk-l1-out-23", "p0_ft": (33.84, 62.4), "p1_ft": (39.83, 76.15), "units": 5, "length_ft": 15.0, "faced": "double", "ring": "outer", "bay": 3},
        {"id": "stk-l1-out-24", "p0_ft": (36.7, 57.02), "p1_ft": (46.59, 75.55), "units": 7, "length_ft": 21.0, "faced": "double", "ring": "outer", "bay": 4},
        {"id": "stk-l1-out-25", "p0_ft": (41.56, 55.58), "p1_ft": (53.01, 73.19), "units": 7, "length_ft": 21.0, "faced": "double", "ring": "outer", "bay": 4},
        {"id": "stk-l1-out-26", "p0_ft": (45.0, 51.6), "p1_ft": (60.28, 70.1), "units": 8, "length_ft": 24.0, "faced": "double", "ring": "outer", "bay": 4},
        {"id": "stk-l1-out-27", "p0_ft": (51.38, 51.18), "p1_ft": (68.14, 68.35), "units": 8, "length_ft": 24.0, "faced": "double", "ring": "outer", "bay": 4},
        {"id": "stk-l1-out-28", "p0_ft": (56.72, 48.64), "p1_ft": (76.85, 66.63), "units": 9, "length_ft": 27.0, "faced": "double", "ring": "outer", "bay": 4},
    ),
    "level_2": (
        {"id": "stk-l2-in-01", "p0_ft": (-19.42, 17.41), "p1_ft": (-23.92, 21.37), "units": 2, "length_ft": 6.0, "faced": "double", "ring": "inner", "bay": 1},
        {"id": "stk-l2-in-02", "p0_ft": (-14.19, 19.18), "p1_ft": (-18.89, 26.86), "units": 3, "length_ft": 9.0, "faced": "double", "ring": "inner", "bay": 2},
        {"id": "stk-l2-in-03", "p0_ft": (-10.1, 23.93), "p1_ft": (-12.94, 32.47), "units": 3, "length_ft": 9.0, "faced": "double", "ring": "inner", "bay": 2},
        {"id": "stk-l2-in-04", "p0_ft": (-4.59, 26.03), "p1_ft": (-5.51, 31.96), "units": 2, "length_ft": 6.0, "faced": "double", "ring": "inner", "bay": 3},
        {"id": "stk-l2-in-05", "p0_ft": (0.33, 25.21), "p1_ft": (1.26, 34.16), "units": 3, "length_ft": 9.0, "faced": "double", "ring": "inner", "bay": 3},
        {"id": "stk-l2-in-06", "p0_ft": (5.64, 24.79), "p1_ft": (8.52, 33.31), "units": 3, "length_ft": 9.0, "faced": "double", "ring": "inner", "bay": 3},
        {"id": "stk-l2-in-07", "p0_ft": (10.77, 23.4), "p1_ft": (15.12, 31.28), "units": 3, "length_ft": 9.0, "faced": "double", "ring": "inner", "bay": 4},
        {"id": "stk-l2-in-08", "p0_ft": (14.54, 20.8), "p1_ft": (18.33, 25.46), "units": 2, "length_ft": 6.0, "faced": "double", "ring": "inner", "bay": 4},
        {"id": "stk-l2-in-wall-w", "p0_ft": (-26.2, 11.2), "p1_ft": (-20.5, 9.2), "units": 2, "length_ft": 6.0, "faced": "single", "ring": "inner_wall", "bay": 1},
        {"id": "stk-l2-in-wall-e", "p0_ft": (18.3, 20.8), "p1_ft": (22.8, 24.8), "units": 2, "length_ft": 6.0, "faced": "single", "ring": "inner_wall", "bay": 4},
        {"id": "stk-l2-mid-01", "p0_ft": (-31.21, 31.15), "p1_ft": (-38.94, 40.32), "units": 4, "length_ft": 12.0, "faced": "double", "ring": "middle", "bay": 2},
        {"id": "stk-l2-mid-02", "p0_ft": (-24.08, 31.4), "p1_ft": (-30.43, 41.58), "units": 4, "length_ft": 12.0, "faced": "double", "ring": "middle", "bay": 2},
        {"id": "stk-l2-mid-03", "p0_ft": (-19.98, 34.18), "p1_ft": (-25.07, 45.04), "units": 4, "length_ft": 12.0, "faced": "double", "ring": "middle", "bay": 2},
        {"id": "stk-l2-mid-04", "p0_ft": (-15.66, 36.33), "p1_ft": (-19.79, 47.6), "units": 4, "length_ft": 12.0, "faced": "double", "ring": "middle", "bay": 2},
        {"id": "stk-l2-mid-05", "p0_ft": (-11.53, 38.66), "p1_ft": (-14.29, 50.34), "units": 4, "length_ft": 12.0, "faced": "double", "ring": "middle", "bay": 2},
        {"id": "stk-l2-mid-06", "p0_ft": (-6.68, 39.2), "p1_ft": (-8.51, 51.06), "units": 4, "length_ft": 12.0, "faced": "double", "ring": "middle", "bay": 3},
        {"id": "stk-l2-mid-07", "p0_ft": (-2.26, 40.6), "p1_ft": (-2.74, 52.59), "units": 4, "length_ft": 12.0, "faced": "double", "ring": "middle", "bay": 3},
        {"id": "stk-l2-mid-08", "p0_ft": (2.46, 40.93), "p1_ft": (3.5, 52.89), "units": 4, "length_ft": 12.0, "faced": "double", "ring": "middle", "bay": 3},
        {"id": "stk-l2-mid-09", "p0_ft": (7.24, 41.13), "p1_ft": (9.68, 52.88), "units": 4, "length_ft": 12.0, "faced": "double", "ring": "middle", "bay": 3},
        {"id": "stk-l2-mid-10", "p0_ft": (11.5, 39.5), "p1_ft": (15.67, 50.75), "units": 4, "length_ft": 12.0, "faced": "double", "ring": "middle", "bay": 3},
        {"id": "stk-l2-mid-11", "p0_ft": (16.9, 39.94), "p1_ft": (21.64, 50.96), "units": 4, "length_ft": 12.0, "faced": "double", "ring": "middle", "bay": 3},
        {"id": "stk-l2-out-01", "p0_ft": (-58.09, 13.06), "p1_ft": (-72.65, 16.65), "units": 5, "length_ft": 15.0, "faced": "double", "ring": "outer", "bay": 1},
        {"id": "stk-l2-out-02", "p0_ft": (-56.12, 17.26), "p1_ft": (-70.34, 22.04), "units": 5, "length_ft": 15.0, "faced": "double", "ring": "outer", "bay": 1},
        {"id": "stk-l2-out-03", "p0_ft": (-54.46, 21.45), "p1_ft": (-68.27, 27.29), "units": 5, "length_ft": 15.0, "faced": "double", "ring": "outer", "bay": 1},
        {"id": "stk-l2-out-04", "p0_ft": (-52.18, 25.63), "p1_ft": (-65.55, 32.42), "units": 5, "length_ft": 15.0, "faced": "double", "ring": "outer", "bay": 1},
        {"id": "stk-l2-out-05", "p0_ft": (-49.83, 29.64), "p1_ft": (-62.71, 37.33), "units": 5, "length_ft": 15.0, "faced": "double", "ring": "outer", "bay": 1},
        {"id": "stk-l2-out-06", "p0_ft": (-47.18, 33.42), "p1_ft": (-59.56, 41.9), "units": 5, "length_ft": 15.0, "faced": "double", "ring": "outer", "bay": 1},
        {"id": "stk-l2-out-07", "p0_ft": (-46.7, 39.3), "p1_ft": (-56.0, 46.9), "units": 4, "length_ft": 12.0, "faced": "double", "ring": "outer", "bay": 1},
        {"id": "stk-l2-out-08", "p0_ft": (-42.98, 43.21), "p1_ft": (-50.94, 52.19), "units": 4, "length_ft": 12.0, "faced": "double", "ring": "outer", "bay": 2},
        {"id": "stk-l2-out-09", "p0_ft": (-37.01, 43.69), "p1_ft": (-46.04, 55.67), "units": 5, "length_ft": 15.0, "faced": "double", "ring": "outer", "bay": 2},
        {"id": "stk-l2-out-10", "p0_ft": (-33.08, 46.49), "p1_ft": (-41.08, 59.19), "units": 5, "length_ft": 15.0, "faced": "double", "ring": "outer", "bay": 2},
        {"id": "stk-l2-out-11", "p0_ft": (-29.01, 49.02), "p1_ft": (-36.05, 62.26), "units": 5, "length_ft": 15.0, "faced": "double", "ring": "outer", "bay": 2},
        {"id": "stk-l2-out-12", "p0_ft": (-24.93, 51.22), "p1_ft": (-30.78, 65.03), "units": 5, "length_ft": 15.0, "faced": "double", "ring": "outer", "bay": 2},
        {"id": "stk-l2-out-13", "p0_ft": (-20.67, 53.29), "p1_ft": (-25.38, 67.53), "units": 5, "length_ft": 15.0, "faced": "double", "ring": "outer", "bay": 2},
        {"id": "stk-l2-out-14", "p0_ft": (-16.56, 55.13), "p1_ft": (-20.22, 69.67), "units": 5, "length_ft": 15.0, "faced": "double", "ring": "outer", "bay": 2},
        {"id": "stk-l2-out-15", "p0_ft": (-12.78, 61.33), "p1_ft": (-15.23, 73.08), "units": 4, "length_ft": 12.0, "faced": "double", "ring": "outer", "bay": 2},
        {"id": "stk-l2-out-16", "p0_ft": (-7.91, 62.1), "p1_ft": (-9.21, 74.03), "units": 4, "length_ft": 12.0, "faced": "double", "ring": "outer", "bay": 3},
        {"id": "stk-l2-out-17", "p0_ft": (-2.85, 58.39), "p1_ft": (-3.57, 76.38), "units": 6, "length_ft": 18.0, "faced": "double", "ring": "outer", "bay": 3},
        {"id": "stk-l2-out-18", "p0_ft": (1.86, 58.54), "p1_ft": (2.87, 76.51), "units": 6, "length_ft": 18.0, "faced": "double", "ring": "outer", "bay": 3},
        {"id": "stk-l2-out-19", "p0_ft": (6.57, 58.71), "p1_ft": (9.09, 76.53), "units": 6, "length_ft": 18.0, "faced": "double", "ring": "outer", "bay": 3},
        {"id": "stk-l2-out-20", "p0_ft": (11.33, 58.97), "p1_ft": (15.57, 76.46), "units": 6, "length_ft": 18.0, "faced": "double", "ring": "outer", "bay": 3},
        {"id": "stk-l2-out-21", "p0_ft": (15.82, 58.79), "p1_ft": (21.48, 75.88), "units": 6, "length_ft": 18.0, "faced": "double", "ring": "outer", "bay": 3},
        {"id": "stk-l2-out-22", "p0_ft": (21.03, 59.94), "p1_ft": (27.91, 76.57), "units": 6, "length_ft": 18.0, "faced": "double", "ring": "outer", "bay": 3},
        {"id": "stk-l2-out-23", "p0_ft": (26.6, 61.29), "p1_ft": (31.66, 72.17), "units": 4, "length_ft": 12.0, "faced": "double", "ring": "outer", "bay": 4},
        {"id": "stk-l2-out-24", "p0_ft": (31.86, 61.1), "p1_ft": (38.81, 74.4), "units": 5, "length_ft": 15.0, "faced": "double", "ring": "outer", "bay": 4},
        {"id": "stk-l2-out-25", "p0_ft": (33.57, 54.57), "p1_ft": (45.03, 72.17), "units": 7, "length_ft": 21.0, "faced": "double", "ring": "outer", "bay": 4},
        {"id": "stk-l2-out-26", "p0_ft": (38.12, 52.75), "p1_ft": (52.48, 71.98), "units": 8, "length_ft": 24.0, "faced": "double", "ring": "outer", "bay": 4},
        {"id": "stk-l2-out-27", "p0_ft": (42.54, 50.79), "p1_ft": (58.05, 69.11), "units": 8, "length_ft": 24.0, "faced": "double", "ring": "outer", "bay": 4},
        {"id": "stk-l2-out-28", "p0_ft": (46.7, 48.58), "p1_ft": (65.44, 68.02), "units": 9, "length_ft": 27.0, "faced": "double", "ring": "outer", "bay": 4},
        {"id": "stk-l2-out-29", "p0_ft": (50.46, 46.11), "p1_ft": (72.35, 66.63), "units": 10, "length_ft": 30.0, "faced": "double", "ring": "outer", "bay": 4},
    ),
    "level_3": (
        {"id": "stk-l3-01", "p0_ft": (-51.38, 13.11), "p1_ft": (-74.42, 19.8), "units": 8, "length_ft": 24.0, "faced": "double", "ring": "main", "bay": 1},
        {"id": "stk-l3-02", "p0_ft": (-49.61, 17.69), "p1_ft": (-72.04, 26.24), "units": 8, "length_ft": 24.0, "faced": "double", "ring": "main", "bay": 1},
        {"id": "stk-l3-03", "p0_ft": (-47.4, 22.15), "p1_ft": (-68.8, 33.03), "units": 8, "length_ft": 24.0, "faced": "double", "ring": "main", "bay": 1},
        {"id": "stk-l3-04", "p0_ft": (-45.21, 26.64), "p1_ft": (-65.53, 39.41), "units": 8, "length_ft": 24.0, "faced": "double", "ring": "main", "bay": 1},
        {"id": "stk-l3-05", "p0_ft": (-42.46, 30.84), "p1_ft": (-61.54, 45.4), "units": 8, "length_ft": 24.0, "faced": "double", "ring": "main", "bay": 1},
        {"id": "stk-l3-06", "p0_ft": (-43.66, 40.02), "p1_ft": (-54.53, 50.35), "units": 5, "length_ft": 15.0, "faced": "double", "ring": "main", "bay": 2},
        {"id": "stk-l3-07", "p0_ft": (-35.03, 39.49), "p1_ft": (-48.56, 55.55), "units": 7, "length_ft": 21.0, "faced": "double", "ring": "main", "bay": 2},
        {"id": "stk-l3-08", "p0_ft": (-31.38, 42.68), "p1_ft": (-45.06, 62.4), "units": 8, "length_ft": 24.0, "faced": "double", "ring": "main", "bay": 2},
        {"id": "stk-l3-09", "p0_ft": (-27.54, 45.6), "p1_ft": (-39.63, 66.34), "units": 8, "length_ft": 24.0, "faced": "double", "ring": "main", "bay": 2},
        {"id": "stk-l3-10", "p0_ft": (-23.37, 48.11), "p1_ft": (-33.5, 69.87), "units": 8, "length_ft": 24.0, "faced": "double", "ring": "main", "bay": 2},
        {"id": "stk-l3-11", "p0_ft": (-19.28, 50.13), "p1_ft": (-27.41, 72.71), "units": 8, "length_ft": 24.0, "faced": "double", "ring": "main", "bay": 2},
        {"id": "stk-l3-12", "p0_ft": (-14.85, 52.01), "p1_ft": (-21.1, 75.18), "units": 8, "length_ft": 24.0, "faced": "double", "ring": "main", "bay": 2},
        {"id": "stk-l3-13", "p0_ft": (-10.51, 61.33), "p1_ft": (-12.94, 76.13), "units": 5, "length_ft": 15.0, "faced": "double", "ring": "main", "bay": 3},
        {"id": "stk-l3-14", "p0_ft": (-3.87, 55.09), "p1_ft": (-5.23, 79.05), "units": 8, "length_ft": 24.0, "faced": "double", "ring": "main", "bay": 3},
        {"id": "stk-l3-15", "p0_ft": (0.89, 55.59), "p1_ft": (1.31, 79.58), "units": 8, "length_ft": 24.0, "faced": "double", "ring": "main", "bay": 3},
        {"id": "stk-l3-16", "p0_ft": (5.48, 55.51), "p1_ft": (7.94, 79.38), "units": 8, "length_ft": 24.0, "faced": "double", "ring": "main", "bay": 3},
        {"id": "stk-l3-17", "p0_ft": (10.17, 55.45), "p1_ft": (14.54, 79.05), "units": 8, "length_ft": 24.0, "faced": "double", "ring": "main", "bay": 3},
        {"id": "stk-l3-18", "p0_ft": (14.85, 55.01), "p1_ft": (21.91, 81.07), "units": 9, "length_ft": 27.0, "faced": "double", "ring": "main", "bay": 3},
        {"id": "stk-l3-19", "p0_ft": (19.59, 53.95), "p1_ft": (28.89, 79.3), "units": 9, "length_ft": 27.0, "faced": "double", "ring": "main", "bay": 3},
        {"id": "stk-l3-20", "p0_ft": (30.4, 63.64), "p1_ft": (36.73, 77.24), "units": 5, "length_ft": 15.0, "faced": "double", "ring": "main", "bay": 4},
        {"id": "stk-l3-21", "p0_ft": (29.95, 50.28), "p1_ft": (37.68, 63.13), "units": 5, "length_ft": 15.0, "faced": "double", "ring": "bay4_inner", "bay": 4},
        {"id": "stk-l3-22", "p0_ft": (34.21, 47.85), "p1_ft": (42.8, 60.14), "units": 5, "length_ft": 15.0, "faced": "double", "ring": "bay4_inner", "bay": 4},
        {"id": "stk-l3-23", "p0_ft": (38.45, 45.38), "p1_ft": (48.04, 56.91), "units": 5, "length_ft": 15.0, "faced": "double", "ring": "bay4_inner", "bay": 4},
        {"id": "stk-l3-24", "p0_ft": (42.32, 42.46), "p1_ft": (52.72, 53.26), "units": 5, "length_ft": 15.0, "faced": "double", "ring": "bay4_inner", "bay": 4},
        {"id": "stk-l3-25", "p0_ft": (45.89, 39.38), "p1_ft": (57.02, 49.44), "units": 5, "length_ft": 15.0, "faced": "double", "ring": "bay4_inner", "bay": 4},
        {"id": "stk-l3-b4out-01", "p0_ft": (39.23, 65.82), "p1_ft": (45.26, 76.19), "units": 4, "length_ft": 12.0, "faced": "double", "ring": "bay4_outer", "bay": 4},
        {"id": "stk-l3-b4out-02", "p0_ft": (44.45, 63.26), "p1_ft": (52.9, 75.66), "units": 5, "length_ft": 15.0, "faced": "double", "ring": "bay4_outer", "bay": 4},
        {"id": "stk-l3-b4out-03", "p0_ft": (49.26, 59.98), "p1_ft": (60.57, 73.99), "units": 6, "length_ft": 18.0, "faced": "double", "ring": "bay4_outer", "bay": 4},
        {"id": "stk-l3-b4out-04", "p0_ft": (54.26, 56.98), "p1_ft": (66.6, 70.08), "units": 6, "length_ft": 18.0, "faced": "double", "ring": "bay4_outer", "bay": 4},
        {"id": "stk-l3-b4out-05", "p0_ft": (58.39, 53.06), "p1_ft": (71.67, 65.21), "units": 6, "length_ft": 18.0, "faced": "double", "ring": "bay4_outer", "bay": 4},
        {"id": "stk-l3-se-wall", "p0_ft": (43.1, 29.47), "p1_ft": (75.14, 56.63), "units": 14, "length_ft": 42.0, "faced": "single", "ring": "se_wall", "bay": 4},
        {"id": "stk-l3-rbv-w", "p0_ft": (34.85, -22.5), "p1_ft": (34.85, -10.5), "units": 4, "length_ft": 12.0, "faced": "single", "ring": "rb_vault", "bay": 0},
        {"id": "stk-l3-rbv-01", "p0_ft": (38.36, -19.6), "p1_ft": (38.36, -10.6), "units": 3, "length_ft": 9.0, "faced": "double", "ring": "rb_vault", "bay": 0},
        {"id": "stk-l3-rbv-02", "p0_ft": (42.1, -19.6), "p1_ft": (42.1, -10.6), "units": 3, "length_ft": 9.0, "faced": "double", "ring": "rb_vault", "bay": 0},
        {"id": "stk-l3-rbv-03", "p0_ft": (45.49, -19.6), "p1_ft": (45.49, -10.6), "units": 3, "length_ft": 9.0, "faced": "double", "ring": "rb_vault", "bay": 0},
        {"id": "stk-l3-rbv-04", "p0_ft": (49.2, -19.6), "p1_ft": (49.2, -10.6), "units": 3, "length_ft": 9.0, "faced": "double", "ring": "rb_vault", "bay": 0},
        {"id": "stk-l3-rbv-05", "p0_ft": (52.5, -19.6), "p1_ft": (52.5, -10.6), "units": 3, "length_ft": 9.0, "faced": "double", "ring": "rb_vault", "bay": 0},
        {"id": "stk-l3-rbv-e", "p0_ft": (54.65, -22.5), "p1_ft": (54.65, -10.5), "units": 4, "length_ft": 12.0, "faced": "single", "ring": "rb_vault", "bay": 0},
    ),
}


def bookcase_centerline_params(spec: dict[str, Any]) -> dict[str, Any]:
    """Convert a ``BOOKCASE_CENTERLINES`` record into ``add_aalto_bookcase_ft`` kwargs."""
    x0, y0 = spec["p0_ft"]
    x1, y1 = spec["p1_ft"]
    dx, dy = float(x1) - float(x0), float(y1) - float(y0)
    return {
        "center_ft": (round(0.5 * (float(x0) + float(x1)), 4), round(0.5 * (float(y0) + float(y1)), 4)),
        "length_ft": round(math.hypot(dx, dy), 4),
        "angle_deg": round(math.degrees(math.atan2(dy, dx)), 3),
        "units": int(spec["units"]),
        "double_sided": spec["faced"] == "double",
    }


# Canonical WP "X" world position on Level 3 (05-a5): 3'-8" west of WP #3 straddling the 2-tread entry step.
CONTROL_COUNTER_WORLD_ORIGIN_FT: tuple[float, float] = (-3.67, -2.5)


def get_control_counter_geometry_ft(
    origin_ft: tuple[float, float] = (0.0, 0.0),
) -> dict[str, Any]:
    """Return canonical 5-WP Control Counter keyhole geometry translated to ``origin_ft``.

    Local coordinates are measured directly from ``27-a26`` (``1/2" = 1'-0"``) with ``WP "X"`` at
    ``(0.0, 0.0)`` and North = ``+Y``. Passing ``(0.0, 0.0)`` emits ``PLAN/A26`` verbatim; passing
    ``CONTROL_COUNTER_WORLD_ORIGIN_FT`` anchors the exact same counter onto ``05-a5`` (Level 3).
    """
    ox, oy = float(origin_ft[0]), float(origin_ft[1])

    def _arc(c: tuple[float, float], r: float, a0: float, a1: float, n: int = 24) -> list[tuple[float, float]]:
        return [
            (
                c[0] + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
                c[1] + r * math.sin(math.radians(a0 + (a1 - a0) * i / n)),
            )
            for i in range(n + 1)
        ]

    def _pt_on(c: tuple[float, float], r: float, deg: float) -> tuple[float, float]:
        rad = math.radians(deg)
        return (c[0] + r * math.cos(rad), c[1] + r * math.sin(rad))

    def _shift(pts: list[tuple[float, float]]) -> list[list[float]]:
        return [[round(p[0] + ox, 3), round(p[1] + oy, 3)] for p in pts]

    wp_x = (0.0, 0.0)
    wp_e = (0.04, 12.51)
    wp_d = (2.28, 15.62)
    wp_b = (4.88, 15.40)
    wp_c = (3.36, 11.06)

    # Part 1: South Horseshoe + West & East Straight Arms + Concave Elbows to Dutch Doors
    r_in, r_out, r_rail = 2.40, 4.72, 5.05

    w_ux, w_uy = math.cos(math.radians(94.0)), math.sin(math.radians(94.0))
    w_in0, w_out0 = _pt_on(wp_x, r_in, 184.0), _pt_on(wp_x, r_out, 184.0)
    w_in1 = (w_in0[0] + 8.65 * w_ux, w_in0[1] + 8.65 * w_uy)
    w_out1 = (w_out0[0] + 8.65 * w_ux, w_out0[1] + 8.65 * w_uy)
    ang_we_in0 = (math.degrees(math.atan2(w_in1[1] - wp_e[1], w_in1[0] - wp_e[0])) + 360.0) % 360.0
    ang_we_out0 = (math.degrees(math.atan2(w_out1[1] - wp_e[1], w_out1[0] - wp_e[0])) + 360.0) % 360.0
    r_we_in = math.hypot(w_in1[0] - wp_e[0], w_in1[1] - wp_e[1])
    r_we_out = math.hypot(w_out1[0] - wp_e[0], w_out1[1] - wp_e[1])

    e_ux, e_uy = math.cos(math.radians(74.5)), math.sin(math.radians(74.5))
    e_in0, e_out0 = _pt_on(wp_x, r_in, -15.5), _pt_on(wp_x, r_out, -15.5)
    e_in1 = (e_in0[0] + 9.95 * e_ux, e_in0[1] + 9.95 * e_uy)
    e_out1 = (e_out0[0] + 9.95 * e_ux, e_out0[1] + 9.95 * e_uy)
    ang_ed_in0 = math.degrees(math.atan2(e_in1[1] - wp_d[1], e_in1[0] - wp_d[0]))
    ang_ed_out0 = math.degrees(math.atan2(e_out1[1] - wp_d[1], e_out1[0] - wp_d[0]))
    r_ed_in = math.hypot(e_in1[0] - wp_d[0], e_in1[1] - wp_d[1])
    r_ed_out = math.hypot(e_out1[0] - wp_d[0], e_out1[1] - wp_d[1])

    south_outer = (
        _arc(wp_e, r_we_out, 180.0, ang_we_out0, 10)
        + [w_out1, w_out0]
        + _arc(wp_x, r_out, 184.0, 344.5, 22)
        + [e_out0, e_out1]
        + _arc(wp_d, r_ed_out, ang_ed_out0, -25.0, 10)
    )
    south_inner = (
        _arc(wp_d, r_ed_in, -25.0, ang_ed_in0, 10)
        + [e_in1, e_in0]
        + _arc(wp_x, r_in, 344.5, 184.0, 22)
        + [w_in0, w_in1]
        + _arc(wp_e, r_we_in, ang_we_in0, 180.0, 10)
    )
    south_poly = south_outer + south_inner

    # Part 2: North Sweeping Crown (WP_C arc smoothly into WP_B East Lobe)
    north_outer = _arc(wp_c, 10.22, 155.0, 106.0, 14) + _arc(wp_b, 5.75, 102.0, 0.0, 18)
    north_inner = _arc(wp_b, 3.83, 0.0, 102.0, 18) + _arc(wp_c, 8.30, 106.0, 155.0, 14)
    north_poly = north_outer + north_inner

    rail_arc = _arc(wp_x, r_rail, 184.0, 344.5, 22)

    # Dutch door swing arcs (west swings south from north jamb; east swings south from north jamb)
    west_hinge = _pt_on(wp_c, 10.22, 155.0)
    west_door_arc = _arc(west_hinge, 2.40, 155.0, 252.0, 12)
    east_hinge = _pt_on(wp_b, 5.75, 0.0)
    east_door_arc = _arc(east_hinge, 2.50, 0.0, -90.0, 12)

    # 2-tread floor transition lines (1'-0" treads at local y = 0.0, -1.0, -2.0)
    step_lines = [
        _shift([(-8.0, sy), (9.5, sy)]) for sy in (0.0, -1.0, -2.0)
    ]

    return {
        "wps": {
            label: [round(pt[0] + ox, 3), round(pt[1] + oy, 3)]
            for label, pt in (
                ("WPX", wp_x),
                ("WPE", wp_e),
                ("WPD", wp_d),
                ("WPB", wp_b),
                ("WPC", wp_c),
            )
        },
        "south_poly": _shift(south_poly),
        "north_poly": _shift(north_poly),
        "rail_arc": _shift(rail_arc),
        "west_door_arc": _shift(west_door_arc),
        "east_door_arc": _shift(east_door_arc),
        "step_lines": step_lines,
    }
