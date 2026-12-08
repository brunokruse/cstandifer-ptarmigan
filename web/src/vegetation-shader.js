// The graphics-card side of the trees and shrubs: how big each plant is drawn this year, and the swaps between the
// distance bands (full model, lighter model, far card). Done here, per plant, so the year can move every frame with no work on the
// main processor.
//
// Each plant carries four numbers (instance attribute aPlant), made by vegetation-layers.js (plantNumbers):
//   x  which driving maps it is in, one bit per map (bit 0 is the track's first year)
//   y  its track: 0 French side, 1 Swiss side
//   z  before the track's first map, the year it is full grown (an assumption from data.json; 0 when not used)
//   w  after the track's last map, the year it is full grown (an assumption from data.json; 0 when none)
// On a data year (the whole calendar year) the plant is exactly as that map says. Between two maps, a plant that
// differs grows (or shrinks) at a steady rate across the whole gap, from nothing at the end of the first data year
// to full size at the start of the next, or the other way round (Caitlin, 2026-12-03). Plants in both maps stay full.
// A placeholder transition: the years between are not mapped.
// Before a track's first map and after its last, each track has a mode (vegetation-layers.js): 0 bare, 1 the map
// held, 2 an assumption that grows each plant over uGrowYears up to its own full-grown year (z or w), never starting
// before the track's grow-from year (before the first map) or the end of the last map year (after it).
//
// Young trees climbing after today (tree-climb.js) use a second rule, CLIMB_GLSL, with their own numbers:
//   x  the year the climbing front reaches the tree's height
//   y  which futures allow it, one bit per future (it stands below that future's forest limit)
// From that year the tree grows steadily to its full young size over uGrowYears, on the chosen future only.

import * as THREE from 'three';
import { SKY_LIGHT_GLSL, SKY_LIGHT_PARS_GLSL } from './plant-lighting.js';

// Most driving maps a track can have. The longest tracks now (Swiss forest and scrub) have four.
export const MAX_MAPS = 8;

const PRESENCE_GLSL = /* glsl */ `
uniform float uYears[${2 * MAX_MAPS}];
uniform vec2 uCounts;
uniform vec2 uBeforeMode;
uniform vec2 uAfterMode;
uniform vec2 uGrowFrom;
uniform float uGrowYears;

float mapBit(int bits, int i) { return float((bits >> i) & 1); }
float perTrack(vec2 v, int track) { return track == 0 ? v.x : v.y; }

// Full grown in year 'full': starts uGrowYears earlier, never before 'from'. Already full by 'from': simply there.
// The same rule as grownBy in vegetation-layers.js.
float grownBy(float full, float from) {
  if (full <= from) return 1.0;
  float start = max(from, full - uGrowYears);
  return clamp((uYear - start) / max(full - start, 0.001), 0.0, 1.0);
}

// 0 (not there) to 1 (full size) for this plant in this year.
float plantPresence(vec4 plant) {
  int bits = int(plant.x + 0.5);
  int track = int(plant.y + 0.5);
  int n = int(perTrack(uCounts, track));
  if (n == 0) return 0.0;
  int o = track * ${MAX_MAPS};
  float first = uYears[o];
  float last = uYears[o + n - 1];
  if (uYear < first) {
    float mode = perTrack(uBeforeMode, track);
    if (mapBit(bits, 0) < 0.5 || mode < 0.5) return 0.0;
    return mode < 1.5 ? 1.0 : grownBy(plant.z, perTrack(uGrowFrom, track));
  }
  if (uYear >= last + 1.0) {
    float mode = perTrack(uAfterMode, track);
    if (mapBit(bits, n - 1) > 0.5) return mode > 0.5 ? 1.0 : 0.0;
    return (mode > 1.5 && plant.w > 0.0) ? grownBy(plant.w, last + 1.0) : 0.0;
  }
  for (int i = 0; i < ${MAX_MAPS}; i++) {
    if (i >= n - 1) break;
    float next = uYears[o + i + 1];
    if (uYear < next) {
      // The gap runs from the end of this data year to the start of the next.
      float start = uYears[o + i] + 1.0;
      float span = max(next - start, 0.001);
      float t = clamp((uYear - start) / span, 0.0, 1.0); // 0 during the first data year, 1 at the next
      return mix(mapBit(bits, i), mapBit(bits, i + 1), t);
    }
  }
  return mapBit(bits, n - 1);
}
`;

// Young trees above today's forest (tree-climb.js): nothing until the climbing front reaches the tree's height on
// the chosen future, then a steady growth to full young size over uGrowYears. uFuture is the chosen future's bit,
// 0 before today or with no future chosen.
const CLIMB_GLSL = /* glsl */ `
uniform float uFuture;
uniform float uGrowYears;

float plantPresence(vec4 plant) {
  int allowed = int(plant.y + 0.5) & int(uFuture + 0.5);
  if (allowed == 0) return 0.0;
  return clamp((uYear - plant.x) / uGrowYears, 0.0, 1.0);
}
`;

// Shared by both rules: the plant's numbers, the clock's year and the distance bands.
const BAND_GLSL = /* glsl */ `
attribute vec4 aPlant;
uniform float uYear;
uniform vec2 uBandIn;
uniform vec2 uBandOut;
varying vec2 vBand;

// Which share of this band is drawn at the plant's distance from the camera:
//   x  fading in  (0 nearer than uBandIn.x, 1 beyond uBandIn.y)
//   y  fading out (1 nearer than uBandOut.x, 0 beyond uBandOut.y)
// Neighbouring bands share their fade distances, so one band fades out exactly as the next fades in.
vec2 plantBand() {
  vec3 base = (modelMatrix * instanceMatrix * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
  float d = distance(base, cameraPosition);
  return vec2(smoothstep(uBandIn.x, uBandIn.y, d), 1.0 - smoothstep(uBandOut.x, uBandOut.y, d));
}
`;

// Screen-door fade: drops a share of pixels in a fixed fine pattern, so the swap between bands needs no transparency
// sorting. The band fading out keeps the pixels whose pattern value is low, the band fading in the ones whose value
// is high, so between them every pixel is drawn exactly once.
const DITHER_GLSL = /* glsl */ `
varying vec2 vBand;
float plantDither(vec2 p) { return fract(52.9829189 * fract(dot(p, vec2(0.06711056, 0.00583715)))); }
`;
const DITHER_TEST = /* glsl */ `
  float plantPattern = plantDither(gl_FragCoord.xy);
  if (plantPattern < 1.0 - vBand.x || plantPattern >= vBand.y) discard;
`;

// Every plant (model or card) is scaled about its base by the year, and collapsed to nothing outside its band, so
// the graphics card skips its pixels.
const PLANT_VERTEX = /* glsl */ `
  vec3 transformed = vec3(position);
  vBand = plantBand();
  float plantGrow = plantPresence(aPlant) * step(0.001, min(vBand.x, vBand.y));
  transformed *= plantGrow;
`;

// An upright card (plant-cards.js) turned about the vertical to face the camera (it never tips over). It shows the
// side picture taken closest to the view: the front one (taken from the plant's local +z) or the side one (from
// local +x), mirrored when the camera is behind it. Stretched by the plant's own scale (width from the instance's
// x axis, height from its y axis) and by the year.
const UPRIGHT_VERTEX = /* glsl */ `
  mat4 plantToWorld = modelMatrix * instanceMatrix;
  vec3 plantBase = (plantToWorld * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
  vec3 toCamera = cameraPosition - plantBase;
  toCamera.y = 0.0;
  toCamera = length(toCamera) > 0.001 ? normalize(toCamera) : vec3(0.0, 0.0, 1.0);
  vec3 cardRight = vec3(toCamera.z, 0.0, -toCamera.x);
  // Which picture: compare the view with the directions the two pictures were taken from.
  float seenFront = dot(toCamera, normalize((plantToWorld * vec4(0.0, 0.0, 1.0, 0.0)).xyz));
  float seenSide = dot(toCamera, normalize((plantToWorld * vec4(1.0, 0.0, 0.0, 0.0)).xyz));
  bool useFront = abs(seenFront) >= abs(seenSide);
  float u = (useFront ? seenFront : seenSide) < 0.0 ? 1.0 - uv.x : uv.x;
  vMapUv = vec2(useFront ? u * uCardHalves.x : mix(uCardHalves.y, 1.0, u), uv.y);
  vec3 cardPoint = plantBase + (cardRight * position.x * length(instanceMatrix[0].xyz)
                              + vec3(0.0, position.y * length(instanceMatrix[1].xyz), 0.0)) * plantGrow;
  vec4 mvPosition = viewMatrix * vec4(cardPoint, 1.0);
  gl_Position = projectionMatrix * mvPosition;
`;

// Adds the year and distance rules to a material. band: { in: [from, to], out: [from, to] } in metres, where this
// material's plants fade in and out (see config.js, vegetation). kind:
//   'model'    a 3D model (or the cushion stand-in), lit normally
//   'flat'     a flat card lying on the ground, lit as if it faced up (its picture already holds soft light)
//   'upright'  an upright card facing the camera (UPRIGHT_VERTEX), lit as if it faced up; halves gives where the
//              front and side pictures sit in its texture
// presence: 'maps' (forest and scrub from the real maps) or 'climb' (young trees after today, tree-climb.js).
export function addPlantShader(material, uniforms, kind, band, halves = [1, 0], presence = 'maps') {
  const bandUniforms = {
    uBandIn: { value: new THREE.Vector2(...band.in) },
    uBandOut: { value: new THREE.Vector2(...band.out) },
    uCardHalves: { value: new THREE.Vector2(...halves) },
    uSkyStrength: { value: material.userData.skyStrength ?? 0 },
    uPlantRoughness: { value: material.userData.roughness ?? 1 },
  };
  const simple = material.isMeshLambertMaterial; // plant-lighting.js
  const isCard = kind !== 'model';
  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, uniforms, bandUniforms);
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', `#include <common>\n${BAND_GLSL}\n${presence === 'climb' ? CLIMB_GLSL : PRESENCE_GLSL}`)
      .replace('#include <begin_vertex>', PLANT_VERTEX);
    if (kind === 'upright') {
      shader.vertexShader = shader.vertexShader
        .replace('#include <common>', '#include <common>\nuniform vec2 uCardHalves;')
        .replace('#include <project_vertex>', UPRIGHT_VERTEX);
    }
    if (isCard) {
      // Light the card as if it faced up, the same from every side (its picture already holds soft light).
      shader.vertexShader = shader.vertexShader.replace('#include <beginnormal_vertex>', 'vec3 objectNormal = vec3(0.0, 1.0, 0.0);');
      // Keep far cards solid. A card shrinks to a few pixels far away, where the blurred (mipmapped) picture's alpha
      // drops under the alpha test and whole trees vanish. This raises alpha with the mip level so they stay.
      shader.fragmentShader = shader.fragmentShader.replace('#include <alphatest_fragment>', `
        vec2 texels = vMapUv * vec2(textureSize(map, 0));
        float mip = max(0.0, 0.5 * log2(max(dot(dFdx(texels), dFdx(texels)), dot(dFdy(texels), dFdy(texels)))));
        diffuseColor.a *= 1.0 + mip * 0.25;
        #include <alphatest_fragment>`);
    }
    if (simple) {
      shader.fragmentShader = shader.fragmentShader
        .replace('#include <common>', `#include <common>\n${SKY_LIGHT_PARS_GLSL}`)
        .replace('#include <lights_fragment_end>', `#include <lights_fragment_end>\n${SKY_LIGHT_GLSL}`);
    }
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>\n${DITHER_GLSL}`)
      .replace('#include <clipping_planes_fragment>', `#include <clipping_planes_fragment>\n${DITHER_TEST}`);
  };
  material.customProgramCacheKey = () => `plant-${kind}-${presence}-${simple ? 'simple' : 'standard'}`;
  return material;
}

// One set of uniforms per layer (forest or scrub): its tracks' years and their rules before the first map and after
// the last one (vegetation-layers.js), the clock's year, and the sky light for the simple plant materials
// (plant-lighting.js; black when they are off). growYears: config.js vegetation.assumedGrowYears.
const MODE = { none: 0, hold: 1, grow: 2 };
export function createLayerUniforms(steps, trackRules, { growYears, skyLight }) {
  const years = new Float32Array(2 * MAX_MAPS);
  const counts = new THREE.Vector2();
  const beforeMode = new THREE.Vector2();
  const afterMode = new THREE.Vector2();
  const growFrom = new THREE.Vector2();
  steps.forEach((trackSteps, track) => {
    if (trackSteps.length > MAX_MAPS) throw new Error(`More than ${MAX_MAPS} driving maps on one track`);
    trackSteps.forEach((s, i) => { years[track * MAX_MAPS + i] = s.year; });
    counts.setComponent(track, trackSteps.length);
    const { before, after } = trackRules[track];
    beforeMode.setComponent(track, MODE[before.mode]);
    afterMode.setComponent(track, MODE[after.mode]);
    growFrom.setComponent(track, before.info?.grow_from_year ?? 0);
  });
  return {
    uYears: { value: years },
    uCounts: { value: counts },
    uBeforeMode: { value: beforeMode },
    uAfterMode: { value: afterMode },
    uGrowFrom: { value: growFrom },
    uGrowYears: { value: growYears },
    uYear: { value: 0 },
    uSkyUp: { value: skyLight?.up ?? new THREE.Color(0, 0, 0) },
    uSkyDown: { value: skyLight?.down ?? new THREE.Color(0, 0, 0) },
  };
}

// The uniforms for the young climbing trees (tree-climb.js): the clock's year, the chosen future's bit (set each
// frame by vegetation.js), how many years a young tree takes to reach its full young size, and the sky light.
export function createClimbUniforms({ growYears, skyLight }) {
  return {
    uYear: { value: 0 },
    uFuture: { value: 0 },
    uGrowYears: { value: growYears },
    uSkyUp: { value: skyLight?.up ?? new THREE.Color(0, 0, 0) },
    uSkyDown: { value: skyLight?.down ?? new THREE.Color(0, 0, 0) },
  };
}
