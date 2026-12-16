#!/usr/bin/env python3
"""Remote Runpod GPU worker for Episode 6 (Bones of Light) QHD Cycles OptiX renders."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import time
from pathlib import Path

REPO_ROOT = Path("/workspace/mountangel")
GDRIVE_REMOTE_RENDERS = "gdrive:PHOTON-MEDIA/mountangel_colab/renders/bones_of_light_qhd"
RCLONE_CONF = Path("/root/.config/rclone/rclone.conf")


def _query_gpu() -> str:
    try:
        return subprocess.check_output(
            ["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader"],
            text=True,
        ).strip()
    except (OSError, subprocess.SubprocessError) as exc:
        return f"unknown ({exc})"


def _rclone_available() -> bool:
    return RCLONE_CONF.is_file() and shutil.which("rclone") is not None


def _parse_chapter_spec(spec: str) -> tuple[str, list[tuple[int, int]]]:
    """Parse `ch_dir[:start-end+start2-end2]` into `(ch_dir, [(start, end), ...])`."""
    if ":" not in spec:
        return spec, []
    ch_dir, raw_ranges = spec.split(":", 1)
    ranges: list[tuple[int, int]] = []
    for part in raw_ranges.split("+"):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-", 1)
            ranges.append((int(a), int(b)))
        else:
            f = int(part)
            ranges.append((f, f))
    return ch_dir.strip(), ranges


def _hydrate_frames_from_drive(local_dir: Path, prefix: str, dirty_ranges: list[tuple[int, int]]) -> None:
    """Pull cached good frames from Drive and remove dirty frame ranges so `--resume` re-renders only them."""
    if not _rclone_available():
        return
    src = f"{GDRIVE_REMOTE_RENDERS}/{prefix}/frames"
    print(f"=== HYDRATE {prefix} frames from Drive ({src}) ===", flush=True)
    subprocess.run(
        [
            "rclone",
            "copy",
            src,
            str(local_dir),
            "--bind",
            "0.0.0.0",
            "--disable-http2",
            "--ignore-existing",
            "--min-size",
            "4k",
            "--transfers",
            "16",
            "--checkers",
            "32",
        ],
        check=True,
    )
    removed = 0
    for f0, f1 in dirty_ranges:
        for f in range(f0, f1 + 1):
            p = local_dir / f"frame_{f:04d}.png"
            if p.exists():
                p.unlink()
                removed += 1
    existing = len(list(local_dir.glob("frame_*.png")))
    print(f"=== HYDRATE {prefix}: kept {existing} good frames, purged {removed} dirty frames ({dirty_ranges}) ===", flush=True)


def _sync_frames(local_dir: Path, prefix: str, *, check: bool = False, update: bool = False) -> None:
    if not _rclone_available():
        return
    dst = f"{GDRIVE_REMOTE_RENDERS}/{prefix}/frames"
    cmd = [
        "rclone",
        "copy",
        str(local_dir),
        dst,
        "--bind",
        "0.0.0.0",
        "--disable-http2",
        "--update" if update else "--ignore-existing",
        "--min-size",
        "4k",
        "--transfers",
        "8",
        "--checkers",
        "16",
    ]
    subprocess.run(cmd, check=check)


def _sync_file(local_file: Path, remote_name: str, *, check: bool = False) -> None:
    if not _rclone_available() or not local_file.is_file():
        return
    dst = f"{GDRIVE_REMOTE_RENDERS}/{remote_name}"
    cmd = ["rclone", "copyto", str(local_file), dst, "--bind", "0.0.0.0", "--disable-http2"]
    subprocess.run(cmd, check=check)


def render_chapter(
    ch_dir: str,
    *,
    out_dir: Path,
    mp4_dir: Path,
    width: int,
    height: int,
    samples: int,
    site_mode: str,
    device: str,
    gpu_info: str,
    dirty_ranges: list[tuple[int, int]] | None = None,
    hydrate_drive: bool = False,
) -> dict:
    """Render one chapter end-to-end, sync incrementally to Drive, and encode a crf-16 QHD MP4."""
    motion_json = REPO_ROOT / "videos" / "bones_of_light" / ch_dir / "motion.json"
    cfg = json.loads(motion_json.read_text(encoding="utf-8"))
    prefix = str(cfg.get("prefix", ch_dir))
    fps = int(cfg.get("fps", 30))
    dur = float(cfg.get("duration_sec", 36.0))
    total_frames = round(dur * fps) + 1

    print(
        f"=== START {prefix} | GPU={gpu_info} | {total_frames} frames @ {width}x{height} {samples}spp ({device}) ===",
        flush=True,
    )
    t0 = time.perf_counter()
    local_frames = out_dir / prefix / "frames"
    local_frames.mkdir(parents=True, exist_ok=True)
    if hydrate_drive:
        _hydrate_frames_from_drive(local_frames, prefix, dirty_ranges or [])

    cmd = [
        "blender-5.2",
        "--background",
        "--python-exit-code",
        "1",
        "--python",
        str(REPO_ROOT / "scripts" / "render_blender_video.py"),
        "--",
        "--motion-json",
        str(motion_json),
        "--site-mode",
        site_mode,
        "--device",
        device,
        "--width",
        str(width),
        "--height",
        str(height),
        "--samples",
        str(samples),
        "--fps",
        str(fps),
        "--trees",
        "hero",
        "--out-dir",
        str(out_dir),
        "--resume",
        "--skip-save",
    ]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
    assert proc.stdout is not None

    bench_times: list[float] = []
    bench_printed = False
    rendered_n = 0
    in_tb = False
    cpu_fallback = False

    for line in proc.stdout:
        if "Traceback" in line:
            in_tb = True
        if "[cycles] Compute device: CPU" in line:
            cpu_fallback = True
        if in_tb or any(
            k in line
            for k in (
                "[cycles]",
                "[import]",
                "[lights]",
                "[section-fx]",
                "[unfolding-fx]",
                f"[{prefix}]",
                "[clip done]",
                "ERROR",
                "Error",
            )
        ):
            print(line, end="", flush=True)

        if f"[{prefix}]" in line and "frame_" in line:
            rendered_n += 1
            if m_dt := re.search(r"->\s*([0-9]+\.[0-9]+)s", line):
                bench_times.append(float(m_dt.group(1)))
                if not bench_printed and len(bench_times) >= 10:
                    avg10 = sum(bench_times[:10]) / 10.0
                    est_min = (avg10 * total_frames) / 60.0
                    print(
                        f"[BENCHMARK] job={prefix} | GPU={gpu_info} | 10-frame avg={avg10:.2f} s/frame | est_chapter={est_min:.1f} min",
                        flush=True,
                    )
                    bench_printed = True
            if rendered_n % 50 == 0:
                _sync_frames(local_frames, prefix, check=False, update=bool(dirty_ranges))

    rc = proc.wait()
    if cpu_fallback and device in ("optix", "cuda"):
        raise RuntimeError(f"Requested {device} but Blender fell back to CPU for {prefix}")
    if rc != 0:
        raise RuntimeError(f"Blender exited with {rc} on {prefix}")

    avg_s = sum(bench_times) / max(1, len(bench_times))
    if not bench_printed and bench_times:
        est_min = (avg_s * total_frames) / 60.0
        print(
            f"[BENCHMARK] job={prefix} | GPU={gpu_info} | {len(bench_times)}-frame avg={avg_s:.2f} s/frame | est_chapter={est_min:.1f} min",
            flush=True,
        )

    _sync_frames(local_frames, prefix, check=False, update=bool(dirty_ranges))

    mp4_dir.mkdir(parents=True, exist_ok=True)
    mp4_path = mp4_dir / f"{prefix}_qhd_video_only.mp4"
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-framerate",
            str(fps),
            "-i",
            str(local_frames / "frame_%04d.png"),
            "-c:v",
            "libx264",
            "-profile:v",
            "high",
            "-level",
            "5.1",
            "-pix_fmt",
            "yuv420p",
            "-crf",
            "16",
            "-preset",
            "medium",
            "-r",
            str(fps),
            "-movflags",
            "+faststart",
            str(mp4_path),
        ],
        check=True,
    )
    _sync_file(mp4_path, mp4_path.name, check=False)
    done_marker = mp4_dir / f"{prefix}.DONE"
    done_marker.write_text(f"{mp4_path}\n", encoding="utf-8")

    elapsed_min = (time.perf_counter() - t0) / 60.0
    mp4_mb = mp4_path.stat().st_size / 1e6
    print(f"=== DONE {prefix}: {total_frames} frames -> {mp4_path.name} ({mp4_mb:.2f} MB) in {elapsed_min:.2f} min ===", flush=True)
    return {
        "prefix": prefix,
        "frames_total": total_frames,
        "frames_rendered": len(bench_times),
        "avg_s_per_frame": round(avg_s, 2),
        "elapsed_min": round(elapsed_min, 2),
        "mp4_path": str(mp4_path),
        "mp4_mb": round(mp4_mb, 2),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Runpod Bones of Light Cycles OptiX Worker")
    parser.add_argument("--chapters", required=True, help="Comma-separated chapter directories")
    parser.add_argument("--width", type=int, default=2560)
    parser.add_argument("--height", type=int, default=1440)
    parser.add_argument("--samples", type=int, default=36)
    parser.add_argument("--site-mode", default="broad_lidar")
    parser.add_argument("--device", default="optix")
    parser.add_argument("--hydrate-drive", action="store_true", help="Pull existing frames from Drive and delete only dirty ranges before --resume")
    parser.add_argument("--out-dir", type=Path, default=Path("/workspace/renders_blender/bones_of_light_qhd"))
    args = parser.parse_args()

    gpu_info = _query_gpu()
    chapters = [_parse_chapter_spec(c.strip()) for c in args.chapters.split(",") if c.strip()]
    mp4_dir = Path("/workspace/mp4s")
    t_all = time.perf_counter()
    results: list[dict] = []

    for ch, dirty_ranges in chapters:
        res = render_chapter(
            ch,
            out_dir=args.out_dir,
            mp4_dir=mp4_dir,
            width=args.width,
            height=args.height,
            samples=args.samples,
            site_mode=args.site_mode,
            device=args.device,
            gpu_info=gpu_info,
            dirty_ranges=dirty_ranges,
            hydrate_drive=args.hydrate_drive,
        )
        results.append(res)

    summary = {
        "gpu": gpu_info,
        "total_min": round((time.perf_counter() - t_all) / 60.0, 2),
        "chapters": results,
    }
    Path("/workspace/ALL_DONE").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print("[ALL_DONE]", json.dumps(summary, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
