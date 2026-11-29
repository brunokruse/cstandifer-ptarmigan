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
};
