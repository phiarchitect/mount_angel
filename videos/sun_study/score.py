"""Mount Angel Abbey Library — Course of Light (40.0s Light-Awakening Score).

Aligned strictly to the approved 10-bar (60 BPM -> 1 bar = 4.00 s = 2.0 solar hours)
single-camera sun study timeline (`sun_study_film_and_music_design.md`):
  - Bar  1 (00–04s): 04:00 AM held    — In the Dark (bare cello D2–A2 pedal from silence)
  - Bar  2 (04–08s): 04:00 → 06:00 AM — First Light & Sunrise (crystalline harp/vibes fifths)
  - Bar  3 (08–12s): 06:00 → 08:00 AM — Morning Sun Enters (warm Solo Ooh D-Dorian arch)
  - Bar  4 (12–16s): 08:00 → 10:00 AM — 08:30 AM Library Opens (Swell Choir Dmaj9 bloom!)
  - Bars 5–7 (16–28s): 10:00 → 16:00  — Radiant Midday Plateau (Gmaj7 → Em9 → A11 → Dmaj9)
  - Bar  8 (28–32s): 16:00 → 18:00 PM — Golden Afternoon (subdominant G2–D3 warmth)
  - Bar  9 (32–36s): 18:00 → 20:30 PM — Sunset & Blue Hour Lantern (Little Swell Choir hush)
  - Bar 10 (36–40s): 20:30 → 22:00 PM — Closing Dim & Return to Dark (cello exhale to silence)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

SEG_DIR = Path(__file__).resolve().parent
VIDEOS_DIR = SEG_DIR.parent
MIDIATOR_SRC = Path("/home/phi/PROJECTS/harmonic-resonance/midiator/src")
sys.path.insert(0, str(VIDEOS_DIR))
if MIDIATOR_SRC.exists():
    sys.path.insert(0, str(MIDIATOR_SRC))

import harmonic_resonance.midiator as pm
from compose_score import mix_segment_master_wav, render_midi_with_timidity

DURATION_SEC = 40.0  # 10 bars @ 60 BPM (1 bar = 4.00 s = 2 solar hours)


def build_midi(midi_out: Path) -> Path:
    """Compose the 10-bar D-modal Course of Light score responding to light & fixtures."""
    tempo = pm.bpm2tempo(60)  # 60 BPM -> 1 beat = 1.00 s, 1 bar = 4.00 s
    mf = pm.new_midi(title="Mount Angel Abbey Library - Course of Light", tempo=tempo)
    tpb = mf.ticks_per_beat
    bar = tpb * 4
    half = tpb * 2
    beat = tpb

    # KBH Real & Swell Choir voices (Bank 1)
    choir_swell = pm.Voice(mf, pm.V.choir_swell, channel=12)
    choir_swell.set_pan(56, 0)

    choir_hush = pm.Voice(mf, pm.V.choir_little_swell, channel=11)
    choir_hush.set_pan(72, 0)

    solo = pm.Voice(mf, pm.V.solo_ooh, channel=8)
    solo.set_pan(68, 0)

    # FluidR3 GM acoustic ensemble (Bank 0)
    cello = pm.Instrument(mf, pm.I.cello, channel=1)
    cello.set_pan(62, 0)

    harp = pm.Instrument(mf, pm.I.orchestral_harp, channel=2)
    harp.set_pan(48, 0)

    vibes = pm.Instrument(mf, pm.I.vibraphone, channel=3)
    vibes.set_pan(78, 0)

    # -------------------------------------------------------------------------
    # 1. CELLO FOUNDATION (Bars 1..10): Emerges from silence, grounds every shift
    # -------------------------------------------------------------------------
    cello_bars: list[tuple[list[int], int, int, int, int]] = [
        # (notes, vel, lo, hi, end_lo)
        ([38, 45], 44, 14, 54, 54),  # Bar 1 (04:00 Dark): bare D2-A2 drone from silence
        ([38, 45], 50, 50, 62, 56),  # Bar 2 (04-06 Dawn): steady D2-A2 warmth
        ([38, 45, 52], 56, 54, 68, 62),  # Bar 3 (06-08 Morning): adds open E3 fifth
        ([38, 45, 50], 68, 62, 84, 72),  # Bar 4 (08-10 Opens!): rich D2-A2-D3 bloom
        ([43, 50], 66, 66, 80, 68),  # Bar 5 (10-12 Late Morn): G2-D3 subdominant lift
        ([40, 47, 52], 64, 64, 78, 66),  # Bar 6 (12-14 Zenith): E2-B2-E3 luminous expanse
        ([45, 52, 57], 64, 62, 76, 62),  # Bar 7 (14-16 Afternoon): A2-E3-A3 warm poise
        ([43, 50, 55], 60, 60, 72, 56),  # Bar 8 (16-18 Golden Hr): G2-D3-G3 amber warmth
        ([38, 45], 52, 56, 64, 46),  # Bar 9 (18-20:30 Dusk): settles back to D2-A2
        ([38, 45], 42, 46, 48, 8),  # Bar 10 (20:30-22 Dark): quiet exhale into stillness
    ]
    for notes, vel, lo, hi, end_lo in cello_bars:
        cello.set_notes(notes, duration=bar - 30, offset=0, velocity=vel)
        cello.set_rest(30)
        cello.ramp_volume_up(half, lo=lo, hi=hi)
        cello.ramp_volume_down(bar - half, lo=end_lo, hi=hi)

    # -------------------------------------------------------------------------
    # 2. FULL SWELL CHOIR (Bars 1..10): Dormant in dark; blooms on 08:30 Opening!
    # -------------------------------------------------------------------------
    # Bars 1..3 silent in full choir (let hush choir + solo carry dawn)
    for _ in range(3):
        choir_swell.set_rest(bar)
        choir_swell.set_volume(0, bar)

    # Bar 4 (12.0-16.0 s -> 08:00-10:00 AM): Enters right on 08:30 AM ignition (beat 2 / 13.0 s)!
    choir_swell.set_rest(beat)
    choir_swell.set_notes([50, 54, 57, 64, 66, 69], duration=beat * 3 - 40, offset=12, velocity=76)
    choir_swell.set_rest(40)
    choir_swell.set_volume(0, beat)
    choir_swell.ramp_volume_up(int(beat * 1.8), lo=26, hi=96)
    choir_swell.ramp_volume_down(beat * 3 - int(beat * 1.8), lo=58, hi=96)

    # Bars 5..8: Unhurried radiant midday & golden afternoon swells
    swell_midday = [
        ([50, 55, 59, 62, 66], 74, 48, 92),  # Bar 5 (10-12): Gmaj7/D
        ([52, 55, 59, 62, 66], 74, 48, 94),  # Bar 6 (12-14 Zenith): Em9 radiant
        ([50, 55, 57, 62, 64], 70, 44, 86),  # Bar 7 (14-16): A11/D poised
        ([50, 55, 59, 64, 66], 66, 40, 80),  # Bar 8 (16-18 Golden): Gmaj9/D warm descent
    ]
    for chord, vel, lo, hi in swell_midday:
        choir_swell.set_notes(chord, duration=bar - 48, offset=10, velocity=vel)
        choir_swell.set_rest(48)
        choir_swell.ramp_volume_up(int(bar * 0.48), lo=lo, hi=hi)
        choir_swell.ramp_volume_down(bar - int(bar * 0.48), lo=lo, hi=hi)

    # Bars 9..10: Full swell releases cleanly so Little Swell Choir carries Vespers hush
    for _ in range(2):
        choir_swell.set_rest(bar)
        choir_swell.set_volume(0, bar)

    # -------------------------------------------------------------------------
    # 3. LITTLE SWELL CHOIR (Dawn breath in Bar 2–3, Blue Hour Vespers in Bar 9–10)
    # -------------------------------------------------------------------------
    # Bar 1: silent
    choir_hush.set_rest(bar)
    choir_hush.set_volume(0, bar)

    # Bar 2 (04-06 Dawn): Bare open fifth breathing into the plaster scoop
    choir_hush.set_notes([50, 57, 62], duration=bar - 40, offset=16, velocity=50)
    choir_hush.set_rest(40)
    choir_hush.ramp_volume_up(half, lo=16, hi=56)
    choir_hush.ramp_volume_down(bar - half, lo=28, hi=56)

    # Bar 3 (06-08 Morning): Dsus2 warming toward 08:30
    choir_hush.set_notes([50, 57, 62, 64], duration=bar - 40, offset=12, velocity=58)
    choir_hush.set_rest(40)
    choir_hush.ramp_volume_up(int(bar * 0.65), lo=28, hi=68)
    choir_hush.ramp_volume_down(bar - int(bar * 0.65), lo=44, hi=68)

    # Bars 4..8: Soft inner halo backing full choir at midday
    hush_mid = [
        ([50, 57, 62, 66], 54, 34, 62),  # Bar 4: D
        ([50, 55, 59, 66], 52, 32, 60),  # Bar 5: Gmaj7
        ([52, 59, 64, 66], 54, 34, 64),  # Bar 6: Em9
        ([50, 57, 62, 64], 50, 30, 58),  # Bar 7: A11/D
        ([50, 55, 62, 64], 52, 32, 62),  # Bar 8: G6/9
    ]
    for chord, vel, lo, hi in hush_mid:
        choir_hush.set_notes(chord, duration=bar - 48, offset=10, velocity=vel)
        choir_hush.set_rest(48)
        choir_hush.ramp_volume_up(half, lo=lo, hi=hi)
        choir_hush.ramp_volume_down(bar - half, lo=lo, hi=hi)

    # Bar 9 (18-20:30 Sunset & Blue Hour): Intimate Vespers lantern glow (Dadd9)
    choir_hush.set_notes([50, 54, 57, 62, 64], duration=bar - 36, offset=10, velocity=64)
    choir_hush.set_rest(36)
    choir_hush.ramp_volume_up(int(bar * 0.45), lo=38, hi=78)
    choir_hush.ramp_volume_down(bar - int(bar * 0.45), lo=44, hi=78)

    # Bar 10 (20:30-22:00 Closing Dim @ 21:30 = beat 2.5): Releases smoothly into dark
    choir_hush.set_notes([50, 57, 62], duration=int(beat * 2.5), offset=12, velocity=50)
    choir_hush.set_rest(bar - int(beat * 2.5))
    choir_hush.ramp_volume_down(int(beat * 2.5), lo=8, hi=46)
    choir_hush.set_volume(0, bar - int(beat * 2.5))

    # -------------------------------------------------------------------------
    # 4. SOLO OOH VOICE: Awakens with morning sun (Bar 3), crowns zenith (Bar 6),
    #    descends gently at golden hour (Bar 8)
    # -------------------------------------------------------------------------
    solo_bars: list[list[tuple[int, int]] | None] = [
        None,  # Bar 1: Dark
        None,  # Bar 2: First light
        [(69, half), (71, beat), (74, beat)],  # Bar 3 (06-08): A4 -> B4 -> D5 awakening arch
        [(78, half), (76, half)],  # Bar 4 (08-10): F#5 -> E5 opening radiance
        None,  # Bar 5: Space for architecture
        [(74, half), (78, beat), (81, beat)],  # Bar 6 (12-14 Zenith): D5 -> F#5 -> A5 noon peak
        [(76, half), (74, half)],  # Bar 7 (14-16): E5 -> D5 serene plateau
        [(78, beat), (76, beat), (74, half)],  # Bar 8 (16-18 Golden): graceful evening cadence
        [(73, half), (74, half)],  # Bar 9 (18-20:30 Blue Hour): quiet C#5 -> D5 vespers sigh
        None,  # Bar 10: Return to dark
    ]
    for phrase in solo_bars:
        if phrase is None:
            solo.set_rest(bar)
            solo.set_volume(0, bar)
        else:
            for note, dur in phrase:
                solo.set_note(note, duration=dur - 24, velocity=62)
                solo.set_rest(24)
            solo.ramp_volume_up(int(bar * 0.48), lo=28, hi=76)
            solo.ramp_volume_down(bar - int(bar * 0.48), lo=26, hi=76)

    # -------------------------------------------------------------------------
    # 5. ORCHESTRAL HARP: Crystalline dawn fifths -> flowing midday ripples -> twilight
    # -------------------------------------------------------------------------
    harp_patterns: list[list[int] | None] = [
        None,  # Bar 1: Dark stillness
        [74, 81, 76, 81],  # Bar 2 (04-06 Dawn): high crystalline fifths D5-A5-E5-A5
        [62, 69, 74, 76],  # Bar 3 (06-08 Morning): D4-A4-D5-E5 gentle upward motion
        [62, 66, 69, 74],  # Bar 4 (08-10 Opens): luminous D major arpeggio
        [62, 67, 71, 78],  # Bar 5 (10-12): Gmaj7 shimmer
        [64, 67, 71, 78],  # Bar 6 (12-14 Zenith): Em9 bright arc
        [64, 69, 74, 76],  # Bar 7 (14-16): A11/D sunlit drift
        [62, 67, 71, 74],  # Bar 8 (16-18 Golden): warm amber descent
        [62, 66, 69, 64],  # Bar 9 (18-20:30 Blue Hr): intimate lantern glow
        [74, 69],  # Bar 10 (20:30-22 Dark): final pale two-note harmonic then silence
    ]
    for idx, pat in enumerate(harp_patterns):
        if pat is None:
            harp.set_rest(bar)
            harp.set_volume(0, bar)
        elif idx == 9:
            # Final dissolving two-note sigh on beats 1–2, silence on beats 3–4
            harp.set_note(pat[0], duration=beat - 20, velocity=42)
            harp.set_rest(20)
            harp.set_note(pat[1], duration=beat - 20, velocity=32)
            harp.set_rest(half + 20)
            harp.ramp_volume_down(half, lo=10, hi=48)
            harp.set_volume(0, half)
        else:
            for b_i, hn in enumerate(pat):
                vel = 52 if b_i == 0 else 42
                if idx == 1:
                    vel -= 6
                harp.set_note(hn, duration=beat - 20, velocity=vel)
                harp.set_rest(20)
            vol = 48 if idx in (1, 8) else 60
            harp.set_volume(vol, bar)

    # -------------------------------------------------------------------------
    # 6. VIBRAPHONE: Delicate architectural pulse tracking the solar clock
    # -------------------------------------------------------------------------
    vibe_patterns: list[list[int] | None] = [
        None,  # Bar 1: Dark
        [74, 69],  # Bar 2 (04-06 Dawn): half-bar dawn chimes
        [69, 62, 74, 69],  # Bar 3 (06-08): gentle morning pulse
        [74, 69, 66, 69],  # Bar 4 (08-10 Opens): warm glow
        [71, 66, 67, 62],  # Bar 5 (10-12)
        [76, 71, 67, 64],  # Bar 6 (12-14 Zenith)
        [74, 69, 64, 69],  # Bar 7 (14-16)
        [71, 67, 64, 62],  # Bar 8 (16-18 Golden)
        [69, 62],  # Bar 9 (18-20:30 Blue Hour): slow half-bar vespers resonance
        None,  # Bar 10: Stillness
    ]
    for idx, pat in enumerate(vibe_patterns):
        if pat is None:
            vibes.set_rest(bar)
            vibes.set_volume(0, bar)
        elif len(pat) == 2:
            for vn in pat:
                vibes.set_note(vn, duration=half - 30, velocity=38)
                vibes.set_rest(30)
            vibes.set_volume(44, bar)
        else:
            for b_i, vn in enumerate(pat):
                vibes.set_note(vn, duration=beat - 24, velocity=44 if b_i == 0 else 36)
                vibes.set_rest(24)
            vibes.set_volume(52, bar)

    midi_out.parent.mkdir(parents=True, exist_ok=True)
    mf.save(str(midi_out))
    return midi_out


def main() -> None:
    midi_path = SEG_DIR / "course_of_light_score.mid"
    music_wav = SEG_DIR / "course_of_light_music.wav"
    master_wav = SEG_DIR / "course_of_light.wav"

    print("[Course of Light] 1/2 Building 10-bar light-responsive MIDI score...")
    build_midi(midi_path)
    render_midi_with_timidity(midi_path, music_wav)

    print("[Course of Light] 2/2 Mastering 48 kHz stereo WAV (pure music, dark intro/outro)...")
    stats = mix_segment_master_wav(
        music_wav=music_wav,
        narration_wav=None,
        master_wav_out=master_wav,
        duration_sec=DURATION_SEC,
        music_gain=0.82,
        fade_in_sec=2.2,
        fade_out_sec=3.4,
    )
    print(f"[Course of Light] Complete -> {master_wav} | {json.dumps(stats)}")


if __name__ == "__main__":
    main()
