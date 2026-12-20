:type: log
:date: 26.354-102000
:author: phi ARCHITECT
:categories: methodology, scriptorium, cad-vectors, architecture, webgl2
:tags: semantic-vectors, scriptorium, artifacts, redlining, vertical-stacking, bookcases, fabrica
:featured_image: _static/scriptorium/proofs/06-a6_proof.png
:featured_image_alt: Double-scale Basic Plan Layout 06-A6 calibrated with polycentric regulating rays, concrete H-columns, and brick veneer semantic vectors
:excerpt: Documenting the repeatable 7-stage Semantic Vector Capture workflow developed on Alvar Aalto's Mount Angel Abbey Library — partitioning 47 archival sheets into 327 artifacts, 2,848 typed vectors, 294 WorkFacts, 155 3D spatial planes, human-in-the-loop redlining, and 128 scan-locked bookcase centerlines.

=============================================================================================
Semantic Vector Capture: A Repeatable 7-Stage Process from Archival Ink to 3D Artifact Space
=============================================================================================

.. rubric:: Discovery Before Solid Modeling — Turning 47 Archival Sheets into Verified Spatial Truth

If we can extract exact, vertically plumb, semantically typed geometry from Alvar Aalto's polycentric Mount Angel Abbey Library — with its radiating working points, canted H-columns, stepped retaining walls, and curved daylight scoop — we can apply the same workflow to any building. Rather than patching an existing 3D model built from early assumptions, we inverted the pipeline: **capture and verify the drawings first** inside an interactive Architectural Scriptorium, then grow the next parametric model strictly outward from verified ink.

1. Stage 1 · Sheet Segmentation & Scale Recognition (``47`` Sheets → ``327`` Artifacts)
----------------------------------------------------------------------------------------

Every physical drawing sheet mixes multiple composed views at different architectural scales (plans at ``1/8" = 1'-0"``, the double-scale layout plan at ``1/4" = 1'-0"``, enlarged jamb details at ``1-1/2" = 1'-0"``, schedules and notes at ``N.T.S.``). Each extracted view becomes a first-class **Artifact** in ``drawings/sheets/<id>.json`` with its own pixel crop (``bbox_px``), ``scale_label``, ``view_type``, ``origin_px``, ``parent_refs``, and calibration status:

- **``47`` archival sheets** across three drawing series: **``26`` A-Series** (architectural), **``3`` F-Series** (stack layouts), and **``18`` S-Series** (structural).
- **``327`` segmented artifacts** (``167`` traced, ``160`` segmented, ``126`` scale-calibrated) with **``293``** zoomed ``2×`` verification detail crops rendered directly from the source scans.
- Multi-detail sheets such as ``45-s14`` (column horizontal cuts across Roof, Level 3, Level 2, Level 1, plus vertical spine section ``F/S14``) are atomized into independent per-level artifacts rather than treated as one flat bounding box.

2. Stage 2 · Master Datum Anchoring & Plumb Vertical Stacking (``06-a6`` First)
-------------------------------------------------------------------------------

Because every floor plan, reflected ceiling plan (RCP), stack plan, and structural framing plan describes the same physical structure, we lock the double-scale **Basic Plan Layout (``06-a6``)** first using anisotropic least-squares calibration (``fit_wp_calibration`` in ``src/phiarchitect/mountangel/scriptorium/cad.py``) and project every other plan onto the same canonical coordinate table (``VERTICAL_STACK`` in ``src/phiarchitect/mountangel/scriptorium/datum.py``).

- **Zero hand-copied coordinates**: shared walls, elevator shaft, switchback stairs, inner well piers, H-columns, and round columns emit from one shared Python datum across all 11 plan sheets (``06-a6``, ``05-a5``, ``04-a4``, ``03-a3``, ``29-f1``, ``30-f2``, ``31-f3``, ``33-s2``–``36-s5``).
- **Automated plumb audit**: ``scripts/audit_vertical_stacking.py`` verifies **``84`` cross-sheet checks** with **``0`` failures** and **``0.00042 ft``** maximum drift.

.. container:: ma-pair-grid

   .. figure:: /_static/scriptorium/proofs/06-a6_proof.png
      :alt: Double-scale Basic Plan Layout 06-A6 calibrated proof

      **Master Datum (``06-a6`` · ``1/4" = 1'-0"``)**: Double-scale layout calibrated to polycentric regulating rays, H-column concrete cores, ``5"`` brick veneer U-wraps, and enlarged jamb details ``1/A6``–``3/A6``.

   .. figure:: /_static/scriptorium/proofs/vertical_stack_audit.png
      :alt: Vertical stacking plumb overlay across A-series, F-series, and S-series plans

      **Vertical Stack Audit**: Plumb alignment overlay across all master floor, RCP, stack, and framing plans — ``84`` checks, ``0`` failures, ``0.00042 ft`` max drift.

3. Stage 3 · Typed Semantic Vectors, Material Bindings & Overhead Coordination
------------------------------------------------------------------------------

Lines are never captured as anonymous strokes. Every traced vector is stored as a ``SemanticPrimitive`` with an architectural ``kind`` (e.g., ``structural_wall``, ``h_column``, ``column_round``, ``overhead_line``, ``millwork_outline``, ``regulating_ray``, ``working_point``, ``section_cut``), an ``ingetrazo`` CAD layer, and a ``fabrica`` material binding:

- **Composite assemblies separated in ink**: structural poured-concrete cores (``concrete_board_formed``) are traced separately from ``5"`` buff-brick veneer U-wraps (``4"`` brick + ``1"`` cavity, ``brick_fired_clay``), preserving true face-of-concrete vs. face-of-brick datums.
- **Overhead / RCP coordination**: dashed overhead projections on floor plans are locked identically to their reflected ceiling plans (``A3↔A8``, ``A4↔A9``, ``A5↔A10``) so skylight openings, daylight scoop headers, and slab extents above never drift.
- **Purging legacy assumptions**: unverified geometry inherited from the earlier model (guessed skylights, roof fans, framing joists, and cantilever steel purlins) was stripped wherever the archival scan disagreed, then replaced with ink-verified vectors.
- **Verified corpus**: **``2,848`` semantic primitives**, **``294`` atomic ``WorkFacts``** (``211`` ``verified_ink`` + ``83`` ``cross_checked``), and **``91`` exported ``fabrica_parameters.json`` entries**.

.. container:: ma-pair-grid

   .. figure:: /_static/scriptorium/proofs/34-s3_proof.png
      :alt: Structural framing plan 34-S3 calibrated proof

      **Structural Framing (``34-S3``)**: Level 2 framing plan locked to canonical working points and scan-verified radial/parallel girder orientations.

   .. figure:: /_static/scriptorium/proofs/45-s14_proof.png
      :alt: Atomized H-column section cuts across Sheet 45-S14

      **Atomized Column Cuts (``45-S14``)**: Each H-column horizontal cut (Roof, L3, L2, L1) and vertical spine section ``F/S14`` captured as its own calibrated artifact.

4. Stage 4 · Review Workbench & Closed-Loop Human Redlining
-----------------------------------------------------------

Automated tracing is only half the story; architectural judgment closes the loop. The **2D Scriptorium Workbench** (`scriptorium-viewer.html <../../scriptorium-viewer.html>`_) serves as the review cockpit with live repository sync (``scripts/serve_scriptorium.py`` → ``drawings/user_traces.json``):

- **Decluttered review controls**: material filters, CAD layer toggles, and display switches live inside compact **``Display ▾``** and **``Filters ▾``** popovers so the scan stays unobstructed.
- **Direct vector inspection**: clicking any vector scrolls the sidebar list to its record and opens a floating detail popup showing ``kind``, layer, material, dimensions, and archival notes (with hollow-polygon stroke hit-testing so interior geometry remains clickable).
- **Redline advice & follow-up lifecycle**: reviewers can draw lines, polygons, circles, freehand marks, callouts, plus dedicated **``2:Crop``** and **``3:Position``** advice tools. After each agent fix, redlines move from **``open``** to **``addressed``** (rendered as emerald ``[CHECK]`` overlays with sidebar ``✓N`` / ``!N`` badges) until the reviewer clicks **``✓ Confirm & Remove``** (archiving to ``resolved_history``) or **``↺ Reopen``**.

5. Stage 5 · 3D Artifact Space (Spatial Assembly Without the Old Model)
-----------------------------------------------------------------------

Calibrated artifacts are projected directly into true 3D coordinates via ``scripts/apply_world_frames.py`` and displayed inside **3D Artifact Space** (`scriptorium-3d.html <../../scriptorium-3d.html>`_) — intentionally excluding the old 3D model so every discrepancy stands out cleanly:

- **``155`` 3D-placed artifacts** spanning stacked floor plans, reflected ceiling plans, exterior elevations, building sections ``A-A`` / ``B-B``, steel framing details, and enlarged wall/column cuts.
- **Perpendicular framing & section cuts**: click any artifact to snap the camera perpendicular to its drawing plane (``P``), toggle **Off / Half-Space / Slice ±2 m** section cuts (``X``), highlight spatial **``Neighbors``**, switch Bay 1–4 cut planes, or check distances directly with the interactive **Tape Measure (``M``)**.

6. Stage 6 · Centerline-First Parametric Capture (Bookcases Case Study)
-----------------------------------------------------------------------

Some building systems are better captured as minimal **generative spines** than dense filled outlines. On the dedicated stack layout plans — ``31-f3`` (Level 1), ``29-f1`` (Level 2), and ``30-f2`` (Level 3) — each bookcase range is stored as a single open 2-point centerline ``(p0_ft, p1_ft)`` inside ``BOOKCASE_CENTERLINES`` (``src/phiarchitect/mountangel/scriptorium/datum.py``), snapped to Aalto's ``3'-0"`` bay module (``BOOKCASE_MODULE_FT = 3.0``) with a ``bookcase_centerline_params()`` helper matching ``add_aalto_bookcase_ft`` directly:

- **``31-f3`` · Level 1 (Add Alternate)**: **``40`` ranges** — ``12`` inner radial + ``28`` outer ranges (**``199``** double-faced ``3'-0"`` units).
- **``29-f1`` · Level 2**: **``50`` ranges** — ``8`` inner radial + ``2`` inner ``2u`` wall stacks + ``11`` middle ``4u`` ranges + ``29`` outer ranges (**``228``** double-faced units vs. Aalto's ``229`` schedule, plus ``4`` single-faced units).
- **``30-f2`` · Level 3**: **``38`` ranges** — ``25`` main/Bay-4-inner ranges + ``5`` Bay-4 outer ranges + ``1`` SE Periodical Lounge wall stack (``14u = 42'-0"``) + ``7`` Rare Book Vault ranges (**``219``** double-faced + ``22`` single-faced units).

Edge-profile fitting against the calibrated scans resolved the Bay 4 transition (where rightmost ranges leave pure ``WP #3A`` polar rays and run parallel to the SE diagonal wall) while cutting plan clutter to clean ``L-FURN-STACK`` centerlines.

.. container:: ma-pair-grid

   .. figure:: /_static/scriptorium/proofs/29-f1_proof.png
      :alt: Level 2 stack layout 29-F1 with 50 scan-locked bookcase centerlines

      **Level 2 Stacks (``29-F1``)**: ``50`` open 2-point centerlines across inner, middle, and outer rings — every range centered down the archival ink.

   .. figure:: /_static/scriptorium/proofs/30-f2_proof.png
      :alt: Level 3 stack layout 30-F2 with 38 scan-locked bookcase centerlines

      **Level 3 Stacks (``30-F2``)**: ``38`` open centerlines spanning the reading room fan, Bay 4 outer ranges, SE Periodical Lounge wall stack, and Rare Book Vault.

7. Stage 7 · Deterministic Verification Pipeline & Live Archive
---------------------------------------------------------------

Every update runs through one reproducible chain of single-purpose scripts before committing:

1. **Generate traces**: ``scripts/trace_core_plans.py`` & ``scripts/trace_scriptorium_complete.py`` (pure Python builders backed by ``scriptorium.cad`` & ``scriptorium.datum``).
2. **Anchor in 3D**: ``scripts/apply_world_frames.py`` (``155`` spatial planes across ``41`` sheets).
3. **Render proofs & detail crops**: ``scripts/render_scriptorium_proof.py`` & ``scripts/render_detail_cards.py --zoom 2.0`` (visually inspected before commit).
4. **Export web bundle & gallery**: ``scripts/export_scriptorium_bundle.py`` & ``scripts/build_scriptorium_gallery.py``.
5. **Audit & test**: ``scripts/audit_vertical_stacking.py`` (``84`` checks, ``0`` failures), ``scripts/audit_scriptorium.py`` (``75`` ``AaltoGeometry`` checks, ``0`` discrepancies), ``pytest tests/test_scriptorium.py`` (``21 passed``), ``ruff check``, and ``publish build`` (``0 warnings``).

Explore the live Scriptorium directly:

- **2D Scriptorium Workbench & Redlining**: `scriptorium-viewer.html <../../scriptorium-viewer.html>`_
- **3D Artifact Space (Vectors & Scans Only)**: `scriptorium-3d.html <../../scriptorium-3d.html>`_
- **Full 47-Sheet Proof Gallery**: :doc:`/gallery/scriptorium`
