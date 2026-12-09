#!/usr/bin/env bash
# Mount Angel Abbey Library — Remote GPU Blender 5.2 Cycles Render Helper
# Works with any Linux NVIDIA GPU host over Direct TCP SSH (Runpod, Vultr, Vast.ai, LAN).
#
# Usage:
#   scripts/remote_render.sh setup root@<ip> <port> [ssh_key]
#   scripts/remote_render.sh sync  root@<ip> <port> [ssh_key]
#   scripts/remote_render.sh pull  root@<ip> <port> <remote_out_subdir> [ssh_key]
#
# Example:
#   scripts/remote_render.sh setup root@<POD_IP> <PORT> ~/.ssh/id_ed25519_runpod
#   scripts/remote_render.sh sync  root@<POD_IP> <PORT> ~/.ssh/id_ed25519_runpod
#   scripts/remote_render.sh pull  root@<POD_IP> <PORT> sun_study_jun21_qhd ~/.ssh/id_ed25519_runpod

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REMOTE_DIR="/root/mountangel"
BLENDER_URL="https://download.blender.org/release/Blender5.2/blender-5.2.2-linux-x64.tar.xz"

cmd="${1:-help}"
host="${2:-}"
port="${3:-22}"

if [[ "$cmd" == "pull" ]]; then
  subdir="${4:-sun_study_jun21_qhd}"
  key="${5:-$HOME/.ssh/id_ed25519_runpod}"
else
  key="${4:-$HOME/.ssh/id_ed25519_runpod}"
fi

ssh_opts=(-o BatchMode=yes -o StrictHostKeyChecking=accept-new -i "$key" -p "$port")

case "$cmd" in
  setup)
    ssh "${ssh_opts[@]}" "$host" "
      set -euo pipefail
      nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv
      DEBIAN_FRONTEND=noninteractive apt-get update -qq
      DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends \
        libx11-6 libxxf86vm1 libxfixes3 libxi6 libxrender1 libgl1 libxkbcommon0 libsm6 libice6
      if [[ ! -x /usr/local/bin/blender-5.2 ]]; then
        curl -fSL '$BLENDER_URL' -o /tmp/blender-5.2.2.tar.xz
        mkdir -p /opt/blender-5.2
        tar -xf /tmp/blender-5.2.2.tar.xz --strip-components=1 -C /opt/blender-5.2
        ln -sf /opt/blender-5.2/blender /usr/local/bin/blender-5.2
        rm -f /tmp/blender-5.2.2.tar.xz
      fi
      blender-5.2 --version | head -n 2
    "
    ;;
  sync)
    rsync -rz --relative --no-perms --no-owner --no-group \
      --exclude='*.igz' --exclude='*.obj' --exclude='*.mtl' --exclude='__pycache__' \
      -e "ssh ${ssh_opts[*]}" \
      "$REPO_ROOT/./docs/overlays" \
      "$REPO_ROOT/./scripts" \
      "$REPO_ROOT/./ingetrazo_3d/components" \
      "$REPO_ROOT/./src" \
      "$host:$REMOTE_DIR/"
    ;;
  pull)
    mkdir -p "$REPO_ROOT/renders_blender/$subdir"
    rsync -rz --no-perms --no-owner --no-group \
      -e "ssh ${ssh_opts[*]}" \
      "$host:$REMOTE_DIR/renders_blender/$subdir/" \
      "$REPO_ROOT/renders_blender/$subdir/"
    ;;
  *)
    sed -n '2,15p' "$0"
    ;;
esac
