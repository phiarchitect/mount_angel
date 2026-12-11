#!/usr/bin/env python3
"""Author & synthesize all 15 Argon III-C narration cues for the Making Of documentary.

Writes individual `.scr` cues + unified `script.scr`, synthesizes each cue via `studio speak`,
measures exact trimmed audio durations, and saves `narration/narration_manifest.json` so
`score.py` and `storyboard.json` lock musical bars and visual beats to the exact millisecond.
"""

from __future__ import annotations

import json
import subprocess
import wave
from pathlib import Path

import numpy as np

MAKING_DIR = Path(__file__).resolve().parent
NARR_DIR = MAKING_DIR / "narration"
STUDIO_BIN = Path.home() / ".local" / "bin" / "studio"

CUES: tuple[dict[str, str], ...] = (
    # Act 1: Cold Open — The Finished Model & The Question
    {
        "id": "c01_cold_open_a",
        "act": "act01_cold_open",
        "text": (
            "[style:resonant] Look at how daylight pours down Alvar Aalto's curved scoop, "
            "washes across three stories of buff brick, and opens out over the Willamette Valley."
        ),
    },
    {
        "id": "c02_cold_open_b",
        "act": "act01_cold_open",
        "text": (
            "[style:resonant] Every brick, rail, and beam you see here was built from code. "
            "<short pause> The real question wasn't how to render it—"
            "it was how to establish the exact information necessary to pull a building like this together."
        ),
    },
    # Act 2: Act I — Fuzzy Drawings & A Few Photos
    {
        "id": "c03_fuzzy_start",
        "act": "act02_fuzzy_drawings",
        "text": (
            "[style:resonant] We started where most architectural reconstructions begin: "
            "fuzzy, low-resolution scans of nineteen-sixty-seven construction sheets, "
            "a handful of photographs, and a rough parametric blockout."
        ),
    },
    {
        "id": "c04_working_points",
        "act": "act02_fuzzy_drawings",
        "text": (
            "[style:resonant] When dimensions were illegible, we anchored everything to Aalto's polycentric working points—"
            "projecting vector overlays directly over his ink until walls, rays, and irregular H-columns locked to the millimeter."
        ),
    },
    # Act 3: Act II — Iterating in Code & The IngeTrazo MCP Bridge
    {
        "id": "c05_ingetrazo_mcp",
        "act": "act03_iterating_code",
        "text": (
            "[style:resonant] From there, the library moved into IngeTrazo through a live MCP bridge. "
            "Instead of pushing vertices by hand, code built each layer, queried the live scene for watertight two-manifold solids, "
            "and snapped locked-camera sweeps."
        ),
    },
    {
        "id": "c06_stage_catches",
        "act": "act03_iterating_code",
        "text": (
            "[style:resonant] Each iteration exposed what drawings alone hid—roof step clashes, auditorium Z-fighting, "
            "and missing clerestory parapets—growing cleanly from bare structural shell to full enclosure."
        ),
    },
    # Act 4: Act III — Adding More Photos & Photo-Match Time-Lapse
    {
        "id": "c07_field_survey",
        "act": "act04_photo_match",
        "text": (
            "[style:resonant] Then came a full field survey—hundreds of photographs mapped to exact camera stations. "
            "Real photography immediately corrected the drawings: three-legged Artek stools instead of four, "
            "custom mushroom lamps, a fifty-two-degree skylight scoop, and Aalto's cast-bronze door pull."
        ),
    },
    {
        "id": "c08_git_timelapse",
        "act": "act04_photo_match",
        "text": (
            "[style:resonant] Keeping locked photo-match cameras across every git release lets us watch the model sharpen over time—"
            "evolving from flat early blockouts to path-traced daylight that wipes directly into the real Oregon photographs."
        ),
    },
    # Act 5: Act IV — Sky, Mountains & The Advanced Broad Site
    {
        "id": "c09_sky_mountains_site",
        "act": "act05_broad_site",
        "text": (
            "[style:resonant] A building doesn't float on a square plinth. "
            "Calibrating true north placed Mount Hood directly inside the reading room's alcove window—"
            "and fusing one-meter Oregon LiDAR, twenty-centimeter aerials, twenty-nine surveyed campus buildings, "
            "and over a thousand trees dissolved Mount Angel Butte seamlessly into an eighteen-kilometer valley."
        ),
    },
    {
        "id": "c10_antiflicker_pbr",
        "act": "act05_broad_site",
        "text": (
            "[style:resonant] At aerial scale, tiny flaws shimmer in motion. "
            "Eliminating coplanar seams on neighboring halls, zeroing flat-mesh shadow offsets, "
            "and crafting distance-filtered masonry, terracotta, and reflective glass brought quiet stability to every exterior surface."
        ),
    },
    # Act 6: Act V — Bringing the Model to Life
    {
        "id": "c11_living_sections",
        "act": "act06_comes_to_life",
        "text": (
            "[style:resonant] Once the model is truthful, it comes to life in ways static drawings never could. "
            "Real-time stencil-poche sections slice straight through the curved roof, "
            "revealing how Aalto sculpted north daylight down into the sunken reading well."
        ),
    },
    {
        "id": "c12_time_and_web",
        "act": "act06_comes_to_life",
        "text": (
            "[style:resonant] We can compress twenty-four hours of solstice light into seconds—"
            "watching June sun sweep across the desks into a true-latitude starry midnight—"
            "glide down to a bronze door handle, or open the building in any browser to explore live at sixty frames a second."
        ),
    },
    # Act 7: Act VI — Composing Music to the Beats & The Augmented Atelier
    {
        "id": "c13_music_strategy",
        "act": "act07_music_and_tools",
        "text": (
            "[style:resonant] Even the music followed the same structural discipline. "
            "Composed in code at sixty beats per minute in a contemplative D-modal Benedictine palette, "
            "each chord progression, harp pulse, and choral swell aligns directly to camera beats and transitions—so image and sound breathe together."
        ),
    },
    {
        "id": "c14_remote_gpus_fabrica",
        "act": "act07_music_and_tools",
        "text": (
            "[style:resonant] Choreographing flights in a live Director App, dispatching path-traced Blender frames to remote Runpod and Colab GPUs—"
            "benchmarking every chip from T4s and L4s to forty-nineties—"
            "and distilling twenty craft lessons into Fabrica turned one reconstruction into a lasting studio."
        ),
    },
    # Act 8: Epilogue — Full Circle
    {
        "id": "c15_epilogue",
        "act": "act08_epilogue",
        "text": (
            "[style:resonant] Fuzzy scans, patient iteration, truthful light, and tools built to endure. "
            "<short pause> Every commission leaves sharper craft behind—and lets the architecture speak for itself."
        ),
    },
)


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
    NARR_DIR.mkdir(parents=True, exist_ok=True)
    # Write human-readable unified script.scr
    master_lines: list[str] = []
    cur_act = ""
    for cue in CUES:
        if cue["act"] != cur_act:
            cur_act = cue["act"]
            master_lines.append(f"\n=== {cur_act} ===")
        master_lines.append(f"# {cue['id']}")
        master_lines.append(cue["text"])
    (MAKING_DIR / "script.scr").write_text("\n".join(master_lines).strip() + "\n", encoding="utf-8")

    manifest: list[dict[str, object]] = []
    for cue in CUES:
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
                "act": cue["act"],
                "text": cue["text"],
                "wav": str(wav_path.relative_to(MAKING_DIR)),
                "duration_sec": round(dur, 3),
            }
        )
        print(f"  [ok] {cue['id']:26s} -> {dur:6.2f} s")

    man_path = NARR_DIR / "narration_manifest.json"
    man_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    total_speech = sum(float(x["duration_sec"]) for x in manifest)
    print(f"[done] Synthesized {len(manifest)} cues ({total_speech:.1f} s pure speech) -> {man_path}")


if __name__ == "__main__":
    main()
