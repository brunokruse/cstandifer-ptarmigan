// What the visitor reads. On screen: the year and the bird's height, plus a short history line.
// In the About drawer: each value with its status in words, where the bird stands compared with its band,
// and the history so far with sources.

const rows = [
  { key: 'treeline', label: 'Treeline' },
  { key: 'snowline', label: 'Snowline' },
  { key: 'bandLow', label: 'Habitat band, bottom' },
  { key: 'bandHigh', label: 'Habitat band, top' },
  { key: 'trail', label: 'Trail' },
];

const el = (id) => document.getElementById(id);

// Scenarios are shown as "a possible future", per data/README.md.
const statusWords = (status) => (status === 'scenario' ? 'a possible future' : status);

function meters(v) {
  if (v === null) return 'unknown';
  if (typeof v === 'string') return v;
  return `${Math.round(v).toLocaleString('en-US')} m`;
}

export function renderPanel({ year, futureLabel, values, birdMeters }) {
  el('year-label').textContent = Math.floor(year);
  el('elevation').textContent = meters(birdMeters);
  el('future-label').textContent = futureLabel || '';

  el('values').innerHTML = rows
    .map(({ key, label }) => {
      const { value, status } = values[key];
      return `<li><span>${label}</span><span>${meters(value)} <span class="status">${statusWords(status)}</span></span></li>`;
    })
    .join('');

  // The bird's height is read off the real terrain (measured, except where today's tracks were removed and the
  // ground refilled, which is an estimate). The tag shows the band's status, since the band is the uncertain part.
  el('bird-status').innerHTML = `${birdLine(birdMeters, values)} <span class="status">${values.bandLow.status}</span>`;
}

function birdLine(m, { treeline, bandLow, bandHigh }) {
  const here = `${meters(m)}.`;
  if (bandLow.value === null) return `${here} Habitat band unknown.`;
  // The treeline here is the placeholder height from data.json, not the drawn trees (those follow the forest maps),
  // so this says "below the treeline" rather than "in the trees".
  if (treeline.value !== null && m < treeline.value) return `${here} Below the treeline. Not your ground.`;
  if (m < bandLow.value) return `${here} Below your habitat band.`;
  if (m > bandHigh.value) return `${here} Above your habitat band.`;
  return `${here} Inside your habitat band.`;
}

export function renderClock({ year, playing, first, last, today, future }) {
  const slider = el('year-slider');
  if (document.activeElement !== slider) slider.value = year;
  el('play').textContent = playing ? 'Pause' : 'Play';
  let note = '';
  if (Math.floor(year) === today) note = future ? 'Today.' : 'Today. Choose a future to go on.';
  else if (year > today) note = 'After today. Values follow the future you chose.';
  el('clock-note').textContent = note;
}

// A history marker: a short line on screen for a few seconds, with "Read more" opening the drawer,
// where every event so far is listed with its sources.
let eventTimer = null;
const seen = new Set();
// History events read better as "documented" (a measured fact in the past) and "planned" (a projected event).
const tagFor = (event) => ({ measured: 'documented', projected: 'planned' }[event.status] || event.status);

export function showEvent(event, onReadMore) {
  const box = el('event');
  box.innerHTML = `<strong>${event.year}</strong> ${event.label} <button type="button">Read more</button>`;
  box.querySelector('button').addEventListener('click', onReadMore);
  box.classList.add('show');
  clearTimeout(eventTimer);
  // After it fades, empty the box so its button can't be reached with Tab while invisible.
  eventTimer = setTimeout(() => { box.classList.remove('show'); setTimeout(() => { box.innerHTML = ''; }, 600); }, 7000);

  const key = `${event.year}|${event.label}`;
  if (seen.has(key)) return;
  seen.add(key);
  const item = document.createElement('li');
  item.innerHTML = `<strong>${event.year}</strong> ${event.label} <span class="status">${tagFor(event)}</span><br><small>Sources: ${event.sources.join(', ')}</small>`;
  el('history').prepend(item);
}

// When the clock loops back to the start, the history list starts over too.
export function clearHistory() {
  seen.clear();
  el('history').innerHTML = '';
}

// The forest and scrub line, top right: for each layer, which real map each side shows this year, with its status
// in words. Tree and shrub species are never named (decision 2026-12-02).
const sideNames = { fr: 'French side', ch: 'Swiss side' };
const layerNames = { forest: 'Forest', scrub: 'Scrub' };
const tag = (words) => `<span class="status">${words}</span>`;

// newest: the newest map year of any track. A map held past it stands in for the future (Caitlin, 2026-12-02:
// "2023 map held, future not mapped"). One held before it stands in for years its own series did not map; when a
// newer map of that side exists in data.json but is not drawn (laterUnused), the label says so, and says when it
// was made another way (Caitlin, 2026-12-03).
function describeTrack(state, year, newest, laterUnused) {
  switch (state.kind) {
    case 'map':
      return `${state.step.year} map ${tag(state.step.status)}`;
    case 'between':
      return `changing from the ${state.from.year} map ${tag(state.from.status)} to the ${state.to.year} map ${tag(state.to.status)}; years between not mapped ${tag('placeholder transition')}`;
    case 'held': {
      if (year >= newest + 1) return `${state.step.year} map held, future not mapped ${tag('placeholder')}`;
      const later = laterUnused(state.step);
      if (!later) return `${state.step.year} map held, later years not mapped ${tag('placeholder')}`;
      const how = later.sameSources ? 'is not used' : 'uses a different method and is not used';
      return `${state.step.year} map held; the ${later.year} map ${how} ${tag('placeholder')}`;
    }
    default:
      return `no data ${tag('missing')}`;
  }
}

let lastVegetation = '';
export function renderVegetation(layers, year, holdAfterLast) {
  const newest = Math.max(...layers.layers.flatMap((layer) => layers.sides.flatMap((side) => layers.tracks[layer][side].map((s) => s.year))));
  const html = layers.layers.map((layer) => {
    const parts = layers.sides.map((side) => ({ side, text: describeTrack(layers.stateAt(layer, side, year, holdAfterLast), year, newest,
      (step) => layers.laterUnusedMap(layer, side, step)) }));
    const body = parts.every((p) => p.text === parts[0].text)
      ? `Both sides: ${parts[0].text}`
      : parts.map((p) => `${sideNames[p.side]}: ${p.text}`).join('. ');
    return `<p><span><strong>${layerNames[layer]}.</strong> ${body}.</span></p>`;
  }).join('');
  if (html === lastVegetation) return;
  lastVegetation = html;
  el('vegetation-key').innerHTML = html;
}

// The projected natural forest limit line (timberline.js), top right, after today. shown: { entry, amount } or null.
// Says what the line is and is not, its status, its pathway and model, and that its fade-in timing is a placeholder.
let lastTimberline = '';
export function renderTimberline(shown) {
  const box = el('timberline-key');
  const html = shown
    ? `<span><strong>Projected natural forest limit ${shown.entry.period}</strong>, ${shown.entry.pathway} (FOEN model ${shown.entry.model}), Swiss side: where climate would allow forest, with people and shrub forest left out of the model; not where trees stand ${tag(shown.entry.status)}. Dashed pale line on the ground, labelled. ${shown.amount < 1 ? `Fading in until ${shown.entry.first_year}` : `Faded in from today to ${shown.entry.first_year}`} ${tag('placeholder timing')}.</span>`
    : '';
  if (html === lastTimberline) return;
  lastTimberline = html;
  box.hidden = !shown;
  box.innerHTML = html;
}
