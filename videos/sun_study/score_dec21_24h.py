"""Mount Angel Abbey Library — Course of Light Winter Solstice 24-Hour Score (52.0s).

Aligned strictly to the 13-bar (60 BPM -> 1 bar = 4.00 s = 2.0 solar hours) December 21
Midnight-to-Midnight single-camera celestial & diurnal sun study (`00:00 AM -> 24:00 Midnight`,
DOY 355 at 45.0579 N):

  - Bar  1 (00–04s): 12:00 AM held    — Midwinter Vigil & Title (frosted D-Aeolian cello + celesta starlight)
  - Bar  2 (04–08s): 00:00 -> 02:00   — Deep Midwinter Starfield & High Moon (Dm9 Matins fifths + celesta)
  - Bar  3 (08–12s): 02:00 -> 04:00   — Long Winter Night Watch (cello minor third + sparse frost chimes)
  - Bar  4 (12–16s): 04:00 -> 06:00   — Pre-Dawn Stillness (BbMaj7/D anticipation under late winter stars)
  - Bar  5 (16–20s): 06:00 -> 08:00   — ★ Frost Twilight & 07:43 AM Winter Sunrise (t=19.4s; Solo Ooh rises)
  - Bar  6 (20–24s): 08:00 -> 10:00   — ★ 08:30 AM Library Opens (t=21.0s, Beat 2): Full Swell Picardy Dmaj9 + Bell!
  - Bar  7 (24–28s): 10:00 -> 12:00   — Lifting into Low +21.5 deg Winter Solstice Zenith (Gmaj7/D warmth)
  - Bar  8 (28–32s): 12:00 -> 14:00   — ★ 12:00 PM Winter Zenith Crest (t=28.0s) & Brief Golden Midday (Bm7 -> A11/D)
  - Bar  9 (32–36s): 14:00 -> 16:00   — ★ Rapid Golden Descent toward 16:17 PM Sunset (Gmaj9 -> Gm6/D winter chill)
  - Bar 10 (36–40s): 16:00 -> 18:00   — ★ 16:17 PM Sunset (t=36.6s) -> Early Cobalt Twilight & Emerging Stars (Vespers)
  - Bar 11 (40–44s): 18:00 -> 20:00   — ★ Deep Starry Winter Lantern (warm BbMaj9/D hearth under wheeling stars)
  - Bar 12 (44–48s): 20:00 -> 22:00   — ★ 21:00 PM Closing Dim (t=46.0s, Beat 3): Compline Tubular Bell -> Moonlight
  - Bar 13 (48–52s): 22:00 -> 24:00   — Return to Midwinter Midnight Starlight (celesta drops -> silence)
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
    """Compose the 13-bar D-Aeolian -> D-Major Picardy -> D-Aeolian Winter Solstice score."""
    tempo = pm.bpm2tempo(60)  # 60 BPM -> 1 beat = 1.00 s, 1 bar = 4.00 s
    mf = pm.new_midi(title="Mount Angel Abbey Library - Course of Light (Winter Solstice 24h)", tempo=tempo)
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

    # FluidR3 GM acoustic ensemble (Bank 0) — wintry celesta & abbey bells alongside cello & harp
    cello = pm.Instrument(mf, pm.I.cello, channel=1)
    cello.set_pan(62, 0)

    harp = pm.Instrument(mf, pm.I.orchestral_harp, channel=2)
    harp.set_pan(46, 0)

    celesta = pm.Instrument(mf, pm.I.celesta, channel=3)
    celesta.set_pan(80, 0)

    bells = pm.Instrument(mf, pm.I.tubular_bells, channel=4)
    bells.set_pan(52, 0)

    # -------------------------------------------------------------------------
    # 1. CELLO FOUNDATION (Bars 1..13 — deep D-Aeolian winter -> D-Major midday -> winter)
    # -------------------------------------------------------------------------
    cello_bars: list[tuple[list[int], int, int, int, int]] = [
        ([38, 45], 40, 12, 46, 42),  # Bar  1 (12:00 AM Title): hushed D2-A2 frost drone
        ([38, 45], 42, 40, 48, 42),  # Bar  2 (00-02 Midnight): nocturnal D2-A2 starlight vigil
        ([38, 45, 53], 44, 42, 52, 46),  # Bar  3 (02-04 Long Night): D2-A2-F3 soft minor color
        ([46, 53], 48, 46, 56, 50),  # Bar  4 (04-06 Pre-Dawn): Bb2-F3 quiet warmth under stars
        ([45, 52, 57], 54, 50, 66, 60),  # Bar  5 (06-08 Sunrise!): A2-E3-A3 expectant winter dawn lift
        ([38, 45, 50], 68, 62, 86, 74),  # Bar  6 (08-10 Opens!): radiant D2-A2-D3 hearth & sun bloom
        ([43, 50, 55], 66, 66, 82, 70),  # Bar  7 (10-12 Toward Zenith): G2-D3-G3 clear winter lift
        ([47, 54, 57], 66, 66, 82, 68),  # Bar  8 (12-14 Zenith Crest): B2-F#3-A3 luminous low sun
        ([43, 50, 58], 60, 62, 72, 56),  # Bar  9 (14-16 Sunset Descent): G2-D3-Bb3 bittersweet Gm6 turn
        ([38, 45, 50], 56, 56, 66, 52),  # Bar 10 (16-18 Sunset -> Stars): D2-A2-D3 warm sanctuary anchor
        ([46, 53, 57], 52, 52, 62, 48),  # Bar 11 (18-20 Starry Lantern): Bb2-F3-A3 cozy hearth glow
        ([38, 45], 46, 48, 54, 36),  # Bar 12 (20-22 Closing Dim): gentle Compline release
        ([38, 45], 36, 36, 38, 8),  # Bar 13 (22-24 Midnight): quiet exhale back to winter silence
    ]
    for notes, vel, lo, hi, end_lo in cello_bars:
        cello.set_notes(notes, duration=bar - 30, offset=0, velocity=vel)
        cello.set_rest(30)
        cello.ramp_volume_up(half, lo=lo, hi=hi)
        cello.ramp_volume_down(bar - half, lo=end_lo, hi=hi)

    # -------------------------------------------------------------------------
    # 2. FULL SWELL CHOIR (Dormant through long winter night; blooms on 08:30 AM Opening!)
    # -------------------------------------------------------------------------
    for _ in range(5):  # Bars 1..5 silent until 08:30 AM ignition
        choir_swell.set_rest(bar)
        choir_swell.set_volume(0, bar)

    # Bar 6 (20.0-24.0 s -> 08:00-10:00 AM): Enters right on 08:30 AM opening (beat 2 / 21.0 s) in Picardy Dmaj9!
    choir_swell.set_rest(beat)
    choir_swell.set_notes([50, 54, 57, 64, 66, 69], duration=beat * 3 - 40, offset=12, velocity=78)
    choir_swell.set_rest(40)
    choir_swell.set_volume(0, beat)
    choir_swell.ramp_volume_up(int(beat * 1.8), lo=28, hi=96)
    choir_swell.ramp_volume_down(beat * 3 - int(beat * 1.8), lo=60, hi=96)

    # Bars 7..9: Brief golden winter day (10:00-16:00 PM) peaking at 12:00 PM Zenith then softening for 16:17 sunset
    swell_winter_day = [
        ([50, 55, 59, 62, 66], 74, 48, 90),  # Bar  7 (10-12): Gmaj7/D rising toward solstice noon
        ([50, 54, 59, 62, 66], 76, 52, 96),  # Bar  8 (12-14 Zenith!): Bm7/D -> luminous low-sun peak
        ([50, 55, 58, 62, 64], 64, 34, 76),  # Bar  9 (14-16 Sunset turn): Gm6/9/D amber winter farewell
    ]
    for chord, vel, lo, hi in swell_winter_day:
        choir_swell.set_notes(chord, duration=bar - 48, offset=10, velocity=vel)
        choir_swell.set_rest(48)
        choir_swell.ramp_volume_up(int(bar * 0.44), lo=lo, hi=hi)
        choir_swell.ramp_volume_down(bar - int(bar * 0.44), lo=lo - 8, hi=hi)

    # Bars 10..13 (16:00-24:00): Full swell withdraws at 16:17 PM sunset for intimate glowing winter lantern
    for _ in range(4):
        choir_swell.set_rest(bar)
        choir_swell.set_volume(0, bar)

    # -------------------------------------------------------------------------
    # 3. LITTLE SWELL CHOIR (Long winter Matins veil, frost dawn, warm starry hearth)
    # -------------------------------------------------------------------------
    # Bar 1: silent under bare cello & celesta title
    choir_hush.set_rest(bar)
    choir_hush.set_volume(0, bar)

    # Bars 2..4 (00:00-06:00 AM): Hushed frosty D-Aeolian nocturnal Matins
    hush_night = [
        ([50, 57], 36, 10, 34),  # Bar  2 (00-02): bare open fifth D3-A3
        ([50, 57, 65], 40, 14, 38),  # Bar  3 (02-04): Dm open spacing D3-A3-F4
        ([46, 53, 62], 44, 18, 44),  # Bar  4 (04-06): BbMaj7 hushed expectation
    ]
    for chord, vel, lo, hi in hush_night:
        choir_hush.set_notes(chord, duration=bar - 44, offset=18, velocity=vel)
        choir_hush.set_rest(44)
        choir_hush.ramp_volume_up(half, lo=lo, hi=hi)
        choir_hush.ramp_volume_down(bar - half, lo=lo + 4, hi=hi)

    # Bar 5 (06:00-08:00 AM): Frost twilight -> 07:43 AM Winter Sunrise (crescendo into Beat 4!)
    choir_hush.set_notes([50, 57, 60, 64], duration=bar - 36, offset=14, velocity=56)
    choir_hush.set_rest(36)
    choir_hush.ramp_volume_up(int(bar * 0.78), lo=22, hi=70)
    choir_hush.ramp_volume_down(bar - int(bar * 0.78), lo=48, hi=70)

    # Bars 6..9: Warm inner halo backing the brief winter daylight swell
    hush_day = [
        ([50, 57, 62, 66], 54, 34, 62),  # Bar  6: D
        ([50, 55, 59, 66], 52, 32, 60),  # Bar  7: Gmaj7
        ([50, 57, 62, 66], 54, 34, 64),  # Bar  8: Dmaj7 zenith halo
        ([50, 55, 58, 62], 52, 32, 60),  # Bar  9: Gm/D afternoon warmth
    ]
    for chord, vel, lo, hi in hush_day:
        choir_hush.set_notes(chord, duration=bar - 48, offset=10, velocity=vel)
        choir_hush.set_rest(48)
        choir_hush.ramp_volume_up(half, lo=lo, hi=hi)
        choir_hush.ramp_volume_down(bar - half, lo=lo, hi=hi)

    # Bar 10 (16-18 Sunset -> Early Stars): Warm intimate Dadd9 lantern igniting against cobalt dusk
    choir_hush.set_notes([50, 54, 57, 62, 64], duration=bar - 36, offset=10, velocity=64)
    choir_hush.set_rest(36)
    choir_hush.ramp_volume_up(int(bar * 0.45), lo=40, hi=78)
    choir_hush.ramp_volume_down(bar - int(bar * 0.45), lo=46, hi=78)

    # Bar 11 (18-20 Deep Starry Winter Lantern): Glowing BbMaj9/D hearth under winter stars
    choir_hush.set_notes([50, 53, 57, 60, 62], duration=bar - 38, offset=12, velocity=60)
    choir_hush.set_rest(38)
    choir_hush.ramp_volume_up(half, lo=40, hi=72)
    choir_hush.ramp_volume_down(bar - half, lo=42, hi=72)

    # Bar 12 (20-22 Closing Dim at 21:00 PM / Beat 3): Warmth holds then exhales cleanly into starlight
    choir_hush.set_notes([50, 57, 62], duration=bar - 44, offset=14, velocity=50)
    choir_hush.set_rest(44)
    choir_hush.ramp_volume_up(half, lo=36, hi=50)
    choir_hush.ramp_volume_down(bar - half, lo=14, hi=50)

    # Bar 13 (22-24 Return to Midnight): Soft frost breath dissolving into silence
    choir_hush.set_notes([50, 57], duration=half, offset=18, velocity=34)
    choir_hush.set_rest(bar - half)
    choir_hush.ramp_volume_down(half, lo=6, hi=24)
    choir_hush.set_volume(0, bar - half)

    # -------------------------------------------------------------------------
    # 4. SOLO OOH VOICE (Marks Winter Sunrise, Opening, Low Zenith & Early Vespers)
    # -------------------------------------------------------------------------
    solo_bars: list[list[tuple[int, int]] | None] = [
        None,  # Bar  1: Midnight Title
        None,  # Bar  2: Midnight Vigil
        None,  # Bar  3: Long Night
        None,  # Bar  4: Pre-Dawn Watch
        [(69, half), (70, beat), (72, beat)],  # Bar  5 (06-08): A4 -> Bb4 -> C5 frost sunrise lift
        [(74, half), (78, beat), (76, beat)],  # Bar  6 (08-10): D5 -> F#5 -> E5 Picardy opening glow!
        None,  # Bar  7: Space for ascending winter light
        [(74, half), (78, beat), (81, beat)],  # Bar  8 (12-14 Zenith): D5 -> F#5 -> A5 golden noon crest
        [(79, beat), (77, beat), (74, half)],  # Bar  9 (14-16): G5 -> F5 -> D5 golden sunset descent
        [(76, half), (74, half)],  # Bar 10 (16-18 Sunset -> Stars): E5 -> D5 Vespers sigh
        [(72, half), (69, half)],  # Bar 11 (18-20 Starry Lantern): C5 -> A4 tender nocturnal lantern
        None,  # Bar 12: Closing Bell & Dim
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
    # 5. ORCHESTRAL HARP (Crisp wintry arpeggios during daylight & glowing lantern)
    # -------------------------------------------------------------------------
    harp_patterns: list[list[int] | None] = [
        None,  # Bar  1: Let celesta sparkle alone over cello
        [74, 81],  # Bar  2 (00-02): sparse nocturnal fifths
        [77, 74],  # Bar  3 (02-04): hushed minor third drop
        [70, 74],  # Bar  4 (04-06): Bb4 -> D5 pre-dawn poise
        [69, 72, 74, 77],  # Bar  5 (06-08 Sunrise): frost lifting into dawn
        [62, 66, 69, 74],  # Bar  6 (08-10 Opens): bright D major hearth
        [62, 67, 71, 78],  # Bar  7 (10-12): Gmaj7 lift
        [66, 71, 74, 78],  # Bar  8 (12-14 Zenith): crystalline golden noon
        [62, 67, 70, 74],  # Bar  9 (14-16): Gm winter dusk descent
        [62, 66, 69, 74],  # Bar 10 (16-18): warm glowing reading room
        [62, 65, 69, 72],  # Bar 11 (18-20 Starry Lantern): cozy Dm7 lantern
        [74, 69],  # Bar 12 (20-22 Closing): gentle fading fifth
        None,  # Bar 13: Celesta & cello alone into silence
    ]
    for idx, pat in enumerate(harp_patterns):
        if pat is None:
            harp.set_rest(bar)
            harp.set_volume(0, bar)
        elif len(pat) == 2:
            for hn in pat:
                harp.set_note(hn, duration=half - 24, velocity=34)
                harp.set_rest(24)
            harp.set_volume(38, bar)
        else:
            for b_i, hn in enumerate(pat):
                vel = 50 if b_i == 0 else 40
                if idx in (4, 10):
                    vel -= 4
                harp.set_note(hn, duration=beat - 20, velocity=vel)
                harp.set_rest(20)
            vol = 48 if idx in (4, 9, 10) else 58
            harp.set_volume(vol, bar)

    # -------------------------------------------------------------------------
    # 6. CELESTA (Wintry crystalline starlight & snow-frost shimmer!)
    # -------------------------------------------------------------------------
    celesta_patterns: list[list[int] | None] = [
        [81, 74],  # Bar  1 (12:00 AM Title): two frosted high starlight drops
        [86, 81],  # Bar  2 (00-02): high D6 -> A5 winter stars
        [84, 81],  # Bar  3 (02-04): C6 -> A5 pale frost chime
        [82, 81],  # Bar  4 (04-06): Bb5 -> A5 pre-dawn shimmer
        [81, 77, 81, 86],  # Bar  5 (06-08 Sunrise): frost catching first sunrise!
        [86, 81, 78, 81],  # Bar  6 (08-10 Opens): bright D major sparkle
        [83, 78, 79, 74],  # Bar  7 (10-12): crisp winter sunlight
        [86, 81, 78, 74],  # Bar  8 (12-14 Zenith): zenith crystalline peak
        [82, 79, 74, 79],  # Bar  9 (14-16): amber winter afternoon
        [81, 74, 86, 81],  # Bar 10 (16-18 Sunset -> Stars!): stars re-emerging overhead!
        [84, 81, 86, 81],  # Bar 11 (18-20 Starry Lantern): stars wheeling above warm room
        [81, 74],  # Bar 12 (20-22 Closing Dim): fading frost sparkle
        [81, 74],  # Bar 13 (22-24 Midnight): final two starlight drops into stillness
    ]
    for idx, pat in enumerate(celesta_patterns):
        if pat is None:
            celesta.set_rest(bar)
            celesta.set_volume(0, bar)
        elif len(pat) == 2:
            if idx == 12:
                celesta.set_note(pat[0], duration=beat - 20, velocity=38)
                celesta.set_rest(20)
                celesta.set_note(pat[1], duration=beat - 20, velocity=28)
                celesta.set_rest(half + 20)
                celesta.ramp_volume_down(half, lo=8, hi=44)
                celesta.set_volume(0, half)
            else:
                vel = 36 if idx in (0, 1, 2, 3) else 40
                for cn in pat:
                    celesta.set_note(cn, duration=half - 28, velocity=vel)
                    celesta.set_rest(28)
                celesta.set_volume(44 if idx == 0 else 42, bar)
        else:
            for b_i, cn in enumerate(pat):
                vel = 46 if b_i == 0 else 36
                celesta.set_note(cn, duration=beat - 24, velocity=vel)
                celesta.set_rest(24)
            celesta.set_volume(50, bar)

    # -------------------------------------------------------------------------
    # 7. ABBEY TUBULAR BELLS (Hushed structural markers on exact key light moments!)
    #    - Bar  6 Beat 2 (t=21.0s = 08:30 AM): Warm sunlit Opening bell (D5)
    #    - Bar  8 Beat 1 (t=28.0s = 12:00 PM): Soft Winter Solstice Noon chime (A4)
    #    - Bar 12 Beat 3 (t=46.0s = 21:00 PM): Quiet Compline Closing bell (D4)
    # -------------------------------------------------------------------------
    for bar_idx in range(13):
        if bar_idx == 5:  # Bar 6: 08:30 AM Opening (Beat 2)
            bells.set_rest(beat)
            bells.set_note(74, duration=beat * 3 - 40, velocity=50)
            bells.set_rest(40)
            bells.set_volume(48, bar)
        elif bar_idx == 7:  # Bar 8: 12:00 PM Winter Zenith (Beat 1)
            bells.set_note(69, duration=half - 40, velocity=42)
            bells.set_rest(half + 40)
            bells.set_volume(40, bar)
        elif bar_idx == 11:  # Bar 12: 21:00 PM Closing Dim (Beat 3)
            bells.set_rest(half)
            bells.set_note(62, duration=half - 30, velocity=48)
            bells.set_rest(30)
            bells.set_volume(46, bar)
        else:
            bells.set_rest(bar)
            bells.set_volume(0, bar)

    midi_out.parent.mkdir(parents=True, exist_ok=True)
    mf.save(str(midi_out))
    return midi_out


def main() -> None:
    midi_path = SEG_DIR / "course_of_light_dec21_24h_score.mid"
    music_wav = SEG_DIR / "course_of_light_dec21_24h_music.wav"
    master_wav = SEG_DIR / "course_of_light_dec21_24h.wav"

    print("[Winter Solstice 24h] 1/2 Building 13-bar D-Aeolian -> Dmaj9 Winter Solstice MIDI score...")
    build_midi(midi_path)
    render_midi_with_timidity(midi_path, music_wav)

    print("[Winter Solstice 24h] 2/2 Mastering 52.0s 48 kHz stereo WAV...")
    stats = mix_segment_master_wav(
        music_wav=music_wav,
        narration_wav=None,
        master_wav_out=master_wav,
        duration_sec=DURATION_SEC,
        music_gain=0.82,
        fade_in_sec=2.0,
        fade_out_sec=3.6,
    )
    print(f"[Winter Solstice 24h] Complete -> {master_wav} | {json.dumps(stats)}")


if __name__ == "__main__":
    main()
