// Forest and scrub maps by year and side: which real maps drive the scene, and "is there forest (or scrub) on this
// spot in that map?"
//
// Facts come from two files, never from this code:
//   data/data.json  vegetation_layers: which data years exist per side, with each layer's status and sources
//   world/exports/vegetation/manifest.json: the mask files for each year and side, and the grids they sit on
// Which of those years drive the scene is a story choice (config.js, vegetation.drivingYears; decisions 2026-12-02).
// A layer's driving years are one list for both sides, or { fr: [...], ch: [...] } when the sides differ.
//
// A "track" is one layer on one side (for example forest on the French side): its driving years, in order, each with
// its status and the masks to read. A side with no data in a year is left out of its track, so it shows bare.

const SIDES = ['fr', 'ch'];
const LAYERS = ['forest', 'scrub'];

// One greyscale PNG as an array of bytes (red channel), with its size.
async function loadMask(url) {
  const image = new Image();
  image.src = url;
  await image.decode();
  const canvas = document.createElement('canvas');
  canvas.width = image.width;
  canvas.height = image.height;
  const ctx = canvas.getContext('2d', { willReadFrequently: true });
  ctx.drawImage(image, 0, 0);
  const rgba = ctx.getImageData(0, 0, image.width, image.height).data;
  const bytes = new Uint8Array(image.width * image.height);
  for (let i = 0; i < bytes.length; i++) bytes[i] = rgba[i * 4];
  return { bytes, size: image.width };
}

// Reads a mask on one of the manifest's grids at scene point (x, z). North is -z. Outside the grid: null.
function reader(grid, mask) {
  return (x, z) => {
    const col = Math.floor((x - grid.x_min_m_from_pass) / grid.cell_m);
    const row = Math.floor((grid.y_max_m_from_pass + z) / grid.cell_m);
    if (col < 0 || row < 0 || col >= mask.size || row >= mask.size) return null;
    return mask.bytes[row * mask.size + col] > 127;
  };
}

// The near grid (1 m) where it covers the point, the core grid (10 m) elsewhere.
function nearThenCore(readNear, readCore) {
  return (x, z) => {
    const near = readNear(x, z);
    return near !== null ? near : readCore(x, z) === true;
  };
}

export async function loadVegetationLayers({ data, manifestUrl, drivingYears }) {
  const manifest = await (await fetch(manifestUrl)).json();
  const base = manifestUrl.slice(0, manifestUrl.lastIndexOf('/') + 1);
  const grids = { near: manifest.grids.near_1m, core: manifest.grids.core_10m };

  // Loads a pair of masks (near and core) for a file stem like "2023_fr_forest" and returns one reader.
  const pair = async (stem) => {
    const [near, core] = await Promise.all([loadMask(`${base}${stem}_near_1m.png`), loadMask(`${base}${stem}_core_10m.png`)]);
    return nearThenCore(reader(grids.near, near), reader(grids.core, core));
  };

  // Which side a point is on.
  const sideReaders = {};
  for (const side of SIDES) sideReaders[side] = await pair(`side_${side}`);
  const sideAt = (x, z) => SIDES.find((s) => sideReaders[s](x, z)) ?? null;

  // Build each track from data.json's list, keeping only driving years whose layer is not missing.
  const tracks = {};
  for (const layer of LAYERS) {
    tracks[layer] = {};
    for (const side of SIDES) {
      const steps = [];
      const years = Array.isArray(drivingYears[layer]) ? drivingYears[layer] : (drivingYears[layer][side] ?? []);
      for (const year of years) {
        const entry = data.vegetation_layers.find((e) => e.year === year && e.side === side);
        const status = entry?.[layer]?.status ?? 'missing';
        if (status === 'missing') continue;
        const files = manifest.years.find((y) => y.year === year)?.sides?.[side]?.files;
        if (!files?.[`${layer}_core_10m`]) continue; // listed in data but no mask file: treat as missing
        const [inLayer, inCoverage] = await Promise.all([pair(`${year}_${side}_${layer}`), pair(`${year}_${side}_coverage`)]);
        // Use a mask only inside its coverage (manifest, how_to_show).
        steps.push({ year, status, sources: entry[layer].sources, at: (x, z) => inCoverage(x, z) && inLayer(x, z) });
      }
      tracks[layer][side] = steps;
    }
  }

  // Bit i is set when the plant's spot is in the track's i-th driving map.
  function presenceBits(layer, side, x, z) {
    let bits = 0;
    tracks[layer][side].forEach((step, i) => { if (step.at(x, z)) bits |= 1 << i; });
    return bits;
  }

  // What the scene shows for one track in a year, for the on-screen label.
  // The data year counts as the whole calendar year, the same rule the shader uses (vegetation-shader.js).
  function stateAt(layer, side, year, holdAfterLast) {
    const steps = tracks[layer][side];
    if (!steps.length) return { kind: 'none' };
    const last = steps[steps.length - 1];
    if (year < steps[0].year) return { kind: 'none' };
    if (year >= last.year + 1) return holdAfterLast ? { kind: 'held', step: last } : { kind: 'none' };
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

  return { tracks, sides: SIDES, layers: LAYERS, sideAt, presenceBits, stateAt, laterUnusedMap, grids, manifest };
}
