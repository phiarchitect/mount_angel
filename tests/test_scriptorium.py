"""Regression tests for the Architectural Scriptorium schema, manifest, and captured sheets."""

from __future__ import annotations

import copy
import json
import math
import xml.etree.ElementTree as ET
from pathlib import Path

from phiarchitect.mountangel.scriptorium import (
    DEFAULT_PX_PER_PAPER_IN,
    FABRICA_CORE_MATERIAL_IDS,
    FABRICA_MATERIAL_STYLES,
    SemanticPrimitive,
    detail_slug,
    export_fabrica_parameters,
    parse_arch_scale,
    predict_px_per_ft,
    project_detail_to_3d,
    render_detail_proof_svg,
    render_sheet_segmentation_svg,
    validate_sheet_record,
)
from phiarchitect.mountangel.scriptorium.cad import (
    TraceBuilder,
    fit_wp_calibration,
    thick_wall_poly,
)
from phiarchitect.mountangel.scriptorium.datum import (
    BOOKCASE_CENTERLINES,
    BOOKCASE_MODULE_FT,
    CONTROL_COUNTER_WORLD_ORIGIN_FT,
    bookcase_centerline_params,
    get_control_counter_geometry_ft,
)
from phiarchitect.mountangel.vectors import AaltoGeometry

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

BATCH_3_IDS: tuple[str, ...] = (
    "15-a15",
    "16-a16",
    "17-a17",
    "18-a18",
    "19-a19",
    "20-a20",
    "21-a21",
    "22-a22",
    "23-a23",
    "24-a24",
    "27-a26",
    "28-a27",
)

BATCH_4_IDS: tuple[str, ...] = (
    "37-s6",
    "38-s7",
    "39-s8",
    "40-s9",
    "41-s10",
    "42-s11",
    "43-s12",
    "44-s13",
    "45-s14",
    "46-s15",
    "47-s16",
    "48-s17",
    "49-s18",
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
    assert parse_arch_scale("FULL SCALE") == (12.0, 1.0)
    assert parse_arch_scale("N.T.S.") == (None, None)

    assert detail_slug("27/A21") == "27_a21"
    assert set(FABRICA_CORE_MATERIAL_IDS) <= set(FABRICA_MATERIAL_STYLES)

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


def _assert_batch_complete(
    batch_num: int,
    sheet_ids: tuple[str, ...],
    min_details: int,
    min_facts: int,
) -> None:
    """Assert that every sheet in a Scriptorium batch is captured and linked in manifest.json."""
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    by_id = {s["sheet_id"]: s for s in manifest["sheets"]}
    for sid in sheet_ids:
        assert sid in by_id, f"Missing Batch {batch_num} sheet {sid} in manifest"
        entry = by_id[sid]
        assert entry["batch"] == batch_num
        assert entry["sheet_file"] == f"drawings/sheets/{sid}.json"
        assert entry["detail_count"] >= min_details
        assert entry["fact_count"] >= min_facts


def test_batch_1_complete_in_manifest() -> None:
    """All 18 Batch 1 plan sheets are captured, segmented, and linked in manifest.json."""
    _assert_batch_complete(1, BATCH_1_IDS, min_details=1, min_facts=5)


def test_batch_2_complete_in_manifest() -> None:
    """All 4 Batch 2 elevation/section sheets are captured and linked in manifest.json."""
    _assert_batch_complete(2, BATCH_2_IDS, min_details=4, min_facts=5)


def test_batch_3_complete_in_manifest() -> None:
    """All 12 Batch 3 architectural detail sheets are captured and linked in manifest.json."""
    _assert_batch_complete(3, BATCH_3_IDS, min_details=2, min_facts=5)


def test_batch_4_complete_in_manifest() -> None:
    """All 13 Batch 4 structural detail sheets are captured and linked in manifest.json."""
    _assert_batch_complete(4, BATCH_4_IDS, min_details=1, min_facts=5)


def test_all_captured_sheets_validate_and_render_svg() -> None:
    """All 47 captured sheet JSONs validate cleanly and have matching SVG and PNG proof artifacts."""
    sheet_files = sorted(SHEETS_DIR.glob("*.json"))
    assert len(sheet_files) == 47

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


def test_audit_report_and_fabrica_export() -> None:
    """Milestone 5 audit, SI fabrica export, and Sphinx Scriptorium gallery are complete."""
    audit_path = REPO_ROOT / "drawings" / "audit_report.json"
    params_path = REPO_ROOT / "drawings" / "fabrica_parameters.json"
    gallery_rst = REPO_ROOT / "docsrc" / "gallery" / "scriptorium.rst"
    static_proofs_dir = REPO_ROOT / "docsrc" / "_static" / "scriptorium" / "proofs"

    assert audit_path.exists()
    assert params_path.exists()
    assert gallery_rst.exists()

    report = json.loads(audit_path.read_text(encoding="utf-8"))
    assert report["total_sheets"] == 47
    assert report["validation_errors"] == []
    assert report["invalid_fabrica_materials"] == []
    assert report["aalto_geometry_audit"]["discrepancies"] == 0
    assert len(report["model_reconciliation_queue"]) >= 4

    params_doc = json.loads(params_path.read_text(encoding="utf-8"))
    assert params_doc["sheet_count"] == 47
    assert params_doc["parameter_count"] > 0
    for param in params_doc["parameters"]:
        assert isinstance(param["value_m"], (int, float))

    copied_proofs = sorted(static_proofs_dir.glob("*_proof.png"))
    assert len(copied_proofs) == 47
    rst_text = gallery_rst.read_text(encoding="utf-8")
    for sid in BATCH_1_IDS + BATCH_2_IDS + BATCH_3_IDS + BATCH_4_IDS:
        assert f"{sid}_proof.png" in rst_text


def test_atomic_detail_cards_and_coverage() -> None:
    """Atomic 21-a21, 48-s17, 49-s18 vertical slice, 4x SVG/PNG cards & coverage report pass."""
    cov_path = REPO_ROOT / "drawings" / "atomic_coverage.json"
    assert cov_path.exists()
    coverage = json.loads(cov_path.read_text(encoding="utf-8"))
    assert coverage["total_sheets"] == 47
    for sid in ("21-a21", "48-s17", "49-s18"):
        assert sid in coverage["atomic_sheets"]

    expected = {
        "21-a21": (33, 33),
        "48-s17": (7, 7),
        "49-s18": (12, 9),
    }
    for sid, (exp_total, exp_traced) in expected.items():
        record = json.loads((SHEETS_DIR / f"{sid}.json").read_text(encoding="utf-8"))
        details = record["details"]
        assert len(details) == exp_total
        assert sum(1 for d in details if d["status"] in {"traced", "verified"}) == exp_traced

        if sid == "21-a21":
            by_det = {d["detail_id"]: d for d in details}
            assert by_det["27/A21"]["scale_label"] == "FULL SIZE"
            assert by_det["33/A21"]["scale_label"] == "FULL SIZE"

        det_dir = REPO_ROOT / "drawings" / "details" / sid
        static_det_dir = REPO_ROOT / "docsrc" / "_static" / "scriptorium" / "details" / sid
        page_rst = REPO_ROOT / "docsrc" / "gallery" / "scriptorium" / f"{sid}.rst"
        assert page_rst.exists()

        first_svg = render_detail_proof_svg(record, details[0])
        root = ET.fromstring(first_svg)
        assert root.tag.endswith("svg")
        assert 'id="layer-' in first_svg

        for d in details:
            slug = detail_slug(d["detail_id"])
            assert (det_dir / f"{slug}_proof.png").exists()
            assert (det_dir / f"{slug}_proof.svg").exists()
            assert (static_det_dir / f"{slug}_proof.png").exists()
            assert (static_det_dir / f"{slug}_proof.svg").exists()


def test_world_frame_validation_and_3d_projection() -> None:
    """world_frame validation catches malformed frames and project_detail_to_3d builds 3D geometry."""
    r48 = json.loads((SHEETS_DIR / "48-s17.json").read_text(encoding="utf-8"))
    bad_wf = copy.deepcopy(r48)
    bad_wf["details"][0]["world_frame"] = {
        "origin_ft": [0.0, 0.0, 0.0],
        "u_axis": [0.0, 0.0, 0.0],
        "v_axis": [0.0, 0.0, 1.0],
    }
    errs = validate_sheet_record(bad_wf, repo_root=REPO_ROOT)
    assert any("world_frame.u_axis" in e for e in errs)

    scoop = next(d for d in r48["details"] if d["detail_id"] == "D/S17")
    proj = project_detail_to_3d(r48, scoop)
    assert proj is not None
    assert len(proj["quad_corners_m"]) == 4
    assert len(proj["primitives"]) >= 4
    assert all(len(pt) == 3 for pt in proj["quad_corners_m"])

    # Rotation inverse verification: bilinear pixel position on quad_corners_m == model primitive vertex
    from phiarchitect.mountangel.scriptorium import _ft_to_px_pt

    syn_det = {
        "detail_id": "SYN/TEST",
        "bbox_px": [100, 200, 300, 400],
        "px_per_ft_x": 40.0,
        "px_per_ft_y": 40.0,
        "origin_px": [200.0, 300.0],
        "rot_deg": -27.0,
        "world_frame": {
            "origin_ft": [10.0, 20.0, 3.5],
            "u_axis": [1.0, 0.0, 0.0],
            "v_axis": [0.0, 1.0, 0.0],
        },
    }
    syn_rec = {
        "sheet_id": "00-test",
        "details": [syn_det],
        "primitives": [
            {
                "id": "p1",
                "detail_id": "SYN/TEST",
                "kind": "structural_wall",
                "points_ft": [[1.25, -0.75], [0.5, 1.1]],
                "closed": False,
            }
        ],
    }
    sproj = project_detail_to_3d(syn_rec, syn_det)
    assert sproj is not None
    c_bl, c_br, c_tr, c_tl = sproj["quad_corners_m"]
    x0, y0, x1, y1 = syn_det["bbox_px"]
    for pt_ft, pt_m in zip(syn_rec["primitives"][0]["points_ft"], sproj["primitives"][0]["points_m"]):
        px, py = _ft_to_px_pt(pt_ft, syn_det)
        su = (px - x0) / (x1 - x0)
        sv = (y1 - py) / (y1 - y0)  # 0 at BL/BR, 1 at TL/TR
        interp = [
            (1 - su) * (1 - sv) * c_bl[a]
            + su * (1 - sv) * c_br[a]
            + su * sv * c_tr[a]
            + (1 - su) * sv * c_tl[a]
            for a in range(3)
        ]
        for a in range(3):
            assert abs(interp[a] - pt_m[a]) < 1e-4


def test_scriptorium_viewer_bundle_and_3d_placements() -> None:
    """Static JSON bundles, 3D placements, and Folio-style Scriptorium Viewer app exist."""
    static_dir = REPO_ROOT / "docsrc" / "_static" / "scriptorium"
    bundle_path = static_dir / "scriptorium_bundle.json"
    placements_path = static_dir / "placements_3d.json"
    extra_dir = REPO_ROOT / "docsrc" / "_extra"

    assert bundle_path.exists()
    assert placements_path.exists()
    for name in (
        "scriptorium-viewer.html",
        "scriptorium-viewer.css",
        "scriptorium-viewer.js",
        "scriptorium-3d.html",
        "scriptorium-3d.css",
        "scriptorium-3d.js",
    ):
        assert (extra_dir / name).exists()

    bundle = json.loads(bundle_path.read_text(encoding="utf-8"))
    assert bundle["generated_counts"]["total_sheets"] == 47
    assert len(bundle["sheets"]) == 47

    placements = json.loads(placements_path.read_text(encoding="utf-8"))
    assert placements["placement_count"] >= 120
    assert "scaffold" in placements
    for skey in ("working_points", "rays", "grids", "datums"):
        assert len(placements["scaffold"][skey]) >= 5
    keys = {p["key"] for p in placements["placements"]}
    for expected_key in (
        "02-a2:PLAN/A2",
        "11-a11:EAST/A11",
        "12-a12:NORTH/A12",
        "13-a13:SEC_AA/A13",
        "17-a17:1A/A17",
        "17-a17:1B/A17",
        "17-a17:1D/A17",
        "17-a17:5A/A17",
        "17-a17:5B/A17",
        "18-a18:5A/A18",
        "18-a18:5B/A18",
        "21-a21:27/A21",
        "27-a26:PLAN/A26",
        "28-a27:CANOPY_RCP/A27",
        "29-f1:PLAN/F1",
        "30-f2:PLAN/F2",
        "31-f3:PLAN/F3",
        "37-s6:C/S6",
        "47-s16:D_S16/S16",
        "48-s17:D/S17",
        "49-s18:B1/S18",
    ):
        assert expected_key in keys, f"Missing 3D placement {expected_key}"
    valid_cats = {"plans", "rcps", "structural_plans", "stacks", "elevations", "sections", "h_columns", "details"}
    seen_cats = {p.get("category") for p in placements["placements"]}
    assert seen_cats == valid_cats
    for p in placements["placements"]:
        assert p.get("category") in valid_cats
        assert "view_type" in p
        assert len(p["quad_corners_m"]) == 4
        assert p["crop_url"] is not None
        assert (REPO_ROOT / "docsrc" / p["crop_url"]).exists(), f"Missing crop for {p['key']}: {p['crop_url']}"

    assert "user_redlines" in placements
    red_keys = {r["key"] for r in placements["user_redlines"]}
    assert "02-a2:PLAN/A2" in red_keys
    for r in placements["user_redlines"]:
        assert len(r["points_m"]) >= 2
        assert all(len(pt) == 3 for pt in r["points_m"])


def test_semantic_primitive_label_and_working_point_svg() -> None:
    """SemanticPrimitive preserves label and renders 1-pt working_point + ray bubbles in SVG."""
    wp = SemanticPrimitive(
        id="wp-test",
        detail_id="PLAN/A5",
        kind="working_point",
        points_ft=[[0.0, 0.0]],
        label="WP3",
    )
    wp2 = SemanticPrimitive.from_dict(wp.to_dict())
    assert wp2.label == "WP3"

    r05 = json.loads((SHEETS_DIR / "05-a5.json").read_text(encoding="utf-8"))
    svg_text = render_sheet_segmentation_svg(r05)
    assert "WP3" in svg_text
    assert ">A<" in svg_text or "A</text>" in svg_text
    assert "A-A" in svg_text


def test_core_floor_plans_rich_vector_capture_and_3d_placements() -> None:
    """All 4 core floor plans (06-a6, 05-a5, 04-a4, 03-a3) carry full CAD traces & 3D anchors."""
    expected_min = {
        "06-a6": 70,
        "05-a5": 180,
        "04-a4": 150,
        "03-a3": 75,
    }
    for sid, min_count in expected_min.items():
        rec = json.loads((SHEETS_DIR / f"{sid}.json").read_text(encoding="utf-8"))
        assert len(rec["primitives"]) >= min_count, f"{sid} too few primitives"
        kinds = {p["kind"] for p in rec["primitives"]}
        assert "column_round" in kinds
        assert "working_point" in kinds
        assert "regulating_ray" in kinds

    placements = json.loads(
        (REPO_ROOT / "docsrc" / "_static" / "scriptorium" / "placements_3d.json").read_text(encoding="utf-8")
    )
    keys = {p["key"] for p in placements["placements"]}
    for plan_key in ("03-a3:PLAN/A3", "04-a4:PLAN/A4", "05-a5:PLAN/A5", "06-a6:PLAN/A6"):
        assert plan_key in keys, f"Missing 3D floor plan placement {plan_key}"


def _point_line_dist_ft(pt: tuple[float, float], p0: list[float], p1: list[float]) -> float:
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    length = math.hypot(dx, dy)
    assert length > 1e-6
    return abs(dy * pt[0] - dx * pt[1] + p1[0] * p0[1] - p1[1] * p0[0]) / length


def test_core_plan_rays_converge_on_wp2_and_wp3() -> None:
    """Regulating rays B/C/D converge on WP #3 and rays A/E converge on WP #2 across all 4 plans."""
    hub_by_ray = {
        "A": AaltoGeometry.WP2,
        "B": AaltoGeometry.WP3,
        "C": AaltoGeometry.WP3,
        "D": AaltoGeometry.WP3,
        "E": AaltoGeometry.WP2,
    }
    for sid in ("06-a6", "05-a5", "04-a4", "03-a3"):
        rec = json.loads((SHEETS_DIR / f"{sid}.json").read_text(encoding="utf-8"))
        rays = [p for p in rec["primitives"] if p["kind"] == "regulating_ray"]
        assert {p["label"] for p in rays} == {"A", "B", "C", "D", "E"}
        for ray in rays:
            p0, p1 = ray["points_ft"][0], ray["points_ft"][1]
            dist = _point_line_dist_ft(hub_by_ray[ray["label"]], p0, p1)
            assert dist <= 0.05, f"{sid} Ray {ray['label']} missed hub by {dist:.3f} ft"


def test_vertical_items_stack_plumb_across_plans() -> None:
    """Elevator, Stair #1/#4, Switchback Stairs #2, Inner Piers, L2 Cols, and Bearing Walls stack plumb."""
    audit_path = REPO_ROOT / "drawings" / "vertical_stack_audit.json"
    assert audit_path.exists()
    report = json.loads(audit_path.read_text(encoding="utf-8"))
    assert report["check_count"] >= 42
    assert report["failure_count"] == 0
    assert report["failures"] == []
    assert report["max_drift_ft"] <= 0.01

    assert (PROOFS_DIR / "vertical_stack_audit.png").exists()
    assert (REPO_ROOT / "docsrc" / "_static" / "scriptorium" / "proofs" / "vertical_stack_audit.png").exists()

    by_item = {c["item"]: c for c in report["checks"]}
    for item in (
        "elev-w",
        "stair-well-w1",
        "stair-well-e1",
        "inner-well-pier-3",
        "well-bot-w",
        "aud-east-x",
        "west-elev-wall-x",
        "grid4-retaining-y",
        "north-bay-1",
    ):
        assert item in by_item
        assert by_item[item]["max_drift_ft"] <= 0.005


def test_no_legacy_model_leaks_in_trace_core_plans() -> None:
    """Guard against reintroducing legacy unverified skylight/fan/joist assumptions."""
    src_text = (REPO_ROOT / "scripts" / "trace_core_plans.py").read_text(encoding="utf-8")
    for forbidden in (
        "G.CONICAL_SKYLIGHTS",
        "G.FAN_ROOF_EXHAUST_FANS",
        "range(-124",
        "range(-84",
    ):
        assert forbidden not in src_text, f"Legacy assumption leaked back: {forbidden}"


def test_track2_atomic_artifacts_and_world_frames() -> None:
    """Newly atomized Track 2 sheets are traced, valid, and anchored in 3D space."""
    expected: dict[str, tuple[str, ...]] = {
        "38-s7": ("A/S7", "B/S7", "C/S7", "D/S7", "E/S7", "F/S7", "J/S7", "L/S7"),
        "39-s8": ("A/S8", "B/S8", "C/S8", "D/S8", "E/S8", "F/S8"),
        "43-s12": ("J/S12", "K/S12", "L/S12", "M/S12", "N/S12", "P/S12", "Q/S12", "R/S12"),
        "46-s15": ("MEZZ_N1_N2/S15",),
        "36-s5": ("PLAN/S5", "VAULT_CEIL/S5"),
    }
    for sid, detail_ids in expected.items():
        rec = json.loads((SHEETS_DIR / f"{sid}.json").read_text(encoding="utf-8"))
        assert len(rec.get("primitives", [])) > 0
        by_id = {d["detail_id"]: d for d in rec["details"]}
        prim_dids = {p["detail_id"] for p in rec["primitives"]}
        for did in detail_ids:
            assert did in by_id, f"Missing atomic detail {did} in {sid}"
            assert by_id[did]["status"] == "traced"
            assert did in prim_dids, f"No primitives emitted for {did} in {sid}"
            wf = by_id[did].get("world_frame")
            assert isinstance(wf, dict) and len(wf["origin_ft"]) == 3


def test_scriptorium_cad_helpers() -> None:
    """Unit test extracted scriptorium.cad geometry builder and WP calibration fitter."""
    tb = TraceBuilder("unit", "PLAN/UNIT")
    tb.wall_poly("w1", thick_wall_poly((0.0, 0.0), (10.0, 0.0), 1.0), "Unit Wall")
    assert len(tb.items) == 1
    assert tb.items[0]["id"] == "unit-001-w1"
    assert tb.items[0]["closed"] is True
    assert len(tb.items[0]["points_ft"]) == 4

    true_ox, true_oy = 618.2, 418.2
    true_sx, true_sy = 3.367, 3.388
    true_r_deg = 1.25
    rad = math.radians(true_r_deg)
    cr, sr = math.cos(rad), math.sin(rad)
    world_pts = [(-89.0, 13.8), (-14.75, 89.4), (62.4, -61.0), (1.6, 3.4)]
    pairs = [
        ((u, v), (true_ox + true_sx * (u * cr - v * sr), true_oy - true_sy * (u * sr + v * cr)))
        for u, v in world_pts
    ]
    fit = fit_wp_calibration(pairs)
    assert fit["rms_px"] < 1e-2
    assert abs(fit["origin_px"][0] - true_ox) < 0.05
    assert abs(fit["origin_px"][1] - true_oy) < 0.05
    assert abs(fit["px_per_ft_x"] - true_sx) < 1e-3
    assert abs(fit["px_per_ft_y"] - true_sy) < 1e-3
    assert abs(fit["rot_deg"] - true_r_deg) < 0.02


def test_bookcase_centerlines_integrity() -> None:
    """Verify canonical BOOKCASE_CENTERLINES and emitted L-FURN-STACK open centerlines on F1-F3."""
    expected_counts = {
        "level_1": 40,
        "level_2": 50,
        "level_3": 38,
    }
    for level_key, count in expected_counts.items():
        specs = BOOKCASE_CENTERLINES[level_key]
        assert len(specs) == count
        seen_ids: set[str] = set()
        for spec in specs:
            assert spec["id"] not in seen_ids
            seen_ids.add(spec["id"])
            assert spec["faced"] in {"double", "single"}
            x0, y0 = spec["p0_ft"]
            x1, y1 = spec["p1_ft"]
            dist_ft = math.hypot(x1 - x0, y1 - y0)
            target_ft = spec["units"] * BOOKCASE_MODULE_FT
            assert abs(dist_ft - target_ft) <= 0.15, f"{spec['id']}: {dist_ft:.3f} vs {target_ft:.3f}"
            params = bookcase_centerline_params(spec)
            assert params["units"] == spec["units"]
            assert params["double_sided"] == (spec["faced"] == "double")
            assert abs(params["length_ft"] - dist_ft) < 1e-3
            assert abs(params["center_ft"][0] - 0.5 * (x0 + x1)) < 1e-3
            assert abs(params["center_ft"][1] - 0.5 * (y0 + y1)) < 1e-3

    sheet_expectations = (
        ("29-f1", 50),
        ("30-f2", 38),
        ("31-f3", 40),
    )
    for sid, expected_len in sheet_expectations:
        rec = json.loads((SHEETS_DIR / f"{sid}.json").read_text(encoding="utf-8"))
        stacks = [p for p in rec["primitives"] if p.get("ingetrazo_layer") == "L-FURN-STACK"]
        assert len(stacks) == expected_len, f"{sid}: expected {expected_len}, got {len(stacks)}"
        for prim in stacks:
            assert prim["closed"] is False
            assert len(prim["points_ft"]) == 2


def test_control_counter_5wp_geometry() -> None:
    """Verify canonical 5-WP Control Desk keyhole geometry and emission on 27-a26 and 05-a5."""
    cc = get_control_counter_geometry_ft((0.0, 0.0))
    assert set(cc["wps"].keys()) == {"WPX", "WPE", "WPD", "WPB", "WPC"}
    assert len(cc["south_poly"]) >= 8
    assert len(cc["north_poly"]) >= 8
    assert len(cc["rail_arc"]) >= 6
    assert len(cc["west_door_arc"]) >= 4
    assert len(cc["east_door_arc"]) >= 4

    cc_world = get_control_counter_geometry_ft(CONTROL_COUNTER_WORLD_ORIGIN_FT)
    ox, oy = CONTROL_COUNTER_WORLD_ORIGIN_FT
    assert abs(cc_world["wps"]["WPX"][0] - (cc["wps"]["WPX"][0] + ox)) < 1e-6
    assert abs(cc_world["wps"]["WPX"][1] - (cc["wps"]["WPX"][1] + oy)) < 1e-6

    for sid, expected_wp_labels, suffixes in (
        ("27-a26", {"WPX", "WPE", "WPD", "WPB", "WPC"}, ("-counter-south", "-counter-north", "-counter-rail")),
        ("05-a5", {"WP3", "WP3A", "WP4", "WP5", "WP6", "WP8"}, ("-control-desk-south", "-control-desk-north", "-control-desk-rail")),
    ):
        rec = json.loads((SHEETS_DIR / f"{sid}.json").read_text(encoding="utf-8"))
        prims = rec["primitives"]
        labels = {p.get("label") for p in prims if p.get("kind") == "working_point"}
        assert expected_wp_labels <= labels, f"{sid} missing WPs: {expected_wp_labels - labels}"
        ids = {p["id"] for p in prims}
        for suf in suffixes:
            assert any(pid.endswith(suf) for pid in ids), f"{sid} missing {suf}"


def test_augmented_plans_deduplicated() -> None:
    """Augmented sheets (F1-F3, A8-A10) carry discipline-only layers plus WPs and regulating rays."""
    for sid, required_layer in (
        ("29-f1", "L-FURN-STACK"),
        ("30-f2", "L-FURN-STACK"),
        ("31-f3", "L-FURN-STACK"),
        ("08-a8", "L-CLNG-OVHD"),
        ("09-a9", "L-CLNG-OVHD"),
        ("10-a10", "L-CLNG-OVHD"),
    ):
        rec = json.loads((SHEETS_DIR / f"{sid}.json").read_text(encoding="utf-8"))
        prims = rec["primitives"]
        kinds = {p["kind"] for p in prims}
        layers = {p.get("ingetrazo_layer") for p in prims}
        assert "h_column" not in kinds, f"{sid} still contains duplicated h_column"
        assert "structural_wall" not in kinds, f"{sid} still contains duplicated structural_wall"
        assert "stair_flight" not in kinds, f"{sid} still contains duplicated stair_flight"
        assert "working_point" in kinds, f"{sid} missing working_point datums"
        assert "regulating_ray" in kinds, f"{sid} missing regulating_ray datums"
        assert required_layer in layers, f"{sid} missing required layer {required_layer}"


def test_zero_bbox_overhangs_across_all_47_sheets() -> None:
    """No traced detail across all 47 sheets has any primitive extending >6.0 px outside bbox_px."""
    overhangs: list[tuple[str, str, float]] = []
    for sheet_path in sorted(SHEETS_DIR.glob("*.json")):
        rec = json.loads(sheet_path.read_text(encoding="utf-8"))
        sid = rec["sheet_id"]
        prims = rec.get("primitives", [])
        for det in rec.get("details", []):
            did = det["detail_id"]
            dprims = [p for p in prims if p.get("detail_id") == did]
            if not (det.get("origin_px") and det.get("px_per_ft_x") and dprims):
                continue
            ox, oy = det["origin_px"]
            sx, sy = det["px_per_ft_x"], det["px_per_ft_y"]
            rad = math.radians(det.get("rot_deg") or 0.0)
            c_r, s_r = math.cos(rad), math.sin(rad)
            x0, y0, x1, y1 = det["bbox_px"]
            max_out = 0.0
            for prim in dprims:
                for u, v in prim.get("points_ft", []):
                    px = ox + (u * c_r - v * s_r) * sx
                    py = oy - (u * s_r + v * c_r) * sy
                    max_out = max(max_out, x0 - px, px - x1, y0 - py, py - y1)
            if max_out > 6.0:
                overhangs.append((sid, did, round(max_out, 2)))
    assert overhangs == [], f"Details extending >6px outside bbox_px: {overhangs}"


def test_horizontal_plan_calibration_rms() -> None:
    """All 16 horizontal plans achieve multi-landmark affine calibration RMS <= 1.2 px."""
    audit_path = REPO_ROOT / "drawings" / "plan_calibration_audit.json"
    assert audit_path.exists()
    report = json.loads(audit_path.read_text(encoding="utf-8"))
    assert report["sheet_count"] == 16
    assert report["failure_count"] == 0
    assert report["max_rms_px"] <= 1.2
    for row in report["sheets"]:
        assert row["status"] == "ok"
        assert row["actual_rms_px"] <= 1.2


def test_self_evaluation_report_and_quality_gates() -> None:
    """6-pillar self-evaluation report covers all 47 sheets and passes core quality gates."""
    eval_path = REPO_ROOT / "drawings" / "self_evaluation_report.json"
    assert eval_path.exists()
    report = json.loads(eval_path.read_text(encoding="utf-8"))
    summary = report["summary"]
    assert summary["sheet_count"] == 47
    assert summary["core_mean_ink_px"] <= 1.50
    assert summary["core_extreme_hallucinations"] == 0
    assert summary["severe_bbox_collision_count"] == 0
    assert summary["overhang_detail_count"] == 0


def test_steel_section_cad_helpers() -> None:
    """Reusable steel cross-section polygon helpers produce exact vertex counts & bounds."""
    from phiarchitect.mountangel.scriptorium.cad import (
        channel_poly,
        i_beam_poly,
        rot_rect_poly,
        t_beam_poly,
    )

    wf = i_beam_poly(0.0, 0.0, 2.0, 1.0, 0.2, 0.15)
    assert len(wf) == 12
    assert min(p[0] for p in wf) == -0.5 and max(p[0] for p in wf) == 0.5
    assert min(p[1] for p in wf) == 0.0 and max(p[1] for p in wf) == 2.0

    tb = t_beam_poly(1.0, 0.0, 1.0, 0.8, 0.15, 0.1)
    assert len(tb) == 8
    assert min(p[0] for p in tb) == 0.6 and max(p[0] for p in tb) == 1.4

    ch_r = channel_poly(0.0, 0.0, 1.0, 0.5, 0.1, 0.08, open_right=True)
    ch_l = channel_poly(0.0, 0.0, 1.0, 0.5, 0.1, 0.08, open_right=False)
    assert len(ch_r) == 8 and len(ch_l) == 8
    assert max(p[0] for p in ch_r) == 0.5 and min(p[0] for p in ch_l) == -0.5

    rr = rot_rect_poly(0.0, 0.0, 2.0, 1.0, 45.0)
    assert len(rr) == 4
    assert abs(sum(p[0] for p in rr)) < 1e-3 and abs(sum(p[1] for p in rr)) < 1e-3


def test_broken_wall_sections_spread_in_3d_and_break_line_svg() -> None:
    """Break lines render with magenta zig-zags and split wall sections spread to true Z datums."""
    sample = {
        "sheet_id": "test-brk",
        "width_px": 400,
        "height_px": 200,
        "details": [
            {
                "detail_id": "1A/TEST",
                "view_type": "detail_section",
                "bbox_px": [20, 20, 380, 180],
                "scale_label": '1/2" = 1\'-0"',
                "origin_px": [200.0, 100.0],
                "px_per_ft_x": 20.0,
                "px_per_ft_y": 20.0,
            }
        ],
        "primitives": [
            {
                "id": "brk-1",
                "detail_id": "1A/TEST",
                "kind": "break_line",
                "points_ft": [[-4.0, 0.0], [4.0, 0.0]],
                "closed": False,
            },
            {
                "id": "dat-1",
                "detail_id": "1A/TEST",
                "kind": "datum_line",
                "points_ft": [[-4.0, 1.0], [4.0, 1.0]],
                "closed": False,
                "label": "L3 +128'-6\"",
            },
        ],
    }
    svg_xml = render_sheet_segmentation_svg(sample)
    root = ET.fromstring(svg_xml)
    ns = {"s": "http://www.w3.org/2000/svg"}
    brk_el = root.find(".//s:polyline[@id='brk-1']", ns)
    assert brk_el is not None
    assert brk_el.attrib["stroke"] == "#c026d3"
    assert len(brk_el.attrib["points"].split()) == 6
    assert "L3 +128'-6\"" in svg_xml

    r17 = json.loads((SHEETS_DIR / "17-a17.json").read_text(encoding="utf-8"))
    dets17 = {d["detail_id"]: d for d in r17["details"]}
    prims17: dict[str, list[dict[str, object]]] = {}
    for p in r17["primitives"]:
        prims17.setdefault(str(p["detail_id"]), []).append(p)

    for chain in (
        ("1A/A17", "1B/A17", "1C/A17", "1D/A17"),
        ("2A/A17", "2B/A17"),
        ("3A/A17", "3B/A17"),
        ("4A/A17", "4B/A17"),
        ("5A/A17", "5B/A17"),
    ):
        zs = [dets17[did]["world_frame"]["origin_ft"][2] for did in chain]
        assert all(zs[i] > zs[i + 1] for i in range(len(zs) - 1)), f"Non-decreasing Z for {chain}: {zs}"
        for did in chain:
            kinds = {str(p["kind"]) for p in prims17.get(did, [])}
            assert "datum_line" in kinds, f"{did} missing datum_line"
            assert "break_line" in kinds, f"{did} missing break_line"

    assert math.isclose(dets17["1A/A17"]["world_frame"]["origin_ft"][2], 11.3333, abs_tol=0.01)
    assert math.isclose(dets17["1B/A17"]["world_frame"]["origin_ft"][2], 0.0, abs_tol=0.01)
    assert math.isclose(dets17["1D/A17"]["world_frame"]["origin_ft"][2], -28.5, abs_tol=0.01)
    assert math.isclose(dets17["5A/A17"]["world_frame"]["origin_ft"][2], 17.3333, abs_tol=0.01)
    assert math.isclose(dets17["5B/A17"]["world_frame"]["origin_ft"][2], 1.3333, abs_tol=0.01)

    r18 = json.loads((SHEETS_DIR / "18-a18.json").read_text(encoding="utf-8"))
    dets18 = {d["detail_id"]: d for d in r18["details"]}
    for did in ("1/A18", "2/A18", "3/A18"):
        assert math.isclose(dets18[did]["world_frame"]["origin_ft"][2], AaltoGeometry.Z_LOBBY_FT, abs_tol=0.01)
    o5a = dets18["5A/A18"]["world_frame"]["origin_ft"]
    o5b = dets18["5B/A18"]["world_frame"]["origin_ft"]
    assert math.hypot(o5a[0] - o5b[0], o5a[1] - o5b[1]) > 10.0


def test_3d_cross_plane_alignment_and_foc_datums() -> None:
    """3D cross-plane alignment audit passes with 0 failures and >=22 F.O.C. concrete-face axes."""
    audit_path = REPO_ROOT / "drawings" / "alignment_3d_audit.json"
    assert audit_path.exists()
    report = json.loads(audit_path.read_text(encoding="utf-8"))
    assert report["failures"] == 0, f"3D alignment failures: {report['failure_details']}"
    assert report["foc_checked"] >= 22
    assert report["max_foc_err_ft"] <= 0.05
    assert report["max_z_err_ft"] <= 0.75
