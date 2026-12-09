#!/usr/bin/env python3
"""Mount Angel Abbey Library — Benedictine Hours & Abbey Bells Audio Suite (64 Bars / 256.0 s).

Unified 60 BPM (`1 bar = 4.00 s`) D-modal choral, chamber, and cast-bronze Abbey Bell score
paired with sparse Argon III-C narration across all 8 movements of the flagship Blender Cycles film:

  00. scene00_dawn_arrival        (32.0 s /  8.0 bars) — Lauds (Dawn Abbey Bell & Monk Choir)
  01. scene01_entrance            (32.0 s /  8.0 bars) — Threshold (Cast Bronze & Luminous Lift)
  02. scene02_unfolding_genesis   (38.0 s /  9.5 bars) — Genesis (Regulating Lines & Mt. Hood Lydian)
  03. scene03_section_longitudinal(26.0 s /  6.5 bars) — Section of Light (Cascading Harp Beams)
  04. scene04_sundome_transverse  (28.0 s /  7.0 bars) — Sext (Seasonal Sun Dome & Solar Chimes)
  5A. broll_montage               (42.0 s / 10.5 bars) — The Human Hand (7 x 6s Chamber Interlude)
  05. scene05_auditorium          (24.0 s /  6.0 bars) — Vespers Prelude (Chamber of Wood)
  06. scene06_dusk_epilogue       (34.0 s /  8.5 bars) — Compline (3-Toll 9 PM Lights-Out & Starlight)

Soundfont Banks (`timidity`):
  - Bank 0: `/etc/timidity/timidity.cfg` (`FluidR3_GM.sf2` — cello, harp, vibraphone, piano, strings)
  - Bank 1: `~/.photon/timidity.cfg` (`KBH_Real_and_Swell_Choir.sf2` — swell choir, little swell, solo ooh)
  - Bank 2: `abbey_bells.cfg` (`Town Bell`, `TwnBellWash`, `Tubular Bells`, `Monk Choir`)

Usage:
  uv run --offline --no-project --with mido --with numpy python3 videos/unfolding_blender/build_audio.py --music-only
  uv run --offline --no-project --with mido --with numpy python3 videos/unfolding_blender/build_audio.py --speak
  uv run --offline --no-project --with mido --with numpy python3 videos/unfolding_blender/build_audio.py --mix --mux
"""

from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

ROOT_DIR = Path(__file__).resolve().parent
VIDEOS_DIR = ROOT_DIR.parent
MIDIATOR_SRC = Path("/home/phi/PROJECTS/harmonic-resonance/midiator/src")
if str(VIDEOS_DIR) not in sys.path:
    sys.path.insert(0, str(VIDEOS_DIR))
if MIDIATOR_SRC.exists() and str(MIDIATOR_SRC) not in sys.path:
    sys.path.insert(0, str(MIDIATOR_SRC))

import harmonic_resonance.midiator as pm
from compose_score import mix_segment_master_wav, synthesize_narration

TIMIDITY_GM_CFG = Path("/etc/timidity/timidity.cfg")
TIMIDITY_CHOIR_CFG = Path.home() / ".photon" / "timidity.cfg"
TIMIDITY_BELLS_CFG = ROOT_DIR / "abbey_bells.cfg"

# Bank 2 program numbers (mapped in abbey_bells.cfg)
BANK2_ABBEY_BELL = 0
BANK2_BELL_WASH = 1
BANK2_TUBULAR_CHIME = 2
BANK2_MONK_CHOIR = 3

SCENES: list[dict] = [
    {
        "key": "scene00",
        "dir": "scene00_dawn_arrival",
        "title": "Scene 00 — Lauds (Dawn Circuit & Plaza Landing)",
        "duration_sec": 32.0,
        "speech_start_sec": 5.0,
        "music_gain": 0.40,
        "duck_ratio": 0.50,
        "fade_in_sec": 0.35,
        "fade_out_sec": 2.40,
        "mp4_globs": ["scene00_dawn_arrival_qhd*.mp4"],
    },
    {
        "key": "scene01",
        "dir": "scene01_entrance",
        "title": "Scene 01 — Threshold (Entrance Walk-Thru)",
        "duration_sec": 32.0,
        "speech_start_sec": 5.0,
        "music_gain": 0.38,
        "duck_ratio": 0.50,
        "fade_in_sec": 1.20,
        "fade_out_sec": 2.40,
        "mp4_globs": ["scene01_entrance_qhd*.mp4"],
    },
    {
        "key": "scene02",
        "dir": "scene02_unfolding_genesis",
        "title": "Scene 02 — Genesis (Unfolding & Mt. Hood Horizon)",
        "duration_sec": 38.0,
        "speech_start_sec": 4.5,
        "music_gain": 0.38,
        "duck_ratio": 0.50,
        "fade_in_sec": 1.20,
        "fade_out_sec": 2.20,
        "mp4_globs": ["scene02_unfolding_genesis_qhd*.mp4"],
    },
    {
        "key": "scene03",
        "dir": "scene03_section_longitudinal",
        "title": "Scene 03 — Section of Light (Longitudinal Section A-A)",
        "duration_sec": 26.0,
        "speech_start_sec": 4.0,
        "music_gain": 0.38,
        "duck_ratio": 0.50,
        "fade_in_sec": 1.00,
        "fade_out_sec": 2.20,
        "mp4_globs": ["scene03_section_longitudinal_qhd*.mp4"],
    },
    {
        "key": "scene04",
        "dir": "scene04_sundome_transverse",
        "title": "Scene 04 — Sext (North Sun Dome & Roof Sundial)",
        "duration_sec": 28.0,
        "speech_start_sec": 4.0,
        "music_gain": 0.38,
        "duck_ratio": 0.50,
        "fade_in_sec": 1.00,
        "fade_out_sec": 2.40,
        "mp4_globs": ["scene04_sundome_transverse_qhd*.mp4"],
    },
    {
        "key": "broll",
        "dir": "broll_montage",
        "title": "Act 5 — The Human Hand (Craft & Furniture Montage)",
        "duration_sec": 42.0,
        "speech_start_sec": 2.0,
        "music_gain": 0.42,
        "duck_ratio": 0.48,
        "fade_in_sec": 1.00,
        "fade_out_sec": 2.60,
        "mp4_globs": ["broll_montage_qhd*.mp4"],
    },
    {
        "key": "scene05",
        "dir": "scene05_auditorium",
        "title": "Scene 05 — Vespers Prelude (Auditorium 327)",
        "duration_sec": 24.0,
        "speech_start_sec": 4.5,
        "music_gain": 0.40,
        "duck_ratio": 0.48,
        "fade_in_sec": 1.20,
        "fade_out_sec": 2.40,
        "mp4_globs": ["scene05_auditorium_qhd*.mp4"],
    },
    {
        "key": "scene06",
        "dir": "scene06_dusk_epilogue",
        "title": "Scene 06 — Compline (Blue Hour, 9 PM Lights-Out & Starlight)",
        "duration_sec": 34.0,
        "speech_start_sec": 4.5,
        "music_gain": 0.42,
        "duck_ratio": 0.48,
        "fade_in_sec": 1.20,
        "fade_out_sec": 3.20,
        "mp4_globs": ["scene06_dusk_epilogue_qhd*.mp4"],
    },
]


class BankInstrument(pm.Instrument):
    """Midiator instrument targeting a custom TiMidity soundfont bank (`Bank 2` Abbey Bells & Monk Choir)."""

    def __init__(self, mf, name: str, bank: int, program: int, channel: int, subbank: int = 0):
        self.name = name
        self.instrument = program
        self.channel = channel
        self.track = mf.add_track(name=self.name)
        self.track.append(pm.Message("control_change", control=0, value=bank, channel=channel, time=0))
        self.track.append(pm.Message("control_change", control=32, value=subbank, channel=channel, time=0))
        self.track.append(pm.Message("program_change", program=program, channel=channel, time=1))
        self.track_volume = mf.add_track(name=f"{self.name}-volume")
        self.track_pan = mf.add_track(name=f"{self.name}-pan")


def _new_band(title: str) -> tuple:
    """Create the unified 60 BPM (`1 beat = 1.00 s`) Mount Angel ensemble."""
    tempo = pm.bpm2tempo(60)
    mf = pm.new_midi(title=title, tempo=tempo)
    band = {
        "cello": pm.Instrument(mf, pm.I.cello, channel=0),
        "harp": pm.Instrument(mf, pm.I.orchestral_harp, channel=1),
        "vibes": pm.Instrument(mf, pm.I.vibraphone, channel=2),
        "piano": pm.Instrument(mf, pm.I.acoustic_grand_piano, channel=3),
        "strings": pm.Instrument(mf, pm.I.string_ensemble_1, channel=4),
        "bell": BankInstrument(mf, "AbbeyBell", bank=2, program=BANK2_ABBEY_BELL, channel=5),
        "bell_wash": BankInstrument(mf, "AbbeyBellWash", bank=2, program=BANK2_BELL_WASH, channel=6),
        "chime": BankInstrument(mf, "LiturgicalChime", bank=2, program=BANK2_TUBULAR_CHIME, channel=7),
        "monks": BankInstrument(mf, "MonkChoir", bank=2, program=BANK2_MONK_CHOIR, channel=8),
        "solo_ooh": pm.Voice(mf, pm.V.solo_ooh, channel=10),
        "choir_hush": pm.Voice(mf, pm.V.choir_little_swell, channel=11),
        "choir_swell": pm.Voice(mf, pm.V.choir_swell, channel=12),
    }
    # Balanced cathedral stereo stage
    band["cello"].set_pan(60, 0)
    band["harp"].set_pan(46, 0)
    band["vibes"].set_pan(82, 0)
    band["piano"].set_pan(54, 0)
    band["strings"].set_pan(68, 0)
    band["bell"].set_pan(64, 0)
    band["bell_wash"].set_pan(64, 0)
    band["chime"].set_pan(76, 0)
    band["monks"].set_pan(62, 0)
    band["solo_ooh"].set_pan(70, 0)
    band["choir_hush"].set_pan(56, 0)
    band["choir_swell"].set_pan(72, 0)
    return mf, band


def _sec_to_ticks(sec: float, tpb: int) -> int:
    return max(0, round(sec * tpb))


def _place_events(
    inst,
    events: list[tuple[float, list[int], float, int]],
    total_sec: float,
    tpb: int,
    vol: int = 86,
) -> None:
    """Place sparse timed chords/tolls `(start_sec, notes, dur_sec, velocity)` cleanly on a track."""
    cur_t = 0
    for start_s, notes, dur_s, vel in sorted(events, key=lambda e: e[0]):
        st = _sec_to_ticks(start_s, tpb)
        if st > cur_t:
            inst.set_rest(st - cur_t)
            cur_t = st
        dt = max(20, _sec_to_ticks(dur_s, tpb))
        if len(notes) == 1:
            inst.set_note(notes[0], duration=dt, velocity=vel)
        else:
            inst.set_notes(notes, duration=dt, offset=10, velocity=vel)
        cur_t += dt
    end_t = _sec_to_ticks(total_sec, tpb)
    if end_t > cur_t:
        inst.set_rest(end_t - cur_t)
    inst.set_volume(vol, end_t)


def _swell_bars(
    inst,
    bars: list[tuple[list[int] | None, float, int, int, int, int]],
    tpb: int,
    offset: int = 12,
) -> None:
    """Play a sequence of `(notes_or_None, dur_sec, vel, vol_lo, vol_hi, vol_end)` swells."""
    for notes, dur_s, vel, lo, hi, end_lo in bars:
        dt = _sec_to_ticks(dur_s, tpb)
        if not notes:
            inst.set_rest(dt)
            inst.set_volume(0, dt)
        else:
            gap = min(40, dt // 8)
            inst.set_notes(notes, duration=dt - gap, offset=offset, velocity=vel)
            inst.set_rest(gap)
            up = int(dt * 0.46)
            inst.ramp_volume_up(up, lo=lo, hi=hi)
            inst.ramp_volume_down(dt - up, lo=end_lo, hi=hi)


def _harp_arps(
    inst,
    bars: list[tuple[list[int] | None, float, int]],
    tpb: int,
    vol: int = 64,
) -> None:
    """Play flowing harp/vibe/piano beat patterns across arbitrary bar lengths."""
    total_ticks = 0
    for pat, dur_s, vel in bars:
        dt = _sec_to_ticks(dur_s, tpb)
        total_ticks += dt
        if not pat:
            inst.set_rest(dt)
            continue
        step = dt // len(pat)
        rem = dt - step * len(pat)
        for i, note in enumerate(pat):
            sd = step + (rem if i == len(pat) - 1 else 0)
            v = min(110, vel + (6 if i == 0 else -4))
            inst.set_note(note, duration=max(24, sd - 18), velocity=v)
            inst.set_rest(min(18, sd - 24) if sd > 24 else 0)
    inst.set_volume(vol, total_ticks)


# =============================================================================
# 8 MOVEMENTS — BENEDICTINE HOURS & ABBEY BELLS (60 BPM, D MODAL)
# =============================================================================


def compose_scene00(midi_out: Path) -> Path:
    """Scene 00 (32.0 s / 8 bars) — Lauds: Distant Dawn Abbey Bell & Monk Choir Awakening."""
    mf, b = _new_band("Mount Angel 00 - Lauds (Dawn Arrival)")
    tpb = mf.ticks_per_beat
    dur = 32.0

    # Signature Dawn Abbey Bell tolls (Sonatina Cathedral Chimes + Warm GeneralUser Bronze Layer)
    _place_events(
        b["bell"],
        [
            (0.25, [50], 5.5, 104),      # D3 resonant cathedral Lauds toll
            (16.0, [57], 5.0, 86),       # A3 hillside answer as sun clears Cascades
            (27.5, [50], 4.2, 74),       # D3 gentle settling on South Quad
        ],
        dur, tpb, vol=110,
    )
    _place_events(
        b["bell_wash"],
        [
            (0.26, [50], 5.5, 72),       # Warm bronze body doubling D3
            (16.01, [57], 5.0, 58),
            (27.51, [50], 4.2, 50),
        ],
        dur, tpb, vol=88,
    )
    # Studio Symphonic Choir low open fifth (Bars 1-4 -> fades softly into Swell Choir)
    _swell_bars(
        b["monks"],
        [
            ([50, 57], 4.0, 54, 16, 52, 42),
            ([50, 57], 4.0, 56, 38, 56, 44),
            ([50, 57, 62], 4.0, 54, 36, 52, 34),
            ([50, 57], 4.0, 46, 28, 42, 12),
            (None, 16.0, 0, 0, 0, 0),
        ],
        tpb,
    )
    # Cello foundation across all 8 bars
    _swell_bars(
        b["cello"],
        [
            ([38, 45], 8.0, 52, 22, 66, 54),
            ([43, 50], 8.0, 58, 48, 72, 56),
            ([40, 47, 52], 8.0, 60, 50, 74, 58),
            ([38, 45, 50], 8.0, 56, 48, 68, 22),
        ],
        tpb, offset=0,
    )
    # Little Swell Choir blooms as daylight climbs over Mount Angel
    _swell_bars(
        b["choir_hush"],
        [
            (None, 8.0, 0, 0, 0, 0),
            ([50, 57, 62, 64], 4.0, 56, 20, 64, 48),  # Dsus2
            ([50, 55, 59, 66], 4.0, 60, 44, 72, 54),  # Gmaj7/D
            ([50, 54, 57, 64, 66], 4.0, 64, 48, 78, 56),  # Dmaj9
            ([52, 55, 59, 64], 4.0, 60, 44, 72, 50),  # Em9
            ([50, 57, 62, 64], 4.0, 56, 40, 66, 44),  # A11/D
            ([50, 54, 57, 62], 4.0, 52, 36, 58, 18),  # D
        ],
        tpb,
    )
    # Harp dawn fifths -> Mount Angel 4-note rising motif (D-A-E-F#)
    _harp_arps(
        b["harp"],
        [
            (None, 4.0, 0),
            ([62, 69, 74, 76], 4.0, 42),
            ([62, 69, 76, 78], 4.0, 48),
            ([62, 67, 71, 78], 4.0, 50),
            ([62, 66, 69, 76], 4.0, 54),
            ([64, 67, 71, 76], 4.0, 50),
            ([62, 69, 74, 76], 4.0, 46),
            ([62, 66, 69, 74], 4.0, 40),
        ],
        tpb, vol=62,
    )
    # Solo Ooh breath as we reach the plaza canopy
    _place_events(
        b["solo_ooh"],
        [
            (16.0, [69], 2.0, 58),
            (18.0, [71], 2.0, 62),
            (20.0, [74], 3.6, 64),
            (24.0, [73], 2.0, 54),
            (26.0, [74], 3.5, 52),
        ],
        dur, tpb, vol=72,
    )
    mf.save(str(midi_out))
    return midi_out


def compose_scene01(midi_out: Path) -> Path:
    """Scene 01 (32.0 s / 8 bars) — Threshold: Intimate Brick Vestibule -> Luminous Reading Fan."""
    mf, b = _new_band("Mount Angel 01 - Threshold (Entrance Walk-Thru)")
    tpb = mf.ticks_per_beat
    dur = 32.0

    # Single delicate liturgical chime right as the bronze door opens & ceiling lifts (12.0s)
    _place_events(
        b["chime"],
        [
            (12.0, [74], 3.8, 56),       # D5 threshold chime
            (20.0, [81], 3.5, 48),       # A5 Reading Room light reveal
        ],
        dur, tpb, vol=68,
    )
    _place_events(
        b["bell_wash"],
        [(12.0, [62], 4.5, 52)],
        dur, tpb, vol=72,
    )
    # Cello shifts from dark warm Bm9 vestibule -> open radiant Dmaj9 fan
    _swell_bars(
        b["cello"],
        [
            ([35, 42, 47], 8.0, 54, 34, 66, 52),   # Bm9 dark brick vestibule
            ([43, 50], 4.0, 56, 46, 70, 58),       # Gmaj7 stepping through bronze doors
            ([38, 45, 50], 8.0, 64, 54, 80, 64),   # Dmaj9 luminous ceiling expansion!
            ([40, 47, 52], 4.0, 60, 52, 74, 56),   # Em9 radial curve
            ([45, 52], 4.0, 58, 48, 68, 46),       # A11
            ([38, 45, 50], 4.0, 54, 44, 62, 24),   # Dmaj7 poise
        ],
        tpb, offset=0,
    )
    # Monk choir low hushed breath in vestibule only
    _swell_bars(
        b["monks"],
        [
            ([47, 54], 8.0, 48, 20, 52, 24),
            ([50, 57], 4.0, 46, 24, 48, 12),
            (None, 20.0, 0, 0, 0, 0),
        ],
        tpb,
    )
    # Swell choir enters warmly once inside the Reading Room (t = 12s)
    _swell_bars(
        b["choir_hush"],
        [
            (None, 8.0, 0, 0, 0, 0),
            ([50, 55, 59, 66], 4.0, 58, 24, 68, 56),
            ([50, 54, 57, 64, 66], 4.0, 66, 52, 82, 62),
            ([50, 57, 62, 66, 69], 4.0, 68, 54, 84, 60),
            ([52, 55, 59, 64, 66], 4.0, 62, 48, 76, 54),
            ([50, 57, 62, 64], 4.0, 58, 44, 70, 48),
            ([50, 54, 57, 62, 66], 4.0, 54, 38, 62, 22),
        ],
        tpb,
    )
    # Harp gentle entrance cadence -> flowing Reading Room motif
    _harp_arps(
        b["harp"],
        [
            ([59, 62, 66, 69], 4.0, 42),
            ([59, 64, 66, 71], 4.0, 44),
            ([62, 67, 71, 74], 4.0, 50),
            ([62, 66, 69, 76], 4.0, 56),
            ([62, 69, 74, 78], 4.0, 58),
            ([64, 67, 71, 78], 4.0, 52),
            ([64, 69, 74, 76], 4.0, 48),
            ([62, 66, 69, 74], 4.0, 42),
        ],
        tpb, vol=64,
    )
    # Solo Ooh vocal lift as the Reading Room opens
    _place_events(
        b["solo_ooh"],
        [
            (12.5, [69], 1.8, 58),
            (14.5, [71], 1.8, 62),
            (16.5, [74], 2.2, 66),
            (18.8, [78], 3.2, 68),
            (22.2, [76], 2.6, 60),
            (25.0, [74], 3.8, 54),
        ],
        dur, tpb, vol=74,
    )
    mf.save(str(midi_out))
    return midi_out


def compose_scene02(midi_out: Path) -> Path:
    """Scene 02 (38.0 s / 9.5 bars) — Genesis: Geometric Unfolding & Mt. Hood Lydian Horizon."""
    mf, b = _new_band("Mount Angel 02 - Genesis (Unfolding & Mt. Hood)")
    tpb = mf.ticks_per_beat
    dur = 38.0

    # Crystalline tubular chimes marking WP #3, radial sweep, and Mt. Hood horizon reveal
    _place_events(
        b["chime"],
        [
            (6.0, [74], 3.0, 54),        # Working Point #3 (D5)
            (10.0, [81], 3.0, 52),       # Radial axis sweep (A5)
            (14.0, [76], 3.0, 52),       # Concentric arc (E5)
            (24.0, [78], 4.0, 60),       # Concrete & brick rise toward Mt. Hood (F#5)
        ],
        dur, tpb, vol=72,
    )
    _place_events(
        b["bell"],
        [(24.0, [50], 5.5, 62)],         # Warm bronze foundation toll on Mt. Hood horizon reveal
        dur, tpb, vol=72,
    )
    # Cello climbs from bare-hill pedal into broad architectural swell
    _swell_bars(
        b["cello"],
        [
            ([38, 45], 6.0, 48, 24, 58, 46),
            ([38, 45, 50], 8.0, 58, 46, 74, 58),
            ([43, 50, 55], 6.0, 64, 54, 80, 64),
            ([40, 47, 52], 4.0, 64, 56, 80, 66),
            ([38, 45, 50], 8.0, 70, 60, 88, 68),   # Mt. Hood Lydian summit
            ([45, 52], 6.0, 60, 50, 72, 26),
        ],
        tpb, offset=0,
    )
    # Vibraphone geometric pulse (the exact radial compass ticking outward)
    _harp_arps(
        b["vibes"],
        [
            ([74, 69, 76, 69], 4.0, 44),
            ([74, 76, 81, 76], 4.0, 48),
            ([74, 78, 81, 78], 4.0, 52),
            ([76, 78, 81, 86], 4.0, 54),
            ([74, 79, 83, 78], 4.0, 54),
            ([76, 80, 81, 78], 4.0, 58),           # G# Lydian shimmer for Mt. Hood!
            ([74, 78, 81, 80], 4.0, 58),
            ([74, 78, 81, 76], 4.0, 52),
            ([74, 69, 76, 69], 6.0, 44),
        ],
        tpb, vol=62,
    )
    # Harp supports concrete/timber unfolding from t = 10s onward
    _harp_arps(
        b["harp"],
        [
            (None, 10.0, 0),
            ([62, 69, 74, 76], 4.0, 48),
            ([62, 66, 69, 74], 4.0, 52),
            ([62, 67, 71, 78], 4.0, 56),
            ([64, 67, 71, 76], 4.0, 56),
            ([62, 66, 68, 74], 4.0, 60),           # D Lydian glow
            ([62, 66, 69, 78], 4.0, 58),
            ([62, 69, 74, 76], 6.0, 48),
        ],
        tpb, vol=64,
    )
    # Full Swell Choir rises majestically for Mt. Hood & Cascades reveal (t = 18..38s)
    _swell_bars(
        b["choir_swell"],
        [
            (None, 18.0, 0, 0, 0, 0),
            ([50, 55, 59, 66, 69], 6.0, 66, 30, 84, 66),       # Gmaj9/D
            ([50, 54, 57, 68, 69], 8.0, 76, 58, 96, 72),       # Dmaj9(#11) Mt. Hood Lydian climax!
            ([50, 57, 62, 66], 6.0, 64, 48, 78, 22),           # Dmaj7 serene horizon hold
        ],
        tpb,
    )
    mf.save(str(midi_out))
    return midi_out


def compose_scene03(midi_out: Path) -> Path:
    """Scene 03 (26.0 s / 6.5 bars) — Section of Light: Skylight Scoop & Cascading Harp Beams."""
    mf, b = _new_band("Mount Angel 03 - Section of Light (Section A-A)")
    tpb = mf.ticks_per_beat
    dur = 26.0

    # High descending chime echoes as skylight rays wash down the 3 levels
    _place_events(
        b["chime"],
        [
            (3.0, [81], 3.0, 48),        # Scoop zenith (A5)
            (11.0, [78], 3.0, 48),       # Mezzanine bounce (F#5)
            (19.0, [74], 3.5, 50),       # North Ascent lift (D5)
        ],
        dur, tpb, vol=64,
    )
    _swell_bars(
        b["cello"],
        [
            ([38, 45, 50], 6.0, 56, 38, 70, 56),
            ([40, 47, 52], 6.0, 58, 48, 72, 58),
            ([43, 50], 6.0, 58, 48, 72, 56),
            ([38, 45, 50], 8.0, 56, 46, 68, 24),
        ],
        tpb, offset=0,
    )
    _swell_bars(
        b["choir_hush"],
        [
            ([50, 54, 57, 64, 66], 6.0, 62, 34, 76, 56),       # Dmaj9
            ([52, 55, 59, 64, 66], 6.0, 64, 48, 78, 58),       # Em9
            ([50, 55, 59, 66], 6.0, 62, 46, 76, 54),           # Gmaj7/D
            ([50, 57, 62, 64], 4.0, 58, 44, 70, 48),           # A11/D
            ([50, 54, 57, 62], 4.0, 54, 38, 62, 22),           # D
        ],
        tpb,
    )
    # Cascading DESCENDING harp light-beams (literally drawing light pouring down the section!)
    _harp_arps(
        b["harp"],
        [
            ([81, 78, 76, 74], 4.0, 54),
            ([78, 76, 74, 69], 4.0, 54),
            ([78, 76, 71, 67], 4.0, 52),
            ([81, 78, 74, 71], 4.0, 56),
            ([76, 74, 69, 66], 4.0, 52),
            ([74, 69, 66, 62], 6.0, 44),
        ],
        tpb, vol=68,
    )
    _place_events(
        b["solo_ooh"],
        [
            (10.0, [78], 2.4, 60),
            (12.5, [76], 2.2, 58),
            (14.8, [74], 3.2, 62),
            (18.5, [81], 3.8, 58),
        ],
        dur, tpb, vol=70,
    )
    mf.save(str(midi_out))
    return midi_out


def compose_scene04(midi_out: Path) -> Path:
    """Scene 04 (28.0 s / 7 bars) — Sext: North 3D Sun Dome & Seasonal Shadow Sundial."""
    mf, b = _new_band("Mount Angel 04 - Sext (North Sun Dome)")
    tpb = mf.ticks_per_beat
    dur = 28.0

    # Seasonal bell markers aligned to Summer Solstice, Equinox, and Winter low-arc sweep
    _place_events(
        b["chime"],
        [
            (5.5, [81], 3.5, 58),        # Summer Solstice +68.4 deg (high radiant A5)
            (12.5, [78], 3.5, 56),       # Equinox +44.9 deg (balanced F#5)
            (19.5, [74], 4.0, 58),       # Winter Solstice +21.5 deg (warm grounded D5)
        ],
        dur, tpb, vol=72,
    )
    _place_events(
        b["bell_wash"],
        [
            (5.5, [69], 4.0, 52),
            (19.5, [50], 5.0, 58),
        ],
        dur, tpb, vol=74,
    )
    # Cyclical 7-bar solar ostinato
    _swell_bars(
        b["cello"],
        [
            ([38, 45, 50], 4.0, 58, 38, 72, 56),
            ([43, 50], 4.0, 62, 50, 76, 60),
            ([40, 47, 52], 4.0, 62, 52, 78, 60),
            ([45, 52], 4.0, 60, 50, 74, 56),
            ([35, 42, 47], 4.0, 58, 48, 72, 56),
            ([43, 50, 55], 4.0, 58, 48, 70, 52),
            ([38, 45, 50], 4.0, 54, 44, 62, 20),
        ],
        tpb, offset=0,
    )
    _swell_bars(
        b["choir_swell"],
        [
            ([50, 54, 57, 64, 66], 4.0, 64, 34, 80, 58),
            ([50, 55, 59, 66, 69], 4.0, 68, 52, 86, 62),
            ([52, 55, 59, 64, 66], 4.0, 68, 52, 88, 62),
            ([50, 57, 62, 64], 4.0, 64, 48, 80, 56),
            ([50, 54, 59, 64], 4.0, 62, 46, 76, 54),
            ([50, 55, 59, 62], 4.0, 60, 44, 72, 50),
            ([50, 57, 62, 66], 4.0, 56, 38, 66, 22),
        ],
        tpb,
    )
    _harp_arps(
        b["vibes"],
        [
            ([74, 78, 81, 78], 4.0, 48),
            ([74, 79, 83, 79], 4.0, 52),
            ([76, 79, 83, 78], 4.0, 52),
            ([76, 81, 86, 81], 4.0, 50),
            ([74, 78, 83, 78], 4.0, 48),
            ([74, 79, 81, 74], 4.0, 46),
            ([74, 69, 76, 74], 4.0, 40),
        ],
        tpb, vol=58,
    )
    mf.save(str(midi_out))
    return midi_out


def compose_broll(midi_out: Path) -> Path:
    """Act 5 (42.0 s / 7 x 6.0 s cuts) — The Human Hand: Intimate Chamber Interlude (No Choir!)."""
    mf, b = _new_band("Mount Angel 5A - The Human Hand (Craft B-Roll)")
    tpb = mf.ticks_per_beat
    dur = 42.0

    # Tactile bronze chime accents strictly on B1 (Bronze Handle, 0.0s) and B3 (Hero Mushroom Lamp, 36.0s)
    _place_events(
        b["chime"],
        [
            (0.2, [74], 3.0, 48),        # B1 Cast-Bronze Handle
            (36.0, [81], 4.0, 48),       # B3 Hero Mushroom Lamp glow
        ],
        dur, tpb, vol=62,
    )
    # 7 exact 6.0-second harmonic vignettes matching B1 -> B6 -> B7 -> B4 -> B5 -> B2 -> B3
    cello_cuts = [
        ([38, 45], 6.0, 56, 36, 68, 52),       # B1 (00-06s): Bronze Door Handle (D)
        ([40, 47], 6.0, 56, 44, 68, 52),       # B6 (06-12s): Hemlock Louvers (Em7)
        ([43, 50], 6.0, 58, 46, 72, 54),       # B7 (12-18s): Bookstacks & Carrels (Gmaj7)
        ([45, 52], 6.0, 58, 46, 72, 54),       # B4 (18-24s): Slatted Canopy Glide (A11)
        ([35, 42], 6.0, 56, 44, 70, 52),       # B5 (24-30s): Study Carrel & Birch (Bm9)
        ([43, 50], 6.0, 58, 46, 70, 52),       # B2 (30-36s): Floating Mezzanine Desk (G6/9)
        ([38, 45, 50], 6.0, 54, 44, 66, 22),   # B3 (36-42s): Hero Mushroom Lamp (Dmaj9)
    ]
    _swell_bars(b["cello"], cello_cuts, tpb, offset=0)

    # Warm intimate acoustic grand piano chord voicings changing right on every 6.0s edit!
    piano_cuts = [
        ([62, 66, 69, 76, 69, 66], 6.0, 48),   # B1
        ([64, 67, 71, 74, 71, 67], 6.0, 48),   # B6
        ([62, 67, 71, 78, 71, 67], 6.0, 50),   # B7
        ([64, 69, 74, 76, 74, 69], 6.0, 50),   # B4
        ([59, 62, 66, 73, 66, 62], 6.0, 48),   # B5
        ([62, 67, 69, 76, 69, 67], 6.0, 50),   # B2
        ([62, 66, 69, 74, 76, 74], 6.0, 46),   # B3
    ]
    _harp_arps(b["piano"], piano_cuts, tpb, vol=62)

    # Close orchestral harp counterpoint (6 beats per 6s cut -> silky tactile craft rhythm)
    harp_cuts = [
        ([74, 69, 78, 69, 76, 69], 6.0, 46),
        ([76, 71, 78, 71, 74, 71], 6.0, 46),
        ([78, 71, 81, 71, 78, 74], 6.0, 50),
        ([76, 74, 81, 74, 76, 69], 6.0, 50),
        ([74, 69, 78, 69, 73, 66], 6.0, 48),
        ([76, 71, 78, 71, 74, 67], 6.0, 48),
        ([74, 69, 76, 78, 74, 69], 6.0, 44),
    ]
    _harp_arps(b["harp"], harp_cuts, tpb, vol=64)

    # Soft vibraphone wood-craft sparkles on beats 1 & 4 of each 6s cut
    vibe_ev: list[tuple[float, list[int], float, int]] = []
    vibe_notes = [78, 76, 81, 76, 74, 78, 74]
    for idx, vn in enumerate(vibe_notes):
        t0 = idx * 6.0
        vibe_ev.append((t0 + 0.0, [vn], 2.2, 42))
        vibe_ev.append((t0 + 3.0, [vn - 5], 2.2, 36))
    _place_events(b["vibes"], vibe_ev, dur, tpb, vol=54)

    mf.save(str(midi_out))
    return midi_out


def compose_scene05(midi_out: Path) -> Path:
    """Scene 05 (24.0 s / 6 bars) — Vespers Prelude: Hidden Acoustic Wood Chamber (Auditorium 327)."""
    mf, b = _new_band("Mount Angel 05 - Vespers Prelude (Auditorium 327)")
    tpb = mf.ticks_per_beat
    dur = 24.0

    # Warm singing cello solo inside the flared wood acoustic room
    _place_events(
        b["cello"],
        [
            (0.0, [50], 3.8, 64),        # D3 warm opening wood resonance
            (4.0, [54], 2.0, 62),        # F#3
            (6.0, [57], 2.0, 66),        # A3
            (8.0, [55], 3.8, 64),        # G3
            (12.0, [54], 2.0, 62),       # F#3
            (14.0, [52], 2.0, 58),       # E3
            (16.0, [50], 3.8, 60),       # D3
            (20.0, [38, 45], 3.8, 52),   # Low D2-A2 repose
        ],
        dur, tpb, vol=82,
    )
    # Soft warm strings pad cradling the wood chamber
    _swell_bars(
        b["strings"],
        [
            ([50, 57, 62], 4.0, 48, 20, 54, 42),
            ([50, 54, 57, 62], 4.0, 50, 40, 58, 46),
            ([47, 55, 59, 62], 4.0, 52, 42, 60, 46),
            ([45, 52, 57, 64], 4.0, 50, 40, 56, 42),
            ([50, 54, 57, 62], 4.0, 48, 36, 54, 38),
            ([50, 57], 4.0, 42, 32, 44, 14),
        ],
        tpb,
    )
    # Sparse resonant grand piano inside Room 327 (literally framing the black grand piano on stage!)
    _place_events(
        b["piano"],
        [
            (0.5, [62, 69], 3.0, 46),
            (4.5, [66, 74], 3.0, 48),
            (8.5, [67, 74], 3.0, 48),
            (12.5, [64, 73], 3.0, 46),
            (16.5, [62, 69, 74], 3.2, 44),
            (20.5, [62, 69], 3.0, 36),
        ],
        dur, tpb, vol=64,
    )
    # Solo Ooh answers gently over the flared wooden trumpet shell (t = 10..20s)
    _place_events(
        b["solo_ooh"],
        [
            (10.0, [74], 2.8, 58),
            (13.0, [73], 2.4, 56),
            (15.6, [74], 4.2, 60),
        ],
        dur, tpb, vol=72,
    )
    # Hushed Monk Choir enters quietly in the final 8 seconds as evening approaches
    _swell_bars(
        b["monks"],
        [
            (None, 16.0, 0, 0, 0, 0),
            ([50, 57], 8.0, 46, 14, 50, 18),
        ],
        tpb,
    )
    mf.save(str(midi_out))
    return midi_out


def compose_scene06(midi_out: Path) -> Path:
    """Scene 06 (34.0 s / 8.5 bars) — Compline: Blue Hour -> 3-Toll 9 PM Lights-Out -> Starlight Credits."""
    mf, b = _new_band("Mount Angel 06 - Compline (9 PM Bells & Starlight)")
    tpb = mf.ticks_per_beat
    dur = 34.0

    # THREE REAL ABBEY COMPLINE BELL TOLLS synchronized DEAD-ON to the 3 waves of 9:00 PM lights out!
    #   Wave 1 (16.4-17.0s): fixtures/lamps off   -> Bell #1 (A3) at 16.45 s
    #   Wave 2 (17.9-18.5s): carrel/stacks off    -> Bell #2 (E3) at 17.95 s
    #   Wave 3 (19.8-20.6s): ceiling/skylight off -> Bell #3 (DEEP D3) at 19.80 s (long cathedral ring!)
    _place_events(
        b["bell"],
        [
            (16.45, [57], 4.2, 92),      # Toll 1: A3 (Desk lamps out)
            (17.95, [52], 4.5, 98),      # Toll 2: E3 (Lower bookstacks out)
            (19.80, [50], 8.5, 112),     # Toll 3: Deep D3 Abbey Compline Bell (Skylight crown out!)
        ],
        dur, tpb, vol=116,
    )
    _place_events(
        b["bell_wash"],
        [
            (16.46, [57], 4.2, 64),      # Warm bronze doubling on Toll 1
            (17.96, [52], 4.5, 68),      # Warm bronze doubling on Toll 2
            (19.81, [50, 62], 8.5, 76),  # Deep octave bronze resonance on Toll 3
        ],
        dur, tpb, vol=92,
    )

    # Cello warm twilight glow -> releases cleanly into sub-bass D2 night breath under the stars
    _swell_bars(
        b["cello"],
        [
            ([38, 45, 50], 4.0, 58, 34, 72, 58),   # 00-04s: Lantern glow
            ([43, 50], 4.0, 60, 50, 74, 58),       # 04-08s: Blue-hour ascent
            ([35, 42, 47], 4.0, 58, 48, 70, 54),   # 08-12s: Sanctuary on hill
            ([45, 52], 4.0, 54, 46, 64, 44),       # 12-16s: Dusk deepens
            ([38, 45], 6.0, 48, 40, 52, 34),       # 16-22s: 9 PM Lights-out bells
            ([38, 45], 6.0, 40, 32, 40, 22),       # 22-28s: Lift to horizon & stars
            ([38], 6.0, 34, 22, 24, 6),            # 28-34s: Starlight credits exhale to silence
        ],
        tpb, offset=0,
    )

    # Little Swell Choir glows through blue hour, then yields to the 9 PM bells & Monk Choir
    _swell_bars(
        b["choir_hush"],
        [
            ([50, 54, 57, 64], 4.0, 62, 32, 76, 58),       # 00-04s: Dadd9
            ([50, 55, 59, 64, 66], 4.0, 64, 50, 78, 60),   # 04-08s: Gmaj9/D
            ([50, 54, 59, 64], 4.0, 60, 48, 74, 54),       # 08-12s: Bm9
            ([50, 57, 62, 64], 4.0, 54, 44, 64, 38),       # 12-16s: A11/D softening for bells
            ([50, 57, 62], 5.0, 44, 34, 44, 12),           # 16-21s: Dissolving as lights go out
            (None, 13.0, 0, 0, 0, 0),
        ],
        tpb,
    )

    # Studio Symphonic Choir whispers the Compline D-A fifth beneath the emerging stars (t = 20..33.5s)
    _swell_bars(
        b["monks"],
        [
            (None, 20.0, 0, 0, 0, 0),
            ([50, 57], 7.0, 54, 14, 52, 36),               # 20-27s: Horizon lift & first constellations
            ([50, 57], 7.0, 44, 34, 38, 6),                # 27-34s: Compline Great Silence
        ],
        tpb,
    )

    # Harp twilight ripples -> sparse crystalline starlight drops (descending Compline motif A-F#-E-D)
    _place_events(
        b["harp"],
        [
            # Gentle twilight pulses (0..15s)
            (0.0, [62], 1.8, 42), (2.0, [69], 1.8, 40),
            (4.0, [67], 1.8, 44), (6.0, [74], 1.8, 42),
            (8.0, [66], 1.8, 42), (10.0, [71], 1.8, 40),
            (12.0, [64], 1.8, 38), (14.0, [69], 1.8, 36),
            # Emerging Starfield drops after 9 PM lights out (21.5..32.0s)
            (21.8, [81], 2.8, 44),       # High A5 star
            (23.8, [78], 2.8, 40),       # F#5 star
            (25.8, [76], 2.8, 38),       # E5 star
            (27.8, [74], 3.2, 36),       # D5 star
            (30.2, [81], 3.2, 28),       # Final high starlight harmonic
        ],
        dur, tpb, vol=64,
    )
    # Two whisper-soft high vibraphone starlight twinkles during the credits canvas
    _place_events(
        b["vibes"],
        [
            (24.8, [86], 3.5, 30),       # D6 starlight shimmer
            (29.0, [81], 4.2, 24),       # A5 final stillness
        ],
        dur, tpb, vol=50,
    )

    mf.save(str(midi_out))
    return midi_out


COMPOSERS = {
    "scene00": compose_scene00,
    "scene01": compose_scene01,
    "scene02": compose_scene02,
    "scene03": compose_scene03,
    "scene04": compose_scene04,
    "broll": compose_broll,
    "scene05": compose_scene05,
    "scene06": compose_scene06,
}


# =============================================================================
# RENDER, MIX & MUX HELPERS
# =============================================================================


def render_midi_abbey(midi_path: Path, wav_out: Path, sample_rate: int = 48000) -> Path:
    """Render MIDI via TiMidity using GM (Bank 0) + KBH Choir (Bank 1) + Abbey Bells/Monks (Bank 2)."""
    timidity_bin = shutil.which("timidity") or "/usr/bin/timidity"
    cmd = [
        timidity_bin,
        "-Ow",
        "-s",
        str(sample_rate),
        "-EFreverb=d,72",
        "-A85",
    ]
    for cfg in (TIMIDITY_GM_CFG, TIMIDITY_CHOIR_CFG, TIMIDITY_BELLS_CFG):
        if cfg.exists():
            cmd.extend(["-c", str(cfg)])
    cmd.extend(["-o", str(wav_out), str(midi_path)])
    res = subprocess.run(cmd, check=False, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"timidity failed ({res.returncode}): {res.stderr.strip()}")
    return wav_out


def wav_metrics(wav_path: Path) -> dict[str, float]:
    """Compute duration, peak dBFS, and RMS dBFS for a 16-bit PCM WAV."""
    with wave.open(str(wav_path), "rb") as wf:
        sr = wf.getframerate()
        ch = wf.getnchannels()
        n = wf.getnframes()
        raw = wf.readframes(n)
    pcm = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if ch > 1:
        pcm = pcm.reshape(-1, ch)
    peak = float(np.max(np.abs(pcm))) if pcm.size else 0.0
    rms = float(np.sqrt(np.mean(pcm * pcm))) if pcm.size else 0.0
    peak_db = 20.0 * math.log10(max(1e-7, peak))
    rms_db = 20.0 * math.log10(max(1e-7, rms))
    return {
        "duration_sec": round(n / float(sr), 3),
        "peak_dbfs": round(peak_db, 2),
        "rms_dbfs": round(rms_db, 2),
    }


def concat_full_suite_wav(wavs: list[Path], out_wav: Path, sample_rate: int = 48000) -> dict[str, float]:
    """Concatenate all 8 mastered stereo WAVs into one continuous 256.0 s audition WAV."""
    chunks: list[bytes] = []
    for wp in wavs:
        with wave.open(str(wp), "rb") as wf:
            chunks.append(wf.readframes(wf.getnframes()))
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        for ch in chunks:
            wf.writeframes(ch)
    return wav_metrics(out_wav)


def mux_mp4_with_wav(mp4_path: Path, wav_path: Path) -> Path:
    """Stream-copy H.264 video and mux 48 kHz 256 kbps AAC audio into `<stem>_audio.mp4`."""
    out_mp4 = mp4_path.with_name(f"{mp4_path.stem}_audio.mp4")
    ffmpeg_bin = shutil.which("ffmpeg") or "/usr/bin/ffmpeg"
    cmd = [
        ffmpeg_bin,
        "-y",
        "-i",
        str(mp4_path),
        "-i",
        str(wav_path),
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-c:v",
        "copy",
        "-c:a",
        "aac",
        "-b:a",
        "256k",
        "-ar",
        "48000",
        "-ac",
        "2",
        "-shortest",
        "-movflags",
        "+faststart",
        str(out_mp4),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    return out_mp4


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Build & mux Benedictine Hours & Abbey Bells audio suite.")
    p.add_argument("--scenes", default="all", help="Comma-separated scene keys (e.g. scene00,scene06) or 'all'")
    p.add_argument("--music-only", action="store_true", help="Build MIDI + render TiMidity music WAVs only")
    p.add_argument("--speak", action="store_true", help="Synthesize Argon III-C narration WAVs via studio speak")
    p.add_argument("--mix", action="store_true", help="Mix final 48 kHz stereo master WAVs (+ 256s full suite)")
    p.add_argument("--mux", action="store_true", help="Mux master WAVs onto all matching QHD MP4s (-c:v copy)")
    p.add_argument("--force", action="store_true", help="Re-synthesize narration WAVs even if already present")
    return p.parse_args()


def main() -> int:
    args = parse_args()
    do_all = not (args.music_only or args.speak or args.mix or args.mux)
    do_music = args.music_only or do_all
    do_speak = args.speak or do_all
    do_mix = args.mix or do_all
    do_mux = args.mux or do_all

    wanted = None if args.scenes.lower() == "all" else {k.strip() for k in args.scenes.split(",") if k.strip()}
    selected = [s for s in SCENES if wanted is None or s["key"] in wanted]

    report: dict[str, dict] = {}
    master_wavs: list[Path] = []

    for sc in selected:
        key = sc["key"]
        sdir = ROOT_DIR / sc["dir"]
        sdir.mkdir(parents=True, exist_ok=True)
        midi_path = sdir / f"{sc['dir']}_score.mid"
        music_wav = sdir / f"{sc['dir']}_music.wav"
        narr_wav = sdir / f"{sc['dir']}_narration.wav"
        master_wav = sdir / f"{sc['dir']}.wav"
        script_scr = sdir / "script.scr"
        rec: dict = {"duration_sec": sc["duration_sec"]}

        if do_music:
            print(f"[{key}] Composing MIDI & rendering TiMidity Abbey Bells/Choir -> {music_wav.name}")
            COMPOSERS[key](midi_path)
            render_midi_abbey(midi_path, music_wav)
            rec["music"] = wav_metrics(music_wav)

        if do_speak:
            if script_scr.exists() and (args.force or not narr_wav.exists() or narr_wav.stat().st_size < 4096):
                print(f"[{key}] Synthesizing Argon III-C narration -> {narr_wav.name}")
                synthesize_narration(script_scr, narr_wav)
            if narr_wav.exists():
                rec["narration"] = wav_metrics(narr_wav)

        if do_mix:
            if not music_wav.exists():
                print(f"[{key}] Skipping mix: {music_wav.name} missing (run --music-only first)")
            else:
                stats = mix_segment_master_wav(
                    music_wav=music_wav,
                    narration_wav=narr_wav if narr_wav.exists() else None,
                    master_wav_out=master_wav,
                    duration_sec=float(sc["duration_sec"]),
                    speech_start_sec=float(sc["speech_start_sec"]),
                    music_gain=float(sc["music_gain"]),
                    duck_ratio=float(sc["duck_ratio"]),
                    voice_gain=0.92,
                    fade_in_sec=float(sc["fade_in_sec"]),
                    fade_out_sec=float(sc["fade_out_sec"]),
                )
                rec["master"] = {**stats, **wav_metrics(master_wav)}
                master_wavs.append(master_wav)
                print(
                    f"[{key}] Master WAV ready ({rec['master']['duration_sec']}s, "
                    f"peak={rec['master']['peak_dbfs']} dBFS, rms={rec['master']['rms_dbfs']} dBFS)"
                )

        if do_mux and master_wav.exists():
            muxed: list[str] = []
            for pat in sc["mp4_globs"]:
                for mp4 in sorted(ROOT_DIR.glob(pat)):
                    if mp4.stem.endswith("_audio"):
                        continue
                    out_m = mux_mp4_with_wav(mp4, master_wav)
                    muxed.append(out_m.name)
                    print(f"[{key}] Muxed -> {out_m.name}")
            if muxed:
                rec["muxed_mp4s"] = muxed

        report[key] = rec

    if do_mix and len(master_wavs) == len(SCENES):
        suite_wav = ROOT_DIR / "mount_angel_hours_full_suite_256s.wav"
        suite_stats = concat_full_suite_wav(master_wavs, suite_wav)
        report["full_suite_256s"] = suite_stats
        print(f"[suite] Continuous 64-bar master WAV -> {suite_wav.name} ({json.dumps(suite_stats)})")

    print("[audio-report]", json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
