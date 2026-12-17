"""Regression tests for the Architectural Scriptorium schema, manifest, and captured sheets."""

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
OVERLAYS_DIR = REPO_ROOT / "drawings" / "overlays"
PROOFS_DIR = REPO_ROOT / "drawings" / "proofs"

BATCH_1_IDS: tuple[str, ...] = (
    "01-a1",
    "02-a2",
    "03-a3",
    "04-a4",
    "05-a5",
    "06-a6",
    "07-a7",
    "08-a8",
    "09-a9",
    "10-a10",
    "29-f1",
    "30-f2",
    "31-f3",
    "32-s1",
    "33-s2",
    "34-s3",
    "35-s4",
    "36-s5",
)

BATCH_2_IDS: tuple[str, ...] = (
    "11-a11",
    "12-a12",
    "13-a13",
    "14-a14",
)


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
    """Manifest registers all 47 archival scans with valid batches and linked sheet records."""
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


def test_batch_1_complete_in_manifest() -> None:
    """All 18 Batch 1 plan sheets are captured, segmented, and linked in manifest.json."""
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    by_id = {s["sheet_id"]: s for s in manifest["sheets"]}

    for sid in BATCH_1_IDS:
        assert sid in by_id, f"Missing Batch 1 sheet {sid} in manifest"
        entry = by_id[sid]
        assert entry["batch"] == 1
        assert entry["sheet_file"] == f"drawings/sheets/{sid}.json"
        assert entry["detail_count"] >= 1
        assert entry["fact_count"] >= 5


def test_batch_2_complete_in_manifest() -> None:
    """All 4 Batch 2 elevation/section sheets are captured and linked in manifest.json."""
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    by_id = {s["sheet_id"]: s for s in manifest["sheets"]}

    for sid in BATCH_2_IDS:
        assert sid in by_id, f"Missing Batch 2 sheet {sid} in manifest"
        entry = by_id[sid]
        assert entry["batch"] == 2
        assert entry["sheet_file"] == f"drawings/sheets/{sid}.json"
        assert entry["detail_count"] >= 4
        assert entry["fact_count"] >= 5


def test_all_captured_sheets_validate_and_render_svg() -> None:
    """Every captured sheet JSON validates cleanly and has matching SVG and PNG proof artifacts."""
    sheet_files = sorted(SHEETS_DIR.glob("*.json"))
    assert len(sheet_files) >= 23

    for sheet_path in sheet_files:
        sid = sheet_path.stem
        record = json.loads(sheet_path.read_text(encoding="utf-8"))
        assert validate_sheet_record(record, repo_root=REPO_ROOT) == [], f"Errors in {sid}"

        svg_text = render_sheet_segmentation_svg(record)
        root = ET.fromstring(svg_text)
        assert root.tag.endswith("svg")
        for detail in record["details"]:
            assert detail["detail_id"] in svg_text

        assert (OVERLAYS_DIR / f"{sid}.svg").exists(), f"Missing SVG overlay for {sid}"
        assert (PROOFS_DIR / f"{sid}_proof.png").exists(), f"Missing proof PNG for {sid}"


def test_validation_catches_invalid_material_and_residual() -> None:
    """Validation rejects unknown fabrica material IDs and out-of-tolerance spans."""
    record = json.loads((SHEETS_DIR / "05-a5.json").read_text(encoding="utf-8"))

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
