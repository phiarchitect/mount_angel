:type: log
:date: 26.346-123000
:author: phi ARCHITECT
:categories: film, structural-engineering, cycles, publishing, webgl2
:tags: youtube, playlist, cross-sections, drawing-overlays, structural-steel, concrete, photo-match, v2.1
:featured_image: _static/renders/sections/sec_01_aa_arch.png
:featured_image_alt: Blender 5.2 Cycles longitudinal Section A-A cut through Alvar Aalto's Mount Angel Abbey Library
:excerpt: Release v2.1.0 — Public launch hub uniting the 5-film QHD YouTube series & playlist, 6 Blender 5.2 Cycles architectural & structural cross-sections, 15 registered Aalto/Medwadowski drawing overlays with HLR elevations, refreshed 12-shot Cycles photo matches, and the 5-mode Concrete/Steel WebGL2 3D Explorer.

========================================================================================
Release v2.1.0: Drawings vs. Model, Cycles Cross-Sections & Public 5-Film Series Hub
========================================================================================

.. rubric:: Opening the Archive — Website, Open-Source Repo, and Five QHD Films Ready to Explore

With **Release v2.1.0**, the Mount Angel Abbey Library digital reconstruction is ready for wide sharing across three connected doors: the interactive web archive (`phiarchitect.github.io/mount_angel <https://phiarchitect.github.io/mount_angel/>`_), the open-source Python/IngeTrazo codebase (`github.com/phiarchitect/mount_angel <https://github.com/phiarchitect/mount_angel>`_), and the complete five-film **2560×1440 QHD YouTube series**.

1. Watch the 5-Film QHD YouTube Series & Playlist
-------------------------------------------------

.. figure:: /_static/renders/flagship_v2_hero.jpg
   :alt: North Fan Facade and 110-foot Abbey Bell Tower in Blender 5.2 Cycles
   :target: https://youtu.be/suuugY6VWkE
   :align: center

   **Mount Angel Abbey Library: Unfolding Light & Craft (Phase 2 Broad-Site)** — path-traced across the ``1 m`` DOGAMI LiDAR hilltop and ``29`` Abbey campus buildings (`Watch Flagship Film ↗ <https://youtu.be/suuugY6VWkE>`_).

Browse all five native ``2560×1440`` QHD films in sequence inside the **`Mount Angel Abbey Library — Alvar Aalto (1970)`** playlist (`youtube.com/playlist?list=PLayuoVMxHBKg <https://www.youtube.com/playlist?list=PLayuoVMxHBKg>`_):

1. **Mount Angel Abbey Library: Unfolding Light & Craft (Phase 2 Broad-Site) | Alvar Aalto (1970)** (`4m 24s`, ``7,920`` QHD frames, Dawn Abbey Bells & English ``.srt`` transcript) — `https://youtu.be/suuugY6VWkE <https://youtu.be/suuugY6VWkE>`_
2. **Building Architecture From Code | Making Of** (`5m 06s`, ``15`` technical chapters & English ``.srt`` transcript) — `https://youtu.be/C6iBJJkGxqQ <https://youtu.be/C6iBJJkGxqQ>`_
3. **Summer Solstice: 24 Hours of Light** (`Jun 21`, `53s`, 1 minute per frame at ``45.06° N``) — `https://youtu.be/dLhKemSDCCw <https://youtu.be/dLhKemSDCCw>`_
4. **Winter Solstice: 24 Hours of Light** (`Dec 21`, `53s`, low ``+21.5°`` midday arc to 9 PM lights-out) — `https://youtu.be/bVKVGaQIJls <https://youtu.be/bVKVGaQIJls>`_
5. **12 Commits to Reality | Evolving Through Git** (`1m 25s`, git snapshot archaeology across the repository's history) — `https://youtu.be/M5CRpGcLwO0 <https://youtu.be/M5CRpGcLwO0>`_

2. Six Blender 5.2 Cycles Cross-Sections & Mid-Level / Mezzanine Structure
--------------------------------------------------------------------------

To make Dr. Stefan J. Medwadowski's concealed structural skeleton and the interior spatial sequence immediately legible alongside the 1967–1968 blueprints, six ``1920×1080`` Blender 5.2 Cycles section cuts (`80 spp`, OptiX) are now embedded in :doc:`/gallery/drawing-compare` with pixel-locked interactive wipe sliders:

.. container:: ma-pair-grid

   .. figure:: /_static/renders/sections/sec_01_aa_arch.png
      :alt: Section A-A Full Architectural Sealed-Envelope Cut in Blender 5.2 Cycles

      **Section A-A (Architectural Cut)**: Sealed-envelope cut looking West from Level 1 belled caissons up through Mezzanine, Control Well, North Daylight Scoop, and South Entry marquee.

   .. figure:: /_static/renders/sections/sec_02_aa_structure.png
      :alt: Section A-A Concrete vs Steel Structural Cut in Blender 5.2 Cycles

      **Section A-A (Concrete + Steel)**: Pixel-locked twin isolating cast-in-place concrete piers and radial girders (slate-blue) beneath ASTM A36 roof steel (`5b_Structural_Steel_Frame`, orange).

   .. figure:: /_static/renders/sections/sec_05_l2_mezz_concrete.png
      :alt: Mid-Level Level 2 and Mezzanine Pure Concrete Structure Isometric

      **Mid-Level & Mezzanine (Pure Concrete)**: Horizontal slice at ``Z = -0.45 m`` exposing Level 2 H-piers, radial transfer beams, round columns, Reading Well drum, and cantilevered Mezzanine deck.

   .. figure:: /_static/renders/sections/sec_06_l2_mezz_full_cut.png
      :alt: Mid-Level Level 2 and Mezzanine Full Architectural Cutaway

      **Mid-Level & Mezzanine (Architectural Cutaway)**: Matching interior slice showing radial carrels, 6-shelf stacks, perimeter light wells, and brick hillside terrace.

Open :doc:`/gallery/drawing-compare` to drag the Section A-A and Mid-Level Swipe handles interactively and inspect **Section B-B (`Y = -26'-5"`)** and the **Reading Well, Mezzanine & Daylight Scoop Section-Perspective (`Y = +5.20 m`)**.

3. Interactive Drawing Overlays, 12-Shot Photo Matches & 5-Mode ``[S]`` 3D Explorer
-----------------------------------------------------------------------------------

- **Drawings vs. Model Overlay Lab (`15` Registered Sheets)**: Cropped individual viewports for multi-drawing sheets (`11-a11_east/west`, `12-a12_south/north`, `13-a13_aa/bb`), vectorized NumPy Z-buffered Hidden-Line Removal (HLR) on all four exterior elevations, per-card ``1×–6×`` pan & zoom keeping archival scans and SVG vectors pixel-locked, and S-series sheets (`33-s2`–`36-s5`) defaulting to clean **Concrete Only** / **Concrete + Steel** layers (:doc:`/gallery/drawing-compare`).
- **5-Mode Structural Inspector in WebGL2**: Press **`S`** inside `Interactive 3D <../../library-3d.html>`_ to cycle **Off → Hybrid → Concrete + Steel → Concrete Only → Steel Only** paired with 4 exterior orthographic elevation presets and the 8-sheet **Structural Details** inspector.
- **Refreshed 12-Shot Cycles Photo Matches & Calibrator Studio**: Resolved all three steel roof clashes (`unpaired = 0` across ``352,825`` faces), repositioned Shot ``05`` clear of the West bookcase, calibrated overcast daylight scoop diffusion (`4800–5100 K`), and unified WebGL2 ↔ Cycles poses in `Photo-Match Calibrator Studio <../../photo-match-calibrator.html>`_ and :doc:`/gallery/photo-compare`.

4. Explore Live & Open Source
-----------------------------

- **Project Website**: `https://phiarchitect.github.io/mount_angel/ <https://phiarchitect.github.io/mount_angel/>`_
- **GitHub Repository**: `https://github.com/phiarchitect/mount_angel <https://github.com/phiarchitect/mount_angel>`_
- **Interactive WebGL2 3D Model**: `library-3d.html <../../library-3d.html>`_ · **Broad-Site 1 m LiDAR 3D**: `broad-site-3d.html <../../broad-site-3d.html>`_
- **Drawings vs. Model & Cycles Sections**: :doc:`/gallery/drawing-compare` · **Photo-Match Lab**: :doc:`/gallery/photo-compare` · **Calibrator Studio**: `photo-match-calibrator.html <../../photo-match-calibrator.html>`_
- **Git Evolution Scrubber**: `evolution.html <../../evolution.html>`_ · **Printable Visitor Guide**: `visitor-guide.html <../../visitor-guide.html>`_
