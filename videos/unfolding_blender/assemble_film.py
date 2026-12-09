#!/usr/bin/env python3
"""Mount Angel Abbey Library — Flagship Blender Cycles QHD Film Assembler (`256.0 s` / `4m 16s`).

Assembles:
  1. Act 5 Craft & Furniture Montage (`broll_montage_qhd_<tier>.mp4` + `_audio.mp4`) from the
     7 crisp 6.0-second architectural detail vignettes (`B1 -> B6 -> B7 -> B4 -> B5 -> B2 -> B3`).
  2. Complete 8-movement Flagship Film (`mount_angel_flagship_qhd_<tier>.mp4` for `master`, or
     `mount_angel_flagship_qhd_<tier>_full.mp4` for `wave1`/`best`) muxed with the continuous
     64-bar (`256.0 s`) Benedictine Hours & Abbey Bells master WAV
     (`mount_angel_hours_full_suite_256s.wav`).

Modes:
  - `--tier wave1`  : Fast stream-copy rough cut strictly from Wave 1 (stride-4) clips.
  - `--tier best`   : Fast stream-copy draft picking the highest available tier per scene.
  - `--tier master` : Release-grade single-pass exact-CFR (`30/1`, `7,680` frames, `256.000 s`)
                      assembly strictly requiring native 30 fps master clips for all 7 scenes
                      and all 7 Act 5 B-roll vignettes (zero Wave 1 fallbacks, zero `+1`-frame
                      drift across cuts, dead-locked to the 60 BPM musical bars & 9 PM bells).

Usage:
  uv run --offline --no-project python3 videos/unfolding_blender/assemble_film.py --tier master
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
CLIPS_DIR = ROOT_DIR / "broll_montage" / "clips"

BROLL_ORDER = [
    "broll01_door_handle",
    "broll06_lobby_fixtures_screen",
    "broll07_control_and_louvers",
    "broll04_slatted_ceiling",
    "broll05_bookcases_stacks",
    "broll02_floating_mezz_desk",
    "broll03_light_fixtures",
]

SCENE_ORDER = [
    ("scene00", "scene00_dawn_arrival", 32.0),
    ("scene01", "scene01_entrance", 32.0),
    ("scene02", "scene02_unfolding_genesis", 38.0),
    ("scene03", "scene03_section_longitudinal", 26.0),
    ("scene04", "scene04_sundome_transverse", 28.0),
    ("broll", "broll_montage", 42.0),
    ("scene05", "scene05_auditorium", 24.0),
    ("scene06", "scene06_dusk_epilogue", 34.0),
]


def _ffmpeg() -> str:
    return shutil.which("ffmpeg") or "/usr/bin/ffmpeg"


def _ffprobe() -> str:
    return shutil.which("ffprobe") or "/usr/bin/ffprobe"


def probe_mp4(mp4: Path) -> dict:
    res = subprocess.run(
        [
            _ffprobe(),
            "-v",
            "error",
            "-show_entries",
            "format=duration:stream=codec_type,codec_name,width,height,pix_fmt,r_frame_rate,avg_frame_rate,nb_frames,sample_rate,channels",
            "-of",
            "json",
            str(mp4),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    return json.loads(res.stdout)


def find_broll_clip(name: str, tier: str) -> Path:
    if tier == "master":
        suffixes = ["_s1.mp4", ".mp4"]
    elif tier == "best":
        suffixes = ["_s1.mp4", ".mp4", "_s2.mp4", "_s4.mp4"]
    else:
        suffixes = ["_s4.mp4"]
    sub = CLIPS_DIR / f"unfolding_{name}_qhd"
    for suf in suffixes:
        cand = sub / f"{name}{suf}"
        if cand.exists():
            return cand
    raise FileNotFoundError(f"Missing {tier} B-roll clip for {name} under {sub}")


def _build_exact_concat_filter(clip_frame_counts: list[int]) -> str:
    parts = [
        f"[{idx}:v]trim=start_frame=0:end_frame={n_frames},setpts=PTS-STARTPTS,fps=30[v{idx}]"
        for idx, n_frames in enumerate(clip_frame_counts)
    ]
    joined = "".join(f"[v{idx}]" for idx in range(len(clip_frame_counts)))
    parts.append(f"{joined}concat=n={len(clip_frame_counts)}:v=1:a=0[vout]")
    return ";".join(parts)


def assemble_broll_montage(tier: str) -> tuple[Path, Path]:
    clips = [find_broll_clip(name, tier) for name in BROLL_ORDER]
    out_video = ROOT_DIR / f"broll_montage_qhd_{tier}.mp4"

    if tier == "master":
        cmd = [_ffmpeg(), "-y"]
        for c in clips:
            cmd.extend(["-i", str(c.resolve())])
        filt = _build_exact_concat_filter([180] * len(clips))
        cmd.extend(
            [
                "-filter_complex",
                filt,
                "-map",
                "[vout]",
                "-c:v",
                "libx264",
                "-preset",
                "medium",
                "-crf",
                "15",
                "-pix_fmt",
                "yuv420p",
                "-r",
                "30",
                "-an",
                "-movflags",
                "+faststart",
                str(out_video),
            ]
        )
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    else:
        concat_txt = ROOT_DIR / "broll_montage" / f"concat_{tier}.txt"
        concat_txt.write_text(
            "".join(f"file '{c.resolve()}'\n" for c in clips),
            encoding="utf-8",
        )
        subprocess.run(
            [
                _ffmpeg(),
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(concat_txt),
                "-c:v",
                "copy",
                "-an",
                "-movflags",
                "+faststart",
                str(out_video),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )

    wav = ROOT_DIR / "broll_montage" / "broll_montage.wav"
    out_audio = ROOT_DIR / f"broll_montage_qhd_{tier}_audio.mp4"
    if wav.exists():
        subprocess.run(
            [
                _ffmpeg(),
                "-y",
                "-i",
                str(out_video),
                "-i",
                str(wav),
                "-map",
                "0:v:0",
                "-map",
                "1:a:0",
                "-c:v",
                "copy",
                "-c:a",
                "aac",
                "-b:a",
                "256k",
                "-ar",
                "48000",
                "-ac",
                "2",
                "-shortest",
                "-movflags",
                "+faststart",
                str(out_audio),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )
    print(f"[broll] Assembled {out_video.name} + {out_audio.name} ({len(clips)} x 6.0s = 42.0s)")
    return out_video, out_audio


def find_scene_video(stem: str, tier: str) -> Path:
    if tier == "master":
        cands = [ROOT_DIR / f"{stem}_qhd_master.mp4"]
    elif tier == "wave1":
        cands = [ROOT_DIR / f"{stem}_qhd_wave1.mp4"]
    else:
        cands = [
            ROOT_DIR / f"{stem}_qhd_master.mp4",
            ROOT_DIR / f"{stem}_qhd_best.mp4",
            ROOT_DIR / f"{stem}_qhd_wave3.mp4",
            ROOT_DIR / f"{stem}_qhd_wave2.mp4",
            ROOT_DIR / f"{stem}_qhd_wave1.mp4",
        ]
    for c in cands:
        if c.exists():
            return c
    raise FileNotFoundError(f"Missing {tier} video for {stem} (checked {[c.name for c in cands]})")


def assemble_full_film(tier: str) -> Path:
    suite_wav = ROOT_DIR / "mount_angel_hours_full_suite_256s.wav"
    if not suite_wav.exists():
        raise FileNotFoundError(f"Missing continuous master audio: {suite_wav}")

    manifest_rows: list[dict] = []
    t_cur = 0.0

    if tier == "master":
        # Single-pass exact-CFR assembly directly from all 7 native 30fps scenes + 7 native 30fps B-roll clips.
        # Trims the +1 inclusive end-frame per clip so every cut locks dead-on to the 60 BPM bars (7,680 f = 256.000 s).
        direct_inputs: list[Path] = []
        frame_counts: list[int] = []
        for key, stem, dur in SCENE_ORDER:
            if key == "broll":
                broll_clips = [find_broll_clip(name, "master") for name in BROLL_ORDER]
                for bclip in broll_clips:
                    direct_inputs.append(bclip)
                    frame_counts.append(180)
                    manifest_rows.append(
                        {
                            "key": bclip.stem,
                            "video": str(bclip.relative_to(ROOT_DIR)),
                            "t_start": round(t_cur, 2),
                            "duration_sec": 6.0,
                            "frames": 180,
                        }
                    )
                    t_cur += 6.0
            else:
                vp = find_scene_video(stem, "master")
                n_frames = round(dur * 30)
                direct_inputs.append(vp)
                frame_counts.append(n_frames)
                manifest_rows.append(
                    {
                        "key": key,
                        "video": vp.name,
                        "t_start": round(t_cur, 2),
                        "duration_sec": dur,
                        "frames": n_frames,
                    }
                )
                t_cur += dur

        out_mp4 = ROOT_DIR / "mount_angel_flagship_qhd_master.mp4"
        cmd = [_ffmpeg(), "-y"]
        for inp in direct_inputs:
            cmd.extend(["-i", str(inp.resolve())])
        audio_idx = len(direct_inputs)
        cmd.extend(["-i", str(suite_wav.resolve())])
        filt = _build_exact_concat_filter(frame_counts)
        cmd.extend(
            [
                "-filter_complex",
                filt,
                "-map",
                "[vout]",
                "-map",
                f"{audio_idx}:a:0",
                "-c:v",
                "libx264",
                "-preset",
                "medium",
                "-crf",
                "15",
                "-pix_fmt",
                "yuv420p",
                "-r",
                "30",
                "-c:a",
                "aac",
                "-b:a",
                "256k",
                "-ar",
                "48000",
                "-ac",
                "2",
                "-shortest",
                "-movflags",
                "+faststart",
                str(out_mp4),
            ]
        )
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    else:
        seg_videos: list[Path] = []
        for key, stem, dur in SCENE_ORDER:
            vp = find_scene_video(stem, tier)
            seg_videos.append(vp)
            manifest_rows.append(
                {
                    "key": key,
                    "video": vp.name,
                    "t_start": round(t_cur, 2),
                    "duration_sec": dur,
                }
            )
            t_cur += dur

        concat_txt = ROOT_DIR / f"concat_full_{tier}.txt"
        concat_txt.write_text(
            "".join(f"file '{v.resolve()}'\n" for v in seg_videos),
            encoding="utf-8",
        )
        out_mp4 = ROOT_DIR / f"mount_angel_flagship_qhd_{tier}_full.mp4"
        subprocess.run(
            [
                _ffmpeg(),
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(concat_txt),
                "-i",
                str(suite_wav),
                "-map",
                "0:v:0",
                "-map",
                "1:a:0",
                "-c:v",
                "copy",
                "-c:a",
                "aac",
                "-b:a",
                "256k",
                "-ar",
                "48000",
                "-ac",
                "2",
                "-shortest",
                "-movflags",
                "+faststart",
                str(out_mp4),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )

    info = probe_mp4(out_mp4)
    if tier == "master":
        vstreams = [s for s in info.get("streams", []) if s.get("codec_type") == "video"]
        if not vstreams:
            raise RuntimeError(f"No video stream in {out_mp4}")
        vs = vstreams[0]
        if vs.get("r_frame_rate") != "30/1" or vs.get("avg_frame_rate") != "30/1":
            raise RuntimeError(f"Master CFR check failed: {vs}")
        if int(vs.get("nb_frames", 0)) != 7680:
            raise RuntimeError(f"Master frame count mismatch: got {vs.get('nb_frames')}, expected 7680")
    mb = out_mp4.stat().st_size / (1024 * 1024)
    print(f"[film] {out_mp4.name} ({mb:.1f} MB)")
    print("[manifest]", json.dumps({"segments": manifest_rows, "ffprobe": info}, indent=2))
    return out_mp4


def main() -> int:
    p = argparse.ArgumentParser(description="Assemble Act 5 B-roll montage and full 256s Mount Angel film.")
    p.add_argument(
        "--tier",
        default="wave1",
        choices=["wave1", "best", "master"],
        help="Video tier selection (master = strict exact-CFR 30/1 release master)",
    )
    args = p.parse_args()
    assemble_broll_montage(args.tier)
    assemble_full_film(args.tier)
    return 0


if __name__ == "__main__":
    sys.exit(main())
