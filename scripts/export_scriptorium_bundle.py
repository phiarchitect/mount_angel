"""Export unified JSON bundles and 3D world-space placements for static web apps."""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from phiarchitect.mountangel.scriptorium import (
    FABRICA_MATERIAL_STYLES,
    VIEW_TYPE_COLORS,
    detail_slug,
    project_detail_to_3d,
)

SHEETS_DIR = REPO_ROOT / "drawings" / "sheets"
MANIFEST_PATH = REPO_ROOT / "drawings" / "manifest.json"
AUDIT_REPORT_PATH = REPO_ROOT / "drawings" / "audit_report.json"
ATOMIC_COVERAGE_PATH = REPO_ROOT / "drawings" / "atomic_coverage.json"
DETAILS_SRC_DIR = REPO_ROOT / "drawings" / "details"
STATIC_SCRIPTORIUM_DIR = REPO_ROOT / "docsrc" / "_static" / "scriptorium"
STATIC_DETAILS_DIR = STATIC_SCRIPTORIUM_DIR / "details"
BUNDLE_PATH = STATIC_SCRIPTORIUM_DIR / "scriptorium_bundle.json"
PLACEMENTS_PATH = STATIC_SCRIPTORIUM_DIR / "placements_3d.json"


def _sync_detail_crops(sheet_ids: list[str]) -> int:
    """Copy *_crop.png files alongside static proof cards for WebGL2 detail planes."""
    copied = 0
    for sid in sheet_ids:
        src_dir = DETAILS_SRC_DIR / sid
        if not src_dir.exists():
            continue
        dst_dir = STATIC_DETAILS_DIR / sid
        dst_dir.mkdir(parents=True, exist_ok=True)
        for crop_png in sorted(src_dir.glob("*_crop.png")):
            shutil.copy2(crop_png, dst_dir / crop_png.name)
            copied += 1
    return copied


def export_bundles() -> tuple[dict[str, Any], dict[str, Any]]:
    """Build scriptorium_bundle.json and placements_3d.json from all 47 sheet records."""
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    report = json.loads(AUDIT_REPORT_PATH.read_text(encoding="utf-8"))
    coverage = (
        json.loads(ATOMIC_COVERAGE_PATH.read_text(encoding="utf-8"))
        if ATOMIC_COVERAGE_PATH.exists()
        else {"atomic_sheets": [], "grouped_strip_sheets": []}
    )

    sheet_ids = [str(entry["sheet_id"]) for entry in manifest["sheets"]]
    crops_copied = _sync_detail_crops(sheet_ids)

    atomic_set = set(coverage.get("atomic_sheets", []))
    sheets_payload: list[dict[str, Any]] = []
    placements: list[dict[str, Any]] = []

    for sid in sheet_ids:
        record = json.loads((SHEETS_DIR / f"{sid}.json").read_text(encoding="utf-8"))
        src_det_dir = DETAILS_SRC_DIR / sid
        has_cards = src_det_dir.exists() and any(src_det_dir.glob("*_proof.png"))

        enriched_details: list[dict[str, Any]] = []
        for det in record.get("details", []):
            det_copy = dict(det)
            slug = detail_slug(str(det["detail_id"]))
            det_copy["slug"] = slug
            crop_exists = (STATIC_DETAILS_DIR / sid / f"{slug}_crop.png").exists()
            det_copy["crop_url"] = (
                f"_static/scriptorium/details/{sid}/{slug}_crop.png"
                if crop_exists
                else None
            )

            proj = project_detail_to_3d(record, det)
            det_copy["has_3d_placement"] = proj is not None
            if proj is not None:
                proj["key"] = f"{sid}:{det['detail_id']}"
                proj["crop_url"] = det_copy["crop_url"]
                placements.append(proj)

            enriched_details.append(det_copy)

        rec_out = dict(record)
        rec_out["details"] = enriched_details
        rec_out["classification"] = "atomic" if sid in atomic_set else "grouped_strips"
        rec_out["detail_cards_available"] = has_cards
        rec_out["image_url"] = f"_static/drawings/{record['drawing_file']}"
        rec_out["proof_url"] = f"_static/scriptorium/proofs/{sid}_proof.png"
        sheets_payload.append(rec_out)

    bundle = {
        "schema_version": "1.0",
        "generated_counts": {
            "total_sheets": len(sheets_payload),
            "total_details": sum(len(s.get("details", [])) for s in sheets_payload),
            "total_primitives": sum(len(s.get("primitives", [])) for s in sheets_payload),
            "total_facts": sum(len(s.get("facts", [])) for s in sheets_payload),
            "placements_3d": len(placements),
            "crops_synced": crops_copied,
        },
        "material_styles": FABRICA_MATERIAL_STYLES,
        "view_type_colors": VIEW_TYPE_COLORS,
        "audit_summary": {
            "checked_numeric_bindings": report["aalto_geometry_audit"]["checked_numeric_bindings"],
            "exact_matches": report["aalto_geometry_audit"]["exact_matches"],
            "within_tolerance": report["aalto_geometry_audit"]["within_tolerance"],
            "discrepancies": report["aalto_geometry_audit"]["discrepancies"],
            "fabrica_parameter_count": report["fabrica_parameter_count"],
        },
        "atomic_coverage": {
            "atomic_sheet_count": coverage.get("atomic_sheet_count", len(atomic_set)),
            "grouped_strip_sheet_count": coverage.get("grouped_strip_sheet_count", 0),
        },
        "sheets": sheets_payload,
    }

    placements_doc = {
        "schema_version": "1.0",
        "placement_count": len(placements),
        "placements": placements,
    }
    return bundle, placements_doc


def main() -> int:
    bundle, placements_doc = export_bundles()
    STATIC_SCRIPTORIUM_DIR.mkdir(parents=True, exist_ok=True)
    BUNDLE_PATH.write_text(json.dumps(bundle, separators=(",", ":")) + "\n", encoding="utf-8")
    PLACEMENTS_PATH.write_text(json.dumps(placements_doc, indent=2) + "\n", encoding="utf-8")
    counts = bundle["generated_counts"]
    print(
        f"[bundle] sheets={counts['total_sheets']} details={counts['total_details']} "
        f"primitives={counts['total_primitives']} 3d_placements={counts['placements_3d']} "
        f"crops={counts['crops_synced']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
