"""Mount Angel Abbey Library — Course of Light 24-Hour Midnight-to-Midnight Score (52.0s).

Aligned strictly to the 13-bar (60 BPM -> 1 bar = 4.00 s = 2.0 solar hours) Midnight-to-Midnight
single-camera celestial & diurnal sun study (`00:00 AM -> 24:00 Midnight`):
  - Bar  1 (00–04s): 12:00 AM held    — Midnight Vigil & Title (cello D2–A2 + high starlight harmonics)
  - Bar  2 (04–08s): 00:00 → 02:00 AM — Wheeling Stars & Moonlit Clouds (hushed Matins fifths)
  - Bar  3 (08–12s): 02:00 → 04:00 AM — Pre-Dawn Watch & First Astronomical Glow
  - Bar  4 (12–16s): 04:00 → 06:00 AM — Rose-Gold Dawn Clouds & Sunrise over Mt. Hood
  - Bar  5 (16–20s): 06:00 → 08:00 AM — Morning Sun Enters (warm Solo Ooh D-Dorian arch)
  - Bar  6 (20–24s): 08:00 → 10:00 AM — 08:30 AM Library Opens (Full Swell Choir Dmaj9 bloom!)
  - Bars 7–9 (24–36s): 10:00 → 16:00  — Radiant Midday Plateau (Gmaj7 → Em9 Zenith → A11/D)
  - Bar 10 (36–40s): 16:00 → 18:00 PM — Golden Afternoon (subdominant Gmaj9/D warmth)
  - Bar 11 (40–44s): 18:00 → 20:00 PM — Rose-Gold Sunset Clouds & Evening Lanterns
  - Bar 12 (44–48s): 20:00 → 22:00 PM — Blue Hour & 21:00 PM Closing Dim (Vespers hush -> stars emerge)
  - Bar 13 (48–52s): 22:00 → 24:00    — Return to Midnight Starlight & Moonlit Clouds (exhale to silence)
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

DURATION_SEC = 52.0  # 13 bars @ 60 BPM (Bar 1 title + 12 bars = 24.0 hrs @ 2.0 s/hr)


def build_midi(midi_out: Path) -> Path:
    """Compose the 13-bar D-modal Midnight-to-Midnight Course of Light score."""
    tempo = pm.bpm2tempo(60)  # 60 BPM -> 1 beat = 1.00 s, 1 bar = 4.00 s
    mf = pm.new_midi(title="Mount Angel Abbey Library - Course of Light (24h)", tempo=tempo)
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
    # 1. CELLO FOUNDATION (Bars 1..13)
    # -------------------------------------------------------------------------
    cello_bars: list[tuple[list[int], int, int, int, int]] = [
        ([38, 45], 40, 12, 46, 44),  # Bar  1 (12:00 AM Title): hushed D2-A2 drone from silence
        ([38, 45], 42, 42, 50, 44),  # Bar  2 (00-02 Midnight): nocturnal D2-A2 starlight vigil
        ([38, 45, 50], 46, 44, 54, 50),  # Bar  3 (02-04 Pre-Dawn): D2-A2-D3 subtle pre-dawn poise
        ([38, 45], 50, 50, 62, 56),  # Bar  4 (04-06 Dawn): steady warmth as horizon glows
        ([38, 45, 52], 56, 54, 68, 62),  # Bar  5 (06-08 Morning): open E3 fifth lifts
        ([38, 45, 50], 68, 62, 84, 72),  # Bar  6 (08-10 Opens!): rich D2-A2-D3 bloom
        ([43, 50], 66, 66, 80, 68),  # Bar  7 (10-12 Late Morn): G2-D3 subdominant lift
        ([40, 47, 52], 64, 64, 78, 66),  # Bar  8 (12-14 Zenith): E2-B2-E3 luminous expanse
        ([45, 52, 57], 64, 62, 76, 62),  # Bar  9 (14-16 Afternoon): A2-E3-A3 warm poise
        ([43, 50, 55], 60, 60, 72, 56),  # Bar 10 (16-18 Golden Hr): G2-D3-G3 amber warmth
        ([38, 45, 50], 54, 56, 66, 50),  # Bar 11 (18-20 Sunset): settles back toward D2-A2-D3
        ([38, 45], 48, 50, 56, 40),  # Bar 12 (20-22 Blue Hr -> Close): gentle Vespers dimming
        ([38, 45], 38, 40, 42, 8),  # Bar 13 (22-24 Midnight): quiet exhale back to starlight
    ]
    for notes, vel, lo, hi, end_lo in cello_bars:
        cello.set_notes(notes, duration=bar - 30, offset=0, velocity=vel)
        cello.set_rest(30)
        cello.ramp_volume_up(half, lo=lo, hi=hi)
        cello.ramp_volume_down(bar - half, lo=end_lo, hi=hi)

    # -------------------------------------------------------------------------
    # 2. FULL SWELL CHOIR (Dormant through night & dawn; blooms on 08:30 Opening!)
    # -------------------------------------------------------------------------
    for _ in range(5):  # Bars 1..5 silent
        choir_swell.set_rest(bar)
        choir_swell.set_volume(0, bar)

    # Bar 6 (20.0-24.0 s -> 08:00-10:00 AM): Enters right on 08:30 AM ignition (beat 2 / 21.0 s)!
    choir_swell.set_rest(beat)
    choir_swell.set_notes([50, 54, 57, 64, 66, 69], duration=beat * 3 - 40, offset=12, velocity=76)
    choir_swell.set_rest(40)
    choir_swell.set_volume(0, beat)
    choir_swell.ramp_volume_up(int(beat * 1.8), lo=26, hi=96)
    choir_swell.ramp_volume_down(beat * 3 - int(beat * 1.8), lo=58, hi=96)

    # Bars 7..10: Radiant midday & golden afternoon swells
    swell_midday = [
        ([50, 55, 59, 62, 66], 74, 48, 92),  # Bar  7 (10-12): Gmaj7/D
        ([52, 55, 59, 62, 66], 74, 48, 94),  # Bar  8 (12-14 Zenith): Em9 radiant
        ([50, 55, 57, 62, 64], 70, 44, 86),  # Bar  9 (14-16): A11/D poised
        ([50, 55, 59, 64, 66], 66, 40, 80),  # Bar 10 (16-18 Golden): Gmaj9/D warm descent
    ]
    for chord, vel, lo, hi in swell_midday:
        choir_swell.set_notes(chord, duration=bar - 48, offset=10, velocity=vel)
        choir_swell.set_rest(48)
        choir_swell.ramp_volume_up(int(bar * 0.48), lo=lo, hi=hi)
        choir_swell.ramp_volume_down(bar - int(bar * 0.48), lo=lo, hi=hi)

    # Bars 11..13: Full swell releases cleanly for Little Swell Choir Vespers & Midnight
    for _ in range(3):
        choir_swell.set_rest(bar)
        choir_swell.set_volume(0, bar)

    # -------------------------------------------------------------------------
    # 3. LITTLE SWELL CHOIR (Midnight Matins breath, Dawn, Midday halo, Vespers)
    # -------------------------------------------------------------------------
    # Bar 1: silent under bare cello title
    choir_hush.set_rest(bar)
    choir_hush.set_volume(0, bar)

    # Bar 2 (00-02 Midnight): Whispered nocturnal open-fifth Matins veil
    choir_hush.set_notes([50, 57], duration=bar - 48, offset=20, velocity=38)
    choir_hush.set_rest(48)
    choir_hush.ramp_volume_up(half, lo=10, hi=36)
    choir_hush.ramp_volume_down(bar - half, lo=14, hi=36)

    # Bar 3 (02-04 Pre-Dawn): Soft hollow fifths drifting toward twilight
    choir_hush.set_notes([50, 57, 64], duration=bar - 44, offset=18, velocity=42)
    choir_hush.set_rest(44)
    choir_hush.ramp_volume_up(half, lo=14, hi=42)
    choir_hush.ramp_volume_down(bar - half, lo=20, hi=42)

    # Bar 4 (04-06 Dawn): Breathing into the rose-gold skylight
    choir_hush.set_notes([50, 57, 62], duration=bar - 40, offset=16, velocity=50)
    choir_hush.set_rest(40)
    choir_hush.ramp_volume_up(half, lo=20, hi=56)
    choir_hush.ramp_volume_down(bar - half, lo=28, hi=56)

    # Bar 5 (06-08 Morning): Dsus2 warming toward 08:30
    choir_hush.set_notes([50, 57, 62, 64], duration=bar - 40, offset=12, velocity=58)
    choir_hush.set_rest(40)
    choir_hush.ramp_volume_up(int(bar * 0.65), lo=28, hi=68)
    choir_hush.ramp_volume_down(bar - int(bar * 0.65), lo=44, hi=68)

    # Bars 6..10: Soft inner halo backing full choir at midday
    hush_mid = [
        ([50, 57, 62, 66], 54, 34, 62),  # Bar  6: D
        ([50, 55, 59, 66], 52, 32, 60),  # Bar  7: Gmaj7
        ([52, 59, 64, 66], 54, 34, 64),  # Bar  8: Em9
        ([50, 57, 62, 64], 50, 30, 58),  # Bar  9: A11/D
        ([50, 55, 62, 64], 52, 32, 62),  # Bar 10: G6/9
    ]
    for chord, vel, lo, hi in hush_mid:
        choir_hush.set_notes(chord, duration=bar - 48, offset=10, velocity=vel)
        choir_hush.set_rest(48)
        choir_hush.ramp_volume_up(half, lo=lo, hi=hi)
        choir_hush.ramp_volume_down(bar - half, lo=lo, hi=hi)

    # Bar 11 (18-20 Sunset & Evening): Intimate warm Dadd9 lantern glow
    choir_hush.set_notes([50, 54, 57, 62, 64], duration=bar - 36, offset=10, velocity=64)
    choir_hush.set_rest(36)
    choir_hush.ramp_volume_up(int(bar * 0.45), lo=38, hi=78)
    choir_hush.ramp_volume_down(bar - int(bar * 0.45), lo=42, hi=78)

    # Bar 12 (20-22 Blue Hour & 21:00 Closing Dim): Gently recedes into starlight
    choir_hush.set_notes([50, 57, 62], duration=bar - 44, offset=14, velocity=50)
    choir_hush.set_rest(44)
    choir_hush.ramp_volume_down(bar, lo=16, hi=48)

    # Bar 13 (22-24 Return to Midnight): Soft breath dissolving into silence
    choir_hush.set_notes([50, 57], duration=half, offset=18, velocity=36)
    choir_hush.set_rest(bar - half)
    choir_hush.ramp_volume_down(half, lo=6, hi=26)
    choir_hush.set_volume(0, bar - half)

    # -------------------------------------------------------------------------
    # 4. SOLO OOH VOICE
    # -------------------------------------------------------------------------
    solo_bars: list[list[tuple[int, int]] | None] = [
        None,  # Bar  1: Midnight Title
        None,  # Bar  2: Midnight Vigil
        None,  # Bar  3: Pre-Dawn Watch
        None,  # Bar  4: Dawn
        [(69, half), (71, beat), (74, beat)],  # Bar  5 (06-08): A4 -> B4 -> D5 awakening arch
        [(78, half), (76, half)],  # Bar  6 (08-10): F#5 -> E5 opening radiance
        None,  # Bar  7: Space for architecture
        [(74, half), (78, beat), (81, beat)],  # Bar  8 (12-14 Zenith): D5 -> F#5 -> A5 noon peak
        [(76, half), (74, half)],  # Bar  9 (14-16): E5 -> D5 serene plateau
        [(78, beat), (76, beat), (74, half)],  # Bar 10 (16-18 Golden): evening cadence
        [(73, half), (74, half)],  # Bar 11 (18-20 Sunset): quiet C#5 -> D5 Vespers sigh
        None,  # Bar 12: Closing Dim
        None,  # Bar 13: Midnight Starlight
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
    # 5. ORCHESTRAL HARP (High starlight drops at Midnight -> flowing midday -> starlight)
    # -------------------------------------------------------------------------
    harp_patterns: list[list[int] | None] = [
        [81, 74],  # Bar  1 (12:00 AM Title): two delicate high starlight notes
        [74, 81],  # Bar  2 (00-02 Midnight): sparse nocturnal fifths
        [76, 81],  # Bar  3 (02-04 Pre-Dawn): pale lifting interval
        [74, 81, 76, 81],  # Bar  4 (04-06 Dawn): crystalline dawn fifths
        [62, 69, 74, 76],  # Bar  5 (06-08 Morning)
        [62, 66, 69, 74],  # Bar  6 (08-10 Opens)
        [62, 67, 71, 78],  # Bar  7 (10-12)
        [64, 67, 71, 78],  # Bar  8 (12-14 Zenith)
        [64, 69, 74, 76],  # Bar  9 (14-16)
        [62, 67, 71, 74],  # Bar 10 (16-18 Golden)
        [62, 66, 69, 64],  # Bar 11 (18-20 Sunset)
        [74, 69, 76, 69],  # Bar 12 (20-22 Blue Hr -> Close): twilight shimmer
        [81, 74],  # Bar 13 (22-24 Midnight): final high starlight harmonic into stillness
    ]
    for idx, pat in enumerate(harp_patterns):
        if pat is None:
            harp.set_rest(bar)
            harp.set_volume(0, bar)
        elif len(pat) == 2:
            # Sparse nocturnal starlight harmonics (beats 1 & 3, or beats 1 & 2 on final bar)
            if idx == 12:
                harp.set_note(pat[0], duration=beat - 20, velocity=38)
                harp.set_rest(20)
                harp.set_note(pat[1], duration=beat - 20, velocity=28)
                harp.set_rest(half + 20)
                harp.ramp_volume_down(half, lo=8, hi=42)
                harp.set_volume(0, half)
            else:
                for hn in pat:
                    harp.set_note(hn, duration=half - 24, velocity=34)
                    harp.set_rest(24)
                harp.set_volume(38, bar)
        else:
            for b_i, hn in enumerate(pat):
                vel = 52 if b_i == 0 else 42
                if idx in (3, 11):
                    vel -= 6
                harp.set_note(hn, duration=beat - 20, velocity=vel)
                harp.set_rest(20)
            vol = 48 if idx in (3, 10, 11) else 60
            harp.set_volume(vol, bar)

    # -------------------------------------------------------------------------
    # 6. VIBRAPHONE (Subtle clock pulse & celestial starlight chime)
    # -------------------------------------------------------------------------
    vibe_patterns: list[list[int] | None] = [
        None,  # Bar  1: Title
        [81, 74],  # Bar  2 (00-02 Midnight): faint moonlit chime
        [76, 74],  # Bar  3 (02-04 Pre-Dawn)
        [74, 69],  # Bar  4 (04-06 Dawn)
        [69, 62, 74, 69],  # Bar  5 (06-08)
        [74, 69, 66, 69],  # Bar  6 (08-10 Opens)
        [71, 66, 67, 62],  # Bar  7 (10-12)
        [76, 71, 67, 64],  # Bar  8 (12-14 Zenith)
        [74, 69, 64, 69],  # Bar  9 (14-16)
        [71, 67, 64, 62],  # Bar 10 (16-18 Golden)
        [69, 62],  # Bar 11 (18-20 Sunset)
        [74, 69],  # Bar 12 (20-22 Blue Hr)
        None,  # Bar 13: Midnight Stillness
    ]
    for idx, pat in enumerate(vibe_patterns):
        if pat is None:
            vibes.set_rest(bar)
            vibes.set_volume(0, bar)
        elif len(pat) == 2:
            vel = 30 if idx in (1, 2) else 38
            vol = 32 if idx in (1, 2) else 44
            for vn in pat:
                vibes.set_note(vn, duration=half - 30, velocity=vel)
                vibes.set_rest(30)
            vibes.set_volume(vol, bar)
        else:
            for b_i, vn in enumerate(pat):
                vibes.set_note(vn, duration=beat - 24, velocity=44 if b_i == 0 else 36)
                vibes.set_rest(24)
            vibes.set_volume(52, bar)

    midi_out.parent.mkdir(parents=True, exist_ok=True)
    mf.save(str(midi_out))
    return midi_out


def main() -> None:
    midi_path = SEG_DIR / "course_of_light_24h_score.mid"
    music_wav = SEG_DIR / "course_of_light_24h_music.wav"
    master_wav = SEG_DIR / "course_of_light_24h.wav"

    print("[Course of Light 24h] 1/2 Building 13-bar Midnight-to-Midnight MIDI score...")
    build_midi(midi_path)
    render_midi_with_timidity(midi_path, music_wav)

    print("[Course of Light 24h] 2/2 Mastering 52.0s 48 kHz stereo WAV...")
    stats = mix_segment_master_wav(
        music_wav=music_wav,
        narration_wav=None,
        master_wav_out=master_wav,
        duration_sec=DURATION_SEC,
        music_gain=0.82,
        fade_in_sec=2.0,
        fade_out_sec=3.6,
    )
    print(f"[Course of Light 24h] Complete -> {master_wav} | {json.dumps(stats)}")


if __name__ == "__main__":
    main()
