"""Initialize the 47-sheet Architectural Scriptorium manifest (``drawings/manifest.json``).

Scans ``docsrc/_static/drawings/[0-9][0-9]-*.jpg`` for exact pixel geometry,
parses title blocks and summaries from ``references/drawings_index.md``, and
seeds pre-calibrated viewports from ``scripts/build_drawing_overlays.py``.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = REPO_ROOT / "src"
SCRIPTS_DIR = REPO_ROOT / "scripts"
for p in (SRC_DIR, SCRIPTS_DIR):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import build_drawing_overlays as bdo
from phiarchitect.mountangel.scriptorium import (
    DEFAULT_PX_PER_PAPER_IN,
    parse_arch_scale,
)

DRAWINGS_DIR = REPO_ROOT / "docsrc" / "_static" / "drawings"
INDEX_MD = REPO_ROOT / "references" / "drawings_index.md"
SHEETS_DIR = REPO_ROOT / "drawings" / "sheets"
MANIFEST_PATH = REPO_ROOT / "drawings" / "manifest.json"

_FILE_RE = re.compile(r"^(\d{2}-(?:a\d+|f\d+|s\d+(?:-\d+)?))_gm.*\.jpg$", re.IGNORECASE)
_INDEX_HEADING_RE = re.compile(r"^###\s+(\S+\.jpg)\s*$")
_FIELD_RE = re.compile(r"^-\s+\*\*(Type|Title Block|Contents)\*\*:\s*(.+?)\s*$")

_SERIES_LABELS = {"a": "A-Series", "f": "F-Series", "s": "S-Series"}


def _sheet_id_from_filename(filename: str) -> str:
    m = _FILE_RE.match(filename)
    if not m:
        raise ValueError(f"Unexpected drawing filename format: {filename}")
    raw = m.group(1).lower()
    return raw.replace("-s8-1", "-s8")


def _sheet_num_and_series(sheet_id: str) -> tuple[int, str]:
    num_str, code = sheet_id.split("-", 1)
    return int(num_str), _SERIES_LABELS.get(code[0], "Other")


def _assign_batch(sheet_id: str) -> int:
    num, series = _sheet_num_and_series(sheet_id)
    if series == "A-Series":
        if 1 <= num <= 10:
            return 1
        if 11 <= num <= 14:
            return 2
        return 3
    if series == "F-Series":
        return 1
    if series == "S-Series":
        return 1 if num <= 36 else 4
    return 4


def parse_drawings_index(path: Path) -> dict[str, dict[str, str]]:
    """Extract Type, Title Block, and Contents keyed by drawing filename."""
    entries: dict[str, dict[str, str]] = {}
    current_file: str | None = None
    for line in path.read_text(encoding="utf-8").splitlines():
        hm = _INDEX_HEADING_RE.match(line.strip())
        if hm:
            current_file = hm.group(1)
            entries[current_file] = {"type": "", "title_block": "", "contents": ""}
            continue
        if current_file is None:
            continue
        fm = _FIELD_RE.match(line.strip())
        if fm:
            key = fm.group(1).lower().replace(" ", "_")
            entries[current_file][key] = fm.group(2)
    return entries


def _view_type_from_spec(spec: bdo.ViewSpec) -> str:
    if spec.mode.startswith("elev_"):
        return "elevation"
    if spec.mode.startswith("section_"):
        return "section"
    if "ceiling" in spec.title.lower() or "10-a10" in spec.view_id:
        return "rcp"
    return "plan"


def _anchor_from_spec(spec: bdo.ViewSpec) -> dict[str, Any]:
    if spec.mode in {"plan_cut", "plan_proj"}:
        return {
            "plane": "XY",
            "elevation_ft": round(spec.cut_val_m / 0.3048, 2),
            "z_min_m": spec.z_min_m,
            "z_max_m": spec.z_max_m,
        }
    if spec.mode.startswith("section_"):
        axis = "X" if spec.mode == "section_x" else "Y"
        return {"plane": "XZ" if axis == "Y" else "YZ", "axis": axis, "cut_val_m": spec.cut_val_m}
    return {"plane": spec.mode}


def build_manifest() -> dict[str, Any]:
    """Assemble the complete 47-sheet manifest dictionary."""
    index_meta = parse_drawings_index(INDEX_MD)
    specs_by_file: dict[str, list[bdo.ViewSpec]] = {}
    for spec in bdo.VIEW_SPECS:
        specs_by_file.setdefault(spec.drawing_file, []).append(spec)

    drawing_files = sorted(p for p in DRAWINGS_DIR.glob("[0-9][0-9]-*.jpg"))
    sheets: list[dict[str, Any]] = []
    calibrated_count = 0

    for img_path in drawing_files:
        fname = img_path.name
        sheet_id = _sheet_id_from_filename(fname)
        sheet_num, series = _sheet_num_and_series(sheet_id)
        batch = _assign_batch(sheet_id)
        with Image.open(img_path) as im:
            w_px, h_px = im.size

        idx_info = index_meta.get(fname, {})
        title_block = idx_info.get("title_block") or sheet_id.upper()
        sheet_type = idx_info.get("type") or ""
        contents = idx_info.get("contents") or ""

        viewports: list[dict[str, Any]] = []
        _, default_ratio = parse_arch_scale('1/8" = 1\'-0"')
        for spec in specs_by_file.get(fname, []):
            bbox = list(spec.crop_box) if spec.crop_box else [0, 0, w_px, h_px]
            viewports.append(
                {
                    "detail_id": spec.view_id,
                    "callout_number": spec.view_id,
                    "title": spec.title,
                    "view_type": _view_type_from_spec(spec),
                    "bbox_px": bbox,
                    "scale_label": '1/8" = 1\'-0"',
                    "scale_ratio": default_ratio,
                    "px_per_ft_x": spec.scale_x,
                    "px_per_ft_y": spec.scale_y,
                    "scale_source": "calibrated",
                    "origin_px": [spec.origin_x, spec.origin_y],
                    "rot_deg": spec.rot_deg,
                    "anchor": _anchor_from_spec(spec),
                    "parent_refs": [],
                    "status": "calibrated",
                }
            )

        sheet_json_path = SHEETS_DIR / f"{sheet_id}.json"
        sheet_rel = f"drawings/sheets/{sheet_id}.json" if sheet_json_path.exists() else None
        if sheet_json_path.exists():
            saved = json.loads(sheet_json_path.read_text(encoding="utf-8"))
            viewports = saved.get("details", viewports)
            status = (
                "traced"
                if any(d.get("status") in {"traced", "verified"} for d in viewports)
                else "segmented"
            )
            detail_count = len(viewports)
            fact_count = len(saved.get("facts", []))
            primitive_count = len(saved.get("primitives", []))
        else:
            status = "calibrated" if viewports else "indexed"
            detail_count = len(viewports)
            fact_count = 0
            primitive_count = 0

        if any(d.get("status") in {"calibrated", "traced", "verified"} for d in viewports):
            calibrated_count += 1

        sheets.append(
            {
                "sheet_id": sheet_id,
                "sheet_number": sheet_num,
                "series": series,
                "batch": batch,
                "drawing_file": fname,
                "width_px": w_px,
                "height_px": h_px,
                "px_per_paper_in": DEFAULT_PX_PER_PAPER_IN,
                "sheet_type": sheet_type,
                "title_block": title_block,
                "contents": contents,
                "status": status,
                "sheet_file": sheet_rel,
                "detail_count": detail_count,
                "primitive_count": primitive_count,
                "fact_count": fact_count,
                "viewports": viewports,
            }
        )

    return {
        "schema_version": "1.0.0",
        "project": "Mount Angel Abbey Library — Architectural Scriptorium",
        "master_datum": "Working Point #3 (0'-0\", 0'-0\" on Level 3 EL. +128'-6\" / Survey Grid 6)",
        "total_sheets": len(sheets),
        "calibrated_or_better_sheets": calibrated_count,
        "batches": {
            "1": "Plans, Reflected Ceiling Plans, Furniture & Structural Plans (01-a1..10-a10, 29-f1..31-f3, 32-s1..36-s5)",
            "2": "Exterior Elevations & Master Cross-Sections (11-a11..14-a14)",
            "3": "Architectural Details, Schedules & Millwork (15-a15..24-a24, 27-a26, 28-a27)",
            "4": "Structural Details, Walls, H-Columns & Steel Framing (37-s6..49-s18)",
        },
        "sheets": sheets,
    }


def main() -> None:
    manifest = build_manifest()
    MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(
        f"[manifest] wrote {manifest['total_sheets']} sheets "
        f"({manifest['calibrated_or_better_sheets']} calibrated/traced) -> {MANIFEST_PATH}"
    )


if __name__ == "__main__":
    main()
