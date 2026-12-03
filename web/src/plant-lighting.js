// Cheaper light for trees and shrubs, for the frame rate inside the forest (2026-12-02).
//
// The plants came from Blender as physically based materials (MeshStandardMaterial). Inside the forest, at Retina
// pixels, shading their leaves was most of the frame (web/README.md). The simple version uses Lambert shading (the
// same sun and hemisphere light) and adds the sky's light as a fixed colour from above and from below, measured once
// from the scene's sky (the environment map that lights the terrain): soft light on every leaf, plus the pale sheen
// of the sky on leaves seen edge-on, worked out the way the full shading does it but without its texture lookups.
// The sun's own glint on leaves is left out. A look choice: config.js, vegetation.simpleLighting, switches it off.

import * as THREE from 'three';

// The soft sky light a white, fully rough surface gets facing up and facing down. Measured by drawing one such
// square into a 1 x 1 pixel picture for each direction.
export function measureSkyLight(renderer, environment) {
  const target = new THREE.WebGLRenderTarget(1, 1, { type: THREE.FloatType });
  const scene = new THREE.Scene();
  scene.environment = environment;
  const square = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.MeshStandardMaterial({ color: 'white', roughness: 1, metalness: 0 }));
  scene.add(square);
  const camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0.1, 10);
  camera.up.set(0, 0, -1);
  const pixel = new Float32Array(4);
  const previous = renderer.getRenderTarget();

  const read = (facing) => {
    square.rotation.x = -facing * Math.PI / 2; // facing 1: up, -1: down
    camera.position.set(0, facing * 5, 0);
    camera.lookAt(0, 0, 0);
    renderer.setRenderTarget(target);
    renderer.render(scene, camera);
    renderer.readRenderTargetPixels(target, 0, 0, 1, 1, pixel);
    return new THREE.Color(pixel[0], pixel[1], pixel[2]);
  };
  const light = { up: read(1), down: read(-1) };

  renderer.setRenderTarget(previous);
  target.dispose();
  square.geometry.dispose();
  square.material.dispose();
  return light;
}

// The simple stand-in for one of the plants' materials: same picture, colour, vertex colours and cut-out.
// skyStrength is the share of sky light it gets (the old material's envMapIntensity).
export function simpleMaterial(source, skyStrength) {
  const material = new THREE.MeshLambertMaterial({
    map: source.map,
    color: source.color,
    vertexColors: source.vertexColors,
    alphaTest: source.alphaTest,
    side: source.side,
  });
  material.name = source.name;
  material.userData.skyStrength = skyStrength;
  material.userData.roughness = source.roughness ?? 1;
  return material;
}

// GLSL added to a simple material's fragment shader, after the lights. The sky colour is blended from the "down"
// colour to the "up" colour by direction. Soft light: by the way the surface faces. Sheen: by the direction it
// mirrors, weighted the way the full shading weights a non-metal surface's reflection (the same short formula as
// DFGApprox in three.js, after Karis 2014, with the usual 4% reflectance head-on).
export const SKY_LIGHT_PARS_GLSL = /* glsl */ `
uniform vec3 uSkyUp;
uniform vec3 uSkyDown;
uniform float uSkyStrength;
uniform float uPlantRoughness;
vec2 plantDFG(vec3 n, vec3 v, float roughness) {
  float dotNV = clamp(dot(n, v), 0.0, 1.0);
  vec4 r = roughness * vec4(-1.0, -0.0275, -0.572, 0.022) + vec4(1.0, 0.0425, 1.04, -0.04);
  float a004 = min(r.x * r.x, exp2(-9.28 * dotNV)) * r.x + r.y;
  return vec2(-1.04, 1.04) * a004 + r.zw;
}
`;
export const SKY_LIGHT_GLSL = /* glsl */ `
  vec3 plantWorldNormal = inverseTransformDirection(normal, viewMatrix);
  vec3 plantMirror = inverseTransformDirection(reflect(-geometryViewDir, normal), viewMatrix);
  vec2 plantSheen = plantDFG(normal, geometryViewDir, uPlantRoughness);
  reflectedLight.indirectDiffuse += mix(uSkyDown, uSkyUp, 0.5 + 0.5 * plantWorldNormal.y) * diffuseColor.rgb * uSkyStrength;
  // Lambert shading adds up diffuse light only, so the sheen joins it there.
  reflectedLight.indirectDiffuse += mix(uSkyDown, uSkyUp, 0.5 + 0.5 * plantMirror.y) * (0.04 * plantSheen.x + plantSheen.y) * uSkyStrength;
`;
