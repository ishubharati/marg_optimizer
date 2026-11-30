/* Jammu Smart Route Optimizer front end: the city map, the on-map setup, the route sheet
   and the vehicle simulation. Shared by the Streamlit app (as a custom component, which
   appends `export default mount`) and the standalone pages from scripts/demo_simulation.py.
   mount({parentElement, data, setTriggerValue}) may be called again with new data. */

const LEAFLET = 'https://unpkg.com/leaflet@1.9.4/dist/';
const EASE = 'cubic-bezier(.22,1,.36,1)';
const REDUCE = matchMedia('(prefers-reduced-motion: reduce)').matches;
const rad = Math.PI / 180;
const hav = (a, b) => {
  const dl = (b[0] - a[0]) * rad, dn = (b[1] - a[1]) * rad;
  const h = Math.sin(dl / 2) ** 2 + Math.cos(a[0] * rad) * Math.cos(b[0] * rad) * Math.sin(dn / 2) ** 2;
  return 12742000 * Math.asin(Math.sqrt(h));
};
const esc = s => String(s).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const km = (m, dp = 2) => (m / 1000).toFixed(dp);
function clock(s) {
  s = Math.max(0, Math.round(s));
  const h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60), x = String(s % 60).padStart(2, '0');
  return h ? `${h}:${String(m).padStart(2, '0')}:${x}` : `${m}:${x}`;
}

const TRUCK = `<svg class="veh" viewBox="0 0 20 40" aria-hidden="true">
  <rect x="1.5" y="13" width="17" height="24.5" rx="2.5" fill="#2E9A63" stroke="#17222D" stroke-width="1.2"/>
  <path d="M4 18h12M4 22.5h12M4 27h12M4 31.5h12" stroke="#1F7A4D" stroke-width="1.4"/>
  <rect x="3" y="35" width="14" height="3.5" rx="1" fill="#17222D"/>
  <rect x="2.5" y="1" width="15" height="11.5" rx="3" fill="#1F7A4D" stroke="#17222D" stroke-width="1.2"/>
  <rect x="4.5" y="3" width="11" height="4" rx="1.2" fill="#B9D7E8"/>
  <rect class="b1" x="4.5" y="8.6" width="4.5" height="2" rx=".8" fill="#F0A202"/>
  <rect class="b2" x="11" y="8.6" width="4.5" height="2" rx=".8" fill="#F0A202"/></svg>`;
const AMBULANCE = `<svg class="veh" viewBox="0 0 20 34" aria-hidden="true">
  <rect x="1" y="1" width="18" height="32" rx="4.5" fill="#fff" stroke="#17222D" stroke-width="1.4"/>
  <rect x="3" y="4" width="14" height="5" rx="1.6" fill="#9FB3C8"/>
  <rect class="l" x="3" y="11" width="7" height="2.8" rx="1" fill="#D62839"/>
  <rect class="r" x="10" y="11" width="7" height="2.8" rx="1" fill="#2F6FDB"/>
  <path d="M10 17.5v10M5 22.5h10" stroke="#D62839" stroke-width="2.8"/></svg>`;
const LOGO = `<svg viewBox="0 0 28 28" aria-hidden="true"><rect width="28" height="28" rx="8" fill="#17222D"/>
  <path d="M8 20c2-5 5-1 7-5s3-6 5-7" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round"/>
  <circle cx="8" cy="20" r="2.2" fill="#fff"/><circle cx="20" cy="8" r="2.2" fill="#F0A202"/></svg>`;
const X = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M4 4l8 8M12 4l-8 8" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>';
const CHECK = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3.5 8.5l3 3 6-7" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>';
const ICON = {
  play: '<svg viewBox="0 0 20 20"><path d="M6 3.5l11 6.5-11 6.5z"/></svg>',
  pause: '<svg viewBox="0 0 20 20"><path d="M5 3h3.5v14H5zM11.5 3H15v14h-3.5z"/></svg>',
  replay: '<svg viewBox="0 0 20 20"><path d="M10 3a7 7 0 1 1-6.6 4.7l1.9.6A5 5 0 1 0 10 5v3L5.5 4 10 0z"/></svg>',
};
const V = {
  cpp: {name: 'Garbage round', job: 'Cover every street', noun: 'truck', color: '#1F7A4D', svg: TRUCK, size: [18, 36],
        about: 'One closed loop that drives every street at least once and returns to the depot, repeating as little road as possible',
        driven: 'Collected'},
  tsp: {name: 'Ambulance run', job: 'Visit every stop', noun: 'ambulance', color: '#D62839', svg: AMBULANCE, size: [18, 30],
        about: 'The shortest order to visit every stop once and return to base', driven: 'Driven'},
};
const SOLVER_NOTE = {
  'Held–Karp (exact)': 'Exact, fine up to 16 stops',
  'Brute force (exact)': 'Exact, tries every order, up to 10 stops',
  'Nearest Neighbour (heuristic)': 'Fast, not always the shortest',
  'Nearest Neighbour + 2-opt': 'Fast, then untangles crossings',
};

function mount(c) {
  const root = c.parentElement;
  if (!root.__rx || !root.__rx.el.isConnected) root.__rx = createApp(root);
  root.__rx.update(c.data || {}, c.setTriggerValue || (() => {}));
}

function createApp(root) {
  const el = document.createElement('div');
  el.className = 'rx';
  el.innerHTML = `
    <link rel="stylesheet" href="${LEAFLET}leaflet.css">
    <div class="rx-map" role="region" aria-label="City map"></div>
    <header class="rx-bar">
      <div class="rx-brand">${LOGO}<span>Jammu Smart Route Optimizer</span></div>
      <div class="rx-modes" role="group" aria-label="Vehicle">${['cpp', 'tsp'].map(t => `
        <button type="button" data-task="${t}" aria-pressed="false"><span class="rx-tile">${V[t].svg}</span>
          <span><b>${V[t].name}</b><small>${V[t].job}</small></span></button>`).join('')}</div>
      <label class="rx-area"><span>Area</span><select></select></label>
    </header>
    <p class="rx-hint" hidden></p>
    <aside class="rx-card" aria-label="Route sheet"></aside>
    <section class="rx-dock" aria-label="Playback" hidden>
      <button type="button" class="rx-play" aria-label="Play"></button>
      <div class="rx-strip"><div class="rx-track"><div class="rx-fill"></div></div><div class="rx-knob"></div>
        <input class="rx-scrub" type="range" min="0" step="any" value="0" aria-label="Position along the route"></div>
      <div class="rx-read"><b class="rx-dist"></b><span class="rx-time"></span></div>
      <div class="rx-under"><p class="rx-status" aria-live="polite"></p>
      <div class="rx-ctrl">
        <label class="rx-speed"><span>Speed</span><input type="range" min="5" max="60" step="5"><output></output></label>
        <fieldset class="rx-mult"><legend>Playback</legend>${[1, 5, 10, 25, 60].map(x =>
          `<label><input type="radio" name="rx-mult" value="${x}" ${x === 25 ? 'checked' : ''}><span>${x}×</span></label>`).join('')}</fieldset>
        <button type="button" class="rx-ghost rx-restart">Restart</button>
      </div></div>
    </section>
    <div class="rx-busy" hidden><span class="rx-spin"></span><span class="rx-busy-text"></span></div>
    <div class="rx-toast" role="status" aria-live="polite"></div>`;
  root.appendChild(el);
  const app = {el, $: s => el.querySelector(s), data: null, send: () => {}, layers: {}, stops: [], depot: 0,
               method: null, resultId: null, nextNo: 1, sim: null, view: 'setup'};
  app.ready = import(LEAFLET + 'leaflet-src.esm.js').then(L => { app.L = L; initMap(app); });
  app.update = (data, send) => update(app, data, send);
  el.querySelectorAll('.rx-modes button').forEach(b => b.onclick = () => {
    if (b.getAttribute('aria-pressed') === 'true') return;
    el.querySelectorAll('.rx-modes button').forEach(x => x.setAttribute('aria-pressed', x === b));
    busy(app, true, 'Loading the area');
    app.send('action', {type: 'mode', task: b.dataset.task});
  });
  app.$('.rx-area select').onchange = e => { busy(app, true, 'Loading the area'); app.send('action', {type: 'area', area: e.target.value}); };
  addEventListener('keydown', e => {
    if (e.code === 'Space' && e.target === document.body && app.sim) { e.preventDefault(); app.sim.toggle(); }
  });
  return app;
}

function initMap(app) {
  const {L} = app;
  const map = app.map = L.map(app.$('.rx-map'), {zoomControl: false, zoomSnap: 0.25});
  L.control.zoom({position: 'topleft'}).addTo(map);
  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',
    {maxZoom: 19, attribution: '&copy; OpenStreetMap contributors'}).addTo(map);
  map.setView([32.72, 74.86], 15);
  new ResizeObserver(() => map.invalidateSize()).observe(app.$('.rx-map'));
  map.on('click', e => addStopAt(app, e.latlng));
}

async function update(app, data, send) {
  app.send = send;
  await app.ready;
  const prev = app.data;
  app.data = data;
  const changed = !prev || prev.area !== data.area || prev.task !== data.task || prev.ready !== data.ready;
  if (changed) {
    app.el.dataset.task = data.task;
    app.el.classList.toggle('rx-static', !!data.static);
    app.el.querySelectorAll('.rx-modes button').forEach(b => b.setAttribute('aria-pressed', b.dataset.task === data.task));
    app.$('.rx-area select').innerHTML = (data.areas || []).map(a =>
      `<option value="${esc(a.key)}" ${a.key === data.area ? 'selected' : ''}>${esc(a.label)}</option>`).join('');
    app.depot = data.depot ?? 0;
    app.method = data.method;
    app.stops = (data.stops || []).map(([i, name]) => ({i, name}));
    app.nextNo = Math.max(0, ...app.stops.map(s => +(/(\d+)$/.exec(s.name) || [0, 0])[1])) + 1;
    app.resultId = null;
    drawNetwork(app);
  }
  if (data.error && data.error.id !== prev?.error?.id) toast(app, data.error.text, true);
  if (data.result && data.result.id !== app.resultId) {
    app.resultId = data.result.id;
    showResult(app, data.result);
  } else if (changed) {
    showSetup(app);
  }
  busy(app, false);
}

/* ---------- map layers ---------- */

function drawIn(layer, ms, delay = 0) {
  const p = layer && layer.getElement && layer.getElement();
  if (REDUCE || !p) return Promise.resolve();
  const n = p.getTotalLength();
  Object.assign(p.style, {transition: 'none', strokeDasharray: `${n} ${n}`, strokeDashoffset: n});
  p.getBoundingClientRect();
  p.style.transition = `stroke-dashoffset ${ms}ms ${EASE} ${delay}ms`;
  p.style.strokeDashoffset = 0;
  return new Promise(done => setTimeout(() => {
    p.style.strokeDasharray = p.style.strokeDashoffset = p.style.transition = '';
    done();
  }, ms + delay + 40));
}

function fit(app, bounds) {
  const wide = innerWidth > 760, card = app.$('.rx-card').offsetWidth;
  app.map.fitBounds(bounds, wide
    ? {paddingTopLeft: [64, 104], paddingBottomRight: [card + 48, app.view === 'report' ? 136 : 64], animate: false}
    : {padding: [16, 16], animate: false});
}

function drawNetwork(app) {
  const {L, map} = app, d = app.data;
  for (const k of ['net', 'setup', 'result']) { app.layers[k]?.remove(); app.layers[k] = null; }
  stopSim(app);
  if (!d.ready) return;
  const lines = d.network.map(l => L.polyline(l, {color: '#7D8B99', weight: 2.5, opacity: .75, interactive: false}));
  app.layers.net = L.layerGroup(lines).addTo(map);
  app.bounds = L.latLngBounds(d.network.flat());
  fit(app, app.bounds);
  // the city draws itself outward from its centre
  const c = app.bounds.getCenter(), step = Math.min(6, 700 / lines.length);
  lines.map((l, k) => [l, hav([c.lat, c.lng], d.network[k][0])]).sort((a, b) => a[1] - b[1])
    .forEach(([l], n) => drawIn(l, 500, n * step));
}

function pinIcon(app, s, extra = '') {
  return app.L.divIcon({className: '', html: `<span class="rx-pin ${s.base ? 'base' : ''} ${extra}">${esc(s.label)}</span>`,
                        iconSize: [24, 24], iconAnchor: [12, 12]});
}

/* ---------- setup ---------- */

function showSetup(app) {
  app.view = 'setup';
  stopSim(app);
  app.layers.result?.remove();
  app.layers.result = null;
  app.$('.rx-dock').hidden = true;
  drawSetupLayers(app);
  renderSetupCard(app);
  if (app.bounds) fit(app, app.bounds);
}

function drawSetupLayers(app) {
  const {L, map} = app, d = app.data;
  app.layers.setup?.remove();
  app.layers.setup = null;
  if (!d.ready || d.static || app.view !== 'setup') return;
  const g = app.layers.setup = L.layerGroup().addTo(map);
  if (d.task === 'cpp') {
    d.nodes.forEach(([lat, lon], i) => L.circleMarker([lat, lon], {radius: 5, weight: 1.5, color: '#5A6876', fillColor: '#fff',
      fillOpacity: 1, className: 'rx-node', bubblingMouseEvents: false})
      .on('click', () => { app.depot = i; app.depotFresh = true; drawSetupLayers(app); renderSetupCard(app, false); })
      .bindTooltip('Set as depot', {direction: 'top', offset: [0, -6]}).addTo(g));
    L.marker(d.nodes[app.depot], {icon: pinIcon(app, {label: 'D', base: true}, app.depotFresh ? 'pop' : ''), keyboard: false,
      interactive: false, zIndexOffset: 500}).addTo(g);
    app.depotFresh = false;
  } else {
    app.stops.forEach((s, k) => {
      L.marker(d.nodes[s.i], {icon: pinIcon(app, {label: k ? String(k) : 'H', base: !k}, s.fresh ? 'pop' : ''), keyboard: false,
        riseOnHover: true})
        .on('click', () => removeStop(app, k))
        .bindTooltip(`${esc(s.name)}, click to remove`, {direction: 'top', offset: [0, -10]}).addTo(g);
      s.fresh = false;
    });
  }
}

function addStopAt(app, ll) {
  const d = app.data;
  if (!d || d.static || app.view !== 'setup' || d.task !== 'tsp' || !d.ready) return;
  let best = -1, bd = Infinity;
  d.nodes.forEach((p, i) => { const m = hav([ll.lat, ll.lng], p); if (m < bd) { bd = m; best = i; } });
  if (bd > 150) return toast(app, 'Click closer to a street to add a stop');
  if (app.stops.some(s => s.i === best)) return toast(app, 'That intersection is already a stop');
  app.stops.push({i: best, name: app.stops.length ? `Stop ${app.nextNo++}` : 'Hospital / base', fresh: true});
  drawSetupLayers(app);
  renderSetupCard(app, false);
}

function removeStop(app, k) {
  app.stops.splice(k, 1);
  if (k === 0 && app.stops.length) app.stops[0].name = 'Hospital / base';
  drawSetupLayers(app);
  renderSetupCard(app, false);
}

function head(app, v) {
  const d = app.data, area = (d.areas || []).find(a => a.key === d.area);
  return `<div class="rx-head"><span class="rx-tile">${v.svg}</span><div><h2>${v.name}</h2><p>${esc(area ? area.label : '')}</p></div></div>`;
}

function renderSetupCard(app, animate = true) {
  const d = app.data, v = V[d.task], card = app.$('.rx-card'), hint = app.$('.rx-hint');
  if (!d.ready) {
    card.innerHTML = `${head(app, v)}<p class="rx-lede">There's no road data for this area yet. Download it from OpenStreetMap to plan routes here</p>
      <button type="button" class="rx-go" data-act="download">Download road data</button>`;
  } else if (d.task === 'cpp') {
    const f = d.facts, [lat, lon] = d.nodes[app.depot];
    card.innerHTML = `${head(app, v)}<p class="rx-lede">${v.about}</p>
      <dl class="rx-facts"><div><dt>Streets</dt><dd>${km(f.length_m)}<small> km</small></dd></div>
        <div><dt>Intersections</dt><dd>${f.vertices}</dd></div><div><dt>Odd-degree</dt><dd>${f.odd}</dd></div></dl>
      <div class="rx-field"><span class="rx-label">Depot</span>
        <p class="rx-depot"><span class="rx-pin base">D</span>Intersection ${app.depot + 1}<small>${lat.toFixed(5)}, ${lon.toFixed(5)}</small></p></div>
      <button type="button" class="rx-go" data-act="run">Plan the round</button>`;
    hint.textContent = 'Click an intersection to move the depot';
  } else {
    const n = app.stops.length;
    card.innerHTML = `${head(app, v)}<p class="rx-lede">${v.about}</p>
      <div class="rx-field"><span class="rx-label">Stops <small>${Math.max(0, n - 1)} plus the base</small></span>
        <ol class="rx-setup-stops">${app.stops.map((s, k) => `<li><span class="rx-pin ${k ? '' : 'base'}">${k || 'H'}</span>
          <span>${esc(s.name)}</span><button type="button" data-rm="${k}" aria-label="Remove ${esc(s.name)}">${X}</button></li>`).join('')
          || '<li class="rx-empty">Click the map to place the base first</li>'}</ol>
        <div class="rx-row"><button type="button" class="rx-ghost" data-act="random">Random 7 stops</button>
          <button type="button" class="rx-ghost" data-act="clear" ${n ? '' : 'disabled'}>Clear</button></div></div>
      <div class="rx-field rx-solvers" role="radiogroup" aria-labelledby="rx-solver-label"><span class="rx-label" id="rx-solver-label">Solver</span>${d.methods.map(m => `
        <label><input type="radio" name="rx-solver" value="${esc(m)}" ${m === app.method ? 'checked' : ''}>
          <span><b>${esc(m)}</b><small>${SOLVER_NOTE[m] || ''}</small></span></label>`).join('')}</div>
      <button type="button" class="rx-go" data-act="run" ${n < 3 ? 'disabled' : ''}>Plan the run</button>
      ${n < 3 ? '<p class="rx-note">Add a base and at least two stops</p>' : ''}`;
    hint.textContent = 'Click the map to add a stop, click a stop to remove it';
  }
  hint.hidden = !d.ready || !!d.static;
  card.querySelectorAll('[name=rx-solver]').forEach(r => r.onchange = () => { app.method = r.value; });
  card.querySelectorAll('[data-rm]').forEach(b => b.onclick = () => removeStop(app, +b.dataset.rm));
  card.querySelectorAll('[data-act]').forEach(b => b.onclick = () => act(app, b.dataset.act));
  if (animate) animateIn(card);
}

function act(app, a) {
  const d = app.data;
  if (a === 'download') {
    busy(app, true, 'Downloading road data');
    app.send('action', {type: 'download'});
  } else if (a === 'random') {
    const idx = [...d.nodes.keys()];
    for (let i = idx.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [idx[i], idx[j]] = [idx[j], idx[i]]; }
    app.nextNo = 1;
    app.stops = idx.slice(0, 8).map((i, k) => ({i, name: k ? `Stop ${app.nextNo++}` : 'Hospital / base', fresh: true}));
    drawSetupLayers(app);
    renderSetupCard(app, false);
  } else if (a === 'clear') {
    app.stops = [];
    app.nextNo = 1;
    drawSetupLayers(app);
    renderSetupCard(app, false);
  } else if (a === 'run') {
    run(app);
  }
}

function run(app, method = app.method) {
  app.method = method;
  busy(app, true, app.data.task === 'cpp' ? 'Planning the round' : 'Planning the run');
  app.send('action', {type: 'run', depot: app.depot, stops: app.stops.map(s => [s.i, s.name]), method});
}

/* ---------- result ---------- */

function showResult(app, r) {
  const {L, map} = app, v = V[r.task];
  app.view = 'report';
  stopSim(app);
  for (const k of ['setup', 'result']) { app.layers[k]?.remove(); app.layers[k] = null; }
  app.$('.rx-hint').hidden = true;
  const g = app.layers.result = L.layerGroup().addTo(map);
  const base = r.baseline && L.polyline(r.baseline, {color: '#5A6876', weight: 3, dashArray: '2 8', lineCap: 'round', opacity: .9,
    interactive: false}).addTo(g);
  const plan = L.polyline(r.route, {color: '#2F5D8A', weight: 5, opacity: .45, interactive: false}).addTo(g);
  const again = r.repeated.map(l => L.polyline(l, {color: '#F0A202', weight: 10, opacity: 0, interactive: false}).addTo(g));
  const trail = L.polyline([], {color: v.color, weight: 5, lineCap: 'round', interactive: false}).addTo(g);
  const markers = r.stops.map(s => L.marker([s.lat, s.lon], {icon: pinIcon(app, s), keyboard: false}).bindTooltip(esc(s.name)).addTo(g));
  const veh = L.marker(r.route[0], {icon: L.divIcon({className: '', html: `<div class="rx-veh">${v.svg}</div>`, iconSize: v.size,
    iconAnchor: [v.size[0] / 2, v.size[1] / 2]}), zIndexOffset: 1000, keyboard: false, interactive: false}).addTo(g);
  renderReport(app, r);
  app.$('.rx-dock').hidden = false;
  fit(app, plan.getBounds());
  const sim = app.sim = createSim(app, r, {trail, markers, veh});
  // reveal: the baseline, then the planned route draws itself, then the vehicle sets off
  (base ? drawIn(base, 700) : Promise.resolve())
    .then(() => drawIn(plan, 1400))
    .then(() => {
      again.forEach(a => { a.setStyle({opacity: .45}); a.getElement()?.animate?.([{opacity: 0}, {opacity: 1}], {duration: 400, easing: EASE}); });
      if (app.sim === sim && !REDUCE && !app.data.static) sim.play();
    });
}

function renderReport(app, r) {
  const d = app.data, v = V[r.task], S = r.stats, card = app.$('.rx-card');
  const scale = S.route_m / Math.max(1, r.route.reduce((s, p, i) => i ? s + hav(r.route[i - 1], p) : 0, 0));
  const tie = Math.abs(S.saved_m) < 0.5, better = !tie && S.saved_m > 0;  // under half a metre is a tie
  let body;
  if (r.task === 'cpp') {
    body = `<dl class="rx-rows">
        <div><dt>Streets to collect</dt><dd>${km(S.network_m)} km</dd></div>
        <div><dt>Driven twice</dt><dd>${km(S.repeated_m)} km<small>${S.repeated_count} street segments</small></dd></div>
        <div><dt>Odd-degree intersections</dt><dd>${S.odd}</dd></div>
        <div><dt>Solver time</dt><dd>${S.runtime_ms.toFixed(1)} ms<small>greedy pairing ${S.baseline_runtime_ms.toFixed(1)} ms</small></dd></div></dl>
      <p class="rx-check ${S.covered ? '' : 'bad'}">${S.covered ? `${CHECK}Every street covered, back at the depot` : 'The route misses at least one street'}</p>`;
  } else {
    const max = Math.max(...r.compare.map(c => c.m)), base = r.stops[0], M = r.matrix;
    body = `<p class="rx-method">Solved with ${esc(S.method)} in ${S.runtime_ms.toFixed(2)} ms</p>
      <h3>Visiting order</h3>
      <ol class="rx-visits">${r.stops.filter(s => !s.base).map(s => `<li data-visit><span class="rx-pin">${esc(s.label)}</span>
        <span>${esc(s.name)}</span><small>${km(s.at_m * scale)} km</small></li>`).join('')}
        <li><span class="rx-pin base">${esc(base.label)}</span><span>Back to ${esc(base.name)}</span><small>${km(S.route_m)} km</small></li></ol>
      <h3>Compare solvers</h3>
      <ul class="rx-compare">${r.compare.map(c => `<li><button type="button" data-method="${esc(c.name)}"
          ${c.name === S.method ? 'aria-current="true"' : ''} ${d.static || c.name.startsWith('Baseline') ? 'disabled' : ''}>
        <span class="rx-c-name">${esc(c.name)}</span><span class="rx-c-bar"><i style="width:${100 * c.m / max}%"></i></span>
        <span class="rx-c-val">${km(c.m)} km</span><small>${c.ms.toFixed(2)} ms</small></button></li>`).join('')}</ul>
      <details class="rx-matrix"><summary>Road distance between stops, km</summary><div class="rx-scroll"><table>
        <thead><tr><th></th>${M.names.map(n => `<th>${esc(n)}</th>`).join('')}</tr></thead>
        <tbody>${M.km.map((row, i) => `<tr><th>${esc(M.names[i])}</th>${row.map(x => `<td>${x.toFixed(2)}</td>`).join('')}</tr>`).join('')}</tbody>
      </table></div></details>`;
  }
  const key = [['#2F5D8A', 'Planned route'], [v.color, v.driven],
    r.task === 'cpp' ? ['#F0A202', 'Driven twice'] : ['#5A6876', 'Baseline', 'dotted'], ['#7D8B99', 'Streets']];
  card.innerHTML = `${d.static ? '' : '<div class="rx-report-top"><button type="button" class="rx-back">Change setup</button></div>'}
    ${head(app, v)}
    <div class="rx-hero"><span class="rx-big" data-to="${S.route_m / 1000}" data-dp="2">0.00</span><span class="rx-unit">km</span></div>
    <p class="rx-save">${tie ? `Same length as ${esc(S.baseline_name.toLowerCase())}` : better
      ? `<b data-to="${S.saved_m / 1000}" data-dp="2">0.00</b> km shorter than ${esc(S.baseline_name.toLowerCase())}, <b data-to="${S.saved_pct}" data-dp="1">0.0</b>% less driving`
      : `${km(-S.saved_m)} km longer than ${esc(S.baseline_name.toLowerCase())}`}</p>
    <div class="rx-meter" aria-hidden="true"><i style="--w:${Math.min(100, 100 * S.route_m / S.baseline_m)}%"></i></div>
    <div class="rx-meter-key"><span>This route</span><span>${esc(S.baseline_name)} ${km(S.baseline_m)} km</span></div>
    ${body}
    <ul class="rx-key">${key.map(([c, t, s]) => `<li><i style="border-top-color:${c};border-top-style:${s || 'solid'}"></i>${t}</li>`).join('')}</ul>`;
  card.querySelector('.rx-back')?.addEventListener('click', () => showSetup(app));
  card.querySelectorAll('[data-method]').forEach(b => b.onclick = () => { if (b.dataset.method !== S.method) run(app, b.dataset.method); });
  animateIn(card);
  countUp(card);
}

function createSim(app, r, {trail, markers, veh}) {
  const $ = app.$, v = V[r.task], route = r.route, S = r.stats;
  const cum = [0];
  for (let i = 1; i < route.length; i++) cum.push(cum[i - 1] + hav(route[i - 1], route[i]));
  const total = cum[cum.length - 1] || 1, scale = (S.route_m || total) / total;
  // a segment already driven once is a repeat (the truck deadheading)
  const seen = new Set(), again = [];
  for (let i = 1; i < route.length; i++) {
    const a = String(route[i - 1]), b = String(route[i]), k = a < b ? a + '|' + b : b + '|' + a;
    again.push(seen.has(k));
    seen.add(k);
  }
  const visits = r.stops.filter(s => !s.base), base = r.stops[0];
  let pos = 0, idx = 0, running = false, last = null, heading = 0, raf = 0;
  let kmh = (app.data.speeds || {})[r.task] || 30;
  const speedIn = $('.rx-speed input'), speedOut = $('.rx-speed output');
  speedIn.value = kmh;
  speedOut.textContent = `${kmh} km/h`;

  const strip = $('.rx-strip'), track = $('.rx-track'), pct = m => `${100 * m / total}%`;
  strip.querySelectorAll('.rx-tick').forEach(t => t.remove());
  track.querySelectorAll('.rx-again-bar').forEach(t => t.remove());
  if (r.task === 'cpp') {
    for (let i = 0; i < again.length; i++) {  // merge runs of repeated segments into one block
      if (!again[i]) continue;
      let j = i;
      while (j + 1 < again.length && again[j + 1]) j++;
      track.insertAdjacentHTML('beforeend', `<div class="rx-again-bar" style="left:${pct(cum[i])};width:${pct(cum[j + 1] - cum[i])}"></div>`);
      i = j;
    }
  }
  [[base, 0], ...visits.map(s => [s, s.at_m]), [base, total]].forEach(([s, m]) =>
    strip.insertAdjacentHTML('beforeend', `<div class="rx-tick" style="left:${pct(m)}"><span class="rx-pin ${s.base ? 'base' : ''}">${esc(s.label)}</span></div>`));
  const ticks = [...strip.querySelectorAll('.rx-tick .rx-pin')].slice(1, 1 + visits.length);
  const rows = [...$('.rx-card').querySelectorAll('[data-visit]')];
  const scrub = $('.rx-scrub');
  scrub.max = total;
  const reached = new Set(), mps = () => kmh / 3.6;

  function draw() {
    while (idx < cum.length - 2 && cum[idx + 1] < pos) idx++;
    while (idx > 0 && cum[idx] > pos) idx--;
    const a = route[idx], b = route[idx + 1] || a, seg = (cum[idx + 1] ?? cum[idx]) - cum[idx];
    const t = seg > 0 ? Math.min(1, (pos - cum[idx]) / seg) : 0;
    const p = [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];
    if (seg > 0) heading = Math.atan2((b[1] - a[1]) * Math.cos(a[0] * rad), b[0] - a[0]) / rad;
    veh.setLatLng(p);
    const svg = veh.getElement()?.querySelector('.veh');
    if (svg) svg.style.transform = `rotate(${heading}deg)`;
    trail.setLatLngs(route.slice(0, idx + 1).concat([p]));
    $('.rx-fill').style.width = $('.rx-knob').style.left = pct(pos);
    scrub.value = pos;
    $('.rx-dist').textContent = `${km(pos * scale)} of ${km(total * scale)} km`;
    $('.rx-time').textContent = `${clock(pos * scale / mps())} of ${clock(total * scale / mps())} at ${kmh} km/h`;
    let next = null;
    visits.forEach((s, i) => {
      const done = pos >= s.at_m - 1, isNext = !done && !next;
      if (isNext) next = s;
      const pin = markers[i + 1]?.getElement()?.firstElementChild;
      if (pin) {
        pin.classList.toggle('done', done);
        pin.classList.toggle('next', isNext);
        if (done && running && !reached.has(i)) { pin.classList.remove('pop'); void pin.offsetWidth; pin.classList.add('pop'); }
      }
      if (done) reached.add(i); else reached.delete(i);
      ticks[i]?.classList.toggle('done', done);
      ticks[i]?.classList.toggle('next', isNext);
      rows[i]?.setAttribute('data-state', done ? 'done' : isNext ? 'next' : '');
    });
    const end = pos >= total, repeat = r.task === 'cpp' && again[idx] && !end;
    const msg = end ? (r.task === 'tsp' ? `Run complete, back at ${base.name}` : 'Round complete, every street collected')
      : pos === 0 && !running ? `Press play to start the ${v.noun}`
      : r.task === 'tsp' ? (next ? `Heading to ${next.name}` : `All stops reached, returning to ${base.name}`)
      : repeat ? 'Driving a collected street again to reach the next one' : 'Collecting along every street';
    const status = $('.rx-status');
    if (status.textContent !== msg) status.textContent = msg;
    status.classList.toggle('alert', !!repeat);
  }
  const mult = () => +app.el.querySelector('[name=rx-mult]:checked').value;
  function setRunning(on) {
    running = on;
    last = null;
    app.el.classList.toggle('rx-running', on);
    const end = pos >= total;
    $('.rx-play').innerHTML = ICON[on ? 'pause' : end ? 'replay' : 'play'];
    $('.rx-play').setAttribute('aria-label', on ? 'Pause' : end ? 'Replay' : 'Play');
    cancelAnimationFrame(raf);
    if (on) raf = requestAnimationFrame(frame);
  }
  function frame(ts) {
    if (!running) return;
    if (last !== null) pos = Math.min(total, pos + mps() / scale * mult() * (ts - last) / 1000);
    last = ts;
    draw();
    if (pos >= total) {
      setRunning(false);
      toast(app, r.task === 'tsp' ? `Run complete in ${clock(total * scale / mps())} of driving` : 'Round complete, every street collected');
      return;
    }
    raf = requestAnimationFrame(frame);
  }
  const sim = {
    play() { if (pos >= total) { pos = 0; idx = 0; reached.clear(); } setRunning(true); },
    toggle() { running ? setRunning(false) : sim.play(); },
    stop() { setRunning(false); },
  };
  $('.rx-play').onclick = sim.toggle;
  $('.rx-restart').onclick = () => { pos = 0; idx = 0; reached.clear(); setRunning(false); draw(); };
  scrub.oninput = e => { pos = +e.target.value; if (!running) setRunning(false); draw(); };
  speedIn.oninput = () => { kmh = +speedIn.value; speedOut.textContent = `${kmh} km/h`; draw(); };
  setRunning(false);
  draw();
  return sim;
}

function stopSim(app) {
  app.sim?.stop();
  app.sim = null;
  app.el.classList.remove('rx-running');
}

/* ---------- small pieces ---------- */

function animateIn(node) {
  node.classList.remove('rx-in');
  void node.offsetWidth;
  node.classList.add('rx-in');
  node.scrollTop = 0;
}

function countUp(scope) {
  scope.querySelectorAll('[data-to]').forEach(el => {
    const to = +el.dataset.to, dp = +el.dataset.dp, t0 = performance.now(), ms = REDUCE ? 0 : 900;
    const step = now => {
      const k = ms ? Math.min(1, (now - t0) / ms) : 1;
      el.textContent = (to * (1 - (1 - k) ** 3)).toFixed(dp);
      if (k < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  });
}

function busy(app, on, text = '') {
  app.$('.rx-busy').hidden = !on;
  app.$('.rx-busy-text').textContent = text;
  app.el.classList.toggle('rx-is-busy', on);
}

function toast(app, text, error = false) {
  const t = app.$('.rx-toast');
  t.textContent = text;
  t.classList.toggle('error', error);
  t.classList.add('show');
  clearTimeout(app.toastTimer);
  app.toastTimer = setTimeout(() => t.classList.remove('show'), 3600);
}
