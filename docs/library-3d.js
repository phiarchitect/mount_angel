/* Mount Angel Abbey Library — Interactive WebGL2 3D, Solar & Section Viewer */
(() => {
  const M_TO_FT = 1.0 / 0.3048;
  const WP3_M = [0.0, 0.0]; // Archival WP #3 structural radial focus (0'-0", 0'-0") in metres

  const POCHE_PALETTE = {
    terracotta: [0.56, 0.22, 0.17],
    ink:        [0.11, 0.14, 0.20],
    slate:      [0.30, 0.34, 0.39],
    material:   [0.64, 0.63, 0.60]
  };

  const PRESETS = {
    hillside_hero: {
      group: "view",
      label: "1. North-East Hillside Hero",
      title: "North-East Abbey Bluff Hero View",
      desc: "Cantilevered Level 2–3 faceted Mount Angel buff-brick curtain wall with its monumental solid Level 3 brick band (+7'-2\" high clerestory sill), full-height exterior hemlock sun-louver comb, 3 irregular H-columns (with the eye-level square Mt. Hood window in H-Column D), and curved North Daylight Scoop.",
      target: [2.0, 7.5, -1.8],
      yaw: 0.72,
      pitch: 0.25,
      dist: 66.0,
      fov: 44,
      ortho: false,
      section: null,
      trees: "solid",
      sun: { doy: 172, hour: 7.85, caster: "envelope", heliodon: false },
      hideLayers: ["0_Regulating_Grid"]
    },
    south_entry: {
      group: "view",
      label: "2. South Entrance, Canopy & Auditorium",
      title: "South Upper Plaza, Pergola Marquee & Taller Auditorium Wing",
      desc: "Serene upper Abbey courtyard approach: central copper-and-hemlock marquee flanked by open white pergola trellises over the glazed Vestibule, lower terracotta Lobby roof with conical skylights, higher Main Fan roof, and taller dark-roofed SE Auditorium.",
      target: [-1.0, -7.5, 2.0],
      yaw: -2.12,
      pitch: 0.22,
      dist: 42.0,
      fov: 48,
      ortho: false,
      section: null,
      trees: "solid",
      sun: { doy: 264, hour: 14.25, caster: "envelope", heliodon: false },
      hideLayers: ["0_Regulating_Grid"]
    },
    cutaway_axon: {
      group: "view",
      label: "3. Roof Cutaway Axonometric",
      title: "Roof-Off Constructive Plan-Axonometric",
      desc: "Cutaway looking into Level 3's parameterized variable-length Aalto birch bookcases, 14-bay birch-framed glass wall for the Director's Office & Media Room, West squiggle walls, wooden bathroom screen, and undulating Auditorium.",
      target: [-1.0, 4.5, -0.5],
      yaw: 0.95,
      pitch: 0.78,
      dist: 68.0,
      fov: 42,
      ortho: false,
      section: null,
      trees: "off",
      sun: { doy: 264, hour: 14.50, caster: "cutaway", heliodon: false },
      hideLayers: ["7_Roof_And_Daylight_Scoop"]
    },
    mezzanine_pov: {
      group: "view",
      label: "4. Level 3 Workbench & Well POV",
      title: "Level 3 Reading Workbench, Stairwell Bookcase & Mezzanine Well",
      desc: "Standing behind Aalto's Level 3 matte-black linoleum workbench with Artek 60 stools and parapet-mounted mushroom lamps, looking across the open well to the counter-height stairwell bookcase, radial wood-slatted ceiling sector, and glazed Director/Media partition.",
      target: [1.20, 6.80, 0.22],
      yaw: 2.95,
      pitch: 0.11,
      dist: 13.5,
      fov: 60,
      ortho: false,
      section: null,
      sun: { doy: 172, hour: 8.75, caster: "envelope", heliodon: false },
      hideLayers: ["0_Regulating_Grid"]
    },
    sunken_well: {
      group: "view",
      label: "5. Mezzanine Workstations (-5'-4\")",
      title: "Mezzanine Outer-Arc Workstations, Artek 69 Chairs & Lamps",
      desc: "Elevated vantage looking down onto the -5'-4\" Mezzanine's slate-blue wool carpet, Aalto Artek 69 backrest chairs, cantilevered matte-black linoleum workbench, 3-shelf curved Aalto Reference Bookwall, and slate-grey-topped Level 2 radial bookcases.",
      target: [2.68, 9.72, -1.10],
      yaw: -2.79,
      pitch: 0.27,
      dist: 5.06,
      fov: 50,
      ortho: false,
      section: null,
      sun: { doy: 172, hour: 8.25, caster: "envelope", heliodon: false },
      hideLayers: ["0_Regulating_Grid"]
    },
    lounge_mthood: {
      group: "view",
      label: "6. East Prow & Mt. Hood Window",
      title: "East Prow (Axis E), Higher Fan Roof & Taller Auditorium",
      desc: "Oblique view of the razor-sharp 54.9° East buff-brick prow, Periodical Lounge Mt. Hood picture window with hemlock louvers, radial step-up to the higher Fan roof, and taller SE Auditorium block.",
      target: [10.0, 5.0, -0.2],
      yaw: 0.22,
      pitch: 0.25,
      dist: 55.0,
      fov: 45,
      ortho: false,
      section: null,
      trees: "solid",
      sun: { doy: 264, hour: 9.25, caster: "envelope", heliodon: false },
      hideLayers: ["0_Regulating_Grid"]
    },
    h_columns_north: {
      group: "view",
      label: "7. North H-Columns & Scupper Pockets",
      title: "Irregular Perimeter H-Columns & +7'-2\" Clerestory Wall",
      desc: "North-facing elevation view of Aalto's 3 distinct splayed H-columns (Sheets 06-a6, 11-a11 & 12-a12): monumental solid Level 3 buff-brick band below the high clerestory louvers, recessed rainwater scupper pockets, and the punched eye-level square Mt. Hood window inside H-Column D.",
      target: [-2.5, 21.5, -1.5],
      yaw: 1.74,
      pitch: 0.14,
      dist: 43.0,
      fov: 45,
      ortho: false,
      section: null,
      trees: "solid",
      sun: { doy: 172, hour: 6.92, caster: "envelope", heliodon: false },
      hideLayers: ["0_Regulating_Grid"]
    },
    alcove_mthood: {
      group: "view",
      label: "8. Entry Vista \u2192 H-Alcove Window",
      title: "Top-Floor Entry Vista \u2014 Stairwell Bookcase, +7'-2\" Clerestory & Mt. Hood Alcove Window",
      desc: "Entering Level 3 beside the Control Desk: looking past the counter-height birch stairwell bookcase and slatted radial bookcases straight down the Ray D radial aisle to H-Column D's eye-level square window framing Mt. Hood.",
      target: [7.77, 13.69, 1.54],
      yaw: -1.9675,
      pitch: 0.002,
      dist: 11.97,
      fov: 48,
      ortho: false,
      section: null,
      sun: { doy: 172, hour: 6.75, caster: "envelope", heliodon: false },
      hideLayers: ["0_Regulating_Grid"]
    },
    blockout_match: {
      group: "view",
      label: "9. SE Isometric Overview",
      title: "South-East Orthographic Isometric Overview",
      desc: "True parallel SE\u2192NW architectural isometric matching the original blockout orientation: taller SE Auditorium, lower terracotta Lobby roof, upward radial step to the higher Main Fan roof, sealed North Daylight Scoop, and Abbey hilltop campus.",
      target: [-1.85, 7.05, 0.00],
      yaw: -Math.PI / 4,
      pitch: Math.atan(1.0 / Math.SQRT2),
      dist: 82.5,
      fov: 42,
      ortho: true,
      section: null,
      trees: "ghost",
      sun: { doy: 264, hour: 13.85, caster: "envelope", heliodon: false },
      hideLayers: ["0_Regulating_Grid"]
    },
    campus_aerial: {
      group: "view",
      label: "10. Abbey Hilltop Campus Aerial",
      title: "Mount Angel Abbey Hilltop Campus Context (Surveyed Plan)",
      desc: "Wide monastic hilltop view looking Northeast across the surveyed Abbey Quad: Damian Center anchoring the West axis, Anselm Hall immediately West of Aalto's terraced Library, Aquinas Hall immediately East, Annunciation Hall & Saint Benedict Retreat Center South, and the Abbey Church, 118-ft Bell Tower & Monastery anchoring the East bluff.",
      target: [2.0, -52.0, 2.0],
      yaw: -2.42,
      pitch: 0.37,
      dist: 252.0,
      fov: 44,
      ortho: false,
      section: null,
      trees: "solid",
      sun: { doy: 264, hour: 15.0, caster: "envelope", heliodon: false },
      hideLayers: ["0_Regulating_Grid"]
    },
    control_glass_wall: {
      group: "view",
      label: "11. Control Desk, Slatted Ceiling & Glass Wall",
      title: "Radial Slatted Ceiling, Control Desk & Glazed Director/Media Wall",
      desc: "Interior view looking East across Aalto's slatted-end radial birch bookcase and curved Control Desk beneath the 1\"\u00d71\" radial wood-slatted ceiling sector toward the 14-bay birch-framed glass wall separating the Reading Room from the Director's Office & Media Room.",
      target: [6.65, 2.35, 1.74],
      yaw: 2.905,
      pitch: -0.036,
      dist: 11.12,
      fov: 56,
      ortho: false,
      section: null,
      sun: { doy: 172, hour: 9.25, caster: "envelope", heliodon: false },
      hideLayers: ["0_Regulating_Grid"]
    },
    auditorium_cutaway: {
      group: "view",
      label: "12. Lobby Screen, Squiggle Walls & Auditorium",
      title: "South Wing Cutaway — Bathroom Wood Screen, Squiggle Walls & Auditorium",
      desc: "Plan-oblique cutaway revealing the Lobby's freestanding S-curved birch coat-rack screen, Grid 4 glazed partition, polycentric smooth-birch Control Counter, Reference Area wavy wall, Front Offices, and Auditorium 327.",
      target: [2.5, -8.5, 0.8],
      yaw: -1.85,
      pitch: 0.76,
      dist: 46.0,
      fov: 44,
      ortho: false,
      section: { mode: "z", d: 2.55, flip: 1 },
      sun: { doy: 264, hour: 13.50, caster: "cutaway", heliodon: false },
      hideLayers: ["0_Regulating_Grid", "7_Roof_And_Daylight_Scoop"]
    },
    canopy_vestibule: {
      group: "view",
      label: "13. Entry Canopy, Cruciform Columns & Vestibule",
      title: "South Entry Canopy, Cruciform Timber-Stave Columns & 3-Door Vestibule",
      desc: "Low plaza approach highlighting Aalto's recessed white egg-crate coffered canopy soffit, cruciform steel downspout columns clad in 4 beveled timber staves stopping 10\" above concrete plinths (Sheet 28-a27), open steel pergolas, and 3-single-door glazed Vestibule 316.",
      target: [-2.4, -17.6, 1.85],
      yaw: -1.92,
      pitch: 0.04,
      dist: 12.8,
      fov: 54,
      ortho: false,
      section: null,
      trees: "solid",
      sun: { doy: 264, hour: 14.5, caster: "envelope", heliodon: false },
      hideLayers: ["0_Regulating_Grid"]
    },
    lobby_coat_screen: {
      group: "view",
      label: "14. Lobby 317 Coat Screen & Grid 4 Glass Wall",
      title: "Lobby 317 — Quarry Tile, S-Curved Coat Screen, 3×3 Ring Lights & Grid 4 Partition",
      desc: "Standing inside Lobby 317 looking Northwest across dark-brown quarry tile toward the freestanding 6'-6\" S-curved vertical birch coat-rack island, 3×3 Aalto tiered concentric-ring ceiling luminaires, full-width Grid 4 glazed Lobby-to-Entry partition, and sloped birch display vitrine.",
      target: [-4.6, -10.2, 1.55],
      yaw: -0.52,
      pitch: 0.03,
      dist: 9.2,
      fov: 66,
      ortho: false,
      section: null,
      sun: { doy: 264, hour: 13.5, caster: "envelope", heliodon: false },
      hideLayers: ["0_Regulating_Grid"]
    },
    auditorium_interior: {
      group: "view",
      label: "15. Auditorium 327 Ceiling Canopy & Stage",
      title: "Auditorium 327 — Floating Slatted Ceiling Canopy, Flared Stage Shell & Curved AV Wall",
      desc: "Interior view looking Southeast across concentric rows of Artek woven-webbing chairs toward Aalto's flared cantilevered horizontal-slat acoustic stage shell, grand piano, curved vertical-batten birch North wall, louvered clerestory ribbons, and floating open slatted-wood ceiling canopy with 9 flat-ring pendants (Sheet 10-a10).",
      target: [14.8, -15.4, 2.05],
      yaw: 2.46,
      pitch: 0.02,
      dist: 9.8,
      fov: 66,
      ortho: false,
      section: null,
      sun: { doy: 264, hour: 10.5, caster: "envelope", heliodon: false },
      hideLayers: ["0_Regulating_Grid"]
    },
    entry_control_counter: {
      group: "view",
      label: "16. Entry Steps, Control Counter & 7-Fin Wall",
      title: "Entry Area 318 & Polycentric Smooth-Birch Control Counter 319 (Sheet 27-a26)",
      desc: "Ascending through the Grid 4 glazed doors onto the carpeted Entry Area landing: 3 carpeted entry steps with flanking bronze wall handrails, Aalto's compass-arc polycentric smooth-birch Control Counter stepping +8\" up with matte-black top and raised bronze handrail, 7 angled birch louver fins in the West brick wall (24-a24), east–west birch barrier fence, and 2-tier slatted wood drum ceiling.",
      target: [-1.4, -1.2, 1.25],
      yaw: -0.82,
      pitch: 0.11,
      dist: 6.3,
      fov: 68,
      ortho: false,
      section: null,
      sun: { doy: 172, hour: 11.5, caster: "envelope", heliodon: false },
      hideLayers: ["0_Regulating_Grid"]
    },
    modular_bookcases_l3: {
      group: "view",
      label: "17. Modular Steel Stacks & 13-Batten Ends",
      title: "Level 3 Modular Cantilevered Steel Bookstacks & 13-Batten OPEN Birch End-Screens",
      desc: "Close-up along the Level 3 radial stack fan (Sheet 30-f2): 7 tiers of warm olive-grey folded steel shelves cantilevered off slim dark central slotted steel uprights (open front-to-back), dark steel top canopies, and Aalto's 13-batten OPEN vertical birch end-screens rising 5.5\" above the canopy with white call-number bars.",
      target: [2.8, 17.5, 1.15],
      yaw: -2.63,
      pitch: 0.05,
      dist: 6.2,
      fov: 56,
      ortho: false,
      section: null,
      sun: { doy: 172, hour: 9.5, caster: "envelope", heliodon: false },
      hideLayers: ["0_Regulating_Grid"]
    },
    level2_stacks_cutaway: {
      group: "view",
      label: "18. Level 2 3-Tier Stacks & Mezzanine Cutaway",
      title: "Level 2 Three-Tier Modular Steel Stacks (9+12+22) & Mezzanine Cove Cutaway",
      desc: "Cutaway beneath Level 3 exposing all three concentric Level 2 modular steel stack tiers (Sheet 29-f1: 9 inner-well stubs + 12 middle + 22 outer ranges with overhead linear fluorescent light bars and 13-batten open birch ends) framing the Mezzanine curved solid-birch Reference Bookwall and standoff parapet lamp rail.",
      target: [0.5, 11.5, -3.4],
      yaw: -1.57,
      pitch: 0.90,
      dist: 43.0,
      fov: 46,
      ortho: false,
      section: { mode: "z", d: -0.35, flip: 1 },
      trees: "off",
      sun: { doy: 172, hour: 11.0, caster: "cutaway", heliodon: false },
      hideLayers: ["0_Regulating_Grid", "4_Level_3_Reading_Room", "7_Roof_And_Daylight_Scoop"]
    },
    reference_wavy_wall: {
      group: "view",
      label: "19. Reference Area Wavy Plaster Wall & Ramp",
      title: "Reference Area #315 — Double-Inflected Wavy Plaster Wall, Ramp & Staff Door #323",
      desc: "Looking West-Southwest across the Reference Area (#315) Artek computer tables toward Aalto's sculptural double-inflected wavy white plaster wall (PLASTER PTN. TO MICROFILM) with bent birch baseboard, carpeted accessibility ramp, recessed glazed Staff Door #323, Grid 4 tackboard, and drum ceiling luminaires.",
      target: [-13.6, -3.0, 1.35],
      yaw: 0.28,
      pitch: 0.045,
      dist: 6.5,
      fov: 66,
      ortho: false,
      section: null,
      sun: { doy: 172, hour: 11.5, caster: "envelope", heliodon: false },
      hideLayers: ["0_Regulating_Grid"]
    },
    front_offices_cutaway: {
      group: "view",
      label: "20. Reference Wavy Wall & Front Offices Cutaway",
      title: "Level 3 Front Offices Cutaway — West Wing (#300–#315) & East Circ. Librarian (#322)",
      desc: "Oblique plan-cutaway spanning the entire Front Office zone (Sheets 05-a5, 15-a15, 16-a16, 24-a24): Dark/Print/Microfilm Labs #300–302, Reproduction #303, Cataloging #304, Librarian #308, glazed Secretary #307, Staff #310, Corridor #306 glass Lobby separation, Microfilm #311 Ray-A doors, Reference wavy wall, Control Counter, and Circ. Librarian #322 curved glazed wood-slat screen.",
      target: [-11.5, -5.8, 0.5],
      yaw: -1.68,
      pitch: 0.78,
      dist: 52.0,
      fov: 44,
      ortho: false,
      section: { mode: "z", d: 2.52, flip: 1 },
      trees: "off",
      sun: { doy: 264, hour: 14.0, caster: "cutaway", heliodon: false },
      hideLayers: ["0_Regulating_Grid", "7_Roof_And_Daylight_Scoop"]
    },

    // --- Curated Mount Angel (45.06° N, Plan N +26.8° NNE) Solar & Daylighting Studies ---
    sun_summer_noon: {
      group: "sun",
      label: "\u2600 Jun 21 \u00b7 12:00 \u2014 Conical Skylight Pools",
      title: "Summer Solstice Solar Noon (Az 180\u00b0 S, Alt 68.4\u00b0) \u2014 Skylight Shafts & Scoop Shielding",
      desc: "Oblique Section A-A with sealed Envelope shadows at June 21 solar noon: peak 68.4\u00b0 sun pours down the open conical skylight throats onto the Lobby & Control Desk while the South Canopy and North Daylight Scoop prevent direct reading-room glare.",
      target: [-3.6, 1.5, 0.35],
      yaw: -0.44,
      pitch: 0.24,
      dist: 22.5,
      fov: 48,
      ortho: false,
      section: { mode: "x", d: -3.41, flip: 1 },
      sun: { doy: 172, hour: 12.00, caster: "envelope", heliodon: false },
      hideLayers: ["0_Regulating_Grid"]
    },
    sun_morning_louvers: {
      group: "sun",
      label: "\u2600 Sep 21 \u00b7 08:30 \u2014 Mt. Hood Louver Stripes",
      title: "Equinox Morning (Az 119\u00b0 ESE, Alt 25.3\u00b0) \u2014 Periodical Lounge Sun Louvers",
      desc: "Low Eastern morning sun streaming through Aalto's exterior hemlock sun-louver bank on the East Mt. Hood picture window, casting crisp rhythmic shadow stripes across the Periodical Lounge floor and round birch reading tables.",
      target: [12.6, 4.2, 0.45],
      yaw: -2.65,
      pitch: 0.10,
      dist: 8.8,
      fov: 56,
      ortho: false,
      section: null,
      sun: { doy: 264, hour: 8.50, caster: "envelope", heliodon: false },
      hideLayers: ["0_Regulating_Grid"]
    },
    sun_summer_west: {
      group: "sun",
      label: "\u2600 Jun 21 \u00b7 18:20 \u2014 NW H-Column Sun Rake",
      title: "Summer Solstice Evening (Az 290\u00b0 WNW, Alt 13.0\u00b0) \u2014 NW Facade & H-Columns",
      desc: "At 45.06\u00b0 N (Plan N +26.8\u00b0 NNE), golden evening June sun swings 20\u00b0 North of Due West (True Az 290\u00b0 WNW), raking obliquely across Bays A\u2013B and B\u2013C so Aalto's splayed irregular H-column fins and wood louvers throw deep shadows across the glazing while Bay C\u2013D stays shaded.",
      target: [-8.5, 16.5, -1.0],
      yaw: 1.98,
      pitch: 0.18,
      dist: 44.0,
      fov: 45,
      ortho: false,
      section: null,
      sun: { doy: 172, hour: 18.33, caster: "envelope", heliodon: false },
      hideLayers: ["0_Regulating_Grid"]
    },
    sun_winter_heliodon: {
      group: "sun",
      label: "\u2600 Dec 21 \u00b7 14:15 \u2014 45.1\u00b0N Heliodon Dome",
      title: "Winter Solstice Heliodon Study (Az 212\u00b0 SSW, Alt 14.9\u00b0) \u2014 Seasonal Sun Paths",
      desc: "Full-site 3D True-North Heliodon (Plan/Reference North +26.8\u00b0 NNE per Sheet 02-A2) showing Mount Angel's Summer Solstice (68.4\u00b0), Equinox (44.9\u00b0), and Winter Solstice (21.5\u00b0) solar trajectories, hourly analemma spokes, and low golden December shadows across the Abbey bluff.",
      target: [-2.0, 3.0, 4.2],
      yaw: -1.18,
      pitch: 0.44,
      dist: 118.0,
      fov: 44,
      ortho: false,
      section: null,
      sun: { doy: 355, hour: 14.25, caster: "envelope", heliodon: true },
      hideLayers: ["0_Regulating_Grid"]
    },

    // --- Real-Time WebGL2 Architectural Section Presets ---
    section_aa: {
      group: "section",
      label: "\u00a7 A-A \u00b7 Longitudinal N\u2013S (Sheet 13)",
      title: "Section A-A — Longitudinal North\u2013South Cut (X = -11'-2\")",
      desc: "True orthographic WebGL2 section matching Alvar Aalto's Sheet 13: slicing through the South Entry Canopy, Lobby conical skylight throats, Control Desk & slatted drum, Curved North Daylight Scoop crescent, Sunken Well, and 3-tier North fan.",
      target: [-3.41, 4.2, -3.35],
      yaw: 0.0,
      pitch: 0.0,
      dist: 41.0,
      fov: 42,
      ortho: true,
      section: { mode: "x", d: -3.41, flip: 1 },
      sun: { doy: 172, hour: 12.17, caster: "envelope", heliodon: false },
      hideLayers: ["0_Regulating_Grid"]
    },
    section_well: {
      group: "section",
      label: "\u00a7 Well \u00b7 Transverse Reading Well Cut",
      title: "Transverse Reading Well Section-Perspective (Y = +17'-1\")",
      desc: "3D architectural section-perspective looking North across the Reading Well (-14'-0\"), Mezzanine outer-arc workstations & 3-shelf Reference Bookwall (-5'-4\"), U-turn radial well stairs (10R+16R), Level 3 parapet-mounted mushroom lamps, and North Daylight Scoop.",
      target: [1.5, 13.5, -2.6],
      yaw: -Math.PI / 2,
      pitch: 0.04,
      dist: 41.5,
      fov: 46,
      ortho: false,
      section: { mode: "y", d: 5.20, flip: -1 },
      sun: { doy: 172, hour: 9.50, caster: "envelope", heliodon: false },
      hideLayers: ["0_Regulating_Grid"]
    },
    section_bb: {
      group: "section",
      label: "\u00a7 B-B \u00b7 South Wing E\u2013W (Sheet 13)",
      title: "Section B-B — South Wing & Skylight Throats (Y = -26'-5\")",
      desc: "Orthographic East\u2013West section matching top of Sheet 13 (looking South): slicing cleanly through the Auditorium's undulating acoustic ceiling, Glazed Lobby, 6 flaring conical plaster skylight diffuser throats, and lower Mechanical / Bindery tiers.",
      target: [-8.5, -8.05, -2.8],
      yaw: Math.PI / 2,
      pitch: 0.0,
      dist: 56.0,
      fov: 42,
      ortho: true,
      section: { mode: "y", d: -8.05, flip: 1 },
      sun: { doy: 172, hour: 12.00, caster: "envelope", heliodon: false },
      hideLayers: ["0_Regulating_Grid"]
    },
    section_plan_l3: {
      group: "section",
      label: "\u00a7 Plan \u00b7 Level 3 Horizontal Cut (+7'-5\")",
      title: "Level 3 Architectural Plan-Section (Z = +7'-5\")",
      desc: "True North-up orthographic horizontal cut slicing through all perimeter brick walls, twin 18\"\u00d8 columns, and Aalto's 3 rotated irregular H-columns (B, C, D) in solid poch\u00e9 above the 15 radial birch bookstacks and sunken Reading Well.",
      target: [-4.5, 4.5, 0.0],
      yaw: -Math.PI / 2,
      pitch: 1.565,
      dist: 75.0,
      fov: 42,
      ortho: true,
      section: { mode: "z", d: 2.25, flip: 1 },
      sun: { doy: 264, hour: 14.75, caster: "cutaway", heliodon: false },
      hideLayers: ["0_Regulating_Grid"]
    },
    elev_east: {
      group: "section",
      label: "\u2190 East Elevation (Sheet 11)",
      title: "East Exterior Elevation — Periodical Lounge & Fan Step (Sheet 11-a11)",
      desc: "True orthographic elevation looking West onto Aalto's stepped East facade: Auditorium brick wall, Periodical Lounge Mt. Hood window wall, Fan Roof parapet transition, and East Daylight Scoop cheek.",
      target: [12.0, 2.0, -0.5],
      yaw: 0.0,
      pitch: 0.0,
      dist: 48.0,
      fov: 42,
      ortho: true,
      section: null,
      sun: { doy: 172, hour: 9.0, caster: "envelope", heliodon: false },
      hideLayers: ["0_Regulating_Grid"]
    },
    elev_west: {
      group: "section",
      label: "\u2192 West Elevation (Sheet 11)",
      title: "West Exterior Elevation — Three-Tier Fan & Service Wing (Sheet 11-a11)",
      desc: "True orthographic elevation looking East across the stepped West Hillside Wing, Level 1–3 Fan curtain walls, and curved Daylight Monitor end cheek.",
      target: [-10.0, 2.0, -0.5],
      yaw: Math.PI,
      pitch: 0.0,
      dist: 48.0,
      fov: 42,
      ortho: true,
      section: null,
      sun: { doy: 172, hour: 15.5, caster: "envelope", heliodon: false },
      hideLayers: ["0_Regulating_Grid"]
    },
    elev_north: {
      group: "section",
      label: "\u2193 North Elevation (Sheet 12)",
      title: "North Facade Elevation — Panoramic Fan Curtain Wall & Scoop (Sheet 12-a12)",
      desc: "True orthographic elevation looking South across the 4 faceted North Reading Bays, 3 exposed board-formed H-columns, timber sun-screen slats, and 52.4\u00b0 North Daylight Monitor.",
      target: [-3.5, 10.0, -1.5],
      yaw: Math.PI / 2,
      pitch: 0.0,
      dist: 58.0,
      fov: 42,
      ortho: true,
      section: null,
      sun: { doy: 172, hour: 17.5, caster: "envelope", heliodon: false },
      hideLayers: ["0_Regulating_Grid"]
    },
    elev_south: {
      group: "section",
      label: "\u2191 South Elevation (Sheet 12)",
      title: "South Entry Plaza Elevation — Marquee, Brick Wings & Auditorium (Sheet 12-a12)",
      desc: "True orthographic elevation looking North across the West Cataloging wing, South Entry Canopy pergola, Glazed Vestibule, 14 Conical Lantern peaks, and Auditorium.",
      target: [-6.0, -8.0, 2.0],
      yaw: -Math.PI / 2,
      pitch: 0.0,
      dist: 58.0,
      fov: 42,
      ortho: true,
      section: null,
      sun: { doy: 264, hour: 13.0, caster: "envelope", heliodon: false },
      hideLayers: ["0_Regulating_Grid"]
    }
  };

  const params = new URLSearchParams(window.location.search);
  if (params.get("studio") === "1") {
    document.body.classList.add("studio-mode");
  }
  if (params.get("hud") === "0") {
    document.body.classList.add("menus-hidden");
  }
  if (params.get("embed") === "1") {
    document.body.classList.add("menus-hidden");
    const hdr = document.querySelector(".suite-header-fixed");
    if (hdr) hdr.style.display = "none";
    const restoreBtn = document.getElementById("restoreUiBtn");
    if (restoreBtn) restoreBtn.style.display = "none";
    const hud = document.getElementById("hudCaption");
    if (hud) hud.style.display = "none";
  }

  const canvas = document.getElementById("glCanvas");
  let fixedW = params.has("w") ? parseInt(params.get("w"), 10) : (params.has("__studio_w") ? parseInt(params.get("__studio_w"), 10) : 0);
  let fixedH = params.has("h") ? parseInt(params.get("h"), 10) : (params.has("__studio_h") ? parseInt(params.get("__studio_h"), 10) : 0);
  if (fixedW > 0 && fixedH > 0) {
    canvas.style.width = fixedW + "px";
    canvas.style.height = fixedH + "px";
    canvas.style.right = "auto";
    canvas.style.bottom = "auto";
  }
  const gl = canvas.getContext("webgl2", {
    antialias: true,
    alpha: false,
    stencil: true,
    preserveDrawingBuffer: true
  });
  if (!gl) {
    document.getElementById("camTitle").textContent = "WebGL2 Not Available";
    return;
  }
  gl.vertexAttrib4f(7, 0.0, 0.0, 0.0, 1.0);

  const SHADOW_SIZE = Math.min(4096, gl.getParameter(gl.MAX_TEXTURE_SIZE));
  const shadowTex = gl.createTexture();
  gl.bindTexture(gl.TEXTURE_2D, shadowTex);
  gl.texImage2D(
    gl.TEXTURE_2D,
    0,
    gl.DEPTH_COMPONENT24,
    SHADOW_SIZE,
    SHADOW_SIZE,
    0,
    gl.DEPTH_COMPONENT,
    gl.UNSIGNED_INT,
    null
  );
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_COMPARE_MODE, gl.COMPARE_REF_TO_TEXTURE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_COMPARE_FUNC, gl.LEQUAL);
  gl.bindTexture(gl.TEXTURE_2D, null);

  const shadowFbo = gl.createFramebuffer();
  gl.bindFramebuffer(gl.FRAMEBUFFER, shadowFbo);
  gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, shadowTex, 0);
  gl.drawBuffers([gl.NONE]);
  gl.readBuffer(gl.NONE);
  gl.bindFramebuffer(gl.FRAMEBUFFER, null);

  // Shared 1024x1024 procedural botanical foliage sprite atlas (TEXTURE1) for Approach C trees
  const foliageTex = gl.createTexture();
  gl.bindTexture(gl.TEXTURE_2D, foliageTex);
  gl.texImage2D(
    gl.TEXTURE_2D,
    0,
    gl.RGBA,
    1,
    1,
    0,
    gl.RGBA,
    gl.UNSIGNED_BYTE,
    new Uint8Array([255, 255, 255, 255])
  );
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  gl.bindTexture(gl.TEXTURE_2D, null);

  let foliageAtlasLoaded = false;
  const foliageImg = new Image();
  foliageImg.onload = () => {
    gl.bindTexture(gl.TEXTURE_2D, foliageTex);
    gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, foliageImg);
    gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
    gl.generateMipmap(gl.TEXTURE_2D);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    gl.bindTexture(gl.TEXTURE_2D, null);
    foliageAtlasLoaded = true;
    requestRender();
  };
  foliageImg.onerror = () => {
    foliageAtlasLoaded = true;
  };
  foliageImg.src = "overlays/scene/textures/foliage_atlas.webp";

  // Shared directional build-clip GLSL helper (vertical walls/columns, linear beams, sectional slabs, temporary formwork, hillside excavation)
  const GLSL_BUILD_CLIP = `
    float buildThreshold(vec3 p, vec4 bp) {
      float mode = bp.z;
      if (mode < -0.5) {
        float tz = p.z;
        if (p.z <= -4.45) tz = mix(-7.44, -6.10, clamp((p.z + 7.45) / 3.00, 0.0, 1.0));
        else if (p.z <= -3.35) tz = p.z;
        else if (p.z <= -0.95) tz = mix(-2.80, -1.90, clamp((p.z + 3.35) / 2.40, 0.0, 1.0));
        else if (p.z <= 0.25) tz = p.z;
        else tz = mix(0.25, 3.50, clamp((p.z - 0.25) / 3.60, 0.0, 1.0));
        return max(tz, bp.x);
      }
      if (mode < 0.5) {
        return p.z;
      }
      if (mode < 1.5) {
        return mix(bp.x, bp.y, clamp(bp.w, 0.0, 1.0));
      }
      if (mode < 2.5) {
        float ang = atan(p.y, p.x);
        float uFan = clamp((2.98 - ang) / 2.82, 0.0, 0.9999);
        float nSec = max(1.0, abs(bp.w));
        float bayIdx = floor(uFan * nSec);
        float bayLocal = fract(uFan * nSec);
        float tSlab;
        if (bp.w > 0.0) {
          float rNorm = clamp((length(p.xy) - 3.5) / 25.0, 0.0, 1.0);
          tSlab = (bayIdx + 0.18 * bayLocal + 0.82 * rNorm) / nSec;
        } else {
          tSlab = (bayIdx + bayLocal) / nSec;
        }
        return mix(bp.x, bp.y, clamp(tSlab, 0.0, 1.0));
      }
      float uX = clamp((p.x - (-30.0)) / 52.0, 0.0, 0.9999);
      float nSecR = max(1.0, abs(bp.w));
      float bayIdxR = floor(uX * nSecR);
      float yNorm = clamp((p.y - (-19.0)) / 20.0, 0.0, 1.0);
      float tSlabR = (bayIdxR + 0.18 * fract(uX * nSecR) + 0.82 * yNorm) / nSecR;
      return mix(bp.x, bp.y, clamp(tSlabR, 0.0, 1.0));
    }

    bool isBuildClipped(vec3 p, vec4 bp, float clipZ) {
      float mode = bp.z;
      if (mode >= 3.5 && mode < 4.5) {
        if (clipZ > 50.0) return true;
        return (clipZ < bp.x) || (clipZ > bp.y);
      }
      if (clipZ > 50.0) return false;
      if (mode >= 4.5) {
        float tExc = clamp((clipZ - bp.x) / max(0.01, bp.y - bp.x), 0.0, 1.0);
        if (tExc <= 0.001) return false;
        if (tExc >= 0.999) return true;
        return p.z > mix(5.5, -13.0, tExc);
      }
      return buildThreshold(p, bp) > clipZ;
    }
  `;

  // --- Shaders (4096px Poisson PCF Solar Shadows + Dynamic Sky + Clip Plane + Stencil Poché + Heliodon) ---
  const VS_SHADOW = `#version 300 es
    layout(location=0) in vec3 aPos;
    layout(location=3) in vec4 aInstPosRot;
    layout(location=4) in vec4 aInstScale;
    layout(location=6) in vec2 aUv;
    layout(location=7) in vec4 aBuildParam;
    uniform mat4 uLightMVP;
    uniform int uInstanced;
    out vec3 vPos;
    out vec2 vUv;
    out vec4 vBuildParam;
    void main() {
      vec3 wPos = aPos;
      if (uInstanced == 1) {
        float c = cos(aInstPosRot.w);
        float s = sin(aInstPosRot.w);
        vec3 sp = aPos * aInstScale.xyz;
        wPos = vec3(c * sp.x - s * sp.y, s * sp.x + c * sp.y, sp.z) + aInstPosRot.xyz;
        vBuildParam = vec4(0.0, 0.0, 0.0, 1.0);
      } else {
        vBuildParam = aBuildParam;
      }
      vPos = wPos;
      vUv = aUv;
      gl_Position = uLightMVP * vec4(wPos, 1.0);
    }
  `;

  const FS_SHADOW = `#version 300 es
    precision highp float;
    in vec3 vPos;
    in vec2 vUv;
    in vec4 vBuildParam;
    uniform int uClipEnabled;
    uniform vec4 uClipPlane;
    uniform int uClip2Enabled;
    uniform vec4 uClip2Plane;
    uniform float uBuildClipZ;
    uniform sampler2D uFoliageAtlas;
    uniform int uUseAlphaTest;
    ${GLSL_BUILD_CLIP}
    void main() {
      if (uClipEnabled == 1 && dot(vPos, uClipPlane.xyz) > uClipPlane.w) {
        discard;
      }
      if (uClip2Enabled == 1 && dot(vPos, uClip2Plane.xyz) > uClip2Plane.w) {
        discard;
      }
      if (isBuildClipped(vPos, vBuildParam, uBuildClipZ)) {
        discard;
      }
      if (uUseAlphaTest == 1 && vUv.x > 0.001) {
        if (texture(uFoliageAtlas, vUv).a < 0.42) {
          discard;
        }
      }
    }
  `;

  const VS_SOLID = `#version 300 es
    layout(location=0) in vec3 aPos;
    layout(location=1) in vec3 aNrm;
    layout(location=2) in vec4 aCol;
    layout(location=3) in vec4 aInstPosRot;
    layout(location=4) in vec4 aInstScale;
    layout(location=5) in vec4 aInstCol;
    layout(location=6) in vec2 aUv;
    layout(location=7) in vec4 aBuildParam;
    uniform mat4 uMVP;
    uniform int uInstanced;
    out vec3 vPos;
    out vec3 vNrm;
    out vec4 vCol;
    out vec2 vUv;
    out float vInstRand;
    out vec4 vBuildParam;
    void main() {
      vec3 wPos = aPos;
      vec3 wNrm = aNrm;
      vec4 wCol = aCol;
      float instRand = 0.5;
      if (uInstanced == 1) {
        float c = cos(aInstPosRot.w);
        float s = sin(aInstPosRot.w);
        vec3 sp = aPos * aInstScale.xyz;
        wPos = vec3(c * sp.x - s * sp.y, s * sp.x + c * sp.y, sp.z) + aInstPosRot.xyz;
        vec3 sn = aNrm / max(aInstScale.xyz, vec3(1e-5));
        wNrm = normalize(vec3(c * sn.x - s * sn.y, s * sn.x + c * sn.y, sn.z));
        if (aInstScale.w > 0.5) {
          wCol = aInstCol;
        }
        instRand = fract(sin(dot(aInstPosRot.xy, vec2(12.9898, 78.233))) * 43758.5453);
        vBuildParam = vec4(0.0, 0.0, 0.0, 1.0);
      } else {
        vBuildParam = aBuildParam;
      }
      vPos = wPos;
      vNrm = wNrm;
      vCol = wCol;
      vUv = aUv;
      vInstRand = instRand;
      gl_Position = uMVP * vec4(wPos, 1.0);
    }
  `;

  const FS_SOLID = `#version 300 es
    precision highp float;
    in vec3 vPos;
    in vec3 vNrm;
    in vec4 vCol;
    in vec2 vUv;
    in float vInstRand;
    in vec4 vBuildParam;
    uniform vec3 uEye;
    uniform int uClipEnabled;
    uniform vec4 uClipPlane;
    uniform int uClip2Enabled;
    uniform vec4 uClip2Plane;
    uniform float uBuildClipZ;
    uniform float uFogScale;
    uniform vec3 uSunDir;
    uniform vec3 uSunColor;
    uniform float uSunUp;
    uniform int uShadowsEnabled;
    uniform mat4 uLightMVP;
    uniform float uShadowTexelWorld;
    uniform float uShadowFilterUV;
    uniform highp sampler2DShadow uShadowMap;
    uniform sampler2D uFoliageAtlas;
    uniform int uUseAlphaTest;
    uniform int uStructureMode;
    uniform float uAlphaScale;
    uniform float uLightsOn;
    out vec4 fragColor;

    const vec2 POISSON[16] = vec2[16](
      vec2(-0.94201624, -0.39906216),
      vec2( 0.94558609, -0.76890725),
      vec2(-0.09418410, -0.92938870),
      vec2( 0.34495938,  0.29387760),
      vec2(-0.91588581,  0.45771432),
      vec2(-0.81544232, -0.87912464),
      vec2(-0.38277543,  0.27676845),
      vec2( 0.97484398,  0.75648379),
      vec2( 0.44323325, -0.97511554),
      vec2( 0.53742981, -0.47373420),
      vec2(-0.26496911, -0.41893023),
      vec2( 0.79197514,  0.19090188),
      vec2(-0.24188840,  0.99706507),
      vec2(-0.81409955,  0.91437590),
      vec2( 0.19984126,  0.78641367),
      vec2( 0.14383161, -0.14100790)
    );

    float sampleSolarShadow(vec3 worldPos, vec3 N, float ndl) {
      if (uShadowsEnabled == 0 || ndl <= 0.0005 || uSunUp <= 0.001) {
        return 1.0;
      }
      vec3 sWorld = worldPos + N * (uShadowTexelWorld * (0.85 + 1.05 * (1.0 - ndl)));
      vec4 lClip = uLightMVP * vec4(sWorld, 1.0);
      vec3 sCoord = (lClip.xyz / lClip.w) * 0.5 + 0.5;
      if (sCoord.x <= 0.002 || sCoord.x >= 0.998 || sCoord.y <= 0.002 || sCoord.y >= 0.998 || sCoord.z <= 0.0 || sCoord.z >= 0.9995) {
        return 1.0;
      }
      float ign = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))));
      float ang = ign * 6.2831853;
      float ca = cos(ang), sa = sin(ang);
      mat2 rot = mat2(ca, sa, -sa, ca);
      float recvBias = 0.00028 + 0.00048 * (1.0 - ndl);
      float acc = 0.0;
      for (int i = 0; i < 16; i++) {
        vec2 off = (rot * POISSON[i]) * uShadowFilterUV;
        acc += texture(uShadowMap, vec3(sCoord.xy + off, sCoord.z - recvBias));
      }
      return acc * 0.0625;
    }

    ${GLSL_BUILD_CLIP}

    void main() {
      if (uClipEnabled == 1 && dot(vPos, uClipPlane.xyz) > uClipPlane.w) {
        discard;
      }
      if (uClip2Enabled == 1 && dot(vPos, uClip2Plane.xyz) > uClip2Plane.w) {
        discard;
      }
      if (isBuildClipped(vPos, vBuildParam, uBuildClipZ)) {
        discard;
      }
      vec3 base = vCol.rgb;
      float rawAlpha = vCol.a;
      bool isFoliageCard = (uUseAlphaTest == 1 && vUv.x > 0.001);
      if (isFoliageCard) {
        vec4 tex = texture(uFoliageAtlas, vUv);
        if (tex.a < 0.42) {
          discard;
        }
        float varScale = 0.90 + 0.18 * vInstRand;
        vec3 varTint = mix(vec3(0.96, 1.01, 0.98), vec3(1.04, 1.00, 0.96), vInstRand);
        base = tex.rgb * base * varScale * varTint;
      }
      if (rawAlpha > 1.5) {
        if (uLightsOn > 0.5) {
          fragColor = vec4(base * 1.18, 1.0);
          return;
        }
        // Artificial light turned off -> unlit frosted white acrylic/glass fixture
        base = vec3(0.84, 0.83, 0.80);
        rawAlpha = 1.0;
      }
      float alpha = rawAlpha * uAlphaScale;
      vec3 N = normalize(vNrm);
      if (uStructureMode == 1) {
        float horiz = smoothstep(0.65, 0.88, abs(N.z));
        float lift = 0.972 + 0.028 * smoothstep(0.06, 0.16, abs(fract(vPos.z * 3.28084) - 0.5) * 2.0);
        vec3 vertConc = vec3(0.76, 0.74, 0.70) * lift;
        vec3 slabConc = vec3(0.67, 0.66, 0.62);
        base = mix(vertConc, slabConc, horiz);
        if (uBuildClipZ < 50.0 && vBuildParam.z < 3.5) {
          float wetCure = smoothstep(0.0, 0.35, uBuildClipZ - buildThreshold(vPos, vBuildParam));
          base = mix(base * vec3(0.74, 0.73, 0.70), base, wetCure);
        }
      }
      vec3 V = normalize(uEye - vPos);
      if (!gl_FrontFacing) {
        N = -N;
        if (uBuildClipZ < 50.0 && !isFoliageCard) {
          base = vec3(0.62, 0.60, 0.57);
        } else if (alpha >= 0.99 && !isFoliageCard) {
          base *= 0.66;
        }
      }

      vec3 sunDir = normalize(uSunDir);
      vec3 fillDir = normalize(vec3(-sunDir.x * 0.65, 0.58, 0.58));
      float ndl = max(dot(N, sunDir), 0.0);
      float ndlEff = isFoliageCard ? max(dot(N, sunDir) * 0.70 + 0.30, 0.0) : ndl;
      float ndf = max(dot(N, fillDir), 0.0);
      float hemi = 0.50 + 0.50 * N.z;

      float shadowRaw = (alpha >= 0.96) ? sampleSolarShadow(vPos, N, ndl) : 1.0;
      float shadow = isFoliageCard ? mix(0.46, 1.0, shadowRaw) : shadowRaw;

      vec3 wellPos = vec3(0.45, 10.2, 4.4);
      vec3 toWell = wellPos - vPos;
      float wellDist = length(toWell);
      float scoopGlow = (26.0 / (16.0 + wellDist * wellDist)) * (0.45 + 0.55 * max(dot(N, normalize(vec3(0.0, 0.35, -0.65))), 0.25));

      float daySky = 0.28 + 0.72 * uSunUp;
      // Soft warm interior artificial fill inside the library footprint when Lights are ON (Hotkey L)
      float inX = smoothstep(-41.0, -34.0, vPos.x) * (1.0 - smoothstep(20.0, 29.0, vPos.x));
      float inY = smoothstep(-21.0, -15.0, vPos.y) * (1.0 - smoothstep(24.0, 31.0, vPos.y));
      float inZ = smoothstep(-9.5, -8.5, vPos.z) * (1.0 - smoothstep(4.6, 5.4, vPos.z));
      float intMask = inX * inY * inZ;
      vec3 artFill = vec3(1.00, 0.94, 0.82) * (0.20 * uLightsOn * intMask);
      float ambScale = mix(0.84, 1.0, uLightsOn);
      vec3 ambient = mix(vec3(0.39, 0.41, 0.46), vec3(0.55, 0.61, 0.71), hemi) * daySky * ambScale;
      vec3 sunCol = uSunColor * (0.76 * ndlEff * shadow * uSunUp);
      vec3 fillCol = vec3(0.54, 0.65, 0.82) * (0.20 * ndf * daySky);
      vec3 intBounce = vec3(0.97, 0.95, 0.90) * scoopGlow * (0.14 + 0.28 * daySky) + artFill;
      vec3 foliageTrans = isFoliageCard
        ? (uSunColor * base * (0.28 * pow(max(dot(-V, sunDir), 0.0), 2.5) * uSunUp + 0.14 * shadow * uSunUp))
        : vec3(0.0);

      vec3 H = normalize(sunDir + V);
      float specStrength = isFoliageCard ? 0.04 : ((rawAlpha < 0.95) ? 0.55 : ((uAlphaScale < 0.95) ? 0.04 : 0.10));
      float spec = pow(max(dot(N, H), 0.0), 36.0) * specStrength * shadow * uSunUp;

      vec3 lit = base * (ambient + sunCol + fillCol + intBounce) + foliageTrans + vec3(spec);

      float camDist = length(uEye - vPos);
      float fog = clamp((camDist - 125.0) / 260.0, 0.0, 0.30) * uFogScale;
      vec3 fogTint = mix(vec3(0.28, 0.34, 0.46), vec3(0.76, 0.83, 0.90), daySky);
      lit = mix(lit, fogTint, fog);

      lit = lit / (lit + vec3(0.88)) * 1.62;
      lit = pow(clamp(lit, 0.0, 1.0), vec3(0.94));
      fragColor = vec4(lit, clamp(alpha, 0.0, 1.0));
    }
  `;

  const VS_EDGE = `#version 300 es
    layout(location=0) in vec3 aPos;
    layout(location=3) in vec4 aInstPosRot;
    layout(location=4) in vec4 aInstScale;
    layout(location=7) in vec4 aBuildParam;
    uniform mat4 uMVP;
    uniform vec3 uEye;
    uniform float uOrthoEdgeAlpha;
    uniform int uInstanced;
    out vec3 vPos;
    out float vDist;
    out vec4 vBuildParam;
    void main() {
      vec3 wPos = aPos;
      if (uInstanced == 1) {
        float c = cos(aInstPosRot.w);
        float s = sin(aInstPosRot.w);
        vec3 sp = aPos * aInstScale.xyz;
        wPos = vec3(c * sp.x - s * sp.y, s * sp.x + c * sp.y, sp.z) + aInstPosRot.xyz;
        vBuildParam = vec4(0.0, 0.0, 0.0, 1.0);
      } else {
        vBuildParam = aBuildParam;
      }
      vPos = wPos;
      vec3 toEye = uEye - wPos;
      vDist = length(toEye);
      vec3 pullPos = uOrthoEdgeAlpha > 0.0
        ? wPos
        : wPos + (toEye / max(vDist, 0.001)) * clamp(vDist * 0.00045, 0.006, 0.045);
      gl_Position = uMVP * vec4(pullPos, 1.0);
      if (uOrthoEdgeAlpha > 0.0) {
        gl_Position.z -= 0.00008 * gl_Position.w;
      }
    }
  `;

  const FS_EDGE = `#version 300 es
    precision highp float;
    in vec3 vPos;
    in float vDist;
    in vec4 vBuildParam;
    uniform int uClipEnabled;
    uniform vec4 uClipPlane;
    uniform int uClip2Enabled;
    uniform vec4 uClip2Plane;
    uniform float uBuildClipZ;
    uniform float uOrthoEdgeAlpha;
    out vec4 fragColor;
    ${GLSL_BUILD_CLIP}

    void main() {
      if (uClipEnabled == 1 && dot(vPos, uClipPlane.xyz) > uClipPlane.w) {
        discard;
      }
      if (uClip2Enabled == 1 && dot(vPos, uClip2Plane.xyz) > uClip2Plane.w) {
        discard;
      }
      if (isBuildClipped(vPos, vBuildParam, uBuildClipZ)) {
        discard;
      }
      float a = uOrthoEdgeAlpha > 0.0 ? uOrthoEdgeAlpha : clamp(0.34 - vDist * 0.0022, 0.08, 0.30);
      fragColor = vec4(0.10, 0.12, 0.16, a);
    }
  `;

  const VS_HELIODON = `#version 300 es
    layout(location=0) in vec3 aPos;
    layout(location=1) in vec4 aCol;
    uniform mat4 uMVP;
    out vec4 vCol;
    void main() {
      vCol = aCol;
      gl_Position = uMVP * vec4(aPos, 1.0);
      gl_Position.z -= 0.00003 * gl_Position.w;
    }
  `;

  const FS_HELIODON = `#version 300 es
    precision highp float;
    in vec4 vCol;
    out vec4 fragColor;
    void main() {
      fragColor = vCol;
    }
  `;

  // Minimal Stencil-Volume Shader (discards clipped half-space, writes 0 color)
  const VS_STENCIL = `#version 300 es
    layout(location=0) in vec3 aPos;
    layout(location=3) in vec4 aInstPosRot;
    layout(location=4) in vec4 aInstScale;
    uniform mat4 uMVP;
    uniform int uInstanced;
    out vec3 vPos;
    void main() {
      vec3 wPos = aPos;
      if (uInstanced == 1) {
        float c = cos(aInstPosRot.w);
        float s = sin(aInstPosRot.w);
        vec3 sp = aPos * aInstScale.xyz;
        wPos = vec3(c * sp.x - s * sp.y, s * sp.x + c * sp.y, sp.z) + aInstPosRot.xyz;
      }
      vPos = wPos;
      gl_Position = uMVP * vec4(wPos, 1.0);
    }
  `;

  const FS_STENCIL = `#version 300 es
    precision highp float;
    in vec3 vPos;
    uniform vec4 uClipPlane;
    out vec4 fragColor;
    void main() {
      if (dot(vPos, uClipPlane.xyz) > uClipPlane.w) {
        discard;
      }
      fragColor = vec4(0.0);
    }
  `;

  // Architectural Poché Cap Shader (solid building poché + 45° diagonal earth subgrade hatching)
  const VS_CAP = `#version 300 es
    layout(location=0) in vec3 aPos;
    uniform mat4 uMVP;
    uniform float uDepthBias;
    out vec3 vPos;
    void main() {
      vPos = aPos;
      gl_Position = uMVP * vec4(aPos, 1.0);
      gl_Position.z += uDepthBias * gl_Position.w;
    }
  `;

  const FS_CAP = `#version 300 es
    precision highp float;
    in vec3 vPos;
    uniform vec3 uCapColor;
    uniform int uIsEarth;
    uniform vec3 uT1;
    uniform vec3 uT2;
    out vec4 fragColor;
    void main() {
      vec3 col = uCapColor;
      if (uIsEarth == 1) {
        // Classic 45° architectural section earth hatching
        float u = dot(vPos, uT1) + dot(vPos, uT2);
        float stripe = smoothstep(0.35, 0.55, abs(fract(u * 1.35) - 0.5) * 2.0);
        col = mix(col * 0.78, col * 1.04, stripe);
      }
      fragColor = vec4(col, 1.0);
    }
  `;

  const VS_SKY = `#version 300 es
    out vec2 vUV;
    void main() {
      vec2 p = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2);
      vUV = p;
      gl_Position = vec4(p * 2.0 - 1.0, 0.9999, 1.0);
    }
  `;

  const FS_SKY = `#version 300 es
    precision highp float;
    in vec2 vUV;
    uniform float uSunAltDeg;
    uniform vec3 uSunDir;
    uniform vec3 uSunColor;
    uniform vec3 uCamFwd;
    uniform vec3 uCamRight;
    uniform vec3 uCamUp;
    uniform float uTanHalfFov;
    uniform float uAspect;
    uniform vec2 uShift;
    uniform int uIsOrtho;
    out vec4 fragColor;

    float angDiff(float a, float b) {
      return mod(a - b + 540.0, 360.0) - 180.0;
    }

    float hash2(vec2 p) {
      return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453123);
    }

    float vnoise2(vec2 p) {
      vec2 i = floor(p);
      vec2 f = fract(p);
      vec2 u = f * f * (3.0 - 2.0 * f);
      return mix(
        mix(hash2(i), hash2(i + vec2(1.0, 0.0)), u.x),
        mix(hash2(i + vec2(0.0, 1.0)), hash2(i + vec2(1.0, 1.0)), u.x),
        u.y
      );
    }

    // 100% seamless 360-degree periodic ridge FBM on unit horizon circle
    float fbmCircle(vec2 dirXY, float freq, float seed) {
      vec2 p = dirXY * freq + vec2(seed, seed * 1.37);
      return 0.56 * vnoise2(p) + 0.29 * vnoise2(p * 2.07 + 13.1) + 0.15 * vnoise2(p * 4.19 + 29.7);
    }

    void main() {
      float dayT = smoothstep(-5.5, 22.0, uSunAltDeg);
      float goldT = smoothstep(-3.0, 8.0, uSunAltDeg) * (1.0 - smoothstep(9.0, 26.0, uSunAltDeg));
      float alpenT = smoothstep(-3.0, 2.5, uSunAltDeg) * (1.0 - smoothstep(4.5, 14.0, uSunAltDeg));

      vec3 horizonDay = mix(vec3(0.82, 0.87, 0.92), vec3(0.96, 0.78, 0.62), goldT * 0.70);
      vec3 zenithDay  = mix(vec3(0.39, 0.56, 0.78), vec3(0.31, 0.46, 0.70), goldT * 0.45);
      vec3 horizon    = mix(vec3(0.16, 0.21, 0.33), horizonDay, dayT);
      vec3 zenith     = mix(vec3(0.07, 0.10, 0.19), zenithDay, dayT);
      vec3 groundBase = mix(vec3(0.14, 0.17, 0.23), vec3(0.60, 0.66, 0.69), dayT);

      // Keep clean drafting background in orthographic architectural section/plan views
      if (uIsOrtho == 1) {
        float tOrtho = clamp((vUV.y - 0.35) / 0.65, 0.0, 1.0);
        vec3 colOrtho = vUV.y >= 0.35 ? mix(horizon, zenith, pow(tOrtho, 0.75)) : mix(groundBase, horizon, vUV.y / 0.35);
        fragColor = vec4(colOrtho, 1.0);
        return;
      }

      vec2 ndc = vUV * 2.0 - 1.0;
      vec3 ray = normalize(
        uCamFwd +
        (ndc.x - uShift.x) * uAspect * uTanHalfFov * uCamRight +
        (ndc.y - uShift.y) * uTanHalfFov * uCamUp
      );

      float elevDeg = degrees(asin(clamp(ray.z, -1.0, 1.0)));
      vec2 dirXY = normalize(ray.xy + vec2(1e-6, 0.0));
      float azXY = degrees(atan(dirXY.y, dirXY.x)); // +X = 0 deg (116.81 ESE), +Y = 90 deg (26.81 NNE)
      vec3 sDir = normalize(uSunDir);
      float sunCos = clamp(dot(ray, sDir), -1.0, 1.0);

      // 1. Atmospheric Sky Dome + Solar Mie Glow & Subtle High Cirrus
      float skyT = clamp(elevDeg / 58.0, 0.0, 1.0);
      vec3 skyCol = mix(horizon, zenith, pow(skyT, 0.66));

      float mie = pow(max(0.0, sunCos), 7.0) * (0.16 + 0.28 * goldT) * smoothstep(-4.0, 6.0, uSunAltDeg);
      float sunDisc = pow(max(0.0, sunCos), 380.0) * 0.40 * smoothstep(-1.0, 4.0, uSunAltDeg);
      vec3 glowHue = mix(vec3(1.0, 0.94, 0.84), vec3(1.0, 0.68, 0.44), goldT);
      skyCol += glowHue * (mie + sunDisc);

      if (elevDeg > 1.5) {
        float cirrusBand = smoothstep(2.5, 15.0, elevDeg) * (1.0 - smoothstep(24.0, 54.0, elevDeg));
        float cWave = fbmCircle(dirXY, 4.5, 7.3 + elevDeg * 0.12);
        float wisps = smoothstep(0.56, 0.84, cWave) * cirrusBand * (0.06 + 0.06 * goldT) * dayT;
        skyCol = mix(skyCol, mix(vec3(0.95, 0.97, 1.0), vec3(1.0, 0.82, 0.68), goldT), wisps);
      }

      // Below-horizon distant Willamette Valley floor + soft morning/evening mist
      vec3 valleyTint = mix(vec3(0.13, 0.16, 0.21), vec3(0.52, 0.58, 0.55), dayT);
      float valleyDepth = clamp(-elevDeg / 14.0, 0.0, 1.0);
      float patchNoise = vnoise2(dirXY * 28.0 + vec2(elevDeg * 1.8));
      valleyTint *= (0.96 + 0.07 * patchNoise);
      vec3 mistBand = mix(horizon, glowHue, goldT * 0.24);
      vec3 col = elevDeg >= 0.0
        ? skyCol
        : mix(mistBand, valleyTint, pow(valleyDepth, 0.58));

      // 2. Surveyed Cascade Stratovolcanoes & Foothills (26.81 deg NNE Abbey Grid Rotation; 45.0579 N, 122.7755 W)
      if (elevDeg > -2.5 && elevDeg < 8.5) {
        float px = clamp(fwidth(elevDeg), 0.015, 0.10);

        // Cascade range envelope centered ENE (azXY = 35 deg), spanning SE (-65) to N (+135)
        float dCascCenter = abs(angDiff(azXY, 35.0));
        float cascEnv = 1.0 - smoothstep(68.0, 112.0, dCascCenter);
        float cascH = 0.22 + cascEnv * (0.62 + 0.62 * fbmCircle(dirXY, 9.5, 5.7));

        // --- A. High Glaciated Cascade Volcanoes (88 - 162 km, rising out of Cascade crest) ---
        float peakH = -10.0;
        float peakCenter = 49.7;
        float peakDistKm = 91.6;
        float snowLine = 1.25;

        // Mt. Hood (Wy'east): 91.6 km, True 67.1 ENE -> XY = 49.7 deg
        float dHood = angDiff(azXY, 49.7);
        if (abs(dHood) < 9.5) {
          float wH = dHood > 0.0 ? 4.10 : 5.35; // Steeper N Coe/Eliot ridge, longer S Timberline apron
          float uH = abs(dHood) / wH;
          float coneH = uH < 1.0 ? pow(1.0 - uH, 1.58) : 0.0;
          float apronH = 0.42 * exp(-0.09 * dHood * dHood);
          float hornH = 0.22 * exp(-11.0 * dHood * dHood);
          float barrettN = 0.085 * exp(-5.5 * (dHood - 0.95) * (dHood - 0.95));
          float craterNotchS = -0.065 * exp(-14.0 * (dHood + 0.52) * (dHood + 0.52))
                               + 0.052 * exp(-18.0 * (dHood + 0.85) * (dHood + 0.85));
          float h = 0.72 + 2.55 * max(coneH, apronH * 0.65) + hornH + barrettN + craterNotchS;
          if (h > peakH) { peakH = h; peakCenter = 49.7; peakDistKm = 91.6; snowLine = 1.32; }
        }

        // Mt. Jefferson (Seekseekqua): 87.9 km, True 118.7 ESE -> XY = -1.9 deg
        float dJeff = angDiff(azXY, -1.9);
        if (abs(dJeff) < 8.0) {
          float uJ = abs(dJeff) / 4.20;
          float coneJ = uJ < 1.0 ? pow(1.0 - uJ, 1.62) : 0.0;
          float apronJ = 0.36 * exp(-0.11 * dJeff * dJeff);
          float pinnacleJ = 0.22 * exp(-15.0 * dJeff * dJeff)
                          + 0.08 * exp(-9.0 * (dJeff - 0.68) * (dJeff - 0.68));
          float h = 0.66 + 2.28 * max(coneJ, apronJ * 0.60) + pinnacleJ;
          if (h > peakH) { peakH = h; peakCenter = -1.9; peakDistKm = 87.9; snowLine = 1.30; }
        }

        // Mt. Adams (Pahto): 161.8 km, True 37.7 NE -> XY = 79.1 deg
        float dAdams = angDiff(azXY, 79.1);
        if (abs(dAdams) < 6.0) {
          float uA = abs(dAdams) / 3.80;
          float domeA = uA < 1.0 ? pow(1.0 - pow(uA, 1.85), 0.95) : 0.0;
          float h = 0.58 + 1.18 * domeA;
          if (h > peakH) { peakH = h; peakCenter = 79.1; peakDistKm = 161.8; snowLine = 0.98; }
        }

        // Mt. St. Helens (Lawetlat'la): 133.9 km, True 19.5 NNE -> XY = 97.3 deg
        float dHelens = angDiff(azXY, 97.3);
        if (abs(dHelens) < 5.0) {
          float uS = abs(dHelens) / 3.10;
          float rawCone = uS < 1.0 ? (1.0 - pow(uS, 1.32)) : 0.0;
          float rimFlat = min(rawCone, 0.66) / 0.66;
          float craterDip = -0.05 * exp(-4.5 * dHelens * dHelens);
          float h = 0.50 + 0.88 * rimFlat + craterDip;
          if (h > peakH) { peakH = h; peakCenter = 97.3; peakDistKm = 133.9; snowLine = 0.88; }
        }

        // Three Sisters: 128.0 km, True 141.8 SE -> XY = -25.0 deg
        float dSis = angDiff(azXY, -25.0);
        if (abs(dSis) < 5.5) {
          float h = 0.58 + 0.88 * exp(-0.85 * (dSis + 1.0) * (dSis + 1.0))
                  + 0.78 * exp(-1.1 * (dSis - 0.35) * (dSis - 0.35))
                  + 0.82 * exp(-0.95 * (dSis - 1.55) * (dSis - 1.55));
          if (h > peakH) { peakH = h; peakCenter = -25.0; peakDistKm = 128.0; snowLine = 0.96; }
        }

        if (peakH > 0.05) {
          float maskPeak = smoothstep(elevDeg - px, elevDeg + px, peakH);
          if (maskPeak > 0.001) {
            float dRel = angDiff(azXY, peakCenter);
            vec2 toViewer = -dirXY;
            vec2 leftCCW = vec2(-dirXY.y, dirXY.x);
            float ridgeFlutes = 0.14 * (fbmCircle(dirXY, 42.0, 11.2) - 0.5);
            float flank = clamp(dRel / 2.6 + ridgeFlutes, -1.0, 1.0);
            vec2 hNrm = normalize(toViewer * 0.72 + leftCCW * (flank * 0.85));
            vec3 pNrm = normalize(vec3(hNrm * 0.82, 0.57));

            float nDotL = max(0.0, dot(pNrm, sDir));
            float rimBacklight = pow(max(0.0, dot(dirXY, normalize(sDir.xy + vec2(1e-5)))), 3.0)
                               * smoothstep(peakH - 0.45, peakH, elevDeg);

            // Smooth glacial snow lobes (no high-freq vertical stripes)
            float glacierLobe = 0.18 * (fbmCircle(dirXY, 26.0, 3.4) - 0.48);
            float snowMask = smoothstep(snowLine - 0.18, snowLine + 0.30, elevDeg + glacierLobe);

            vec3 rockAlbedo = vec3(0.32, 0.36, 0.48);
            vec3 snowShadow = mix(vec3(0.60, 0.69, 0.85), vec3(0.68, 0.58, 0.76), alpenT);
            vec3 snowLit = mix(vec3(0.99, 0.995, 1.00), vec3(1.00, 0.72, 0.58), alpenT * 0.92);
            vec3 surfSnow = mix(snowShadow, snowLit, clamp(nDotL * 1.25 + 0.18, 0.0, 1.0));
            surfSnow += glowHue * (rimBacklight * 0.34 * smoothstep(-2.0, 15.0, uSunAltDeg));

            vec3 surfRock = mix(rockAlbedo * 0.75, rockAlbedo * 1.22, nDotL);
            vec3 peakLit = mix(surfRock, surfSnow, snowMask);
            peakLit *= mix(0.28, 1.0, dayT);

            // Aerial perspective: snowcap stays luminous while rocky lower base melts into horizon haze
            float baseHaze = clamp(0.42 + (peakDistKm - 90.0) * 0.0034 - 0.08 * alpenT, 0.36, 0.76);
            float hazeAmt = mix(clamp(baseHaze + 0.24, 0.0, 0.86), baseHaze, snowMask);
            vec3 peakFinal = mix(peakLit, horizon, hazeAmt);
            col = mix(col, peakFinal, maskPeak);
          }
        }

        // --- B. Mid-Distance Western Cascade Crest (40 - 65 km, seamless 360) ---
        float maskCasc = smoothstep(elevDeg - px, elevDeg + px, cascH);
        if (maskCasc > 0.001) {
          vec3 cascShade = mix(vec3(0.14, 0.18, 0.28), vec3(0.44, 0.54, 0.70), dayT);
          cascShade = mix(cascShade, glowHue * 0.65, (goldT * 0.22 + alpenT * 0.18) * max(0.2, sunCos * 0.5 + 0.5));
          float baseMist = smoothstep(cascH, cascH - 0.52, elevDeg) * (0.30 + 0.26 * goldT);
          vec3 cascFinal = mix(cascShade, horizon, clamp(0.66 + baseMist * 0.22, 0.0, 0.92));
          col = mix(col, cascFinal, maskCasc);
        }

        // --- C. Near Foothills: Silverton/Abiqua Hills (East) & Oregon Coast Range (West) ---
        float eastHills = 1.0 - smoothstep(55.0, 105.0, abs(angDiff(azXY, 25.0)));
        float coastRange = 1.0 - smoothstep(42.0, 88.0, abs(angDiff(azXY, 185.0)));
        float nearH = 0.16
          + eastHills * (0.26 + 0.34 * fbmCircle(dirXY, 12.5, 19.4))
          + coastRange * (0.26 + 0.34 * fbmCircle(dirXY, 10.5, 63.1));
        float maskNear = smoothstep(elevDeg - px, elevDeg + px, nearH);
        if (maskNear > 0.001) {
          vec3 firShadow = mix(vec3(0.11, 0.15, 0.21), vec3(0.34, 0.44, 0.50), dayT);
          float ridgeCrest = smoothstep(nearH - 0.24, nearH, elevDeg);
          vec3 nearFinal = mix(firShadow, horizon, 0.56 + 0.16 * (1.0 - ridgeCrest));
          col = mix(col, nearFinal, maskNear);
        }
      }

      fragColor = vec4(col, 1.0);
    }
  `;

  function compileProg(vsSrc, fsSrc) {
    const vs = gl.createShader(gl.VERTEX_SHADER);
    gl.shaderSource(vs, vsSrc);
    gl.compileShader(vs);
    if (!gl.getShaderParameter(vs, gl.COMPILE_STATUS)) {
      console.error("VS compile error:", gl.getShaderInfoLog(vs));
    }
    const fs = gl.createShader(gl.FRAGMENT_SHADER);
    gl.shaderSource(fs, fsSrc);
    gl.compileShader(fs);
    if (!gl.getShaderParameter(fs, gl.COMPILE_STATUS)) {
      console.error("FS compile error:", gl.getShaderInfoLog(fs));
    }
    const p = gl.createProgram();
    gl.attachShader(p, vs);
    gl.attachShader(p, fs);
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) {
      console.error("Program link error:", gl.getProgramInfoLog(p));
    }
    return p;
  }

  const VS_SEC_IMG = `#version 300 es
    layout(location=0) in vec3 aPos;
    layout(location=1) in vec2 aUv;
    uniform mat4 uMVP;
    out vec2 vUv;
    void main() {
      gl_Position = uMVP * vec4(aPos, 1.0);
      vUv = aUv;
    }
  `;

  const FS_SEC_IMG = `#version 300 es
    precision highp float;
    in vec2 vUv;
    uniform sampler2D uTex;
    uniform float uAlpha;
    out vec4 fragColor;
    void main() {
      vec4 tex = texture(uTex, vUv);
      float a = tex.a * uAlpha;
      if (a < 0.01) discard;
      fragColor = vec4(tex.rgb, a);
    }
  `;

  const progShadow = compileProg(VS_SHADOW, FS_SHADOW);
  const progSolid = compileProg(VS_SOLID, FS_SOLID);
  const progEdge = compileProg(VS_EDGE, FS_EDGE);
  const progHeliodon = compileProg(VS_HELIODON, FS_HELIODON);
  const progStencil = compileProg(VS_STENCIL, FS_STENCIL);
  const progCap = compileProg(VS_CAP, FS_CAP);
  const progSky = compileProg(VS_SKY, FS_SKY);
  const progSecImg = compileProg(VS_SEC_IMG, FS_SEC_IMG);
  const emptyVao = gl.createVertexArray();

  // Dynamic 3D textured quad VAO for live Section-Match archival drawing overlays
  const secImgVao = gl.createVertexArray();
  const secImgBuf = gl.createBuffer();
  gl.bindVertexArray(secImgVao);
  gl.bindBuffer(gl.ARRAY_BUFFER, secImgBuf);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(30), gl.DYNAMIC_DRAW);
  gl.enableVertexAttribArray(0);
  gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 20, 0);
  gl.enableVertexAttribArray(1);
  gl.vertexAttribPointer(1, 2, gl.FLOAT, false, 20, 12);
  gl.bindVertexArray(null);

  const SEC_OVERLAY_SPECS = {
    scoop_18a18: {
      url: "overlays/section_match_scoop_18a18.png",
      rMinFt: 20.05,
      rMaxFt: 44.05,
      zMinFt: 9.70,
      zMaxFt: 21.70
    }
  };
  const secOverlayCache = new Map();
  let secOverlay = { id: "off", alpha: 0.0, radialDeg: 90.0 };

  function ensureSecOverlayTexture(id) {
    if (!id || id === "off" || !SEC_OVERLAY_SPECS[id]) return Promise.resolve(null);
    const existing = secOverlayCache.get(id);
    if (existing) return existing.promise;
    const spec = SEC_OVERLAY_SPECS[id];
    const tex = gl.createTexture();
    const rec = { tex, loaded: false, promise: null };
    rec.promise = new Promise((resolve) => {
      const img = new Image();
      img.onload = () => {
        gl.bindTexture(gl.TEXTURE_2D, tex);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
        gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, img);
        gl.generateMipmap(gl.TEXTURE_2D);
        gl.bindTexture(gl.TEXTURE_2D, null);
        rec.loaded = true;
        requestRender();
        resolve(rec);
      };
      img.onerror = () => resolve(null);
      img.src = spec.url;
    });
    secOverlayCache.set(id, rec);
    return rec.promise;
  }

  // Scriptorium World-Space 3D Detail Placements (Textured Crops + Material-Coded Vectors)
  let scriptoriumPlacements = [];
  const scriptoriumState = {
    mode: "off", // "off" | "active" | "all"
    display: "both", // "both" | "vectors"
    scanAlpha: 0.72,
    activeKey: null,
  };
  const scriptoriumTexCache = new Map();

  const scriptoriumTriVao = gl.createVertexArray();
  const scriptoriumTriBuf = gl.createBuffer();
  let scriptoriumTriVerts = 0;
  gl.bindVertexArray(scriptoriumTriVao);
  gl.bindBuffer(gl.ARRAY_BUFFER, scriptoriumTriBuf);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(7 * 64), gl.DYNAMIC_DRAW);
  gl.enableVertexAttribArray(0);
  gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 28, 0);
  gl.enableVertexAttribArray(1);
  gl.vertexAttribPointer(1, 4, gl.FLOAT, false, 28, 12);
  gl.bindVertexArray(null);

  const scriptoriumLineVao = gl.createVertexArray();
  const scriptoriumLineBuf = gl.createBuffer();
  let scriptoriumLineVerts = 0;
  gl.bindVertexArray(scriptoriumLineVao);
  gl.bindBuffer(gl.ARRAY_BUFFER, scriptoriumLineBuf);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(7 * 64), gl.DYNAMIC_DRAW);
  gl.enableVertexAttribArray(0);
  gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 28, 0);
  gl.enableVertexAttribArray(1);
  gl.vertexAttribPointer(1, 4, gl.FLOAT, false, 28, 12);
  gl.bindVertexArray(null);

  function parseHexRgb01(hex) {
    const clean = String(hex || "#e11d48").replace("#", "");
    if (clean.length !== 6) return [0.88, 0.11, 0.28];
    return [
      parseInt(clean.slice(0, 2), 16) / 255,
      parseInt(clean.slice(2, 4), 16) / 255,
      parseInt(clean.slice(4, 6), 16) / 255,
    ];
  }

  function ensureScriptoriumCropTex(placement) {
    if (!placement || !placement.crop_url) return null;
    const hit = scriptoriumTexCache.get(placement.key);
    if (hit) return hit;
    const tex = gl.createTexture();
    const rec = { tex, loaded: false };
    scriptoriumTexCache.set(placement.key, rec);
    const img = new Image();
    img.onload = () => {
      gl.bindTexture(gl.TEXTURE_2D, tex);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, img);
      gl.generateMipmap(gl.TEXTURE_2D);
      gl.bindTexture(gl.TEXTURE_2D, null);
      rec.loaded = true;
      requestRender();
    };
    img.src = placement.crop_url;
    return rec;
  }

  function isHColPlacement(p) {
    return (
      p &&
      (p.sheet_id === "45-s14" ||
        p.key === "06-a6:1/A6" ||
        p.key === "06-a6:2/A6" ||
        p.key === "06-a6:3/A6")
    );
  }

  function isPlanPlacement(p) {
    const planKeys = new Set([
      "33-s2:PLAN/S2",
      "03-a3:PLAN/A3",
      "34-s3:PLAN/S3",
      "04-a4:PLAN/A4",
      "35-s4:PLAN/S4",
      "05-a5:PLAN/A5",
      "36-s5:PLAN/S5",
      "07-a7:PLAN/A7",
    ]);
    return p && planKeys.has(p.key);
  }

  function getVisibleScriptoriumPlacements() {
    if (scriptoriumState.mode === "off") return [];
    if (scriptoriumState.mode === "all") return scriptoriumPlacements;
    if (scriptoriumState.mode === "hcols") return scriptoriumPlacements.filter(isHColPlacement);
    if (scriptoriumState.mode === "plans") return scriptoriumPlacements.filter(isPlanPlacement);
    return scriptoriumPlacements.filter(p => p.key === scriptoriumState.activeKey);
  }

  function triangulatePlanar3D(pts, uAxis, vAxis) {
    const n = pts.length;
    if (n < 3) return [];
    const ux = uAxis[0], uy = uAxis[1], uz = uAxis[2];
    const vx = vAxis[0], vy = vAxis[1], vz = vAxis[2];
    const p0 = pts[0];
    const poly = pts.map(p => {
      const dx = p[0] - p0[0], dy = p[1] - p0[1], dz = p[2] - p0[2];
      return { x: dx * ux + dy * uy + dz * uz, y: dx * vx + dy * vy + dz * vz };
    });

    // Ensure CCW winding in the (u, v) plane
    let area = 0;
    for (let i = 0; i < n; i++) {
      const a = poly[i];
      const b = poly[(i + 1) % n];
      area += a.x * b.y - b.x * a.y;
    }
    const idx = Array.from({ length: n }, (_, i) => i);
    if (area < 0) idx.reverse();

    const cross = (a, b, c) => (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x);
    const inTri = (p, a, b, c) =>
      cross(a, b, p) >= -1e-7 && cross(b, c, p) >= -1e-7 && cross(c, a, p) >= -1e-7;

    const tris = [];
    const rem = idx.slice();
    let guard = 0;
    while (rem.length > 3 && guard++ < n * n + 8) {
      let clipped = false;
      for (let i = 0; i < rem.length; i++) {
        const i0 = rem[(i + rem.length - 1) % rem.length];
        const i1 = rem[i];
        const i2 = rem[(i + 1) % rem.length];
        const a = poly[i0], b = poly[i1], c = poly[i2];
        if (cross(a, b, c) <= 1e-8) continue;
        let contains = false;
        for (let j = 0; j < rem.length; j++) {
          const ij = rem[j];
          if (ij === i0 || ij === i1 || ij === i2) continue;
          if (inTri(poly[ij], a, b, c)) {
            contains = true;
            break;
          }
        }
        if (!contains) {
          tris.push([i0, i1, i2]);
          rem.splice(i, 1);
          clipped = true;
          break;
        }
      }
      if (!clipped) break;
    }
    if (rem.length === 3) {
      tris.push([rem[0], rem[1], rem[2]]);
    } else if (tris.length === 0) {
      for (let i = 1; i + 1 < n; i++) tris.push([0, i, i + 1]);
    }
    return tris;
  }

  function rebuildScriptorium3DGeometry() {
    const vis = getVisibleScriptoriumPlacements();
    const triArr = [];
    const lineArr = [];

    for (const p of vis) {
      const nrm = p.normal || [0, 0, 1];
      const uAxis = p.u_axis || [1, 0, 0];
      const vAxis = p.v_axis || [0, 1, 0];
      const offT = 0.015;
      const offL = 0.022;
      for (const prim of p.primitives || []) {
        const pts = prim.points_m || [];
        if (pts.length < 2) continue;
        const [sr, sg, sb] = parseHexRgb01(prim.stroke);
        const [fr, fg, fb] = parseHexRgb01(prim.fill);

        if (prim.closed && pts.length >= 3) {
          const tris = triangulatePlanar3D(pts, uAxis, vAxis);
          for (const [i0, i1, i2] of tris) {
            for (const q of [pts[i0], pts[i1], pts[i2]]) {
              triArr.push(
                q[0] + nrm[0] * offT,
                q[1] + nrm[1] * offT,
                q[2] + nrm[2] * offT,
                fr, fg, fb, 0.34
              );
            }
          }
        }

        const segCount = prim.closed ? pts.length : pts.length - 1;
        for (let i = 0; i < segCount; i++) {
          const a = pts[i];
          const b = pts[(i + 1) % pts.length];
          lineArr.push(
            a[0] + nrm[0] * offL, a[1] + nrm[1] * offL, a[2] + nrm[2] * offL, sr, sg, sb, 0.95,
            b[0] + nrm[0] * offL, b[1] + nrm[1] * offL, b[2] + nrm[2] * offL, sr, sg, sb, 0.95
          );
        }
      }
    }

    scriptoriumTriVerts = triArr.length / 7;
    gl.bindBuffer(gl.ARRAY_BUFFER, scriptoriumTriBuf);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(triArr), gl.DYNAMIC_DRAW);

    scriptoriumLineVerts = lineArr.length / 7;
    gl.bindBuffer(gl.ARRAY_BUFFER, scriptoriumLineBuf);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(lineArr), gl.DYNAMIC_DRAW);
  }

  function drawScriptorium3DPlacements(mvp) {
    const vis = getVisibleScriptoriumPlacements();
    if (vis.length === 0) return;

    if (scriptoriumState.display === "both" && scriptoriumState.scanAlpha > 0.01) {
      gl.useProgram(progSecImg);
      gl.uniformMatrix4fv(gl.getUniformLocation(progSecImg, "uMVP"), false, mvp);
      gl.uniform1f(gl.getUniformLocation(progSecImg, "uAlpha"), scriptoriumState.scanAlpha);
      gl.disable(gl.CULL_FACE);
      gl.enable(gl.BLEND);
      gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
      gl.depthMask(false);
      gl.bindVertexArray(secImgVao);

      for (const p of vis) {
        const texRec = ensureScriptoriumCropTex(p);
        const c = p.quad_corners_m;
        if (!texRec || !texRec.loaded || !c || c.length !== 4) continue;
        const qVerts = new Float32Array([
          c[0][0], c[0][1], c[0][2], 0.0, 1.0,
          c[1][0], c[1][1], c[1][2], 1.0, 1.0,
          c[2][0], c[2][1], c[2][2], 1.0, 0.0,
          c[0][0], c[0][1], c[0][2], 0.0, 1.0,
          c[2][0], c[2][1], c[2][2], 1.0, 0.0,
          c[3][0], c[3][1], c[3][2], 0.0, 0.0,
        ]);
        gl.activeTexture(gl.TEXTURE0);
        gl.bindTexture(gl.TEXTURE_2D, texRec.tex);
        gl.uniform1i(gl.getUniformLocation(progSecImg, "uTex"), 0);
        gl.bindBuffer(gl.ARRAY_BUFFER, secImgBuf);
        gl.bufferSubData(gl.ARRAY_BUFFER, 0, qVerts);
        gl.drawArrays(gl.TRIANGLES, 0, 6);
      }
      gl.depthMask(true);
      gl.bindTexture(gl.TEXTURE_2D, null);
    }

    if (scriptoriumTriVerts > 0 || scriptoriumLineVerts > 0) {
      gl.useProgram(progHeliodon);
      gl.uniformMatrix4fv(gl.getUniformLocation(progHeliodon, "uMVP"), false, mvp);
      gl.disable(gl.CULL_FACE);
      gl.enable(gl.BLEND);
      gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
      gl.depthMask(false);
      if (scriptoriumTriVerts > 0) {
        gl.bindVertexArray(scriptoriumTriVao);
        gl.drawArrays(gl.TRIANGLES, 0, scriptoriumTriVerts);
      }
      if (scriptoriumLineVerts > 0) {
        gl.bindVertexArray(scriptoriumLineVao);
        gl.drawArrays(gl.LINES, 0, scriptoriumLineVerts);
      }
      gl.depthMask(true);
    }
  }

  // Dynamic 2-triangle quad VAO for the section poché cap plane
  const capVao = gl.createVertexArray();
  const capBuf = gl.createBuffer();
  gl.bindVertexArray(capVao);
  gl.bindBuffer(gl.ARRAY_BUFFER, capBuf);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(18), gl.DYNAMIC_DRAW);
  gl.enableVertexAttribArray(0);
  gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0);
  gl.bindVertexArray(null);

  // Dynamic VAO for the 3D Mount Angel (45.07° N) Heliodon Sun-Path Dome
  const heliodonVao = gl.createVertexArray();
  const heliodonBuf = gl.createBuffer();
  let heliodonVertCount = 0;
  gl.bindVertexArray(heliodonVao);
  gl.bindBuffer(gl.ARRAY_BUFFER, heliodonBuf);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(7 * 4096), gl.DYNAMIC_DRAW);
  gl.enableVertexAttribArray(0);
  gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 28, 0);
  gl.enableVertexAttribArray(1);
  gl.vertexAttribPointer(1, 4, gl.FLOAT, false, 28, 12);
  gl.bindVertexArray(null);

  // Dynamic Triangle-Ribbon VAO for Animated Aalto Regulating Sweep & Working Point Beacons
  const regVao = gl.createVertexArray();
  const regBuf = gl.createBuffer();
  let regVertCount = 0;
  gl.bindVertexArray(regVao);
  gl.bindBuffer(gl.ARRAY_BUFFER, regBuf);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(7 * 16384), gl.DYNAMIC_DRAW);
  gl.enableVertexAttribArray(0);
  gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 28, 0);
  gl.enableVertexAttribArray(1);
  gl.vertexAttribPointer(1, 4, gl.FLOAT, false, 28, 12);
  gl.bindVertexArray(null);

  // --- Minimal 4x4 Matrix Math (Z-Up Camera, Perspective + Tilt-Shift + Orthographic) ---
  function perspective(fovDeg, aspect, near, far, shiftX = 0.0, shiftY = 0.0) {
    const f = 1.0 / Math.tan((fovDeg * Math.PI) / 360.0);
    const nf = 1.0 / (near - far);
    return new Float32Array([
      f / aspect, 0, 0, 0,
      0, f, 0, 0,
      shiftX, shiftY, (far + near) * nf, -1,
      0, 0, 2 * far * near * nf, 0
    ]);
  }

  function orthographic(halfW, halfH, near, far) {
    const nf = 1.0 / (near - far);
    return new Float32Array([
      1.0 / halfW, 0, 0, 0,
      0, 1.0 / halfH, 0, 0,
      0, 0, 2.0 * nf, 0,
      0, 0, (far + near) * nf, 1
    ]);
  }

  function lookAtZUp(eye, target) {
    let fx = target[0] - eye[0], fy = target[1] - eye[1], fz = target[2] - eye[2];
    let fl = Math.hypot(fx, fy, fz) || 1;
    fx /= fl; fy /= fl; fz /= fl;
    let rx = fy, ry = -fx, rz = 0;
    let rl = Math.hypot(rx, ry, rz);
    if (rl < 1e-4) { rx = 1; ry = 0; rz = 0; } else { rx /= rl; ry /= rl; }
    const ux = ry * fz - rz * fy;
    const uy = rz * fx - rx * fz;
    const uz = rx * fy - ry * fx;
    return new Float32Array([
      rx, ux, -fx, 0,
      ry, uy, -fy, 0,
      rz, uz, -fz, 0,
      -(rx * eye[0] + ry * eye[1] + rz * eye[2]),
      -(ux * eye[0] + uy * eye[1] + uz * eye[2]),
      fx * eye[0] + fy * eye[1] + fz * eye[2],
      1
    ]);
  }

  function mul4(a, b) {
    const o = new Float32Array(16);
    for (let i = 0; i < 4; i++) {
      for (let j = 0; j < 4; j++) {
        o[j * 4 + i] =
          a[0 * 4 + i] * b[j * 4 + 0] +
          a[1 * 4 + i] * b[j * 4 + 1] +
          a[2 * 4 + i] * b[j * 4 + 2] +
          a[3 * 4 + i] * b[j * 4 + 3];
      }
    }
    return o;
  }

  // --- Mount Angel Abbey Library (45.0579° N, 122.7755° W) Spherical Solar Ephemeris ---
  // Archival Sheet 02-A2 & surveyed ortho-aerial: Plan/Reference North (+Y) sits 26.81° CW (NNE)
  // from True North, so True North lies 26.81° CCW (westward) of +Y.
  const LAT_DEG = 45.0579;
  const LAT_RAD = (LAT_DEG * Math.PI) / 180.0;
  const SIN_LAT = Math.sin(LAT_RAD);
  const COS_LAT = Math.cos(LAT_RAD);
  const REF_NORTH_CW_DEG = 26.81;
  const REF_NORTH_CW_RAD = (REF_NORTH_CW_DEG * Math.PI) / 180.0;
  const COS_REF_N = Math.cos(REF_NORTH_CW_RAD);
  const SIN_REF_N = Math.sin(REF_NORTH_CW_RAD);
  const MONTH_DAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
  const MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

  function formatDayOfYear(doy) {
    let d = Math.max(1, Math.min(365, Math.round(doy)));
    for (let m = 0; m < 12; m++) {
      if (d <= MONTH_DAYS[m]) return `${MONTH_NAMES[m]} ${d}`;
      d -= MONTH_DAYS[m];
    }
    return "Dec 31";
  }

  function formatSolarHour(hr) {
    const totalMin = Math.round(hr * 60);
    let h24 = Math.floor(totalMin / 60);
    const mins = totalMin % 60;
    const ampm = h24 >= 12 && h24 < 24 ? "PM" : "AM";
    let h12 = h24 % 12;
    if (h12 === 0) h12 = 12;
    return `${String(h12).padStart(2, "0")}:${String(mins).padStart(2, "0")} ${ampm}`;
  }

  function compassOctant(azDeg) {
    const dirs = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"];
    return dirs[Math.round(azDeg / 22.5) % 16];
  }

  function solarVectorAt(doy, solarHour) {
    const decl = ((23.44 * Math.PI) / 180.0) * Math.sin((2.0 * Math.PI * (doy - 81.0)) / 365.0);
    const ha = ((solarHour - 12.0) * 15.0 * Math.PI) / 180.0;
    const sinD = Math.sin(decl), cosD = Math.cos(decl);
    const sinH = Math.sin(ha), cosH = Math.cos(ha);
    // 1. True Geographic ENU tangent frame (+E = True East, +N = True North, +U = Up)
    const eTrue = -cosD * sinH;
    const nTrue = COS_LAT * sinD - SIN_LAT * cosD * cosH;
    const sz = SIN_LAT * sinD + COS_LAT * cosD * cosH;
    const altDeg = (Math.asin(Math.max(-1.0, Math.min(1.0, sz))) * 180.0) / Math.PI;
    // True geographic azimuth (deg CW from True North: 0=N, 90=E, 180=S, 270=W)
    let azDeg = (Math.atan2(eTrue, nTrue) * 180.0) / Math.PI;
    if (azDeg < 0.0) azDeg += 360.0;
    // 2. Rotate into Model / Reference-North frame (+Y = 26.81° NNE, +X = 116.81° ESE)
    //    True axes in model coords: E_true = (cos θ, sin θ), N_true = (-sin θ, cos θ)
    const sx = eTrue * COS_REF_N - nTrue * SIN_REF_N;
    const sy = eTrue * SIN_REF_N + nTrue * COS_REF_N;
    let modelAzDeg = (Math.atan2(sx, sy) * 180.0) / Math.PI;
    if (modelAzDeg < 0.0) modelAzDeg += 360.0;
    return { sx, sy, sz, altDeg, azDeg, modelAzDeg };
  }

  function smoothstepJS(e0, e1, x) {
    const t = Math.max(0.0, Math.min(1.0, (x - e0) / (e1 - e0)));
    return t * t * (3.0 - 2.0 * t);
  }

  // --- Camera, Section Plane, Solar & Layer State ---
  let cam = {
    target: [2.0, 7.5, -1.8],
    yaw: 0.72,
    pitch: 0.25,
    dist: 66.0,
    fov: 44,
    shiftX: 0.0,
    shiftY: 0.0,
    ortho: false
  };

  let sec = {
    mode: "off",        // "off" | "x" | "y" | "z" | "radial"
    d: -3.41,           // signed plane offset along base normal (metres)
    radialDeg: 99.4,    // WP #3 radial ray angle (deg CCW from +X; Ray C = 99.37°)
    flip: 1,            // +1 or -1
    poche: true,
    pocheTone: "terracotta"
  };

  let sun = {
    shadows: true,
    doy: 172,           // Day of year (172 = Jun 21 Summer Solstice)
    hour: 10.25,        // Local solar time (hours)
    caster: "envelope", // "envelope" (sealed roof/walls) | "cutaway" (open/clipped model)
    heliodon: false,
    playing: false
  };

  function computeSunState() {
    const s = solarVectorAt(sun.doy, sun.hour);
    const sunUp = smoothstepJS(-1.5, 8.5, s.altDeg);
    const warmth = Math.pow(1.0 - Math.min(1.0, Math.max(0.0, s.altDeg) / 38.0), 1.75);
    const sunColor = [
      1.04 + 0.10 * warmth,
      0.98 - 0.22 * warmth,
      0.89 - 0.42 * warmth
    ];
    // Clamp shadow-caster altitude slightly above horizon so grazing matrix stays well-conditioned
    const clampedZ = Math.max(0.06, s.sz);
    const len = Math.hypot(s.sx, s.sy, clampedZ) || 1.0;
    return {
      ...s,
      sunUp,
      sunColor,
      dir: [s.sx / len, s.sy / len, clampedZ / len]
    };
  }

  function rebuildHeliodonGeometry() {
    const out = [];
    const HC = [-2.0, 3.0, 0.06];
    const HR = 50.0;
    const pushSeg = (p0, p1, col) => {
      out.push(p0[0], p0[1], p0[2], col[0], col[1], col[2], col[3]);
      out.push(p1[0], p1[1], p1[2], col[0], col[1], col[2], col[3]);
    };

    // 1. True-North Horizon Compass Circle + 15° True Azimuth Ticks (offset -26.81° CCW from Plan +Y)
    const nSeg = 144;
    const cRing = [0.96, 0.78, 0.32, 0.52];
    for (let i = 0; i < nSeg; i++) {
      const a0 = (2.0 * Math.PI * i) / nSeg;
      const a1 = (2.0 * Math.PI * (i + 1)) / nSeg;
      pushSeg(
        [HC[0] + HR * Math.sin(a0), HC[1] + HR * Math.cos(a0), HC[2]],
        [HC[0] + HR * Math.sin(a1), HC[1] + HR * Math.cos(a1), HC[2]],
        cRing
      );
    }
    for (let deg = 0; deg < 360; deg += 15) {
      const r = (deg * Math.PI) / 180.0 - REF_NORTH_CW_RAD;
      const isCard = deg % 90 === 0;
      const rIn = isCard ? HR - 2.6 : HR - 1.1;
      const col = deg === 0 ? [0.22, 0.84, 1.0, 0.98] : (isCard ? [0.99, 0.86, 0.38, 0.85] : [0.96, 0.78, 0.32, 0.38]);
      pushSeg(
        [HC[0] + rIn * Math.sin(r), HC[1] + rIn * Math.cos(r), HC[2]],
        [HC[0] + (HR + (isCard ? 1.6 : 0.0)) * Math.sin(r), HC[1] + (HR + (isCard ? 1.6 : 0.0)) * Math.cos(r), HC[2]],
        col
      );
    }

    // True North Arrowhead & Plan/Reference North (+Y = +26.81° NNE) Reference Tick (echoing Sheet 02-A2)
    const tnCol = [0.22, 0.84, 1.0, 0.98];
    const pnCol = [0.76, 0.84, 0.96, 0.72];
    const tnTip = [HC[0] + (HR + 2.4) * Math.sin(-REF_NORTH_CW_RAD), HC[1] + (HR + 2.4) * Math.cos(-REF_NORTH_CW_RAD), HC[2] + 0.04];
    const tnL = [HC[0] + (HR + 0.5) * Math.sin(-REF_NORTH_CW_RAD - 0.022), HC[1] + (HR + 0.5) * Math.cos(-REF_NORTH_CW_RAD - 0.022), HC[2] + 0.04];
    const tnR = [HC[0] + (HR + 0.5) * Math.sin(-REF_NORTH_CW_RAD + 0.022), HC[1] + (HR + 0.5) * Math.cos(-REF_NORTH_CW_RAD + 0.022), HC[2] + 0.04];
    pushSeg(tnTip, tnL, tnCol);
    pushSeg(tnTip, tnR, tnCol);
    // Plan/Reference North (+Y) marker & 26.81° offset arc from True North -> Plan North
    pushSeg([HC[0], HC[1] + HR - 2.0, HC[2] + 0.03], [HC[0], HC[1] + HR + 1.8, HC[2] + 0.03], pnCol);
    for (let k = 0; k < 12; k++) {
      const b0 = -REF_NORTH_CW_RAD + (REF_NORTH_CW_RAD * k) / 12;
      const b1 = -REF_NORTH_CW_RAD + (REF_NORTH_CW_RAD * (k + 1)) / 12;
      pushSeg(
        [HC[0] + (HR - 1.5) * Math.sin(b0), HC[1] + (HR - 1.5) * Math.cos(b0), HC[2] + 0.03],
        [HC[0] + (HR - 1.5) * Math.sin(b1), HC[1] + (HR - 1.5) * Math.cos(b1), HC[2] + 0.03],
        [0.45, 0.82, 0.98, 0.62]
      );
    }

    // Crisp 3D vector cardinal glyphs aligned to True North ('N', 'E', 'S', 'W') + Plan North ('PN')
    const drawGlyph = (cx, cy, strokes, col, cosR = COS_REF_N, sinR = SIN_REF_N, scale = 1.45) => {
      for (const [x0, y0, x1, y1] of strokes) {
        const ax = cx + (x0 * cosR - y0 * sinR) * scale;
        const ay = cy + (x0 * sinR + y0 * cosR) * scale;
        const bx = cx + (x1 * cosR - y1 * sinR) * scale;
        const by = cy + (x1 * sinR + y1 * cosR) * scale;
        pushSeg([ax, ay, HC[2] + 0.05], [bx, by, HC[2] + 0.05], col);
      }
    };
    const rCard = HR + 4.4;
    const cardPos = (trueDeg) => {
      const a = (trueDeg * Math.PI) / 180.0 - REF_NORTH_CW_RAD;
      return [HC[0] + rCard * Math.sin(a), HC[1] + rCard * Math.cos(a)];
    };
    const [nxG, nyG] = cardPos(0);
    const [exG, eyG] = cardPos(90);
    const [sxG, syG] = cardPos(180);
    const [wxG, wyG] = cardPos(270);
    drawGlyph(nxG, nyG, [[-0.6, -0.8, -0.6, 0.8], [-0.6, 0.8, 0.6, -0.8], [0.6, -0.8, 0.6, 0.8]], [0.28, 0.86, 1.0, 0.98]);
    drawGlyph(exG, eyG, [[0.5, 0.8, -0.5, 0.8], [-0.5, 0.8, -0.5, -0.8], [-0.5, 0.0, 0.35, 0.0], [-0.5, -0.8, 0.5, -0.8]], [0.99, 0.86, 0.38, 0.90]);
    drawGlyph(sxG, syG, [[0.5, 0.8, -0.5, 0.8], [-0.5, 0.8, -0.5, 0.0], [-0.5, 0.0, 0.5, 0.0], [0.5, 0.0, 0.5, -0.8], [0.5, -0.8, -0.5, -0.8]], [0.99, 0.86, 0.38, 0.90]);
    drawGlyph(wxG, wyG, [[-0.7, 0.8, -0.35, -0.8], [-0.35, -0.8, 0.0, 0.2], [0.0, 0.2, 0.35, -0.8], [0.35, -0.8, 0.7, 0.8]], [0.99, 0.86, 0.38, 0.90]);
    // Plan/Reference North ('PN') glyph at +Y (unrotated, matching building orthogonal grid)
    drawGlyph(
      HC[0],
      HC[1] + HR + 3.6,
      [
        [-1.1, -0.65, -1.1, 0.65], [-1.1, 0.65, -0.35, 0.65], [-0.35, 0.65, -0.35, 0.05], [-0.35, 0.05, -1.1, 0.05],
        [0.15, -0.65, 0.15, 0.65], [0.15, 0.65, 1.05, -0.65], [1.05, -0.65, 1.05, 0.65]
      ],
      pnCol,
      1.0,
      0.0,
      1.05
    );

    // 2. Seasonal Reference Sun-Path Arcs (Summer Solstice, Equinox, Winter Solstice) + Active Date Arc
    const addSunArc = (doyVal, col) => {
      let prev = null;
      for (let h = 4.0; h <= 20.5; h += 0.1) {
        const sv = solarVectorAt(doyVal, h);
        if (sv.sz >= 0.0) {
          const pt = [HC[0] + HR * sv.sx, HC[1] + HR * sv.sy, HC[2] + HR * sv.sz];
          if (prev) pushSeg(prev, pt, col);
          prev = pt;
        } else {
          prev = null;
        }
      }
    };
    addSunArc(172, [0.98, 0.56, 0.18, 0.62]); // Summer Solstice (Jun 21, 68.4° peak)
    addSunArc(80,  [0.92, 0.76, 0.22, 0.52]); // Equinox (Mar/Sep 21, 44.9° peak)
    addSunArc(355, [0.32, 0.75, 0.98, 0.65]); // Winter Solstice (Dec 21, 21.5° peak)
    addSunArc(sun.doy, [1.0, 0.95, 0.52, 0.96]); // Active Date Trajectory

    // 3. Hourly Solar Spokes across Declinations (Winter -> Summer)
    for (let hr = 6; hr <= 18; hr++) {
      let prev = null;
      const col = hr === 12 ? [1.0, 0.90, 0.42, 0.56] : [0.94, 0.95, 0.98, 0.22];
      for (let step = 0; step <= 20; step++) {
        const d = 355.0 - (183.0 * step) / 20.0;
        const sv = solarVectorAt(d, hr);
        if (sv.sz >= 0.0) {
          const pt = [HC[0] + HR * sv.sx, HC[1] + HR * sv.sy, HC[2] + HR * sv.sz];
          if (prev) pushSeg(prev, pt, col);
          prev = pt;
        }
      }
    }

    // 4. Current 3D Sun Marker, Descriptive-Geometry Azimuth/Altitude Triangle & Direct Incidence Ray
    const cur = solarVectorAt(sun.doy, sun.hour);
    const szClamped = Math.max(0.0, cur.sz);
    const sunPt = [HC[0] + HR * cur.sx, HC[1] + HR * cur.sy, HC[2] + HR * szClamped];
    const groundProj = [sunPt[0], sunPt[1], HC[2]];
    const wellFocus = [0.45, 2.2, 0.4];

    // Azimuth ground line + vertical altitude plumb line + direct golden solar beam into Reading Well
    pushSeg(HC, groundProj, [0.98, 0.84, 0.34, 0.44]);
    pushSeg(groundProj, sunPt, [0.98, 0.84, 0.34, 0.52]);
    pushSeg(sunPt, wellFocus, [1.0, 0.92, 0.38, 0.92]);

    // 3-ring 3D Sun Orb at sunPt
    const sr = 1.75;
    const orbCol = cur.altDeg >= 0 ? [1.0, 0.93, 0.40, 1.0] : [0.55, 0.65, 0.88, 0.75];
    for (let k = 0; k < 24; k++) {
      const a0 = (2.0 * Math.PI * k) / 24;
      const a1 = (2.0 * Math.PI * (k + 1)) / 24;
      pushSeg([sunPt[0] + sr * Math.cos(a0), sunPt[1] + sr * Math.sin(a0), sunPt[2]], [sunPt[0] + sr * Math.cos(a1), sunPt[1] + sr * Math.sin(a1), sunPt[2]], orbCol);
      pushSeg([sunPt[0] + sr * Math.cos(a0), sunPt[1], sunPt[2] + sr * Math.sin(a0)], [sunPt[0] + sr * Math.cos(a1), sunPt[1], sunPt[2] + sr * Math.sin(a1)], orbCol);
      pushSeg([sunPt[0], sunPt[1] + sr * Math.cos(a0), sunPt[2] + sr * Math.sin(a0)], [sunPt[0], sunPt[1] + sr * Math.cos(a1), sunPt[2] + sr * Math.sin(a1)], orbCol);
    }

    const arr = new Float32Array(out);
    heliodonVertCount = arr.length / 7;
    gl.bindBuffer(gl.ARRAY_BUFFER, heliodonBuf);
    gl.bufferData(gl.ARRAY_BUFFER, arr, gl.DYNAMIC_DRAW);
  }

  function getClipPlaneVec4() {
    if (sec.mode === "off") return [0, 0, 1, 1e6];
    let nx = 0, ny = 0, nz = 0, dBase = sec.d;
    if (sec.mode === "x") {
      nx = 1; ny = 0; nz = 0;
    } else if (sec.mode === "y") {
      nx = 0; ny = 1; nz = 0;
    } else if (sec.mode === "z") {
      nx = 0; ny = 0; nz = 1;
    } else if (sec.mode === "radial") {
      const rad = (sec.radialDeg * Math.PI) / 180.0;
      nx = -Math.sin(rad);
      ny = Math.cos(rad);
      nz = 0;
      dBase = nx * WP3_M[0] + ny * WP3_M[1] + sec.d;
    }
    return [nx * sec.flip, ny * sec.flip, nz * sec.flip, dBase * sec.flip];
  }

  function formatFeetInches(mVal) {
    const totalIn = Math.round(mVal * M_TO_FT * 12.0);
    const sign = totalIn < 0 ? "-" : "+";
    const absIn = Math.abs(totalIn);
    const ft = Math.floor(absIn / 12);
    const inch = absIn % 12;
    return `${sign}${ft}'-${inch}" (${mVal >= 0 ? "+" : ""}${mVal.toFixed(2)} m)`;
  }

  let gpuLayers = [];
  let layerVisible = {};
  let structureMode = "off"; // "off" | "hybrid" | "skeleton" | "concrete" | "steel"
  let bareHill = false;
  let buildClipZ = 1e6;
  let preStructureSiteVisible = true;
  let preStructureEnvVisible = true;
  let preStructureRoofVisible = true;
  let preStructureTreeMode = "solid";
  let structuralDetails = [];
  let activeDetailId = null;
  let treeMode = "solid"; // "solid" | "ghost" | "off"
  let lightsOn = true;    // daytime interior artificial lights ON/OFF (Hotkey: L)
  const structureToggleBtn = document.getElementById("structureToggleBtn");
  const treesToggleBtn = document.getElementById("treesToggleBtn");
  const lightsToggleBtn = document.getElementById("lightsToggleBtn");

  let clad = {
    mode: "off",   // "off" | "x" | "y" | "z" | "radial"
    d: 0.0,        // signed plane offset (metres)
    deg: 99.4,     // radial angle if mode === "radial"
    flip: 1        // +1: clad on dot<=d, concrete on dot>d; -1: inverted
  };

  let reg = {
    active: false,
    alpha: 1.0,
    wp: 0.0,         // 0..1: WP #3 beacon, plumb staff & Grid Line 6
    sweepDeg: -1.0,  // 32..180: Aalto radial sightline sweep locking Rays E, D, C, B, A
    arc: 0.0,        // 0..1: WP #2, WP #3A, Well/Mezzanine arcs & outer fan perimeter
    drape: 1.0       // 1.0: draped on bare Mount Angel bluff; 0.0: Level 3 horizontal datum (+0.06 m)
  };

  function isBuildingLayer(name) {
    return !name.startsWith("0_") && name !== "1_Abbey_Hillside_Site" && name !== "8_PreConstruction_Hill" && name !== "9_Campus_Trees";
  }

  function setTreeMode(mode) {
    const m = (mode === "ghost" || mode === "off") ? mode : "solid";
    treeMode = m;
    layerVisible["9_Campus_Trees"] = m !== "off";
    syncUiCheckboxes();
    requestRender();
  }

  function cycleTreeMode() {
    const next = treeMode === "solid" ? "ghost" : (treeMode === "ghost" ? "off" : "solid");
    setTreeMode(next);
  }

  function setBareHill(on) {
    bareHill = Boolean(on);
    layerVisible["8_PreConstruction_Hill"] = bareHill;
    if (bareHill) {
      treeMode = "off";
      layerVisible["9_Campus_Trees"] = false;
    }
    requestRender();
  }

  function setBuildClipZ(zVal) {
    buildClipZ = (zVal === null || zVal === undefined) ? 1e6 : Number(zVal);
    requestRender();
  }

  function getCladPlaneVec4() {
    if (clad.mode === "off") return [0, 0, 1, 1e6];
    let nx = 0, ny = 0, nz = 0, dBase = clad.d;
    if (clad.mode === "x") {
      nx = 1; ny = 0; nz = 0;
    } else if (clad.mode === "y") {
      nx = 0; ny = 1; nz = 0;
    } else if (clad.mode === "z") {
      nx = 0; ny = 0; nz = 1;
    } else if (clad.mode === "radial") {
      const rad = (clad.deg * Math.PI) / 180.0;
      nx = -Math.sin(rad);
      ny = Math.cos(rad);
      nz = 0;
      dBase = nx * WP3_M[0] + ny * WP3_M[1] + clad.d;
    }
    return [nx * clad.flip, ny * clad.flip, nz * clad.flip, dBase * clad.flip];
  }

  function naturalHillsideZ_m(xFt, yFt) {
    if (xFt >= -140.0 && xFt <= 115.0 && yFt >= -70.0 && yFt <= 110.0) {
      if (yFt <= -42.0) {
        return 0.32 - 0.002 * Math.max(0.0, -42.0 - yFt) - 0.0008 * Math.max(0.0, Math.abs(xFt) - 70.0);
      }
      let z;
      if (yFt <= 88.0) {
        const t = (yFt + 42.0) / 130.0;
        const s = t * t * (3.0 - 2.0 * t);
        z = 0.32 * (1.0 - s) + (-9.85) * s;
      } else {
        const t2 = (yFt - 88.0) / 54.0;
        z = -9.85 - 2.35 * t2;
      }
      z -= 0.000045 * (xFt * xFt);
      return z;
    }
    const yCrest = xFt < -140.0 ? 0.0 : (xFt > 115.0 ? -20.0 : -42.0);
    if (yFt <= yCrest) {
      const z = 0.30 - 0.0012 * Math.max(0.0, yCrest - yFt) - 0.0004 * Math.max(0.0, Math.abs(xFt) - 90.0);
      return Math.max(-0.45, z);
    }
    const dy = yFt - yCrest;
    if (dy <= 130.0) {
      const t = dy / 130.0;
      const s = t * t * (3.0 - 2.0 * t);
      return 0.30 * (1.0 - s) + (-9.85) * s;
    }
    return -9.85 - 2.35 * ((dy - 130.0) / 54.0);
  }

  function rebuildRegSweepGeometry() {
    if (!reg.active || reg.alpha <= 0.004) {
      regVertCount = 0;
      return;
    }
    const FT = 0.3048;
    const out = [];
    const aMul = Math.max(0.0, Math.min(1.0, reg.alpha));
    const drape = Math.max(0.0, Math.min(1.0, reg.drape));

    const pt3 = (xFt, yFt, zLift = 0.0) => {
      const zHill = naturalHillsideZ_m(xFt, yFt) + 0.16;
      const zFlat = 0.06;
      const z = zFlat + (zHill - zFlat) * drape + zLift;
      return [xFt * FT, yFt * FT, z];
    };

    const pushTri = (a, b, c, col) => {
      out.push(
        a[0], a[1], a[2], col[0], col[1], col[2], col[3] * aMul,
        b[0], b[1], b[2], col[0], col[1], col[2], col[3] * aMul,
        c[0], c[1], c[2], col[0], col[1], col[2], col[3] * aMul
      );
    };

    // Crossed 3D ribbon (flat + vertical fin) so rays read crisply from both eye-level POV and aerial views
    const pushRibbon = (p0, p1, halfW, col) => {
      const dx = p1[0] - p0[0], dy = p1[1] - p0[1];
      const l = Math.hypot(dx, dy);
      if (l < 1e-4) return;
      const nx = (-dy / l) * halfW, ny = (dx / l) * halfW;
      const a0 = [p0[0] - nx, p0[1] - ny, p0[2]];
      const b0 = [p0[0] + nx, p0[1] + ny, p0[2]];
      const b1 = [p1[0] + nx, p1[1] + ny, p1[2]];
      const a1 = [p1[0] - nx, p1[1] - ny, p1[2]];
      pushTri(a0, b0, b1, col);
      pushTri(a0, b1, a1, col);
      const hz = halfW * 0.72;
      const v0 = [p0[0], p0[1], p0[2] - hz * 0.35];
      const v1 = [p0[0], p0[1], p0[2] + hz];
      const v2 = [p1[0], p1[1], p1[2] + hz];
      const v3 = [p1[0], p1[1], p1[2] - hz * 0.35];
      pushTri(v0, v1, v2, col);
      pushTri(v0, v2, v3, col);
    };

    const pushDrapedLine = (x0, y0, x1, y1, halfW, col, segs = 22, zLift = 0.0) => {
      for (let i = 0; i < segs; i++) {
        const t0 = i / segs, t1 = (i + 1) / segs;
        const p0 = pt3(x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0, zLift);
        const p1 = pt3(x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1, zLift);
        pushRibbon(p0, p1, halfW, col);
      }
    };

    const pushRing = (cxFt, cyFt, rFt, halfW, col, deg0 = 0.0, deg1 = 360.0, segs = 40, zLift = 0.0) => {
      for (let i = 0; i < segs; i++) {
        const a0 = ((deg0 + (deg1 - deg0) * (i / segs)) * Math.PI) / 180.0;
        const a1 = ((deg0 + (deg1 - deg0) * ((i + 1) / segs)) * Math.PI) / 180.0;
        const p0 = pt3(cxFt + rFt * Math.cos(a0), cyFt + rFt * Math.sin(a0), zLift);
        const p1 = pt3(cxFt + rFt * Math.cos(a1), cyFt + rFt * Math.sin(a1), zLift);
        pushRibbon(p0, p1, halfW, col);
      }
    };

    const pushPost = (cxFt, cyFt, hM, halfW, col) => {
      const pB = pt3(cxFt, cyFt, 0.0);
      const pT = [pB[0], pB[1], pB[2] + hM];
      for (const ang of [0.0, Math.PI * 0.5]) {
        const ox = Math.cos(ang) * halfW, oy = Math.sin(ang) * halfW;
        const a = [pB[0] - ox, pB[1] - oy, pB[2]];
        const b = [pB[0] + ox, pB[1] + oy, pB[2]];
        const c = [pT[0] + ox, pT[1] + oy, pT[2]];
        const d = [pT[0] - ox, pT[1] - oy, pT[2]];
        pushTri(a, b, c, col);
        pushTri(a, c, d, col);
      }
    };

    const WP3 = [0.0, 0.0];
    const WP2 = [2.8333333, -5.25];
    const WP3A = [1.6123734, 3.3856686];
    const colCyan = [0.16, 0.90, 1.00, 0.94];
    const colAmber = [1.00, 0.72, 0.22, 0.94];
    const colViolet = [0.80, 0.52, 1.00, 0.92];
    const colGold = [1.00, 0.94, 0.62, 0.98];

    // 1. WP #3 Beacon, Aalto Surveyor Plumb Staff & East-West Grid Line 6
    const wpT = Math.max(0.0, Math.min(1.0, reg.wp));
    if (wpT > 0.005) {
      const sR = Math.min(1.0, wpT * 2.2);
      pushRing(WP3[0], WP3[1], 1.15 * sR, 0.09, colCyan, 0, 360, 24, 0.04);
      pushRing(WP3[0], WP3[1], 2.85 * sR, 0.055, [0.16, 0.90, 1.00, 0.62], 0, 360, 32, 0.02);
      if (drape > 0.05) {
        pushPost(WP3[0], WP3[1], 1.75 * sR * drape, 0.055, colGold);
      }
      const g6T = Math.max(0.0, Math.min(1.0, (wpT - 0.18) / 0.82));
      if (g6T > 0.005) {
        pushDrapedLine(0.0, 0.0, -134.0 * g6T, 0.0, 0.065, [0.16, 0.90, 1.00, 0.78], 24);
        pushDrapedLine(0.0, 0.0, 80.0 * g6T, 0.0, 0.065, [0.16, 0.90, 1.00, 0.78], 18);
      }
    }

    // 2. Aalto's Sweeping Radial Sightline & Locking of True Archival Rays E, D, C, B, A
    const sw = reg.sweepDeg;
    if (sw >= 30.0) {
      const rays = [
        { deg: 40.2844, hub: WP2, len: 124.0, col: colAmber },
        { deg: 64.5346, hub: WP3, len: 103.0, col: colCyan },
        { deg: 99.3670, hub: WP3, len: 96.0,  col: colCyan },
        { deg: 136.9803, hub: WP3, len: 93.0, col: colCyan },
        { deg: 168.2784, hub: WP2, len: 96.0, col: colAmber },
      ];
      // Active golden sweep sightline beam (fades cleanly once past 174 deg)
      const beamVis = smoothstepJS(30.0, 36.0, sw) * (1.0 - smoothstepJS(173.0, 180.0, sw));
      if (beamVis > 0.01) {
        const bRad = (sw * Math.PI) / 180.0;
        const bx = WP3[0] + 108.0 * Math.cos(bRad);
        const by = WP3[1] + 108.0 * Math.sin(bRad);
        pushDrapedLine(WP3[0], WP3[1], bx, by, 0.14, [1.00, 0.95, 0.68, 0.92 * beamVis], 28, 0.08);
      }
      // Subtle compass sweep arc tracing Aalto's gesture across the valley
      const arcEnd = Math.min(sw, 171.0);
      if (arcEnd > 38.0) {
        const arcFade = 0.58 * (1.0 - 0.35 * smoothstepJS(172.0, 180.0, sw));
        pushRing(WP3[0], WP3[1], 66.0, 0.045, [1.00, 0.90, 0.55, arcFade], 38.0, arcEnd, 44);
      }
      // Each archival ray locks and grows cleanly as the sweep crosses its exact azimuth!
      for (const r of rays) {
        if (sw >= r.deg) {
          const frac = Math.min(1.0, (sw - r.deg) / 9.5);
          const ease = 1.0 - (1.0 - frac) * (1.0 - frac);
          const rad = (r.deg * Math.PI) / 180.0;
          const ex = r.hub[0] + r.len * ease * Math.cos(rad);
          const ey = r.hub[1] + r.len * ease * Math.sin(rad);
          pushDrapedLine(r.hub[0], r.hub[1], ex, ey, 0.085, r.col, 24);
          if (ease > 0.85) {
            pushRing(ex, ey, 1.35, 0.07, r.col, 0, 360, 18, 0.04);
          }
        }
      }
    }

    // 3. Polycentric Hubs (WP #2, WP #3A), Concentric Reading Well Arcs & Outer Faceted Fan Chords
    const arcT = Math.max(0.0, Math.min(1.0, reg.arc));
    if (arcT > 0.005) {
      const hubT = Math.min(1.0, arcT * 2.5);
      pushDrapedLine(WP3[0], WP3[1], WP2[0], WP2[1], 0.07, colAmber, 6, 0.03);
      pushRing(WP2[0], WP2[1], 0.95 * hubT, 0.08, colAmber, 0, 360, 20, 0.04);
      pushDrapedLine(WP3[0], WP3[1], WP3A[0], WP3A[1], 0.07, colViolet, 6, 0.03);
      pushRing(WP3A[0], WP3A[1], 0.95 * hubT, 0.08, colViolet, 0, 360, 20, 0.04);

      const wSpan = 38.0 + (162.0 - 38.0) * arcT;
      pushRing(WP3A[0], WP3A[1], 31.8333, 0.085, colViolet, 38.0, wSpan, 40, 0.03);
      pushRing(WP3A[0], WP3A[1], 43.8333, 0.065, [0.80, 0.52, 1.00, 0.72], 41.8, 41.8 + (161.5 - 41.8) * arcT, 40, 0.02);

      const fanPts = [
        [52.167, 36.565], [96.333, 74.000], [41.988, 88.166], [42.583, 89.417],
        [-14.525, 88.050], [-14.750, 89.417], [-63.583, 59.333], [-89.042, 13.813], [-80.833, 12.109]
      ];
      const nSegs = fanPts.length - 1;
      const progSegs = arcT * nSegs;
      for (let k = 0; k < nSegs; k++) {
        const sf = Math.max(0.0, Math.min(1.0, progSegs - k));
        if (sf <= 0.001) break;
        const a = fanPts[k], b = fanPts[k + 1];
        pushDrapedLine(a[0], a[1], a[0] + (b[0] - a[0]) * sf, a[1] + (b[1] - a[1]) * sf, 0.075, [0.24, 0.94, 0.72, 0.88], 12, 0.03);
      }
    }

    const arr = new Float32Array(out);
    regVertCount = arr.length / 7;
    gl.bindBuffer(gl.ARRAY_BUFFER, regBuf);
    gl.bufferData(gl.ARRAY_BUFFER, arr, gl.DYNAMIC_DRAW);
  }

  function setStructureMode(nextMode, preserveSite = false) {
    const validModes = ["off", "hybrid", "skeleton", "concrete", "steel"];
    const target = validModes.includes(nextMode) ? nextMode : "off";
    if (target === structureMode) return;
    if (structureMode === "off" && target !== "off") {
      preStructureSiteVisible = layerVisible["1_Abbey_Hillside_Site"] !== false;
      preStructureEnvVisible = layerVisible["6_Envelope_And_South_Wing"] !== false;
      preStructureRoofVisible = layerVisible["7_Roof_And_Daylight_Scoop"] !== false;
      preStructureTreeMode = treeMode;
    }
    structureMode = target;
    if (target === "hybrid") {
      if (!preserveSite) {
        layerVisible["1_Abbey_Hillside_Site"] = false;
        treeMode = "off";
        layerVisible["9_Campus_Trees"] = false;
      }
      layerVisible["5_Structural_Frame"] = true;
      layerVisible["5b_Structural_Steel_Frame"] = true;
      layerVisible["6_Envelope_And_South_Wing"] = false;
      layerVisible["7_Roof_And_Daylight_Scoop"] = false;
    } else if (target === "skeleton" || target === "concrete" || target === "steel") {
      if (!preserveSite) {
        layerVisible["1_Abbey_Hillside_Site"] = false;
        treeMode = "off";
        layerVisible["9_Campus_Trees"] = false;
      }
      layerVisible["2_Level_1_Base"] = true;
      layerVisible["3_Level_2_Middle"] = true;
      layerVisible["4_Level_3_Reading_Room"] = true;
      layerVisible["5_Structural_Frame"] = target !== "steel";
      layerVisible["5b_Structural_Steel_Frame"] = target !== "concrete";
      layerVisible["5c_Concrete_Formwork"] = target !== "steel";
      layerVisible["6_Envelope_And_South_Wing"] = true;
      layerVisible["7_Roof_And_Daylight_Scoop"] = true;
    } else {
      if (!preserveSite) {
        layerVisible["1_Abbey_Hillside_Site"] = preStructureSiteVisible;
        treeMode = preStructureTreeMode;
        layerVisible["9_Campus_Trees"] = treeMode !== "off";
      }
      layerVisible["5_Structural_Frame"] = true;
      layerVisible["5b_Structural_Steel_Frame"] = true;
      layerVisible["6_Envelope_And_South_Wing"] = preStructureEnvVisible;
      layerVisible["7_Roof_And_Daylight_Scoop"] = preStructureRoofVisible;
    }
    syncUiCheckboxes();
    requestRender();
  }

  function cycleStructureMode() {
    const order = ["off", "hybrid", "skeleton", "concrete", "steel"];
    const next = order[(order.indexOf(structureMode) + 1) % order.length];
    setStructureMode(next);
  }

  function setStructureOnly(nextOn, preserveSite = false) {
    setStructureMode(nextOn ? "skeleton" : "off", preserveSite);
  }

  function makeTriVao(posArr, nrmArr, colArr, buildArr = null) {
    if (!posArr || posArr.length === 0) return { vao: null, count: 0 };
    const vao = gl.createVertexArray();
    gl.bindVertexArray(vao);

    const bPos = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, bPos);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(posArr), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0);
    gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0);

    const bNrm = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, bNrm);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(nrmArr), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(1);
    gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 0, 0);

    const bCol = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, bCol);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(colArr), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(2);
    gl.vertexAttribPointer(2, 4, gl.FLOAT, false, 0, 0);

    if (buildArr && buildArr.length === (posArr.length / 3) * 4) {
      const bBuild = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, bBuild);
      gl.bufferData(gl.ARRAY_BUFFER, buildArr instanceof Float32Array ? buildArr : new Float32Array(buildArr), gl.STATIC_DRAW);
      gl.enableVertexAttribArray(7);
      gl.vertexAttribPointer(7, 4, gl.FLOAT, false, 0, 0);
    }

    gl.bindVertexArray(null);
    return { vao, count: posArr.length / 3 };
  }

  function makeEdgeVao(edgeArr, buildArr = null) {
    if (!edgeArr || edgeArr.length === 0) return { vao: null, count: 0 };
    const vao = gl.createVertexArray();
    gl.bindVertexArray(vao);
    const b = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, b);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(edgeArr), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0);
    gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0);
    if (buildArr && buildArr.length === (edgeArr.length / 3) * 4) {
      const bBuild = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, bBuild);
      gl.bufferData(gl.ARRAY_BUFFER, buildArr instanceof Float32Array ? buildArr : new Float32Array(buildArr), gl.STATIC_DRAW);
      gl.enableVertexAttribArray(7);
      gl.vertexAttribPointer(7, 4, gl.FLOAT, false, 0, 0);
    }
    gl.bindVertexArray(null);
    return { vao, count: edgeArr.length / 3 };
  }

  function makeComponentProtoBuffers(comp) {
    const pos = comp.opaque_pos || [];
    const nrm = comp.opaque_nrm || [];
    const col = comp.opaque_col || [];
    const uv = comp.opaque_uv || [];
    const edg = comp.edge_pos || [];
    let bPos = null, bNrm = null, bCol = null, bUv = null, bEdge = null;
    if (pos.length > 0) {
      bPos = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, bPos);
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(pos), gl.STATIC_DRAW);
      bNrm = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, bNrm);
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(nrm), gl.STATIC_DRAW);
      bCol = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, bCol);
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(col), gl.STATIC_DRAW);
      if (uv.length > 0) {
        bUv = gl.createBuffer();
        gl.bindBuffer(gl.ARRAY_BUFFER, bUv);
        gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(uv), gl.STATIC_DRAW);
      }
    }
    if (edg.length > 0) {
      bEdge = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, bEdge);
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(edg), gl.STATIC_DRAW);
    }
    return {
      id: comp.id,
      bPos,
      bNrm,
      bCol,
      bUv,
      hasUv: uv.length > 0,
      triCount: pos.length / 3,
      bEdge,
      edgeCount: edg.length / 3,
    };
  }

  function buildInstancedBatches(instancesMap, compCache, palette) {
    const batches = [];
    if (!instancesMap) return batches;
    for (const [compId, items] of Object.entries(instancesMap)) {
      const proto = compCache[compId];
      if (!proto || !items || items.length === 0) continue;
      const n = items.length;
      const posRot = new Float32Array(n * 4);
      const scaleFlag = new Float32Array(n * 4);
      const colData = new Float32Array(n * 4);
      for (let i = 0; i < n; i++) {
        const it = items[i];
        const j = i * 4;
        posRot[j]     = it[0];
        posRot[j + 1] = it[1];
        posRot[j + 2] = it[2];
        posRot[j + 3] = it[3] || 0.0;
        const hasScale = it.length >= 7;
        scaleFlag[j]     = hasScale ? it[4] : 1.0;
        scaleFlag[j + 1] = hasScale ? it[5] : 1.0;
        scaleFlag[j + 2] = hasScale ? it[6] : 1.0;
        if (it.length >= 8 && it[7] >= 0 && palette && palette[it[7]]) {
          const rgb = palette[it[7]];
          scaleFlag[j + 3] = 1.0;
          colData[j]     = rgb[0];
          colData[j + 1] = rgb[1];
          colData[j + 2] = rgb[2];
          colData[j + 3] = 1.0;
        } else {
          scaleFlag[j + 3] = 0.0;
        }
      }

      const bInstPosRot = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, bInstPosRot);
      gl.bufferData(gl.ARRAY_BUFFER, posRot, gl.STATIC_DRAW);

      const bInstScale = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, bInstScale);
      gl.bufferData(gl.ARRAY_BUFFER, scaleFlag, gl.STATIC_DRAW);

      const bInstCol = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, bInstCol);
      gl.bufferData(gl.ARRAY_BUFFER, colData, gl.STATIC_DRAW);

      let triVao = null;
      if (proto.bPos && proto.triCount > 0) {
        triVao = gl.createVertexArray();
        gl.bindVertexArray(triVao);
        gl.bindBuffer(gl.ARRAY_BUFFER, proto.bPos);
        gl.enableVertexAttribArray(0);
        gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0);
        gl.bindBuffer(gl.ARRAY_BUFFER, proto.bNrm);
        gl.enableVertexAttribArray(1);
        gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 0, 0);
        gl.bindBuffer(gl.ARRAY_BUFFER, proto.bCol);
        gl.enableVertexAttribArray(2);
        gl.vertexAttribPointer(2, 4, gl.FLOAT, false, 0, 0);
        gl.bindBuffer(gl.ARRAY_BUFFER, bInstPosRot);
        gl.enableVertexAttribArray(3);
        gl.vertexAttribPointer(3, 4, gl.FLOAT, false, 0, 0);
        gl.vertexAttribDivisor(3, 1);
        gl.bindBuffer(gl.ARRAY_BUFFER, bInstScale);
        gl.enableVertexAttribArray(4);
        gl.vertexAttribPointer(4, 4, gl.FLOAT, false, 0, 0);
        gl.vertexAttribDivisor(4, 1);
        gl.bindBuffer(gl.ARRAY_BUFFER, bInstCol);
        gl.enableVertexAttribArray(5);
        gl.vertexAttribPointer(5, 4, gl.FLOAT, false, 0, 0);
        gl.vertexAttribDivisor(5, 1);
        if (proto.bUv) {
          gl.bindBuffer(gl.ARRAY_BUFFER, proto.bUv);
          gl.enableVertexAttribArray(6);
          gl.vertexAttribPointer(6, 2, gl.FLOAT, false, 0, 0);
        }
        gl.bindVertexArray(null);
      }

      let edgeVao = null;
      if (proto.bEdge && proto.edgeCount > 0) {
        edgeVao = gl.createVertexArray();
        gl.bindVertexArray(edgeVao);
        gl.bindBuffer(gl.ARRAY_BUFFER, proto.bEdge);
        gl.enableVertexAttribArray(0);
        gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0);
        gl.bindBuffer(gl.ARRAY_BUFFER, bInstPosRot);
        gl.enableVertexAttribArray(3);
        gl.vertexAttribPointer(3, 4, gl.FLOAT, false, 0, 0);
        gl.vertexAttribDivisor(3, 1);
        gl.bindBuffer(gl.ARRAY_BUFFER, bInstScale);
        gl.enableVertexAttribArray(4);
        gl.vertexAttribPointer(4, 4, gl.FLOAT, false, 0, 0);
        gl.vertexAttribDivisor(4, 1);
        gl.bindVertexArray(null);
      }

      batches.push({
        compId,
        triVao,
        triCount: proto.triCount,
        edgeVao,
        edgeCount: proto.edgeCount,
        instCount: n,
        hasUv: Boolean(proto.hasUv),
        isTreeCard: compId.startsWith("tree_c_"),
        isTreeMaquette: compId.startsWith("tree_b_"),
      });
    }
    return batches;
  }

  // --- UI Synchronization ---
  const secPosRow = document.getElementById("secPosRow");
  const secAngRow = document.getElementById("secAngRow");
  const secToolsRow = document.getElementById("secToolsRow");
  const secPosSlider = document.getElementById("secPosSlider");
  const secPosVal = document.getElementById("secPosVal");
  const secAxisLabel = document.getElementById("secAxisLabel");
  const secAngSlider = document.getElementById("secAngSlider");
  const secAngVal = document.getElementById("secAngVal");
  const orthoBtn = document.getElementById("orthoToggleBtn");
  const shadowBtn = document.getElementById("shadowToggleBtn");
  const sunDateSlider = document.getElementById("sunDateSlider");
  const sunDateVal = document.getElementById("sunDateVal");
  const sunHourSlider = document.getElementById("sunHourSlider");
  const sunHourVal = document.getElementById("sunHourVal");
  const sunAzAltBadge = document.getElementById("sunAzAltBadge");
  const hudSunTag = document.getElementById("hudSunTag");
  const heliodonCheck = document.getElementById("heliodonCheck");
  const sunPlayBtn = document.getElementById("sunPlayBtn");

  function syncSunUi() {
    const s = solarVectorAt(sun.doy, sun.hour);
    const dateStr = formatDayOfYear(sun.doy);
    const timeStr = formatSolarHour(sun.hour);
    const oct = compassOctant(s.azDeg);
    sunDateSlider.value = String(sun.doy);
    sunDateVal.textContent = dateStr;
    sunHourSlider.value = String(sun.hour);
    sunHourVal.textContent = timeStr;
    const altTxt = s.altDeg >= 0 ? `Alt ${s.altDeg.toFixed(1)}\u00b0` : `Below Horizon (${s.altDeg.toFixed(1)}\u00b0)`;
    sunAzAltBadge.textContent = `True Az ${s.azDeg.toFixed(1)}\u00b0 ${oct} \u00b7 ${altTxt}`;
    hudSunTag.textContent = `45.06\u00b0 N \u00b7 ${dateStr} \u00b7 ${timeStr} \u00b7 True Az ${s.azDeg.toFixed(0)}\u00b0 ${oct}, Alt ${s.altDeg.toFixed(1)}\u00b0 \u00b7 Plan N +${REF_NORTH_CW_DEG.toFixed(1)}\u00b0`;

    document.querySelectorAll("#seasonPills .pill-btn").forEach(b => {
      const bd = parseInt(b.dataset.doy, 10);
      const match = Math.abs(sun.doy - bd) <= 3 || (bd === 264 && Math.abs(sun.doy - 80) <= 3);
      b.classList.toggle("active", match);
    });
    document.querySelectorAll("#casterModePills .pill-btn").forEach(b => {
      b.classList.toggle("active", b.dataset.caster === sun.caster);
    });
    heliodonCheck.checked = sun.heliodon;
    shadowBtn.classList.toggle("active", sun.shadows);
    sunPlayBtn.textContent = sun.playing ? "\u23f8 Pause" : "\u25b6 Play Day";
    if (sun.heliodon) {
      rebuildHeliodonGeometry();
    }
  }

  function configureSectionSliderRange(mode) {
    if (mode === "x") {
      secPosSlider.min = "-40"; secPosSlider.max = "32"; secPosSlider.step = "0.05";
      secAxisLabel.textContent = "East\u2013West Position (X)";
    } else if (mode === "y") {
      secPosSlider.min = "-24"; secPosSlider.max = "30"; secPosSlider.step = "0.05";
      secAxisLabel.textContent = "South\u2013North Position (Y)";
    } else if (mode === "z") {
      secPosSlider.min = "-10.2"; secPosSlider.max = "6.6"; secPosSlider.step = "0.04";
      secAxisLabel.textContent = "Elevation Cut (Z)";
    } else if (mode === "radial") {
      secPosSlider.min = "-15"; secPosSlider.max = "15"; secPosSlider.step = "0.05";
      secAxisLabel.textContent = "Offset from WP #3 Ray";
    }
  }

  function syncSectionUi() {
    document.querySelectorAll("#secModePills .pill-btn").forEach(b => {
      b.classList.toggle("active", b.dataset.mode === sec.mode);
    });
    const active = sec.mode !== "off";
    secPosRow.style.display = active ? "flex" : "none";
    secAngRow.style.display = sec.mode === "radial" ? "flex" : "none";
    secToolsRow.style.display = active ? "flex" : "none";

    if (active) {
      configureSectionSliderRange(sec.mode);
      secPosSlider.value = String(sec.d);
      secPosVal.textContent = formatFeetInches(sec.d);
      secAngSlider.value = String(sec.radialDeg);
      secAngVal.textContent = `${sec.radialDeg.toFixed(1)}\u00b0`;
    }
    document.getElementById("secPocheCheck").checked = sec.poche;
    document.querySelectorAll(".swatch-btn").forEach(s => {
      s.classList.toggle("active", s.dataset.poche === sec.pocheTone);
    });
    orthoBtn.classList.toggle("active", cam.ortho);
  }

  function syncUiCheckboxes() {
    document.querySelectorAll("#layerList input[type=checkbox]").forEach(cb => {
      cb.checked = Boolean(layerVisible[cb.dataset.layer]);
    });
    const roofHidden = layerVisible["7_Roof_And_Daylight_Scoop"] === false;
    document.getElementById("roofCutawayBtn").classList.toggle("active", roofHidden);
    if (treesToggleBtn) {
      const label = treeMode === "solid" ? "Trees: Solid" : (treeMode === "ghost" ? "Trees: Ghost" : "Trees: Off");
      treesToggleBtn.innerHTML = `&#127794; ${label} <span class="kbd-badge">T</span>`;
      treesToggleBtn.classList.toggle("active", treeMode !== "off");
    }
    if (lightsToggleBtn) {
      lightsToggleBtn.innerHTML = `&#128161; Lights: ${lightsOn ? "On" : "Off"} <span class="kbd-badge">L</span>`;
      lightsToggleBtn.classList.toggle("active", lightsOn);
    }
    if (structureToggleBtn) {
      const lblMap = {
        off: "Structure: Off",
        hybrid: "Structure: Hybrid",
        skeleton: "Structure: Conc + Steel",
        concrete: "Structure: Concrete Only",
        steel: "Structure: Steel Only",
      };
      structureToggleBtn.innerHTML = `&#9638; ${lblMap[structureMode] || "Structure: Off"} <span class="kbd-badge">S</span>`;
      structureToggleBtn.classList.toggle("active", structureMode !== "off");
    }
    document.querySelectorAll("#structModePills [data-smode]").forEach(btn => {
      btn.classList.toggle("active", btn.dataset.smode === structureMode);
    });
    orthoBtn.classList.toggle("active", cam.ortho);
  }

  function applyPreset(key) {
    const p = PRESETS[key] || PRESETS.hillside_hero;
    cam.target = [...p.target];
    cam.yaw = p.yaw;
    cam.pitch = p.pitch;
    cam.dist = p.dist;
    cam.fov = p.fov;
    cam.shiftX = p.shiftX || 0.0;
    cam.shiftY = p.shiftY || 0.0;
    cam.ortho = Boolean(p.ortho);

    if (p.section) {
      sec.mode = p.section.mode;
      sec.d = p.section.d;
      sec.flip = p.section.flip ?? 1;
      if (p.section.radialDeg !== undefined) sec.radialDeg = p.section.radialDeg;
    } else {
      sec.mode = "off";
    }

    if (p.sun) {
      sun.doy = p.sun.doy;
      sun.hour = p.sun.hour;
      sun.caster = p.sun.caster || "envelope";
      sun.heliodon = Boolean(p.sun.heliodon);
    }

    if (p.trees) {
      treeMode = p.trees;
    } else if (p.group === "section") {
      treeMode = "off";
    }
    gpuLayers.forEach(l => {
      if (l.name === "8_PreConstruction_Hill") {
        layerVisible[l.name] = bareHill;
      } else if (l.name === "9_Campus_Trees") {
        layerVisible[l.name] = !bareHill && treeMode !== "off" && !(p.hideLayers || []).includes(l.name);
      } else {
        layerVisible[l.name] = !(p.hideLayers || []).includes(l.name);
      }
    });
    if (structureMode === "skeleton" || structureMode === "concrete" || structureMode === "steel") {
      layerVisible["1_Abbey_Hillside_Site"] = false;
      layerVisible["9_Campus_Trees"] = false;
      layerVisible["5_Structural_Frame"] = structureMode !== "steel";
      layerVisible["5b_Structural_Steel_Frame"] = structureMode !== "concrete";
    } else if (structureMode === "hybrid") {
      layerVisible["1_Abbey_Hillside_Site"] = false;
      layerVisible["9_Campus_Trees"] = false;
      layerVisible["6_Envelope_And_South_Wing"] = false;
      layerVisible["7_Roof_And_Daylight_Scoop"] = false;
    }
    syncUiCheckboxes();
    syncSectionUi();
    syncSunUi();

    document.querySelectorAll(".cam-btn").forEach(b => {
      b.classList.toggle("active", b.dataset.cam === key);
    });
    document.getElementById("camTitle").textContent = p.title;
    document.getElementById("camDesc").textContent = p.desc;
    requestRender();
  }

  // Build View, Sun Study & Section Preset Buttons
  const presetContainer = document.getElementById("presetButtons");
  const sunPresetContainer = document.getElementById("sunPresetButtons");
  const secPresetContainer = document.getElementById("sectionPresetButtons");
  Object.entries(PRESETS).forEach(([k, v]) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = v.group === "section" ? "cam-btn sec-preset" : (v.group === "sun" ? "cam-btn sun-preset" : "cam-btn");
    btn.dataset.cam = k;
    btn.textContent = v.label;
    btn.addEventListener("click", () => applyPreset(k));
    if (v.group === "section") {
      secPresetContainer.appendChild(btn);
    } else if (v.group === "sun") {
      sunPresetContainer.appendChild(btn);
    } else {
      presetContainer.appendChild(btn);
    }
  });

  // Wire Sun & Daylight Study Controls
  document.querySelectorAll("#seasonPills .pill-btn").forEach(btn => {
    btn.addEventListener("click", () => {
      sun.doy = parseInt(btn.dataset.doy, 10);
      syncSunUi();
      requestRender();
    });
  });

  sunDateSlider.addEventListener("input", () => {
    sun.doy = parseInt(sunDateSlider.value, 10);
    syncSunUi();
    requestRender();
  });

  sunHourSlider.addEventListener("input", () => {
    sun.hour = parseFloat(sunHourSlider.value);
    syncSunUi();
    requestRender();
  });

  document.querySelectorAll("#casterModePills .pill-btn").forEach(btn => {
    btn.addEventListener("click", () => {
      sun.caster = btn.dataset.caster;
      syncSunUi();
      requestRender();
    });
  });

  heliodonCheck.addEventListener("change", e => {
    sun.heliodon = e.target.checked;
    syncSunUi();
    requestRender();
  });

  shadowBtn.addEventListener("click", () => {
    sun.shadows = !sun.shadows;
    syncSunUi();
    requestRender();
  });

  let lastAnimTs = 0;
  function stepSunAnimation(ts) {
    if (!sun.playing) return;
    if (lastAnimTs > 0) {
      const dt = Math.min(0.1, (ts - lastAnimTs) / 1000.0);
      sun.hour += dt * 1.35; // ~1.35 solar hours per real second
      if (sun.hour > 20.2) sun.hour = 5.0;
      syncSunUi();
      drawScene();
    }
    lastAnimTs = ts;
    requestAnimationFrame(stepSunAnimation);
  }

  sunPlayBtn.addEventListener("click", () => {
    sun.playing = !sun.playing;
    lastAnimTs = 0;
    syncSunUi();
    if (sun.playing) requestAnimationFrame(stepSunAnimation);
  });

  // Wire Section Mode Pills & Sliders
  document.querySelectorAll("#secModePills .pill-btn").forEach(btn => {
    btn.addEventListener("click", () => {
      const newMode = btn.dataset.mode;
      if (newMode !== sec.mode) {
        sec.mode = newMode;
        sec.flip = 1;
        if (newMode === "x") sec.d = -3.41;
        else if (newMode === "y") { sec.d = 5.20; sec.flip = -1; }
        else if (newMode === "z") sec.d = 1.50;
        else if (newMode === "radial") { sec.radialDeg = 99.4; sec.d = 0.0; }
      }
      document.querySelectorAll(".cam-btn").forEach(b => b.classList.remove("active"));
      syncSectionUi();
      requestRender();
    });
  });

  secPosSlider.addEventListener("input", () => {
    sec.d = parseFloat(secPosSlider.value);
    secPosVal.textContent = formatFeetInches(sec.d);
    requestRender();
  });

  secAngSlider.addEventListener("input", () => {
    sec.radialDeg = parseFloat(secAngSlider.value);
    secAngVal.textContent = `${sec.radialDeg.toFixed(1)}\u00b0`;
    requestRender();
  });

  document.getElementById("secFlipBtn").addEventListener("click", () => {
    sec.flip *= -1;
    requestRender();
  });

  document.getElementById("secPocheCheck").addEventListener("change", e => {
    sec.poche = e.target.checked;
    requestRender();
  });

  document.querySelectorAll(".swatch-btn").forEach(btn => {
    btn.addEventListener("click", () => {
      sec.pocheTone = btn.dataset.poche;
      syncSectionUi();
      requestRender();
    });
  });

  orthoBtn.addEventListener("click", () => {
    cam.ortho = !cam.ortho;
    syncUiCheckboxes();
    requestRender();
  });

  document.getElementById("roofCutawayBtn").addEventListener("click", () => {
    const cur = Boolean(layerVisible["7_Roof_And_Daylight_Scoop"]);
    layerVisible["7_Roof_And_Daylight_Scoop"] = !cur;
    syncUiCheckboxes();
    requestRender();
  });

  if (treesToggleBtn) {
    treesToggleBtn.addEventListener("click", () => {
      cycleTreeMode();
    });
  }

  function toggleLights(forceVal) {
    lightsOn = (forceVal !== undefined) ? Boolean(forceVal) : !lightsOn;
    syncUiCheckboxes();
    requestRender();
  }

  if (lightsToggleBtn) {
    lightsToggleBtn.addEventListener("click", () => {
      toggleLights();
    });
  }

  if (structureToggleBtn) {
    structureToggleBtn.addEventListener("click", () => {
      cycleStructureMode();
    });
  }

  const detailCard = document.getElementById("detailInspectorCard");
  const detailCardSheet = document.getElementById("detailCardSheet");
  const detailCardTitle = document.getElementById("detailCardTitle");
  const detailCardImg = document.getElementById("detailCardImg");
  const detailCardNotes = document.getElementById("detailCardNotes");
  const detailHybridBtn = document.getElementById("detailHybridBtn");
  const detailSkelBtn = document.getElementById("detailSkelBtn");
  const detailConcreteBtn = document.getElementById("detailConcreteBtn");
  const detailSteelBtn = document.getElementById("detailSteelBtn");
  const detailCloseBtn = document.getElementById("detailCloseBtn");

  document.querySelectorAll("#structModePills [data-smode]").forEach(btn => {
    btn.addEventListener("click", () => setStructureMode(btn.dataset.smode));
  });

  if (detailCloseBtn && detailCard) {
    detailCloseBtn.addEventListener("click", () => {
      detailCard.style.display = "none";
      activeDetailId = null;
      document.querySelectorAll("[data-detail-id]").forEach(b => b.classList.remove("active"));
    });
  }
  if (detailHybridBtn) detailHybridBtn.addEventListener("click", () => setStructureMode("hybrid"));
  if (detailSkelBtn) detailSkelBtn.addEventListener("click", () => setStructureMode("skeleton"));
  if (detailConcreteBtn) detailConcreteBtn.addEventListener("click", () => setStructureMode("concrete"));
  if (detailSteelBtn) detailSteelBtn.addEventListener("click", () => setStructureMode("steel"));

  function focusStructuralDetail(detailId) {
    const det = structuralDetails.find(d => d.id === detailId);
    if (!det) return;
    activeDetailId = det.id;
    document.querySelectorAll("[data-detail-id]").forEach(b => {
      b.classList.toggle("active", b.dataset.detailId === det.id);
    });
    const cp = det.camera_preset || {};
    if (Array.isArray(cp.eye_ft) && Array.isArray(cp.target_ft)) {
      const FT2M = 0.3048;
      const tgt = cp.target_ft.map(v => v * FT2M);
      const eye = cp.eye_ft.map(v => v * FT2M);
      const dx = eye[0] - tgt[0], dy = eye[1] - tgt[1], dz = eye[2] - tgt[2];
      const dist = Math.max(1.0, Math.hypot(dx, dy, dz));
      cam.target = tgt;
      cam.dist = dist;
      cam.yaw = Math.atan2(dy, dx);
      cam.pitch = Math.asin(Math.max(-0.98, Math.min(0.98, dz / dist)));
      cam.fov = Number(cp.fov_deg || 52);
      cam.ortho = false;
      cam.shiftX = 0.0;
      cam.shiftY = 0.0;
    }
    const sp = det.section_plane || {};
    const nrm = sp.normal || [];
    if (nrm.length === 3 && Math.abs(nrm[2]) > 0.92 && sp.offset_ft !== undefined) {
      sec.mode = "z";
      sec.d = Number(sp.offset_ft) * 0.3048;
      sec.flip = 1;
    } else {
      sec.mode = "off";
    }
    syncSectionUi();
    setStructureMode(det.id === "SUB_S2S4" ? "skeleton" : "hybrid");
    if (detailCard) {
      detailCardSheet.textContent = `${det.id} · ${String(det.sheet || "").replace(/_gm.*\.jpg$/, "").toUpperCase()}`;
      detailCardTitle.textContent = det.title || det.id;
      detailCardImg.src = `overlays/structural_details/crops/${det.id}.png`;
      detailCardNotes.textContent = det.notes || "";
      detailCard.style.display = "flex";
    }
    document.getElementById("camTitle").textContent = det.title || det.id;
    document.getElementById("camDesc").textContent = det.notes || "";
    requestRender();
  }

  // UI Panels ('m'), Structure ('s'), Trees ('t') & Fullscreen ('f') Controls + Hotkeys
  const menuToggleBtn = document.getElementById("menuToggleBtn");
  const restoreUiBtn = document.getElementById("restoreUiBtn");
  const fullscreenBtn = document.getElementById("fullscreenBtn");

  function toggleMenus() {
    const hidden = document.body.classList.toggle("menus-hidden");
    if (menuToggleBtn) menuToggleBtn.classList.toggle("active", hidden);
    requestRender();
  }

  function toggleFullscreen() {
    if (!document.fullscreenElement) {
      document.documentElement.requestFullscreen().catch(() => {});
    } else if (document.exitFullscreen) {
      document.exitFullscreen().catch(() => {});
    }
  }

  if (menuToggleBtn) menuToggleBtn.addEventListener("click", toggleMenus);
  if (restoreUiBtn) restoreUiBtn.addEventListener("click", toggleMenus);
  if (fullscreenBtn) fullscreenBtn.addEventListener("click", toggleFullscreen);

  document.addEventListener("fullscreenchange", () => {
    if (fullscreenBtn) {
      fullscreenBtn.classList.toggle("active", Boolean(document.fullscreenElement));
    }
    requestRender();
  });

  window.addEventListener("keydown", e => {
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    const tag = e.target && e.target.tagName;
    if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
    const key = e.key.toLowerCase();
    if (key === "f") {
      e.preventDefault();
      toggleFullscreen();
    } else if (key === "m") {
      e.preventDefault();
      toggleMenus();
    } else if (key === "s") {
      e.preventDefault();
      cycleStructureMode();
    } else if (key === "t") {
      e.preventDefault();
      cycleTreeMode();
    } else if (key === "l") {
      e.preventDefault();
      toggleLights();
    }
  });

  // Mouse Orbit / Pan / Zoom
  let dragging = false, panMode = false, lx = 0, ly = 0;
  canvas.addEventListener("contextmenu", e => e.preventDefault());
  canvas.addEventListener("mousedown", e => {
    dragging = true;
    panMode = (e.button === 2 || e.shiftKey);
    lx = e.clientX; ly = e.clientY;
  });
  window.addEventListener("mouseup", () => { dragging = false; });
  window.addEventListener("mousemove", e => {
    if (!dragging) return;
    const dx = e.clientX - lx, dy = e.clientY - ly;
    lx = e.clientX; ly = e.clientY;
    if (panMode) {
      const scale = cam.dist * 0.0014;
      const cp = Math.cos(cam.pitch), sp = Math.sin(cam.pitch);
      const fx = -cp * Math.cos(cam.yaw), fy = -cp * Math.sin(cam.yaw), fz = -sp;
      let rx = fy, ry = -fx;
      const rl = Math.hypot(rx, ry) || 1;
      rx /= rl; ry /= rl;
      const ux = ry * fz, uy = -rx * fz, uz = rx * fy - ry * fx;
      cam.target[0] += (-rx * dx + ux * dy) * scale;
      cam.target[1] += (-ry * dx + uy * dy) * scale;
      cam.target[2] += (uz * dy) * scale;
    } else {
      cam.yaw -= dx * 0.0065;
      cam.pitch = Math.max(-1.45, Math.min(1.568, cam.pitch + dy * 0.0065));
    }
    requestRender();
  });
  canvas.addEventListener("wheel", e => {
    e.preventDefault();
    cam.dist = Math.max(2.5, Math.min(340.0, cam.dist * Math.exp(e.deltaY * 0.001)));
    requestRender();
  }, { passive: false });

  let rafPending = false;
  function requestRender() {
    if (!rafPending) {
      rafPending = true;
      requestAnimationFrame(drawScene);
    }
  }

  function updateCapQuadGeometry(planeVec4, planeShift) {
    const nx = planeVec4[0], ny = planeVec4[1], nz = planeVec4[2];
    const d = planeVec4[3] + planeShift;

    let ax = 0, ay = 0, az = 1;
    if (Math.abs(nz) > 0.85) { ax = 1; ay = 0; az = 0; }
    let t1x = ay * nz - az * ny;
    let t1y = az * nx - ax * nz;
    let t1z = ax * ny - ay * nx;
    const t1l = Math.hypot(t1x, t1y, t1z) || 1;
    t1x /= t1l; t1y /= t1l; t1z /= t1l;

    const t2x = ny * t1z - nz * t1y;
    const t2y = nz * t1x - nx * t1z;
    const t2z = nx * t1y - ny * t1x;

    const refDot = nx * 0.0 + ny * 5.0 + nz * (-2.0);
    const cx = 0.0 + (d - refDot) * nx;
    const cy = 5.0 + (d - refDot) * ny;
    const cz = -2.0 + (d - refDot) * nz;

    const R = 185.0;
    const p0 = [cx - R * t1x - R * t2x, cy - R * t1y - R * t2y, cz - R * t1z - R * t2z];
    const p1 = [cx + R * t1x - R * t2x, cy + R * t1y - R * t2y, cz + R * t1z - R * t2z];
    const p2 = [cx + R * t1x + R * t2x, cy + R * t1y + R * t2y, cz + R * t1z + R * t2z];
    const p3 = [cx - R * t1x + R * t2x, cy - R * t1y + R * t2y, cz - R * t1z + R * t2z];

    const verts = new Float32Array([
      ...p0, ...p1, ...p2,
      ...p0, ...p2, ...p3
    ]);
    gl.bindBuffer(gl.ARRAY_BUFFER, capBuf);
    gl.bufferSubData(gl.ARRAY_BUFFER, 0, verts);
    return { t1: [t1x, t1y, t1z], t2: [t2x, t2y, t2z] };
  }

  let expectedLayerCount = 0;
  let loadedLayerCount = 0;

  function drawStencilPochePass(mvp, clipPlane, layersSubset, capColor, isEarth, planeShift, depthBias, sliceMode) {
    const valid = layersSubset.filter(l => {
      if (!l || !layerVisible[l.name]) return false;
      const hasInst = l.instBatches && l.instBatches.length > 0;
      if (sliceMode === "concrete") return Boolean(l.opaque.vao) && l.structVerts > 0;
      if (sliceMode === "concrete_only") return Boolean(l.opaque.vao) && l.concreteVerts > 0;
      if (sliceMode === "steel_only") return Boolean(l.opaque.vao) && l.steelVerts > 0;
      if (sliceMode === "arch_only") return Boolean(l.opaque.vao) && (l.pocheVerts > l.structVerts);
      if (sliceMode === "furn") return (Boolean(l.opaque.vao) && (l.opaque.count - l.pocheVerts) > 0) || hasInst;
      if (sliceMode === "struct") return Boolean(l.opaque.vao) && l.pocheVerts > 0;
      return (Boolean(l.opaque.vao) && l.opaque.count > 0) || hasInst;
    });
    if (valid.length === 0) return;

    gl.clear(gl.STENCIL_BUFFER_BIT);
    gl.enable(gl.STENCIL_TEST);
    gl.disable(gl.CULL_FACE);
    gl.disable(gl.DEPTH_TEST);
    gl.depthMask(false);
    gl.colorMask(false, false, false, false);

    gl.stencilFunc(gl.ALWAYS, 0, 0xFF);
    gl.stencilOpSeparate(gl.BACK, gl.KEEP, gl.KEEP, gl.INCR_WRAP);
    gl.stencilOpSeparate(gl.FRONT, gl.KEEP, gl.KEEP, gl.DECR_WRAP);

    gl.useProgram(progStencil);
    gl.uniformMatrix4fv(gl.getUniformLocation(progStencil, "uMVP"), false, mvp);
    gl.uniform4fv(gl.getUniformLocation(progStencil, "uClipPlane"), clipPlane);
    const locStInst = gl.getUniformLocation(progStencil, "uInstanced");

    for (const lyr of valid) {
      if (lyr.opaque.vao) {
        gl.uniform1i(locStInst, 0);
        gl.bindVertexArray(lyr.opaque.vao);
        if (sliceMode === "concrete") {
          if (lyr.structVerts > 0) gl.drawArrays(gl.TRIANGLES, 0, lyr.structVerts);
        } else if (sliceMode === "concrete_only") {
          if (lyr.concreteVerts > 0) gl.drawArrays(gl.TRIANGLES, 0, lyr.concreteVerts);
        } else if (sliceMode === "steel_only") {
          if (lyr.steelVerts > 0) gl.drawArrays(gl.TRIANGLES, lyr.concreteVerts, lyr.steelVerts);
        } else if (sliceMode === "arch_only") {
          const ac = lyr.pocheVerts - lyr.structVerts;
          if (ac > 0) gl.drawArrays(gl.TRIANGLES, lyr.structVerts, ac);
        } else if (sliceMode === "furn") {
          const fc = lyr.opaque.count - lyr.pocheVerts;
          if (fc > 0) gl.drawArrays(gl.TRIANGLES, lyr.pocheVerts, fc);
        } else if (sliceMode === "struct") {
          if (lyr.pocheVerts > 0) gl.drawArrays(gl.TRIANGLES, 0, lyr.pocheVerts);
        } else if (lyr.opaque.count > 0) {
          gl.drawArrays(gl.TRIANGLES, 0, lyr.opaque.count);
        }
      }
      if ((sliceMode === "furn" || sliceMode === "all") && lyr.instBatches && lyr.instBatches.length > 0) {
        gl.uniform1i(locStInst, 1);
        for (const b of lyr.instBatches) {
          if (!b.triVao) continue;
          gl.bindVertexArray(b.triVao);
          gl.drawArraysInstanced(gl.TRIANGLES, 0, b.triCount, b.instCount);
        }
        gl.uniform1i(locStInst, 0);
      }
    }

    const basis = updateCapQuadGeometry(clipPlane, planeShift);
    gl.colorMask(true, true, true, true);
    gl.enable(gl.DEPTH_TEST);
    gl.depthMask(true);
    gl.stencilFunc(gl.NOTEQUAL, 0, 0xFF);
    gl.stencilOp(gl.KEEP, gl.KEEP, gl.KEEP);

    gl.useProgram(progCap);
    gl.uniformMatrix4fv(gl.getUniformLocation(progCap, "uMVP"), false, mvp);
    gl.uniform3fv(gl.getUniformLocation(progCap, "uCapColor"), capColor);
    gl.uniform1i(gl.getUniformLocation(progCap, "uIsEarth"), isEarth ? 1 : 0);
    gl.uniform3fv(gl.getUniformLocation(progCap, "uT1"), basis.t1);
    gl.uniform3fv(gl.getUniformLocation(progCap, "uT2"), basis.t2);
    gl.uniform1f(gl.getUniformLocation(progCap, "uDepthBias"), depthBias);

    gl.bindVertexArray(capVao);
    gl.drawArrays(gl.TRIANGLES, 0, 6);
    gl.disable(gl.STENCIL_TEST);
  }

  function computeLightMatrix(sunDir) {
    const zoomT = Math.min(1.0, Math.max(0.0, (cam.dist - 14.0) / 36.0));
    const wideT = Math.min(1.0, Math.max(0.0, (cam.dist - 95.0) / 115.0));
    const shadowRadius = 16.0 + zoomT * 48.0 + wideT * 124.0;
    const focus = [
      (cam.target[0] * (1.0 - zoomT) + (-1.5) * zoomT) * (1.0 - wideT) + 4.0 * wideT,
      (cam.target[1] * (1.0 - zoomT) + 4.5 * zoomT) * (1.0 - wideT) + (-36.0) * wideT,
      (cam.target[2] * (1.0 - zoomT) + (-1.2) * zoomT) * (1.0 - wideT) + 0.0 * wideT
    ];
    const lightEye = [
      focus[0] + sunDir[0] * 195.0,
      focus[1] + sunDir[1] * 195.0,
      focus[2] + sunDir[2] * 195.0
    ];
    const lView = lookAtZUp(lightEye, focus);
    const texelWorld = (2.0 * shadowRadius) / SHADOW_SIZE;
    lView[12] = Math.round(lView[12] / texelWorld) * texelWorld;
    lView[13] = Math.round(lView[13] / texelWorld) * texelWorld;
    const lProj = orthographic(shadowRadius, shadowRadius, 10.0, 440.0);
    return {
      lightMVP: mul4(lProj, lView),
      texelWorld
    };
  }

  function drawScene() {
    rafPending = false;
    const dpr = (fixedW > 0 && fixedH > 0) ? 1 : Math.min(window.devicePixelRatio || 1, 2);
    const w = (fixedW > 0) ? fixedW : Math.floor(window.innerWidth * dpr);
    const h = (fixedH > 0) ? fixedH : Math.floor(window.innerHeight * dpr);
    if (canvas.width !== w || canvas.height !== h) {
      canvas.width = w; canvas.height = h;
    }

    const skelOnly = (structureMode === "skeleton" || structureMode === "concrete" || structureMode === "steel");
    const showConc = structureMode !== "steel";
    const showSteel = structureMode !== "concrete";
    const structCut = structureMode !== "off";
    const sunState = computeSunState();
    const clipEnabled = sec.mode !== "off" ? 1 : 0;
    const clipPlane = getClipPlaneVec4();
    const cladActive = clad.mode !== "off" && !skelOnly;
    const cladPlane = getCladPlaneVec4();
    const cladPlaneInv = [-cladPlane[0], -cladPlane[1], -cladPlane[2], -cladPlane[3]];
    const { lightMVP, texelWorld } = computeLightMatrix(sunState.dir);

    const siteVertCount = (lyr) => (bareHill && lyr.name === "1_Abbey_Hillside_Site") ? lyr.pocheVerts : lyr.opaque.count;

    // 0. 4096x4096 Orthographic Solar Shadow-Map Pass
    if (gpuLayers.length > 0 && sun.shadows && sunState.sunUp > 0.001) {
      gl.bindFramebuffer(gl.FRAMEBUFFER, shadowFbo);
      gl.viewport(0, 0, SHADOW_SIZE, SHADOW_SIZE);
      gl.enable(gl.DEPTH_TEST);
      gl.depthMask(true);
      gl.disable(gl.BLEND);
      gl.disable(gl.CULL_FACE);
      gl.enable(gl.POLYGON_OFFSET_FILL);
      gl.polygonOffset(1.65, 3.2);
      gl.clear(gl.DEPTH_BUFFER_BIT);

      const shadowClip = ((sun.caster === "cutaway" || structCut || cladActive || buildClipZ < 100.0) && clipEnabled) ? 1 : 0;
      gl.activeTexture(gl.TEXTURE1);
      gl.bindTexture(gl.TEXTURE_2D, foliageTex);
      gl.useProgram(progShadow);
      gl.uniformMatrix4fv(gl.getUniformLocation(progShadow, "uLightMVP"), false, lightMVP);
      gl.uniform1i(gl.getUniformLocation(progShadow, "uClipEnabled"), shadowClip);
      gl.uniform4fv(gl.getUniformLocation(progShadow, "uClipPlane"), clipPlane);
      gl.uniform1i(gl.getUniformLocation(progShadow, "uFoliageAtlas"), 1);
      const locShAlphaTest = gl.getUniformLocation(progShadow, "uUseAlphaTest");
      const locShClip2En = gl.getUniformLocation(progShadow, "uClip2Enabled");
      const locShClip2Pl = gl.getUniformLocation(progShadow, "uClip2Plane");
      const locShBuildZ = gl.getUniformLocation(progShadow, "uBuildClipZ");
      const locShInst = gl.getUniformLocation(progShadow, "uInstanced");
      gl.uniform1i(locShAlphaTest, 0);

      for (const lyr of gpuLayers) {
        if (!lyr || !lyr.loaded || lyr.name.startsWith("0_")) continue;
        const hasInst = lyr.instBatches && lyr.instBatches.length > 0;
        if (!lyr.opaque.vao && !hasInst) continue;
        if (lyr.name === "8_PreConstruction_Hill" && !bareHill) continue;
        const isFormwork = lyr.name === "5c_Concrete_Formwork";
        if (isFormwork && buildClipZ >= 50.0) continue;
        const isTrees = lyr.name === "9_Campus_Trees";
        if (isTrees && (!layerVisible[lyr.name] || treeMode !== "solid")) continue;
        const isBld = isBuildingLayer(lyr.name);
        if ((sun.caster === "cutaway" || structCut || cladActive || bareHill || buildClipZ < 100.0) && !layerVisible[lyr.name]) continue;
        const bldClip = (isBld || lyr.name === "8_PreConstruction_Hill") ? buildClipZ : 1e6;
        gl.uniform1f(locShBuildZ, bldClip);
        if (cladActive && isBld) {
          gl.uniform1i(locShClip2En, 1);
          if (lyr.opaque.vao) {
            gl.uniform1i(locShInst, 0);
            gl.uniform1i(locShAlphaTest, 0);
            gl.bindVertexArray(lyr.opaque.vao);
            gl.uniform4fv(locShClip2Pl, cladPlane);
            gl.drawArrays(gl.TRIANGLES, 0, lyr.opaque.count);
            if (lyr.structVerts > 0) {
              gl.uniform4fv(locShClip2Pl, cladPlaneInv);
              gl.drawArrays(gl.TRIANGLES, 0, lyr.structVerts);
            }
          }
          if (hasInst) {
            gl.uniform1i(locShInst, 1);
            gl.uniform4fv(locShClip2Pl, cladPlane);
            for (const b of lyr.instBatches) {
              if (!b.triVao) continue;
              gl.uniform1i(locShAlphaTest, b.hasUv ? 1 : 0);
              gl.bindVertexArray(b.triVao);
              gl.drawArraysInstanced(gl.TRIANGLES, 0, b.triCount, b.instCount);
            }
            gl.uniform1i(locShAlphaTest, 0);
          }
        } else {
          gl.uniform1i(locShClip2En, 0);
          if (lyr.opaque.vao) {
            if (skelOnly && isBld && !isFormwork) {
              gl.uniform1i(locShInst, 0);
              gl.uniform1i(locShAlphaTest, 0);
              gl.bindVertexArray(lyr.opaque.vao);
              if (showConc && lyr.concreteVerts > 0) {
                gl.drawArrays(gl.TRIANGLES, 0, lyr.concreteVerts);
              }
              if (showSteel && lyr.steelVerts > 0) {
                gl.drawArrays(gl.TRIANGLES, lyr.concreteVerts, lyr.steelVerts);
              }
            } else {
              const cnt = isBld ? lyr.opaque.count : siteVertCount(lyr);
              if (cnt > 0) {
                gl.uniform1i(locShInst, 0);
                gl.uniform1i(locShAlphaTest, 0);
                gl.bindVertexArray(lyr.opaque.vao);
                gl.drawArrays(gl.TRIANGLES, 0, cnt);
              }
            }
          }
          if (hasInst && !(skelOnly && isBld)) {
            gl.uniform1i(locShInst, 1);
            for (const b of lyr.instBatches) {
              if (!b.triVao) continue;
              if (isTrees && !b.isTreeCard) continue;
              gl.uniform1i(locShAlphaTest, b.hasUv ? 1 : 0);
              gl.bindVertexArray(b.triVao);
              gl.drawArraysInstanced(gl.TRIANGLES, 0, b.triCount, b.instCount);
            }
            gl.uniform1i(locShAlphaTest, 0);
          }
        }
      }
      gl.uniform1i(locShInst, 0);
      gl.uniform1i(locShAlphaTest, 0);

      gl.disable(gl.POLYGON_OFFSET_FILL);
      gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    }

    gl.viewport(0, 0, w, h);
    gl.clearStencil(0);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT | gl.STENCIL_BUFFER_BIT);

    const aspect = w / Math.max(h, 1);
    const cp = Math.cos(cam.pitch), sp = Math.sin(cam.pitch);
    const dirX = cp * Math.cos(cam.yaw);
    const dirY = cp * Math.sin(cam.yaw);
    const dirZ = sp;

    let fx = -dirX, fy = -dirY, fz = -dirZ;
    const fl = Math.hypot(fx, fy, fz) || 1.0;
    fx /= fl; fy /= fl; fz /= fl;
    let rx = fy, ry = -fx, rz = 0.0;
    const rl = Math.hypot(rx, ry, rz);
    if (rl < 1e-4) { rx = 1.0; ry = 0.0; rz = 0.0; } else { rx /= rl; ry /= rl; }
    const ux = ry * fz - rz * fy;
    const uy = rz * fx - rx * fz;
    const uz = rx * fy - ry * fx;
    const tanHalfFov = Math.tan((cam.fov * Math.PI) / 360.0);

    // 1. Dynamic 3D Panoramic Solar Sky & Cascade / Mt. Hood Horizon
    gl.disable(gl.DEPTH_TEST);
    gl.disable(gl.BLEND);
    gl.useProgram(progSky);
    gl.uniform1f(gl.getUniformLocation(progSky, "uSunAltDeg"), sunState.altDeg);
    gl.uniform3fv(gl.getUniformLocation(progSky, "uSunDir"), sunState.dir);
    gl.uniform3fv(gl.getUniformLocation(progSky, "uSunColor"), sunState.sunColor);
    gl.uniform3f(gl.getUniformLocation(progSky, "uCamFwd"), fx, fy, fz);
    gl.uniform3f(gl.getUniformLocation(progSky, "uCamRight"), rx, ry, rz);
    gl.uniform3f(gl.getUniformLocation(progSky, "uCamUp"), ux, uy, uz);
    gl.uniform1f(gl.getUniformLocation(progSky, "uTanHalfFov"), tanHalfFov);
    gl.uniform1f(gl.getUniformLocation(progSky, "uAspect"), aspect);
    gl.uniform2f(gl.getUniformLocation(progSky, "uShift"), cam.shiftX || 0.0, cam.shiftY || 0.0);
    gl.uniform1i(gl.getUniformLocation(progSky, "uIsOrtho"), cam.ortho ? 1 : 0);
    gl.bindVertexArray(emptyVao);
    gl.drawArrays(gl.TRIANGLES, 0, 3);

    if (gpuLayers.length === 0) return;

    const viewDist = cam.ortho ? 260.0 : cam.dist;
    const viewEye = [
      cam.target[0] + viewDist * dirX,
      cam.target[1] + viewDist * dirY,
      cam.target[2] + viewDist * dirZ
    ];
    const litDist = cam.ortho ? Math.max(cam.dist, 48.0) : cam.dist;
    const litEye = [
      cam.target[0] + litDist * dirX,
      cam.target[1] + litDist * dirY,
      cam.target[2] + litDist * dirZ
    ];

    let proj;
    if (cam.ortho) {
      const halfH = cam.dist * Math.tan((cam.fov * Math.PI) / 360.0);
      proj = orthographic(halfH * aspect, halfH, 1.0, 1200.0);
    } else {
      const near = Math.max(0.22, Math.min(3.5, cam.dist * 0.04));
      const far = Math.max(750.0, cam.dist + 500.0);
      proj = perspective(cam.fov, aspect, near, far, cam.shiftX || 0.0, cam.shiftY || 0.0);
    }
    const view = lookAtZUp(viewEye, cam.target);
    const mvp = mul4(proj, view);

    // 2. Opaque Architectural Geometry (with 16-tap Rotated Poisson PCF Solar Shadows)
    gl.enable(gl.DEPTH_TEST);
    gl.depthMask(true);
    gl.disable(gl.CULL_FACE);
    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(gl.TEXTURE_2D, shadowTex);
    gl.activeTexture(gl.TEXTURE1);
    gl.bindTexture(gl.TEXTURE_2D, foliageTex);

    const teleFog = Math.min(1.0, Math.tan((cam.fov * Math.PI) / 360.0) / Math.tan((44.0 * Math.PI) / 360.0));
    gl.useProgram(progSolid);
    gl.uniformMatrix4fv(gl.getUniformLocation(progSolid, "uMVP"), false, mvp);
    gl.uniform3fv(gl.getUniformLocation(progSolid, "uEye"), litEye);
    gl.uniform1i(gl.getUniformLocation(progSolid, "uClipEnabled"), clipEnabled);
    gl.uniform4fv(gl.getUniformLocation(progSolid, "uClipPlane"), clipPlane);
    gl.uniform1f(gl.getUniformLocation(progSolid, "uFogScale"), cam.ortho ? 0.0 : teleFog);
    gl.uniform3fv(gl.getUniformLocation(progSolid, "uSunDir"), sunState.dir);
    gl.uniform3fv(gl.getUniformLocation(progSolid, "uSunColor"), sunState.sunColor);
    gl.uniform1f(gl.getUniformLocation(progSolid, "uSunUp"), sunState.sunUp);
    gl.uniform1i(gl.getUniformLocation(progSolid, "uShadowsEnabled"), sun.shadows ? 1 : 0);
    gl.uniformMatrix4fv(gl.getUniformLocation(progSolid, "uLightMVP"), false, lightMVP);
    gl.uniform1f(gl.getUniformLocation(progSolid, "uShadowTexelWorld"), texelWorld);
    gl.uniform1f(gl.getUniformLocation(progSolid, "uShadowFilterUV"), 1.65 / SHADOW_SIZE);
    gl.uniform1i(gl.getUniformLocation(progSolid, "uShadowMap"), 0);
    gl.uniform1i(gl.getUniformLocation(progSolid, "uFoliageAtlas"), 1);
    const locSolidAlphaTest = gl.getUniformLocation(progSolid, "uUseAlphaTest");
    const locStructMode = gl.getUniformLocation(progSolid, "uStructureMode");
    const locAlphaScale = gl.getUniformLocation(progSolid, "uAlphaScale");
    const locLightsOn = gl.getUniformLocation(progSolid, "uLightsOn");
    const locClip2En = gl.getUniformLocation(progSolid, "uClip2Enabled");
    const locClip2Pl = gl.getUniformLocation(progSolid, "uClip2Plane");
    const locBuildZ = gl.getUniformLocation(progSolid, "uBuildClipZ");
    const locSolidInst = gl.getUniformLocation(progSolid, "uInstanced");
    gl.uniform1i(locSolidAlphaTest, 0);
    gl.uniform1f(locAlphaScale, 1.0);
    gl.uniform1f(locLightsOn, lightsOn ? 1.0 : 0.0);
    gl.uniform1i(locSolidInst, 0);

    for (const lyr of gpuLayers) {
      if (!lyr || !lyr.loaded) continue;
      if (lyr.name === "8_PreConstruction_Hill" && !bareHill) continue;
      const isFormwork = lyr.name === "5c_Concrete_Formwork";
      if (isFormwork && buildClipZ >= 50.0) continue;
      const isTrees = lyr.name === "9_Campus_Trees";
      if (isTrees && treeMode !== "solid") continue;
      const hasInst = lyr.instBatches && lyr.instBatches.length > 0;
      if (!layerVisible[lyr.name] || (!lyr.opaque.vao && !hasInst)) continue;
      const isBld = isBuildingLayer(lyr.name);
      gl.uniform1f(locBuildZ, (isBld || lyr.name === "8_PreConstruction_Hill") ? buildClipZ : 1e6);

      if (cladActive && isBld) {
        gl.uniform1i(locClip2En, 1);
        if (lyr.opaque.vao) {
          gl.uniform1i(locSolidInst, 0);
          gl.uniform1i(locSolidAlphaTest, 0);
          gl.bindVertexArray(lyr.opaque.vao);
          gl.uniform4fv(locClip2Pl, cladPlane);
          gl.uniform1i(locStructMode, 0);
          gl.drawArrays(gl.TRIANGLES, 0, lyr.opaque.count);
          if (lyr.concreteVerts > 0) {
            gl.uniform4fv(locClip2Pl, cladPlaneInv);
            gl.uniform1i(locStructMode, 1);
            gl.drawArrays(gl.TRIANGLES, 0, lyr.concreteVerts);
          }
          if (lyr.steelVerts > 0) {
            gl.uniform4fv(locClip2Pl, cladPlaneInv);
            gl.uniform1i(locStructMode, 0);
            gl.drawArrays(gl.TRIANGLES, lyr.concreteVerts, lyr.steelVerts);
          }
        }
        if (hasInst) {
          gl.uniform1i(locSolidInst, 1);
          gl.uniform4fv(locClip2Pl, cladPlane);
          gl.uniform1i(locStructMode, 0);
          for (const b of lyr.instBatches) {
            if (!b.triVao) continue;
            gl.uniform1i(locSolidAlphaTest, b.hasUv ? 1 : 0);
            gl.bindVertexArray(b.triVao);
            gl.drawArraysInstanced(gl.TRIANGLES, 0, b.triCount, b.instCount);
          }
          gl.uniform1i(locSolidAlphaTest, 0);
        }
      } else {
        gl.uniform1i(locClip2En, 0);
        const useSkel = skelOnly && isBld && !isFormwork;
        if (lyr.opaque.vao) {
          gl.uniform1i(locSolidInst, 0);
          gl.uniform1i(locSolidAlphaTest, 0);
          gl.bindVertexArray(lyr.opaque.vao);
          if (useSkel) {
            if (showConc && lyr.concreteVerts > 0) {
              gl.uniform1i(locStructMode, 1);
              gl.drawArrays(gl.TRIANGLES, 0, lyr.concreteVerts);
            }
            if (showSteel && lyr.steelVerts > 0) {
              gl.uniform1i(locStructMode, 0);
              gl.drawArrays(gl.TRIANGLES, lyr.concreteVerts, lyr.steelVerts);
            }
          } else {
            const cnt = isBld ? lyr.opaque.count : siteVertCount(lyr);
            if (cnt > 0) {
              gl.uniform1i(locStructMode, 0);
              gl.drawArrays(gl.TRIANGLES, 0, cnt);
            }
          }
        }
        if (hasInst && !useSkel) {
          gl.uniform1i(locSolidInst, 1);
          gl.uniform1i(locStructMode, 0);
          for (const b of lyr.instBatches) {
            if (!b.triVao) continue;
            if (isTrees && !b.isTreeCard) continue;
            gl.uniform1i(locSolidAlphaTest, b.hasUv ? 1 : 0);
            gl.bindVertexArray(b.triVao);
            gl.drawArraysInstanced(gl.TRIANGLES, 0, b.triCount, b.instCount);
          }
          gl.uniform1i(locSolidAlphaTest, 0);
        }
      }
    }
    gl.uniform1i(locSolidInst, 0);
    gl.uniform1i(locSolidAlphaTest, 0);

    // 2B. WebGL2 Stencil Section Poché Caps (Earth Subgrade Hatch + Birch Millwork + Structural Poché)
    if (clipEnabled && sec.poche) {
      const eyeSide =
        clipPlane[0] * viewEye[0] +
        clipPlane[1] * viewEye[1] +
        clipPlane[2] * viewEye[2] -
        clipPlane[3];
      if (eyeSide > 0.02) {
        const terrainLayers = gpuLayers.filter(l => l && l.loaded && l.name === "1_Abbey_Hillside_Site");
        const buildingLayers = gpuLayers.filter(l => l && l.loaded && isBuildingLayer(l.name));
        if (sec.pocheTone === "material") {
          drawStencilPochePass(mvp, clipPlane, terrainLayers, [0.34, 0.29, 0.24], true, -0.004, -0.00050, "all");
          drawStencilPochePass(mvp, clipPlane, buildingLayers, [0.76, 0.58, 0.36], false, -0.001, -0.00065, "furn");
          drawStencilPochePass(mvp, clipPlane, buildingLayers, [0.85, 0.81, 0.74], false, 0.0, -0.00075, "arch_only");
          drawStencilPochePass(mvp, clipPlane, buildingLayers, [0.64, 0.63, 0.60], false, 0.0, -0.00080, "concrete_only");
          drawStencilPochePass(mvp, clipPlane, buildingLayers, [0.24, 0.34, 0.46], false, -0.0006, -0.00084, "steel_only");
        } else {
          const bCol = POCHE_PALETTE[sec.pocheTone] || POCHE_PALETTE.terracotta;
          drawStencilPochePass(mvp, clipPlane, terrainLayers, [0.30, 0.27, 0.23], true, -0.004, -0.00050, "all");
          if (skelOnly) {
            if (showConc) {
              drawStencilPochePass(mvp, clipPlane, buildingLayers, [0.16, 0.44, 0.78], false, 0.0, -0.00080, "concrete_only");
            }
            if (showSteel) {
              drawStencilPochePass(mvp, clipPlane, buildingLayers, [0.92, 0.36, 0.08], false, -0.0006, -0.00084, "steel_only");
            }
          } else {
            drawStencilPochePass(mvp, clipPlane, buildingLayers, [0.74, 0.57, 0.37], false, -0.001, -0.00065, "furn");
            drawStencilPochePass(mvp, clipPlane, buildingLayers, bCol, false, 0.0, -0.00080, "struct");
          }
        }
      }
    }

    // 3. Crisp Architectural Feature Edges
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
    gl.useProgram(progEdge);
    gl.uniformMatrix4fv(gl.getUniformLocation(progEdge, "uMVP"), false, mvp);
    gl.uniform3fv(gl.getUniformLocation(progEdge, "uEye"), litEye);
    gl.uniform1i(gl.getUniformLocation(progEdge, "uClipEnabled"), clipEnabled);
    gl.uniform4fv(gl.getUniformLocation(progEdge, "uClipPlane"), clipPlane);
    gl.uniform1f(gl.getUniformLocation(progEdge, "uOrthoEdgeAlpha"), cam.ortho ? 0.26 : -1.0);
    const locEdClip2En = gl.getUniformLocation(progEdge, "uClip2Enabled");
    const locEdClip2Pl = gl.getUniformLocation(progEdge, "uClip2Plane");
    const locEdBuildZ = gl.getUniformLocation(progEdge, "uBuildClipZ");
    const locEdInst = gl.getUniformLocation(progEdge, "uInstanced");

    for (const lyr of gpuLayers) {
      if (!lyr || !lyr.loaded || !layerVisible[lyr.name]) continue;
      if (lyr.name === "8_PreConstruction_Hill" && !bareHill) continue;
      const isFormwork = lyr.name === "5c_Concrete_Formwork";
      if (isFormwork) continue;
      const isTrees = lyr.name === "9_Campus_Trees";
      if (isTrees && treeMode !== "ghost") continue;
      const isBld = isBuildingLayer(lyr.name);
      const hasInst = lyr.instBatches && lyr.instBatches.length > 0;
      gl.uniform1f(locEdBuildZ, (isBld || lyr.name === "8_PreConstruction_Hill") ? buildClipZ : 1e6);
      if (cladActive && isBld) {
        gl.uniform1i(locEdClip2En, 1);
        gl.uniform1i(locEdInst, 0);
        if (lyr.edges && lyr.edges.vao) {
          gl.uniform4fv(locEdClip2Pl, cladPlane);
          gl.bindVertexArray(lyr.edges.vao);
          gl.drawArrays(gl.LINES, 0, lyr.edges.count);
        }
        if (lyr.concreteEdges && lyr.concreteEdges.vao) {
          gl.uniform4fv(locEdClip2Pl, cladPlaneInv);
          gl.bindVertexArray(lyr.concreteEdges.vao);
          gl.drawArrays(gl.LINES, 0, lyr.concreteEdges.count);
        }
        if (hasInst) {
          gl.uniform1i(locEdInst, 1);
          gl.uniform4fv(locEdClip2Pl, cladPlane);
          for (const b of lyr.instBatches) {
            if (!b.edgeVao) continue;
            gl.bindVertexArray(b.edgeVao);
            gl.drawArraysInstanced(gl.LINES, 0, b.edgeCount, b.instCount);
          }
        }
      } else {
        gl.uniform1i(locEdClip2En, 0);
        const useConc = skelOnly && isBld && !isFormwork;
        let eBuf = lyr.edges;
        if (useConc) {
          if (structureMode === "steel") {
            eBuf = (lyr.steelVerts > 0) ? lyr.edges : null;
          } else if (structureMode === "concrete") {
            eBuf = (lyr.concreteVerts > 0) ? lyr.concreteEdges : null;
          } else {
            eBuf = (lyr.steelVerts > 0 && lyr.concreteVerts === 0) ? lyr.edges : lyr.concreteEdges;
          }
        }
        if (eBuf && eBuf.vao) {
          gl.uniform1i(locEdInst, 0);
          gl.bindVertexArray(eBuf.vao);
          gl.drawArrays(gl.LINES, 0, eBuf.count);
        }
        if (hasInst && !useConc) {
          gl.uniform1i(locEdInst, 1);
          for (const b of lyr.instBatches) {
            if (!b.edgeVao) continue;
            if (isTrees && !b.isTreeMaquette) continue;
            gl.bindVertexArray(b.edgeVao);
            gl.drawArraysInstanced(gl.LINES, 0, b.edgeCount, b.instCount);
          }
        }
      }
    }
    gl.uniform1i(locEdInst, 0);

    // 3B. Optional 3D Mount Angel (45.07° N) Heliodon Sun-Path Dome & Incidence Ray
    if (sun.heliodon && heliodonVertCount > 0) {
      gl.useProgram(progHeliodon);
      gl.uniformMatrix4fv(gl.getUniformLocation(progHeliodon, "uMVP"), false, mvp);
      gl.bindVertexArray(heliodonVao);
      gl.drawArrays(gl.LINES, 0, heliodonVertCount);
    }

    // 3C. Animated Procedural Aalto Regulating Sweep & Working Point Beacons (3D Luminous Ribbons)
    if (reg.active && regVertCount > 0) {
      gl.useProgram(progHeliodon);
      gl.uniformMatrix4fv(gl.getUniformLocation(progHeliodon, "uMVP"), false, mvp);
      gl.depthMask(false);
      gl.bindVertexArray(regVao);
      gl.drawArrays(gl.TRIANGLES, 0, regVertCount);
      gl.depthMask(true);
    }

    // 3D. Live Registered 3D Section-Match Archival Drawing Overlay on the Section Cut Plane
    if (secOverlay.id && secOverlay.id !== "off" && secOverlay.alpha > 0.01 && SEC_OVERLAY_SPECS[secOverlay.id]) {
      const ovRec = secOverlayCache.get(secOverlay.id);
      if (ovRec && ovRec.loaded) {
        const spec = SEC_OVERLAY_SPECS[secOverlay.id];
        const deg = (sec.mode === "radial" && secOverlay.radialDeg === undefined) ? sec.radialDeg : secOverlay.radialDeg;
        const rad = (deg * Math.PI) / 180.0;
        const rxU = Math.cos(rad), ryU = Math.sin(rad);
        // Normal pointing toward visible eye side so overlay clears stencil cap without Z-fighting
        const nX = -Math.sin(rad), nY = Math.cos(rad);
        const wp3aX = 1.6123734 * 0.3048, wp3aY = 3.3856686 * 0.3048;
        const eyeSideN = nX * (viewEye[0] - wp3aX) + nY * (viewEye[1] - wp3aY);
        const offSign = eyeSideN >= 0.0 ? 1.0 : -1.0;
        const ox = nX * (0.035 * offSign), oy = nY * (0.035 * offSign);
        const r0m = spec.rMinFt * 0.3048, r1m = spec.rMaxFt * 0.3048;
        const z0m = spec.zMinFt * 0.3048, z1m = spec.zMaxFt * 0.3048;
        const x0 = wp3aX + r0m * rxU + ox, y0 = wp3aY + r0m * ryU + oy;
        const x1 = wp3aX + r1m * rxU + ox, y1 = wp3aY + r1m * ryU + oy;
        const qVerts = new Float32Array([
          x0, y0, z0m, 0.0, 1.0,
          x1, y1, z0m, 1.0, 1.0,
          x1, y1, z1m, 1.0, 0.0,
          x0, y0, z0m, 0.0, 1.0,
          x1, y1, z1m, 1.0, 0.0,
          x0, y0, z1m, 0.0, 0.0
        ]);
        gl.useProgram(progSecImg);
        gl.uniformMatrix4fv(gl.getUniformLocation(progSecImg, "uMVP"), false, mvp);
        gl.uniform1f(gl.getUniformLocation(progSecImg, "uAlpha"), secOverlay.alpha);
        gl.activeTexture(gl.TEXTURE0);
        gl.bindTexture(gl.TEXTURE_2D, ovRec.tex);
        gl.uniform1i(gl.getUniformLocation(progSecImg, "uTex"), 0);
        gl.disable(gl.CULL_FACE);
        gl.enable(gl.BLEND);
        gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
        gl.depthMask(false);
        gl.bindBuffer(gl.ARRAY_BUFFER, secImgBuf);
        gl.bufferSubData(gl.ARRAY_BUFFER, 0, qVerts);
        gl.bindVertexArray(secImgVao);
        gl.drawArrays(gl.TRIANGLES, 0, 6);
        gl.depthMask(true);
        gl.bindTexture(gl.TEXTURE_2D, null);
      } else {
        ensureSecOverlayTexture(secOverlay.id);
      }
    }

    // 3E. Scriptorium Registered 3D Details & Material Vectors
    drawScriptorium3DPlacements(mvp);

    // 4. Translucent Windows, Skylight Glazing & Optional Ghost-Veil Campus Trees
    if (!skelOnly) {
      gl.depthMask(false);
      gl.useProgram(progSolid);
      gl.uniform1i(locSolidInst, 0);
      gl.uniform1i(locStructMode, 0);
      gl.uniform1f(locAlphaScale, 1.0);
      gl.uniform1i(locClip2En, cladActive ? 1 : 0);
      if (cladActive) gl.uniform4fv(locClip2Pl, cladPlane);
      for (const lyr of gpuLayers) {
        if (!lyr || !lyr.loaded || !layerVisible[lyr.name] || !lyr.trans.vao) continue;
        gl.uniform1f(locBuildZ, isBuildingLayer(lyr.name) ? buildClipZ : 1e6);
        gl.bindVertexArray(lyr.trans.vao);
        gl.drawArrays(gl.TRIANGLES, 0, lyr.trans.count);
      }

      // 4B. Ghost-Veil Architectural Maquette Trees (Approach B frosted contour-wafer hardware instances)
      if (treeMode === "ghost" && layerVisible["9_Campus_Trees"]) {
        const treeLyr = gpuLayers.find(l => l && l.loaded && l.name === "9_Campus_Trees");
        if (treeLyr) {
          gl.enable(gl.CULL_FACE);
          gl.cullFace(gl.BACK);
          gl.uniform1i(locClip2En, 0);
          gl.uniform1i(locSolidAlphaTest, 0);
          gl.uniform1f(locBuildZ, 1e6);
          if (treeLyr.instBatches && treeLyr.instBatches.length > 0) {
            gl.uniform1i(locSolidInst, 1);
            gl.uniform1f(locAlphaScale, 0.56);
            for (const b of treeLyr.instBatches) {
              if (!b.triVao || !b.isTreeMaquette) continue;
              gl.bindVertexArray(b.triVao);
              gl.drawArraysInstanced(gl.TRIANGLES, 0, b.triCount, b.instCount);
            }
            gl.uniform1i(locSolidInst, 0);
          } else if (treeLyr.opaque.vao && treeLyr.opaque.count > 0) {
            gl.uniform1i(locSolidInst, 0);
            gl.uniform1f(locAlphaScale, 0.34);
            gl.bindVertexArray(treeLyr.opaque.vao);
            gl.drawArrays(gl.TRIANGLES, 0, treeLyr.opaque.count);
          }
          gl.uniform1f(locAlphaScale, 1.0);
          gl.disable(gl.CULL_FACE);
        }
      }
      gl.depthMask(true);
    }
    gl.activeTexture(gl.TEXTURE1);
    gl.bindTexture(gl.TEXTURE_2D, null);
    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(gl.TEXTURE_2D, null);
  }

  window.addEventListener("resize", requestRender);

  function initLayerUiAndCamera(layerNames) {
    const listEl = document.getElementById("layerList");
    listEl.innerHTML = "";
    gpuLayers = layerNames.map(name => {
      const isPreHill = name === "8_PreConstruction_Hill";
      const isFormwork = name === "5c_Concrete_Formwork";
      layerVisible[name] = !isPreHill;
      if (!isPreHill && !isFormwork) {
        const pretty = name.replace(/^\d+_/, "").replace(/_/g, " ");
        const lbl = document.createElement("label");
        lbl.className = "layer-item";
        lbl.innerHTML = `<input type="checkbox" data-layer="${name}" checked><span>${pretty}</span>`;
        lbl.querySelector("input").addEventListener("change", e => {
          if (name === "9_Campus_Trees") {
            setTreeMode(e.target.checked ? (treeMode === "off" ? "solid" : treeMode) : "off");
          } else {
            layerVisible[name] = e.target.checked;
            syncUiCheckboxes();
            requestRender();
          }
        });
        listEl.appendChild(lbl);
      }
      return {
        name,
        loaded: false,
        concreteVerts: 0,
        steelVerts: 0,
        structVerts: 0,
        pocheVerts: 0,
        opaque: { vao: null, count: 0 },
        trans: { vao: null, count: 0 },
        edges: { vao: null, count: 0 },
        concreteEdges: { vao: null, count: 0 },
        instBatches: [],
      };
    });

    const initialCam = params.get("cam") || "hillside_hero";
    if (params.get("poche") && POCHE_PALETTE[params.get("poche")]) {
      sec.pocheTone = params.get("poche");
    }
    if (scriptoriumState.mode !== "hcols" && scriptoriumState.mode !== "plans" && scriptoriumState.mode !== "active") {
      applyPreset(initialCam);
    }

    // Optional URL query overrides (?trees=solid|ghost|off&structure=1&barehill=1&buildz=...&reg=1&shadows=0|1&doy=172&hour=12.2&caster=cutaway&heliodon=1&yaw=...&pitch=...&dist=...&tx=...&ty=...&tz=...&ortho=0|1)
    let dirtySun = false;
    if (params.has("barehill")) {
      setBareHill(params.get("barehill") === "1");
      dirtySun = true;
    }
    if (params.has("trees")) {
      setTreeMode(params.get("trees").toLowerCase());
      dirtySun = true;
    }
    if (params.has("buildz")) {
      setBuildClipZ(parseFloat(params.get("buildz")));
      dirtySun = true;
    }
    if (params.has("reg")) {
      reg.active = params.get("reg") === "1";
      reg.wp = params.has("regwp") ? parseFloat(params.get("regwp")) : 1.0;
      reg.sweepDeg = params.has("regsweep") ? parseFloat(params.get("regsweep")) : 180.0;
      reg.arc = params.has("regarc") ? parseFloat(params.get("regarc")) : 1.0;
      reg.drape = params.has("regdrape") ? parseFloat(params.get("regdrape")) : 1.0;
      rebuildRegSweepGeometry();
      dirtySun = true;
    }
    if (params.has("cladmode")) {
      clad.mode = params.get("cladmode");
      clad.d = params.has("cladd") ? parseFloat(params.get("cladd")) : 0.0;
      clad.flip = params.has("cladflip") ? parseInt(params.get("cladflip"), 10) : 1;
      dirtySun = true;
    }
    if (params.has("structure")) {
      const sv = params.get("structure").toLowerCase();
      const sMode = sv === "1" ? "skeleton" : (sv === "0" ? "off" : sv);
      setStructureMode(sMode, params.get("site") === "1");
      dirtySun = true;
    }
    if (params.has("shadows")) { sun.shadows = params.get("shadows") !== "0"; dirtySun = true; }
    if (params.has("lights"))  { lightsOn = params.get("lights") !== "0"; dirtySun = true; }
    if (params.has("doy"))     { sun.doy = parseInt(params.get("doy"), 10); dirtySun = true; }
    if (params.has("hour"))    { sun.hour = parseFloat(params.get("hour")); dirtySun = true; }
    if (params.has("caster"))  { sun.caster = params.get("caster"); dirtySun = true; }
    if (params.has("heliodon")){ sun.heliodon = params.get("heliodon") === "1"; dirtySun = true; }
    if (params.has("yaw"))     { cam.yaw = parseFloat(params.get("yaw")); dirtySun = true; }
    if (params.has("pitch"))   { cam.pitch = parseFloat(params.get("pitch")); dirtySun = true; }
    if (params.has("dist"))    { cam.dist = parseFloat(params.get("dist")); dirtySun = true; }
    if (params.has("fov"))     { cam.fov = parseFloat(params.get("fov")); dirtySun = true; }
    if (params.has("shiftx"))  { cam.shiftX = parseFloat(params.get("shiftx")); dirtySun = true; }
    if (params.has("shifty"))  { cam.shiftY = parseFloat(params.get("shifty")); dirtySun = true; }
    if (params.has("ortho"))   { cam.ortho = params.get("ortho") === "1"; dirtySun = true; }
    if (params.has("tx"))      { cam.target[0] = parseFloat(params.get("tx")); dirtySun = true; }
    if (params.has("ty"))      { cam.target[1] = parseFloat(params.get("ty")); dirtySun = true; }
    if (params.has("tz"))      { cam.target[2] = parseFloat(params.get("tz")); dirtySun = true; }
    if (params.has("show")) {
      const shows = params.get("show").split(",");
      shows.forEach(s => { if (s) layerVisible[s] = true; });
      syncUiCheckboxes();
      dirtySun = true;
    }
    if (params.has("hide")) {
      const hides = params.get("hide").split(",");
      hides.forEach(h => { if (h) layerVisible[h] = false; });
      syncUiCheckboxes();
      dirtySun = true;
    }
    if (!params.has("cam") && (params.has("tx") || params.has("yaw"))) {
      document.getElementById("camTitle").textContent = params.get("title") || "Registered Photo-Match Viewpoint";
      document.getElementById("camDesc").textContent = params.get("desc") || "Perspective camera calibrated to archival photography — drag to orbit, section, or scrub solar time.";
      document.querySelectorAll(".cam-btn").forEach(b => b.classList.remove("active"));
    }
    if (params.get("hud") === "0") {
      document.getElementById("hudCaption").style.display = "none";
    }
    if (params.get("nomodel") === "1") {
      setHideLegacyModel(true);
      dirtySun = true;
    }
    if (dirtySun) {
      syncUiCheckboxes();
      syncSunUi();
    }
  }

  function computeStructuralBuildParams(layerName, posArr, concreteVerts, steelVerts, edgeArr, concEdgeArr, colArr = null) {
    const totVerts = posArr ? (posArr.length / 3) : 0;
    const triBuild = new Float32Array(totVerts * 4);
    for (let i = 0; i < totVerts; i++) {
      triBuild[i * 4 + 3] = 1.0; // default mode=0 (vertical p.z <= clipZ), w=1
    }
    const edgeBuild = (edgeArr && edgeArr.length > 0) ? new Float32Array((edgeArr.length / 3) * 4) : null;
    const concEdgeBuild = (concEdgeArr && concEdgeArr.length > 0) ? new Float32Array((concEdgeArr.length / 3) * 4) : null;
    for (const eb of [edgeBuild, concEdgeBuild]) {
      if (!eb) continue;
      for (let i = 0; i < eb.length; i += 4) eb[i + 3] = 1.0;
    }

    const isAllVerts = layerName === "5c_Concrete_Formwork" || layerName === "8_PreConstruction_Hill";
    const structVerts = isAllVerts ? totVerts : Math.min(totVerts, concreteVerts + steelVerts);
    const nTris = Math.floor(structVerts / 3);
    if (nTris <= 0 || (!isBuildingLayer(layerName) && layerName !== "8_PreConstruction_Hill")) {
      return { triBuild, edgeBuild, concEdgeBuild };
    }

    // Union-Find connected solids by quantized 1 mm vertex position
    const parent = new Int32Array(nTris);
    for (let i = 0; i < nTris; i++) parent[i] = i;
    function find(x) {
      while (parent[x] !== x) {
        parent[x] = parent[parent[x]];
        x = parent[x];
      }
      return x;
    }
    function union(a, b) {
      const ra = find(a);
      const rb = find(b);
      if (ra !== rb) parent[ra] = rb;
    }

    const vKeys = new Array(structVerts);
    const firstTri = new Map();
    for (let ti = 0; ti < nTris; ti++) {
      for (let k = 0; k < 3; k++) {
        const vi = ti * 3 + k;
        const p3 = vi * 3;
        const key = `${Math.round(posArr[p3] * 1000)},${Math.round(posArr[p3 + 1] * 1000)},${Math.round(posArr[p3 + 2] * 1000)}`;
        vKeys[vi] = key;
        const prev = firstTri.get(key);
        if (prev !== undefined) union(ti, prev);
        else firstTri.set(key, ti);
      }
    }

    const comps = new Map();
    for (let ti = 0; ti < nTris; ti++) {
      const root = find(ti);
      let arr = comps.get(root);
      if (!arr) {
        arr = [];
        comps.set(root, arr);
      }
      arr.push(ti);
    }

    const vParamMap = new Map();

    for (const tis of comps.values()) {
      const nv = tis.length * 3;
      let minX = Infinity, minY = Infinity, minZ = Infinity;
      let maxX = -Infinity, maxY = -Infinity, maxZ = -Infinity;
      let sumX = 0, sumY = 0, sumZ = 0;

      for (const ti of tis) {
        for (let k = 0; k < 3; k++) {
          const p3 = (ti * 3 + k) * 3;
          const x = posArr[p3], y = posArr[p3 + 1], z = posArr[p3 + 2];
          if (x < minX) minX = x; if (x > maxX) maxX = x;
          if (y < minY) minY = y; if (y > maxY) maxY = y;
          if (z < minZ) minZ = z; if (z > maxZ) maxZ = z;
          sumX += x; sumY += y; sumZ += z;
        }
      }
      const cx = sumX / nv, cy = sumY / nv, cz = sumZ / nv;
      const dz = maxZ - minZ;

      // 2D & 3D covariance around centroid
      let axx = 0, axy = 0, ayy = 0, axz = 0, ayz = 0, azz = 0;
      for (const ti of tis) {
        for (let k = 0; k < 3; k++) {
          const p3 = (ti * 3 + k) * 3;
          const dx = posArr[p3] - cx, dy = posArr[p3 + 1] - cy, dzp = posArr[p3 + 2] - cz;
          axx += dx * dx; axy += dx * dy; ayy += dy * dy;
          axz += dx * dzp; ayz += dy * dzp; azz += dzp * dzp;
        }
      }

      // Major 2D eigenvector (ux, uy)
      const trace2 = axx + ayy;
      const disc2 = Math.hypot(axx - ayy, 2.0 * axy);
      const lam2 = 0.5 * (trace2 + disc2);
      const v1x = lam2 - ayy, v1y = axy;
      const v2x = axy, v2y = lam2 - axx;
      let ux = 1.0, uy = 0.0;
      if (Math.hypot(v1x, v1y) >= Math.hypot(v2x, v2y) && Math.hypot(v1x, v1y) > 1e-9) {
        const l = Math.hypot(v1x, v1y);
        ux = v1x / l; uy = v1y / l;
      } else if (Math.hypot(v2x, v2y) > 1e-9) {
        const l = Math.hypot(v2x, v2y);
        ux = v2x / l; uy = v2y / l;
      }

      // 3D major eigenvector (vx, vy, vz) via 8 power iterations
      let vx = ux, vy = uy, vz = azz > (axx + ayy) ? 1.0 : 0.05;
      const vn0 = Math.hypot(vx, vy, vz) || 1.0;
      vx /= vn0; vy /= vn0; vz /= vn0;
      for (let it = 0; it < 8; it++) {
        const nx = axx * vx + axy * vy + axz * vz;
        const ny = axy * vx + ayy * vy + ayz * vz;
        const nz = axz * vx + ayz * vy + azz * vz;
        const nl = Math.hypot(nx, ny, nz);
        if (nl > 1e-9) { vx = nx / nl; vy = ny / nl; vz = nz / nl; }
      }

      // Orient 2D & 3D axes consistently: radial beams outward from WP#3 (0,0), others W->E or S->N
      const r = Math.hypot(cx, cy);
      const rx = r > 1e-4 ? cx / r : 1.0;
      const ry = r > 1e-4 ? cy / r : 0.0;
      const rdot = ux * rx + uy * ry;
      const isRadialDir = Math.abs(rdot) >= 0.766;
      if (isRadialDir) {
        if (rdot < 0) { ux = -ux; uy = -uy; }
        if (vx * rx + vy * ry < 0) { vx = -vx; vy = -vy; vz = -vz; }
      } else {
        if (Math.abs(ux) >= 0.18 ? ux < 0 : uy < 0) { ux = -ux; uy = -uy; }
        if (Math.abs(vx) >= 0.18 ? vx < 0 : (Math.abs(vy) >= 0.18 ? vy < 0 : vz < 0)) {
          vx = -vx; vy = -vy; vz = -vz;
        }
      }

      // Measure extents L, W (2D) & projections along 2D (ux,uy) and 3D (vx,vy,vz)
      let pMin = Infinity, pMax = -Infinity, wMin = Infinity, wMax = -Infinity;
      let p3Min = Infinity, p3Max = -Infinity;
      for (const ti of tis) {
        for (let k = 0; k < 3; k++) {
          const p3 = (ti * 3 + k) * 3;
          const x = posArr[p3], y = posArr[p3 + 1], z = posArr[p3 + 2];
          const dx = x - cx, dy = y - cy;
          const pr = dx * ux + dy * uy;
          const pw = -dx * uy + dy * ux;
          const pr3 = x * vx + y * vy + z * vz;
          if (pr < pMin) pMin = pr; if (pr > pMax) pMax = pr;
          if (pw < wMin) wMin = pw; if (pw > wMax) wMax = pw;
          if (pr3 < p3Min) p3Min = pr3; if (pr3 > p3Max) p3Max = pr3;
        }
      }
      const L = pMax - pMin;
      const W = wMax - wMin;
      const span2 = Math.max(1e-4, pMax - pMin);
      const span3 = Math.max(1e-4, p3Max - p3Min);

      // Classify construction mode, timeline datum window [zStart, zEnd], and axis projection rule
      let mode = 0.0;
      let zStart = 0.0;
      let zEnd = 0.0;
      let fixedW = 1.0;
      let projKind = "std"; // "std" | "vert" | "line2" | "line3" | "slab"

      if (layerName === "8_PreConstruction_Hill") {
        mode = 5.0; zStart = -14.20; zEnd = -12.40;
      } else if (layerName === "5c_Concrete_Formwork") {
        mode = 4.0;
        projKind = "std";
        fixedW = 0.0;
        const r0 = colArr ? colArr[(tis[0] * 3) * 4] : 0.7;
        const isL2 = cz < -3.6;
        const uFan = Math.max(0.0, Math.min(1.0, (2.98 - Math.atan2(cy, cx)) / 2.82));
        const uRad = Math.max(0.0, Math.min(1.0, (Math.hypot(cx, cy) - 9.0) / 18.0));
        // Deterministic carpentry ordering (West->East, inner->outer) so each rigid piece drops in & strips off rapidly one by one
        const uOrder = Math.max(0.0, Math.min(1.0, 0.84 * uFan + 0.16 * uRad));
        const uRev = 1.0 - uOrder;
        if (r0 < 0.45) {
          // Stage 5: Steel reinforcement (beam/girder cages first, then continuous 2-way slab mat; buried silently by concrete)
          const isBeamCage = isL2 ? (minZ < -4.65) : (minZ < -0.35);
          if (isL2) {
            zStart = isBeamCage ? (-4.60 + uOrder * 0.07) : (-4.54 + uOrder * 0.07);
            zEnd = -3.33;
          } else {
            zStart = isBeamCage ? (-1.08 + uOrder * 0.06) : (-1.02 + uOrder * 0.06);
            zEnd = 0.27;
          }
        } else if (r0 < 0.61) {
          // Stage 1: Whole 4x4 timber shore columns (drop in whole FIRST; dismantle LAST)
          if (isL2) { zStart = -4.98 + uOrder * 0.10; zEnd = -2.92 + uRev * 0.09; }
          else { zStart = -1.44 + uOrder * 0.09; zEnd = 0.72 + uRev * 0.09; }
        } else if (r0 < 0.70) {
          // Stage 2: Horizontal ledgers, diagonal X-braces & upper ties framing neighbors together
          if (isL2) { zStart = -4.91 + uOrder * 0.11; zEnd = -3.02 + uRev * 0.10; }
          else { zStart = -1.37 + uOrder * 0.10; zEnd = 0.60 + uRev * 0.12; }
        } else if (r0 < 0.79) {
          // Stage 3: Open wooden beam boxes & edge screed boards (box beams piece-by-piece; strip FIRST)
          if (isL2) { zStart = -4.81 + uOrder * 0.11; zEnd = -3.26 + uRev * 0.12; }
          else { zStart = -1.27 + uOrder * 0.10; zEnd = 0.34 + uRev * 0.13; }
        } else {
          // Stage 4: Individual 4'x8' plywood bay deck sheets (lay rapidly one sheet at a time; strip one sheet at a time)
          if (isL2) { zStart = -4.70 + uOrder * 0.10; zEnd = -3.14 + uRev * 0.12; }
          else { zStart = -1.17 + uOrder * 0.09; zEnd = 0.47 + uRev * 0.13; }
        }
      } else if (layerName === "2_Level_1_Base") {
        if (dz > 2.0 && L < 2.0) {
          mode = 1.0; zStart = -12.30; zEnd = -10.20; projKind = "vert";
        } else if (dz <= 0.85 && L >= 2.0 && L > W * 2.5) {
          mode = 1.0; zStart = -10.20; zEnd = -9.50; projKind = "line2";
        } else if (dz > 2.0 && L >= 5.0) {
          mode = 1.0; zStart = -9.50; zEnd = -8.60; projKind = "vert";
        } else if (dz <= 0.65 && W >= 1.8 && L >= 3.5) {
          mode = 2.0; zStart = -8.60; zEnd = -7.50; fixedW = 5.0; projKind = "slab";
        }
      } else if (layerName === "5_Structural_Frame") {
        if (maxZ < -4.2) {
          mode = 1.0; zStart = -7.44; zEnd = -6.10; projKind = "vert";
        } else if (minZ >= -4.8 && maxZ <= 0.15 && cy > 0.5) {
          mode = 1.0; zStart = -2.80; zEnd = -1.90; projKind = "vert";
        } else if (minZ < -4.55 && maxZ > 0.0) {
          mode = -1.0; zStart = -7.44;
        }
      } else if (layerName === "6_Envelope_And_South_Wing") {
        if (maxZ < -5.0 && cy > 14.0 && cx > -18.0 && cx < 12.0) {
          mode = 1.0; zStart = -5.60; zEnd = -5.00; projKind = "vert";
        } else if (dz <= 0.6 && L > 4.0 && minZ < -4.6 && maxZ < -4.4) {
          mode = 1.0; zStart = -4.45; zEnd = -3.35; projKind = "line2";
        } else if (maxZ < -4.0 && !(dz < 0.15 && W >= 1.8 && L >= 3.5)) {
          mode = 1.0; zStart = -9.40; zEnd = -8.50; projKind = "vert";
        } else if (dz < 0.15 && W >= 1.8 && L >= 3.5) {
          mode = 2.0; zStart = -4.45; zEnd = -3.35; fixedW = 5.0; projKind = "slab";
        } else if (minZ >= -4.6 && maxZ <= 0.25 && cy < 26.0) {
          mode = 1.0; zStart = -2.80; zEnd = -1.75; projKind = "vert";
        }
      } else if (layerName === "3_Level_2_Middle") {
        if (maxZ < -4.0 && (dz <= 0.85 && (W >= 1.8 || L >= 2.0))) {
          mode = 2.0; zStart = -4.45; zEnd = -3.35; fixedW = 5.0; projKind = "slab";
        } else if (minZ > -2.2 && maxZ < -1.4 && dz <= 0.65 && W >= 1.8) {
          mode = 2.0; zStart = -1.95; zEnd = -1.45; fixedW = -4.0; projKind = "slab";
        } else if (minZ > -1.0 && (dz <= 0.85 && (W >= 1.8 || L >= 2.0))) {
          mode = 2.0; zStart = -0.95; zEnd = 0.25; fixedW = 5.0; projKind = "slab";
        }
      } else if (layerName === "4_Level_3_Reading_Room") {
        if (cy > 1.0 && dz <= 0.65 && W >= 1.8 && L >= 3.5) {
          mode = 2.0; zStart = -0.95; zEnd = 0.25; fixedW = 5.0; projKind = "slab";
        } else if (cy <= 1.0 && dz <= 0.65 && W >= 1.8 && L >= 3.5) {
          mode = 3.0; zStart = -0.35; zEnd = 0.25; fixedW = 4.0; projKind = "slab";
        }
      } else if (layerName === "5b_Structural_Steel_Frame") {
        mode = 1.0;
        fixedW = 0.0;
        projKind = "const";
        const r3a = Math.hypot(cx - 0.49145, cy - 1.03195);
        const uFan = Math.max(0.0, Math.min(1.0, (2.98 - Math.atan2(cy, cx)) / 2.82));
        if (cy < -15.0 && maxZ < 3.6) {
          const uCan = Math.max(0.0, Math.min(1.0, (cx + 6.0) / 8.0));
          zStart = dz > 1.0 ? (5.95 + uCan * 0.18) : (6.16 + uCan * 0.18);
        } else if (cy > 5.0 && r > 16.0 && minZ >= 3.40 && maxZ <= 4.10 && dz > 0.25 && L < 4.0) {
          zStart = 3.58 + uFan * 0.40;
        } else if (cy > 2.0 && minZ >= 3.90 && maxZ <= 4.70 && dz > 0.45) {
          zStart = 4.03 + uFan * 0.48;
        } else if (cy > 2.0 && r3a >= 6.8 && r3a <= 9.0 && minZ >= 4.15 && maxZ <= 4.65 && dz >= 0.24) {
          const angR = Math.atan2(cy - 1.03195, cx - 0.49145);
          const uAngR = Math.max(0.0, Math.min(1.0, (2.78 - angR) / 2.02));
          zStart = 4.56 + uAngR * 0.42;
        } else if (cy < 3.0 && dz < 0.16 && L < 2.0) {
          const uX = Math.max(0.0, Math.min(1.0, (cx + 28.0) / 36.0));
          zStart = 5.55 + uX * 0.45;
        } else if (cy > 3.0 && r > 12.0 && maxZ <= 5.20 && dz <= 0.52) {
          zStart = 4.56 + uFan * 0.46;
        } else if (cy < -5.0 && minZ >= 4.60) {
          const uAud = Math.max(0.0, Math.min(1.0, (cx - 6.0) / 13.0));
          zStart = 5.30 + uAud * 0.65;
        } else if (cy <= 3.0 && maxZ < 4.60) {
          const uS = Math.max(0.0, Math.min(1.0, (cx + 39.0) / 56.0));
          zStart = 5.30 + uS * 0.65;
        } else {
          const angC = Math.atan2(cy - 1.03195, cx - 0.49145);
          const uAng = Math.max(0.0, Math.min(1.0, (2.78 - angC) / 2.02));
          zStart = 5.08 + uAng * 0.68;
        }
        zEnd = zStart;
      }

      for (const ti of tis) {
        for (let k = 0; k < 3; k++) {
          const vi = ti * 3 + k;
          const p3 = vi * 3;
          const x = posArr[p3], y = posArr[p3 + 1], z = posArr[p3 + 2];
          let pw = fixedW;
          if (projKind === "vert") {
            pw = Math.max(0.0, Math.min(1.0, (z - minZ) / Math.max(1e-4, dz)));
          } else if (projKind === "form_fan") {
            pw = Math.max(0.0, Math.min(1.0, (2.98 - Math.atan2(y, x)) / 2.82));
          } else if (projKind === "line2") {
            pw = Math.max(0.0, Math.min(1.0, (((x - cx) * ux + (y - cy) * uy) - pMin) / span2));
          } else if (projKind === "line3") {
            pw = Math.max(0.0, Math.min(1.0, ((x * vx + y * vy + z * vz) - p3Min) / span3));
          }
          const b4 = vi * 4;
          triBuild[b4] = zStart;
          triBuild[b4 + 1] = zEnd;
          triBuild[b4 + 2] = mode;
          triBuild[b4 + 3] = pw;
          if (!vParamMap.has(vKeys[vi])) {
            vParamMap.set(vKeys[vi], [zStart, zEnd, mode, pw]);
          }
        }
      }
    }

    function fillEdgeArr(ePos, eOut) {
      if (!ePos || !eOut) return;
      const n = ePos.length / 3;
      for (let i = 0; i < n; i++) {
        const p3 = i * 3;
        const key = `${Math.round(ePos[p3] * 1000)},${Math.round(ePos[p3 + 1] * 1000)},${Math.round(ePos[p3 + 2] * 1000)}`;
        const bp = vParamMap.get(key);
        if (bp) {
          const b4 = i * 4;
          eOut[b4] = bp[0];
          eOut[b4 + 1] = bp[1];
          eOut[b4 + 2] = bp[2];
          eOut[b4 + 3] = bp[3];
        }
      }
    }
    fillEdgeArr(edgeArr, edgeBuild);
    fillEdgeArr(concEdgeArr, concEdgeBuild);
    return { triBuild, edgeBuild, concEdgeBuild };
  }

  function hydrateLayerSlot(idx, l, compCache, palette) {
    const concreteVerts = l.concrete_verts !== undefined ? l.concrete_verts : 0;
    const steelVerts = l.steel_verts !== undefined ? l.steel_verts : 0;
    const bp = computeStructuralBuildParams(l.name, l.opaque_pos, concreteVerts, steelVerts, l.edge_pos, l.concrete_edge_pos, l.opaque_col);
    const opaque = makeTriVao(l.opaque_pos, l.opaque_nrm, l.opaque_col, bp.triBuild);
    gpuLayers[idx] = {
      name: l.name,
      loaded: true,
      concreteVerts,
      steelVerts,
      structVerts: concreteVerts + steelVerts,
      pocheVerts: l.poche_verts !== undefined ? l.poche_verts : opaque.count,
      opaque,
      trans: makeTriVao(l.trans_pos, l.trans_nrm, l.trans_col),
      edges: makeEdgeVao(l.edge_pos, bp.edgeBuild),
      concreteEdges: makeEdgeVao(l.concrete_edge_pos, bp.concEdgeBuild),
      instBatches: buildInstancedBatches(l.instances, compCache, palette),
    };
    loadedLayerCount += 1;
    requestRender();
  }

  const noStoreOpts = (params.get("embed") === "1" || params.has("_ts")) ? { cache: "no-store" } : undefined;

  // Load 1:1 Componentized IngeTrazo Scene Manifest + Reusable Furniture Components + Per-Layer JSONs
  fetch("overlays/library_3d_scene.json", noStoreOpts)
    .then(r => {
      if (!r.ok) throw new Error(`HTTP ${r.status} loading scene manifest`);
      return r.json();
    })
    .then(async data => {
      if (data.format === "mount-angel-scene-v2" && Array.isArray(data.layers)) {
        const palette = data.palette || [];
        expectedLayerCount = data.layers.length;
        loadedLayerCount = 0;
        initLayerUiAndCamera(data.layers.map(l => l.name));

        // Load all reusable furniture/lamp/box component prototypes in parallel (~308 KB total)
        const compCache = {};
        const compEntries = data.components || [];
        const compsReady = Promise.all(
          compEntries.map(c =>
            fetch(`overlays/${c.file}`, noStoreOpts)
              .then(r => {
                if (!r.ok) throw new Error(`HTTP ${r.status} loading component ${c.id}`);
                return r.json();
              })
              .then(compJson => {
                compCache[c.id] = makeComponentProtoBuffers(compJson);
              })
          )
        );

        const loadLayerEntry = (entry, idx) =>
          fetch(`overlays/${entry.file}`, noStoreOpts)
            .then(r => {
              if (!r.ok) throw new Error(`HTTP ${r.status} loading layer ${entry.name}`);
              return r.json();
            })
            .then(async layerJson => {
              if (layerJson.instances && Object.keys(layerJson.instances).length > 0) {
                await compsReady;
              }
              hydrateLayerSlot(idx, layerJson, compCache, palette);
            });

        // Wave 1: Priority 1 exterior, site, structure, roof & monumental trees
        const p1 = [];
        const p2 = [];
        data.layers.forEach((entry, idx) => {
          if ((entry.priority || 1) === 1) p1.push([entry, idx]);
          else p2.push([entry, idx]);
        });

        await Promise.all(p1.map(([entry, idx]) => loadLayerEntry(entry, idx)));
        await compsReady;
        // Wave 2: Priority 2 instanced interior levels (Levels 1-3)
        await Promise.all(p2.map(([entry, idx]) => loadLayerEntry(entry, idx)));
      } else {
        // Legacy monolithic JSON fallback
        expectedLayerCount = data.layers.length;
        loadedLayerCount = 0;
        initLayerUiAndCamera(data.layers.map(l => l.name));
        data.layers.forEach((l, idx) => hydrateLayerSlot(idx, l, {}, []));
      }
    })
    .catch(err => {
      document.getElementById("camTitle").textContent = "Scene Load Error";
      document.getElementById("camDesc").textContent = String(err);
    });

  fetch("overlays/structural_details/details_manifest.json", noStoreOpts)
    .then(r => (r.ok ? r.json() : null))
    .then(manifest => {
      if (!manifest || !Array.isArray(manifest.details)) return;
      structuralDetails = manifest.details;
      const box = document.getElementById("structDetailButtons");
      if (!box) return;
      box.innerHTML = "";
      structuralDetails.forEach(det => {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "cam-btn steel-preset";
        btn.dataset.detailId = det.id;
        btn.textContent = `${det.id.replace(/_/g, "/")} — ${det.title.replace(/^Detail[s]?\s+[^:]+:\s*/i, "")}`;
        btn.addEventListener("click", () => focusStructuralDetail(det.id));
        box.appendChild(btn);
      });
    })
    .catch(() => {});

  function syncScriptoriumUi() {
    document.querySelectorAll("#scriptoriumModePills .pill-btn").forEach(b => {
      b.classList.toggle("active", b.dataset.scrmode === scriptoriumState.mode);
    });
    document.querySelectorAll("#scriptoriumDispPills .pill-btn").forEach(b => {
      b.classList.toggle("active", b.dataset.scrdisp === scriptoriumState.display);
    });
    document.querySelectorAll("#scriptoriumDetailButtons .cam-btn").forEach(b => {
      b.classList.toggle("active", b.dataset.scrKey === scriptoriumState.activeKey);
    });
    const viewerLink = document.getElementById("openScriptoriumViewerLink");
    if (viewerLink) {
      const activeP = scriptoriumPlacements.find(p => p.key === scriptoriumState.activeKey);
      viewerLink.href = activeP
        ? `scriptorium-viewer.html?sheet=${encodeURIComponent(activeP.sheet_id)}&detail=${encodeURIComponent(activeP.detail_id)}`
        : "scriptorium-viewer.html";
    }
  }

  let savedModelLayers = null;
  function setHideLegacyModel(hide) {
    const cb = document.getElementById("scriptoriumHideModel");
    if (hide) {
      if (savedModelLayers === null) {
        savedModelLayers = { ...layerVisible };
      }
      for (const name of Object.keys(layerVisible)) {
        layerVisible[name] = name === "0_Regulating_Grid";
      }
      if (cb) cb.checked = true;
    } else {
      if (savedModelLayers !== null) {
        for (const [name, val] of Object.entries(savedModelLayers)) {
          layerVisible[name] = val;
        }
        savedModelLayers = null;
      }
      if (cb) cb.checked = false;
    }
    syncUiCheckboxes();
    requestRender();
  }

  function setScriptoriumMode(mode) {
    scriptoriumState.mode = mode;
    if (mode === "active" && !scriptoriumState.activeKey && scriptoriumPlacements.length) {
      scriptoriumState.activeKey = scriptoriumPlacements[0].key;
    } else if (mode === "hcols") {
      cam.target = [-2.0, 23.0, 0.5];
      cam.dist = 42.0;
      cam.yaw = 1.45;
      cam.pitch = 0.28;
      cam.ortho = false;
      cam.shiftX = 0.0;
      cam.shiftY = 0.0;
      sec.mode = "off";
      syncSectionUi();
      document.getElementById("camTitle").textContent = "H-Columns & Corner Piers (45-s14 + 06-a6 Jambs)";
      document.getElementById("camDesc").textContent = "21 H-Column cuts across Roof, L3, L2, L1 + F/S14 Spine + 1/A6–3/A6 Brick Jambs";
    } else if (mode === "plans") {
      cam.target = [-8.0, 5.0, -2.0];
      cam.dist = 78.0;
      cam.yaw = 0.85;
      cam.pitch = 0.42;
      cam.ortho = false;
      cam.shiftX = 0.0;
      cam.shiftY = 0.0;
      sec.mode = "off";
      syncSectionUi();
      document.getElementById("camTitle").textContent = "Stacked Floor, Framing & Roof Plans (S2–S5 & A3–A7)";
      document.getElementById("camDesc").textContent = "8 full building plans aligned plumb on WP #3 from Level 1 Foundation (-28'-10\") to Roof (+16'-7\")";
    }
    rebuildScriptorium3DGeometry();
    syncScriptoriumUi();
    requestRender();
  }

  function focusScriptoriumDetail(key, preserveAllMode = false) {
    const p = scriptoriumPlacements.find(item => item.key === key);
    if (!p) return;
    scriptoriumState.activeKey = p.key;
    if (!preserveAllMode || scriptoriumState.mode === "off") {
      scriptoriumState.mode = "active";
    }
    if (p.camera && Array.isArray(p.camera.target) && Array.isArray(p.camera.eye_offset_m)) {
      const tgt = p.camera.target;
      const off = p.camera.eye_offset_m;
      const dist = Math.max(1.2, Math.hypot(off[0], off[1], off[2]));
      cam.target = [tgt[0], tgt[1], tgt[2]];
      cam.dist = dist;
      cam.yaw = Math.atan2(off[1], off[0]);
      cam.pitch = Math.asin(Math.max(-0.98, Math.min(0.98, off[2] / dist)));
      cam.ortho = false;
      cam.shiftX = 0.0;
      cam.shiftY = 0.0;
    }
    if (p.section_cut && p.section_cut.mode) {
      const sc = p.section_cut;
      sec.mode = sc.mode;
      if (sc.pos_m !== undefined) sec.d = Number(sc.pos_m);
      if (sc.radialDeg !== undefined) sec.radialDeg = Number(sc.radialDeg);
      if (sc.flip !== undefined) sec.flip = sc.flip ? -1 : 1;
      syncSectionUi();
    }
    document.getElementById("camTitle").textContent = `${p.sheet_id} · ${p.detail_id} (${p.scale_label})`;
    document.getElementById("camDesc").textContent = p.placement_note || p.title || "";
    rebuildScriptorium3DGeometry();
    syncScriptoriumUi();
    requestRender();
  }

  document.querySelectorAll("#scriptoriumModePills .pill-btn").forEach(btn => {
    btn.addEventListener("click", () => setScriptoriumMode(btn.dataset.scrmode));
  });
  document.querySelectorAll("#scriptoriumDispPills .pill-btn").forEach(btn => {
    btn.addEventListener("click", () => {
      scriptoriumState.display = btn.dataset.scrdisp;
      syncScriptoriumUi();
      requestRender();
    });
  });
  const scrAlphaSlider = document.getElementById("scriptoriumScanAlpha");
  if (scrAlphaSlider) {
    scrAlphaSlider.addEventListener("input", ev => {
      scriptoriumState.scanAlpha = Number(ev.target.value) / 100;
      const valEl = document.getElementById("scriptoriumScanVal");
      if (valEl) valEl.textContent = `${ev.target.value}%`;
      requestRender();
    });
  }
  const scrHideModelCb = document.getElementById("scriptoriumHideModel");
  if (scrHideModelCb) {
    scrHideModelCb.addEventListener("change", ev => setHideLegacyModel(ev.target.checked));
  }

  fetch("_static/scriptorium/placements_3d.json", noStoreOpts)
    .then(r => (r.ok ? r.json() : null))
    .then(doc => {
      if (!doc || !Array.isArray(doc.placements)) return;
      scriptoriumPlacements = doc.placements;
      const box = document.getElementById("scriptoriumDetailButtons");
      if (box) {
        box.innerHTML = "";
        scriptoriumPlacements.forEach(p => {
          const btn = document.createElement("button");
          btn.type = "button";
          btn.className = "cam-btn";
          btn.dataset.scrKey = p.key;
          btn.textContent = `${p.sheet_id} ${p.detail_id} (${(p.primitives || []).length}v)`;
          btn.addEventListener("click", () => focusScriptoriumDetail(p.key, scriptoriumState.mode === "all"));
          box.appendChild(btn);
        });
      }
      const reqDetail = params.get("detail");
      const reqDetails = params.get("details");
      if (reqDetails === "all") {
        setScriptoriumMode("all");
      } else if (reqDetails === "hcols") {
        setScriptoriumMode("hcols");
      } else if (reqDetails === "plans") {
        setScriptoriumMode("plans");
      } else if (reqDetail) {
        focusScriptoriumDetail(reqDetail, false);
      }
    })
    .catch(() => {});

  window.__mountAngelStudio = {
    canvas,
    gl,
    cam,
    sun,
    sec,
    clad,
    reg,
    secOverlay,
    ensureSecOverlayTexture,
    LAT_DEG,
    REF_NORTH_CW_DEG,
    solarVectorAt,
    layerVisible,
    PRESETS,
    isLoaded: () => expectedLayerCount > 0 && loadedLayerCount >= expectedLayerCount && foliageAtlasLoaded,
    getStructureMode: () => structureMode,
    getStructureOnly: () => structureMode === "skeleton",
    getTreeMode: () => treeMode,
    getLightsOn: () => lightsOn,
    setLightsOn: (v) => {
      lightsOn = Boolean(v);
      syncUiCheckboxes();
      requestRender();
    },
    requestRender,
    getCanvas: () => canvas,
    setStructureMode,
    cycleStructureMode,
    setStructureOnly,
    focusStructuralDetail,
    focusScriptoriumDetail,
    setScriptoriumMode,
    setHideLegacyModel,
    getScriptoriumPlacements: () => scriptoriumPlacements,
    setTreeMode,
    cycleTreeMode,
    setBareHill,
    setBuildClipZ,
    applyPreset,
    rebuildHeliodonGeometry,
    rebuildRegSweepGeometry,
    syncSunUi,
    syncSectionUi,
    syncUiCheckboxes,
    renderAtSize(w, h) {
      if (w > 0 && h > 0) {
        fixedW = w;
        fixedH = h;
        canvas.style.width = w + "px";
        canvas.style.height = h + "px";
        canvas.style.right = "auto";
        canvas.style.bottom = "auto";
      }
      if (sun.heliodon) {
        rebuildHeliodonGeometry();
      }
      if (reg.active) {
        rebuildRegSweepGeometry();
      }
      drawScene();
    }
  };
})();
