#!/usr/bin/env python3
"""Promote sequential Wave-1 frames (`frame_0000..frame_0036`) into permanent canonical
30-fps timeline slot indices (`frame_0000, frame_0030, ..., frame_1080`, 1 slot = 1 solar min)
so every subsequent `--wave-subdivide` pass inserts exact halfway midpoint frames cleanly
with zero renumbering.
"""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path


def main() -> None:
    p = argparse.ArgumentParser(description="Promote Wave-1 sequence frames to canonical 0000..1080 timeline slots.")
    p.add_argument("--src-dir", type=Path, required=True)
    p.add_argument("--dst-dir", type=Path, required=True)
    p.add_argument("--stride", type=int, default=30)
    args = p.parse_args()

    src_manifest = args.src_dir / "sun_study_manifest.json"
    if not src_manifest.is_file():
        raise FileNotFoundError(f"Missing manifest: {src_manifest}")

    records: list[dict] = json.loads(src_manifest.read_text(encoding="utf-8"))
    dst_raw = args.dst_dir / "raw"
    dst_raw.mkdir(parents=True, exist_ok=True)

    promoted: list[dict] = []
    for idx, rec in enumerate(sorted(records, key=lambda r: float(r["hour"]))):
        slot = idx * args.stride
        tag = f"frame_{slot:04d}"
        src_raw = Path(rec["raw_png"])
        out_raw = dst_raw / f"{tag}.png"
        out_fin = args.dst_dir / f"{tag}.png"
        shutil.copy2(src_raw, out_raw)
        shutil.copy2(src_raw, out_fin)

        new_rec = dict(rec)
        new_rec["tag"] = tag
        new_rec["slot"] = slot
        new_rec["label"] = f"Slot {slot}/1080 (Wave 1)"
        new_rec["raw_png"] = str(out_raw)
        new_rec["final_png"] = str(out_fin)
        promoted.append(new_rec)

    out_manifest = args.dst_dir / "sun_study_manifest.json"
    out_manifest.write_text(json.dumps(promoted, indent=2), encoding="utf-8")
    print(f"[Promote] Wrote {len(promoted)} canonical slots (0000..{promoted[-1]['slot']:04d}, stride={args.stride}) -> {args.dst_dir}")


if __name__ == "__main__":
    main()
