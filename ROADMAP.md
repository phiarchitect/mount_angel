# Roadmap — Mount Angel Abbey Library (`phiarchitect/mountangel`)

---

## Project 1 — Full Structural Model Upgrade & Structural-Reveal Film *(Completed in `v2.1.0`–`v2.2.0`)*

> [!NOTE]
> **Completed (`v2.1.0`–`v2.2.0`)**: Shipped watertight ASTM A36 roof steel (`5b_Structural_Steel_Frame`), concrete formwork (`5c_Concrete_Formwork`), 5-mode `[S]` WebGL2 inspection (`library-3d.html`), 6 Cycles cross-sections (`gallery/drawing-compare.html`), and Episode 6 QHD documentary ***Bones of Light*** ([`youtu.be/ebMfOTUhJOk`](https://youtu.be/ebMfOTUhJOk)).

**Branch:** `feat/structural-steel-model-and-film` → `feat/bones-of-light-documentary` (`merged in v2.2.0`)  
**Audit Basis:** All 18 structural sheets (`32-s1`–`49-s18`, Stefan J. Medwadowski, Ph.D., Job No. `340`), architectural details (`13-a13`, `17-a17`, `18-a18`, `21-a21`–`24-a24`, `28-a27`), and November 20, 2026 site photos (`ST-12`, `EX-10`–`13`).

### 1.1 Concrete Substructure Upgrades (`S-2`–`S-15`)
- **Mid-Level (Level 2) Solid-Faced H-Columns**: Add `get_h_pier_polygons_ft(level=2)` in [`src/phiarchitect/mountangel/vectors.py`](src/phiarchitect/mountangel/vectors.py) matching Sheet `45-s14` Row 3 (`~8'-0"` deeper inner legs) and close the inner pocket flush with a smooth white-plaster chase wall aligned to the Level 2 frosted-glass study cubicle corridor (`04-a4`, Photo `ST-12`), while preserving the open reading alcoves on Level 3 (and the eye-level Mt. Hood window in `HPier_D`).
- **Concrete Framing & Foundation Details**: Model primary cast-in-place reinforced concrete girders and beams (`G2.1`–`G2.9` / `B2.x` from `S-3`/`S-7`, `G3.1`–`G3.12` / cantilevered north `B3.x` from `S-4`/`S-8`–`S-10`) plus `S-2`/`S-6` drilled caissons and deep grade beams for underground and cutaway reveals.
- **Tagging & Documentation Hygiene**:
  - Strip erroneous `as_concrete(...)` flags from all steel-framed roof shells in [`ingetrazo_3d/components/roof_and_skylights.py`](ingetrazo_3d/components/roof_and_skylights.py) so only genuinely concrete assemblies (Rare Book Vault roof slab, floor slabs/beams, round columns, H-Columns, retaining walls, and stairs) carry `concrete_struct: True`.
  - Correct [`references/drawings_index.md`](references/drawings_index.md#L225) (`45-s14` H-Columns are reinforced concrete piers supporting steel `24WF68` roof girders, not structural steel columns).

### 1.2 ASTM A36 Structural Steel Superstructure (`5b_Structural_Steel_Frame`)
- **2-Manifold Steel Section Primitives** ([`ingetrazo_3d/components/primitives.py`](ingetrazo_3d/components/primitives.py)): Add extruded section builders (`add_wide_flange_beam_ft`, `add_steel_channel_ft`, `add_steel_angle_ft`, `add_steel_pipe_col_ft`) tagged with `steel_struct: True` (`steel_struct_primary` red-oxide/forged steel and `steel_struct_secondary` slate-steel).
- **New Builder Module** (`ingetrazo_3d/components/structural_steel.py`):
  - **Fan Roof Grid (`36-s5`, `47-s16`, `48-s17`)**: Radial `24WF68` girders (`Rays B, C, D`), transverse `16WF36` transfer saddles bridging paired `18"Ø` columns (`D/S16`, proving the `3'-11 3/4"` / `1.20 m` fan plenum), 4-facet `24WF68` inner polygonal ring (`F/S17`), graduated chordal purlins (`21WF96` raised north edge -> `21WF82/73/68` -> `18WF55/50/45` -> `16WF40/36` -> `12WF27`), and sloped `8WF17` perimeter daylight-scoop rafters (`G/S17`).
  - **Curved Skylight Scoop Trusses (`D/S17`, `18-a18`)**: ~20 radial truss ribs (`L4x3x5/16` upper chord, rolled `R = 7'-8 5/8"` `L3x3x5/16` concave lower chord, `6C10.5` ties, north splayed `L5x3x5/16` V-trusses), `18WF50` headers with `A/S17` welded triangular haunches, and inner `8WF17` core struts.
  - **Auditorium & South Wing Steel (`36-s5`, `47-s16`)**: Five clear-span `21WF68` Auditorium girders (`39'-6"` span) + `16WF36` clerestory spandrels; `21WF96` Lobby girder, `21WF55` Grid 4 girder, `18WF50`/`18WF45` office girders, `8'-0"` o.c. joists, `4I7.7` trimmer boxes framing all 14 circular conical skylight openings (`A7/S16`), `3-1/2" I.D.` Extra Strong steel pipe columns inside South Wing partitions, and the continuous `3-1/2"x3-1/2"x3/8" L` perimeter wall ledger.
  - **Entry Canopy, Pergolas & Roof Terrace (`49-s18`, `28-a27`, `13-a13`)**: Upgrade the central marquee to `S-18`'s exact `2x2` (`17'-0" x 16'-6"`) `5"Ø` downspout pipe-column grid with twin `8C18.75` girders, `8C8.5` joists, and `10C15.3` fascia; switch flanking pergola posts to pure welded cruciform steel plates (`EX-13`); add Roof Terrace `5"Ø` pipe column and `2-12C25` intake trellis.

### 1.3 Interactive 3-State `[S]` Structure Mode (`library-3d.html` / `library-3d.js`)
Upgrade the `[S]` keyboard/UI toggle to cycle:
1. **Off** — standard architectural view.
2. **Hybrid Concrete + Steel** — pale concrete below the Level 3 ceiling plane (`+139'-10"`) paired with ASTM A36 steel above.
3. **X-Ray Ghost Envelope** — 15% translucent exterior shell over the opaque structural concrete and steel skeleton.

### 1.4 Film: *Bones of Light: The Hidden Structure of Mount Angel*
A 5-movement QHD Cycles architectural-engineering film:
1. **The Illusion of Monolith** — Dissolve the buff-brick and copper skin into translucent ghost glass to reveal the horizontal tectonic split at the Level 3 ceiling plane.
2. **Earth & Gravity** — Drop below grade along the bluff: drilled caissons, 5-sided Level 1 core, Level 2 solid-faced H-Columns, spiral-formed round columns, and heavy concrete floor slabs (`150 psf` stack load).
3. **The Transfer Saddle (`D/S16`)** — Zoom into a `Pair_D` twin column and peel away the plaster ceiling to expose the `16WF36` saddle carrying the `24WF68` radial girder (explaining the `1.20 m` fan plenum in one beat).
4. **Sculpting Daylight in Steel (`D/S17` & `G/S17`)** — Peel the curved white plaster off the North Daylight Scoop to reveal rolled `R = 7'-8 5/8"` `L3x3` trusses and sloped `8WF17` eave rafters, then pan across the 5 clear-span `21WF68` Auditorium girders and `4I7.7` skylight ring trimmers.
5. **Re-cladding & Synthesis** — Re-materialize roof deck, plaster, birch, books, and sunlight from the steel frame outward.

---

## Project 2 — Bookcase Downlight Canopies, Full Stack Density & 5-WP Control Desk Keyhole

**Branch:** `feat/interior-stacks-and-control-desk`  
**Audit Basis:** Sheets `27-a26`, `29-f1`, `30-f2`, `31-f3`, `04-a4`, `05-a5`, and photos `IMG_5143`, `IMG_5158`, `IMG_5159`, `ST-02`–`04`, `ST-09`–`20`, `CD-10`–`14`, `LV-06`, `RB-01`–`06`.

### 2.1 Bookcase Downlight Canopies (Zero Uplights Confirmed)
- **Parametric Lighting Mode** ([`ingetrazo_3d/components/aalto_bookcases.py`](ingetrazo_3d/components/aalto_bookcases.py)): Replace the upward-facing `has_light_bar` strip with `lighting_mode: Literal["none", "canopy_downlight", "cove_downlight"]`:
  - **`canopy_downlight` (Level 2 & Level 1)**: Build wide overhanging opaque slate-grey steel canopies (`IMG_5143`, `IMG_5158`, `ST-10`, `ST-16`) with concealed linear fluorescent **downlight** diffusers tucked underneath both overhanging lips shining down onto the book spines.
  - **`none` (Level 3 circulating stacks)**: Keep narrow flush canopies with 13-batten birch end-screens rising `~5.5"` above and no stack-mounted light bars (`CD-14`, `ST-02`/`04`/`09`).
  - **`cove_downlight` (Mezzanine birch bookwall)**: Preserve the concealed warm under-soffit linear cove downlight (`IMG_5159`, `MZ-11`/`13`/`14`).
- **Cycles Lighting Parity** ([`scripts/render_blender_cycles.py`](scripts/render_blender_cycles.py)): Position `Lights_Carrel_And_Bookcase` strips beneath the overhanging Level 2/Level 1 canopy lips aimed downward into the aisles, removing ungrounded Level 3 top-bar emitters.

### 2.2 Full Built-Out Stack Density & Level 2 Rooms
- **Level 3 Radial Fan (`30-f2`, `CD-14`, `ST-02`)**: Expand from `20` to **`~27–28` radial ranges** (`~200` double-faced `3'-0"` units; e.g., Range `27` in `ST-02`), preserving the Ray D vista to `HPier_D` and `Pair_B/C/D` clearances.
- **Level 2 Radial Tiers (`29-f1`, `ST-16`)**: Expand from `43` to **`~54–55` radial ranges** (`9` inner stubs + `~13–14` middle + `32` outer; `~229` double-faced `3'-0"` units; Range `78` in `ST-16`), keeping 7 shelf tiers per bay.
- **Level 2 Enclosed Perimeter Cubicles & Special Rooms**: Replace open Level 2 perimeter dividers with enclosed birch-framed frosted-glass study cubicles (`Rooms 225–244`, `ST-10`–`ST-12`) meeting the solid Level 2 H-Columns cleanly, and model Seminar `216` (`LATIN-X`, `ST-18`–`ST-20`) plus Rare Books `220` (`RB-01`–`RB-06`).

### 2.3 Exact 5-WP Control Desk Keyhole Re-Sculpt (`27-a26`)
- Re-sculpt the Circulation Control Counter in [`ingetrazo_3d/components/level3_reading_room.py`](ingetrazo_3d/components/level3_reading_room.py) from its current `~15'-7"` wide South Nose (`r_nose_out = 7.80`) to Sheet `27-a26`'s true 5-Working-Point keyhole plan (`WP "A"`, `"B"`, `"C"`, `"D"`, `"X"`), pinching the South Nose to `R_in ≈ 2'-3"`, `R_out ≈ 4'-7"` (`~9'-2"` outer width) — reclaiming `~6'-5"` of entrance passage width on both West and East flanks (`CD-10`, `CD-13`, `LV-06`), alongside the West birch slat security barrier (`CD-10`).

---

## Project 3 — Exact 3D Book Locator & Abbey OPAC Bridge *(Future Standalone Project Concept)*

An interactive patron and catalog integration linking Library of Congress call numbers directly to physical shelf tiers inside `library-3d.html`:

- **Deterministic Stack Registry (`docs/overlays/scene/stack_directory.json`)**: Emit structured range metadata directly during 3D stack generation in `aalto_bookcases.py`:
  - `floor` (`level3`, `mezzanine`, `level2`, `level1`, `room216`, `room220`)
  - `range_id`, `bay_count`, `shelf_tiers` (`1`–`7`), world pose `(cx, cy, z_floor, angle_deg, length_ft, depth_ft)`
  - `lc_ranges`: e.g. `{"side_a": ["BT110", "BT430.L"], "side_b": ["BT430.M", "BT767.P"]}`, seeded from photographed range signs (`ST-02` Range `27` `BT110–BT767.P`; `ST-16` Range `78` `KD8805.K–KF4583.F`) and extensible via a patron/librarian drop-in JSON/CSV LC range-end table.
- **Deep-Link & WebGL2 Locator UX (`library-3d.html`)**:
  - Accept `?call=<LC_CALL_NUMBER>` URL parameters (enabling `"Show in 3D Library"` links from an external OPAC/catalog record) plus an in-viewer call-number search box.
  - Resolve `(floor, range_id, side, bay_idx, shelf_tier)` via normalized LC call-number collation.
  - Automatically reveal the target floor (sectioning or hiding upper slabs for Level 2/Level 1 results), glide the camera to eye level facing the matching stack side, illuminate a pulsing 3D beacon around the target shelf tier, and draw a directional wayfinding path from the Control Desk.

---

## Project 4 — Interactive Photo-Match Camera, Focal-Length & White-Balance Calibration App *(Completed in `v2.1.0`)*

> [!NOTE]
> **Completed (`v2.1.0`)**: Live browser [`photo-match-calibrator.html`](docs/photo-match-calibrator.html) unified with `PHOTO_MATCH_SHOTS` and Cycles `scene.view_settings` exports.

**Branch:** `feat/photo-match-calibrator` (`merged in v2.1.0`)  
**Audit Basis:** [`scripts/capture_photo_matches.py`](scripts/capture_photo_matches.py) (`PHOTO_MATCH_SHOTS`: shots `1`, `2`, `3`, `5`, `6`, `7`, `8`) and [`scripts/render_blender_photo_matches.py`](scripts/render_blender_photo_matches.py).

- **Browser Overlay Calibration Studio** (`docsrc/_extra/photo-match-calibrator.html` or an integrated calibration mode in `library-3d.html`): Load any reference photograph from `PHOTO_MATCH_SHOTS` (plus November 20, 2026 field-survey shots) directly over the live WebGL2 3D viewport with toggleable **Opacity slider**, **Split-Screen Wipe**, **Edge-Outline / Difference Blend**, and **Grid / Plumb-Line Guides**.
- **Precision Optical & Camera Controls**: Fine sliders, arrow-key micro-nudges, and numeric inputs for target/position `(tx, ty, tz)`, orientation `(yaw, pitch, roll, dist)`, **focal length (`mm` / vertical `fov`)**, and **optical-center lens shift (`shiftx`, `shifty`)** to dial in cropped or tilt-shifted architectural photographs.
- **Sun & White-Balance Calibration**: Live sun `doy`/`hour` controls paired with a live CSS/canvas white-balance preview (**Color Temperature `K`**, **Green–Magenta Tint**, **Exposure `EV`**, and **AgX Contrast Look**) that maps directly to Blender 5.2 Cycles `scene.view_settings` (`use_white_balance`, `white_balance_temperature`, `white_balance_tint`, `exposure`, `look`) in `scripts/render_blender_photo_matches.py`.
- **One-Click Round-Trip Export**: Copy or download the updated `PHOTO_MATCH_SHOTS` JSON block plus a ready-to-run `render_blender_photo_matches.py --shots <id>` command for instant high-resolution Cycles re-verification.

---

## Project 5 — Architectural Scriptorium: Repeatable Reconstruction Methodology

> [!NOTE]
> **Stages 1–2 Completed (`v2.3.0`–`v2.5.0`)**: Shipped 47-sheet semantic vector capture (`336` artifacts, `3,025` typed vectors, `294` WorkFacts, `85` plumb checks & `37` 3D Z-datum + `24` `L-ANNO-FOC` cross-plane checks with `0` failures, `hallucinations` cut `70 → 46`), `break_line` splitting of tall wall/skylight sections (`17-a17`, `18-a18`), live 2D `Level Layers ▾` discipline overlays, `05-a5` entrance funnel + `27-a26` 5-WP Control Counter, `10-a10` RCP coffers/coves, 2D Redlining Workbench (`scriptorium-viewer.html`), 3D Artifact Space (`scriptorium-3d.html`, `165` planes), and `128` scan-locked bookcase centerlines (`BOOKCASE_CENTERLINES`).

Formalizes the Mount Angel lessons into a repeatable 5-phase workflow—mirroring our Digital Scriptorium `Ink-to-Vector` book pipeline—to reconstruct any historical or contemporary building as a living, physically verified 3D work rather than a blind outer shell:

1. **Archival Ingestion & Sheet Calibration**
   - Ingest every plan, section, elevation, reflected ceiling plan, structural schedule, and dated site photograph into a single manifest.
   - Lock master Working Points, datum elevations, and per-sheet `(px/ft, rotation, origin)` calibration before authoring any 3D geometry.
2. **Semantic Vector Tracing (`Ink-to-Vector`) + Scale-Constrained Dimension Capture *(First Modeling Step)***
   - Trace regulating geometry, column axes, bearing/retaining walls, slab openings, curved vaults, and steel truss centerlines into semantic SVGs and canonical vector JSON **before** generating meshes.
   - **Scale-Constrained Dimension Capture**: Measure witness-line spans directly in calibrated vector space to constrain blurred or weathered ink callouts to a tight physical candidate set (e.g., `±2"`), then verify and lock exact nominal dimensions (`span`, `radius`, `EL.`) as machine-readable constraints.
3. **Parametric Living-Building Modeling (`ingetrazo`)**
   - Synthesize every component layer in true construction sequence from canonical vector constraints: site excavation → caissons/footings & retaining walls → temporary timber formwork & monolithic concrete pours → bearing walls & columns → structural steel & clamps → real-thickness multi-shell envelopes leaving steel plenums hollow → interior millwork, stacks, lighting & foliage.
4. **Tri-Modal Overlay Vetting (Plan · Section · Photo Match)**
   - **Plan Match**: Cut horizontal orthographic plans (`±Z`) directly against calibrated structural and architectural plan sheets.
   - **Section Match**: Slice any radial or rectilinear section with **real-material-color cut caps** (replacing flat terracotta poché with earth clay, cast concrete, A36 slate steel, birch, and brick/plaster) and **project the registered archival section drawing (`18-a18`, `48-s17`) directly onto the 3D cut plane**, backed by a browser **Section-Match Calibrator** (plane position/angle, ink opacity, and `(R/X, Z)` alignment).
   - **Photo Match**: Calibrate virtual camera position, focal length, lens shift, solar ephemeris, and AgX white balance against historical and current site photos (`photo-match-calibrator.html`).
5. **Tectonic Construction Films & Interactive Codex**
   - Produce construction-order films anchored on the real site with temporary shoring/formwork, low-level and underside inspection cameras, live 3D Section-Match cuts, and side-by-side detail plates alongside the interactive WebGL2 Sphinx codex.

