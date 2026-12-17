"""Audit all 47 Architectural Scriptorium sheet captures against AaltoGeometry & fabrica."""

from __future__ import annotations

import json
import math
import sys
from collections import Counter
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from phiarchitect.mountangel.scriptorium import (
    FABRICA_CORE_MATERIAL_IDS,
    export_fabrica_parameters,
    validate_sheet_record,
)
from phiarchitect.mountangel.vectors import AaltoGeometry

SHEETS_DIR = REPO_ROOT / "drawings" / "sheets"
MANIFEST_PATH = REPO_ROOT / "drawings" / "manifest.json"
FABRICA_PARAMS_PATH = REPO_ROOT / "drawings" / "fabrica_parameters.json"
AUDIT_REPORT_PATH = REPO_ROOT / "drawings" / "audit_report.json"

ARCH_DATUM_EL_FT = 128.5
PAIR_COL_OFFSET_FT = 5.0 + 4.0 / 12.0


def _resolve_numeric_binding(
    binding: str,
    nominal_value: float,
    unit: str | None,
) -> tuple[str, float, float] | None:
    """Resolve an ``AaltoGeometry.*`` model binding to ``(name, model_ft, compare_ft)``.

    Returns ``None`` if the binding refers to a module or unresolvable symbol.
    """
    if not binding.startswith("AaltoGeometry."):
        return None
    symbol = binding.split(".", 1)[1]

    derived: dict[str, float] = {
        "WP6": abs(AaltoGeometry.WP6[1]),
        "WP7": math.hypot(
            AaltoGeometry.WP7[0] - AaltoGeometry.WP6[0],
            AaltoGeometry.WP7[1] - AaltoGeometry.WP6[1],
        ),
        "WP8": abs(AaltoGeometry.WP8[0] - AaltoGeometry.WP6[0]),
        "WP10": (
            AaltoGeometry.WP10[0] + abs(AaltoGeometry.X_WEST_WING)
            if nominal_value > 150.0
            else AaltoGeometry.WP10[1]
        ),
        "X_AUD_E_MINUS_X_WEST_WING": AaltoGeometry.X_AUD_E - AaltoGeometry.X_WEST_WING,
        "GRID_Y_1_ABS": (
            abs(AaltoGeometry.GRID_Y["1"]) + AaltoGeometry.WP6[1]
            if nominal_value > 120.0
            else abs(AaltoGeometry.GRID_Y["1"])
        ),
        "SCOOP_OPENING_WIDTH_FT": (
            AaltoGeometry.R_SCOOP_OUTER - AaltoGeometry.R_SCOOP_INNER
        ),
        "WP3A_OFFSET_FT": math.hypot(
            AaltoGeometry.WP3A[0] - AaltoGeometry.WP3[0],
            AaltoGeometry.WP3A[1] - AaltoGeometry.WP3[1],
        ),
        "PAIR_COL_OFFSET_FT": PAIR_COL_OFFSET_FT,
    }

    if symbol in derived:
        model_val = float(derived[symbol])
    elif hasattr(AaltoGeometry, symbol):
        raw = getattr(AaltoGeometry, symbol)
        if not isinstance(raw, (int, float)):
            return None
        model_val = float(raw)
    else:
        return None

    compare_val = float(nominal_value)
    if unit == "in":
        compare_val = compare_val / 12.0

    # Normalize archival EL. +xxx'-x" floor elevations onto Z = 0 at EL. +128'-6".
    if symbol.startswith("Z_") and 80.0 < compare_val < 200.0:
        compare_val = compare_val - ARCH_DATUM_EL_FT

    # Normalize skylight ridge rise above EL. +139'-10" ceiling soffit.
    if symbol == "Z_SCOOP_RIDGE_INT_FT" and 5.0 < compare_val < 12.0:
        compare_val = compare_val + AaltoGeometry.Z_FAN_CEIL_FT

    # Lower-level depth facts stored as positive drops below Level 3 datum.
    if symbol.startswith("Z_") and model_val < 0.0 and compare_val > 0.0:
        model_val = abs(model_val)

    # WP #2 / #10 coordinate pairs or spans stored against unsigned magnitude.
    if symbol.startswith("X_") and model_val < 0.0 and compare_val > 0.0:
        model_val = abs(model_val)

    return (symbol, model_val, compare_val)


def _model_reconciliation_queue() -> list[dict[str, Any]]:
    """Return the prioritized, evidence-backed 3D model reconciliation backlog."""
    return [
        {
            "id": "REC-01",
            "priority": "high",
            "target_module": "src/phiarchitect/mountangel/components/envelope_and_south_wing.py",
            "source_sheets": ["49-s18:A1_B1_CANOPY/S18", "28-a27:CANOPY_RCP/A27"],
            "summary": (
                "Replace the 3-column canopy approximation with the exact 17'-0\" E-W x 16'-6\" N-S "
                "2x2 grid of 5\"Ø extra-strong steel pipe columns framed by twin 8C18.75 girders, "
                "8C8.5 joists @ 2'-9\" O.C., and 10C15.3 perimeter fascia channels."
            ),
        },
        {
            "id": "REC-02",
            "priority": "high",
            "target_module": "src/phiarchitect/mountangel/components/roof_and_skylights.py",
            "source_sheets": [
                "10-a10:PLAN/A10",
                "10-a10:19/A10",
                "18-a18:4/A18",
                "48-s17:D/S17",
                "48-s17:G/S17",
            ],
            "summary": (
                "Reconcile curved daylight scoop truss chord spring/peak (+8'-4\" steel rise), "
                "+10\" upward north eave step-up on 8WF17 rafters to 21WF96 edge beam, radial "
                "3-1/2\" fir ceiling expansion battens @ WP3, and 2'-0\"x4'-0\" acoustic tile joints."
            ),
        },
        {
            "id": "REC-03",
            "priority": "high",
            "target_module": "src/phiarchitect/mountangel/components/structural_columns.py",
            "source_sheets": ["45-s14:F/S14", "45-s14:HC_B_D/S14", "47-s16:D_S16/S16"],
            "summary": (
                "Incorporate vertical web & flange step-ins on Exterior H-Columns B/C/D across L1->L3->Roof, "
                "the grouted 24WF68 bearing pockets (C/S16), and the 16WF36 steel transfer saddles "
                "spanning 5'-4\" C/C twin 18\"Ø interior columns (D/S16)."
            ),
        },
        {
            "id": "REC-04",
            "priority": "medium",
            "target_module": "src/phiarchitect/mountangel/components/auditorium_and_core.py",
            "source_sheets": ["27-a26:PLAN/A26", "27-a26:SECT_CC/A26", "10-a10:RCP_AUD/A10"],
            "summary": (
                "Model the Auditorium 24x angled laminated birch wall baffles (7'-11 1/4\" high), "
                "suspended curved birch acoustic ceiling baffle ribs, and rear projection booth glazing."
            ),
        },
        {
            "id": "REC-05",
            "priority": "medium",
            "target_module": "src/phiarchitect/mountangel/components/furnishings.py",
            "source_sheets": ["29-f1:PLAN/F1", "30-f2:PLAN/F2", "31-f3:PLAN/F3"],
            "summary": (
                "Align L1/L2 radial bookstack ranges to exact 4'-6\" O.C. spacing (4'-0\" aisles, "
                "7'-6\" tall birch stacks), peripheral study carrel desks, and Periodical Lounge seating."
            ),
        },
    ]


def build_audit() -> tuple[dict[str, Any], dict[str, Any]]:
    """Validate all 47 sheets, export SI fabrica parameters, and compile the audit report."""
    sheet_paths = sorted(SHEETS_DIR.glob("*.json"))
    records: list[dict[str, Any]] = [
        json.loads(path.read_text(encoding="utf-8")) for path in sheet_paths
    ]

    validation_errors: dict[str, list[str]] = {}
    batch_counts: Counter[int] = Counter()
    series_counts: Counter[str] = Counter()
    detail_status_counts: Counter[str] = Counter()
    fact_category_counts: Counter[str] = Counter()
    fact_verification_counts: Counter[str] = Counter()
    fabrica_material_counts: Counter[str] = Counter()
    invalid_fabrica_materials: list[dict[str, str]] = []

    numeric_comparisons: list[dict[str, Any]] = []
    datum_and_thickness_notes: list[dict[str, Any]] = []
    module_bindings: Counter[str] = Counter()
    exact_matches = 0
    within_tolerance = 0
    discrepancies = 0
    calibrated_details = 0
    total_details = 0
    total_primitives = 0
    total_facts = 0

    for record in records:
        sid = record["sheet_id"]
        errs = validate_sheet_record(record, repo_root=REPO_ROOT)
        if errs:
            validation_errors[sid] = errs

        batch_counts[int(record["batch"])] += 1
        series_counts[str(record["series"])] += 1

        details = record.get("details", [])
        primitives = record.get("primitives", [])
        facts = record.get("facts", [])
        total_details += len(details)
        total_primitives += len(primitives)
        total_facts += len(facts)

        for detail in details:
            detail_status_counts[str(detail["status"])] += 1
            if detail.get("scale_source") == "calibrated":
                calibrated_details += 1

        for fact in facts:
            fact_category_counts[str(fact["category"])] += 1
            fact_verification_counts[str(fact["verification"])] += 1

            mat_id = fact.get("fabrica_material_id")
            if mat_id is not None:
                fabrica_material_counts[str(mat_id)] += 1
                if mat_id not in FABRICA_CORE_MATERIAL_IDS:
                    invalid_fabrica_materials.append(
                        {"sheet_id": sid, "fact_id": fact["fact_id"], "material_id": str(mat_id)}
                    )

            binding = fact.get("model_binding")
            nominal = fact.get("nominal_value")
            if isinstance(binding, str) and binding:
                if binding.startswith("AaltoGeometry.") and isinstance(nominal, (int, float)):
                    symbol_raw = binding.split(".", 1)[1]
                    subj_l = str(fact["subject"]).lower()
                    if (
                        float(nominal) > 300.0
                        or (symbol_raw.startswith("Z_") and "thickness" in subj_l)
                    ):
                        datum_and_thickness_notes.append(
                            {
                                "sheet_id": sid,
                                "fact_id": fact["fact_id"],
                                "binding": binding,
                                "nominal_raw": nominal,
                                "unit": fact.get("unit"),
                                "subject": fact["subject"],
                            }
                        )
                        continue
                    resolved = _resolve_numeric_binding(binding, float(nominal), fact.get("unit"))
                    if resolved is None:
                        module_bindings[binding] += 1
                        continue
                    symbol, model_ft, compare_ft = resolved
                    delta_ft = round(compare_ft - model_ft, 4)
                    delta_in = round(abs(delta_ft) * 12.0, 3)
                    if delta_in <= 0.125:
                        status = "exact_match"
                        exact_matches += 1
                    elif delta_in <= 2.5:
                        status = "within_tolerance"
                        within_tolerance += 1
                    else:
                        status = "discrepancy"
                        discrepancies += 1
                    numeric_comparisons.append(
                        {
                            "sheet_id": sid,
                            "fact_id": fact["fact_id"],
                            "binding": f"AaltoGeometry.{symbol}",
                            "nominal_raw": nominal,
                            "unit": fact.get("unit"),
                            "compare_ft": round(compare_ft, 4),
                            "model_ft": round(model_ft, 4),
                            "delta_ft": delta_ft,
                            "delta_in": delta_in,
                            "status": status,
                            "subject": fact["subject"],
                        }
                    )
                else:
                    module_bindings[binding] += 1

    fabrica_params = export_fabrica_parameters(records)
    fabrica_payload: dict[str, Any] = {
        "schema_version": "1.0",
        "source_manifest": "drawings/manifest.json",
        "sheet_count": len(records),
        "parameter_count": len(fabrica_params),
        "parameters": fabrica_params,
    }

    report: dict[str, Any] = {
        "schema_version": "1.0",
        "total_sheets": len(records),
        "total_details": total_details,
        "calibrated_details": calibrated_details,
        "total_primitives": total_primitives,
        "total_facts": total_facts,
        "validation_errors": [
            {"sheet_id": sid, "errors": errs}
            for sid, errs in sorted(validation_errors.items())
        ],
        "invalid_fabrica_materials": invalid_fabrica_materials,
        "counts_by_batch": {f"batch_{k}": batch_counts[k] for k in sorted(batch_counts)},
        "counts_by_series": dict(sorted(series_counts.items())),
        "counts_by_detail_status": dict(sorted(detail_status_counts.items())),
        "counts_by_fact_category": dict(sorted(fact_category_counts.items())),
        "counts_by_fact_verification": dict(sorted(fact_verification_counts.items())),
        "fabrica_material_distribution": dict(
            sorted(fabrica_material_counts.items(), key=lambda kv: (-kv[1], kv[0]))
        ),
        "fabrica_parameter_count": len(fabrica_params),
        "aalto_geometry_audit": {
            "checked_numeric_bindings": len(numeric_comparisons),
            "exact_matches": exact_matches,
            "within_tolerance": within_tolerance,
            "discrepancies": discrepancies,
            "comparisons": numeric_comparisons,
            "datum_and_thickness_annotations": datum_and_thickness_notes,
            "module_bindings": dict(
                sorted(module_bindings.items(), key=lambda kv: (-kv[1], kv[0]))
            ),
        },
        "model_reconciliation_queue": _model_reconciliation_queue(),
    }
    return report, fabrica_payload


def main() -> int:
    report, fabrica_payload = build_audit()
    FABRICA_PARAMS_PATH.write_text(
        json.dumps(fabrica_payload, indent=2) + "\n", encoding="utf-8"
    )
    AUDIT_REPORT_PATH.write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )

    ag = report["aalto_geometry_audit"]
    print(
        f"[audit] sheets={report['total_sheets']} details={report['total_details']} "
        f"(calibrated={report['calibrated_details']}) primitives={report['total_primitives']} "
        f"facts={report['total_facts']} fabrica_params={report['fabrica_parameter_count']}"
    )
    print(
        f"[audit] AaltoGeometry numeric checks={ag['checked_numeric_bindings']}: "
        f"exact={ag['exact_matches']}, within_tol={ag['within_tolerance']}, "
        f"discrepancies={ag['discrepancies']}"
    )
    if report["validation_errors"] or report["invalid_fabrica_materials"]:
        print(f"[audit] ERRORS: {report['validation_errors']}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
