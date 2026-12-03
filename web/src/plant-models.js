// Loads the tree and shrub models from world/exports/trees/ (world/source/trees/README.md).
//
// Generic on purpose, so realistic models can replace the drafts later with no code change: each file
// <name>.glb holds its variants as objects named <name>_1, <name>_2, <name>_3 (any count), each standing on its own
// origin at the stem base, in metres, +y up. A variant may have several parts (bark and leaves, each with its own
// material); every part becomes its own instanced mesh.
// Optional extras, each picked up when present:
//   <name>_lod1.glb  a lighter copy (variants <name>_lod1_1, ...) drawn at middle distance. Only looked for when asked
//                    (the species list in `withLod1`), so missing files never show as load errors.
//   cards/cards.json a far card for the species (plant-cards.js): an upright card, or a flat mat for the species in
//                    `flatCards`. Without a card a species keeps its far stand-in cushion (vegetation.js).

import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { loadCard } from './plant-cards.js';

// Variants of one species: [{ parts: [{ geometry, material }], size: Vector3 }], in name order.
async function loadVariants(url, name) {
  const gltf = await new GLTFLoader().loadAsync(url);
  gltf.scene.updateMatrixWorld(true);
  const pattern = new RegExp(`^${name}_(\\d+)$`);
  const variants = [];
  gltf.scene.traverse((node) => {
    const match = node.name.match(pattern);
    if (!match) return;
    const parts = [];
    const box = new THREE.Box3();
    // Parts are placed relative to the variant's own origin, so variants stacked in the file all land on one spot.
    const toVariant = new THREE.Matrix4().copy(node.matrixWorld).invert();
    node.traverse((o) => {
      if (!o.isMesh) return;
      const geometry = o.geometry.clone().applyMatrix4(new THREE.Matrix4().multiplyMatrices(toVariant, o.matrixWorld));
      geometry.computeBoundingBox();
      box.union(geometry.boundingBox);
      parts.push({ geometry, material: o.material });
    });
    if (parts.length) variants.push({ name: node.name, order: Number(match[1]), parts, size: box.getSize(new THREE.Vector3()) });
  });
  if (!variants.length) throw new Error(`${url} has no meshes named ${name}_1, ${name}_2, ...`);
  return variants.sort((a, b) => a.order - b.order);
}

// Average colour of a texture's visible (non-transparent) pixels, in linear light. Null if it cannot be read.
function textureColour(texture) {
  const image = texture?.image;
  if (!image) return null;
  const n = 32;
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = n;
  const ctx = canvas.getContext('2d', { willReadFrequently: true });
  ctx.drawImage(image, 0, 0, n, n);
  const px = ctx.getImageData(0, 0, n, n).data;
  let r = 0, g = 0, b = 0, w = 0;
  for (let i = 0; i < px.length; i += 4) {
    const a = px[i + 3] / 255;
    r += px[i] * a; g += px[i + 1] * a; b += px[i + 2] * a; w += a;
  }
  if (w === 0) return null;
  return new THREE.Color().setRGB(r / w / 255, g / w / 255, b / w / 255, THREE.SRGBColorSpace);
}

// The colour that stands for a species from afar: its largest part's base colour, times its picture's average
// colour and its average vertex colour when it has them. Works wherever a model keeps its hue: in the material
// (the first drafts), in a leaf picture or in the vertex colours (the later shrubs).
function mainColour(variant) {
  const biggest = variant.parts.reduce((a, b) => (b.geometry.attributes.position.count > a.geometry.attributes.position.count ? b : a));
  const colour = biggest.material.color.clone();
  const picture = textureColour(biggest.material.map);
  if (picture) colour.multiply(picture);
  const vertexColours = biggest.geometry.attributes.color;
  if (vertexColours && biggest.material.vertexColors) {
    const sum = new THREE.Color(0, 0, 0);
    for (let i = 0; i < vertexColours.count; i++) {
      sum.r += vertexColours.getX(i); sum.g += vertexColours.getY(i); sum.b += vertexColours.getZ(i);
    }
    colour.multiply(sum.multiplyScalar(1 / vertexColours.count));
  }
  return colour;
}

export async function loadPlantModels({ baseUrl, species, cardsFile, withLod1 = [], flatCards = [] }) {
  const cards = await fetch(`${baseUrl}/${cardsFile}`).then((r) => (r.ok ? r.json() : null)).catch(() => null);
  const cardDir = `${baseUrl}/${cardsFile.slice(0, cardsFile.lastIndexOf('/') + 1)}`;

  const models = {};
  await Promise.all(species.map(async (name) => {
    const variants = await loadVariants(`${baseUrl}/${name}.glb`, name);
    const lod1 = withLod1.includes(name) ? await loadVariants(`${baseUrl}/${name}_lod1.glb`, `${name}_lod1`) : null;
    const card = await loadCard(cards?.cards?.[name], cardDir, flatCards.includes(name));
    models[name] = { variants, lod1, colour: mainColour(variants[0]), card };
  }));
  return models;
}
