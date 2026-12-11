:type: log
:date: 26.345-083500
:author: phi ARCHITECT
:categories: film, campus, cycles, publishing
:tags: broad-site, lidar, pbr, flagship-film, making-of, evolution, youtube, v2.0
:featured_image: _static/renders/flagship_v2_hero.jpg
:featured_image_alt: Wide QHD Blender 5.2 Cycles view of Alvar Aalto's Mount Angel Abbey Library North Fan Facade beside the 110-foot Abbey Bell Tower across the 1 m LiDAR site
:excerpt: Release v2.0.0 — anchoring Alvar Aalto's Mount Angel Abbey Library inside its 1 m DOGAMI LiDAR hilltop and 29-building campus, upgrading Cycles exterior PBR & procedural bookshelves, and publishing the complete 5-video public YouTube series with English transcripts.

=================================================================================
Release v2.0.0: Phase 2 Broad-Site LiDAR, Exterior PBR & 5-Video YouTube Series
=================================================================================

.. rubric:: Placing the Library Back on Its Hilltop — 1 m LiDAR, 29 Campus Buildings, and 1,039 Instanced Trees

With **Release v2.0.0**, the reconstruction steps off the isolated concrete plinth onto the true geodetic topography of **Mount Angel Abbey Ridge** (`1 m` DOGAMI LiDAR DTM + Willamette Valley horizon apron, `29` surveyed Abbey neighbors, and `1,039` botanical trees), paired with anti-flicker exterior PBR shading and the updated 5-video public YouTube series.

.. figure:: /_static/renders/flagship_v2_hero.jpg
   :alt: North Fan Facade and 110-foot Abbey Bell Tower in Blender 5.2 Cycles
   :target: https://youtu.be/suuugY6VWkE

   **Unfolding Light & Craft (Phase 2 Broad-Site)** — North Fan Facade curving above the wooded east bluff beside the 110-foot Abbey Bell Tower (`2560×1440` QHD Blender 5.2 Cycles).

1. Complete 5-Video Public YouTube Series (`@phiarchitect`)
------------------------------------------------------------

All five native ``2560×1440`` QHD films are now public and ordered inside the **`Mount Angel Abbey Library — Alvar Aalto (1970)`** playlist (`https://www.youtube.com/playlist?list=PLayuoVMxHBKg <https://www.youtube.com/playlist?list=PLayuoVMxHBKg>`_):

1. **Mount Angel Abbey Library: Unfolding Light & Craft (Phase 2 Broad-Site) | Alvar Aalto (1970)** (`4m 24s`, `7,920` frames, seamless `00 → 01` Plaza arrival, Dawn Abbey Bells + English `.srt` transcript) — `https://youtu.be/suuugY6VWkE <https://youtu.be/suuugY6VWkE>`_
2. **Building Architecture From Code | Making Of** (`5m 06s`, `15` chapters, English `.srt` transcript) — `https://youtu.be/C6iBJJkGxqQ <https://youtu.be/C6iBJJkGxqQ>`_
3. **Summer Solstice: 24 Hours of Light** (`Jun 21`, `53s`) — `https://youtu.be/dLhKemSDCCw <https://youtu.be/dLhKemSDCCw>`_
4. **Winter Solstice: 24 Hours of Light** (`Dec 21`, `53s`) — `https://youtu.be/bVKVGaQIJls <https://youtu.be/bVKVGaQIJls>`_
5. **12 Commits to Reality | Evolving Through Git** (`1m 25s`, git snapshot archaeology) — `https://youtu.be/M5CRpGcLwO0 <https://youtu.be/M5CRpGcLwO0>`_

2. Phase 2 Engineering Highlights
---------------------------------

- **1 m OSIP + DOGAMI LiDAR Broad Site (`broad_site/`)**: Replaced the flat plinth with surveyed hilltop terrain, seamless Willamette Valley horizon apron, `29` calibrated Abbey buildings, and `1,039` instanced trees (`broad-site-3d.html`).
- **Anti-Flicker PBR & 8× Procedural Book Clusters (`scripts/materials_pbr.py`)**: Eliminated sub-pixel exterior shingle/brick shimmer across QHD pans and multiplied bookshelf visual density for reading-room close-ups.
- **256-Bounce Alpha Fix & Continuous Scene Transitions**: Raised Cycles `transparent_max_bounces = 256` in section/unfolding passes, tightened Scene 03 towards the skylight cove and control desk, and locked a pixel-continuous `00 → 01` South Plaza approach.
- **Interactive Evolution Scrubber**: Built `evolution.html` (:doc:`/gallery/evolution`) tracing the model's growth across `12` historical git commits.
