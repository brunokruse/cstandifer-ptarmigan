// Starts the scene: loads the data and the real Col de Balme terrain, places the stand-in bird, and runs the loop.

import * as THREE from 'three';
import { config } from './config.js';
import { loadData, valueAt, stateAt, eventsFor } from './data.js';
import { loadTerrain } from './terrain.js';
import { createBird } from './bird.js';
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

const scene = new THREE.Scene();
scene.background = new THREE.Color('#a9c3e3');
// Mountain haze. A look choice: thin near the bird, thicker toward the far peaks.
scene.fog = new THREE.Fog('#a9c3e3', 4000, 70000);
scene.add(new THREE.HemisphereLight('#dfeaf7', '#5a5448', 1.0));
// Morning sun from the south-east, as in the photo-matched previews (azimuth 125, elevation 33 degrees).
const sun = new THREE.DirectionalLight('#fff3e3', 2.2);
const sunAz = THREE.MathUtils.degToRad(125);
const sunEl = THREE.MathUtils.degToRad(33);
sun.position.set(Math.sin(sunAz) * Math.cos(sunEl), Math.sin(sunEl), -Math.cos(sunAz) * Math.cos(sunEl)).multiplyScalar(10000);
scene.add(sun);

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
loading.hidden = true;

// Full credits come from the terrain files themselves, so the screen and the data never disagree.
const c = terrain.credits;
document.getElementById('credits').innerHTML =
  `${c.ign}. ${c.swisstopo}. ${c.copernicus_notice[0].toUpperCase()}${c.copernicus_notice.slice(1)}. ${c.copernicus_liability}. ` +
  `${c.openstreetmap.replace('© OpenStreetMap contributors', '© <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap contributors</a>')}.`;

const bird = createBird(config, terrain);
scene.add(bird.mesh);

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

let lastYear = meta.first_year - 1;

function frame() {
  const dt = Math.min(timer.getDelta(), 0.1);
  clock.tick(dt);
  bird.update(dt);
  view.update(bird.mesh, bird.heading(), dt);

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
