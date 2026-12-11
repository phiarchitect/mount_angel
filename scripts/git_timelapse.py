#!/usr/bin/env python3
"""Reusable Git Snapshot Archaeology & Locked-Camera Time-Lapse Extractor.

Mines EVERY commit tree across all refs in any git repository via `git ls-tree -r`,
deduplicates image blobs by SHA-1, computes adjacent-frame structural similarity to
detect camera-recalibration breaks vs pixel-locked evolutions, and exports:
  1. Full-resolution PNG/JPG plates for QHD video assembly
  2. Lightweight WebP plates + `evolution_manifest.json` for interactive web scrubbers
  3. Synchronized multi-camera commit timeline matrices (e.g. 4-Up Matrix across shared commits)

Designed with zero Mount-Angel hardcoding in its core miner so it can graduate directly
into `photon-platform/studio` (`studio git-timelapse`).
"""

from __future__ import annotations

import argparse
import io
import json
import subprocess
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

IMG_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".svg"}


def git_out(repo: Path, *args: str) -> str:
    return subprocess.check_output(["git", "-C", str(repo), *args], text=True, errors="replace")


def git_blob(repo: Path, blob_sha: str) -> bytes:
    return subprocess.check_output(["git", "-C", str(repo), "cat-file", "blob", blob_sha])


def edge_correlation(im_a: Image.Image, im_b: Image.Image) -> float:
    """Fast normalized gradient correlation [0..1] to distinguish pixel-locked edits from camera reframes."""
    size = (160, 90)
    a = np.asarray(im_a.convert("L").resize(size, Image.Resampling.BILINEAR), dtype=np.float32)
    b = np.asarray(im_b.convert("L").resize(size, Image.Resampling.BILINEAR), dtype=np.float32)
    # Crop bottom-right corner where small HUD title boxes sit so HUD text doesn't skew geometry correlation
    a = a[:76, :]
    b = b[:76, :]
    # Sobel-lite gradient magnitude captures structural alignment independent of lighting/sky changes
    ga = np.hypot(np.diff(a, axis=1)[:-1, :], np.diff(a, axis=0)[:, :-1])
    gb = np.hypot(np.diff(b, axis=1)[:-1, :], np.diff(b, axis=0)[:, :-1])
    ga = ga - ga.mean()
    gb = gb - gb.mean()
    denom = float(np.linalg.norm(ga) * np.linalg.norm(gb))
    if denom < 1e-6:
        return 1.0
    return float(max(0.0, min(1.0, float(np.sum(ga * gb)) / denom)))


def mine_repo_sequences(
    repo: Path,
    basenames: list[str] | None = None,
    *,
    include_docs: bool = False,
) -> dict[str, Any]:
    """Walk every commit across all refs chronologically and collect unique image blob sequences."""
    tag_map: dict[str, list[str]] = defaultdict(list)
    for ln in git_out(repo, "show-ref", "--tags", "-d").splitlines():
        parts = ln.split()
        if len(parts) < 2:
            continue
        sha, ref = parts[0], parts[1]
        tname = ref.replace("refs/tags/", "").replace("^{}", "")
        if tname not in tag_map[sha]:
            tag_map[sha].append(tname)

    commits: list[dict[str, Any]] = []
    for ln in git_out(repo, "log", "--all", "--reverse", "--format=%H|%aI|%s").splitlines():
        sha, dt, subj = ln.split("|", 2)
        commits.append({"sha": sha, "date": dt, "subject": subj, "tags": sorted(tag_map.get(sha, []))})

    target_set = set(basenames) if basenames else None
    seq_map: dict[str, list[dict[str, Any]]] = defaultdict(list)
    seen_blobs: dict[str, set[str]] = defaultdict(set)

    # Also track the active blob of each target basename at EVERY commit (for synchronized multi-cam matrices!)
    commit_snapshots: list[dict[str, Any]] = []

    for c in commits:
        sha = c["sha"]
        present: dict[str, str] = {}
        for tln in git_out(repo, "ls-tree", "-r", sha).splitlines():
            meta, path = tln.split("\t", 1)
            if not include_docs and path.startswith("docs/"):
                continue
            p = Path(path)
            if p.suffix.lower() not in IMG_EXTS:
                continue
            bn = p.name
            if target_set is not None and bn not in target_set:
                continue
            blob = meta.split()[2]
            # Prefer ingetrazo_3d/ or docsrc/ over docs/ if duplicate basename in same commit
            if bn not in present or path.startswith(("ingetrazo_3d/", "docsrc/")):
                present[bn] = blob
            if blob not in seen_blobs[bn]:
                seen_blobs[bn].add(blob)
                seq_map[bn].append(
                    {
                        "rev": len(seq_map[bn]) + 1,
                        "sha": sha[:8],
                        "full_sha": sha,
                        "blob": blob,
                        "path": path,
                        "date": c["date"][:19],
                        "date_short": c["date"][:10],
                        "tags": c["tags"],
                        "subject": c["subject"],
                    }
                )
        if present:
            commit_snapshots.append(
                {
                    "sha": sha[:8],
                    "date": c["date"][:19],
                    "date_short": c["date"][:10],
                    "tags": c["tags"],
                    "subject": c["subject"],
                    "blobs": present,
                }
            )

    return {
        "repo": str(repo),
        "total_commits": len(commits),
        "sequences": dict(seq_map),
        "commit_snapshots": commit_snapshots,
    }


def export_mountangel_evolution(
    repo: Path,
    video_frames_dir: Path,
    web_dir: Path,
    *,
    artifact_dir: Path | None = None,
) -> dict[str, Any]:
    """Extract Mount Angel's flagship locked-camera sequences + Phase 2 & Real Photo capstones."""
    cameras: list[dict[str, Any]] = [
        {
            "id": "studio_01",
            "basename": "studio_01_hillside_hero.png",
            "title": "North Hillside Hero",
            "subtitle": "Bare green plinth -> irregular H-columns -> campus -> trees -> Phase 2 LiDAR",
            "category": "Exterior",
            "capstone_cycles": (
                artifact_dir / "scratch/scene00_flicker_test/scene00_dawn_arrival_broad/frames/frame_0785.png"
                if artifact_dir
                else None
            ),
            "capstone_label": "Phase 2 · LiDAR Broad-Site Cycles",
            "capstone_note": "1 m Oregon DOGAMI LiDAR + 1,039 trees + anti-flicker exterior PBR",
        },
        {
            "id": "studio_02",
            "basename": "studio_02_south_entry_canopy.png",
            "title": "South Entry & Mount Hood Horizon",
            "subtitle": "Watch the canopy trellis lock in and Mount Hood rise on the horizon at rev #09",
            "category": "Exterior",
            "capstone_cycles": (
                artifact_dir / "scratch/scene00_broad_pbr_verify/scene00_dawn_arrival_broad_beats/frames/frame_0008.png"
                if artifact_dir
                else None
            ),
            "capstone_label": "Phase 2 · Cycles Buff Brick & Mt. Hood",
            "capstone_note": "Running-bond buff brick, brushed bronze beams & geodetic Mt. Hood (+67.07° ENE)",
        },
        {
            "id": "studio_03",
            "basename": "studio_03_roof_cutaway_axon.png",
            "title": "Roof-Off Cutaway Axonometric",
            "subtitle": "Watch the radial book stacks, mezzanine benches & skylight shafts grow inside the shell",
            "category": "Cutaway",
        },
        {
            "id": "studio_04",
            "basename": "studio_04_mezzanine_counter_pov.png",
            "title": "Mezzanine Counter & Reading Well",
            "subtitle": "Early cone placeholders -> matte-black curved desk -> mushroom lamps & 3-shelf stacks",
            "category": "Interior",
            "capstone_cycles": repo / "docsrc/_static/renders/flagship_v1_hero.jpg",
            "capstone_label": "v1.0.0 · Blender 5.2 Cycles AgX",
            "capstone_note": "Full AgX interior bounce lighting, 184 fixtures & slatted hemlock drum",
        },
        {
            "id": "studio_08",
            "basename": "studio_08_section_aa_ortho.png",
            "title": "Section A-A Orthographic Red Poche",
            "subtitle": "10 locked orthographic section commits refining floor datums, scoop & roof lanterns",
            "category": "Section",
        },
        {
            "id": "studio_18",
            "basename": "studio_18_campus_aerial.png",
            "title": "Abbey Campus Aerial",
            "subtitle": "Square plinth -> auditorium fix -> misty Oregon horizon -> 18 km Willamette Valley",
            "category": "Site",
            "capstone_cycles": (artifact_dir / "broad_site_lookdev_04.png" if artifact_dir else None),
            "capstone_label": "Phase 2 · 18 km Willamette Valley Apron",
            "capstone_note": "C1 radial apron with 0.000000 m seam across 1,154 perimeter vertices & analytical mist",
        },
        {
            "id": "photo_match_01",
            "basename": "photo_match_01.png",
            "title": "Photo-Match 01 · Abbey Quad Aerial",
            "subtitle": "Featureless beige blocks -> recalibrated campus -> Cycles botanicals -> real aerial photo",
            "category": "Photo-Match",
            "real_photo": repo / "docsrc/_static/photos/campus_quad_aerial.jpg",
            "capstone_cycles": (artifact_dir / "broad_site_lookdev_04.png" if artifact_dir else None),
            "capstone_label": "Phase 2 · 18 km LiDAR Broad Site",
            "capstone_note": "29 surveyed campus buildings + 1,039 CHM trees + seamless Willamette Valley horizon",
        },
        {
            "id": "photo_match_02",
            "basename": "photo_match_02.png",
            "title": "Photo-Match 02 · Fan Roof Drone View",
            "subtitle": "Watch the auditorium roof Z-fighting vanish at rev #02 and sharpen into Cycles path tracing",
            "category": "Photo-Match",
            "real_photo": repo / "docsrc/_static/photos/roof_tiers_aerial.jpg",
        },
        {
            "id": "photo_match_06",
            "basename": "photo_match_06.png",
            "title": "Photo-Match 06 · Mezzanine Scoop & Drum",
            "subtitle": "WebGL blockout -> header beams -> Cycles AgX cove halo -> wipe into real photograph",
            "category": "Photo-Match",
            "real_photo": repo / "docsrc/_static/photos/MA-121713-578-web-1400x700.jpg",
        },
        {
            "id": "proof_sheet_06",
            "basename": "proof_sheet_06.png",
            "title": "Blueprint Proof · Sheet 06-A6",
            "subtitle": "Polycentric Working Points (#3A, #4-#10) & H-columns converging onto 1967 ink",
            "category": "Blueprint",
        },
    ]

    mined = mine_repo_sequences(repo, [c["basename"] for c in cameras], include_docs=True)
    video_frames_dir.mkdir(parents=True, exist_ok=True)
    web_frames_dir = web_dir / "frames"
    web_frames_dir.mkdir(parents=True, exist_ok=True)

    manifest_cameras: list[dict[str, Any]] = []
    blob_to_rel_png: dict[tuple[str, str], str] = {}
    blob_to_rel_webp: dict[tuple[str, str], str] = {}

    for cam in cameras:
        cid = cam["id"]
        bn = cam["basename"]
        revs = mined["sequences"].get(bn, [])
        cam_vid_dir = video_frames_dir / cid
        cam_vid_dir.mkdir(parents=True, exist_ok=True)
        cam_web_dir = web_frames_dir / cid
        cam_web_dir.mkdir(parents=True, exist_ok=True)

        frames_meta: list[dict[str, Any]] = []
        prev_im: Image.Image | None = None

        for rev in revs:
            raw = git_blob(repo, rev["blob"])
            im = Image.open(io.BytesIO(raw)).convert("RGB")
            sim = 1.0 if prev_im is None else edge_correlation(prev_im, im)
            reframed = prev_im is not None and sim < 0.34
            prev_im = im

            stem = f"rev_{rev['rev']:02d}_{rev['sha']}"
            png_out = cam_vid_dir / f"{stem}.png"
            if not png_out.exists():
                im.save(png_out, optimize=True)

            # WebP capped at 1600px wide for snappy instant 60fps browser scrubbing (~40-90 KB/frame!)
            webp_out = cam_web_dir / f"{stem}.webp"
            if im.width > 1600:
                w_sc = 1600 / im.width
                im_web = im.resize((1600, max(1, round(im.height * w_sc))), Image.Resampling.LANCZOS)
            else:
                im_web = im
            im_web.save(webp_out, format="WEBP", quality=82, method=4)

            rel_png = str(png_out.relative_to(video_frames_dir))
            rel_webp = f"frames/{cid}/{stem}.webp"
            blob_to_rel_png[(bn, rev["blob"])] = rel_png
            blob_to_rel_webp[(bn, rev["blob"])] = rel_webp

            frames_meta.append(
                {
                    "rev": rev["rev"],
                    "kind": "git",
                    "sha": rev["sha"],
                    "date": rev["date"],
                    "date_short": rev["date_short"],
                    "tags": rev["tags"],
                    "label": rev["tags"][0] if rev["tags"] else f"rev {rev['rev']:02d}",
                    "subject": rev["subject"],
                    "width": im.width,
                    "height": im.height,
                    "similarity": round(sim, 3),
                    "reframed": reframed,
                    "video_rel": rel_png,
                    "web_rel": rel_webp,
                }
            )

        # Optional Phase 2 / Cycles capstone frame
        cap_path = cam.get("capstone_cycles")
        if cap_path and Path(cap_path).exists():
            im_cap = Image.open(cap_path).convert("RGB")
            stem = f"rev_{len(frames_meta) + 1:02d}_capstone"
            png_out = cam_vid_dir / f"{stem}.png"
            im_cap.save(png_out, optimize=True)
            webp_out = cam_web_dir / f"{stem}.webp"
            if im_cap.width > 1600:
                w_sc = 1600 / im_cap.width
                im_web = im_cap.resize((1600, max(1, round(im_cap.height * w_sc))), Image.Resampling.LANCZOS)
            else:
                im_web = im_cap
            im_web.save(webp_out, format="WEBP", quality=84, method=4)
            frames_meta.append(
                {
                    "rev": len(frames_meta) + 1,
                    "kind": "capstone",
                    "sha": "PHASE-2",
                    "date": "2026-12-09T12:00:00",
                    "date_short": "2026-12-09",
                    "tags": ["phase-2"],
                    "label": cam.get("capstone_label", "Phase 2 Cycles"),
                    "subject": cam.get("capstone_note", "Blender 5.2 Cycles Phase 2 Broad Site"),
                    "width": im_cap.width,
                    "height": im_cap.height,
                    "similarity": 0.0,
                    "reframed": True,
                    "video_rel": str(png_out.relative_to(video_frames_dir)),
                    "web_rel": f"frames/{cid}/{stem}.webp",
                }
            )

        # Optional Real Oregon Photograph for interactive wipe comparison
        real_web_rel = None
        real_video_path = None
        rp = cam.get("real_photo")
        if rp and Path(rp).exists():
            im_rp = Image.open(rp).convert("RGB")
            webp_rp = cam_web_dir / "real_photo.webp"
            if im_rp.width > 1600:
                w_sc = 1600 / im_rp.width
                im_web = im_rp.resize((1600, max(1, round(im_rp.height * w_sc))), Image.Resampling.LANCZOS)
            else:
                im_web = im_rp
            im_web.save(webp_rp, format="WEBP", quality=86, method=4)
            real_web_rel = f"frames/{cid}/real_photo.webp"
            real_video_path = str(Path(rp).resolve())

        manifest_cameras.append(
            {
                "id": cid,
                "basename": bn,
                "title": cam["title"],
                "subtitle": cam["subtitle"],
                "category": cam["category"],
                "frame_count": len(frames_meta),
                "real_photo_web": real_web_rel,
                "real_photo_path": real_video_path,
                "frames": frames_meta,
            }
        )
        reframe_cnt = sum(1 for f in frames_meta if f["reframed"] and f["kind"] == "git")
        print(
            f"  [cam] {cid:16s} | {len(frames_meta):2d} frames "
            f"({len(revs):2d} git + {len(frames_meta) - len(revs)} cap) | reframes={reframe_cnt}"
        )

    # Build the Synchronized 4-Up Matrix timeline across commits where ANY of the 4 core studio views changed!
    matrix_bns = [
        ("studio_01", "studio_01_hillside_hero.png", "01 · NORTH HILLSIDE HERO"),
        ("studio_02", "studio_02_south_entry_canopy.png", "02 · SOUTH ENTRY & MT. HOOD"),
        ("studio_03", "studio_03_roof_cutaway_axon.png", "03 · ROOF-OFF CUTAWAY AXON"),
        ("studio_08", "studio_08_section_aa_ortho.png", "08 · SECTION A-A RED POCHE"),
    ]
    matrix_steps: list[dict[str, Any]] = []
    last_tuple: tuple[str, ...] | None = None
    for snap in mined["commit_snapshots"]:
        blobs = snap["blobs"]
        # Wait until at least 3 of the 4 cameras exist (studio_08 arrives at commit #2 on Nov 13!)
        if not all(bn in blobs for _, bn, _ in matrix_bns):
            continue
        cur_tuple = tuple(blobs[bn] for _, bn, _ in matrix_bns)
        if cur_tuple == last_tuple:
            continue
        changed_ids = []
        if last_tuple is not None:
            for (cid, _, _), prev_b, cur_b in zip(matrix_bns, last_tuple, cur_tuple):
                if prev_b != cur_b:
                    changed_ids.append(cid)
        else:
            changed_ids = [cid for cid, _, _ in matrix_bns]
        last_tuple = cur_tuple
        matrix_steps.append(
            {
                "step": len(matrix_steps) + 1,
                "sha": snap["sha"],
                "date": snap["date"],
                "date_short": snap["date_short"],
                "tags": snap["tags"],
                "label": snap["tags"][0] if snap["tags"] else snap["date_short"],
                "subject": snap["subject"],
                "changed": changed_ids,
                "quads": [
                    {
                        "id": cid,
                        "title": title,
                        "video_rel": blob_to_rel_png[(bn, blobs[bn])],
                        "web_rel": blob_to_rel_webp[(bn, blobs[bn])],
                    }
                    for cid, bn, title in matrix_bns
                ],
            }
        )

    print(f"\n  [matrix] 4-Up Synchronized Matrix: {len(matrix_steps)} shared commit steps!")
    for ms in matrix_steps:
        tg = f" [{ms['tags'][0]}]" if ms["tags"] else ""
        print(f"    step {ms['step']:02d} | {ms['date'][:16]} | {ms['sha']}{tg} | changed={','.join(ms['changed'])} | {ms['subject'][:58]}")

    manifest = {
        "project": "Mount Angel Abbey Library (Alvar Aalto, 1970)",
        "repo": "phiarchitect/mountangel",
        "total_commits_scanned": mined["total_commits"],
        "cameras": manifest_cameras,
        "matrix_4up": matrix_steps,
    }
    (video_frames_dir.parent / "evolution_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    (web_dir / "evolution_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description="Mine & export chronological git snapshot evolution packs.")
    parser.add_argument("--repo", type=Path, default=Path("/home/phi/PROJECTS/phiarchitect/mountangel"))
    parser.add_argument(
        "--video-frames-dir",
        type=Path,
        default=Path("/home/phi/PROJECTS/phiarchitect/mountangel/videos/evolution/frames"),
    )
    parser.add_argument(
        "--web-dir",
        type=Path,
        default=Path("/home/phi/PROJECTS/phiarchitect/mountangel/docsrc/_extra/evolution"),
    )
    parser.add_argument(
        "--artifact-dir",
        type=Path,
        default=Path("/home/phi/.gemini/antigravity/brain/4768df74-1748-4fc0-a58b-24739213ea5d"),
    )
    args = parser.parse_args()
    export_mountangel_evolution(args.repo, args.video_frames_dir, args.web_dir, artifact_dir=args.artifact_dir)


if __name__ == "__main__":
    main()
