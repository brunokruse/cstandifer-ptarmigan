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

// Adds the habitat band tint to a material.
// Three.js builds each material's shader from named pieces ("chunks"). This code adds a few lines after three of
// them: the vertex shader passes each point's real height in metres (vHeight) to the fragment shader, which then
// mixes amber into the photo colour where vHeight is inside the band, plus a darker line at the band's bottom.
// The band edges are softened over 2 m so they don't look ruled. A band value of -1 means "no band": draw nothing.
// All meshes share the same band object, so one setBand call repaints every level at once.
// bandOpacity fades the whole tint: hidden close behind the bird, shown when zoomed out (Caitlin, 2026-11-29).
function addBandTint(material, band) {
  material.onBeforeCompile = (shader) => {
    shader.uniforms.bandLow = band.low;
    shader.uniforms.bandHigh = band.high;
    shader.uniforms.bandColor = { value: BAND_COLOR };
    shader.uniforms.bandOpacity = band.opacity;
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nvarying float vHeight;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvHeight = (modelMatrix * vec4(transformed, 1.0)).y;');
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', '#include <common>\nvarying float vHeight;\nuniform float bandLow;\nuniform float bandHigh;\nuniform vec3 bandColor;\nuniform float bandOpacity;')
      .replace('#include <map_fragment>', `#include <map_fragment>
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
  gltf.scene.traverse((o) => {
    if (o.isMesh) addBandTint(o.material, band);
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
