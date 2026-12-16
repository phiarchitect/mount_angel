#!/usr/bin/env python3
"""120 BPM D-modal Benedictine documentary score, ducked master WAV & SRT generator.

Aligns all 12 plain-spoken Argon III-C cues onto an exact 2.00 s bar grid
(`212.0 s` total = 106 bars across 6 chronological structural chapters) with
generous breathing room between cues.
"""

from __future__ import annotations

import json
import math
import re
import sys
import wave
from pathlib import Path

import numpy as np

BONES_DIR = Path(__file__).resolve().parent
VIDEOS_DIR = BONES_DIR.parent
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

STYLE_TAG_RE = re.compile(r"\[style:[^\]]+\]\s*")

CHAPTERS_SPEC: tuple[dict[str, object], ...] = (
    {
        "id": "ch01_horizontal_split",
        "title": "Excavation, Caissons & Lower Slab",
        "bars": 18,  # 36.0 s
        "cues": [("c01_excavation", 2.0), ("c02_footings_slab", 16.0)],
        "chords": [
            ([50, 57, 62, 65, 69], 38, True, False),   # Dm9
            ([53, 57, 60, 64, 69], 41, True, False),   # Fmaj7
            ([48, 55, 60, 64, 67], 36, False, False),  # Cmaj7
            ([45, 57, 62, 64, 69], 45, True, False),   # A7sus4
        ],
    },
    {
        "id": "ch02_hillside_concrete",
        "title": "H-Columns, Formwork & Monolithic Level 2",
        "bars": 20,  # 40.0 s
        "cues": [("c03_lower_hcols", 2.0), ("c04_l2_formwork_pour", 18.0)],
        "chords": [
            ([50, 57, 62, 65, 69], 38, True, False),   # Dm9
            ([55, 58, 62, 65, 69], 43, True, False),   # Gm9
            ([53, 57, 60, 64, 69], 41, False, True),   # Fmaj7
            ([57, 62, 64, 67, 69], 45, True, False),   # A7sus4
        ],
    },
    {
        "id": "ch03_transfer_saddles",
        "title": "Bearing Walls, Mezzanine & Level 3",
        "bars": 18,  # 36.0 s
        "cues": [("c05_walls_mezz", 2.0), ("c06_upper_cols", 20.0)],
        "chords": [
            ([50, 57, 62, 64, 69], 38, True, False),   # Dadd9
            ([46, 53, 58, 62, 65], 46, True, False),   # Bbmaj7
            ([48, 55, 60, 64, 69], 48, True, True),    # C6/9
            ([50, 57, 62, 66, 69], 38, True, False),   # Dmaj9
        ],
    },
    {
        "id": "ch04_scoop_and_ring",
        "title": "Steel Handoff: Saddles, Fan & Well Beams",
        "bars": 18,  # 36.0 s
        "cues": [("c07_saddles_fan", 2.0), ("c08_purlins_eaves", 18.0)],
        "chords": [
            ([50, 57, 62, 66, 69], 38, True, True),    # Dmaj9
            ([50, 55, 59, 64, 67], 38, True, False),   # Em7/D
            ([53, 57, 60, 64, 69], 41, True, False),   # Fmaj7
            ([45, 57, 61, 64, 69], 45, True, True),    # A6/9
        ],
    },
    {
        "id": "ch05_auditorium_and_canopy",
        "title": "Cantilever Scoop Trusses, Section & South Wing",
        "bars": 20,  # 40.0 s
        "cues": [("c09_scoop_clamps", 2.0), ("c10_aud_canopy", 20.0)],
        "chords": [
            ([50, 55, 59, 66, 69], 43, True, False),   # Gmaj7/D
            ([47, 54, 59, 62, 66], 47, True, True),    # Bm7
            ([50, 54, 57, 61, 66], 42, True, False),   # F#m7/D
            ([45, 57, 62, 64, 69], 45, True, False),   # A7sus4
        ],
    },
    {
        "id": "ch06_bones_of_light_reprise",
        "title": "Enclosure & Northern Light",
        "bars": 15,  # 30.0 s
        "cues": [("c11_enclosure", 2.0), ("c12_bones_of_light", 17.0)],
        "chords": [
            ([50, 55, 59, 66, 69], 43, True, True),    # Gmaj7/D
            ([50, 57, 61, 64, 69], 45, True, False),   # A6/D
            ([50, 57, 62, 66, 69], 38, True, True),    # Dmaj9
            ([50, 57, 62, 66, 74], 38, True, False),   # Dmaj9 final cadence
        ],
    },
)


def _format_srt_ts(seconds: float) -> str:
    ms_total = max(0, round(seconds * 1000.0))
    hrs = ms_total // 3_600_000
    rem = ms_total % 3_600_000
    mins = rem // 60_000
    rem %= 60_000
    secs = rem // 1000
    ms = rem % 1000
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{ms:03d}"


def build_midi(midi_out: Path) -> float:
    tempo = pm.bpm2tempo(120)
    mf = pm.new_midi(title="Mount Angel Abbey Library - Bones of Light", tempo=tempo)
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
    for ch in CHAPTERS_SPEC:
        n_bars = int(ch["bars"])
        chords = ch["chords"]
        ch_id = str(ch["id"])
        is_finale = ch_id == "ch06_bones_of_light_reprise"

        for b in range(n_bars):
            chord_notes, bass_root, use_choir, use_solo = chords[(b // 2) % len(chords)]
            is_final_cadence = is_finale and b >= n_bars - 2

            if is_final_cadence:
                harp.set_notes([chord_notes[1], chord_notes[2], chord_notes[4]], duration=bar - 40, offset=10, velocity=56)
                harp.set_rest(40)
                harp.set_volume(62, bar)
            else:
                arp_seq = [
                    chord_notes[0], chord_notes[2], chord_notes[3], chord_notes[4],
                    chord_notes[3], chord_notes[2], chord_notes[4], chord_notes[1],
                ]
                for step_i, note in enumerate(arp_seq):
                    vel = 64 if step_i in (0, 3, 6) else 48
                    harp.set_note(note, duration=eighth - 12, velocity=vel)
                    harp.set_rest(12)
                harp.set_volume(70, bar)

            if b % 2 == 0 or b == n_bars - 1:
                dur_c = (bar * 2 - 40) if (b % 2 == 0 and b + 1 < n_bars) else (bar - 40)
                cello.set_notes([bass_root, bass_root + 7], duration=dur_c, offset=0, velocity=58)
                cello.set_rest(40)
                half = dur_c // 2
                cello.ramp_volume_up(half, lo=40, hi=72)
                cello.ramp_volume_down(dur_c + 40 - half, lo=40, hi=72)

            if not is_final_cadence:
                v_notes = [chord_notes[4] + 12 if b % 4 == 0 else chord_notes[3] + 12, chord_notes[2] + 12]
                vibe.set_note(v_notes[0], duration=tpb * 2 - 20, velocity=52 if b % 2 == 0 else 42)
                vibe.set_rest(20)
                vibe.set_note(v_notes[1], duration=tpb * 2 - 20, velocity=40)
                vibe.set_rest(20)
                vibe.set_volume(54, bar)
            else:
                vibe.set_note(74, duration=bar - 40, velocity=50)
                vibe.set_rest(40)
                vibe.set_volume(50, bar)

            if use_choir and (b % 2 == 0 or b == n_bars - 1):
                dur_ch = (bar * 2 - 60) if (b % 2 == 0 and b + 1 < n_bars) else (bar - 60)
                choir.set_notes(chord_notes, duration=dur_ch, offset=12, velocity=64)
                choir.set_rest(60)
                half = int((dur_ch + 60) * 0.45)
                choir.ramp_volume_up(half, lo=32, hi=76)
                choir.ramp_volume_down(dur_ch + 60 - half, lo=32, hi=76)
            elif not use_choir:
                choir.set_rest(bar)
                choir.set_volume(0, bar)

            if use_solo and b % 4 == 2:
                top = chord_notes[-1]
                solo.set_note(top, duration=tpb * 2 - 20, velocity=56)
                solo.set_rest(20)
                solo.set_note(top + 2 if top < 72 else top - 2, duration=tpb * 2 - 40, velocity=52)
                solo.set_rest(40)
                solo.ramp_volume_up(bar // 2, lo=30, hi=68)
                solo.ramp_volume_down(bar - bar // 2, lo=30, hi=68)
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
    srt_out: Path,
    total_duration_sec: float,
    sample_rate: int = 48000,
) -> dict[str, object]:
    """Place all 12 Argon III-C cues on the 6-chapter bar grid and verify non-overlap."""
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

    music_env = np.full(total_samples, 0.36, dtype=np.float32)
    n_in = round(1.2 * sample_rate)
    music_env[:n_in] *= 0.5 * (1.0 - np.cos(np.linspace(0.0, math.pi, n_in, dtype=np.float32)))
    n_out = round(3.2 * sample_rate)
    music_env[-n_out:] *= 0.5 * (1.0 + np.cos(np.linspace(0.0, math.pi, n_out, dtype=np.float32)))

    voice_track = np.zeros((total_samples, 2), dtype=np.float32)
    duck_curve = np.ones(total_samples, dtype=np.float32)

    timeline_chapters: list[dict[str, object]] = []
    srt_lines: list[str] = []
    srt_idx = 1
    t_ch = 0.0

    for ch in CHAPTERS_SPEC:
        dur_ch = float(ch["bars"]) * 2.0
        ch_cues_out: list[dict[str, object]] = []
        prev_rel_end = 0.0

        for cue_idx, (cue_id, rel_start) in enumerate(ch["cues"]):
            item = narr_items[cue_id]
            wav_p = BONES_DIR / str(item["wav"])
            raw_v = _read_wav_float_stereo(wav_p, target_sr=sample_rate)
            trimmed = _trim_leading_trailing_silence(raw_v, sample_rate)
            v_peak = float(np.max(np.abs(trimmed)))
            if v_peak > 1e-4:
                trimmed = trimmed * (0.92 / v_peak)

            dur_s = len(trimmed) / float(sample_rate)
            rel_s = float(rel_start)
            if cue_idx > 0 and rel_s - prev_rel_end < 1.5:
                adjusted = round(prev_rel_end + 1.5, 2)
                print(f"  [shift] {cue_id} shifted {rel_s:.2f}s -> {adjusted:.2f}s to keep >= 1.5s gap")
                rel_s = adjusted

            if rel_s + dur_s > dur_ch - 1.5:
                raise RuntimeError(
                    f"Cue {cue_id} ({rel_s:.2f}s + {dur_s:.2f}s = {rel_s + dur_s:.2f}s) "
                    f"leaves < 1.5s tail in {ch['id']} ({dur_ch:.1f}s)"
                )

            abs_start = t_ch + rel_s
            i0 = round(abs_start * sample_rate)
            i1 = min(total_samples, i0 + len(trimmed))
            n_copy = max(0, i1 - i0)
            if n_copy > 0:
                voice_track[i0:i1] += trimmed[:n_copy]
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

            abs_end = abs_start + (n_copy / float(sample_rate))
            prev_rel_end = rel_s + (n_copy / float(sample_rate))

            ch_cues_out.append(
                {
                    "id": cue_id,
                    "start_sec": round(abs_start, 3),
                    "end_sec": round(abs_end, 3),
                    "rel_start_sec": round(rel_s, 3),
                    "duration_sec": round(n_copy / float(sample_rate), 3),
                }
            )
            clean_caption = STYLE_TAG_RE.sub("", str(item["text"])).strip()
            srt_lines.append(f"{srt_idx}\n{_format_srt_ts(abs_start)} --> {_format_srt_ts(abs_end)}\n{clean_caption}\n")
            srt_idx += 1

        timeline_chapters.append(
            {
                "id": ch["id"],
                "title": ch["title"],
                "start_sec": round(t_ch, 3),
                "end_sec": round(t_ch + dur_ch, 3),
                "duration_sec": round(dur_ch, 3),
                "bars": int(ch["bars"]),
                "cues": ch_cues_out,
            }
        )
        t_ch += dur_ch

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

    srt_out.write_text("\n".join(srt_lines), encoding="utf-8")

    timeline = {
        "bpm": 120,
        "bar_sec": 2.0,
        "total_duration_sec": round(total_duration_sec, 3),
        "peak_linear": round(float(np.max(np.abs(mixed))), 4),
        "chapters": timeline_chapters,
    }
    (BONES_DIR / "timeline_audio.json").write_text(json.dumps(timeline, indent=2) + "\n", encoding="utf-8")
    return timeline


def main() -> None:
    midi_path = BONES_DIR / "bones_of_light_score.mid"
    music_wav = BONES_DIR / "bones_of_light_music.wav"
    master_wav = BONES_DIR / "bones_of_light_master.wav"
    srt_path = BONES_DIR / "mount_angel_bones_of_light_qhd.srt"
    narr_man = BONES_DIR / "narration" / "narration_manifest.json"

    print("[score] 1/3 Composing 120 BPM D-modal Benedictine score...")
    total_sec = build_midi(midi_path)
    print(f"[score] 2/3 Rendering MIDI via TiMidity ({total_sec:.1f} s)...")
    render_midi_with_timidity(midi_path, music_wav)
    print("[score] 3/3 Mixing 12 Argon III-C cues + ducked master WAV & SRT...")
    tl = mix_full_master(music_wav, narr_man, master_wav, srt_path, total_sec)
    print(f"[done] Master WAV ready: {master_wav.name} ({tl['total_duration_sec']:.1f} s, peak={tl['peak_linear']})")
    for ch in tl["chapters"]:
        cues_str = ", ".join(f"{c['id']}[{c['rel_start_sec']:.1f}-{c['rel_start_sec'] + c['duration_sec']:.1f}s]" for c in ch["cues"])
        print(f"  {ch['id']:26s} | {ch['start_sec']:5.1f}..{ch['end_sec']:5.1f}s ({ch['duration_sec']:4.1f}s) | {cues_str}")


if __name__ == "__main__":
    main()
