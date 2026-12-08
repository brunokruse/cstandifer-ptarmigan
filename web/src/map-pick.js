// The map: pick where the bird is (decision 2026-12-04, explore mode only; config.js play.mode).
// M or the Map button opens a top-down map of the walkable area (the same bounds the bird is kept inside). Click a
// spot, or move the cursor with the arrow keys and press Enter, to drop the bird there. Escape or M closes it.
// main.js decides what happens to the clock and the camera (onOpen, onClose, onDrop); this file only runs the map.

import { drawRelief, drawVegetationMasks, drawBorder, paintLayer, paintSolid, patternTile, PATTERNS } from './map-picture.js';

const el = (id) => document.getElementById(id);
// Ink for text and marks, and the red of the "You" marker (the same red as the ring in main.js).
const INK = '#1d2329';
export const YOU_RED = '#d1301f';
// The map's marks and text are sized for a map this many pixels across, then scaled to the real size.
const DESIGN_WIDTH_PX = 600;
// How many pattern tiles fit across the map.
const PATTERN_TILES_ACROSS = 90;
// The border is dashed every this many picture cells.
const BORDER_DASH_CELLS = 9;
const COUNTRY_NAMES = { fr: 'France', ch: 'Switzerland' };
const metres = (m) => `${Math.round(m).toLocaleString('en-US')} m`;

// climbShownAt(x, z): are young climbing trees shown on this spot now (tree-climb.js)? null when there are none.
export function createMapPick({
  terrain,
  vegLayers,
  look,
  getYear,
  climbShownAt = null,
  getBird,
  canOpen,
  onOpen,
  onClose,
  onDrop,
}) {
  const dialog = el('map-pick');
  const canvas = el('map-canvas');
  const readout = el('map-readout');
  const b = terrain.bounds;
  const widthM = b.maxX - b.minX;
  const heightM = b.maxZ - b.minZ;

  let relief = null; // worked out the first time the map opens; the ground never changes
  let border = null; // the same: the border and where to write the country names
  let base = null;   // relief plus this year's forest and scrub, at the canvas's size; redone each time it opens
  const cursor = { x: 0, z: 0 };

  // Legend swatches use the same tiles as the map, so they match exactly.
  for (const swatch of dialog.querySelectorAll('[data-pattern]')) {
    swatch.getContext('2d').drawImage(patternTile(swatch.dataset.pattern, swatch.width), 0, 0);
  }

  // Scene point to canvas pixel, and back. North (smaller z) is at the top.
  const toPixel = (x, z) => ({ px: ((x - b.minX) / widthM) * canvas.width, py: ((z - b.minZ) / heightM) * canvas.height });
  const clampToArea = (x, z) => ({ x: Math.min(b.maxX, Math.max(b.minX, x)), z: Math.min(b.maxZ, Math.max(b.minZ, z)) });

  function buildBase() {
    // The canvas is drawn at screen pixels, so the lines and text stay sharp on a Retina screen.
    const cssSize = canvas.getBoundingClientRect().width;
    canvas.width = canvas.height = Math.round(cssSize * Math.min(window.devicePixelRatio, 2));
    if (!relief) {
      relief = drawRelief({ heightAt: terrain.heightAt, bounds: b, cells: look.pictureCells, contourStepM: look.contourStepM, contourBoldM: look.contourBoldM });
    }
    base = document.createElement('canvas');
    base.width = base.height = canvas.width;
    const ctx = base.getContext('2d');
    ctx.imageSmoothingQuality = 'high';
    ctx.drawImage(relief.canvas, 0, 0, base.width, base.height);
    if (!border) border = drawBorder({ layers: vegLayers, bounds: b, cells: look.pictureCells, dashCells: BORDER_DASH_CELLS });
    const masks = drawVegetationMasks({ layers: vegLayers, year: getYear(), bounds: b, cells: look.pictureCells, climbShownAt });
    const tile = Math.round(canvas.width / PATTERN_TILES_ACROSS);
    // In order: not mapped first, then forest, scrub and young trees on top, then the border over everything.
    for (const layer of Object.keys(masks)) paintLayer(base, masks[layer], layer, tile);
    // The legend lists only the fills this year's map uses (the border and relief lines always show).
    for (const swatch of dialog.querySelectorAll('[data-pattern]')) {
      const layer = swatch.dataset.pattern;
      if (layer in masks) swatch.closest('li').hidden = !masks[layer].used;
    }
    paintSolid(base, border.mask, PATTERNS.border.ink);
  }

  // Everything that moves (the bird, the cursor) is drawn over the saved base each time.
  function draw() {
    const ctx = canvas.getContext('2d');
    const s = canvas.width / DESIGN_WIDTH_PX;
    ctx.drawImage(base, 0, 0);
    ctx.font = `600 ${Math.round(13 * s)}px system-ui, sans-serif`;
    ctx.textBaseline = 'middle';

    drawCountries(ctx, s);
    drawCol(ctx, s);
    drawYou(ctx, s);
    drawCursor(ctx, s);
    drawScaleBar(ctx, s);
    drawNorth(ctx, s);
  }

  function label(ctx, text, x, y, s, { fill = 'rgba(255,255,255,0.9)', ink = INK, align = 'left' } = {}) {
    const w = ctx.measureText(text).width + 10 * s;
    const left = align === 'center' ? x - w / 2 : x;
    ctx.fillStyle = fill;
    ctx.fillRect(left, y - 10 * s, w, 20 * s);
    ctx.fillStyle = ink;
    ctx.fillText(text, left + 5 * s, y);
  }

  // Each country's name, at the middle of its part of the map.
  function drawCountries(ctx, s) {
    for (const [side, at] of Object.entries(border.centres)) {
      const { px, py } = toPixel(at.x, at.z);
      label(ctx, COUNTRY_NAMES[side] ?? side, px, py, s, { align: 'center' });
    }
  }

  // The pass marker: the scene's origin.
  function drawCol(ctx, s) {
    const { px, py } = toPixel(0, 0);
    ctx.fillStyle = INK;
    ctx.beginPath();
    ctx.moveTo(px, py - 6 * s); ctx.lineTo(px + 6 * s, py + 5 * s); ctx.lineTo(px - 6 * s, py + 5 * s);
    ctx.fill();
    label(ctx, 'Col de Balme', px + 10 * s, py, s);
  }

  // The bird: a red ring with an arrow for the way it faces, and a "You" tag.
  function drawYou(ctx, s) {
    const bird = getBird();
    const { px, py } = toPixel(bird.x, bird.z);
    ctx.strokeStyle = YOU_RED;
    ctx.lineWidth = 3 * s;
    ctx.beginPath();
    ctx.arc(px, py, 7 * s, 0, Math.PI * 2);
    ctx.stroke();
    // Heading 0 faces south (+z), which is down on the map.
    ctx.beginPath();
    ctx.moveTo(px, py);
    ctx.lineTo(px + Math.sin(bird.heading) * 16 * s, py + Math.cos(bird.heading) * 16 * s);
    ctx.stroke();
    label(ctx, 'You', px, py - 20 * s, s, { fill: YOU_RED, ink: '#fff', align: 'center' });
  }

  function drawCursor(ctx, s) {
    const { px, py } = toPixel(cursor.x, cursor.z);
    ctx.lineWidth = 2 * s;
    for (const [colour, width] of [['#fff', 4 * s], [INK, 2 * s]]) {
      ctx.strokeStyle = colour;
      ctx.lineWidth = width;
      ctx.beginPath();
      ctx.arc(px, py, 10 * s, 0, Math.PI * 2);
      ctx.moveTo(px - 16 * s, py); ctx.lineTo(px - 5 * s, py);
      ctx.moveTo(px + 5 * s, py); ctx.lineTo(px + 16 * s, py);
      ctx.moveTo(px, py - 16 * s); ctx.lineTo(px, py - 5 * s);
      ctx.moveTo(px, py + 5 * s); ctx.lineTo(px, py + 16 * s);
      ctx.stroke();
    }
  }

  function drawScaleBar(ctx, s) {
    const length = (look.scaleBarM / widthM) * canvas.width;
    const x = 16 * s;
    const y = canvas.height - 20 * s;
    ctx.fillStyle = 'rgba(255,255,255,0.85)';
    ctx.fillRect(x - 6 * s, y - 22 * s, length + 12 * s, 32 * s);
    ctx.fillStyle = INK;
    ctx.fillRect(x, y, length, 4 * s);
    ctx.fillRect(x, y - 4 * s, 2 * s, 8 * s);
    ctx.fillRect(x + length - 2 * s, y - 4 * s, 2 * s, 8 * s);
    ctx.fillText(look.scaleBarM >= 1000 ? `${look.scaleBarM / 1000} km` : `${look.scaleBarM} m`, x, y - 11 * s);
  }

  function drawNorth(ctx, s) {
    const x = canvas.width - 22 * s;
    const y = 22 * s;
    label(ctx, 'N', x, y + 12 * s, s, { align: 'center' });
    ctx.fillStyle = INK;
    ctx.beginPath();
    ctx.moveTo(x, y - 14 * s); ctx.lineTo(x + 6 * s, y - 2 * s); ctx.lineTo(x - 6 * s, y - 2 * s);
    ctx.fill();
  }

  function setCursor(x, z) {
    Object.assign(cursor, clampToArea(x, z));
    readout.textContent = `Cursor: ${metres(terrain.heightAt(cursor.x, cursor.z))} above sea level. Click or press Enter to land here.`;
    draw();
  }

  function open() {
    if (dialog.open || !canOpen()) return;
    onOpen();
    // Let go of focus first (the Map button, say), so that when the map closes, focus goes back to the page and
    // Space, Enter and the arrows reach the scene again instead of pressing that button.
    document.activeElement?.blur();
    dialog.showModal();
    el('map-year').textContent = Math.floor(getYear());
    buildBase();
    const bird = getBird();
    setCursor(bird.x, bird.z);
    canvas.focus();
  }

  function close() {
    if (dialog.open) dialog.close(); // the 'close' event below tells main.js
  }

  function dropAt(x, z) {
    const spot = clampToArea(x, z);
    close();
    onDrop(spot.x, spot.z);
  }

  // Canvas pixel under the mouse, as a scene point.
  function pointerToScene(e) {
    const r = canvas.getBoundingClientRect();
    return { x: b.minX + ((e.clientX - r.left) / r.width) * widthM, z: b.minZ + ((e.clientY - r.top) / r.height) * heightM };
  }

  canvas.addEventListener('pointermove', (e) => { const p = pointerToScene(e); setCursor(p.x, p.z); });
  canvas.addEventListener('click', (e) => { const p = pointerToScene(e); dropAt(p.x, p.z); });

  // Keys inside the map stay inside the map: the bird does not walk and Space, Z and B do nothing behind it.
  // Key releases are let through, so a key held when the map opened is not stuck down for the bird.
  dialog.addEventListener('keydown', (e) => {
    e.stopPropagation();
    const step = e.shiftKey ? look.cursorFastStepM : look.cursorStepM;
    const moves = { ArrowUp: [0, -step], ArrowDown: [0, step], ArrowLeft: [-step, 0], ArrowRight: [step, 0] };
    if (moves[e.code]) {
      e.preventDefault();
      setCursor(cursor.x + moves[e.code][0], cursor.z + moves[e.code][1]);
    } else if (e.code === 'Enter' && e.target.tagName !== 'BUTTON') {
      e.preventDefault();
      dropAt(cursor.x, cursor.z);
    } else if (e.code === 'KeyM') {
      close();
    }
  });
  // Escape closes a modal dialog by itself; 'close' covers every way out.
  dialog.addEventListener('close', onClose);
  el('map-close').addEventListener('click', close);
  el('map-open').addEventListener('click', open);
  window.addEventListener('keydown', (e) => {
    if (e.code === 'KeyM' && e.target.tagName !== 'INPUT' && !dialog.open) open();
  });

  return { open, close, dropAt, isOpen: () => dialog.open };
}
