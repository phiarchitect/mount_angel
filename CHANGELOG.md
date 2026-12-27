# Changelog

All notable changes to the Mount Angel Abbey Library constructive vector and 3D architectural modeling project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [2.5.0] - 2026-12-26

### Added
- **Vertical Face-of-Concrete (`L-ANNO-FOC`) Alignment Axes & Locked Section Origins (`src/phiarchitect/mountangel/scriptorium/__init__.py`, `docsrc/_extra/scriptorium-viewer.js`, `scripts/trace_scriptorium_complete.py`, `scripts/trace_core_plans.py`)**:
  - Added teal (`#0d9488`) dash-dot (`8,3,2,3`) `L-ANNO-FOC` vertical alignment axes and locked `origin_px = [x_foc, y_floor]` across wall, stair, elevator, retaining-wall, and skylight sections (`17-a17:1A..5B`, `18-a18:1..5B`, `07-a7:1..2/A7`, `22-a22`, `23-a23`, `37-s6:RET_WALL/S6`, `45-s14:F/S14`).
  - Shifted `17-a17:1C/A17` and `1D/A17` inward `-4.69'` in `scripts/apply_world_frames.py` so their Level 1 `F.O.C.` axes land on the stepped-back Level 1 concrete perimeter wall.
- **`break_line` & Labeled `datum_line` Support with Split Tall Wall Sections Spread in 3D (`df75b32`)**:
  - Added magenta dashed zig-zag `break_line` annotations (`#c026d3`) and rounded pill `datum_line` labels (`#0284c7`) across 2D proofs, workbench viewer, and 3D Artifact Space.
  - Split tall wall/skylight sections across archival break lines (`17-a17`: `1A..1D`, `2A..2B`, `3A..3B`, `4A..4B`, `5A..5B`; `18-a18`: `5A/A18`, `5B/A18`, `5C/A18`), anchored each sub-section at its true Z datum, and added labeled datums across `07-a7`, `22-a22`, `23-a23`, `37-s6`, `45-s14`, `47-s16`, and `48-s17`.
- **Automated 3D Cross-Plane Alignment Audit (`scripts/audit_3d_alignment.py`, `tests/test_scriptorium.py`)**:
  - Added `audit_3d_alignment.py` verifying `37` horizontal Z-datums (`max_err=0.73 ft`) and `24` vertical `L-ANNO-FOC` axes (`max_u_err=0.0 ft`) with `0` failures, locked by `test_3d_cross_plane_alignment_and_foc_datums()`.
- **Self-Evaluation Diagnostics & WF/Channel Steel Refinement (`scripts/evaluate_scriptorium.py`)**:
  - Automated ink-hit, shift-candidate, collision, and overhang audits across `47` sheets (`336` artifacts, `141` calibrated, `165` 3D planes, `3,025` typed primitives, `294` WorkFacts): `ALL mean_ink=1.13 px` (`hit@2px=84.0%`), `CORE mean_ink=1.09 px` (`hit@2px=85.0%`), `core_extreme=0`, `shift_cands=0`, `collisions=0`, `overhangs=0`.

### Fixed
- **Core Hallucination Cleanup (`70` → `46`, `-34%`) & Section Datum Accuracy**:
  - Removed duplicated L2 overhead lines from `04-a4` (canonicalized on `09-a9`), trimmed `09-a9` arcs to `24°..156°`, replaced `08-a8` overhead placeholders with faceted L1 perimeter soffits, drum soffit (`R=31'-10"`), and radial ribs, replaced `10-a10`'s circular outer cove with 4 faceted perimeter soffits, inset `36-s5` Bay 3/4 eaves and rafters inward `1.8'`, cleaned `13-a13` section walls/canopy columns/glazing, and replaced `27-a26` Dutch door arcs with straight gate panels.
  - Corrected `18-a18:1..3/A18` South Wing ceiling label to `CEIL +138'-11"` (`Z=+10.42'`), `23-a23:STAIR4/A23` `px_per_ft_y=6.95`, and `23-a23:ELEVATOR/A23` origin to `[868.0, 546.0]` (`px_per_ft_y=7.08`).
  - Updated `scripts/audit_vertical_stacking.py` cross-RCP checks to match the deduplicated `03-a3` / `08-a8` / `09-a9` ownership (`85/85` checks, `0` failures, `max_drift_ft=0.00042`).
  - Persisted `45-s14` labeled datums and `V-S14-F-FOC` axis directly inside `trace_core_plans.py:build_45_s14`.

---

## [2.4.0] - 2026-12-23

### Added
- **Multi-Discipline Plan Architecture & Live 2D `Level Layers ▾` Overlays (`docsrc/_extra/scriptorium-viewer.{html,css,js}`)**:
  - Deduplicated augmented plans (`08-a8`, `09-a9`, `10-a10`, `29-f1`, `30-f2`, `31-f3`) to discipline-only layers plus shared working points, regulating rays, and grids (`2,848` → `2,639` total primitives, `-209` duplicate vectors).
  - Added the live **Level Layers ▾** overlay switcher projecting sibling sheet vectors through the active `PLAN/` transform (`Level 1`, `Level 2`, `Level 3`, `Roof`), auto-loading the corresponding primary construction plan (`03-a3`/`04-a4`/`05-a5`) when viewing an augmented sheet, and surfacing `Overlay · Source:` popups with one-click jump links.
- **Canonical 5-WP Control Counter & Level 3 Entrance Funnel (`src/phiarchitect/mountangel/scriptorium/datum.py`)**:
  - Added `CONTROL_COUNTER_WORLD_ORIGIN_FT` and `get_control_counter_geometry_ft()` implementing the exact 5-WP keyhole counter (`WPX`, `WPE`, `WPD`, `WPB`, `WPC`, bronze rail, Dutch door swings, 2-tread floor transition), wired identically into both `27-a26` (`px_per_ft=13.83`) and `05-a5` (`243` primitives including angled entrance funnel walls, Vestibule `316`, S-curve, Head Librarian diagonal, and Restroom plumbing chase).
- **Enriched `10-a10` RCP & Extended Stacking Verification (`scripts/audit_vertical_stacking.py`, `tests/test_scriptorium.py`)**:
  - Added the Main Lobby `7 × 5'-6"` coffer/lighting grid and Reading Room radial ceiling coves (`R=46.5'`, `R=78.5'`) to `10-a10` (`54` primitives).
  - Expanded plumb stacking audits to `90` checks (`0` failures, `0.00042 ft` max drift), verifying `WP3`/`WP3A`/`WP4`/`WP5`/`WP6`/`WP8` across all 14 horizontal plans while scoping column/wall checks to primary arch & structural sheets.
  - Added `test_control_counter_5wp_geometry()` and `test_augmented_plans_deduplicated()` (`23` total passing tests).

### Fixed
- **Partitions, Clipped Detail Crops & `27-a26` Fact Reconciliation**:
  - Refined `04-a4` (`199` primitives) and `03-a3` (`112` primitives) interior partitions, widened clipped bounding boxes across `05-a5`, `07-a7`, `08-a8`, `09-a9`, `10-a10`, `13-a13`, `31-f3`, `36-s5`, `38-s7`, `39-s8`, and `46-s15`, reconciled `27-a26:PLAN/A26` measured facts to `13.83 px/ft`, and removed `11` unused imports in `scripts/trace_scriptorium_complete.py`.

---

## [2.3.0] - 2026-12-20

### Added
- **Architectural Scriptorium & 47-Sheet Semantic Vector Capture (`src/phiarchitect/mountangel/scriptorium/`, `drawings/`)**:
  - Partitioned all `47` archival sheets (`26` A-Series, `3` F-Series, `18` S-Series) into `327` atomic artifacts (`167` traced, `126` calibrated, `293` zoomed `2×` crops), `2,848` typed `SemanticPrimitive` vectors, `294` `WorkFacts` (`211` `verified_ink` + `83` `cross_checked`), and `91` exported `fabrica_parameters.json` entries.
  - Extracted the reusable `scriptorium` subpackage (`__init__.py`, `cad.py` with `TraceBuilder` and `fit_wp_calibration`, `datum.py` with `VERTICAL_STACK` and `BOOKCASE_CENTERLINES`) backed by `21` regression tests in `tests/test_scriptorium.py`.
- **Master Datum Anchoring & Plumb Vertical Stacking (`scripts/audit_vertical_stacking.py`)**:
  - Calibrated double-scale Basic Plan Layout `06-a6` via anisotropic least-squares WP fitting, locked shared walls/stairs/elevator/piers/columns to `VERTICAL_STACK` across 11 plans (`84` checks, `0` failures, `0.00042 ft` max drift), separated concrete cores from `5"` brick veneer U-wraps, and coordinated dashed overhead lines across floor plans and RCPs (`A3↔A8`, `A4↔A9`, `A5↔A10`).
- **2D Scriptorium Workbench & Closed-Loop Redlining (`docsrc/_extra/scriptorium-viewer.{html,css,js}`, `scripts/serve_scriptorium.py`)**:
  - Added decluttered `Display ▾` / `Filters ▾` popovers, click-to-inspect vector detail popups with sidebar auto-scroll and hollow-polygon stroke hit-testing, `2:Crop` / `3:Position` redline advice tools synced live to `drawings/user_traces.json`, and an `open` → `addressed` (`[CHECK]`) → `✓ Confirm & Remove` / `↺ Reopen` follow-up lifecycle.
- **3D Artifact Space (`docsrc/_extra/scriptorium-3d.{html,css,js}`, `scripts/apply_world_frames.py`)**:
  - Projected `155` calibrated artifacts into 3D space independent of the legacy model, with perpendicular framing (`P`), section cuts (`Off / Half-Space / Slice ±2 m`, `X`), spatial `Neighbors`, Bay 1–4 cut planes, and interactive `Measure (M)`.
- **Scan-Locked Bookcase Centerlines (`BOOKCASE_CENTERLINES`, `bookcase_centerline_params()`)**:
  - Replaced guessed filled stack polygons with `128` edge-fitted open 2-point centerlines snapped to Aalto's `3'-0"` module across `31-f3` (L1: `40` ranges / `199` double-faced units), `29-f1` (L2: `50` ranges / `228` double-faced + `4` single-faced units vs. Aalto's `229` schedule), and `30-f2` (L3: `38` ranges / `219` double-faced + `22` single-faced units).
- **Process Chronicle Log (`docsrc/log/26.354-102000/`)**:
  - Published the repeatable 7-stage Semantic Vector Capture chronicle linking live workbench tools, proofs, and audits.

### Fixed
- **Legacy Assumption Purge & User Redline Alignment**:
  - Removed unverified skylight, exhaust-fan, joist, and steel purlin leaks across `03-a3`–`10-a10`, `29-f1`–`31-f3`, and `33-s2`–`36-s5`, and applied user `Position` redlines on `02-a2`, `09-a9`, `10-a10`, `29-f1`, `30-f2`, `31-f3`, and `34-s3`.

---

## [2.2.0] - 2026-12-15

### Added
- **Episode 6 QHD Film — *Bones of Light* ([`youtu.be/ebMfOTUhJOk`](https://youtu.be/ebMfOTUhJOk))**:
  - Produced and published the `3m 38s` (`218.000 s`, `2560×1440` QHD, `30/1` CFR) Cycles OptiX architectural-engineering documentary on `@phiarchitect` and inserted it at position `2` in playlist [`PLayuoVMxHBKg`](https://www.youtube.com/playlist?list=PLayuoVMxHBKg) immediately before *Summer Solstice*.
  - Built strictly in ground-up chronological order paired sheet-by-sheet with Stefan J. Medwadowski's S-series structural blueprints (`37-S6`, `38-S7`, `N/S15`, `36-S5`, `D/S17`, `49-S18`), original Midiator chamber score, narration, and English `.srt` closed captions (`videos/bones_of_light/`).
- **12th Model Layer — `5c_Concrete_Formwork` & Structural Frame Upgrades (`624,326` OBJ faces across `12` layers)**:
  - Modeled shored timber columns, diagonal cross-bracing, open girder/rib trough beam boxes, `U`-stirrup steel rebar cages, and slab rebar mats for monolithic Level 2/Level 3 pours; added mid-span tangential girders `G2.1–G2.4`, full-height concrete piers flush to beam soffits, hillside retaining base & belled caissons, East wall geometry fix, real solid material colors in cuts, upgraded `72`-segment cylindrical columns & skylight wells, and whole-member steel drop-in animations (`scripts/blender_unfolding_fx.py`, `videos/library_choreography.js`).
- **Section-Match Sheet `18-A18` Overlay & Structural Detail Crops**:
  - Added `docsrc/_extra/overlays/section_match_scoop_18a18.png` (wired into `docsrc/_extra/library-3d.js`) alongside 7 cropped blueprint detail plates (`references/structural_details/crops/*.png`).
- **Centralized Multi-Pod Runpod Fleet Shim (`scripts/runpod_fleet.py`, `scripts/runpod_bones_worker.py`)**:
  - Migrated multi-GPU Cycles orchestration across 4× Secure Cloud RTX 4090 pods to `photon-platform/studio` `v0.4.0` (`studio fleet`) with automatic live progress dashboards.

---

## [2.1.0] - 2026-12-12

### Added
- **Dr. Medwadowski Concealed ASTM A36 Roof Steel Layer (`ingetrazo_3d/components/structural_steel.py`, `5b_Structural_Steel_Frame`)**:
  - Built 2-manifold AISC extruded structural sections (`add_wide_flange_beam_ft`, `add_steel_channel_ft`, `add_steel_angle_ft`, `add_steel_pipe_col_ft`), continuous `24WF68` fan girders, `16WF36` transfer saddles, curved `D/S17` daylight scoop trusses, five clear-span `21WF68` auditorium girders, conical skylight trimmer framing, and `5"Ø` entry canopy pipe columns (`352,825` total model faces, strict `unpaired = 0` clearance).
- **5-Mode Structural `[S]` WebGL2 Explorer & 8-Sheet Detail Inspector (`docsrc/_extra/library-3d.{html,js}`)**:
  - Upgraded structural toggle (`Off | Hybrid | Concrete + Steel | Concrete Only | Steel Only`), dual color-coded stencil section poché, 4 orthographic exterior elevation presets (`elev_east/west/north/south`), and synced 8-sheet cropped structural detail viewer (`scripts/extract_section_details.py`).
- **Interactive Drawings-vs.-Model Overlay Lab (`scripts/build_drawing_overlays.py`, `docsrc/gallery/drawing-compare.rst`)**:
  - Generated 15 registered vector-over-scan sheets partitioning Arch Shell, Reinforced Concrete, and ASTM A36 Steel, with cropped viewports on multi-drawing sheets (`11-a11`, `12-a12`, `13-a13`), vectorized NumPy Z-buffered HLR on exterior elevations, `1×–6×` pan/zoom, and Concrete-only defaults on S-series plans.
- **6 Blender 5.2 Cycles Cross-Sections & Mid-Level / Mezzanine Swipe Showcase (`scripts/render_blender_sections.py`)**:
  - Rendered 6 `1920×1080` (`80 spp`, OptiX) sealed-envelope and isolated Concrete/Steel plates (`sec_01_aa_arch`, `sec_02_aa_structure`, `sec_03_bb_arch`, `sec_04_well_mezz_arch`, `sec_05_l2_mezz_concrete`, `sec_06_l2_mezz_full_cut`) with pixel-locked Swipe sliders on `gallery/drawing-compare.html`.
- **Interactive 12-Shot Photo-Match Calibrator Studio (`docsrc/_extra/photo-match-calibrator.html`, `docsrc/_extra/photo_match_shots.json`)**:
  - Unified all archival (`01–08`) and November 2026 field-survey (`CD-13..AU-01`) poses into one canonical JSON manifest, added camera/target plan view and refreshed all 12 Cycles photo matches (repositioning Shot `05` clear of the left bookcase and tuning overcast daylight scoop WB).
- **Public Launch Documentation & Video Hub (`docsrc/index.rst`, `README.md`, `docsrc/log/26.346-123000/`)**:
  - Added prominent 5-film YouTube series & playlist (`PLayuoVMxHBKg`) navigation directly on the website homepage, GitHub `README.md`, and release log `26.346-123000`.

---

## [2.0.0] - 2026-12-11

### Added
- **Phase 2 Broad-Site 1 m LiDAR Terrain & 29-Building Abbey Campus (`broad_site/`)**:
  - Anchored the library onto exact Oregon Statewide Imagery Program (OSIP) and 1 m DOGAMI LiDAR terrain (`broad_site/geodesy.py`, `broad_site/terrain_valley.py`, `broad_site/campus_buildings.py`, `broad_site/broad_trees.py`), framed by a continuous Willamette Valley horizon apron, 29 calibrated Abbey hilltop buildings (including the Bell Tower and Abbey Church), and 1,039 instanced botanical trees.
  - Exported the interactive Broad-Site WebGL2 viewer (`docsrc/_extra/broad-site-3d.html`, `docsrc/_extra/overlays/broad_site/`).
- **Anti-Flicker Exterior PBR Shader Suite & Procedural 8× Books (`scripts/materials_pbr.py`, `scripts/render_blender_cycles.py`)**:
  - Added multi-scale procedural roughness/bump/tint noise for buff brick, architectural concrete, standing-seam copper roofs, and interior millwork alongside v2 `8`-books/cluster procedural bookshelf geometry for close-up Cycles sweeps.
- **Parallel Colab L4 & Runpod GPU Render Pipeline (`scripts/colab_dispatch.py`, `scripts/colab_render_broad_site_part{1,2}.ipynb`)**:
  - Automated multi-GPU Colab shard orchestration and zero-popup `rclone` Drive syncing across L4, RTX PRO 6000 Blackwell, and RTX 4090/A100 compute tiers.
- **Complete 5-Video Public YouTube Collection (`PLayuoVMxHBKg`) & English `.srt` Transcripts**:
  - **#1** **[Mount Angel Abbey Library: Unfolding Light & Craft (Phase 2 Broad-Site) | Alvar Aalto (1970)](https://youtu.be/suuugY6VWkE)** (`4m 24s`, `264.000 s`, `7,920` QHD frames, seamless `00 -> 01` South Plaza approach, 3 Dawn Abbey Bell tolls + Argon III-C narration, Option A North Fan Facade thumbnail, `.srt` transcript). Legacy v1.0 flagship (`t4DJ1-YpSw4`) archived & unlisted (`ARCHIVE_V1_LEGACY.md`).
  - **#2** **[Building Architecture From Code | Making Of](https://youtu.be/C6iBJJkGxqQ)** (`5m 06s`, `.srt` transcript, `videos/making_of/`).
  - **#3 & #4** **[Summer Solstice](https://youtu.be/dLhKemSDCCw)** & **[Winter Solstice](https://youtu.be/bVKVGaQIJls)** 24-hour physical daylight studies with custom unstamped Summer Solstice noon playlist cover.
  - **#5** **[12 Commits to Reality | Evolving Through Git](https://youtu.be/M5CRpGcLwO0)** (`1m 25s`, `videos/evolution/`, plus interactive scrubber `docsrc/_extra/evolution.html` & `docsrc/gallery/evolution.rst`).
- **Master Post-Release Engineering Roadmap (`ROADMAP.md`)**:
  - Documented next-phase projects covering Structural Steel Modeling (*Bones of Light*), Interior Lighting & Expanded Bookstack Audit, East Entrance Control Desk Audit, and the Interactive Photo-Match Calibrator App.

### Fixed
- **Cycles Alpha-Cutout Ray-Bounce & Lighting Continuity (`scripts/blender_unfolding_fx.py`, `scripts/blender_section_fx.py`, `videos/unfolding_blender/scene02_unfolding_genesis/`)**:
  - Raised `transparent_max_bounces = 256` across both section and unfolding passes to eliminate stacked foliage/glass alpha blackouts across all QHD frames, tightened `scene03_section_longitudinal` camera push-in to the skylight cove & control desk, and unified the continuous `00 -> 01` Plaza camera seam.
- **Scene 00 Audio Mix (`videos/unfolding_blender/scene00_dawn_arrival/build_broad_site_audio.py`)**:
  - Mixed Dawn Argon III-C narration (`6.50 s`–`16.71 s`) cleanly over the 3-bell Lauds choral stem into the seamless `264.000 s` master audio track.

---

## [1.0.0] - 2026-12-08

### Added
- **Flagship 4m 16s QHD Blender 5.2 Cycles Film & Public YouTube Release** (`videos/unfolding_blender/`, `videos/playlists.json`):
  - Completed and published **[Mount Angel Abbey Library: Unfolding Light & Craft | Alvar Aalto (1970)](https://youtu.be/t4DJ1-YpSw4)** (`2560×1440` QHD, strict `30/1` CFR, `7,680` exact frames / `256.000 s`, `48 kHz` stereo AAC) alongside companion 24-hour physical light studies for **[Summer Solstice (Jun 21)](https://youtu.be/dLhKemSDCCw)** and **[Winter Solstice (Dec 21)](https://youtu.be/bVKVGaQIJls)** in the public YouTube playlist [`PLayuoVMxHBKg`](https://www.youtube.com/playlist?list=PLayuoVMxHBKg).
  - Choreographed all 8 architectural movements (`scene00_dawn_arrival` through `scene06_dusk_epilogue` plus 7 × 6s Act 5 Craft B-Roll vignettes `broll01..broll07`), complete with interactive `director.html`, exact-CFR single-pass release assembler (`assemble_film.py --tier master`), and YouTube metadata/chapters (`youtube.json`).
- **64-Bar Benedictine Hours & Abbey Bells Choral/Chamber Score** (`videos/unfolding_blender/build_audio.py`, `abbey_bells.cfg`, `*/script.scr`):
  - Composed a continuous `256.0 s` (`60 BPM`, `1 bar = 4.00 s`) D-modal choral, chamber, and cast-bronze cathedral-bell score pairing ear-verified acoustic soundfonts (`Sonatina_Symphonic_Orchestra.sf2`, `GeneralUser GS v1.471.sf2`, `KBH_Real_and_Swell_Choir.sf2`, `FluidR3_GM.sf2`) with sparse Argon III-C narration across all 8 movements (Lauds through Compline).
- **184-Light Interior Engine, 9 PM Compline Lights-Out, Cascade Panorama & Procedural Starfield** (`scripts/render_blender_cycles.py`, `scripts/render_blender_video.py`, `scripts/build_cascade_panorama.py`, `assets/cascade_horizon_band.png`):
  - Upgraded to `184` toggleable interior lights across 3 per-group dimmable collections (`ceiling`, `carrel`, `fixtures`) supporting smooth 3-wave 9:00 PM Compline lights-out dimming, surveyed `6144×768` 360° Cascade Range & Mt. Hood horizon band (`Mt. Hood`, `Mt. Jefferson`, `Mt. Adams`, `Mt. St. Helens`, `Three Sisters`), velvet midnight-indigo twilight glow, and a two-layer 3D Voronoi spectral starfield calibrated for OIDN-clean 2–3 px QHD stars.
  - Added architectural section & structural unfolding FX engines (`scripts/blender_section_fx.py`, `scripts/blender_unfolding_fx.py`) plus hybrid remote GPU production tooling (`scripts/remote_render.sh` for Runpod RTX 6000 Ada + `scripts/colab_render_mountangel.ipynb` for parallel Google Colab L4 rendering).
- **Alvar Aalto Cast-Bronze S-Curve Door Handles & Grid 4 Bilateral Symmetry** (`ingetrazo_3d/components/primitives.py`, `envelope_and_south_wing.py`, `south_wing_interiors.py`):
  - Modeled sculptural cast-bronze S-curve pull handles with domed bronze fasteners mounted directly onto all 3 hinged entrance & vestibule doors (swinging cleanly on hinges in `scene01_entrance` and `broll01_door_handle`), and aligned Grid 4 into symmetric 5-bay bilateral glazing framing the control desk.

---

## [0.11.0] - 2026-12-05

### Added
- **Hybrid `C + B + D` Isotropic Architectural Tree Pipeline** (`ingetrazo_3d/components/tree_prototypes.py`, `campus_trees.py`, `scripts/generate_foliage_atlas.py`, `docs/overlays/scene/textures/foliage_atlas.webp`, `docs/overlays/scene/campus_trees_meta.json`, `docs/library-3d.js`):
  - Replaced baked flat-faceted polyhedral trees (`3.32 MB` `9_Campus_Trees.json`) with **hardware-instanced isotropic canonical prototypes** across all 52 surveyed Mount Angel Abbey specimens (`Giant Sequoia`, `Cedar of Lebanon`, `Copper Beech`, `Oregon White Oak`), shrinking `9_Campus_Trees.json` to **`5.9 KB`** (`104` paired instances) and total WebGL2 payload to **`19.77 MB`**.
  - **WebGL2 `Solid` Mode (Approach C — `tree_c_*`)**: 4 hardware-instanced 3D branch skeletons + cupped 4-triangle arched botanical sprig cards sampling one shared `1024×1024` procedural RGBA atlas (`foliage_atlas.webp`, `173.2 KB`), with `uFoliageAtlas` (`TEXTURE1`), `uUseAlphaTest`, per-instance natural tonal variation, backlit leaf translucency, and **perforated dappled solar shadows** in the `4096×4096` shadow map.
  - **WebGL2 `Ghost` Mode (`T` hotkey) & Native `.igz`/`.obj` (Approach B — `tree_b_*`)**: 4 hardware-instanced museum frosted-celadon Aalto-curve contour-wafer maquettes on continuous turned-walnut armatures (`53,668` closed 2-manifold `.igz` faces, strict `unpaired = 0`, wired cleanly into `library-3d.js` Pass 4B + subtle contour edges).
  - **Blender 5.2 Cycles Hero Swaps (Approach D)**: exported `docs/overlays/scene/campus_trees_meta.json` (`12 KB`) so Cycles automatically swaps the 52 trees for 8 linked-datablock botanical hero variants (`2`/species, 3-level 3D skeletons + `240–310` sprigs/tree) with zero browser transfer overhead.
- **Toggleable Interior Daytime Artificial Lighting (`💡 Lights [L]`)** (`docs/library-3d.html`, `docs/library-3d.js`, `roof_and_skylights.py`, `level3_reading_room.py`):
  - Added concentric circular recessed ceiling downlights matching Reflected Ceiling Plan `10-a10`, continuous warm under-sill perimeter carrel cove strips along all 4 North bays, and integrated top linear light bars on shaded outer-flank Level 3 stacks (Bays A–B, D–E & East Diagonal).
  - Wired the **`💡 Lights: On/Off [L]`** toolbar button, `L` hotkey, `?lights=1|0` URL parameter, and `uLightsOn` shader uniform into `library-3d.js`.
- **Blender 5.2 Cycles Path-Tracing & PCHIP Video Choreography Pipeline** (`scripts/render_blender_cycles.py`, `scripts/render_blender_video.py`):
  - Promoted the standalone Cycles architectural renderer (fast NumPy WebGL2 JSON importer, `61` procedural PBR materials, `MULTIPLE_SCATTERING` Nishita sky matched 1:1 to `library-3d.js` 45.068° N ephemeris, `150` toggleable daytime interior `AREA` lights in 3 Outliner collections, and `--trees hero|cards|maquette|off`) plus the Fritsch-Carlson PCHIP video choreography & ffmpeg MP4 driver (`--clips A,B,C --encode`). Added `*.blend` and `renders_blender/` to `.gitignore`.

### Fixed
- **Vestibule 316 Relocated Inside Lobby 317** (`envelope_and_south_wing.py`, `south_wing_interiors.py`, `level3_reading_room.py`): removed the projecting exterior vestibule box beneath the South canopy; outer 3 single entrance doors now sit flush on Grid 2 (`Y = -51'-8"`), interior glass Vestibule 316 projects inward `7'-6"` inside Lobby 317 with 2 ceiling downlights, flanking South Lobby walls opened into full-height bronze picture windows over birch-capped sills, and Lobby tiered ring luminaires aligned cleanly clear of skylights and vestibule.
- **Flush & Seamless Circular Skylight Wells** (`roof_and_skylights.py`): removed downward-protruding plaster collars (`z_s_ceil - 0.14`); all 12 South Wing skylights and 2 drum skylights now rise seamlessly (`smooth: True`) upward from the flush ceiling plane.
- **Floating Pipe-Mounted Curved Desks & Wrap-Around Pipe Railings** (`primitives.py`, `level3_reading_room.py`, `lower_levels.py`): lowered Level 3 & Mezzanine parapets to `2'-0 1/2"` (`+0.63 m`) + birch cap so the curved reading desks and curved birch guard/lamp rail float cleanly on upgraded white tubular pipe brackets (`add_counter_wall_bracket`, outer riser capped flush beneath the desk); added 180° hairpin bronze stair handrail U-loops (`add_stepped_stair_ft`), radial return elbows on `add_tubular_arc_railing_ft`, and Aalto's sculptural ~210° semicircular bronze collar wrapping round column `Well_1_WNW` plus East switchback return.
- **Rebuilt Watertight 3D Scene** (`ingetrazo_3d/mount_angel_library.{igz,obj,mtl}`, `docs/overlays/library_3d_scene.json`): `315,225` total faces across 10 layers (**strict `unpaired = 0`** across all architectural layers and `9_Campus_Trees`), `22,071` WebGL2 hardware instances (`19.77 MB` bundle).

---

## [0.10.1] - 2026-12-05

### Fixed
- **North Facade Top vs. Bottom Louvers & Anodized Fascia** (`ingetrazo_3d/components/envelope_and_south_wing.py`, reconciled against Sheets `11-a11`, `12-a12`, `17-a17`, `21-a21` & photos `EX-14/15`, `ST-06/10–12`):
  - **Level 3 Clerestory (Top Row)**: Replaced the unaligned `2.35 ft` louver comb and upper buff-brick spandrel with Aalto's **dark anodized-aluminum fascia band** (`ANODIZED ALUM FASCIA, TYP.`) beneath the copper parapet coping, screened by **wide-spaced projecting vertical wood fins** aligned 1:1 on every window mullion and both jambs (`12` bays / `13` fins on Bays A–B, B–C, C–D per Window `A`; `13` bays / `14` fins on Bay D–E per Window `B`), hanging `7"` below the brick sill and rising to the copper coping, plus 3-lite operable horizontal vent muntins in the 2nd bay from each end.
  - **Level 2 Carrels (Bottom Row)**: Replaced the sparse protruding fins with Aalto's **dense fixed vertical wood louver screen (`8" o.c.`, ~66–72 slim `1 3/8" × 5"` slats/bay)** recessed **flush inside the buff-brick opening** within a dark steel L-angle perimeter frame (zero exterior projection past the brick plane).
- **Reference Area Wavy Wall Smoothing & Wall Clock Mount** (`ingetrazo_3d/components/front_offices_and_ref.py`): Tagged the double-inflected wavy plaster wall and bent birch baseboard with `smooth: True` (`n_sub=6`) and moved the wall clock cleanly proud onto the straight ramp zone (`X = -46.47, Y = -13.00`).
- **Rebuilt Watertight 3D Scene** (`ingetrazo_3d/mount_angel_library.{igz,obj}`, `docs/overlays/library_3d_scene.json`): `267,734` faces (`0` unpaired edges across all architectural layers, `20.58 MB` WebGL2 bundle).

---

## [0.10.0] - 2026-12-04

### Added
- **Field Survey & Interior Rebuild Site Monograph** (`docs/field-survey.html`, `docs/field-survey/`, `scripts/capture_field_survey_assets.py`, `docs/library-3d.js`):
  - Published a dedicated 6-chapter monograph matching `making-of.html` showcasing the 109-photo survey archive, **4 full-window screenshots of the interactive `photo_map.html` app** (`photo_map_level3.png`, `photo_map_level2_mezz.png`, `photo_map_exterior.png`, `photo_map_drawing_lightbox.png`), **8 new WebGL2 3D feature renders** (`render_01_canopy_vestibule.png` through `render_08_front_offices_cutaway.png`), a 4-floor modular bookcase comparison table, click-to-zoom lightbox with live 3D deep links, and an embedded WebGL2 sandbox viewport.
  - Added 8 curated interior/cutaway camera presets (`13`–`20`: `canopy_vestibule`, `lobby_coat_screen`, `auditorium_interior`, `entry_control_counter`, `modular_bookcases_l3`, `level2_stacks_cutaway`, `reference_wavy_wall`, `front_offices_cutaway`) to `docs/library-3d.js`, URL query-param deep links (`?plan=&station=&sheet=&allcones=1`) to `scripts/build_visit_photo_map.py`, and wired `Field Survey` across the shared `suite-nav`, `docs/index.html` (3×3 9-section directory), `docs/making-of.html` continuation banner, and `README.md`.
- **November 20, 2026 Site-Visit Photography Archive & Camera-Station Plan Maps** (`references/photos/2026-11-20_visit/`, `scripts/build_visit_photo_map.py`):
  - Cataloged **109 full-resolution JPEGs** (`108` unique, `356.44 MB`) across 8 architectural zone folders (`exterior`, `lobby-vestibule`, `auditorium`, `control-desk-entrance`, `reference-area`, `rare-books`, `mezzanine`, `stacks-lower-rooms`), with EXIF metadata (`INDEX.md`, `PHOTO_GUIDE.md`), `.gitignore` exclusion of raw JPEGs/`.thumbs/`, and off-GitHub Google Drive backup via `studio archive sync` to `gdrive:PHOTON-MEDIA/phiarchitect/mountangel/references/photos/2026-11-20_visit`.
  - Built deterministic generator `scripts/build_visit_photo_map.py` producing canonical `WP #3` station metadata (`photo_stations.json`), three registered SVG floor-plan key maps (`plans/plan_level3.svg`, `plans/plan_level2_mezz.svg`, `plans/plan_exterior.svg`), and interactive drag-pin/drag-aim/verify workbench `photo_map.html` with clickable **Related Archival Drawing Sheets** lightbox cross-links.
- **Three Reconciled Archival Drawing & Site-Photo Dossiers** (`references/drawings_dossier/`):
  - `01_lobby_auditorium_entry.md` (`05-a5`, `10-a10`, `11-a11`, `12-a12`, `16-a16`, `24-a24`, `27-a26`, `28-a27` + `LV`/`AU`/`CD`/`EX` photos).
  - `02_modular_bookcases_L1_L2_Mezz_L3.md` (`29-f1`, `30-f2`, `31-f3`, `13-a13` + `ST`/`MZ`/`RB` photos).
  - `03_reference_wavy_wall_front_offices.md` (`05-a5`, `10-a10`, `15-a15`, `16-a16`, `20-a20`, `24-a24` + `RF`/`CD` photos).
- **Reference Area Wavy Wall & Front Office Separation Module** (`ingetrazo_3d/components/front_offices_and_ref.py`):
  - Built Aalto's true double-inflected wavy white plaster wall (`PLASTER PTN. TO MICROFILM`) with continuous bent-birch baseboard and wall clock running from Grid 4 (`-46.8, -21.5`) along the accessibility ramp to round column `South_W1` (`-56.17, +6.98`), stepping cleanly from the `+10'-5 1/2"` South ceiling up to the `+11'-4"` Fan ceiling.
  - Added Grid 4 Reference Area tackboard wall, recessed glazed Staff Door `#323` and carpeted accessibility ramp (`+1'-4"` → `0'-0"`), corrected east–west open vertical-birch patron barrier fence + security gate loops, Reference furniture (4-station Artek computer tables, under-louver worktable, Librarian desk), and 6 drum ceiling lights.
  - Constructed complete **West/SW Front Office separations** (`#300–#314`): Lobby-to-Corridor `#306` bronze & plate-glass door screen, `Ray A` North wall of Microfilm `#311` with both birch doors and slatted wood Fire Hose Cabinet screen (`24-a24` Det. 16), enclosed Stair `#4` & Elevator core, ramped Corridor `#305`, Secretary `#307` glazed reception wall, Librarian `#308` clerestory transom, Staff `#310`/Rest `#309`/Janitor `#312`, Cataloging `#304` transom wall, Reproduction `#303`, and Dark/Print/Microfilm Labs `#300–#302`.
  - Upgraded **East Front Office (`CIRC. LIBRARIAN #322` & `STORAGE #323`)** with `24-a24` Det. 20 & 39 curved painted wainscot + clear glass + open standoff vertical wood-slat screen across the throat and Bays 0–2, high clear-glass clerestory transom to Periodicals Lounge `#324`, and enclosed Storage `#323`.

### Changed
- **Dual-System Parametric Modular Bookcases Across All Four Floors** (`ingetrazo_3d/components/aalto_bookcases.py`, `level3_reading_room.py`, `lower_levels.py`, `primitives.py`):
  - Added `construction="steel_modular"` (`3'-0"` module, matte-black steel plinth, slim dark central slotted steel T-uprights open front-to-back, 7 cantilevered olive-grey steel shelf tiers, dark steel top canopy, 13-batten OPEN vertical birch end-screens rising `+0.14 m` above canopy with white call-number strip, and optional overhead linear fluorescent light bars).
  - Rebuilt **Level 3** (`30-f2`: 20 radial steel ranges preserving the Ray D Mt. Hood vista + East Diagonal single-sided steel wall runs, 13-batten open birch ends on both ends, no top light bars), **Mezzanine** (`13-a13`: solid birch curved bookwall + L-returns with concealed warm cove light + standoff raised birch parapet lamp rail), **Level 2** (`29-f1`: 3 concentric tiers — 9 inner stubs + 12 middle + 22 outer = 43 ranges, 13-batten open birch ends + top light bars), and **Level 1** (`31-f3`: 2 concentric rings — 13 inner + 24 outer = 37 ranges, clean steel ends + top light bars).
- **South Entry Canopy, Vestibule 316, Lobby 317, Entry 318, Control Counter 319 & Auditorium 327** (`envelope_and_south_wing.py`, `south_wing_interiors.py`, `level3_reading_room.py`, `roof_and_skylights.py`):
  - Recessed white egg-crate coffered Entry Canopy soffit, 9 cruciform steel/timber-stave columns stopping `~10"` above concrete plinths (`28-a27` Det. 3), and 3-single-door + narrow sidelight Vestibule 316 screens.
  - Lobby 317 dark-brown quarry-tile floor finish, Grid 4 glazed Lobby-to-Entry partition + birch display vitrine, 3×3 tiered concentric-ring ceiling luminaires, and freestanding `~6'-6"` S-curved vertical birch coat-rack screen.
  - Extended Entry Area 318 carpeted upper landing north to `Y = -12.8 ft` with 3 carpeted entry steps and wall handrails; rebuilt Control Counter 319 as Aalto's compass-arc polycentric smooth-birch keyhole (`27-a26`) stepping `+8"` up across the steps with matte-black linoleum top, raised `1 5/8"` bronze handrail, `BOOK RETURN` chute, and NE Dutch Door; rebuilt West Entry wall with 7 angled birch louver fins (`24-a24` Det. 41) and rounded bullnose pier; added vertical hemlock oculus collars and outer uplight cove on Control Desk drum ceiling.
  - Rebuilt Auditorium 327 with fluted concrete West/South walls, continuous curved vertical-batten birch North / AV Booth 328 wall (no open glass slot), flared cantilevered horizontal-slat SE stage shell + grand piano, Artek woven-webbing seating, East rear EXIT door, East/South/SW wrapping louvered clerestory ribbons, and free-form floating open slatted-wood acoustic ceiling canopy (`10-a10`) inside white plaster soffit with 9 flat-ring stem pendants.
- **Rebuilt Watertight 3D Scene** (`ingetrazo_3d/mount_angel_library.{igz,obj,mtl}`, `docs/overlays/library_3d_scene.json`): **265,550 total faces** across 10 layers (**strict `unpaired = 0`** across all 265,312 architectural faces), **21,943 WebGL2 hardware instances** (`19.94 MB` componentized bundle).

### Fixed
- **Archival F-Series Sheet Labels** in `references/drawings_index.md` (`29-f1` → Level 2 Stack Layout, `30-f2` → Level 3 Stack Layout, `31-f3` → Level 1 Stack Layout).

---

## [0.9.0] - 2026-11-24

### Added
- **Reusable Furniture, Lighting & Stack Component Library (`docs/overlays/scene/components/*.json`)**: extracted 7 canonical pure-JSON prototypes (`artek_stool_60`, `artek_chair_69`, `aalto_parapet_lamp`, `aalto_linear_parapet_lamp`, `counter_wall_bracket`, `unit_box`, `unit_box_slate_top`, `308 KB` total) via `mark_web_instance()` and `build_component_prototypes()` in `ingetrazo_3d/components/primitives.py` and `aalto_bookcases.py`, driving **13,822 hardware-instanced placements** while keeping native `.igz`/`.obj` CAD geometry 100% intact.
- **Native WebGL2 Hardware Instancing (`gl.drawArraysInstanced`)** across all 4 rendering passes (`VS_SHADOW` 4096px solar shadows, `VS_SOLID` lit shading, `VS_STENCIL` section poché caps, and `VS_EDGE` architectural ink lines).
- **Standalone Viewer Assets**: extracted inline CSS and WebGL2 engine out of `docs/library-3d.html` (now `170` lines of clean HTML) into **`docs/library-3d.css`** and **`docs/library-3d.js`**.

### Changed
- **Pure-JSON Componentized Scene Architecture (`51.59 MB` → `15.01 MB`, 71% smaller)**: replaced the monolithic `docs/overlays/library_3d_scene.json` with a `3.4 KB` index manifest (`format: "mount-angel-scene-v2"`) referencing the 7 furniture component JSONs and 10 modular per-layer JSON files under `docs/overlays/scene/layers/` (largest file `3.53 MB`; `2_Level_1_Base` reduced 40× from `12.8 MB` → `323 KB`), eliminating GitHub's 50 MB large-file warning and enabling two-wave progressive parallel loading.
- **Headless Capture & Docs Sync**: updated `scripts/capture_studio_renders.py` and `scripts/capture_furniture_renders.py` (`expected_scene_urls()`) to verify all manifest/component/layer URLs load before accepting screenshots, and synced `README.md`, `videos/STUDIO.md`, and `videos/library_choreography.js`.

## [0.8.0] - 2026-11-23

### Added
- **Tier 1 Cast-in-Place Concrete Structure Isolation** (`ingetrazo_3d/components/`, `docs/library-3d.html`): tagged primary cast-in-place concrete structure (`concrete_struct`) across all building layers and added the **`▦ Structure [S]`** toolbar button (`S` hotkey, `?structure=1`) with a procedural board-formed concrete shader, isolated concrete edge buffers, and structural stencil poché cuts.
- **Monumental Campus Trees (`9_Campus_Trees`, `ingetrazo_3d/components/campus_trees.py`)**: 52 surveyed hilltop specimens calibrated directly to zoom-19 Google ortho-aerial imagery, Sheet `02-A2` (*"Preserve Existing Trees"*), and `docs/photos/campus_quad_aerial.jpg` — featuring cantilevered flat-topped **Cedars of Lebanon** (*Cedrus libani*), continuous single-envelope fluted **100-ft Giant Sequoias** (*Sequoiadendron giganteum*), and 80-facet geodesic **Copper Beeches & Quad Oaks** (`19,162` tris, `0` boundary/non-manifold/winding errors, `0` building collisions).
- **3-State `🌲 Trees` Viewer Control (`T` hotkey, `?trees=solid|ghost|off`)** in `docs/library-3d.html`: switches smoothly between **Solid** (real-time 4096px shadows), **Ghost** (front-face-culled matte frosted architectural veil via `uAlphaScale`), and **Off** (automatic on section cuts, Cutaway, Structure, and bare-hill modes).
- **Pre-Construction Bare Hill & "Unfolding" Film Workspace** (`8_PreConstruction_Hill`, `videos/unfolding/`, `videos/library_choreography.js`, `videos/STUDIO.md`): added toggleable bare-hill excavation patch (`?barehill=1`), procedural draped Aalto radial regulating sweep (`?reg=1`), progressive vertical build-clip & cladding wipe shaders, and complete 8-segment production scripts for the *Unfolding* architectural film.

### Changed
- **Surveyed Abbey Hilltop Campus & Formal Quad Walkways** (`ingetrazo_3d/components/site_terrain.py`, `videos/check_clearance.py`): GPS-calibrated hilltop terrain (`X = [-560, +580] ft`, `Y = [-480, +240] ft`, Reference North `26.81°` CW from True North), seamless mitered ribbons (`_add_mitered_ribbon_ft`) for North/South Abbey Drive and all formal Quad walkways (Central Promenade at `Y = -198 ft`, semicircular Church Forecourt, square crossing node, curved crescent walk), and all 8 surveyed campus buildings (**Damian Center**, **Anselm Hall**, **Post-Knox**, **Aquinas Hall**, **Abbey Church / 118-ft Campanile / 318-ft Monastery**, **Annunciation Hall**, **Saint Benedict Guesthouse & Retreat Center**, and **Abbey Press**; `0` boundary/winding errors).
- **Rebuilt 10-layer 3D scene bundle** (`docs/overlays/library_3d_scene.json`, `181,196` faces), widened hilltop shadow frustum (`shadowRadius` up to `188 m`) and zoom-out range (`340 m`), updated `campus_aerial` and `south_entry` presets in `docs/library-3d.html`, and regenerated QHD studio renders `studio_01_hillside_hero.png`, `studio_02_south_entry_canopy.png`, and `studio_18_campus_aerial.png`.

## [0.7.0] - 2026-11-19

### Added
- **3 outer-fan rooftop exhaust fan hoods** (`FAN_ROOF_EXHAUST_FANS`) alongside Rays B, C, and D: cross-checked across Roof Plan `07-a7`, Roof Framing `36-s5` (`EXH. FAN` framed openings), Reflected Ceiling Plan `10-a10`, and `roof_tiers_aerial.jpg`, overlaid in cyan on `proof_sheet_07.png`, and modeled in `roof_and_skylights.py`.
- **2 newly verified West staff/elevator corridor conical skylights** (`(-76.5, +2.0)` and `(-76.5, -12.0)`), bringing the South Wing roof to all **14 conical dome skylights** shown on `07-a7` and `10-a10`.
- **Deep Calibration stories & before/after plates** (`docs/code/calib_*.jpg`) added to `docs/making-of.html` (Chapter II) and `docs/code.html` (Catches 05–07), documenting the polycentric Working Point rebuild, the missing third Mezzanine shelf audit, and the roof skylight/exhaust-fan forensics.
- Recorded close-up cameras for shots `02`, `04`, `05`, and `06` in `scripts/capture_furniture_renders.py` alongside `03`.

### Changed
- **True archival polycentric radial geometry & plan scale** (`src/phiarchitect/mountangel/vectors.py`): re-anchored to archival `WP #3 = (0, 0)`, `WP #2 = (+2'-10", -5'-3")`, and `WP #3A` (`3'-9"` along Ray D), analytically deriving Rays A–E (`168.3°`, `137.0°`, `99.4°`, `64.5°`, `40.3°`), `Well_1/2/3` (`0.0000"` ray error), symmetric `Pair_B/C/D`, and `H-Col B/C/D`, removing the ~2% global plan scale shrinkage across all 7 calibrated blueprint overlays (`sheet_03..35.svg` & `proof_sheet_03..35.png`).
- **Exact archival vertical floor, stair & roof datums**: corrected Level 1 (`-28'-6"`), Level 2 (`-14'-0"`), Mezzanine (`-5'-4"` with `1'-0"` concrete slab and `4"` Level 3 drop lip), Level 3 (`0'-0"`), Lobby (`+1'-4"`, 3 risers), South Roof (`+13'-8"`), Main Fan Roof (`+15'-3"..+16'-2"`), Auditorium Roof (`+17'-10"`), North Parapet (`+17'-11 3/8"`), and North Daylight Scoop (`+21'-4"`), plus exact `10R + 16R` U-turn well stairs and `22R` SE flank stair (`22-a22`).
- **Rebuilt watertight 3D model** (`166,645` faces / `254,008` WebGL2 triangles, `0` unpaired edges), updated `docs/library-3d.html` (`WP3_M = [0, 0]`, `99.4°` radial cut, `Section B-B` shifted to `Y = -26'-5"` through all 6 skylight throats), regenerated `docs/visitor-guide.html`, and re-captured all 20 QHD studio renders, all 7 recalibrated Photo vs. Model comparisons, and all 5 updated Furniture close-ups.

### Fixed
- **Off-by-one bookcase shelf-spacing bug** in `ingetrazo_3d/components/aalto_bookcases.py` (`dz_tier = z_span / n_tiers`): Mezzanine curved and straight end bookcases now show all **3 full open shelves** seen in archival photographs, stairwell counters show **3 shelves**, and full-height radial stacks show **6 shelves**.
- **Radial stack clearances around `Pair_B/C/D`** recomputed for `WP #3A`'s offset (`+2.37..+3.96 ft` clearance on all 6 paired columns).
- **Conical skylight coordinates & West Cataloging throat flare**: shifted all conical skylights ~3–4 ft South to lock onto `07-a7` and `10-a10`, widened Control Desk slatted ceiling drum inner opening to `R = 5.0'`, and clamped the West Cataloging skylight throat flare cleanly inside the `Y = -29'-0"` buff-brick exterior wall.

## [0.6.2] - 2026-11-19

### Added
- `scripts/capture_furniture_renders.py`: re-renders furniture-page close-ups from recorded cameras. It starts with the Stool 60 shot; the other close-ups don't have cameras yet.

### Fixed
- Furniture page Stool 60 close-up (`docs/furniture/render_03_stool60.jpg`) re-rendered so it shows the three-legged stools along the Level 3 workbench.

## [0.6.1] - 2026-11-19

### Fixed
- Level 3 reading stools are now three-legged Artek **Stool 60**s (L-legs at 120°), as seen in the photos. The model previously built the four-legged E60. The furniture and making-of pages are corrected to match, and all static renders have been regenerated (model is now 133,921 faces).

## [0.6.0] - 2026-11-19

### Added
- **Scoop skylight header beams**: three plaster beams run through the main skylight along radial guide rays B, C and D from WP3, spanning radius 25.8–40.0 ft from WP3A at z 3.85–4.55 m (Sheet 48-s17, Main Skylight Frame Details / Detail B). Beam size is estimated from the photos.
- `scripts/capture_studio_renders.py`: standalone studio-render capture. It shoots one camera at a time, checks that the scene JSON finished loading, and retries with a longer wait if it didn't.

### Changed
- Scoop columns Well_1, Well_2 and Well_3 snapped onto rays B, C and D, and cut to stop at the underside of the beams (z 3.85 m).
- All 20 studio renders and 7 Photo vs. Model renders regenerated with the beams, all at 2560×1440.

### Fixed
- Studio renders that had captured a "Scene Load Error: Failed to fetch" frame (sky and ground only) have been re-shot.

## [0.5.0] - 2026-11-19

### Added
- **Panoramic sky & mountain horizon** in `docs/library-3d.html`: camera-aware 3D sky shader with Mt. Hood, Jefferson, Adams and St. Helens placed at their true bearings (rotated to the Abbey's 28.5° reference-north grid), the western Cascade crest, and the Silverton Hills / Coast Range foothills, all lit by the sun-path model.
- **Tilt-shift lens** (`shiftx` / `shifty` URL parameters) and fixed-size rendering for exact-aspect captures. The far clip plane now scales with camera distance, and fog thins for telephoto views.
- `window.__mountAngelStudio` bridge for scripted film rendering.
- **Fly-through film workspace** (`videos/`): `STUDIO.md` production guide, camera choreography, score composer, clearance checker and film assembler, with 7 segment folders. Rendered media is git-ignored.
- `scripts/capture_photo_matches.py`: renders every Photo vs. Model shot at the photo's exact aspect ratio, with optional 50/50 overlays.
- Mezzanine-level reference photo (`docs/photos/MA-121713-578-web-1400x700.jpg`).

### Changed
- **Photo vs. Model** (`docs/photo-compare.html`): shots 01–03 recalibrated. Shot 06 now uses a new photo taken from the mezzanine looking up at the control peninsula rail (the old one repeated Shot 05's spot). Shot 07 camera moved to head height at the foot of the west stair. Shot 08 camera moved to the east side of the scoop, looking up and west. Shots 06–08 are first-pass alignments.

### Removed
- Shot 04 from Photo vs. Model: its photo was the same image as Shot 03.

## [0.4.6] - 2026-11-18

### Added
- **Building with Code** (`docs/code.html`): parametric Python modeling strategy, three-tier module organization (`vectors.py` → `primitives.py` → 8 domain builders), live IngeTrazo + manifold-verification feedback loop, 5-stage Git camera stepper, a 7-pass H-column calibration case study (`B`, `C`, `D`), and four before/after viewport bug catches.
- **Furniture & Lamps in Code** (`docs/furniture.html`): piece-by-piece study pairing archival photograph observations, macro 3D studio renders, and Python builder code for the parapet-mounted mushroom reading lamp (`add_aalto_parapet_lamp`), cantilevered linoleum workbench & two-lug steel wall T-brackets, Artek Stool E60 & Chair 69, radial birch bookcases with 5-batten directory screens, counter-height stairwell bookcases, and the curved slatted Control Desk.
- `hud=0` URL parameter on `docs/library-3d.html` alongside `studio=1` for clean caption-free macro renders.
- **Code** and **Furniture** navigation links across all suite pages, cards on `index.html`, and README entries.

## [0.4.5] - 2026-11-16

### Added
- **The Journey** (`docs/journey.html`): Fr. Barnabas Reasoner's March 1966 trip to meet Aalto — route map, stop-by-stop story, Wikimedia Commons photos of the buildings he saw (credited), his hopes for the library, and a request to help find his lost photographs.
- Journey link in every page's navigation and a Journey card on the home page.

### Fixed
- README dates the Barnabas report to 1966.

## [0.4.4] - 2026-11-16

### Changed
- **README rewritten for the Abbey community.** It now opens with the building, the live site and what each page is for. A new section covers uses for the library and the Abbey (visitors, tours, stewardship, archive), and sources and credits are listed. Technical notes moved to the end, with corrected build flags and no hard-coded local paths.

---

## [0.4.3] - 2026-11-15

### Added
- **Measuring-grid gallery** in Making the Model, Chapter II ("Scaling the Sheets"): Sheets 3, 4, 5, 6 and 7 with the registered foot grid centred on WP #4, the Sheet 5 ray registration, and the Sheet 13 Section A-A pixel ruler (`docs/overlays/grids/`). Opens in the lightbox; the 3D deep-link is hidden for drawings.

### Fixed
- **Photo vs. Model page** (`docs/photo-compare.html`): shots 03–07 all showed shot 08's photo and render because their `<img>` tags were copy-pasted. Each card now shows its own photo and render. Also corrected the Shot 03 photo size badge.

---

## [0.4.2] - 2026-11-15

### Fixed
- **Reading-room parapet continuity**: the west and east clerestory step walls in `roof_and_skylights.py` are now one continuous brick parapet with copper coping. It runs from the west junction along a 48-step arc behind the sloped daylight-scoop skylight to the lounge junction, matching Sheet 13 (A13) and the aerial photographs.

### Changed
- **Simplified home page** (`docs/index.html`): now a short project intro and a directory of the five suite pages (3D Model, Making the Model, Photo vs. Model, Blueprints, Visitor Guide). The detailed content stays in `making-of.html`.
- Rebuilt the 3D model (`134,737` faces) and re-captured the 20 QHD studio renders plus exterior photo-match renders 01–02.

---

## [0.4.1] - 2026-11-15

### Fixed
- **Auditorium roof z-fighting**: closed-loop walls in `add_wall_strip_ft` (`ingetrazo_3d/components/primitives.py`) were emitted as a single unmitred keyhole polygon whose top/bottom caps filled the entire enclosed area. The auditorium parapet & coping caps therefore spanned the whole roof at +6.15 m and z-fought with the envelope wall tops, hiding the slate membrane. Closed loops are now true ring solids (outer ring + inner hole) with wrap-around miters.
- Removed the duplicate roof-layer brick parapet (coplanar with the Layer 6 auditorium envelope wall), inset the auditorium roof slab to the wall's inner face, and aligned the copper coping with the envelope wall (0.08 ft overhang each side).

### Changed
- Rebuilt the 3D model (`134,405` faces, 0 unmatched edges in Layers 6–7) and re-captured the 20 QHD studio renders plus exterior photo-match renders 01–02.

---

## [0.4.0] - 2026-11-15

### Added
- **Visitor Rack Card & Lobby Orientation Poster Studio (`src/phiarchitect/mountangel/wayfinding.py`, `visitor_guide.py`, `docs/visitor-guide.html`)**:
  - Parametric SVG architectural wayfinding generators derived directly from `AaltoGeometry` (`Level 3 & South Wing`, `Mezzanine & Level 2`, `Level 1`, `Section A–A Skylight & Bluff Cut`, and `Mount Angel Abbey Hilltop Campus Map`).
  - Double-sided `4" × 9"` visitor rack card, three `24" × 36"` Lobby orientation boards, and interactive Lobby wall installation preview.
  - Four Abbey & Model palettes (`Abbey & Model`, `Warm Buff-Brick`, `White Plaster`, `Dark Studio`) featuring architectural **Red Poché** (`#a42d21`), bluff earth hatching, and Abbey Quad meadow tones.
- **Project Introduction Landing Page (`docs/index.html`) & Dedicated Blueprint Explorer (`docs/drawings.html`)**:
  - Editorial overview introducing Alvar Aalto's 1970 library and the digital reconstruction, with an interactive 4-view QHD stage, live draggable Photo-vs-Model curtain wipe, telemetry bar, and direct camera/chapter launch chips.
  - Relocated the 47-sheet blueprint & 7-sheet multi-layer SVG vector-overlay explorer cleanly to `docs/drawings.html`.
- **Unified Suite Design System, Favicons & 3D Hotkeys (`docs/suite.css`, `docs/favicon.ico`, `docs/favicon.svg`, `docs/angel-logo.svg`)**:
  - Consistent `.suite-header` navigation bar and shared Abbey birch / Red Poché design tokens across all 6 suite pages.
  - Multi-resolution `favicon.ico` and vector `favicon.svg` / `angel-logo.svg` derived from the Mount Angel Abbey heraldic angel crest.
  - Added keyboard shortcuts `F` (toggle fullscreen) and `M` (hide/show all menu panels) to `docs/library-3d.html`.

---

## [0.3.0] - 2026-11-14

### Added
- **134,459-Face 2-Manifold IngeTrazo 3D Model**:
  - Full parametric architectural reconstruction featuring watertight 2-manifold polygonal geometry across 8 discrete layers (`mount_angel_library.igz`, `mount_angel_library.obj`, `mount_angel_library.mtl`).
  - Compiled directly from sub-pixel constructive vector blueprints and Aalto's imperial-to-metric geometric constraints.
- **Mount Angel Abbey Campus Context**:
  - Hillside site terrain modeling the natural drop from the South Entry Plaza (+1'-8") down to -34'-0" on the North slope.
  - Symmetrical 3-story Monastery range flanking the library entrance courtyard.
  - Landmark 126-ft South-side Benedictine Bell Tower with arched belfry openings and pyramidal roof.
- **Parameterized Alvar Aalto Bookcases (`ingetrazo_3d/components/aalto_bookcases.py`)**:
  - Modular bookcase generation with birch veneer shelves, plinths, and end panels across all three library levels.
  - Level 1 downhill archival stack ranges.
  - Level 2 middle reading well reference stacks, curved birch reference bookcases (`R = 31'-10"`), and study carrel alcoves.
  - Level 3 fan mezzanine radial stack ranges and stairwell open-shelf bookcases.
- **3-Tier Roof Hierarchy & Fan Roof Plenum Structure (`ingetrazo_3d/components/roof_and_skylights.py`)**:
  - Structural 3'-11" `24WF68` fan roof plenum framing the expansive north daylight scoop.
  - Primary north daylight scoop curved reflector with sloped north-facing glazing and radial mullions.
  - Radial wood-slatted hemlock/birch ceiling sector suspended beneath the fan plenum over the mezzanine.
  - 12 conical roof skylight lanterns with white plaster reflector cones.
- **South Wing Interiors & Architectural Millwork (`ingetrazo_3d/components/south_wing_interiors.py`)**:
  - 14-bay glazed Director and Media room partition wall separating the south offices from the reading mezzanine.
  - Entrance lobby 32-batten natural wood bathroom partition screen.
  - Dual West squiggle walls featuring Aalto's signature free-form acoustic curves at the lobby entry and auditorium.
  - Rare Book Auditorium fitout with stepped lecture tiers, oak podium, and acoustic rear wall.
- **20 High-Resolution QHD Architectural Studio Renders (`docs/renders/`)**:
  - 20 photorealistic architectural visualizations (`studio_01_hillside_hero.png` through `studio_20_auditorium_cutaway.png`), including campus aerial, auditorium cutaway, control glass wall, and blockout match perspectives.
- **Interactive Making-Of Monograph (`docs/making-of.html`)**:
  - Interactive architectural monograph documenting the complete reverse-engineering and modeling methodology.
  - Interactive before/after curtain slider comparing early blockouts against the final 134,459-face model.
- **Photographic Calibration & Accuracy Evaluation Lab (`docs/photo-compare.html`)**:
  - Split-screen visual comparison lab matching 8 historical/contemporary archival photographs against exact IngeTrazo camera perspectives.
  - Detailed architectural verification notes for materials, structural framing, daylighting, and millwork.

### Changed
- Refactored `ingetrazo_3d/components/` into 9 focused modular builders (`regulating_lines`, `site_terrain`, `lower_levels`, `level3_reading_room`, `envelope_and_south_wing`, `roof_and_skylights`, `aalto_bookcases`, `south_wing_interiors`, `primitives`).
- Updated WebGL2 scene bundle (`docs/overlays/library_3d_scene.json`) with full campus context and updated material shading.
- Bumped project version to `0.3.0` in `pyproject.toml` and `src/phiarchitect/mountangel/__init__.py`.

---

## [0.2.0] - 2026-11-13

### Added
- **IngeTrazo 0.6.0 Parametric 3D Pipeline**:
  - Modular 8-layer constructive 3D model generator (`ingetrazo_3d/build_ingetrazo_library.py`).
  - Irregular perimeter brick-and-steel H-columns with custom pilaster profiles.
  - Paired cylindrical twin columns (`18"Ø` at `4'-10"` on center) along structural Rays `B`, `C`, and `D`.
  - Mezzanine outer-arc workstations, curved counter with matte-black linoleum and birch trim, Artek 69 chairs, and parapet-mounted brass mushroom lamps.
- **Zero-Dependency WebGL2 Interactive 3D Viewer (`docs/library-3d.html`)**:
  - Real-time Orbit/Pan/Zoom navigation with 6 architectural camera viewpoints.
  - Dynamic 4096px shadow mapping and 45.07°N Mount Angel heliodon solar studies (summer solstice, equinox, winter solstice).
  - Multi-layer visibility toggles and real-time stencil-poché section cut planes.
  - 1-click roof cutaway view for instant interior mezzanine inspection.
- **Initial Studio Renders 01–16 (`docs/renders/`)**:
  - Comprehensive lighting, daylight scoop, and section plan render studies.

---

## [0.1.0] - 2026-11-10

### Added
- **Sub-Pixel Constructive Vector Engine (`src/phiarchitect/mountangel/vectors.py`)**:
  - Established canonical 3D Cartesian coordinate system centered at Working Point #4 (`WP #4 = (0, 0, 0)`) on Level 3 Finished Floor.
  - Automated cross-registration of 7 primary architectural and structural blueprint sheets (`03-a3`, `04-a4`, `05-a5`, `06-a6`, `07-a7`, `13-a13`, `35-s4`) with sub-pixel RMS accuracy (`0.68–1.21 px`).
  - Generated multi-layer *College Geometry*-style SVG constructive vector overlays (`docs/overlays/sheet_*.svg`) and dark-blueprint verification proofs (`docs/overlays/proofs/`).
- **Interactive Blueprint Archive (`docs/index.html`)**:
  - Web interface cataloging all 47 blueprint scans with calibrated vector overlays, layer toggles, opacity sliders, and dark blueprint mode.
