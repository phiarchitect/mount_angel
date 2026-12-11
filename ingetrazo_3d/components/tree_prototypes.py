"""
Isotropic Canonical Architectural Tree Prototypes (Hybrid C + B + D Pipeline)
for Alvar Aalto's Mount Angel Abbey Library.

CRITICAL GEOMETRIC DESIGN PRINCIPLE:
  Every instanced species prototype is authored in its TRUE CANONICAL ASPECT RATIO
  (`R = 1.0`, `H = SPECIES_CANONICAL_HR[species]`: Sequoia 4.25, Cedar 2.65,
  Beech 2.60, Oak 2.70) and instanced with `scale = (r_m, r_m * jitter, h_m / HR)`
  so `sz / sx ≈ 1.0`. This guarantees 100% isotropic branch cross-sections, leaf
  cards, needle sprays, and precision contour wafers with zero vertical stretching.

Implements the 3 complementary representations of the Hybrid C + B + D pipeline:
  - Approach C (`tree_c_<species>`): Real-time WebGL2 `Solid` mode — hardware-instanced
    3D branch skeletons + cupped 4-tri arched botanical sprig cards sampling the shared
    1024x1024 `foliage_atlas.webp` with smooth outward-blended crown normals and
    perforated dappled solar shadows.
  - Approach B (`tree_b_<species>`): Real-time WebGL2 `Ghost` / Architectural Maquette
    mode (and strict 2-manifold closed IngeTrazo `.igz`/`.obj` geometry) — full-height
    turned-walnut architectural spine & cantilevered branch struts + 20-sided Aalto-curve
    frosted celadon contour wafers.
  - Approach D (`tree_d_<species>_v{0,1}`): Offline Blender 5.2 Cycles hero botanical
    trees — 2 linked-datablock variants per species (8 master meshes) with deep 3-level
    3D skeletons + 240-310 multi-scale botanical sprigs.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

Vec3 = tuple[float, float, float]
RGB = tuple[float, float, float]
UV = tuple[float, float]

SPECIES_LIST: tuple[str, ...] = (
    "giant_sequoia",
    "cedar_lebanon",
    "copper_beech",
    "oak",
)

# Extended 5-species catalog for the Phase 2 Mount Angel Broad-Site GIS/LiDAR Forest
BROAD_SPECIES_LIST: tuple[str, ...] = (
    *SPECIES_LIST,
    "douglas_fir",
)

# Canonical Height / Radius ratios (prototypes built at R = 1.0, H = HR -> isotropic instancing)
SPECIES_CANONICAL_HR: dict[str, float] = {
    "giant_sequoia": 4.25,
    "cedar_lebanon": 2.65,
    "copper_beech": 2.60,
    "oak": 2.70,
    "douglas_fir": 3.85,
}

# Atlas UV rectangles (u0, v0, u1, v1) with OpenGL / Blender V=0 bottom, V=1 top
ATLAS_UV: dict[str, tuple[float, float, float, float]] = {
    "giant_sequoia": (0.006, 0.506, 0.494, 0.994),
    "cedar_lebanon": (0.506, 0.506, 0.994, 0.994),
    "copper_beech": (0.006, 0.006, 0.494, 0.494),
    "oak": (0.506, 0.006, 0.994, 0.494),
    "douglas_fir": (0.006, 0.506, 0.494, 0.994),
}


def _vsub(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _vadd(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _vmul(a: Vec3, s: float) -> Vec3:
    return (a[0] * s, a[1] * s, a[2] * s)


def _vcross(a: Vec3, b: Vec3) -> Vec3:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _vnorm(a: Vec3) -> Vec3:
    length = math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])
    return (a[0] / length, a[1] / length, a[2] / length) if length > 1e-8 else (0.0, 0.0, 1.0)


def _vlerp(a: Vec3, b: Vec3, t: float) -> Vec3:
    return (
        a[0] + (b[0] - a[0]) * t,
        a[1] + (b[1] - a[1]) * t,
        a[2] + (b[2] - a[2]) * t,
    )


def _clerp(a: RGB, b: RGB, t: float) -> RGB:
    t = max(0.0, min(1.0, t))
    return (
        a[0] + (b[0] - a[0]) * t,
        a[1] + (b[1] - a[1]) * t,
        a[2] + (b[2] - a[2]) * t,
    )


def _cscale(c: RGB, s: float) -> RGB:
    return (
        max(0.0, min(1.0, c[0] * s)),
        max(0.0, min(1.0, c[1] * s)),
        max(0.0, min(1.0, c[2] * s)),
    )


def _basis_from_dir(d: Vec3) -> tuple[Vec3, Vec3, Vec3]:
    u = _vnorm(d)
    ref = (1.0, 0.0, 0.0) if abs(u[2]) > 0.85 else (0.0, 0.0, 1.0)
    t = _vnorm(_vcross(ref, u))
    b = _vnorm(_vcross(u, t))
    return u, t, b


def _outward_crown_normal(pt: Vec3, crown_center: Vec3, z_scale: float = 1.0) -> Vec3:
    return _vnorm(
        (
            pt[0] - crown_center[0],
            pt[1] - crown_center[1],
            (pt[2] - crown_center[2]) * z_scale + 0.25,
        )
    )


@dataclass
class TreeMeshData:
    """Lightweight triangle-soup container shared by WebGL2 JSON & Blender Cycles."""

    name: str
    pos: list[float] = field(default_factory=list)
    nrm: list[float] = field(default_factory=list)
    col: list[float] = field(default_factory=list)
    uv: list[float] = field(default_factory=list)
    mat_ids: list[int] = field(default_factory=list)  # 0=bark, 1=foliage, 2=alpha_card, 3=maquette
    edge_pos: list[float] = field(default_factory=list)

    @property
    def tri_count(self) -> int:
        return len(self.pos) // 9

    def add_tri(
        self,
        p0: Vec3,
        p1: Vec3,
        p2: Vec3,
        c0: RGB,
        c1: RGB | None = None,
        c2: RGB | None = None,
        n0: Vec3 | None = None,
        n1: Vec3 | None = None,
        n2: Vec3 | None = None,
        uv0: UV = (0.0, 0.0),
        uv1: UV = (0.0, 0.0),
        uv2: UV = (0.0, 0.0),
        mat_id: int = 1,
        alpha: float = 1.0,
    ) -> None:
        if n0 is None or n1 is None or n2 is None:
            fn = _vnorm(_vcross(_vsub(p1, p0), _vsub(p2, p0)))
            n0 = n0 or fn
            n1 = n1 or fn
            n2 = n2 or fn
        c1 = c1 or c0
        c2 = c2 or c0
        self.pos.extend((*p0, *p1, *p2))
        self.nrm.extend((*n0, *n1, *n2))
        self.col.extend((*c0, alpha, *c1, alpha, *c2, alpha))
        self.uv.extend((*uv0, *uv1, *uv2))
        self.mat_ids.append(mat_id)

    def add_quad(
        self,
        p0: Vec3,
        p1: Vec3,
        p2: Vec3,
        p3: Vec3,
        c0: RGB,
        c1: RGB | None = None,
        c2: RGB | None = None,
        c3: RGB | None = None,
        n0: Vec3 | None = None,
        n1: Vec3 | None = None,
        n2: Vec3 | None = None,
        n3: Vec3 | None = None,
        uv0: UV = (0.0, 0.0),
        uv1: UV = (0.0, 0.0),
        uv2: UV = (0.0, 0.0),
        uv3: UV = (0.0, 0.0),
        mat_id: int = 1,
        alpha: float = 1.0,
    ) -> None:
        c1 = c1 or c0
        c2 = c2 or c0
        c3 = c3 or c0
        self.add_tri(p0, p1, p2, c0, c1, c2, n0, n1, n2, uv0, uv1, uv2, mat_id=mat_id, alpha=alpha)
        self.add_tri(p0, p2, p3, c0, c2, c3, n0, n2, n3, uv0, uv2, uv3, mat_id=mat_id, alpha=alpha)

    def add_edge(self, a: Vec3, b: Vec3) -> None:
        self.edge_pos.extend((*a, *b))

    def to_web_component_dict(self, *, include_uv: bool = False) -> dict:
        """Serialize into the exact Mount Angel WebGL2 component JSON schema."""

        def r3(vals: list[float]) -> list[float]:
            return [round(v, 3) for v in vals]

        payload: dict = {
            "id": self.name,
            "opaque_pos": r3(self.pos),
            "opaque_nrm": r3(self.nrm),
            "opaque_col": r3(self.col),
            "trans_pos": [],
            "trans_nrm": [],
            "trans_col": [],
            "edge_pos": r3(self.edge_pos),
        }
        if include_uv:
            payload["opaque_uv"] = r3(self.uv)
        return payload


def add_curved_branch(
    mesh: TreeMeshData,
    pts: list[Vec3],
    radii: list[float],
    sides: int,
    bark_base: RGB,
    bark_tip: RGB | None = None,
    *,
    cap_start: bool = True,
    cap_end: bool = True,
    smooth: bool = True,
    mat_id: int = 0,
    flute_base: float = 0.0,
) -> None:
    """Sweep a tapered 2-manifold closed bark trunk or branch along 3D polyline `pts`."""
    bark_tip = bark_tip or bark_base
    n_seg = len(pts)
    if n_seg < 2:
        return
    rings: list[list[Vec3]] = []
    ring_nrms: list[list[Vec3]] = []
    ring_cols: list[RGB] = []

    _, t, b = _basis_from_dir(_vsub(pts[1], pts[0]))
    for k in range(n_seg):
        frac = k / (n_seg - 1)
        if k == 0:
            tang = _vnorm(_vsub(pts[1], pts[0]))
        elif k == n_seg - 1:
            tang = _vnorm(_vsub(pts[-1], pts[-2]))
        else:
            tang = _vnorm(_vsub(pts[k + 1], pts[k - 1]))
        dot_ut = t[0] * tang[0] + t[1] * tang[1] + t[2] * tang[2]
        t_new = _vsub(t, _vmul(tang, dot_ut))
        if math.sqrt(t_new[0] ** 2 + t_new[1] ** 2 + t_new[2] ** 2) < 1e-4:
            _, t_new, b_new = _basis_from_dir(tang)
        else:
            t_new = _vnorm(t_new)
            b_new = _vnorm(_vcross(tang, t_new))
        t, b = t_new, b_new

        rad = radii[k]
        rpts: list[Vec3] = []
        rnrms: list[Vec3] = []
        flute_w = flute_base * max(0.0, 1.0 - frac * 3.0)
        for i in range(sides):
            ang = (2.0 * math.pi * i) / sides
            ca, sa = math.cos(ang), math.sin(ang)
            radial = (
                t[0] * ca + b[0] * sa,
                t[1] * ca + b[1] * sa,
                t[2] * ca + b[2] * sa,
            )
            r_mod = rad * (1.0 + flute_w * math.cos(5.0 * ang))
            rpts.append(_vadd(pts[k], _vmul(radial, r_mod)))
            rnrms.append(_vnorm(radial))
        rings.append(rpts)
        ring_nrms.append(rnrms)
        ring_cols.append(_clerp(bark_base, bark_tip, frac))

    for k in range(n_seg - 1):
        r0, r1 = rings[k], rings[k + 1]
        n0, n1 = ring_nrms[k], ring_nrms[k + 1]
        c0, c1 = ring_cols[k], ring_cols[k + 1]
        for i in range(sides):
            j = (i + 1) % sides
            if smooth:
                mesh.add_quad(
                    r0[i], r0[j], r1[j], r1[i],
                    c0, c0, c1, c1,
                    n0[i], n0[j], n1[j], n1[i],
                    mat_id=mat_id,
                )
            else:
                mesh.add_quad(r0[i], r0[j], r1[j], r1[i], c0, c0, c1, c1, mat_id=mat_id)

    # Bottom start cap (outward -tang_0 normal -> closed 2-manifold)
    if cap_start and radii[0] > 1e-4:
        base_c = pts[0]
        r_first = rings[0]
        for i in range(sides):
            j = (i + 1) % sides
            mesh.add_tri(r_first[j], r_first[i], base_c, ring_cols[0], mat_id=mat_id)

    # Top end cap (outward +tang_end normal -> closed 2-manifold)
    if cap_end and radii[-1] > 1e-4:
        tip_c = pts[-1]
        r_last = rings[-1]
        for i in range(sides):
            j = (i + 1) % sides
            mesh.add_tri(r_last[i], r_last[j], tip_c, ring_cols[-1], mat_id=mat_id)


# =============================================================================
# APPROACH B: MUSEUM ARCHITECTURAL MAQUETTE (GHOST MODE & WATERTIGHT .IGZ)
# =============================================================================


def _add_contour_wafer(
    mesh: TreeMeshData,
    cx: float,
    cy: float,
    z_mid: float,
    rx: float,
    ry: float,
    thickness: float,
    sides: int,
    rot: float,
    seed: float,
    wobble: float,
    col_top: RGB,
    col_edge: RGB,
) -> None:
    z0, z1 = z_mid - 0.5 * thickness, z_mid + 0.5 * thickness
    cr, sr = math.cos(rot), math.sin(rot)
    bot_r: list[Vec3] = []
    top_r: list[Vec3] = []
    for i in range(sides):
        ang = (2.0 * math.pi * i) / sides
        sc = 1.0 + wobble * (
            0.62 * math.sin(2.0 * ang + seed) + 0.38 * math.cos(3.0 * ang - 1.4 * seed)
        )
        lx, ly = math.cos(ang) * rx * sc, math.sin(ang) * ry * sc
        wx, wy = cx + lx * cr - ly * sr, cy + lx * sr + ly * cr
        bot_r.append((wx, wy, z0))
        top_r.append((wx, wy, z1))

    c_bot = _cscale(col_top, 0.88)
    n_up, n_dn = (0.0, 0.0, 1.0), (0.0, 0.0, -1.0)
    ct, cb = (cx, cy, z1), (cx, cy, z0)
    for i in range(sides):
        j = (i + 1) % sides
        mesh.add_tri(ct, top_r[i], top_r[j], col_top, col_top, col_top, n_up, n_up, n_up, mat_id=3)
        mesh.add_tri(cb, bot_r[j], bot_r[i], c_bot, c_bot, c_bot, n_dn, n_dn, n_dn, mat_id=3)
        mesh.add_quad(bot_r[i], bot_r[j], top_r[j], top_r[i], col_edge, mat_id=3)
        mesh.add_edge(top_r[i], top_r[j])


def build_approach_b_prototype(species: str) -> TreeMeshData:
    """
    Approach B — Museum-Grade Architectural Maquette (Canonical R=1.0, H=HR).
    Every contour wafer is 100% physically anchored to a continuous turned-walnut
    architectural spine and cantilevered branch struts, with strict 2-manifold closure.
    """
    mesh = TreeMeshData(f"tree_b_{species}")
    hr = SPECIES_CANONICAL_HR[species]
    wood_dark, wood_mid = (0.24, 0.19, 0.15), (0.31, 0.25, 0.20)
    palettes = {
        "giant_sequoia": ((0.40, 0.49, 0.43), (0.31, 0.39, 0.34)),
        "cedar_lebanon": ((0.50, 0.59, 0.55), (0.39, 0.48, 0.44)),
        "copper_beech": ((0.52, 0.42, 0.43), (0.42, 0.33, 0.34)),
        "oak": ((0.53, 0.58, 0.47), (0.43, 0.48, 0.38)),
        "douglas_fir": ((0.35, 0.45, 0.39), (0.26, 0.35, 0.30)),
    }
    col_top, col_edge = palettes[species]

    if species in ("giant_sequoia", "douglas_fir"):
        add_curved_branch(
            mesh,
            [(0.0, 0.0, -0.25), (0.0, 0.0, hr * 0.99)],
            [0.11, 0.022],
            sides=10,
            bark_base=wood_dark,
            bark_tip=wood_mid,
        )
        n_wafers = 14
        for k in range(n_wafers):
            t = k / (n_wafers - 1)
            z = hr * (0.16 + 0.82 * t)
            rad = max(0.15, (1.0 - 0.83 * (t**1.45)) * (0.94 + 0.10 * math.sin(t * math.pi)))
            _add_contour_wafer(
                mesh,
                0.0,
                0.0,
                z,
                rad,
                rad * 0.96,
                thickness=0.055,
                sides=20,
                rot=k * 0.42,
                seed=1.3 + k * 0.7,
                wobble=0.08,
                col_top=_cscale(col_top, 0.88 + 0.20 * t),
                col_edge=col_edge,
            )

    elif species == "cedar_lebanon":
        add_curved_branch(
            mesh,
            [(0.0, 0.0, -0.22), (0.02, 0.01, hr * 0.24), (0.02, 0.01, hr * 0.965)],
            [0.105, 0.072, 0.018],
            sides=10,
            bark_base=wood_dark,
            bark_tip=wood_mid,
        )
        decks = [
            (0.28, 0.38, 0.08, 0.60, 0.48, 0.20, True),
            (0.37, -0.34, 0.26, 0.62, 0.48, 2.35, True),
            (0.47, 0.08, -0.38, 0.58, 0.46, 4.40, True),
            (0.56, 0.32, 0.20, 0.54, 0.44, 0.85, True),
            (0.66, -0.28, -0.16, 0.54, 0.44, 3.60, True),
            (0.75, 0.14, -0.18, 0.48, 0.40, 5.20, True),
            (0.83, -0.10, 0.10, 0.46, 0.38, 1.80, False),
            (0.90, 0.03, 0.02, 0.40, 0.34, 0.45, False),
            (0.96, 0.01, 0.01, 0.26, 0.22, 2.90, False),
        ]
        for idx, (zf, ox, oy, rx, ry, rot, strut) in enumerate(decks):
            z = hr * zf
            if strut:
                add_curved_branch(
                    mesh,
                    [(0.02, 0.01, hr * max(0.18, zf - 0.11)), (ox * 0.72, oy * 0.72, z - 0.02)],
                    [0.034, 0.015],
                    sides=6,
                    bark_base=wood_dark,
                    bark_tip=wood_mid,
                )
            _add_contour_wafer(
                mesh,
                ox,
                oy,
                z,
                rx,
                ry,
                thickness=0.044,
                sides=20,
                rot=rot,
                seed=2.4 + idx * 1.1,
                wobble=0.10,
                col_top=_cscale(col_top, 0.88 + 0.18 * (idx / (len(decks) - 1))),
                col_edge=col_edge,
            )

    else:
        add_curved_branch(
            mesh,
            [(0.0, 0.0, -0.22), (0.0, 0.0, hr * 0.32), (0.0, 0.0, hr * 0.985)],
            [0.090, 0.056, 0.016],
            sides=10,
            bark_base=wood_dark,
            bark_tip=wood_mid,
        )
        for k in range(3):
            a = k * (2.0 * math.pi / 3.0) + 0.45
            add_curved_branch(
                mesh,
                [(0.0, 0.0, hr * 0.28), (math.cos(a) * 0.44, math.sin(a) * 0.44, hr * 0.65)],
                [0.034, 0.014],
                sides=6,
                bark_base=wood_dark,
                bark_tip=wood_mid,
            )
        levels = [
            (0.35, 0.04, -0.03, 0.62),
            (0.44, -0.04, 0.04, 0.86),
            (0.53, 0.03, 0.02, 0.98),
            (0.62, -0.03, -0.04, 0.96),
            (0.70, 0.03, 0.03, 0.86),
            (0.78, -0.02, 0.02, 0.72),
            (0.85, 0.01, -0.01, 0.54),
            (0.92, 0.00, 0.00, 0.36),
            (0.98, 0.00, 0.00, 0.18),
        ]
        for idx, (zf, ox, oy, rad) in enumerate(levels):
            _add_contour_wafer(
                mesh,
                ox,
                oy,
                hr * zf,
                rad,
                rad * 0.93,
                thickness=0.042,
                sides=20,
                rot=idx * 0.55,
                seed=3.7 + idx * 0.9,
                wobble=0.09,
                col_top=_cscale(col_top, 0.88 + 0.18 * (idx / (len(levels) - 1))),
                col_edge=col_edge,
            )

    return mesh


# =============================================================================
# APPROACH C: REAL-TIME WEBGL2 ALPHA-CUTOUT BOTANICAL SPRIG CARDS (ISOTROPIC)
# =============================================================================


def _add_arched_foliage_card(
    mesh: TreeMeshData,
    origin: Vec3,
    fwd: Vec3,
    right: Vec3,
    length: float,
    width: float,
    arch_h: float,
    cup_d: float,
    uv_rect: tuple[float, float, float, float],
    crown_c: Vec3,
    tint: RGB,
    z_scale: float = 0.75,
    flip_u: bool = False,
) -> None:
    """4-triangle arched & cupped botanical sprig card with outward-blended crown normals."""
    u_dir = _vnorm(fwd)
    r_dir = _vnorm(right)
    up_dir = _vnorm(_vcross(r_dir, u_dir))
    r_dir = _vnorm(_vcross(u_dir, up_dir))

    u0, v0, u1, v1 = uv_rect
    if flip_u:
        u0, u1 = u1, u0
    v_mid = 0.5 * (v0 + v1)

    def pt(t: float, s: float, lift: float) -> Vec3:
        return _vadd(
            _vadd(_vadd(origin, _vmul(u_dir, t * length)), _vmul(r_dir, s * width)),
            _vmul(up_dir, lift),
        )

    p_bl = pt(0.00, -0.46, -cup_d * 0.35)
    p_br = pt(0.00, 0.46, -cup_d * 0.35)
    p_ml = pt(0.52, -0.50, arch_h - cup_d)
    p_mr = pt(0.52, 0.50, arch_h - cup_d)
    p_tl = pt(1.00, -0.45, arch_h * 0.35 - cup_d * 0.5)
    p_tr = pt(1.00, 0.45, arch_h * 0.35 - cup_d * 0.5)

    def n_and_c(p: Vec3, t_frac: float) -> tuple[Vec3, RGB]:
        oc = _outward_crown_normal(p, crown_c, z_scale)
        n = _vnorm(_vadd(_vmul(up_dir, 0.22), _vmul(oc, 0.78)))
        ao = 0.88 + 0.16 * t_frac + 0.08 * max(0.0, oc[2])
        return n, _cscale(tint, ao)

    n_bl, c_bl = n_and_c(p_bl, 0.0)
    n_br, c_br = n_and_c(p_br, 0.0)
    n_ml, c_ml = n_and_c(p_ml, 0.55)
    n_mr, c_mr = n_and_c(p_mr, 0.55)
    n_tl, c_tl = n_and_c(p_tl, 1.0)
    n_tr, c_tr = n_and_c(p_tr, 1.0)

    mesh.add_quad(
        p_bl, p_br, p_mr, p_ml,
        c_bl, c_br, c_mr, c_ml,
        n_bl, n_br, n_mr, n_ml,
        (u0, v0), (u1, v0), (u1, v_mid), (u0, v_mid),
        mat_id=2,
    )
    mesh.add_quad(
        p_ml, p_mr, p_tr, p_tl,
        c_ml, c_mr, c_tr, c_tl,
        n_ml, n_mr, n_tr, n_tl,
        (u0, v_mid), (u1, v_mid), (u1, v1), (u0, v1),
        mat_id=2,
    )


def build_approach_c_prototype(species: str) -> TreeMeshData:
    """
    Approach C — Canonical Isotropic (R=1.0, H=HR) Real-Time ArchViz Alpha-Cutout Sprig Cards.
    ~520-660 tris/prototype, shared 1024x1024 atlas, lush botanical silhouettes.
    """
    mesh = TreeMeshData(f"tree_c_{species}")
    hr = SPECIES_CANONICAL_HR[species]
    rng = random.Random(
        {
            "giant_sequoia": 103,
            "cedar_lebanon": 211,
            "copper_beech": 307,
            "oak": 409,
            "douglas_fir": 521,
        }[species]
    )
    uv_rect = ATLAS_UV[species]

    if species in ("giant_sequoia", "douglas_fir"):
        is_fir = species == "douglas_fir"
        bark_base = (0.21, 0.17, 0.14) if is_fir else (0.31, 0.18, 0.13)
        bark_tip = (0.17, 0.14, 0.11) if is_fir else (0.24, 0.14, 0.10)
        fol_tint_base = (0.76, 0.87, 0.74) if is_fir else (1.0, 1.0, 1.0)
        z_start = 0.21 if is_fir else 0.14
        add_curved_branch(
            mesh,
            [
                (0.0, 0.0, -0.25),
                (0.01, -0.01, hr * 0.16),
                (0.02, 0.01, hr * 0.48),
                (-0.01, 0.01, hr * 0.78),
                (0.0, 0.0, hr * 0.94),
            ],
            [0.16 if is_fir else 0.21, 0.115 if is_fir else 0.145, 0.082 if is_fir else 0.105, 0.048 if is_fir else 0.060, 0.016 if is_fir else 0.020],
            sides=8,
            bark_base=bark_base,
            bark_tip=bark_tip,
            flute_base=0.14,
        )
        crown_c = (0.0, 0.0, hr * (0.55 if is_fir else 0.50))

        golden = 2.39996323
        n_cards = 96 if is_fir else 108
        for k in range(n_cards):
            t = k / (n_cards - 1)
            z = hr * (z_start + (0.98 - z_start) * (t**0.94)) + rng.uniform(-0.04, 0.04)
            env = (1.0 - (0.80 if is_fir else 0.72) * (t**1.32 if is_fir else t**1.48)) * (
                0.90 + 0.16 * math.sin(t * math.pi * 0.86)
            )
            az = k * golden + rng.uniform(-0.18, 0.18)
            ca, sa = math.cos(az), math.sin(az)
            pitch = (-0.36 if is_fir else -0.32) * (1.0 - t) + 0.52 * (t**1.55) + rng.uniform(-0.12, 0.12)
            fwd = (ca * math.cos(pitch), sa * math.cos(pitch), math.sin(pitch))
            r_h = (-sa, ca, 0.0)
            up_b = _vnorm(_vcross(r_h, fwd))
            roll = (
                rng.uniform(-0.48, 0.48)
                if (k % 3 != 0)
                else rng.choice((-1.0, 1.0)) * rng.uniform(0.75, 1.15)
            )
            right = _vadd(_vmul(r_h, math.cos(roll)), _vmul(up_b, math.sin(roll)))
            clen = max(0.32, env * rng.uniform(0.86, 1.12))
            cwid = clen * rng.uniform(0.84, 1.06)
            orig = (ca * 0.04, sa * 0.04, z)
            tint = _cscale(fol_tint_base, 0.88 + 0.20 * t + rng.uniform(-0.05, 0.05))
            _add_arched_foliage_card(
                mesh,
                orig,
                fwd,
                right,
                clen,
                cwid,
                arch_h=clen * 0.18,
                cup_d=cwid * 0.07,
                uv_rect=uv_rect,
                crown_c=crown_c,
                tint=tint,
                z_scale=0.35,
                flip_u=(k % 2 == 1),
            )

        for k in range(6):
            az = k * (2.0 * math.pi / 6.0) + 0.3
            ca, sa = math.cos(az), math.sin(az)
            fwd = _vnorm((ca * 0.32, sa * 0.32, 0.94))
            _add_arched_foliage_card(
                mesh,
                (ca * 0.03, sa * 0.03, hr * 0.91),
                fwd,
                (-sa, ca, 0.0),
                0.44,
                0.38,
                0.06,
                0.02,
                uv_rect,
                crown_c,
                _cscale(fol_tint_base, 1.05),
                z_scale=0.5,
                flip_u=(k % 2 == 1),
            )

    elif species == "cedar_lebanon":
        bark0, bark1 = (0.21, 0.18, 0.15), (0.27, 0.23, 0.19)
        add_curved_branch(
            mesh,
            [
                (0.0, 0.0, -0.22),
                (0.02, -0.01, hr * 0.12),
                (0.05, 0.02, hr * 0.28),
                (0.03, 0.03, hr * 0.58),
                (0.01, 0.01, hr * 0.86),
            ],
            [0.135, 0.102, 0.082, 0.050, 0.020],
            sides=7,
            bark_base=bark0,
            bark_tip=bark1,
            flute_base=0.14,
        )
        crown_c = (0.0, 0.0, hr * 0.56)

        limb_defs = [
            (0.19, 0.29, 0.08, 0.94, 0.055),
            (0.22, 0.34, 2.05, 0.98, 0.054),
            (0.27, 0.41, 4.10, 0.94, 0.050),
            (0.34, 0.49, 1.05, 0.90, 0.046),
            (0.42, 0.58, 3.15, 0.86, 0.042),
            (0.50, 0.66, 5.18, 0.80, 0.036),
            (0.58, 0.74, 1.92, 0.72, 0.032),
            (0.66, 0.81, 4.45, 0.64, 0.026),
            (0.74, 0.87, 0.65, 0.56, 0.022),
        ]
        for zf, ze, az, reach, rl in limb_defs:
            ca, sa = math.cos(az), math.sin(az)
            p0 = (0.03, 0.02, hr * zf)
            p1 = (ca * reach * 0.48, sa * reach * 0.48, hr * (zf + (ze - zf) * 0.58))
            p2 = (ca * reach * 0.86, sa * reach * 0.86, hr * ze)
            add_curved_branch(
                mesh, [p0, p1, p2], [rl, rl * 0.62, rl * 0.24], sides=5, bark_base=bark0, bark_tip=bark1
            )

            for j in range(9):
                u = 0.18 + 0.82 * (j / 8.0)
                bp = _vlerp(p0, p2, u)
                ang_j = az + (j - 4.0) * 0.28 + rng.uniform(-0.18, 0.18)
                ca_j, sa_j = math.cos(ang_j), math.sin(ang_j)
                pitch = rng.uniform(-0.14, 0.24)
                fwd = (ca_j * math.cos(pitch), sa_j * math.cos(pitch), math.sin(pitch))
                r_h = (-sa_j, ca_j, 0.0)
                up_b = _vnorm(_vcross(r_h, fwd))
                roll = (
                    rng.uniform(-0.34, 0.34)
                    if (j % 3 != 1)
                    else rng.choice((-1.0, 1.0)) * rng.uniform(0.55, 0.85)
                )
                right = _vadd(_vmul(r_h, math.cos(roll)), _vmul(up_b, math.sin(roll)))
                clen = rng.uniform(0.46, 0.66) * (1.06 - 0.20 * ze)
                cwid = clen * rng.uniform(1.05, 1.28)
                orig = (bp[0] - ca_j * 0.14, bp[1] - sa_j * 0.14, bp[2] + rng.uniform(-0.04, 0.07))
                tint = _cscale((1.0, 1.0, 1.0), 0.90 + 0.18 * ze + rng.uniform(-0.05, 0.05))
                _add_arched_foliage_card(
                    mesh,
                    orig,
                    fwd,
                    right,
                    clen,
                    cwid,
                    arch_h=clen * 0.15,
                    cup_d=cwid * 0.05,
                    uv_rect=uv_rect,
                    crown_c=crown_c,
                    tint=tint,
                    z_scale=0.65,
                    flip_u=(j % 2 == 1),
                )

        for k in range(16):
            az = k * 2.39996
            ca, sa = math.cos(az), math.sin(az)
            rad = rng.uniform(0.04, 0.34)
            zt = hr * (0.83 + 0.13 * (k / 15.0))
            fwd = _vnorm((ca, sa, rng.uniform(-0.05, 0.22)))
            r_h = (-sa, ca, 0.0)
            up_b = _vnorm(_vcross(r_h, fwd))
            roll = rng.uniform(-0.36, 0.36)
            right = _vadd(_vmul(r_h, math.cos(roll)), _vmul(up_b, math.sin(roll)))
            clen = rng.uniform(0.46, 0.66)
            _add_arched_foliage_card(
                mesh,
                (ca * rad, sa * rad, zt),
                fwd,
                right,
                clen,
                clen * 1.15,
                clen * 0.14,
                0.03,
                uv_rect,
                crown_c,
                (1.05, 1.06, 1.06),
                z_scale=0.6,
                flip_u=(k % 2 == 1),
            )

    else:
        is_beech = species == "copper_beech"
        bark0 = (0.24, 0.20, 0.19) if is_beech else (0.26, 0.22, 0.18)
        bark1 = (0.30, 0.26, 0.24) if is_beech else (0.32, 0.27, 0.22)
        add_curved_branch(
            mesh,
            [(0.0, 0.0, -0.22), (0.02, -0.01, hr * 0.14), (0.01, 0.02, hr * 0.30)],
            [0.105, 0.078, 0.060],
            sides=7,
            bark_base=bark0,
            bark_tip=bark1,
            flute_base=0.10,
        )
        crown_c = (0.0, 0.0, hr * 0.63)

        anchors: list[tuple[Vec3, Vec3, float]] = []
        for k in range(5):
            az = k * (2.0 * math.pi / 5.0) + rng.uniform(-0.20, 0.20)
            reach = rng.uniform(0.46, 0.64)
            ze = hr * rng.uniform(0.50, 0.64)
            p0 = (0.01, 0.02, hr * 0.28)
            p1 = (math.cos(az) * reach * 0.54, math.sin(az) * reach * 0.54, hr * 0.42)
            p2 = (math.cos(az) * reach, math.sin(az) * reach, ze)
            add_curved_branch(
                mesh, [p0, p1, p2], [0.046, 0.030, 0.016], sides=5, bark_base=bark0, bark_tip=bark1
            )
            anchors.append((p2, _vnorm(_vsub(p2, crown_c)), 0.56))

            for sgn in (-1.0, 1.0):
                az2 = az + sgn * rng.uniform(0.38, 0.68)
                r2 = reach + rng.uniform(0.16, 0.28)
                z2 = ze + hr * rng.uniform(-0.05, 0.15)
                p3 = (math.cos(az2) * r2, math.sin(az2) * r2, z2)
                add_curved_branch(
                    mesh, [p1, p3], [0.024, 0.011], sides=4, bark_base=bark0, bark_tip=bark1
                )
                anchors.append((p3, _vnorm(_vsub(p3, crown_c)), 0.52))

        add_curved_branch(
            mesh,
            [(0.01, 0.02, hr * 0.29), (-0.02, 0.03, hr * 0.56), (0.02, -0.02, hr * 0.78)],
            [0.042, 0.026, 0.012],
            sides=5,
            bark_base=bark0,
            bark_tip=bark1,
        )
        for k in range(16):
            az = k * 2.39996 + rng.uniform(-0.2, 0.2)
            rad = rng.uniform(0.08, 0.66)
            zz = hr * (rng.uniform(0.64, 0.90) - 0.16 * (rad**2))
            pt = (math.cos(az) * rad, math.sin(az) * rad, zz)
            anchors.append((pt, _vnorm(_vsub(pt, crown_c)), rng.uniform(0.48, 0.60)))

        for idx, (ctr, out_d, sz) in enumerate(anchors):
            _, t_dir, b_dir = _basis_from_dir(out_d)
            for c_i in range(3):
                phi = c_i * (2.0 * math.pi / 3.0) + rng.uniform(-0.35, 0.35)
                tang = _vadd(_vmul(t_dir, math.cos(phi)), _vmul(b_dir, math.sin(phi)))
                fwd = _vnorm(_vadd(_vmul(out_d, 0.48), _vmul(tang, 0.88)))
                r_vec = _vnorm(_vcross(fwd, _vadd(out_d, (0.0, 0.0, 0.45))))
                orig = _vsub(ctr, _vmul(fwd, sz * 0.44))
                dist = math.sqrt((ctr[0] ** 2 + ctr[1] ** 2) + ((ctr[2] - hr * 0.62) * 0.75) ** 2)
                ao = 0.88 + 0.20 * min(1.0, dist) + rng.uniform(-0.05, 0.05)
                _add_arched_foliage_card(
                    mesh,
                    orig,
                    fwd,
                    r_vec,
                    sz * rng.uniform(0.90, 1.14),
                    sz * rng.uniform(0.92, 1.16),
                    arch_h=sz * 0.18,
                    cup_d=sz * 0.07,
                    uv_rect=uv_rect,
                    crown_c=crown_c,
                    tint=_cscale((1.0, 1.0, 1.0), ao),
                    z_scale=0.80,
                    flip_u=((idx + c_i) % 2 == 1),
                )

    return mesh


# =============================================================================
# APPROACH D: BLENDER CYCLES HERO PROCEDURAL BOTANICAL TREES (8 VARIANTS)
# =============================================================================


def build_approach_d_hero_prototype(species: str, variant: int = 0) -> TreeMeshData:
    """
    Approach D — High-Detail Offline Cycles Hero Botanical Prototype (Canonical R=1.0, H=HR).
    Deep 3-level crooked 3D branching skeletons + 240-310 multi-scale isotropic arched
    botanical needle-plume / leaf-sprig clusters with natural asymmetry.
    """
    mesh = TreeMeshData(f"tree_d_{species}_v{variant}")
    hr = SPECIES_CANONICAL_HR[species]
    rng = random.Random(
        {
            "giant_sequoia": 1009,
            "cedar_lebanon": 2017,
            "copper_beech": 3023,
            "oak": 4027,
            "douglas_fir": 5051,
        }[species]
        + variant * 131
    )
    uv_rect = ATLAS_UV[species]

    if species in ("giant_sequoia", "douglas_fir"):
        is_fir = species == "douglas_fir"
        bark_base = (0.21, 0.17, 0.14) if is_fir else (0.30, 0.17, 0.12)
        bark_tip = (0.16, 0.13, 0.10) if is_fir else (0.22, 0.13, 0.09)
        fol_tint_base = (0.74, 0.86, 0.72) if is_fir else (1.0, 1.0, 1.0)
        z_start = 0.20 if is_fir else 0.13
        sx, sy = rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03)
        add_curved_branch(
            mesh,
            [
                (0, 0, -0.25),
                (sx * 0.3, sy * 0.3, hr * 0.12),
                (sx * 0.9, sy * 0.7, hr * 0.38),
                (sx * 0.5, -sy * 0.4, hr * 0.66),
                (-sx * 0.3, sy * 0.3, hr * 0.88),
                (0, 0, hr * 0.96),
            ],
            [0.17 if is_fir else 0.23, 0.12 if is_fir else 0.155, 0.088 if is_fir else 0.112, 0.056 if is_fir else 0.070, 0.026 if is_fir else 0.034, 0.010 if is_fir else 0.012],
            sides=10,
            bark_base=bark_base,
            bark_tip=bark_tip,
            flute_base=0.18,
        )
        crown_c = (0.0, 0.0, hr * (0.56 if is_fir else 0.52))

        golden = 2.39996323
        n_limbs = 48 if is_fir else 52
        for k in range(n_limbs):
            t = k / (n_limbs - 1)
            z = hr * (z_start + (0.97 - z_start) * (t**0.94)) + rng.uniform(-0.04, 0.04)
            az = k * golden + variant * 1.1 + rng.uniform(-0.18, 0.18)
            ca, sa = math.cos(az), math.sin(az)
            env = (1.0 - (0.80 if is_fir else 0.72) * (t**1.32 if is_fir else t**1.48)) * (
                0.92 + 0.16 * math.sin(t * math.pi * 0.86)
            )
            reach = max(0.20, env * rng.uniform(0.76, 1.08))
            droop = (0.26 if is_fir else 0.22) * (1.0 - 0.78 * t)
            up_tip = 0.12 * (0.4 + 0.9 * t)
            p0 = (0.0, 0.0, z)
            p1 = (ca * reach * 0.52, sa * reach * 0.52, z - droop)
            p2 = (ca * reach * 0.90, sa * reach * 0.90, z - droop * 0.58 + up_tip)
            rl = (0.036 if is_fir else 0.044) * (1.0 - 0.65 * t)
            if k % 2 == 0:
                add_curved_branch(
                    mesh,
                    [p0, p1, p2],
                    [rl, rl * 0.58, rl * 0.20],
                    sides=5,
                    bark_base=bark_base,
                    bark_tip=bark_tip,
                )

            n_pl = 7 if (is_fir and t < 0.60) else (8 if t < 0.60 else (6 if t < 0.85 else 4))
            for j in range(n_pl):
                u = 0.08 + 0.92 * (j / max(1, n_pl - 1))
                bp = _vlerp(p0, p2, u)
                a_j = az + ((j % 3) - 1) * rng.uniform(0.24, 0.58)
                ca_j, sa_j = math.cos(a_j), math.sin(a_j)
                pitch = (-0.32 if is_fir else -0.28) * (1.0 - t) + 0.34 * u + 0.42 * t + rng.uniform(-0.16, 0.16)
                fwd = (ca_j * math.cos(pitch), sa_j * math.cos(pitch), math.sin(pitch))
                r_h = (-sa_j, ca_j, 0.0)
                up_b = _vnorm(_vcross(r_h, fwd))
                roll = rng.uniform(-0.95, 0.95)
                right = _vadd(_vmul(r_h, math.cos(roll)), _vmul(up_b, math.sin(roll)))
                clen = rng.uniform(0.38, 0.55) * (1.06 - 0.32 * t) * (1.06 - 0.16 * u)
                cwid = clen * rng.uniform(0.88, 1.12)
                tint = _cscale(
                    fol_tint_base, 0.86 + 0.14 * u + 0.15 * t + rng.uniform(-0.06, 0.06)
                )
                _add_arched_foliage_card(
                    mesh,
                    bp,
                    fwd,
                    right,
                    clen,
                    cwid,
                    arch_h=clen * 0.18,
                    cup_d=cwid * 0.06,
                    uv_rect=uv_rect,
                    crown_c=crown_c,
                    tint=tint,
                    z_scale=0.35,
                    flip_u=((k + j) % 2 == 1),
                )

        for k in range(12):
            az = k * golden
            ca, sa = math.cos(az), math.sin(az)
            fwd = _vnorm((ca * 0.36, sa * 0.36, 0.93))
            _add_arched_foliage_card(
                mesh,
                (ca * 0.04, sa * 0.04, hr * (0.89 + 0.07 * (k / 11.0))),
                fwd,
                (-sa, ca, 0.0),
                rng.uniform(0.28, 0.38),
                rng.uniform(0.26, 0.36),
                0.05,
                0.02,
                uv_rect,
                crown_c,
                _cscale(fol_tint_base, rng.uniform(0.95, 1.08)),
                z_scale=0.45,
                flip_u=(k % 2 == 1),
            )

    elif species == "cedar_lebanon":
        bark0, bark1 = (0.20, 0.17, 0.14), (0.27, 0.23, 0.19)
        lx, ly = rng.uniform(-0.04, 0.04), rng.uniform(-0.04, 0.04)
        add_curved_branch(
            mesh,
            [
                (0, 0, -0.22),
                (lx * 0.4, ly * 0.4, hr * 0.12),
                (lx, ly, hr * 0.26),
                (lx * 0.8, ly * 1.1, hr * 0.60),
                (lx * 0.3, ly * 0.4, hr * 0.91),
            ],
            [0.138, 0.104, 0.084, 0.052, 0.018],
            sides=10,
            bark_base=bark0,
            bark_tip=bark1,
            flute_base=0.16,
        )
        crown_c = (0.0, 0.0, hr * 0.56)

        limb_specs = [
            (0.18, 0.28, 0.10 + variant * 0.7, 0.96, 0.058),
            (0.21, 0.34, 2.05 + variant * 0.7, 1.00, 0.056),
            (0.26, 0.41, 4.10 + variant * 0.7, 0.94, 0.052),
            (0.32, 0.48, 1.08 + variant * 0.7, 0.90, 0.048),
            (0.40, 0.56, 3.15 + variant * 0.7, 0.86, 0.044),
            (0.48, 0.65, 5.20 + variant * 0.7, 0.80, 0.038),
            (0.56, 0.73, 1.90 + variant * 0.7, 0.74, 0.034),
            (0.64, 0.80, 4.35 + variant * 0.7, 0.66, 0.028),
            (0.72, 0.86, 0.55 + variant * 0.7, 0.58, 0.024),
            (0.77, 0.89, 2.85 + variant * 0.7, 0.54, 0.022),
        ]
        for zf, ze, az, reach, rl in limb_specs:
            ca, sa = math.cos(az), math.sin(az)
            p0 = (lx * 0.7, ly * 0.7, hr * zf)
            p1 = (
                p0[0] + ca * reach * 0.44,
                p0[1] + sa * reach * 0.44,
                hr * (zf + (ze - zf) * 0.60),
            )
            p2 = (p0[0] + ca * reach * 0.88, p0[1] + sa * reach * 0.88, hr * ze)
            add_curved_branch(
                mesh, [p0, p1, p2], [rl, rl * 0.62, rl * 0.22], sides=6, bark_base=bark0, bark_tip=bark1
            )

            sub_boughs = [(p0, p2, az)]
            for sgn in (-1.0, 1.0):
                az_s = az + sgn * rng.uniform(0.38, 0.68)
                sp0 = _vlerp(p0, p2, rng.uniform(0.30, 0.55))
                sp1 = (
                    sp0[0] + math.cos(az_s) * reach * 0.48,
                    sp0[1] + math.sin(az_s) * reach * 0.48,
                    sp0[2] + rng.uniform(-0.02, 0.10),
                )
                add_curved_branch(
                    mesh, [sp0, sp1], [rl * 0.48, rl * 0.16], sides=4, bark_base=bark0, bark_tip=bark1
                )
                sub_boughs.append((sp0, sp1, az_s))

            for sb0, sb1, sb_az in sub_boughs:
                for j in range(10):
                    u = 0.16 + 0.84 * (j / 9.0)
                    bp = _vlerp(sb0, sb1, u)
                    ang_j = sb_az + rng.uniform(-0.78, 0.78)
                    ca_j, sa_j = math.cos(ang_j), math.sin(ang_j)
                    pitch = rng.uniform(-0.14, 0.24)
                    fwd = (ca_j * math.cos(pitch), sa_j * math.cos(pitch), math.sin(pitch))
                    r_h = (-sa_j, ca_j, 0.0)
                    up_b = _vnorm(_vcross(r_h, fwd))
                    roll = (
                        rng.uniform(-0.46, 0.46)
                        if (j % 3 != 0)
                        else rng.choice((-1.0, 1.0)) * rng.uniform(0.55, 0.85)
                    )
                    right = _vadd(_vmul(r_h, math.cos(roll)), _vmul(up_b, math.sin(roll)))
                    clen = rng.uniform(0.32, 0.50) * (1.06 - 0.18 * ze)
                    cwid = clen * rng.uniform(1.00, 1.28)
                    orig = (
                        bp[0] - ca_j * 0.08,
                        bp[1] - sa_j * 0.08,
                        bp[2] + rng.uniform(-0.03, 0.05),
                    )
                    tint = _cscale(
                        (1.0, 1.0, 1.0), 0.88 + 0.12 * u + 0.14 * ze + rng.uniform(-0.06, 0.06)
                    )
                    _add_arched_foliage_card(
                        mesh,
                        orig,
                        fwd,
                        right,
                        clen,
                        cwid,
                        arch_h=clen * 0.14,
                        cup_d=cwid * 0.05,
                        uv_rect=uv_rect,
                        crown_c=crown_c,
                        tint=tint,
                        z_scale=0.60,
                        flip_u=(j % 2 == 1),
                    )

        for k in range(28):
            az = k * 2.39996 + variant
            ca, sa = math.cos(az), math.sin(az)
            rad = rng.uniform(0.04, 0.46)
            zt = hr * (0.83 + 0.13 * (1.0 - rad * 0.9)) + rng.uniform(-0.03, 0.03)
            fwd = _vnorm((ca, sa, rng.uniform(-0.06, 0.20)))
            r_h = (-sa, ca, 0.0)
            up_b = _vnorm(_vcross(r_h, fwd))
            roll = rng.uniform(-0.38, 0.38)
            right = _vadd(_vmul(r_h, math.cos(roll)), _vmul(up_b, math.sin(roll)))
            clen = rng.uniform(0.36, 0.52)
            _add_arched_foliage_card(
                mesh,
                (ca * rad, sa * rad, zt),
                fwd,
                right,
                clen,
                clen * 1.15,
                clen * 0.14,
                0.03,
                uv_rect,
                crown_c,
                _cscale((1.05, 1.07, 1.06), rng.uniform(0.94, 1.06)),
                z_scale=0.55,
                flip_u=(k % 2 == 1),
            )

    else:
        is_beech = species == "copper_beech"
        bark0 = (0.23, 0.19, 0.18) if is_beech else (0.25, 0.21, 0.17)
        bark1 = (0.29, 0.25, 0.23) if is_beech else (0.31, 0.26, 0.21)
        lx, ly = rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03)
        add_curved_branch(
            mesh,
            [(0, 0, -0.22), (lx * 0.4, ly * 0.4, hr * 0.13), (lx, ly, hr * 0.29)],
            [0.112, 0.082, 0.062],
            sides=9,
            bark_base=bark0,
            bark_tip=bark1,
            flute_base=0.14,
        )
        crown_c = (0.0, 0.0, hr * 0.63)

        twig_tips: list[tuple[Vec3, Vec3]] = []
        for k in range(6):
            az = k * (2.0 * math.pi / 6.0) + variant * 0.9 + rng.uniform(-0.18, 0.18)
            reach = rng.uniform(0.46, 0.64)
            ze = hr * rng.uniform(0.50, 0.64)
            p0 = (lx, ly, hr * 0.27)
            p1 = (lx + math.cos(az) * reach * 0.52, ly + math.sin(az) * reach * 0.52, hr * 0.42)
            p2 = (lx + math.cos(az) * reach, ly + math.sin(az) * reach, ze)
            add_curved_branch(
                mesh, [p0, p1, p2], [0.048, 0.030, 0.017], sides=6, bark_base=bark0, bark_tip=bark1
            )
            twig_tips.append((p2, _vnorm(_vsub(p2, crown_c))))

            for s_idx, sgn in enumerate((-1.0, 0.0, 1.0)):
                az2 = az + sgn * rng.uniform(0.36, 0.66) + rng.uniform(-0.10, 0.10)
                r2 = reach + rng.uniform(0.16, 0.28)
                z2 = ze + hr * (rng.uniform(-0.04, 0.16) + (0.05 if s_idx == 1 else 0.0))
                b_start = p1 if s_idx != 1 else p2
                p3 = (math.cos(az2) * r2, math.sin(az2) * r2, z2)
                add_curved_branch(
                    mesh, [b_start, p3], [0.022, 0.009], sides=4, bark_base=bark0, bark_tip=bark1
                )
                twig_tips.append((p3, _vnorm(_vsub(p3, crown_c))))

                for t_sgn in (-1.0, 1.0):
                    az3 = az2 + t_sgn * rng.uniform(0.35, 0.72)
                    r3 = min(0.96, r2 + rng.uniform(0.06, 0.16))
                    z3 = min(hr * 0.94, z2 + hr * rng.uniform(-0.05, 0.10))
                    p4 = (math.cos(az3) * r3, math.sin(az3) * r3, z3)
                    add_curved_branch(
                        mesh,
                        [_vlerp(b_start, p3, 0.65), p4],
                        [0.012, 0.005],
                        sides=4,
                        bark_base=bark0,
                        bark_tip=bark1,
                    )
                    twig_tips.append((p4, _vnorm(_vsub(p4, crown_c))))

        add_curved_branch(
            mesh,
            [(lx, ly, hr * 0.28), (-0.03, 0.03, hr * 0.56), (0.02, -0.02, hr * 0.80)],
            [0.044, 0.026, 0.012],
            sides=5,
            bark_base=bark0,
            bark_tip=bark1,
        )
        for k in range(20):
            az = k * 2.39996 + variant
            rad = rng.uniform(0.06, 0.66)
            zz = hr * (rng.uniform(0.66, 0.93) - 0.15 * (rad**2))
            pt = (math.cos(az) * rad, math.sin(az) * rad, zz)
            twig_tips.append((pt, _vnorm(_vsub(pt, crown_c))))

        for idx, (ctr, out_d) in enumerate(twig_tips):
            _, t_dir, b_dir = _basis_from_dir(out_d)
            n_c = 3 if idx % 2 == 0 else 4
            for c_i in range(n_c):
                phi = c_i * (2.0 * math.pi / n_c) + rng.uniform(-0.4, 0.4)
                tang = _vadd(_vmul(t_dir, math.cos(phi)), _vmul(b_dir, math.sin(phi)))
                fwd = _vnorm(_vadd(_vmul(out_d, 0.48), _vmul(tang, 0.88)))
                r_vec = _vnorm(_vcross(fwd, _vadd(out_d, (0.0, 0.0, 0.45))))
                sz = rng.uniform(0.34, 0.48)
                orig = _vsub(ctr, _vmul(fwd, sz * 0.42))
                dist = math.sqrt((ctr[0] ** 2 + ctr[1] ** 2) + ((ctr[2] - hr * 0.62) * 0.75) ** 2)
                ao = 0.86 + 0.22 * min(1.0, dist) + rng.uniform(-0.07, 0.07)
                _add_arched_foliage_card(
                    mesh,
                    orig,
                    fwd,
                    r_vec,
                    sz,
                    sz * rng.uniform(0.92, 1.14),
                    arch_h=sz * 0.18,
                    cup_d=sz * 0.06,
                    uv_rect=uv_rect,
                    crown_c=crown_c,
                    tint=_cscale((1.0, 1.0, 1.0), ao),
                    z_scale=0.80,
                    flip_u=((idx + c_i) % 2 == 1),
                )

    return mesh


def build_far_lod_tree_prototype(species: str) -> TreeMeshData:
    """
    Lightweight Ring 3 Distant-Forest Prototype (~130-160 tris) for Valley & Far-Slope Trees (> 520 m).

    Combines overlapping pitched canopy whorls with angled vertical crown fins sampling the
    shared 1024x1024 foliage atlas so distant ridge conifers & broadleafs read as lush,
    continuous Pacific Northwest silhouettes from high aerial angles with minimal BVH cost.
    """
    mesh = TreeMeshData(f"tree_far_{species}")
    hr = SPECIES_CANONICAL_HR[species]
    uv_rect = ATLAS_UV[species]
    is_conifer = species in ("giant_sequoia", "douglas_fir")
    fol_tint = (0.74, 0.86, 0.72) if species == "douglas_fir" else (1.0, 1.0, 1.0)
    bark = (0.21, 0.17, 0.14) if species == "douglas_fir" else (0.26, 0.20, 0.16)

    # Tapered 5-sided trunk
    add_curved_branch(
        mesh,
        [(0.0, 0.0, -0.25), (0.0, 0.0, hr * 0.78)],
        [0.14 if is_conifer else 0.11, 0.025],
        sides=5,
        bark_base=bark,
        bark_tip=bark,
    )
    crown_c = (0.0, 0.0, hr * (0.55 if is_conifer else 0.60))

    # Continuous overlapping whorls (no bare trunk gaps between tiers!)
    tiers = (
        [
            (0.18, 1.02),
            (0.29, 0.94),
            (0.40, 0.84),
            (0.51, 0.73),
            (0.62, 0.61),
            (0.73, 0.48),
            (0.84, 0.34),
            (0.92, 0.20),
        ]
        if is_conifer
        else [
            (0.32, 0.82),
            (0.46, 0.98),
            (0.60, 1.00),
            (0.74, 0.84),
            (0.86, 0.56),
        ]
    )
    golden = 2.39996323
    for ti, (zf, rad) in enumerate(tiers):
        z = hr * zf
        n_c = 5 if rad > 0.55 else 4
        for k in range(n_c):
            az = k * (2.0 * math.pi / n_c) + ti * golden
            ca, sa = math.cos(az), math.sin(az)
            pitch = (-0.28 + 0.52 * zf) if is_conifer else (0.12 - 0.10 * zf)
            fwd = (ca * math.cos(pitch), sa * math.cos(pitch), math.sin(pitch))
            r_h = (-sa, ca, 0.0)
            up_b = _vnorm(_vcross(r_h, fwd))
            # Alternate tilted & rolled planes so high oblique aerials see full 3D crown volume
            roll = 0.52 if (k % 2 == 0) else -0.52
            right = _vadd(_vmul(r_h, math.cos(roll)), _vmul(up_b, math.sin(roll)))
            clen = rad * (1.18 if is_conifer else 1.15)
            cwid = rad * (1.22 if is_conifer else 1.32)
            orig = (-ca * 0.14 * rad, -sa * 0.14 * rad, z)
            _add_arched_foliage_card(
                mesh,
                orig,
                fwd,
                right,
                clen,
                cwid,
                arch_h=clen * 0.24,
                cup_d=cwid * 0.08,
                uv_rect=uv_rect,
                crown_c=crown_c,
                tint=_cscale(fol_tint, 0.86 + 0.18 * zf),
                z_scale=0.42 if is_conifer else 0.72,
                flip_u=((ti + k) % 2 == 1),
            )
    return mesh


def build_web_tree_components() -> dict[str, dict]:
    """
    Build the 8 hardware-instanced WebGL2 component dictionaries for the Hybrid C + B system:
      - `tree_c_<species>` (4 Approach C alpha-cutout botanical sprig prototypes with `opaque_uv`)
      - `tree_b_<species>` (4 Approach B museum architectural maquette contour-wafer prototypes)
    """
    comps: dict[str, dict] = {}
    for sp in SPECIES_LIST:
        mc = build_approach_c_prototype(sp)
        comps[mc.name] = mc.to_web_component_dict(include_uv=True)
        mb = build_approach_b_prototype(sp)
        comps[mb.name] = mb.to_web_component_dict(include_uv=False)
    return comps
