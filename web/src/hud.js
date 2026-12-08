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
let eventShown = null; // the event on the card now, or null
const seen = new Set();
// History events read better as "documented" (a measured fact in the past) and "planned" (a projected event).
const tagFor = (event) => ({ measured: 'documented', projected: 'planned' }[event.status] || event.status);

export function showEvent(event, onReadMore) {
  const box = el('event');
  box.innerHTML = `<strong>${event.year}</strong> ${event.label} <button type="button">Read more</button>`;
  box.querySelector('button').addEventListener('click', onReadMore);
  box.classList.add('show');
  eventShown = event;
  clearTimeout(eventTimer);
  eventTimer = setTimeout(hideEvent, 7000);

  const key = `${event.year}|${event.label}`;
  if (seen.has(key)) return;
  seen.add(key);
  const item = document.createElement('li');
  item.innerHTML = `<strong>${event.year}</strong> ${event.label} <span class="status">${tagFor(event)}</span><br><small>Sources: ${event.sources.join(', ')}</small>`;
  el('history').prepend(item);
}

// Fades the card out. After it fades, the box is emptied so its button can't be reached with Tab while invisible.
let emptyTimer = null;
export function hideEvent() {
  const box = el('event');
  clearTimeout(eventTimer);
  clearTimeout(emptyTimer);
  eventShown = null;
  box.classList.remove('show');
  emptyTimer = setTimeout(() => { if (!eventShown) box.innerHTML = ''; }, 600);
}

// The event on the card now, or null.
export const shownEvent = () => eventShown;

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
// was made another way (Caitlin, 2026-12-03). Before a side's first map and after its last, data.json may hold an
// assumption (scrub_timeline): its label says what it is, what it is derived from, and its status. Draft words for
// Caitlin (2026-12-07).
function laterNote(laterUnused, step) {
  const later = laterUnused(step);
  if (!later) return '';
  return `; the ${later.year} map ${later.sameSources ? 'is not used' : 'uses a different method and is not used'}`;
}

const pct = (share) => `${Math.round(share * 100)}%`;

// Before the first map, an assumption (data.json scrub_timeline.sides.<side>.before). Every number, year and phrase
// comes from data.json: hud_words when the side has its own short wording, otherwise the flat-then-growing rule.
function describeBefore(info, year) {
  const status = tag(statusWords(info.status));
  if (info.hud_words) return `assumed: ${info.hud_words} ${status}`;
  const floor = info.floor_share_of_first_map;
  if (year < info.grow_from_year) {
    return `assumed: held at about ${pct(floor.core)} of the ${info.first_map_year} map (${pct(floor.near)} near the col) while more cows grazed the alps, derived from ${info.derived_from} ${status}`;
  }
  const basis = info.grow_from_basis?.short ? ` (${info.grow_from_basis.short})` : '';
  return `assumed: growing from ${info.grow_from_year}${basis} to the ${info.first_map_year} map at the measured Balme rate; years not mapped ${status}`;
}

// After the last map, an assumption (data.json scrub_timeline.sides.<side>.after). Up to today it is a placeholder
// (the years were not mapped); after today it is a possible future.
function describeAfter(info, year, today, later) {
  if (year <= today) {
    return `assumed: growing from the ${info.last_map_year} map at ${info.pace_words}; years not mapped${later} ${tag(statusWords(info.status_until_today ?? info.status))}`;
  }
  return `growing from the ${info.last_map_year} map at ${info.pace_words}, the same in both futures ${tag(statusWords(info.status))}`;
}

// A step is a real map ("1982 map") or a map derived by us (data.json <layer>_timeline derived_map), which is named
// by its own words so it never reads as a real map: "1863 forest derived by us from ...".
const stepName = (step) => (step.derived ? `${step.year} forest ${step.words}` : `${step.year} map`);

function describeTrack(state, year, newest, today, laterUnused) {
  switch (state.kind) {
    case 'map':
      return `${stepName(state.step)} ${tag(statusWords(state.step.status))}`;
    case 'between':
      return `changing from the ${stepName(state.from)} ${tag(statusWords(state.from.status))} to the ${stepName(state.to)} ${tag(statusWords(state.to.status))}; years between not mapped ${tag('placeholder transition')}`;
    case 'heldBack':
      if (state.step.derived) return `${stepName(state.step)}, held back; earlier years not mapped ${tag(statusWords(state.step.status))}`;
      return `${state.step.year} map held back, earlier years not mapped ${tag('placeholder')}`;
    case 'before':
      return describeBefore(state.rule.info, year);
    case 'after':
      return describeAfter(state.rule.info, year, today, laterNote(laterUnused, state.step));
    case 'held': {
      if (year >= newest + 1) return `${state.step.year} map held, future not mapped ${tag('placeholder')}`;
      const note = laterNote(laterUnused, state.step);
      if (!note) return `${state.step.year} map held, later years not mapped ${tag('placeholder')}`;
      return `${state.step.year} map held${note} ${tag('placeholder')}`;
    }
    default:
      return `no data ${tag('missing')}`;
  }
}

let lastVegetation = '';
export function renderVegetation(layers, year, today) {
  const newest = Math.max(...layers.layers.flatMap((layer) => layers.sides.flatMap((side) => layers.tracks[layer][side].map((s) => s.year))));
  const html = layers.layers.map((layer) => {
    const parts = layers.sides.map((side) => ({ side, text: describeTrack(layers.stateAt(layer, side, year), year, newest, today,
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

// The forest limit lines (timberline.js), top right, after today. shown: { entries, amount } or null.
// For each side: what the line is and is not, how it is drawn (dashed or dotted), its status, its pathway and model.
// Then that the lines fade in on a placeholder timing.
const LIMIT_TEXT = {
  ch: (e) => `<strong>Projected natural forest limit ${e.period}</strong>, ${e.pathway} (FOEN model ${e.model}), Swiss side, dashed line: where climate would allow forest, with people and shrub forest left out of the model; not where trees stand ${tag(e.status)}.`,
  fr: (e) => `<strong>Forest limit ${e.period}, French side</strong>, ${e.pathway}, dotted line: derived by us from the Swiss model by elevation and slope direction; not published ${tag(e.status)}.`,
};
let lastTimberline = '';
export function renderTimberline(shown) {
  const box = el('timberline-key');
  let html = '';
  if (shown) {
    const first = shown.entries[0].first_year;
    const lines = shown.entries.map((e) => LIMIT_TEXT[e.side](e)).join(' ');
    html = `<span>${lines} Pale lines on the ground, each tagged. ${shown.amount < 1 ? `Fading in until ${first}` : `Faded in from today to ${first}`} ${tag('placeholder timing')}.</span>`;
  }
  if (html === lastTimberline) return;
  lastTimberline = html;
  box.hidden = !shown;
  box.innerHTML = html;
}

// The on-ground tag for a forest limit line (HTML), with its status word, so it reads without the HUD.
export function limitLabel(entry) {
  return entry.side === 'fr'
    ? `Forest limit, French side, ${entry.pathway} (dotted): derived by us from the Swiss model; not published ${tag(entry.status)}`
    : `Projected natural forest limit, Swiss side, ${entry.pathway} (dashed) ${tag(entry.status)}`;
}

// The young trees climbing above today's forest (tree-climb.js), top right, after today on the chosen future.
// scenario: data.json treeline_climb_scenario, or null when not shown. Words approved in Caitlin's brief, 2026-12-07.
let lastClimb = '';
export function renderClimb(scenario) {
  const box = el('climb-key');
  const html = scenario
    ? `<span><strong>Forest, after today.</strong> Young trees climbing about ${scenario.rate_m_per_decade} m per decade above the forest edge shown today, a possible future (pace from ${scenario.rate_study}, ${scenario.rate_sources.join(', ')}; part people leaving pastures, part warming) ${tag(scenario.status)}. Same pace in both futures; never past the forest limit.</span>`
    : '';
  if (html === lastClimb) return;
  lastClimb = html;
  box.hidden = !scenario;
  box.innerHTML = html;
}

// Source IDs as the visitor reads them: "S16, S51". And "words (S16)", or just "words" when there is no source.
const ids = (list) => list.join(', ');
const withSources = ({ words, sources }) => (sources?.length ? `${words} (${ids(sources)})` : words);

// The About drawer's paragraph on the young trees' pace and the French side, from data.json
// (treeline_climb_scenario). Written once at load. It says which pace is ours (the main pace and the low and high we
// chose) and which faster paces are published (check 2026-12-08).
export function renderClimbAbout(scenario) {
  const box = el('climb-about');
  if (!scenario) { box.hidden = true; return; }
  const faster = scenario.faster_published
    .map((pace) => withSources({ words: `${pace.m_per_decade} m per decade for ${pace.words}`, sources: pace.sources }))
    .join('; ');
  box.innerHTML = `Where the young trees' pace comes from: the scene uses about ${scenario.rate_m_per_decade} m per decade, the treeline rise measured by ${scenario.rate_study} (${ids(scenario.rate_sources)}), not at Balme. `
    + `As our own low and high we chose about ${scenario.rate_low_m_per_decade} m per decade (${scenario.range_studies.low}, ${ids(scenario.range_sources.low)}) and about ${scenario.rate_high_m_per_decade} m per decade (${scenario.range_studies.high}, ${ids(scenario.range_sources.high)}). `
    + `Faster paces are published: ${faster}. We did not use them: ${scenario.faster_not_used_because}. `
    + `The French side is even less certain. ${withSources(scenario.french_side_caveat)}. The French climb is shown anyway, as a possible future. `
    + 'On the ground, the dashed line is the Swiss forest limit (FOEN, projected); the dotted line is the French forest limit, derived by us from the Swiss model and not published.';
}

// The About drawer's paragraph on forest maps derived by us (data.json forest_timeline). Written once at load.
// Draft words for Caitlin (2026-12-08). Every year, step, area and source comes from data.json.
export function renderForestAbout(timeline) {
  const box = el('forest-about');
  const map = timeline?.sides?.ch?.derived_map;
  if (!map) { box.hidden = true; return; }
  const ha = (v) => `${Math.round(v)} ha`;
  const m = (v) => `${v.toLocaleString('en-US')} m`;
  const [frenchFrom, frenchTo] = map.french_years;
  const swiss = map.swiss_map_year;
  const caveats = map.caveats.map(withSources).join('. ');
  box.innerHTML = `The Swiss forest before ${swiss} has no map, so we made one: the ${map.year} forest on the Swiss side is ${map.words}. `
    + `We measured, on the French side, how much the forest grew between the ${frenchFrom} and ${frenchTo} maps at each height (${map.band_m} m steps) and for each way a slope faces, and ran that backwards from the Swiss ${swiss} map, scaled to the shorter gap (${map.scaling_years.swiss} of ${map.scaling_years.french} years, as if the change were steady: our assumption). The edges of the ${swiss} forest go first. `
    + `Then every spot the Siegfried map of ${map.siegfried_years} (©swisstopo) shows as forest is added, even where the ${swiss} map has none; those are the only spots where forest disappears before ${swiss}. ${withSources(map.lost_forest_caveat)}. `
    + `Result, across the valley: about ${ha(map.area_ha.derived_1863)} of Swiss forest in ${map.year} (95% of it below ${m(map.p95_m.derived_1863)}), against ${ha(map.area_ha.arealstatistik_1982)} on the ${swiss} map (95% below ${m(map.p95_m.arealstatistik_1982)}). Between the two, each tree that differs grows or shrinks steadily; the years between were not mapped. `
    + `It is our assumption, not a record: ${tag(statusWords(map.status))} (${ids(map.sources)}). ${caveats}. Where the forest did grow, it is part people leaving the high pastures, part warming.`;
}

// The map legend line for forest derived by us (index.html, legend-forest-derived), from the same data.
export function fillMapLegend(timeline) {
  const map = timeline?.sides?.ch?.derived_map;
  if (!map) return;
  el('legend-forest-derived').textContent = `Forest this year with no map: on the Swiss side before ${map.swiss_map_year}, ${map.words}; a placeholder (lighter, with broken lines)`;
}

// The About drawer's paragraph on scrub in years with no map, from data.json (scrub_timeline). Written once at load.
// Draft words for Caitlin (2026-12-07). Every year, pace, cap and source comes from data.json.
export function renderScrubAbout(timeline) {
  const box = el('scrub-about');
  if (!timeline) { box.hidden = true; return; }
  const ch = timeline.sides.ch;
  const fr = timeline.sides.fr;
  const r = timeline.rates_ha_per_year;
  const caps = timeline.caps;
  const n = (v) => v.toLocaleString('en-US');
  const basis = ch.before.grow_from_basis;
  const runsOut = Object.entries(timeline.ran_out_of_open_ground ?? {})
    .map(([where, y]) => `${where} in about ${y}`);
  box.innerHTML = `Scrub in years with no map is our assumption, made from the Swiss maps (BFS Arealstatistik ${r.mean_period}, ${ids(r.sources)}), never a record. `
    + `Before the first maps, scrub is held flat while more cows grazed the alps, then grows from ${ch.before.grow_from_year} (${basis.words}; ${ids(basis.sources)}) to the Swiss ${ch.before.first_map_year} map at the measured Balme pace. `
    + `That flat level is about ${pct(ch.before.floor_share_of_first_map.core)} of the ${ch.before.first_map_year} scrub across the valley and ${pct(ch.before.floor_share_of_first_map.near)} near the col; ${withSources(ch.before.floor_basis)}. `
    + `On the French side, the ${fr.before.first_map_year} map is scaled by the same Swiss curve. `
    + `After the last maps (Swiss ${ch.after.last_map_year}, French ${fr.after.last_map_year}), scrub keeps growing at the Balme mean for ${r.mean_period}: ${r.core.mean} ha a year across the valley and ${r.near.mean} near the col. `
    + `The measured pace ran from ${r.core.low} and ${r.near.low} ha a year (${r.low_period}) to ${r.core.high} and ${r.near.high} (${r.high_period}). `
    + `The pace is the same in both futures: ${withSources(timeline.same_pace_basis)}. It mixes cows leaving and warming, so it is a possible future, not a climate forecast. `
    + `New scrub keeps off rock, scree, ice, water, buildings and forest, has no dense green alder above ${n(caps.alder_dense_max_m.value)} m and no scrub above ${n(caps.any_scrub_max_m.value)} m (${ids(caps.any_scrub_max_m.sources)}), and its upper edge climbs no faster than ${caps.front_max_m_per_decade.value} m per decade (${ids(caps.front_max_m_per_decade.sources)}). `
    + 'It spreads first next to existing scrub, then into gullies and north-facing slopes; exactly where is a guess. '
    + (runsOut.length ? `Under these rules the open grass runs out: ${runsOut.join('; ')}. ` : '')
    + `${withSources(fr.after.caveat)}, so French scrub growth is even less certain.`;
}
