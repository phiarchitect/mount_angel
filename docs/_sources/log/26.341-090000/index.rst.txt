:type: log
:date: 26.341-090000
:author: phi ARCHITECT
:categories: campus, interiors, film, publishing
:tags: bell-tower, exterior-steps, cycles, sun-study, choral-score, sphinx, publish
:featured_image: _static/renders/sun_study_04_2015.jpg
:featured_image_alt: 08:15 PM Blue Hour Cycles render of Mount Angel Abbey Library turning into a glowing monastic lantern
:excerpt: Relocating the 110-ft Tower of the Visitation, building sculptural West and East hillside steps, flattening the Level 3 East ceiling intersection, clearing the Director's Office glazing, launching the 40-second progressive 1080p Course-of-Light film, and migrating the website to canonical PHOTON Sphinx.

======================================================================================
Relocated 110-ft Bell Tower, Flat Ceiling, Course of Light & PHOTON Sphinx Publication
======================================================================================

.. rubric:: Unifying Campus Grounding, Interior Precision, Diurnal Cinema, and Canonical RST Publishing

This milestone brings together four parallel architectural and publishing upgrades across ``phiarchitect/mount_angel``:

1. Campus Site, Relocated 110-ft Bell Tower & Sculptural Hillside Steps
-----------------------------------------------------------------------

Reconciling ``ingetrazo_3d/components/site_terrain.py`` against aerials and November 2026 exterior photos upgraded every surrounding landmark (``unpaired = 0``, ``331,272`` total scene faces; full visual deck in :doc:`/gallery/campus-site`):

- **Tower of the Visitation (110 ft)**: Relocated to its verified ``16 × 16 ft`` footprint (``X = 252..268 ft``, ``Y = -253..-237 ft``, ``20 ft`` south of the Abbey Church nave behind the 6-bay South Portico) with limestone cornices, triple-window tier, paired Romanesque arched belfry, hanging bell silhouette, pyramidal terracotta roof, and elevator/narthex link.
- **Neighboring Abbey Buildings**: Rebuilt the dark coursed basalt **Post-Knox Boiler House** (with chamfered SE corner and ``2 × 5`` acrylic dome skylights), added twin sloping aisles, rose window, west vestibule, and cloister porticos to the **Abbey Church & Grand Monastery**, and grounded **Anselm, Aquinas, Damian, Annunciation, and Retreat** with deep plinths, loggias, and roof monitors.
- **West & East Flank Hillside Steps**: Built cast-in-place West flights (``STAIR #11/#10/#9``), receiving court, dark-charcoal retaining cheek walls, 3-bar pipe guardrails, East Auditorium terrace, Periodical Lounge sloped walkway, and straight concrete garden walk with recessed steel trench drain grate.

.. container:: ma-pair-grid

   .. figure:: /_static/renders/campus_site_02_bell_tower.png
      :alt: Relocated 110-foot Tower of the Visitation bell tower and Abbey Church portico

      Calibrated ``110 ft`` Bell Tower & Abbey Church with Mt. Hood beyond.

   .. figure:: /_static/renders/campus_site_03_west_steps.png
      :alt: Sculptural West hillside steps and dark basalt Post-Knox Boiler House

      West flank hillside steps, dark-charcoal retaining walls & Post-Knox skylights.

2. Flat East Ceiling Intersection & Cleared Director's Office Glass
-------------------------------------------------------------------

Close inspection of Shot 03 and Shot 06 caught two interior wall-and-ceiling discrepancies that we fixed cleanly in ``front_offices_and_ref.py``, ``level3_reading_room.py``, and ``roof_and_skylights.py``:

- **Completely Flat +11'-4" Ceiling Plane**: Removed the stepped transition notch between the curved skylight well and East glazed office partition so the white plaster ceiling sweeps completely flat across the room into the Periodical Lounge.
- **Director's Office & Periodical Lounge Glazing**: Removed erroneous exterior vertical slats from the Director's Office (preserving slim dark-bronze steel tube mullions, warm birch stops, and double-light birch doors) and stopped the Periodical Lounge glass accurately ``7'-0"`` past column ``Well_4_ENE``, closing the remainder with solid white plaster, the slatted birch Fire Hose Cabinet screen, and a 4-bay bookcase.
- **Refreshed Blender 5.2 Cycles Photo Matches**: Re-rendered Shots ``01, 02, 03, 06, 08`` in Cycles (``80 spp``, OIDN, ``AgX``, Approach D hero trees, 170 lights) confirming sub-inch alignment across every view (:doc:`/gallery/photo-compare`).

3. Course of Light — 40-Second Choral-Scored Progressive 1080p Film
-------------------------------------------------------------------

On the verified geometry we designed a **40.00-second** single-camera June 21 summer solstice film (``03:50 AM → 21:50 PM``, :doc:`/gallery/sun-study`) scored to an original 10-bar **Light-Awakening Choral Score** (``videos/sun_study/score.py`` → ``course_of_light.wav``, ``60 BPM`` / ``1 bar = 4.00 s = 2 solar hours``, ``KBH_Real_and_Swell_Choir.sf2`` + cello, harp, and vibraphone). Frames occupy permanent canonical slots ``frame_0000..frame_1080`` (``1 slot = 1 solar min = 1 exact 30-fps frame``) so Wave 1 (``37`` keyframes at 30-min spacing) can be refined seamlessly via ``--wave-subdivide`` halfway passes (``73f``, ``145f``, …) without ever renumbering a frame.

4. Migration to Canonical PHOTON Sphinx Publication
---------------------------------------------------

Finally, we migrated the Mount Angel website from bespoke hand-maintained HTML pages into this **canonical photon-platform/publish Sphinx site** (``docsrc/`` → ``docs/``):

- **Conventional PHOTON RST** for the Home page, 9 Galleries (with full-screen click-to-zoom lightbox), Chronological Log dispatches, AutoAPI Python Code Modules (``phiarchitect.mountangel`` + ``ingetrazo_3d``), About, and Changelog.
- **Static HTML 3D Model (docsrc/_extra/library-3d.html)** preserved verbatim via Sphinx ``html_extra_path`` alongside the printable Visitor Guide (``visitor-guide.html``), keeping ``https://phiarchitect.github.io/mount_angel/library-3d.html`` live and integrated cleanly with the Sphinx header navigation.
