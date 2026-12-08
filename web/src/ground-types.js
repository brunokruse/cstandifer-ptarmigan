// What the ground is made of near the pass (meadow, scree, rock, shrubs), with natural edges.
//
// The map comes from real land cover: world/exports/terrain_heights/ground_near_1m.png, built by
// world/source/terrain/ground_types.py from swissTLM3D (Swiss side) and IGN OCS GE (French side; its bare ground is
// split into scree and rock by slope, which is our rule, not data). See ground_near_1m.json for the legend.
//
// The maps are drawn as polygons with straight edges, so read cell by cell their patches look squared off. Here the
// edges are made natural, a LOOK, not data (Caitlin, 2026-12-01: "make it more naturally shaped"):
//   - the lookup point wanders with noise at three sizes, so edges meander instead of running straight;
//   - it also leans uphill by a varying amount, so scree reaches down the slope from its mapped patch in tongues
//     and lobes, the way loose stone runs out below where it is fed;
//   - five nearby lookups are averaged, so one type fades into the next over a few metres.
// The mapped patches stay where the maps put them; only their edges move, by up to about 10 m.

import * as THREE from 'three';

// Repeatable pseudo-random numbers, so the same spot always gives the same answer.
export function hash(ix, iz, seed) {
  let h = Math.imul(ix | 0, 374761393) ^ Math.imul(iz | 0, 668265263) ^ Math.imul(seed | 0, 2147483647);
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  h ^= h >>> 16;
  return (h >>> 0) / 4294967296;
}

// Smooth value noise in 2D, 0 to 1.
export function noise2(x, z, seed) {
  const ix = Math.floor(x), iz = Math.floor(z);
  const fx = x - ix, fz = z - iz;
  const sx = fx * fx * (3 - 2 * fx), sz = fz * fz * (3 - 2 * fz);
  const a = hash(ix, iz, seed), b = hash(ix + 1, iz, seed), c = hash(ix, iz + 1, seed), d = hash(ix + 1, iz + 1, seed);
  return (a * (1 - sx) + b * sx) * (1 - sz) + (c * (1 - sx) + d * sx) * sz;
}

// How each map value counts toward the four kinds of ground the scene draws: [scree, rock, shrub, meadow].
// Sparse scree and sparse rock are half stone, half turf.
const MIX = {
  0: [0, 0, 0, 1], 1: [1, 0, 0, 0], 2: [0.5, 0, 0, 0.5], 3: [0.3, 0.7, 0, 0], 4: [0.25, 0.25, 0, 0.5],
  5: [1, 0, 0, 0], 6: [0.3, 0.7, 0, 0], 7: [0, 0, 1, 0], 8: [0, 0, 1, 0], 9: [0, 0, 0, 1], 10: [0, 0, 0, 1],
  11: [0, 0, 0, 1], 12: [0, 0, 0, 1],
};

// One-byte-per-cell picture (red channel) as an array.
async function loadBytes(url) {
  const image = new Image();
  image.src = url;
  await image.decode();
  const n = image.width;
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = n;
  const ctx = canvas.getContext('2d', { willReadFrequently: true });
  ctx.drawImage(image, 0, 0);
  const rgba = ctx.getImageData(0, 0, n, n).data;
  const bytes = new Uint8Array(n * n);
  for (let i = 0; i < bytes.length; i++) bytes[i] = rgba[i * 4];
  return { bytes, n };
}

export async function loadGroundTypes(heightsUrl, heightAt) {
  const legend = await (await fetch(`${heightsUrl}/ground_near_1m.json`)).json();
  const [{ bytes: map, n }, below, snow] = await Promise.all([
    loadBytes(`${heightsUrl}/${legend.file}`),
    // How far below solid rock or steep ground each spot is, in metres (2 m cells; 255 = not below any).
    // Built by world/source/terrain/below_rock.py.
    loadBytes(`${heightsUrl}/below_rock_near_2m.png`),
    // Snow patches kept as snow (red channel, 1 m cells, same grid as the map). Built by
    // world/source/terrain/snow_patches.py (Caitlin, 2026-12-05). No grass, stones or rock ground on them.
    loadBytes(`${heightsUrl}/snow_near_1m.png?v=2026-12-07a`).catch((e) => {
      console.warn('No snow mask:', e.message);
      return { bytes: new Uint8Array(1), n: 0 };
    }),
  ]);
  const snowAt = (x, z) => {
    const col = Math.floor(x + 1250), row = Math.floor(z + 1000);
    if (col < 0 || row < 0 || col >= snow.n || row >= snow.n) return 0;
    return snow.bytes[row * snow.n + col] / 255;
  };
  function belowRock(x, z) {
    const col = Math.floor((x + 1250) / 2), row = Math.floor((z + 1000) / 2);
    if (col < 0 || row < 0 || col >= below.n || row >= below.n) return 255;
    return below.bytes[row * below.n + col];
  }

  // Same cells as near_1m: x from -1250, row 0 at the north edge (z = -1000).
  const valueAt = (x, z) => {
    const col = Math.floor(x + 1250), row = Math.floor(z + 1000);
    if (col < 0 || row < 0 || col >= n || row >= n) return 0;
    return map[row * n + col];
  };

  const OFFSETS = [[0, 0], [1.6, 0.4], [-0.5, 1.6], [-1.5, -0.6], [0.4, -1.6]];
  const memo = new Map();

  // [scree, rock, shrub, meadow] at a whole-metre point, each 0 to 1, adding up to 1 (less on kept snow). Remembered
  // once worked out.
  function atPoint(ix, iz) {
    const key = ix * 100003 + iz;
    let w = memo.get(key);
    if (w) return w;
    // Meandering edges: three sizes of wander, about 7, 2.5 and 0.8 m.
    let x = ix + (noise2(ix * 0.03, iz * 0.03, 61) - 0.5) * 14 + (noise2(ix * 0.12, iz * 0.12, 62) - 0.5) * 5
      + (noise2(ix * 0.5, iz * 0.5, 63) - 0.5) * 1.6;
    let z = iz + (noise2(ix * 0.03, iz * 0.03, 64) - 0.5) * 14 + (noise2(ix * 0.12, iz * 0.12, 65) - 0.5) * 5
      + (noise2(ix * 0.5, iz * 0.5, 66) - 0.5) * 1.6;
    // Lean uphill by 0 to 9 m, varying along the slope, so scree spills down in tongues.
    const gx = heightAt(ix + 2, iz) - heightAt(ix - 2, iz), gz = heightAt(ix, iz + 2) - heightAt(ix, iz - 2);
    const g = Math.hypot(gx, gz);
    if (g > 0.2) {
      const lean = 9 * noise2(ix * 0.06, iz * 0.06, 67) ** 1.5;
      x += (gx / g) * lean; z += (gz / g) * lean;
    }
    w = [0, 0, 0, 0];
    for (const [ox, oz] of OFFSETS) {
      const m = MIX[valueAt(x + ox, z + oz)] ?? MIX[0];
      for (let k = 0; k < 4; k++) w[k] += m[k] / OFFSETS.length;
    }
    // On kept snow every kind of ground fades out (the weights then add up to less than 1; the rest is snow).
    const sn = snowAt(ix, iz);
    if (sn > 0) for (let k = 0; k < 4; k++) w[k] *= 1 - sn;
    if (memo.size > 600000) memo.clear();
    memo.set(key, w);
    return w;
  }

  // Blended smoothly between the four nearest metre points.
  function weightsAt(x, z) {
    const ix = Math.floor(x), iz = Math.floor(z), fx = x - ix, fz = z - iz;
    const a = atPoint(ix, iz), b = atPoint(ix + 1, iz), c = atPoint(ix, iz + 1), d = atPoint(ix + 1, iz + 1);
    const out = [0, 0, 0, 0];
    for (let k = 0; k < 4; k++) out[k] = (a[k] * (1 - fx) + b[k] * fx) * (1 - fz) + (c[k] * (1 - fx) + d[k] * fx) * fz;
    return { scree: out[0], rock: out[1], shrub: out[2], meadow: out[3] };
  }

  // Which rock the loose stones are, 0 dark to 1 light. A rough reading of the geology review
  // (research/reviews/geology-2026-12-01.md, sections 4 and 10): dark micaceous schist (l9) west and north-west of the
  // col; light granite and gneiss from about 150 m south-east and on the east (Trient) side. The line between them
  // wanders by about 60 m. Positions are approximate (read from map screenshots), so this is a look, not a survey.
  // The pale Quinten limestone zone north of the col (review 12d: about -760 to +90 m east, +620 to +1800 m north,
  // a bounding box from GeoCover S177, so its edges are rough; they wander by about 40 m here). North is -z.
  function inLimestone(x, z) {
    const w = (noise2(x * 0.02, z * 0.02, 73) - 0.5) * 80;
    return x > -760 + w && x < 90 + w && -z > 620 + w && -z < 1800;
  }
  function rockLightness(x, z) {
    if (inLimestone(x, z)) return 0.5;
    const across = x * 0.8 + z * 0.6 + (noise2(x * 0.01, z * 0.01, 71) - 0.5) * 120;
    return Math.min(1, Math.max(0, (across - 40) / 200 + 0.5));
  }
  // Which rock, for the shapes of outcrops and blocks (review 12c): 'schist' (thin sheets, flakes), 'limestone'
  // (beds 10 to 30 cm, slabs) or 'granite' (granite and gneiss: slabby joints, chunky blocks).
  function rockKind(x, z) {
    if (inLimestone(x, z)) return 'limestone';
    return rockLightness(x, z) < 0.45 ? 'schist' : 'granite';
  }

  // A small picture of the ground for the terrain shader, one pixel per `step` metres over the near area: red = how
  // stony (scree plus rock, 0 to 1), green = how much of that is bedrock (for ledges), blue = rock lightness (dark
  // schist to pale granite), alpha = limestone zone. The graphics card blends between pixels and the shader adds its own wander, so edges stay
  // soft. Row 0 is the north edge, as in the map.
  function stonyTexture(step = 4) {
    const size = Math.round(2500 / step);
    const data = new Uint8Array(size * size * 4);
    for (let r = 0; r < size; r++) {
      for (let c = 0; c < size; c++) {
        const x = -1250 + (c + 0.5) * step, z = -1000 + (r + 0.5) * step;
        const w = atPoint(Math.round(x), Math.round(z));
        const stony = Math.min(1, w[0] + w[1]);
        const i = (r * size + c) * 4;
        data[i] = Math.round(255 * stony);
        data[i + 1] = stony > 0.01 ? Math.round(255 * w[1] / (w[0] + w[1])) : 0;
        data[i + 2] = Math.round(255 * rockLightness(x, z));
        data[i + 3] = inLimestone(x, z) ? 255 : 0; // alpha: the limestone zone (rock kind for the rock-face look)
      }
    }
    memo.clear();
    const texture = new THREE.DataTexture(data, size, size, THREE.RGBAFormat, THREE.UnsignedByteType);
    texture.magFilter = THREE.LinearFilter;
    texture.minFilter = THREE.LinearFilter;
    texture.needsUpdate = true;
    return texture;
  }

  return { weightsAt, pointWeights: atPoint, rockLightness, rockKind, belowRock, stonyTexture, legend, rawAt: valueAt };
}
