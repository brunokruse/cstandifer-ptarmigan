// The map's picture: a top-down view of the walkable area, north up.
//   Relief: shaded from the terrain heights, with contour lines. Worked out once, the first time the map opens.
//   Forest and scrub: from the same real maps and labelled assumptions the scene uses, for this year
//   (vegetation-layers.js). Worked out each time the map opens. Scrub no map shows this year, and forest from a map
//   derived by us, have their own patterns. Each has its own pattern (lines for forest, dots for scrub) as well as a
//   colour, and the legend names them, so the meaning never rests on colour alone.
//   Not mapped: where a side has no forest (or no scrub) map or assumption for this year, a grey pattern says so, so
//   bare ground there never reads as "no forest".
//   The border between France and Switzerland: a dashed dark line, with each country's name.
// Colours, light and patterns are look choices, not data.

// Ground colour by height, low to high: soft green-grey valleys, pale stone, near-white tops.
const HEIGHT_COLOURS = [
  [0.0, [182, 196, 164]],
  [0.45, [214, 208, 186]],
  [0.75, [226, 222, 212]],
  [1.0, [246, 246, 242]],
];
// Light from the north-west, high up: the usual way relief maps are lit, so slopes read the right way round.
const LIGHT = normalise([-1, 1.4, -1]);

function normalise(v) {
  const len = Math.hypot(...v);
  return v.map((n) => n / len);
}

function heightColour(t) {
  for (let i = 1; i < HEIGHT_COLOURS.length; i++) {
    const [t1, c1] = HEIGHT_COLOURS[i];
    const [t0, c0] = HEIGHT_COLOURS[i - 1];
    if (t <= t1) {
      const k = (t - t0) / (t1 - t0);
      return c0.map((c, j) => c + (c1[j] - c) * k);
    }
  }
  return HEIGHT_COLOURS[HEIGHT_COLOURS.length - 1][1];
}

// Scene point (x, z) at the centre of picture cell (col, row). North (smaller z) is at the top.
export function cellToScene(bounds, cells, col, row) {
  return {
    x: bounds.minX + ((col + 0.5) / cells) * (bounds.maxX - bounds.minX),
    z: bounds.minZ + ((row + 0.5) / cells) * (bounds.maxZ - bounds.minZ),
  };
}

// Shaded relief with contours, as a canvas `cells` pixels across.
export function drawRelief({ heightAt, bounds, cells, contourStepM, contourBoldM }) {
  const heights = new Float32Array(cells * cells);
  let low = Infinity;
  let high = -Infinity;
  for (let row = 0; row < cells; row++) {
    for (let col = 0; col < cells; col++) {
      const { x, z } = cellToScene(bounds, cells, col, row);
      const h = heightAt(x, z);
      heights[row * cells + col] = h;
      low = Math.min(low, h);
      high = Math.max(high, h);
    }
  }

  const cellM = (bounds.maxX - bounds.minX) / cells;
  const at = (col, row) => heights[Math.min(cells - 1, Math.max(0, row)) * cells + Math.min(cells - 1, Math.max(0, col))];
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = cells;
  const ctx = canvas.getContext('2d');
  const image = ctx.createImageData(cells, cells);

  for (let row = 0; row < cells; row++) {
    for (let col = 0; col < cells; col++) {
      const h = at(col, row);
      // Slope from the neighbours on each side, turned into the ground's facing (x east, y up, z south).
      const dx = (at(col + 1, row) - at(col - 1, row)) / (2 * cellM);
      const dz = (at(col, row + 1) - at(col, row - 1)) / (2 * cellM);
      const n = normalise([-dx, 1, -dz]);
      const light = Math.max(0, n[0] * LIGHT[0] + n[1] * LIGHT[1] + n[2] * LIGHT[2]);
      const shade = 0.45 + 0.65 * light;
      let [r, g, b] = heightColour((h - low) / (high - low)).map((c) => c * shade);

      // A contour where this cell and its right or lower neighbour sit on different sides of a step.
      const crosses = (step) => Math.floor(h / step) !== Math.floor(at(col + 1, row) / step)
        || Math.floor(h / step) !== Math.floor(at(col, row + 1) / step);
      if (crosses(contourBoldM)) [r, g, b] = [r * 0.55, g * 0.5, b * 0.45];
      else if (crosses(contourStepM)) [r, g, b] = [r * 0.8, g * 0.77, b * 0.72];

      const i = (row * cells + col) * 4;
      image.data[i] = r;
      image.data[i + 1] = g;
      image.data[i + 2] = b;
      image.data[i + 3] = 255;
    }
  }
  ctx.putImageData(image, 0, 0);
  return { canvas, low, high };
}

// One canvas per layer, `cells` pixels across: opaque where the layer is shown this year, by the scene's own rule
// (vegetation-layers.js, presenceAt): a spot shows once its plants are at least half grown. Layers: forest, scrub,
// 'forestDerived' for forest from a map derived by us (and its change to the next real map), 'forestHeld' for forest
// from a real map held for years it did not map (before its year, or after the last map), 'scrubAssumed' for
// scrub that no map shows this year (an assumption before the first map or after the last one, labelled top
// right), 'climb' for the young trees when climbShownAt is given, and 'noForest' and 'noScrub' where a
// side has no map and no assumption for that layer this year.
export function drawVegetationMasks({ layers, year, bounds, cells, climbShownAt = null }) {
  const states = {};
  for (const layer of layers.layers) {
    states[layer] = {};
    for (const side of layers.sides) states[layer][side] = layers.stateAt(layer, side, year);
  }
  const noData = { forest: 'noForest', scrub: 'noScrub' };
  const assumed = { scrub: 'scrubAssumed', forest: 'forestDerived' };
  const held = { forest: 'forestHeld' };

  const masks = {};
  const images = {};
  const drawn = [...Object.values(noData), ...layers.layers, ...Object.values(held), ...Object.values(assumed),
    ...(climbShownAt ? ['climb'] : [])];
  for (const layer of drawn) {
    masks[layer] = document.createElement('canvas');
    masks[layer].width = masks[layer].height = cells;
    images[layer] = masks[layer].getContext('2d').createImageData(cells, cells);
  }

  for (let row = 0; row < cells; row++) {
    for (let col = 0; col < cells; col++) {
      const { x, z } = cellToScene(bounds, cells, col, row);
      const side = layers.sideAt(x, z);
      if (!side) continue;
      const alpha = (row * cells + col) * 4 + 3;
      for (const layer of layers.layers) {
        const state = states[layer][side];
        if (state.kind === 'none') { images[noData[layer]].data[alpha] = 255; continue; }
        const numbers = layers.plantNumbers(layer, side, x, z);
        if (layers.presence(layer, numbers, year) < 0.5) continue;
        // Assumed: before the first map everything, after the last map only what the last map does not hold, and
        // everything while a map derived by us is shown or is being changed from (the Swiss forest before 1982).
        const lastBit = 1 << (layers.tracks[layer][side].length - 1);
        const fromDerived = Boolean(state.step?.derived || state.from?.derived);
        const isAssumed = fromDerived || state.kind === 'before' || (state.kind === 'after' && !(numbers[0] & lastBit));
        // Held: a real map shown for years it did not map (a placeholder), so it never looks like that year's map.
        const isHeld = !fromDerived && (state.kind === 'heldBack' || state.kind === 'held');
        let fill = layer;
        if (isAssumed && assumed[layer]) fill = assumed[layer];
        else if (isHeld && held[layer]) fill = held[layer];
        images[fill].data[alpha] = 255;
      }
      if (climbShownAt?.(x, z)) images.climb.data[alpha] = 255;
    }
  }
  for (const layer of drawn) {
    masks[layer].getContext('2d').putImageData(images[layer], 0, 0);
    // Whether any spot uses this fill, for the legend (map-pick.js).
    masks[layer].used = images[layer].data.some((v, i) => i % 4 === 3 && v > 0);
  }
  return masks;
}

// The border, as a mask `cells` pixels across: opaque on cells whose right or lower neighbour is on the other side,
// skipping every few cells so it reads as a dashed line, unlike the solid contours. Also the middle of each side's
// cells in the picture, to write the country names. Worked out once; the border does not change.
export function drawBorder({ layers, bounds, cells, dashCells }) {
  const sideOf = new Array(cells * cells);
  const sums = Object.fromEntries(layers.sides.map((s) => [s, { x: 0, z: 0, n: 0 }]));
  for (let row = 0; row < cells; row++) {
    for (let col = 0; col < cells; col++) {
      const { x, z } = cellToScene(bounds, cells, col, row);
      const side = layers.sideAt(x, z);
      sideOf[row * cells + col] = side;
      if (side) { sums[side].x += x; sums[side].z += z; sums[side].n++; }
    }
  }
  const mask = document.createElement('canvas');
  mask.width = mask.height = cells;
  const image = mask.getContext('2d').createImageData(cells, cells);
  for (let row = 0; row < cells - 1; row++) {
    for (let col = 0; col < cells - 1; col++) {
      const here = sideOf[row * cells + col];
      const right = sideOf[row * cells + col + 1];
      const below = sideOf[(row + 1) * cells + col];
      const crosses = here && ((right && right !== here) || (below && below !== here));
      // On for two thirds of each dash length, measured along both directions, so the line is dashed either way.
      const on = (row + col) % dashCells < (dashCells * 2) / 3;
      if (crosses && on) image.data[(row * cells + col) * 4 + 3] = 255;
    }
  }
  mask.getContext('2d').putImageData(image, 0, 0);
  const centres = {};
  for (const [side, sum] of Object.entries(sums)) if (sum.n) centres[side] = { x: sum.x / sum.n, z: sum.z / sum.n };
  return { mask, centres };
}

// The fill for each layer: a tint plus a pattern, so it reads without colour.
// Forest: dark green with diagonal lines; a real forest map held for years it did not map: lighter, lines slanting the
// other way; forest from a map derived by us: lighter, with broken lines. Scrub: olive with dots; assumed scrub (no
// map this year): lighter olive with rings. Young climbing trees: pale green with small
// upward triangles (a possible future, after today only). No forest map: grey with a cross-hatch. No scrub map: grey
// with level lines. The border: a dark line (its mask is already dashed; see paintSolid).
export const PATTERNS = {
  noForest: { tint: 'rgba(120, 124, 128, 0.35)', ink: 'rgba(70, 74, 78, 0.8)', draw: (c, s) => {
    c.lineWidth = s * 0.08;
    c.beginPath();
    c.moveTo(0, 0); c.lineTo(s, s);
    c.moveTo(s, 0); c.lineTo(0, s);
    c.stroke();
  } },
  noScrub: { tint: 'rgba(120, 124, 128, 0.18)', ink: 'rgba(70, 74, 78, 0.7)', draw: (c, s) => {
    c.lineWidth = s * 0.08;
    c.beginPath();
    c.moveTo(0, s * 0.5); c.lineTo(s, s * 0.5);
    c.stroke();
  } },
  // Only used for the legend swatch: a short dashed line. The map draws the border with paintSolid.
  border: { tint: 'rgba(0, 0, 0, 0)', ink: 'rgba(29, 35, 41, 0.95)', draw: (c, s) => {
    c.fillRect(0, s * 0.42, s * 0.4, s * 0.16);
    c.fillRect(s * 0.6, s * 0.42, s * 0.4, s * 0.16);
  } },
  forest: { tint: 'rgba(38, 84, 44, 0.42)', ink: 'rgba(20, 52, 26, 0.9)', draw: (c, s) => {
    c.lineWidth = s * 0.14;
    c.beginPath();
    c.moveTo(0, s); c.lineTo(s, 0);
    c.moveTo(-s / 2, s / 2); c.lineTo(s / 2, -s / 2);
    c.moveTo(s / 2, s * 1.5); c.lineTo(s * 1.5, s / 2);
    c.stroke();
  } },
  // A real forest map held for years it did not map (a placeholder): the forest tint, lighter, lines the other way.
  forestHeld: { tint: 'rgba(38, 84, 44, 0.28)', ink: 'rgba(20, 52, 26, 0.85)', draw: (c, s) => {
    c.lineWidth = s * 0.1;
    c.beginPath();
    c.moveTo(0, 0); c.lineTo(s, s);
    c.moveTo(-s / 2, s / 2); c.lineTo(s / 2, s * 1.5);
    c.moveTo(s / 2, -s / 2); c.lineTo(s * 1.5, s / 2);
    c.stroke();
  } },
  // Forest no real map shows this year (a map derived by us): the forest tint, lighter, with broken lines.
  forestDerived: { tint: 'rgba(38, 84, 44, 0.24)', ink: 'rgba(20, 52, 26, 0.9)', draw: (c, s) => {
    c.lineWidth = s * 0.12;
    c.beginPath();
    c.moveTo(0, s); c.lineTo(s * 0.35, s * 0.65);
    c.moveTo(s * 0.65, s * 0.35); c.lineTo(s, 0);
    c.stroke();
  } },
  scrub: { tint: 'rgba(132, 128, 52, 0.38)', ink: 'rgba(78, 74, 20, 0.95)', draw: (c, s) => {
    c.beginPath();
    c.arc(s * 0.3, s * 0.3, s * 0.1, 0, Math.PI * 2);
    c.arc(s * 0.8, s * 0.8, s * 0.1, 0, Math.PI * 2);
    c.fill();
  } },
  // Scrub no map shows this year (an assumption): the same tint, lighter, with rings instead of dots.
  scrubAssumed: { tint: 'rgba(132, 128, 52, 0.22)', ink: 'rgba(78, 74, 20, 0.95)', draw: (c, s) => {
    c.lineWidth = s * 0.06;
    c.beginPath();
    c.arc(s * 0.3, s * 0.3, s * 0.12, 0, Math.PI * 2);
    c.moveTo(s * 0.92, s * 0.8);
    c.arc(s * 0.8, s * 0.8, s * 0.12, 0, Math.PI * 2);
    c.stroke();
  } },
  climb: { tint: 'rgba(120, 176, 60, 0.6)', ink: 'rgba(24, 70, 20, 1)', draw: (c, s) => {
    c.beginPath();
    c.moveTo(s * 0.5, s * 0.22); c.lineTo(s * 0.72, s * 0.62); c.lineTo(s * 0.28, s * 0.62);
    c.closePath();
    c.fill();
  } },
};

// A small tile with one layer's tint and pattern, `size` pixels across, to repeat as a fill.
export function patternTile(layer, size) {
  const p = PATTERNS[layer];
  const tile = document.createElement('canvas');
  tile.width = tile.height = size;
  const c = tile.getContext('2d');
  c.fillStyle = p.tint;
  c.fillRect(0, 0, size, size);
  c.strokeStyle = c.fillStyle = p.ink;
  p.draw(c, size);
  return tile;
}

// Lays a layer's pattern onto `target` wherever its mask is set. The mask is stretched to the target's size.
export function paintLayer(target, mask, layer, tileSize) {
  const layerCanvas = document.createElement('canvas');
  layerCanvas.width = target.width;
  layerCanvas.height = target.height;
  const c = layerCanvas.getContext('2d');
  c.fillStyle = c.createPattern(patternTile(layer, tileSize), 'repeat');
  c.fillRect(0, 0, layerCanvas.width, layerCanvas.height);
  // Keep the pattern only where the mask is opaque.
  c.globalCompositeOperation = 'destination-in';
  c.imageSmoothingEnabled = false;
  c.drawImage(mask, 0, 0, layerCanvas.width, layerCanvas.height);
  target.getContext('2d').drawImage(layerCanvas, 0, 0);
}

// Lays one solid colour onto `target` wherever the mask is opaque (the border). The mask is stretched to the target.
export function paintSolid(target, mask, colour) {
  const layerCanvas = document.createElement('canvas');
  layerCanvas.width = target.width;
  layerCanvas.height = target.height;
  const c = layerCanvas.getContext('2d');
  c.fillStyle = colour;
  c.fillRect(0, 0, layerCanvas.width, layerCanvas.height);
  c.globalCompositeOperation = 'destination-in';
  c.imageSmoothingEnabled = false;
  c.drawImage(mask, 0, 0, layerCanvas.width, layerCanvas.height);
  target.getContext('2d').drawImage(layerCanvas, 0, 0);
}
