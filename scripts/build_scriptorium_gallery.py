"""Generate Architectural Scriptorium Sphinx gallery & per-sheet 4x detail pages."""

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

from phiarchitect.mountangel.scriptorium import FABRICA_MATERIAL_STYLES, detail_slug

MANIFEST_PATH = REPO_ROOT / "drawings" / "manifest.json"
AUDIT_REPORT_PATH = REPO_ROOT / "drawings" / "audit_report.json"
ATOMIC_COVERAGE_PATH = REPO_ROOT / "drawings" / "atomic_coverage.json"
SHEETS_DIR = REPO_ROOT / "drawings" / "sheets"
PROOFS_SRC_DIR = REPO_ROOT / "drawings" / "proofs"
DETAILS_SRC_DIR = REPO_ROOT / "drawings" / "details"
PROOFS_STATIC_DIR = REPO_ROOT / "docsrc" / "_static" / "scriptorium" / "proofs"
DETAILS_STATIC_DIR = REPO_ROOT / "docsrc" / "_static" / "scriptorium" / "details"
GALLERY_RST_PATH = REPO_ROOT / "docsrc" / "gallery" / "scriptorium.rst"
SHEET_PAGES_DIR = REPO_ROOT / "docsrc" / "gallery" / "scriptorium"

BATCH_HEADINGS: dict[int, str] = {
    1: "Batch 1: Master Plans & Structural Framing (18 Sheets)",
    2: "Batch 2: Elevations & Longitudinal Sections (4 Sheets)",
    3: "Batch 3: Architectural Details & Schedules (12 Sheets)",
    4: "Batch 4: Structural Details & Site Structures (13 Sheets)",
}


def _copy_proof_images(sheet_ids: list[str]) -> int:
    """Copy all full-sheet proof PNGs into docsrc/_static/scriptorium/proofs/."""
    PROOFS_STATIC_DIR.mkdir(parents=True, exist_ok=True)
    copied = 0
    for sid in sheet_ids:
        src = PROOFS_SRC_DIR / f"{sid}_proof.png"
        dst = PROOFS_STATIC_DIR / f"{sid}_proof.png"
        shutil.copy2(src, dst)
        copied += 1
    return copied


def _copy_detail_assets(sheet_ids: list[str]) -> list[str]:
    """Copy rendered 4x *_proof.png and *_proof.svg files for each sheet that has them."""
    detail_sheets: list[str] = []
    for sid in sheet_ids:
        src_dir = DETAILS_SRC_DIR / sid
        if not src_dir.exists():
            continue
        proof_pngs = sorted(src_dir.glob("*_proof.png"))
        if not proof_pngs:
            continue
        dst_dir = DETAILS_STATIC_DIR / sid
        dst_dir.mkdir(parents=True, exist_ok=True)
        for p in proof_pngs:
            shutil.copy2(p, dst_dir / p.name)
        for p in sorted(src_dir.glob("*_proof.svg")):
            shutil.copy2(p, dst_dir / p.name)
        detail_sheets.append(sid)
    return detail_sheets


def _format_sheet_figure(
    sid: str,
    sheet: dict[str, Any],
    has_detail_page: bool,
    indent: str = "   ",
    centered: bool = False,
) -> list[str]:
    """Render one RST figure block for a full Scriptorium sheet proof."""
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
    if has_detail_page:
        caption += f" · :doc:`Inspect 4× Detail Cards → <scriptorium/{sid}>`"
    lines = [
        f"{indent}.. figure:: /_static/scriptorium/proofs/{sid}_proof.png",
        f"{indent}   :alt: {alt}",
    ]
    if centered:
        lines.append(f"{indent}   :align: center")
    lines.extend(["", f"{indent}   {caption}"])
    return lines


def _format_detail_card(
    sid: str,
    detail: dict[str, Any],
    prims_for_detail: list[dict[str, Any]],
    facts_for_detail: list[dict[str, Any]],
    indent: str = "   ",
    centered: bool = False,
) -> list[str]:
    """Render one zoomed 4x detail proof figure inside a per-sheet RST page."""
    did = str(detail["detail_id"])
    slug = detail_slug(did)
    title = str(detail.get("title", did))
    scale_label = str(detail.get("scale_label", "N.T.S."))
    mats = []
    for p in prims_for_detail:
        m = str(p.get("fabrica_material_id") or "")
        lbl = FABRICA_MATERIAL_STYLES.get(m, {}).get("label")
        if lbl and lbl not in mats:
            mats.append(lbl)
    mat_str = ", ".join(mats) if mats else "Reference / Schedule"

    fact_note = ""
    if facts_for_detail:
        fact_note = f" — *{facts_for_detail[0].get('raw_ink_text', '')}*"

    caption = (
        f"**{did}** (``{scale_label}``) — {title} · "
        f"**{len(prims_for_detail)} vectors** ({mat_str}){fact_note}"
    )
    alt = f"{sid} {did} — {title} ({scale_label})"
    lines = [
        f"{indent}.. figure:: /_static/scriptorium/details/{sid}/{slug}_proof.png",
        f"{indent}   :alt: {alt}",
    ]
    if centered:
        lines.append(f"{indent}   :align: center")
    lines.extend(["", f"{indent}   {caption}"])
    return lines


def _write_sheet_detail_page(sid: str, sheet: dict[str, Any]) -> Path:
    """Write docsrc/gallery/scriptorium/<sid>.rst showing all zoomed 4x detail proofs."""
    SHEET_PAGES_DIR.mkdir(parents=True, exist_ok=True)
    title = str(sheet.get("title_block") or sid.upper())
    details = sheet.get("details", [])
    prims = sheet.get("primitives", [])
    facts = sheet.get("facts", [])

    prims_by_det: dict[str, list[dict[str, Any]]] = {}
    for p in prims:
        prims_by_det.setdefault(str(p.get("detail_id", "")), []).append(p)

    facts_by_det: dict[str, list[dict[str, Any]]] = {}
    for f in facts:
        facts_by_det.setdefault(str(f.get("detail_id", "")), []).append(f)

    traced_count = sum(1 for d in details if d.get("status") in {"traced", "verified"})
    heading = f"Sheet ``{sid}`` — {title}"

    lines: list[str] = [
        ":type: scriptorium_sheet",
        f":kicker: Architectural Scriptorium · Atomic 4× Detail Captures ({sid.upper()})",
        (
            f":excerpt: Zoomed 4× semantic vector overlays, calibrated imperial rulers, "
            f"and atomic WorkFacts across {len(details)} details on sheet {sid}."
        ),
        "",
        "=" * len(heading),
        heading,
        "=" * len(heading),
        "",
        (
            f"Back to :doc:`All 47 Audited Sheets <../scriptorium>` · "
            f"`Open {sid} in Interactive Workbench ↗ <../../scriptorium-viewer.html?sheet={sid}>`__ · "
            f"**Series:** {sheet.get('series')} · "
            f"**Details:** {len(details)} ({traced_count} traced) · "
            f"**Vectors:** {len(prims)} · **WorkFacts:** {len(facts)}"
        ),
        "",
        ".. figure:: /_static/scriptorium/proofs/" + f"{sid}_proof.png",
        f"   :alt: Sheet {sid} — {title} Full Overview Proof",
        "   :align: center",
        "",
        f"   Full-sheet semantic segmentation & vector registration for ``{sid}``.",
        "",
        f"Zoomed 4× Detail Captures ({len(details)} Details)",
        "-" * 42,
        "",
    ]

    idx = 0
    while idx + 1 < len(details):
        d_a = details[idx]
        d_b = details[idx + 1]
        lines.extend([".. container:: ma-pair-grid", ""])
        lines.extend(
            _format_detail_card(
                sid,
                d_a,
                prims_by_det.get(str(d_a["detail_id"]), []),
                facts_by_det.get(str(d_a["detail_id"]), []),
                indent="   ",
            )
        )
        lines.append("")
        lines.extend(
            _format_detail_card(
                sid,
                d_b,
                prims_by_det.get(str(d_b["detail_id"]), []),
                facts_by_det.get(str(d_b["detail_id"]), []),
                indent="   ",
            )
        )
        lines.append("")
        idx += 2

    if idx < len(details):
        d_last = details[idx]
        lines.extend(
            _format_detail_card(
                sid,
                d_last,
                prims_by_det.get(str(d_last["detail_id"]), []),
                facts_by_det.get(str(d_last["detail_id"]), []),
                indent="",
                centered=True,
            )
        )
        lines.append("")

    out_path = SHEET_PAGES_DIR / f"{sid}.rst"
    out_path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    return out_path


def _build_gallery_rst(
    manifest: dict[str, Any],
    report: dict[str, Any],
    coverage: dict[str, Any] | None,
    sheets_by_id: dict[str, dict[str, Any]],
    detail_sheets: list[str],
) -> str:
    """Compile docsrc/gallery/scriptorium.rst from manifest, sheets, audit, and 4x detail pages."""
    ag = report["aalto_geometry_audit"]
    detail_set = set(detail_sheets)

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
        (
            "**Interactive Apps:** "
            "`Launch Folio-Style Scriptorium Workbench ↗ <../scriptorium-viewer.html>`__ · "
            "`Inspect 3D-Placed Details in WebGL2 Model ↗ <../library-3d.html?details=all>`__"
        ),
        "",
    ]

    if detail_sheets:
        lines.extend([".. toctree::", "   :hidden:", "   :maxdepth: 1", ""])
        for sid in detail_sheets:
            lines.append(f"   scriptorium/{sid}")
        lines.append("")

    lines.extend(
        [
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
        ]
    )

    if coverage:
        grouped_list = ", ".join(f"``{s}``" for s in coverage.get("grouped_strip_sheets", []))
        lines.extend(
            [
                "Atomic Detail & 4× Vector Coverage",
                "----------------------------------",
                "",
                (
                    f"- **Atomic Sheets:** {coverage['atomic_sheet_count']} / {coverage['total_sheets']} "
                    f"({coverage['detail_cards_rendered']} zoomed 4× detail proofs rendered)"
                ),
                (
                    "- **Completed 4× Atomic Detail Pages:** "
                    + ", ".join(f":doc:`{sid} <scriptorium/{sid}>`" for sid in detail_sheets)
                ),
                (
                    f"- **Stage 2 Grouped-Strip Queue ({coverage['grouped_strip_sheet_count']} sheets):** "
                    f"{grouped_list}"
                ),
                "",
            ]
        )

    lines.extend(
        [
            "Model Reconciliation Queue",
            "--------------------------",
            "",
            "Primary drawing-vs-model refinements logged from the 47-sheet Scriptorium audit:",
            "",
        ]
    )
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
            lines.extend(
                _format_sheet_figure(
                    sid_a, sheets_by_id[sid_a], sid_a in detail_set, indent="   "
                )
            )
            lines.append("")
            lines.extend(
                _format_sheet_figure(
                    sid_b, sheets_by_id[sid_b], sid_b in detail_set, indent="   "
                )
            )
            lines.append("")
            idx += 2

        if idx < len(batch_entries):
            sid_last = batch_entries[idx]["sheet_id"]
            lines.extend(
                _format_sheet_figure(
                    sid_last,
                    sheets_by_id[sid_last],
                    sid_last in detail_set,
                    indent="",
                    centered=True,
                )
            )
            lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def main() -> int:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    report = json.loads(AUDIT_REPORT_PATH.read_text(encoding="utf-8"))
    coverage = (
        json.loads(ATOMIC_COVERAGE_PATH.read_text(encoding="utf-8"))
        if ATOMIC_COVERAGE_PATH.exists()
        else None
    )
    sheet_ids = [s["sheet_id"] for s in manifest["sheets"]]
    sheets_by_id = {
        sid: json.loads((SHEETS_DIR / f"{sid}.json").read_text(encoding="utf-8"))
        for sid in sheet_ids
    }

    copied = _copy_proof_images(sheet_ids)
    detail_sheets = _copy_detail_assets(sheet_ids)
    for sid in detail_sheets:
        _write_sheet_detail_page(sid, sheets_by_id[sid])

    GALLERY_RST_PATH.write_text(
        _build_gallery_rst(manifest, report, coverage, sheets_by_id, detail_sheets),
        encoding="utf-8",
    )
    print(f"[gallery] copied {copied} proofs -> {PROOFS_STATIC_DIR}")
    print(f"[gallery] wrote {len(detail_sheets)} atomic detail pages -> {SHEET_PAGES_DIR}")
    print(f"[gallery] wrote {GALLERY_RST_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
