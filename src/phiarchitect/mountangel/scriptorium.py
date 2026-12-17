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
    if norm in {"FULL", "FULL SIZE", "1:1", '12" = 1\'-0"'}:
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
        label_w = max(120, len(badge) * 7 + 14)
        ET.SubElement(
            layer_boxes,
            "rect",
            {
                "x": str(x0),
                "y": str(max(0, y0 - 18)),
                "width": str(label_w),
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
        if len(valid_pts) < 2:
            continue
        pts_attr = " ".join(f"{x:.1f},{y:.1f}" for x, y in valid_pts)
        tag = "polygon" if prim.get("closed") else "polyline"
        color = "#16a34a" if prim.get("kind") == "regulating_ray" else "#e11d48"
        ET.SubElement(
            layer_vecs,
            tag,
            {
                "id": str(prim["id"]),
                "points": pts_attr,
                "fill": "none",
                "stroke": color,
                "stroke-width": "1.4",
                "stroke-opacity": "0.85",
            },
        )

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
