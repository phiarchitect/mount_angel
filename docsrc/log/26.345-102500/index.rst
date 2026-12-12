:type: log
:date: 26.345-102500
:author: phi ARCHITECT
:categories: forensics, structural-engineering, photography, cycles, webgl2
:tags: photo-match, calibrator, blender, cycles, rcp, structural-steel, medwadowski, h-columns, slatted-drum
:featured_image: _static/renders/photo_match_12shot_calibration.jpg
:featured_image_alt: Twelve-shot Photo vs. Blender 5.2 Cycles Broad-Site calibration sheet comparing archival and 2026 site photography against OptiX 80 spp renders
:excerpt: Launching the interactive WebGL2 Photo-Match Calibrator Studio driven by one canonical live shot manifest, rendering all 12 calibrated shots in Blender 5.2 Cycles Broad-Site OptiX on NVIDIA L4, and completing Phase 1 of the Medwadowski structural and Reflected Ceiling Plan forensic audit.

========================================================================================
Interactive 12-Shot Photo-Match Calibrator & Phase 1 Structural / RCP Forensic Audit
========================================================================================

.. rubric:: From Guesswork Sliders to One Canonical Truth — 12 Blender 5.2 Cycles Broad-Site Photo Matches & Phase 1 Structural Audit

Two foundational verification milestones converged today as **Phase 3 (Structural Analysis & *Bones of Light*)** opens: an interactive browser-based **Photo-Match Calibrator Studio** whose canonical cameras now drive full **Blender 5.2.2 LTS Cycles (`broad_lidar`, OptiX)** renders across all 12 stations, paired with a complete cross-sheet validation of **Alvar Aalto** and **Stefan J. Medwadowski's** working drawings against November 20, 2026 site photography.

1. Interactive Calibrator & 12-Shot Blender 5.2 Cycles Render Run (``photo_match_shots.json``)
----------------------------------------------------------------------------------------------

Instead of maintaining separate coordinates between WebGL2 inspection, local Cycles verification, and remote Colab L4 renders, all three now read from one live canonical manifest (``docsrc/_extra/photo_match_shots.json``) inside the `Photo-Match Calibrator Studio <../../photo-match-calibrator.html>`_, and every comparison mode (**Swipe, Onion Skin, Flip, Side-by-Side**) is restored in :doc:`/gallery/photo-compare`:

- **12 Calibrated Shots + Custom Photo Upload**: Pairs all **7 archival photographs (`01, 02, 03, 05, 06, 07, 08`)** with **5 EXIF-stripped November 20, 2026 site-visit shots (`CD-13, CD-10, ST-12, EX-10, AU-01`)** captured on a ``Galaxy S25 FE`` (``23 mm`` eq / ``1600×901``).
- **2-Way Uncached Live Sync**: Loads ``overlays/library_3d_scene.json`` with ``no-store`` cache headers when embedded and invalidates stale ``localStorage`` overrides by shot hash, guaranteeing photo-match alignments always run against the latest rebuilt 3D geometry.
- **Blender 5.2 Cycles Broad-Site OptiX Parity (`315.1 s` NVIDIA L4)**: All 12 calibrated poses (`--site-mode broad_lidar`, ``80 spp``, ``transparent_max_bounces=256``, ``1,039`` Approach D hero trees, ``22,523`` procedural book clusters, per-shot ``AgX - Medium High Contrast`` exposure and white balance ``5000–6500 K``) rendered on Colab NVIDIA L4 in ``315.1 s`` total (``12.1–17.6 s/shot`` warm; ``render_manifest.json``).

.. figure:: /_static/renders/photo_match_12shot_calibration.jpg
   :alt: Twelve-shot Photograph vs. Blender 5.2 Cycles Broad-Site OptiX 80 spp contact sheet
   :align: center

   Full 12-shot comparison sheet (**Reference Photograph** left vs. **Blender 5.2.2 LTS Cycles Broad-Site 80 spp** right) across archival Stations ``01–08`` and November 20, 2026 field-survey Stations ``CD-13``, ``CD-10``, ``ST-12``, ``EX-10``, and ``AU-01``. Inspect every pair interactively in :doc:`/gallery/photo-compare`.

.. container:: ma-pair-grid

   .. figure:: /_static/renders/photo_match_01.png
      :alt: Blender 5.2 Cycles Broad-Site Shot 01 aerial view over Campus Quad and Willamette bluff

      **Shot 01 (`1600×1040`, `-1.40 EV`):** Broad-Site LiDAR bluff, 1,039 hero trees, Campus Quad & 110-ft Bell Tower alignment.

   .. figure:: /_static/renders/photo_match_03.png
      :alt: Blender 5.2 Cycles Shot 03 inside Level 3 throat looking toward slatted drum and Director's Office

      **Shot 03 (`1600×800`, `+0.65 EV`):** Slatted hemlock drum cove & Director's Office glass reflection exposing Sheet ``10-a10`` (``R = 22'-0"``).

   .. figure:: /_static/renders/photo_match_06.png
      :alt: Blender 5.2 Cycles Shot 06 upward from Mezzanine to Peninsula rail, North Scoop vault, and drum

      **Shot 06 (`1600×800`, `+0.55 EV`):** Mezzanine upward path-traced view across ``52.4°`` North Daylight Scoop and two-zone slatted drum.

   .. figure:: /_static/renders/photo_match_cd13.png
      :alt: Blender 5.2 Cycles Shot CD-13 looking across the Control Desk horseshoe toward the Reading Room

      **Shot CD-13 (`1600×900`, `+0.50 EV`, `5600 K`):** November 2026 field-survey alignment across the Control Desk horseshoe & 8× book stacks.

2. Phase 1 Structural & Reflected Ceiling Plan Audit (`04_structural_system_and_details.md`)
--------------------------------------------------------------------------------------------

Overlaying the live calibrated cameras onto photography immediately exposed key tectonic discrepancies verified directly against the 1967–1968 drawing set (`references/drawings_dossier/04_structural_system_and_details.md`) and cataloged across eight cropped section details (`references/structural_details/details_manifest.json`):

.. figure:: /_static/renders/structural_details_contact_sheet.jpg
   :alt: Eight structural and architectural detail crops mapped to canonical WP #3 3D coordinates

   Mapped section detail contact sheet generated by ``scripts/extract_section_details.py`` linking Sheets ``36-s5``, ``37-s6``, ``45-s14``, ``47-s16``, ``48-s17``, and ``49-s18`` directly to ``WP #3`` 3D anchors and site photos.

Key Model Fixes & As-Built Confirmations Ready for Phase 2 Implementation
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

- **Slatted Wood Ceiling Drum Radius (`10-a10` vs. Shot `03`)**: Calibrating Shot `03` (`control_glass_wide.jpg`) revealed the slatted wood ceiling ending `~3.8–4.5 ft` short of the East Diagonal glazed partition. Sheet **`10-a10`** (*Reflected Ceiling Plan Level #3*, Details `4, 10, 12, 18`) confirms **`RADIUS TO WP #3 = 22'-0"`** centered at **`WP #3 (0,0)`** with a `4'-1"` overhang sweeping right past `Door #322` over `Circ. Librarian #322`.
- **Level 2 Solid-Faced H-Columns (`45-s14` Row 3 vs. `ST-12`)**: Row 3 specifies `~8'-0"` inner concrete legs closed flush with white plaster along the enclosed Level 2 frosted-glass study cubicle corridor (`04-a4`), contrasting with Level 3's open reading alcoves.
- **Hidden ASTM A36 Roof Steel Superstructure (`36-s5`, `47-s16`, `48-s17`)**: Mapped `24WF68` radial girders, `16WF36` transfer saddles (`D/S16`) on paired `18"Ø` columns, inner `24WF68` ring (`F/S17`), `8WF17` eave rafters (`G/S17`), curved `L3×3×5/16` (`R = 7'-8 5/8"`) skylight monitor trusses (`D/S17`), five `21WF68` clear-span Auditorium girders (`AUD_S5`), and `4I7.7` conical oculus trimmers (`A7/S16`), plus stripping erroneous `as_concrete` flags from steel roof shells.
- **Entry Canopy & Pergola Structure (`49-s18`, `28-a27` vs. `EX-10..13`)**: Reconciled the `2×2` (`17'-0" × 16'-6"`) `5"Ø` pipe-column canopy grid (`8C18.75` girders, `10C15.3` fascia, fine `~14`-bay egg-crate soffit) and pure welded cruciform pergola posts.
- **Caissons, Control Desk & Interior Evolution (`37-s6`, `27-a26`, `29-f1`–`31-f3`)**: Mapped downhill belled caissons and `150 psf` radial concrete framing (`SUB_S2S4`), Stair `#3` (`23-a23`) labeling correction, narrow `5-WP` Control Desk South Nose (`~9'-2"` vs. `~15'-7"`), L2 slate-grey downlight stack canopies (`ST-10/16`), and Auditorium slatted wood canopy + flared SE stage reflector shell (`AU-01`).
