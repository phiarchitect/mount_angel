# Architectural Scriptorium — Drawing Capture Schema (`v1.0.0`)

Every archival sheet is a **composition of separate drawings** (`DetailViewport`s) often drawn at distinct architectural scales (`1/8" = 1'-0"`, `3/4" = 1'-0"`, `1-1/2" = 1'-0"`, `3" = 1'-0"`). Each composed detail is registered, scaled, traced, and mined into atomic **Facts of the Work** before driving 3D `ingetrazo_3d/` geometry or verifying model accuracy.

---

## 1. 4-Level Provenance Hierarchy

```text
SheetRecord (drawings/sheets/<sheet_id>.json)
 └── DetailViewport (1..N composed drawings/details on the sheet)
      ├── bbox_px: [x0, y0, x1, y1] (non-overlapping crop region on the scan)
      ├── scale_label + scale_ratio (recognized ink scale, e.g. '3/4" = 1\'-0"' -> 16.0)
      ├── px_per_ft_x, px_per_ft_y + scale_source ('calibrated' | 'predicted_from_sheet_dpi' | 'nts')
      ├── anchor: cut plane / datum elevation / radial or grid axis
      ├── SemanticPrimitive[] (detail-local feet coordinates + fabrica_material_id + ingetrazo_layer)
      └── WorkFact[] (atomic dimensions, elevations, material layers, structural members, cross-refs)
```

---

## 2. Empirical Scale Rule (`~27.0 px / paper inch`)

Across the ~`1145×700 px` Mount Angel archival JPEGs, full-sheet `1/8" = 1'-0"` plans (`scale_x ≈ 3.375 px/ft`) establish a reliable baseline of **`27.0 px` per paper inch**:

| Architectural Scale | `paper_in / ft` | Ratio | Predicted `px / ft` | Typical Use |
| :--- | :---: | :---: | :---: | :--- |
| `1/8" = 1'-0"` | `0.125` | `96.0` | `3.375` | Plans, Sections A-A/B-B, Elevations |
| `1/4" = 1'-0"` | `0.250` | `48.0` | `6.750` | Stair & Core Enlargements |
| `3/4" = 1'-0"` | `0.750` | `16.0` | `20.250` | Wall Sections & Skylight Details (`18-A18`, `17-A17`, `48-S17`) |
| `1-1/2" = 1'-0"` | `1.500` | `8.0` | `40.500` | Fascia, Corner & Jamb Details (`6/A18`, `7/A18`) |
| `3" = 1'-0"` | `3.000` | `4.0` | `81.000` | High-Resolution Hardware / Millwork Details |

Scale calibration uses **`predict_px_per_ft(...)`** as a baseline prior, then refines `(px_per_ft_x, px_per_ft_y)` against at least one unambiguous physical span (`verified_ink`) on each composed detail.

---

## 3. Canonical `phiarchitect.fabrica` Material IDs & Stage 0–1 Bridge

Every `SemanticPrimitive` and `material_layer` / `structural_member` `WorkFact` binds to one of the canonical `SolidMaterialSpec` cards defined in `phiarchitect/fabrica/src/phiarchitect/fabrica/materials.py` (exporting IngeTrazo `0.6.5.1` `.igmat` / `Mat_<slug>` layers with native hatches, FreeCAD `.FCMat` cards, and WebGL2/Cycles shader parameters):

- `concrete_board_formed` — cast-in-place architectural concrete (caissons, H-columns, slabs, girders, retaining walls)
- `brick_fired_clay` — buff brick curtain & cavity wall masonry
- `steel_a36` — ASTM A36 structural wide-flange girders, channels, angles, pipe columns & skylight trusses
- `timber_douglas_fir` — framing nailers, blocking, acoustic battens, hemlock louvers & wood screens
- `clt_plywood_laminated` — roof decking, birch cabinetwork & formwork sheathing
- `insulation_xps_rigid` — rigid roof/wall insulation layers
- `glass_architectural` — skylight, curtain-wall & partition glazing
- `stone_oregon_basalt` — bedrock & sub-grade bearing strata

### Feeding `fabrica` Stage 0 (`FoundationModel`) & Stage 1 (`IngeTrazo 0.6.5.1`)

- **Stage 0 Parameter Bridge (`export_fabrica_parameters`)**: Converts verified numeric `dimension`, `elevation`, and `radius` `WorkFact`s carrying a `model_binding` into SI-metre `fabrica.foundation.ParameterSet`-ready dictionaries (`name`, `value_m`, `nominal_value`, `unit`, `provenance`, `verification`), keeping parametric `DatumGrid` / `Sketch2D` / `SolidOp` code strictly synchronized with archival drawings.
- **Stage 1 IngeTrazo `0.6.5.1` Early Inspection Pack**: Traced `SemanticPrimitive`s and bound materials populate `00_Foundation_Datums`, `00_Foundation_Sketches`, and `01_Materials/Mat_<slug>` with IngeTrazo's 78 native `Capas 2.0` hatches (`CONC-R`, `BRICK-AUTO`, `WOOD-X`, `INSUL-R`).
- **Mount Angel Candidate Cards for Future `fabrica` Releases**: Archival envelope & roof assemblies documented on `18-a18` (`copper_sheet_16oz`, `plaster_lath_3_4in`, `zonolite_fill_5in`, `steel_deck_1_5in`) are tagged with nearest core structural substrates now and tracked as dedicated future `SolidMaterialSpec` additions in `phiarchitect/fabrica`.

---

## 4. Automated Verification Gate (Required for Orchestrator & `/swarm` Workers)

Before any sheet trace in `drawings/sheets/<sheet_id>.json` is accepted onto the branch, it must pass:

1. `validate_sheet_record(record, repo_root)` returning **`[]`** (0 errors):
   - Source drawing exists under `docsrc/_static/drawings/`.
   - Every `DetailViewport` `bbox_px` lies inside `(width_px, height_px)`, uses valid `view_type`, and has consistent `(scale_label, scale_ratio, px_per_ft)`.
   - All `fabrica_material_id` bindings belong to `FABRICA_CORE_MATERIAL_IDS`.
   - Every `dimension` / `radius` / `elevation` `WorkFact` carrying `measured_px` satisfies `verify_dimension_fact(..., tolerance_in=2.0)`.
2. Visual proof inspection (`render_sheet_segmentation_svg` + proof PNG overlay) confirming crop boxes cleanly frame each composed detail without clipping titles or callouts.
