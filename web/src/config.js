// Design settings. These are choices about how the scene feels, not facts.
// Facts (heights, years, statuses) live in data/data.json; the ground comes from world/exports/.

export const config = {
  dataUrl: '../data/data.json',

  // The real Col de Balme ground (world/source/terrain/README.md). 1 scene unit = 1 metre.
  terrainUrl: '../world/exports/terrain.glb',
  heightsUrl: '../world/exports/terrain_heights',

  // Clock pace. Caitlin set 5 years per minute on 2026-11-23.
  yearsPerMinute: 5,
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

  // Projected natural forest limit after today (web/src/timberline.js). Which period, pathway and model come from
  // data.json (timberline_projections); these are look choices. It fades in from today to the start of the projected
  // period: that timing is a placeholder, labelled on screen.
  timberline: {
    widthM: 10,        // ribbon width on the ground
    stepM: 2.5,        // the ribbon follows the ground in steps this long
    liftM: 0.6,        // raised this far, so it does not sink into the ground between steps
    dashM: 24,         // dashes along the line...
    gapM: 12,          // ...and the gaps between them
    colour: '#fbf6e6', // pale, so it reads over grass, rock and forest; the label carries the meaning
    opacity: 0.55,     // faint: a marker on the ground, not a road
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
      forest: { fr: [1863, 2023], ch: [1982, 1995, 2007, 2016] },  // Swiss forest on the Arealstatistik series (Caitlin, 2026-12-03, choice A)
      scrub: { fr: [2023], ch: [1982, 1995, 2007, 2016] },
    },
    // After a side's last map, hold that map, labelled as a placeholder (Caitlin, 2026-12-02, choice A).
    // false would show the side bare ("no data").
    holdAfterLast: true,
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
    },
  },
};
