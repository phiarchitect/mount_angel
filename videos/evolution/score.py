#!/usr/bin/env python3
"""120 BPM D-modal instrumental Benedictine score for '12 Commits to Reality' (84.0 s = 42 bars).

Synchronized to the exact 2.00 s bar grid of `render_evolution.py`:
  - Bars  1..13 ( 0.0-26.0 s): Act 1 — 4-Up Synchronized Matrix (kinetic harp + cello + vibe pulse)
  - Bars 14..24 (26.0-48.0 s): Act 2 — Full-Screen Locked Cameras (choir joins as Mt. Hood rises)
  - Bars 25..37 (48.0-74.0 s): Act 3 — Photo-Match -> Cycles -> Real Photo (full choir + solo cantus bloom)
  - Bars 38..42 (74.0-84.0 s): Act 4 — Blueprint SVG Convergence & Final Cadence
"""

from __future__ import annotations

import math
import sys
import wave
from pathlib import Path

import numpy as np

EVO_DIR = Path(__file__).resolve().parent
VIDEOS_DIR = EVO_DIR.parent
MIDIATOR_SRC = Path("/home/phi/PROJECTS/harmonic-resonance/midiator/src")
for p in (str(VIDEOS_DIR), str(MIDIATOR_SRC)):
    if p not in sys.path:
        sys.path.insert(0, p)

import harmonic_resonance.midiator as pm
from compose_score import _read_wav_float_stereo, render_midi_with_timidity

SECTIONS: tuple[dict[str, object], ...] = (
    {
        "id": "act1_matrix_4up",
        "bars": 13,  # 26.0 s
        "chords": [
            ([50, 57, 62, 65, 69], 38, False, False),  # Dm9
            ([48, 55, 60, 64, 67], 36, False, False),  # Cmaj7
            ([46, 53, 58, 62, 65], 46, True, False),   # Bbmaj7
            ([45, 57, 62, 64, 69], 45, True, False),   # A7sus4
        ],
    },
    {
        "id": "act2_fullscreen_cameras",
        "bars": 11,  # 22.0 s
        "chords": [
            ([50, 57, 62, 64, 69], 38, True, False),   # Dadd9
            ([53, 57, 60, 64, 69], 41, True, False),   # Fmaj7
            ([50, 55, 59, 66, 69], 43, True, True),    # Gmaj7/D (Mt. Hood bloom)
            ([45, 57, 61, 64, 69], 45, True, False),   # A6/9
        ],
    },
    {
        "id": "act3_photo_match_reality",
        "bars": 13,  # 26.0 s
        "chords": [
            ([50, 57, 62, 66, 69], 38, True, True),    # Dmaj9 (Cycles reveal)
            ([50, 55, 59, 62, 67], 43, True, True),    # G/D
            ([47, 54, 59, 62, 66], 47, True, False),   # Bm7
            ([50, 57, 62, 66, 69], 38, True, True),    # Dmaj9 (Real Photo wipe!)
        ],
    },
    {
        "id": "act4_blueprint_outro",
        "bars": 5,  # 10.0 s
        "chords": [
            ([48, 55, 60, 64, 69], 48, True, False),   # C6/9
            ([50, 57, 62, 66, 69], 38, True, True),    # Dmaj9 final resolution
        ],
    },
)


def compose_evolution_midi(midi_out: Path) -> float:
    tempo = pm.bpm2tempo(120)
    mf = pm.new_midi(title="Mount Angel - 12 Commits to Reality (120 BPM)", tempo=tempo)
    tpb = mf.ticks_per_beat
    bar = tpb * 4
    eighth = tpb // 2

    choir = pm.Voice(mf, pm.V.choir_little_swell, channel=12)
    choir.set_pan(54, 0)

    solo = pm.Voice(mf, pm.V.solo_ooh, channel=8)
    solo.set_pan(76, 0)

    cello = pm.Instrument(mf, pm.I.cello, channel=1)
    cello.set_pan(54, 0)

    harp = pm.Instrument(mf, pm.I.orchestral_harp, channel=2)
    harp.set_pan(74, 0)

    vibe = pm.Instrument(mf, pm.I.vibraphone, channel=3)
    vibe.set_pan(50, 0)

    total_bars = 0
    for sec in SECTIONS:
        n_bars = int(sec["bars"])
        chords = sec["chords"]
        is_outro = sec["id"] == "act4_blueprint_outro"
        is_climax = sec["id"] == "act3_photo_match_reality"

        for b in range(n_bars):
            chord_notes, bass_root, use_choir, use_solo = chords[(b // 2) % len(chords)]
            is_final = is_outro and b >= n_bars - 2

            # 1. Crisp 8th-note harp propulsion
            if is_final:
                harp.set_notes([chord_notes[0], chord_notes[2], chord_notes[4]], duration=bar - 40, offset=10, velocity=62)
                harp.set_rest(40)
                harp.set_volume(72, bar)
            else:
                arp = [
                    chord_notes[0], chord_notes[2], chord_notes[3], chord_notes[4],
                    chord_notes[3], chord_notes[2], chord_notes[4], chord_notes[1],
                ]
                for idx, note in enumerate(arp):
                    vel = 76 if idx in (0, 3, 6) else 56
                    if is_climax:
                        vel = min(94, vel + 10)
                    harp.set_note(note, duration=eighth - 12, velocity=vel)
                    harp.set_rest(12)
                harp.set_volume(84 if is_climax else 76, bar)

            # 2. Cello resonant fifth pedal
            if b % 2 == 0 or b == n_bars - 1:
                dur_c = (bar * 2 - 40) if (b % 2 == 0 and b + 1 < n_bars) else (bar - 40)
                cello.set_notes([bass_root, bass_root + 7], duration=dur_c, offset=0, velocity=70 if is_climax else 64)
                cello.set_rest(40)
                half = dur_c // 2
                cello.ramp_volume_up(half, lo=44, hi=84 if is_climax else 74)
                cello.ramp_volume_down(dur_c + 40 - half, lo=44, hi=84 if is_climax else 74)

            # 3. Vibraphone commit-tick accents (beat 1 & beat 3)
            if not is_final:
                v0 = chord_notes[4] + 12 if b % 2 == 0 else chord_notes[3] + 12
                v1 = chord_notes[2] + 12
                vibe.set_note(v0, duration=tpb * 2 - 20, velocity=64)
                vibe.set_rest(20)
                vibe.set_note(v1, duration=tpb * 2 - 20, velocity=48)
                vibe.set_rest(20)
                vibe.set_volume(68 if is_climax else 60, bar)
            else:
                vibe.set_note(74, duration=bar - 40, velocity=56)
                vibe.set_rest(40)
                vibe.set_volume(56, bar)

            # 4. Benedictine Swell Choir
            if use_choir and (b % 2 == 0 or b == n_bars - 1):
                dur_ch = (bar * 2 - 60) if (b % 2 == 0 and b + 1 < n_bars) else (bar - 60)
                choir.set_notes(chord_notes, duration=dur_ch, offset=12, velocity=82 if is_climax else 70)
                choir.set_rest(60)
                half = int((dur_ch + 60) * 0.45)
                hi = 94 if is_climax else 82
                choir.ramp_volume_up(half, lo=34, hi=hi)
                choir.ramp_volume_down(dur_ch + 60 - half, lo=34, hi=hi)
            elif not use_choir:
                choir.set_rest(bar)
                choir.set_volume(0, bar)

            # 5. Solo Ooh Cantus highlights
            if use_solo and b % 4 == 2:
                top = chord_notes[-1]
                solo.set_note(top, duration=tpb * 2 - 20, velocity=72)
                solo.set_rest(20)
                solo.set_note(top + 2 if top < 72 else top - 2, duration=tpb * 2 - 40, velocity=66)
                solo.set_rest(40)
                solo.ramp_volume_up(bar // 2, lo=30, hi=84)
                solo.ramp_volume_down(bar - bar // 2, lo=30, hi=84)
            else:
                solo.set_rest(bar)
                solo.set_volume(0, bar)

            total_bars += 1

    mf.save(str(midi_out))
    return total_bars * 2.0


def main() -> None:
    midi_p = EVO_DIR / "evolution_score.mid"
    raw_wav = EVO_DIR / "evolution_score_raw.wav"
    master_wav = EVO_DIR / "evolution_master.wav"

    dur = compose_evolution_midi(midi_p)
    print(f"[midi] Composed {midi_p.name} ({dur:.1f} s = {int(dur / 2)} bars @ 120 BPM)")
    render_midi_with_timidity(midi_p, raw_wav, sample_rate=48000)

    sr = 48000
    n_tot = round(dur * sr)
    sig = _read_wav_float_stereo(raw_wav, target_sr=sr)
    if len(sig) < n_tot:
        sig = np.vstack([sig, np.zeros((n_tot - len(sig), 2), dtype=np.float32)])
    else:
        sig = sig[:n_tot]

    peak = float(np.max(np.abs(sig)))
    if peak > 1e-4:
        sig = sig * (0.90 / peak)

    # Smooth fade-in (0.8s) and cadence fade-out (2.8s)
    n_in = round(0.8 * sr)
    sig[:n_in] *= (0.5 * (1.0 - np.cos(np.linspace(0.0, math.pi, n_in, dtype=np.float32))))[:, None]
    n_out = round(2.8 * sr)
    sig[-n_out:] *= (0.5 * (1.0 + np.cos(np.linspace(0.0, math.pi, n_out, dtype=np.float32))))[:, None]

    pcm = np.clip(sig * 32767.0, -32768.0, 32767.0).astype("<i2")
    with wave.open(str(master_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())

    print(f"[wav] Mastered {master_wav} ({dur:.1f} s, 48 kHz stereo, peak={float(np.max(np.abs(sig))):.4f})")


if __name__ == "__main__":
    main()
