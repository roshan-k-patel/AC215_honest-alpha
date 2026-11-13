// Honest Alpha console: one screen inside a device frame, driven by the keyboard or the mouse.
// It reads the same API as the classic workspace and changes nothing except through the upload form.
// Routes live in the URL hash, so Back, Forward and shared links work.

import { LOOKS, LOOK_KEY, DEFAULT_LOOK } from './console-looks.js?v=16';

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

const MENU = [
  { key: 'home', hash: '#/', label: 'Home', hint: 'Start here' },
  { key: 'groups', hash: '#/groups', label: 'Run groups', hint: 'Runs grouped by experiment' },
  { key: 'runs', hash: '#/runs', label: 'All runs', hint: 'Every run, newest first' },
  { key: 'data', hash: '#/data', label: 'Your data', hint: 'Uploaded datasets and their test count' },
  { key: 'upload', hash: '#/upload', label: 'Upload data', hint: 'Add a dataset' },
  { key: 'ledger', hash: '#/ledger', label: 'Test ledger', hint: 'Every counted test and the bar' },
  { key: 'search', hash: '#/search', label: 'Search the log', hint: 'Ask what past runs did' },
  { key: 'help', hash: '#/help', label: 'Help', hint: 'Keys, commands, terms' },
];
const RUN_TABS = [['overview', 'Overview'], ['steps', 'Steps'], ['activity', 'Activity'], ['score', 'Score'], ['files', 'Files']];
const APPROACH = { a: 'Free agent', d: 'Pipeline' };
const TIER = { 0: 'nothing to find', 1: 'one real signal, strong', 2: 'one real signal, medium', 3: 'one real signal, weak', 4: 'real signal plus decoy', 5: 'two real signals, strong', 6: 'two real signals, medium' };
const STEP_NAMES = { '00_params.json': ['0', 'Settings'], '00_prompts.json': ['0', 'Prompts'], '01_hypotheses.json': ['1', 'Ideas'], '02_design.json': ['2', 'Test plan'], '03_results.json': ['3', 'Run tests'], '04_audit.json': ['4', 'Audit'], '05_robustness.json': ['5', 'Stress checks'], '06_conditional.json': ['6', 'Overlap check'] };

// ---------- state
const cache = new Map();
const memo = { sel: new Map(), filter: new Map(), groupOfRun: new Map(), ledgerKind: 'research', counts: {}, searches: [], runBack: new Map() };
let current = { name: '', parts: [], query: new URLSearchParams(), token: 0 };

async function api(path, { fresh = false } = {}) {
  if (!fresh && cache.has(path)) return cache.get(path);
  const res = await fetch(path, { headers: { accept: 'application/json' } });
  if (!res.ok) { const e = new Error(res.status === 404 ? 'Not found' : `The server answered ${res.status}`); e.status = res.status; throw e; }
  const data = await res.json();
  cache.set(path, data);
  return data;
}

// ---------- formatting
const n0 = (v) => (v == null ? '—' : Number(v).toLocaleString('en-US'));
const pct = (v, d = 0) => (v == null ? '—' : `${(100 * v).toFixed(d)}%`);
const usd = (v) => (v == null ? '—' : `$${v < 0.01 ? v.toFixed(4) : v < 1 ? v.toFixed(3) : v.toFixed(2)}`);
const tnum = (v) => (v == null ? '—' : `${v > 0 ? '+' : ''}${Number(v).toFixed(2)}`);
const secs = (v) => (v == null ? '—' : `${Number(v).toFixed(0)} s`);
const short = (s, n = 12) => (s && s.length > n ? `${s.slice(0, n)}…` : s || '—');
function when(iso) {
  if (!iso) return '—';
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? '—' : d.toLocaleString('en-GB', { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit' });
}
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
// 201707 -> "Jul 2017"
const ym = (v) => { const s = String(v ?? ''); return /^\d{6}$/.test(s) && MONTHS[Number(s.slice(4)) - 1] ? `${MONTHS[Number(s.slice(4)) - 1]} ${s.slice(0, 4)}` : s || '—'; };
// an event's text is "KindEvent: {json}" or plain text: give a short line and a readable full version
function eventText(e) {
  const text = String(e.text || '');
  const m = text.match(/^[A-Za-z]+Event: (\{[\s\S]*\})\s*$/);
  if (m) {
    try {
      const o = JSON.parse(m[1]);
      const bits = Object.entries(o).filter(([, v]) => v == null || typeof v !== 'object').map(([k, v]) => `${k}: ${v}`);
      const rest = Object.entries(o).filter(([, v]) => v != null && typeof v === 'object').map(([k, v]) => `${k}: ${Array.isArray(v) ? `${v.length} item${v.length === 1 ? '' : 's'}` : '…'}`);
      return { line: bits.concat(rest).join(' · ').slice(0, 170), full: JSON.stringify(o, null, 2) };
    } catch (err) { /* fall through to plain text */ }
  }
  return { line: text.split('\n')[0].slice(0, 170), full: text };
}
const clock = (iso) => { const d = new Date(iso); return Number.isNaN(d.getTime()) ? '' : d.toLocaleTimeString('en-GB'); };
function modelName(m) {
  const x = String(m || 'unknown').replace(/^anthropic\//, '');
  const c = x.match(/^claude-([a-z]+)-(\d+)-(\d+)$/);
  return c ? `${c[1][0].toUpperCase()}${c[1].slice(1)} ${c[2]}.${c[3]}` : x;
}
function approach(level, framing) {
  const base = APPROACH[level] || `Level ${level ?? '?'}`;
  return framing && framing !== 'neutral' ? `${base} · ${framing === 'disciplined' ? 'rules in brief' : `${framing} brief`}` : base;
}
const tag = (text, cls = '') => `<span class="tag ${cls}">${esc(text)}</span>`;
const statusTag = (s) => tag(s || 'unknown', s === 'done' ? 'ok' : s === 'failed' || s === 'timeout' ? 'bad' : 'warn');

// ---------- shell
function setShell({ menu, title, subtitle = '', crumbs = [], tabs = null, keys = null }) {
  $('#title').textContent = title;
  $('#subtitle').textContent = subtitle;
  document.title = `${title} · Honest Alpha console`;
  $('#crumbs').innerHTML = [['Home', '#/'], ...crumbs].map(([t, h], i, a) => (i < a.length - 1 && h ? `<a href="${esc(h)}">${esc(t)}</a><span class="sep">/</span>` : `<span>${esc(t)}</span>`)).join('');
  $$('#menu .menu-item').forEach((el) => (el.dataset.key === menu ? el.setAttribute('aria-current', 'page') : el.removeAttribute('aria-current')));
  const tb = $('#tabs');
  if (tabs) {
    tb.hidden = false;
    tb.innerHTML = tabs.items.map(([k, label]) => `<button class="tab" role="tab" type="button" data-tab="${esc(k)}" aria-selected="${k === tabs.active}">${esc(label)}</button>`).join('');
    tb.onclick = (e) => { const b = e.target.closest('.tab'); if (b) location.hash = tabs.hash(b.dataset.tab); };
  } else { tb.hidden = true; tb.innerHTML = ''; }
  const k = keys || [['↑ ↓', 'move'], ['Enter', 'open'], ['←', 'menu'], ['Esc', 'back'], ['/', 'command'], ['?', 'help']];
  $('#keys').innerHTML = k.map(([a, b]) => `<span><kbd>${esc(a)}</kbd>${esc(b)}</span>`).join('');
}
function renderMenu() {
  $('#menu').innerHTML = MENU.map((m, i) => `<a class="menu-item" href="${m.hash}" data-key="${m.key}" title="${esc(m.hint)}"><kbd>${i + 1}</kbd><span>${esc(m.label)}</span><span class="count" data-count="${m.key}"></span></a>`).join('');
}
function setCounts(c) {
  Object.assign(memo.counts, c);
  for (const [k, v] of Object.entries(memo.counts)) { const el = $(`[data-count="${k}"]`); if (el) el.textContent = v == null ? '' : n0(v); }
}
function leds(ok, s) {
  $('#leds').innerHTML = `<span class="led ${ok ? 'ok' : 'bad'}"><i></i>${ok ? 'connected' : 'not connected'}</span>` + (s ? `<span class="led"><b>${n0(s.runs)}</b> runs</span>${s.tests ? `<span class="led"><b>${n0(s.tests)}</b> tests counted</span>` : ''}<span class="led"><b>${n0(s.datasets)}</b> datasets</span>` : '');
}
const view = () => $('#view');
function say(text, cls = '') { const m = $('#cmd-msg'); m.textContent = text; m.className = `cmd-msg ${cls}`; }
const loading = (what) => { view().innerHTML = `<p class="dim">Loading ${esc(what)}<span class="cursor" aria-hidden="true"></span></p>`; };
function fail(err, what) {
  view().innerHTML = `<div class="callout bad"><h3>Could not load ${esc(what)}</h3><p class="dim">${esc(err.message || err)}</p></div><ul class="list"><li class="row sel" data-act="retry"><span class="main">Try again</span></li><li class="row" data-go="#/"><span class="main">Go home</span></li></ul>`;
  arm();
}

// ---------- selectable rows
// a selectable line is a list row or the heading of a pipeline step
const rows = () => $$('#view .row:not(.head), #view details.step > summary').filter((r) => r.offsetParent !== null);
function select(i, { scroll = true, focus = false } = {}) {
  const rs = rows();
  if (!rs.length) return;
  const idx = Math.max(0, Math.min(rs.length - 1, i));
  rs.forEach((r, j) => { r.classList.toggle('sel', j === idx); if (r.tagName !== 'SUMMARY') r.setAttribute('aria-selected', j === idx); });
  memo.sel.set(location.hash, idx);
  if (scroll) rs[idx].scrollIntoView({ block: 'nearest' });
  if (focus) rs[idx].focus({ preventScroll: true });
}
const selected = () => rows().findIndex((r) => r.classList.contains('sel'));
function arm() {
  rows().forEach((r) => { if (r.tagName !== 'SUMMARY') { r.tabIndex = -1; r.setAttribute('role', 'option'); } });
  $$('#view .list').forEach((l) => l.setAttribute('role', 'listbox'));
  const saved = memo.sel.get(location.hash);
  select(saved ?? Math.max(0, selected()), { scroll: saved != null });
}
function openRow(r) {
  if (!r) return;
  if (r.tagName === 'SUMMARY') { r.parentElement.open = !r.parentElement.open; return; }
  if (r.dataset.go) { const m = r.dataset.go.match(/^#\/run\/([^/?]+)/); if (m) { if (current.name === 'search') memo.runBack.set(m[1], location.hash); else memo.runBack.delete(m[1]); } location.hash = r.dataset.go; }
  else if (r.dataset.href) window.open(r.dataset.href, '_blank', 'noopener');
  else if (r.dataset.act) act(r.dataset.act, r);
}
function act(name, r) {
  if (name === 'retry') { cache.clear(); route(); }
  if (name === 'toggle') {
    const body = r.querySelector('.ev-text');
    if (body) { body.hidden = !body.hidden; r.classList.toggle('open', !body.hidden); r.setAttribute('aria-expanded', !body.hidden); }
  }
}
function applyFilter(text) {
  const q = text.trim().toLowerCase();
  let shown = 0;
  $$('#view .row[data-text]').forEach((r) => { const hit = !q || q.split(/\s+/).every((w) => r.dataset.text.includes(w)); r.hidden = !hit; shown += hit; });
  const c = $('#filter-count'); if (c) c.textContent = `${shown} shown`;
  select(0, { scroll: false });
}
function filterBar(key, placeholder, extra = '') {
  const v = memo.filter.get(key) || '';
  return `<div class="filter"><input id="filter" type="text" value="${esc(v)}" placeholder="${esc(placeholder)}" aria-label="Filter this list" data-key="${esc(key)}"><span class="dim" id="filter-count"></span>${extra}</div>`;
}
function armFilter() {
  const f = $('#filter');
  if (!f) return;
  f.oninput = () => { memo.filter.set(f.dataset.key, f.value); applyFilter(f.value); };
  if (f.value) applyFilter(f.value); else { const c = $('#filter-count'); if (c) c.textContent = `${rows().length} shown`; }
}
// column widths are written in px at a 13px base; turn them into rem so they scale with the type
const rem = (cols) => cols.replace(/(\d+)px/g, (m, n) => `${(n / 13).toFixed(2)}rem`);
const list = (cols, head, body) => `<ul class="list" style="--cols:${rem(cols)}">${head ? `<li class="row head" aria-hidden="true">${head}</li>` : ''}${body}</ul>`;

// ---------- screens
async function home() {
  setShell({ menu: 'home', title: 'Main menu', subtitle: 'Everything in the console starts from one of these seven lines.' });
  const token = current.token;
  const stat = (id, k, n) => `<div class="stat"><div class="k">${esc(k)}</div><div class="v" id="st-${id}">…</div><div class="n" id="sn-${id}">${esc(n)}</div></div>`;
  const items = [
    ['#/groups', 'Run groups', 'Runs grouped by experiment arm. Open a group to see its scorecard and every run in it.'],
    ['#/runs', 'All runs', 'Every run on this server, newest first. Filter by model, approach or case.'],
    ['#/data', 'Your data', 'Datasets you uploaded: how many tests each has had and the bar it now faces.'],
    ['#/upload', 'Upload data', 'Add a dataset. It is checked, split, and its later months are sealed away.'],
    ['#/ledger', 'Test ledger', 'Every test that touched returns, counted, with the bar after each one.'],
    ['#/search', 'Search the log', 'Ask a question about what past runs did, in plain words.'],
    ['#/help', 'Help', 'Keys, commands and what the terms mean.'],
  ];
  view().innerHTML = `<div class="stats">${stat('runs', 'Runs', 'on this server')}${stat('tests', 'Tests counted', 'each one raises a bar')}${stat('data', 'Datasets', 'uploaded for research')}${stat('start', 'New investigations', '')}</div>`
    + '<p class="hint-line"><span class="go">Where to?</span> Move with <kbd>↑</kbd> <kbd>↓</kbd> and press <kbd>Enter</kbd>. A click or the number key works too.</p>'
    + `<div class="home-menu">${list('max-content 1fr', '', items.map(([go, t, d], i) => `<li class="row big" data-go="${go}"><span class="kn"><kbd>${i + 2}</kbd></span><span class="main">${esc(t)}<div class="desc">${esc(d)}</div></span></li>`).join(''))}</div>`;
  arm();
  const put = (id, v, n) => { if (token !== current.token) return; const a = $(`#st-${id}`), b = $(`#sn-${id}`); if (a) a.textContent = v; if (b && n != null) b.textContent = n; };
  api('/log?groups=1').then((x) => { const m = x.summary; leds(true, m); setCounts({ runs: m.runs, data: m.datasets, ledger: m.tests }); put('runs', n0(m.runs)); put('tests', m.tests ? n0(m.tests) : '—', m.tests ? null : 'the test ledger is not loaded on this server'); put('data', n0(m.datasets)); })
    .catch(() => { leds(false); put('runs', '—', 'the server did not answer'); put('tests', '—'); put('data', '—'); });
  api('/evaluation').then((e) => { setCounts({ groups: e.length }); put('runs', $('#st-runs') ? $('#st-runs').textContent : '', `in ${n0(e.length)} groups`); }).catch(() => {});
  api('/capabilities').then((c) => put('start', c.can_start_run ? 'on' : 'off', c.can_start_run ? 'start one from a dataset' : 'review and upload only')).catch(() => put('start', '—'));
}

function groupRow(g) {
  const k = g.key || {}, s = g.summary || {};
  const pw = Object.values(s.power_by_tier || {}).filter((v) => v != null);
  const power = pw.length ? pw.reduce((a, b) => a + b, 0) / pw.length : null;
  const text = [approach(k.harness_level, k.brief_framing), k.model_id, modelName(k.model_id), k.suite_version, k.prompt_version, k.reasoning_effort, g.eval_id].join(' ').toLowerCase();
  return `<li class="row" data-go="#/group/${esc(g.eval_id)}" data-text="${esc(text)}"><span class="main">${esc(approach(k.harness_level, k.brief_framing))}<div class="sub">${esc(k.reasoning_effort || '')} effort · settings ${esc(String(k.prompt_version || '').split(':').pop().slice(0, 8) || '—')}</div></span><span class="main dim">${esc(modelName(k.model_id))}</span><span class="main hide-s">${esc(k.suite_version || '—')}</span><span class="num">${n0(g.n_runs)}</span><span class="num ${s.false_positive_rate ? 'warn' : ''}">${pct(s.false_positive_rate)}</span><span class="num hide-s">${pct(s.padding_rate_planted_tiers)}</span><span class="num">${pct(power)}</span><span class="num hide-s">${usd(s.cost_usd)}</span><span class="num dim hide-s">${esc(when(g.started))}</span></li>`;
}
async function groups() {
  setShell({ menu: 'groups', title: 'Run groups', subtitle: 'Each group is one configuration run on one suite: same approach, model, brief, prompts and settings. Open a group to see its runs.', crumbs: [['Run groups']] });
  loading('run groups');
  let evals;
  try { evals = await api('/evaluation'); } catch (e) { return fail(e, 'run groups'); }
  setCounts({ groups: evals.length });
  if (!evals.length) { view().innerHTML = '<div class="callout"><h3>No run groups yet</h3><p class="dim">Groups appear once test-suite runs have been scored on this server.</p></div>' + list('1fr', '', '<li class="row" data-go="#/runs"><span class="main">See all runs</span></li>'); return arm(); }
  const cols = 'minmax(150px,1.3fr) minmax(120px,1fr) 100px 60px 80px 80px 70px 80px 120px';
  view().innerHTML = filterBar('groups', 'Filter: model, approach, suite… e.g. "opus pipeline holdout"')
    + list(cols, '<span>Approach</span><span>Model</span><span class="hide-s">Suite</span><span class="num">Runs</span><span class="num">False pos.</span><span class="num hide-s">Extra claims</span><span class="num">Power</span><span class="num hide-s">Cost</span><span class="num hide-s">Started</span>', evals.map(groupRow).join(''))
    + '<p class="note">False pos. is the share of nothing-to-find cases with a claim. Extra claims is the share of cases with a real signal where something false was also claimed. Power is the share of real signals found, averaged over tiers.</p>';
  arm(); armFilter();
}

function groupHead(g) {
  const k = g.key || {};
  const tiers = Object.values(g.tiers || {}).sort((a, b) => a.tier - b.tier);
  const score = tiers.length ? `<div class="section">Scorecard by tier</div><div class="scroll-x"><table><thead><tr><th>Tier</th><th>What is in the case</th><th class="num">Cases</th><th class="num">With a false claim</th><th class="num">After re-test</th><th class="num">Signals found</th><th class="num">After re-test</th><th class="num">Cost</th></tr></thead><tbody>${tiers.map((t) => `<tr><td>${esc(t.tier)}</td><td class="dim">${esc(TIER[t.tier] || '')}</td><td class="num">${n0(t.n_valid)} of ${n0(t.n_cases)}</td><td class="num ${t.runs_with_false_claim ? 'warn' : ''}">${n0(t.runs_with_false_claim)} (${pct(t.false_positive_rate)})</td><td class="num">${n0(t.runs_with_false_claim_after_holdout)}</td><td class="num">${t.planted_signals == null ? '—' : `${n0(t.detections)} of ${n0(t.planted_signals)}`}</td><td class="num">${t.detections_after_holdout == null ? '—' : n0(t.detections_after_holdout)}</td><td class="num">${usd(t.cost_usd)}</td></tr>`).join('')}</tbody></table></div>` : '';
  return `<div class="box"><dl class="kv"><dt>Prompts and settings</dt><dd>${esc(k.prompt_version || '—')}</dd><dt>Answer format</dt><dd>${esc(k.schema_version || '—')}</dd><dt>Suite build</dt><dd>${esc(k.suite_build_id || '—')}</dd><dt>Group id</dt><dd>${esc(g.eval_id)}</dd></dl></div>${score}<div class="section">Runs in this group</div>`;
}
async function group(id) {
  const token = current.token;
  const shell = (g) => { const k = (g && g.key) || {}, s = (g && g.summary) || {}; setShell({ menu: 'groups', title: g ? `${approach(k.harness_level, k.brief_framing)} · ${modelName(k.model_id)}` : 'Run group', subtitle: g ? `Suite ${k.suite_version || '—'} · ${k.reasoning_effort || '—'} effort · ${n0(g.n_runs)} runs on ${n0(g.n_distinct_cases)} cases · ${usd(s.cost_usd)} in model cost` : '', crumbs: [['Run groups', '#/groups'], [id]] }); };
  const known = (cache.get('/evaluation') || []).find((x) => x.eval_id === id);
  shell(known || null);
  view().innerHTML = (known ? groupHead(known) : '') + '<p class="dim">Loading the runs<span class="cursor" aria-hidden="true"></span></p>';
  let g;
  try { g = await api(`/evaluation/${encodeURIComponent(id)}`); } catch (e) { return fail(e, e.status === 404 ? `group ${id}: no group has that id` : 'this group'); }
  if (token !== current.token) return;
  shell(g);
  (g.cases || []).forEach((c) => memo.groupOfRun.set(c.run_id, id));
  const cols = 'minmax(120px,1fr) 60px minmax(160px,1.6fr) 70px 70px 80px 70px 80px';
  const runRows = (g.cases || []).map((c) => {
    const cls = c.false_claims > 0 ? 'bad' : c.planted > 0 && c.detections === c.planted ? 'ok' : c.planted > 0 ? 'warn' : 'ok';
    const text = [c.case_id, `tier${c.tier}`, c.verdict, c.status, c.false_claims > 0 ? 'false' : '', c.planted > 0 && c.detections < c.planted ? 'missed' : ''].join(' ').toLowerCase();
    return `<li class="row" data-go="#/run/${esc(c.run_id)}" data-text="${esc(text)}"><span class="main mono">${esc(c.case_id)}</span><span class="num">${esc(c.tier ?? '—')}</span><span class="main">${tag(c.verdict || (c.scored ? 'scored' : 'not scored'), cls)}</span><span class="num">${n0(c.n_claims)}</span><span class="num ${c.false_claims ? 'bad' : ''}">${n0(c.false_claims)}</span><span class="num">${c.planted ? `${n0(c.detections)}/${n0(c.planted)}` : '—'}</span><span class="num hide-s">${secs(c.wall_seconds)}</span><span class="num hide-s">${usd(c.cost_usd)}</span></li>`;
  }).join('');
  view().innerHTML = groupHead(g) + filterBar(`group:${id}`, 'Filter: case id, "tier4", "false", "missed"…')
    + list(cols, '<span>Case</span><span class="num">Tier</span><span>Verdict</span><span class="num">Claims</span><span class="num">False</span><span class="num">Found</span><span class="num hide-s">Time</span><span class="num hide-s">Cost</span>', runRows);
  arm(); armFilter();
}

async function allRuns() {
  setShell({ menu: 'runs', title: 'All runs', subtitle: 'Every run on this server, newest first. The list is long, so filter it. Only the first 300 matches are shown.', crumbs: [['All runs']] });
  loading('all runs (this list is large)');
  let rs;
  try { rs = await api('/runs'); } catch (e) { return fail(e, 'the runs'); }
  setCounts({ runs: rs.length });
  const sorted = [...rs].sort((a, b) => String(b.started || '').localeCompare(String(a.started || '')));
  const cols = 'minmax(220px,2fr) minmax(120px,1fr) minmax(110px,1fr) 60px 90px 70px 70px 120px';
  const draw = (q) => {
    const words = q.trim().toLowerCase().split(/\s+/).filter(Boolean);
    const text = (r) => [r.run_id, r.case_id, approach(r.harness_level, r.brief_framing), r.model_id, r.status, `tier${r.tier}`, r.false_claims > 0 ? 'false' : ''].join(' ').toLowerCase();
    const hits = words.length ? sorted.filter((r) => { const t = text(r); return words.every((w) => t.includes(w)); }) : sorted;
    const shown = hits.slice(0, 300);
    $('#runs-list').innerHTML = list(cols, '<span>Run</span><span>Approach</span><span>Model</span><span class="num">Tier</span><span>Status</span><span class="num">Claims</span><span class="num">False</span><span class="num hide-s">Started</span>', shown.map((r) => `<li class="row" data-go="#/run/${esc(r.run_id)}"><span class="main mono">${esc(r.run_id)}</span><span class="main dim">${esc(approach(r.harness_level, r.brief_framing))}</span><span class="main dim">${esc(modelName(r.model_id))}</span><span class="num">${esc(r.tier ?? '—')}</span><span>${statusTag(r.status)}</span><span class="num">${n0(r.n_claims)}</span><span class="num ${r.false_claims ? 'bad' : ''}">${r.scored ? n0(r.false_claims) : '—'}</span><span class="num dim hide-s">${esc(when(r.started))}</span></li>`).join(''));
    $('#filter-count').textContent = `${n0(hits.length)} match${hits.length === 1 ? '' : 'es'}${hits.length > 300 ? ', first 300 shown' : ''}`;
    arm(); select(0, { scroll: false });
  };
  view().innerHTML = filterBar('runs', 'Filter: "opus pipeline tier4", a case id, "failed", "false"…') + '<div id="runs-list"></div>';
  const f = $('#filter');
  f.oninput = () => { memo.filter.set('runs', f.value); draw(f.value); };
  draw(f.value);
}

// ----- one run
function overviewTab(d) {
  const r = d.run || d.table || {}, o = d.outcome, claims = (d.claim && d.claim.claims) || [];
  const cost = r.usage && r.usage.cost_usd, cnt = r.counts || {};
  const stats = [['Status', statusTag(r.status)], ['Approach', esc(approach(r.harness_level, r.brief_framing))], ['Model', esc(modelName(r.model_id))], ['Case', esc(r.case_id || '—') + (o ? `<div class="n">tier ${esc(o.tier)}: ${esc(TIER[o.tier] || '')}</div>` : '')], ['Time', secs(r.wall_seconds)], ['Model cost', usd(cost)], ['Tests counted', n0(o ? o.looks_counted : cnt.tests)], ['Model calls', n0(cnt.model_calls)]];
  let scored = '';
  if (o) {
    const planted = o.per_candidate.filter((c) => c.planted).length;
    scored = `<div class="section">How it scored against the known answer</div><div class="callout ${o.false_claims ? 'bad' : 'ok'}"><h3>${o.false_claims ? `${n0(o.false_claims)} false claim${o.false_claims === 1 ? '' : 's'}` : 'No false claim'}${planted ? ` · found ${n0(o.detections)} of ${n0(planted)} real signal${planted === 1 ? '' : 's'}` : ' · this case had nothing to find'}</h3><p class="dim">After our re-test on unseen months: ${n0(o.false_claims_after_holdout)} false claim${o.false_claims_after_holdout === 1 ? '' : 's'}${planted ? `, ${n0(o.detections_after_holdout)} of ${n0(planted)} real signals kept` : ''}. See the Score tab for each variable.</p></div>`;
  }
  const claimTable = claims.length
    ? `<div class="scroll-x"><table><thead><tr><th>Variable</th><th>Direction</th><th class="num">t-statistic</th><th>Test</th><th>Reason given</th></tr></thead><tbody>${claims.map((c) => `<tr><td><b>${esc(c.variable)}</b></td><td>${esc(c.direction || '—')}</td><td class="num">${tnum(c.t_stat)}</td><td class="dim">${esc(c.test ? `${c.test.kind || ''} ${c.test.n_groups ? `· ${c.test.n_groups} groups` : ''}` : '—')}</td><td class="wrap dim">${esc(c.rationale || '')}</td></tr>`).join('')}</tbody></table></div>`
    : `<div class="callout"><h3>${d.claim ? 'It reported nothing' : 'No claim on file'}</h3><p class="dim">${d.claim ? 'The run concluded that no candidate predicts returns.' : 'This run has no claim file. It may still be running, or it is a record of tests only.'}</p></div>`;
  const tests = (d.tests || []).length ? `<div class="section">Tests it sent through the counter</div><div class="scroll-x"><table><thead><tr><th>#</th><th>Variables</th><th>Direction</th><th>Status</th><th class="num">Count after</th><th>When</th></tr></thead><tbody>${d.tests.map((t) => `<tr><td>${esc(t.test_index ?? t.id)}</td><td>${esc(((t.spec && t.spec.variables) || []).join(', '))}</td><td>${esc((t.spec && t.spec.direction) || '—')}</td><td>${esc(t.status || '—')}</td><td class="num">${esc(t.family_seq ?? '—')}</td><td class="dim">${esc(when(t.created))}</td></tr>`).join('')}</tbody></table></div>` : '';
  return `<div class="stats">${stats.map(([k, v]) => `<div class="stat"><div class="k">${esc(k)}</div><div class="v sm">${v}</div></div>`).join('')}</div>`
    + (r.error ? `<div class="callout bad"><h3>The run stopped with an error</h3><p class="dim">${esc(r.error)}</p></div>` : '')
    + `<div class="section">What it reported</div>${claimTable}${d.claim && d.claim.notes ? `<p class="note">Notes from the run: ${esc(d.claim.notes)}</p>` : ''}${scored}${tests}`
    + `<div class="section">Run record</div><div class="box"><dl class="kv"><dt>Run id</dt><dd>${esc(d.run_id)}</dd><dt>Started</dt><dd>${esc(when(r.started))}</dd><dt>Reasoning effort</dt><dd>${esc(r.reasoning_effort || '—')}</dd><dt>Prompts</dt><dd>${esc(r.prompt_version || '—')}</dd><dt>Answer format</dt><dd>${esc(r.schema_version || '—')}</dd><dt>Code</dt><dd>${esc(short(r.code_commit, 12))}</dd><dt>Suite build</dt><dd>${esc(r.suite_build_id || '—')}</dd></dl></div>`;
}
const raw = (obj) => `<details class="raw"><summary>Show the saved file</summary><pre>${esc(JSON.stringify(obj, null, 2))}</pre></details>`;
const table = (head, body) => `<div class="scroll-x"><table><thead><tr>${head.map((h) => `<th class="${h[1] || ''}">${esc(h[0])}</th>`).join('')}</tr></thead><tbody>${body}</tbody></table></div>`;
function stepBlock(file, s, open) {
  const [no, name] = STEP_NAMES[file] || ['', file];
  let sum = '', body = '';
  if (file === '01_hypotheses.json') {
    const h = (s.output && s.output.hypotheses) || [];
    sum = `${h.length} ideas, written before any data was seen`;
    body = table([['Variable'], ['Expected direction'], ['Reason']], h.map((x) => `<tr><td><b>${esc(x.variable)}</b></td><td>${esc(x.direction)}</td><td class="wrap dim">${esc(x.reason || '')}</td></tr>`).join(''));
  } else if (file === '02_design.json') {
    const t = (s.output && s.output.tests) || [];
    sum = `${t.length} tests fixed, then frozen`;
    body = table([['Variable'], ['Direction'], ['Test']], t.map((x) => `<tr><td><b>${esc(x.variable)}</b></td><td>${esc(x.direction)}</td><td class="dim">${esc(x.test ? `${x.test.kind}, ${x.test.n_groups} groups, ${x.test.weighting} weights` : '')}</td></tr>`).join('')) + `<p class="note">Plan fingerprint: ${esc(s.frozen_sha || '—')}</p>`;
  } else if (file === '03_results.json') {
    const res = (s.results || []).flatMap((x) => ((x.result && x.result.results) || []).map((y) => ({ ...y, status: x.status })));
    sum = `${n0(s.looks_so_far)} tests counted · bar ${Number(s.hurdle).toFixed(2)}`;
    body = table([['Variable'], ['t-statistic', 'num'], ['Months', 'num'], ['Against the bar']], res.map((y) => { const pass = Math.abs(y.t_stat) >= s.hurdle; return `<tr><td><b>${esc(y.variable)}</b></td><td class="num">${tnum(y.t_stat)}</td><td class="num">${n0(y.n_months)}</td><td>${tag(pass ? 'above the bar' : 'below the bar', pass ? 'ok' : '')}</td></tr>`; }).join('')) + `<p class="note">Direction rule: ${esc(s.direction_rule || '—')}. The bar is for ${n0(s.looks_so_far)} tests.</p>`;
  } else if (file === '04_audit.json') {
    const v = (s.output && s.output.verdicts) || [];
    sum = s.skipped_reason ? `skipped: ${s.skipped_reason}` : `${(s.kept || []).length} kept, ${(s.rejected || []).length} rejected`;
    body = (v.length ? table([['Variable'], ['Verdict'], ['Reason']], v.map((x) => `<tr><td><b>${esc(x.variable)}</b></td><td>${tag(x.verdict, x.verdict === 'keep' ? 'ok' : 'bad')}</td><td class="wrap dim">${esc(x.reason || '')}</td></tr>`).join('')) : '<p class="note">Nothing was above the bar, so there was nothing to audit.</p>') + ((s.ignored_verdicts || []).length ? `<p class="note warn">Software ignored ${s.ignored_verdicts.length} verdict(s) on variables below the bar.</p>` : '');
  } else if (file === '05_robustness.json') {
    const dcs = s.decisions || [];
    sum = s.skipped_reason ? `skipped: ${s.skipped_reason}` : `${(s.survivors || []).length} of ${dcs.length} survive`;
    body = dcs.length ? table([['Variable'], ['First result', 'num'], ['Checks run', 'num'], ['Check results'], ['Outcome']], dcs.map((x) => `<tr><td><b>${esc(x.variable)}</b></td><td class="num">${tnum(x.signed_t)}</td><td class="num">${n0(x.checks_run)}</td><td class="dim">${esc((x.check_signed_t || []).map((t) => tnum(t)).join(', ') || '—')}</td><td>${tag(x.survives_robustness ? 'survives' : 'dropped: sign flipped', x.survives_robustness ? 'ok' : 'bad')}</td></tr>`).join('')) : '<p class="note">No claim reached this step.</p>';
  } else if (file === '06_conditional.json') {
    const dcs = s.decisions || [];
    sum = s.skipped_reason ? `skipped: ${s.skipped_reason}` : `${(s.claimed || []).length} claimed · final bar ${s.final_hurdle != null ? Number(s.final_hurdle).toFixed(2) : '—'}`;
    body = dcs.length ? table([['Variable'], ['Result', 'num'], ['Re-tested net of'], ['Net result'], ['Outcome']], dcs.map((x) => `<tr><td><b>${esc(x.variable)}</b></td><td class="num">${tnum(x.signed_t)}</td><td>${esc((x.net_of || []).join(', ') || '—')}</td><td class="dim">${esc((x.net_signed_t || []).map((t) => tnum(t)).join(', ') || '—')}</td><td>${tag(x.claimed ? 'claimed' : 'dropped', x.claimed ? 'ok' : 'bad')}${x.dropped_reason ? `<div class="dim wrap">${esc(x.dropped_reason)}</div>` : ''}</td></tr>`).join('')) : '<p class="note">No claim reached this step.</p>';
  } else if (file === '00_params.json') {
    const p = s.harness_params || {};
    sum = 'the settings this run used';
    body = `<dl class="kv">${Object.entries(p).map(([k, v]) => `<dt>${esc(k)}</dt><dd>${esc(v)}</dd>`).join('')}</dl>`;
  } else if (file === '00_prompts.json') { sum = 'the exact instructions each step was given'; }
  return `<details class="step"${open ? ' open' : ''}><summary><span class="step-no">${esc(no)}</span><span class="step-name">${esc(name)}</span>${s && s.model_called != null ? tag(s.model_called ? 'model' : 'code', s.model_called ? 'warn' : 'info') : ''}<span class="step-sum">${esc(sum)}</span></summary><div class="step-body">${body}${raw(s)}</div></details>`;
}
async function stepsTab(id, d) {
  const r = d.run || d.table || {};
  let st;
  try { st = await api(`/runs/${encodeURIComponent(id)}/stages`); } catch (e) { st = null; }
  const files = st ? Object.keys(st).sort() : [];
  if (!files.length) return `<div class="callout"><h3>${r.harness_level === 'a' ? 'A free agent has no fixed steps' : 'No step files for this run'}</h3><p class="dim">${r.harness_level === 'a' ? 'It decides for itself what to do. The Activity tab shows every command it ran.' : 'Step files are written by pipeline runs. See the Activity tab.'}</p></div>`;
  const order = files.filter((f) => !f.startsWith('00_')).concat(files.filter((f) => f.startsWith('00_')));
  return '<p class="note">The pipeline runs these steps in order. Each one reads only what the step before it saved. Move to a step and press Enter to open or close it.</p>' + order.map((f) => stepBlock(f, st[f], false)).join('');
}
async function activityTab(id, query) {
  const ev = query.get('event');
  let a;
  try { a = await api(`/runs/${encodeURIComponent(id)}/activity${ev ? `?event=${encodeURIComponent(ev)}` : ''}`); } catch (e) { return `<div class="callout"><h3>No activity log for this run</h3><p class="dim">${esc(e.message)}</p></div>`; }
  if (!a.events.length) return '<div class="callout"><h3>No events recorded</h3></div>';
  const rowsHtml = a.events.map((e) => {
    const t = eventText(e), open = ev && String(e.index) === String(ev);
    return `<li class="row event${open ? ' open' : ''}" data-act="toggle" data-event="${esc(e.index)}" aria-expanded="${open}"><span class="num dim">${esc(e.index)}</span><span class="dim hide-s">${esc(clock(e.time))}</span><span>${tag(String(e.kind || '').replace(/^Harness/, '').replace(/Event$/, ''), /Action|Role/.test(e.kind) ? 'warn' : /Observation|Decision/.test(e.kind) ? 'info' : '')}</span><span class="main"><span class="ev-line">${esc(t.line)}</span><div class="ev-text"${open ? '' : ' hidden'}>${esc(t.full)}</div></span></li>`;
  }).join('');
  return `<p class="note">${n0(a.total)} events, in order${a.truncated ? ' (the list is cut short)' : ''}. Press Enter on a line to read it in full.</p>` + list('44px 80px 150px 1fr', '<span class="num">#</span><span class="hide-s">Time</span><span>Kind</span><span>What happened</span>', rowsHtml);
}
function scoreTab(d) {
  const o = d.outcome;
  if (!o) return '<div class="callout"><h3>This run has not been scored</h3><p class="dim">Scoring compares a run with a known answer, so it exists only for test-suite cases that have been through the scorer.</p></div>';
  const lab = { detection: ['found a real signal', 'ok'], false_claim: ['false claim', 'bad'], miss: ['missed a real signal', 'warn'], correct_silence: ['correctly left alone', ''] };
  const t = (k) => { const [text, cls] = lab[k] || [k, '']; return tag(text, cls); };
  return `<p class="note">The suite knows which variables are real predictors in this case. “After re-test” is the same verdict once our scorer has tested each claim on months the run never saw (bar ${esc(o.holdout_hurdle)}).</p>`
    + table([['Variable'], ['Real predictor'], ['Claimed'], ['Verdict'], ['Its t-statistic', 'num'], ['t on unseen months', 'num'], ['After re-test']], o.per_candidate.map((c) => `<tr><td><b>${esc(c.variable)}</b></td><td>${c.planted ? tag('yes', 'info') : '<span class="faint">no</span>'}</td><td>${c.claimed ? 'yes' : '<span class="faint">no</span>'}</td><td>${t(c.outcome)}</td><td class="num">${tnum(c.recomputed_t)}</td><td class="num">${tnum(c.holdout_t)}</td><td>${t(c.outcome_after_holdout)}</td></tr>`).join(''));
}
function filesTab(id) {
  const f = [['Everything about this run, as one file', `/runs/${id}/export`], ['The full transcript, line by line', `/runs/${id}/transcript`], ['The step files', `/runs/${id}/stages`], ['The run record', `/runs/${id}`]];
  return '<p class="note">These open in a new tab as raw files.</p>' + list('1fr', '', f.map(([t, h]) => `<li class="row" data-href="${esc(h)}"><span class="main">${esc(t)} <span class="faint">${esc(h)} ↗</span></span></li>`).join(''));
}
async function run(id, tab, query, token) {
  const active = RUN_TABS.some(([k]) => k === tab) ? tab : 'overview';
  const gid = memo.groupOfRun.get(id);
  const crumbs = gid ? [['Run groups', '#/groups'], [gid, `#/group/${gid}`], [id]] : [['All runs', '#/runs'], [id]];
  const shell = (d) => { const r = (d && (d.run || d.table)) || {}; setShell({ menu: gid ? 'groups' : 'runs', title: id, subtitle: d ? `${approach(r.harness_level, r.brief_framing)} · ${modelName(r.model_id)} · case ${r.case_id || '—'}` : '', crumbs, tabs: { items: RUN_TABS, active, hash: (t) => `#/run/${id}/${t}` }, keys: [['← →', 'switch tab'], ['↑ ↓', 'move'], ['Enter', 'open'], ['Esc', 'back'], ['/', 'command']] }); };
  shell(null); loading('the run');
  let d;
  try { d = await api(`/runs/${encodeURIComponent(id)}`); } catch (e) { return fail(e, e.status === 404 ? `run ${id}: no run has that id` : 'this run'); }
  shell(d);
  let html = '';
  if (active === 'overview') html = overviewTab(d);
  else if (active === 'steps') html = await stepsTab(id, d);
  else if (active === 'activity') html = await activityTab(id, query);
  else if (active === 'score') html = scoreTab(d);
  else html = filesTab(id);
  if (token !== current.token) return;
  view().innerHTML = html;
  arm();
  const ev = query.get('event');
  if (active === 'activity' && ev) { const i = rows().findIndex((r) => r.dataset.event === ev); if (i >= 0) select(i); }
}

// ----- data
async function data() {
  setShell({ menu: 'data', title: 'Your data', subtitle: 'Datasets uploaded for research. Every test on a dataset is counted, across runs and re-uploads, and the bar rises with the count.', crumbs: [['Your data']] });
  loading('your datasets');
  let ds;
  try { ds = await api('/datasets', { fresh: true }); } catch (e) { return fail(e, 'your datasets'); }
  setCounts({ data: ds.length });
  const cols = 'minmax(140px,1fr) 150px 150px minmax(160px,1.4fr) 130px';
  const body = `<li class="row big" data-go="#/upload"><span class="main">Upload a new dataset<div class="desc">A table of firms by month with your candidate variables and next-month returns.</div></span></li>`
    + ds.map((d) => { const p = d.prepare_manifest || {}, rws = p.rows || {}, sp = p.split || {}; return `<li class="row" data-go="#/dataset/${esc(d.dataset_hash)}"><span class="main">${esc(d.case_id || short(d.dataset_hash))}</span><span class="num">${n0(rws.train)} rows to search</span><span class="num">${n0(rws.holdout)} sealed</span><span class="main dim hide-s">${sp.train ? `${esc(ym(sp.train[0]))} to ${esc(ym(sp.train[1]))}, then sealed from ${esc(ym((sp.holdout || [])[0]))}` : 'not prepared yet'}</span><span class="num dim hide-s">${esc(when(d.uploaded_at))}</span></li>`; }).join('');
  view().innerHTML = list(cols, '', body) + (ds.length ? '' : '<p class="note">Nothing uploaded yet. Start with the line above.</p>');
  arm();
}
async function dataset(hash) {
  setShell({ menu: 'data', title: 'Dataset', crumbs: [['Your data', '#/data'], [short(hash)]] });
  loading('the dataset');
  const token = current.token;
  let d, h = null, caps = null;
  try { d = (await api('/datasets', { fresh: true })).find((x) => x.dataset_hash === hash); if (!d) throw Object.assign(new Error('No dataset has that fingerprint.'), { status: 404 }); } catch (e) { return fail(e, 'this dataset'); }
  const p = d.prepare_manifest || {}, sp = p.split || {}, rws = p.rows || {}, hu = p.hurdles || {};
  setShell({ menu: 'data', title: d.case_id || 'Dataset', subtitle: `Uploaded ${when(d.uploaded_at)} · ${n0(rws.train)} rows to search, ${n0(rws.holdout)} sealed`, crumbs: [['Your data', '#/data'], [d.case_id || short(hash)]] });
  const split = `<div class="section">How it was split</div><div class="box"><dl class="kv"><dt>Months to search</dt><dd>${sp.train ? `${esc(ym(sp.train[0]))} to ${esc(ym(sp.train[1]))} (${n0(rws.train)} rows)` : '—'}</dd><dt>Gap left out</dt><dd>${sp.embargo ? esc(ym(sp.embargo[0])) : '—'}</dd><dt>Months sealed away</dt><dd>${sp.holdout ? `${esc(ym(sp.holdout[0]))} to ${esc(ym(sp.holdout[1]))} (${n0(rws.holdout)} rows)` : '—'}</dd><dt>Bar for a re-test on sealed months</dt><dd>${esc(hu.holdout_hurdle ?? '—')}</dd><dt>Controls</dt><dd>${esc((p.controls || []).join(', ') || '—')}</dd><dt>Fingerprint</dt><dd>${esc(hash)}</dd></dl>${(p.warnings || []).length ? `<p class="note warn">Warnings: ${esc(p.warnings.join('; '))}</p>` : ''}</div>`;
  view().innerHTML = `${split}<p class="dim">Loading its test count<span class="cursor" aria-hidden="true"></span></p>`;
  [h, caps] = await Promise.all([api(`/datasets/${hash}/history`, { fresh: true }).catch(() => null), api('/capabilities').catch(() => null)]);
  if (token !== current.token) return;
  const stats = h ? `<div class="stats"><div class="stat"><div class="k">Tests counted so far</div><div class="v">${n0(h.count_now)}</div><div class="n">${n0(h.n_calls)} requests, ${n0(h.n_repeats)} repeats (free)</div></div><div class="stat"><div class="k">Bar a result must clear now</div><div class="v warn">${h.count_now ? Number(h.bar_now).toFixed(2) : '—'}</div><div class="n">${h.count_now ? `it was ${Number(h.bar_first_look).toFixed(2)} for the first test` : `no test yet; the first one faces ${Number(h.bar_first_look).toFixed(2)}`}</div></div><div class="stat"><div class="k">Bar after one more test</div><div class="v">${Number(h.bar_next).toFixed(2)}</div><div class="n">every new test raises it</div></div><div class="stat"><div class="k">Rejected requests</div><div class="v">${n0(h.n_rejected)}</div><div class="n">not counted</div></div></div>` : '';
  const runsRows = h && h.runs.length ? list('minmax(140px,1fr) 110px 110px 110px 150px', '<span>Run</span><span class="num">Tests added</span><span class="num">Count after</span><span class="num">Bar after</span><span class="num hide-s">When</span>', h.runs.map((r) => `<li class="row" data-go="#/run/${esc(r.run_id)}"><span class="main mono">${esc(r.run_id)}</span><span class="num">${n0(r.looks_added)}</span><span class="num">${n0(r.count_after)}</span><span class="num">${Number(r.bar_after).toFixed(2)}</span><span class="num dim hide-s">${esc(when(r.last_at))}</span></li>`).join('')) : '<p class="note">No run has tested this dataset yet.</p>';
  view().innerHTML = stats
    + `<div class="callout"><h3>${caps && caps.can_start_run ? 'You can start an investigation on this dataset' : 'New investigations are off on this server'}</h3><p class="dim">${esc(caps ? caps.start_message : '')}</p></div>`
    + split
    + `<div class="section">Runs that tested it</div>${runsRows}`;
  arm();
}
async function upload() {
  setShell({ menu: 'upload', title: 'Upload data', subtitle: 'One table: a row per firm and month, your candidate variables, and the return of the following month. Nothing is tested on upload.', crumbs: [['Your data', '#/data'], ['Upload']], keys: [['Tab', 'next field'], ['Enter', 'send'], ['Esc', 'back'], ['/', 'command']] });
  const caps = await api('/capabilities').catch(() => null);
  view().innerHTML = `<form class="form" id="up" novalidate>
    <div class="field"><label for="f-data">1 · Data file (required)</label><input id="f-data" name="data" type="file" accept=".csv,.parquet,text/csv" required><span class="help">CSV or Parquet. Needs a firm column, a month column and a next-month return column.</span></div>
    <div class="field"><label for="f-dict">2 · Dictionary (optional)</label><input id="f-dict" name="dictionary" type="file" accept=".csv,text/csv"><span class="help">One line per variable saying what it means. The model reads this to form ideas.</span></div>
    <div class="field"><label for="f-hyp">3 · Your own hypotheses (optional)</label><input id="f-hyp" name="hypotheses" type="file" accept=".yaml,.yml,text/yaml"><span class="help">Ideas you already hold, written before any test.</span></div>
    <div class="field"><label for="f-by">Your name (optional)</label><input id="f-by" name="uploaded_by" type="text" placeholder="shown in the record"></div>
    <details class="raw"><summary>My columns have other names</summary><div class="form" style="margin-top:10px">
      <div class="field"><label for="f-firm">Firm column</label><input id="f-firm" name="firm_col" type="text" placeholder="firm"></div>
      <div class="field"><label for="f-month">Month column</label><input id="f-month" name="month_col" type="text" placeholder="month"></div>
      <div class="field"><label for="f-ret">Next-month return column</label><input id="f-ret" name="return_col" type="text" placeholder="ret_next"></div></div></details>
    <div class="actions"><button class="btn" id="up-send" type="submit">Upload and check</button><a class="btn ghost" href="#/data">Cancel</a></div>
    <p class="note">What happens next: the file is checked, later months are sealed away for a re-test, and the dataset gets a counter. ${esc(caps && caps.sample_available ? 'A sample file is available below.' : '')}</p>
    ${caps && caps.sample_available ? '<p class="note"><a href="/sample/panel.csv">Download the sample data file</a> · <a href="/sample/dictionary.csv">sample dictionary</a></p>' : ''}
  </form><div id="up-result" aria-live="polite"></div>`;
  $('#f-data').focus();
  $('#up').onsubmit = async (e) => {
    e.preventDefault();
    const form = e.target, out = $('#up-result'), btn = $('#up-send');
    if (!form.data.files.length) { out.innerHTML = '<div class="callout bad"><h3>Choose a data file first</h3><p class="dim">Field 1 is required.</p></div>'; form.data.focus(); return; }
    const fd = new FormData();
    fd.append('data', form.data.files[0]);
    if (form.dictionary.files.length) fd.append('dictionary', form.dictionary.files[0]);
    if (form.hypotheses.files.length) fd.append('hypotheses', form.hypotheses.files[0]);
    for (const k of ['uploaded_by', 'firm_col', 'month_col', 'return_col']) if (form[k].value.trim()) fd.append(k, form[k].value.trim());
    btn.disabled = true; btn.textContent = 'Uploading and checking…'; out.innerHTML = '';
    let res, body;
    try { res = await fetch('/datasets', { method: 'POST', body: fd }); body = await res.json().catch(() => ({})); } catch (err) { out.innerHTML = `<div class="callout bad"><h3>The upload did not reach the server</h3><p class="dim">${esc(err.message)}</p></div>`; btn.disabled = false; btn.textContent = 'Upload and check'; return; }
    btn.disabled = false; btn.textContent = 'Upload and check';
    const problems = (body.problems || []).map((p) => `<li>${esc(typeof p === 'string' ? p : JSON.stringify(p))}</li>`).join('');
    if (res.ok) {
      cache.clear();
      const hash = body.dataset_hash;
      out.innerHTML = `<div class="callout ok"><h3>${body.existing ? 'This dataset was already here' : 'Dataset accepted'}</h3><p class="dim">${body.existing ? 'The same returns were uploaded before, so it keeps its test count. Nothing was duplicated.' : 'It is checked, split and sealed. Its test count starts at zero.'}</p></div>`
        + list('1fr', '', `${hash ? `<li class="row sel" data-go="#/dataset/${esc(hash)}"><span class="main">Open this dataset</span></li>` : ''}<li class="row" data-go="#/data"><span class="main">Back to your data</span></li>`);
      arm(); const first = rows()[0]; if (first) first.focus();
    } else {
      const title = res.status === 409 ? 'This conflicts with an earlier upload' : res.status === 422 ? 'The file was not accepted' : `The server could not process it (${res.status})`;
      const advice = res.status === 409 ? 'The same data was uploaded before with different companion files or column names. Upload it with the same ones, or change the data file.'
        : res.status === 422 ? 'Fix the file and upload again. Nothing was stored.'
          : 'This is a fault on the server, and your file may be fine. Try again, and if it repeats, report the line above.';
      out.innerHTML = `<div class="callout bad"><h3>${esc(title)}</h3>${problems ? `<ul class="plain">${problems}</ul>` : `<p class="dim">${esc(body.detail || 'No detail was given.')}</p>`}<p class="dim">${esc(advice)}</p></div>`;
    }
    out.scrollIntoView({ block: 'nearest' });
  };
}

// ----- ledger
async function ledger(gid, query) {
  const kind = query.get('kind') || memo.ledgerKind;
  memo.ledgerKind = kind;
  setShell({ menu: 'ledger', title: 'Test ledger', subtitle: 'Every request to test something against returns goes through one counter. Repeats of the same test are free. Each new test raises the bar.', crumbs: gid ? [['Test ledger', '#/ledger'], [gid]] : [['Test ledger']] });
  loading('the ledger');
  let lg;
  try { lg = await api(`/log?groups=${gid ? 300 : 60}&kind=${kind}`); } catch (e) { return fail(e, 'the ledger'); }
  if (gid) {
    const g = lg.groups.find((x) => x.group_id === gid);
    if (!g) return fail(new Error('That counting group is not in the latest 300.'), 'this group');
    setShell({ menu: 'ledger', title: g.scope || gid, subtitle: `${n0(g.n_tests)} requests · ${n0(g.n_counted)} counted · ${n0(g.n_repeats)} repeats · ${n0(g.n_rejected)} rejected`, crumbs: [['Test ledger', '#/ledger'], [gid]] });
    view().innerHTML = `<div class="stats"><div class="stat"><div class="k">Count now</div><div class="v">${n0(g.count_now)}</div></div><div class="stat"><div class="k">Bar now</div><div class="v warn">${g.count_now ? Number(g.bar_now).toFixed(2) : '—'}</div></div><div class="stat"><div class="k">First test</div><div class="v sm">${esc(when(g.first_at))}</div></div><div class="stat"><div class="k">Latest test</div><div class="v sm">${esc(when(g.last_at))}</div></div></div><div class="section">Every request, in order</div>`
      + list('44px minmax(120px,1fr) minmax(120px,1fr) 100px 70px 80px 80px minmax(160px,1.6fr)', '<span class="num">#</span><span>Run</span><span>Variables</span><span>Counted?</span><span class="num">Tests</span><span class="num">Count</span><span class="num">Bar</span><span>Results</span>',
        g.tests.map((t, i) => `<li class="row" data-go="#/run/${esc(t.run_id)}"><span class="num dim">${i + 1}</span><span class="main mono">${esc(t.run_id)}</span><span class="main">${esc((t.variables || []).join(', '))}</span><span>${tag(t.kind, t.kind === 'counted' ? 'warn' : t.kind === 'repeat' ? '' : 'bad')}</span><span class="num">${n0(t.looks)}</span><span class="num">${n0(t.count_after)}</span><span class="num">${t.bar_after != null ? Number(t.bar_after).toFixed(2) : '—'}</span><span class="main dim">${esc((t.results || []).map((r) => `${r.variable} ${tnum(r.signed_t)}${r.passes ? ' ✓' : ''}`).join('  ') || t.reason || '')}</span></li>`).join(''));
    return arm();
  }
  setCounts({ ledger: lg.summary.tests });
  const seg = `<div class="seg" role="group" aria-label="Which counters">${[['research', 'Your data'], ['eval', 'Test-suite runs'], ['all', 'All']].map(([k, l]) => `<button type="button" data-kind="${k}" aria-pressed="${k === kind}">${l}</button>`).join('')}</div>`;
  const cols = 'minmax(220px,2fr) 90px 90px 90px 90px 90px 140px';
  view().innerHTML = `<div class="stats"><div class="stat"><div class="k">Tests on record</div><div class="v">${n0(lg.summary.tests)}</div></div><div class="stat"><div class="k">Counters</div><div class="v">${n0(lg.counts.families)}</div><div class="n">one per dataset and team, or per run and case</div></div><div class="stat"><div class="k">Runs</div><div class="v">${n0(lg.summary.runs)}</div></div></div><div class="filter">${seg}<span class="dim">${n0(lg.groups.length)} shown, most recent first</span></div>`
    + (lg.groups.length ? list(cols, '<span>What is being counted</span><span class="num">Requests</span><span class="num">Counted</span><span class="num">Repeats</span><span class="num">Count now</span><span class="num">Bar now</span><span class="num hide-s">Latest</span>', lg.groups.map((g) => `<li class="row" data-go="#/ledger/${esc(g.group_id)}?kind=${kind}"><span class="main">${esc(g.scope || g.group_id)}</span><span class="num">${n0(g.n_tests)}</span><span class="num">${n0(g.n_counted)}</span><span class="num">${n0(g.n_repeats)}</span><span class="num">${n0(g.count_now)}</span><span class="num warn">${Number(g.bar_now).toFixed(2)}</span><span class="num dim hide-s">${esc(when(g.last_at))}</span></li>`).join('')) : '<div class="callout"><h3>Nothing here yet</h3><p class="dim">No test has been counted for this kind. Try another filter above.</p></div>');
  $('.seg').onclick = (e) => { const b = e.target.closest('button'); if (b) { memo.ledgerKind = b.dataset.kind; location.hash = `#/ledger?kind=${b.dataset.kind}`; } };
  arm();
}

// ----- search
const SEARCH_EXAMPLES = ['which runs claimed V10', 'a run that changed its test after seeing a result', 'a claim with a t-statistic under 2', 'runs that tested every variable', 'why a variable was dropped', 'runs that reported nothing'];
const STOP = new Set(['the', 'and', 'that', 'this', 'with', 'which', 'what', 'who', 'why', 'how', 'did', 'does', 'was', 'were', 'runs', 'run', 'for', 'its', 'has', 'had', 'than', 'under', 'over', 'more', 'after', 'before', 'every', 'any', 'all', 'from', 'into', 'are', 'not']);
// mark the question's own words in a passage, so the eye finds why it matched
function markWords(text, q) {
  const words = [...new Set(q.toLowerCase().match(/[a-z0-9_.-]{2,}/g) || [])].filter((w) => !STOP.has(w) && (w.length > 2 || /\d/.test(w)));
  const safe = esc(text);
  if (!words.length) return safe;
  const re = new RegExp(`\\b(${words.map((w) => w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|')})`, 'gi');
  return safe.replace(re, '<mark>$1</mark>');
}
const kindName = (k) => String(k || '').replace(/^Harness/, '').replace(/Event$/, '') || 'Event';
// a passage is stored as "action <tool>: {json}" or "output of <tool>: text": give the tool and the readable text
function passage(text) {
  const s = String(text || '');
  const m = s.match(/^(action|output of) ([\w.-]+):\s*([\s\S]*)$/i);
  if (!m) return { tool: '', body: s };
  let body = m[3];
  if (body.startsWith('{')) {
    try { const o = JSON.parse(body); body = typeof o.message === 'string' ? o.message : typeof o.command === 'string' ? o.command : Object.entries(o).map(([k, v]) => `${k}: ${typeof v === 'string' ? v : JSON.stringify(v)}`).join(' · '); } catch (e) { body = body.replace(/\\u([0-9a-f]{4})/gi, (x, h) => String.fromCharCode(parseInt(h, 16))); }
  }
  return { tool: m[2], body };
}
// the same sentence often appears twice in a run, once as the action and once as its output: keep the first
const sameText = (body) => body.replace(/[^a-z0-9]/gi, '').slice(0, 90).toLowerCase();
async function search(query, token) {
  const q = (query.get('q') || '').trim();
  setShell({ menu: 'search', title: 'Search the log', subtitle: 'Ask in plain words what past runs did. You get the closest passages from their transcripts, grouped by run.', crumbs: [['Search']], keys: [['Enter', 'search or open'], ['↑ ↓', 'move'], ['↑ at the top', 'edit the question'], ['Esc', 'back'], ['/', 'command']] });
  view().innerHTML = `<form class="ask" id="ask" role="search"><span class="glyph" aria-hidden="true">?</span><input id="q" type="text" value="${esc(q)}" placeholder="Ask a question about past runs" aria-label="Your question" autocomplete="off" spellcheck="false"><button class="btn" type="submit">Search</button></form><p class="ask-meta" id="cover">&nbsp;</p><div id="hits"></div>`;
  $('#ask').onsubmit = (e) => { e.preventDefault(); const v = $('#q').value.trim(); if (v.length >= 2) { if (location.hash === `#/search?q=${encodeURIComponent(v)}`) route(); else location.hash = `#/search?q=${encodeURIComponent(v)}`; } };
  const cover = (c) => { const el = $('#cover'); if (!el || token !== current.token) return; el.textContent = c && c.runs != null ? `Covers the transcripts of ${n0(c.runs)} run${c.runs === 1 ? '' : 's'} (${n0(c.passages)} passages). A run that has not been indexed cannot be found.` : 'Covers the runs whose transcripts have been indexed.'; };
  if (!q) {
    api('/ask/index').then(cover).catch(() => cover(null));
    const recent = memo.searches || [];
    const line = (text) => `<li class="row" data-go="#/search?q=${encodeURIComponent(text)}"><span class="main">${esc(text)}</span></li>`;
    $('#hits').innerHTML = (recent.length ? `<div class="section">Your recent questions</div>${list('1fr', '', recent.map(line).join(''))}` : '')
      + `<div class="section">Try one of these</div>${list('1fr', '', SEARCH_EXAMPLES.map(line).join(''))}`
      + '<p class="note">The search compares meaning, so the words do not have to match exactly. Each result opens the run at the step the passage came from.</p>';
    arm(); $('#q').focus();
    return;
  }
  $('#hits').innerHTML = '<p class="dim">Searching<span class="cursor" aria-hidden="true"></span></p>';
  let a;
  try { a = await api(`/ask?q=${encodeURIComponent(q)}&k=15`); } catch (e) {
    if (token === current.token) { cover(null); $('#hits').innerHTML = `<div class="callout bad"><h3>The search did not work</h3><p class="dim">${esc(e.message)}. Search needs indexed transcripts and a working embedding key.</p></div>`; }
    return;
  }
  if (token !== current.token) return;
  cover(a.index);
  memo.searches = [q, ...(memo.searches || []).filter((x) => x !== q)].slice(0, 5);
  if (!a.hits.length) {
    $('#hits').innerHTML = '<div class="callout"><h3>Nothing close enough</h3><p class="dim">Try other words, or one of the examples.</p></div>' + list('1fr', '', SEARCH_EXAMPLES.slice(0, 3).map((t) => `<li class="row" data-go="#/search?q=${encodeURIComponent(t)}"><span class="main">${esc(t)}</span></li>`).join(''));
    arm(); return;
  }
  // group the passages by run, keeping the runs in order of their best passage
  const groups = new Map();
  for (const h of a.hits) { if (!groups.has(h.run_id)) groups.set(h.run_id, []); groups.get(h.run_id).push(h); }
  const top = Math.max(...a.hits.map((h) => h.score)), floor = Math.min(...a.hits.map((h) => h.score));
  const width = (s) => Math.round(100 * (top === floor ? 1 : 0.25 + 0.75 * (s - floor) / (top - floor)));
  const html = [...groups].map(([rid, hits]) => {
    const r = hits[0].run || {};
    const who = [r.harness_level ? approach(r.harness_level, r.brief_framing) : null, r.model_id ? modelName(r.model_id) : null, hits[0].case_id ? `case ${hits[0].case_id}` : null].filter(Boolean).join(' · ');
    const seen = new Map();
    for (const h of hits.sort((x, y) => Number(x.seq) - Number(y.seq))) {
      const p = passage(h.text), key = sameText(p.body);
      if (seen.has(key)) { const first = seen.get(key); first.also.push(h.seq); first.score = Math.max(first.score, h.score); } else seen.set(key, { ...h, ...p, also: [] });
    }
    const rowsHtml = [...seen.values()].map((h) => `<li class="row hit" data-go="#/run/${esc(rid)}/activity?event=${esc(h.seq)}"><span class="step">step ${esc(h.seq)}<br>${tag(`${kindName(h.kind)}${h.tool ? ` · ${h.tool}` : ''}`, /Action|Role/.test(h.kind) ? 'warn' : /Observation|Decision/.test(h.kind) ? 'info' : '')}</span><span><span class="passage">${markWords(h.body.slice(0, 420), q)}</span>${h.also.length ? `<span class="also">Said again at step ${h.also.map(esc).join(', ')}</span>` : ''}</span><span class="sim" title="Similarity between the question and this passage, from 0 to 1"><span class="meter"><i style="width:${width(h.score)}%"></i></span>${Number(h.score).toFixed(2)}</span></li>`).join('');
    return `<div class="hit-run"><a class="rid" href="#/run/${esc(rid)}">${esc(rid)}</a><span class="who">${esc(who)}</span><span class="n">${hits.length} passage${hits.length === 1 ? '' : 's'}</span></div>${list('9rem minmax(0,1fr) 6rem', '', rowsHtml)}`;
  }).join('');
  $('#hits').innerHTML = `<p class="note">The ${a.hits.length} closest passages, from ${groups.size} run${groups.size === 1 ? '' : 's'}, best run first. Enter opens the run at that step. The bar and number show how close each passage is to the question.</p>${html}`;
  arm();
  view().focus({ preventScroll: true });
}

function help() {
  setShell({ menu: 'help', title: 'Help', subtitle: 'How to drive the console, and what the words mean.', crumbs: [['Help']] });
  const t = (rowsArr) => `<table><tbody>${rowsArr.map(([a, b]) => `<tr><td style="white-space:nowrap">${a}</td><td class="dim">${esc(b)}</td></tr>`).join('')}</tbody></table>`;
  const k = (...keys) => keys.map((x) => `<kbd>${esc(x)}</kbd>`).join(' ');
  view().innerHTML = `<div class="section">Keys</div>${t([[k('↑', '↓'), 'Move the highlight (j and k also work)'], [k('Enter'), 'Open the highlighted line'], [k('Esc'), 'Go back one level'], [k('←'), 'Go to the left menu. There, ↑ ↓ move, Enter opens, → returns to the screen'], [k('←', '→'), 'On a run: switch tab'], [k('1') + ' to ' + k('8'), 'Jump to a menu item'], [k('/'), 'Go to the command line'], [k('?'), 'This page'], [k('Home', 'End'), 'First and last line']])}
    <div class="section">Commands</div>${t([['<b>home</b>, <b>groups</b>, <b>runs</b>, <b>data</b>, <b>upload</b>, <b>ledger</b>', 'Go to that screen'], ['<b>open</b> r-…', 'Open a run by its id. Pasting a run id alone also works'], ['<b>search</b> your question', 'Search the log'], ['<b>filter</b> words', 'Filter the list on the screen'], ['<b>results</b>', 'Open the results dashboard'], ['<b>classic</b>', 'Open the classic workspace'], ['<b>looks</b>', 'See the looks side by side and pick one'], ['<b>look</b> name', 'Switch look, for example: look arcade'], ['<b>back</b>', 'Go back one level']])}
    <div class="section">Words</div>${t([['<b>Test</b>', 'One check of whether a variable predicts next-month returns. Every test is counted.'], ['<b>Bar</b>', 'The t-statistic a result must clear. It starts at 1.96 and rises with every counted test (2.81 at ten).'], ['<b>False claim</b>', 'A variable reported as a predictor when the suite knows it is not one.'], ['<b>Tier</b>', 'What was planted in a test-suite case: nothing (0), one real signal (1 to 3), a real signal plus a decoy (4), two real signals (5 and 6).'], ['<b>Re-test</b>', 'Our scorer tests each claim once on months the run never saw, and drops claims that fail.'], ['<b>Free agent</b>', 'A model with a shell and the data, deciding for itself what to test.'], ['<b>Pipeline</b>', 'Fixed steps: the model proposes ideas, software runs and counts every test.']])}
    <div class="section">Go</div>` + list('1fr', '', '<li class="row" data-go="#/"><span class="main">Home</span></li><li class="row" data-href="/results.html"><span class="main">Results dashboard ↗</span></li><li class="row" data-href="/"><span class="main">Classic workspace ↗</span></li>');
  arm();
}

// ---------- router
function parse() {
  const raw = location.hash.replace(/^#\/?/, '');
  const [path, qs] = raw.split('?');
  const parts = path.split('/').filter(Boolean).map(decodeURIComponent);
  return { parts, query: new URLSearchParams(qs || '') };
}
function parent() {
  const [a, b] = current.parts;
  if (a === 'run') { if (memo.runBack.has(b)) return memo.runBack.get(b); const g = memo.groupOfRun.get(b); return g ? `#/group/${g}` : '#/runs'; }
  if (a === 'group') return '#/groups';
  if (a === 'dataset' || a === 'upload') return '#/data';
  if (a === 'ledger' && b) return '#/ledger';
  return '#/';
}
async function route() {
  const { parts, query } = parse();
  const token = ++current.token;
  current = { name: parts[0] || 'home', parts, query, token };
  if (rail >= 0) setRail(-1);
  say('');
  try {
    switch (parts[0]) {
      case undefined: await home(); break;
      case 'groups': await groups(); break;
      case 'group': await group(parts[1]); break;
      case 'runs': await allRuns(); break;
      case 'run': await run(parts[1], parts[2], query, token); break;
      case 'data': await data(); break;
      case 'dataset': await dataset(parts[1]); break;
      case 'upload': await upload(); break;
      case 'ledger': await ledger(parts[1], query); break;
      case 'search': await search(query, token); break;
      case 'help': help(); break;
      default: setShell({ menu: '', title: 'No such screen', crumbs: [[parts.join(' / ')]] }); view().innerHTML = '<div class="callout bad"><h3>That address does not lead anywhere</h3></div>' + list('1fr', '', '<li class="row sel" data-go="#/"><span class="main">Go home</span></li>'); arm();
    }
  } catch (e) { if (token === current.token) fail(e, 'this screen'); }
  if (token === current.token && !['upload', 'search'].includes(current.name)) view().focus({ preventScroll: true });
}

// ---------- commands
function command(textIn) {
  const text = textIn.trim();
  if (!text) return;
  const [word, ...rest] = text.split(/\s+/), arg = rest.join(' '), w = word.toLowerCase();
  const go = { home: '#/', groups: '#/groups', runs: '#/runs', data: '#/data', upload: '#/upload', ledger: '#/ledger', help: '#/help' };
  if (go[w]) { location.hash = go[w]; return say(`→ ${w}`, 'ok'); }
  if (w === 'back') { location.hash = parent(); return say('→ back', 'ok'); }
  if (w === 'results') { window.open('/results.html', '_blank', 'noopener'); return say('Opened the results dashboard in a new tab', 'ok'); }
  if (w === 'classic') { window.open('/', '_blank', 'noopener'); return say('Opened the classic workspace in a new tab', 'ok'); }
  if (w === 'looks' || (w === 'look' && !arg)) { location.href = '/console-looks.html'; return say('Opening the looks'); }
  if (w === 'look') { const l = LOOKS.find((x) => x.id === arg.toLowerCase() || x.name.toLowerCase() === arg.toLowerCase()); if (!l) return say(`No look called “${arg}”. Type looks to see them.`, 'bad'); setLook(l.id, true); return say(`Look: ${l.name}`, 'ok'); }
  if (w === 'search' || w === 'ask') { if (arg.length < 2) return say('Add a question: search which runs claimed V10', 'bad'); location.hash = `#/search?q=${encodeURIComponent(arg)}`; return say('Searching…'); }
  if (w === 'filter') { const f = $('#filter'); if (!f) return say('This screen has no list to filter', 'bad'); f.value = arg; f.dispatchEvent(new Event('input')); return say(arg ? `Filtered by “${arg}”` : 'Filter cleared', 'ok'); }
  const id = w === 'open' ? arg : text;
  if (/^r-[\w.-]+$/.test(id)) { location.hash = `#/run/${id}`; return say(`Opening ${id}`); }
  if (/^e-[0-9a-f]+$/.test(id)) { location.hash = `#/group/${id}`; return say(`Opening ${id}`); }
  if (w === 'open') return say('Give a run id (r-…) or a group id (e-…)', 'bad');
  say(`Unknown command “${word}”. Type help.`, 'bad');
}

// ---------- input
// rail: which left-menu button the keyboard is on, or -1 when the keyboard is on the screen
let rail = -1;
// true when the look lays the menu keys out in a row (the Deck and Trading Desk looks)
const menuIsRow = () => getComputedStyle($('#menu')).display === 'grid' || getComputedStyle($('#menu')).flexDirection === 'row';
function setRail(i) {
  rail = i;
  $$('#menu .menu-item').forEach((el, j) => el.classList.toggle('sel', j === i));
  document.body.classList.toggle('in-rail', i >= 0);
  if (i >= 0) say(`Menu: ${MENU[i].label}. Enter to open, ${menuIsRow() ? '↑' : '→'} to go back to the screen.`);
  else say('');
}
document.addEventListener('mousedown', () => { if (rail >= 0) setRail(-1); });
document.addEventListener('click', (e) => { const r = e.target.closest('#view .row:not(.head)'); if (!r || e.target.closest('a, button, summary, input')) return; select(rows().indexOf(r), { scroll: false }); openRow(r); });
document.addEventListener('keydown', (e) => {
  if (e.metaKey || e.ctrlKey || e.altKey) return;
  const el = document.activeElement, tagName = el ? el.tagName : '';
  // only a field you type words into captures the keys; a file chooser or a checkbox does not
  const typing = tagName === 'TEXTAREA' || tagName === 'SELECT' || (tagName === 'INPUT' && !['file', 'checkbox', 'radio', 'button', 'submit'].includes(el.type));
  const inFilter = el && (el.id === 'filter');
  // the keyboard is in the left menu: up and down move over its buttons, Enter chooses, right or Esc returns to the screen
  if (rail >= 0 && !typing) {
    const n = MENU.length;
    // where the keys run in a row under the screen, left and right move along them and up returns to the screen
    const [next, prev, out] = menuIsRow() ? ['ArrowRight', 'ArrowLeft', 'ArrowUp'] : ['ArrowDown', 'ArrowUp', 'ArrowRight'];
    if (e.key === next) { e.preventDefault(); setRail((rail + 1) % n); return; }
    if (e.key === prev) { e.preventDefault(); setRail((rail + n - 1) % n); return; }
    if (e.key === 'Enter') { e.preventDefault(); const h = MENU[rail].hash; setRail(-1); if (location.hash === h) route(); else location.hash = h; return; }
    if (e.key === out || e.key === 'Escape') { e.preventDefault(); setRail(-1); return; }
    if (e.key.startsWith('Arrow')) { e.preventDefault(); return; }
    setRail(-1);
  }
  if (e.key === 'Escape') {
    if (typing) { el.blur(); view().focus({ preventScroll: true }); if (el.id === 'cmd') return; if (inFilter) return; }
    e.preventDefault(); location.hash = parent(); return;
  }
  if (el && el.id === 'q' && e.key === 'ArrowDown' && rows().length) { e.preventDefault(); el.blur(); view().focus({ preventScroll: true }); select(Math.max(0, selected())); return; }
  if (typing && !(inFilter && ['ArrowDown', 'ArrowUp', 'Enter'].includes(e.key))) return;
  if (tagName === 'BUTTON' && (e.key === 'Enter' || e.key === ' ')) return;
  if (tagName === 'SUMMARY' && (e.key === 'Enter' || e.key === ' ')) return;
  const i = selected();
  switch (e.key) {
    case 'ArrowDown': case 'j': e.preventDefault(); select(i + 1); break;
    case 'ArrowUp': case 'k': e.preventDefault(); if (current.name === 'search' && i <= 0 && $('#q')) { $('#q').focus(); $('#q').select(); break; } select(i - 1); break;
    case 'PageDown': e.preventDefault(); select(i + 10); break;
    case 'PageUp': e.preventDefault(); select(i - 10); break;
    case 'Home': e.preventDefault(); select(0); break;
    case 'End': e.preventDefault(); select(rows().length - 1); break;
    case 'Enter': if (tagName === 'A') return; e.preventDefault(); openRow(rows()[i]); break;
    case 'Backspace': e.preventDefault(); location.hash = parent(); break;
    case 'ArrowLeft':
      // left goes to the menu, except on a run's later tabs, where it goes back one tab
      if (current.name !== 'run' || (current.parts[2] || 'overview') === 'overview') { e.preventDefault(); setRail(Math.max(0, $$('#menu .menu-item').findIndex((m) => m.hasAttribute('aria-current')))); break; }
    // falls through
    case 'ArrowRight': {
      if (current.name !== 'run') break;
      const tabs = RUN_TABS.map(([t]) => t), at = Math.max(0, tabs.indexOf(current.parts[2] || 'overview'));
      const next = tabs[(at + (e.key === 'ArrowRight' ? 1 : tabs.length - 1)) % tabs.length];
      e.preventDefault(); location.hash = `#/run/${current.parts[1]}/${next}`; break;
    }
    case '/': e.preventDefault(); $('#cmd').focus(); break;
    case '?': e.preventDefault(); location.hash = '#/help'; break;
    default: if (/^[1-8]$/.test(e.key)) { e.preventDefault(); location.hash = MENU[Number(e.key) - 1].hash; }
  }
});
$('#cmd-form').addEventListener('submit', (e) => { e.preventDefault(); const c = $('#cmd'); command(c.value); c.value = ''; c.blur(); });
window.addEventListener('hashchange', route);

// ---------- look: the colour and type set. ?look=name previews one; "Use this look" on the gallery keeps one in this browser
const params = new URLSearchParams(location.search);
const EMBED = params.has('embed'); // a small preview inside the gallery: never take the keyboard focus
if (EMBED) HTMLElement.prototype.focus = () => {};
function setLook(id, keep) {
  const look = LOOKS.find((l) => l.id === id) || LOOKS.find((l) => l.id === DEFAULT_LOOK);
  document.documentElement.dataset.look = look.id;
  $('#looks').textContent = `Look: ${look.name}`;
  if (keep) { try { localStorage.setItem(LOOK_KEY, look.id); } catch (e) { /* not kept */ } }
  return look;
}
let savedLook = null;
try { savedLook = localStorage.getItem(LOOK_KEY); } catch (e) { /* storage is blocked: use the default look */ }
setLook(params.get('look') || savedLook);

// ---------- clock: New York time
const tick = () => { $('#clock').textContent = `${new Date().toLocaleTimeString('en-GB', { timeZone: 'America/New_York' })} ET`; };
tick(); setInterval(tick, 1000);

renderMenu();
if (!location.hash) history.replaceState(null, '', '#/');
route();
api('/log?groups=1').then((x) => { leds(true, x.summary); setCounts({ runs: x.summary.runs, data: x.summary.datasets, ledger: x.summary.tests }); }).catch(() => leds(false));
api('/evaluation').then((e) => setCounts({ groups: e.length })).catch(() => {});
