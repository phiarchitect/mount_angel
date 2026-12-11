"""Scene 00 (Broad-Site Phase 2, 40.0 s / 10 bars) — Lauds: 3 Dawn Abbey Bell Rings & Wide North Facade Sweep.

Choreography alignment (`motion_broad_site.json`, 40.0 s = 1,201 frames @ 30.00 fps):
  0.0 -  4.5 s : Abbey Dawn looking East at the Abbey Church & 110-ft Bell Tower
                 -> THREE solemn strikes of the same D3 cast-bronze Abbey Bell (0.25s, 2.25s, 4.25s)
  4.5 -  9.2 s : Open Quad glide past the Cedars of Lebanon -> Reveal Aalto's South Entrance
                 -> 3rd bell rings out into hushed Monk Choir open D-A fifth & warm Cello
  9.2 - 14.8 s : East Bluff Overlook -> Willamette Valley & Cascade horizon open up
                 -> Little Swell Choir blooms (Dsus2 -> Gmaj7/D), Harp rises on D-A-E-F# motif
 14.8 - 26.2 s : Wide North Facade Appreciation Sweep (East -> West across all 3 buff-brick tiers)
                 -> Luminous Dmaj9 -> Gmaj9/D -> Em9 choral & string peak, Solo Ooh soaring melody
 26.2 - 35.2 s : West Bluff Return past Post-Knox & Anselm Hall -> Plaza Descent
                 -> Graceful harmonic release (A11/D -> Dmaj9 -> Dsus2)
 35.2 - 40.0 s : Natural walking pace landing on South Entrance Forecourt
                 -> Calm D major breath + warm cello/choir fade to stillness
"""

from __future__ import annotations

import math
import sys
import wave
from pathlib import Path

import numpy as np

SCENE_DIR = Path(__file__).resolve().parent
UNFOLDING_DIR = SCENE_DIR.parent
if str(UNFOLDING_DIR) not in sys.path:
    sys.path.insert(0, str(UNFOLDING_DIR))

from build_audio import (
    _harp_arps,
    _new_band,
    _place_events,
    _swell_bars,
    render_midi_abbey,
    wav_metrics,
)

DURATION_SEC = 40.033  # Exact 1,201 frames @ 30.00 fps
MIDI_OUT = SCENE_DIR / "scene00_broad_music.mid"
RAW_WAV_OUT = SCENE_DIR / "scene00_broad_music_raw.wav"
MASTER_WAV_OUT = SCENE_DIR / "scene00_broad_music.wav"


def compose_scene00_broad(midi_out: Path = MIDI_OUT) -> Path:
    """Compose 40.0 s (10-bar, 60 BPM, D-modal) Broad-Site Lauds score opening with 3 identical D3 bell rings."""
    mf, b = _new_band("Mount Angel 00 (Broad-Site) - Lauds (3 Dawn Bells & North Facade)")
    tpb = mf.ticks_per_beat
    dur = 40.0

    # --- 1. OPENING TRIPLE RING OF THE SAME ABBEY BELL (D3 = MIDI 50) ---
    # Exact 2.00 s liturgical spacing (half notes @ 60 BPM) right over the Abbey Church Bell Tower dawn shot!
    # Ring 3 sustains 5.5 s across the reveal of Aalto's Library South Entrance.
    _place_events(
        b["bell"],
        [
            (0.25, [50], 1.95, 108),   # Ring 1: D3 Abbey Bell
            (2.25, [50], 1.95, 104),   # Ring 2: D3 Abbey Bell (same bell!)
            (4.25, [50], 5.60, 106),   # Ring 3: D3 Abbey Bell (long resonant bloom)
        ],
        dur,
        tpb,
        vol=114,
    )
    _place_events(
        b["bell_wash"],
        [
            (0.26, [50], 1.95, 74),    # Warm cast-bronze body doubling Ring 1
            (2.26, [50], 1.95, 70),    # Warm cast-bronze body doubling Ring 2
            (4.26, [50], 5.60, 74),    # Warm cast-bronze body doubling Ring 3
        ],
        dur,
        tpb,
        vol=90,
    )

    # --- 2. MONK CHOIR OPEN FIFTH (Enters warmly beneath Ring 2 & 3 -> fades as Swell Choir takes over) ---
    _swell_bars(
        b["monks"],
        [
            (None, 2.0, 0, 0, 0, 0),
            ([50, 57], 6.0, 54, 14, 54, 44),         # 02-08s: Rising beneath bells 2 & 3
            ([50, 57, 62], 6.0, 56, 40, 58, 38),     # 08-14s: South Entrance reveal -> East Bluff lift
            ([50, 57], 4.0, 44, 32, 40, 10),         # 14-18s: Gentle handoff into full North Facade choir
            (None, 16.0, 0, 0, 0, 0),
            ([50, 57], 6.0, 44, 14, 42, 10),         # 34-40s: Quiet benediction on South Plaza landing
        ],
        tpb,
    )

    # --- 3. CELLO FOUNDATION (Full 40.0 s = 10 bars) ---
    _swell_bars(
        b["cello"],
        [
            ([38, 45], 8.0, 50, 18, 62, 52),         # 00-08s: Dawn D2-A2 drone under the 3 bells
            ([43, 50], 8.0, 58, 48, 72, 58),         # 08-16s: G2-D3 lift over East Bluff
            ([38, 45, 50], 8.0, 62, 54, 78, 62),     # 16-24s: North Facade East -> West grand sweep
            ([40, 47, 52], 8.0, 58, 52, 72, 54),     # 24-32s: West Bluff return past Post-Knox
            ([38, 45, 50], 8.0, 54, 48, 64, 14),     # 32-40s: South Plaza descent & calm landing
        ],
        tpb,
        offset=0,
    )

    # --- 4. LITTLE SWELL CHOIR (Blooms over East Bluff & sustains the wide North Facade vista) ---
    _swell_bars(
        b["choir_hush"],
        [
            (None, 8.0, 0, 0, 0, 0),
            ([50, 57, 62, 64], 4.0, 56, 20, 64, 48),       # 08-12s: Dsus2 (Reveal South Entrance)
            ([50, 55, 59, 66], 4.0, 60, 44, 72, 54),       # 12-16s: Gmaj7/D (East Bluff Overlook)
            ([50, 54, 57, 64, 66], 6.0, 66, 50, 82, 62),   # 16-22s: Dmaj9 (North Facade Vista East)
            ([50, 55, 59, 62, 66], 6.0, 64, 54, 78, 56),   # 22-28s: Gmaj9/D (North Facade Vista West)
            ([52, 55, 59, 64], 4.0, 58, 46, 68, 48),       # 28-32s: Em9 (West Bluff Return)
            ([50, 57, 62, 64], 4.0, 54, 40, 62, 40),       # 32-36s: A11/D (Plaza Descent)
            ([50, 54, 57, 62], 4.0, 50, 34, 52, 12),       # 36-40s: D major (Natural Pace Landing)
        ],
        tpb,
    )

    # --- 5. WARM STRINGS HALO (Enters strictly for the 14.8 - 28.0 s Wide North Facade Sweep!) ---
    _swell_bars(
        b["strings"],
        [
            (None, 14.0, 0, 0, 0, 0),
            ([62, 66, 69, 76], 6.0, 50, 14, 56, 46),       # 14-20s: East Bluff -> North Vista bloom
            ([62, 67, 71, 78], 6.0, 52, 42, 60, 44),       # 20-26s: Across entire 3-story North Facade
            ([62, 66, 69, 74], 6.0, 44, 38, 46, 10),       # 26-32s: Exhale into West Bluff return
            (None, 8.0, 0, 0, 0, 0),
        ],
        tpb,
    )

    # --- 6. HARP DAWN FIFTHS -> MOUNT ANGEL 4-NOTE RISING MOTIF (D-A-E-F#) ---
    _harp_arps(
        b["harp"],
        [
            (None, 6.0, 0),                           # Silent during opening 3 bell strikes!
            ([62, 69, 74, 76], 4.0, 42),              # 06-10s: First sunlight ripple
            ([62, 69, 76, 78], 4.0, 48),              # 10-14s: Rising over cedars
            ([62, 67, 71, 78], 4.0, 52),              # 14-18s: Valley opens
            ([62, 66, 69, 76], 4.0, 56),              # 18-22s: North Facade East
            ([62, 67, 71, 74], 4.0, 54),              # 22-26s: North Facade West
            ([64, 67, 71, 76], 4.0, 50),              # 26-30s: West Bluff conifers
            ([62, 69, 74, 76], 4.0, 46),              # 30-34s: Banking to forecourt
            ([62, 66, 69, 74], 4.0, 42),              # 34-38s: Plaza glide
            ([62, 69], 2.0, 34),                      # 38-40s: Settling harmonic fifth
        ],
        tpb,
        vol=64,
    )

    # --- 7. SOLO OOH MELODY (Soaring over the wide North Facade appreciation sweep!) ---
    _place_events(
        b["solo_ooh"],
        [
            (16.0, [69], 2.4, 58),     # A4
            (18.5, [71], 2.4, 62),     # B4
            (21.0, [74], 4.2, 66),     # D5 apex dead-center on North Facade Vista!
            (25.5, [73], 2.2, 58),     # C#5
            (28.0, [71], 2.2, 54),     # B4
            (30.5, [69], 3.8, 52),     # A4 gentle resolution toward South Plaza
        ],
        dur,
        tpb,
        vol=74,
    )

    mf.save(str(midi_out))
    return midi_out


def master_wav(raw_wav: Path, out_wav: Path, target_sec: float = DURATION_SEC) -> dict[str, float]:
    """Trim/pad cleanly to exact 40.033 s, normalize to -1.5 dBFS peak, and apply gentle fades."""
    with wave.open(str(raw_wav), "rb") as wf:
        sr = wf.getframerate()
        ch = wf.getnchannels()
        raw = wf.readframes(wf.getnframes())
    pcm = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if ch > 1:
        pcm = pcm.reshape(-1, ch)
    else:
        pcm = np.stack([pcm, pcm], axis=-1)

    target_n = round(target_sec * sr)
    if pcm.shape[0] < target_n:
        pad = np.zeros((target_n - pcm.shape[0], 2), dtype=np.float32)
        pcm = np.concatenate([pcm, pad], axis=0)
    else:
        pcm = pcm[:target_n]

    # Ultra-short fade-in (0.08 s) so Bell Ring 1 at 0.25 s has 100% crisp attack; smooth 2.4 s tail fade
    fi = min(target_n, round(0.08 * sr))
    fo = min(target_n, round(2.40 * sr))
    if fi > 0:
        pcm[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)[:, None]
    if fo > 0:
        t_out = np.linspace(1.0, 0.0, fo, dtype=np.float32)
        pcm[-fo:] *= (0.5 * (1.0 - np.cos(math.pi * t_out)))[:, None]

    # Normalize cleanly to -1.5 dBFS peak (~0.84) with gentle soft-clip safety
    peak = float(np.max(np.abs(pcm)))
    if peak > 1e-6:
        pcm = pcm * (0.84 / peak)
    pcm = np.clip(pcm, -0.99, 0.99)
    out_i16 = (pcm * 32767.0).astype(np.int16)

    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(out_i16.tobytes())
    return wav_metrics(out_wav)


def main() -> None:
    compose_scene00_broad(MIDI_OUT)
    render_midi_abbey(MIDI_OUT, RAW_WAV_OUT)
    metrics = master_wav(RAW_WAV_OUT, MASTER_WAV_OUT, DURATION_SEC)
    RAW_WAV_OUT.unlink(missing_ok=True)
    print(f"[audio] Mastered {MASTER_WAV_OUT} -> {metrics}")


if __name__ == "__main__":
    main()
