// Far cards for trees and shrubs: flat pictures of a plant, drawn instead of the 3D model in the distance.
// The pictures and their sizes come from world/exports/trees/cards/cards.json (world/source/trees/README.md).
//
// Two kinds:
//   upright  one upright quad that turns about the vertical to face the camera, showing whichever of the plant's two
//            side pictures was taken closest to the view: `file` (seen from local +z, picture right = +x) or
//            `file_90` (seen from local +x, picture right = -z), mirrored when seen from behind. Both pictures are
//            packed side by side into one texture; the shader picks the half (vegetation-shader.js).
//            Not the two-quad cross the world builder suggested: on Apple graphics the cross's extra triangles
//            (hundreds of thousands of far plants) cost far more than they add (web/README.md, 2026-12-02).
//   flat     one quad lying on the ground (`file_top`), picture top toward local -z, picture right toward +x, raised
//            a few centimetres. Used for low mats (juniper) whose side view is only a thin strip.

import * as THREE from 'three';

// Empty pixels between the two pictures in the packed texture, so blurred (mipmapped) far copies do not bleed.
const ATLAS_GAP_PX = 8;

function loadImage(url) {
  return new Promise((resolve, reject) => {
    const image = new Image();
    image.onload = () => resolve(image);
    image.onerror = () => reject(new Error(`Could not load ${url}`));
    image.src = url;
  });
}

function pictureTexture(image) {
  const texture = image.isTexture ? image : new THREE.Texture(image);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.needsUpdate = true;
  return texture;
}

// A quad from four corners (in order: bottom left, bottom right, top right, top left) and its picture's u range.
function quad(corners, u0, u1, normal) {
  const positions = corners.flat();
  const uvs = [u0, 0, u1, 0, u1, 1, u0, 1];
  const normals = [0, 1, 2, 3].flatMap(() => normal);
  return { positions, uvs, normals, index: [0, 1, 2, 0, 2, 3] };
}

function mergeQuads(quads) {
  const geometry = new THREE.BufferGeometry();
  const index = [];
  quads.forEach((q, i) => index.push(...q.index.map((k) => k + i * 4)));
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(quads.flatMap((q) => q.positions), 3));
  geometry.setAttribute('uv', new THREE.Float32BufferAttribute(quads.flatMap((q) => q.uvs), 2));
  geometry.setAttribute('normal', new THREE.Float32BufferAttribute(quads.flatMap((q) => q.normals), 3));
  geometry.setIndex(index);
  return geometry;
}

// The upright card. Without a `file_90` picture both views use the front picture.
async function uprightCard(entry, dir) {
  const front = await loadImage(dir + entry.file);
  const side = entry.file_90 ? await loadImage(dir + entry.file_90) : front;
  const canvas = document.createElement('canvas');
  canvas.width = front.width + ATLAS_GAP_PX + side.width;
  canvas.height = Math.max(front.height, side.height);
  const ctx = canvas.getContext('2d');
  // Both pictures sit on the bottom edge; uv v runs bottom to top, so a shorter one only loses empty sky.
  ctx.drawImage(front, 0, canvas.height - front.height);
  ctx.drawImage(side, front.width + ATLAS_GAP_PX, canvas.height - side.height);

  const w = entry.width_m / 2;
  const y0 = -entry.base_at_bottom_m;
  const y1 = entry.height_m - entry.base_at_bottom_m;
  // u runs 0 to 1 across the quad; the shader maps it into the front or the side half of the texture.
  const geometry = mergeQuads([quad([[-w, y0, 0], [w, y0, 0], [w, y1, 0], [-w, y1, 0]], 0, 1, [0, 0, 1])]);
  return {
    geometry,
    map: pictureTexture(new THREE.CanvasTexture(canvas)),
    // Where the front picture ends and the side picture starts, as shares of the texture's width.
    halves: [front.width / canvas.width, (front.width + ATLAS_GAP_PX) / canvas.width],
  };
}

// The flat mat lying on the ground.
async function flatCard(entry, dir) {
  const image = await loadImage(dir + entry.file_top);
  const x = entry.top_width_m / 2;
  const z = entry.top_depth_m / 2;
  const y = entry.top_lift_m;
  // Picture bottom toward +z, top toward -z, right toward +x.
  const geometry = mergeQuads([quad([[-x, y, z], [x, y, z], [x, y, -z], [-x, y, -z]], 0, 1, [0, 1, 0])]);
  return { geometry, map: pictureTexture(image) };
}

// The card a species is drawn with far away, or null if cards.json has none for it.
// wantFlat: the species is listed in config (vegetation.shrubs.flatCards) and its entry has a top picture.
export async function loadCard(entry, dir, wantFlat) {
  if (!entry) return null;
  const flat = wantFlat && entry.file_top;
  const card = flat ? await flatCard(entry, dir) : await uprightCard(entry, dir);
  return { ...card, kind: flat ? 'flat' : 'upright' };
}
