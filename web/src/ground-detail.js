// Close-up ground around the bird: grass tufts, seed heads, wildflowers and lichen-crusted stones, drawn as real 3D
// shapes only within a few tens of metres of the bird. Farther out, the aerial photo on the terrain does the work.
//
// A LOOK, not a survey. Counts, sizes, colours and the four flowers (gentian, avens, aster, white star) follow
// Caitlin's Blender look tests (world/source/terrain/preview_near.py), not field data. The look is the same in every
// year: summer, July to early September (docs/decisions.md, 2026-11-29).
//
// Where things grow comes from real data:
//   - only on untouched ground (changes mask value 0): never on today's tracks, pads or building terraces, and never
//     where glaciers, forest or scrub were painted neutral (those come back as their own year layers);
//   - what the ground is (meadow, scree, rock, shrubs) from the land-cover maps, with natural edges
//     (web/src/ground-types.js): grass on meadow; on scree and rock the ground itself shows packed stones and
//     ledges (terrain.js) with a few wedged 3D blocks on top here, and only small green cushions in between;
//   - inside meadow, a little less grass where the aerial photo is grey, with height and on steep ground;
//   - stone colour by rock type (dark schist west of the col, light granite and gneiss to the south-east and east),
//     and lichen mostly on big stable blocks of light rock (research/reviews/geology-2026-12-01.md).
//
// The materials are PBR (MeshStandardMaterial), so they take light from the sky environment and the sun in main.js.

import * as THREE from 'three';
import { mergeVertices } from 'three/addons/utils/BufferGeometryUtils.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { hash, noise2, loadGroundTypes } from './ground-types.js';

// ---------------------------------------------------------------- settings (look choices, not data)

// Distances are measured from the bird, so turning never changes the grass (Caitlin, 2026-12-01: a centre that
// followed the camera made the grass re-render on every turn). Tiles behind the camera are skipped by the graphics
// card anyway.
const GRASS_OUTER_M = 30;    // grass out to here, then none
// How much of the full near-bird grass density is drawn at a distance d from the bird: all of it within 4 m, then
// falling smoothly, and gone by GRASS_OUTER_M. The same curve runs on the graphics card (grassKeepGLSL), so the drawn
// density is one smooth falloff around the bird. Tiles only decide which tuft shapes and how many candidates are
// built; the card then shows exactly keep(d) of the full density, so tile edges never show as density steps
// (Caitlin, 2026-12-01: "the grass still renders in blocks in the distance").
const grassKeep = (d) => (d < 4 ? 1 : 1 / (1 + ((d - 4) / 6) ** 2)) * (1 - THREE.MathUtils.smoothstep(d, GRASS_OUTER_M - 6, GRASS_OUTER_M));
const grassKeepGLSL = `float gdKeep(float d) {
  float k = d < 4.0 ? 1.0 : 1.0 / (1.0 + pow((d - 4.0) / 6.0, 2.0));
  return k * (1.0 - smoothstep(${(GRASS_OUTER_M - 6).toFixed(1)}, ${GRASS_OUTER_M.toFixed(1)}, d));
}`;
const FLOWER_M = 18;         // flowers out to here
// Bump when world/exports/rocks/fins.glb is rebuilt, so browsers fetch the new file instead of a cached one.
const ROCK_ASSET_VERSION = "2026-12-02e";
const FIN_M = 50;            // rock fins out to here (they dissolve away at the edge, like the blocks)
const FIN_TILE_M = 16;
const STONE_M = 55;          // 3D blocks out to here. Few, so they can reach far; they dissolve away, never grow
// Small packed scree stones: all of them within 7 m of the bird, thinning to none by PEBBLE_M (Caitlin, 2026-12-01,
// chose "gravel + packed 3D stones"). Each switches on or off by its own random rank; none grows.
const PEBBLE_M = 24;
const pebbleKeep = (d) => 1 - THREE.MathUtils.smoothstep(d, 7, PEBBLE_M);
const pebbleKeepGLSL = `float pebbleKeep(float d) { return 1.0 - smoothstep(7.0, ${PEBBLE_M.toFixed(1)}, d); }`;
const FADE_START = 0.4;      // from this share of their range outward, flowers shrink away (see addFade)
// Tiles are built this far beyond the edge, while still shrunk to nothing, so they are ready before you can see them.
const BUILD_AHEAD_M = 10;
// The ground near the bird is built in square tiles, a few at a time, so walking never stalls the frame.
const TILE_M = 8;            // grass and flower tiles
const STONE_TILE_M = 16;     // stone tiles
const OUTCROP_M = 250;        // bedrock outcrops out to here (big, few, and they shape the view)
const OUTCROP_TILE_M = 32;   // outcrop tiles
const SHOW_OUTCROPS = typeof location !== 'undefined' && location.search.includes('outcrops');
const BUILD_MS = 4;          // time per frame allowed for building tiles, in milliseconds
const KEEP_TILES = 400;      // finished tiles kept for walking back, before the oldest are thrown away

// Colours from preview_near.py (sRGB 0 to 255).
const GRASS_COLOURS = [[92, 122, 34], [128, 146, 44], [166, 156, 66], [200, 178, 100]];
// The sky light reaches plants at the same strength as the terrain (SKY_LIGHT_STRENGTH in main.js).
const SKY_LIGHT = 0.5;
const SEED_COLOURS = [[150, 128, 82], [186, 164, 118]];

// ---------------------------------------------------------------- small helpers

const srgb = (c) => new THREE.Color().setRGB(c[0] / 255, c[1] / 255, c[2] / 255, THREE.SRGBColorSpace);

function rng(seed) {
  let s = seed >>> 0;
  return () => {
    s = (s + 0x6d2b79f5) >>> 0;
    let t = Math.imul(s ^ (s >>> 15), 1 | s);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// Smooth value noise in 3D, for the stone shapes.
function noise3(x, y, z, seed) {
  const ix = Math.floor(x), iy = Math.floor(y), iz = Math.floor(z);
  const fx = x - ix, fy = y - iy, fz = z - iz;
  const s = (t) => t * t * (3 - 2 * t);
  const ux = s(fx), uy = s(fy), uz = s(fz);
  const h = (i, j, k) => hash(ix + i + (iy + j) * 7919, iz + k, seed);
  const l = (a, b, t) => a + (b - a) * t;
  return l(
    l(l(h(0, 0, 0), h(1, 0, 0), ux), l(h(0, 1, 0), h(1, 1, 0), ux), uy),
    l(l(h(0, 0, 1), h(1, 0, 1), ux), l(h(0, 1, 1), h(1, 1, 1), ux), uy),
    uz,
  );
}

// ---------------------------------------------------------------- shapes

// One tapered, curved blade made of `segs` quads, added to the arrays. Up is +y. Colour darkens toward the root,
// where blades shade each other (as in preview_near.py).
function addBlade(out, x0, z0, angle, height, width, bend, segs, colour) {
  const ca = Math.cos(angle), sa = Math.sin(angle);
  const base = out.pos.length / 3;
  for (let k = 0; k <= segs; k++) {
    const t = k / segs;
    const w = width * (1 - t) ** 0.8 + 0.0002;
    const lean = bend * t * t;
    const y = height * t * (1 - 0.15 * t);
    const shade = 0.45 + 0.55 * Math.min(1, y / 0.06);
    for (const side of [-1, 1]) {
      const px = side * w, pz = lean;
      out.pos.push(x0 + px * ca - pz * sa, y, z0 + px * sa + pz * ca);
      // Normals lean up, so the blades take light like the turf around them instead of flickering.
      out.nrm.push(-sa * 0.35, 0.94, ca * 0.35);
      out.col.push(colour.r * shade, colour.g * shade, colour.b * shade);
    }
  }
  for (let k = 0; k < segs; k++) {
    const a = base + 2 * k;
    out.idx.push(a, a + 1, a + 3, a, a + 3, a + 2);
  }
}

function toGeometry(out) {
  const g = new THREE.BufferGeometry();
  if (out.blade) g.setAttribute('aBlade', new THREE.Float32BufferAttribute(out.blade, 1));
  g.setAttribute('position', new THREE.Float32BufferAttribute(out.pos, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(out.nrm, 3));
  g.setAttribute('color', new THREE.Float32BufferAttribute(out.col, 3));
  g.setIndex(out.idx);
  return g;
}

const empty = () => ({ pos: [], nrm: [], col: [], idx: [] });

// A tuft of thin curved blades, 5 to 15 cm tall, like alpine turf in summer. Mostly green, some straw.
// 14 blades. Farther out the graphics card folds away blades one by one, so each tuft gets simpler with its own
// distance (not tile by tile).
function tuftGeometry(seed, blades = 14, widthMul = 1, segs = 3) {
  const r = rng(seed);
  const out = empty();
  out.blade = [];
  const colours = GRASS_COLOURS.map(srgb);
  for (let i = 0; i < blades; i++) {
    const rad = 0.03 * Math.sqrt(r());
    const a = r() * Math.PI * 2;
    const c = colours[Math.min(colours.length - 1, Math.floor(r() ** 1.6 * colours.length))];
    addBlade(out, rad * Math.cos(a), rad * Math.sin(a), r() * Math.PI * 2,
      0.05 + 0.10 * r(), (0.0015 + 0.001 * r()) * widthMul, 0.015 + 0.04 * r(), segs, c);
    // Which blade this is, 0 to 1, so the graphics card can drop blades one by one with distance (see addGrassThinning).
    while (out.blade.length < out.pos.length / 3) out.blade.push(i / blades);
  }
  return toGeometry(out);
}

// A taller dry stalk with a seed head.
function seedGeometry() {
  const out = empty();
  const [stalk, head] = SEED_COLOURS.map(srgb);
  addBlade(out, 0, 0, 0, 0.13, 0.0012, 0.015, 4, stalk);
  addBlade(out, 0, 0.004, Math.PI / 2, 0.13, 0.0012, 0.015, 4, stalk);
  const g = toGeometry(out);
  const knob = new THREE.SphereGeometry(1, 6, 4).scale(0.004, 0.012, 0.004).translate(0, 0.125, 0.015);
  const n = knob.attributes.position.count;
  knob.setAttribute('color', new THREE.Float32BufferAttribute(new Array(n).fill(0).flatMap(() => [head.r, head.g, head.b]), 3));
  return mergeSimple([g, knob]);
}

// Join a few geometries that all have position, normal and color.
function mergeSimple(list) {
  const out = empty();
  for (const g of list) {
    const base = out.pos.length / 3;
    out.pos.push(...g.attributes.position.array);
    out.nrm.push(...g.attributes.normal.array);
    out.col.push(...g.attributes.color.array);
    if (g.index) out.idx.push(...Array.from(g.index.array, (i) => i + base));
    else for (let i = 0; i < g.attributes.position.count; i++) out.idx.push(base + i);
  }
  return toGeometry(out);
}

// Little alpine-style flowers, after preview_near.py. Sizes in metres.
function flowerGeometry(kind) {
  const r = rng([...kind].reduce((s, ch) => s + ch.charCodeAt(0), 0));
  const out = empty();
  const stemCol = srgb([70, 110, 40]);
  const tri = (a, b, c, col, n = [0, 1, 0]) => {
    const base = out.pos.length / 3;
    for (const p of [a, b, c]) { out.pos.push(...p); out.nrm.push(...n); out.col.push(col.r, col.g, col.b); }
    out.idx.push(base, base + 1, base + 2);
  };
  const quad = (a, b, c, d, col, n) => { tri(a, b, c, col, n); tri(a, c, d, col, n); };
  const stem = (h, bend = 0.006) => {
    addBlade(out, 0, 0, 0, h, 0.0012, bend, 3, stemCol);
    for (const [side, f] of [[1, 0.35], [-1, 0.6]]) {
      const y = h * f;
      quad([0, y, 0], [side * 0.006, y + 0.004, 0.002], [side * 0.016, y + 0.012, 0.004], [side * 0.006, y + 0.006, -0.002], stemCol);
    }
  };
  const petals = (y, n, length, width, cup, col, z0, tilt) => {
    for (let k = 0; k < n; k++) {
      const a = (k / n) * Math.PI * 2 + (r() - 0.5) * 0.16;
      const ca = Math.cos(a), sa = Math.sin(a);
      const p = (rr, w, dy) => [rr * ca - w * sa, y + dy, z0 + rr * sa + w * ca];
      const i0 = p(0.001, -width * 0.25, 0), i1 = p(0.001, width * 0.25, 0);
      const i2 = p(length * 0.55, width * 0.5, length * tilt), i3 = p(length * 0.55, -width * 0.5, length * tilt);
      const i4 = p(length, width * 0.35, length * (tilt + cup)), i5 = p(length, -width * 0.35, length * (tilt + cup));
      quad(i0, i1, i2, i3, col); quad(i3, i2, i4, i5, col);
    }
  };
  const disc = (y, rad, col, z0, n = 10, dome = 0.002) => {
    for (let k = 0; k < n; k++) {
      const a0 = (k / n) * Math.PI * 2, a1 = ((k + 1) / n) * Math.PI * 2;
      tri([0, y + dome, z0], [rad * Math.cos(a0), y, z0 + rad * Math.sin(a0)], [rad * Math.cos(a1), y, z0 + rad * Math.sin(a1)], col);
    }
  };
  if (kind === 'aster') {
    const h = 0.08; stem(h);
    petals(h, 18, 0.015, 0.003, 0.05, srgb([150, 110, 210]), 0.006, 0.05);
    disc(h + 0.001, 0.005, srgb([240, 190, 40]), 0.006);
  } else if (kind === 'avens') {
    const h = 0.06; stem(h);
    petals(h, 5, 0.012, 0.011, 0.25, srgb([250, 205, 40]), 0.006, 0.2);
    disc(h + 0.002, 0.004, srgb([200, 150, 40]), 0.006);
  } else if (kind === 'gentian') {
    for (let k = 0; k < 6; k++) {
      const a = (k / 6) * Math.PI * 2, ca = Math.cos(a), sa = Math.sin(a);
      quad([0, 0.002, 0], [0.012 * ca - 0.004 * sa, 0.004, 0.012 * sa + 0.004 * ca], [0.022 * ca, 0.006, 0.022 * sa],
        [0.012 * ca + 0.004 * sa, 0.004, 0.012 * sa - 0.004 * ca], stemCol);
    }
    const blue = srgb([30, 60, 200]);
    const n = 10;
    const rings = [[0.006, 0.003], [0.018, 0.006], [0.03, 0.009], [0.036, 0.013]].map(([y, rad], j) =>
      Array.from({ length: n }, (_, k) => {
        const rr = rad * (k % 2 === 0 && j === 3 ? 1.15 : 1);
        return [rr * Math.cos((k / n) * Math.PI * 2), y, rr * Math.sin((k / n) * Math.PI * 2)];
      }));
    for (let j = 0; j < 3; j++) {
      for (let k = 0; k < n; k++) {
        const a = rings[j][k], b = rings[j][(k + 1) % n], c = rings[j + 1][(k + 1) % n], d = rings[j + 1][k];
        const mid = (k + 0.5) / n * Math.PI * 2;
        quad(a, b, c, d, blue, [Math.cos(mid) * 0.6, 0.8, Math.sin(mid) * 0.6]);
      }
    }
    disc(0.02, 0.006, srgb([60, 120, 90]), 0, n, 0);
  } else {
    const h = 0.035; stem(h, 0.003);
    petals(h, 5, 0.007, 0.004, 0.1, srgb([245, 245, 238]), 0.003, 0.1);
    disc(h + 0.0008, 0.0015, srgb([220, 210, 120]), 0.003, 8);
  }
  return toGeometry(out);
}

// A weathered boulder: a sphere pushed out by noise, flattened, with its base sunk into the turf.
function stoneGeometry(seed) {
  const g = new THREE.IcosahedronGeometry(1, 4);
  const p = g.attributes.position;
  const v = new THREE.Vector3();
  for (let i = 0; i < p.count; i++) {
    v.fromBufferAttribute(p, i);
    const n = 0.45 * (noise3(v.x * 1.8 + seed * 3.1, v.y * 1.8, v.z * 1.8 + seed * 1.7, seed) - 0.5)
      + 0.18 * (noise3(v.x * 4, v.y * 4, v.z * 4, seed + 7) - 0.5)
      + 0.05 * (noise3(v.x * 12, v.y * 12, v.z * 12, seed + 13) - 0.5);
    v.multiplyScalar(1 + n);
    v.y *= 0.5; v.z *= 0.8;
    if (v.y < -0.15) v.y = -0.15 + (v.y + 0.15) * 0.2;
    v.y -= 0.18;
    p.setXYZ(i, v.x, v.y, v.z);
  }
  g.computeVertexNormals();
  return g;
}

// A broken stone: a ball cut by a few random flat planes (the fracture faces), with gentle lumps, and smooth shading
// across its corners, so it reads as a stone with worn edges rather than a low-poly gem (Caitlin, 2026-12-01: "rocks
// are polygonal"). detail sets how finely the ball is made: more for big blocks, less for the many small stones.
function brokenStoneGeometry(seed, detail, cuts) {
  const g = mergeVertices(new THREE.IcosahedronGeometry(1, detail).deleteAttribute('normal').deleteAttribute('uv'));
  const r = rng(seed * 7919 + 17);
  const planes = Array.from({ length: cuts }, () => {
    const n = new THREE.Vector3(r() * 2 - 1, r() * 2 - 1, r() * 2 - 1).normalize();
    return { n, at: 0.4 + 0.35 * r() };
  });
  const p = g.attributes.position;
  const v = new THREE.Vector3();
  for (let i = 0; i < p.count; i++) {
    v.fromBufferAttribute(p, i);
    v.multiplyScalar(0.9 + 0.2 * noise3(v.x * 1.6 + seed, v.y * 1.6, v.z * 1.6, seed));
    // Flatten onto each fracture plane the point sticks out past.
    for (const { n, at } of planes) {
      const out = v.dot(n) - at;
      if (out > 0) v.addScaledVector(n, -out);
    }
    p.setXYZ(i, v.x, v.y, v.z);
  }
  g.computeVertexNormals();
  return g;
}

// Blocks on scree and rock: finely made, with many fracture faces.
const angularStoneGeometry = (seed) => brokenStoneGeometry(seed, 3, 9);
// The many small packed stones: coarser, fewer faces (they are small, and there are thousands).
const pebbleGeometry = (seed) => brokenStoneGeometry(seed + 50, 1, 6);

// ---------------------------------------------------------------- materials

// Grass and flowers: PBR, colour from the shapes. Double sided, but the normal is not flipped on the back face,
// so a blade seen from behind is lit like the turf, not dark.
// thinning true: grass (per-tuft thinning and blade dropping, addGrassThinning); otherwise the size fade.
function plantMaterial(roughness, focus, fadeFrom, fadeTo, key, thinning = false) {
  const m = new THREE.MeshStandardMaterial({ vertexColors: true, roughness, metalness: 0, side: THREE.DoubleSide, envMapIntensity: SKY_LIGHT });
  m.onBeforeCompile = (shader) => {
    if (thinning) addGrassThinning(shader, focus);
    else addFade(shader, focus, fadeFrom, fadeTo);
    shader.fragmentShader = shader.fragmentShader.replace('normal *= faceDirection;', '');
  };
  m.customProgramCacheKey = () => key;
  return m;
}

// Thinning out with distance, on the graphics card, so there is no line where the close ground ends. Between fadeFrom
// and fadeTo metres from the bird, each plant or stone has its own random distance (from its position) at which it
// quickly sinks away, so the grass gets sparser with distance instead of all shrinking at one edge.
function addFade(shader, focus, fadeFrom, fadeTo) {
  shader.uniforms.gdFocus = focus;
  shader.uniforms.gdFade = { value: new THREE.Vector2(fadeFrom, fadeTo) };
  shader.vertexShader = shader.vertexShader
    .replace('#include <common>', '#include <common>\nuniform vec3 gdFocus;\nuniform vec2 gdFade;')
    .replace('#include <morphtarget_vertex>', `#ifdef USE_INSTANCING
        vec3 gdOrigin = (modelMatrix * instanceMatrix * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
        float gdRand = fract(sin(dot(gdOrigin.xz, vec2(12.9898, 78.233))) * 43758.5453);
        float gdGone = (distance(gdOrigin.xz, gdFocus.xz) - gdFade.x) / (gdFade.y - gdFade.x);
        transformed *= clamp((gdRand * 0.98 + 0.02 - gdGone) * 8.0, 0.0, 1.0);
      #endif
      #include <morphtarget_vertex>`);
}

// Grass thinning on the graphics card, per tuft. Each tuft carries its own random number (in the blue of its instance
// colour; red is its shade) and shows while that number is below keep(d), sinking away over a short distance near
// the threshold (the "grow" effect). Blades fold away one by one from about 6 to 20 m, down to about a third. All of
// it depends only on each tuft's own distance from the bird, never on which tile it belongs to, so tiles being
// rebuilt or swapped cannot show.
function addGrassThinning(shader, focus) {
  shader.uniforms.gdFocus = focus;
  shader.vertexShader = shader.vertexShader
    .replace('#include <common>', `#include <common>\nuniform vec3 gdFocus;\nattribute float aBlade;\n${grassKeepGLSL}`)
    .replace('#include <color_vertex>', `#include <color_vertex>
      #ifdef USE_INSTANCING_COLOR
        vColor.xyz = color.xyz * instanceColor.x;
      #endif`)
    .replace('#include <morphtarget_vertex>', `#ifdef USE_INSTANCING
        vec3 gdOrigin = (modelMatrix * instanceMatrix * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
        float gdD = distance(gdOrigin.xz, gdFocus.xz);
        float gdBlades = mix(1.0, 0.36, smoothstep(6.0, 20.0, gdD));
        transformed *= clamp((gdKeep(gdD) - instanceColor.z) * 10.0, 0.0, 1.0) * clamp((gdBlades - aBlade) * 14.0, 0.0, 1.0);
      #endif
      #include <morphtarget_vertex>`);
}

// GLSL value noise shared by the stone and turf shaders.
export const NOISE_GLSL = `
float gdHash(vec3 p) { p = fract(p * 0.3183099 + 0.1); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
float gdNoise(vec3 x) {
  vec3 i = floor(x); vec3 f = fract(x); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(mix(gdHash(i + vec3(0,0,0)), gdHash(i + vec3(1,0,0)), f.x), mix(gdHash(i + vec3(0,1,0)), gdHash(i + vec3(1,1,0)), f.x), f.y),
             mix(mix(gdHash(i + vec3(0,0,1)), gdHash(i + vec3(1,0,1)), f.x), mix(gdHash(i + vec3(0,1,1)), gdHash(i + vec3(1,1,1)), f.x), f.y), f.z);
}
float gdFbm(vec3 p) { float s = 0.0, a = 0.5; for (int i = 0; i < 5; i++) { s += a * gdNoise(p); p *= 2.03; a *= 0.5; } return s; }
// Three layers instead of five: cheaper, for surfaces drawn over much of the screen (the stony ground).
float gdFbm3(vec3 p) { float s = 0.0, a = 0.5; for (int i = 0; i < 3; i++) { s += a * gdNoise(p); p *= 2.03; a *= 0.5; } return s * 1.14; }
// Bump from a height value: tilts the normal by how the height changes across the pixel.
vec3 gdBump(vec3 n, vec3 viewPos, float h, float strength) {
  vec3 dpx = dFdx(viewPos), dpy = dFdy(viewPos);
  float dhx = dFdx(h), dhy = dFdy(h);
  vec3 r1 = cross(dpy, n), r2 = cross(n, dpx);
  float det = dot(dpx, r1);
  vec3 grad = sign(det) * (dhx * r1 + dhy * r2);
  return normalize(abs(det) * n - strength * grad);
}
`;

// Stone made in the shader from noise; no texture files. Each stone's instance colour is used as three numbers, not
// a colour: red = how light the rock is (0 dark schist to 1 light granite), green = lichen (0 none, 1 crusted),
// blue = shade. Lichen crusts on the upward faces: map lichen (yellow-green), grey-green patches and a little orange,
// as in preview_near.py.
// Stones never grow out of the ground (Caitlin, 2026-12-01: "rocks growing out of the ground looks weird"). Near the
// end of their range they dissolve pixel by pixel instead, where the stony ground drawn by terrain.js takes over.
// Dry, rough rock: almost no shine.
// pebbles: the small packed stones near the bird. Their green channel is not lichen but a fixed random rank: each
// pebble shows while its rank is below pebbleKeep(d) (full within 7 m, none by PEBBLE_M), switching cleanly, never
// growing. They are too small to carry lichen (review 6 and 11).
function stoneMaterial(focus, pebbles = false, range = STONE_M, key = pebbles ? 'pebble' : 'stone') {
  // Less sky light than the turf, so grey rock doesn't turn blue in the shade.
  const m = new THREE.MeshStandardMaterial({ roughness: 0.97, metalness: 0, envMapIntensity: SKY_LIGHT * 0.5 });
  m.onBeforeCompile = (shader) => {
    shader.uniforms.gdFocus = focus;
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', `#include <common>\nvarying vec3 vStoneLocal;\nvarying vec3 vStoneWorld;\nvarying vec3 vStoneUp;\nuniform vec3 gdFocus;\n${pebbleKeepGLSL}`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>
        ${pebbles ? `#ifdef USE_INSTANCING
          vec3 gdOrigin = (modelMatrix * instanceMatrix * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
          transformed *= clamp((pebbleKeep(distance(gdOrigin.xz, gdFocus.xz)) - instanceColor.y) * 40.0, 0.0, 1.0);
        #endif` : ''}
        vStoneLocal = position;
        #ifdef USE_INSTANCING
          vec4 sw = modelMatrix * instanceMatrix * vec4(position, 1.0);
          vStoneUp = normalize(mat3(modelMatrix * instanceMatrix) * objectNormal);
        #else
          vec4 sw = modelMatrix * vec4(position, 1.0);
          vStoneUp = normalize(mat3(modelMatrix) * objectNormal);
        #endif
        vStoneWorld = sw.xyz;`);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>\nvarying vec3 vStoneLocal;\nvarying vec3 vStoneWorld;\nvarying vec3 vStoneUp;\nuniform vec3 gdFocus;\n${NOISE_GLSL}`)
      .replace('#include <clipping_planes_fragment>', pebbles ? '#include <clipping_planes_fragment>' : `#include <clipping_planes_fragment>
        float gdShow = 1.0 - smoothstep(${(range * 0.8).toFixed(1)}, ${range.toFixed(1)}, distance(vStoneWorld.xz, gdFocus.xz));
        if (gdHash(vec3(floor(gl_FragCoord.xy), 7.0)) > gdShow) discard;`)
      .replace('#include <map_fragment>', `#include <map_fragment>
        vec3 sp = vStoneLocal + vStoneWorld * 0.37;
        float grain = gdFbm3(sp * 5.0); // three layers: blocks can fill much of the screen
        float light = vColor.r;
        // Dark micaceous schist weathers brownish; granite and gneiss are pale grey (geology review).
        vec3 dark = mix(vec3(0.10, 0.085, 0.07), vec3(0.24, 0.20, 0.16), grain); // brown-grey, not black (review 11c)
        vec3 pale = mix(vec3(0.22, 0.21, 0.19), vec3(0.50, 0.47, 0.41), grain); // pale grey, slightly warm
        vec3 rock = mix(dark, pale, light) * vColor.b;
        ${key === 'fin' ? `
        // Fins: no layer bands or lines (Caitlin, 2026-12-02: the layering should show only in the shape, "not look
        // like a layercake"). Just soft, irregular patches of tone.
        rock *= 0.82 + 0.36 * gdNoise(vStoneLocal * 1.6 + 4.0);
        // Weathered tops a touch paler, the sunk base darker (damp turf line).
        rock *= mix(0.7, 1.08, smoothstep(-0.3, 0.6, vStoneLocal.y));` : ''}
        rock *= 0.8 + 0.4 * gdNoise(sp * 260.0);
        float up = clamp(vStoneUp.y / 0.6, 0.0, 1.0);
        float blot = vColor.g > 0.5 ? smoothstep(${key === 'fin' ? '0.45, 0.55' : '0.52, 0.58'}, gdFbm3(sp * ${key === 'fin' ? '7.0' : '5.0'})) : 0.0; // only work it out on lichen-covered blocks
        float lichen = ${pebbles ? '0.0' : 'up * blot * vColor.g'};
        float pick = gdNoise(floor(sp * 2.2) + 0.5);
        vec3 lichenCol = pick < 0.45 ? vec3(0.552, 0.604, 0.107) : (pick < 0.9 ? vec3(0.392, 0.431, 0.296) : vec3(0.730, 0.216, 0.025));
        float crust = 0.55 + 0.45 * smoothstep(0.0, 0.25, gdNoise(sp * 140.0));
        diffuseColor.rgb = mix(rock, lichenCol * crust, lichen);
        float stoneHeight = gdFbm3(sp * 60.0) * 0.6 + lichen * 0.4;`)
      .replace('#include <color_fragment>', '') // the instance colour is read above, not multiplied in
      .replace(key === 'fin' ? '#include <normal_fragment_maps>' : '#include <normal_fragment_begin>', `${key === 'fin' ? '#include <normal_fragment_maps>' : '#include <normal_fragment_begin>'}
        normal = gdBump(normal, -vViewPosition, stoneHeight, 0.012);`);
  };
  m.customProgramCacheKey = () => key;
  return m;
}

// ---------------------------------------------------------------- where things grow

// Loads the changes mask (0 untouched) and reads the aerial photo colour, so plants follow the real ground.
async function loadGroundInfo(heightsUrl, terrainGroup) {
  async function maskFrom(file) {
    const img = await new Promise((resolve, reject) => {
      const i = new Image();
      i.onload = () => resolve(i);
      i.onerror = () => reject(new Error(`Could not load ${file}`));
      i.src = `${heightsUrl}/${file}`;
    });
    const c = document.createElement('canvas');
    c.width = img.width; c.height = img.height;
    const ctx = c.getContext('2d', { willReadFrequently: true });
    ctx.drawImage(img, 0, 0);
    const rgba = ctx.getImageData(0, 0, img.width, img.height).data;
    const values = new Uint8Array(img.width * img.height);
    for (let i = 0; i < values.length; i++) values[i] = rgba[i * 4];
    return { values, size: img.width, image: img };
  }
  const info = await (await fetch(`${heightsUrl}/info.json`)).json();
  const near = info.grids.find((g) => g.name.startsWith('near'));
  const core = info.grids.find((g) => g.name.startsWith('core'));
  const [nearMask, coreMask] = await Promise.all([maskFrom('changes_near_1m.png'), maskFrom('changes_core_10m.png')]);

  // The near level's photo, shrunk to 2048 px (about 1.2 m a pixel), for "is it green or grey here".
  let photo = null;
  const nearMesh = terrainGroup.getObjectByName('terrain_near');
  const tex = nearMesh?.material?.map;
  if (tex?.image) {
    const N = 2048;
    const c = document.createElement('canvas');
    c.width = N; c.height = N;
    const ctx = c.getContext('2d', { willReadFrequently: true });
    ctx.drawImage(tex.image, 0, 0, N, N);
    const data = ctx.getImageData(0, 0, N, N).data;
    // Fit how world x and z map to the photo, from the mesh's own corners.
    const pos = nearMesh.geometry.attributes.position, uv = nearMesh.geometry.attributes.uv;
    let a = 0, b = 0;
    for (let i = 1; i < pos.count; i++) {
      if (Math.abs(pos.getX(i) - pos.getX(a)) > 1000 && Math.abs(pos.getZ(i) - pos.getZ(a)) < 1) { b = i; break; }
    }
    let cIdx = 0;
    for (let i = 1; i < pos.count; i++) {
      if (Math.abs(pos.getZ(i) - pos.getZ(a)) > 1000 && Math.abs(pos.getX(i) - pos.getX(a)) < 1) { cIdx = i; break; }
    }
    const du = (uv.getX(b) - uv.getX(a)) / (pos.getX(b) - pos.getX(a));
    const dv = (uv.getY(cIdx) - uv.getY(a)) / (pos.getZ(cIdx) - pos.getZ(a));
    const u0 = uv.getX(a) - du * pos.getX(a), v0 = uv.getY(a) - dv * pos.getZ(a);
    const flipY = tex.flipY;
    photo = (x, z) => {
      const u = u0 + du * x;
      let v = v0 + dv * z;
      if (flipY) v = 1 - v;
      const px = Math.floor(u * N), py = Math.floor(v * N);
      if (px < 0 || py < 0 || px >= N || py >= N) return null;
      const k = (py * N + px) * 4;
      return [data[k], data[k + 1], data[k + 2]];
    };
  }

  function maskAt(x, z) {
    for (const [grid, mask] of [[near, nearMask], [core, coreMask]]) {
      const col = Math.floor((x - grid.x_min_m) / grid.cell_m);
      const row = Math.floor((grid.y_max_m + z) / grid.cell_m); // north is -z
      if (col >= 0 && row >= 0 && col < mask.size && row < mask.size) return mask.values[row * mask.size + col];
    }
    return 255;
  }

  // How grassy the photo looks here, 0 (grey rock, scree, bare) to 1 (green turf). Null when off the photo.
  function greenAt(x, z) {
    if (!photo) return null;
    const c = photo(x, z);
    if (!c) return null;
    const [r, g, b] = c;
    const green = (g - Math.max(r, b)) / Math.max(30, g);
    const grey = 1 - (Math.max(r, g, b) - Math.min(r, g, b)) / Math.max(30, Math.max(r, g, b));
    return THREE.MathUtils.clamp(0.5 + green * 4 - Math.max(0, grey - 0.85) * 3, 0, 1);
  }

  return { maskAt, greenAt, nearMask, near };
}

// ---------------------------------------------------------------- the tiles around the bird

export async function createGroundDetail({ terrain, heightsUrl }) {
  const ground = await loadGroundInfo(heightsUrl, terrain.group);
  const types = await loadGroundTypes(heightsUrl, terrain.heightAt);
  const group = new THREE.Group();
  group.name = 'ground-detail';

  const focus = { value: new THREE.Vector3() };
  const grassMat = plantMaterial(0.6, focus, 0, 0, 'grass', true);
  const flowerMat = plantMaterial(0.5, focus, FLOWER_M * FADE_START, FLOWER_M, 'flower');
  const stoneMat = stoneMaterial(focus);
  // One fin material per shape, each carrying its own baked normal and shadow (AO) maps (make_fins.py bake_maps:
  // the dense remeshed rock baked onto the simplified one, so the fin keeps its detail at about 4,000 triangles).
  const finMats = [];
  // Rock fins, ribs and blades drafted in Blender (world/source/rocks/make_fins.py, exports/rocks/fins.glb): the
  // layered rock standing almost on edge that breaks through the turf (Caitlin's reference photos; review section 13).
  // Each shape is a wedge: length along x, height along y (base sunk 45 cm), a broken front edge at z = 0 and a body
  // that steps down toward +z into the turf. In the game +z points down the dip, so the ramp follows the layering.
  const finShapes = [];
  const texLoader = new THREE.TextureLoader();
  const finMaterial = (name) => {
    const m = stoneMaterial(focus, false, FIN_M, 'fin');
    const tex = (kind) => {
      const t = texLoader.load(`${heightsUrl}/../rocks/fins/${name}_${kind}.png?v=${ROCK_ASSET_VERSION}`);
      t.flipY = false; // glTF texture convention: these maps follow the GLB's UVs
      return t;
    };
    m.normalMap = tex('normal');
    m.aoMap = tex('ao');
    m.aoMapIntensity = 0.8;
    return m;
  };
  try {
    // ?v= changes whenever the file changes, so the browser never shows an old cached copy.
    const glb = await new GLTFLoader().loadAsync(`${heightsUrl}/../rocks/fins.glb?v=${ROCK_ASSET_VERSION}`);
    glb.scene.updateMatrixWorld(true);
    glb.scene.traverse((o) => {
      if (!o.isMesh) return;
      const g = o.geometry.clone().applyMatrix4(o.matrixWorld);
      g.computeBoundingBox();
      const c = g.boundingBox.getCenter(new THREE.Vector3());
      g.translate(-c.x, 0, -c.z);
      // UVs and normals stay as exported: the baked maps line up with them.
      finShapes.push(g);
      finMats.push(finMaterial(o.name));
    });
  } catch (e) {
    console.warn('No rock fins:', e.message);
  }
  const layer = terrain.layer;
  // Turning a fin about the vertical so its length runs along the strike, then leaning it toward the dip direction.
  const finYaw = layer ? Math.atan2(-layer.strike.z, layer.strike.x) : 0;
  const finLean = layer ? THREE.MathUtils.degToRad(90 - layer.dipDeg) : 0;
  const acrossH = layer ? new THREE.Vector3(-layer.strike.z, 0, layer.strike.x) : new THREE.Vector3(0, 0, 1);
  const pebbleMat = stoneMaterial(focus, true);
  const outcropMat = stoneMaterial(focus, false, OUTCROP_M, 'outcrop');
  const pebbleShapes = [1, 2, 3, 4, 5, 6].map(pebbleGeometry);

  const tuftShapes = [tuftGeometry(11), tuftGeometry(12), tuftGeometry(13)];
  const seedShape = seedGeometry();
  const flowerKinds = ['gentian', 'avens', 'aster', 'star'];
  const flowerShapes = flowerKinds.map(flowerGeometry);
  const roundShapes = [1, 2, 3, 4].map(stoneGeometry);       // worn blocks on glacial till (meadow)
  const angularShapes = [1, 2, 3, 4, 5].map(angularStoneGeometry); // fresh blocks on scree and rock
  const stoneShapes = [...roundShapes, ...angularShapes];

  // ---- what grows where (all repeatable, so a tile always grows the same way)

  // How much grass a spot carries, 0 to 1. Meadow and shrubs carry grass; scree and rock only small green cushions
  // where a slow noise is high. Inside meadow, a little less where the photo is grey, with height and on steep ground.
  // Worked out once per square metre and remembered.
  const grassMemo = new Map();
  // Blended smoothly between the four nearest metre points, so patch edges curve instead of following a square grid.
  function grassiness(x, z) {
    const ix = Math.floor(x), iz = Math.floor(z);
    const fx = x - ix, fz = z - iz;
    return (grassAtPoint(ix, iz) * (1 - fx) + grassAtPoint(ix + 1, iz) * fx) * (1 - fz)
      + (grassAtPoint(ix, iz + 1) * (1 - fx) + grassAtPoint(ix + 1, iz + 1) * fx) * fz;
  }
  function grassAtPoint(ix, iz) {
    const key = ix * 100003 + iz;
    let g = grassMemo.get(key);
    if (g === undefined) {
      const cx = ix, cz = iz;
      const h = terrain.heightAt(cx, cz);
      const dx = terrain.heightAt(cx + 1, cz) - terrain.heightAt(cx - 1, cz);
      const dz = terrain.heightAt(cx, cz + 1) - terrain.heightAt(cx, cz - 1);
      const slope = Math.hypot(dx, dz) / 2;
      const green = ground.greenAt(cx, cz) ?? 0.6;
      const w = types.weightsAt(cx, cz);
      const turf = (0.6 + 0.4 * green) * (1 - THREE.MathUtils.smoothstep(h, 2350, 2650)) * (1 - THREE.MathUtils.smoothstep(slope, 0.7, 1.1));
      const cushion = 0.7 * THREE.MathUtils.smoothstep(noise2(cx * 0.35, cz * 0.35, 81), 0.6, 0.75);
      // On rock, grass grows only where the ground is really flat (under about 10 to 15 degrees), in patches.
      const ledgeTop = (1 - THREE.MathUtils.smoothstep(slope, 0.15, 0.3)) * (0.35 + 0.6 * THREE.MathUtils.smoothstep(noise2(cx * 0.3, cz * 0.3, 82), 0.4, 0.65));
      g = (w.meadow + 0.9 * w.shrub) * turf + w.scree * cushion + w.rock * ledgeTop;
      if (grassMemo.size > 400000) grassMemo.clear();
      grassMemo.set(key, g);
    }
    return g;
  }

  // At most one block in each 1.7 m cell (blocks are often bigger than their cell, so in a heap they touch, lean and
  // overlap; a finer grid made tens of thousands of blocks and dropped the frame rate to about 15).
  const STONE_CELL = 1.7;
  const stoneMemo = new Map();
  function stoneIn(ix, iz) {
    const key = ix * 100003 + iz;
    if (stoneMemo.has(key)) return stoneMemo.get(key);
    let stone = null;
    const x = (ix + hash(ix, iz, 1)) * STONE_CELL, z = (iz + hash(ix, iz, 2)) * STONE_CELL;
    if (untouched(x, z)) {
      // Loose blocks follow the rock they come from (review section 12, Caitlin: "Bigger for where it makes sense. Make
      // them more like formations"). On scree they are sorted down the fall line below the rock: small near it, bigger
      // further down, biggest at the toe where the scree meets the turf. Blocks of 2 to 5 m only at toes on the
      // limestone and granite sides; the schist breaks into flakes, so there nothing passes about half a metre. On
      // the col floor (turf on old glacier till) only single boulders, tens of metres apart, often pale granite.
      // The bedrock itself is drawn as outcrops (buildOutcropTile).
      const w = types.weightsAt(x, z);
      const kind = types.rockKind(x, z);
      const below = types.belowRock(x, z); // metres below rock or steep ground, 255 = none within 200 m
      // The toe: scree here, turf 6 m further down the slope.
      const gx = terrain.heightAt(x + 1, z) - terrain.heightAt(x - 1, z), gz = terrain.heightAt(x, z + 1) - terrain.heightAt(x, z - 1);
      const g = Math.hypot(gx, gz) || 1;
      const toe = w.scree > 0.3 && types.weightsAt(x - (gx / g) * 6, z - (gz / g) * 6).meadow > 0.5;
      const lobe = 0.4 + 1.2 * THREE.MathUtils.smoothstep(noise2(x * 0.12, z * 0.12, 101), 0.4, 0.7);
      // No loose blocks on the rock itself: the ledges are bare rock (Caitlin, 2026-12-01: "the outcrop/edges probably
      // don't need the random rocks like the ground - that looks weird"). Blocks lie below the rock, on the scree.
      const chance = (0.003 * w.meadow + 0.005 * w.shrub + w.scree * (toe ? 0.35 : 0.1) * lobe) * (1 - THREE.MathUtils.smoothstep(w.rock, 0.1, 0.4));
      if (hash(ix, iz, 3) <= chance) {
        const stony = w.scree + w.rock > 0.5;
        let size;
        if (!stony) size = 0.5 + 1.5 * hash(ix, iz, 4) ** 2; // single boulders on the till
        else {
          // Sorted down the scree: about 0.3 to 0.5 m near the rock, up to about 1 m mid-slope, up to 2 m at the toe.
          const down = below === 255 ? 1 : THREE.MathUtils.smoothstep(below, 10, 80);
          const top = toe ? 2 : 0.5 + 0.5 * down;
          size = 0.3 + (top - 0.3) * hash(ix, iz, 4) ** 2;
          if (toe && kind !== 'schist' && hash(ix, iz, 12) < 0.08) size = 2 + 3 * hash(ix, iz, 13) ** 2; // rare big toe blocks
          if (kind === 'schist') size = Math.min(size, 0.5);
        }
        // On the till, boulders are often pale granite carried by the glacier (review 12d, a guess).
        const light = !stony && hash(ix, iz, 14) < 0.6 ? 0.85 : types.rockLightness(x, z);
        // Lichen only on big, stable blocks of pale rock; not on dark schist or small stones (review 6 and 11).
        const lichenChance = size > 0.5 && light > 0.55 ? 0.35 * light : 0;
        const colour = [light, hash(ix, iz, 7) < lichenChance ? 1 : 0, 0.85 + 0.3 * hash(ix, iz, 8)];
        const shapes = stony ? angularShapes : roundShapes;
        const shape = (stony ? roundShapes.length : 0) + Math.floor(hash(ix, iz, 5) * shapes.length);
        // Proportions by rock: schist in flat plates, limestone in slabs, granite in chunky blocks (review 11b).
        const flat = stony ? 0.3 + 0.45 * THREE.MathUtils.smoothstep(light, 0.3, 0.7) : 0.8;
        const scale = [size * (stony ? 1.25 - 0.25 * flat : 1), size * flat, size * 0.9];
        // Tilted and wedged into the ground; single boulders on the till half buried.
        const tilt = (stony ? 0.15 + 0.35 * hash(ix, iz, 9) : 0.05) * (hash(ix, iz, 10) < 0.5 ? -1 : 1);
        const sink = size * flat * (stony ? 0.25 : 0.45);
        stone = { x, z, size, scale, tilt, sink, colour, shape, yaw: hash(ix, iz, 6) * 6.283 };
      }
    }
    if (stoneMemo.size > 200000) stoneMemo.clear();
    stoneMemo.set(key, stone);
    return stone;
  }
  // The blocks touching a square (x0, z0, size), gathered once per tile so each grass tuft checks only those few.
  // Blocks reach up to 5 m, so the search runs 5 m past the square's edges.
  function stonesAround(x0, z0, size) {
    const list = [];
    for (let iz = Math.floor((z0 - 5) / STONE_CELL); iz <= Math.floor((z0 + size + 5) / STONE_CELL); iz++) {
      for (let ix = Math.floor((x0 - 5) / STONE_CELL); ix <= Math.floor((x0 + size + 5) / STONE_CELL); ix++) {
        const s = stoneIn(ix, iz);
        if (s) list.push(s);
      }
    }
    return list;
  }
  // 0 under a stone (no grass), 0.75 right beside one (in its shade), 1 in the open.
  function stoneShade(near, x, z) {
    let shade = 1;
    for (const s of near) {
      const d = Math.hypot(x - s.x, z - s.z);
      // Grass hugs the base: cleared only under the block itself, a little shaded right beside it.
      if (d < s.size * 0.7) return 0;
      if (d < s.size * 1.05) shade = 0.75;
    }
    return shade;
  }

  // The changes mask is in 1 m squares. Look it up at a slightly wandering spot, so the edge of the grass along a
  // track or a painted-out area curves naturally instead of stepping square by square.
  function untouched(x, z) {
    const wx = (noise2(x * 0.6, z * 0.6, 51) - 0.5) * 1.6 + (noise2(x * 2.1, z * 2.1, 52) - 0.5) * 0.6;
    const wz = (noise2(x * 0.6, z * 0.6, 53) - 0.5) * 1.6 + (noise2(x * 2.1, z * 2.1, 54) - 0.5) * 0.6;
    return ground.maskAt(x + wx, z + wz) === 0;
  }
  // How likely grass is at a spot: almost always where the photo is green, thinning out only toward rock and scree.
  const grassChance = (x, z) => THREE.MathUtils.smoothstep(grassiness(x, z), 0.04, 0.3) * (0.85 + 0.15 * noise2(x * 0.5, z * 0.5, 21));

  // ---- building one tile

  const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), sv = new THREE.Vector3(), pv = new THREE.Vector3();
  const up = new THREE.Vector3(0, 1, 0), side = new THREE.Vector3(1, 0, 0), tq = new THREE.Quaternion();

  // Collects instances for one shape, then turns them into one InstancedMesh.
  function collector() {
    const mats = [], cols = [];
    return {
      // scale: one number, or [x, y, z] for stones; tilt: lean in radians (stones). colourMul: one number, or three.
      add(x, z, scale, yaw, sink = 0, colourMul = 1, tilt = 0) {
        pv.set(x, terrain.heightAt(x, z) - sink, z);
        q.setFromAxisAngle(up, yaw);
        if (tilt) q.multiply(tq.setFromAxisAngle(side, tilt));
        if (Array.isArray(scale)) sv.set(scale[0], scale[1], scale[2]);
        else sv.setScalar(scale);
        m4.compose(pv, q, sv);
        mats.push(...m4.elements);
        if (Array.isArray(colourMul)) cols.push(...colourMul);
        else cols.push(colourMul, colourMul, colourMul);
      },
      mesh(geometry, material) {
        const n = cols.length / 3;
        if (!n) return null;
        const mesh = new THREE.InstancedMesh(geometry, material, n);
        mesh.instanceMatrix.array.set(mats);
        mesh.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(cols), 3);
        mesh.computeBoundingSphere();
        mesh.boundingSphere.radius += 0.5;
        return mesh;
      },
    };
  }

  // Grass (and flowers when near) in one TILE_M square. Every tuft spot has a fixed random rank; a tile builds the
  // spots ranked below `level` (the most the card can show anywhere in it, see plan), so a nearer tile always holds
  // the same tufts plus more, and swapping one for the other changes nothing on screen.
  const GRASS_CELL = 0.09;
  function buildGrassTile(tx, tz, level, withFlowers) {
    const tiles = new THREE.Group();
    const shapes = tuftShapes, cell = GRASS_CELL;
    const dense = level === 1;
    const tuftC = shapes.map(collector), seedC = collector();
    const x0 = tx * TILE_M, z0 = tz * TILE_M;
    const near = stonesAround(x0, z0, TILE_M);
    for (let iz = Math.floor(z0 / cell); iz < Math.floor((z0 + TILE_M) / cell); iz++) {
      for (let ix = Math.floor(x0 / cell); ix < Math.floor((x0 + TILE_M) / cell); ix++) {
        const x = (ix + hash(ix, iz, 11)) * cell, z = (iz + hash(ix, iz, 12)) * cell;
        const rank = hash(ix, iz, 23);
        if (rank >= level) continue;
        if (!untouched(x, z)) continue;
        if (hash(ix, iz, 13) > grassChance(x, z)) continue;
        const shade = stoneShade(near, x, z);
        if (shade === 0) continue;
        const tone = shade * (0.85 + 0.3 * hash(ix, iz, 17));
        tuftC[Math.floor(hash(ix, iz, 15) * tuftC.length)].add(x, z, 0.75 + 0.5 * hash(ix, iz, 14),
          hash(ix, iz, 16) * 6.283, 0.005, [tone, tone, rank]);
        if (dense && hash(ix, iz, 18) < 0.03) seedC.add(x + 0.01, z, 0.8 + 0.4 * hash(ix, iz, 19), hash(ix, iz, 20) * 6.283, 0.005, [shade, shade, rank]);
      }
    }
    tuftC.forEach((c, i) => { const m = c.mesh(shapes[i], grassMat); if (m) tiles.add(m); });
    { const m = seedC.mesh(seedShape, grassMat); if (m) tiles.add(m); }

    if (withFlowers) {
      // Flowers in drifts: each kind gathers where its own slow noise is high.
      const flowerC = flowerKinds.map(collector);
      const fc = 0.14;
      for (let iz = Math.floor(z0 / fc); iz < Math.floor((z0 + TILE_M) / fc); iz++) {
        for (let ix = Math.floor(x0 / fc); ix < Math.floor((x0 + TILE_M) / fc); ix++) {
          const x = (ix + hash(ix, iz, 31)) * fc, z = (iz + hash(ix, iz, 32)) * fc;
          if (!untouched(x, z)) continue;
          const k = Math.floor(hash(ix, iz, 33) * flowerKinds.length);
          const drift = noise2(x * 0.15 + k * 17.3, z * 0.15, 41);
          const chance = THREE.MathUtils.smoothstep(drift, 0.5, 0.8) * 0.8 * grassChance(x, z) + 0.01 * grassChance(x, z);
          if (hash(ix, iz, 34) > chance) continue;
          if (stoneShade(near, x, z) === 0) continue;
          flowerC[k].add(x, z, 1.1 + 0.5 * hash(ix, iz, 35), hash(ix, iz, 36) * 6.283, 0.003);
        }
      }
      flowerC.forEach((c, i) => { const m = c.mesh(flowerShapes[i], flowerMat); if (m) tiles.add(m); });
    }
    return tiles;
  }

  // Bedrock outcrops where the map says solid rock (review 12d, "one large attached mesh" per patch): pieces of rock
  // a few metres across, laid along the slope and sunk about half into it, so the rock seems to come out of the
  // hillside in ledges and steps; where the ground is 40 degrees or steeper they stand taller, as small crags.
  // Shapes by rock (review 12c): dark schist in thin wide sheets, limestone in bedded slabs with a second step below,
  // granite and gneiss in slabby, chunky jointed blocks. One piece at most per 3.5 m cell. Sizes are a look (guesses).
  const OUTCROP_CELL = 3;
  function buildOutcropTile(tx, tz) {
    const tiles = new THREE.Group();
    const pieceC = angularShapes.map(collector);
    const x0 = tx * OUTCROP_TILE_M, z0 = tz * OUTCROP_TILE_M;
    for (let iz = Math.floor(z0 / OUTCROP_CELL); iz < Math.floor((z0 + OUTCROP_TILE_M) / OUTCROP_CELL); iz++) {
      for (let ix = Math.floor(x0 / OUTCROP_CELL); ix < Math.floor((x0 + OUTCROP_TILE_M) / OUTCROP_CELL); ix++) {
        const x = (ix + 0.2 + 0.6 * hash(ix, iz, 170)) * OUTCROP_CELL, z = (iz + 0.2 + 0.6 * hash(ix, iz, 171)) * OUTCROP_CELL;
        const w = types.weightsAt(x, z);
        if (w.rock < 0.45 || hash(ix, iz, 172) > 0.9 || !untouched(x, z)) continue;
        const gx = terrain.heightAt(x + 1.5, z) - terrain.heightAt(x - 1.5, z), gz = terrain.heightAt(x, z + 1.5) - terrain.heightAt(x, z - 1.5);
        const g = Math.hypot(gx, gz) / 3;
        if (g < 0.05) continue; // outcrops step out of slopes
        const dx = -gx / (g * 3), dz = -gz / (g * 3); // downhill
        const slopeAngle = Math.atan(g);
        const steep = slopeAngle > 0.7; // about 40 degrees
        const kind = types.rockKind(x, z);
        const r = (k) => hash(ix, iz, 173 + k);
        let across, thick, along;
        if (kind === 'schist') { across = 4 + 3 * r(0); thick = 1.0 + 1.0 * r(1); along = 3 + 2 * r(2); }
        else if (kind === 'limestone') { across = 3.5 + 3 * r(0); thick = 0.9 + 0.8 * r(1); along = 3 + 2 * r(2); }
        else { across = 3 + 2.5 * r(0); thick = 1.6 + 1.8 * r(1); along = 2.5 + 2 * r(2); }
        if (steep) thick *= 1.8;
        // Local +z points downhill, local +x along the contour; the tilt lays the piece along the slope, a little
        // less steeply so its upper edge stands out of the ground like a ledge.
        const yaw = Math.atan2(dx, dz) + (r(3) - 0.5) * 0.4;
        const tilt = slopeAngle * (steep ? 0.6 : 0.9);
        const light = types.rockLightness(x, z);
        const lichen = kind === 'granite' && r(4) < 0.3 ? 1 : 0;
        const shape = Math.floor(r(5) * angularShapes.length);
        pieceC[shape].add(x, z, [across, thick, along], yaw, thick * (steep ? 0.4 : 0.55), [light, lichen, 0.8 + 0.3 * r(6)], tilt);
        // Bedded rock (schist and limestone) steps: a second, thinner piece just below.
        if (kind !== 'granite' && !steep && r(7) < 0.6) {
          const sx = x + dx * along * 0.6, sz = z + dz * along * 0.6;
          pieceC[(shape + 1) % angularShapes.length].add(sx, sz, [across * 0.8, thick * 0.6, along * 0.7], yaw + 0.1, thick * 0.35,
            [light, 0, 0.75 + 0.3 * r(8)], tilt);
        }
      }
    }
    pieceC.forEach((c, i) => { const m = c.mesh(angularShapes[i], outcropMat); if (m) tiles.add(m); });
    return tiles;
  }

  // Rock fins in rows along the strike, where the map says rock and along ridge crests, with turf between them
  // (Caitlin's ridge photos; review section 13). Rows are about FIN_ROW_M apart across the strike and broken into
  // runs along it. Heights 0.3 to 2 m, taller on the mapped rock than on the grassy crests. A look on real placement.
  const FIN_CELL = 1.6, FIN_ROW_M = 2.6;
  function buildFinTile(tx, tz) {
    const tiles = new THREE.Group();
    if (!finShapes.length) return tiles;
    const finC = finShapes.map(collector);
    const x0 = tx * FIN_TILE_M, z0 = tz * FIN_TILE_M;
    for (let iz = Math.floor(z0 / FIN_CELL); iz < Math.floor((z0 + FIN_TILE_M) / FIN_CELL); iz++) {
      for (let ix = Math.floor(x0 / FIN_CELL); ix < Math.floor((x0 + FIN_TILE_M) / FIN_CELL); ix++) {
        const x = (ix + hash(ix, iz, 201)) * FIN_CELL, z = (iz + hash(ix, iz, 202)) * FIN_CELL;
        const w = types.weightsAt(x, z);
        // Ridge crest: the ground 6 m to either side across the strike lies lower than here.
        const h = terrain.heightAt(x, z);
        const crest = h - 0.5 * (terrain.heightAt(x + acrossH.x * 6, z + acrossH.z * 6) + terrain.heightAt(x - acrossH.x * 6, z - acrossH.z * 6));
        const onCrest = THREE.MathUtils.smoothstep(crest, 0.3, 1.2) * (w.meadow + w.rock + w.scree);
        // Not on steep faces (fins there stuck straight out of cliffs like boards): only up to about 35 degrees.
        const sl = Math.hypot(terrain.heightAt(x + 1, z) - terrain.heightAt(x - 1, z), terrain.heightAt(x, z + 1) - terrain.heightAt(x, z - 1)) / 2;
        const where = Math.max(w.rock, 0.8 * onCrest) * (1 - THREE.MathUtils.smoothstep(sl, 0.55, 0.75));
        if (where < 0.15 || !untouched(x, z)) continue;
        // Rows across the strike, and runs and gaps along it.
        const across = (x * acrossH.x + z * acrossH.z) / FIN_ROW_M + noise2(x * 0.08, z * 0.08, 203) * 0.8;
        const along = x * acrossH.z - z * acrossH.x;
        const inRow = 1 - THREE.MathUtils.smoothstep(Math.abs(across - Math.round(across)), 0.18, 0.35);
        const run = THREE.MathUtils.smoothstep(noise2(along * 0.12 + Math.round(across) * 7.3, Math.round(across) * 3.1, 204), 0.25, 0.45);
        if (hash(ix, iz, 205) > where * inRow * run) continue;
        // Shorter on grassy crests (mostly 0.2 to 0.6 m showing), taller on mapped rock.
        const height = w.rock > 0.5 ? 0.5 + 1.5 * hash(ix, iz, 206) ** 1.6 : 0.4 + 0.6 * hash(ix, iz, 206) ** 1.6;
        const light = types.rockLightness(x, z);
        const lichen = hash(ix, iz, 207) < (light > 0.4 ? 0.7 : 0.3) ? 1 : 0;
        const shape = Math.floor(hash(ix, iz, 208) * finShapes.length);
        const s = height;
        finC[shape].add(x, z, [s * (0.8 + 0.4 * hash(ix, iz, 209)), s, s], finYaw + (hash(ix, iz, 210) - 0.5) * 0.25, 0,
          [light, lichen, 0.85 + 0.3 * hash(ix, iz, 211)], finLean * 0.3 * (0.7 + 0.6 * hash(ix, iz, 212)));
      }
    }
    finC.forEach((c, i) => { const m = c.mesh(finShapes[i], finMats[i]); if (m) tiles.add(m); });
    return tiles;
  }

  function buildStoneTile(tx, tz) {
    const tiles = new THREE.Group();
    const stoneC = stoneShapes.map(collector);
    const x0 = tx * STONE_TILE_M, z0 = tz * STONE_TILE_M;
    for (let iz = Math.floor(z0 / STONE_CELL); iz < Math.floor((z0 + STONE_TILE_M) / STONE_CELL); iz++) {
      for (let ix = Math.floor(x0 / STONE_CELL); ix < Math.floor((x0 + STONE_TILE_M) / STONE_CELL); ix++) {
        const s = stoneIn(ix, iz);
        if (s) stoneC[s.shape].add(s.x, s.z, s.scale, s.yaw, s.sink, s.colour, s.tilt);
      }
    }
    stoneC.forEach((c, i) => { const m = c.mesh(stoneShapes[i], stoneMat); if (m) tiles.add(m); });
    return tiles;
  }

  // Heaps, not an even sprinkle (Caitlin, 2026-12-01: "In real like there's piles of rocks. not just single rocks
  // scattered on a field"; "I mean like boulders"; "The contours of this might be even bigger in places"). A heap field
  // puts heap centres on a jittered grid where the ground is stony, each stretched down the slope into a tongue with a
  // wobbly outline. heapsAt(x, z) says how far inside the nearest heap a spot is (0 outside, 1 at the centre), whether
  // it is at the heap's downhill foot, and how high the heap stands there.
  //   grid: spacing of heap centres (m); seed: keeps fields apart; often(w, foot): chance a centre gets a heap;
  //   radius(h): heap radius across the slope from a random 0 to 1; stretch(h): length down the slope / width;
  //   height: how high the middle stands, as a share of the radius; wobbleScale: size of the outline wobble.
  function heapField({ grid, seed, often, radius, stretch, height, wobbleScale, reach = 1 }) {
    const memo = new Map();
    function heapIn(cx, cz) {
      const key = cx * 100003 + cz;
      if (memo.has(key)) return memo.get(key);
      let heap = null;
      const x = (cx + 0.2 + 0.6 * hash(cx, cz, seed)) * grid, z = (cz + 0.2 + 0.6 * hash(cx, cz, seed + 1)) * grid;
      const w = types.weightsAt(x, z);
      const gx = terrain.heightAt(x + 1, z) - terrain.heightAt(x - 1, z), gz = terrain.heightAt(x, z + 1) - terrain.heightAt(x, z - 1);
      const g = Math.hypot(gx, gz) || 1;
      // Foot of a slope: the ground 8 m uphill is steeper than here.
      const slope = (px, pz) => Math.hypot(terrain.heightAt(px + 1, pz) - terrain.heightAt(px - 1, pz), terrain.heightAt(px, pz + 1) - terrain.heightAt(px, pz - 1)) / 2;
      const foot = Math.max(0, slope(x + (gx / g) * 8, z + (gz / g) * 8) - g / 2);
      if (hash(cx, cz, seed + 2) < often(w, foot)) {
        // Downhill direction (heights fall that way).
        heap = { x, z, dx: -gx / g, dz: -gz / g, r: radius(hash(cx, cz, seed + 3)), stretch: stretch(hash(cx, cz, seed + 4)) };
      }
      if (memo.size > 100000) memo.clear();
      memo.set(key, heap);
      return heap;
    }
    return function heapsAt(x, z) {
      const cx0 = Math.floor(x / grid), cz0 = Math.floor(z / grid);
      let best = { inside: 0, foot: 0, lift: 0 };
      for (let cz = cz0 - reach; cz <= cz0 + reach; cz++) {
        for (let cx = cx0 - reach; cx <= cx0 + reach; cx++) {
          const p = heapIn(cx, cz);
          if (!p) continue;
          const ox = x - p.x, oz = z - p.z;
          const along = ox * p.dx + oz * p.dz, across = -ox * p.dz + oz * p.dx;
          // Wobble on the outline so heaps are not ellipses.
          const wob = 1 + 0.35 * (noise2(x * wobbleScale, z * wobbleScale, seed + 5) - 0.5) + 0.15 * (noise2(x * wobbleScale * 4, z * wobbleScale * 4, seed + 6) - 0.5);
          const d = Math.hypot(along / (p.r * p.stretch), across / p.r) / wob;
          const inside = Math.max(0, 1 - d);
          if (inside > best.inside) {
            best = { inside, foot: along > 0 ? THREE.MathUtils.smoothstep(d, 0.5, 0.95) : 0, lift: inside * inside * Math.min(1.2, p.r * height) };
          }
        }
      }
      return best;
    };
  }
  // Small-stone heaps: 0.6 to 1.6 m across, every few metres on scree.
  const pileAt = heapField({
    grid: 5, seed: 140, often: (w) => 0.85 * w.scree + 0.5 * w.rock,
    radius: (h) => 0.6 + 1.0 * h, stretch: (h) => 1.4 + 0.8 * h, height: 0.25, wobbleScale: 1.3,
  });
  // (The boulder groups and 20 to 75 m boulder fields tried earlier are gone: the geologist found no rockfall
  // deposits or block fields mapped near the pass, review 12a. Big blocks now follow the scree toes instead.)

  // Small stones in one TILE_M square: packed in heaps on scree (most) and rock, a few big ones at each heap's downhill
  // foot, smaller ones on top, the heap rising in the middle; open gravel between heaps with only the odd stone. Sizes
  // mostly 5 to 30 cm. At random angles, half sunk. Like the grass, every spot has a fixed rank and a tile builds those
  // ranked below `level`, so nearer tiles hold the same stones plus more.
  const PEBBLE_CELL = 0.14;
  function buildPebbleTile(tx, tz, level) {
    const tiles = new THREE.Group();
    const pebbleC = pebbleShapes.map(collector);
    const x0 = tx * TILE_M, z0 = tz * TILE_M;
    for (let iz = Math.floor(z0 / PEBBLE_CELL); iz < Math.floor((z0 + TILE_M) / PEBBLE_CELL); iz++) {
      for (let ix = Math.floor(x0 / PEBBLE_CELL); ix < Math.floor((x0 + TILE_M) / PEBBLE_CELL); ix++) {
        const rank = hash(ix, iz, 120);
        if (rank >= level) continue;
        const x = (ix + hash(ix, iz, 121)) * PEBBLE_CELL, z = (iz + hash(ix, iz, 122)) * PEBBLE_CELL;
        const w = types.weightsAt(x, z);
        // Not on the bare rock ledges, only on scree (see the blocks above).
        const stonyHere = 0.9 * w.scree * (1 - THREE.MathUtils.smoothstep(w.rock, 0.1, 0.4));
        if (stonyHere < 0.02) continue;
        // Small stones: in small heaps and lobes, and more of them near the rock they fall from (the top of the scree
        // holds the small stuff, review 11a).
        const pile = pileAt(x, z);
        const nearRock = types.belowRock(x, z) < 30;
        const chance = stonyHere * (pile.inside > 0 ? 0.25 * THREE.MathUtils.smoothstep(pile.inside, 0, 0.25) : nearRock ? 0.06 : 0.015);
        if (hash(ix, iz, 124) > chance || !untouched(x, z)) continue;
        // Big at the foot, small near the top of the heap and loose between heaps.
        const size = (0.05 + 0.22 * hash(ix, iz, 125) ** 2) * (1 + 0.9 * pile.foot) * (1 - 0.35 * THREE.MathUtils.smoothstep(pile.inside, 0.5, 1));
        const light = THREE.MathUtils.clamp(types.rockLightness(x, z) + (hash(ix, iz, 126) - 0.5) * 0.3, 0, 1);
        // Proportions by rock: schist flakes flat, granite chunky (review 11b).
        const flat = 0.3 + 0.5 * THREE.MathUtils.smoothstep(light, 0.3, 0.7) * (0.7 + 0.6 * hash(ix, iz, 127));
        const scale = [size * (0.9 + 0.4 * hash(ix, iz, 128)), size * flat, size * (0.7 + 0.3 * hash(ix, iz, 129))];
        const tilt = (hash(ix, iz, 130) - 0.5) * 1.4;
        pebbleC[Math.floor(hash(ix, iz, 131) * pebbleC.length)].add(x, z, scale, hash(ix, iz, 132) * 6.283,
          size * flat * 0.4 - pile.lift * (0.7 + 0.6 * hash(ix, iz, 134)), [light, rank, 0.95 + 0.4 * hash(ix, iz, 133)], tilt);
      }
    }
    pebbleC.forEach((c, i) => { const m = c.mesh(pebbleShapes[i], pebbleMat); if (m) tiles.add(m); });
    return tiles;
  }

  // ---- which tiles are needed, and building them a few at a time

  const cache = new Map();      // key -> { group, used }
  const shown = new Map();      // place -> key currently in the scene
  let wanted = [];              // [{ place, key, build, d }] nearest first
  let frameNo = 0;

  // Distance from (x, z) to the nearest point of a square tile.
  const tileDistance = (x, z, tx, tz, size) => {
    const dx = Math.max(tx * size - x, 0, x - (tx + 1) * size);
    const dz = Math.max(tz * size - z, 0, z - (tz + 1) * size);
    return Math.hypot(dx, dz);
  };

  function plan(x, z) {
    const list = [];
    const r = GRASS_OUTER_M + BUILD_AHEAD_M;
    for (let tz = Math.floor((z - r) / TILE_M); tz <= Math.floor((z + r) / TILE_M); tz++) {
      for (let tx = Math.floor((x - r) / TILE_M); tx <= Math.floor((x + r) / TILE_M); tx++) {
        const d = tileDistance(x, z, tx, tz, TILE_M);
        if (d > r) continue;
        // Build enough tufts for what the card will show anywhere in this tile, planned 6 m early so a tile is
        // rebuilt with more tufts well before it needs them. A few fixed levels keep rebuilds rare.
        const need = grassKeep(Math.max(0, d - 6));
        const level = [0.06, 0.12, 0.25, 0.5, 1].find((l) => l >= need) ?? 1;
        const withFlowers = d < FLOWER_M + 1;
        list.push({ place: `g${tx},${tz}`, key: `g${tx},${tz},${level},${withFlowers ? 1 : 0}`, d, visible: d <= GRASS_OUTER_M + 1, build: () => buildGrassTile(tx, tz, level, withFlowers) });
      }
    }
    const rp = PEBBLE_M + BUILD_AHEAD_M;
    for (let tz = Math.floor((z - rp) / TILE_M); tz <= Math.floor((z + rp) / TILE_M); tz++) {
      for (let tx = Math.floor((x - rp) / TILE_M); tx <= Math.floor((x + rp) / TILE_M); tx++) {
        const d = tileDistance(x, z, tx, tz, TILE_M);
        if (d > rp) continue;
        // Enough stones for what the card shows anywhere in this tile, planned 6 m early (see the grass).
        const need = pebbleKeep(Math.max(0, d - 6));
        const level = [0.1, 0.25, 0.5, 1].find((l) => l >= need) ?? 1;
        list.push({ place: `p${tx},${tz}`, key: `p${tx},${tz},${level}`, d, visible: d <= PEBBLE_M + 1, build: () => buildPebbleTile(tx, tz, level) });
      }
    }
    // The stone-piece outcrops are switched off while the ground itself forms the ledges (terrain.js, Caitlin's option
    // A). They covered the ledges and cost frame rate; sculpted Blender shelves are planned in their place (option C).
    // Add ?outcrops to the address to see them again.
    const ro = SHOW_OUTCROPS ? OUTCROP_M + BUILD_AHEAD_M : -1;
    for (let tz = Math.floor((z - ro) / OUTCROP_TILE_M); tz <= Math.floor((z + ro) / OUTCROP_TILE_M); tz++) {
      for (let tx = Math.floor((x - ro) / OUTCROP_TILE_M); tx <= Math.floor((x + ro) / OUTCROP_TILE_M); tx++) {
        const d = tileDistance(x, z, tx, tz, OUTCROP_TILE_M);
        if (d > ro) continue;
        list.push({ place: `o${tx},${tz}`, key: `o${tx},${tz}`, d, visible: d <= OUTCROP_M + 1, build: () => buildOutcropTile(tx, tz) });
      }
    }
    const rf = FIN_M + BUILD_AHEAD_M;
    for (let tz = Math.floor((z - rf) / FIN_TILE_M); tz <= Math.floor((z + rf) / FIN_TILE_M); tz++) {
      for (let tx = Math.floor((x - rf) / FIN_TILE_M); tx <= Math.floor((x + rf) / FIN_TILE_M); tx++) {
        const d = tileDistance(x, z, tx, tz, FIN_TILE_M);
        if (d > rf) continue;
        list.push({ place: `f${tx},${tz}`, key: `f${tx},${tz}`, d, visible: d <= FIN_M + 1, build: () => buildFinTile(tx, tz) });
      }
    }
    const rs = STONE_M + BUILD_AHEAD_M;
    for (let tz = Math.floor((z - rs) / STONE_TILE_M); tz <= Math.floor((z + rs) / STONE_TILE_M); tz++) {
      for (let tx = Math.floor((x - rs) / STONE_TILE_M); tx <= Math.floor((x + rs) / STONE_TILE_M); tx++) {
        const d = tileDistance(x, z, tx, tz, STONE_TILE_M);
        if (d > rs) continue;
        list.push({ place: `s${tx},${tz}`, key: `s${tx},${tz}`, d, visible: d <= STONE_M + 1, build: () => buildStoneTile(tx, tz) });
      }
    }
    list.sort((a, b) => a.d - b.d);
    return list;
  }

  function show(place, key) {
    const old = shown.get(place);
    if (old === key) return;
    if (old) group.remove(cache.get(old).group);
    group.add(cache.get(key).group);
    shown.set(place, key);
  }

  let lastPlan = null;

  return {
    group,
    types,
    // Call every frame with the bird's position. Builds at most BUILD_MS of tiles per frame, nearest first, including
    // tiles just beyond the edge, so they are ready (and still thinned to nothing) before they show.
    update(position) {
      frameNo++;
      focus.value.copy(position);
      const f = focus.value;
      if (!lastPlan || Math.hypot(f.x - lastPlan.x, f.z - lastPlan.z) > 1) {
        lastPlan = { x: f.x, z: f.z };
        wanted = plan(f.x, f.z);
        // Take away tiles that are no longer wanted.
        const places = new Set(wanted.filter((w) => w.visible).map((w) => w.place));
        for (const [place, key] of shown) {
          if (!places.has(place)) { group.remove(cache.get(key).group); shown.delete(place); }
        }
      }
      const start = performance.now();
      for (const w of wanted) {
        let tile = cache.get(w.key);
        if (!tile) {
          if (performance.now() - start > BUILD_MS) continue;
          tile = { group: w.build(), used: frameNo };
          cache.set(w.key, tile);
        }
        tile.used = frameNo;
        if (w.visible) show(w.place, w.key);
      }
      // Forget the oldest unused tiles once there are too many.
      if (cache.size > KEEP_TILES) {
        const inScene = new Set(shown.values());
        const old = [...cache.entries()].filter(([k]) => !inScene.has(k)).sort((a, b) => a[1].used - b[1].used);
        for (const [k, t] of old.slice(0, cache.size - KEEP_TILES)) {
          t.group.traverse((o) => { if (o.isInstancedMesh) o.dispose(); });
          cache.delete(k);
        }
      }
    },
    counts() {
      const c = { tufts: 0, flowers: 0, stones: 0, tiles: shown.size };
      for (const key of shown.values()) {
        cache.get(key).group.traverse((o) => {
          if (!o.isInstancedMesh) return;
          if (o.material === stoneMat || o.material === pebbleMat || o.material === outcropMat || finMats.includes(o.material)) c.stones += o.count;
          else if (o.material === flowerMat) c.flowers += o.count;
          else c.tufts += o.count;
        });
      }
      return c;
    },
  };
}
