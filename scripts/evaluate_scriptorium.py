"""Run the 6-pillar Scriptorium self-evaluation engine and emit a JSON scorecard."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from phiarchitect.mountangel.scriptorium.evaluate import evaluate_all_sheets

REPORT_PATH = REPO_ROOT / "drawings" / "self_evaluation_report.json"


def _print_scorecard(report: dict) -> None:
    s = report["summary"]
    print(
        f"[eval] sheets={s['sheet_count']} details={s['detail_count']} "
        f"(scored={s['scored_detail_count']}, untraced={s['untraced_detail_count']}) "
        f"phys_prims={s['phys_prim_count']}"
    )
    print(
        f"[eval] ALL  mean_ink={s['overall_mean_ink_px']:.2f}px hit@2px={s['overall_hit2_pct']:.1f}% | "
        f"CORE mean_ink={s['core_mean_ink_px']:.2f}px hit@2px={s['core_hit2_pct']:.1f}%"
    )
    print(
        f"[eval] flagged={s['flagged_prim_count']} hallucinations={s['hallucination_count']} "
        f"core_extreme={s['core_extreme_hallucinations']} "
        f"shift_cands={s['shift_candidate_count']} "
        f"collisions={s['bbox_collision_count']} (severe={s['severe_bbox_collision_count']}) "
        f"overhangs={s['overhang_detail_count']}"
    )

    if report["flagged_primitives"]:
        print("\nTop 10 worst primitives:")
        for p in report["flagged_primitives"][:10]:
            print(
                f"  {p['sheet_id']:7s} {p['detail_id']:18s} {p['prim_id']:28s} "
                f"mean={p['mean_ink_dist_px']:5.2f}px hit2={p['hit_2px_pct']:4.1f}% "
                f"[{p['classification']}]"
            )

    if report["triage"]["auto_shift_details"]:
        print("\nTop 10 auto-shift detail candidates:")
        for d in report["triage"]["auto_shift_details"][:10]:
            dx, dy = d["best_shift_px"]
            print(
                f"  {d['sheet_id']:7s} {d['detail_id']:18s} "
                f"{d['mean_ink_px']:5.2f}->{d['shifted_mean_px']:4.2f}px "
                f"shift=({dx:+3d},{dy:+3d}) gain={d['shift_gain_px']:4.2f}px"
            )

    if report["triage"]["bbox_collisions"]:
        print("\nTop 10 sibling bbox collisions:")
        for c in report["triage"]["bbox_collisions"][:10]:
            print(
                f"  {c['sheet_id']:7s} {c['detail_a']:18s} <-> {c['detail_b']:18s} "
                f"{c['overlap_w']}x{c['overlap_h']} ({c['overlap_frac'] * 100:4.1f}%) "
                f"[{c['severity']}]"
            )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sheet", help="Evaluate a single sheet id (does not overwrite full report)")
    parser.add_argument("--out", default=str(REPORT_PATH), help="Output JSON report path")
    args = parser.parse_args()

    report = evaluate_all_sheets(REPO_ROOT, sheet_filter=args.sheet)
    _print_scorecard(report)

    if not args.sheet:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(f"\n[eval] wrote {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
