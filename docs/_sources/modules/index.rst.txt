:navigation: header
:order: 40
:nav_title: Modules
:excerpt: Parametric Python 3.13 reference for phiarchitect.mountangel (vectors, wayfinding, visitor guide) and the 12 watertight IngeTrazo 3D architectural builders.
:card_image: _static/code/stage3_cutaway.jpg

=======
Modules
=======

.. rubric:: Executable Architecture — From Archival Feet to Watertight 3D Solids

Every geometric invariant, blueprint overlay, architectural layer, furniture fixture, and campus tree in this reconstruction is authored in version-controlled Python. Rather than sculpting opaque meshes by hand, modifying a single elevation datum or working point in ``vectors.py`` propagates deterministically across the **IngeTrazo** ``.igz`` CAD file, the static WebGL2 scene bundle, the Blender 5.2 Cycles renders, and the printable visitor wayfinding diagrams.

Three-Tier Architecture
-----------------------

.. list-table::
   :header-rows: 1
   :widths: 28 32 40

   * - Tier
     - Location
     - Responsibility
   * - **1. Core Package**
     - ``src/phiarchitect/mountangel/``
     - Canonical polycentric coordinate system (``WP #3``, ``WP #2``, ``WP #3A``), sub-pixel blueprint affine registration, SVG overlays, parametric wayfinding plans, and visitor guide generation.
   * - **2. IngeTrazo 3D Builders**
     - ``ingetrazo_3d/``
     - 12 modular watertight 2-manifold geometry builders (``unpaired == 0`` gate) exporting ``mount_angel_library.{igz,obj,mtl}`` and the componentized WebGL2 JSON manifest (``docsrc/_extra/overlays/library_3d_scene.json``).
   * - **3. Cycles & Studio Scripts**
     - ``scripts/`` & ``videos/``
     - Blender 5.2 Cycles path-tracing (61 procedural PBR materials, Approach D hero trees, 170 interior lights), progressive 1080p diurnal sun-study sequencing, choral MIDI/WAV synthesis, and headless WebGL capture.

Package Reference: ``phiarchitect.mountangel``
----------------------------------------------

.. include:: api/phiarchitect/mountangel/index.rst

IngeTrazo 3D Builders: ``ingetrazo_3d``
---------------------------------------

.. include:: api/ingetrazo_3d/index.rst
