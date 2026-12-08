// Design settings. These are choices about how the scene feels, not facts.
// Facts (heights, years, statuses) live in data/data.json; the ground comes from world/exports/.

export const config = {
  dataUrl: '../data/data.json',

  // The real Col de Balme ground (world/source/terrain/README.md). 1 scene unit = 1 metre.
  terrainUrl: '../world/exports/terrain.glb',
  heightsUrl: '../world/exports/terrain_heights',

  // Clock pace. Caitlin set 5 years per minute on 2026-11-23.
  yearsPerMinute: 5,
  // A history card shows only while the year is at most this many years past its event, so after a jump (demo key,
  // year slider, map) no card from a year passed over stays on screen. A look choice: at 5 years per minute the
  // card's 7 seconds cover well under a year.
  eventWindowYears: 2,
  // Seconds the future question waits before the scene picks for the visitor (decision 2026-11-23: about 30).
  autoChoiceSeconds: 30,

  // Bird size and pace in metres. Published lengths for the rock ptarmigan run about 31 to 38 cm (S72, S74);
  // the stand-in is drawn at 40 cm so it reads on screen.
  // Speeds are a game choice (faster than a real bird walks) so the slope can be crossed in a few minutes.
  birdLength: 0.4,
  birdWalkSpeed: 2.5,
  birdRunSpeed: 8,
  birdTurnSpeed: 2.2, // radians per second

  // Where the bird starts: the Col de Balme pass marker, facing south-west toward Mont Blanc.
  birdStart: { x: 0, z: 0, heading: -0.45 }, // heading in radians; 0 faces south, negative turns west

  // How close to the edge of the detailed ground the bird may walk, in metres. A game choice.
  edgeMargin: 50,

  // Camera and marker. Positions in metres: x east, y height above sea level, z south. Design choices.
  wideView: { position: [2200, 3400, -3000], target: [-3500, 2400, 6500] }, // north-east of the pass, looking toward Mont Blanc
  openingHoldSeconds: 2.5,
  markerGrowth: 250, // how much the "You" ring grows when zoomed all the way out, so it shows from kilometres away

  // Which way to play (decision 2026-12-04). Only 'explore' exists now: walk anywhere, and the map (M key or the Map
  // button) can drop the bird on any spot in the walkable area. A 'habitat' mode will come later, with ptarmigan tasks
  // inside realistic habitat boundaries, and it will not have the map ("map jump just for explore", Caitlin).
  play: { mode: 'explore' },

  // The map for picking where the bird goes (web/src/map-pick.js, map-picture.js, camera-glide.js). Look choices.
  map: {
    pictureCells: 512,     // the relief and the forest are worked out on a grid this many cells across
    contourStepM: 100,     // a thin contour line every 100 m of height...
    contourBoldM: 500,     // ...and a darker one every 500 m
    scaleBarM: 1000,       // the scale bar's length
    cursorStepM: 50,       // how far an arrow key moves the map cursor...
    cursorFastStepM: 250,  // ...and with Shift held
    glideSeconds: 3.5,     // after a drop, the camera flies from where it was down to the bird
    glideLift: 0.3,        // the flight rises in an arc this share of the distance flown, to clear the ridges
  },

  // The forest limit lines after today (web/src/timberline.js). Which period, pathway and model come from data.json
  // (timberline_projections for the Swiss side, treeline_climb_scenario.caps for the French side); these are look
  // choices. They fade in from today to the start of the period: that timing is a placeholder, labelled on screen.
  timberline: {
    // Drawn as a thin line, not a wide band: a 10 m band read as pale flat tiles from up close (fixed 2026-12-08).
    lineM: 0.25,       // line width close up, in metres
    linePx: 1.5,       // never thinner than this on screen far away, in screen pixels...
    maxLineM: 3,       // ...but never wider than this close up, so seen edge-on on a steep slope it never fills in as a tile,
    maxLinePerKmM: 3,  // ...a cap that grows this much for each km away, so far lines and dots still show
    footprintM: 16,    // the invisible ground strip the line is painted on; the widest the line or a dot can ever get
    stepM: 2,          // the strip follows the ground in steps this long
    liftM: 0.3,        // raised this far, so it does not sink into the ground between steps
    throughGrassM: 0.8, // grass blades shorter than about this do not hide the line close up (a hill still does)
    // Two patterns, so the two kinds of line never look alike (Caitlin, 2026-12-07); the HUD and the tags name them.
    // onM and offM set the shape (dash or dot to gap); the shader halves or doubles both as often as needed so the
    // pattern repeats about every patternPx on screen, close up and far away (2026-12-08: close up a 3 m dash filled
    // the picture and read as a solid line, and the dots were 2 m apart, so only one or two showed).
    // Dashes repeat about twice as far apart as dots, so a dash is always several times longer than a dot.
    // strength: how strongly the line is drawn, times opacity below; the small dots get a little more.
    projected: { dotted: false, onM: 3, offM: 2, patternPx: 34, strength: 1 },     // Swiss side, published projection: dashes
    derived: { dotted: true, onM: 0.4, offM: 1.4, patternPx: 15, strength: 1.4 },  // French side, derived by us: round dots
    // Dots are drawn round on screen at any viewing angle (a dot round on the ground smears into a dash on a slope
    // seen side on), with a radius between these two, in screen pixels.
    dotRadiusPx: [2.2, 3.5],
    edgeOnFade: [0.04, 0.15], // fade the line out where the ground is seen this close to edge on (0 edge on, 1 face on)
    colour: '#ece8da', // pale, so it reads over grass, rock and forest; the label carries the meaning
    opacity: 0.6,      // faint: a marker on the ground, not a road
  },

  // Forest and scrub (web/src/vegetation*.js). Where plants grow comes from the maps in world/exports/vegetation/;
  // everything below is a story or look choice, not data.
  vegetation: {
    manifestUrl: '../world/exports/vegetation/manifest.json',
    modelsUrl: '../world/exports/trees',
    cardsFile: 'cards/cards.json',
    // Which data years drive the scene (Caitlin, decision 2026-12-02): forest uses the two clean end points, scrub the
    // same-method Swiss series. Swiss scrub stays on BFS Arealstatistik and ends at 2016, with no switch to swissTLM3D
    // 2023 (Caitlin, 2026-12-02, choice A). French scrub has only 2023. Other years stay in data.json but are not drawn.
    // A side whose layer is missing in one of these years is simply left out of its track.
    drivingYears: {
      // Swiss forest on the Arealstatistik series (Caitlin, 2026-12-03, choice A), after a Swiss map standing for 1863
      // that we derived from the French change since 1863 plus the 1879 Siegfried map (data.json forest_timeline;
      // Caitlin, 2026-12-08, option A).
      forest: { fr: [1863, 2023], ch: [1863, 1982, 1995, 2007, 2016] },
      scrub: { fr: [2023], ch: [1982, 1995, 2007, 2016] },
    },
    // After a side's last map, hold that map, labelled as a placeholder (Caitlin, 2026-12-02, choice A).
    // false would show the side bare ("no data"). Where data.json has an assumption after the last map
    // (scrub_timeline), that assumption is used instead, and the held map stays under it.
    holdAfterLast: true,
    // Before a side's first map, hold that map back to 1850, labelled a placeholder ("1863 map held back, earlier
    // years not mapped"; Caitlin, 2026-12-07). Per layer, the sides it applies to. A side not listed is bare before
    // its first map, unless data.json has an assumption for those years (scrub_timeline). The Swiss forest's first
    // map is the one derived by us for 1863, held back the same way.
    holdBeforeFirst: { forest: ['fr', 'ch'] },
    // Where an assumption (data.json scrub_timeline) adds plants one by one, each grows from nothing to full size
    // over this many years, ending in the year the assumption says it is full grown. A look choice.
    assumedGrowYears: 5,
    // Light the trees and shrubs with simpler (Lambert) shading plus a fixed sky light, instead of the full physically
    // based shading they came with (plant-lighting.js). Inside the forest at Retina pixels this was most of the frame
    // (2026-12-02). Leaves lose their slight shine. A look choice for Caitlin: false brings the old shading back.
    simpleLighting: true,
    // Between two maps, a plant that differs grows (or shrinks) at a steady rate across the whole gap (Caitlin,
    // 2026-12-03). No setting: the rate follows from the two map years.
    // Trees: how many per 10 m square of mapped forest, which model. Look choices: no map gives a species or a
    // density. 2 per 10 m square is about 200 trees a hectare. How tall each tree is comes from data.json
    // (tree_heights_m, measured Swiss canopy heights by ground height; tree-heights.js), not from here.
    trees: {
      cellM: 10,
      perCell: 2,
      species: { conifer: 0.6, larch: 0.4 },
      sinkM: 0.3,                // base sunk into the slope so no root floats
      downslope: [],
      // Three distance bands, each fading into the next with a screen-door dither (metres from the camera):
      // full model (about 11,000 triangles) to fullToM, lighter LOD1 model (about 2,350) from lod1FromM,
      // LOD1 to closeToM, far card (plant-cards.js) from farFromM. Tuned for the frame rate inside the forest
      // at Retina pixels (2026-12-02, web/README.md).
      fullToM: 30,
      lod1FromM: 40,
      closeToM: 110,
      farFromM: 140,
    },
    // Shrubs: one per 5 m square of mapped scrub. Species split is a look choice: the maps say "scrub", not which
    // shrub; the forest review has no source for juniper or rhododendron preferring higher, drier ground, so the
    // split is the same everywhere.
    shrubs: {
      cellM: 5,
      perCell: 1,
      species: { green_alder: 0.5, rhododendron: 0.3, juniper: 0.2 },
      scale: [0.8, 1.2],
      sinkM: 0,                  // the shrub models already sink about 4 cm into the turf
      downslope: ['green_alder'], // alder stems lean toward the model's +z: turned down the slope
      closeToM: 60,              // 3D models out to here...
      farFromM: 90,              // ...far cards from here, dithered in between
      // Drawn far off as a flat picture lying on the ground instead of the upright card: juniper is a low mat whose
      // side view is only a thin dark strip (world builder's suggestion, 2026-12-02).
      flatCards: ['juniper'],
      // In scrub that no map shows (assumed growth after the last map), these species are not drawn above the dense
      // green alder limit in data.json (scrub_timeline.caps.alder_dense_max_m, 2,300 m, S263); another species is
      // picked there instead.
      denseOnlyBelowCap: ['green_alder'],
    },
    // Young trees climbing above today's forest after today (web/src/tree-climb.js; Caitlin, 2026-12-07). The pace,
    // the start year and the forest limits that cap the climb come from data.json (treeline_climb_scenario). Where the
    // young trees stand, how many and how tall are LOOK CHOICES, set here. Species split and distance bands: as trees.
    climb: {
      edgeDensity: 0.5,   // young trees per 10 m square just above the forest edge (the forest has 2)...
      frontDensity: 0.1,  // ...thinning steadily to this at the highest the front gets by the end year
      patchM: 60,         // patchy, not a wall: soft blobs about this wide...
      patchCut: 0.45,     // ...cut-off on a 0 to 1 noise: ground where the noise is below it stays open (higher
                          // leaves more ground open; the noise bunches near the middle, so not exactly that share)
      maxReachM: 400,     // only within this distance (across the ground) of the forest the trees climb from
      openUphillM: 60,    // and only where no mapped forest stands higher within this distance, so clearings and
                          // villages below the forest stay open: the climb is at the top edge
      maxSlopeDeg: 40,    // no young trees on ground steeper than this (cliffs); 40 matches the French rock rule
      // Near the pass, ground types from ground_near_1m.json where young trees never stand (by legend name).
      noGround: ['scree', 'rock', 'scree (our rule)', 'rock (our rule)', 'water', 'built or track', 'snow or glacier'],
      youngShare: 0.45,   // full young height as a share of the measured heights of the top ground band (data.json
                          // tree_heights_m, above 2,100 m: middle half 9 to 14 m), so about 4 to 6 m
      growYears: 50,      // years from seedling to that height, growing steadily
      sinkM: 0.2,         // base sunk into the slope so no root floats
    },
  },
};
