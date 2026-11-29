// The real Col de Balme ground, built in Blender from IGN, swisstopo and Copernicus data
// (world/source/terrain/README.md). Scene units are metres. The origin is the Col de Balme pass marker.
// x runs east, y is real height above sea level, z runs south (so north is -z).
//
// Two files come from world/exports/:
//   terrain.glb       what you see: three meshes (near, core, far) with the aerial photo
//   terrain_heights/  what the bird walks on: the same ground as height grids, read without raycasting

import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';

const DRACO_DECODER = 'https://cdn.jsdelivr.net/npm/three@0.160.0/examples/jsm/libs/draco/gltf/';

// Treeline tint. A look choice, not data: dark forest green below the year's treeline, with a ragged edge.
// Drawn only on the near and core levels, where today's forest was painted neutral (docs/decisions.md,
// 2026-11-29, option 1). It fades out over the last few hundred metres before the core level's edge, so it never
// stops along a ruled line where the far level (which still shows today's photo) takes over.
const FOREST_COLOR = new THREE.Color('#2f4a2b');
const FOREST_STRENGTH = 0.6;
const TREELINE_LEVELS = ['terrain_near', 'terrain_core'];
const TREELINE_EDGE_FADE_M = 600; // fade width at the core edge, metres (a look choice)
// Ragged edge, a look choice: the drawn treeline wanders by up to about 25 m (18 + 7) across the slope,
// in two gentle waves, and blends from 12 m below the value to 6 m above it.

// Habitat band tint. A look choice, not data: amber over the band, a darker line at its bottom.
const BAND_COLOR = new THREE.Color('#e0a23a');
const BAND_STRENGTH = 0.22;
const BAND_LINE_M = 3;

async function fetchOk(url) {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`Could not load ${url} (${response.status})`);
  return response;
}

async function loadGrid(baseUrl, grid) {
  const buffer = await (await fetchOk(`${baseUrl}/${grid.file}`)).arrayBuffer();
  if (buffer.byteLength !== grid.cells * grid.cells * 2) throw new Error(`${grid.file} is the wrong size`);
  return { ...grid, values: new Uint16Array(buffer) };
}

// Height in metres at a grid point, or null when (east, north) is outside this grid.
// Each stored value sits at the centre of its cell (hence the - 0.5). Heights are stored as whole numbers from
// 0 to 65535 spread between the grid's min_m and max_m (see terrain_heights/info.json).
// The height is blended from the four nearest values, so the bird moves smoothly between them.
function sample(grid, east, north) {
  const col = (east - grid.x_min_m) / grid.cell_m - 0.5;
  const row = (grid.y_max_m - north) / grid.cell_m - 0.5;
  const n = grid.cells;
  if (col < 0 || row < 0 || col >= n - 1 || row >= n - 1) return null;
  const c0 = Math.floor(col);
  const r0 = Math.floor(row);
  const fc = col - c0;
  const fr = row - r0;
  const v = (r, c) => grid.values[r * n + c];
  const top = v(r0, c0) * (1 - fc) + v(r0, c0 + 1) * fc;
  const bottom = v(r0 + 1, c0) * (1 - fc) + v(r0 + 1, c0 + 1) * fc;
  const raw = top * (1 - fr) + bottom * fr;
  return grid.min_m + (raw / 65535) * (grid.max_m - grid.min_m);
}

// Adds the year tints to a material: the habitat band everywhere, and the treeline on the near and core levels.
// Three.js builds each material's shader from named pieces ("chunks"). This code adds a few lines after three of
// them: the vertex shader passes each point's real height in metres (vHeight) to the fragment shader, which then
// mixes amber into the photo colour where vHeight is inside the band, plus a darker line at the band's bottom.
// The band edges are softened over 2 m so they don't look ruled. A band value of -1 means "no band": draw nothing.
// All meshes share the same band object, so one setBand call repaints every level at once.
// bandOpacity fades the whole tint: hidden close behind the bird, shown when zoomed out (Caitlin, 2026-11-29).
function addYearTints(material, band, treeline, drawTreeline, coreBox) {
  // Three.js reuses one compiled shader for materials whose setup code reads the same. Give the levels with and
  // without the treeline their own keys, or the far level would get the forest tint too (gate 3 check).
  material.customProgramCacheKey = () => (drawTreeline ? 'year-tints-treeline' : 'year-tints');
  material.onBeforeCompile = (shader) => {
    shader.uniforms.treeline = treeline;
    shader.uniforms.forestColor = { value: FOREST_COLOR };
    shader.uniforms.coreBox = { value: new THREE.Vector4(coreBox.minX, coreBox.maxX, coreBox.minZ, coreBox.maxZ) };
    shader.uniforms.bandLow = band.low;
    shader.uniforms.bandHigh = band.high;
    shader.uniforms.bandColor = { value: BAND_COLOR };
    shader.uniforms.bandOpacity = band.opacity;
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nvarying float vHeight;\nvarying vec2 vGround;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvec4 worldPos = modelMatrix * vec4(transformed, 1.0);\nvHeight = worldPos.y;\nvGround = worldPos.xz;');
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', '#include <common>\nvarying float vHeight;\nuniform float bandLow;\nuniform float bandHigh;\nuniform vec3 bandColor;\nuniform float bandOpacity;\nvarying vec2 vGround;\nuniform float treeline;\nuniform vec3 forestColor;\nuniform vec4 coreBox;')
      .replace('#include <map_fragment>', `#include <map_fragment>
        ${drawTreeline ? `
        if (treeline > 0.0) {
          // Ragged edge: the treeline wanders up and down by about 25 m across the slope.
          float wander = 18.0 * sin(vGround.x * 0.011) * cos(vGround.y * 0.013) + 7.0 * sin(vGround.x * 0.047 + vGround.y * 0.031);
          float forest = 1.0 - smoothstep(treeline + wander - 12.0, treeline + wander + 6.0, vHeight);
          float edgeDistance = min(min(vGround.x - coreBox.x, coreBox.y - vGround.x), min(vGround.y - coreBox.z, coreBox.w - vGround.y));
          forest *= smoothstep(0.0, ${TREELINE_EDGE_FADE_M.toFixed(1)}, edgeDistance);
          diffuseColor.rgb = mix(diffuseColor.rgb, forestColor, forest * ${FOREST_STRENGTH.toFixed(2)});
        }` : ''}
        if (bandLow > 0.0 && bandHigh > bandLow && bandOpacity > 0.0) {
          float inside = smoothstep(bandLow - 2.0, bandLow + 2.0, vHeight) * (1.0 - smoothstep(bandHigh - 2.0, bandHigh + 2.0, vHeight));
          diffuseColor.rgb = mix(diffuseColor.rgb, bandColor, inside * ${BAND_STRENGTH.toFixed(2)} * bandOpacity);
          float line = 1.0 - smoothstep(0.0, ${BAND_LINE_M.toFixed(1)}, abs(vHeight - bandLow));
          diffuseColor.rgb = mix(diffuseColor.rgb, bandColor * 0.7, line * 0.8 * bandOpacity);
        }`);
  };
  material.needsUpdate = true;
}

export async function loadTerrain({ glbUrl, heightsUrl, edgeMargin }) {
  const info = await (await fetchOk(`${heightsUrl}/info.json`)).json();
  const grids = await Promise.all(info.grids.map((g) => loadGrid(heightsUrl, g)));

  const draco = new DRACOLoader().setDecoderPath(DRACO_DECODER);
  const gltf = await new GLTFLoader().setDRACOLoader(draco).loadAsync(glbUrl);

  const band = { low: { value: -1 }, high: { value: -1 }, opacity: { value: 0 } };
  const treeline = { value: -1 };
  const coreGrid = info.grids.find((g) => g.name.startsWith('core'));
  const coreBox = {
    minX: coreGrid.x_min_m, maxX: coreGrid.x_min_m + coreGrid.cells * coreGrid.cell_m,
    minZ: -coreGrid.y_max_m, maxZ: -(coreGrid.y_max_m - coreGrid.cells * coreGrid.cell_m),
  };
  gltf.scene.traverse((o) => {
    if (o.isMesh) addYearTints(o.material, band, treeline, TREELINE_LEVELS.includes(o.name), coreBox);
  });

  // The finest grid that covers a spot wins (near, then core, then far).
  function heightAt(x, z) {
    const east = x;
    const north = -z;
    for (const grid of grids) {
      const h = sample(grid, east, north);
      if (h !== null) return h;
    }
    return 0;
  }

  // Where the bird may walk: inside the core grid, with a margin.
  const core = info.grids.find((g) => g.name.startsWith('core'));
  const margin = edgeMargin;
  const bounds = {
    minX: core.x_min_m + margin,
    maxX: core.x_min_m + core.cells * core.cell_m - margin,
    minZ: -core.y_max_m + margin,
    maxZ: -(core.y_max_m - core.cells * core.cell_m) - margin,
  };

  return {
    group: gltf.scene,
    heightAt,
    bounds,
    credits: info.credits,
    // Forest below this height in metres; null or -1 draws no forest.
    setTreeline(metres) {
      treeline.value = metres ?? -1;
    },
    // 0 hides the band, 1 shows it fully. main.js fades it in as the camera zooms out.
    setBandOpacity(amount) {
      band.opacity.value = amount;
    },
    setBand(low, high) {
      band.low.value = low ?? -1;
      band.high.value = high ?? -1;
    },
  };
}
