#!/usr/bin/env python3
"""
Mount Angel Abbey Library — Course of Light 40.0s QHD Film Assembler (`2560x1440 @ 30.00 fps CFR`).

Takes a rendered `sun_study_manifest.json` sequence of RAW static-camera Blender Cycles frames
(e.g. 73 frames at 15-minute intervals from 04:00 AM to 22:00 PM) + the 40.0s `course_of_light.wav`
soundtrack and produces a single-camera 40.0s QHD film with:
  - Bar 1 (00.0–04.0 s): Dark pre-dawn intro holding 04:00 AM with minimalist title card fade-in/out
  - Bars 2–10 (04.0–40.0 s): Smooth float32 linear cross-dissolves across the full solar arc
    (`04:00 AM -> 22:00 PM`, exact `2.0 s/hr`, `1 bar = 4.00 s = 2.0 hrs`) with live 30 fps
    anti-aliased sweeping analog/digital corner clock and smooth dark outro fade-out!
  - Zero FFmpeg color/crop/scale filters (`rawvideo` pipe -> `libx264` `yuv420p` `30/1` CFR + `-movflags +faststart`).

Usage:
  uv run --offline --no-project --with pillow --with numpy python3 videos/sun_study/assemble_sun_study.py \
      --manifest renders_blender/sun_study_jun21_seq/sun_study_manifest.json \
      --audio videos/sun_study/course_of_light.wav \
      --output videos/sun_study/course_of_light_jun21.mp4
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from stamp_sun_study_clock import (
    FONT_CANDIDATES_BOLD,
    FONT_CANDIDATES_REG,
    SEASON_LABELS,
    _load_font,
    stamp_clock_on_image,
)

FPS = 30
INTRO_HOLD_SEC = 4.0  # Bar 1: 04:00 AM held in the dark with gentle title
SOLAR_RATE_SEC_PER_HR = 2.0  # 1 bar (4.00 s) = 2.00 solar hours


def _smoothstep(a: float, b: float, x: float) -> float:
    t = max(0.0, min(1.0, (x - a) / max(1e-6, b - a)))
    return t * t * (3.0 - 2.0 * t)


def _draw_intro_title(img: Image.Image, doy: float, alpha: float) -> Image.Image:
    """Overlay delicate centered title typography onto the dark pre-dawn intro frame."""
    if alpha <= 0.005:
        return img
    base = img.convert("RGBA")
    w, h = base.size
    scale = max(0.5, w / 2560.0)
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    date_txt, season_txt = SEASON_LABELS.get(round(doy), (f"DOY {round(doy)}", "SOLAR STUDY"))
    f_eyebrow = _load_font(FONT_CANDIDATES_BOLD, max(12, round(20 * scale)))
    f_title = _load_font(FONT_CANDIDATES_REG, max(24, round(54 * scale)))
    f_sub = _load_font(FONT_CANDIDATES_REG, max(14, round(24 * scale)))

    lines = [
        ("ALVAR AALTO  ·  1970", f_eyebrow, (216, 179, 132)),
        ("Mount Angel Abbey Library", f_title, (248, 250, 252)),
        (f"Course of Light  ·  {date_txt.title()}  ·  {season_txt.title()}", f_sub, (186, 200, 218)),
    ]

    cy = round(h * 0.45)
    offsets = (-round(48 * scale), 0, round(66 * scale))
    a_u8 = round(max(0.0, min(1.0, alpha)) * 238)

    for (txt, font, (r, g, b)), dy in zip(lines, offsets, strict=True):
        bb = draw.textbbox((0, 0), txt, font=font)
        tw = bb[2] - bb[0]
        tx = (w - tw) // 2
        ty = cy + dy
        draw.text((tx, ty + round(2 * scale)), txt, font=font, fill=(6, 10, 18, round(a_u8 * 0.65)))
        draw.text((tx, ty), txt, font=font, fill=(r, g, b, a_u8))

    base.alpha_composite(overlay)
    return base.convert("RGB")


def _load_rgb_float(path: Path) -> np.ndarray:
    im = Image.open(path).convert("RGB")
    return np.asarray(im, dtype=np.float32)


def main() -> None:
    parser = argparse.ArgumentParser(description="Assemble 40.0s QHD Course-of-Light film from Cycles frames + WAV.")
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--audio", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--corner", choices=("top-left", "top-right", "bottom-left", "bottom-right"), default="top-left")
    parser.add_argument("--intro-sec", type=float, default=INTRO_HOLD_SEC)
    parser.add_argument("--sec-per-hour", type=float, default=SOLAR_RATE_SEC_PER_HR)
    parser.add_argument("--crf", type=int, default=16)
    args = parser.parse_args()

    manifest: list[dict] = json.loads(args.manifest.read_text(encoding="utf-8"))
    manifest.sort(key=lambda r: float(r["hour"]))
    if len(manifest) < 2:
        raise ValueError("Manifest must contain at least 2 rendered solar frames.")

    hours = [float(r["hour"]) for r in manifest]
    lights = [float(r.get("light_level", 0.0)) for r in manifest]
    doy = float(manifest[0].get("doy", 172.0))
    manifest_dir = args.manifest.resolve().parent
    raw_paths: list[Path] = []
    for r in manifest:
        p = Path(r["raw_png"])
        if not p.is_file():
            rel_cand = manifest_dir / "raw" / p.name
            if rel_cand.is_file():
                p = rel_cand
        raw_paths.append(p)

    first_im = Image.open(raw_paths[0]).convert("RGB")
    w, h = first_im.size
    sweep_sec = (hours[-1] - hours[0]) * args.sec_per_hour
    total_sec = args.intro_sec + sweep_sec
    total_frames = round(total_sec * FPS)

    print(
        f"[Assemble] {len(manifest)} keyframes ({hours[0]:.2f}h..{hours[-1]:.2f}h) -> "
        f"{total_frames} frames ({total_sec:.2f}s @ {FPS} fps, {w}x{h})"
    )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg_cmd = [
        "/usr/bin/ffmpeg",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{w}x{h}",
        "-r",
        str(FPS),
        "-i",
        "pipe:0",
        "-i",
        str(args.audio),
        "-c:v",
        "libx264",
        "-preset",
        "slow",
        "-crf",
        str(args.crf),
        "-pix_fmt",
        "yuv420p",
        "-r",
        str(FPS),
        "-c:a",
        "aac",
        "-b:a",
        "256k",
        "-ar",
        "48000",
        "-shortest",
        "-movflags",
        "+faststart",
        str(args.output),
    ]

    proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None

    cache: dict[int, np.ndarray] = {}

    def get_frame_arr(idx: int) -> np.ndarray:
        if idx not in cache:
            # Keep small 2-frame sliding cache so 2560x1440 memory stays < 100 MB
            if len(cache) >= 3:
                oldest = min(cache)
                del cache[oldest]
            cache[idx] = _load_rgb_float(raw_paths[idx])
        return cache[idx]

    try:
        for f_idx in range(total_frames):
            t_sec = f_idx / float(FPS)
            if t_sec <= args.intro_sec:
                hr = hours[0]
            else:
                hr = hours[0] + (t_sec - args.intro_sec) / args.sec_per_hour
                hr = min(hours[-1], hr)

            # Locate bracketing rendered Cycles keyframes
            hi_i = 1
            while hi_i < len(hours) - 1 and hours[hi_i] < hr:
                hi_i += 1
            lo_i = hi_i - 1
            span = max(1e-6, hours[hi_i] - hours[lo_i])
            u = max(0.0, min(1.0, (hr - hours[lo_i]) / span))

            arr0 = get_frame_arr(lo_i)
            arr1 = get_frame_arr(hi_i)
            blended = arr0 * (1.0 - u) + arr1 * u
            light_lvl = lights[lo_i] * (1.0 - u) + lights[hi_i] * u

            # Gentle fade-in from pure black (0.0–1.5s) and closing fade-out to black (last 2.2s)
            fade_in = _smoothstep(0.0, 1.5, t_sec)
            fade_out = 1.0 - _smoothstep(total_sec - 2.2, total_sec - 0.15, t_sec)
            vis_gain = fade_in * fade_out
            if vis_gain < 0.999:
                blended = blended * vis_gain

            frame_img = Image.fromarray(np.clip(blended, 0.0, 255.0).astype(np.uint8), mode="RGB")

            # Intro title card (0.5s -> 3.8s)
            title_alpha = _smoothstep(0.4, 1.4, t_sec) * (1.0 - _smoothstep(3.0, 4.0, t_sec))
            if title_alpha > 0.005:
                frame_img = _draw_intro_title(frame_img, doy, title_alpha)

            # Corner clock fades in cleanly at Bar 2 (3.4s -> 4.3s) and fades out before final dark (last 3.0s)
            clock_alpha = _smoothstep(args.intro_sec - 0.6, args.intro_sec + 0.3, t_sec) * (
                1.0 - _smoothstep(total_sec - 3.0, total_sec - 1.2, t_sec)
            )
            if clock_alpha > 0.005:
                frame_img = stamp_clock_on_image(
                    frame_img,
                    hour=hr,
                    doy=doy,
                    light_level=light_lvl,
                    corner=args.corner,
                    opacity=clock_alpha,
                )

            proc.stdin.write(frame_img.tobytes())
            if f_idx % (FPS * 4) == 0:
                print(f"    t={t_sec:5.1f}s / {total_sec:.1f}s | hr={hr:5.2f}h | lights={light_lvl:.2f}")
    finally:
        proc.stdin.close()

    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg failed with exit code {rc}")
    print(f"[Assemble] Done -> {args.output} ({args.output.stat().st_size / 1e6:.2f} MB)")


if __name__ == "__main__":
    main()
