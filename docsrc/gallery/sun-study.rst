:type: gallery
:order: 2
:kicker: Summer Solstice · 45.06° N True-North Ephemeris
:excerpt: Four full-resolution Blender 5.2 Cycles diurnal light plates (04:30 AM sunrise, 08:30 AM library opening, 12:30 PM solar zenith, and 08:15 PM blue-hour sanctuary) proving Aalto's 52.4° north skylight cutoff and powering the 40-second choral-scored Course of Light film.
:card_image: _static/renders/sun_study_02_0830.jpg

===========================================
Course of Light — Summer Solstice Sun Study
===========================================

.. rubric:: Eighteen Solar Hours Across Aalto's Reading Well (June 21 · 45.0579° N, 122.7755° W)

With Plan/Reference North (``+Y``) locked to its surveyed **+26.81° CW (NNE)** azimuth from True North, a single locked camera inside the Level 3 Reading Room (``Cam_SunStudy_Hero``) watches the June 21 summer solstice sweep from pre-dawn twilight through sunrise beside Mt. Hood, morning interior cove ignition, high-noon skylight self-shading, and warm blue-hour sanctuary glow.

All four diagnostic beats below were path-traced in **Blender 5.2 Cycles** (``AgX - Medium High Contrast``, ``MULTIPLE_SCATTERING`` Nishita sky, Approach D hero trees, and **170 controllable interior lights**).

04:30 AM — Solstice Sunrise Awakening (Lights Off)
--------------------------------------------------

*Solar Alt +1.9° · True Azimuth 58.0° NE · Exposure +1.14 EV*

.. figure:: /_static/renders/sun_study_01_0430.jpg
   :alt: 04:30 AM June 21 sunrise through the north clerestory beside Mt. Hood catching the concave plaster skylight vault

   The summer solstice sun disc rises through the far-left north clerestory right beside Mt. Hood's silhouette — direct proof of True-North alignment — casting horizontal golden rays across the smooth ``R = 7'-4"`` concave plaster vault and East glass offices while the Reading Well sleeps in shadow.

08:30 AM — Library Opening & Cove Ignition (Lights 83%)
-------------------------------------------------------

*Solar Alt +42.5° · True Azimuth 98.9° E · Exposure +0.54 EV*

.. figure:: /_static/renders/sun_study_02_0830.jpg
   :alt: 08:30 AM library opening with staggered cove wash, slatted drum halo, and 40 mushroom reading lamps glowing

   Staggered architectural lighting awakens the library: the recessed ``1'-0" × 10"`` skylight plaster cove and floating slatted drum upward halo ignite first, followed by 40 Aalto mushroom lamps and downlights as crisp morning sun slants into the Mezzanine gallery.

12:30 PM — Solar Zenith Cutoff Proof (Lights 100%)
--------------------------------------------------

*Solar Alt +67.5° · True Azimuth 198.3° S · Exposure +0.42 EV*

.. figure:: /_static/renders/sun_study_03_1230.jpg
   :alt: 12:30 PM summer solstice zenith proving the 52.4-degree steep north skylight shields the Level 3 reading desk

   Direct geometric proof of Aalto's ``52.4°`` steep north skylight: at ``67.5°`` solar zenith, the narrow beam of direct sunlight drops cleanly onto the curved vertical Reading Well parapet wall, leaving the black linoleum reading workbench bathed in cool, glare-free diffuse north light.

08:15 PM — Blue Hour Monastic Lantern (Lights 100%)
---------------------------------------------------

*Solar Alt -4.5° · True Azimuth 310.1° NW · Exposure +0.93 EV*

.. figure:: /_static/renders/sun_study_04_2015.jpg
   :alt: 08:15 PM blue-hour twilight with deep cobalt sky outside and 170 warm amber architectural lights glowing inside

   As deep Pacific Northwest cobalt twilight fills the steep skylight, north clerestory, and East glass wall, all 170 warm tungsten-balanced interior fixtures transform the library into a quiet glowing monastic lantern.

Progressive Film & Choral Score Architecture
--------------------------------------------

The **Course of Light** film runs **40.00 seconds** at native ``30.00 fps`` CFR (``1,200`` frames), synchronized to a bespoke 10-bar **Light-Awakening Choral Score** (``videos/sun_study/score.py``, ``60 BPM``, ``1 bar = 4.00 s = 2 solar hours``, rendered with FluidSynth using ``KBH_Real_and_Swell_Choir.sf2``, solo cello, harp, and vibraphone):

- **Canonical 1,080-Slot Grid**: ``03:50 AM → 21:50 PM`` (``18 hours = 1,080 solar minutes``) maps 1:1 onto permanent frame numbers ``frame_0000`` through ``frame_1080``.
- **Progressive Subdivision Waves**: Wave 1 renders 37 keyframes at 30-minute spacing (``0000, 0030, ..., 1080``); each subsequent ``--wave-subdivide`` pass renders the exact halfway midpoints (``+36`` → ``73`` frames, ``+72`` → ``145`` frames, etc.) with zero renumbering, re-assembling a progressively smoother film after every pass while the live top-left architectural clock sweeps continuously at ``30 fps``.
