// Young trees climbing above today's forest after today, on the chosen future: a possible future (scenario), not a
// forecast (decision 2026-12-07). This file decides where each young tree stands and the year it appears; the
// shader (vegetation-shader.js, CLIMB_GLSL) grows it and vegetation.js draws it like the other trees.
//
// Facts come from files, never from this code:
//   data/data.json  treeline_climb_scenario: the start year, the pace (metres per decade), the end year, its status,
//                   and per future and side the forest-limit mask that caps the climb
//   world/exports/vegetation/: the forest maps (through vegetation-layers.js) and the forest-limit masks
//   world/exports/terrain_heights/: ground heights, changes_core_10m (glaciers, today's human features) and the
//                   near ground types (rock, scree, water, ice, built) through ground-types.js
// Everything else (how many, how patchy, how far from the forest, how steep is too steep, how tall a young tree grows
// and how fast) is a LOOK CHOICE in config.js (vegetation.climb) and web/README.md.
//
// The rule, on the 10 m grid:
//   1. The forest the climb starts from is the forest the scene shows in the start year (data.json start_from: the
//      French 2023 map, and the Swiss 2016 map held to 2023).
//   2. Each open cell finds its nearest forest cell (within maxReachM) and how far it stands above it.
//   3. It can take young trees if it stands 0 to (pace x years) metres above that forest, no mapped forest stands
//      higher within openUphillM (so clearings and villages below the forest stay open), it is below that future's
//      forest limit on its side, its ground is not rock, scree, water, ice, built or steeper than maxSlopeDeg, and
//      no new scrub grows there after the last scrub map (data.json scrub_timeline; the forest review: new trees
//      avoid dense scrub).
//   4. A young tree appears in the year the front reaches its height: start year + its height above the forest / pace,
//      but never before today: a tree the front passed before today starts from nothing just after today, because
//      the years between the start year and today are not shown as climbing.
//   5. The map asks which 10 m squares hold a young tree at least half grown (shownAt).
// createTreeClimb below runs these steps in order; each has its own function.

import { hash, noise2, inNearBox } from './ground-types.js';
import { loadMaskBytes, cellAt, cellCentre } from './masks.js';

// Seeds for the repeatable random numbers, one per question, so no two questions get the same answer.
const SALT = { x: 301, z: 302, keep: 303, species: 304, variant: 305, scale: 306, turn: 307, patch: 311 };
// Slope is measured from ground heights this far to each side of a tree, in metres.
const SLOPE_STEP_M = 5;

// For every cell, the index of the nearest cell where isSeed is true (-1 if none), by two sweeps over the grid
// (down and right, then up and left), each cell taking the best answer of the neighbours already swept. Close to the
// exact nearest, fast enough for 640,000 cells.
function nearestSeed(isSeed, n) {
  const nearest = new Int32Array(n * n).fill(-1);
  const dist2 = new Float64Array(n * n).fill(Infinity);
  for (let i = 0; i < n * n; i++) if (isSeed[i]) { nearest[i] = i; dist2[i] = 0; }
  const tryFrom = (r, c, rr, cc) => {
    if (rr < 0 || cc < 0 || rr >= n || cc >= n) return;
    const seed = nearest[rr * n + cc];
    if (seed < 0) return;
    const dr = Math.floor(seed / n) - r, dc = (seed % n) - c;
    const d = dr * dr + dc * dc;
    if (d < dist2[r * n + c]) { dist2[r * n + c] = d; nearest[r * n + c] = seed; }
  };
  for (let r = 0; r < n; r++) {
    for (let c = 0; c < n; c++) { tryFrom(r, c, r - 1, c - 1); tryFrom(r, c, r - 1, c); tryFrom(r, c, r - 1, c + 1); tryFrom(r, c, r, c - 1); }
  }
  for (let r = n - 1; r >= 0; r--) {
    for (let c = n - 1; c >= 0; c--) { tryFrom(r, c, r + 1, c + 1); tryFrom(r, c, r + 1, c); tryFrom(r, c, r + 1, c - 1); tryFrom(r, c, r, c + 1); }
  }
  return { nearest, dist2 };
}

// The highest value within `radius` cells (a square window), done as two one-way passes.
function maxWithin(values, n, radius) {
  const across = new Float32Array(n * n);
  const out = new Float32Array(n * n);
  for (let r = 0; r < n; r++) {
    for (let c = 0; c < n; c++) {
      let m = -Infinity;
      for (let k = Math.max(0, c - radius); k <= Math.min(n - 1, c + radius); k++) m = Math.max(m, values[r * n + k]);
      across[r * n + c] = m;
    }
  }
  for (let c = 0; c < n; c++) {
    for (let r = 0; r < n; r++) {
      let m = -Infinity;
      for (let k = Math.max(0, r - radius); k <= Math.min(n - 1, r + radius); k++) m = Math.max(m, across[k * n + c]);
      out[r * n + c] = m;
    }
  }
  return out;
}

// Steepness of the ground at (x, z) in degrees, from heights SLOPE_STEP_M to each side.
function slopeDegrees(heightAt, x, z) {
  const gx = (heightAt(x + SLOPE_STEP_M, z) - heightAt(x - SLOPE_STEP_M, z)) / (2 * SLOPE_STEP_M);
  const gz = (heightAt(x, z + SLOPE_STEP_M) - heightAt(x, z - SLOPE_STEP_M)) / (2 * SLOPE_STEP_M);
  return (Math.atan(Math.hypot(gx, gz)) * 180) / Math.PI;
}

// Picks a key from { name: share } using a 0 to 1 random number.
function pickByShare(shares, r) {
  const entries = Object.entries(shares);
  const total = entries.reduce((s, [, v]) => s + v, 0);
  let acc = 0;
  for (const [name, share] of entries) {
    acc += share / total;
    if (r < acc) return name;
  }
  return entries[entries.length - 1][0];
}

// Does assumed new scrub grow on this spot after the side's last scrub map (vegetation-layers.js rules)?
function newScrubAt(layers, side, x, z) {
  const after = layers.rules.scrub[side].after;
  return after.mode === 'grow' && after.fullYearAt(x, z) !== null;
}

// Step 0. The forest-limit masks that cap the climb, per future and side (255 = below that future's limit), and the
// map of today's glaciers (value 2) and human features (value 1) on the 10 m grid (terrain_heights/info.json).
async function loadCapsAndChanges(scenario, futures, base, heightsUrl) {
  const caps = {};
  for (const future of futures) {
    caps[future] = {};
    for (const [side, cap] of Object.entries(scenario.caps[future])) {
      if (cap?.mask) caps[future][side] = (await loadMaskBytes(`${base}timberline_${cap.mask}_core_10m.png`)).bytes;
    }
  }
  const changes = (await loadMaskBytes(`${heightsUrl}/changes_core_10m.png`)).bytes;
  return { caps, changes };
}

// Step 1. The forest the scene shows in the start year, the ground height and the side of every cell.
function readStartForest({ layers, grid, heightAt, startYear }) {
  const n = grid.cells;
  const startForest = {};
  for (const side of layers.sides) startForest[side] = layers.stateAt('forest', side, startYear).step ?? null;
  const height = new Float32Array(n * n);
  const sideOf = new Int8Array(n * n).fill(-1);
  const isForest = new Uint8Array(n * n);
  const forestHeight = new Float32Array(n * n).fill(-Infinity);
  for (let r = 0; r < n; r++) {
    for (let c = 0; c < n; c++) {
      const i = r * n + c;
      const [x, z] = cellCentre(grid, c, r);
      height[i] = heightAt(x, z);
      const side = layers.sideAt(x, z);
      if (!side) continue;
      sideOf[i] = layers.sides.indexOf(side);
      if (startForest[side]?.at(x, z)) { isForest[i] = 1; forestHeight[i] = height[i]; }
    }
  }
  return { height, sideOf, isForest, forestHeight };
}

// Steps 3 and 4. Every young tree, as flat arrays per species (the same shape vegetation.js uses), plus per cell the
// year its first young tree appears and which futures allow it (for the map), and counts per future and side.
function placeYoungTrees(ctx) {
  const { scenario, layers, grid, heightAt, ground, look, species, models, treeHeightFor, todayYear,
    futures, caps, changes, forest, nearest, dist2, highestNear } = ctx;
  const n = grid.cells;
  const cellM = grid.cell_m;
  const risePerYear = scenario.rate_m_per_decade / 10;
  const riseByEnd = risePerYear * (scenario.end_year - scenario.start_year);
  const reach2 = (look.maxReachM / cellM) ** 2;
  // Near ground types where young trees cannot stand, by name in the ground legend (ground_near_1m.json).
  const noGround = new Set(Object.entries(ground.legend.values).filter(([, v]) => look.noGround.includes(v.name)).map(([k]) => Number(k)));
  const { height, sideOf, isForest } = forest;

  const plants = {};
  for (const name of Object.keys(species)) plants[name] = { x: [], y: [], z: [], turn: [], scale: [], variant: [], plant: [] };
  const cellAppears = new Float32Array(n * n).fill(Infinity);
  const cellFutures = new Uint8Array(n * n);
  const counts = {};
  for (const future of futures) counts[future] = Object.fromEntries(layers.sides.map((s) => [s, 0]));

  for (let r = 0; r < n; r++) {
    for (let c = 0; c < n; c++) {
      const i = r * n + c;
      if (isForest[i] || sideOf[i] < 0 || nearest[i] < 0 || dist2[i] > reach2) continue;
      const from = height[nearest[i]];
      const above = height[i] - from;
      if (above < 0 || above > riseByEnd) continue;
      if (highestNear[i] > height[i]) continue; // forest stands higher close by: a clearing or village, not the top edge
      if (changes[i] === 1 || changes[i] === 2) continue; // today's glacier or human feature
      const side = layers.sides[sideOf[i]];
      let futureBits = 0;
      futures.forEach((future, k) => { if (caps[future][side]?.[i] > 127) futureBits |= 1 << k; });
      if (!futureBits) continue;

      // Sparse and patchy: fewer trees the higher above the forest, none in the gaps between patches.
      const [cx, cz] = cellCentre(grid, c, r);
      const share = above / riseByEnd;
      const patch = noise2(cx / look.patchM, cz / look.patchM, SALT.patch) > look.patchCut ? 1 : 0;
      const density = patch * (look.edgeDensity + (look.frontDensity - look.edgeDensity) * share);
      if (hash(c, r, SALT.keep) >= density) continue;

      // The tree's own spot in the cell, and its ground.
      const x = cx + (hash(c, r, SALT.x) - 0.5) * cellM;
      const z = cz + (hash(c, r, SALT.z) - 0.5) * cellM;
      if (inNearBox(x, z) && noGround.has(ground.rawAt(x, z))) continue;
      if (newScrubAt(layers, side, x, z)) continue; // new scrub grows here after the last scrub map
      if (slopeDegrees(heightAt, x, z) > look.maxSlopeDeg) continue;
      const y = heightAt(x, z);
      // Never before today: see step 4 at the top of the file.
      const appears = Math.max(todayYear, scenario.start_year + Math.max(0, y - from) / risePerYear);

      const name = pickByShare(species, hash(c, r, SALT.species));
      const list = plants[name];
      const variant = Math.floor(hash(c, r, SALT.variant) * models[name].variants.length);
      // Full young height: the measured heights of the top ground band (above the forest the trees climb into),
      // scaled down by youngShare.
      const tall = treeHeightFor(Infinity, hash(c, r, SALT.scale)) * look.youngShare;
      list.x.push(x);
      list.z.push(z);
      list.y.push(y - look.sinkM);
      list.turn.push(hash(c, r, SALT.turn) * Math.PI * 2);
      list.variant.push(variant);
      list.scale.push(tall / models[name].variants[variant].size.y);
      list.plant.push(appears, futureBits, 0, 0); // the shader takes four numbers per plant (vegetation-shader.js)
      cellAppears[i] = Math.min(cellAppears[i], appears);
      cellFutures[i] |= futureBits;
      futures.forEach((future, k) => { if (futureBits & (1 << k)) counts[future][side]++; });
    }
  }
  return { plants, cellAppears, cellFutures, counts };
}

// Step 5. For the map: are there young trees at least half grown (the same rule the map uses for forest and scrub
// between two maps) in this 10 m square or the ones around it? The young trees are sparse, so the map marks the
// patch they stand in rather than single squares, which would vanish at the map's scale.
function makeShownAt({ grid, futures, cellAppears, cellFutures, growYears }) {
  const n = grid.cells;
  return (x, z, year, future) => {
    const bit = future ? 1 << futures.indexOf(future) : 0;
    if (!bit) return false;
    const { col: c0, row: r0 } = cellAt(grid, x, z);
    for (let r = r0 - 1; r <= r0 + 1; r++) {
      for (let c = c0 - 1; c <= c0 + 1; c++) {
        if (c < 0 || r < 0 || c >= n || r >= n) continue;
        const i = r * n + c;
        if ((cellFutures[i] & bit) !== 0 && year >= cellAppears[i] + growYears / 2) return true;
      }
    }
    return false;
  };
}

// scenario: data.json treeline_climb_scenario. layers: vegetation-layers.js. manifestUrl: the vegetation manifest
// (the masks sit beside it). heightsUrl: world/exports/terrain_heights. ground: ground-types.js (rawAt, legend).
// look: config.js vegetation.climb. species: the tree species
// split (config.js vegetation.trees.species). models: the tree models (plant-models.js). treeHeightFor:
// tree-heights.js. todayYear: data.json meta.today_year.
export async function createTreeClimb({
  scenario, layers, manifestUrl, heightsUrl, heightAt, ground, look, species, models, treeHeightFor, todayYear,
}) {
  const base = manifestUrl.slice(0, manifestUrl.lastIndexOf('/') + 1);
  const grid = layers.grids.core;
  const futures = Object.keys(scenario.caps);
  const t0 = performance.now();

  const { caps, changes } = await loadCapsAndChanges(scenario, futures, base, heightsUrl);
  const forest = readStartForest({ layers, grid, heightAt, startYear: scenario.start_year });
  // Step 2. Nearest forest, and the highest forest close by.
  const { nearest, dist2 } = nearestSeed(forest.isForest, grid.cells);
  const highestNear = maxWithin(forest.forestHeight, grid.cells, Math.round(look.openUphillM / grid.cell_m));
  const placed = placeYoungTrees({
    scenario, layers, grid, heightAt, ground, look, species, models, treeHeightFor, todayYear,
    futures, caps, changes, forest, nearest, dist2, highestNear,
  });
  console.info(`young trees: placed in ${Math.round(performance.now() - t0)} ms`, placed.counts);

  return {
    plants: placed.plants,
    futures,
    growYears: look.growYears,
    counts: placed.counts,
    // The shader's future bit for a chosen future, or 0 (no future, or before today).
    futureBit: (future) => (future && futures.includes(future) ? 1 << futures.indexOf(future) : 0),
    shownAt: makeShownAt({ grid, futures, cellAppears: placed.cellAppears, cellFutures: placed.cellFutures, growYears: look.growYears }),
  };
}
