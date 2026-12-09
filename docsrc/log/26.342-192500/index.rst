:type: log
:date: 26.342-192500
:author: phi ARCHITECT
:categories: film, cycles, interiors, publishing
:tags: flagship-film, blender-cycles, door-handles, starfield, benedictine-hours, youtube, v1.0
:featured_image: _static/renders/flagship_v1_hero.jpg
:featured_image_alt: Wide QHD Blender 5.2 Cycles view across Alvar Aalto's three-tier Mount Angel Abbey Library reading room
:excerpt: Release v1.0.0 — completing and publishing the 4m 16s native 30fps QHD Blender 5.2 Cycles flagship film and companion 24-hour Solstice light studies in a public YouTube playlist, establishing our frozen baseline ahead of Phase 2 LiDAR broad-site integration.

============================================================================
Release v1.0.0: Flagship 4m 16s QHD Cycles Film & Public YouTube Collection
============================================================================

.. rubric:: From 47 Archival Drawings to an 8-Movement Benedictine Hours Architectural Film

With **Release v1.0.0**, the canonical archival reconstruction of Alvar Aalto's **Mount Angel Abbey Library (1970)** reaches its first complete cinematic milestone — freezing our verified v1.0 library and campus model configuration cleanly before Phase 2 broad-site LiDAR integration begins.

.. figure:: /_static/renders/flagship_v1_hero.jpg
   :alt: Wide QHD Blender 5.2 Cycles view across the three-tier Mount Angel Abbey Library reading room

   Native ``2560×1440`` QHD path-traced frame from **Unfolding Light & Craft** showing the radial birch bookcases, floating circular hemlock ceiling drum, and custom parapet mushroom lamps.

1. Public YouTube Collection (`@phiarchitect`)
----------------------------------------------

All three native ``2560×1440`` QHD (``30/1`` CFR) architectural films are now live and public in the **`Mount Angel Abbey Library — Alvar Aalto (1970)`** playlist (`https://www.youtube.com/playlist?list=PLayuoVMxHBKg <https://www.youtube.com/playlist?list=PLayuoVMxHBKg>`_):

1. **Mount Angel Abbey Library: Unfolding Light & Craft | Alvar Aalto (1970)** (`4m 16s`, `7,680` frames, `8` chapters) — `https://youtu.be/t4DJ1-YpSw4 <https://youtu.be/t4DJ1-YpSw4>`_
2. **Summer Solstice: 24 Hours of Light** (`Jun 21`, `1,441` frames) — `https://youtu.be/dLhKemSDCCw <https://youtu.be/dLhKemSDCCw>`_
3. **Winter Solstice: 24 Hours of Light** (`Dec 21`, `1,441` frames) — `https://youtu.be/bVKVGaQIJls <https://youtu.be/bVKVGaQIJls>`_

2. Engineering & Craft Upgrades Completed for v1.0.0
----------------------------------------------------

- **Cast-Bronze S-Curve Door Handles & Hinged Doors**: Modeled Aalto's sculptural cast-bronze pull handles with domed fasteners directly on the hinged entrance, vestibule, and Grid 4 glazed doors alongside symmetric 5-bay Grid 4 framing.
- **184-Light Interior Engine & 9:00 PM Compline Lights-Out**: Expanded toggleable Cycles lighting to ``184`` architectural emitters (`ceiling`, `carrel`, `fixtures`) with per-group dimming curves synchronized to three evening Abbey Bell tolls and a two-layer 3D Voronoi astronomical starfield.
- **Surveyed 360° Cascade Range & Mt. Hood Panorama**: Ported the calibrated ``6144×768`` Cascade stratovolcano horizon band (``Mt. Hood``, ``Mt. Jefferson``, ``Mt. Adams``, ``Mt. St. Helens``, ``Three Sisters``) into Blender 5.2 Cycles world shading.
- **64-Bar Benedictine Hours & Abbey Bells Suite**: Composed a unified ``256.0 s`` (``60 BPM``) D-modal choral, chamber, and acoustic cathedral-bell score paired with sparse Argon III-C narration across all 8 chapters (Lauds through Compline).
- **Hybrid GPU Render Pipeline**: Combined Runpod RTX 6000 Ada (`scenes 00–06`) with parallel Google Colab L4 workers (`Act 5 Craft B-Roll B1–B7`) and single-pass exact-CFR assembly (`videos/unfolding_blender/assemble_film.py --tier master`).
