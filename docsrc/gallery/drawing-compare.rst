:type: gallery
:order: 2
:kicker: Model-vs-Drawings Overlay Lab · Plans, Elevations & Sections
:excerpt: Interactive orthographic slices and projections of the 3D Mount Angel Abbey Library model overlaid directly onto 15 archival architectural and structural drawings, with independent Arch / Concrete Only / Steel Only toggles and deep links to 3D section cuts.
:card_image: _static/drawing_overlays/proofs/13-a13_aa_proof.png

=============================================
Drawings vs. Model — Plan & Section Overlays
=============================================

.. rubric:: Registered Orthographic Model Slices Over Aalto & Medwadowski Drawings

Every overlay below is generated directly from the compiled 3D triangle and edge geometry in ``docs/overlays/scene/layers/`` partitioned into three independent systems—**Architectural Shell** (crimson), **Reinforced Concrete** (blueprint blue), and **ASTM A36 Structural Steel** (orange)—so you can isolate **Concrete Only**, **Steel Only**, or **Concrete + Steel** in plan, elevation, and section directly on top of the archival sheets.

- **Direct 3D Structural Cut Shortcuts**:
  `Section A-A (Concrete Only) <../library-3d.html?cam=section_aa&structure=concrete>`_ ·
  `Section A-A (Steel Only) <../library-3d.html?cam=section_aa&structure=steel>`_ ·
  `Section B-B (Concrete Only) <../library-3d.html?cam=section_bb&structure=concrete>`_ ·
  `East Elevation (3D) <../library-3d.html?cam=elev_east&structure=off>`_ ·
  `Roof Framing Plan (Steel Only 3D) <../library-3d.html?cam=section_plan_l3&structure=steel>`_

Rendered Cross-Sections & Mid-Level / Mezzanine Structure (Blender 5.2 Cycles)
------------------------------------------------------------------------------

Six ``1920×1080`` physically lit **Blender 5.2 Cycles** architectural section cuts expose Aalto's interior spatial sequence alongside Medwadowski's concealed reinforced-concrete and structural-steel skeleton. Drag the vertical wipe handle across each pair below—or toggle directly between Architectural Finish and Structural Core.

.. raw:: html

   <link rel="stylesheet" href="../_static/css/drawing_compare_lab.css?v=20261212c" />
   <div id="cyclesSectionsShowcase" class="dc-cycles-showcase">
     <article class="dc-sec-wipe-card">
       <div class="dc-card-head">
         <div>
           <span class="dc-card-tag">Section A-A · Cycles 1920×1080 (X = -11'-2")</span>
           <h3 class="dc-card-title">Section A-A — Full Architectural Cut ↔ Concrete &amp; Steel Skeleton</h3>
         </div>
         <div class="dc-card-actions">
           <button type="button" class="dc-btn" data-wipe-snap="100">Arch Cut</button>
           <button type="button" class="dc-btn active" data-wipe-snap="50">50 / 50</button>
           <button type="button" class="dc-btn" data-wipe-snap="0">Concrete + Steel</button>
           <a class="dc-btn" href="../library-3d.html?cam=section_aa&structure=both" target="_blank">Open 3D Cut ↗</a>
         </div>
       </div>
       <div class="dc-sec-wipe-stage">
         <img src="../_static/renders/sections/sec_01_aa_arch.png" alt="Section A-A Full Architectural Sealed-Envelope Cut" />
         <div class="dc-sec-wipe-top">
           <img src="../_static/renders/sections/sec_02_aa_structure.png" alt="Section A-A Concrete vs Steel Structural Cut" />
         </div>
         <div class="dc-swipe-handle"><div class="dc-swipe-knob">↔</div></div>
         <span class="dc-badge left">Architectural Cut (Sealed Envelope)</span>
         <span class="dc-badge right">Concrete (Blue) + Steel (Orange)</span>
       </div>
       <div class="dc-card-foot">
         <span>Longitudinal cut looking West from Level 1 belled caissons and stacks up through Mezzanine, Control Well, North Daylight Scoop, and ASTM A36 steel roof framing.</span>
       </div>
     </article>

     <article class="dc-sec-wipe-card">
       <div class="dc-card-head">
         <div>
           <span class="dc-card-tag">Level 2 &amp; Mezzanine · Horizontal Cut Z = -0.45 m</span>
           <h3 class="dc-card-title">Mid-Level (Level 2) &amp; Mezzanine — Architectural Cutaway ↔ Pure Concrete</h3>
         </div>
         <div class="dc-card-actions">
           <button type="button" class="dc-btn" data-wipe-snap="100">Arch Cutaway</button>
           <button type="button" class="dc-btn active" data-wipe-snap="50">50 / 50</button>
           <button type="button" class="dc-btn" data-wipe-snap="0">Concrete Only</button>
           <a class="dc-btn" href="../library-3d.html?cam=section_plan_l3&structure=concrete" target="_blank">Open 3D L2 ↗</a>
         </div>
       </div>
       <div class="dc-sec-wipe-stage">
         <img src="../_static/renders/sections/sec_06_l2_mezz_full_cut.png" alt="Mid-Level Level 2 and Mezzanine Full Architectural Cutaway" />
         <div class="dc-sec-wipe-top">
           <img src="../_static/renders/sections/sec_05_l2_mezz_concrete.png" alt="Mid-Level Level 2 and Mezzanine Pure Concrete Structure Isometric" />
         </div>
         <div class="dc-swipe-handle"><div class="dc-swipe-knob">↔</div></div>
         <span class="dc-badge left">Mid-Level &amp; Mezzanine Interior Cutaway</span>
         <span class="dc-badge right">Pure Cast-in-Place Concrete</span>
       </div>
       <div class="dc-card-foot">
         <span>Unobstructed view below Level 3 slab soffit showing perimeter concrete H-piers, radial transfer beams, round columns, curved Reading Well drum, and cantilevered Mezzanine study horseshoe.</span>
       </div>
     </article>

     <div class="dc-sec-grid">
       <article class="dc-sec-plate">
         <div class="dc-card-head">
           <div>
             <span class="dc-card-tag">Section B-B · Y = -26'-5"</span>
             <h3 class="dc-card-title">Section B-B — Transverse East–West Architectural Cut</h3>
           </div>
           <div class="dc-card-actions">
             <a class="dc-btn" href="../library-3d.html?cam=section_bb&structure=off" target="_blank">Open 3D B-B ↗</a>
           </div>
         </div>
         <img src="../_static/renders/sections/sec_03_bb_arch.png" alt="Section B-B Transverse East-West Architectural Cut" />
         <div class="dc-card-foot">
           <span>Transverse cut looking South across Auditorium seating, Entry Lobby glazed vestibule, conical lanterns, and East Cataloging wing.</span>
         </div>
       </article>

       <article class="dc-sec-plate">
         <div class="dc-card-head">
           <div>
             <span class="dc-card-tag">Section-Perspective · Y = +5.20 m</span>
             <h3 class="dc-card-title">Reading Well, Mezzanine &amp; Daylight Scoop Perspective</h3>
           </div>
         </div>
         <img src="../_static/renders/sections/sec_04_well_mezz_arch.png" alt="Reading Well, Mezzanine and Daylight Scoop Section-Perspective" />
         <div class="dc-card-foot">
           <span>Three-story spatial section-perspective rising from Level 1 stacks and West Mezzanine stair up into the curved North Daylight Scoop vault.</span>
         </div>
       </article>
     </div>
   </div>

Archival Drawing Overlay Lab (Plans, Elevations & Sections)
-----------------------------------------------------------

.. raw:: html

   <div id="drawingCompareLab"></div>
   <script src="../_static/js/drawing_compare_lab.js?v=20261212c"></script>
