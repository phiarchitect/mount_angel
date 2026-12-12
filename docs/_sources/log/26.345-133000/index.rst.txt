:type: log
:date: 26.345-133000
:author: phi ARCHITECT
:categories: structural-engineering, geometry, webgl2, forensics
:tags: structural-steel, astm-a36, 24wf68, caissons, h-columns, slatted-drum, entry-canopy, webgl2
:featured_image: _static/renders/structural_steel_skeleton.png
:featured_image_alt: SE orthographic skeleton isolating reinforced concrete substructure and metallic ASTM A36 roof steel frame
:excerpt: Phase 2 structural engineering release — constructing watertight 2-manifold ASTM A36 roof steel (5b_Structural_Steel_Frame), belled caissons and G2.x/G3.x girders, resolving the 10-a10 slatted drum, L2 H-column, 49-s18 canopy, and 27-a26 desk audit catches, and adding 3-state [S] structural inspection.

=============================================================================================
Phase 2 Structural Steel Frame, Substructure Reveals, Audit Fixes & 3-State [S] 3D Inspector
=============================================================================================

.. rubric:: Modeling Stefan J. Medwadowski's Hidden ASTM A36 Roof Superstructure at Zero Unpaired Edges (``unpaired = 0``)

Following Phase 1's cross-sheet audit (:doc:`/log/26.345-102500/index` and ``04_structural_system_and_details.md``), **Phase 2** promotes Mount Angel Abbey Library from an architectural surface model into a unified concrete-and-steel structural reconstruction (`ingetrazo_3d/mount_angel_library.igz`, ``11`` layers, ``351,229`` total faces).

1. New ASTM A36 Roof Steel Layer (``5b_Structural_Steel_Frame``)
----------------------------------------------------------------

Using new 2-manifold AISC extruded structural section builders in ``ingetrazo_3d/components/primitives.py`` (`add_wide_flange_beam_ft`, `add_steel_channel_ft`, `add_steel_angle_ft`, `add_steel_pipe_col_ft`), ``ingetrazo_3d/components/structural_steel.py`` populates ``5b_Structural_Steel_Frame`` (`7,764` faces, strict ``unpaired = 0``) inside the true architectural plenums above ``EL. +139'-10"``:

- **Detail ``D/S16`` Transfer Saddles (`47-s16`)**: Transverse ``16WF36`` beams + bearing cap plates bridging paired ``18"Ø`` concrete columns on Rays B, C, and D (`5'-4" c/c`, ``T.O. +13.31 ft``).
- **Fan Roof Radial Girders & Inner Ring (`36-s5`, `F/S17`, `G/S17`)**: Five continuous radial ``24WF68`` fan girders (`T.O. EL. +143'-9 3/8"`), 4-facet chordal ``24WF68`` inner ring (`R = 41'-4"` around ``WP #3A``), graduated ``16WF36`/`14B22`` purlins, raised ``+10"`` North perimeter ``21WF96`` edge beam, and sloped ``8WF17`` cantilevered eave rafters.
- **Curved Daylight Scoop Trusses & Headers (`D/S17`, `48-s17`)**: Nineteen radial trusses (`19.5°` ``L4×3×5/16`` upper chords, concave ``L3×3×5/16`` vault chords, ``6C10.5`` ties, ``52.4°`` ``L5×3×5/16`` glazing chords) paired with three ``18WF50`` header beams spanning ``Well_1/2/3`` to the inner ring.
- **Auditorium, South Wing & Entry Canopy (`AUD_S5`, `A7/S16`, `49-s18`)**: Five clear-span ``21WF68`` Auditorium girders (`~39'-6"` at `8'-0" o.c.`), South Wing ``16WF40`/`14B22`` joists framing fourteen ``4I7.7`` conical skylight trimmer boxes, and South Entry Canopy ``10C15.3`` fascia + ``8C18.75`` girders + ``8C8.5`` joists.

.. container:: ma-pair-grid

   .. figure:: /_static/renders/structural_steel_skeleton.png
      :alt: SE orthographic skeleton showing concrete piers and slabs beneath metallic steel-blue ASTM A36 roof frame

      **3-State ``[S]`` Skeleton View**: Concrete substructure and slabs rendered alongside metallic ASTM A36 roof steel (`5b_Structural_Steel_Frame`) with wall and roof finishes stripped.

   .. figure:: /_static/renders/structural_caissons_girders.png
      :alt: Substructure detail showing belled drilled concrete caissons and radial concrete floor girders under Level 1 and Level 2

      **Substructure & Caissons (``SUB/S2S4``)**: Belled drilled concrete caissons (`2'-0"` shaft / `4'-0"` bell), radial grade beams (`33-s2`, `37-s6`), and primary concrete floor girders (`G2.1–G2.9`, `G3.1–G3.12`).

2. High-Priority Model Validation Fixes & ``unpaired = 0`` Audit
------------------------------------------------------------------

Every discrepancy surfaced during our 12-shot photo-match calibration and sheet audit is now fixed in geometry:

- **Slatted Wood Ceiling Drum (`10-a10` vs. Shot ``03``)**: Re-centered on **`WP #3` `(0,0)`** with true **`R = 22'-0"`** outer radius (`4'-1"` radial overhang) and East sweep to `0°`, carrying the hemlock slats cleanly across the glazed office partition into ``Circ. Librarian #322``.
- **Level 2 Solid-Faced H-Columns (`45-s14` Row 3 vs. ``ST-12``)**: Extended inner legs and closed the inner pocket flush with `white_plaster` on Level 2 (`get_h_pier_polygons_ft(level=2)`) while keeping Level 3 open reading alcoves and `HPier_D`'s Mt. Hood window intact.
- **Entry Canopy (`49-s18`) & Cruciform Pergola Posts (`EX-10..13`)**: Replaced the marquee's front piers with Sheet `49-s18`'s **`2×2` (`17'-0" × 16'-6"`) `5"Ø` steel downspout pipe columns**, stripped center cylinders from flanking pergola posts so they read as pure welded cruciform steel + 4 timber staves, and removed false `concrete_struct` tags from steel-framed roof shells.
- **Control Desk Nose (`27-a26` vs. ``CD-13``) & ``_ldisc_v`` Manifold Closure**: Narrowed the Control Desk South Nose (`~9'-4"` overall width) for authentic entry clearance, fixed `SE Stair #3 (Sheet 23-a23)` comments, and closed missing bottom disc caps in `_ldisc_v` (`primitives.py`) — achieving **`unpaired = 0` across all 7 architectural and structural layers** (`283,460` faces verified via `audit_manifold.py`).

3. Interactive 3-State ``[S]`` Mode & 8-Sheet Detail Inspector
---------------------------------------------------------------

In the `Interactive 3D & Section Viewer <../../library-3d.html>`_, pressing **`S`** now cycles **Off → Hybrid Concrete+Steel → Pure Skeleton** (shading concrete formwork separately from ASTM A36 structural steel via dual `concrete_verts` + `steel_verts` WebGL2 buffer slices), alongside a live **Structural Details (8 Mapped Sheets)** sidebar opening the cropped 1967–1968 engineering drawings (`details_manifest.json`) synced directly to each camera station.
