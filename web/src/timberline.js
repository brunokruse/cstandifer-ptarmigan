// The forest limit, drawn after today on the chosen future's pathway: a soft line on the ground along the top edge
// of the area where climate would allow forest, with a text tag on screen. It does not move any tree; the young trees
// below it are tree-climb.js.
//   Swiss side: the FOEN upper timberline model (projected). Drawn DASHED.
//   French side: our transfer of that model across the border by ground height and slope direction (decision
//   2026-12-07). Not published, and labelled so. Drawn DOTTED, so it never looks like the projected line.
//
// Facts come from files, never from this code:
//   data/data.json  timberline_projections: per future, the Swiss period, pathway, model, status, sources and mask
//   data/data.json  treeline_climb_scenario.caps.<future>.fr: the French mask, period, first year, pathway, model,
//                   status and sources (written by data/scripts/treeline_climb.py from the manifest)
//   world/exports/vegetation/timberline_<mask>_core_10m.png: 255 below that period's limit
//   world/exports/vegetation/side_<side>_core_10m.png: which side each cell is on
// How it looks (width, dashes, dots, colour) and how fast it fades in are look choices in config.js (timberline).

import * as THREE from 'three';
import { loadMaskValues, cellCentre } from './masks.js';

// A tag is only put on a point inside this share of the picture from its centre (1 is the edge), so it is never cut
// off at the side. Tag points are looked for again every TAG_REFRESH_FRAMES frames.
const TAG_EDGE = 0.9;
const TAG_REFRESH_FRAMES = 10;
// A tag point counts as hidden when the ground rises above the sight line from the camera to it, checked at
// SIGHT_SAMPLES points along the way, with SIGHT_MARGIN_M of slack so a line lying on the ground still counts as seen.
// Only the TAG_TRIES nearest points in the picture are checked, to keep it cheap.
const SIGHT_SAMPLES = 24;
const SIGHT_MARGIN_M = 1.5;
const TAG_TRIES = 120;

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
// Only squares whose four cells are all on the line's own side count, so the border never draws a false edge.
function edgeSegments(field, side, grid) {
  const { size, values } = field;
  const segments = [];
  const at = (c, r) => values[r * size + c];
  const toScene = (c, r) => cellCentre(grid, c, r);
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

// Joins the loose segments into polylines, end to end, so the dash pattern runs on along the line instead of starting
// again every 10 m cell. Two segments meet where they share an end point: neighbouring cells compute that crossing
// from the same two cells, so the numbers match exactly.
function chainSegments(segments) {
  const key = (x, z) => `${x.toFixed(3)},${z.toFixed(3)}`;
  const ends = new Map(); // end point key -> indices of the segments touching it
  segments.forEach(([x1, z1, x2, z2], i) => {
    for (const k of [key(x1, z1), key(x2, z2)]) {
      if (!ends.has(k)) ends.set(k, []);
      ends.get(k).push(i);
    }
  });
  const used = new Uint8Array(segments.length);
  // Walk from point (x, z) through unused segments, adding each far end to the chain.
  const walk = (chain, x, z) => {
    for (;;) {
      const next = (ends.get(key(x, z)) ?? []).find((i) => !used[i]);
      if (next === undefined) return;
      used[next] = 1;
      const [x1, z1, x2, z2] = segments[next];
      const forward = key(x1, z1) === key(x, z);
      [x, z] = forward ? [x2, z2] : [x1, z1];
      chain.push([x, z]);
    }
  };
  // Open lines first (start at an end touched by one segment), then closed loops.
  const order = [...segments.keys()].sort((a, b) => {
    const loose = (i) => Math.min(ends.get(key(segments[i][0], segments[i][1])).length, ends.get(key(segments[i][2], segments[i][3])).length);
    return loose(a) - loose(b);
  });
  const chains = [];
  for (const i of order) {
    if (used[i]) continue;
    const [x1, z1, x2, z2] = segments[i];
    const startsLoose = ends.get(key(x1, z1)).length === 1;
    const [ax, az, bx, bz] = startsLoose || ends.get(key(x2, z2)).length !== 1 ? [x1, z1, x2, z2] : [x2, z2, x1, z1];
    used[i] = 1;
    const chain = [[ax, az], [bx, bz]];
    walk(chain, bx, bz);
    // A line found from its middle also runs the other way: walk back from the first point and join.
    const back = [[ax, az]];
    walk(back, ax, az);
    chains.push([...back.slice(1).reverse(), ...chain]);
  }
  return chains;
}

// Points every stepM metres along a polyline, each with the unit vector across the line there (averaged over its
// neighbours, so bends have no gaps) and its distance along the line in metres.
function resample(chain, stepM) {
  const out = [];
  let along = 0;
  for (let i = 0; i < chain.length - 1; i++) {
    const [x1, z1] = chain[i], [x2, z2] = chain[i + 1];
    const length = Math.hypot(x2 - x1, z2 - z1);
    if (length < 0.01) continue;
    const steps = Math.max(1, Math.ceil(length / stepM));
    for (let s = out.length ? 1 : 0; s <= steps; s++) {
      out.push({ x: x1 + ((x2 - x1) * s) / steps, z: z1 + ((z2 - z1) * s) / steps, along: along + (length * s) / steps });
    }
    along += length;
  }
  for (let i = 0; i < out.length; i++) {
    const a = out[Math.max(0, i - 1)], b = out[Math.min(out.length - 1, i + 1)];
    const dx = b.x - a.x, dz = b.z - a.z, l = Math.hypot(dx, dz) || 1;
    out[i].sideX = -dz / l;
    out[i].sideZ = dx / l;
  }
  return out;
}

// A strip lying on the ground along each polyline, footprintM wide, five points across so its middle follows the
// ground too. The strip itself is invisible: the shader paints only a thin line down its middle (ribbonMaterial).
// uv.x runs along the line in metres (for the dashes and dots), uv.y across it from 0 to 1.
function ribbonGeometry(chains, heightAt, look) {
  const positions = [], uvs = [], index = [];
  const across = [-1, -0.5, 0, 0.5, 1];
  const half = look.footprintM / 2;
  for (const chain of chains) {
    const points = resample(chain, look.stepM);
    if (points.length < 2) continue;
    const first = positions.length / 3;
    for (const p of points) {
      for (const k of across) {
        const px = p.x + k * half * p.sideX, pz = p.z + k * half * p.sideZ;
        positions.push(px, heightAt(px, pz) + look.liftM, pz);
        uvs.push(p.along, (k + 1) / 2);
      }
    }
    const n = across.length;
    for (let s = 0; s < points.length - 1; s++) {
      for (let j = 0; j < n - 1; j++) {
        const a = first + s * n + j, b = a + n;
        index.push(a, b, a + 1, a + 1, b, b + 1);
      }
    }
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geometry.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
  geometry.setIndex(index);
  geometry.computeVertexNormals(); // used to fade the line where the ground is seen edge on
  geometry.computeBoundingSphere();
  return geometry;
}

// A thin line down the middle of the strip, dashed or dotted, with one overall opacity (the fade-in). Unlit: it is a
// marker, not a surface. Its width is lineM metres close up, and never thinner than linePx screen pixels far away,
// up to a cap that grows with distance, so it reads at every distance without becoming a wide pale band. The dash
// (or dot) pattern is set in metres; it is halved or doubled as often as needed to repeat about every patternPx on
// screen, so dashes stay dashes with clear gaps and dots stay separate dots, close up and far away.
// pattern: { dotted, onM, offM, patternPx, strength } from config.js: dashes onM long with offM gaps, or dots onM
// across with offM between them. Dots are round on screen (see the shader).
function ribbonMaterial(look, pattern, pixelRatio) {
  return new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    side: THREE.DoubleSide,
    extensions: { derivatives: true },
    uniforms: {
      colour: { value: new THREE.Color(look.colour) },
      opacity: { value: 0 },
      dash: { value: new THREE.Vector2(pattern.onM, pattern.offM) },
      dotted: { value: pattern.dotted ? 1 : 0 },
      footprintM: { value: look.footprintM },
      lineM: { value: look.lineM },
      maxLineM: { value: look.maxLineM },
      maxLinePerKmM: { value: look.maxLinePerKmM },
      linePx: { value: look.linePx * pixelRatio },
      patternPx: { value: pattern.patternPx * pixelRatio },
      dotRadiusPx: { value: new THREE.Vector2(look.dotRadiusPx[0] * pixelRatio, look.dotRadiusPx[1] * pixelRatio) },
      edgeOnFade: { value: new THREE.Vector2(look.edgeOnFade[0], look.edgeOnFade[1]) },
      throughGrassM: { value: look.throughGrassM },
    },
    // The logdepthbuf parts match the scene's logarithmic depth (main.js), so the ground hides the line correctly.
    vertexShader: /* glsl */ `
      #include <common>
      #include <logdepthbuf_pars_vertex>
      uniform float throughGrassM;
      varying vec2 vUv;
      varying float vDistance;
      varying float vFacing;
      void main() {
        vUv = uv;
        vec4 viewPosition = modelViewMatrix * vec4(position, 1.0);
        vDistance = -viewPosition.z; // metres in front of the camera
        // How squarely the ground here faces the camera: 1 looking straight down on it, 0 seeing it edge on.
        vFacing = abs(dot(normalize(normalMatrix * normal), normalize(-viewPosition.xyz)));
        gl_Position = projectionMatrix * viewPosition;
        #include <logdepthbuf_vertex>
        // Counted as throughGrassM nearer the camera for hiding, so grass blades in front of it do not hide the line
        // close up; a hill in front still does. Only the depth test changes, not where it is drawn.
        #ifdef USE_LOGDEPTHBUF
          vFragDepth = max(1.0, vFragDepth - throughGrassM);
        #endif
      }`,
    fragmentShader: /* glsl */ `
      uniform vec3 colour;
      uniform float opacity;
      uniform vec2 dash;
      uniform float dotted;
      uniform float footprintM;
      uniform float lineM;
      uniform float maxLineM;
      uniform float linePx;
      uniform float patternPx;
      uniform float maxLinePerKmM;
      uniform vec2 dotRadiusPx;
      varying vec2 vUv;
      varying float vDistance;
      varying float vFacing;
      uniform vec2 edgeOnFade;
      #include <logdepthbuf_pars_fragment>

      // How much of the dash or dot covers this pixel (0 to 1), with the config pattern sizes times scale.
      float markAt(float scale, float inLine, float pxAlong, float pxSize) {
        float period = (dash.x + dash.y) * scale;
        float on = dash.x * scale;
        float t = mod(vUv.x, period);
        if (dotted < 0.5) {
          // Dashes: the thin line, cut into lengths along it, each end softened over a pixel.
          return inLine * smoothstep(0.0, pxAlong, t) * (1.0 - smoothstep(on - pxAlong, on, t));
        }
        // Dots: round spots at the middle of each period, measured in screen pixels, so a dot stays round on screen
        // at any angle. (Measured in metres on the ground, a dot on a slope seen side on smeared into a long dash.)
        // The ground offset from the dot's centre (metres along and across) is turned into a screen offset (pixels)
        // with the inverse of how the ground position changes from one pixel to the next.
        vec2 ground = vec2(vUv.x, (vUv.y - 0.5) * footprintM);
        vec2 perPxX = dFdx(ground), perPxY = dFdy(ground);
        float det = perPxX.x * perPxY.y - perPxY.x * perPxX.y;
        det = abs(det) < 1e-9 ? 1e-9 : det;
        vec2 offset = vec2(t - period * 0.5, ground.y);
        vec2 fromDotPx = vec2(perPxY.y * offset.x - perPxY.x * offset.y, -perPxX.y * offset.x + perPxX.x * offset.y) / det;
        // Its radius is half the dot's size in metres, held between dotRadiusPx.x and dotRadiusPx.y pixels.
        float radiusPx = clamp(on * 0.5 / pxSize, dotRadiusPx.x, dotRadiusPx.y);
        return 1.0 - smoothstep(radiusPx - 0.75, radiusPx + 0.75, length(fromDotPx));
      }

      void main() {
        #include <logdepthbuf_fragment>
        // Metres from the middle of the strip, and how many metres one screen pixel covers across and along it.
        float acrossM = abs(vUv.y - 0.5) * footprintM;
        float pxAcross = max(fwidth(vUv.y) * footprintM, 1e-4);
        float pxAlong = max(fwidth(vUv.x), 1e-4);
        // Metres per pixel at this distance, whichever way the line runs. Seen at a grazing angle one of the two above
        // gets huge (a line running away from the camera, or a strip on a slope seen edge-on); the smaller one is the
        // true size, so the line never swells into a tile and dashes never stretch into one long stripe.
        float pxSize = min(pxAcross, pxAlong);
        // At least linePx wide on screen, measured across the line (pxAcross), so a line seen at a low angle close up
        // stays a visible line instead of a sub-pixel thread (2026-12-08). Never wider than maxLineM close up (plus
        // maxLinePerKmM for each km away), so a strip seen edge-on on a steep slope near the bird never fills in as a
        // pale tile; there it is dimmed instead (lineCover below).
        float maxLine = min(maxLineM + vDistance * 0.001 * maxLinePerKmM, footprintM - 2.0 * pxAcross);
        float halfLine = clamp(linePx * pxAcross, lineM, maxLine) * 0.5;

        // Where the ground is seen almost edge on, one pixel covers more than the line's width: dim the line by how
        // much of the pixel it fills, so it never spreads into a wide pale band.
        float lineCover = min(1.0, 2.0 * halfLine / pxAcross);
        float inLine = lineCover * (1.0 - smoothstep(halfLine - pxAcross * 0.5, halfLine + pxAcross * 0.5, acrossM));

        // Pattern length on screen: about patternPx along the line, at any distance. The metre sizes in config.js are
        // halved or doubled as often as needed to get there: close up a 3 m dash filled the whole picture and read as
        // a solid line (fixed 2026-12-08), far away the dashes ran together. Between two steps the two sizes are
        // blended over a short range, so there is no hard seam where the size changes.
        float level = log2(max(patternPx * pxAlong / (dash.x + dash.y), 1e-6));
        float blend = smoothstep(0.35, 0.65, fract(level));
        float scale = exp2(floor(level));
        float mark = mix(markAt(scale, inLine, pxAlong, pxSize), markAt(scale * 2.0, inLine, pxAlong, pxSize), blend);

        // Fade out where the ground is seen almost edge on (over a crest, or a steep slope side on): there a line
        // painted on the ground can only show as a long smear.
        float facing = smoothstep(edgeOnFade.x, edgeOnFade.y, vFacing);
        gl_FragColor = vec4(colour, opacity * facing * mark);
        #include <colorspace_fragment>
      }`,
  });
}

// The French-side entries, one per future, in the same shape as timberline_projections: copied field by field from
// the climb caps in data.json. Empty when there are none.
function frenchEntries(climbCaps) {
  const entries = {};
  for (const [future, cap] of Object.entries(climbCaps ?? {})) {
    const fr = cap.fr;
    if (!fr?.mask) continue;
    entries[future] = {
      mask: fr.mask, side: 'fr', period: fr.period, first_year: fr.first_year, pathway: fr.pathway, model: fr.model,
      status: fr.status, sources: fr.sources,
    };
  }
  return entries;
}

export async function createTimberline({ projections, climbCaps, manifestUrl, heightAt, look, pixelRatio = 1 }) {
  const manifest = await (await fetch(manifestUrl)).json();
  const base = manifestUrl.slice(0, manifestUrl.lastIndexOf('/') + 1);
  const grid = manifest.grids.core_10m;
  const sides = { ch: await loadMaskValues(`${base}side_ch_core_10m.png`), fr: await loadMaskValues(`${base}side_fr_core_10m.png`) };

  // Every line to draw: per future, the Swiss one (side 'ch' unless data.json says otherwise) and the French one.
  const wanted = [];
  for (const [future, entry] of Object.entries(projections ?? {})) wanted.push({ future, entry: { ...entry, side: entry.side ?? 'ch' } });
  for (const [future, entry] of Object.entries(frenchEntries(climbCaps))) wanted.push({ future, entry });

  const group = new THREE.Group();
  group.name = 'timberline';
  const lines = [];
  for (const { future, entry } of wanted) {
    const field = blur(await loadMaskValues(`${base}timberline_${entry.mask}_core_10m.png`));
    const segments = edgeSegments(field, sides[entry.side], grid);
    // Our own derivation (French side) is dotted; the published projection (Swiss side) is dashed.
    const pattern = entry.side === 'fr' ? look.derived : look.projected;
    const geometry = ribbonGeometry(chainSegments(segments), heightAt, look);
    const mesh = new THREE.Mesh(geometry, ribbonMaterial(look, pattern, pixelRatio));
    mesh.visible = false;
    mesh.renderOrder = 3; // after the ground and the plants
    group.add(mesh);
    // Segment middles, to put the on-screen label on the part of the line nearest the bird.
    const middles = segments.map(([x1, z1, x2, z2]) => new THREE.Vector3((x1 + x2) / 2, 0, (z1 + z2) / 2));
    for (const m of middles) m.y = heightAt(m.x, m.z) + look.liftM;
    lines.push({ future, entry, mesh, middles, strength: pattern.strength ?? 1 });
  }

  // How far the line has faded in: 0 at today, 1 from the start of the projection period. The timing is a
  // placeholder (no source says how the limit moves between now and then), and is labelled as one.
  const fadeAt = (year, today, entry) => THREE.MathUtils.clamp((year - today) / (entry.first_year - today), 0, 1);

  // Whether the ground hides point p from the camera: true when the ground rises above the straight sight line.
  function hiddenByGround(p, camera) {
    const from = camera.position;
    for (let i = 1; i < SIGHT_SAMPLES; i++) {
      const t = i / SIGHT_SAMPLES;
      const x = from.x + (p.x - from.x) * t, y = from.y + (p.y - from.y) * t, z = from.z + (p.z - from.z) * t;
      if (heightAt(x, z) > y + SIGHT_MARGIN_M) return true;
    }
    return false;
  }

  // Where to put a line's on-screen tag: the middle of the segment nearest the bird among those in front of the
  // camera, inside the picture and not hidden behind the ground, or null when none is. Every segment is checked for
  // the picture, so the tag shows whenever any part of the line is in view; then the nearest few are checked for
  // the ground, so a tag never floats over a hillside with no line in sight.
  const projected = new THREE.Vector3();
  function tagPoint(line, near, camera) {
    const inPicture = [];
    for (const m of line.middles) {
      projected.copy(m).project(camera);
      if (projected.z >= 1 || Math.abs(projected.x) > TAG_EDGE || Math.abs(projected.y) > TAG_EDGE) continue;
      inPicture.push({ m, d: m.distanceToSquared(near) });
    }
    inPicture.sort((a, b) => a.d - b.d);
    for (const { m } of inPicture.slice(0, TAG_TRIES)) {
      if (!hiddenByGround(m, camera)) return m;
    }
    return null;
  }

  let calls = 0;
  return {
    group,
    // Call every frame. Returns what the HUD and the tags need, or null when nothing is shown:
    // { entries: the lines shown (Swiss, French), amount: how far faded in,
    //   tags: per line shown, { entry, at }, at being the point to put its tag on, or null when no part is in view }.
    update(year, future, today, near, camera) {
      const shown = [];
      const tags = [];
      let amount = 0;
      // Finding tag points checks every segment, so it runs every few frames; tags stay put in between.
      const refresh = calls++ % TAG_REFRESH_FRAMES === 0;
      for (const line of lines) {
        const fade = line.future === future && year > today ? fadeAt(year, today, line.entry) : 0;
        line.mesh.visible = fade > 0.001;
        // Dots cover less ground than dashes, so they can be drawn a little stronger (strength, config.js).
        line.mesh.material.uniforms.opacity.value = fade * look.opacity * line.strength;
        if (!line.mesh.visible) { line.tagAt = null; continue; }
        shown.push(line.entry);
        amount = Math.max(amount, fade);
        if (refresh || line.tagAt === undefined) line.tagAt = tagPoint(line, near, camera);
        tags.push({ entry: line.entry, at: line.tagAt });
      }
      return shown.length ? { entries: shown, amount, tags } : null;
    },
  };
}
