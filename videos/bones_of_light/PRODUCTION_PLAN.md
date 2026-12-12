# Episode 6 — *Bones of Light*: Structural Steel & Reinforced Concrete Film (`videos/bones_of_light/`)

Six-chapter (`3m 12s` / `5,760` frames @ `30.00 fps` CFR, `2560×1440` QHD) architectural engineering documentary tracing **Stefan J. Medwadowski** (Structural Engineer, Job No. `340`) and **Alvar Aalto / Vernon DeMars**'s hybrid tectonic split at **`EL. +139'-10"`** (`+11'-4"` above Level 3).

- **Score & Narration**: Unified `60 BPM` (`1 bar = 4.00 s`) D-modal choral & cello/harp/vibraphone suite paired with sparse **Argon III-C** (`[style:resonant]`) narration (1 concise sentence per chapter, following `videos/STUDIO.md`).
- **Detail Registry Source**: `references/structural_details/details_manifest.json` (`H_COL_L2`, `D_S16`, `D_S17`, `F_G_S17`, `A7_S16`, `AUD_S5`, `CANOPY_S18`, `SUB_S2S4`).

| Chapter | Folder | Duration | Detail IDs | Mode Arc | Musical Focus |
| :--- | :--- | :---: | :--- | :--- | :--- |
| **1. Horizontal Split (`EL. +139'-10"`)** | `ch01_horizontal_split/` | `32.0 s` | Overview | `off -> hybrid -> skeleton` | Opening D-dorian unison + cello ostinato |
| **2. Hillside Concrete & H-Columns** | `ch02_hillside_concrete/` | `32.0 s` | `SUB_S2S4`, `H_COL_L2` | `skeleton` (`Z` / radial reveals) | Deep contrabass/cello fifths, sparse chimes |
| **3. Paired Columns & `16WF36` Saddles** | `ch03_transfer_saddles/` | `32.0 s` | `D_S16` | `hybrid` | Ascending harp arpeggios + muted swell |
| **4. Scoop Trusses & `24WF68` Ring** | `ch04_scoop_and_ring/` | `32.0 s` | `D_S17`, `F_G_S17` | `hybrid` | Warm choir sustained fifths over curves |
| **5. Clear-Span Auditorium & Entry Grid** | `ch05_auditorium_and_canopy/` | `32.0 s` | `AUD_S5`, `A7_S16`, `CANOPY_S18` | `hybrid -> skeleton` | Rhythmic vibraphone span + brass accents |
| **6. Bones of Light Reprise** | `ch06_bones_of_light_reprise/` | `32.0 s` | Integrated Hall | `skeleton -> hybrid -> off` | Full D-modal choir resolution + noon light |

## Production Workflow (Next)
1. Validate all 6 `motion.json` flight paths (`videos/check_clearance.py`) and inspect 5 diagnostic QHD frames (`--test-frames`) with `studio motion` or Blender Cycles `--site-mode broad_lidar`.
2. Add per-chapter `score.py` and root `assemble_film.py` generating `mount_angel_bones_of_light_qhd.mp4` + playlist entry (`Episode 6` in `videos/unfolding_blender/youtube.json`).
