"""Regression tests for the Architectural Scriptorium schema, manifest, and seed sheets."""

from __future__ import annotations

import copy
import json
import xml.etree.ElementTree as ET
from pathlib import Path

from phiarchitect.mountangel.scriptorium import (
    DEFAULT_PX_PER_PAPER_IN,
    export_fabrica_parameters,
    parse_arch_scale,
    predict_px_per_ft,
    render_sheet_segmentation_svg,
    validate_sheet_record,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = REPO_ROOT / "drawings" / "manifest.json"
SHEETS_DIR = REPO_ROOT / "drawings" / "sheets"


def test_arch_scale_parsing_and_prediction() -> None:
    """Standard imperial, engineering, full-size, and N.T.S. scales parse deterministically."""
    assert parse_arch_scale('1/8" = 1\'-0"') == (0.125, 96.0)
    assert parse_arch_scale('1/4" = 1\'-0"') == (0.25, 48.0)
    assert parse_arch_scale('3/4" = 1\'-0"') == (0.75, 16.0)
    assert parse_arch_scale('1-1/2" = 1\'-0"') == (1.5, 8.0)
    assert parse_arch_scale('3" = 1\'-0"') == (3.0, 4.0)
    assert parse_arch_scale('1" = 20\'-0"') == (0.05, 240.0)
    assert parse_arch_scale("FULL SIZE") == (12.0, 1.0)
    assert parse_arch_scale("N.T.S.") == (None, None)

    assert predict_px_per_ft('1/8" = 1\'-0"') == 0.125 * DEFAULT_PX_PER_PAPER_IN
    assert predict_px_per_ft('3/4" = 1\'-0"') == 0.75 * DEFAULT_PX_PER_PAPER_IN
    assert predict_px_per_ft("N.T.S.") is None


def test_manifest_covers_all_47_sheets() -> None:
    """Manifest registers all 47 archival scans with valid batches and linked seed sheets."""
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    assert manifest["total_sheets"] == 47
    sheets = manifest["sheets"]
    assert len(sheets) == 47

    ids = [s["sheet_id"] for s in sheets]
    assert len(set(ids)) == 47

    by_id = {s["sheet_id"]: s for s in sheets}
    for s in sheets:
        assert s["batch"] in {1, 2, 3, 4}
        img_path = REPO_ROOT / "docsrc" / "_static" / "drawings" / s["drawing_file"]
        assert img_path.exists(), f"Missing archival image {img_path}"

    for seed_id in ("05-a5", "18-a18"):
        entry = by_id[seed_id]
        assert entry["sheet_file"] == f"drawings/sheets/{seed_id}.json"
        assert entry["detail_count"] >= 2
        assert entry["fact_count"] >= 8


def test_seed_sheets_validate_cleanly_and_render_svg() -> None:
    """Seed sheets pass validate_sheet_record, catch corrupt edits, and emit valid SVGs."""
    for seed_id in ("05-a5", "18-a18"):
        sheet_path = SHEETS_DIR / f"{seed_id}.json"
        record = json.loads(sheet_path.read_text(encoding="utf-8"))
        assert validate_sheet_record(record, repo_root=REPO_ROOT) == []

        svg_text = render_sheet_segmentation_svg(record)
        root = ET.fromstring(svg_text)
        assert root.tag.endswith("svg")
        for detail in record["details"]:
            assert detail["detail_id"] in svg_text

        bad_mat = copy.deepcopy(record)
        bad_mat["facts"][0]["fabrica_material_id"] = "unobtainium_99"
        errs = validate_sheet_record(bad_mat, repo_root=REPO_ROOT)
        assert any("unknown fabrica_material_id" in e for e in errs)

        bad_tol = copy.deepcopy(record)
        for fact in bad_tol["facts"]:
            if fact.get("measured_px") is not None:
                fact["measured_px"] = float(fact["measured_px"]) + 200.0
                break
        tol_errs = validate_sheet_record(bad_tol, repo_root=REPO_ROOT)
        assert any("tolerance" in e for e in tol_errs)


def test_export_fabrica_parameters_si_conversion() -> None:
    """Numeric model-bound WorkFacts export cleanly as SI-metre ParameterSet dictionaries."""
    r05 = json.loads((SHEETS_DIR / "05-a5.json").read_text(encoding="utf-8"))
    r18 = json.loads((SHEETS_DIR / "18-a18.json").read_text(encoding="utf-8"))
    params = export_fabrica_parameters([r05, r18])
    by_name = {p["name"]: p for p in params}

    assert "AaltoGeometry.R_WELL_COL_RING" in by_name
    ring = by_name["AaltoGeometry.R_WELL_COL_RING"]
    assert abs(ring["value_m"] - 32.0 * 0.3048) < 1e-5
    assert ring["provenance"] == "05-a5:PLAN/A5:F-A5-PLAN-004"

    assert "AaltoGeometry.SCOOP_OPENING_WIDTH_FT" in by_name
    scoop = by_name["AaltoGeometry.SCOOP_OPENING_WIDTH_FT"]
    assert abs(scoop["value_m"] - 12.3333 * 0.3048) < 1e-4
    assert scoop["provenance"] == "18-a18:4/A18:F-A18-4-001"
