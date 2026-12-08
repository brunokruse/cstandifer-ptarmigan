// Forest and scrub by year and side: which real maps drive the scene, what the scene shows before a side's first map
// and after its last one, and "how much of a plant stands on this spot in that year?"
//
// Facts come from two files, never from this code:
//   data/data.json  vegetation_layers: which data years exist per side, with each layer's status and sources
//                   <layer>_timeline (now scrub_timeline): the assumptions before the first map and after the last,
//                   per side, with their status, rule, sources and the rasters they use
//   world/exports/vegetation/manifest.json: the mask files for each year and side, and the grids they sit on
// Which of those years drive the scene is a story choice (config.js, vegetation.drivingYears; decisions 2026-12-02).
// A layer's driving years are one list for both sides, or { fr: [...], ch: [...] } when the sides differ.
//
// A "track" is one layer on one side (for example scrub on the Swiss side): its driving maps, in order, each with
// its status and the masks to read (tracks[layer][side]), and its rules before the first map and after the last one
// (rules[layer][side].before and .after). Each rule has a mode:
//   'none'  bare, labelled "no data" (for example the French scrub before 1863 if scrub_timeline were absent)
//   'hold'  the nearest map held (config.js holdBeforeFirst and holdAfterLast)
//   'grow'  an assumption from data.json: each cell has the year its plants are full grown (a raster); before the
//           first map only cells of that map, after the last map only cells not in it. Held cells stay.
// A driving year with no real map can still drive a track when data.json has a map derived by us for it
// (<layer>_timeline.sides.<side>.derived_map: year, status, words, mask, coverage, sources). Its step carries
// derived: true and its words, so the HUD and the map never show it as a real map. The Swiss forest standing for
// 1863 works this way (Caitlin, 2026-12-08, option A).
//
// presenceAt and presence answer the same question the shader answers (vegetation-shader.js), for the map and the
// close models: keep the two in step.

import { loadMaskBytes, cellAt } from './masks.js';

const SIDES = ['fr', 'ch'];
const LAYERS = ['forest', 'scrub'];
// Raster value for "no plants from this rule" in the timeline rasters (manifest scrub_timeline.files).
const NONE = 255;

// Reads a mask on one of the manifest's grids at scene point (x, z). North is -z. Outside the grid: null.
function reader(grid, mask) {
  return (x, z) => {
    const { col, row } = cellAt(grid, x, z);
    if (col < 0 || row < 0 || col >= mask.size || row >= mask.size) return null;
    return mask.bytes[row * mask.size + col];
  };
}

// The near grid (1 m) where it covers the point, the core grid (10 m) elsewhere. Raw byte, or null outside both.
function nearThenCore(readNear, readCore) {
  return (x, z) => {
    const near = readNear(x, z);
    return near !== null ? near : readCore(x, z);
  };
}

// A plant that is full grown in year `full` starts growing growYears earlier, but never before `from`; one full
// grown by `from` is simply there. 0 to 1 in `year`. The same rule as grownBy in vegetation-shader.js.
export function grownBy(full, from, year, growYears) {
  if (full <= from) return 1;
  const start = Math.max(from, full - growYears);
  return Math.min(1, Math.max(0, (year - start) / Math.max(full - start, 0.001)));
}

// rules: config.js vegetation (holdBeforeFirst, holdAfterLast, assumedGrowYears).
export async function loadVegetationLayers({ data, manifestUrl, drivingYears, holdBeforeFirst = {}, holdAfterLast, growYears }) {
  const manifest = await (await fetch(manifestUrl)).json();
  const base = manifestUrl.slice(0, manifestUrl.lastIndexOf('/') + 1);
  const grids = { near: manifest.grids.near_1m, core: manifest.grids.core_10m };

  // Loads a pair of rasters (near and core) for a file stem like "2023_fr_forest" and returns one reader of raw bytes.
  const pair = async (stem) => {
    const [near, core] = await Promise.all([loadMaskBytes(`${base}${stem}_near_1m.png`), loadMaskBytes(`${base}${stem}_core_10m.png`)]);
    return nearThenCore(reader(grids.near, near), reader(grids.core, core));
  };
  // A mask reader: true where mapped as present.
  const maskPair = async (stem) => {
    const read = await pair(stem);
    return (x, z) => (read(x, z) ?? 0) > 127;
  };
  // A timeline raster reader: the year the plants on this spot are full grown, or null.
  const yearPair = async (stem) => {
    const read = await pair(stem);
    return (x, z) => {
      const v = read(x, z);
      return v === null || v === NONE ? null : data.meta.first_year + v;
    };
  };

  // Which side a point is on.
  const sideReaders = {};
  for (const side of SIDES) sideReaders[side] = await maskPair(`side_${side}`);
  const sideAt = (x, z) => SIDES.find((s) => sideReaders[s](x, z)) ?? null;

  // Build each track from data.json's list, keeping only driving years whose layer is not missing.
  const tracks = {};
  const rules = {};
  for (const layer of LAYERS) {
    tracks[layer] = {};
    rules[layer] = {};
    const timeline = data[`${layer}_timeline`] ?? null;
    for (const side of SIDES) {
      const steps = [];
      const years = Array.isArray(drivingYears[layer]) ? drivingYears[layer] : (drivingYears[layer][side] ?? []);
      for (const year of years) {
        const entry = data.vegetation_layers.find((e) => e.year === year && e.side === side);
        const status = entry?.[layer]?.status ?? 'missing';
        // A year with no real map may have a map derived by us instead (data.json <layer>_timeline.sides.<side>
        // .derived_map, for example the Swiss forest standing for 1863). It drives the scene like a map, and its
        // words and status say what it is.
        const derivedMap = timeline?.sides?.[side]?.derived_map;
        if (status === 'missing' && derivedMap?.year === year) {
          const [inLayer, inCoverage] = await Promise.all([maskPair(derivedMap.mask), maskPair(derivedMap.coverage)]);
          steps.push({ year, status: derivedMap.status, sources: derivedMap.sources, words: derivedMap.words, derived: true,
            at: (x, z) => inCoverage(x, z) && inLayer(x, z) });
          continue;
        }
        if (status === 'missing') continue;
        const files = manifest.years.find((y) => y.year === year)?.sides?.[side]?.files;
        if (!files?.[`${layer}_core_10m`]) continue; // listed in data but no mask file: treat as missing
        const [inLayer, inCoverage] = await Promise.all([maskPair(`${year}_${side}_${layer}`), maskPair(`${year}_${side}_coverage`)]);
        // Use a mask only inside its coverage (manifest, how_to_show).
        steps.push({ year, status, sources: entry[layer].sources, at: (x, z) => inCoverage(x, z) && inLayer(x, z) });
      }
      tracks[layer][side] = steps;
      rules[layer][side] = await trackRules(timeline?.sides?.[side], steps, holdBeforeFirst[layer]?.includes(side), holdAfterLast);
    }
  }

  // The rules before the first map and after the last one, for one track (see the top of the file).
  async function trackRules(sideTimeline, steps, holdBefore, holdAfter) {
    const rule = async (segment, mapYear, fallback) => {
      // A timeline segment applies only if it was made for the map this track starts (or ends) with.
      if (segment && steps.length && segment[segment.first_map_year ? 'first_map_year' : 'last_map_year'] === mapYear) {
        return { mode: 'grow', info: segment, fullYearAt: await yearPair(segment.mask) };
      }
      if (segment && steps.length) console.warn(`Timeline ${segment.mask} was made for another map year than ${mapYear}; not used`);
      return { mode: fallback ? 'hold' : 'none' };
    };
    if (!steps.length) return { before: { mode: 'none' }, after: { mode: 'none' } };
    return {
      before: await rule(sideTimeline?.before, steps[0].year, holdBefore),
      after: await rule(sideTimeline?.after, steps[steps.length - 1].year, holdAfter),
    };
  }

  // Bit i is set when the plant's spot is in the track's i-th driving map.
  function presenceBits(layer, side, x, z) {
    let bits = 0;
    tracks[layer][side].forEach((step, i) => { if (step.at(x, z)) bits |= 1 << i; });
    return bits;
  }

  // The four numbers a plant hands the shader (vegetation-shader.js, aPlant): its map bits, its track (side), the year
  // it is full grown before the first map (0 when not used) and after the last map (0 when none).
  function plantNumbers(layer, side, x, z) {
    const bits = presenceBits(layer, side, x, z);
    const { before, after } = rules[layer][side];
    const beforeYear = before.mode === 'grow' && (bits & 1) ? (before.fullYearAt(x, z) ?? 0) : 0;
    const n = tracks[layer][side].length;
    const afterYear = after.mode === 'grow' && !(bits & (1 << (n - 1))) ? (after.fullYearAt(x, z) ?? 0) : 0;
    return [bits, SIDES.indexOf(side), beforeYear, afterYear];
  }

  // How much of a plant with these numbers is drawn in `year`, 0 to 1. The shader's plantPresence, in JavaScript.
  // The data year counts as the whole calendar year.
  function presence(layer, [bits, track, beforeYear, afterYear], year) {
    const side = SIDES[track];
    const steps = tracks[layer][side];
    const n = steps.length;
    if (!n) return 0;
    const bit = (i) => (bits >> i) & 1;
    const { before, after } = rules[layer][side];
    if (year < steps[0].year) {
      if (!bit(0) || before.mode === 'none') return 0;
      return before.mode === 'hold' ? 1 : grownBy(beforeYear, before.info.grow_from_year, year, growYears);
    }
    const last = steps[n - 1].year;
    if (year >= last + 1) {
      if (bit(n - 1)) return after.mode === 'none' ? 0 : 1;
      return after.mode === 'grow' && afterYear > 0 ? grownBy(afterYear, last + 1, year, growYears) : 0;
    }
    for (let i = 0; i < n - 1; i++) {
      if (year < steps[i + 1].year) {
        // The gap runs from the end of this data year to the start of the next.
        const start = steps[i].year + 1;
        const t = Math.min(1, Math.max(0, (year - start) / Math.max(steps[i + 1].year - start, 0.001)));
        return bit(i) + (bit(i + 1) - bit(i)) * t;
      }
    }
    return bit(n - 1);
  }

  // How much of this layer stands on spot (x, z) in `year`, 0 to 1. 0 off both sides.
  function presenceAt(layer, x, z, year) {
    const side = sideAt(x, z);
    return side ? presence(layer, plantNumbers(layer, side, x, z), year) : 0;
  }

  // What the scene shows for one track in a year, for the on-screen label:
  //   none       no data (bare)
  //   map        a data year: that map
  //   between    between two maps
  //   held       after the last map, that map held
  //   heldBack   before the first map, that map held back
  //   before     before the first map, an assumption (rule.info from data.json)
  //   after      after the last map, an assumption (rule.info from data.json)
  // The data year counts as the whole calendar year, the same rule the shader uses (vegetation-shader.js).
  function stateAt(layer, side, year) {
    const steps = tracks[layer][side];
    if (!steps.length) return { kind: 'none' };
    const { before, after } = rules[layer][side];
    const last = steps[steps.length - 1];
    if (year < steps[0].year) {
      if (before.mode === 'hold') return { kind: 'heldBack', step: steps[0] };
      if (before.mode === 'grow') return { kind: 'before', step: steps[0], rule: before };
      return { kind: 'none' };
    }
    if (year >= last.year + 1) {
      if (after.mode === 'hold') return { kind: 'held', step: last };
      if (after.mode === 'grow') return { kind: 'after', step: last, rule: after };
      return { kind: 'none' };
    }
    for (let i = 0; i < steps.length; i++) {
      if (year < steps[i].year + 1) return { kind: 'map', step: steps[i] };
      if (i + 1 < steps.length && year < steps[i + 1].year) return { kind: 'between', from: steps[i], to: steps[i + 1] };
    }
    return { kind: 'none' };
  }

  // A newer map of this layer and side that data.json has but the scene does not draw (it is not a driving year),
  // for the on-screen label of a held map. sameSources is false when it comes from other sources than the held map,
  // that is, it was made another way. null when there is none.
  function laterUnusedMap(layer, side, heldStep) {
    const used = new Set(tracks[layer][side].map((s) => s.year));
    const later = data.vegetation_layers
      .filter((e) => e.side === side && e.year > heldStep.year && !used.has(e.year))
      .filter((e) => (e[layer]?.status ?? 'missing') !== 'missing')
      .sort((a, b) => a.year - b.year)[0];
    if (!later) return null;
    const sameSources = later[layer].sources.some((id) => heldStep.sources.includes(id));
    return { year: later.year, sameSources };
  }

  return {
    tracks, rules, sides: SIDES, layers: LAYERS, growYears, sideAt, presenceBits, plantNumbers, presence, presenceAt,
    stateAt, laterUnusedMap, grids, manifest,
  };
}
