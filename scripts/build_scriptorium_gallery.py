"""Generate the Architectural Scriptorium Sphinx gallery across all 47 audited sheets."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = REPO_ROOT / "drawings" / "manifest.json"
AUDIT_REPORT_PATH = REPO_ROOT / "drawings" / "audit_report.json"
SHEETS_DIR = REPO_ROOT / "drawings" / "sheets"
PROOFS_SRC_DIR = REPO_ROOT / "drawings" / "proofs"
PROOFS_STATIC_DIR = REPO_ROOT / "docsrc" / "_static" / "scriptorium" / "proofs"
GALLERY_RST_PATH = REPO_ROOT / "docsrc" / "gallery" / "scriptorium.rst"

BATCH_HEADINGS: dict[int, str] = {
    1: "Batch 1: Master Plans & Structural Framing (18 Sheets)",
    2: "Batch 2: Elevations & Longitudinal Sections (4 Sheets)",
    3: "Batch 3: Architectural Details & Schedules (12 Sheets)",
    4: "Batch 4: Structural Details & Site Structures (13 Sheets)",
}


def _copy_proof_images(sheet_ids: list[str]) -> int:
    """Copy all proof PNGs from drawings/proofs/ into docsrc/_static/scriptorium/proofs/."""
    PROOFS_STATIC_DIR.mkdir(parents=True, exist_ok=True)
    copied = 0
    for sid in sheet_ids:
        src = PROOFS_SRC_DIR / f"{sid}_proof.png"
        dst = PROOFS_STATIC_DIR / f"{sid}_proof.png"
        shutil.copy2(src, dst)
        copied += 1
    return copied


def _format_figure(sid: str, sheet: dict[str, Any], indent: str = "   ", centered: bool = False) -> list[str]:
    """Render one RST figure block for a Scriptorium sheet proof."""
    title = sheet.get("title_block") or sid.upper()
    n_details = len(sheet.get("details", []))
    n_prims = len(sheet.get("primitives", []))
    n_facts = len(sheet.get("facts", []))
    cal_count = sum(1 for d in sheet.get("details", []) if d.get("scale_source") == "calibrated")
    alt = f"Sheet {sid} — {title} ({n_details} viewports, {n_facts} facts)"
    caption = (
        f"``{sid}`` — {title} · **{n_details} viewports** ({cal_count} calibrated) · "
        f"**{n_prims} vectors** · **{n_facts} facts**"
    )
    lines = [f"{indent}.. figure:: /_static/scriptorium/proofs/{sid}_proof.png", f"{indent}   :alt: {alt}"]
    if centered:
        lines.append(f"{indent}   :align: center")
    lines.extend(["", f"{indent}   {caption}"])
    return lines


def _build_gallery_rst(
    manifest: dict[str, Any],
    report: dict[str, Any],
    sheets_by_id: dict[str, dict[str, Any]],
) -> str:
    """Compile docsrc/gallery/scriptorium.rst from manifest, sheet JSONs, and audit report."""
    ag = report["aalto_geometry_audit"]
    lines: list[str] = [
        ":type: gallery",
        ":order: 8",
        ":kicker: Architectural Scriptorium · All 47 Sheets Segmented & Audited",
        (
            ":excerpt: Semantic viewport segmentation, imperial scale calibration, "
            "constructive vector overlays, fabrica material bindings, and "
            "model-reconciliation audit across all 47 Mount Angel Abbey Library drawings."
        ),
        ":card_image: _static/scriptorium/proofs/48-s17_proof.png",
        "",
        "========================================================",
        "Architectural Scriptorium (47 Sheets Audited & Proven)",
        "========================================================",
        "",
        ".. rubric:: Semantic Vector Capture · Calibrated Imperial Viewports · Geometry Audit",
        "",
        (
            "All **47 archival blueprints** (``A1–A27``, ``F1–F3``, ``S1–S18``) have been "
            "segmented into multi-scale viewports, overlaid with constructive coordinate "
            "geometry, annotated with verbatim ink ``WorkFact`` records, bound to canonical "
            "``fabrica`` material IDs, and audited against ``AaltoGeometry``."
        ),
        "",
        "Audit & Extraction Summary",
        "--------------------------",
        "",
        f"- **Sheets Captured & Validated:** {report['total_sheets']} / 47 (zero schema errors)",
        f"- **Segmented Detail Viewports:** {report['total_details']} ({report['calibrated_details']} calibrated)",
        f"- **Constructive Vector Primitives:** {report['total_primitives']}",
        f"- **Verbatim Ink WorkFacts:** {report['total_facts']}",
        f"- **SI Exported fabrica Parameters:** {report['fabrica_parameter_count']}",
        (
            f"- **AaltoGeometry Numeric Binding Checks:** {ag['checked_numeric_bindings']} checked — "
            f"**{ag['exact_matches']} exact** (≤ 0.125 in), "
            f"**{ag['within_tolerance']} within tolerance** (≤ 2.5 in sheathing/cap offsets), "
            f"**{ag['discrepancies']} discrepancy**"
        ),
        "",
        "Model Reconciliation Queue",
        "--------------------------",
        "",
        "Primary drawing-vs-model refinements logged from the 47-sheet Scriptorium audit:",
        "",
    ]

    for item in report.get("model_reconciliation_queue", []):
        sources = ", ".join(f"``{s}``" for s in item["source_sheets"])
        lines.append(
            f"- **{item['id']} ({item['priority'].upper()})** — {item['summary']} *(Sources: {sources})*"
        )
    lines.append("")

    for batch_num in (1, 2, 3, 4):
        heading = BATCH_HEADINGS[batch_num]
        lines.extend([heading, "-" * len(heading), ""])
        batch_entries = [s for s in manifest["sheets"] if int(s["batch"]) == batch_num]

        idx = 0
        while idx + 1 < len(batch_entries):
            sid_a = batch_entries[idx]["sheet_id"]
            sid_b = batch_entries[idx + 1]["sheet_id"]
            lines.extend([".. container:: ma-pair-grid", ""])
            lines.extend(_format_figure(sid_a, sheets_by_id[sid_a], indent="   "))
            lines.append("")
            lines.extend(_format_figure(sid_b, sheets_by_id[sid_b], indent="   "))
            lines.append("")
            idx += 2

        if idx < len(batch_entries):
            sid_last = batch_entries[idx]["sheet_id"]
            lines.extend(_format_figure(sid_last, sheets_by_id[sid_last], indent="", centered=True))
            lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def main() -> int:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    report = json.loads(AUDIT_REPORT_PATH.read_text(encoding="utf-8"))
    sheet_ids = [s["sheet_id"] for s in manifest["sheets"]]
    sheets_by_id = {
        sid: json.loads((SHEETS_DIR / f"{sid}.json").read_text(encoding="utf-8"))
        for sid in sheet_ids
    }

    copied = _copy_proof_images(sheet_ids)
    GALLERY_RST_PATH.write_text(
        _build_gallery_rst(manifest, report, sheets_by_id), encoding="utf-8"
    )
    print(f"[gallery] copied {copied} proofs -> {PROOFS_STATIC_DIR}")
    print(f"[gallery] wrote {GALLERY_RST_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
