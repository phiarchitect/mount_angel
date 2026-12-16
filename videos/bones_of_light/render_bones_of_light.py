#!/usr/bin/env python3
"""Render the 2560x1440 @ 30.00 fps QHD 'Bones of Light' Hybrid Documentary.

Assembles all 6 chronological WebGL2 structural chapters together with Blender 5.2
Cycles cross-section wipes, registered S-series drawing overlays, Medwadowski detail
crops, and site photographs, synchronized to `bones_of_light_master.wav` (`212.0 s`).

Usage:
    # 1. Render representative diagnostic QHD plates + YouTube thumbnail (~5s)
    uv run --no-project --offline --with numpy --with pillow python3 videos/bones_of_light/render_bones_of_light.py --keyframes-only

    # 2. Render all 6 chapters & assemble final QHD master MP4
    uv run --no-project --offline --with numpy --with pillow python3 videos/bones_of_light/render_bones_of_light.py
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

BONES_DIR = Path(__file__).resolve().parent
VIDEOS_DIR = BONES_DIR.parent
MAKING_DIR = VIDEOS_DIR / "making_of"
if str(MAKING_DIR) not in sys.path:
    sys.path.insert(0, str(MAKING_DIR))

import graphics as G

REPO = VIDEOS_DIR.parent
STATIC = REPO / "docsrc" / "_static"
CROPS = REPO / "references" / "structural_details" / "crops"
SECTIONS = STATIC / "renders" / "sections"
PROOFS = STATIC / "drawing_overlays" / "proofs"
CAL_PHOTOS = STATIC / "photos" / "calibrator"

FPS = 30
FFMPEG = "/usr/bin/ffmpeg"
FFPROBE = "/usr/bin/ffprobe"


def _p(path: Path) -> Path:
    if not path.exists():
        raise FileNotFoundError(f"Missing visual asset: {path}")
    return path


def make_split_pair_custom(
    left_path: Path,
    right_path: Path,
    left_label: str,
    right_label: str,
    act_badge: str,
    title: str,
    subtitle: str = "",
    *,
    left_fit: str = "contain",
    right_fit: str = "cover",
    tag_pill: str | None = None,
) -> Image.Image:
    """Render a 2560x1440 side-by-side comparison card with independent contain/cover fitting."""
    canvas = Image.new("RGB", (G.W, G.H), G.BG_DARK)
    pad_x, top_y, bot_y, gap = 64, 128, 178, 36
    card_w = (G.W - 2 * pad_x - gap) // 2
    card_h = G.H - top_y - bot_y

    l_img = G.fit_image_canvas(G.load_image_rgb(str(left_path)), card_w, card_h, mode=left_fit, bg=(18, 23, 32))
    r_img = G.fit_image_canvas(G.load_image_rgb(str(right_path)), card_w, card_h, mode=right_fit, bg=(18, 23, 32))

    lx, rx = pad_x, pad_x + card_w + gap
    canvas.paste(l_img, (lx, top_y))
    canvas.paste(r_img, (rx, top_y))

    ov = G.build_chrome_overlay(act_badge, title, subtitle, tag_pill=tag_pill)
    draw = ImageDraw.Draw(ov)
    draw.rectangle((lx, top_y, lx + card_w, top_y + card_h), outline=(*G.BORDER_SUB, 220), width=3)
    draw.rectangle((rx, top_y, rx + card_w, top_y + card_h), outline=(*G.ACCENT_GOLD, 200), width=3)

    f_lbl = G.get_font(G.FONT_MONO_BOLD, 24)
    G._draw_pill(draw, (lx + 18, top_y + 18), left_label, f_lbl, fill=(14, 18, 26, 226), text_color=(*G.TEXT_MAIN, 255))
    G._draw_pill(
        draw,
        (rx + 18, top_y + 18),
        right_label,
        f_lbl,
        fill=(14, 18, 26, 226),
        text_color=(*G.ACCENT_GOLD, 255),
        outline=(*G.ACCENT_GOLD, 160),
    )
    return G.composite_rgba(canvas, ov)


def build_storyboard(source: str = "webgl") -> list[dict[str, Any]]:
    """Return all 6 chronological chapters matching `timeline_audio.json` (`218.0 s`)."""

    def _chapter_src(ch_id: str) -> Path:
        if source == "cycles":
            return BONES_DIR / "cycles_chapters" / f"{ch_id}_qhd_video_only.mp4"
        return BONES_DIR / ch_id / f"{ch_id}_1080p.mp4"

    ch01_vid = _chapter_src("ch01_horizontal_split")
    ch02_vid = _chapter_src("ch02_hillside_concrete")
    ch03_vid = _chapter_src("ch03_transfer_saddles")
    ch04_vid = _chapter_src("ch04_scoop_and_ring")
    ch05_vid = _chapter_src("ch05_auditorium_and_canopy")
    ch06_vid = _chapter_src("ch06_bones_of_light_reprise")

    return [
        # =====================================================================
        # CHAPTER 1 — EXCAVATION, CAISSONS & LOWER SLAB (36.0 s)
        # =====================================================================
        {
            "id": "ch01_horizontal_split",
            "duration": 36.0,
            "cuts": [
                {
                    "type": "video_clip",
                    "dur": 10.0,
                    "src": ch01_vid,
                    "start": 0.0,
                    "badge": "CHAPTER 1 · SITE EXCAVATION",
                    "title": "Cutting the Thirty-Foot Bench Into the North Bluff",
                    "sub": "Basalt hillside cleared down to sub-grade foundation elevation",
                    "tag": "EXCAVATION",
                },
                {
                    "type": "video_with_detail",
                    "dur": 14.0,
                    "src": ch01_vid,
                    "start": 10.0,
                    "detail": CROPS / "S6_caissons_detail.png",
                    "badge": "CHAPTER 1 · CAISSONS & RETAINING BASE",
                    "title": "Belled Caissons, Grade Beams & Retaining Walls",
                    "sub": "Flared concrete piers seated on basalt and tied into deep walls",
                    "tag": "SHEET 37-S6",
                },
                {
                    "type": "video_clip",
                    "dur": 12.0,
                    "src": ch01_vid,
                    "start": 24.0,
                    "badge": "CHAPTER 1 · LOWER LEVEL SLAB",
                    "title": "Level 1 Floor Slab Poured Across the Retaining Base",
                    "sub": "EL. 100'-0\" sub-grade structural base ready for lower piers",
                    "tag": "LEVEL 1 · +100'-0\"",
                },
            ],
        },
        # =====================================================================
        # CHAPTER 2 — H-COLUMNS, FORMWORK & MONOLITHIC LEVEL 2 (40.0 s)
        # =====================================================================
        {
            "id": "ch02_hillside_concrete",
            "duration": 40.0,
            "cuts": [
                {
                    "type": "video_with_detail",
                    "dur": 10.0,
                    "src": ch02_vid,
                    "start": 0.0,
                    "detail": CROPS / "F_S14_hcol_detail.png",
                    "badge": "CHAPTER 2 · COLUMNS & H-PIERS",
                    "title": "Recessed Lower H-Column Stems Before Infill Walls",
                    "sub": "Round shafts & channel piers supporting an integrated concrete step",
                    "tag": "DETAIL F/S14",
                },
                {
                    "type": "video_with_detail",
                    "dur": 17.0,
                    "src": ch02_vid,
                    "start": 10.0,
                    "detail": CROPS / "S7_l2_monolithic_detail.png",
                    "badge": "CHAPTER 2 · SHORED FORMWORK & REBAR",
                    "title": "Braced Shores, Beam Boxes, Steel Rebar & Monolithic Pour",
                    "sub": "Open girder troughs, U-stirrup cages & slab mat tying beams to floor",
                    "tag": "SHEET 38-S7",
                },
                {
                    "type": "video_clip",
                    "dur": 13.0,
                    "src": ch02_vid,
                    "start": 27.0,
                    "badge": "CHAPTER 2 · STRIPPING FORMWORK",
                    "title": "Piece-by-Piece Stripping Reveals the Underside Rib Grid",
                    "sub": "View from Level 1 looking up at cast-in-place ribs & G2.x girders",
                    "tag": "LEVEL 2 · +114'-6\"",
                },
            ],
        },
        # =====================================================================
        # CHAPTER 3 — BEARING WALLS, MEZZANINE & LEVEL 3 (36.0 s)
        # =====================================================================
        {
            "id": "ch03_transfer_saddles",
            "duration": 36.0,
            "cuts": [
                {
                    "type": "video_with_detail",
                    "dur": 10.0,
                    "src": ch03_vid,
                    "start": 0.0,
                    "detail": CROPS / "N_S15_mezz_detail.png",
                    "badge": "CHAPTER 3 · WALLS & MEZZANINE",
                    "title": "East & West Bearing Walls and Cantilevered Mezzanine",
                    "sub": "Curved reference deck anchored into the concrete well core",
                    "tag": "DETAIL N/S15",
                },
                {
                    "type": "video_clip",
                    "dur": 19.5,
                    "src": ch03_vid,
                    "start": 10.0,
                    "badge": "CHAPTER 3 · MAIN FLOOR FORMWORK & POUR",
                    "title": "Braced Shores, Beam Boxes & Rebar Over the Ring Girder",
                    "sub": "Curved ring trough, radial beam cages & continuous slab steel poured as one",
                    "tag": "LEVEL 3 · +128'-6\"",
                },
                {
                    "type": "video_clip",
                    "dur": 6.5,
                    "src": ch03_vid,
                    "start": 29.5,
                    "badge": "CHAPTER 3 · PAIRED SHAFTS TO CEILING",
                    "title": "Looking Up Through the Well as Paired Columns Climb",
                    "sub": "Spiral concrete shafts rising to EL. +139'-10\" ceiling height",
                    "tag": "18\" PAIRED COLS",
                },
            ],
        },
        # =====================================================================
        # CHAPTER 4 — STEEL HANDOFF: SADDLES, FAN & WELL BEAMS (36.0 s)
        # =====================================================================
        {
            "id": "ch04_scoop_and_ring",
            "duration": 36.0,
            "cuts": [
                {
                    "type": "video_with_detail",
                    "dur": 9.0,
                    "src": ch04_vid,
                    "start": 0.0,
                    "detail": CROPS / "D_S16_saddle_detail.png",
                    "badge": "CHAPTER 4 · CONCRETE TO STEEL",
                    "title": "Short 16WF36 Saddles Bolt Across Paired Columns",
                    "sub": "Picking up five radial 24WF68 fan girders across the reading room",
                    "tag": "DETAIL D/S16",
                },
                {
                    "type": "video_clip",
                    "dur": 27.0,
                    "src": ch04_vid,
                    "start": 9.0,
                    "badge": "CHAPTER 4 · FAN GIRDERS & WELL BEAMS",
                    "title": "Radial 24WF68 Fan Girders, Purlins & Twin 12WF27 Well Beams",
                    "sub": "Brisk saddle pull-up into the full-span primary steel canopy",
                    "tag": "SHEET 36-S5",
                },
            ],
        },
        # =====================================================================
        # CHAPTER 5 — CANTILEVER SCOOP, SECTION MATCH & SOUTH WING (40.0 s)
        # =====================================================================
        {
            "id": "ch05_auditorium_and_canopy",
            "duration": 40.0,
            "cuts": [
                {
                    "type": "video_with_detail",
                    "dur": 14.0,
                    "src": ch05_vid,
                    "start": 0.0,
                    "detail": CROPS / "D_S17_scoop_detail.png",
                    "badge": "CHAPTER 5 · LIGHTSCOOP CANTILEVER",
                    "title": "Nineteen Angle Trusses Clamped Onto the Twin 12WF27 Pair",
                    "sub": "Top 6C10.5 channels & bottom L4x3 angles cantilever over the well",
                    "tag": "DETAIL D/S17",
                },
                {
                    "type": "video_clip",
                    "dur": 12.0,
                    "src": ch05_vid,
                    "start": 14.0,
                    "badge": "CHAPTER 5 · SECTION MATCH",
                    "title": "Section 4/A18 Aligned Directly on the Hollow Steel Plenum",
                    "sub": "Copper roof, curved plaster reflector & clamped steel in real material color",
                    "tag": "SECTION 4/A18",
                },
                {
                    "type": "video_with_detail",
                    "dur": 14.0,
                    "src": ch05_vid,
                    "start": 26.0,
                    "detail": CROPS / "S5_aud_detail.png",
                    "badge": "CHAPTER 5 · AUDITORIUM & ENTRY CANOPY",
                    "title": "Clear-Span 21WF68 Girders, Skylight Trimmers & Canopy Pipes",
                    "sub": "Five girders span between walls while four pipes carry the entry awning",
                    "tag": "21WF68 + 49-S18",
                },
            ],
        },
        # =====================================================================
        # CHAPTER 6 — ENCLOSURE & NORTHERN LIGHT (30.0 s)
        # =====================================================================
        {
            "id": "ch06_bones_of_light_reprise",
            "duration": 30.0,
            "cuts": [
                {
                    "type": "video_clip",
                    "dur": 23.0,
                    "src": ch06_vid,
                    "start": 0.0,
                    "badge": "CHAPTER 6 · FINISHES & ENCLOSURE",
                    "title": "Copper Roof, Plaster Vault, Brick & Birch Close the Frame",
                    "sub": "An open reading room suspended above the valley in steady northern light",
                    "tag": "MOUNT ANGEL",
                },
                {
                    "type": "title_card",
                    "dur": 7.0,
                    "src": SECTIONS / "sec_02_aa_structure.png",
                    "kicker": "MOUNT ANGEL ABBEY LIBRARY",
                    "headline": "Bones of Light",
                    "subline": "Architecture of Alvar Aalto · Structural Engineering by Stefan J. Medwadowski",
                    "credits": [
                        "phiarchitect.github.io/mount_angel/",
                        "github.com/phiarchitect/mount_angel",
                        "From Excelsior Basalt & Cast-in-Place Concrete to A36 Roof Steel (1967–1970)",
                    ],
                },
            ],
        },
    ]


def _render_cut_to_pipe(cut: dict[str, Any], proc_stdin) -> int:
    """Write exact `round(cut['dur'] * FPS)` raw RGB24 2560x1440 frames to FFmpeg stdin."""
    n_frames = max(1, round(float(cut["dur"]) * FPS))
    ctype = cut["type"]

    if ctype == "plate":
        src = _p(cut["src"])
        fit = cut.get("fit", "cover")
        za = float(cut.get("zoom_a", 1.0))
        zb = float(cut.get("zoom_b", 1.04))
        ov = G.build_chrome_overlay(cut.get("badge", ""), cut.get("title", ""), cut.get("sub", ""), tag_pill=cut.get("tag"))
        ov_arr = np.asarray(ov, dtype=np.float32)
        alpha = ov_arr[:, :, 3:4] / 255.0
        ov_rgb = ov_arr[:, :, :3] * alpha
        inv_alpha = 1.0 - alpha

        raw_img = G.load_image_rgb(str(src))
        if fit == "cover" and abs(zb - za) > 1e-4:
            max_z = max(za, zb)
            big = G.fit_image_canvas(raw_img, round(G.W * max_z), round(G.H * max_z), mode="cover")
            big_arr = np.asarray(big, dtype=np.uint8)
            bh, bw = big_arr.shape[:2]
            for i in range(n_frames):
                t = i / max(1, n_frames - 1)
                z = za + (zb - za) * t
                cw = max(G.W, min(bw, round(G.W * (max_z / z))))
                ch = max(G.H, min(bh, round(G.H * (max_z / z))))
                x0 = (bw - cw) // 2
                y0 = (bh - ch) // 2
                crop = Image.fromarray(big_arr[y0 : y0 + ch, x0 : x0 + cw]).resize((G.W, G.H), Image.Resampling.BILINEAR)
                fr = (np.asarray(crop, dtype=np.float32) * inv_alpha + ov_rgb).astype(np.uint8)
                proc_stdin.write(fr.tobytes())
        else:
            base = G.fit_image_canvas(raw_img, G.W, G.H, mode=fit, zoom=za)
            fr = G.composite_rgba(base, ov).tobytes()
            for _ in range(n_frames):
                proc_stdin.write(fr)
        return n_frames

    if ctype == "split_pair":
        im = make_split_pair_custom(
            _p(cut["left"]),
            _p(cut["right"]),
            cut["left_lbl"],
            cut["right_lbl"],
            cut.get("badge", ""),
            cut.get("title", ""),
            cut.get("sub", ""),
            left_fit=cut.get("left_fit", "contain"),
            right_fit=cut.get("right_fit", "cover"),
            tag_pill=cut.get("tag"),
        )
        raw = im.tobytes()
        for _ in range(n_frames):
            proc_stdin.write(raw)
        return n_frames

    if ctype == "wipe":
        l_arr = np.asarray(G.fit_image_canvas(G.load_image_rgb(str(_p(cut["left"]))), G.W, G.H, mode="cover"), dtype=np.uint8)
        r_arr = np.asarray(G.fit_image_canvas(G.load_image_rgb(str(_p(cut["right"]))), G.W, G.H, mode="cover"), dtype=np.uint8)
        ov = G.build_chrome_overlay(cut.get("badge", ""), cut.get("title", ""), cut.get("sub", ""), tag_pill=cut.get("tag"))
        for i in range(n_frames):
            t = i / max(1, n_frames - 1)
            fr = G.render_wipe_frame_np(l_arr, r_arr, t, cut["left_lbl"], cut["right_lbl"], ov)
            proc_stdin.write(fr.tobytes())
        return n_frames

    if ctype == "title_card":
        im = G.make_title_card_frame(
            _p(cut["src"]),
            cut["kicker"],
            cut["headline"],
            cut["subline"],
            credits_lines=cut.get("credits"),
        )
        arr = np.asarray(im, dtype=np.float32)
        fade_out_n = 24 if cut.get("credits") else 0
        for i in range(n_frames):
            if fade_out_n and i >= n_frames - fade_out_n:
                f = max(0.0, (n_frames - 1 - i) / fade_out_n)
                proc_stdin.write((arr * f).astype(np.uint8).tobytes())
            else:
                proc_stdin.write(arr.astype(np.uint8).tobytes())
        return n_frames

    raise ValueError(f"Unknown cut type for pipe: {ctype}")


def _render_video_clip_to_mp4(cut: dict[str, Any], out_mp4: Path, tmp_dir: Path) -> None:
    """Trim an existing QHD MP4 clip, optionally dock a detail plate on the right, and encode at 30 fps."""
    src = _p(cut["src"])
    dur = float(cut["dur"])
    start = float(cut.get("start", 0.0))
    speed = float(cut.get("speed", 1.0))
    detail_path = cut.get("detail")

    ov = G.build_chrome_overlay(cut.get("badge", ""), cut.get("title", ""), cut.get("sub", ""), tag_pill=cut.get("tag"))
    if detail_path is not None:
        # Build dark-slate surround + docked 916x1134 Medwadowski detail card with transparent 1540x1134 video viewport
        frame = Image.new("RGBA", (G.W, G.H), (*G.BG_DARK, 255))
        d_img = G.fit_image_canvas(G.load_image_rgb(str(_p(detail_path))), 916, 1134, mode="contain", bg=(249, 247, 241))
        frame.paste(d_img.convert("RGBA"), (1600, 128))
        dr = ImageDraw.Draw(frame)
        # Cut transparent left video window (44..1584, 128..1262) so live 3D video shines through behind HUD
        dr.rectangle((44, 128, 1583, 1261), fill=(0, 0, 0, 0))
        dr.rectangle((42, 126, 1585, 1263), outline=(*G.BORDER_SUB, 235), width=3)
        dr.rectangle((1598, 126, 2517, 1263), outline=(*G.ACCENT_GOLD, 230), width=3)
        ov = Image.alpha_composite(frame, ov)

    ov_path = tmp_dir / f"{out_mp4.stem}_ov.png"
    ov.save(ov_path)

    src_dur = dur * speed
    if detail_path is not None:
        vfilt = (
            f"[0:v]setpts=(PTS-STARTPTS)/{speed:.4f},fps={FPS},"
            f"scale=2016:1134:flags=lanczos,crop=1540:1134:238:0,"
            f"pad={G.W}:{G.H}:44:128:0x0b0f16[bg];"
            f"[bg][1:v]overlay=0:0:shortest=1,format=yuv420p[out]"
        )
    else:
        vfilt = (
            f"[0:v]setpts=(PTS-STARTPTS)/{speed:.4f},fps={FPS},scale={G.W}:{G.H}:flags=lanczos[bg];"
            f"[bg][1:v]overlay=0:0:shortest=1,format=yuv420p[out]"
        )
    cmd = [
        FFMPEG,
        "-y",
        "-ss",
        f"{start:.3f}",
        "-t",
        f"{src_dur + 0.15:.3f}",
        "-i",
        str(src),
        "-loop",
        "1",
        "-i",
        str(ov_path),
        "-filter_complex",
        vfilt,
        "-map",
        "[out]",
        "-t",
        f"{dur:.6f}",
        "-r",
        str(FPS),
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-crf",
        "17",
        "-pix_fmt",
        "yuv420p",
        "-an",
        str(out_mp4),
    ]
    subprocess.run(cmd, check=True, capture_output=True)


def render_chapter(chapter: dict[str, Any], seg_dir: Path) -> Path:
    """Render one complete chapter (`segments/<ch_id>.mp4`) by encoding & concatenating its cuts."""
    ch_id = str(chapter["id"])
    ch_tmp = seg_dir / f"tmp_{ch_id}"
    ch_tmp.mkdir(parents=True, exist_ok=True)
    out_ch = seg_dir / f"{ch_id}.mp4"

    t0 = time.perf_counter()
    cut_mp4s: list[Path] = []
    cuts = chapter["cuts"]
    idx = 0
    chunk_i = 0
    while idx < len(cuts):
        c = cuts[idx]
        chunk_mp4 = ch_tmp / f"chunk_{chunk_i:02d}.mp4"
        if c["type"] in ("video_clip", "video_with_detail"):
            _render_video_clip_to_mp4(c, chunk_mp4, ch_tmp)
            cut_mp4s.append(chunk_mp4)
            idx += 1
        else:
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
                "pipe:0",
                "-c:v",
                "libx264",
                "-preset",
                "fast",
                "-crf",
                "17",
                "-pix_fmt",
                "yuv420p",
                "-an",
                str(chunk_mp4),
            ]
            proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            assert proc.stdin is not None
            try:
                while idx < len(cuts) and cuts[idx]["type"] not in ("video_clip", "video_with_detail"):
                    _render_cut_to_pipe(cuts[idx], proc.stdin)
                    idx += 1
            finally:
                proc.stdin.close()
            stderr_out = proc.stderr.read().decode("utf-8", errors="replace") if proc.stderr else ""
            rc = proc.wait()
            if rc != 0:
                raise RuntimeError(f"FFmpeg failed on {ch_id} chunk {chunk_i}: {stderr_out[-800:]}")
            cut_mp4s.append(chunk_mp4)
        chunk_i += 1

    list_txt = ch_tmp / "concat.txt"
    list_txt.write_text("\n".join(f"file '{p.resolve()}'" for p in cut_mp4s) + "\n", encoding="utf-8")
    subprocess.run(
        [FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", str(list_txt), "-c", "copy", str(out_ch)],
        check=True,
        capture_output=True,
    )
    print(f"[chapter] {ch_id:26s} ({chapter['duration']:4.1f}s, {len(cuts):2d} cuts) -> {out_ch.name} in {time.perf_counter() - t0:.1f}s")
    return out_ch


def render_thumbnail() -> Path:
    """Build crisp 1280x720 YouTube thumbnail (< 2 MB) from CH06 Cycles skeleton frame."""
    ch06_mp4 = BONES_DIR / "cycles_chapters" / "ch06_bones_of_light_reprise_qhd_video_only.mp4"
    tmp_frame = Path("/tmp/bones_of_light_option1_qhd.png")
    base_img: Image.Image | None = None
    if ch06_mp4.exists():
        try:
            subprocess.run(
                [FFMPEG, "-y", "-ss", "1.5", "-i", str(ch06_mp4), "-vframes", "1", str(tmp_frame)],
                check=True,
                capture_output=True,
            )
            if tmp_frame.exists():
                base_img = G.fit_image_canvas(G.load_image_rgb(str(tmp_frame)), G.W, G.H, mode="cover")
        finally:
            tmp_frame.unlink(missing_ok=True)
    if base_img is None:
        img_l = G.fit_image_canvas(G.load_image_rgb(str(_p(SECTIONS / "sec_02_aa_structure.png"))), G.W, G.H, mode="cover")
        img_r = G.fit_image_canvas(G.load_image_rgb(str(_p(SECTIONS / "sec_01_aa_arch.png"))), G.W, G.H, mode="cover")
        split_x = int(G.W * 0.48)
        base_img = img_l.copy()
        base_img.paste(img_r.crop((split_x, 0, G.W, G.H)), (split_x, 0))

    base = base_img.convert("RGBA")

    scrim = Image.new("RGBA", (G.W, G.H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(scrim)
    for y in range(G.H - 440, G.H):
        a = int(240 * ((y - (G.H - 440)) / 440.0) ** 0.95)
        sd.line((0, y, G.W, y), fill=(8, 11, 16, a))
    sd.rectangle((68, G.H - 254, 84, G.H - 72), fill=(*G.ACCENT_GOLD, 255))
    sd.text((112, G.H - 260), "MOUNT ANGEL ABBEY LIBRARY · STRUCTURAL FRAME", font=G.get_font(G.FONT_MONO_BOLD, 36), fill=(*G.ACCENT_GOLD, 255))
    sd.text((112, G.H - 200), "Bones of Light", font=G.get_font(G.FONT_SANS_BOLD, 116), fill=(255, 255, 255, 255))

    thumb_full = Image.alpha_composite(base, scrim).convert("RGB")
    thumb_out = BONES_DIR / "bones_of_light_thumb.jpg"
    thumb_full.resize((1280, 720), Image.Resampling.LANCZOS).save(thumb_out, quality=92)
    print(f"[thumb] {thumb_out} ({thumb_out.stat().st_size / 1024:.1f} KB)")
    return thumb_out


def render_diagnostic_keyframes(storyboard: list[dict[str, Any]]) -> Path:
    """Render representative diagnostic QHD plates + YouTube thumbnail for visual inspection."""
    diag_dir = BONES_DIR / "frames" / "diagnostics"
    diag_dir.mkdir(parents=True, exist_ok=True)

    plates: list[tuple[str, Image.Image]] = [
        (
            "diag_01_ch01_aa_wipe.png",
            Image.fromarray(
                G.render_wipe_frame_np(
                    np.asarray(G.fit_image_canvas(G.load_image_rgb(str(_p(SECTIONS / "sec_01_aa_arch.png"))), G.W, G.H), dtype=np.uint8),
                    np.asarray(G.fit_image_canvas(G.load_image_rgb(str(_p(SECTIONS / "sec_02_aa_structure.png"))), G.W, G.H), dtype=np.uint8),
                    0.48,
                    "ARCHITECTURAL SECTION A-A",
                    "CONCRETE + STEEL FRAME",
                    G.build_chrome_overlay(
                        "CHAPTER 1 · HILLSIDE & FOUNDATIONS",
                        "Section A-A: Removing the Finishes",
                        "Mount Angel Abbey Library · Hillside drops 30 ft behind the entry",
                        tag_pill="CYCLES SECTION",
                    ),
                )
            ),
        ),
        (
            "diag_02_ch01_foundation_pair.png",
            make_split_pair_custom(
                _p(PROOFS / "33-s2_proof.png"),
                _p(CROPS / "SUB_S2S4.png"),
                "SHEET 33-S2 · FOUNDATION PLAN",
                "BELLED CAISSONS & FOOTINGS",
                "CHAPTER 1 · STRUCTURAL DRAWINGS",
                "Registered Foundation Overlay & Substructure Schedule",
                "Stefan J. Medwadowski, Job No. 340 (1967)",
                left_fit="contain",
                right_fit="contain",
                tag_pill="SHEET 33-S2",
            ),
        ),
        (
            "diag_03_ch02_hcol_pair.png",
            make_split_pair_custom(
                _p(CROPS / "H_COL_L2.png"),
                _p(CAL_PHOTOS / "visit_st12.jpg"),
                "MEDWADOWSKI H-PIER DETAIL",
                "SITE PHOTO · FLAT PLASTER FACE",
                "CHAPTER 2 · FIELD CHECK",
                "On the Middle Floor, Perimeter Piers Are Closed Flat",
                "November 2026 site photograph compared against the structural sheet",
                left_fit="contain",
                right_fit="cover",
                tag_pill="PHOTO CHECK",
            ),
        ),
        (
            "diag_04_ch03_saddle_pair.png",
            make_split_pair_custom(
                _p(CROPS / "D_S16.png"),
                _p(PROOFS / "36-s5_proof.png"),
                "DETAIL D/S16 · 16WF36 SADDLE",
                "SHEET 36-S5 · ROOF FRAMING",
                "CHAPTER 3 · STEEL TRANSFER",
                "Short 16WF36 Saddles Bridge Each Pair of Columns",
                "Seat plates at EL. +139'-10\" pick up the radial fan girders",
                left_fit="contain",
                right_fit="contain",
                tag_pill="16WF36 + 24WF68",
            ),
        ),
        (
            "diag_05_ch04_clash_pair.png",
            make_split_pair_custom(
                _p(STATIC / "renders" / "photo_match_06.png"),
                _p(STATIC / "renders" / "photo_match_08.png"),
                "SHOT 06 · MEZZANINE TO SCOOP",
                "SHOT 08 · CLEAN PLASTER CAVITY",
                "CHAPTER 4 · CLASH AUDIT",
                "Interior Photo Check Caught Three Beams Poking Through",
                "Top chords tightened cleanly back inside the finished roof cavity",
                left_fit="cover",
                right_fit="cover",
                tag_pill="ZERO CLASH",
            ),
        ),
        (
            "diag_06_ch05_canopy_pair.png",
            make_split_pair_custom(
                _p(CROPS / "CANOPY_S18.png"),
                _p(CAL_PHOTOS / "visit_ex10.jpg"),
                "SHEET 49-S18 · ENTRY CANOPY",
                "SITE PHOTO · FOUR STEEL PIPES",
                "CHAPTER 5 · CANOPY AUDIT",
                "Four Slender Pipe Columns Carry a Light Channel Frame",
                "Site photos corrected earlier solid-slab assumptions at the entrance",
                left_fit="contain",
                right_fit="cover",
                tag_pill="49-S18",
            ),
        ),
        (
            "diag_07_ch06_closing_card.png",
            G.make_title_card_frame(
                _p(SECTIONS / "sec_02_aa_structure.png"),
                "MOUNT ANGEL ABBEY LIBRARY",
                "Bones of Light",
                "Interactive 3D structure and original drawings",
                credits_lines=[
                    "phiarchitect.github.io/mount_angel/",
                    "github.com/phiarchitect/mount_angel",
                    "Alvar Aalto & Vernon DeMars · Stefan J. Medwadowski, Structural Engineer (1967)",
                ],
            ),
        ),
    ]

    for fname, im in plates:
        out_p = diag_dir / fname
        im.save(out_p, optimize=True)
        print(f"  [diag] {out_p.name}")

    render_thumbnail()
    return diag_dir


def assemble_master(
    chapter_mp4s: list[Path],
    master_wav: Path,
    out_mp4: Path,
    seg_dir: Path | None = None,
) -> None:
    if seg_dir is None:
        seg_dir = out_mp4.parent / "segments"
    seg_dir.mkdir(parents=True, exist_ok=True)
    concat_txt = seg_dir / "chapters_concat.txt"
    concat_txt.write_text("\n".join(f"file '{p.resolve()}'" for p in chapter_mp4s) + "\n", encoding="utf-8")

    cmd = [
        FFMPEG,
        "-y",
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        str(concat_txt),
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
    ]
    subprocess.run(cmd, check=True, capture_output=True)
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
    print(f"\n[DONE] Assembled {out_mp4} ({out_mp4.stat().st_size / 1e6:.2f} MB)")
    print(json.dumps(info, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(description="Render Mount Angel Bones of Light QHD Documentary.")
    parser.add_argument("--keyframes-only", action="store_true", help="Render diagnostic QHD plates + thumbnail")
    parser.add_argument("--thumb-only", action="store_true", help="Render only bones_of_light_thumb.jpg")
    parser.add_argument("--act", default=None, help="Render specific chapter(s) by id (comma-separated)")
    parser.add_argument("--remux", action="store_true", help="Re-assemble master MP4 from existing chapter segments")
    parser.add_argument(
        "--source",
        choices=("webgl", "cycles"),
        default="webgl",
        help="Chapter video source: local WebGL2 1080p drafts or Runpod Cycles QHD renders",
    )
    parser.add_argument("--out", default=None, help="Override output master MP4 path")
    args = parser.parse_args()

    if args.thumb_only:
        render_thumbnail()
        return

    storyboard = build_storyboard(source=args.source)

    # Audit cut sums against timeline_audio.json when available
    tl_path = BONES_DIR / "timeline_audio.json"
    audio_durations: dict[str, float] = {}
    if tl_path.exists():
        tl_data = json.loads(tl_path.read_text(encoding="utf-8"))
        audio_durations = {str(ch["id"]): float(ch["duration_sec"]) for ch in tl_data.get("chapters", [])}

    for ch in storyboard:
        cut_sum = round(sum(float(c["dur"]) for c in ch["cuts"]), 3)
        if abs(cut_sum - float(ch["duration"])) > 1e-3:
            raise AssertionError(f"Chapter {ch['id']} cuts sum to {cut_sum}s != {ch['duration']}s")
        if ch["id"] in audio_durations and abs(audio_durations[ch["id"]] - float(ch["duration"])) > 1e-3:
            raise AssertionError(
                f"Chapter {ch['id']} duration {ch['duration']}s != timeline_audio.json {audio_durations[ch['id']]}s"
            )

    if args.keyframes_only:
        render_diagnostic_keyframes(storyboard)
        return

    seg_dir = BONES_DIR / ("segments_cycles" if args.source == "cycles" else "segments")
    seg_dir.mkdir(parents=True, exist_ok=True)
    ch_filter = {a.strip() for a in args.act.split(",") if a.strip()} if args.act else None
    ch_mp4s: list[Path] = []
    for ch in storyboard:
        seg_mp4 = seg_dir / f"{ch['id']}.mp4"
        if ch_filter and ch["id"] not in ch_filter:
            ch_mp4s.append(seg_mp4)
            continue
        if args.remux and not ch_filter and seg_mp4.exists() and seg_mp4.stat().st_size > 1024:
            ch_mp4s.append(seg_mp4)
            continue
        ch_mp4s.append(render_chapter(ch, seg_dir))

    if not args.act or args.remux:
        master_wav = _p(BONES_DIR / "bones_of_light_master.wav")
        default_out = (
            BONES_DIR / "mount_angel_bones_of_light_cycles_qhd.mp4"
            if args.source == "cycles"
            else BONES_DIR / "mount_angel_bones_of_light_qhd.mp4"
        )
        out_mp4 = Path(args.out) if args.out else default_out
        assemble_master(ch_mp4s, master_wav, out_mp4, seg_dir=seg_dir)


if __name__ == "__main__":
    main()
