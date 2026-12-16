#!/usr/bin/env python3
"""
Automated Headless Google Colab L4 GPU Dispatch & Broad-Site Bundle Manager
for Alvar Aalto's Mount Angel Abbey Library (Phase 2 Broad-Site LiDAR + v1.0 Legacy).

Leverages Google Colab Pro+/Ultra NVIDIA L4 GPUs (~2.73 CU/hr, 24 GB VRAM, OptiX RT cores)
with Google Drive (`gdrive:PHOTON-MEDIA/mountangel_colab`) as the shared durable staging
and output transport.

Subcommands:
  pack              Build self-contained `mountangel_broad_site_bundle.tar.gz` (~25-35 MB).
  generate-notebook Emit `scripts/colab_render_broad_site.ipynb` (supports lookdev & video).
  push              Sync bundle + notebook to `gdrive:PHOTON-MEDIA/mountangel_colab/`.
  dispatch          Run a broad-site render job headlessly via Colab CLI/MCP (or print one-time auth setup).
  pull              Pull completed renders/MP4s back from Google Drive via `rclone`.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import tarfile
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_BUNDLE_OUT = REPO_ROOT / "renders_blender" / "mountangel_broad_site_bundle.tar.gz"
DEFAULT_NOTEBOOK_OUT = REPO_ROOT / "scripts" / "colab_render_broad_site.ipynb"
DEFAULT_GDRIVE_REMOTE = "gdrive:PHOTON-MEDIA/mountangel_colab"

# Curated minimal tree needed by Blender 5.2 Cycles on Colab L4 (both legacy & broad_lidar modes)
BUNDLE_PATHS: tuple[str, ...] = (
    "assets/cascade_horizon_band.png",
    "docs/overlays/library_3d_scene.json",
    "docs/overlays/section_match_scoop_18a18.png",
    "docs/overlays/scene",
    "docsrc/_extra/photo_match_shots.json",
    "broad_site/__init__.py",
    "broad_site/geodesy.py",
    "broad_site/render_lookdev_plate.py",
    "broad_site/scene",
    "ingetrazo_3d/__init__.py",
    "ingetrazo_3d/components",
    "src/phiarchitect/mountangel",
    "scripts/materials_pbr.py",
    "scripts/capture_photo_matches.py",
    "scripts/render_blender_cycles.py",
    "scripts/render_blender_photo_matches.py",
    "scripts/render_blender_sections.py",
    "scripts/render_blender_video.py",
    "scripts/blender_section_fx.py",
    "scripts/blender_unfolding_fx.py",
    "videos/bones_of_light",
    "videos/unfolding_blender",
)

SKIP_SUFFIXES = (".mp4", ".wav", ".mid", ".blend", ".blend1", ".pyc", ".log")
SKIP_DIRS = {"__pycache__", "frames", "broad_site_frames", "test_frames", ".tts_cache", "clips"}


def _should_skip(rel_path: Path) -> bool:
    if any(part in SKIP_DIRS for part in rel_path.parts):
        return True
    return rel_path.suffix.lower() in SKIP_SUFFIXES


def pack_bundle(out_tar: Path = DEFAULT_BUNDLE_OUT) -> Path:
    """Package lean, self-contained broad-site + legacy Blender Cycles render bundle."""
    broad_manifest = REPO_ROOT / "broad_site" / "scene" / "broad_site_manifest.json"
    if not broad_manifest.is_file():
        raise FileNotFoundError(
            f"Missing compiled broad-site bundle at {broad_manifest}. "
            "Run `broad_site/build_broad_site.py` before packing."
        )

    out_tar.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    n_files = 0
    with tarfile.open(out_tar, "w:gz", compresslevel=6) as tf:
        for rel_str in BUNDLE_PATHS:
            src = REPO_ROOT / rel_str
            if not src.exists():
                print(f"[warn] Skipping missing path: {rel_str}")
                continue
            if src.is_file():
                tf.add(src, arcname=rel_str)
                n_files += 1
            else:
                for p in sorted(src.rglob("*")):
                    if not p.is_file():
                        continue
                    rel = p.relative_to(REPO_ROOT)
                    if _should_skip(rel):
                        continue
                    tf.add(p, arcname=str(rel))
                    n_files += 1

    mb = out_tar.stat().st_size / (1024 * 1024)
    print(f"[pack] {out_tar} ({n_files} files, {mb:.2f} MB) in {time.perf_counter() - t0:.2f}s")
    return out_tar


def build_colab_notebook(
    *,
    job_mode: str = "scene00_broad",
    site_mode: str = "broad_lidar",
    clip_name: str = "scene00_dawn_arrival",
    motion_file: str = "motion_broad_site.json",
    shard: str = "1_of_3",
    samples: int = 48,
    width: int = 2560,
    height: int = 1440,
    stride: int = 1,
    gpu_type: str = "G4",
) -> dict:
    """Construct nbformat 4.5 Colab G4/L4 OptiX notebook for broad-site lookdev or sharded QHD video."""
    cells = [
        {
            "cell_type": "markdown",
            "metadata": {},
            "source": [
                "# Mount Angel Broad-Site GIS/LiDAR — Blender 5.2 Cycles OptiX (Colab L4 Parallel Lanes)\n",
                "\n",
                (
                    "Zero-touch automated renderer for Phase 2 (`--site-mode broad_lidar`, 1 m DOGAMI LiDAR Butte + "
                    "18 km seamless Willamette Valley Apron + 29 buildings + 1,039 3-ring trees + upgraded PBR + "
                    "anti-flicker Cycles temporal profile) and v1.0 legacy (`--site-mode legacy`).\n"
                ),
                "\n",
                (
                    "**Parallel L4 Sharding**: Open 3 tabs with `SHARD = '1_of_3'`, `'2_of_3'`, `'3_of_3'` to render "
                    "all 1,201 QHD frames of Scene 00 Broad-Site (`40.0 s @ 30 fps`) in ~55 minutes total! "
                    "Frames sync incrementally straight to `MyDrive/PHOTON-MEDIA/mountangel_colab/renders/`."
                ),
            ],
        },
        {
            "cell_type": "code",
            "execution_count": None,
            "metadata": {},
            "outputs": [],
            "source": [
                "#@title 1. Fast GPU Tier Guard (L4+ Required) & Zero-Popup Drive Auth (`RCLONE_CONF_B64`)\n",
                "MIN_GPU_TIER = 'L4' #@param ['L4', 'G4_OR_A100', 'ANY']\n",
                "AUTO_UNASSIGN_IF_BELOW = True #@param {type:'boolean'}\n",
                "\n",
                "import base64, re, shutil, subprocess, time\n",
                "from pathlib import Path\n",
                "\n",
                "print(subprocess.check_output(['nvidia-smi', '--query-gpu=name,memory.total,driver_version', '--format=csv'], text=True))\n",
                "GPU_INFO = subprocess.check_output(['nvidia-smi', '--query-gpu=name,memory.total', '--format=csv,noheader'], text=True).strip()\n",
                "_g_up = GPU_INFO.upper()\n",
                "if any(k in _g_up for k in ('A100', 'H100', 'L40', 'RTX', 'G4', 'BLACKWELL', 'B200')):\n",
                "    _gpu_rank = 2\n",
                "elif re.search(r'\\bL4\\b', _g_up):\n",
                "    _gpu_rank = 1\n",
                "else:\n",
                "    _gpu_rank = 0\n",
                "_min_rank = {'ANY': 0, 'L4': 1, 'G4_OR_A100': 2}[MIN_GPU_TIER]\n",
                "if _gpu_rank < _min_rank:\n",
                "    print(f\"[GPU_REJECT] Allocated '{GPU_INFO}' (tier={_gpu_rank}) is below MIN_GPU_TIER='{MIN_GPU_TIER}'. Halting before Drive auth / Blender install.\", flush=True)\n",
                "    if AUTO_UNASSIGN_IF_BELOW:\n",
                "        print('[GPU_REJECT] Calling google.colab.runtime.unassign() to release weak GPU immediately...', flush=True)\n",
                "        try:\n",
                "            from google.colab import runtime\n",
                "            runtime.unassign()\n",
                "        except Exception as _exc:\n",
                "            print(f'[GPU_REJECT] runtime.unassign() note: {_exc}', flush=True)\n",
                "        time.sleep(1.0)\n",
                "    raise RuntimeError(f'[GPU_REJECT] {GPU_INFO} < {MIN_GPU_TIER}')\n",
                "print(f\"[GPU_OK] Allocated '{GPU_INFO}' (tier={_gpu_rank}) meets MIN_GPU_TIER='{MIN_GPU_TIER}' — proceeding to Drive auth.\", flush=True)\n",
                "\n",
                "REMOTE_BASE = 'gdrive:PHOTON-MEDIA/mountangel_colab'\n",
                "REMOTE_RENDERS = f'{REMOTE_BASE}/renders'\n",
                "STORAGE_MODE = 'rclone'\n",
                "BUNDLE_LOCAL = Path('/content/mountangel_broad_site_bundle.tar.gz')\n",
                "\n",
                "def _load_rclone_secret() -> str | None:\n",
                "    try:\n",
                "        from google.colab import userdata\n",
                "    except Exception:\n",
                "        return None\n",
                "    for key, is_b64 in (('RCLONE_CONF_B64', True), ('RCLONE_CONF', False)):\n",
                "        try:\n",
                "            val = userdata.get(key)\n",
                "        except Exception:\n",
                "            val = None\n",
                "        if val and val.strip():\n",
                "            return base64.b64decode(val.strip()).decode('utf-8') if is_b64 else val\n",
                "    return None\n",
                "\n",
                "rclone_cfg_txt = _load_rclone_secret()\n",
                "if rclone_cfg_txt:\n",
                "    if shutil.which('rclone') is None:\n",
                "        subprocess.run(['bash', '-c', 'apt-get update -qq && apt-get install -y -qq rclone'], check=True)\n",
                "    cfg_path = Path('/root/.config/rclone/rclone.conf')\n",
                "    cfg_path.parent.mkdir(parents=True, exist_ok=True)\n",
                "    cfg_path.write_text(rclone_cfg_txt, encoding='utf-8')\n",
                "    cfg_path.chmod(0o600)\n",
                "    out_ls = subprocess.check_output(['rclone', 'lsf', f'{REMOTE_BASE}/mountangel_broad_site_bundle.tar.gz'], text=True).strip()\n",
                "    assert out_ls, f'Bundle not found on {REMOTE_BASE}'\n",
                "    print(f'[auth] Permanent rclone secret active (zero OAuth popups!) -> {REMOTE_BASE}/{out_ls}')\n",
                "else:\n",
                "    from google.colab import drive\n",
                "    STORAGE_MODE = 'drive_fuse'\n",
                "    drive.mount('/content/drive', force_remount=False)\n",
                "    DRIVE_BASE = Path('/content/drive/MyDrive/PHOTON-MEDIA/mountangel_colab')\n",
                "    DRIVE_RENDERS = DRIVE_BASE / 'renders'\n",
                "    DRIVE_RENDERS.mkdir(parents=True, exist_ok=True)\n",
                "    BUNDLE_PATH = DRIVE_BASE / 'mountangel_broad_site_bundle.tar.gz'\n",
                "    assert BUNDLE_PATH.exists(), f'Bundle not found: {BUNDLE_PATH}'\n",
                "    print(f'[auth] Drive FUSE mounted -> {BUNDLE_PATH} ({BUNDLE_PATH.stat().st_size / 1e6:.2f} MB)')\n",
            ],
        },
        {
            "cell_type": "code",
            "execution_count": None,
            "metadata": {},
            "outputs": [],
            "source": [
                "#@title 2. Install Headless Blender 5.2.2 LTS & ffmpeg (~35s)\n",
                "import subprocess\n",
                "from pathlib import Path\n",
                "\n",
                "BLENDER_BIN = Path('/usr/local/bin/blender-5.2')\n",
                "if not BLENDER_BIN.exists():\n",
                "    subprocess.run([\n",
                "        'bash', '-c',\n",
                "        'set -euo pipefail; '\n",
                "        'apt-get update -qq && apt-get install -y -qq --no-install-recommends '\n",
                "        'libx11-6 libxxf86vm1 libxfixes3 libxi6 libxrender1 libgl1 libxkbcommon0 libsm6 libice6 ffmpeg; '\n",
                "        'curl -fSL https://download.blender.org/release/Blender5.2/blender-5.2.2-linux-x64.tar.xz -o /tmp/blender.tar.xz; '\n",
                "        'mkdir -p /opt/blender-5.2 && tar -xf /tmp/blender.tar.xz --strip-components=1 -C /opt/blender-5.2; '\n",
                "        'ln -sf /opt/blender-5.2/blender /usr/local/bin/blender-5.2 && rm -f /tmp/blender.tar.xz'\n",
                "    ], check=True)\n",
                "print(subprocess.check_output(['blender-5.2', '--version'], text=True))\n",
            ],
        },
        {
            "cell_type": "code",
            "execution_count": None,
            "metadata": {},
            "outputs": [],
            "source": [
                "#@title 3. Pull & Unpack Broad-Site Bundle to Fast Local NVMe (/content/mountangel)\n",
                "import shutil, subprocess, tarfile\n",
                "from pathlib import Path\n",
                "\n",
                "LOCAL_REPO = Path('/content/mountangel')\n",
                "if LOCAL_REPO.exists():\n",
                "    shutil.rmtree(LOCAL_REPO)\n",
                "LOCAL_REPO.mkdir(parents=True, exist_ok=True)\n",
                "if STORAGE_MODE == 'rclone':\n",
                "    subprocess.run(['rclone', 'copyto', f'{REMOTE_BASE}/mountangel_broad_site_bundle.tar.gz', str(BUNDLE_LOCAL)], check=True)\n",
                "    src_tar = BUNDLE_LOCAL\n",
                "else:\n",
                "    src_tar = BUNDLE_PATH\n",
                "with tarfile.open(src_tar, 'r:gz') as tf:\n",
                "    tf.extractall(LOCAL_REPO)\n",
                "print('Bundle unpacked:', src_tar.stat().st_size / 1e6, 'MB')\n",
                "print('Broad-site manifest ready:', (LOCAL_REPO / 'broad_site/scene/broad_site_manifest.json').exists())\n",
            ],
        },
        {
            "cell_type": "code",
            "execution_count": None,
            "metadata": {},
            "outputs": [],
            "source": [
                "#@title 4. Run Parallel Broad-Site Cycles OptiX Render Shard & Auto-Encode When Complete\n",
                f"JOB_MODE = {job_mode!r} #@param ['bones_part1', 'bones_part2', 'bones_part3', 'scene00_broad', 'scene01_broad', 'scene02_broad', 'scene03_broad', 'scene04_broad', 'scene05_broad', 'scene06_broad', 'broll01_broad', 'broll02_broad', 'broll03_broad', 'broll04_broad', 'broll05_broad', 'broll06_broad', 'broll07_broad', 'lookdev_6shot', 'photo_matches_broad', 'sections_6shot', 'custom_video']\n",
                f"SHARD = {shard!r} #@param ['all', '1_of_2', '2_of_2', '1_of_3', '2_of_3', '3_of_3', '1_of_4', '2_of_4', '3_of_4', '4_of_4']\n",
                f"SITE_MODE = {site_mode!r} #@param ['broad_lidar', 'legacy']\n",
                f"CLIP_NAME = {clip_name!r} #@param {{type:'string'}}\n",
                f"MOTION_FILE = {motion_file!r} #@param {{type:'string'}}\n",
                f"WIDTH = {width} #@param {{type:'integer'}}\n",
                f"HEIGHT = {height} #@param {{type:'integer'}}\n",
                f"SAMPLES = {samples} #@param {{type:'integer'}}\n",
                f"STRIDE = {stride} #@param {{type:'integer'}}\n",
                "FRAME_START_OVERRIDE = 0 #@param {type:'integer'}\n",
                "FRAME_END_OVERRIDE = 0 #@param {type:'integer'}\n",
                "AUTO_ENCODE_IF_COMPLETE = True #@param {type:'boolean'}\n",
                "\n",
                "import json, math, re, shutil, subprocess, time\n",
                "from pathlib import Path\n",
                "\n",
                "BONES_PARTS = {\n",
                "    'bones_part1': ['ch01_horizontal_split', 'ch02_hillside_concrete'],\n",
                "    'bones_part2': ['ch03_transfer_saddles', 'ch04_scoop_and_ring'],\n",
                "    'bones_part3': ['ch05_auditorium_and_canopy', 'ch06_bones_of_light_reprise'],\n",
                "}\n",
                "    'scene00_broad': ('scene00_dawn_arrival', 'motion_broad_site.json'),\n",
                "    'scene01_broad': ('scene01_entrance', 'motion.json'),\n",
                "    'scene02_broad': ('scene02_unfolding_genesis', 'motion.json'),\n",
                "    'scene03_broad': ('scene03_section_longitudinal', 'motion.json'),\n",
                "    'scene04_broad': ('scene04_sundome_transverse', 'motion.json'),\n",
                "    'scene05_broad': ('scene05_auditorium', 'motion.json'),\n",
                "    'scene06_broad': ('scene06_dusk_epilogue', 'motion.json'),\n",
                "    'broll01_broad': ('broll01_door_handle', 'motion.json'),\n",
                "    'broll02_broad': ('broll02_floating_mezz_desk', 'motion.json'),\n",
                "    'broll03_broad': ('broll03_light_fixtures', 'motion.json'),\n",
                "    'broll04_broad': ('broll04_slatted_ceiling', 'motion.json'),\n",
                "    'broll05_broad': ('broll05_bookcases_stacks', 'motion.json'),\n",
                "    'broll06_broad': ('broll06_lobby_fixtures_screen', 'motion.json'),\n",
                "    'broll07_broad': ('broll07_control_and_louvers', 'motion.json'),\n",
                "}\n",
                "\n",
                "def _sync_up(local_dir: Path, rel_remote: str, check: bool = False, overwrite: bool = False) -> None:\n",
                "    if STORAGE_MODE == 'rclone':\n",
                "        cmd = ['rclone', 'copy', str(local_dir), f'{REMOTE_RENDERS}/{rel_remote}', '--transfers', '8', '--checkers', '16']\n",
                "        if not overwrite:\n",
                "            cmd.extend(['--ignore-existing', '--min-size', '4k'])\n",
                "        subprocess.run(cmd, check=check)\n",
                "    else:\n",
                "        dst = DRIVE_RENDERS / rel_remote\n",
                "        dst.mkdir(parents=True, exist_ok=True)\n",
                "        cmd = ['rsync', '-a']\n",
                "        if not overwrite:\n",
                "            cmd.extend(['--ignore-existing', '--min-size=4096'])\n",
                "        cmd.extend([f'{local_dir}/', f'{dst}/'])\n",
                "        subprocess.run(cmd, check=check)\n",
                "\n",
                "def _sync_down(rel_remote: str, local_dir: Path) -> None:\n",
                "    local_dir.mkdir(parents=True, exist_ok=True)\n",
                "    if STORAGE_MODE == 'rclone':\n",
                "        subprocess.run([\n",
                "            'rclone', 'copy', f'{REMOTE_RENDERS}/{rel_remote}', str(local_dir),\n",
                "            '--ignore-existing', '--transfers', '16', '--checkers', '16',\n",
                "        ], check=False)\n",
                "    else:\n",
                "        src = DRIVE_RENDERS / rel_remote\n",
                "        if src.exists():\n",
                "            subprocess.run(['rsync', '-a', '--ignore-existing', f'{src}/', f'{local_dir}/'], check=False)\n",
                "\n",
                "def _list_remote_frames(rel_remote: str) -> set[int]:\n",
                "    if STORAGE_MODE == 'rclone':\n",
                "        res = subprocess.run(['rclone', 'lsf', f'{REMOTE_RENDERS}/{rel_remote}'], capture_output=True, text=True, check=False)\n",
                "        txt = res.stdout if res.returncode == 0 else ''\n",
                "        return {int(m) for m in re.findall(r'frame_(\\d{4})\\.png', txt)}\n",
                "    src = DRIVE_RENDERS / rel_remote\n",
                "    if not src.exists():\n",
                "        return set()\n",
                "    return {int(m.group(1)) for p in src.glob('frame_*.png') if (m := re.search(r'frame_(\\d{4})\\.png', p.name))}\n",
                "\n",
                "t0 = time.perf_counter()\n",
                "if JOB_MODE == 'lookdev_6shot':\n",
                "    out_local = Path('/content/renders_blender/broad_site_lookdev_qhd')\n",
                "    out_local.mkdir(parents=True, exist_ok=True)\n",
                "    cmd = [\n",
                "        'blender-5.2', '--background', '--python-exit-code', '1',\n",
                "        '--python', str(LOCAL_REPO / 'broad_site' / 'render_lookdev_plate.py'), '--',\n",
                "        '--verify-legacy', '--shots', '1,2,3,4,5,6',\n",
                "        '--device', 'optix', '--width', str(WIDTH), '--height', str(HEIGHT),\n",
                "        '--samples', str(SAMPLES), '--trees', 'hero', '--out-dir', str(out_local),\n",
                "    ]\n",
                "    subprocess.run(cmd, check=True)\n",
                "    _sync_up(out_local, 'broad_site_lookdev_qhd', check=True)\n",
                "elif JOB_MODE == 'photo_matches_broad':\n",
                "    out_local = Path('/content/renders_blender/photo_matches_broad')\n",
                "    out_local.mkdir(parents=True, exist_ok=True)\n",
                "    cmd = [\n",
                "        'blender-5.2', '--background', '--python-exit-code', '1',\n",
                "        '--python', str(LOCAL_REPO / 'scripts' / 'render_blender_photo_matches.py'), '--',\n",
                "        '--site-mode', SITE_MODE, '--device', 'optix', '--shots', 'all',\n",
                "        '--samples', str(max(64, SAMPLES)), '--trees', 'hero',\n",
                "        '--out-dir', str(out_local), '--skip-save',\n",
                "    ]\n",
                "    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)\n",
                "    in_tb = False\n",
                "    for line in proc.stdout:\n",
                "        if 'Traceback' in line:\n",
                "            in_tb = True\n",
                "        if in_tb or any(k in line for k in ('[cycles]', '[color]', '[import]', '[render]', '[done]', '[warn]', 'Error')):\n",
                "            print(line, end='', flush=True)\n",
                "    rc = proc.wait()\n",
                "    if rc != 0:\n",
                "        raise RuntimeError(f'Blender exited with {rc}')\n",
                "    _sync_up(out_local, 'photo_matches_broad', check=True, overwrite=True)\n",
                "elif JOB_MODE == 'sections_6shot':\n",
                "    out_local = Path('/content/renders_blender/sections_6shot')\n",
                "    out_local.mkdir(parents=True, exist_ok=True)\n",
                "    cmd = [\n",
                "        'blender-5.2', '--background', '--python-exit-code', '1',\n",
                "        '--python', str(LOCAL_REPO / 'scripts' / 'render_blender_sections.py'), '--',\n",
                "        '--device', 'optix', '--width', str(WIDTH), '--height', str(HEIGHT),\n",
                "        '--samples', str(max(64, SAMPLES)), '--out-dir', str(out_local),\n",
                "    ]\n",
                "    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)\n",
                "    in_tb = False\n",
                "    for line in proc.stdout:\n",
                "        if 'Traceback' in line:\n",
                "            in_tb = True\n",
                "        if in_tb or any(k in line for k in ('[cycles]', '[section-fx]', '[import]', '[render]', '[done]', '[warn]', 'Error')):\n",
                "            print(line, end='', flush=True)\n",
                "    rc = proc.wait()\n",
                "    if rc != 0:\n",
                "        raise RuntimeError(f'Blender exited with {rc}')\n",
                "    _sync_up(out_local, 'sections_6shot', check=True, overwrite=True)\n",
                "else:\n",
                "    if JOB_MODE in BONES_PARTS:\n",
                "        job_specs = [\n",
                "            (LOCAL_REPO / 'videos' / 'bones_of_light' / ch_name / 'motion.json', 'bones_of_light_qhd', False)\n",
                "            for ch_name in BONES_PARTS[JOB_MODE]\n",
                "        ]\n",
                "    else:\n",
                "        c_dir, m_name = PRESETS.get(JOB_MODE, (CLIP_NAME, MOTION_FILE))\n",
                "        job_specs = [(LOCAL_REPO / 'videos' / 'unfolding_blender' / c_dir / m_name, None, True)]\n",
                "\n",
                "    for motion_json, slug_override, allow_shard in job_specs:\n",
                "        cfg = json.loads(motion_json.read_text())\n",
                "        prefix = str(cfg.get('prefix', motion_json.parent.name))\n",
                "        total_frames = round(float(cfg.get('duration_sec', 32.0)) * int(cfg.get('fps', 30))) + 1\n",
                "        f_start, f_end = 1, total_frames\n",
                "        if allow_shard and SHARD != 'all' and '_of_' in SHARD:\n",
                "            idx_s, tot_s = [int(x) for x in SHARD.split('_of_')]\n",
                "            chunk = math.ceil(total_frames / tot_s)\n",
                "            f_start = (idx_s - 1) * chunk + 1\n",
                "            f_end = min(total_frames, idx_s * chunk)\n",
                "        if allow_shard and FRAME_START_OVERRIDE > 0:\n",
                "            f_start = FRAME_START_OVERRIDE\n",
                "        if allow_shard and FRAME_END_OVERRIDE > 0:\n",
                "            f_end = FRAME_END_OVERRIDE\n",
                "        print(f'=== {prefix} | {SITE_MODE} | gpu={GPU_INFO} | frames {f_start}..{f_end}/{total_frames} @ {WIDTH}x{HEIGHT} {SAMPLES}spp ===', flush=True)\n",
                "\n",
                "        run_slug = slug_override or f'{SITE_MODE}_{prefix}_qhd'\n",
                "        rel_frames = f'{run_slug}/{prefix}/frames'\n",
                "        out_local = Path('/content/renders_blender') / run_slug\n",
                "        local_frames = out_local / prefix / 'frames'\n",
                "        local_frames.mkdir(parents=True, exist_ok=True)\n",
                "        already_remote = _list_remote_frames(rel_frames)\n",
                "        skipped_remote = 0\n",
                "        for fi in range(f_start, f_end + 1):\n",
                "            if fi in already_remote:\n",
                "                fp = local_frames / f'frame_{fi:04d}.png'\n",
                "                if not fp.exists():\n",
                "                    fp.write_bytes(b'REMOTE_DONE\\n' + b'\\x00' * 2036)\n",
                "                    skipped_remote += 1\n",
                "        if skipped_remote:\n",
                "            print(f'[resume] Skipping {skipped_remote} frames already safely on Drive', flush=True)\n",
                "\n",
                "        cmd = [\n",
                "            'blender-5.2', '--background', '--python-exit-code', '1',\n",
                "            '--python', str(LOCAL_REPO / 'scripts' / 'render_blender_video.py'), '--',\n",
                "            '--motion-json', str(motion_json),\n",
                "            '--site-mode', SITE_MODE, '--device', 'optix',\n",
                "            '--width', str(WIDTH), '--height', str(HEIGHT),\n",
                "            '--samples', str(SAMPLES), '--fps', '30', '--stride', str(STRIDE),\n",
                "            '--frame-start', str(f_start), '--frame-end', str(f_end),\n",
                "            '--trees', 'hero', '--out-dir', str(out_local),\n",
                "            '--resume', '--skip-save',\n",
                "        ]\n",
                "        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)\n",
                "        rendered_n = 0\n",
                "        bench_times = []\n",
                "        bench_printed = False\n",
                "        in_tb = False\n",
                "        for line in proc.stdout:\n",
                "            if 'Traceback' in line:\n",
                "                in_tb = True\n",
                "            if in_tb or any(k in line for k in ('[cycles]', '[import]', '[lights]', '[section-fx]', '[unfolding-fx]', f'[{prefix}]', '[clip done]', '[mp4]', 'ERROR', 'Error')):\n",
                "                print(line, end='', flush=True)\n",
                "            if f'[{prefix}]' in line and 'frame_' in line:\n",
                "                rendered_n += 1\n",
                "                if m_dt := re.search(r'->\\s*([0-9]+\\.[0-9]+)s', line):\n",
                "                    bench_times.append(float(m_dt.group(1)))\n",
                "                    if not bench_printed and len(bench_times) >= 10:\n",
                "                        avg10 = sum(bench_times[:10]) / 10.0\n",
                "                        print(f'[BENCHMARK] job={prefix} | GPU={GPU_INFO} | 10-frame avg={avg10:.2f} s/frame', flush=True)\n",
                "                        bench_printed = True\n",
                "                if rendered_n % 25 == 0:\n",
                "                    _sync_up(local_frames, rel_frames, check=False)\n",
                "        rc = proc.wait()\n",
                "        if rc != 0:\n",
                "            raise RuntimeError(f'Blender exited with {rc}')\n",
                "        if not bench_printed and bench_times:\n",
                "            avg_n = sum(bench_times) / len(bench_times)\n",
                "            print(f'[BENCHMARK] job={prefix} | GPU={GPU_INFO} | {len(bench_times)}-frame avg={avg_n:.2f} s/frame', flush=True)\n",
                "        for stub in local_frames.glob('frame_*.png'):\n",
                "            if stub.stat().st_size < 4096:\n",
                "                stub.unlink()\n",
                "        _sync_up(local_frames, rel_frames, check=True)\n",
                "\n",
                "        if AUTO_ENCODE_IF_COMPLETE:\n",
                "            all_done = _list_remote_frames(rel_frames)\n",
                "            print(f'[status] Drive now has {len(all_done)} / {total_frames} frames for {prefix}', flush=True)\n",
                "            if len(all_done) == total_frames:\n",
                "                print(f'[encode] ALL {total_frames} frames present! Encoding crf 16 QHD master...', flush=True)\n",
                "                _sync_down(rel_frames, local_frames)\n",
                "                mp4_local = Path('/content') / f'{prefix}_qhd_video_only.mp4'\n",
                "                subprocess.run([\n",
                "                    'ffmpeg', '-y', '-framerate', '30',\n",
                "                    '-i', str(local_frames / 'frame_%04d.png'),\n",
                "                    '-c:v', 'libx264', '-profile:v', 'high', '-level', '5.1',\n",
                "                    '-pix_fmt', 'yuv420p', '-crf', '16', '-preset', 'medium',\n",
                "                    '-r', '30', '-movflags', '+faststart', str(mp4_local),\n",
                "                ], check=True)\n",
                "                if STORAGE_MODE == 'rclone':\n",
                "                    subprocess.run(['rclone', 'copyto', str(mp4_local), f'{REMOTE_RENDERS}/{run_slug}/{mp4_local.name}'], check=True)\n",
                "                else:\n",
                "                    shutil.copy2(mp4_local, DRIVE_RENDERS / run_slug / mp4_local.name)\n",
                "                print(f'=== AUTO-ENCODE SAVED: {mp4_local.name} ({mp4_local.stat().st_size / 1e6:.2f} MB) ===', flush=True)\n",
                "\n",
                "print(f'=== SHARD COMPLETE in {(time.perf_counter() - t0)/60:.2f} min ===', flush=True)\n",
            ],
        },
    ]

    return {
        "nbformat": 4,
        "nbformat_minor": 5,
        "metadata": {
            "colab": {
                "provenance": [],
                "gpuType": gpu_type,
                "machine_shape": "hm",
            },
            "kernelspec": {
                "name": "python3",
                "display_name": "Python 3",
            },
            "accelerator": "GPU",
        },
        "cells": cells,
    }


def write_notebook(out_nb: Path = DEFAULT_NOTEBOOK_OUT, **kwargs) -> Path:
    nb = build_colab_notebook(**kwargs)
    out_nb.parent.mkdir(parents=True, exist_ok=True)
    out_nb.write_text(json.dumps(nb, indent=2) + "\n", encoding="utf-8")
    print(f"[notebook] Wrote {out_nb} ({out_nb.stat().st_size / 1024:.1f} KB)")
    return out_nb


def push_to_drive(
    bundle_path: Path = DEFAULT_BUNDLE_OUT,
    notebook_path: Path = DEFAULT_NOTEBOOK_OUT,
    remote: str = DEFAULT_GDRIVE_REMOTE,
) -> None:
    if shutil.which("rclone") is None:
        raise RuntimeError("`rclone` not found on PATH; cannot sync to Google Drive.")
    for src in (bundle_path, notebook_path):
        if not src.is_file():
            raise FileNotFoundError(f"Cannot push missing file: {src}")
        dst = f"{remote}/{src.name}"
        print(f"[push] {src.name} -> {dst}")
        subprocess.run(["rclone", "copyto", str(src), dst, "--stats-one-line"], check=True)
    print("[push] Done.")


def pull_from_drive(
    remote_subpath: str = "renders",
    local_dir: Path = REPO_ROOT / "renders_blender" / "colab_pulls",
    remote: str = DEFAULT_GDRIVE_REMOTE,
) -> None:
    if shutil.which("rclone") is None:
        raise RuntimeError("`rclone` not found on PATH; cannot pull from Google Drive.")
    local_dir.mkdir(parents=True, exist_ok=True)
    src = f"{remote}/{remote_subpath.strip('/')}"
    print(f"[pull] {src} -> {local_dir}")
    subprocess.run(["rclone", "copy", src, str(local_dir), "--stats-one-line"], check=True)
    print("[pull] Done.")


def dispatch_headless(notebook_path: Path = DEFAULT_NOTEBOOK_OUT) -> int:
    """Attempt headless Colab L4 dispatch via `colab-cli` / `google-colab` CLI if authenticated."""
    for bin_name in ("colab", "colab-cli", "google-colab-cli"):
        found = shutil.which(bin_name)
        if found:
            print(f"[dispatch] Found headless Colab CLI: {found}")
            res = subprocess.run([found, "run", str(notebook_path)], check=False)
            return res.returncode

    print(
        "\n[dispatch] No headless Colab CLI (`colab` / `colab-cli`) is currently installed on PATH.\n"
        "To enable 100% zero-interaction agent-driven Colab L4 execution in future sessions:\n"
        "  1. Connect Google's official Colab MCP server or `colab-cli` OAuth token once:\n"
        "     - Colab Notebook already synced to Google Drive:\n"
        f"       {DEFAULT_GDRIVE_REMOTE}/{notebook_path.name}\n"
        "     - Or install `uv tool install colab-cli` and complete one-time OAuth (`colab-cli auth`).\n"
        "  2. Until headless OAuth is linked, open the Drive-synced notebook in Colab (L4 GPU)\n"
        "     and run all cells, then pull results locally via:\n"
        "       python3 scripts/colab_dispatch.py pull\n"
    )
    return 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Automated Colab L4 Broad-Site Render Dispatch.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_pack = sub.add_parser("pack", help="Pack broad-site render tarball")
    p_pack.add_argument("--out", type=Path, default=DEFAULT_BUNDLE_OUT)

    p_nb = sub.add_parser("generate-notebook", help="Generate Colab L4 OptiX notebook")
    p_nb.add_argument("--out", type=Path, default=DEFAULT_NOTEBOOK_OUT)
    p_nb.add_argument(
        "--job-mode",
        default="scene00_broad",
        choices=[
            "bones_part1",
            "bones_part2",
            "bones_part3",
            "scene00_broad",
            "scene06_broad",
            "scene04_broad",
            "lookdev_6shot",
            "photo_matches_broad",
            "sections_6shot",
            "custom_video",
        ],
    )
    p_nb.add_argument("--gpu-type", default="G4", choices=["G4", "L4", "T4", "A100"])
    p_nb.add_argument("--site-mode", default="broad_lidar", choices=["broad_lidar", "legacy"])
    p_nb.add_argument("--clip", default="scene00_dawn_arrival")
    p_nb.add_argument("--motion-file", default="motion_broad_site.json")
    p_nb.add_argument("--shard", default="1_of_3")
    p_nb.add_argument("--samples", type=int, default=64)
    p_nb.add_argument("--width", type=int, default=2560)
    p_nb.add_argument("--height", type=int, default=1440)
    p_nb.add_argument("--stride", type=int, default=1)

    p_push = sub.add_parser("push", help="Push bundle and notebook to Google Drive")
    p_push.add_argument("--bundle", type=Path, default=DEFAULT_BUNDLE_OUT)
    p_push.add_argument("--notebook", type=Path, default=DEFAULT_NOTEBOOK_OUT)
    p_push.add_argument("--remote", default=DEFAULT_GDRIVE_REMOTE)

    p_disp = sub.add_parser("dispatch", help="Dispatch notebook headlessly to Colab L4")
    p_disp.add_argument("--notebook", type=Path, default=DEFAULT_NOTEBOOK_OUT)

    p_pull = sub.add_parser("pull", help="Pull finished renders from Google Drive")
    p_pull.add_argument("--subpath", default="renders")
    p_pull.add_argument("--local-dir", type=Path, default=REPO_ROOT / "renders_blender" / "colab_pulls")
    p_pull.add_argument("--remote", default=DEFAULT_GDRIVE_REMOTE)

    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.cmd == "pack":
        pack_bundle(args.out)
    elif args.cmd == "generate-notebook":
        write_notebook(
            args.out,
            job_mode=args.job_mode,
            site_mode=args.site_mode,
            clip_name=args.clip,
            motion_file=args.motion_file,
            shard=args.shard,
            samples=args.samples,
            width=args.width,
            height=args.height,
            stride=args.stride,
            gpu_type=args.gpu_type,
        )
    elif args.cmd == "push":
        push_to_drive(args.bundle, args.notebook, args.remote)
    elif args.cmd == "dispatch":
        return dispatch_headless(args.notebook)
    elif args.cmd == "pull":
        pull_from_drive(args.subpath, args.local_dir, args.remote)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
