:type: log
:date: 26.314-120000
:author: phi ARCHITECT
:categories: geometry, blueprints, vectors
:tags: aalto, working-points, polycentric, overlays, h-columns, registration
:featured_image: _static/overlays/proofs/proof_sheet_05.png
:featured_image_alt: Sub-pixel registered dark-blueprint vector proof on Sheet 05 Level 3 Floor Plan
:excerpt: Why pixel-tracing 700-pixel scans failed and how locking Alvar Aalto's polycentric working points (WP #3, WP #2, WP #3A) into one parametric Python kernel registered seven archival sheets to 0.68–1.21 px RMS.

===================================================================
Constructive Geometry & Cracking Aalto's Polycentric Working Points
===================================================================

.. rubric:: From 700-Pixel Archival Scans to a Single Mathematical Source of Truth

When we began rebuilding Alvar Aalto's **Mount Angel Abbey Library (1970)** from scanned archival blueprints (``1140 × 700 px``), naive pixel-tracing broke down immediately. Paper shrinkage, scan skew, and thick ink lines at 1:100 scale hide errors of 6–18 inches between floors — errors that compound into non-vertical columns, misaligned stairwells, and leaking 3D meshes.

Switching to **constructive geometry** unlocked the entire building. Instead of tracing bitmaps, we transcribed Aalto's architectural dimensions and angular callouts into a single canonical coordinate engine (``phiarchitect.mountangel.vectors``), then solved exact affine transforms projecting those pure mathematical coordinates onto seven archival sheets (``03-a3``, ``04-a4``, ``05-a5``, ``06-a6``, ``07-a7``, ``13-a13``, ``35-s4``) at **0.68–1.21 px RMS** accuracy.

The Three Polycentric Working Points
------------------------------------

Archival Sheet ``06-a6`` (*Basic Plan Layout*) reveals why the fan feels effortlessly organic rather than mechanically radial: Aalto did not use a single center. He used **three coordinated working points** anchored to Level 3 Finished Floor (``EL. +128'-6" = 0'-0"``):

.. list-table::
   :header-rows: 1
   :widths: 18 28 54

   * - Hub
     - Canonical Coordinate (ft)
     - Structural & Architectural Role
   * - **WP #3**
     - ``(0'-0", 0'-0")`` on Grid Line 6
     - Primary convergence hub of internal structural **Rays B, C, D** (``137.0°``, ``99.4°``, ``64.5°``), paired twin columns ``Pair_B/C/D``, and all three perimeter H-Column legs.
   * - **WP #2**
     - ``(+2'-10", -5'-3")``
     - Shifted south-east hub governing outer flank boundary **Rays A** (``168.3°``) and **E** (``40.3°``), giving the West and East walls their subtle non-concentric taper.
   * - **WP #3A**
     - ``(+1'-7 3/8", +3'-4 5/8")`` (``3'-9"`` along Ray D)
     - Concentric center of the ``R = 31'-10"`` sunken Mezzanine Reading Well, ``R = 32'-0"`` Well-Column arc, ``R = 44'-1"`` Level 3 reading workbench, and the sweeping **North Daylight Scoop**.

.. container:: ma-pair-grid

   .. figure:: /_static/overlays/proofs/proof_sheet_06.png
      :alt: Dark-blueprint calibrated vector proof on Sheet 06 Basic Plan Layout

      Sheet ``06-a6`` calibrated vector proof locking ``WP #3``, ``WP #2``, ``WP #3A``, and Rays A–E.

   .. figure:: /_static/overlays/proofs/proof_sheet_13.png
      :alt: Dark-blueprint calibrated vector proof on Sheet 13 Section A-A and Section B-B

      Sheet ``13-a13`` calibrated section proof establishing exact floor, parapet, and roof datums.

Exact Vertical Floor & Roof Datums
----------------------------------

Cross-checking Section ``A–A`` (``13-a13``), structural framing sheets (``S2–S5``), and interior photographs locked every vertical datum in exact feet relative to Level 3:

- **Level 1**: ``-28'-6"`` (``-8.687 m``)
- **Level 2**: ``-14'-0"`` (``-4.267 m``)
- **Mezzanine Gallery**: ``-5'-4"`` (``-1.626 m``), with ``1'-0"`` concrete slab and ``4"`` Level 3 drop lip
- **Level 3 Reading Room**: ``0'-0"`` (``EL. +128'-6"``) · **South Entry Lobby**: ``+1'-4"`` (3 risers)
- **South Wing Roof**: ``+13'-8"`` · **Main Fan Roof**: ``+15'-3" .. +16'-2"`` · **Auditorium Roof**: ``+17'-10"`` · **North Daylight Scoop Peak**: ``+21'-4"``

Perimeter H-Columns & the Secret Mt. Hood Window
------------------------------------------------

Along the faceted north curtain wall, three irregular cast-in-place reinforced concrete **H-Columns** (``B``, ``C``, ``D``, clad in buff brick on exterior fins) turn ``90°`` relative to the radial rays to absorb lateral thrust while shaping exterior clerestory bays. Along **Ray D**, Aalto carved an eye-level panoramic aperture framing **Mount Hood** directly across the Willamette Valley — the exact view Fr. Barnabas promised the Abbey community in his 1966 Helsinki Report (:doc:`/gallery/journey`).

Browse all 7 dark-blueprint proofs, 7 measuring grids, and all 47 original drawing sheets in :doc:`/gallery/blueprints`.
