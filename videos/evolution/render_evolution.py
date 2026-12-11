#!/usr/bin/env python3
"""Render '12 Commits to Reality — Mount Angel Abbey Library' (84.0 s, 2560x1440 @ 30.00 fps QHD).

Reads `videos/evolution/evolution_manifest.json` produced by `scripts/git_timelapse.py` and
renders 4 beat-synced acts (42 bars @ 120 BPM = 84.0 s), including a synchronized 4-Up
architectural matrix stepping across 11 shared git commits with live commit-timeline HUD,
full-screen native QHD 12-commit camera progressions, Cycles & Phase 2 dissolves, and a
golden wipe into real Oregon photography.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw

EVO_DIR = Path(__file__).resolve().parent
MAKING_DIR = EVO_DIR.parent / "making_of"
if str(MAKING_DIR) not in sys.path:
    sys.path.insert(0, str(MAKING_DIR))

import graphics as G

FPS = 30
FFMPEG = "/usr/bin/ffmpeg"
FFPROBE = "/usr/bin/ffprobe"


def _open_ffmpeg_pipe(out_mp4: Path) -> subprocess.Popen:
    cmd = [
        FFMPEG,
        "-y",
        "-f",
        "rawvideo",
        "-vcodec",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{G.W}x{G.H}",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-r",
        str(FPS),
        "-movflags",
        "+faststart",
        str(out_mp4),
    ]
    return subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def _draw_timeline_bar(
    draw: ImageDraw.ImageDraw,
    step_idx: int,
    total_steps: int,
    *,
    sha: str,
    date_str: str,
    tag: str,
    subject: str,
    reframed: bool = False,
) -> None:
    """Draw sleek bottom architectural git-commit timeline ticker inside RGBA overlay."""
    bar_y0 = G.H - 178
    # Dark translucent lower panel
    draw.rectangle((0, bar_y0, G.W, G.H), fill=(10, 13, 19, 224))
    draw.line((0, bar_y0, G.W, bar_y0), fill=(*G.BORDER_SUB, 230), width=2)

    # Progress rail & commit nodes
    rx0, rx1, ry = 76, G.W - 76, bar_y0 + 36
    draw.line((rx0, ry, rx1, ry), fill=(52, 62, 78, 255), width=4)
    if total_steps > 1:
        frac = step_idx / (total_steps - 1)
        draw.line((rx0, ry, int(rx0 + (rx1 - rx0) * frac), ry), fill=(*G.ACCENT_GOLD, 255), width=5)

    for i in range(total_steps):
        nx = rx0 if total_steps == 1 else int(rx0 + (rx1 - rx0) * (i / (total_steps - 1)))
        is_cur = i == step_idx
        is_past = i < step_idx
        r = 11 if is_cur else 6
        col = (*G.ACCENT_GOLD, 255) if is_cur else ((*G.ACCENT_CYAN, 235) if is_past else (74, 86, 104, 255))
        draw.ellipse((nx - r, ry - r, nx + r, ry + r), fill=col, outline=(10, 13, 19, 255), width=2 if is_cur else 0)

    # Commit metadata row below rail
    f_mono = G.get_font(G.FONT_MONO_BOLD, 25)
    f_subj = G.get_font(G.FONT_SANS_SEMI, 32)
    f_step = G.get_font(G.FONT_MONO_BOLD, 26)

    x_cur = 76
    y_txt = bar_y0 + 76
    rect = G._draw_pill(
        draw,
        (x_cur, y_txt - 6),
        f"COMMIT {sha}",
        f_mono,
        fill=(24, 31, 44, 245),
        text_color=(*G.ACCENT_GOLD, 255),
        outline=(*G.ACCENT_GOLD, 220),
        pad_x=16,
        pad_y=8,
    )
    x_cur = rect[2] + 16

    if tag:
        rect = G._draw_pill(
            draw,
            (x_cur, y_txt - 6),
            tag.upper(),
            f_mono,
            fill=(22, 40, 52, 245),
            text_color=(*G.ACCENT_CYAN, 255),
            outline=(*G.ACCENT_CYAN, 210),
            pad_x=16,
            pad_y=8,
        )
        x_cur = rect[2] + 16

    if reframed:
        rect = G._draw_pill(
            draw,
            (x_cur, y_txt - 6),
            "CAMERA RECALIBRATED",
            f_mono,
            fill=(56, 28, 22, 245),
            text_color=(*G.ACCENT_TERRA, 255),
            outline=(*G.ACCENT_TERRA, 220),
            pad_x=14,
            pad_y=8,
        )
        x_cur = rect[2] + 16

    date_bb = draw.textbbox((0, 0), date_str, font=f_mono)
    date_w = date_bb[2] - date_bb[0]
    draw.text((x_cur + 8, y_txt + 2), date_str, font=f_mono, fill=(*G.TEXT_MUTED, 255))
    x_cur += date_w + 26
    draw.text((x_cur, y_txt + 2), "·", font=f_mono, fill=(*G.ACCENT_GOLD, 220))
    x_cur += 28

    max_subj = 66
    clean_subj = subject if len(subject) <= max_subj else subject[: max_subj - 1].rstrip() + "…"
    draw.text((x_cur, y_txt - 2), clean_subj, font=f_subj, fill=(*G.TEXT_MAIN, 255))

    counter_txt = f"{step_idx + 1:02d} / {total_steps:02d}"
    G._draw_pill(
        draw,
        (G.W - 76, y_txt - 6),
        counter_txt,
        f_step,
        fill=(20, 26, 36, 240),
        text_color=(*G.TEXT_MAIN, 255),
        outline=(*G.BORDER_SUB, 220),
        pad_x=18,
        pad_y=8,
        anchor_right=True,
    )


def render_matrix_step_plate(step: dict[str, Any], step_idx: int, total_steps: int, frames_root: Path) -> Image.Image:
    """Compose a 2560x1440 synchronized 4-Up architectural viewport grid for one git commit."""
    canvas = Image.new("RGB", (G.W, G.H), G.BG_DARK)
    draw = ImageDraw.Draw(canvas)

    # Top sleek header bar
    f_hdr = G.get_font(G.FONT_SANS_BOLD, 38)
    f_sub = G.get_font(G.FONT_MONO_MED, 22)
    f_lbl = G.get_font(G.FONT_MONO_BOLD, 22)
    draw.text((76, 24), "SYNCHRONIZED 4-UP GIT MATRIX  ·  MOUNT ANGEL ABBEY LIBRARY", font=f_hdr, fill=G.TEXT_MAIN)
    draw.text((G.W - 76, 32), "4 LOCKED QHD CAMERAS · 1 COMMIT PER BAR (120 BPM)", font=f_sub, fill=G.ACCENT_GOLD, anchor="ra")

    # 2x2 viewport grid spanning y=88..1246, x=76..2484
    gap = 20
    vw = (G.W - 152 - gap) // 2  # 1194
    vh = (G.H - 178 - 88 - gap - 18) // 2  # 568
    origins = [
        (76, 88),
        (76 + vw + gap, 88),
        (76, 88 + vh + gap),
        (76 + vw + gap, 88 + vh + gap),
    ]
    changed = set(step.get("changed", []))

    ov = Image.new("RGBA", (G.W, G.H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)

    for (ox, oy), q in zip(origins, step["quads"]):
        im = G.fit_image_canvas(G.load_image_rgb(str(frames_root / q["video_rel"])), vw, vh, mode="cover")
        canvas.paste(im, (ox, oy))
        is_chg = q["id"] in changed
        border_col = G.ACCENT_GOLD if is_chg else G.BORDER_SUB
        draw.rectangle((ox, oy, ox + vw, oy + vh), outline=border_col, width=3 if is_chg else 2)
        G._draw_pill(
            od,
            (ox + 16, oy + 14),
            q["title"],
            f_lbl,
            fill=(12, 16, 23, 218),
            text_color=(*(G.ACCENT_GOLD if is_chg else G.TEXT_MAIN), 255),
            outline=(*border_col, 210),
            pad_x=14,
            pad_y=7,
        )

    tag = step["tags"][0] if step["tags"] else ""
    _draw_timeline_bar(
        od,
        step_idx,
        total_steps,
        sha=step["sha"],
        date_str=step["date"][:16].replace("T", " "),
        tag=tag,
        subject=step["subject"],
    )
    return G.composite_rgba(canvas, ov)


def render_single_camera_plate(
    cam: dict[str, Any],
    frame: dict[str, Any],
    idx: int,
    total: int,
    frames_root: Path,
    *,
    fit: str = "cover",
) -> Image.Image:
    """Compose a full-screen 2560x1440 locked-camera evolution plate with git timeline HUD."""
    raw = G.load_image_rgb(str(frames_root / frame["video_rel"]))
    canvas = G.fit_image_canvas(raw, G.W, G.H, mode=fit)
    ov = Image.new("RGBA", (G.W, G.H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)

    # Top subtle gradient band
    for y in range(110):
        a = int(148 * ((110 - y) / 110.0) ** 1.4)
        od.line((0, y, G.W, y), fill=(10, 13, 18, a))

    f_badge = G.get_font(G.FONT_MONO_BOLD, 24)
    f_title = G.get_font(G.FONT_SANS_BOLD, 34)
    G._draw_pill(
        od,
        (76, 32),
        f"{cam['category'].upper()} · {cam['title'].upper()}",
        f_badge,
        fill=(14, 18, 26, 224),
        text_color=(*G.ACCENT_GOLD, 255),
        outline=(*G.ACCENT_GOLD, 210),
        pad_x=18,
        pad_y=9,
    )
    res_lbl = f"{frame['width']}×{frame['height']}"
    if frame["kind"] == "capstone":
        res_lbl = frame["label"].upper()
    G._draw_pill(
        od,
        (G.W - 76, 32),
        res_lbl,
        f_badge,
        fill=(14, 18, 26, 224),
        text_color=(*G.ACCENT_CYAN, 255),
        outline=(*G.ACCENT_CYAN, 210),
        pad_x=18,
        pad_y=9,
        anchor_right=True,
    )
    if frame["kind"] == "capstone":
        od.text((76, 94), frame["label"], font=f_title, fill=(255, 255, 255, 245))

    tag = frame["tags"][0] if frame["tags"] else ""
    _draw_timeline_bar(
        od,
        idx,
        total,
        sha=frame["sha"],
        date_str=frame["date"][:16].replace("T", " "),
        tag=tag,
        subject=frame["subject"],
        reframed=bool(frame.get("reframed")) and frame["kind"] == "git",
    )
    return G.composite_rgba(canvas, ov)


def _pipe_sequence_plates(
    plates_np: list[np.ndarray],
    durations: list[float],
    stdin,
    *,
    fade_sec: float = 0.22,
) -> int:
    """Stream a sequence of pre-rendered RGB plates with silky cross-dissolves."""
    written = 0
    fade_n = max(1, round(fade_sec * FPS))
    for i, (arr, dur) in enumerate(zip(plates_np, durations)):
        n_frames = max(1, round(dur * FPS))
        nxt = plates_np[i + 1] if i + 1 < len(plates_np) else None
        for f in range(n_frames):
            rem = n_frames - f
            if nxt is not None and rem <= fade_n:
                u = (fade_n - rem + 1) / float(fade_n + 1)
                u_s = u * u * (3.0 - 2.0 * u)
                out = (arr.astype(np.float32) * (1.0 - u_s) + nxt.astype(np.float32) * u_s).astype(np.uint8)
                stdin.write(out.tobytes())
            else:
                stdin.write(arr.tobytes())
            written += 1
    return written


def _pipe_title_card(im_rgb: Image.Image, dur: float, stdin, *, fade_in: float = 0.6, fade_out: float = 0.6) -> int:
    arr = np.asarray(im_rgb, dtype=np.float32)
    n = max(1, round(dur * FPS))
    ni = round(fade_in * FPS)
    no = round(fade_out * FPS)
    for f in range(n):
        alpha = 1.0
        if ni > 0 and f < ni:
            alpha = min(alpha, f / float(ni))
        if no > 0 and f >= n - no:
            alpha = min(alpha, (n - 1 - f) / float(no))
        out = np.clip(arr * alpha, 0, 255).astype(np.uint8)
        stdin.write(out.tobytes())
    return n


def _pipe_wipe(
    left_path: Path,
    right_path: Path,
    left_lbl: str,
    right_lbl: str,
    badge: str,
    title: str,
    sub: str,
    dur: float,
    stdin,
) -> int:
    la = np.asarray(G.fit_image_canvas(G.load_image_rgb(str(left_path)), G.W, G.H, mode="cover"), dtype=np.uint8)
    ra = np.asarray(G.fit_image_canvas(G.load_image_rgb(str(right_path)), G.W, G.H, mode="cover"), dtype=np.uint8)
    ov = G.build_chrome_overlay(badge, title, sub, tag_pill="CYCLES ↔ PHOTO")
    n = max(1, round(dur * FPS))
    for f in range(n):
        t = f / max(1, n - 1)
        # Sweep smoothly across 0.12 -> 0.88 -> settle at 0.50
        pos = G.smoothstep(0.08, 0.72, t) * 0.78 + 0.11 if t < 0.78 else (0.89 - 0.39 * G.smoothstep(0.78, 1.0, t))
        out = G.render_wipe_frame_np(la, ra, pos, left_lbl, right_lbl, ov)
        stdin.write(out.tobytes())
    return n


def render_diagnostic_and_thumb(manifest: dict[str, Any], frames_root: Path) -> None:
    diag_dir = EVO_DIR / "diagnostics"
    diag_dir.mkdir(parents=True, exist_ok=True)
    cams = {c["id"]: c for c in manifest["cameras"]}

    # 1. 4-Up Matrix diagnostic (step 5 = v0.3.0 campus arrival, step 11 = v0.8.0 trees)
    m_steps = manifest["matrix_4up"]
    p1 = render_matrix_step_plate(m_steps[4], 4, len(m_steps), frames_root)
    p1.save(diag_dir / "diag_01_matrix_v030.png", optimize=True)
    p2 = render_matrix_step_plate(m_steps[-1], len(m_steps) - 1, len(m_steps), frames_root)
    p2.save(diag_dir / "diag_02_matrix_v080.png", optimize=True)

    # 2. Full-screen single camera diagnostic (studio_02 rev #09 where Mt. Hood rises!)
    c2 = cams["studio_02"]
    p3 = render_single_camera_plate(c2, c2["frames"][8], 8, len(c2["frames"]), frames_root)
    p3.save(diag_dir / "diag_03_studio02_mthood.png", optimize=True)

    # 3. Photo-match diagnostic (photo_match_06 Cycles final)
    c6 = cams["photo_match_06"]
    p4 = render_single_camera_plate(c6, c6["frames"][-1], len(c6["frames"]) - 1, len(c6["frames"]), frames_root)
    p4.save(diag_dir / "diag_04_pm06_cycles.png", optimize=True)

    # 4. Crisp 1280x720 YouTube Thumbnail: 4-stage horizontal strip (Bare Plinth -> v0.3.0 -> v0.8.0 -> Phase 2 Cycles!)
    c1 = cams["studio_01"]
    strip_indices = [0, 5, 11, 12]
    strip_labels = ["NOV 12 · PLINTH", "NOV 14 · v0.3.0", "NOV 23 · v0.8.0", "PHASE 2 · CYCLES"]
    strip_canvas = Image.new("RGB", (G.W, G.H), G.BG_DARK)
    sw = G.W // 4
    sd_base = ImageDraw.Draw(strip_canvas)
    for i, (fi, slbl) in enumerate(zip(strip_indices, strip_labels)):
        im = G.fit_image_canvas(G.load_image_rgb(str(frames_root / c1["frames"][fi]["video_rel"])), G.W, G.H, mode="cover")
        # Take centered vertical slice of the library from each stage so all 4 show the building cleanly!
        cx_src = int(G.W * 0.50)
        x0_src = max(0, min(G.W - sw, cx_src - sw // 2))
        sl = im.crop((x0_src, 0, x0_src + sw, G.H))
        strip_canvas.paste(sl, (i * sw, 0))
        if i > 0:
            sd_base.rectangle((i * sw - 3, 0, i * sw + 3, G.H), fill=G.ACCENT_GOLD)

    t_rgba = strip_canvas.convert("RGBA")
    td = ImageDraw.Draw(t_rgba)
    f_pill = G.get_font(G.FONT_MONO_BOLD, 28)
    for i, slbl in enumerate(strip_labels):
        G._draw_pill(
            td,
            (i * sw + 22, 36),
            slbl,
            f_pill,
            fill=(12, 16, 23, 224),
            text_color=(*(G.ACCENT_GOLD if i == 3 else G.TEXT_MAIN), 255),
            outline=(*G.ACCENT_GOLD, 210) if i == 3 else (*G.BORDER_SUB, 200),
            pad_x=16,
            pad_y=8,
        )
    scrim = Image.new("RGBA", (G.W, G.H), (0, 0, 0, 0))
    sc_d = ImageDraw.Draw(scrim)
    for y in range(G.H - 350, G.H):
        a = int(230 * ((y - (G.H - 350)) / 350.0) ** 1.15)
        sc_d.line((0, y, G.W, y), fill=(8, 11, 16, a))
    sc_d.rectangle((68, G.H - 256, 84, G.H - 72), fill=(*G.ACCENT_GOLD, 255))
    sc_d.text((112, G.H - 264), "GIT SNAPSHOT ARCHAEOLOGY · MOUNT ANGEL LIBRARY", font=G.get_font(G.FONT_MONO_BOLD, 36), fill=(*G.ACCENT_GOLD, 255))
    sc_d.text((112, G.H - 202), "12 Commits to Reality", font=G.get_font(G.FONT_SANS_BOLD, 118), fill=(255, 255, 255, 255))
    thumb_final = Image.alpha_composite(t_rgba, scrim).convert("RGB")
    thumb_out = EVO_DIR / "evolution_thumb.jpg"
    thumb_final.resize((1280, 720), Image.Resampling.LANCZOS).save(thumb_out, quality=92)
    print(f"[diag] Saved 4 diagnostics to {diag_dir} and thumbnail {thumb_out} ({thumb_out.stat().st_size / 1024:.1f} KB)")


def render_full_film(manifest: dict[str, Any], frames_root: Path) -> Path:
    cams = {c["id"]: c for c in manifest["cameras"]}
    m_steps = manifest["matrix_4up"]
    raw_mp4 = EVO_DIR / "evolution_video_only.mp4"
    out_mp4 = EVO_DIR / "mount_angel_evolution_qhd.mp4"
    master_wav = EVO_DIR / "evolution_master.wav"

    t0 = time.time()
    proc = _open_ffmpeg_pipe(raw_mp4)
    assert proc.stdin is not None
    total_f = 0

    # --- ACT 1 (0.0-26.0 s = 26.0 s) ---
    # 1a. Opening Title Card (4.0 s)
    c1 = cams["studio_01"]
    open_card = G.make_title_card_frame(
        frames_root / c1["frames"][-1]["video_rel"],
        "GIT SNAPSHOT ARCHAEOLOGY · PHI ARCHITECT",
        "12 Commits to Reality",
        "Alvar Aalto's Mount Angel Abbey Library · 54 Commits · 20 Locked QHD Cameras",
    )
    total_f += _pipe_title_card(open_card, 4.0, proc.stdin, fade_in=0.5, fade_out=0.3)
    print(f"  [act1a] Opening card done ({total_f / FPS:.1f}s)")

    # 1b. Synchronized 4-Up Matrix across 11 shared commits (11 x 2.0 s = 22.0 s = 1 bar per commit!)
    m_plates = [
        np.asarray(render_matrix_step_plate(st, i, len(m_steps), frames_root), dtype=np.uint8)
        for i, st in enumerate(m_steps)
    ]
    total_f += _pipe_sequence_plates(m_plates, [2.0] * len(m_steps), proc.stdin, fade_sec=0.25)
    print(f"  [act1b] 4-Up Matrix (11 commits) done ({total_f / FPS:.1f}s)")

    # --- ACT 2 (26.0-48.0 s = 22.0 s) ---
    # 2a. studio_01 North Hillside (12 git x 0.5 s = 6.0 s + Phase 2 capstone 2.0 s = 8.0 s)
    c1_plates = [
        np.asarray(render_single_camera_plate(c1, fr, i, len(c1["frames"]), frames_root), dtype=np.uint8)
        for i, fr in enumerate(c1["frames"])
    ]
    total_f += _pipe_sequence_plates(c1_plates, [0.5] * 12 + [2.0], proc.stdin, fade_sec=0.16)
    print(f"  [act2a] studio_01 (13 frames) done ({total_f / FPS:.1f}s)")

    # 2b. studio_02 South Entry & Mt. Hood (12 git: 0.45 s each with extra beat on rev #09 Mt. Hood + Phase 2 1.45 s = 7.0 s)
    c2 = cams["studio_02"]
    c2_plates = [
        np.asarray(render_single_camera_plate(c2, fr, i, len(c2["frames"]), frames_root), dtype=np.uint8)
        for i, fr in enumerate(c2["frames"])
    ]
    c2_durs = [0.4] * 8 + [0.95, 0.4, 0.45, 0.55, 1.45]  # sum = 3.2 + 3.8 = 7.0 s
    total_f += _pipe_sequence_plates(c2_plates, c2_durs, proc.stdin, fade_sec=0.15)
    print(f"  [act2b] studio_02 (13 frames) done ({total_f / FPS:.1f}s)")

    # 2c. studio_04 Mezzanine Counter & Reading Well (12 git + Cycles v1.0.0 = 7.0 s)
    c4 = cams["studio_04"]
    c4_plates = [
        np.asarray(render_single_camera_plate(c4, fr, i, len(c4["frames"]), frames_root), dtype=np.uint8)
        for i, fr in enumerate(c4["frames"])
    ]
    c4_durs = [0.45] * 12 + [1.6]  # 5.4 + 1.6 = 7.0 s
    total_f += _pipe_sequence_plates(c4_plates, c4_durs, proc.stdin, fade_sec=0.15)
    print(f"  [act2c] studio_04 (13 frames) done ({total_f / FPS:.1f}s)")

    # --- ACT 3 (48.0-74.0 s = 26.0 s) ---
    # 3a. photo_match_02 Fan Roof Drone View (9 commits = 8.0 s)
    pm2 = cams["photo_match_02"]
    pm2_plates = [
        np.asarray(render_single_camera_plate(pm2, fr, i, len(pm2["frames"]), frames_root, fit="contain"), dtype=np.uint8)
        for i, fr in enumerate(pm2["frames"])
    ]
    pm2_durs = [1.0, 1.0, 0.6, 0.9, 0.6, 0.6, 0.7, 1.1, 1.5]  # sum = 8.0 s
    total_f += _pipe_sequence_plates(pm2_plates, pm2_durs, proc.stdin, fade_sec=0.20)
    print(f"  [act3a] photo_match_02 (9 frames) done ({total_f / FPS:.1f}s)")

    # 3b. photo_match_01 Abbey Quad Aerial (9 commits + Phase 2 18 km valley = 8.0 s)
    pm1 = cams["photo_match_01"]
    pm1_plates = [
        np.asarray(render_single_camera_plate(pm1, fr, i, len(pm1["frames"]), frames_root, fit="cover"), dtype=np.uint8)
        for i, fr in enumerate(pm1["frames"])
    ]
    pm1_durs = [0.65, 0.6, 0.55, 0.7, 0.55, 0.55, 0.65, 0.95, 1.1, 1.7]  # sum = 8.0 s
    total_f += _pipe_sequence_plates(pm1_plates, pm1_durs, proc.stdin, fade_sec=0.20)
    print(f"  [act3b] photo_match_01 (10 frames) done ({total_f / FPS:.1f}s)")

    # 3c. photo_match_06 Mezzanine Scoop & Drum (6 commits = 6.0 s + 4.0 s Golden Wipe to Real Photo = 10.0 s)
    pm6 = cams["photo_match_06"]
    pm6_plates = [
        np.asarray(render_single_camera_plate(pm6, fr, i, len(pm6["frames"]), frames_root, fit="cover"), dtype=np.uint8)
        for i, fr in enumerate(pm6["frames"])
    ]
    pm6_durs = [0.8, 0.85, 0.9, 0.85, 1.1, 1.5]  # sum = 6.0 s
    total_f += _pipe_sequence_plates(pm6_plates, pm6_durs, proc.stdin, fade_sec=0.22)
    total_f += _pipe_wipe(
        frames_root / pm6["frames"][-1]["video_rel"],
        Path(pm6["real_photo_path"]),
        "BLENDER 5.2 CYCLES MODEL",
        "REAL OREGON PHOTOGRAPH",
        "PHOTO-MATCH 06 · REALITY CHECK",
        "From First Git Blockout to Real Oregon Light",
        "Mezzanine upward view · Slatted drum, concealed cove halo & steep north scoop",
        4.0,
        proc.stdin,
    )
    print(f"  [act3c] photo_match_06 + Real Photo Wipe done ({total_f / FPS:.1f}s)")

    # --- ACT 4 (74.0-84.0 s = 10.0 s) ---
    # 4a. proof_sheet_06 Blueprint SVG Convergence (4 commits x 1.25 s = 5.0 s)
    ps6 = cams["proof_sheet_06"]
    ps6_plates = [
        np.asarray(render_single_camera_plate(ps6, fr, i, len(ps6["frames"]), frames_root, fit="contain"), dtype=np.uint8)
        for i, fr in enumerate(ps6["frames"])
    ]
    total_f += _pipe_sequence_plates(ps6_plates, [1.25, 1.25, 1.25, 1.25], proc.stdin, fade_sec=0.22)
    print(f"  [act4a] proof_sheet_06 (4 frames) done ({total_f / FPS:.1f}s)")

    # 4b. Closing Card (5.0 s)
    c18 = cams["studio_18"]
    end_card = G.make_title_card_frame(
        frames_root / c18["frames"][-1]["video_rel"],
        "PHI ARCHITECT · GIT SNAPSHOT ARCHAEOLOGY",
        "Every Commit Is an Architectural Record",
        "Alvar Aalto's Mount Angel Abbey Library · 54 Commits · 270+ Locked Snapshots",
        credits_lines=[
            "Interactive Git Evolution Scrubber: phiarchitect.com / mountangel / evolution.html",
            "Parametric BIM & Locked Cameras: phi-WORKS / ingetrazo · Blender 5.2.2 LTS Cycles",
            "Original 120 BPM Score: harmonic-resonance / midiator (KBH Swell Choir + FluidR3 GM)",
        ],
    )
    total_f += _pipe_title_card(end_card, 5.0, proc.stdin, fade_in=0.4, fade_out=1.0)

    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        err = proc.stderr.read().decode("utf-8", errors="replace") if proc.stderr else ""
        raise RuntimeError(f"FFmpeg encode failed (rc={rc}): {err}")

    # Mux audio master with stream copy
    subprocess.run(
        [
            FFMPEG,
            "-y",
            "-i",
            str(raw_mp4),
            "-i",
            str(master_wav),
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-ar",
            "48000",
            "-movflags",
            "+faststart",
            "-shortest",
            str(out_mp4),
        ],
        check=True,
        capture_output=True,
    )
    raw_mp4.unlink(missing_ok=True)
    info = json.loads(
        subprocess.check_output(
            [
                FFPROBE,
                "-v",
                "error",
                "-show_entries",
                "stream=codec_type,codec_name,width,height,pix_fmt,r_frame_rate,avg_frame_rate,sample_rate,channels,duration",
                "-of",
                "json",
                str(out_mp4),
            ],
            text=True,
        )
    )
    print(f"\n[DONE] Rendered {out_mp4} ({out_mp4.stat().st_size / 1e6:.2f} MB) in {time.time() - t0:.1f}s")
    print(json.dumps(info, indent=2))
    return out_mp4


def main() -> None:
    parser = argparse.ArgumentParser(description="Render 12 Commits to Reality QHD Evolution Film.")
    parser.add_argument("--diagnostics-only", action="store_true", help="Render 4 diagnostic QHD plates + thumbnail")
    args = parser.parse_args()

    manifest = json.loads((EVO_DIR / "evolution_manifest.json").read_text(encoding="utf-8"))
    frames_root = EVO_DIR / "frames"

    if args.diagnostics_only:
        render_diagnostic_and_thumb(manifest, frames_root)
        return

    render_diagnostic_and_thumb(manifest, frames_root)
    render_full_film(manifest, frames_root)


if __name__ == "__main__":
    main()
