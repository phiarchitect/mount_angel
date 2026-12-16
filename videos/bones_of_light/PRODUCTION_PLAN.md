# Episode 6 — *Bones of Light*: Chronological Hybrid Documentary (`videos/bones_of_light/`)

Local WebGL2 + Hybrid Technical Documentary (`2560×1440 @ 30.00 fps` CFR, zero cloud GPU spin-up) tracing **Stefan J. Medwadowski** (Structural Engineer, Job No. `340`) and **Alvar Aalto / Vernon DeMars**'s structural frame rising **strictly in chronological ground-up order** from basalt hillside caissons through the finished building.

- **Narrative Tone**: Sparse, plain-spoken architectural explanation (`~185` words across 12 beats in `script.scr`, Argon III-C `[style:resonant]`) leaving generous musical and visual breathing room (`60 BPM` / `120 BPM` bar-aligned D-modal score), while on-screen blueprint plates carry sheet numbers and member callouts.
- **Chronological Construction Sequence (Ch 1 → Ch 6)**:
  1. **`ch01_horizontal_split` (`30.0 s`)**: Belled concrete caissons → Level 1 footings & retaining base (`buildClipZ: -12.2 → -4.6 m`, `concrete`) + Cycles Section A-A wipe (`sec_01_aa_arch.png` ↔ `sec_02_aa_structure.png`) + `33-s2_proof.png` & `SUB_S2S4.png`.
  2. **`ch02_hillside_concrete` (`32.0 s`)**: Level 2 `G2.x` girders → Mezzanine horseshoe & Level 2 solid-faced H-piers (`buildClipZ: -4.6 → -0.45 m`, `concrete`) + `34-s3_proof.png` + Cycles Mid-Level & Mezzanine wipe (`sec_06_l2_mezz_full_cut.png` ↔ `sec_05_l2_mezz_concrete.png`) + `H_COL_L2.png` paired with `visit_st12.jpg`.
  3. **`ch03_transfer_saddles` (`32.0 s`)**: Level 3 slab & paired `18"Ø` concrete shafts (`buildClipZ: -0.45 → +3.45 m`, `concrete`) → `EL. +139'-10"` handoff into `16WF36` saddles & 5 radial `24WF68` fan girders (`buildClipZ: +3.45 → +4.65 m`, `skeleton`) + `D_S16.png` / `36-s5_proof.png`.
  4. **`ch04_scoop_and_ring` (`34.0 s`)**: Curved `D/S17` scoop trusses, `24WF68` inner ring & raised `+10"` perimeter eave (`buildClipZ: +4.3 → +6.8 m`, `skeleton → steel`) + moving Section X sweep (`secD: +12.0 → -3.41 m`, `hybrid`) + `D_S17.png` / `F_G_S17.png` + `photo_match_{06,08}.png`.
  5. **`ch05_auditorium_and_canopy` (`32.0 s`)**: Clear-span `21WF68` Auditorium girders & `4I7.7` conical lobby trimmers (`buildClipZ: +3.4 → +6.8 m`, `skeleton`) + moving Section Y sweep (`secD: -18.0 → -4.0 m`, `hybrid`) + `49-s18` Entry Canopy (`skeleton`) + `sec_03_bb_arch.png` + `AUD_S5.png`/`A7_S16.png`/`CANOPY_S18.png` paired with `visit_au01.jpg` & `visit_ex10.jpg`.
  6. **`ch06_bones_of_light_reprise` (`30.0 s`)**: Full completed skeleton → radial cladding curtain (`cladMode="radial"`, `cladDeg: -10° → 145°`) closing brick, copper, and interior millwork under June noon light + `sec_04_well_mezz_arch.png` + project web & repo card.

## Pipeline Scripts
1. `build_narration.py` — Synthesizes the 12 sparse Argon III-C cues via `studio speak` and writes `narration/narration_manifest.json`.
2. `score.py` — Aligns `120 BPM` (`2.00 s` bar grid) D-modal choral/cello/harp/vibraphone score + ducked narration into `bones_of_light_master.wav`, `timeline_audio.json`, and `mount_angel_bones_of_light_qhd.srt`.
3. `render_bones_of_light.py` — Hybrid compositor weaving the 6 local WebGL2 chapter MP4s, Cycles cross-section wipes, registered S-series overlays, structural detail crops, and site photography into `mount_angel_bones_of_light_qhd.mp4` (`2560×1440 @ 30.00 fps` CFR).
