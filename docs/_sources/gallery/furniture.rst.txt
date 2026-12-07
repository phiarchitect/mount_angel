:type: gallery
:order: 5
:kicker: Custom Lighting, Millwork & Artek Seating · Sheets 13-A13, 22-A22 & F1–F3
:excerpt: Piece-by-piece study of Alvar Aalto's built-in library furniture — parapet mushroom reading lamps, cantilevered linoleum workbenches, Artek Stool 60 and Chair 69, radial bookcases, stairwell dictionary counters, and the curved Control Desk.
:card_image: _static/furniture/render_01_lamp.jpg

=================================
Aalto's Furniture & Lamps in Code
=================================

.. rubric:: Architecture Down to the Last Bent-Birch L-Leg and Brass Pull-Switch

In an Alvar Aalto library, furniture is never added as an afterthought — reading counters, luminaire arms, dictionary guardrails, and radial bookcases belong to the building's geometry. Every fixture below was observed from archival photographs and Sheets ``13-A13``, ``22-A22``, ``27-A26``, and ``F1–F3``, then encoded as a hardware-instanced parametric Python builder in ``ingetrazo_3d/components/primitives.py`` and ``aalto_bookcases.py``.

01 · Parapet-Mounted Mushroom Reading Lamp (35 Fixtures)
--------------------------------------------------------

Our earliest build placed generic brass cone lamps directly on the desk. Photographs revealed Aalto's cleaner invention: bolting a white steel channel to the outside of the parapet wall and cantilevering a ``21 mm`` enameled tubular arm at ``55°`` across the birch book-stop, leaving 100% of the black linoleum writing surface unobstructed.

.. container:: ma-pair-grid

   .. figure:: /_static/furniture/obs_01_lamp_photo.jpg
      :alt: Photograph of Aalto parapet-mounted mushroom reading lamp showing outer bracket and 55-degree arm

      Archival Observation: outer parapet bracket, ``55°`` curb-clearing arm, ``12.1"`` oblate dome, and ``7.7"`` anti-glare collar.

   .. figure:: /_static/furniture/render_01_lamp.jpg
      :alt: Parametric 3D close-up of the parapet-mounted mushroom reading lamp

      Parametric 3D Piece: swept polytube arm, 12-point solid-of-revolution shade, glowing diffuser, and brass pull stem.

- **One Kernel, Three Placements**: ``inward_sign = +1`` reaches inward along Level 3 (16 lamps), ``-1`` reaches outward along the Mezzanine (11 lamps), and a linear variant lights both stairwell dictionary bookcases (8 lamps).

.. figure:: /_static/furniture/obs_01_early_cone.jpg
   :alt: Early Stage 1 placeholder conical brass lamp standing on the desk
   :align: center

   Stage 1 placeholder (superseded): generic conical shade on a brass post standing directly on the counter before photographic reconciliation.

02 · Cantilevered Linoleum Workbench & Steel Wall T-Brackets
------------------------------------------------------------

Sweeping continuously around both the Level 3 well rim (``R = 44'-1"``) and the Mezzanine outer arc (``R = 31'-8"``), the reading counter pairs warm solid Finnish birch edges and a ``+3.9"`` book-stop curb with a matte-black linoleum writing surface cantilevered cleanly on white painted tubular steel T-brackets pinned into the plaster wall (two horizontal lugs at ``+0.20 m`` and ``+0.48 m``) for unobstructed knee clearance.

.. container:: ma-pair-grid

   .. figure:: /_static/furniture/obs_02_workbench_photo.jpg
      :alt: Photograph of Mezzanine black linoleum workbench, white tubular steel wall T-brackets, and Artek Chair 69

      Archival Observation: inset matte-black linoleum, birch bullnose, two-lug wall T-brackets, and Artek 69 chairs.

   .. figure:: /_static/furniture/render_02_workbench_chair69.jpg
      :alt: 3D render of Mezzanine cantilevered workbench, wall T-brackets, mushroom lamp, and Chair 69

      Parametric 3D Assembly: concentric arc bands supported on swept polytube wall brackets.

03 · Steam-Bent Birch Seating — Artek Stool 60 vs. Chair 69
-----------------------------------------------------------

Aalto specified two distinct bent-birch postures across the Reading Well: backless three-legged **Artek Stool 60** stools (L-legs spaced at ``120°``) along the upper Level 3 rim so sightlines remain completely clear across the well, and broad-backed **Artek Chair 69** chairs (two front L-legs ``±42°``, two rear splayed stiles ``±145°``, ``114°`` curved backrest band) on the sunken Mezzanine for extended study.

.. container:: ma-pair-grid

   .. figure:: /_static/furniture/obs_03_stool60_photo.jpg
      :alt: Photograph of three-legged Artek Stool 60 along the Level 3 reading workbench

      Archival Observation: 3-legged backless Artek Stool 60s tuck cleanly beneath the Level 3 counter.

   .. figure:: /_static/furniture/render_03_stool60.jpg
      :alt: 3D render of parametric three-legged Artek Stool 60s along the Level 3 curved counter

      Parametric 3D Instances: hardware-instanced ``artek_stool_60`` and ``artek_chair_69`` prototypes.

04 · Radial Bookcases & Vertical Birch End-Screens
--------------------------------------------------

Because the inner well is circular while the north curtain wall is faceted, nearly every radial stack range has a unique length. ``add_aalto_bookcase_ft`` adapts bay counts, recessed ``1.5"`` dark kick plinths, dual canopy materials, and open vertical birch batten directory screens automatically across all four levels.

.. container:: ma-pair-grid

   .. figure:: /_static/furniture/obs_04_bookcase_photo.jpg
      :alt: Photograph down a Level 3 radial stack aisle showing vertical birch end-battens and Mt. Hood window

      Archival Observation: vertical birch batten end-screens framing the Ray D vista toward Mt. Hood.

   .. figure:: /_static/furniture/render_04_bookcase.jpg
      :alt: 3D render of radial bookcases with vertical birch end-screens and seeded books

      Parametric 3D Stacks: dynamic ``3'-0"`` modular bays, open birch end-screens, and seeded book volumes.

05 · Stairwell Dictionary Counters & Curved Reference Bookwall
--------------------------------------------------------------

Where the East and West switchback stairs drop from Level 3 to the Mezzanine, Aalto turned both edges into ``21'-1"`` counter-height birch dictionary bookcases (``+3'-1"``) backed by smooth white plaster stair-cheek walls and lit by four parapet lamps each. Across the well at ``R = 22'-0"``, a faceted 3-shelf curved birch Reference Bookwall wraps the base of the Control Peninsula beneath 42 chord segments.

.. container:: ma-pair-grid

   .. figure:: /_static/furniture/obs_05_stair_bc_photo.jpg
      :alt: Photograph of the East stairwell counter-height dictionary bookcase with four mushroom lamps

      Archival Observation: East stairwell counter-height birch bookcase with 4 linear parapet lamps.

   .. figure:: /_static/furniture/render_05_stair_bookcase.jpg
      :alt: 3D render of East stairwell counter-height dictionary bookcase and four linear mushroom lamps

      Parametric 3D Counter: ``add_aalto_bookcase_ft(..., canopy_style="counter")`` + 4 linear lamps.

06 · Curved Control Desk & 3-Rail Bronze Guardrail
--------------------------------------------------

Commanding the throat of the fan on its own working point (``WP_DESK = (-1.1', +2.4')``), the circulation counter steps cleanly across the 3 entry risers in smooth curved birch topped with matte-black linoleum beneath the floating two-zone slatted wood ceiling drum, framed by an open 3-rail dark-bronze guardrail wrapping round column ``Well_1_WNW``.

.. container:: ma-pair-grid

   .. figure:: /_static/furniture/obs_06_control_photo.jpg
      :alt: Photograph across the Reading Well showing the curved Control Desk, 3-rail bronze guardrail, and curved Mezzanine bookwall

      Archival Observation: Control Peninsula counter, open 3-rail bronze rail, and curved Reference Bookwall.

   .. figure:: /_static/furniture/render_06_control_desk.jpg
      :alt: 3D render of Control Peninsula, curved Control Desk, 3-rail bronze guardrail, and Mezzanine Reference Bookwall

      Parametric 3D Assembly: ``WP_DESK`` counter, ``add_tubular_arc_railing_ft``, and ``add_aalto_curved_bookwall_ft``.
