:type: log
:date: 26.338-100000
:author: phi ARCHITECT
:categories: field-survey, interiors, millwork
:tags: photography, photo-map, bookcases, wavy-wall, auditorium, lobby, front-offices
:featured_image: _static/field-survey/render_07_reference_wavy_wall.png
:featured_image_alt: Rebuilt Reference Area 315 double-inflected wavy plaster wall and carpeted ramp
:excerpt: Cataloging 109 photographs from our November 20, 2026 Mount Angel visit, plotting every camera station onto canonical WP #3 plans, catching inverted F-series labels, and rebuilding the Lobby, Auditorium, four-floor stacks, wavy wall, and Front Offices.

==============================================================
Field Survey & Room-by-Room Interior Rebuild (109 Photographs)
==============================================================

.. rubric:: Reconciling Drawings Against the Living Building

Blueprints capture design intent; walking the building with a camera reveals how light, joinery, and renovations actually meet the eye. After our **November 20, 2026** return visit to Mount Angel Abbey Library, we archived **109 full-resolution site photographs** (``356.44 MB``, backed up off-GitHub via ``studio archive sync``) and built a deterministic plan-registration workbench (``scripts/build_visit_photo_map.py``) plotting every camera pin and viewing cone onto canonical ``WP #3`` SVG floor plans.

Critical Archival Catch: Inverted F-Series Stack Labels
-------------------------------------------------------

Cross-referencing our Level 1, Level 2, and Level 3 aisle photographs directly against the archival furniture sheets exposed a long-standing filename inversion in the drawing index:

- **29-f1** is **Level 2 Stack Layout** (3 concentric tiers, 43 ranges), not Level 1.
- **30-f2** is **Level 3 Stack Layout** (20 radial ranges preserving the Ray D Mt. Hood vista), not Level 2.
- **31-f3** is **Level 1 Stack Layout** (2 concentric rings, 37 ranges), not Level 3.

Room-by-Room Parametric Interior Rebuild
----------------------------------------

Guided by three reconciled photo-and-drawing dossiers (``references/drawings_dossier/``), we rebuilt every photographed interior zone in watertight **IngeTrazo** geometry (full gallery in :doc:`/gallery/field-survey`):

1. **Entry Canopy, Vestibule 316 & Lobby 317**: Recessed white egg-crate coffered canopy soffit, 9 cruciform timber-stave columns stopping ``10"`` above concrete plinths, interior glass Vestibule 316 tucked flush inside Grid 2, dark quarry-tile Lobby floor, 3×3 tiered concentric-ring ceiling luminaires, Grid 4 glazed display partition, and Aalto's freestanding S-curved 56-batten vertical birch coat-rack screen.
2. **Auditorium 327 & Entry Control Counter 319**: Fluted concrete West/South auditorium walls, continuous curved vertical-batten birch North/AV-booth wall, flared cantilevered horizontal-slat SE stage shell with grand piano, floating free-form open slatted-wood acoustic ceiling canopy (``10-a10``), 3 carpeted Entry Area 318 risers, compass-arc smooth birch Control Counter (``27-a26``), and the 7-fin angled birch louver aperture (``24-a24`` Det. 41).
3. **Dual-System Modular Bookcases Across All 4 Floors**: Added ``construction="steel_modular"`` (``3'-0"`` module, matte-black steel plinth, open slotted steel T-uprights, 7 cantilevered olive-grey steel shelf tiers, 13-batten open vertical birch end-screens with white call-number strip, and integrated overhead fluorescent light bars on shaded levels).
4. **Reference Area 315 Wavy Wall & Complete Front Offices**: Created ``ingetrazo_3d/components/front_offices_and_ref.py`` encoding Aalto's double-inflected wavy white plaster wall (``smooth: True``) with continuous bent-birch baseboard, wall clock, carpeted accessibility ramp to Staff Door #323, open birch patron barrier fence, and every West (``#300–#314``) and East (``#322–#324``) front office separation including Fire Hose Cabinet slat screens (``24-a24`` Det. 16).

.. container:: ma-pair-grid

   .. figure:: /_static/field-survey/render_03_auditorium_interior.png
      :alt: Rebuilt Auditorium 327 with floating slatted acoustic canopy and flared birch stage shell

      Rebuilt Auditorium 327 — fluted concrete walls, floating acoustic canopy & flared stage.

   .. figure:: /_static/field-survey/render_07_reference_wavy_wall.png
      :alt: Rebuilt Reference Area 315 double-inflected wavy plaster wall and carpeted ramp

      Rebuilt Reference Area 315 — double-inflected wavy plaster wall & bent-birch baseboard.
