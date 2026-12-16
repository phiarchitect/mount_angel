:type: log
:date: 26.349-163500
:author: phi ARCHITECT
:categories: film, structural-engineering, cycles, concrete-formwork, webgl2
:tags: bones-of-light, formwork, structural-steel, caissons, cycles, runpod, v2.2
:featured_image: _static/renders/bones_of_light_hero.jpg
:featured_image_alt: Bones of Light — Alvar Aalto's Mount Angel Abbey Library shored timber formwork, steel frame, and S-series structural blueprint overlay
:excerpt: Release v2.2.0 — Episode 6 QHD film Bones of Light (youtu.be/ebMfOTUhJOk) ordered ahead of the solstice studies in PLayuoVMxHBKg, adding 12th layer 5c_Concrete_Formwork (624,326 total model faces), 72-segment smooth columns and skylight wells, Sheet 18-A18 section match, and centralized 4x RTX 4090 studio fleet rendering.

=========================================================================================
Release v2.2.0: Bones of Light (Episode 6) & Ground-Up Structural Formwork Reconstruction
=========================================================================================

.. rubric:: Showing How the Building Actually Goes Up — Shored Formwork, Monolithic Pours, Transfer Saddles & Steel Trusses

With **Release v2.2.0**, Episode 6 of the Mount Angel Abbey Library documentary series — ***Bones of Light*** — is live on YouTube (`youtu.be/ebMfOTUhJOk <https://youtu.be/ebMfOTUhJOk>`_) and placed at position ``2`` in the **`Mount Angel Abbey Library — Alvar Aalto (1970)`** playlist (`youtube.com/playlist?list=PLayuoVMxHBKg <https://www.youtube.com/playlist?list=PLayuoVMxHBKg>`_), directly before *Summer Solstice* and *Winter Solstice*.

1. Watch Episode 6: *Bones of Light* (``2560×1440`` QHD Cycles)
---------------------------------------------------------------

.. figure:: /_static/renders/bones_of_light_hero.jpg
   :alt: Bones of Light — Structural Formwork & Steel Frame of Mount Angel Abbey Library
   :target: https://youtu.be/ebMfOTUhJOk
   :align: center

   **Bones of Light | The Structural Frame of Alvar Aalto's Mount Angel Abbey Library** (`3m 38s`, ``218.000 s``, Blender 5.2.2 Cycles OptiX paired sheet-by-sheet with Stefan J. Medwadowski's S-series blueprints & English ``.srt`` captions — `Watch on YouTube ↗ <https://youtu.be/ebMfOTUhJOk>`_).

The six chapters trace construction strictly from basalt bedrock up to the copper roof:

1. **``0:00`` Chapter 1 · Caissons, Grade Beams & Retaining Base (`Sheet 37-S6`)**: Excavation into the north hillside, concrete retaining walls, belled caissons seated on basalt, and deep foundation grade beams.
2. **``0:36`` Chapter 2 · Shored Formwork & Monolithic Level 2 Pour (`Sheet 38-S7`)**: Timber shore posts dropped whole, diagonal cross-bracing, open girder and rib trough boxes (`G2.1–G2.4`), `U`-stirrup rebar cages, slab mats, and monolithic pour stripping.
3. **``1:16`` Chapter 3 · Bearing Walls, Mezzanine & Level 3 Ring Girder (`Detail N/S15`)**: Level 2 H-piers and columns rising flush to beam soffits alongside the curved reading well drum and cantilevered mezzanine deck.
4. **``1:52`` Chapter 4 · Steel Hand-Off, Radial ``24WF68`` Fan Girders & Ring (`Sheet 36-S5`)**: Full-member drop-in placement of the ``16WF36`` transfer saddles, radial ``24WF68`` fan girders, and four-facet polygonal inner ring.
5. **``2:28`` Chapter 5 · Lightscoop Cantilever, Auditorium Girders & Entry Canopy (`Details D/S17 & 49-S18`)**: Rolled ``R = 7'-8 5/8"`` curved scoop trusses resting cleanly on the structural steel header frame, five ``21WF68`` clear-span auditorium girders, and the ``5"Ø`` entry marquee.
6. **``3:08`` Chapter 6 · Copper Roof, Plaster Reflector Vault & Enclosure**: Final roof decking, standing-seam copper, acoustic plaster vaulting, and reading-room daylight enclosure.

2. 12-Layer Structural & Formwork Model Upgrades (``624,326`` Faces)
--------------------------------------------------------------------

Preparing *Bones of Light* drove major geometry, material, and animation upgrades across `ingetrazo_3d/` and `scripts/`:

- **12th Model Layer (`5c_Concrete_Formwork`)**: Added parametric timber shoring posts, cross-bracing, open beam troughs, `U`-stirrup steel rebar, and floor slab rebar mats cleanly isolated as its own WebGL2 and Cycles layer (`docsrc/_extra/overlays/scene/layers/5c_Concrete_Formwork.json`).
- **Structural Continuity Fixes**: Closed every pier-to-beam soffit gap, modeled mid-span tangential girders ``G2.1–G2.4``, eliminated East wall intersection glitches, replaced flat poché cuts with real solid material colors, and switched structural steel assembly to crisp whole-member drop-in motion matching real crane erection.
- **Smooth ``72``-Segment Round Geometry**: Upgraded cylindrical concrete columns and curved skylight wells to `72` segments for clean specular highlights in close-up Cycles pans.
- **Section-Match Sheet ``18-A18`` & Blueprint Crops**: Calibrated `section_match_scoop_18a18.png` directly onto the North Daylight Scoop section cut in `library-3d.html` and extracted `7` high-resolution structural detail crops (`references/structural_details/crops/`).

3. Complete 6-Film QHD YouTube Playlist (`PLayuoVMxHBKg`)
-----------------------------------------------------------

1. **Mount Angel Abbey Library: Unfolding Light & Craft (Phase 2 Broad-Site)** (`4m 24s`) — `youtu.be/suuugY6VWkE <https://youtu.be/suuugY6VWkE>`_
2. **Building Architecture From Code | Making Of** (`5m 06s`) — `youtu.be/C6iBJJkGxqQ <https://youtu.be/C6iBJJkGxqQ>`_
3. **Bones of Light | The Structural Frame of Alvar Aalto's Mount Angel Abbey Library** (`3m 38s`) — `youtu.be/ebMfOTUhJOk <https://youtu.be/ebMfOTUhJOk>`_
4. **Summer Solstice: 24 Hours of Light** (`53s`) — `youtu.be/dLhKemSDCCw <https://youtu.be/dLhKemSDCCw>`_
5. **Winter Solstice: 24 Hours of Light** (`53s`) — `youtu.be/bVKVGaQIJls <https://youtu.be/bVKVGaQIJls>`_
6. **12 Commits to Reality | Evolving Through Git** (`1m 25s`) — `youtu.be/M5CRpGcLwO0 <https://youtu.be/M5CRpGcLwO0>`_

4. Centralized 4× RTX 4090 Fleet Orchestration (`studio` ``v0.4.0``)
--------------------------------------------------------------------

Chapter rendering across ``6,540`` native QHD Cycles frames catalyzed moving multi-pod Runpod fleet management, GPU RT-core/surcharge guardrails, live markdown render dashboards, Colab automation, and streaming `16 MB` resumable YouTube uploads with ``@phiarchitect`` OAuth routing directly into `photon-platform/studio` (`v0.4.0`).
