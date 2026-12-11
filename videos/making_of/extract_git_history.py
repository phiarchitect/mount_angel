#!/usr/bin/env python3
"""Extract unique chronological photo-match & studio plates directly from git tags.

Deduplicates identical blobs by git object SHA-1 so every extracted plate represents a
genuine architectural, furniture, site, or rendering milestone (`v0.3.0` -> `v1.0.0`).
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
OUT_DIR = Path(__file__).resolve().parent / "frames" / "git_history"

TAGS: tuple[tuple[str, str], ...] = (
    ("v0.3.0", "First Campus Context & WebGL2 Photo-Compare"),
    ("v0.4.6", "Regulating Rays, H-Columns & Furniture Pass"),
    ("v0.5.0", "Panoramic Cascade Sky & Camera Recalibration"),
    ("v0.6.1", "Scoop Header Beams & 3-Legged Artek Stool 60"),
    ("v0.7.0", "Locked Radial Hubs & 3-Shelf Mezzanine"),
    ("v0.8.0", "Surveyed Campus, Concrete Isolation & Trees"),
    ("v0.10.0", "Field Survey Photo-Map, Modular Stacks & Wavy Wall"),
    ("v0.11.0", "Hybrid C+B+D Trees & First Cycles Photo-Match"),
    ("v1.0.0", "52.4 deg Skylight, Bell Tower & Flagship Cycles"),
)

SHOTS: tuple[str, ...] = (
    "photo_match_01.png",
    "photo_match_02.png",
    "photo_match_03.png",
    "photo_match_05.png",
    "photo_match_06.png",
    "photo_match_08.png",
    "studio_01_hillside_hero.png",
    "studio_02_south_entry_canopy.png",
    "studio_04_mezzanine_counter_pov.png",
    "studio_05_sunken_well_scoop.png",
)


def _git_blob_info(tag: str, filename: str) -> tuple[str, str] | None:
    for prefix in ("docsrc/_static/renders/", "docs/renders/", "docs/_static/renders/"):
        path = prefix + filename
        res = subprocess.run(
            ["git", "-C", str(REPO_ROOT), "ls-tree", tag, path],
            capture_output=True,
            text=True,
            check=False,
        )
        line = res.stdout.strip()
        if line:
            parts = line.split()
            if len(parts) >= 3:
                return parts[2], path
    return None


def _tag_date(tag: str) -> str:
    res = subprocess.run(
        ["git", "-C", str(REPO_ROOT), "log", "-1", "--format=%cs", tag],
        capture_output=True,
        text=True,
        check=True,
    )
    return res.stdout.strip()


def extract_all() -> dict[str, list[dict[str, str]]]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    manifest: dict[str, list[dict[str, str]]] = {}

    for shot in SHOTS:
        seen_shas: set[str] = set()
        entries: list[dict[str, str]] = []
        stem = Path(shot).stem
        for tag, label in TAGS:
            info = _git_blob_info(tag, shot)
            if info is None:
                continue
            sha, git_path = info
            if sha in seen_shas:
                continue
            seen_shas.add(sha)
            out_file = OUT_DIR / f"{stem}_{tag}.png"
            raw = subprocess.check_output(["git", "-C", str(REPO_ROOT), "show", f"{tag}:{git_path}"])
            out_file.write_bytes(raw)
            entries.append(
                {
                    "tag": tag,
                    "date": _tag_date(tag),
                    "label": label,
                    "sha": sha[:10],
                    "file": str(out_file.relative_to(Path(__file__).resolve().parent)),
                    "bytes": str(len(raw)),
                }
            )
        manifest[stem] = entries
        print(f"[git-extract] {stem:32s} -> {len(entries)} distinct milestones: {[e['tag'] for e in entries]}")

    man_path = OUT_DIR / "git_history_manifest.json"
    man_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"[done] Wrote {man_path}")
    return manifest


if __name__ == "__main__":
    extract_all()
