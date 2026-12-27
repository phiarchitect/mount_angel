"""Architectural Scriptorium: Sheet -> Composed Detail -> Scale -> Work Facts schema.

Formalizes Project 5 (semantic vector capture across all 47 Mount Angel Abbey
Library archival drawings) with per-detail scale recognition, canonical
``phiarchitect.fabrica`` material bindings, dimension residual checks, and
SVG segmentation overlay rendering using pure Python stdlib.
"""

from __future__ import annotations

import json
import math
import re
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass, field
from fractions import Fraction
from pathlib import Path
from typing import Any

FABRICA_CORE_MATERIAL_IDS: tuple[str, ...] = (
    "concrete_board_formed",
    "timber_douglas_fir",
    "clt_plywood_laminated",
    "steel_a36",
    "brick_fired_clay",
    "stone_oregon_basalt",
    "insulation_xps_rigid",
    "glass_architectural",
)

FABRICA_MATERIAL_STYLES: dict[str, dict[str, str]] = {
    "concrete_board_formed": {"stroke": "#1d4ed8", "fill": "#3b82f6", "label": "Concrete"},
    "brick_fired_clay": {"stroke": "#b45309", "fill": "#f59e0b", "label": "Brick"},
    "steel_a36": {"stroke": "#be123c", "fill": "#fb7185", "label": "Steel/Metal"},
    "timber_douglas_fir": {"stroke": "#78350f", "fill": "#d97706", "label": "Timber"},
    "clt_plywood_laminated": {"stroke": "#a16207", "fill": "#facc15", "label": "Wood/Plywood"},
    "insulation_xps_rigid": {"stroke": "#c026d3", "fill": "#e879f9", "label": "Insulation"},
    "glass_architectural": {"stroke": "#0284c7", "fill": "#38bdf8", "label": "Glass"},
    "stone_oregon_basalt": {"stroke": "#334155", "fill": "#64748b", "label": "Basalt/Gravel"},
}

def detail_slug(detail_id: str) -> str:
    """Convert a detail identifier like ``'27/A21'`` into a safe filename slug."""
    slug = re.sub(r"[^a-z0-9]+", "_", detail_id.strip().lower()).strip("_")
    return slug or "detail"

# Empirically anchored from calibrated 1/8" = 1'-0" scans (~3.375 px/ft -> 27.0 px/paper-in).
DEFAULT_PX_PER_PAPER_IN: float = 27.0

VALID_VIEW_TYPES: tuple[str, ...] = (
    "plan",
    "rcp",
    "elevation",
    "section",
    "detail_section",
    "detail_plan",
    "detail_elevation",
    "schedule",
    "notes",
)

VALID_DETAIL_STATUSES: tuple[str, ...] = (
    "indexed",
    "segmented",
    "calibrated",
    "traced",
    "verified",
)

VALID_FACT_CATEGORIES: tuple[str, ...] = (
    "dimension",
    "elevation",
    "radius",
    "angle",
    "material_layer",
    "structural_member",
    "schedule_entry",
    "cross_reference",
)

VALID_FACT_VERIFICATIONS: tuple[str, ...] = (
    "inferred",
    "scale_constrained",
    "verified_ink",
    "cross_checked",
)

VIEW_TYPE_COLORS: dict[str, str] = {
    "plan": "#16a34a",
    "rcp": "#0d9488",
    "elevation": "#2563eb",
    "section": "#dc2626",
    "detail_section": "#ea580c",
    "detail_plan": "#9333ea",
    "detail_elevation": "#4f46e5",
    "schedule": "#ca8a04",
    "notes": "#64748b",
}

_SCALE_EQ_RE = re.compile(
    r"""^\s*
    (?P<lhs_whole>\d+\s*[-\s]\s*)?(?P<lhs_frac>\d+(?:\.\d+)?(?:/\d+)?)
    \s*(?:"|in\.?)?\s*=\s*
    (?P<rhs_ft>\d+(?:\.\d+)?)\s*(?:'|ft\.?)?
    (?:\s*-\s*(?P<rhs_in>\d+(?:\.\d+)?)\s*(?:"|in\.?)?)?
    \s*$""",
    re.VERBOSE | re.IGNORECASE,
)


def _parse_inch_expr(whole_part: str | None, frac_part: str) -> float:
    """Convert an architectural inch string like ``1-1/2`` or ``3/4`` into float inches."""
    base = float(re.sub(r"[-\s]+", "", whole_part)) if whole_part else 0.0
    return base + float(Fraction(frac_part))


def parse_arch_scale(label: str) -> tuple[float | None, float | None]:
    """Parse an architectural scale notation into ``(paper_in_per_ft, ratio)``.

    ``paper_in_per_ft`` is the number of drawing-paper inches per real-world foot
    (e.g. ``1/8" = 1'-0"`` -> ``(0.125, 96.0)``; ``3/4" = 1'-0"`` -> ``(0.75, 16.0)``;
    ``1" = 20'-0"`` -> ``(0.05, 240.0)``; ``FULL SIZE`` -> ``(12.0, 1.0)``).
    Returns ``(None, None)`` for ``N.T.S.`` or unscalable labels.
    """
    norm = " ".join(label.strip().upper().split())
    if not norm or norm in {"N.T.S.", "NTS", "NONE", "NO SCALE"}:
        return None, None
    if norm in {"FULL", "FULL SIZE", "FULL SCALE", "1:1", '12" = 1\'-0"'}:
        return 12.0, 1.0

    # Normalize Unicode quotes and dash separators
    cleaned = norm.replace("″", '"').replace("′", "'").replace("”", '"').replace("’", "'")
    match = _SCALE_EQ_RE.match(cleaned)
    if not match:
        raise ValueError(f"Unrecognized architectural scale label: {label!r}")

    paper_in = _parse_inch_expr(match.group("lhs_whole"), match.group("lhs_frac"))
    real_ft = float(match.group("rhs_ft")) + (
        float(match.group("rhs_in")) / 12.0 if match.group("rhs_in") else 0.0
    )
    if paper_in <= 0.0 or real_ft <= 0.0:
        raise ValueError(f"Scale values must be positive: {label!r}")

    paper_in_per_ft = paper_in / real_ft
    ratio = (real_ft * 12.0) / paper_in
    return paper_in_per_ft, ratio


def predict_px_per_ft(
    scale_label: str,
    px_per_paper_in: float = DEFAULT_PX_PER_PAPER_IN,
) -> float | None:
    """Predict ``px_per_ft`` on a scanned sheet from its architectural scale label."""
    paper_in_per_ft, _ = parse_arch_scale(scale_label)
    if paper_in_per_ft is None:
        return None
    return paper_in_per_ft * px_per_paper_in


@dataclass(slots=True)
class DetailViewport:
    """A single composed drawing or detail cropped from a physical archival sheet."""

    detail_id: str
    callout_number: str
    title: str
    view_type: str
    bbox_px: list[int]
    scale_label: str = "N.T.S."
    scale_ratio: float | None = None
    px_per_ft_x: float | None = None
    px_per_ft_y: float | None = None
    scale_source: str = "nts"
    origin_px: list[float] | None = None
    rot_deg: float = 0.0
    anchor: dict[str, Any] = field(default_factory=dict)
    parent_refs: list[str] = field(default_factory=list)
    status: str = "indexed"
    world_frame: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        """Serialize viewport metadata to a JSON-safe dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> DetailViewport:
        """Construct a ``DetailViewport`` from a dictionary."""
        return cls(
            detail_id=str(data["detail_id"]),
            callout_number=str(data.get("callout_number", "")),
            title=str(data.get("title", "")),
            view_type=str(data.get("view_type", "detail_section")),
            bbox_px=[int(v) for v in data["bbox_px"]],
            scale_label=str(data.get("scale_label", "N.T.S.")),
            scale_ratio=data.get("scale_ratio"),
            px_per_ft_x=data.get("px_per_ft_x"),
            px_per_ft_y=data.get("px_per_ft_y"),
            scale_source=str(data.get("scale_source", "nts")),
            origin_px=[float(v) for v in data["origin_px"]] if data.get("origin_px") else None,
            rot_deg=float(data.get("rot_deg", 0.0)),
            anchor=dict(data.get("anchor", {})),
            parent_refs=[str(v) for v in data.get("parent_refs", [])],
            status=str(data.get("status", "indexed")),
            world_frame=dict(data["world_frame"]) if data.get("world_frame") else None,
        )


@dataclass(slots=True)
class SemanticPrimitive:
    """Typed architectural vector trace tied to a specific composed detail."""

    id: str
    detail_id: str
    kind: str
    points_ft: list[list[float]]
    closed: bool = False
    thickness_in: float | None = None
    material_id: str | None = None
    fabrica_material_id: str | None = None
    ingetrazo_layer: str | None = None
    notes: str = ""
    label: str | None = None

    def to_dict(self) -> dict[str, Any]:
        """Serialize semantic vector primitive to a JSON-safe dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> SemanticPrimitive:
        """Construct a ``SemanticPrimitive`` from a dictionary."""
        return cls(
            id=str(data["id"]),
            detail_id=str(data["detail_id"]),
            kind=str(data["kind"]),
            points_ft=[[float(p[0]), float(p[1])] for p in data.get("points_ft", [])],
            closed=bool(data.get("closed", False)),
            thickness_in=data.get("thickness_in"),
            material_id=data.get("material_id"),
            fabrica_material_id=data.get("fabrica_material_id"),
            ingetrazo_layer=data.get("ingetrazo_layer"),
            notes=str(data.get("notes", "")),
            label=str(data["label"]) if data.get("label") is not None else None,
        )


@dataclass(slots=True)
class WorkFact:
    """An atomic architectural or structural fact extracted from a drawing detail."""

    fact_id: str
    sheet_id: str
    detail_id: str
    category: str
    subject: str
    raw_ink_text: str
    nominal_value: float | str | None = None
    unit: str | None = None
    measure_axis: str | None = None
    measured_px: float | None = None
    measured_ft: float | None = None
    residual_in: float | None = None
    verification: str = "inferred"
    fabrica_material_id: str | None = None
    model_binding: str | None = None
    cross_refs: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Serialize work fact to a JSON-safe dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> WorkFact:
        """Construct a ``WorkFact`` from a dictionary."""
        return cls(
            fact_id=str(data["fact_id"]),
            sheet_id=str(data["sheet_id"]),
            detail_id=str(data["detail_id"]),
            category=str(data["category"]),
            subject=str(data["subject"]),
            raw_ink_text=str(data.get("raw_ink_text", "")),
            nominal_value=data.get("nominal_value"),
            unit=data.get("unit"),
            measure_axis=data.get("measure_axis"),
            measured_px=data.get("measured_px"),
            measured_ft=data.get("measured_ft"),
            residual_in=data.get("residual_in"),
            verification=str(data.get("verification", "inferred")),
            fabrica_material_id=data.get("fabrica_material_id"),
            model_binding=data.get("model_binding"),
            cross_refs=[str(v) for v in data.get("cross_refs", [])],
        )


@dataclass(slots=True)
class SheetRecord:
    """Canonical record capturing one archival sheet, its composed details, vectors, and facts."""

    sheet_id: str
    drawing_file: str
    width_px: int
    height_px: int
    series: str
    batch: int
    title_block: str
    px_per_paper_in: float = DEFAULT_PX_PER_PAPER_IN
    details: list[DetailViewport] = field(default_factory=list)
    primitives: list[SemanticPrimitive] = field(default_factory=list)
    facts: list[WorkFact] = field(default_factory=list)
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        """Serialize sheet record to a JSON-safe dictionary."""
        return {
            "sheet_id": self.sheet_id,
            "drawing_file": self.drawing_file,
            "width_px": self.width_px,
            "height_px": self.height_px,
            "series": self.series,
            "batch": self.batch,
            "title_block": self.title_block,
            "px_per_paper_in": self.px_per_paper_in,
            "details": [d.to_dict() for d in self.details],
            "primitives": [p.to_dict() for p in self.primitives],
            "facts": [f.to_dict() for f in self.facts],
            "notes": self.notes,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> SheetRecord:
        """Construct a ``SheetRecord`` from a dictionary."""
        return cls(
            sheet_id=str(data["sheet_id"]),
            drawing_file=str(data["drawing_file"]),
            width_px=int(data["width_px"]),
            height_px=int(data["height_px"]),
            series=str(data["series"]),
            batch=int(data["batch"]),
            title_block=str(data["title_block"]),
            px_per_paper_in=float(data.get("px_per_paper_in", DEFAULT_PX_PER_PAPER_IN)),
            details=[DetailViewport.from_dict(d) for d in data.get("details", [])],
            primitives=[SemanticPrimitive.from_dict(p) for p in data.get("primitives", [])],
            facts=[WorkFact.from_dict(f) for f in data.get("facts", [])],
            notes=str(data.get("notes", "")),
        )


def load_sheet_record(path: Path) -> SheetRecord:
    """Load and parse a sheet JSON record from disk."""
    return SheetRecord.from_dict(json.loads(path.read_text(encoding="utf-8")))


def save_sheet_record(record: SheetRecord, path: Path) -> None:
    """Write a ``SheetRecord`` cleanly formatted to JSON."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record.to_dict(), indent=2) + "\n", encoding="utf-8")


def verify_dimension_fact(
    fact: dict[str, Any],
    px_per_ft: float,
    tolerance_in: float = 2.0,
) -> tuple[bool, float | None]:
    """Compare measured pixel span against calibrated nominal dimension within inch tolerance."""
    measured_px = fact.get("measured_px")
    nominal_val = fact.get("nominal_value")
    unit = fact.get("unit")
    if measured_px is None or nominal_val is None or px_per_ft <= 0.0:
        return True, None
    if not isinstance(nominal_val, int | float):
        return True, None
    if unit not in {"ft", "in"}:
        return True, None

    measured_ft = float(measured_px) / float(px_per_ft)
    nominal_ft = float(nominal_val) if unit == "ft" else float(nominal_val) / 12.0
    residual_in = abs(measured_ft - nominal_ft) * 12.0
    return residual_in <= tolerance_in, round(residual_in, 3)


def _validate_detail_viewport(
    detail: dict[str, Any],
    idx: int,
    width_px: int,
    height_px: int,
    seen_details: set[str],
    errors: list[str],
) -> None:
    """Validate a single DetailViewport dictionary in place."""
    detail_id = detail.get("detail_id")
    if not detail_id:
        errors.append(f"details[{idx}] missing detail_id")
        return
    if detail_id in seen_details:
        errors.append(f"duplicate detail_id: {detail_id}")
    seen_details.add(detail_id)

    view_type = detail.get("view_type")
    if view_type not in VALID_VIEW_TYPES:
        errors.append(f"detail {detail_id}: invalid view_type {view_type!r}")

    status = detail.get("status", "indexed")
    if status not in VALID_DETAIL_STATUSES:
        errors.append(f"detail {detail_id}: invalid status {status!r}")

    bbox = detail.get("bbox_px")
    if not isinstance(bbox, list) or len(bbox) != 4:
        errors.append(f"detail {detail_id}: bbox_px must be [x0, y0, x1, y1]")
    else:
        x0, y0, x1, y1 = bbox
        if not (0 <= x0 < x1 <= width_px and 0 <= y0 < y1 <= height_px):
            errors.append(
                f"detail {detail_id}: bbox_px {bbox} out of bounds for {width_px}x{height_px}"
            )

    scale_label = str(detail.get("scale_label", "N.T.S."))
    try:
        paper_in_per_ft, parsed_ratio = parse_arch_scale(scale_label)
    except ValueError as exc:
        errors.append(f"detail {detail_id}: {exc}")
        return

    px_x = detail.get("px_per_ft_x")
    px_y = detail.get("px_per_ft_y")
    ratio = detail.get("scale_ratio")
    if (
        parsed_ratio is not None
        and ratio is not None
        and abs(float(ratio) - parsed_ratio) / parsed_ratio > 0.02
    ):
        errors.append(
            f"detail {detail_id}: scale_ratio {ratio} disagrees with {scale_label!r} ({parsed_ratio})"
        )
    if (
        paper_in_per_ft is not None
        and px_x is not None
        and px_y is not None
        and (float(px_x) <= 0 or float(px_y) <= 0)
    ):
        errors.append(f"detail {detail_id}: non-positive px_per_ft ({px_x}, {px_y})")

    wf = detail.get("world_frame")
    if wf is not None:
        if not isinstance(wf, dict):
            errors.append(f"detail {detail_id}: world_frame must be a dict")
        else:
            for vec_key, require_nonzero in (
                ("origin_ft", False),
                ("u_axis", True),
                ("v_axis", True),
            ):
                vec = wf.get(vec_key)
                if (
                    not isinstance(vec, list)
                    or len(vec) != 3
                    or not all(isinstance(c, int | float) for c in vec)
                ):
                    errors.append(f"detail {detail_id}: world_frame.{vec_key} must be [x, y, z]")
                    continue
                if require_nonzero:
                    norm = math.sqrt(sum(float(c) * float(c) for c in vec))
                    if norm <= 1e-9:
                        errors.append(
                            f"detail {detail_id}: world_frame.{vec_key} must have non-zero length"
                        )


def validate_sheet_record(
    record: dict[str, Any],
    repo_root: Path | None = None,
    tolerance_in: float = 2.0,
) -> list[str]:
    """Validate sheet schema, image path, detail scales, fabrica tags, and dimension residuals."""
    errors: list[str] = []
    for req in ("sheet_id", "drawing_file", "width_px", "height_px", "series", "batch"):
        if not record.get(req):
            errors.append(f"missing required field: {req}")

    if repo_root is not None and record.get("drawing_file"):
        img_path = repo_root / "docsrc" / "_static" / "drawings" / str(record["drawing_file"])
        if not img_path.exists():
            errors.append(f"missing drawing image: {img_path}")

    width_px = int(record.get("width_px", 0))
    height_px = int(record.get("height_px", 0))
    seen_details: set[str] = set()
    detail_map: dict[str, dict[str, Any]] = {}
    for idx, detail in enumerate(record.get("details", [])):
        _validate_detail_viewport(detail, idx, width_px, height_px, seen_details, errors)
        if detail.get("detail_id"):
            detail_map[str(detail["detail_id"])] = detail

    seen_prims: set[str] = set()
    for prim in record.get("primitives", []):
        pid = prim.get("id")
        if not pid or pid in seen_prims:
            errors.append(f"invalid or duplicate primitive id: {pid!r}")
        else:
            seen_prims.add(str(pid))
        if prim.get("detail_id") not in detail_map:
            errors.append(f"primitive {pid}: unknown detail_id {prim.get('detail_id')!r}")
        fab_id = prim.get("fabrica_material_id")
        if fab_id is not None and fab_id not in FABRICA_CORE_MATERIAL_IDS:
            errors.append(f"primitive {pid}: unknown fabrica_material_id {fab_id!r}")

    seen_facts: set[str] = set()
    for fact in record.get("facts", []):
        fid = fact.get("fact_id")
        if not fid or fid in seen_facts:
            errors.append(f"invalid or duplicate fact_id: {fid!r}")
        else:
            seen_facts.add(str(fid))
        did = fact.get("detail_id")
        if did not in detail_map:
            errors.append(f"fact {fid}: unknown detail_id {did!r}")
            continue
        if fact.get("category") not in VALID_FACT_CATEGORIES:
            errors.append(f"fact {fid}: invalid category {fact.get('category')!r}")
        if fact.get("verification") not in VALID_FACT_VERIFICATIONS:
            errors.append(f"fact {fid}: invalid verification {fact.get('verification')!r}")
        fab_id = fact.get("fabrica_material_id")
        if fab_id is not None and fab_id not in FABRICA_CORE_MATERIAL_IDS:
            errors.append(f"fact {fid}: unknown fabrica_material_id {fab_id!r}")

        detail = detail_map[str(did)]
        axis = str(fact.get("measure_axis") or "x").lower()
        px_scale = detail.get("px_per_ft_y") if axis == "y" else detail.get("px_per_ft_x")
        if px_scale is not None:
            ok, residual = verify_dimension_fact(fact, float(px_scale), tolerance_in=tolerance_in)
            if not ok:
                errors.append(
                    f"fact {fid}: residual {residual} in exceeds +/-{tolerance_in} in tolerance"
                )

    return errors


def _ft_to_px_pt(pt_ft: list[float], detail: dict[str, Any]) -> tuple[float, float] | None:
    """Convert detail-local ``[x_ft, y_ft]`` into pixel coordinates when origin/scale exist."""
    origin = detail.get("origin_px")
    px_x = detail.get("px_per_ft_x")
    px_y = detail.get("px_per_ft_y")
    if not origin or not px_x or not px_y:
        return None
    rot_rad = math.radians(float(detail.get("rot_deg", 0.0)))
    rx = float(pt_ft[0]) * math.cos(rot_rad) - float(pt_ft[1]) * math.sin(rot_rad)
    ry = float(pt_ft[0]) * math.sin(rot_rad) + float(pt_ft[1]) * math.cos(rot_rad)
    return float(origin[0]) + rx * float(px_x), float(origin[1]) - ry * float(px_y)


def resolve_primitive_style(prim: dict[str, Any]) -> dict[str, Any]:
    """Return consistent CAD stroke, fill, dash, width, and bubble style for a primitive."""
    kind = str(prim.get("kind") or "")
    mat_id = str(prim.get("fabrica_material_id") or "")
    mat_style = FABRICA_MATERIAL_STYLES.get(mat_id)
    if kind == "datum_line" and prim.get("ingetrazo_layer") == "L-ANNO-FOC":
        return {
            "stroke": "#0d9488",
            "fill": "#0d9488",
            "stroke_width": 1.35,
            "dasharray": "8,3,2,3",
            "fill_opacity": 0.0,
            "bubble": True,
        }
    if kind in {"grid_line", "datum_line"}:
        return {
            "stroke": "#0284c7",
            "fill": "#0284c7",
            "stroke_width": 1.2,
            "dasharray": "6,4",
            "fill_opacity": 0.0,
            "bubble": True,
        }
    if kind == "regulating_ray":
        return {
            "stroke": "#16a34a",
            "fill": "#16a34a",
            "stroke_width": 1.3,
            "dasharray": "8,4",
            "fill_opacity": 0.0,
            "bubble": True,
        }
    if kind == "construction_arc":
        return {
            "stroke": "#0ea5e9",
            "fill": "#0ea5e9",
            "stroke_width": 1.15,
            "dasharray": "4,4",
            "fill_opacity": 0.0,
            "bubble": False,
        }
    if kind == "overhead_line":
        return {
            "stroke": "#6366f1",
            "fill": "#6366f1",
            "stroke_width": 1.15,
            "dasharray": "4,3",
            "fill_opacity": 0.0,
            "bubble": False,
        }
    if kind == "break_line":
        return {
            "stroke": "#c026d3",
            "fill": "#c026d3",
            "stroke_width": 1.35,
            "dasharray": "6,3",
            "fill_opacity": 0.0,
            "bubble": False,
        }
    if kind == "section_cut":
        return {
            "stroke": "#dc2626",
            "fill": "#dc2626",
            "stroke_width": 2.1,
            "dasharray": "10,4,2,4",
            "fill_opacity": 0.0,
            "bubble": True,
        }
    if kind == "working_point":
        return {
            "stroke": "#b45309",
            "fill": "#f59e0b",
            "stroke_width": 1.6,
            "dasharray": None,
            "fill_opacity": 0.9,
            "bubble": False,
        }
    if mat_style:
        stroke_w = 2.0 if kind in {"structural_wall", "h_column", "column_round", "assembly_zone"} else 1.4
        fill_op = 0.28 if kind in {"structural_wall", "h_column", "column_round", "assembly_zone"} else 0.20
        return {
            "stroke": mat_style["stroke"],
            "fill": mat_style["fill"],
            "stroke_width": stroke_w,
            "dasharray": None,
            "fill_opacity": fill_op,
            "bubble": False,
        }
    fallback_stroke = {
        "structural_wall": "#dc2626",
        "h_column": "#dc2626",
        "column_round": "#dc2626",
        "interior_partition": "#ea580c",
        "curtain_glazing": "#0891b2",
        "window_opening": "#0891b2",
        "stair_flight": "#9333ea",
        "millwork_outline": "#9333ea",
    }.get(kind, "#e11d48")
    return {
        "stroke": fallback_stroke,
        "fill": fallback_stroke,
        "stroke_width": 1.6,
        "dasharray": None,
        "fill_opacity": 0.16,
        "bubble": False,
    }


def _render_primitive_svg_elements(
    parent: ET.Element,
    prim: dict[str, Any],
    valid_pts: list[tuple[float, float]],
    *,
    width_scale: float = 1.0,
) -> None:
    """Append CAD-styled SVG elements (shapes, markers, and callout bubbles) for a primitive."""
    kind = str(prim.get("kind") or "")
    style = resolve_primitive_style(prim)
    stroke_c = style["stroke"]
    fill_c = style["fill"]
    label_txt = prim.get("label")

    if kind == "working_point" and valid_pts:
        wx, wy = valid_pts[0]
        r = 5.0 * width_scale
        arm = 9.0 * width_scale
        grp = ET.SubElement(parent, "g", {"id": str(prim["id"])})
        ET.SubElement(
            grp,
            "circle",
            {
                "cx": f"{wx:.1f}",
                "cy": f"{wy:.1f}",
                "r": f"{r:.1f}",
                "fill": fill_c,
                "fill-opacity": "0.25",
                "stroke": stroke_c,
                "stroke-width": f"{1.6 * width_scale:.2f}",
            },
        )
        ET.SubElement(
            grp,
            "line",
            {
                "x1": f"{wx - arm:.1f}",
                "y1": f"{wy:.1f}",
                "x2": f"{wx + arm:.1f}",
                "y2": f"{wy:.1f}",
                "stroke": stroke_c,
                "stroke-width": f"{1.4 * width_scale:.2f}",
            },
        )
        ET.SubElement(
            grp,
            "line",
            {
                "x1": f"{wx:.1f}",
                "y1": f"{wy - arm:.1f}",
                "x2": f"{wx:.1f}",
                "y2": f"{wy + arm:.1f}",
                "stroke": stroke_c,
                "stroke-width": f"{1.4 * width_scale:.2f}",
            },
        )
        if label_txt:
            t_el = ET.SubElement(
                grp,
                "text",
                {
                    "x": f"{wx + arm + 3:.1f}",
                    "y": f"{wy - 3:.1f}",
                    "fill": "#78350f",
                    "font-family": "monospace",
                    "font-size": f"{9.5 * width_scale:.1f}",
                    "font-weight": "700",
                },
            )
            t_el.text = str(label_txt)
        return

    if len(valid_pts) < 2:
        return

    render_pts = valid_pts
    if kind == "break_line" and len(valid_pts) == 2:
        (x0, y0), (x1, y1) = valid_pts
        dx, dy = x1 - x0, y1 - y0
        seg_len = math.hypot(dx, dy)
        if seg_len >= 18.0 * width_scale:
            ux, uy = dx / seg_len, dy / seg_len
            nx, ny = -uy, ux
            mx, my = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
            jog = 6.0 * width_scale
            amp = 5.5 * width_scale
            render_pts = [
                (x0, y0),
                (mx - ux * jog, my - uy * jog),
                (mx - ux * (jog * 0.35) + nx * amp, my - uy * (jog * 0.35) + ny * amp),
                (mx + ux * (jog * 0.35) - nx * amp, my + uy * (jog * 0.35) - ny * amp),
                (mx + ux * jog, my + uy * jog),
                (x1, y1),
            ]

    pts_attr = " ".join(f"{x:.1f},{y:.1f}" for x, y in render_pts)
    closed = bool(prim.get("closed"))
    tag = "polygon" if closed else "polyline"
    attrs = {
        "id": str(prim["id"]),
        "points": pts_attr,
        "fill": fill_c if closed else "none",
        "fill-opacity": f"{style['fill_opacity']:.2f}" if closed else "0",
        "stroke": stroke_c,
        "stroke-width": f"{style['stroke_width'] * width_scale:.2f}",
        "stroke-opacity": "0.92",
    }
    if style["dasharray"]:
        attrs["stroke-dasharray"] = style["dasharray"]
    ET.SubElement(parent, tag, attrs)

    if label_txt and style["bubble"]:
        lbl_str = str(label_txt)
        bx, by = valid_pts[0]
        if kind == "datum_line" and len(lbl_str) > 3:
            f_sz = 7.5 * width_scale
            pill_w = max(24.0 * width_scale, len(lbl_str) * f_sz * 0.62 + 8.0 * width_scale)
            pill_h = 12.5 * width_scale
            ET.SubElement(
                parent,
                "rect",
                {
                    "x": f"{bx:.1f}",
                    "y": f"{by - pill_h * 0.5:.1f}",
                    "width": f"{pill_w:.1f}",
                    "height": f"{pill_h:.1f}",
                    "rx": f"{3.0 * width_scale:.1f}",
                    "fill": "#ffffff",
                    "fill-opacity": "0.92",
                    "stroke": stroke_c,
                    "stroke-width": f"{1.2 * width_scale:.2f}",
                },
            )
            t_el = ET.SubElement(
                parent,
                "text",
                {
                    "x": f"{bx + 4.0 * width_scale:.1f}",
                    "y": f"{by + f_sz * 0.35:.1f}",
                    "fill": stroke_c,
                    "font-family": "monospace",
                    "font-size": f"{f_sz:.1f}",
                    "font-weight": "700",
                },
            )
            t_el.text = lbl_str
        else:
            r_b = (10.5 if kind == "section_cut" else 9.0) * width_scale
            ET.SubElement(
                parent,
                "circle",
                {
                    "cx": f"{bx:.1f}",
                    "cy": f"{by:.1f}",
                    "r": f"{r_b:.1f}",
                    "fill": "#ffffff",
                    "fill-opacity": "0.92",
                    "stroke": stroke_c,
                    "stroke-width": f"{1.6 * width_scale:.2f}",
                },
            )
            t_el = ET.SubElement(
                parent,
                "text",
                {
                    "x": f"{bx:.1f}",
                    "y": f"{by + 3.2 * width_scale:.1f}",
                    "fill": stroke_c,
                    "font-family": "monospace",
                    "font-size": f"{9.0 * width_scale:.1f}",
                    "font-weight": "700",
                    "text-anchor": "middle",
                },
            )
            t_el.text = lbl_str


def render_sheet_segmentation_svg(
    record: dict[str, Any],
    image_href: str | None = None,
) -> str:
    """Render an exact-size SVG visualizing detail viewports, scales, origins, and vectors."""
    w = int(record["width_px"])
    h = int(record["height_px"])
    svg = ET.Element(
        "svg",
        {
            "xmlns": "http://www.w3.org/2000/svg",
            "width": str(w),
            "height": str(h),
            "viewBox": f"0 0 {w} {h}",
        },
    )
    if image_href:
        ET.SubElement(
            svg,
            "image",
            {"href": image_href, "x": "0", "y": "0", "width": str(w), "height": str(h)},
        )

    detail_map: dict[str, dict[str, Any]] = {}
    layer_boxes = ET.SubElement(svg, "g", {"id": "detail-viewports"})
    for detail in record.get("details", []):
        did = str(detail["detail_id"])
        detail_map[did] = detail
        x0, y0, x1, y1 = detail["bbox_px"]
        color = VIEW_TYPE_COLORS.get(str(detail.get("view_type")), "#0284c7")
        ET.SubElement(
            layer_boxes,
            "rect",
            {
                "id": f"bbox-{did}",
                "x": str(x0),
                "y": str(y0),
                "width": str(x1 - x0),
                "height": str(y1 - y0),
                "fill": color,
                "fill-opacity": "0.08",
                "stroke": color,
                "stroke-width": "2",
            },
        )
        badge = f"{did} · {detail.get('scale_label', 'N.T.S.')}"
        label_w = max(56, len(badge) * 7 + 10)
        ET.SubElement(
            layer_boxes,
            "rect",
            {
                "x": str(x0),
                "y": str(max(0, y0 - 18)),
                "width": str(min(label_w, max(56, w - x0))),
                "height": "18",
                "fill": color,
                "fill-opacity": "0.9",
                "rx": "3",
            },
        )
        txt = ET.SubElement(
            layer_boxes,
            "text",
            {
                "x": str(x0 + 6),
                "y": str(max(13, y0 - 5)),
                "fill": "#ffffff",
                "font-family": "monospace",
                "font-size": "11",
                "font-weight": "700",
            },
        )
        txt.text = badge

        origin = detail.get("origin_px")
        if origin:
            ox, oy = float(origin[0]), float(origin[1])
            ET.SubElement(
                layer_boxes,
                "circle",
                {"cx": f"{ox:.1f}", "cy": f"{oy:.1f}", "r": "4", "fill": "#f59e0b"},
            )
            ET.SubElement(
                layer_boxes,
                "line",
                {
                    "x1": f"{ox - 10:.1f}",
                    "y1": f"{oy:.1f}",
                    "x2": f"{ox + 10:.1f}",
                    "y2": f"{oy:.1f}",
                    "stroke": "#f59e0b",
                    "stroke-width": "1.5",
                },
            )
            ET.SubElement(
                layer_boxes,
                "line",
                {
                    "x1": f"{ox:.1f}",
                    "y1": f"{oy - 10:.1f}",
                    "x2": f"{ox:.1f}",
                    "y2": f"{oy + 10:.1f}",
                    "stroke": "#f59e0b",
                    "stroke-width": "1.5",
                },
            )

    layer_vecs = ET.SubElement(svg, "g", {"id": "semantic-primitives"})
    for prim in record.get("primitives", []):
        detail = detail_map.get(str(prim.get("detail_id")))
        if not detail:
            continue
        px_pts = [_ft_to_px_pt(pt, detail) for pt in prim.get("points_ft", [])]
        valid_pts = [pt for pt in px_pts if pt is not None]
        if not valid_pts:
            continue
        _render_primitive_svg_elements(layer_vecs, prim, valid_pts, width_scale=1.0)

    ET.indent(svg, space="  ")
    return ET.tostring(svg, encoding="unicode")


def _choose_grid_step_ft(px_per_ft: float) -> float:
    """Pick a clean imperial foot/inch ruler tick spacing for zoomed detail cards."""
    if px_per_ft >= 200.0:
        return 1.0 / 12.0
    if px_per_ft >= 60.0:
        return 0.25
    if px_per_ft >= 30.0:
        return 0.5
    if px_per_ft >= 12.0:
        return 1.0
    if px_per_ft >= 6.0:
        return 2.0
    return 10.0


def _format_ft_tick(val_ft: float) -> str:
    """Format a foot value compactly as imperial feet/inches for detail rulers."""
    total_in = round(val_ft * 12.0)
    sign = "-" if total_in < 0 else ""
    total_in = abs(total_in)
    feet, inches = divmod(total_in, 12)
    if feet == 0:
        return f'{sign}{inches}"'
    if inches == 0:
        return f"{sign}{feet}'"
    return f"{sign}{feet}'-{inches}\""


def render_detail_proof_svg(
    record: dict[str, Any],
    detail: dict[str, Any],
    crop_href: str | None = None,
    zoom: float = 4.0,
) -> str:
    """Render a zoomed 4x SVG detail proof with imperial grid, ruler, origin, and material layers."""
    x0, y0, x1, y1 = [int(v) for v in detail["bbox_px"]]
    cw = max(1, x1 - x0)
    ch = max(1, y1 - y0)
    zw = round(cw * zoom)
    zh = round(ch * zoom)

    pad_l, pad_t, pad_r, pad_b = 48, 36, 20, 54
    total_w = pad_l + zw + pad_r
    total_h = pad_t + zh + pad_b

    svg = ET.Element(
        "svg",
        {
            "xmlns": "http://www.w3.org/2000/svg",
            "width": str(total_w),
            "height": str(total_h),
            "viewBox": f"0 0 {total_w} {total_h}",
        },
    )
    ET.SubElement(
        svg,
        "rect",
        {"x": "0", "y": "0", "width": str(total_w), "height": str(total_h), "fill": "#f8fafc"},
    )

    did = str(detail["detail_id"])
    scale_label = str(detail.get("scale_label", "N.T.S."))
    title_txt = str(detail.get("title", did))
    header_bar = ET.SubElement(
        svg,
        "rect",
        {"x": "0", "y": "0", "width": str(total_w), "height": "28", "fill": "#0f172a"},
    )
    _ = header_bar
    hdr = ET.SubElement(
        svg,
        "text",
        {
            "x": "10",
            "y": "19",
            "fill": "#f8fafc",
            "font-family": "monospace",
            "font-size": "12",
            "font-weight": "700",
        },
    )
    hdr.text = f"{did} | {title_txt} | {scale_label}"

    if crop_href:
        ET.SubElement(
            svg,
            "image",
            {
                "href": crop_href,
                "x": str(pad_l),
                "y": str(pad_t),
                "width": str(zw),
                "height": str(zh),
            },
        )

    ET.SubElement(
        svg,
        "rect",
        {
            "x": str(pad_l),
            "y": str(pad_t),
            "width": str(zw),
            "height": str(zh),
            "fill": "none",
            "stroke": "#475569",
            "stroke-width": "1.5",
        },
    )

    px_x = detail.get("px_per_ft_x")
    px_y = detail.get("px_per_ft_y")
    origin = detail.get("origin_px")
    if origin and px_x and px_y:
        ox = float(origin[0])
        oy = float(origin[1])
        px_per_ft_x = float(px_x)
        px_per_ft_y = float(px_y)
        step_x = _choose_grid_step_ft(px_per_ft_x)
        step_y = _choose_grid_step_ft(px_per_ft_y)

        layer_grid = ET.SubElement(svg, "g", {"id": "imperial-grid"})
        min_x_ft = (x0 - ox) / px_per_ft_x
        max_x_ft = (x1 - ox) / px_per_ft_x
        kx_start = math.ceil(min_x_ft / step_x)
        kx_end = math.floor(max_x_ft / step_x)
        for k in range(kx_start, kx_end + 1):
            x_ft = k * step_x
            gx = pad_l + ((ox + x_ft * px_per_ft_x) - x0) * zoom
            if pad_l <= gx <= pad_l + zw:
                ET.SubElement(
                    layer_grid,
                    "line",
                    {
                        "x1": f"{gx:.1f}",
                        "y1": str(pad_t),
                        "x2": f"{gx:.1f}",
                        "y2": str(pad_t + zh),
                        "stroke": "#94a3b8",
                        "stroke-width": "0.6",
                        "stroke-opacity": "0.45",
                    },
                )
                t_el = ET.SubElement(
                    layer_grid,
                    "text",
                    {
                        "x": f"{gx:.1f}",
                        "y": str(pad_t + zh + 14),
                        "fill": "#334155",
                        "font-family": "monospace",
                        "font-size": "9",
                        "text-anchor": "middle",
                    },
                )
                t_el.text = _format_ft_tick(x_ft)

        min_y_ft = (oy - y1) / px_per_ft_y
        max_y_ft = (oy - y0) / px_per_ft_y
        ky_start = math.ceil(min_y_ft / step_y)
        ky_end = math.floor(max_y_ft / step_y)
        for k in range(ky_start, ky_end + 1):
            y_ft = k * step_y
            gy = pad_t + ((oy - y_ft * px_per_ft_y) - y0) * zoom
            if pad_t <= gy <= pad_t + zh:
                ET.SubElement(
                    layer_grid,
                    "line",
                    {
                        "x1": str(pad_l),
                        "y1": f"{gy:.1f}",
                        "x2": str(pad_l + zw),
                        "y2": f"{gy:.1f}",
                        "stroke": "#94a3b8",
                        "stroke-width": "0.6",
                        "stroke-opacity": "0.45",
                    },
                )
                t_el = ET.SubElement(
                    layer_grid,
                    "text",
                    {
                        "x": str(pad_l - 5),
                        "y": f"{gy + 3:.1f}",
                        "fill": "#334155",
                        "font-family": "monospace",
                        "font-size": "9",
                        "text-anchor": "end",
                    },
                )
                t_el.text = _format_ft_tick(y_ft)

    if origin:
        ox_z = pad_l + (float(origin[0]) - x0) * zoom
        oy_z = pad_t + (float(origin[1]) - y0) * zoom
        ET.SubElement(svg, "circle", {"cx": f"{ox_z:.1f}", "cy": f"{oy_z:.1f}", "r": "5", "fill": "#f59e0b"})
        ET.SubElement(
            svg,
            "line",
            {
                "x1": f"{ox_z - 14:.1f}",
                "y1": f"{oy_z:.1f}",
                "x2": f"{ox_z + 14:.1f}",
                "y2": f"{oy_z:.1f}",
                "stroke": "#f59e0b",
                "stroke-width": "2",
            },
        )
        ET.SubElement(
            svg,
            "line",
            {
                "x1": f"{ox_z:.1f}",
                "y1": f"{oy_z - 14:.1f}",
                "x2": f"{ox_z:.1f}",
                "y2": f"{oy_z + 14:.1f}",
                "stroke": "#f59e0b",
                "stroke-width": "2",
            },
        )

    mat_groups: dict[str, ET.Element] = {}
    used_materials: list[str] = []
    for prim in record.get("primitives", []):
        if str(prim.get("detail_id")) != did:
            continue
        px_pts = [_ft_to_px_pt(pt, detail) for pt in prim.get("points_ft", [])]
        valid_pts = [pt for pt in px_pts if pt is not None]
        if not valid_pts:
            continue

        mat_id = str(prim.get("fabrica_material_id") or "")
        layer_key = mat_id if mat_id in FABRICA_MATERIAL_STYLES else "datum"
        if layer_key not in mat_groups:
            mat_groups[layer_key] = ET.SubElement(svg, "g", {"id": f"layer-{layer_key}"})
            if layer_key != "datum":
                used_materials.append(layer_key)

        z_pts = [(pad_l + (px - x0) * zoom, pad_t + (py - y0) * zoom) for px, py in valid_pts]
        _render_primitive_svg_elements(mat_groups[layer_key], prim, z_pts, width_scale=1.25)

    legend_y = pad_t + zh + 28
    lx = float(pad_l)
    layer_legend = ET.SubElement(svg, "g", {"id": "material-legend"})
    for mat_id in used_materials:
        style = FABRICA_MATERIAL_STYLES[mat_id]
        ET.SubElement(
            layer_legend,
            "rect",
            {
                "x": f"{lx:.1f}",
                "y": str(legend_y),
                "width": "12",
                "height": "12",
                "fill": style["fill"],
                "fill-opacity": "0.55",
                "stroke": style["stroke"],
                "stroke-width": "1.5",
                "rx": "2",
            },
        )
        lbl = ET.SubElement(
            layer_legend,
            "text",
            {
                "x": f"{lx + 16:.1f}",
                "y": str(legend_y + 10),
                "fill": "#0f172a",
                "font-family": "sans-serif",
                "font-size": "10",
                "font-weight": "600",
            },
        )
        lbl.text = style["label"]
        lx += 16 + len(style["label"]) * 6.5 + 14

    ET.indent(svg, space="  ")
    return ET.tostring(svg, encoding="unicode")


def export_fabrica_parameters(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Export numeric model-bound WorkFacts into SI-metre ``fabrica`` ParameterSet entries."""
    ft_to_m = 0.3048
    in_to_m = 0.0254
    params: list[dict[str, Any]] = []
    for record in records:
        sheet_id = str(record.get("sheet_id", ""))
        for fact in record.get("facts", []):
            binding = fact.get("model_binding")
            nominal = fact.get("nominal_value")
            unit = fact.get("unit")
            cat = fact.get("category")
            if not binding or not isinstance(nominal, int | float):
                continue
            if cat not in {"dimension", "elevation", "radius"} or unit not in {"ft", "in"}:
                continue
            value_m = float(nominal) * (ft_to_m if unit == "ft" else in_to_m)
            params.append(
                {
                    "name": str(binding),
                    "value_m": round(value_m, 6),
                    "nominal_value": float(nominal),
                    "unit": str(unit),
                    "provenance": f"{sheet_id}:{fact.get('detail_id', '')}:{fact.get('fact_id', '')}",
                    "verification": str(fact.get("verification", "inferred")),
                }
            )
    return params


def _unit_vec3(vec: list[float]) -> tuple[float, float, float]:
    """Normalize a 3-element vector."""
    x, y, z = float(vec[0]), float(vec[1]), float(vec[2])
    norm = math.sqrt(x * x + y * y + z * z)
    if norm <= 1e-12:
        raise ValueError(f"Cannot normalize zero-length vector: {vec!r}")
    return x / norm, y / norm, z / norm


def project_detail_to_3d(
    record: dict[str, Any],
    detail: dict[str, Any],
) -> dict[str, Any] | None:
    """Project a registered 2D ``DetailViewport`` and its vectors into 3D world-space metres."""
    wf = detail.get("world_frame")
    origin_px = detail.get("origin_px")
    px_x = detail.get("px_per_ft_x")
    px_y = detail.get("px_per_ft_y")
    if not wf or not origin_px or not px_x or not px_y:
        return None

    ft_to_m = 0.3048
    o_ft = [float(v) for v in wf["origin_ft"]]
    ux, uy, uz = _unit_vec3(wf["u_axis"])
    vx, vy, vz = _unit_vec3(wf["v_axis"])
    nx = uy * vz - uz * vy
    ny = uz * vx - ux * vz
    nz = ux * vy - uy * vx
    n_hat = _unit_vec3([nx, ny, nz])

    rot_rad = math.radians(float(detail.get("rot_deg", 0.0)))
    cos_r = math.cos(rot_rad)
    sin_r = math.sin(rot_rad)

    def model_to_world_m(u_ft: float, v_ft: float) -> list[float]:
        return [
            round((o_ft[0] + u_ft * ux + v_ft * vx) * ft_to_m, 5),
            round((o_ft[1] + u_ft * uy + v_ft * vy) * ft_to_m, 5),
            round((o_ft[2] + u_ft * uz + v_ft * vz) * ft_to_m, 5),
        ]

    def paper_to_world_m(rx_ft: float, ry_ft: float) -> list[float]:
        # Invert _ft_to_px_pt paper rotation so scanned crop pixels align with model vectors
        u_ft = rx_ft * cos_r + ry_ft * sin_r
        v_ft = -rx_ft * sin_r + ry_ft * cos_r
        return model_to_world_m(u_ft, v_ft)

    ox, oy = float(origin_px[0]), float(origin_px[1])
    x0, y0, x1, y1 = [int(v) for v in detail["bbox_px"]]
    u_min = (x0 - ox) / float(px_x)
    u_max = (x1 - ox) / float(px_x)
    v_max = (oy - y0) / float(px_y)
    v_min = (oy - y1) / float(px_y)

    # Order: BL (u=0,v=1), BR (u=1,v=1), TR (u=1,v=0), TL (u=0,v=0) matching WebGL2 texture UVs
    quad_corners_m = [
        paper_to_world_m(u_min, v_min),
        paper_to_world_m(u_max, v_min),
        paper_to_world_m(u_max, v_max),
        paper_to_world_m(u_min, v_max),
    ]
    center_m = [
        round(sum(corner[axis] for corner in quad_corners_m) / 4.0, 5)
        for axis in range(3)
    ]
    span_w = (u_max - u_min) * ft_to_m
    span_h = (v_max - v_min) * ft_to_m
    span_m = round(math.hypot(span_w, span_h), 4)

    did = str(detail["detail_id"])
    projected_prims: list[dict[str, Any]] = []
    for prim in record.get("primitives", []):
        if str(prim.get("detail_id")) != did:
            continue
        pts_ft = prim.get("points_ft", [])
        if len(pts_ft) < 2:
            continue
        mat_id = str(prim.get("fabrica_material_id") or "")
        style = FABRICA_MATERIAL_STYLES.get(mat_id)
        if style:
            stroke = style["stroke"]
            fill = style["fill"]
            label = style["label"]
        else:
            pstyle = resolve_primitive_style(prim)
            stroke = pstyle["stroke"]
            fill = pstyle["fill"]
            kind_str = str(prim.get("kind", ""))
            label = "Break" if kind_str == "break_line" else "Datum"
        projected_prims.append(
            {
                "id": str(prim["id"]),
                "kind": str(prim.get("kind", "structural_member")),
                "closed": bool(prim.get("closed")),
                "points_m": [model_to_world_m(float(p[0]), float(p[1])) for p in pts_ft],
                "fabrica_material_id": prim.get("fabrica_material_id"),
                "stroke": stroke,
                "fill": fill,
                "label": label,
                "prim_label": prim.get("label"),
                "ingetrazo_layer": prim.get("ingetrazo_layer"),
                "notes": prim.get("notes"),
            }
        )

    cam_dist = max(4.0, span_m * 1.35)
    default_cam = {
        "target": center_m,
        "eye_offset_m": [
            round(n_hat[0] * cam_dist, 4),
            round(n_hat[1] * cam_dist, 4),
            round(n_hat[2] * cam_dist + (0.6 if abs(n_hat[2]) < 0.8 else 0.0), 4),
        ],
    }

    anchor = detail.get("anchor") or {}
    placement: dict[str, Any] = {
        "sheet_id": str(record["sheet_id"]),
        "detail_id": did,
        "slug": detail_slug(did),
        "title": str(detail.get("title", did)),
        "scale_label": str(detail.get("scale_label", "N.T.S.")),
        "origin_m": [round(v * ft_to_m, 5) for v in o_ft],
        "u_axis": [round(ux, 6), round(uy, 6), round(uz, 6)],
        "v_axis": [round(vx, 6), round(vy, 6), round(vz, 6)],
        "normal": [round(n_hat[0], 6), round(n_hat[1], 6), round(n_hat[2], 6)],
        "quad_corners_m": quad_corners_m,
        "center_m": center_m,
        "span_m": span_m,
        "camera": wf.get("camera") or default_cam,
        "section_cut": wf.get("section_cut"),
        "placement_note": wf.get("placement_note"),
        "primitives": projected_prims,
    }
    if anchor.get("break_group"):
        placement["break_group"] = str(anchor["break_group"])
    if anchor.get("datum_el"):
        placement["datum_el"] = str(anchor["datum_el"])
    return placement
