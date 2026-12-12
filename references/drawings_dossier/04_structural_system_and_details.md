# Drawing & Site-Photo Dossier 04 — Structural System, Reflected Ceilings & Cross-Sheet Reconciliation

Reconciles Alvar Aalto & Vernon DeMars / Stefan J. Medwadowski's archival structural and architectural working drawings (`03-a3`–`18-a18`, `22-a22`–`24-a24`, `27-a26`–`31-f3`, `32-s1`–`49-s18`; Job No. `340`, 1967–1968) against the current 3D model (`src/phiarchitect/mountangel/vectors.py`, `ingetrazo_3d/components/*.py`) and primary-source site photographs (`references/photos/2026-11-20_visit/` plus `docsrc/_static/photos/control_glass_wide.jpg`) in canonical `WP #3` feet (`+X` East, `+Y` North, `+Z` Up; `Z = 0'-0"` at Level 3 `EL. +128'-6"`).

- **Section Detail Manifest**: [`references/structural_details/details_manifest.json`](../structural_details/details_manifest.json)
- **Detail Extraction Script**: [`scripts/extract_section_details.py`](../../scripts/extract_section_details.py)
- **Labeled Contact Sheet**: [`references/structural_details/contact_sheet.png`](../structural_details/contact_sheet.png)

> [!NOTE]
> **Scan Resolution Advisory for QHD Film Production (Episode 6)**:
> All local drawing scans in `docsrc/_static/drawings/` are `~1140×700` web-resolution JPEG plates (`01-a1` through `49-s18`). While completely legible for layout registration, member-count audits, and `2×` Lanczos section crops in `contact_sheet.png`, fine dimension callouts and weld symbols soften under extreme close-up zoom. For QHD (`2560×1440`) Episode 6 film overlays, higher-resolution master scans (if available) or crisp vector SVG overlays traced from these sheets in `vectors.py` are recommended alongside clean upscaling and ink highlights.

---

## 1. Tectonic Summary: The Horizontal Structural Split at `EL. +139'-10"`

Mount Angel Abbey Library is a **hybrid reinforced-concrete and structural-steel** building split cleanly along a single horizontal datum at the Level 3 ceiling soffit (`Z = +11'-4"` / `EL. +139'-10"`):

1. **Substructure & Gravity Frame (`EL. +93'-6"` to `+139'-10"`, Sheets `32-s1`–`46-s15`)**:
   - Cast-in-place reinforced concrete (`4,000 psi` Class A slabs/walls/stairs/caissons/columns; `3,000 psi` Class B caissons) engineered for **`150 psf` radial library bookstack live loads**.
   - Supported downhill on the north bluff by **belled drilled concrete caissons** (`33-s2`, `37-s6`), and uphill along the South Wing by **spread footings (`F1`–`F22`) and deep grade beams** spanning over crawl spaces.
   - Lateral and vertical loads transfer through the **5-sided Level 1 retaining core**, **3 irregular cast-in-place concrete perimeter H-Columns** (`B @ WP #5`, `C @ WP #6/#7`, `D @ WP #8/#9` on `45-s14`), and **spiral-formed `18"Ø` / `24"Ø` round concrete columns** (`06-a6`, `46-s15`) including three `5'-4" c/c` twin-column clusters (`Pair_B`, `Pair_C`, `Pair_D`).
2. **Roof Superstructure (`EL. +139'-10"` to `+148'-9"`, Sheets `36-s5`, `47-s16`–`49-s18`)**:
   - **ASTM A36 structural steel** (`A325` bolts, `E60/E70` welds) carrying ribbed `1-1/2"` metal roof deck and `2"` lightweight concrete fill (`47-s16` `A`-series).
   - Concealed inside a **`3'-11 3/4"` (`~1.20 m`) fan roof plenum** between `EL. +139'-10"` plaster ceiling and `EL. +143'-9 3/8"` top-of-steel datum (`T.O. WF`), stepping up `+10"` (`EL. +144'-7 3/8"` `21WF96` eave beam) along the four North bays (`G/S17`) and rising to `EL. +148'-2"` steel ridge (`EL. +148'-9"` copper flashing) along the curved North Daylight Monitor Scoop (`D/S17`).

---

## 2. Three-Way Cross-Sheet Validation & As-Built Photo Reconciliation Matrix

Legend:
- **`Verified Match`**: Archival drawings, current 3D model, and 2026-11-20 site photographs agree.
- **`Model Fix Needed`**: Archival drawings and site photographs agree, but the current 3D model omits, mis-shapes, mis-tags, or mis-sizes the assembly.
- **`True As-Built Divergence`**: Built condition verified on site differs from the 1967–1968 archival contract drawings (or reflects an executed alternate / later renovation).

| Subsystem | 1967–1968 Drawings | Current 3D Model (`ingetrazo_3d/`) | 2026-11-20 Site Photos | Status |
| :--- | :--- | :--- | :--- | :--- |
| **Drilled Caissons, Spread Footings & Grade Beams** | `32-s1`, `33-s2`, `37-s6`: Belled caissons along North bluff fan; `F1–F22` spread footings & deep grade beams under South Wing & Elevator pit. | `lower_levels.py` stops at Level 1 slab (`Z = -8.69 m`) and crawl base walls (`-10.67 m`); caissons, footing pads & grade beams unmodeled. | `EX-03`, `EX-04`, `EX-14` show dark-painted Level 1 concrete perimeter walls meeting sloping bluff grade (`EX-17/18` NW stairs). | **`Model Fix Needed`** |
| **Level 1–2 Concrete Framing & Slabs** | `33-s2`, `34-s3`, `38-s7`, `46-s15`: Radial concrete girders (`G2.1–G2.9`) & beams (`B2.x`), `6-1/2"` (`150 psf`) slabs, `18"Ø`/`24"Ø` spiral round columns, `1'-0"` Mezzanine slab (`R=22'-0"..31'-10"`). | Floor slabs extruded as flat plates (`lower_levels.py`); radial concrete beams/girders unmodeled; Mezzanine `1'-0"` slab & `R=31'-10"` wall modeled accurately. | `ST-12`, `ST-16`, `ST-17`, `MZ-02/09` confirm smooth flat soffits under slabs, spiral sonotube column joints (`ST-07`, `MZ-09`), and Mezzanine curved belly. | **`Model Fix Needed`** |
| **Level 2 Solid-Faced Perimeter H-Columns** | `45-s14` Row 3 (`SECT BETW. LEVEL-3 & LEVEL-2`) & `04-a4`: Deeper (`~8'-0"`) inner H-legs with solid interior chase closing the inner pocket flush with the Level 2 cubicle corridor. | `vectors.py` (`get_h_pier_polygons_ft(level=3)`) uses Level 3 open alcove geometry continuously from Level 2 (`z_l2 - 0.30`) to roof (`envelope_and_south_wing.py` L558). | `ST-12` (`124259.jpg`) proves H-Pier C has board-formed concrete on its side leg AND a flush white plaster inner wall aligned to the enclosed cubicle corridor (`ST-11`). | **`Model Fix Needed`** |
| **Level 2 Enclosed Perimeter Study Cubicles & Seminars** | `04-a4` (`Rooms 225–244`, `Seminar 214`, `Benedictina 216`, `Vertical File 220`), `09-a9` (`TYPICAL CARRELL` ceiling fixtures). | `lower_levels.py` (`L195–205`) builds 20 *open* plaster alcove dividers (`get_carrel_alcoves_ft()`); Rooms `214`, `216`, `220` are unmodeled empty floorplate. | `ST-10`, `ST-11`, `ST-12` show enclosed full-height birch-framed frosted-glass cubicles with clear upper transoms; `RB-01..06` (Rm `220` Rare Books), `ST-13..15` (Rm `214`), `ST-18..20` (Rm `216`). | **`Model Fix Needed`** |
| **Level 3 Concrete Deck (`150 psf`) & Monolithic Stairs** | `35-s4`, `39-s8-1`–`41-s10`, `44-s13`, `22-a22`, `23-a23`: Radial `G3.1–G3.12` / cantilevered `B3.x` concrete framing; Stairs `#1` & `#2` are the W & E Reading Well switchbacks; `#3` is the SE diagonal stair; `#4` & `#5` are core stairs. | `level3_reading_room.py` extrudes flat `-0.28 m` slab without `G3.x`/`B3.x` ribs; `lower_levels.py` (`L429`) & `vectors.py` (`L777`) mislabel the SE diagonal stair (`#3`) as `SE Stair #2`. | `MZ-05/06/07/09/14` confirm 10R upper / 16R lower carpeted switchbacks, stepped birch cheeks, and `Well_1_WNW` wrap-around bronze handrail. | **`Model Fix Needed`** |
| **Level 3 Control Counter (5-WP Keyhole Width)** | `27-a26` (`CONTROL COUNTER PLAN`, `WP "A","B","C","D","X"`): Tight South Nose (`R_in ≈ 2'-3"`, `R_out ≈ 4'-7"`, `~9'-2"` overall nose width) stepping down 3 carpeted risers. | `level3_reading_room.py` (`L507–510`) models `r_nose_in = 5.20`, `r_nose_out = 7.80` (`~15'-7"` wide) — over-wide by `~6'-5"`, pinching W/E entry passages. | `CD-10`, `CD-11`, `CD-12`, `CD-13`, `LV-06` confirm the narrow `~9'-2"` smooth-birch South Nose, Book Return on west cheek, and wide flanking passage to security gates (`CD-10`). | **`Model Fix Needed`** |
| **Reflected Ceiling Plans (`08-a8`, `09-a9`, `10-a10`) — Control Desk Slatted Wood Drum** | `10-a10` (`REFLECTED CEILING PLAN LEVEL #3`, Details `4, 10, 12, 18, 19`): Slatted hemlock ceiling drum has **`RADIUS TO WP #3 = 22'-0"`** (Detail `12`), centered on **`WP #3`** `(0,0)` with a `4'-1"` outer radial overhang (`Detail 4`), sweeping across the East Diagonal glazed partition over `Bay 0`, `Bay 1 (Door #322)`, and into `Circ. Librarian #322` (`Detail 18`). | `roof_and_skylights.py` (`L894–940`) centers the drum at `WP_DESK = (-1.10, 2.35)`, sets `r_drum_out = 19.20 ft` (`r_div = 15.0 ft`), and clips East sweep at `deg_e = 14.0°` / `(15.50, 3.60)` — stopping **~3.8–4.5 ft short** of the East glass wall (`photo_match_03.png`). | `control_glass_wide.jpg` (**Shot 03**) & `RF-07/09/10` confirm the outer slatted edge reaches right to the **Bay 1/Bay 2 steel mullion (`s ≈ 6.4–6.6 ft`, exact `R = 22'-0"` from `WP #3`)** and continues behind the glass over `Circ. Librarian #322`. | **`Model Fix Needed`** *(High Priority Shot 03 Fix)* |
| **Reflected Ceiling Plans (`08-a8`, `09-a9`) — Lower Levels** | `08-a8` (L1 radial aisle strips & core cans), `09-a9` (L2 cubicle round drum lights + diffusers + radial stack strips). | L2 stack canopy strips & L1 stack bars modeled in `lower_levels.py`, but L2 cubicle drum ceiling lights and L1/L2 ceiling fixtures inside rooms are absent. | `ST-10`, `ST-11`, `ST-12` clearly show round white surface/recessed drum lights centered inside every enclosed L2 cubicle (`09-a9` `TYPICAL CARRELL`). | **`Model Fix Needed`** |
| **Elevations, Skylights & Header Beams (`11-a11`–`18-a18`)** | `18-a18` Sec. 4 & `48-s17` `D/S17`: `R=7'-4"` circular plaster vault, `19.5°` copper back slope, `52.4°` north glass, `1'-0"×10"` cove, `18WF50` radial header beams (`EL. +141'-8"` soffit per `vectors.py`). | `roof_and_skylights.py` matches `18-a18` vault profile cleanly (`Z_HEADER_BEAM_BOT_FT = +13'-2"` = `+4.013 m`), though `envelope_and_south_wing.py` L497 comment still states `+3.86 m (+12'-8")`, and roof shells carry erroneous `as_concrete(...)` tags (`L275–281`). | `RF-08`, `MZ-02`, `MZ-12`, `ST-17` verify the `R=7'-4"` plaster vault, `18WF50` header intersection at `Well_1/2/3`, cove glow, and slightly faceted (chorded) skylight mullions (`MZ-12`). | **`Verified Match`** *(Tagging/Comment Cleanup Needed)* |
| **Roof Structural Steel Superstructure (`36-s5`, `47-s16`, `48-s17`)** | `36-s5`, `47-s16` (`D/S16`, `A7/S16`), `48-s17` (`D, F, G/S17`): `24WF68` radial girders on `16WF36` saddles (`Pair_B/C/D`), inner `24WF68` ring, graduated purlins (`21WF96..12WF27`), `8WF17` eave braces, `L3x3`/`L4x3` scoop trusses, `5 × 21WF68` Auditorium girders, `4I7.7` oculus trimmers. | Structural steel layer (`5b_Structural_Steel_Frame`) does **not yet exist**; only concrete columns and exterior/ceiling plaster shells exist. | `ST-07` confirms `Pair_D` columns & concealed plenum (`D/S16`); `AU-01/02` confirm column-free `~39'-6"` Auditorium span (`AUD_S5`); `CD-08` confirms conical oculus throats (`A7/S16`). | **`Model Fix Needed`** *(Phase 2 Target)* |
| **Entry Canopy (`49-s18`, `28-a27`) & Flanking Pergolas** | `49-s18` (`A/S18`): `17'-0" × 16'-6"` `2×2` `5"Ø` pipe-col grid, twin `8C18.75` girders, `8C8.5` joists, `10C15.3` fascia. `28-a27` Det. 2–3: cruciform timber-clad posts. | `envelope_and_south_wing.py` (`L895–977`) models `3` front canopy cols (`-18, -9, 0`) instead of `2×2` `17'-0" × 16'-6"` grid (`49-s18`), and adds `0.22 ft` central pipe inside flanking pergola posts. | `EX-10` verifies white egg-crate soffit & steel channel fascia; `EX-11` verifies open steel trellis; `EX-12/13` prove flanking pergola posts are **pure welded cruciform steel plates** (no central round pipe protruding at footing pad). | **`Model Fix Needed`** *(Structural Grid + Cruciform Posts)* |
| **Bookcase Canopies & Stack Density (`29-f1`–`31-f3`)** | `30-f2` (L3 fan + future stacks), `29-f1` (L2 3-tier radial stacks shaded for lighting), `31-f3` (L1 Add Alternate). | `level3_reading_room.py` models 20 L3 ranges (some with top light bars `L596`); `lower_levels.py` models 43 L2 ranges (`has_light_bar=True` upward strip). | `ST-02/04` show L3 stacks built out to ~27–28 ranges with **zero stack-top light bars**; `ST-10/16/17` show L2 stacks (~54–55 ranges) have **wide overhanging slate-grey canopies with concealed downward under-lip lights** (zero uplights!). | **`True As-Built Divergence`** *(L3 Future Stacks Built Out) +* **`Model Fix Needed`** *(Downlight Canopies)* |
| **Level 2 Vertical File `220` -> Rare Books `220` & Level 1 Built-Out Stacks** | `04-a4` labels `Rm 220` as `VERTICAL FILE`; `31-f3` marks Level 1 stacks as `ADD ALTERNATE ONLY`. | `Rm 220` unmodeled; Level 1 stacks modeled from `31-f3`. | `RB-01..06` show `Rm 220` fitted out as **Rare Books Room** with locked slatted-glass birch perimeter cabinetry and central sloped display vitrine. | **`True As-Built Divergence`** *(Programmatic Fit-Out)* |

---

## 3. Mapped Structural & Section Details (`details_manifest.json`)

All 8 core structural details are registered in [`references/structural_details/details_manifest.json`](../structural_details/details_manifest.json), cropped into [`references/structural_details/crops/`](../structural_details/crops/), and compiled into [`references/structural_details/contact_sheet.png`](../structural_details/contact_sheet.png).

### 3.1 `H_COL_L2` — Perimeter H-Columns (`45-s14` Row 3 + `04-a4` / `17-a17`)
- **Primary Crop**: `45-s14_gm-1139x700.jpg` (`crop_norm: [0.16, 0.37, 0.75, 0.61]`) · Secondary: `F/S14` vertical section & `04-a4` Level 2 plan.
- **Anchor (`WP #3` ft)**: `(-13.80, +84.50, -7.00)` (H-Col C at `WP #6/#7`, Level 2 mid-height).
- **Engineering Specification**:
  - Three cast-in-place reinforced concrete piers (`B @ WP #5`, `C @ WP #6/#7`, `D @ WP #8/#9`), vertical `#8`/`#10` bars with `#4 @ 12"` ties, splayed legs aligned radially `"TO W.P. #3"`, grouted pockets at roof supporting `24WF68` radial girders (`C/S16`).
  - **Level 1 (`45-s14` Row 4)**: Recessed U-channel foundation piers stepped inward `+1'-6"`.
  - **Level 2 (`45-s14` Row 3, `SECT BETW. LEVEL-3 & LEVEL-2`)**: Inner legs extend deeper (`~8'-0"`) and the inner pocket is closed flush by a smooth white plaster chase wall aligned to the Level 2 frosted-glass study cubicle corridor (`04-a4`, `ST-12`).
  - **Level 3 (`45-s14` Row 2)**: Open reading alcoves (`B`, `C`, `D`), with eye-level Mt. Hood window punched through `HPier_D`'s web (`ST-05`, `ST-07`).

### 3.2 `D_S16` — `16WF36` Transfer Saddle on Paired `18"Ø` Columns (`47-s16` Detail `D` + `36-s5`)
- **Primary Crop**: `47-s16_gm-1139x700.jpg` (`crop_norm: [0.47, 0.27, 0.76, 0.52]`) · Secondary: `36-s5` Fan Roof Framing Plan.
- **Anchor (`WP #3` ft)**: `(+28.22, +59.25, +13.20)` (midpoint of `Pair_D_L (25.65, 60.06)` and `Pair_D_R (30.79, 58.44)`).
- **Engineering Specification**:
  - Paired `18"Ø` spiral-formed concrete columns straddling Rays B, C, and D at `±2'-8"` (`5'-4"` c/c).
  - Transverse **`16WF36`** saddle beam (top of steel `EL. +141'-9 1/4"`, bottom flange `EL. +141'-2 1/2"` / `+12'-8 1/2"` above L3) anchored via `2-1"Ø × 1'-6"` anchor bolts and grout pads on each column cap, with `3/8"` web stiffeners.
  - Carries the continuous radial **`24WF68`** fan girder (`T.O. WF EL. +143'-9 3/8"`), completely concealed inside the `3'-11 3/4"` (`1.20 m`) plenum above the `+11'-4"` (`EL. +139'-10"`) flat ceiling (`ST-07`).

### 3.3 `D_S17` — Curved Daylight Scoop Truss & `18WF50` Header (`48-s17` Detail `D` + `18-a18` / `13-a13`)
- **Primary Crop**: `48-s17_gm-1141x700.jpg` (`crop_norm: [0.05, 0.21, 0.67, 0.65]`) · Secondary: `18-a18` Sec. 4 & `48-s17` Details `A/B/C`.
- **Anchor (`WP #3` ft)**: `(+16.55, +34.76, +16.00)` (Ray D `64.535°` × `R = 34'-9"` ridge from `WP #3A`).
- **Engineering Specification**:
  - **Radial Curved Scoop Trusses** (~20 radial ribs fanning `44°..159°` around `WP #3A`): `L4x3x5/16` straight `19.5°` upper chord (`10'-7"` run, `R = 24'-2"..34'-9"`), rolled concave **`L3x3x5/16` (`R = 7'-8 5/8"`)** lower chord carrying the `R = 7'-4"` circular lath-and-plaster vault, `6C10.5` horizontal ties, and splayed north **`L5x3x5/16`** V-trusses (`52.4°` glazing slope, `6'-5"` horizontal run `34'-9"..41'-2"`).
  - **Radial Header Beams**: **`18WF50`** beams along Rays B, C, D (`A/S17` `HEADER BEAM TO 21 WF` welded triangular haunch at outer end, `B/S17` `HEADER BEAM TO CONC. COLUMN` bearing on `Well_1/2/3`), furred in `3/4"` channels + lath/plaster down to `Z_HEADER_BEAM_BOT_FT = +13'-2"` (`EL. +141'-8"`), verified in `RF-08`, `MZ-02`, `MZ-12`, and `ST-17`.

### 3.4 `F_G_S17` — Inner `24WF68` Polygonal Ring & `8WF17` Eave Rafters (`48-s17` Details `F` & `G` + `17-a17`)
- **Primary Crop**: `48-s17_gm-1141x700.jpg` (`crop_norm: [0.65, 0.22, 0.95, 0.72]`) · Secondary: `17-a17` Sec. 1 upper North Wall.
- **Anchor (`WP #3` ft)**: `(+36.50, +77.50, +15.20)` (Bay C–D / Ray D north eave framing).
- **Engineering Specification**:
  - **Detail `F/S17` (`TYP. CONNECTION 24 WF TO 24 WF`)**: Moment/shear splice where the 4-facet chordal **`24WF68`** inner ring frames into radial `24WF68` girders at `T.O. WF EL. +143'-9 3/8"` (`1"×8"×1'-2"` bottom tie plate, `3/8"×4"×12"` top tie plate, `3/8"` web stiffeners).
  - **Detail `G/S17` (`8 WF BRACE TO 21 WF EDGE BEAM`)**: Sloped **`8WF17`** cantilevered eave rafters (`8'-0"` bays) climbing `+10"` from the inner `21WF` purlin (`EL. +143'-9 3/8"`) up to the outer North perimeter **`21WF96`** edge beam (`T.O. steel EL. +144'-7 3/8"`), forming the upward-sweeping clerestory soffit seen in `17-a17` Sec. 1 and `ST-06`.

### 3.5 `A7_S16` — Circular Conical Skylight Trimmer Framing (`47-s16` Detail `A7` + `36-s5` / `10-a10`)
- **Primary Crop**: `47-s16_gm-1139x700.jpg` (`crop_norm: [0.44, 0.13, 0.77, 0.28]`) · Secondary: `36-s5` South Wing Roof Framing.
- **Anchor (`WP #3` ft)**: `(-10.80, +8.80, +13.50)` (Control Desk NW oculus `CONICAL_SKYLIGHTS[0]`).
- **Engineering Specification**:
  - Framing around all **14 circular conical roof skylight openings** (`R = 2'-2"` / `4'-4"` nominal diameter): **`4I7.7`** / steel channel trimmer headers spanning between `8'-0"` o.c. South Wing wide-flange roof joists (`16WF40` / `16WF36` / `14B22`), paired with `1/4"` curved collar plates and continuous `3-1/2"×3-1/2"×3/8"` perimeter wall ledger angles (`36-s5`, `CD-08`, `RF-10`).

### 3.6 `AUD_S5` — Clear-Span `21WF68` Auditorium Girders (`36-s5` + `13-a13` / `42-s11`)
- **Primary Crop**: `36-s5_gm-1140x700.jpg` (`crop_norm: [0.53, 0.59, 0.79, 0.94]`) · Secondary: `13-a13` Sec. B-B & `42-s11` Details `D/E/F`.
- **Anchor (`WP #3` ft)**: `(+40.80, -41.00, +17.00)` (Center of Auditorium `327` roof span).
- **Engineering Specification**:
  - **Five clear-span `21WF68` wide-flange steel girders** spaced at `8'-0"` o.c. spanning `~39'-6"` N–S column-free from the Grid 4 concrete wall (`Y = -21'-6"`) to Grid 1 South wall (`Y = -61'-0"`), `T.O. WF EL. +146'-1"`, bridged by **`16WF36`** clerestory spandrels along Grid 1 (`AU-01`, `AU-02`, `AU-09`, `EX-05`, `EX-09`).

### 3.7 `CANOPY_S18` — South Entry Canopy & Cruciform Pergola Columns (`49-s18` + `28-a27` / `12-a12`)
- **Primary Crop**: `49-s18_gm-1140x700.jpg` (`crop_norm: [0.03, 0.00, 0.44, 0.89]`) · Secondary: `28-a27` Entry Canopy & Column Details.
- **Anchor (`WP #3` ft)**: `(-9.00, -59.50, +10.50)` (Center of South Entry Canopy).
- **Engineering Specification**:
  - **Solid Marquee (`49-s18` `A1/B1/S18`)**: Exact **`17'-0"` E–W × `16'-6"` N–S** structural column grid (`2×2` **`5"Ø` standard steel pipe columns** doubling as internal roof-drain downspouts on grade beams `1–3`), supporting twin **`8C18.75`** channel girders (`A2/S18`), **`8C8.5`** joists (`B2/S18`), and **`10C15.3`** perimeter fascia channels (`C2/S18`) housing the white egg-crate soffit (`EX-10`).
  - **Flanking Open Pergolas (`28-a27` Det. 3, `EX-11..13`)**: Open grey-painted steel channel trellises carried by **pure welded cruciform steel-plate columns** clad in 4 beveled timber staves terminating `~10"` above square concrete plinth pads (`EX-13`).

### 3.8 `SUB_S2S4` — Reinforced Concrete Substructure (`37-s6`, `33-s2`–`35-s4`, `38-s7`–`41-s10`, `44-s13`)
- **Primary Crop**: `37-s6_gm-1142x700.jpg` (`crop_norm: [0.03, 0.00, 0.94, 0.50]`) · Secondary: `33-s2` Level 1 Caisson Plan, `35-s4` Level 3 Framing Plan, `44-s13` Stairs No. 1 & 2.
- **Anchor (`WP #3` ft)**: `(-5.70, +34.54, -28.50)` (Level 1 concrete core datum at `Well_2_NNW`).
- **Engineering Specification**:
  - Belled drilled concrete caissons (`C/S6`: `CAISSON @ GRADE BEAM`, `CAISSON @ SLAB`, `CAISSON @ SLAB & WALL ABOVE`) under the downhill north fan; spread footings (`F1–F22`) and deep grade beams under the uphill South Wing (`37-s6`); 5-sided Level 1 concrete retaining core (`33-s2`); `150 psf` radial concrete girders and beams (`G2.1–G2.9`, `G3.1–G3.12`, `38-s7`–`41-s10`); and monolithic reinforced-concrete switchback stairs (`44-s13`).
