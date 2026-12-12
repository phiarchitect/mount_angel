:type: gallery
:order: 1
:kicker: Photo-Match Comparison Lab · Swipe, Onion Skin & Flip
:excerpt: Interactive Swipe, Onion-Skin (Normal / Difference / Multiply), Flip, and Side-by-Side comparison across 12 calibrated photographs (7 archival + 5 November 20, 2026 field-survey shots) linked directly to canonical photo_match_shots.json and the live Plan-View Calibrator Studio.
:card_image: _static/renders/photo_match_06.png

======================================
Photo vs. Model — Photographic Matches
======================================

.. rubric:: Interactive Swipe, Onion-Skin & Flip Registration Lab (12 Calibrated Shots)

Every comparison card reads directly from canonical ``photo_match_shots.json`` across **7 archival photographs (1970–2014)** and **5 EXIF-verified November 20, 2026 site-visit photographs** (``Galaxy S25 FE``, ``23 mm`` eq). Switch globally or per shot between **Swipe**, **Onion Skin** (with ``Difference`` edge inspection), **Flip** (``Space`` or click), and **Side-by-Side** full-resolution lightbox—or click **Calibrate** on any shot to adjust its camera pose and Target/Eye pins live on Aalto's floor plans in the `Photo-Match Calibrator Studio <../photo-match-calibrator.html>`_.

.. raw:: html

   <link rel="stylesheet" href="../_static/css/photo_compare_lab.css" />
   <div id="pmCompareLab"></div>
   <script src="../_static/js/photo_compare_lab.js"></script>

12-Shot Onion-Skin & Edge Diagnostic Sheet
------------------------------------------

For full-series optical auditing or offline Blender 5.2 Cycles Broad-Site batch re-rendering (via ``scripts/render_blender_photo_matches.py --site-mode broad_lidar --shots all`` or Colab ``photo_matches_broad``), see :doc:`/log/26.345-102500/index`.

.. figure:: /_static/renders/photo_match_12shot_calibration.jpg
   :alt: Twelve-shot photo-match onion-skin and red/cyan edge diagnostic sheet

   Full 12-shot onion-skin (left) and red-photo vs. cyan-model edge alignment diagnostic sheet across Shots ``01–08`` and field-survey stations ``CD-13``, ``CD-10``, ``ST-12``, ``EX-10``, and ``AU-01``.
