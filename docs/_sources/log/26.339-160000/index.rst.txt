:type: log
:date: 26.339-160000
:author: phi ARCHITECT
:categories: rendering, botany, lighting, cycles
:tags: blender, cycles, trees, webgl2, instancing, foliage-atlas, pbr
:featured_image: _static/renders/photo_match_02.png
:featured_image_alt: Blender 5.2 Cycles aerial view showing Approach D botanical campus trees and roof lanterns
:excerpt: Replacing flat polyhedral trees with our Hybrid C+B+D hardware-instanced botanical pipeline across 52 surveyed hilltop specimens, wiring toggleable daytime interior lighting (L hotkey), and launching the 61-material Blender 5.2 Cycles renderer.

=================================================================
Hybrid C+B+D Botanical Trees, Interior Lighting & Blender Cycles
=================================================================

.. rubric:: Fifty-Two Surveyed Hilltop Trees · 170 Controllable Lights · 61 Procedural PBR Materials

Real architecture never floats on a bare plinth. Mount Angel Abbey's hilltop plateau is framed by 52 monumental specimens — cantilevered **Cedars of Lebanon**, **100-ft Giant Sequoias**, **Copper Beeches**, and **Oregon White Oaks** — originally mapped from aerial surveys and Sheet ``02-A2`` (*"Preserve Existing Trees"*).

Hybrid ``C + B + D`` Architectural Tree Pipeline
------------------------------------------------

Baking 52 detailed trees individually previously inflated ``9_Campus_Trees.json`` to ``3.32 MB`` of faceted polyhedra. By separating **prototype geometry** (``ingetrazo_3d/components/tree_prototypes.py``) from **instance transforms** (``campus_trees.py``), we shrank ``9_Campus_Trees.json`` to **5.9 KB** while supporting three synchronized visual modes across WebGL2, native IngeTrazo CAD, and Blender Cycles:

.. list-table::
   :header-rows: 1
   :widths: 20 26 54

   * - Mode
     - Target Engine
     - Geometry & Shading Strategy
   * - **Approach C (Solid)**
     - WebGL2 (``library-3d.html``, ``T`` hotkey)
     - 4 hardware-instanced 3D branch skeletons + cupped 4-triangle arched botanical sprig cards sampling one shared ``1024 × 1024`` procedural RGBA atlas (``foliage_atlas.webp``, ``173 KB``) with alpha-tested perforated dappled solar shadows.
   * - **Approach B (Ghost)**
     - WebGL2 Ghost Veil & Native ``.igz`` / ``.obj``
     - 4 museum frosted-celadon Aalto-curve contour-wafer maquettes on turned-walnut armatures (``53,668`` closed 2-manifold faces, strict ``unpaired = 0``).
   * - **Approach D (Hero)**
     - Blender 5.2 Cycles (``render_blender_cycles.py``)
     - 8 linked-datablock botanical hero variants (2 per species, 3-level 3D branching skeletons + ``240–310`` sprigs per tree) populated automatically from ``campus_trees_meta.json`` with translucent chlorophyll scatter and zero browser download cost.

Toggleable Daytime Interior Lighting (``L`` Hotkey)
---------------------------------------------------

Matching Reflected Ceiling Plan ``10-a10`` and our field survey photographs, we added concentric recessed ceiling downlights, continuous warm under-sill perimeter carrel coves along all four North bays, top linear stack light bars on shaded flanks, and upward cove lighting inside both the floating slatted Control Desk drum and the North Daylight Scoop. Pressing **L** in `library-3d.html <../../library-3d.html>`_ toggles interior lighting live via ``uLightsOn``.

Blender 5.2 Cycles Path-Tracing Pipeline
----------------------------------------

``scripts/render_blender_cycles.py`` imports our componentized WebGL2 JSON manifest directly into **Blender 5.2.2 LTS** using fast NumPy array construction, assigns **61 procedural PBR materials** (IEC sRGB-to-linear calibrated buff brick, Finnish birch, matte-black linoleum, board-formed concrete, weathered copper, and zero-obstruction architectural glass), couples a ``MULTIPLE_SCATTERING`` Nishita physical sky to our exact **45.06° N** ephemeris, and organizes all **170 architectural AREA lights** into controllable collections (``Lights_Ceiling_Downlights``, ``Lights_Carrel_And_Bookcase``, ``Lights_Mushroom_And_Fixtures``, plus skylight & drum cove washes).
