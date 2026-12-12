#!/usr/bin/env python3
"""
Capture calibrated photo-comparison renders (`docs/renders/photo_match_01..08.png`, no 04)
from `docs/library-3d.html` at exact archival photograph aspect ratios, with optional
50/50 onion-skin + wipe diagnostic overlays.

Usage:
  uv run --offline --no-project --with pillow python3 scripts/capture_photo_matches.py
  uv run --offline --no-project --with pillow python3 scripts/capture_photo_matches.py --shot 1 --overlay-dir /tmp/overlays
"""

from __future__ import annotations

import argparse
import functools
import http.server
import json
import math
import shutil
import socketserver
import subprocess
import threading
import time
import urllib.parse
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = REPO_ROOT / "docs"
RENDERS_DIR = REPO_ROOT / "docsrc" / "_static" / "renders"
SHOTS_JSON = REPO_ROOT / "docsrc" / "_extra" / "photo_match_shots.json"


def load_photo_match_shots(shots_json: Path = SHOTS_JSON) -> list[dict]:
    """Load canonical calibrated photo-match shot specifications from disk."""
    raw = json.loads(shots_json.read_text(encoding="utf-8"))
    out: list[dict] = []
    for item in raw:
        entry = dict(item)
        p = str(entry.get("photo", "")).removeprefix("_static/")
        entry["photo"] = p
        out.append(entry)
    return out


PHOTO_MATCH_SHOTS = load_photo_match_shots()


def fmt_ft_in(metres: float) -> str:
    sign = "+" if metres >= 0 else "-"
    total_in = round(abs(metres) / 0.0254)
    ft, inch = divmod(total_in, 12)
    return f"{sign}{ft}'-{inch}\""


def compute_eye(s: dict) -> tuple[float, float, float]:
    cp, sp = math.cos(s["pitch"]), math.sin(s["pitch"])
    ex = s["tx"] + s["dist"] * cp * math.cos(s["yaw"])
    ey = s["ty"] + s["dist"] * cp * math.sin(s["yaw"])
    ez = s["tz"] + s["dist"] * sp
    return ex, ey, ez


def build_webgl_href(s: dict, include_wh: bool = False) -> str:
    q: dict[str, str | int | float] = {
        "tx": s["tx"],
        "ty": s["ty"],
        "tz": s["tz"],
        "yaw": s["yaw"],
        "pitch": s["pitch"],
        "dist": s["dist"],
        "fov": s["fov"],
    }
    if abs(s.get("shiftx", 0.0)) > 1e-6:
        q["shiftx"] = s["shiftx"]
    if abs(s.get("shifty", 0.0)) > 1e-6:
        q["shifty"] = s["shifty"]
    q["doy"] = s["doy"]
    q["hour"] = s["hour"]
    q["studio"] = 1
    if include_wh:
        q["embed"] = 1
        q["hud"] = 0
        q["_ts"] = int(time.time())
        w, h = _capture_dimensions(s)
        q["w"] = w
        q["h"] = h
    if s.get("hide"):
        q["hide"] = s["hide"]
    return "library-3d.html?" + urllib.parse.urlencode(q)


def _capture_dimensions(s: dict, scale: float = 1.0) -> tuple[int, int]:
    w = int(s.get("cycles_width") or min(1600, s["width"]))
    h = int(s.get("cycles_height") or round(s["height"] * (w / max(1, s["width"]))))
    return max(64, round(w * scale / 2.0) * 2), max(64, round(h * scale / 2.0) * 2)


def find_browser_bin() -> str | None:
    browser_bin = (
        shutil.which("google-chrome")
        or shutil.which("google-chrome-stable")
        or shutil.which("chromium")
        or shutil.which("chromium-browser")
    )
    if not browser_bin:
        pw_root = Path.home() / ".cache" / "ms-playwright"
        if pw_root.is_dir():
            for candidate in sorted(pw_root.glob("chromium-*/chrome-linux*/chrome"), reverse=True):
                return str(candidate)
    return browser_bin


def format_shot_tag(shot_id: int | str) -> str:
    return f"{shot_id:02d}" if isinstance(shot_id, int) else str(shot_id)


def capture_shots(
    selected_shots: list[str] | None = None,
    overlay_dir: Path | None = None,
    out_dir: Path = RENDERS_DIR,
    scale: float = 1.0,
):
    from PIL import Image

    browser_bin = find_browser_bin()
    if not browser_bin:
        raise RuntimeError("No headless Chromium binary found.")

    out_dir.mkdir(parents=True, exist_ok=True)
    if overlay_dir is not None:
        overlay_dir.mkdir(parents=True, exist_ok=True)

    sel_norm = {str(x).lstrip("0") or "0" for x in selected_shots} if selected_shots else set()

    class QuietHandler(http.server.SimpleHTTPRequestHandler):
        def log_message(self, format: str, *args) -> None:
            pass

    handler = functools.partial(QuietHandler, directory=str(DOCS_DIR))

    class QuietTCPServer(socketserver.ThreadingTCPServer):
        allow_reuse_address = True
        daemon_threads = True

    with QuietTCPServer(("127.0.0.1", 0), handler) as httpd:
        port = httpd.server_address[1]
        threading.Thread(target=httpd.serve_forever, daemon=True).start()

        for s in PHOTO_MATCH_SHOTS:
            sid_str = str(s["shot"]).lstrip("0") or "0"
            if sel_norm and sid_str not in sel_norm and str(s.get("id", "")) not in selected_shots:
                continue

            tag = format_shot_tag(s["shot"])
            w, h = _capture_dimensions(s, scale=scale)
            out_file = out_dir / Path(s["render"]).name
            s_scaled = dict(s, cycles_width=w, cycles_height=h)
            rel_url = build_webgl_href(s_scaled, include_wh=True)
            url = f"http://127.0.0.1:{port}/{rel_url}"

            cmd = [
                browser_bin,
                "--headless=new",
                "--hide-scrollbars",
                "--no-sandbox",
                "--enable-webgl",
                "--ignore-gpu-blocklist",
                "--use-gl=angle",
                "--use-angle=swiftshader",
                f"--window-size={w},{h + 160}",
                "--virtual-time-budget=8000",
                f"--screenshot={out_file}",
                url,
            ]
            subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)

            with Image.open(out_file) as im:
                if im.size != (w, h):
                    im.crop((0, 0, w, h)).save(out_file)

            ex, ey, ez = compute_eye(s)
            print(
                f"[Shot {tag}] {out_file.relative_to(REPO_ROOT)} ({w}x{h}) | "
                f"Eye=({ex:+.1f}, {ey:+.1f}, {ez:+.1f} m) [{fmt_ft_in(ex)}, {fmt_ft_in(ey)}, {fmt_ft_in(ez)}] | "
                f"FOV={s['fov']}° dist={s['dist']}m"
            )
            print(f"          WebGL: {build_webgl_href(s, include_wh=False)}")

            if overlay_dir is not None:
                photo_path = DOCS_DIR / "_static" / s["photo"]
                if not photo_path.is_file():
                    photo_path = DOCS_DIR / s["photo"]
                if photo_path.is_file():
                    p_im = Image.open(photo_path).convert("RGBA").resize((w, h), Image.Resampling.LANCZOS)
                    r_im = Image.open(out_file).convert("RGBA")
                    blend = Image.blend(p_im, r_im, 0.50)
                    blend_path = overlay_dir / f"shot_{tag}_onion.png"
                    blend.save(blend_path)
                    print(f"          Onion: {blend_path}")

        httpd.shutdown()


def main():
    parser = argparse.ArgumentParser(description="Capture calibrated photo-match renders")
    parser.add_argument("--shot", type=str, action="append", help="Capture specific shot ID(s) e.g. 1, 3, CD-13")
    parser.add_argument("--out-dir", type=Path, default=RENDERS_DIR, help="Output directory (default: docsrc/_static/renders)")
    parser.add_argument("--scale", type=float, default=1.0, help="Resolution scale factor (default: 1.0)")
    parser.add_argument("--overlay-dir", type=Path, help="Optional directory to write 50/50 onion-skin overlays")
    args = parser.parse_args()
    capture_shots(args.shot, args.overlay_dir, out_dir=args.out_dir, scale=args.scale)


if __name__ == "__main__":
    main()
