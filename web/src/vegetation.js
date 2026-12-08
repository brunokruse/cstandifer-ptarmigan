// Trees and shrubs, placed by the real forest and scrub maps of each driving year (vegetation-layers.js), drawn in
// distance bands (vegetation-shader.js): the full 3D model close to the camera, a lighter model (LOD1) at middle
// distance where a species has one, and a far card (plant-cards.js) beyond. Neighbouring bands swap with a
// screen-door dither. The year rules (between two maps, each plant that differs grows or shrinks at a steady rate)
// live in the shader and work the same in every band.
//
// Where plants grow is data. How many per square, which species, their sizes and turns, and the band distances are
// LOOK CHOICES, set in config.js (vegetation.trees and vegetation.shrubs) and listed in web/README.md. The maps do not
// name species.
//
// Every plant has a fixed spot, chosen once from its cell's own random numbers, so plants never jump between years:
// a year only decides how big each one is drawn.

import * as THREE from 'three';
import { hash } from './ground-types.js';
import { addPlantShader, createLayerUniforms, createClimbUniforms } from './vegetation-shader.js';
import { simpleMaterial } from './plant-lighting.js';

// Separate random streams, so changing one choice (say the species split) never moves the plants.
const SALT = { x: 1, z: 2, species: 3, variant: 4, scale: 5, turn: 6 };
const BIN_M = 100;               // plants are sorted into squares this wide, to find the close ones fast
const REBUILD_STEP_M = 15;       // rebuild the close models after the camera moves this far
const NEVER_M = [-2, -1];        // fade distances nearer than any plant: a band that fades in over them is always in
const BEYOND_M = [1e9, 2e9];     // fade distances farther than any plant: a band that fades out over them never goes
const FAR_TILE_M = 1000;         // far stand-ins are grouped in squares this wide, so off-screen squares are skipped
const SKY_LIGHT = 0.5;           // the sky light reaches plants at the terrain's strength (SKY_LIGHT_STRENGTH, main.js)
const CARD_SKY_LIGHT = 0.3;      // cards already hold soft light in their pictures, so they take less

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

// Turn (about the vertical) that points a model's +z down the slope at (x, z).
function downslopeTurn(heightAt, x, z) {
  const gx = heightAt(x + 1, z) - heightAt(x - 1, z);
  const gz = heightAt(x, z + 1) - heightAt(x, z - 1);
  return Math.atan2(-gx, -gz);
}

// How much to scale one plant's model. r is the plant's own random number (0 to 1).
// Trees: to the full-grown height for the ground they stand on (settings.heightFor, from data.json).
// Shrubs: by the look range settings.scale.
function plantScale(settings, variant, groundM, r) {
  if (settings.heightFor) return settings.heightFor(groundM, r) / variant.size.y;
  const [lo, hi] = settings.scale;
  return lo + (hi - lo) * r;
}

// Every plant of one layer, as flat arrays per species. A plant is placed if any map or assumption ever draws it.
// denseBelowM: in scrub that no map shows (an assumption after the last map), species listed in
// settings.denseOnlyBelowCap (green alder) are not drawn above this height (data.json scrub_timeline.caps); another
// species is picked there instead.
function scatter({ layers, layerName, settings, salt, heightAt, models, denseBelowM = Infinity }) {
  const grid = layers.grids.core;
  const cells = Math.round((grid.cells * grid.cell_m) / settings.cellM);
  const out = {};
  for (const name of Object.keys(settings.species)) out[name] = { x: [], y: [], z: [], turn: [], scale: [], variant: [], plant: [] };
  const capped = settings.denseOnlyBelowCap ?? [];
  const otherSpecies = Object.fromEntries(Object.entries(settings.species).filter(([name]) => !capped.includes(name)));

  for (let iz = 0; iz < cells; iz++) {
    for (let ix = 0; ix < cells; ix++) {
      for (let k = 0; k < settings.perCell; k++) {
        const s = salt + k * 16;
        const x = grid.x_min_m_from_pass + (ix + hash(ix, iz, s + SALT.x)) * settings.cellM;
        const z = -grid.y_max_m_from_pass + (iz + hash(ix, iz, s + SALT.z)) * settings.cellM;
        const side = layers.sideAt(x, z);
        if (!side) continue;
        const numbers = layers.plantNumbers(layerName, side, x, z);
        if (!numbers[0] && !numbers[3]) continue; // in none of this side's maps and no assumption adds it: never drawn

        const ground = heightAt(x, z);
        let name = pickByShare(settings.species, hash(ix, iz, s + SALT.species));
        if (!numbers[0] && capped.includes(name) && ground > denseBelowM) name = pickByShare(otherSpecies, hash(ix, iz, s + SALT.species));
        const list = out[name];
        list.x.push(x);
        list.z.push(z);
        list.y.push(ground - settings.sinkM);
        list.turn.push(settings.downslope.includes(name) ? downslopeTurn(heightAt, x, z) : hash(ix, iz, s + SALT.turn) * Math.PI * 2);
        const variant = Math.floor(hash(ix, iz, s + SALT.variant) * models[name].variants.length);
        list.variant.push(variant);
        list.scale.push(plantScale(settings, models[name].variants[variant], ground, hash(ix, iz, s + SALT.scale)));
        list.plant.push(...numbers);
      }
    }
  }
  return out;
}

// Sorts plant indices into BIN_M squares (a counting sort), so the close ones can be found without a full scan.
function binPlants(list, grid) {
  const n = Math.ceil((grid.cells * grid.cell_m) / BIN_M);
  const binOf = (i) => {
    const bx = Math.min(n - 1, Math.max(0, Math.floor((list.x[i] - grid.x_min_m_from_pass) / BIN_M)));
    const bz = Math.min(n - 1, Math.max(0, Math.floor((list.z[i] + grid.y_max_m_from_pass) / BIN_M)));
    return bz * n + bx;
  };
  const count = list.x.length;
  const starts = new Int32Array(n * n + 1);
  for (let i = 0; i < count; i++) starts[binOf(i) + 1]++;
  for (let b = 0; b < n * n; b++) starts[b + 1] += starts[b];
  const fill = starts.slice(0, n * n);
  const order = new Int32Array(count);
  for (let i = 0; i < count; i++) order[fill[binOf(i)]++] = i;
  return { n, starts, order };
}

// The numbers each plant hands the shader (aPlant, vegetation-shader.js): which maps it is in, its side, and the
// years it is full grown before the first map and after the last (vegetation-layers.js, plantNumbers); for a young
// climbing tree, the year it appears and which futures allow it, then two zeros.
export const PLANT_NUMBERS = 4;
function plantNumbers(list, i) {
  return list.plant.slice(PLANT_NUMBERS * i, PLANT_NUMBERS * i + PLANT_NUMBERS);
}

const matrix = new THREE.Matrix4();
const turnQ = new THREE.Quaternion();
const up = new THREE.Vector3(0, 1, 0);
const place = new THREE.Vector3();
const size = new THREE.Vector3();
function plantMatrix(list, i) {
  turnQ.setFromAxisAngle(up, list.turn[i]);
  place.set(list.x[i], list.y[i], list.z[i]);
  size.setScalar(list.scale[i]);
  return matrix.compose(place, turnQ, size);
}

// The far card's matrix: like the model's, but stretched by how much bigger this plant's variant is than the variant
// the card was drawn from (cards.json: from_variant, always the first). A flat card also tilts to lie on the slope.
const tilt = new THREE.Quaternion();
const ground = new THREE.Vector3();
const stretch = new THREE.Vector3();
function cardMatrix(list, i, model, heightAt) {
  const own = model.variants[list.variant[i]].size;
  const drawn = model.variants[0].size;
  const across = Math.max(own.x, own.z) / Math.max(drawn.x, drawn.z);
  const tall = own.y / drawn.y;
  const s = list.scale[i];
  turnQ.setFromAxisAngle(up, list.turn[i]);
  if (model.card.kind === 'flat') {
    const x = list.x[i], z = list.z[i];
    ground.set(heightAt(x - 1, z) - heightAt(x + 1, z), 2, heightAt(x, z - 1) - heightAt(x, z + 1)).normalize();
    turnQ.premultiply(tilt.setFromUnitVectors(up, ground));
  }
  place.set(list.x[i], list.y[i], list.z[i]);
  stretch.set(s * across, s * tall, s * across);
  return matrix.compose(place, turnQ, stretch);
}

// A low four-sided cushion with a flat top: the far stand-in for a shrub. Flat-topped on purpose, so a shrub seen
// from afar never reads as a little pointed tree. 10 triangles on 8 shared corners.
function cushionGeometry(radius, height) {
  const sides = 4;
  const top = 0.6; // top radius as a share of the bottom
  const corners = [];
  for (const [r, y] of [[radius, 0], [radius * top, height]]) {
    for (let i = 0; i < sides; i++) corners.push(r * Math.cos((i / sides) * Math.PI * 2), y, r * Math.sin((i / sides) * Math.PI * 2));
  }
  const index = [];
  for (let i = 0; i < sides; i++) {
    const j = (i + 1) % sides;
    index.push(i, sides + i, j, j, sides + i, sides + j);
  }
  for (let i = 1; i < sides - 1; i++) index.push(sides, sides + i + 1, sides + i);
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(corners, 3));
  geometry.setIndex(index);
  geometry.computeVertexNormals();
  return geometry;
}

// The far stand-ins of one species: its card (an upright card facing the camera, or a flat mat) when cards.json has one, otherwise a
// low cushion the size and colour of the species' first variant. Split into square tiles (FAR_TILE_M), so tiles off
// screen are skipped.
function farMeshes(model, list, uniforms, grid, band, heightAt, makeMaterial, presence) {
  let geometry, material, placeAt;
  if (model.card) {
    geometry = model.card.geometry;
    material = makeMaterial(new THREE.MeshStandardMaterial({ map: model.card.map, alphaTest: 0.5, side: THREE.DoubleSide, roughness: 1 }), CARD_SKY_LIGHT);
    addPlantShader(material, uniforms, model.card.kind, band, model.card.halves, presence);
    placeAt = (i) => cardMatrix(list, i, model, heightAt);
  } else {
    const s = model.variants[0].size;
    geometry = cushionGeometry((s.x + s.z) / 4, s.y);
    material = makeMaterial(new THREE.MeshStandardMaterial({ color: model.colour, roughness: 0.9 }), SKY_LIGHT);
    addPlantShader(material, uniforms, 'model', band, undefined, presence);
    placeAt = (i) => plantMatrix(list, i);
  }

  // Which tile each plant falls in.
  const tiles = new Map();
  for (let i = 0; i < list.x.length; i++) {
    const key = `${Math.floor((list.x[i] - grid.x_min_m_from_pass) / FAR_TILE_M)},${Math.floor((list.z[i] + grid.y_max_m_from_pass) / FAR_TILE_M)}`;
    if (!tiles.has(key)) tiles.set(key, []);
    tiles.get(key).push(i);
  }
  return [...tiles.values()].map((members) => {
    const tileGeometry = geometry.clone();
    const plants = new Float32Array(members.length * PLANT_NUMBERS);
    const mesh = new THREE.InstancedMesh(tileGeometry, material, members.length);
    members.forEach((i, j) => {
      mesh.setMatrixAt(j, placeAt(i));
      plants.set(plantNumbers(list, i), j * PLANT_NUMBERS);
    });
    tileGeometry.setAttribute('aPlant', new THREE.InstancedBufferAttribute(plants, PLANT_NUMBERS));
    mesh.computeBoundingSphere(); // covers every plant at full size, so frustum culling never drops a visible one
    return mesh;
  });
}

// The distance bands one species is drawn in, nearest first. Each band fades in over `in` and out over `out` (metres
// from the camera); a band fades out over the same distances the next one fades in. Bands with `variants` are 3D
// models refilled near the camera; the last (far) band is drawn everywhere.
function bandsFor(model, layerSettings) {
  const { fullToM, lod1FromM, closeToM, farFromM } = layerSettings;
  const far = { in: [closeToM, farFromM], out: BEYOND_M };
  if (model.lod1 && fullToM !== undefined) {
    return [
      { name: 'full', variants: model.variants, in: NEVER_M, out: [fullToM, lod1FromM] },
      { name: 'lod1', variants: model.lod1, in: [fullToM, lod1FromM], out: [closeToM, farFromM] },
      far,
    ];
  }
  return [{ name: 'full', variants: model.variants, in: NEVER_M, out: [closeToM, farFromM] }, far];
}

// The close models of one band: one instanced mesh per variant and part, refilled as the camera moves.
function nearMeshes(band, uniforms, group, makeMaterial, presence) {
  return band.variants.map((variant) => {
    const slot = { meshes: [], capacity: 0, matrices: null, plants: null };
    slot.grow = (needed) => {
      if (slot.matrices && needed <= slot.capacity) return;
      slot.capacity = Math.max(64, Math.ceil(needed * 1.5));
      slot.matrices = new THREE.InstancedBufferAttribute(new Float32Array(slot.capacity * 16), 16);
      slot.plants = new THREE.InstancedBufferAttribute(new Float32Array(slot.capacity * PLANT_NUMBERS), PLANT_NUMBERS);
      slot.matrices.setUsage(THREE.DynamicDrawUsage);
      slot.plants.setUsage(THREE.DynamicDrawUsage);
      for (const m of slot.meshes) { group.remove(m); m.dispose(); }
      // All parts of a variant (bark, leaves) share the same instance data.
      slot.meshes = variant.parts.map((part) => {
        const geometry = part.geometry.clone();
        geometry.setAttribute('aPlant', slot.plants);
        const material = addPlantShader(makeMaterial(part.material.clone(), SKY_LIGHT), uniforms, 'model', band, undefined, presence);
        const mesh = new THREE.InstancedMesh(geometry, material, slot.capacity);
        mesh.instanceMatrix = slot.matrices;
        mesh.count = 0;
        mesh.frustumCulled = false;
        mesh.name = `${variant.name}_${band.name}`;
        group.add(mesh);
        return mesh;
      });
    };
    return slot;
  });
}

// skyLight: the measured sky light (plant-lighting.js), used when settings.simpleLighting is on.
// treeHeightFor(groundM, r): a full-grown tree's height in metres (tree-heights.js, from data.json).
// climb: the young trees above today's forest after today (tree-climb.js), drawn as a third layer, or null.
// scrubCaps: data.json scrub_timeline.caps, or null.
export async function createVegetation({ layers, models, heightAt, settings, skyLight, treeHeightFor, climb = null, scrubCaps = null }) {
  // Every plant material passes through here: the simple (Lambert) version, or the original with its sky light share.
  const makeMaterial = (material, skyStrength) => {
    if (settings.simpleLighting) return simpleMaterial(material, skyStrength);
    material.envMapIntensity = skyStrength;
    return material;
  };
  const group = new THREE.Group();
  group.name = 'vegetation';
  const layerSet = [];

  // The layers to draw: forest and scrub from the maps, then the young climbing trees if there are any.
  const layerInputs = [['forest', { ...settings.trees, heightFor: treeHeightFor }, 100], ['scrub', settings.shrubs, 200]].map(([layerName, layerSettings, salt]) => {
    const steps = layers.sides.map((side) => layers.tracks[layerName][side]);
    const t0 = performance.now();
    const denseBelowM = layerName === 'scrub' ? (scrubCaps?.alder_dense_max_m?.value ?? Infinity) : Infinity;
    const plants = scatter({ layers, layerName, settings: layerSettings, salt, heightAt, models, denseBelowM });
    console.info(`${layerName}: placed in ${Math.round(performance.now() - t0)} ms`);
    const trackRules = layers.sides.map((side) => layers.rules[layerName][side]);
    return { layerName, layerSettings, plants, steps, presence: 'maps',
      uniforms: createLayerUniforms(steps, trackRules, { growYears: settings.assumedGrowYears, skyLight }) };
  });
  if (climb) {
    layerInputs.push({ layerName: 'climb', layerSettings: settings.trees, plants: climb.plants, steps: null, presence: 'climb',
      uniforms: createClimbUniforms({ growYears: climb.growYears, skyLight }) });
  }

  for (const { layerName, layerSettings, plants, steps, presence, uniforms } of layerInputs) {
    const species = Object.keys(plants).filter((name) => plants[name].x.length).map((name) => {
      const list = plants[name];
      const bands = bandsFor(models[name], layerSettings);
      const far = farMeshes(models[name], list, uniforms, layers.grids.core, bands[bands.length - 1], heightAt, makeMaterial, presence);
      for (const mesh of far) { mesh.name = `${layerName}_${name}_far`; group.add(mesh); }
      // Close bands, with the stretch of distance their plants are looked up in. Padded by the rebuild step, since
      // the camera moves that far between lookups.
      const near = bands.slice(0, -1).map((band) => ({
        name: band.name,
        from: Math.max(0, band.in[0] - REBUILD_STEP_M),
        to: band.out[1] + REBUILD_STEP_M,
        slots: nearMeshes(band, uniforms, group, makeMaterial, presence),
      }));
      return { name, list, far, bins: binPlants(list, layers.grids.core), near };
    });
    layerSet.push({ layerName, uniforms, species, steps, presence });
  }

  // The close models are rebuilt when the clock passes into a new year (plants start and stop growing then), or the
  // camera moves far enough.
  let lastBuiltKey = '';

  // Refill each close band with the plants in its stretch of distance from the camera.
  const lastBuilt = new THREE.Vector3(Infinity, 0, 0);
  const grid = layers.grids.core;
  // Which plants of a layer can be drawn now or within the coming year, as a test on plant i: for the maps, the
  // plant has some size this year or next (vegetation-layers.js, presence, the shader's rule); for the young trees,
  // the chosen future allows it. Plants drawn at size 0 get no close model.
  function wantedTest(layer, year, futureBit) {
    if (layer.presence === 'climb') return (list, i) => (list.plant[PLANT_NUMBERS * i + 1] & futureBit) !== 0;
    const next = Math.floor(year) + 1;
    return (list, i) => {
      const numbers = plantNumbers(list, i);
      return layers.presence(layer.layerName, numbers, year) > 0 || layers.presence(layer.layerName, numbers, next) > 0;
    };
  }

  function rebuildNear(camera, year, futureBit) {
    const c = camera.position;
    for (const layer of layerSet) {
      const wanted = wantedTest(layer, year, futureBit);
      for (const sp of layer.species) {
        const { list, bins, near } = sp;
        const reach = Math.max(...near.map((band) => band.to));
        const picked = near.map((band) => band.slots.map(() => [])); // [band][variant] -> plant indices
        // Too high above the ground for any close model: skip the search.
        if (c.y - heightAt(c.x, c.z) < reach) {
          const b0x = Math.max(0, Math.floor((c.x - reach - grid.x_min_m_from_pass) / BIN_M));
          const b1x = Math.min(bins.n - 1, Math.floor((c.x + reach - grid.x_min_m_from_pass) / BIN_M));
          const b0z = Math.max(0, Math.floor((c.z - reach + grid.y_max_m_from_pass) / BIN_M));
          const b1z = Math.min(bins.n - 1, Math.floor((c.z + reach + grid.y_max_m_from_pass) / BIN_M));
          for (let bz = b0z; bz <= b1z; bz++) {
            for (let bx = b0x; bx <= b1x; bx++) {
              const b = bz * bins.n + bx;
              for (let k = bins.starts[b]; k < bins.starts[b + 1]; k++) {
                const i = bins.order[k];
                const dx = list.x[i] - c.x, dy = list.y[i] - c.y, dz = list.z[i] - c.z;
                const d2 = dx * dx + dy * dy + dz * dz;
                if (d2 >= reach * reach) continue;
                if (!wanted(list, i)) continue; // not in any map in play, or not on the chosen future
                near.forEach((band, n) => {
                  if (d2 < band.from * band.from || d2 >= band.to * band.to) return;
                  picked[n][list.variant[i] % band.slots.length].push(i); // LOD1 may have fewer variants
                });
              }
            }
          }
        }
        near.forEach((band, n) => band.slots.forEach((slot, v) => fillSlot(slot, list, picked[n][v])));
      }
    }
    lastBuilt.copy(c);
  }

  function fillSlot(slot, list, indices) {
    slot.grow(indices.length);
    indices.forEach((i, j) => {
      plantMatrix(list, i).toArray(slot.matrices.array, j * 16);
      slot.plants.array.set(plantNumbers(list, i), j * PLANT_NUMBERS);
    });
    slot.matrices.needsUpdate = true;
    slot.plants.needsUpdate = true;
    for (const m of slot.meshes) m.count = indices.length;
  }

  return {
    group,
    // Call every frame with the clock's year (a fraction is fine), the camera, and the chosen future's bit for the
    // young trees (climb.futureBit: 0 before today or with no future chosen).
    update(year, camera, futureBit = 0) {
      for (const layer of layerSet) {
        layer.uniforms.uYear.value = year;
        if (layer.uniforms.uFuture) layer.uniforms.uFuture.value = futureBit;
      }
      const yearKey = `${Math.floor(year)}|${futureBit}`;
      if (yearKey !== lastBuiltKey || camera.position.distanceTo(lastBuilt) > REBUILD_STEP_M) {
        lastBuiltKey = yearKey;
        rebuildNear(camera, year, futureBit);
      }
    },
    // Instance counts, for the ?fps readout and the README: every plant, and how many are in each close band.
    counts() {
      const result = {};
      for (const layer of layerSet) {
        for (const sp of layer.species) {
          const close = {};
          for (const band of sp.near) close[band.name] = band.slots.reduce((s, slot) => s + (slot.meshes[0]?.count ?? 0), 0);
          // The climb layer reads as "young" in the readout: the words on screen call them young trees.
          result[layer.layerName === 'climb' ? `young ${sp.name}` : sp.name] = { all: sp.list.x.length, close };
        }
      }
      return result;
    },
  };
}
