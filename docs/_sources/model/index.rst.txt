:navigation: header
:order: 10
:nav_title: 3D Model
:excerpt: Zero-dependency static WebGL2 architectural explorer — 20 curated camera presets, 45.06° N True-North solar heliodon, WebGL2 stencil poché section cuts, toggleable lights, trees, and structural concrete isolation.
:card_image: _static/renders/studio_03_roof_cutaway_axon.png

.. _interactive-3d-model:

====================
Interactive 3D Model
====================

.. rubric:: Walk the Building · Cut Stencil Sections · Sweep the 45.06° N Sun

The interactive **Mount Angel Abbey Library 3D Model** is compiled directly from our watertight 10-layer **IngeTrazo** scene (``331,272`` faces, ``unpaired = 0`` on all solid architectural and site layers) into a pure-JSON componentized WebGL2 bundle hosted as static HTML inside this site (`library-3d.html <../library-3d.html>`_).

.. raw:: html

   <div class="ma-model-studio">
     <iframe class="ma-model-iframe" src="../library-3d.html?cam=hillside_hero&amp;studio=1&amp;hud=0" title="Interactive WebGL2 3D Model — Mount Angel Abbey Library (Alvar Aalto, 1970)" loading="lazy"></iframe>
     <div class="ma-model-caption">
       <span><strong>Mount Angel Abbey Library (1970)</strong> · 10-Layer WebGL2 Stencil Poché &amp; 45.06° N Heliodon Engine</span>
       <span>
         <a href="../library-3d.html" target="_blank" rel="noopener">&#9670; Open Full-Screen 3D Model &nearr;</a> &middot;
         <a href="../library-3d.html?cam=cutaway_axon" target="_blank" rel="noopener">Roof Cutaway</a> &middot;
         <a href="../library-3d.html?cam=section_aa" target="_blank" rel="noopener">Section A&ndash;A</a> &middot;
         <a href="../visitor-guide.html">Printable Visitor Guide</a>
       </span>
     </div>
   </div>

Controls & Hotkeys
------------------

- **Navigation**: Left-drag to **Orbit**, Right-drag or ``Shift`` + drag to **Pan**, Scroll to **Zoom**.
- **L — Interior Artificial Lights**: Toggle daytime architectural fixtures (35 parapet mushroom & linear lamps, floating slatted drum cove wash, recessed skylight cove, ceiling downlights, carrel coves, and outer stack light bars).
- **T — Monumental Campus Trees (3 States)**: Cycle all 52 surveyed hilltop specimens (Cedars of Lebanon, 100-ft Giant Sequoias, Copper Beeches, Oregon White Oaks) between **Solid** (alpha-cutout botanical sprigs with perforated dappled shadows), **Ghost** (frosted museum contour-wafer maquettes), and **Off**.
- **S — Structure Isolation**: Isolate the cast-in-place board-formed concrete primary structural skeleton and structural poché cuts.
- **F — Fullscreen** · **M — Hide / Show Menu Panels**.
- **Heliodon & Shadows**: Real-time ``4096 × 4096`` 16-tap IGN Poisson shadow mapping locked to **45.0579° N, 122.7755° W** with Plan/Reference North (``+Y``) rotated **+26.81° CW (NNE)** from True North — aligning Mt. Hood precisely at True ENE ``67.07°`` through the Level 3 Ray D picture window.
- **Architectural Sections**: Arbitrary ``X``, ``Y``, ``Z`` (Plan), and **Radial** (sweeping from Working Point ``WP #3``) clip planes capped with three-tone **WebGL2 Stencil Poché** (Aalto Brick Terracotta, Classic Drafting Ink, or Architectural Concrete).

20 Curated Camera Deep-Links
----------------------------

Every camera preset can be opened directly in the full-screen viewer via URL query parameters (``?cam=<key>``):

.. list-table::
   :header-rows: 1
   :widths: 22 28 50

   * - Preset Key
     - Direct Launch
     - Architectural Focus
   * - ``hillside_hero``
     - `Open Hillside Hero <../library-3d.html?cam=hillside_hero>`_
     - North-East three-story faceted buff-brick fan stepping down the bluff.
   * - ``south_entry``
     - `Open South Entry <../library-3d.html?cam=south_entry>`_
     - Abbey Quad approach, 32° rotated canopy, cruciform columns & conical roof lanterns.
   * - ``cutaway_axon``
     - `Open Roof Cutaway <../library-3d.html?cam=cutaway_axon>`_
     - Roof lifted cleanly to reveal Level 3 radial stacks, Control Desk drum, and sunken well.
   * - ``mezzanine_pov``
     - `Open Mezzanine POV <../library-3d.html?cam=mezzanine_pov>`_
     - Curved linoleum reading counter, mushroom lamps, Artek 60 stools & Reference Bookwall.
   * - ``sunken_well``
     - `Open Reading Well <../library-3d.html?cam=sunken_well>`_
     - Sunken ``-5'-4"`` reading well looking up into the ``52.4°`` steep North Daylight Scoop.
   * - ``lounge_mthood``
     - `Open Mt. Hood Lounge <../library-3d.html?cam=lounge_mthood>`_
     - East Periodicals Lounge looking across the Willamette Valley to Mt. Hood.
   * - ``h_columns_north``
     - `Open North H-Columns <../library-3d.html?cam=h_columns_north>`_
     - Perimeter buff-brick H-Columns B, C, D and projecting vertical hemlock clerestory fins.
   * - ``section_aa``
     - `Open Section A–A <../library-3d.html?cam=section_aa>`_
     - Orthographic N–S architectural section through Lobby, Control Desk, Reading Well & Scoop.
   * - ``section_well``
     - `Open Well Section <../library-3d.html?cam=section_well>`_
     - Perspective stencil-poché cut exposing the three cascading hillside levels.
   * - ``section_bb``
     - `Open Section B–B <../library-3d.html?cam=section_bb>`_
     - Orthographic E–W cross-section along ``Y = -26'-5"`` slicing through South Wing conical skylights.
   * - ``section_plan_l3``
     - `Open Level 3 Plan Cut <../library-3d.html?cam=section_plan_l3>`_
     - Horizontal plan poché cut exposing Aalto's polycentric radial fan & front offices.
   * - ``sun_summer_noon``
     - `Open Summer Noon <../library-3d.html?cam=sun_summer_noon>`_
     - June 21 solar zenith demonstrating the ``52.4°`` skylight self-shading cutoff.
   * - ``sun_morning_louvers``
     - `Open Morning Louvers <../library-3d.html?cam=sun_morning_louvers>`_
     - Low morning sun grazing the East Periodicals glazing and louvers.
   * - ``sun_summer_west``
     - `Open Summer West <../library-3d.html?cam=sun_summer_west>`_
     - Late-afternoon raking light across the West flank steps and Post-Knox basalt neighbor.
   * - ``sun_winter_heliodon``
     - `Open Winter Heliodon <../library-3d.html?cam=sun_winter_heliodon>`_
     - December 21 solstice low sun path with the 3D 45.06° N solar dome enabled.
   * - ``campus_aerial``
     - `Open Campus Aerial <../library-3d.html?cam=campus_aerial>`_
     - Full Abbey hilltop: Library, 110-ft Bell Tower, Abbey Church, Grand Monastery & neighbors.
   * - ``canopy_vestibule``
     - `Open Canopy & Vestibule <../library-3d.html?cam=canopy_vestibule>`_
     - Coffered soffit canopy, 9 cruciform columns, and interior glass Vestibule 316.
   * - ``auditorium_interior``
     - `Open Auditorium 327 <../library-3d.html?cam=auditorium_interior>`_
     - Fluted concrete walls, floating slatted wood acoustic canopy & flared birch stage shell.
   * - ``reference_wavy_wall``
     - `Open Reference Wavy Wall <../library-3d.html?cam=reference_wavy_wall>`_
     - Double-inflected white plaster wavy wall, bent birch baseboard & carpeted accessibility ramp.
   * - ``front_offices_cutaway``
     - `Open Front Offices <../library-3d.html?cam=front_offices_cutaway>`_
     - West & East front office partitions, Director's Office glazing & Periodical Lounge wall.
