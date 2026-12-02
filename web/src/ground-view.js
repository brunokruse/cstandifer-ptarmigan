// Ground-type view for checking, not for visitors. Tints the near area (2.5 km around the pass) with a small key.
//   ?ground      what the game uses: scree, rock, shrubs and meadow, with the natural edges from ground-types.js
//   ?ground=raw  the land-cover map as built by world/source/terrain/ground_types.py, cell by cell (square edges)
//   ?ground=ledges  the rock-ledge height offset (outcrop_ledges.py): red raised, blue lowered, grey none
// Raw values 5 and 6 are OUR RULE (French bare ground split by slope), not mapped data; the key says so.
// The colours are a debugging key, not the game's look.

import * as THREE from 'three';

const RAW_COLOURS = {
  0: '#9bc25a', 1: '#8c8c96', 2: '#b9b9be', 3: '#5a506e', 4: '#9682aa', 5: '#e68c3c', 6: '#aa3c28',
  7: '#287838', 8: '#0a461e', 9: '#286edc', 10: '#50c8c8', 11: '#f0f03c', 12: '#ffffff',
};
// [scree, rock, shrub, meadow], the same order as ground-types.js.
const KIND_COLOURS = ['#9a9aa6', '#5a3f7a', '#1f6b35', '#9bc25a'];
const KIND_NAMES = ['scree', 'rock', 'shrubs', 'meadow'];

export function createGroundView({ terrain, types, raw, ledges = false }) {
  const step = raw ? 1 : 2;
  const n = 2500 / step;
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = n;
  const ctx = canvas.getContext('2d');
  const pixels = ctx.createImageData(n, n);
  const rawRgb = Object.fromEntries(Object.entries(RAW_COLOURS).map(([k, hex]) => [k, new THREE.Color(hex)]));
  const kindRgb = KIND_COLOURS.map((hex) => new THREE.Color(hex));
  const c = new THREE.Color();
  for (let r = 0; r < n; r++) {
    for (let col = 0; col < n; col++) {
      const x = -1250 + col * step, z = -1000 + r * step;
      if (ledges) {
        const o = terrain.ledgeAt(x, z) / 1.5;
        c.setRGB(0.5 + Math.max(0, o) * 0.5, 0.5 - Math.abs(o) * 0.3, 0.5 + Math.max(0, -o) * 0.5);
      } else if (raw) {
        c.copy(rawRgb[types.rawAt(x, z)] ?? rawRgb[0]);
      } else {
        const w = types.pointWeights(x, z);
        c.setRGB(0, 0, 0);
        for (let k = 0; k < 4; k++) { c.r += kindRgb[k].r * w[k]; c.g += kindRgb[k].g * w[k]; c.b += kindRgb[k].b * w[k]; }
      }
      const i = (r * n + col) * 4;
      pixels.data[i] = c.r * 255; pixels.data[i + 1] = c.g * 255; pixels.data[i + 2] = c.b * 255; pixels.data[i + 3] = 255;
    }
  }
  ctx.putImageData(pixels, 0, 0);
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.magFilter = raw ? THREE.NearestFilter : THREE.LinearFilter;

  // A copy of the drawn near ground, painted with the map. Map row 0 is the north edge (z = -1000).
  let near = null;
  terrain.group.traverse((o) => { if (o.isMesh && o.name === 'terrain_near') near = o; });
  const geometry = near.geometry.clone();
  const pos = geometry.attributes.position;
  const uv = new Float32Array(pos.count * 2);
  for (let i = 0; i < pos.count; i++) {
    uv[2 * i] = (pos.getX(i) + 1250) / 2500;
    uv[2 * i + 1] = 1 - (pos.getZ(i) + 1000) / 2500;
  }
  geometry.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  const material = new THREE.MeshBasicMaterial({
    map: texture, transparent: true, opacity: 0.6, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2,
  });
  const mesh = new THREE.Mesh(geometry, material);
  mesh.matrix.copy(near.matrixWorld);
  mesh.matrixAutoUpdate = false;
  mesh.renderOrder = 1;

  const swatch = (hex) => `<span style="display:inline-block;width:10px;height:10px;background:${hex};margin-right:6px"></span>`;
  const key = document.createElement('div');
  key.style.cssText = 'position:fixed;left:8px;bottom:48px;font:12px/1.5 system-ui;background:#000c;color:#fff;padding:6px 8px;z-index:9;border-radius:4px;max-width:340px';
  key.innerHTML = ledges
    ? '<b>Rock ledges (check view)</b><br>' + swatch('#ff8080') + 'ground raised<br>' + swatch('#8080ff') + 'ground lowered<br><i>Placement from the rock map; step shape a look, not data</i>'
    : raw
    ? '<b>Ground types, raw map (check view)</b><br>' + Object.entries(types.legend.values)
      .map(([v, { name }]) => swatch(RAW_COLOURS[v]) + name).join('<br>') + `<br><i>"our rule": ${types.legend.our_rule}</i>`
    : '<b>Ground types as the game uses them (check view)</b><br>' + KIND_NAMES.map((name, k) => swatch(KIND_COLOURS[k]) + name).join('<br>')
      + '<br><i>Edges softened with noise (a look, not data). Raw map: ?ground=raw</i>';
  document.body.append(key);

  return { mesh };
}
