"""Audit atomic vs grouped-strip detail coverage across all 47 Scriptorium sheets."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
SHEETS_DIR = REPO_ROOT / "drawings" / "sheets"
DETAILS_DIR = REPO_ROOT / "drawings" / "details"
COVERAGE_PATH = REPO_ROOT / "drawings" / "atomic_coverage.json"

_GROUPED_TOKENS = (
    "_TO_",
    "_A_F",
    "_J_M",
    "_N1_N2",
    "_A_D",
    "_E_H",
    "_G_M",
    "_N_R",
    "CARRELS_",
    "DETS_",
    "ROWS",
    "MISC",
    "WAIST_SECTS",
    "STAIR_SECT",
    "RET_WALL_SECT",
    "STAIR_DETS",
    "1_2_3",
    "8_9_10",
    "18_19_20",
    "A_B_C",
    "B_B1_C",
    "A1_B1",
    "A2_B2",
    "CANOPY_SECTS",
    "SITE_RET_B",
)


def _is_grouped_detail(detail: dict[str, Any]) -> bool:
    """Return True if a DetailViewport aggregates multiple callouts into one strip."""
    did = str(detail.get("detail_id", "")).upper()
    callout = str(detail.get("callout_number", "")).upper()
    if any(tok in did for tok in _GROUPED_TOKENS):
        return True
    return "-" in callout and "SCHED" not in did


def build_atomic_coverage() -> dict[str, Any]:
    """Classify all 47 sheets by atomic segmentation vs grouped-strip queue."""
    sheets_summary: list[dict[str, Any]] = []
    atomic_sheets: list[str] = []
    grouped_sheets: list[str] = []
    detail_cards_total = 0

    for sp in sorted(SHEETS_DIR.glob("*.json")):
        rec = json.loads(sp.read_text(encoding="utf-8"))
        sid = str(rec["sheet_id"])
        details = rec.get("details", [])
        prims = rec.get("primitives", [])
        facts = rec.get("facts", [])

        grouped_ids = [str(d["detail_id"]) for d in details if _is_grouped_detail(d)]
        traced_details = sum(1 for d in details if d.get("status") in {"traced", "verified"})
        cards_dir = DETAILS_DIR / sid
        card_count = len(list(cards_dir.glob("*_proof.png"))) if cards_dir.exists() else 0
        detail_cards_total += card_count

        classification = "grouped_strips" if grouped_ids else "atomic"
        if classification == "atomic":
            atomic_sheets.append(sid)
        else:
            grouped_sheets.append(sid)

        sheets_summary.append(
            {
                "sheet_id": sid,
                "series": rec.get("series"),
                "batch": rec.get("batch"),
                "title_block": rec.get("title_block"),
                "classification": classification,
                "detail_count": len(details),
                "traced_details": traced_details,
                "vector_primitives": len(prims),
                "fact_count": len(facts),
                "detail_cards_rendered": card_count,
                "grouped_detail_ids": grouped_ids,
            }
        )

    return {
        "schema_version": "1.0",
        "total_sheets": len(sheets_summary),
        "atomic_sheet_count": len(atomic_sheets),
        "grouped_strip_sheet_count": len(grouped_sheets),
        "detail_cards_rendered": detail_cards_total,
        "atomic_sheets": atomic_sheets,
        "grouped_strip_sheets": grouped_sheets,
        "sheets": sheets_summary,
    }


def main() -> int:
    payload = build_atomic_coverage()
    COVERAGE_PATH.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(
        f"[atomic] total={payload['total_sheets']} atomic={payload['atomic_sheet_count']} "
        f"grouped_strips={payload['grouped_strip_sheet_count']} cards={payload['detail_cards_rendered']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
