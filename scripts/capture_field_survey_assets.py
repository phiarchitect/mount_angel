#!/usr/bin/env python3
"""Capture full screenshots of the interactive ``photo_map.html`` workbench AND
fresh WebGL2 studio renders of the new interior/exterior model features into
``docs/field-survey/`` for ``docs/field-survey.html``.

Usage::

    uv run --offline --no-project --with pillow python3 scripts/capture_field_survey_assets.py
    uv run --offline --no-project --with pillow python3 scripts/capture_field_survey_assets.py --only map
    uv run --offline --no-project --with pillow python3 scripts/capture_field_survey_assets.py --only 3d
"""

from __future__ import annotations

import argparse
import functools
import http.server
import socketserver
import subprocess
import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from capture_studio_renders import expected_scene_urls, find_browser_bin

REPO_ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = REPO_ROOT / "docs"
OUT_DIR = DOCS_DIR / "field-survey"

PHOTO_MAP_SHOTS = [
    (
        "photo_map_level3.png",
        "/references/photos/2026-11-20_visit/photo_map.html?plan=level3&station=RF-05&allcones=1",
        1680,
        1020,
    ),
    (
        "photo_map_level2_mezz.png",
        "/references/photos/2026-11-20_visit/photo_map.html?plan=level2_mezz&station=ST-16&allcones=1",
        1680,
        1020,
    ),
    (
        "photo_map_exterior.png",
        "/references/photos/2026-11-20_visit/photo_map.html?plan=exterior&station=EX-10&allcones=1",
        1680,
        1020,
    ),
    (
        "photo_map_drawing_lightbox.png",
        "/references/photos/2026-11-20_visit/photo_map.html?plan=level3&station=CD-04&sheet=27-a26",
        1680,
        1020,
    ),
]

RENDER_3D_SHOTS = [
    ("canopy_vestibule", "render_01_canopy_vestibule.png"),
    ("lobby_coat_screen", "render_02_lobby_coat_screen.png"),
    ("auditorium_interior", "render_03_auditorium_interior.png"),
    ("entry_control_counter", "render_04_entry_control_counter.png"),
    ("modular_bookcases_l3", "render_05_modular_bookcases_l3.png"),
    ("level2_stacks_cutaway", "render_06_level2_stacks_cutaway.png"),
    ("reference_wavy_wall", "render_07_reference_wavy_wall.png"),
    ("front_offices_cutaway", "render_08_front_offices_cutaway.png"),
]


def _capture_url(
    browser_bin: str,
    url: str,
    out_file: Path,
    width: int,
    height: int,
    budget_ms: int,
) -> bool:
    from PIL import Image

    cmd = [
        browser_bin,
        "--headless=new",
        "--hide-scrollbars",
        "--no-sandbox",
        "--enable-webgl",
        "--ignore-gpu-blocklist",
        "--use-gl=angle",
        "--use-angle=swiftshader",
        f"--window-size={width},{height + 80}",
        f"--virtual-time-budget={budget_ms}",
        f"--screenshot={out_file}",
        url,
    ]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
    if not out_file.is_file():
        return False
    try:
        with Image.open(out_file) as im:
            if im.size != (width, height):
                im.crop((0, 0, width, height)).save(out_file)
    except OSError as err:
        print(f"Warning: could not crop {out_file.name}: {err}", file=sys.stderr)
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--only", choices=("all", "map", "3d"), default="all")
    parser.add_argument("--filter", nargs="*", default=None, help="Optional filename/cam substrings")
    parser.add_argument("--budget", type=int, default=14000)
    parser.add_argument("--retries", type=int, default=3)
    args = parser.parse_args()

    browser_bin = find_browser_bin()
    if not browser_bin:
        print("No headless Chromium binary found.", file=sys.stderr)
        return 1

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    required_scene_urls = {f"/docs{u}" for u in expected_scene_urls(DOCS_DIR)}
    served: list[str] = []

    class TrackingHandler(http.server.SimpleHTTPRequestHandler):
        def log_message(self, format: str, *args) -> None:
            pass

        def do_GET(self) -> None:
            super().do_GET()
            served.append(self.path.split("?", 1)[0])

    class QuietTCPServer(socketserver.ThreadingTCPServer):
        allow_reuse_address = True
        daemon_threads = True

        def handle_error(self, request, client_address) -> None:
            pass

    handler = functools.partial(TrackingHandler, directory=str(REPO_ROOT))
    failures: list[str] = []

    with QuietTCPServer(("127.0.0.1", 0), handler) as httpd:
        port = httpd.server_address[1]
        threading.Thread(target=httpd.serve_forever, daemon=True).start()

        if args.only in ("all", "map"):
            for fname, path_q, w, h in PHOTO_MAP_SHOTS:
                if args.filter and not any(f in fname for f in args.filter):
                    continue
                out_file = OUT_DIR / fname
                url = f"http://127.0.0.1:{port}{path_q}"
                served.clear()
                ok = _capture_url(browser_bin, url, out_file, w, h, budget_ms=6000)
                print(f"[{'OK' if ok else 'FAIL'}] {fname} ({len(served)} requests)")
                if not ok:
                    failures.append(fname)

        if args.only in ("all", "3d"):
            w3d, h3d = 1920, 1080
            for cam_key, fname in RENDER_3D_SHOTS:
                if args.filter and not any(f in fname or f in cam_key for f in args.filter):
                    continue
                out_file = OUT_DIR / fname
                url = f"http://127.0.0.1:{port}/docs/library-3d.html?cam={cam_key}&studio=1&hud=0"
                ok = False
                for attempt in range(1, args.retries + 1):
                    served.clear()
                    budget = args.budget * attempt
                    if _capture_url(browser_bin, url, out_file, w3d, h3d, budget) and required_scene_urls.issubset(served):
                        ok = True
                        break
                    print(f"  retry {attempt}/{args.retries} for {fname} (served {len(served)} reqs)...")
                print(f"[{'OK' if ok else 'FAIL'}] {fname} (cam={cam_key})")
                if not ok:
                    failures.append(fname)

        httpd.shutdown()

    if failures:
        print(f"Failed captures: {', '.join(failures)}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
