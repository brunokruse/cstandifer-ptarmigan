// The projected natural forest limit (FOEN upper timberline model), drawn after today on the chosen future's
// pathway: a soft dashed line on the ground along the top edge of the area where climate would allow forest, with a
// text label on screen. Swiss side only. It does not move any tree: trees stay on their maps (vegetation.js).
//
// Facts come from files, never from this code:
//   data/data.json  timberline_projections: per future, the period, pathway, model, status, sources and mask name
//   world/exports/vegetation/timberline_<mask>_core_10m.png: 255 below that period's natural limit
//   world/exports/vegetation/side_ch_core_10m.png: the Swiss side (the model has no values in France)
// How it looks (width, dashes, colour) and how fast it fades in are look choices in config.js (timberline).

import * as THREE from 'three';

// One greyscale PNG as 0 to 1 values (red channel), with its size.
async function loadMask(url) {
  const image = new Image();
  image.src = url;
  await image.decode();
  const canvas = document.createElement('canvas');
  canvas.width = image.width;
  canvas.height = image.height;
  const ctx = canvas.getContext('2d', { willReadFrequently: true });
  ctx.drawImage(image, 0, 0);
  const rgba = ctx.getImageData(0, 0, image.width, image.height).data;
  const values = new Float32Array(image.width * image.height);
  for (let i = 0; i < values.length; i++) values[i] = rgba[i * 4] / 255;
  return { values, size: image.width };
}

// Softens the 10 m staircase: each cell becomes the average of its 3 x 3 neighbours. A look choice, so the line
// follows the mask's edge smoothly; it never moves the edge by more than one cell.
function blur(mask) {
  const { values, size } = mask;
  const out = new Float32Array(values.length);
  for (let r = 0; r < size; r++) {
    for (let c = 0; c < size; c++) {
      let sum = 0, n = 0;
      for (let dr = -1; dr <= 1; dr++) {
        for (let dc = -1; dc <= 1; dc++) {
          const rr = r + dr, cc = c + dc;
          if (rr < 0 || cc < 0 || rr >= size || cc >= size) continue;
          sum += values[rr * size + cc];
          n++;
        }
      }
      out[r * size + c] = sum / n;
    }
  }
  return { values: out, size };
}

// The edge of the area as short line segments [x1, z1, x2, z2] in scene metres (marching squares on cell centres).
// Only squares whose four cells are all on the Swiss side count, so the border with France never draws a false edge.
function edgeSegments(field, side, grid) {
  const { size, values } = field;
  const segments = [];
  const at = (c, r) => values[r * size + c];
  const toScene = (c, r) => [grid.x_min_m_from_pass + (c + 0.5) * grid.cell_m, -grid.y_max_m_from_pass + (r + 0.5) * grid.cell_m];
  // Where along an edge between two corners the field crosses 0.5.
  const cross = (c0, r0, c1, r1) => {
    const a = at(c0, r0), b = at(c1, r1);
    const t = Math.abs(b - a) < 1e-6 ? 0.5 : (0.5 - a) / (b - a);
    return toScene(c0 + (c1 - c0) * t, r0 + (r1 - r0) * t);
  };
  for (let r = 0; r < size - 1; r++) {
    for (let c = 0; c < size - 1; c++) {
      if (side.values[r * size + c] < 0.5 || side.values[r * size + c + 1] < 0.5
        || side.values[(r + 1) * size + c] < 0.5 || side.values[(r + 1) * size + c + 1] < 0.5) continue;
      const tl = at(c, r) > 0.5, tr = at(c + 1, r) > 0.5, br = at(c + 1, r + 1) > 0.5, bl = at(c, r + 1) > 0.5;
      const kind = (tl ? 8 : 0) | (tr ? 4 : 0) | (br ? 2 : 0) | (bl ? 1 : 0);
      if (kind === 0 || kind === 15) continue;
      const top = () => cross(c, r, c + 1, r);
      const right = () => cross(c + 1, r, c + 1, r + 1);
      const bottom = () => cross(c, r + 1, c + 1, r + 1);
      const left = () => cross(c, r, c, r + 1);
      // Which sides of the square the edge passes through, for each corner pattern.
      const pairs = {
        1: [[left, bottom]], 2: [[bottom, right]], 3: [[left, right]], 4: [[top, right]],
        5: [[left, top], [bottom, right]], 6: [[top, bottom]], 7: [[left, top]], 8: [[left, top]],
        9: [[top, bottom]], 10: [[left, bottom], [top, right]], 11: [[top, right]], 12: [[left, right]],
        13: [[bottom, right]], 14: [[left, bottom]],
      }[kind];
      for (const [a, b] of pairs) segments.push([...a(), ...b()]);
    }
  }
  return segments;
}

// A soft ribbon lying on the ground along the segments: each segment cut into short steps that follow the terrain.
// uv.x runs along the line in metres (for the dashes), uv.y across it from 0 to 1 (for the soft sides).
function ribbonGeometry(segments, heightAt, look) {
  const positions = [], uvs = [], index = [];
  let along = 0;
  for (const [x1, z1, x2, z2] of segments) {
    const length = Math.hypot(x2 - x1, z2 - z1);
    if (length < 0.01) continue;
    const sideX = (-(z2 - z1) / length) * look.widthM / 2, sideZ = ((x2 - x1) / length) * look.widthM / 2;
    const steps = Math.max(1, Math.ceil(length / look.stepM));
    const first = positions.length / 3;
    for (let s = 0; s <= steps; s++) {
      const x = x1 + ((x2 - x1) * s) / steps, z = z1 + ((z2 - z1) * s) / steps;
      for (const [k, v] of [[-1, 0], [1, 1]]) {
        const px = x + k * sideX, pz = z + k * sideZ;
        positions.push(px, heightAt(px, pz) + look.liftM, pz);
        uvs.push(along + (length * s) / steps, v);
      }
    }
    for (let s = 0; s < steps; s++) {
      const a = first + s * 2;
      index.push(a, a + 2, a + 1, a + 1, a + 2, a + 3);
    }
    along += length;
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geometry.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
  geometry.setIndex(index);
  geometry.computeBoundingSphere();
  return geometry;
}

// Soft sides, dashes along the line, and one overall opacity (the fade-in). Unlit: it is a marker, not a surface.
function ribbonMaterial(look) {
  return new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    side: THREE.DoubleSide,
    uniforms: {
      colour: { value: new THREE.Color(look.colour) },
      opacity: { value: 0 },
      dash: { value: new THREE.Vector2(look.dashM, look.gapM) },
    },
    // The logdepthbuf parts match the scene's logarithmic depth (main.js), so the ground hides the line correctly.
    vertexShader: /* glsl */ `
      #include <common>
      #include <logdepthbuf_pars_vertex>
      varying vec2 vUv;
      void main() {
        vUv = uv;
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
        #include <logdepthbuf_vertex>
      }`,
    fragmentShader: /* glsl */ `
      uniform vec3 colour;
      uniform float opacity;
      uniform vec2 dash;
      varying vec2 vUv;
      #include <logdepthbuf_pars_fragment>
      void main() {
        #include <logdepthbuf_fragment>
        float across = 1.0 - smoothstep(0.35, 0.5, abs(vUv.y - 0.5));
        float inDash = step(mod(vUv.x, dash.x + dash.y), dash.x);
        gl_FragColor = vec4(colour, opacity * across * inDash);
        #include <colorspace_fragment>
      }`,
  });
}

export async function createTimberline({ projections, manifestUrl, heightAt, look }) {
  const manifest = await (await fetch(manifestUrl)).json();
  const base = manifestUrl.slice(0, manifestUrl.lastIndexOf('/') + 1);
  const grid = manifest.grids.core_10m;
  const side = await loadMask(`${base}side_ch_core_10m.png`);

  const group = new THREE.Group();
  group.name = 'timberline';
  const lines = {};
  for (const [future, entry] of Object.entries(projections ?? {})) {
    const field = blur(await loadMask(`${base}timberline_${entry.mask}_core_10m.png`));
    const segments = edgeSegments(field, side, grid);
    const mesh = new THREE.Mesh(ribbonGeometry(segments, heightAt, look), ribbonMaterial(look));
    mesh.visible = false;
    mesh.renderOrder = 3; // after the ground and the plants
    group.add(mesh);
    // Segment middles, to put the on-screen label on the part of the line nearest the bird.
    const middles = segments.map(([x1, z1, x2, z2]) => new THREE.Vector3((x1 + x2) / 2, 0, (z1 + z2) / 2));
    for (const m of middles) m.y = heightAt(m.x, m.z) + look.liftM;
    lines[future] = { entry, mesh, middles };
  }

  // How far the line has faded in: 0 at today, 1 from the start of the projection period. The timing is a
  // placeholder (no source says how the limit moves between now and then), and is labelled as one.
  const fadeAt = (year, today, entry) => THREE.MathUtils.clamp((year - today) / (entry.first_year - today), 0, 1);

  return {
    group,
    // Call every frame. Returns what the HUD and label need, or null when nothing is shown.
    update(year, future, today, near) {
      let shown = null;
      for (const [name, line] of Object.entries(lines)) {
        const amount = name === future && year > today ? fadeAt(year, today, line.entry) : 0;
        line.mesh.visible = amount > 0.001;
        line.mesh.material.uniforms.opacity.value = amount * look.opacity;
        if (line.mesh.visible) {
          let best = null, bestDist = Infinity;
          for (const m of line.middles) {
            const d = m.distanceToSquared(near);
            if (d < bestDist) { bestDist = d; best = m; }
          }
          shown = { entry: line.entry, amount, labelAt: best };
        }
      }
      return shown;
    },
  };
}
