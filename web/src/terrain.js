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
import { NOISE_GLSL } from './ground-detail.js';

const DRACO_DECODER = 'https://cdn.jsdelivr.net/npm/three@0.160.0/examples/jsm/libs/draco/gltf/';

// Treeline tint. A look choice, not data: dark forest green below the year's treeline, with a ragged edge.
// Drawn only on the near and core levels, where today's forest was painted neutral (docs/decisions.md,
// 2026-11-29, option 1). It fades out over the last few hundred metres before the core level's edge, so it never
// stops along a ruled line where the far level (which still shows today's photo) takes over.
const FOREST_COLOR = new THREE.Color('#2f4a2b');
const FOREST_STRENGTH = 0.6;
// How strongly the rock textures' normal maps tilt the light (1 = as baked). A look choice.
const LIME_NORMAL_STRENGTH = 4.0;
// The layering's direction around Balme, for the striation and the rock fins (geology review section 13): strike
// 030, dip 80 toward 120. A guess bounded by the nearest Swiss measurements (S196) and the BRGM notes (S176).
const LAYER_STRIKE_DEG = 30;
const LAYER_DIP_DEG = 80;
const LAYER_DIP_DIR_DEG = 120;
const TREELINE_LEVELS = ['terrain_near', 'terrain_core'];
// Snow patches in the aerial photo (thread "Fix snow patches that turn to rock up close", 2026-12-05). The photo
// was flown partly in late June, so it shows more snow than the game's summer.
//   - Near the pass, patches at or above 2,300 m stay snow, also up close (Caitlin: "just above the col unless it
//     looks weird"); lower ones are painted with the colour of the ground around them.
//   - Over the wider core area, patches below 2,700 m are painted out the same way (Caitlin: "removing the white");
//     the high peaks keep their snow.
//   - Pale grey GROUND (gentle slopes, below about 2,700 m) is darkened, because the game's sunlight made it read as
//     snow from afar (Caitlin: "removing the white"). Mountain faces are left as photographed. Brightness above
//     GROUND_KNEE (sRGB, 0 to 1) rises only GROUND_SLOPE as fast, with a little warmth added; fully on colours less
//     colourful than GROUND_GREY[0], not at all above GROUND_GREY[1]. Look choices.
// The masks and fill colours come from world/source/terrain/snow_patches.py (world/exports/terrain_heights/snow_*).
const GROUND_KNEE = 0.36, GROUND_SLOPE = 0.3, GROUND_GREY = [0.10, 0.22];
const SNOW_MASK_VERSION = '2026-12-07a';
const TREELINE_EDGE_FADE_M = 600; // fade width at the core edge, metres (a look choice)
// Ragged edge, a look choice: the drawn treeline wanders by up to about 25 m (18 + 7) across the slope,
// in two gentle waves, and blends from 12 m below the value to 6 m above it.

// Habitat band tint. A look choice, not data: amber over the band, a darker line at its bottom.
const BAND_COLOR = new THREE.Color('#e0a23a');
const BAND_STRENGTH = 0.22;
const BAND_LINE_M = 3;

// Close-range turf, a look choice: within about 60 m of the camera (a bit past the 3D grass) the photo gets a fine mottle of darker turf, moss
// and a little bare soil, plus small bumps that catch the light, so the ground under the 3D grass is not a smooth
// smear. Made from noise in the shader, no texture files (PBR close-ground test, 2026-12-01). Fades out with distance.
const TURF_RANGE_M = 60;

// The rock-ledge height offset (outcrop_ledges_near_2m.png and .json): a function giving metres to add at (x, z),
// blended between 2 m cells. Returns null if the files are missing, so the scene still works without ledges.
async function loadLedges(heightsUrl) {
  try {
    const info = await (await fetchOk(`${heightsUrl}/outcrop_ledges_near_2m.json`)).json();
    const image = new Image();
    image.src = `${heightsUrl}/${info.file}`;
    await image.decode();
    const n = image.width;
    const canvas = document.createElement('canvas');
    canvas.width = canvas.height = n;
    const ctx = canvas.getContext('2d', { willReadFrequently: true });
    ctx.drawImage(image, 0, 0);
    const rgba = ctx.getImageData(0, 0, n, n).data;
    const scale = Number(info.encoding.match(/\* ([0-9.]+)$/)[1]);
    const off = new Float32Array(n * n);
    for (let i = 0; i < off.length; i++) off[i] = (rgba[i * 4] / 255 - 0.5) * 2 * scale;
    // Cell (row, col) covers x from -1250 + 2 col, z from -1000 + 2 row (north is -z); values sit at cell centres.
    return (x, z) => {
      const c = (x + 1250) / 2 - 0.5, r = (z + 1000) / 2 - 0.5;
      if (c < 0 || r < 0 || c >= n - 1 || r >= n - 1) return 0;
      const c0 = Math.floor(c), r0 = Math.floor(r), fc = c - c0, fr = r - r0;
      const at = (rr, cc) => off[rr * n + cc];
      const v = (at(r0, c0) * (1 - fc) + at(r0, c0 + 1) * fc) * (1 - fr) + (at(r0 + 1, c0) * (1 - fc) + at(r0 + 1, c0 + 1) * fc) * fr;
      return Math.abs(v) < 0.02 ? 0 : v;
    };
  } catch (e) {
    console.warn('No rock ledges:', e.message);
    return null;
  }
}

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

// Heights read straight from a drawn terrain level, so the bird, the camera and the close grass and stones sit on
// exactly the ground you see. The height grids above are finer (1 m near) than the drawn meshes (2 m near, 10 m core),
// so on steep or rough ground the two can differ by more than a metre; grass then floated or sank, and the camera
// could slip under a slope (Caitlin's screenshot, 2026-12-01). Each level is a regular lattice of points (Draco
// compression moves them by a centimetre or two), split into two triangles per square; this finds which diagonal the
// mesh uses by testing both against real triangles. Returns null where the level has no ground (the core's hole).
function meshSampler(mesh) {
  const pos = mesh.geometry.attributes.position;
  const index = mesh.geometry.index;
  if (!index) return null;
  mesh.updateWorldMatrix(true, false);
  const e = mesh.matrixWorld.elements;
  const world = (i) => [
    e[0] * pos.getX(i) + e[4] * pos.getY(i) + e[8] * pos.getZ(i) + e[12],
    e[1] * pos.getX(i) + e[5] * pos.getY(i) + e[9] * pos.getZ(i) + e[13],
    e[2] * pos.getX(i) + e[6] * pos.getY(i) + e[10] * pos.getZ(i) + e[14],
  ];
  const xs = new Set(), zs = new Set();
  let minX = Infinity, maxX = -Infinity, minZ = Infinity, maxZ = -Infinity;
  for (let i = 0; i < pos.count; i++) {
    const [x, , z] = world(i);
    xs.add(Math.round(x * 10)); zs.add(Math.round(z * 10));
    minX = Math.min(minX, x); maxX = Math.max(maxX, x); minZ = Math.min(minZ, z); maxZ = Math.max(maxZ, z);
  }
  const nx = xs.size, nz = zs.size;
  const dx = (maxX - minX) / (nx - 1), dz = (maxZ - minZ) / (nz - 1);
  const h = new Float32Array(nx * nz).fill(NaN);
  for (let i = 0; i < pos.count; i++) {
    const [x, y, z] = world(i);
    h[Math.round((z - minZ) / dz) * nx + Math.round((x - minX) / dx)] = y;
  }
  // diagonal 0 joins the square's (low x, low z) and (high x, high z) corners; diagonal 1 joins the other two.
  function at(x, z, diagonal) {
    const fx = (x - minX) / dx, fz = (z - minZ) / dz;
    if (fx < 0 || fz < 0 || fx > nx - 1 || fz > nz - 1) return null;
    const i = Math.min(Math.floor(fx), nx - 2), j = Math.min(Math.floor(fz), nz - 2);
    const u = fx - i, v = fz - j;
    // Corner heights: h10 is one step along x, h01 one step along z.
    const h00 = h[j * nx + i], h10 = h[j * nx + i + 1], h01 = h[(j + 1) * nx + i], h11 = h[(j + 1) * nx + i + 1];
    let y;
    if (diagonal === 0) {
      y = u >= v ? h00 + u * (h10 - h00) + v * (h11 - h10) : h00 + v * (h01 - h00) + u * (h11 - h01);
    } else {
      y = u + v <= 1 ? h00 + u * (h10 - h00) + v * (h01 - h00) : h11 + (1 - u) * (h01 - h11) + (1 - v) * (h10 - h11);
    }
    return Number.isNaN(y) ? null : y;
  }
  // Test both diagonals at the centres of real triangles; keep the one that matches.
  const err = [0, 0];
  for (let t = 0; t < Math.min(index.count, 3 * 400); t += 3) {
    const a = world(index.getX(t)), b = world(index.getX(t + 1)), c = world(index.getX(t + 2));
    const cx = (a[0] + b[0] + c[0]) / 3, cy = (a[1] + b[1] + c[1]) / 3, cz = (a[2] + b[2] + c[2]) / 3;
    for (const d of [0, 1]) { const y = at(cx, cz, d); if (y !== null) err[d] += Math.abs(y - cy); }
  }
  const diagonal = err[0] <= err[1] ? 0 : 1;
  return (x, z) => at(x, z, diagonal);
}

// Adds the year tints to a material: the habitat band everywhere, and the treeline on the near and core levels.
// Three.js builds each material's shader from named pieces ("chunks"). This code adds a few lines after three of
// them: the vertex shader passes each point's real height in metres (vHeight) to the fragment shader, which then
// mixes amber into the photo colour where vHeight is inside the band, plus a darker line at the band's bottom.
// The band edges are softened over 2 m so they don't look ruled. A band value of -1 means "no band": draw nothing.
// All meshes share the same band object, so one setBand call repaints every level at once.
// bandOpacity fades the whole tint: hidden close behind the bird, shown when zoomed out (Caitlin, 2026-11-29).
function addYearTints(material, band, treeline, drawTreeline, coreBox, stony) {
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
    shader.uniforms.stonyMap = stony.map;
    shader.uniforms.stonyOn = stony.on;
    for (let i = 0; i < 3; i++) {
      shader.uniforms[`rockColor${i}`] = stony.rockColor[i];
      shader.uniforms[`rockNormal${i}`] = stony.rockNormal[i];
    }
    shader.uniforms.layerStrike = stony.layerStrike;
    shader.uniforms.layerNormal = stony.layerNormal;
    shader.uniforms.limeOn = stony.limeOn;
    shader.uniforms.snowMap = stony.snowMap;
    shader.uniforms.snowFill = stony.snowFill;
    shader.uniforms.snowOn = stony.snowOn;
    shader.uniforms.coreSnowMap = stony.coreSnowMap;
    shader.uniforms.coreSnowFill = stony.coreSnowFill;
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nvarying float vHeight;\nvarying vec2 vGround;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvec4 worldPos = modelMatrix * vec4(transformed, 1.0);\nvHeight = worldPos.y;\nvGround = worldPos.xz;');
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', '#include <common>\n' + (drawTreeline ? NOISE_GLSL : '') + '\nvarying float vHeight;\nuniform float bandLow;\nuniform float bandHigh;\nuniform vec3 bandColor;\nuniform float bandOpacity;\nvarying vec2 vGround;\nuniform float treeline;\nuniform vec3 forestColor;\nuniform vec4 coreBox;' + (drawTreeline ? '\nuniform sampler2D stonyMap;\nuniform float stonyOn;\nuniform sampler2D rockColor0;\nuniform sampler2D rockColor1;\nuniform sampler2D rockColor2;\nuniform sampler2D rockNormal0;\nuniform sampler2D rockNormal1;\nuniform sampler2D rockNormal2;\nuniform vec3 layerStrike;\nuniform vec3 layerNormal;\nuniform float limeOn;\nuniform sampler2D snowMap;\nuniform sampler2D snowFill;\nuniform float snowOn;\nuniform sampler2D coreSnowMap;\nuniform sampler2D coreSnowFill;' : ''))
      .replace('#include <map_fragment>', `#include <map_fragment>
        ${drawTreeline ? `
        // Snow patches (see SNOW_MASK_VERSION): near the pass the kept snow (snowKeep) and the painted-out lower
        // patches; outside the near area, the painted-out patches of the core level.
        float snowKeep = 0.0;
        if (snowOn > 0.5) {
          vec2 fuv = (vGround + vec2(1250.0, 1000.0)) / 2500.0;
          vec2 cuv = (vGround + vec2(4000.0, 2000.0)) / 8000.0;
          vec3 sm = vec3(0.0);
          vec3 fillCol = vec3(0.0);
          if (all(greaterThan(fuv, vec2(0.0))) && all(lessThan(fuv, vec2(1.0)))) {
            sm = texture2D(snowMap, fuv).rgb;
            fillCol = texture2D(snowFill, fuv).rgb;
          } else if (all(greaterThan(cuv, vec2(0.0))) && all(lessThan(cuv, vec2(1.0)))) {
            sm = vec3(0.0, texture2D(coreSnowMap, cuv).gb);
            fillCol = texture2D(coreSnowFill, cuv).rgb;
          }
          snowKeep = sm.r;
          // Painted-out snow patches (green = how much), before the toning so the fill is darkened like its ground.
          diffuseColor.rgb = mix(diffuseColor.rgb, fillCol, sm.g);
          // Pale ground darkened (blue = where), at the photo's full detail.
          vec3 sRgb = pow(max(diffuseColor.rgb, vec3(0.0)), vec3(1.0 / 2.2));
          float L = dot(sRgb, vec3(0.3, 0.59, 0.11));
          float S = max(max(sRgb.r, sRgb.g), sRgb.b) - min(min(sRgb.r, sRgb.g), sRgb.b);
          float newL = L > ${GROUND_KNEE.toFixed(3)} ? ${GROUND_KNEE.toFixed(3)} + (L - ${GROUND_KNEE.toFixed(3)}) * ${GROUND_SLOPE.toFixed(3)} : L;
          float toneW = sm.b * (1.0 - smoothstep(${GROUND_GREY[0].toFixed(3)}, ${GROUND_GREY[1].toFixed(3)}, S)) * smoothstep(${GROUND_KNEE.toFixed(3)}, ${(GROUND_KNEE + 0.06).toFixed(3)}, L);
          vec3 toned = pow(sRgb * (newL / max(L, 1e-3)) * vec3(1.04, 1.0, 0.92), vec3(2.2));
          diffuseColor.rgb = mix(diffuseColor.rgb, toned, toneW);
        }
        // Close-range turf (see TURF_RANGE_M).
        float turfNear = 1.0 - smoothstep(${(TURF_RANGE_M * 0.5).toFixed(1)}, ${TURF_RANGE_M.toFixed(1)}, distance(cameraPosition.xz, vGround));
        float turfH = 0.0;
        float stoneHm = 0.0;   // relief of the stony ground in metres (normals), see below
        vec3 limeN = vec3(0.0, 1.0, 0.0); float limeNAmt = 0.0; float limeRoughV = 1.0; // limestone normal map, below
        if (turfNear > 0.0) {
          vec3 tp = vec3(vGround.x, 0.0, vGround.y);
          float patchy = gdFbm(tp * 0.7);
          float fine = gdNoise(tp * 9.0);
          // Scree and rock from the ground-type map (web/src/ground-types.js). Edges wander with noise so they stay
          // natural, not squared off. The map also gives how much is bedrock and how pale the rock is.
          float stony = 0.0, bedrock = 0.0, rockLight = 0.5, limestone = 0.0;
          if (stonyOn > 0.5) {
            vec2 suv = (vGround + vec2(1250.0, 1000.0)) / 2500.0;
            suv += (vec2(gdNoise(vec3(vGround * 0.08, 1.0)), gdNoise(vec3(vGround * 0.08, 7.0))) - 0.5) * (6.0 / 2500.0);
            if (all(greaterThan(suv, vec2(0.0))) && all(lessThan(suv, vec2(1.0)))) {
              vec4 gt = texture2D(stonyMap, suv);
              stony = gt.r; bedrock = gt.g; rockLight = gt.b; limestone = gt.a;
            }
            stony = smoothstep(0.15, 0.75, stony + (gdNoise(tp * 0.4) - 0.5) * 0.3);
          }
          stony *= 1.0 - snowKeep; // kept snow stays snow up close
          float greenish = clamp((diffuseColor.g - max(diffuseColor.r, diffuseColor.b)) * 12.0 + 0.4, 0.0, 1.0) * (1.0 - stony) * (1.0 - snowKeep);
          // Dark turf under the grass, as in Caitlin's look tests: deeper and greener than the pale photo.
          vec3 turf = diffuseColor.rgb * vec3(0.55, 0.68, 0.42);
          vec3 soil = vec3(0.16, 0.12, 0.08);
          vec3 c = mix(diffuseColor.rgb, turf, greenish * (0.55 + 0.45 * smoothstep(0.3, 0.7, patchy)));
          c = mix(c, soil, greenish * smoothstep(0.78, 0.9, patchy) * 0.35);
          c *= 0.88 + 0.24 * fine;
          // Beyond the 3D blades (which thin out from about 12 to 30 m from the bird, ground-detail.js), the ground
          // takes on the colour of grass tops with fine streaks of green and straw, so there is no visible edge
          // where the blades end. Colours from the grass blades (GRASS_COLOURS there), a look choice.
          float bladesGone = smoothstep(10.0, 30.0, distance(cameraPosition.xz, vGround));
          float streak = gdNoise(vec3(vGround.x * 22.0, 0.0, vGround.y * 5.0)) * 0.6 + gdNoise(tp * 30.0) * 0.4;
          vec3 grassTop = mix(vec3(0.20, 0.27, 0.03), vec3(0.42, 0.36, 0.09), smoothstep(0.35, 0.75, streak));
          c = mix(c, grassTop * (0.8 + 0.3 * patchy), greenish * bladesGone * 0.65);
          if (stony > 0.01) {
            // Loose gravel and grit: the ground under the 3D stones (ground-detail.js), with no outlines (Caitlin,
            // 2026-12-01, chose "gravel + packed 3D stones" over drawn stone cells, which read as paving). Lumps and
            // pebbles at several sizes, darker in the hollows, matte. Colour by rock: dark brown schist to pale granite
            // grit (review 11c). The bigger stones are real 3D shapes on top, so this layer stays quiet.
            float lumps = gdFbm3(tp * 3.0);
            // Fine layers sampled on turned, stretched axes so their grid does not line up into a visible repeating
            // pattern (the gravel showed worm-like squiggles).
            vec3 tq = vec3(tp.x * 0.79 - tp.z * 0.61, 3.7, tp.x * 0.61 + tp.z * 0.79);
            float mid = gdNoise(tq * vec3(12.0, 1.0, 9.0));
            float pebble = smoothstep(0.55, 0.7, gdNoise(tq.zyx * vec3(45.0, 1.0, 38.0) + 7.0));
            float grain = gdNoise(tp * 130.0);
            vec3 gravel = mix(vec3(0.10, 0.085, 0.07), vec3(0.29, 0.27, 0.23), rockLight) * (0.7 + 0.5 * mid) * (0.85 + 0.3 * grain);
            gravel *= mix(1.0, 0.75 + 0.6 * gdNoise(floor(tp * 45.0) + 0.5), pebble);
            gravel *= 0.65 + 0.45 * smoothstep(0.25, 0.75, lumps); // hollows in shade
            // Bedrock: rough rock with no drawn cracks (Caitlin, 2026-12-02: a crack only belongs where the shape
            // really separates, which a flat ground can't show). Noise seams drew worm squiggles; straight painted
            // joints looked unnatural too.
            vec3 lp = vec3(vGround.x, vHeight, vGround.y);
            float crack = 0.0;
            float face = gdFbm3(tp * 1.5);
            vec3 ledge = mix(vec3(0.14, 0.12, 0.10), vec3(0.36, 0.34, 0.30), rockLight) * (0.75 + 0.5 * face) * (0.85 + 0.3 * grain);
            float bed = smoothstep(0.3, 0.7, bedrock + (gdNoise(tp * 0.2 + 3.0) - 0.5) * 0.4);
            // Steep rock faces are bare rock; the flatter parts keep the mix of rock, gravel and turf.
            float faceSteep = 1.0 - abs(normalize(cross(dFdx(lp), dFdy(lp))).y);
            bed = max(bed, smoothstep(0.35, 0.6, faceSteep) * smoothstep(0.1, 0.4, bedrock));
            // Striated rock (Blender textures, world/source/rocks/textures/make_striation.py), one per rock type:
            // limestone, schist, and sheared granite and gneiss. The layering in the texture is laid along the real
            // layer planes (strike and dip, geology review section 13), like a solid block cut by the ground: wherever
            // the ground meets the layers, the stripes run the way the real layers run. Where the ground lies along the
            // layers themselves, a second projection across them is used. One tile per 3 m.
            float limeAmt = 0.0;
            float limeShade = 1.0;
            if (limeOn > 0.5 && bed > 0.01) {
              vec3 gn = normalize(cross(dFdx(lp), dFdy(lp)));
              gn *= sign(dot(gn, cameraPosition - lp));
              vec3 dipV = cross(layerNormal, layerStrike);
              float onLayer = pow(abs(dot(gn, layerNormal)), 4.0);
              vec2 uvA = vec2(dot(lp, layerStrike), dot(lp, layerNormal)) / 3.0;
              vec2 uvB = vec2(dot(lp, layerStrike), dot(lp, dipV)) / 3.0;
              // One rock type per pixel (the one the maps say is there), so only two texture lookups per map.
              vec3 rcA, rcB, tnA, tnB;
              if (limestone > 0.5) {
                rcA = texture2D(rockColor0, uvA).rgb; rcB = texture2D(rockColor0, uvB).rgb;
                tnA = texture2D(rockNormal0, uvA).xyz; tnB = texture2D(rockNormal0, uvB).xyz;
              } else if (rockLight < 0.45) {
                rcA = texture2D(rockColor1, uvA).rgb; rcB = texture2D(rockColor1, uvB).rgb;
                tnA = texture2D(rockNormal1, uvA).xyz; tnB = texture2D(rockNormal1, uvB).xyz;
              } else {
                rcA = texture2D(rockColor2, uvA).rgb; rcB = texture2D(rockColor2, uvB).rgb;
                tnA = texture2D(rockNormal2, uvA).xyz; tnB = texture2D(rockNormal2, uvB).xyz;
              }
              vec3 rockCol = mix(rcA, rcB, onLayer);
              // Darker weathered patches, so the bands are not one continuous sheet.
              rockCol *= 1.0 - 0.3 * smoothstep(0.55, 0.75, gdNoise(tp * 0.6 + 21.0));
              limeAmt = bed;
              ledge = mix(ledge, rockCol, limeAmt);
              limeShade = clamp(dot(rockCol, vec3(0.3, 0.59, 0.11)) * 3.0, 0.0, 1.0);
              // Normal maps, in a frame of the strike (texture across) and the layer normal (texture up), laid onto the
              // ground's surface, so the layers catch the sun. LIME_NORMAL_STRENGTH sets how strongly (a look).
              vec3 ns = vec3(${LIME_NORMAL_STRENGTH.toFixed(1)}, ${LIME_NORMAL_STRENGTH.toFixed(1)}, 1.0);
              vec3 tA = (tnA * 2.0 - 1.0) * ns;
              vec3 tB = (tnB * 2.0 - 1.0) * ns;
              vec3 T = normalize(layerStrike - gn * dot(gn, layerStrike) + 1e-4);
              vec3 B = cross(gn, T);
              vec3 nA = normalize(T * tA.x + B * sign(dot(B, layerNormal) + 1e-4) * tA.y + gn * tA.z);
              vec3 nB = normalize(T * tB.x + B * sign(dot(B, dipV) + 1e-4) * tB.y + gn * tB.z);
              limeN = normalize(mix(nA, nB, onLayer));
              limeNAmt = limeAmt * turfNear;
            }
            ledge *= 1.0 - 0.7 * crack;
            // Break the rock up: patches of gravel and of turf in the flatter hollows, a few metres across, so the
            // striation runs in pieces rather than one sheet (Caitlin's references: rock showing through turf).
            float flatish = 1.0 - smoothstep(0.35, 0.6, faceSteep);
            float gravP = smoothstep(0.6, 0.7, gdNoise(tp * 0.45 + 31.0)) * flatish;
            float turfP = smoothstep(0.62, 0.72, gdFbm3(tp * 0.3 + 5.0)) * flatish;
            bed *= 1.0 - 0.85 * gravP;
            stony *= 1.0 - 0.75 * turfP * bed;
            limeNAmt *= (1.0 - 0.85 * gravP) * (1.0 - 0.75 * turfP);
            vec3 rockGround = mix(gravel, ledge, bed);
            // Keep a little of the photo's own light and shade, so the stony ground still sits in the real view.
            float lum = dot(diffuseColor.rgb, vec3(0.3, 0.59, 0.11));
            rockGround *= mix(1.0, clamp(lum / 0.18, 0.6, 1.4), 0.35);
            c = mix(c, rockGround, stony * 0.92);
            // Relief in metres for the surface normals: lumps, pebbles and grain; on bedrock, faces rising from cracks.
            float gravelM = lumps * 0.05 + mid * 0.006 + pebble * 0.003 + grain * 0.002;
            float ledgeM = mix((1.0 - crack) * 0.06 + face * 0.08 + grain * 0.003, limeShade * 0.02, limeAmt);
            stoneHm = stony * mix(gravelM, ledgeM, bed) * smoothstep(${TURF_RANGE_M.toFixed(1)}, ${(TURF_RANGE_M * 0.4).toFixed(1)}, distance(cameraPosition.xz, vGround));
          }
          // Kept snow up close: the photo's own white with soft sun cups (shallow hollows melted into old snow), a look.
          float cups = gdNoise(tp * 1.2) * 0.6 + gdNoise(tp * 3.5) * 0.4;
          c = mix(c, diffuseColor.rgb * (0.93 + 0.09 * cups), snowKeep);
          diffuseColor.rgb = mix(diffuseColor.rgb, c, turfNear);
          // The turf bump is skipped where the ground is all stone (it would be multiplied by zero anyway).
          turfH = stony > 0.98 ? 0.0 : (gdFbm(tp * 6.0) * 0.7 + fine * 0.3) * (1.0 - stony) * (1.0 - snowKeep) * turfNear;
        }` : ''}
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
  if (drawTreeline) {
    material.onBeforeCompile = ((previous) => (shader) => {
      previous(shader);
      shader.fragmentShader = shader.fragmentShader.replace('#include <normal_fragment_begin>',
        '#include <normal_fragment_begin>\nnormal = gdBump(normal, -vViewPosition, turfH, 0.05);\nnormal = gdBump(normal, -vViewPosition, stoneHm, 1.0);\nif (limeNAmt > 0.0) normal = normalize(mix(normal, normalize((viewMatrix * vec4(limeN, 0.0)).xyz), limeNAmt));')
        .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor = clamp(roughnessFactor * limeRoughV, 0.05, 1.0);');
    })(material.onBeforeCompile);
  }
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
  // The stony-ground picture arrives later from the close ground (setStonyMap); until then the shader skips it.
  const stony = {
    map: { value: new THREE.DataTexture(new Uint8Array(1), 1, 1, THREE.RedFormat) }, on: { value: 0 },
    rockColor: [0, 1, 2].map(() => ({ value: null })), rockNormal: [0, 1, 2].map(() => ({ value: null })), limeOn: { value: 0 },
    layerStrike: { value: new THREE.Vector3() }, layerNormal: { value: new THREE.Vector3() },
    snowMap: { value: null }, snowFill: { value: null }, snowOn: { value: 0 },
    coreSnowMap: { value: null }, coreSnowFill: { value: null },
  };
  // Snow kept and low snow painted out (see SNOW_MASK_VERSION). Switched on once all four pictures have loaded.
  {
    const loader = new THREE.TextureLoader();
    const load = (file, colour) => loader.loadAsync(`${heightsUrl}/${file}?v=${SNOW_MASK_VERSION}`).then((t) => {
      t.colorSpace = colour ? THREE.SRGBColorSpace : THREE.NoColorSpace;
      t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping;
      t.anisotropy = 8;
      return t;
    });
    Promise.all([load('snow_near_1m.png', false), load('snow_fill_near_1m.jpg', true),
      load('snow_core_4m.png', false), load('snow_fill_core_4m.jpg', true)]).then(([m, f, cm, cf]) => {
      stony.snowMap.value = m; stony.snowFill.value = f; stony.coreSnowMap.value = cm; stony.coreSnowFill.value = cf;
      stony.snowOn.value = 1;
    }).catch((e) => console.warn('No snow masks:', e.message));
  }
  // The layering's direction around Balme (geology review section 13): strike azimuth and dip, in degrees, azimuths
  // clockwise from north. East is +x and north is -z in the scene.
  {
    const az = (deg) => new THREE.Vector3(Math.sin(THREE.MathUtils.degToRad(deg)), 0, -Math.cos(THREE.MathUtils.degToRad(deg)));
    const strike = az(LAYER_STRIKE_DEG);
    const dipDir = az(LAYER_DIP_DIR_DEG);
    const dip = THREE.MathUtils.degToRad(LAYER_DIP_DEG);
    const downDip = dipDir.clone().multiplyScalar(Math.cos(dip)).add(new THREE.Vector3(0, -Math.sin(dip), 0));
    stony.layerStrike.value.copy(strike);
    stony.layerNormal.value.copy(new THREE.Vector3().crossVectors(strike, downDip).normalize());
  }
  // The striated rock textures (Blender, world/exports/rocks/textures), switched on once all have loaded.
  {
    const loader = new THREE.TextureLoader();
    const base = `${heightsUrl}/../rocks/textures/`;
    // ?v= changes when the textures are rebaked, so browsers never show an old cached copy.
    const load = (file, colour) => loader.loadAsync(`${base}${file}?v=2026-12-02d`).then((t) => {
      t.wrapS = t.wrapT = THREE.RepeatWrapping;
      t.colorSpace = colour ? THREE.SRGBColorSpace : THREE.NoColorSpace;
      t.anisotropy = 8;
      return t;
    });
    const rocks = ['limestone', 'schist', 'gneiss'];
    Promise.all(rocks.flatMap((r) => [load(`${r}_basecolor.png`, true), load(`${r}_normal.png`, false)])).then((t) => {
      rocks.forEach((_, i) => { stony.rockColor[i].value = t[2 * i]; stony.rockNormal[i].value = t[2 * i + 1]; });
      stony.limeOn.value = 1;
    }).catch((e) => console.warn('No rock textures:', e.message));
  }
  gltf.scene.traverse((o) => {
    if (o.isMesh) addYearTints(o.material, band, treeline, TREELINE_LEVELS.includes(o.name), coreBox, stony);
  });

  // Rock ledges: where the map says solid rock, the near ground is stepped into ledges (outcrop_ledges.py; a look on
  // real placement, Caitlin's option A, 2026-12-01). The offset is added to the near mesh's points once, here, before
  // the height lookups are built, so the bird, camera, grass and stones all sit on the stepped ground. It fades to
  // nothing over the last 40 m of the near mesh, so it meets the core level without a crack.
  // Switched off by default: on the 2 m ground the steps folded into dark slits (Caitlin, 2026-12-01: "that looks
  // pretty bad"). Add ?ledges to the address to see them.
  const ledges = location.search.includes('ledges') ? await loadLedges(heightsUrl) : null;
  let nearMesh = null;
  gltf.scene.traverse((o) => { if (o.isMesh && o.name === 'terrain_near') nearMesh = o; });
  if (ledges && nearMesh) {
    nearMesh.updateWorldMatrix(true, false);
    const pos = nearMesh.geometry.attributes.position;
    const inv = new THREE.Matrix4().copy(nearMesh.matrixWorld).invert();
    const v = new THREE.Vector3();
    let minX = Infinity, maxX = -Infinity, minZ = Infinity, maxZ = -Infinity;
    for (let i = 0; i < pos.count; i++) {
      v.fromBufferAttribute(pos, i).applyMatrix4(nearMesh.matrixWorld);
      minX = Math.min(minX, v.x); maxX = Math.max(maxX, v.x); minZ = Math.min(minZ, v.z); maxZ = Math.max(maxZ, v.z);
    }
    for (let i = 0; i < pos.count; i++) {
      v.fromBufferAttribute(pos, i).applyMatrix4(nearMesh.matrixWorld);
      const edge = Math.min(v.x - minX, maxX - v.x, v.z - minZ, maxZ - v.z);
      const o = ledges(v.x, v.z) * THREE.MathUtils.smoothstep(edge, 0, 40);
      if (o === 0) continue;
      v.y += o;
      v.applyMatrix4(inv);
      pos.setXYZ(i, v.x, v.y, v.z);
    }
    pos.needsUpdate = true;
    nearMesh.geometry.computeVertexNormals();
    nearMesh.geometry.computeBoundingSphere();
  }

  // The drawn near and core levels, finest first (see meshSampler).
  const drawn = ['terrain_near', 'terrain_core']
    .map((name) => { let found = null; gltf.scene.traverse((o) => { if (o.isMesh && o.name === name) found = o; }); return found; })
    .filter(Boolean)
    .map(meshSampler)
    .filter(Boolean);

  // The drawn ground wins where there is one (near, then core); elsewhere the finest grid that covers a spot.
  function heightAt(x, z) {
    for (const s of drawn) {
      const h = s(x, z);
      if (h !== null) return h;
    }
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
    // The layering's direction (strike vector in the scene, dip and dip direction in degrees), for the rock fins.
    layer: { strike: stony.layerStrike.value.clone(), normal: stony.layerNormal.value.clone(), dipDeg: LAYER_DIP_DEG, dipDirDeg: LAYER_DIP_DIR_DEG },
    // Rock-ledge offset in metres at (x, z), or 0 (for the ?ground=ledges check view).
    ledgeAt: (x, z) => (ledges ? ledges(x, z) : 0),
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
    // Grey gravel under scree and rock near the pass (texture from ground-types.js stonyTexture).
    setStonyMap(texture) {
      stony.map.value = texture;
      stony.on.value = 1;
    },
    setBand(low, high) {
      band.low.value = low ?? -1;
      band.high.value = high ?? -1;
    },
  };
}
