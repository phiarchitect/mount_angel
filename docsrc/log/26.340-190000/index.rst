:type: log
:date: 26.340-190000
:author: phi ARCHITECT
:categories: daylight, structural-engineering, forensics
:tags: true-north, skylight, steel, medwadowski, control-desk, solar-ephemeris
:featured_image: _static/renders/skylight_audit_section_overlay.png
:featured_image_alt: Forensic section overlay proving the 52.4-degree steep North Skylight, R=7'-4" circular plaster vault, and recessed uplight cove
:excerpt: Four deep forensic audits — rebuilding the floating two-zone slatted Control Desk drum, correcting True-North solar orientation (+26.81° NNE), reconstructing the 52.4° steep North Skylight & concave vault from Sheets 13-A13/18-A18/48-S17, and mapping Dr. Medwadowski's hidden ASTM A36 steel roof superstructure across all 18 S-sheets.

=============================================================================================
Forensic Audits: True North (+26.81°), 52.4° North Skylight & Dr. Medwadowski's Hidden Steel
=============================================================================================

.. rubric:: Reading Every Degree, Curve Radius, and Wide-Flange Callout Directly from the Drawings

Four concentrated forensic audits transformed both the daylight physics and the structural honesty of the Mount Angel reconstruction.

1. True-North Solar & Mt. Hood Orientation Fix (``+26.81°`` NNE)
----------------------------------------------------------------

Comparing archival Sheet ``02-A2`` (*Site Plan*) against orthorectified aerial imagery of St. Benedict, Oregon (``45.0579° N, 122.7755° W``) revealed that Aalto's **Plan/Reference North (+Y)** sits **+26.81° clockwise (NNE)** from True North — not aligned to True North. Updating both ``library-3d.js`` and ``render_blender_cycles.py`` locked:

- **Mt. Hood** at its exact geodetic bearing of **67.07° True ENE** (``azXY = +49.74°``), framing the snow-capped peak dead-center through the Level 3 Ray D picture window and East Periodicals Lounge.
- **Summer Solstice Sunrise (04:19 AM)** breaking cleanly through the far-left north clerestory beside Mt. Hood, proving solar accuracy in Cycles (:doc:`/gallery/sun-study`).

2. Forensic North Skylight & Concave Vault Audit (``52.4°`` Glazing)
--------------------------------------------------------------------

Auditing Section ``A–A`` (``13-a13``), Skylight Details (``18-a18``), Structural Steel Details II (``48-s17``), and Shot 08 photography uncovered a subtle geometric error in our earlier scoop: the glazing was pitched too flat and the plaster ceiling lacked Aalto's true circular vault and concealed cove.

.. container:: ma-pair-grid

   .. figure:: /_static/renders/skylight_audit_section_overlay.png
      :alt: Section overlay calibrating the 52.4-degree skylight pitch, 19.5-degree copper back slope, R=7'-4" concave vault, and recessed uplight cove

      Forensic section calibration against Sheets ``13-a13``, ``18-a18``, and ``48-s17``.

   .. figure:: /_static/renders/skylight_audit_aerial_fit.png
      :alt: Aerial overlay confirming skylight monitor width and repositioned buff-brick clerestory step parapet

      Aerial registration locking monitor width and the ``2'-4"`` drainage gutter behind the brick step parapet.

Rebuilding ``roof_and_skylights.py`` locked five verified invariants:

- **52.4° Steep North Glazing** yielding narrow, nearly square panes (``4'-0" × 4'-4"``) that completely shield the Level 3 reading desk from direct summer noon sunlight.
- **Straight 19.5° Standing-Seam Copper Back Slope** and repositioned buff-brick step parapet (``+21'-10"``) with a ``2'-4"`` interior drainage gutter.
- **Smooth R = 7'-4" Circular Concave Plaster Vault** springing cleanly from ``24WF68`` plaster-cased header beams.
- **Recessed 1'-0" × 10" Plaster Uplight Cove** running continuously along the vault springline (illuminated in Cycles by 8 ``SkylightCoveWash`` fixtures).
- **Floating Two-Zone Slatted Wood Control Drum** with open-tip radial slats, dark inner divider seam, recessed white plaster riser, and concealed upward cove wash.

3. Dr. Stefan J. Medwadowski's Hidden Structural Steel Superstructure
---------------------------------------------------------------------

Reviewing all **18 structural sheets (32-s1–49-s18)** engineered by **Stefan J. Medwadowski, Ph.D.** (Job No. ``340``, AISC 6th Edition, **ASTM A36** steel) revealed an extraordinary tectonic division right at the Level 3 ceiling plane (``EL. +138'-11 1/2"`` South / ``+139'-10"`` Fan):

- **Below the Ceiling Plane (S-2–S-15) — Cast-in-Place Reinforced Concrete (4000 psi)**: Heavy ``150 psf`` bookstack live loads and stepped three-story hillside earth retention demand monolithic concrete — drilled caissons, deep grade beams, concrete shear walls, spiral-reinforced round columns, three concrete perimeter **H-Columns** (``S-14``), monolithic concrete stairs (``S-13``), and the fireproof Rare Book Vault roof slab.
- **Above the Ceiling Plane (S-5, S-16, S-17, S-18) — Structural Steel Superstructure (ASTM A36)**: Virtually the entire roof is structural steel! Radial **24WF68** fan girders and an inner ``24WF68`` polygonal ring transfer onto paired ``18"`` concrete columns via **16WF36** transverse saddle beams (``D/S16``), carrying graduated **21WF96..12WF27** fan purlins, **8WF17** cantilevered eave rafters, curved **L3×3×5/16** (``R = 7'-8 5/8"``) skylight monitor trusses, **five clear-span 21WF68** Auditorium girders (``~39'-6"`` span), **1-1/2" ribbed steel roof deck** with ``2"`` Zonolite fill, and steel channel frames (``10C15.3`` / double ``8C18.75``) for the rotated Entry Canopy and flanking pergolas.
