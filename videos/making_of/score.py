#!/usr/bin/env python3
"""Lively 120 BPM D-modal Benedictine documentary score & ducked master mixer.

Uses `harmonic_resonance.midiator` (`Voice` + `Instrument`) rendered via `timidity`
(`KBH_Real_and_Swell_Choir.sf2` + `FluidR3_GM.sf2`) and mixes all 15 Argon III-C
narration cues onto an exact 2.00 s bar grid (`306.0 s` total = 153 bars @ 120 BPM).
"""

from __future__ import annotations

import json
import math
import sys
import wave
from pathlib import Path

import numpy as np

MAKING_DIR = Path(__file__).resolve().parent
VIDEOS_DIR = MAKING_DIR.parent
MIDIATOR_SRC = Path("/home/phi/PROJECTS/harmonic-resonance/midiator/src")
for p in (str(VIDEOS_DIR), str(MIDIATOR_SRC)):
    if p not in sys.path:
        sys.path.insert(0, p)

import harmonic_resonance.midiator as pm
from compose_score import (
    _read_wav_float_stereo,
    _trim_leading_trailing_silence,
    render_midi_with_timidity,
)

# Exact 8-Act Bar Grid @ 120 BPM (1 bar = 2.00 s, 2 bars = 4.00 s harmonic pillar)
ACTS_SPEC: tuple[dict[str, object], ...] = (
    {
        "id": "act01_cold_open",
        "title": "Cold Open — The Model & The Question",
        "bars": 14,  # 28.0 s
        "cues": [("c01_cold_open_a", 1.4), ("c02_cold_open_b", 12.6)],
        "chords": [
            ([50, 57, 62, 64, 69], 38, True, False),   # Dadd9
            ([48, 55, 60, 64, 67], 36, True, False),   # Cmaj7
            ([43, 55, 59, 64, 69], 43, True, True),    # G6/9
            ([45, 57, 62, 64, 69], 45, True, False),   # A7sus4
        ],
    },
    {
        "id": "act02_fuzzy_drawings",
        "title": "Act I — Fuzzy Drawings & Working Points",
        "bars": 17,  # 34.0 s
        "cues": [("c03_fuzzy_start", 1.0), ("c04_working_points", 15.8)],
        "chords": [
            ([50, 57, 62, 65, 69], 38, False, False),  # Dm9 (sparse inquisitive)
            ([53, 57, 60, 64, 69], 41, False, False),  # Fmaj7
            ([55, 58, 62, 65, 69], 43, False, False),  # Gm9
            ([57, 62, 64, 67, 69], 45, False, False),  # A7sus4
        ],
    },
    {
        "id": "act03_iterating_code",
        "title": "Act II — Iterating in Code & IngeTrazo MCP",
        "bars": 18,  # 36.0 s
        "cues": [("c05_ingetrazo_mcp", 1.0), ("c06_stage_catches", 18.8)],
        "chords": [
            ([50, 57, 62, 65, 69], 38, False, False),  # Dm9 (kinetic pulse)
            ([46, 53, 58, 62, 65], 46, False, False),  # Bbmaj7
            ([48, 55, 60, 64, 69], 48, True, False),   # C6/9
            ([50, 57, 62, 64, 69], 38, True, False),   # Dadd9
        ],
    },
    {
        "id": "act04_photo_match",
        "title": "Act III — Field Survey & Photo-Match Evolution",
        "bars": 22,  # 44.0 s
        "cues": [("c07_field_survey", 1.0), ("c08_git_timelapse", 22.0)],
        "chords": [
            ([50, 57, 62, 65, 69], 38, True, False),   # Dm9
            ([50, 55, 59, 62, 67], 38, True, True),    # G/D
            ([53, 57, 60, 64, 69], 41, True, False),   # Fmaj7
            ([50, 57, 62, 66, 69], 38, True, True),    # Dmaj9 (photo-match bloom)
        ],
    },
    {
        "id": "act05_broad_site",
        "title": "Act IV — Sky, Mountains & Broad Site",
        "bars": 24,  # 48.0 s
        "cues": [("c09_sky_mountains_site", 1.0), ("c10_antiflicker_pbr", 26.2)],
        "chords": [
            ([50, 57, 62, 66, 69], 38, True, True),    # Dmaj9 (Cascade horizon)
            ([50, 55, 59, 66, 69], 43, True, False),   # Gmaj7/D
            ([47, 54, 59, 62, 66], 47, True, False),   # Bm7
            ([45, 57, 61, 64, 69], 45, True, True),    # A6/9
        ],
    },
    {
        "id": "act06_comes_to_life",
        "title": "Act V — Bringing the Model to Life",
        "bars": 20,  # 40.0 s
        "cues": [("c11_living_sections", 1.0), ("c12_time_and_web", 18.8)],
        "chords": [
            ([50, 57, 62, 66, 69], 38, True, True),    # Dmaj9
            ([50, 55, 59, 64, 67], 38, True, False),   # Em7/D
            ([50, 54, 57, 61, 66], 42, True, True),    # F#m7/D
            ([50, 55, 59, 64, 69], 43, True, False),   # G6/9
        ],
    },
    {
        "id": "act07_music_and_tools",
        "title": "Act VI — Music to the Beats, Remote GPUs & Fabrica",
        "bars": 26,  # 52.0 s (21.2..26.4s = LIVE UNDUCKED CHORAL/HARP SPOTLIGHT!)
        "cues": [("c13_music_strategy", 1.0), ("c14_remote_gpus_fabrica", 26.4)],
        "chords": [
            ([50, 57, 62, 64, 69], 38, True, True),    # Lauds: Dadd9
            ([53, 57, 60, 64, 69], 41, True, True),    # Terce: Fmaj7
            ([50, 55, 59, 66, 69], 43, True, True),    # Sext: Gmaj7/D
            ([50, 57, 62, 66, 69], 38, True, True),    # Vespers: Dmaj9
        ],
    },
    {
        "id": "act08_epilogue",
        "title": "Epilogue — Full Circle",
        "bars": 12,  # 24.0 s
        "cues": [("c15_epilogue", 1.2)],
        "chords": [
            ([50, 55, 59, 66, 69], 43, True, True),    # Gmaj7/D
            ([50, 57, 61, 64, 69], 45, True, False),   # A6/D
            ([50, 57, 62, 66, 69], 38, True, True),    # Dmaj9
            ([50, 57, 62, 66, 74], 38, True, False),   # Dmaj9 (luminous final cadence)
        ],
    },
)


def build_midi(midi_out: Path) -> float:
    tempo = pm.bpm2tempo(120)  # Lively 120 BPM -> 1 bar = 2.00 s, 2 bars = 4.00 s pillar
    mf = pm.new_midi(title="Mount Angel Abbey Library - Making Of Documentary Score", tempo=tempo)
    tpb = mf.ticks_per_beat
    bar = tpb * 4
    eighth = tpb // 2

    choir = pm.Voice(mf, pm.V.choir_little_swell, channel=12)
    choir.set_pan(54, 0)

    solo = pm.Voice(mf, pm.V.solo_ooh, channel=8)
    solo.set_pan(76, 0)

    cello = pm.Instrument(mf, pm.I.cello, channel=1)
    cello.set_pan(60, 0)

    harp = pm.Instrument(mf, pm.I.orchestral_harp, channel=2)
    harp.set_pan(72, 0)

    vibe = pm.Instrument(mf, pm.I.vibraphone, channel=3)
    vibe.set_pan(52, 0)

    total_bars = 0
    for act in ACTS_SPEC:
        n_bars = int(act["bars"])
        chords = act["chords"]
        act_id = str(act["id"])
        is_epilogue = act_id == "act08_epilogue"

        for b in range(n_bars):
            chord_notes, bass_root, use_choir, use_solo = chords[(b // 2) % len(chords)]
            is_final_bar = is_epilogue and b >= n_bars - 2
            is_music_spotlight = act_id == "act07_music_and_tools" and 10 <= b <= 13

            # 1. Driving 8th-note Harp Arpeggio (kinetic forward momentum, softens on final cadence)
            if is_final_bar:
                harp.set_notes([chord_notes[1], chord_notes[2], chord_notes[4]], duration=bar - 40, offset=10, velocity=56)
                harp.set_rest(40)
                harp.set_volume(62, bar)
            else:
                arp_seq = [
                    chord_notes[0], chord_notes[2], chord_notes[3], chord_notes[4],
                    chord_notes[3], chord_notes[2], chord_notes[4], chord_notes[1],
                ]
                for step_i, note in enumerate(arp_seq):
                    vel = 68 if step_i in (0, 3, 6) else 50
                    if is_music_spotlight:
                        vel = min(92, vel + 14)
                    harp.set_note(note, duration=eighth - 12, velocity=vel)
                    harp.set_rest(12)
                harp.set_volume(82 if is_music_spotlight else 72, bar)

            # 2. Cello Foundation (warm resonant 2-bar bowed fifths)
            if b % 2 == 0 or b == n_bars - 1:
                dur_c = (bar * 2 - 40) if (b % 2 == 0 and b + 1 < n_bars) else (bar - 40)
                cello.set_notes([bass_root, bass_root + 7], duration=dur_c, offset=0, velocity=68 if is_music_spotlight else 60)
                cello.set_rest(40)
                half = dur_c // 2
                cello.ramp_volume_up(half, lo=42, hi=82 if is_music_spotlight else 72)
                cello.ramp_volume_down(dur_c + 40 - half, lo=42, hi=82 if is_music_spotlight else 72)

            # 3. Vibraphone Geometric Accents (marks phrase beats & visual cuts crisply)
            if not is_final_bar:
                v_notes = [chord_notes[4] + 12 if b % 4 == 0 else chord_notes[3] + 12, chord_notes[2] + 12]
                vibe.set_note(v_notes[0], duration=tpb * 2 - 20, velocity=56 if b % 2 == 0 else 44)
                vibe.set_rest(20)
                vibe.set_note(v_notes[1], duration=tpb * 2 - 20, velocity=42)
                vibe.set_rest(20)
                vibe.set_volume(66 if is_music_spotlight else 56, bar)
            else:
                vibe.set_note(74, duration=bar - 40, velocity=52)
                vibe.set_rest(40)
                vibe.set_volume(52, bar)

            # 4. Benedictine Swell Choir (enters on 2-bar harmonic pillars)
            if use_choir and (b % 2 == 0 or b == n_bars - 1):
                dur_ch = (bar * 2 - 60) if (b % 2 == 0 and b + 1 < n_bars) else (bar - 60)
                vel_ch = 84 if is_music_spotlight else 68
                choir.set_notes(chord_notes, duration=dur_ch, offset=12, velocity=vel_ch)
                choir.set_rest(60)
                half = int((dur_ch + 60) * 0.45)
                hi_vol = 96 if is_music_spotlight else 80
                choir.ramp_volume_up(half, lo=34, hi=hi_vol)
                choir.ramp_volume_down(dur_ch + 60 - half, lo=34, hi=hi_vol)
            elif not use_choir:
                choir.set_rest(bar)
                choir.set_volume(0, bar)

            # 5. Solo Ooh Cantus Highlight (blooms on photo-match reveals, valley vista & music spotlight)
            if (use_solo or is_music_spotlight) and b % 4 == 2:
                top = chord_notes[-1]
                solo.set_note(top, duration=tpb * 2 - 20, velocity=70 if is_music_spotlight else 58)
                solo.set_rest(20)
                solo.set_note(top + 2 if top < 72 else top - 2, duration=tpb * 2 - 40, velocity=64 if is_music_spotlight else 54)
                solo.set_rest(40)
                solo.ramp_volume_up(bar // 2, lo=30, hi=84 if is_music_spotlight else 70)
                solo.ramp_volume_down(bar - bar // 2, lo=30, hi=84 if is_music_spotlight else 70)
            else:
                solo.set_rest(bar)
                solo.set_volume(0, bar)

            total_bars += 1

    mf.save(str(midi_out))
    return total_bars * 2.0


def mix_full_master(
    music_wav: Path,
    narration_manifest_path: Path,
    master_wav_out: Path,
    total_duration_sec: float,
    sample_rate: int = 48000,
) -> dict[str, object]:
    """Place all 15 trimmed Argon III-C cues on the exact Act grid and duck music smoothly."""
    narr_items = {x["id"]: x for x in json.loads(narration_manifest_path.read_text(encoding="utf-8"))}
    total_samples = round(total_duration_sec * sample_rate)

    music = _read_wav_float_stereo(music_wav, target_sr=sample_rate)
    if len(music) < total_samples:
        music = np.vstack([music, np.zeros((total_samples - len(music), 2), dtype=np.float32)])
    else:
        music = music[:total_samples]

    m_peak = float(np.max(np.abs(music)))
    if m_peak > 1e-4:
        music = music * (0.86 / m_peak)

    # Global music gain envelope (0.36 nominal, blooms to 0.56 during Act VI musical spotlight!)
    music_env = np.full(total_samples, 0.36, dtype=np.float32)

    # Fade in & out
    n_in = round(1.2 * sample_rate)
    music_env[:n_in] *= 0.5 * (1.0 - np.cos(np.linspace(0.0, math.pi, n_in, dtype=np.float32)))
    n_out = round(3.2 * sample_rate)
    music_env[-n_out:] *= 0.5 * (1.0 + np.cos(np.linspace(0.0, math.pi, n_out, dtype=np.float32)))

    voice_track = np.zeros((total_samples, 2), dtype=np.float32)
    duck_curve = np.ones(total_samples, dtype=np.float32)

    timeline_acts: list[dict[str, object]] = []
    t_act = 0.0
    for act in ACTS_SPEC:
        dur_act = float(act["bars"]) * 2.0
        act_cues_out: list[dict[str, object]] = []

        # Swell music gracefully during Act VI's 5.2s musical spotlight window
        if act["id"] == "act07_music_and_tools":
            s0 = round((t_act + 21.0) * sample_rate)
            s1 = round((t_act + 26.2) * sample_rate)
            music_env[s0:s1] = 0.56

        for cue_id, rel_start in act["cues"]:
            item = narr_items[cue_id]
            wav_p = MAKING_DIR / str(item["wav"])
            raw_v = _read_wav_float_stereo(wav_p, target_sr=sample_rate)
            trimmed = _trim_leading_trailing_silence(raw_v, sample_rate)
            v_peak = float(np.max(np.abs(trimmed)))
            if v_peak > 1e-4:
                trimmed = trimmed * (0.92 / v_peak)

            abs_start = t_act + float(rel_start)
            i0 = round(abs_start * sample_rate)
            i1 = min(total_samples, i0 + len(trimmed))
            n_copy = max(0, i1 - i0)
            if n_copy > 0:
                voice_track[i0:i1] += trimmed[:n_copy]
                # Smooth cosine ducking (-11 dB -> factor 0.42 during narration)
                duck_target = 0.42
                r_dn = int(0.45 * sample_rate)
                r_up = int(0.65 * sample_rate)
                d0 = max(0, i0 - r_dn)
                d3 = min(total_samples, i1 + r_up)
                if i0 > d0:
                    w = 0.5 * (1.0 - np.cos(np.linspace(0.0, math.pi, i0 - d0, dtype=np.float32)))
                    duck_curve[d0:i0] = np.minimum(duck_curve[d0:i0], 1.0 - (1.0 - duck_target) * w)
                duck_curve[i0:i1] = np.minimum(duck_curve[i0:i1], duck_target)
                if d3 > i1:
                    w = 0.5 * (1.0 - np.cos(np.linspace(0.0, math.pi, d3 - i1, dtype=np.float32)))
                    duck_curve[i1:d3] = np.minimum(duck_curve[i1:d3], duck_target + (1.0 - duck_target) * w)

            dur_s = n_copy / float(sample_rate)
            act_cues_out.append(
                {
                    "id": cue_id,
                    "start_sec": round(abs_start, 3),
                    "end_sec": round(abs_start + dur_s, 3),
                    "rel_start_sec": round(float(rel_start), 3),
                    "duration_sec": round(dur_s, 3),
                }
            )

        timeline_acts.append(
            {
                "id": act["id"],
                "title": act["title"],
                "start_sec": round(t_act, 3),
                "end_sec": round(t_act + dur_act, 3),
                "duration_sec": round(dur_act, 3),
                "bars": int(act["bars"]),
                "cues": act_cues_out,
            }
        )
        t_act += dur_act

    mixed = music * (music_env * duck_curve)[:, None] + voice_track
    peak = float(np.max(np.abs(mixed)))
    if peak > 0.96:
        mixed = mixed * (0.96 / peak)

    pcm16 = np.clip(mixed * 32767.0, -32768.0, 32767.0).astype(np.int16)
    with wave.open(str(master_wav_out), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm16.tobytes())

    timeline = {
        "bpm": 120,
        "bar_sec": 2.0,
        "total_duration_sec": round(total_duration_sec, 3),
        "peak_linear": round(float(np.max(np.abs(mixed))), 4),
        "acts": timeline_acts,
    }
    (MAKING_DIR / "timeline_audio.json").write_text(json.dumps(timeline, indent=2) + "\n", encoding="utf-8")
    return timeline


def main() -> None:
    midi_path = MAKING_DIR / "making_of_score.mid"
    music_wav = MAKING_DIR / "making_of_music.wav"
    master_wav = MAKING_DIR / "making_of_master.wav"
    narr_man = MAKING_DIR / "narration" / "narration_manifest.json"

    print("[score] 1/3 Composing lively 120 BPM D-modal Benedictine score...")
    total_sec = build_midi(midi_path)
    print(f"[score] 2/3 Rendering MIDI via TiMidity ({total_sec:.1f} s)...")
    render_midi_with_timidity(midi_path, music_wav)
    print("[score] 3/3 Mixing 15 Argon III-C narration cues + ducked stereo master...")
    tl = mix_full_master(music_wav, narr_man, master_wav, total_sec)
    print(f"[done] Master WAV ready: {master_wav.name} ({tl['total_duration_sec']:.1f} s, peak={tl['peak_linear']})")
    for a in tl["acts"]:
        cues_str = ", ".join(f"{c['id']}[{c['rel_start_sec']:.1f}-{c['rel_start_sec'] + c['duration_sec']:.1f}s]" for c in a["cues"])
        print(f"  {a['id']:22s} | {a['start_sec']:5.1f}..{a['end_sec']:5.1f}s ({a['duration_sec']:4.1f}s) | {cues_str}")


if __name__ == "__main__":
    main()
