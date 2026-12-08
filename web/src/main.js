// Starts the scene: loads the data and the real Col de Balme terrain, places the stand-in bird, and runs the loop.

import * as THREE from 'three';
import { config } from './config.js';
import { loadData, valueAt, stateAt, eventsFor } from './data.js';
import { loadTerrain } from './terrain.js';
import { Sky } from 'three/addons/objects/Sky.js';
import { createBird } from './bird.js';
import { createGroundDetail } from './ground-detail.js';
import { createFollowCamera } from './camera.js';
import { createClock } from './clock.js';
import { renderPanel, renderClock, showEvent, hideEvent, shownEvent, clearHistory, renderVegetation, renderTimberline, renderClimb, renderClimbAbout, renderScrubAbout, renderForestAbout, fillMapLegend, limitLabel } from './hud.js';
import { loadVegetationLayers } from './vegetation-layers.js';
import { loadPlantModels } from './plant-models.js';
import { createVegetation } from './vegetation.js';
import { measureSkyLight } from './plant-lighting.js';
import { createTimberline } from './timberline.js';
import { createTreeHeights } from './tree-heights.js';
import { createTreeClimb } from './tree-climb.js';
import { createMapPick, YOU_RED } from './map-pick.js';
import { createCameraGlide } from './camera-glide.js';

const data = await loadData(config.dataUrl);
const meta = data.meta;

// Scene, light and sky. Units are metres; heights are real metres above sea level.
const canvas = document.getElementById('scene');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, logarithmicDepthBuffer: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.setSize(window.innerWidth, window.innerHeight);
// Tone mapping squeezes bright light into the screen's range the way a camera does, so snow stays white instead of
// clipping. ACES Filmic is Caitlin's choice (2026-12-01): closer to her Blender renders than AgX, which was also tried.
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.0;

const scene = new THREE.Scene();
scene.background = new THREE.Color('#a9c3e3');
// Mountain haze. A look choice: thin near the bird, thicker toward the far peaks.
scene.fog = new THREE.Fog('#a9c3e3', 4000, 70000);
// Turned down in the PBR lighting test: the sky light below now does most of this job for the ground.
// The bird and props are not PBR materials, so they still need some of it.
scene.add(new THREE.HemisphereLight('#dfeaf7', '#5a5448', 0.3));
// Morning sun from the south-east, as in the photo-matched previews (azimuth 125, elevation 33 degrees).
// Weaker than before (was 2.2): the aerial photo already holds the real day's sun and shadows, so a strong sun
// lights them a second time.
const sun = new THREE.DirectionalLight('#fff3e3', 1.0);
const sunAz = THREE.MathUtils.degToRad(125);
const sunEl = THREE.MathUtils.degToRad(33);
sun.position.set(Math.sin(sunAz) * Math.cos(sunEl), Math.sin(sunEl), -Math.cos(sunAz) * Math.cos(sunEl)).multiplyScalar(10000);
scene.add(sun);

// Light from the whole sky (image-based lighting, the "environment" in PBR). A sky model from the three.js Sky addon,
// with its sun in the same place as the sun light, is baked once into an environment map. The terrain is a PBR
// material (MeshStandardMaterial, from terrain.glb), so it takes soft light from this sky: bluer from above,
// brighter toward the sun. The visible sky stays the flat colour above. Look choices, not data.
const SKY_LIGHT_STRENGTH = 0.5;
{
  const sky = new Sky();
  sky.material.uniforms.sunPosition.value.copy(sun.position).normalize();
  sky.material.uniforms.turbidity.value = 2; // low haze: clear mountain air
  sky.material.uniforms.rayleigh.value = 1;
  const skyScene = new THREE.Scene();
  skyScene.add(sky);
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(skyScene).texture;
  pmrem.dispose();
}

// The real ground.
const loading = document.getElementById('loading');
let terrain;
try {
  terrain = await loadTerrain({ glbUrl: config.terrainUrl, heightsUrl: config.heightsUrl, edgeMargin: config.edgeMargin });
} catch (err) {
  loading.textContent = `The terrain did not load: ${err.message}. Check that the page is served from the project folder.`;
  throw err;
}
scene.add(terrain.group);
terrain.group.traverse((o) => { if (o.isMesh) o.material.envMapIntensity = SKY_LIGHT_STRENGTH; });
loading.hidden = true;

// Full credits come from the terrain files themselves, so the screen and the data never disagree.
const c = terrain.credits;
document.getElementById('credits').innerHTML =
  `${c.ign}. ${c.swisstopo}. ${c.copernicus_notice[0].toUpperCase()}${c.copernicus_notice.slice(1)}. ${c.copernicus_liability}. ` +
  `${c.openstreetmap.replace('© OpenStreetMap contributors', '© <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap contributors</a>')}.`;

const bird = createBird(config, terrain);
scene.add(bird.mesh);

// Close-up grass, wildflowers and lichen-crusted stones around the bird (web/src/ground-detail.js). A look, the same
// in every year. Hidden when the camera pulls back, where it is far too small to see.
const groundDetail = await createGroundDetail({ terrain, heightsUrl: config.heightsUrl });
scene.add(groundDetail.group);
terrain.setStonyMap(groundDetail.types.stonyTexture());

// Forest and scrub from the real maps of each driving year (web/src/vegetation.js). Placed once; the year only
// changes how big each plant is drawn.
const vegSettings = config.vegetation;
const vegStarted = performance.now();
loading.textContent = 'Placing forest and scrub from the maps...';
loading.hidden = false;
const vegLayers = await loadVegetationLayers({
  data,
  manifestUrl: vegSettings.manifestUrl,
  drivingYears: vegSettings.drivingYears,
  holdBeforeFirst: vegSettings.holdBeforeFirst,
  holdAfterLast: vegSettings.holdAfterLast,
  growYears: vegSettings.assumedGrowYears,
});
const plantModels = await loadPlantModels({
  baseUrl: vegSettings.modelsUrl,
  species: [...Object.keys(vegSettings.trees.species), ...Object.keys(vegSettings.shrubs.species)],
  cardsFile: vegSettings.cardsFile,
  withLod1: Object.keys(vegSettings.trees.species),
  flatCards: vegSettings.shrubs.flatCards,
});
const treeHeightFor = createTreeHeights(data.tree_heights_m);
// Young trees climbing above today's forest after today, on the chosen future (web/src/tree-climb.js): a possible
// future, capped by that future's forest limit on each side. Placed once; the year and the future decide their size.
const climbScenario = data.treeline_climb_scenario ?? null;
const climb = climbScenario ? await createTreeClimb({
  scenario: climbScenario,
  layers: vegLayers,
  manifestUrl: vegSettings.manifestUrl,
  heightsUrl: config.heightsUrl,
  heightAt: terrain.heightAt,
  ground: groundDetail.types,
  look: vegSettings.climb,
  species: vegSettings.trees.species,
  models: plantModels,
  treeHeightFor,
  todayYear: meta.today_year,
}) : null;
renderClimbAbout(climbScenario);
renderScrubAbout(data.scrub_timeline ?? null);
renderForestAbout(data.forest_timeline ?? null);
fillMapLegend(data.forest_timeline ?? null);
// The one rule for when young trees show (scene, HUD and map): after today, on a chosen future. The future, or null.
const climbFuture = (year, future) => (climb && year > meta.today_year && future ? future : null);
const vegetation = await createVegetation({
  layers: vegLayers,
  models: plantModels,
  heightAt: terrain.heightAt,
  settings: vegSettings,
  skyLight: measureSkyLight(renderer, scene.environment),
  treeHeightFor,
  climb,
  scrubCaps: data.scrub_timeline?.caps ?? null,
});
scene.add(vegetation.group);

// The forest limit lines, after today on the chosen future (web/src/timberline.js): the FOEN projection on the
// Swiss side, our derived limit on the French side. They move no tree.
const timberline = await createTimberline({
  projections: data.timberline_projections,
  climbCaps: climbScenario?.caps,
  manifestUrl: vegSettings.manifestUrl,
  heightAt: terrain.heightAt,
  look: config.timberline,
  pixelRatio: renderer.getPixelRatio(), // the line's width and pattern are set in screen pixels
});
scene.add(timberline.group);
// One on-screen tag per forest limit line shown (Swiss, French), made as needed.
const limitTagBox = document.getElementById('timberline-labels');
const limitTags = [];
const labelPoint = new THREE.Vector3();
loading.hidden = true;
console.info(`Vegetation ready in ${Math.round(performance.now() - vegStarted)} ms`, vegetation.counts());

// Ground-type check view: add ?ground to the address (web/src/ground-view.js). For checking the land-cover maps.
const groundParam = new URLSearchParams(location.search).get('ground');
if (groundParam !== null) {
  const { createGroundView } = await import('./ground-view.js');
  scene.add(createGroundView({ terrain, types: groundDetail.types, raw: groundParam === 'raw', ledges: groundParam === 'ledges' }).mesh);
}

// Frame counter for testing on a real machine: add ?fps to the address. Not shown otherwise.
const fpsBox = new URLSearchParams(location.search).has('fps') ? document.createElement('div') : null;
if (fpsBox) {
  fpsBox.style.cssText = 'position:fixed;left:8px;top:96px;font:12px/1.4 monospace;background:#000a;color:#fff;padding:4px 6px;z-index:9';
  document.body.append(fpsBox);
}
let fpsFrames = 0;
let fpsStart = performance.now();

// Marker that shows where the bird is when zoomed out.
const marker = new THREE.Mesh(
  new THREE.RingGeometry(0.6, 0.8, 32).rotateX(-Math.PI / 2),
  new THREE.MeshBasicMaterial({ color: YOU_RED, transparent: true, depthTest: false }),
);
marker.renderOrder = 10;
scene.add(marker);
const youLabel = document.getElementById('you-label');

// Wide view: high above the slopes north-east of the pass, looking south-west over Balme to Mont Blanc.
// Positions are metres: x east, y height above sea level, z south.
const wideView = {
  position: new THREE.Vector3(...config.wideView.position),
  target: new THREE.Vector3(...config.wideView.target),
};
const view = createFollowCamera(window.innerWidth / window.innerHeight, wideView, terrain.heightAt);

// Opening shot: hold on the wide view, then glide down to the bird.
// The clock waits until the camera has landed.
const openingHoldSeconds = config.openingHoldSeconds;
let openingDone = false;
setTimeout(() => view.setZoomGoal(0), openingHoldSeconds * 1000);

// Zoom any time: scroll or trackpad, or Z to jump between wide and close.
window.addEventListener('wheel', (e) => {
  e.preventDefault();
  view.setZoomGoal(view.zoomGoal() + e.deltaY * 0.0015);
}, { passive: false });
window.addEventListener('keydown', (e) => {
  if (e.code === 'KeyZ' && e.target.tagName !== 'INPUT') view.setZoomGoal(view.zoomGoal() > 0.5 ? 0 : 1);
});

// Habitat band toggle: off means the band only shows when zoomed out.
let bandAlwaysOn = false;
const bandButton = document.getElementById('band-toggle');
const bandKey = document.getElementById('band-key');
function toggleBand() {
  bandAlwaysOn = !bandAlwaysOn;
  bandButton.setAttribute('aria-pressed', String(bandAlwaysOn));
  bandButton.textContent = bandAlwaysOn ? 'Hide habitat band' : 'Show habitat band';
}
bandButton.addEventListener('click', toggleBand);
window.addEventListener('keydown', (e) => {
  if (e.code === 'KeyB' && e.target.tagName !== 'INPUT') toggleBand();
});

// The About drawer: everything that isn't the year and the bird's height.
const drawer = document.getElementById('drawer');
const aboutButton = document.getElementById('about-open');
function openDrawer(sectionId) {
  drawer.hidden = false;
  aboutButton.setAttribute('aria-expanded', 'true');
  document.getElementById('about-close').focus();
  if (sectionId) document.getElementById(sectionId).scrollIntoView({ block: 'start' });
}
function closeDrawer() {
  drawer.hidden = true;
  aboutButton.setAttribute('aria-expanded', 'false');
  aboutButton.focus();
}
aboutButton.addEventListener('click', () => (drawer.hidden ? openDrawer() : closeDrawer()));
document.getElementById('about-close').addEventListener('click', closeDrawer);
window.addEventListener('keydown', (e) => { if (e.code === 'Escape' && !drawer.hidden) closeDrawer(); });

// Clock and the future choice.
// At today the visitor picks a future. If nobody answers in about 30 seconds the scene picks one, alternating
// strong action and business as usual each loop (decision 2026-11-23).
const dialog = document.getElementById('future-choice');
const futureKeys = Object.keys(meta.futures);
const autoChoiceSeconds = config.autoChoiceSeconds;
let autoChoiceTimer = null;
const clock = createClock({
  firstYear: meta.first_year,
  lastYear: meta.last_year,
  todayYear: meta.today_year,
  yearsPerMinute: config.yearsPerMinute,
  onLoop: () => clearHistory(),
  onNeedFuture: () => {
    if (!dialog.open) dialog.showModal();
    clearTimeout(autoChoiceTimer);
    autoChoiceTimer = setTimeout(() => pickFuture(futureKeys[clock.state.loops % futureKeys.length]), autoChoiceSeconds * 1000);
  },
});
clock.state.playing = false;

function pickFuture(key) {
  clearTimeout(autoChoiceTimer);
  clock.chooseFuture(key);
  if (dialog.open) dialog.close();
}

document.getElementById('future-buttons').innerHTML = Object.entries(meta.futures)
  .map(([key, f]) => `<button type="button" data-future="${key}">${f.label}<small>${f.pathway}</small></button>`)
  .join('');
document.getElementById('future-buttons').addEventListener('click', (e) => {
  const button = e.target.closest('button[data-future]');
  if (button) pickFuture(button.dataset.future);
});
// Escape closes the dialog without a choice; keep asking.
dialog.addEventListener('cancel', (e) => e.preventDefault());

const slider = document.getElementById('year-slider');
slider.min = meta.first_year;
slider.max = meta.last_year;
slider.addEventListener('input', () => clock.setYear(Number(slider.value)));
document.getElementById('play').addEventListener('click', () => clock.togglePlay());
// Hidden demo key: Space pauses or plays the clock.
window.addEventListener('keydown', (e) => {
  if (e.code === 'Space' && e.target === document.body) { e.preventDefault(); clock.togglePlay(); }
});

// The map: pick where the bird goes (explore mode only, config.js play.mode; decision 2026-12-04).
// The clock pauses while the map is open and picks up where it was on close; if it was already paused it stays paused.
// During the future question the map does not open: the choice and its 30 second wait come first.
// During the opening shot the map may open: that ends the opening shot, and the clock starts when the map closes.
const glide = createCameraGlide({ seconds: config.map.glideSeconds, lift: config.map.glideLift, heightAt: terrain.heightAt });
let clockWasPlaying = false;
const mapPick = config.play.mode !== 'explore' ? null : createMapPick({
  terrain,
  vegLayers,
  look: config.map,
  getYear: () => clock.state.year,
  // Young trees on the map: only after today, on the chosen future (the same rule as the scene).
  climbShownAt: climb ? (x, z) => climb.shownAt(x, z, clock.state.year, climbFuture(clock.state.year, clock.state.future)) : null,
  getBird: () => ({ x: bird.mesh.position.x, z: bird.mesh.position.z, heading: bird.heading() }),
  canOpen: () => !dialog.open,
  onOpen: () => {
    clockWasPlaying = openingDone ? clock.state.playing : true;
    openingDone = true;
    clock.state.playing = false;
  },
  onClose: () => {
    if (clockWasPlaying && !clock.state.waitingForChoice) clock.state.playing = true;
  },
  onDrop: (x, z) => {
    glide.start(view.camera); // from the view as it is now...
    bird.mesh.position.set(x, terrain.heightAt(x, z), z);
    view.snap(bird.mesh, bird.heading()); // ...to the bird at its new spot
    view.setZoomGoal(0);
  },
});
if (!mapPick) document.getElementById('map-open').hidden = true;

// Read every field for a year. Repaint only when the numbers change.
function valuesFor(year, future) {
  return {
    treeline: valueAt(data, 'treeline_m', year, future),
    snowline: valueAt(data, 'snowline_m', year, future),
    bandLow: valueAt(data, 'habitat_band_low_m', year, future),
    bandHigh: valueAt(data, 'habitat_band_high_m', year, future),
    trail: stateAt(data, 'trail_condition', year, future),
  };
}

let lastPainted = '';
function updateWorld(values) {
  const key = Object.values(values).map((v) => (typeof v.value === 'number' ? Math.round(v.value) : v.value)).join('|');
  if (key === lastPainted) return;
  lastPainted = key;
  // Drawn by year here: the habitat band. Forest and scrub are drawn as plants from the real maps (vegetation.js).
  // The old dark green treeline tint is retired: it drew forest below a placeholder height, which disagreed with the
  // maps (for example on the Swiss side in 1863, where there is no map and the scene is bare). terrain.setTreeline
  // is kept, unused, in case Caitlin wants the tint back. Snow, glaciers and trails come back as year layers later.
  terrain.setBand(values.bandLow.value, values.bandHigh.value);
}

window.addEventListener('resize', () => {
  renderer.setSize(window.innerWidth, window.innerHeight);
  view.camera.aspect = window.innerWidth / window.innerHeight;
  view.camera.updateProjectionMatrix();
});

// Test handle: add ?debug to the address to reach the scene objects from the browser console. Not used otherwise.
if (new URLSearchParams(location.search).has('debug')) window.ptarmigan = { scene, renderer, vegetation, timberline, climb, clock, view, bird, terrain, mapPick, glide, vegLayers };

// The text tag of each forest limit line shown, on the part of that line nearest the bird that is in view
// (timberline.js picks it), with its status word (hud.js). It fades in with the line, quickly, so it is fully readable
// well before the line is. It never covers the corner (year and height), the key, the event card, the bottom line or
// the tag before it: it moves down past them a little, and when that would take it too far from its line, or its
// point is at the very edge of the window or under the HUD, it is hidden instead (2026-12-08: a tag sat over the
// year and height).
const TAG_FADE_SPEED = 3; // the tag is fully readable once the line is a third faded in
const TAG_MARGIN_PX = 8;
const TAG_EDGE_PX = 40; // a point closer than this to the window's edge gets no tag
const TAG_MAX_SHIFT_PX = 70; // the furthest a tag may be moved from its point to clear something
const hudBoxes = ['corner', 'map-key', 'event', 'notice'].map((id) => document.getElementById(id));
const boxOf = (r) => ({ left: r.left, top: r.top, w: r.width, h: r.height });
const overlaps = (a, b) => a.left < b.left + b.w && b.left < a.left + a.w && a.top < b.top + b.h && b.top < a.top + a.h;

// Screen boxes to keep clear: the HUD parts showing now.
function takenByHud() {
  return hudBoxes
    .filter((box) => !box.hidden && Number(getComputedStyle(box).opacity) > 0.05)
    .map((box) => boxOf(box.getBoundingClientRect()))
    .filter((b) => b.w > 0 && b.h > 0);
}

// Where one tag goes for an anchor point (x, y) in pixels, clear of the boxes in taken, or null to hide it.
// hud: the HUD boxes; a point under one of them is hidden by it, so its line gets no tag there.
function tagSpot(x, y, w, h, taken, hud) {
  const W = window.innerWidth, H = window.innerHeight;
  if (x < TAG_EDGE_PX || x > W - TAG_EDGE_PX || y < TAG_EDGE_PX || y > H - TAG_EDGE_PX) return null;
  if (hud.some((b) => x > b.left - TAG_MARGIN_PX && x < b.left + b.w + TAG_MARGIN_PX && y > b.top - TAG_MARGIN_PX && y < b.top + b.h + TAG_MARGIN_PX)) return null;
  // The tag hangs just below its point (style.css); left and top are its top-left corner.
  const spot = { left: THREE.MathUtils.clamp(x - w / 2, TAG_MARGIN_PX, W - w - TAG_MARGIN_PX), top: y + h * 0.6, w, h };
  const wanted = spot.top;
  // Move down past whatever it covers, a few times over, since moving can bring it onto the next box.
  for (let pass = 0; pass < 3; pass++) {
    for (const other of taken) if (overlaps(spot, other)) spot.top = other.top + other.h + TAG_MARGIN_PX / 2;
  }
  if (spot.top - wanted > TAG_MAX_SHIFT_PX || spot.top + h > H - TAG_MARGIN_PX) return null;
  if (taken.some((other) => overlaps(spot, other))) return null;
  return spot;
}

function placeLimitTags(limit) {
  const tags = limit ? limit.tags : [];
  while (limitTags.length < tags.length) {
    const box = document.createElement('div');
    box.className = 'limit-label';
    limitTagBox.append(box);
    limitTags.push(box);
  }
  const hud = takenByHud();
  const taken = [...hud];
  limitTags.forEach((box, i) => {
    const tag = tags[i];
    if (tag) {
      const html = limitLabel(tag.entry);
      if (box.dataset.html !== html) { box.innerHTML = html; box.dataset.html = html; }
    }
    if (!tag?.at) { box.style.opacity = 0; return; }
    labelPoint.copy(tag.at).project(view.camera);
    const x = (labelPoint.x * 0.5 + 0.5) * window.innerWidth;
    const y = (-labelPoint.y * 0.5 + 0.5) * window.innerHeight;
    const spot = tagSpot(x, y, box.offsetWidth, box.offsetHeight, taken, hud);
    if (!spot) { box.style.opacity = 0; return; }
    taken.push(spot); // the next tag keeps clear of this one
    box.style.opacity = Math.min(1, limit.amount * TAG_FADE_SPEED);
    box.style.left = `${spot.left}px`;
    box.style.top = `${spot.top}px`;
  });
}

// Main loop.
const timer = new THREE.Clock();
bird.update(0);
view.snap(bird.mesh, bird.heading());

let lastYear = meta.first_year - 1;

function frame() {
  const dt = Math.min(timer.getDelta(), 0.1);
  clock.tick(dt);
  bird.update(dt);
  view.update(bird.mesh, bird.heading(), dt);
  glide.apply(view.camera, dt); // only while flying to a spot picked on the map
  groundDetail.group.visible = view.zoom() < 0.6;
  groundDetail.update(bird.mesh.position); // builds a few tiles a frame, even while hidden, so they are ready
  if (fpsBox) {
    fpsFrames++;
    const now = performance.now();
    if (now - fpsStart > 1000) {
      const c = groundDetail.counts();
      const v = Object.entries(vegetation.counts()).map(([name, n]) => `${name} ${n.all}/${Object.values(n.close).join('+')}`).join(' ');
      fpsBox.textContent = `${Math.round((fpsFrames * 1000) / (now - fpsStart))} fps | tufts ${c.tufts} flowers ${c.flowers} stones ${c.stones} tiles ${c.tiles} | plants all/close (full+lod1): ${v}`;
      fpsFrames = 0;
      fpsStart = now;
    }
  }

  // Start the clock once the opening shot has landed on the bird.
  // (or a few seconds after the glide was due, so zooming out during the opening never stops the clock).
  if (!openingDone && (view.zoom() < 0.05 || timer.elapsedTime > openingHoldSeconds + 6)) {
    openingDone = true;
    clock.state.playing = true;
  }

  const z = view.zoom();
  // The habitat band shows as the camera pulls back, or all the time if the visitor turns it on (B key or button).
  const bandAmount = bandAlwaysOn ? 1 : THREE.MathUtils.smoothstep(z, 0.15, 0.6);
  terrain.setBandOpacity(bandAmount);
  bandKey.hidden = bandAmount < 0.05;

  // Ring and "You" label grow in as the camera pulls back.
  marker.position.copy(bird.mesh.position).y += 0.1;
  marker.scale.setScalar(1 + z * config.markerGrowth);
  marker.material.opacity = z;
  const onScreen = bird.mesh.position.clone().project(view.camera);
  youLabel.style.opacity = z > 0.2 ? 1 : 0;
  youLabel.style.left = `${(onScreen.x * 0.5 + 0.5) * window.innerWidth}px`;
  youLabel.style.top = `${(-onScreen.y * 0.5 + 0.5) * window.innerHeight}px`;

  const { year, future, playing } = clock.state;
  const values = valuesFor(year, future);
  updateWorld(values);
  // Young trees only after today, on the chosen future.
  const youngFuture = climbFuture(year, future);
  vegetation.update(year, view.camera, youngFuture ? climb.futureBit(youngFuture) : 0);
  renderVegetation(vegLayers, year, meta.today_year);
  renderClimb(youngFuture ? climbScenario : null);
  const limit = timberline.update(year, future, meta.today_year, bird.mesh.position, view.camera);
  renderTimberline(limit);
  placeLimitTags(limit);

  // History markers: show the latest event the clock just passed, if it is still recent. A jump (demo key, year
  // slider, map) passes over many events at once: only one within config.eventWindowYears of the new year is shown,
  // and a card from outside that window is cleared, so an old card never stays after a jump (2026-12-08).
  const recent = (e) => e.year <= year && year - e.year <= config.eventWindowYears;
  const passed = eventsFor(data, future).filter((e) => e.year > lastYear && recent(e));
  if (passed.length) showEvent(passed[passed.length - 1], () => openDrawer('history-section'));
  else if (shownEvent() && !recent(shownEvent())) hideEvent();
  lastYear = year;

  renderPanel({
    year,
    futureLabel: future ? `${meta.futures[future].label}, ${meta.futures[future].pathway}` : '',
    values,
    birdMeters: terrain.heightAt(bird.mesh.position.x, bird.mesh.position.z),
  });
  renderClock({ year, playing, first: meta.first_year, last: meta.last_year, today: meta.today_year, future });

  renderer.render(scene, view.camera);
  requestAnimationFrame(frame);
}
requestAnimationFrame(frame);

