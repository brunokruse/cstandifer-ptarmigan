// Starts the scene: loads the data and the real Col de Balme terrain, places the stand-in bird, and runs the loop.

import * as THREE from 'three';
import { config } from './config.js';
import { loadData, valueAt, stateAt, eventsFor } from './data.js';
import { loadTerrain } from './terrain.js';
import { tileTerrain } from './terrain-tiles.js';
import { Sky } from 'three/addons/objects/Sky.js';
import { createBird } from './bird.js';
import { createGroundDetail } from './ground-detail.js';
import { warmUp } from './warmup.js';
import { createFollowCamera } from './camera.js';
import { createClock } from './clock.js';
import { renderPanel, renderClock, showEvent, clearHistory } from './hud.js';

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
// Cut the terrain into tiles so the parts outside the view are skipped (web/src/terrain-tiles.js). Same look.
// ?notiles draws the original whole meshes, for comparing.
if (!new URLSearchParams(location.search).has('notiles')) tileTerrain(terrain.group);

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
  new THREE.MeshBasicMaterial({ color: '#d1301f', transparent: true, depthTest: false }),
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
  // Drawn by year for now: the treeline (forest below it) and the habitat band. Snow, glaciers, scrub and trails
  // come back as their own year layers later.
  terrain.setBand(values.bandLow.value, values.bandHigh.value);
  terrain.setTreeline(values.treeline.value);
}

window.addEventListener('resize', () => {
  renderer.setSize(window.innerWidth, window.innerHeight);
  view.camera.aspect = window.innerWidth / window.innerHeight;
  view.camera.updateProjectionMatrix();
});

// Main loop.
const timer = new THREE.Clock();
bird.update(0);
view.snap(bird.mesh, bird.heading());

// Warm-up (warmup.js): build the close-up ground around the bird and draw everything once while "loading" still shows,
// so the first approach does not stop for a second to prepare its shaders and pictures.
for (let i = 0; i < 40; i++) groundDetail.update(bird.mesh.position);
await warmUp(renderer, scene, view.camera, () => renderer.render(scene, view.camera));
loading.hidden = true;

let lastYear = meta.first_year - 1;

function frame() {
  const dt = Math.min(timer.getDelta(), 0.1);
  clock.tick(dt);
  bird.update(dt);
  view.update(bird.mesh, bird.heading(), dt);
  groundDetail.group.visible = view.zoom() < 0.6;
  groundDetail.update(bird.mesh.position); // builds a few tiles a frame, even while hidden, so they are ready
  if (fpsBox) {
    fpsFrames++;
    const now = performance.now();
    if (now - fpsStart > 1000) {
      const c = groundDetail.counts();
      fpsBox.textContent = `${Math.round((fpsFrames * 1000) / (now - fpsStart))} fps | tufts ${c.tufts} flowers ${c.flowers} stones ${c.stones} tiles ${c.tiles}`;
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

  // History markers: show the latest event the clock just passed.
  const passed = eventsFor(data, future).filter((e) => e.year > lastYear && e.year <= year);
  if (passed.length) showEvent(passed[passed.length - 1], () => openDrawer('history-section'));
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

