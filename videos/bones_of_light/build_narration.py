#!/usr/bin/env python3
"""Parse sparse Argon III-C narration cues from `script.scr` and synthesize WAVs.

Uses `videos/bones_of_light/script.scr` as the single source of truth, synthesizes
each cue via `studio speak`, measures trimmed duration, and writes
`narration/narration_manifest.json` for `score.py`.
"""

from __future__ import annotations

import json
import subprocess
import wave
from pathlib import Path

import numpy as np

BONES_DIR = Path(__file__).resolve().parent
SCRIPT_PATH = BONES_DIR / "script.scr"
NARR_DIR = BONES_DIR / "narration"
STUDIO_BIN = Path.home() / ".local" / "bin" / "studio"


def parse_script(script_path: Path) -> list[dict[str, str]]:
    """Parse chapters and `# cue_id` lines directly from `script.scr`."""
    cues: list[dict[str, str]] = []
    cur_chapter = ""
    cur_cue_id = ""
    for raw_line in script_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("===") and line.endswith("==="):
            cur_chapter = line.strip("= ").strip()
            continue
        if line.startswith("#"):
            cur_cue_id = line.lstrip("#").strip()
            continue
        if not cur_chapter or not cur_cue_id:
            raise ValueError(f"Malformed script line outside chapter/cue block: {line!r}")
        cues.append({"id": cur_cue_id, "chapter": cur_chapter, "text": line})
        cur_cue_id = ""
    return cues


def _measure_trimmed_duration(wav_path: Path) -> float:
    with wave.open(str(wav_path), "rb") as wf:
        sr = wf.getframerate()
        ch = wf.getnchannels()
        raw = wf.readframes(wf.getnframes())
    pcm = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if ch > 1:
        pcm = pcm.reshape(-1, ch)
        env = np.max(np.abs(pcm), axis=1)
    else:
        env = np.abs(pcm)
    idx = np.where(env > 0.004)[0]
    if len(idx) == 0:
        return len(env) / float(sr)
    pad = int(0.06 * sr)
    i0 = max(0, int(idx[0]) - pad)
    i1 = min(len(env), int(idx[-1]) + pad)
    return (i1 - i0) / float(sr)


def main() -> None:
    cues = parse_script(SCRIPT_PATH)
    NARR_DIR.mkdir(parents=True, exist_ok=True)
    manifest: list[dict[str, object]] = []

    for cue in cues:
        scr_path = NARR_DIR / f"{cue['id']}.scr"
        wav_path = NARR_DIR / f"{cue['id']}.wav"
        scr_path.write_text(cue["text"] + "\n", encoding="utf-8")
        if not wav_path.exists() or wav_path.stat().st_size < 4096:
            print(f"[speak] Synthesizing {cue['id']}...")
            subprocess.run(
                [str(STUDIO_BIN), "speak", str(scr_path), "-o", str(wav_path)],
                check=True,
            )
        dur = _measure_trimmed_duration(wav_path)
        manifest.append(
            {
                "id": cue["id"],
                "chapter": cue["chapter"],
                "text": cue["text"],
                "wav": str(wav_path.relative_to(BONES_DIR)),
                "duration_sec": round(dur, 3),
            }
        )
        print(f"  [ok] {cue['id']:24s} -> {dur:6.2f} s")

    man_path = NARR_DIR / "narration_manifest.json"
    man_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    total_speech = sum(float(x["duration_sec"]) for x in manifest)
    print(f"[done] Synthesized {len(manifest)} cues ({total_speech:.1f} s speech) -> {man_path}")


if __name__ == "__main__":
    main()
