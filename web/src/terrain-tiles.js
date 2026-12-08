// Cuts the three terrain meshes (near, core, far) into square tiles once, at load, so Three.js can skip the tiles that
// are outside the camera's view (frustum culling). Nothing about the look changes: every tile draws the same triangles
// with the same material and the same points; only tiles fully off screen are left out of the frame. (Caitlin chose
// frustum culling and distance culling, not occlusion culling, 2026-12-08; measurements in the culling thread.)
//
// The original meshes stay in the group, hidden, because other code reads their geometry (heightAt in terrain.js, the
// ground detail's photo lookup, the ?ground check view). Add ?notiles to the address to draw the original meshes.

import * as THREE from 'three';

// Tile size per level, in metres. A performance choice, not a look: smaller tiles skip more ground but add draw calls.
// About 8 by 8 tiles per level.
const TILE_M = { terrain_near: 320, terrain_core: 1000, terrain_far: 4500 };

export function tileTerrain(group) {
  const originals = [];
  group.traverse((o) => { if (o.isMesh && TILE_M[o.name]) originals.push(o); });
  group.updateMatrixWorld(true);
  const stats = {};
  for (const mesh of originals) {
    const g = mesh.geometry;
    const pos = g.attributes.position;
    const index = g.index ? g.index.array : null;
    const triCount = index ? index.length / 3 : pos.count / 3;
    const vertexAt = (k) => (index ? index[k] : k);
    const size = TILE_M[mesh.name];
    const v = new THREE.Vector3();

    // Which tile each triangle falls in, by its centre in scene metres.
    const tiles = new Map();
    for (let t = 0; t < triCount; t++) {
      let cx = 0, cz = 0;
      for (let k = 0; k < 3; k++) {
        v.fromBufferAttribute(pos, vertexAt(3 * t + k)).applyMatrix4(mesh.matrixWorld);
        cx += v.x; cz += v.z;
      }
      const key = `${Math.floor(cx / 3 / size)},${Math.floor(cz / 3 / size)}`;
      let list = tiles.get(key);
      if (!list) { list = []; tiles.set(key, list); }
      list.push(t);
    }

    // One mesh per tile. The tiles share the original's points, normals and photo coordinates (stored once on the
    // graphics card); each has its own list of triangles and its own bounding sphere, which is what culling tests.
    const IndexArray = pos.count > 65535 ? Uint32Array : Uint16Array;
    for (const [key, list] of tiles) {
      const tileIndex = new IndexArray(list.length * 3);
      const box = new THREE.Box3();
      list.forEach((t, j) => {
        for (let k = 0; k < 3; k++) {
          const i = vertexAt(3 * t + k);
          tileIndex[3 * j + k] = i;
          box.expandByPoint(v.fromBufferAttribute(pos, i));
        }
      });
      const tileGeometry = new THREE.BufferGeometry();
      for (const [name, attribute] of Object.entries(g.attributes)) tileGeometry.setAttribute(name, attribute);
      tileGeometry.setIndex(new THREE.BufferAttribute(tileIndex, 1));
      tileGeometry.boundingBox = box;
      tileGeometry.boundingSphere = box.getBoundingSphere(new THREE.Sphere());
      const tile = new THREE.Mesh(tileGeometry, mesh.material);
      tile.name = `${mesh.name}_tile_${key}`;
      tile.position.copy(mesh.position);
      tile.quaternion.copy(mesh.quaternion);
      tile.scale.copy(mesh.scale);
      tile.castShadow = mesh.castShadow;
      tile.receiveShadow = mesh.receiveShadow;
      tile.renderOrder = mesh.renderOrder;
      mesh.parent.add(tile);
    }
    mesh.visible = false;
    stats[mesh.name] = { triangles: triCount, tiles: tiles.size };
  }
  console.info('Terrain tiles:', stats);
  return stats;
}
