// Honest Alpha console, version 2: one screen inside a device frame, driven by the keyboard or the mouse.
// It reads the API and changes nothing except through the upload form.
// Routes live in the URL hash, so Back, Forward and shared links work.
// Version 1 (console.js) stays as it is. This file started as a copy of it.

import { LOOKS, LOOKS_V2, LOOK_KEY, DEFAULT_LOOK } from './console-looks.js?v=29';

// the looks version 2 can wear: the shared ones, and the Neon Glass variants that only version 2 has
const ALL_LOOKS = [...LOOKS, ...LOOKS_V2];

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

// one name per screen: the key, the title, the breadcrumb, the command and the hint all use `label`
const MENU = [
  { key: 'home', hash: '#/', label: 'Home', cmd: 'home', hint: 'Start here', desc: '' },
  { key: 'benchmark', hash: '#/benchmark', label: 'Benchmark', cmd: 'benchmark', hint: 'How each approach and model did', desc: 'How each approach and each model did on the test cases, as bars with the count on each.' },
  { key: 'runs', hash: '#/runs', label: 'Runs', cmd: 'runs', hint: 'Benchmark runs and your runs', desc: 'Benchmark runs, by suite run or case by case, the settings sweep, and the runs on your own data.' },
  { key: 'data', hash: '#/data', label: 'Your data', cmd: 'data', hint: 'Uploaded datasets, their test count and bar', desc: 'Datasets you uploaded: how many tests each has had and the bar it now faces. Upload a dataset from there.' },
  { key: 'ledger', hash: '#/ledger', label: 'Test counts', cmd: 'counts', hint: 'Every counted test and the bar', desc: 'Every test that touched returns, counted, with the bar after each one.' },
  { key: 'search', hash: '#/search', label: 'Search transcripts', cmd: 'search', hint: 'Ask what past runs did', desc: 'Ask a question about what past runs did, in plain words.' },
  { key: 'help', hash: '#/help', label: 'Help', cmd: 'help', hint: 'Keys, commands, words', desc: 'Keys, commands and what the words mean.' },
];
const RUN_TABS = [['overview', 'Overview'], ['steps', 'Steps'], ['transcript', 'Transcript'], ['files', 'Files']];
const OLD_TABS = { activity: 'transcript', score: 'overview' };   // tab names of version 1, so its links still open
const TIER = { 0: 'nothing to find', 1: 'one real signal, strong', 2: 'one real signal, medium', 3: 'one real signal, weak', 4: 'real signal plus decoy', 5: 'two real signals, strong', 6: 'two real signals, medium' };
const STEP_NAMES = { '00_params.json': ['0', 'Settings'], '00_prompts.json': ['0', 'Prompts'], '01_hypotheses.json': ['1', 'Ideas'], '02_design.json': ['2', 'Test plan'], '03_results.json': ['3', 'Run tests'], '04_audit.json': ['4', 'Audit'], '05_robustness.json': ['5', 'Stress checks'], '06_conditional.json': ['6', 'Overlap check'] };
const ROW = '#view .row:not(.head):not(.band):not(.ghost)';

// ---------- state
const cache = new Map();
const memo = { sel: new Map(), filter: new Map(), groupOfRun: new Map(), ledgerKind: 'research', counts: {}, searches: [], runBack: new Map(), groupBack: new Map(), viewHash: {}, benchView: 'suite', runsView: null, runsHash: '#/runs', keep: null, groupSet: null, groupsHash: '#/groups', ledgerHash: '#/ledger', open: new Set(), focus: null };
let current = { name: '', parts: [], query: new URLSearchParams(), token: 0 };
let gateOpen = false;   // true while an entry screen (?gate=) covers the frame

async function api(path, { fresh = false } = {}) {
  if (!fresh && cache.has(path)) return cache.get(path);
  const res = await fetch(path, { headers: { accept: 'application/json' } });
  if (!res.ok) { const e = new Error(res.status === 404 ? 'Not found' : `The server answered ${res.status}`); e.status = res.status; throw e; }
  const data = await res.json();
  cache.set(path, data);
  return data;
}

// the benchmark, with two lookups: suite run id -> its row, and suite code -> its set
let B = null, benchLoading = null;
function bench() {
  if (B) return Promise.resolve(B);
  // one request at a time: the header and the first screen ask for it together
  if (!benchLoading) {
    benchLoading = api('/benchmark').then((b) => {
      const x = { ...b, byEval: new Map(), setOfSuite: new Map() };
      for (const s of b.sets) {
        for (const code of s.suites) x.setOfSuite.set(code, s);
        for (const r of s.rows) for (const g of r.groups) x.byEval.set(g.eval_id, { set: s, row: r, group: g });
        labelVariants(s);
      }
      B = x;
      return B;
    }).finally(() => { benchLoading = null; });
  }
  return benchLoading;
}

// ---------- formatting
const n0 = (v) => (v == null ? '—' : Number(v).toLocaleString('en-US'));
const pct = (v, d = 0) => (v == null || Number.isNaN(v) ? '—' : `${(100 * v).toFixed(d)}%`);
const usd = (v) => (v == null ? '—' : `$${v < 0.01 ? v.toFixed(4) : v < 1 ? v.toFixed(3) : v.toFixed(2)}`);
const tnum = (v) => (v == null ? '—' : `${v > 0 ? '+' : ''}${Number(v).toFixed(2)}`);
const fix2 = (v) => (v == null || Number.isNaN(Number(v)) ? '—' : Number(v).toFixed(2));
const secs = (v) => (v == null ? '—' : `${Number(v).toFixed(0)} s`);
const short = (s, n = 12) => (s && s.length > n ? `${s.slice(0, n)}…` : s || '—');
const plural = (n, one, many = `${one}s`) => `${n0(n)} ${n === 1 ? one : many}`;
const kof = (k, n) => (n ? `${n0(k)} of ${n0(n)}` : '—');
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
// the approach of a case run or a suite run: the benchmark's name when its suite run is known, else from the level and the brief
function approachName(level, framing, evalId) {
  const hit = evalId && B ? B.byEval.get(evalId) : null;
  if (hit) return hit.row.approach.name;
  if (level === 'a') return !framing || framing === 'neutral' ? 'Free agent' : framing === 'disciplined' ? 'Free agent with rules' : `Free agent, ${framing} brief`;
  return level === 'd' ? 'Pipeline' : `Level ${level ?? '?'}`;
}
// "New cases · v3_holdout": the plain name of the set with the suite code beside it
function suiteLabel(code) {
  if (!code) return 'suite not named';
  const s = B ? B.setOfSuite.get(code) : null;
  return s ? `${s.name} · ${code}` : code;
}
const tag = (text, cls = '') => `<span class="tag ${cls}">${esc(text)}</span>`;
const statusTag = (s) => tag(s || 'unknown', s === 'done' ? '' : s === 'failed' || s === 'timeout' ? 'bad' : 'warn');
const tierWord = (t) => (t == null ? '—' : `${t} · ${TIER[t] || 'not named'}`);

// what a pipeline settings variant changes, in plain words; only the settings that differ within a set and model are printed
function settingWords(row) {
  const c = row.config || {}, p = c.harness_params || {};
  const onOff = (v) => (v == null ? 'not recorded' : v ? 'on' : 'off');
  return [
    ['effort', c.reasoning_effort || 'not recorded'],
    ['direction', p.direction_rule === 'two_sided' ? 'either way' : p.direction_rule === 'pre_registered' ? 'as stated' : p.direction_rule || 'not recorded'],
    ['overlap check', onOff(p.net_of_claims)],
    ['ideas up to', p.max_hypotheses ?? 'not recorded'],
    ['reasons', onOff(p.hypothesis_reason)],
    ['audit view', p.audit_view ?? 'not recorded'],
    ['tests up to', p.max_tests ?? 'not recorded'],
    ['checks up to', p.max_robustness ?? 'not recorded'],
    ['prompts', String(c.prompt_version || '').split(':')[1]?.slice(0, 6) || 'not recorded'],
    ['answer format', String(c.schema_version || '').split(':').pop().slice(0, 6) || 'not recorded'],
  ];
}
function labelVariants(set) {
  const byModel = new Map();
  for (const r of set.rows) if (r.approach.id.startsWith('pipeline_variant')) { if (!byModel.has(r.model_id)) byModel.set(r.model_id, []); byModel.get(r.model_id).push(r); }
  for (const rows of byModel.values()) {
    const words = rows.map(settingWords);
    const differs = words[0].map((_, i) => new Set(words.map((w) => String(w[i][1]))).size > 1);
    const seen = new Map();
    rows.forEach((r, j) => {
      let label = words[j].filter((_, i) => differs[i]).map(([k, v]) => `${k} ${v}`).join(', ') || 'one variant';
      if (seen.has(label)) label += `, settings ${String((r.config || {}).prompt_version || '').split(':').pop().slice(0, 6)}`;
      seen.set(label, true);
      r.variant = label;
    });
  }
}
const isVariant = (r) => r.approach.id.startsWith('pipeline_variant');
const rowName = (r) => (r.variant ? `${r.approach.name}: ${r.variant}` : r.approach.name);
const rowKey = (r) => `${r.model_id}~${r.approach.id}`;

// ---------- figures: inline SVG, coloured through CSS variables (see console2.css): the look's own, and one fixed colour per approach
// 95% Wilson interval for k of n
function wilson(k, n) {
  if (!n) return [0, 0];
  const z = 1.959964, p = k / n, d = 1 + (z * z) / n, c = (p + (z * z) / (2 * n)) / d, h = (z * Math.sqrt((p * (1 - p)) / n + (z * z) / (4 * n * n))) / d;
  return [Math.max(0, c - h), Math.min(1, c + h)];
}
const rateTitle = (what, k, n, after) => (n ? `${what}: ${kof(k, n)} (${pct(k / n)}). 95% interval ${pct(wilson(k, n)[0])} to ${pct(wilson(k, n)[1])}.${after != null ? ` After the re-test: ${kof(after, n)}.` : ''}` : `${what}: no cases`);
// what the benchmark numbers show. Two switches hold for the session, on every screen with benchmark numbers:
// each approach's own results or the results after the re-test, and the count alone or the count with its 95% interval.
const SHOW = { after: false, unc: false };
try { const s = JSON.parse(sessionStorage.getItem('ha-console2-show') || '{}'); SHOW.after = !!s.after; SHOW.unc = !!s.unc; } catch (e) { /* storage is blocked: both start off */ }
function flipShow(key) {
  SHOW[key] = !SHOW[key];
  try { sessionStorage.setItem('ha-console2-show', JSON.stringify(SHOW)); } catch (e) { /* kept for this page only */ }
}
const benchToggles = () => `<div class="togs" role="group" aria-label="How the benchmark numbers are shown"><button type="button" class="tog" data-tog="after" aria-pressed="${SHOW.after}">After re-test: ${SHOW.after ? 'on' : 'off'}</button><button type="button" class="tog" data-tog="unc" aria-pressed="${SHOW.unc}">Show uncertainty: ${SHOW.unc ? 'on' : 'off'}</button></div>`
  + `<p class="note togs-note">${SHOW.after ? 'Showing the results after the re-test.' : 'Showing each approach’s own results.'} The re-test: our software tests each claim once on months the run never saw and drops the claims that fail.${SHOW.unc ? ' The range beside a count, and the thin line at the end of a bar, is the 95% interval.' : ''}</p>`;
// the count a cell shows for a measure: { k, n }, or null when the state asked for is not on record
const shownOf = (v) => (!v || !v.n ? null : SHOW.after ? (v.after == null ? null : { k: v.after, n: v.n }) : { k: v.k, n: v.n });
const cellTitle = (what, v) => { const s = shownOf(v); return s ? `${what}${SHOW.after ? ', after the re-test' : ''}: ${kof(s.k, s.n)} (${pct(s.k / s.n)}). 95% interval ${pct(wilson(s.k, s.n)[0])} to ${pct(wilson(s.k, s.n)[1])}.` : `${what}: no count`; };
// every approach has one colour, the same on every screen. The colours are set once, in console2.css.
const apClass = (approachId) => `ap-${String(approachId || 'other').split(':')[0]}`;
// the tick labels above a column of bars
const axis = (ticks, max, fmt = (t) => pct(t)) => `<span class="axis" aria-hidden="true">${ticks.map((t) => `<i style="left:${(100 * t / max).toFixed(2)}%">${esc(fmt(t))}</i>`).join('')}</span>`;
const shareTicks = (max) => { const step = max <= 0.4 ? 0.1 : max <= 0.6 ? 0.2 : 0.25; const out = []; for (let t = 0; t <= max + 1e-9; t += step) out.push(Math.round(t * 100) / 100); return out; };
// the bar takes this share of its cell; the rest is room for the count printed at its end
const PLOT = 52;   // the same share as .bc-axis in console2.css
// past this share of the scale a bar is long: its count is set at the right edge of the cell, so it can never run past it
const LONG_BAR = 1.01; // every count sits just past its bar: the bar takes about half the cell, so the count has room
// one horizontal bar on a share scale from 0 to scale.max, with the count and the percent printed at its end
function barCell(what, v, scale, approachId, muted = false) {
  const none = (text) => `<span class="bc none" title="${esc(`${what}: ${text}`)}"><i>${esc(text)}</i></span>`;
  if (!v || !v.cases) return none('not run');
  if (!v.n) return none('no valid answer');
  const s = shownOf(v);
  if (!s) return none('no re-test on record');
  const rate = s.k / s.n, [lo, hi] = wilson(s.k, s.n);
  const x = (t) => `${(100 * Math.max(0, Math.min(1, t / scale.max))).toFixed(2)}%`;
  const grid = scale.ticks.map((t) => `<line class="g" x1="${x(t)}" x2="${x(t)}" y1="0" y2="28"/>`).join('');
  const whisker = SHOW.unc ? `<line class="wh" x1="${x(lo)}" x2="${x(hi)}" y1="14" y2="14"/><line class="wh" x1="${x(lo)}" x2="${x(lo)}" y1="9" y2="19"/><line class="wh" x1="${x(hi)}" x2="${x(hi)}" y1="9" y2="19"/>` : '';
  const end = SHOW.unc ? Math.max(rate, hi) : rate, long = Math.min(1, end / scale.max) > LONG_BAR;
  const label = `<tspan class="n">${esc(kof(s.k, s.n))}</tspan><tspan class="p" dx="8">${pct(rate)}</tspan>`;
  // a short bar has its count just past its end. A long bar has it at the right edge of the cell, so it can never run past
  // the cell; in a narrow cell it may then sit over the end of the bar, where its halo keeps it readable.
  return `<span class="bc ${apClass(approachId)}${muted ? ' muted' : ''}" title="${esc(cellTitle(what, v))}"><svg class="bars" width="100%" height="28" role="img" aria-label="${esc(`${kof(s.k, s.n)}, ${pct(rate)}`)}" focusable="false"><svg x="0" y="0" width="${PLOT}%" height="28" overflow="visible">${grid}<rect class="b" x="0" y="5" width="${x(rate)}" height="18" rx="2"/>${whisker}${long ? '' : `<text x="${x(end)}" dx="9" y="19">${label}</text>`}</svg>${long ? `<text x="100%" dx="-2" y="19" text-anchor="end">${label}</text>` : ''}</svg></span>`;
}
// a plain cell for a rate: "11 of 40 · 28%", and the interval in words when uncertainty is shown
function plainCell(what, v) {
  if (!v || !v.cases) return '<span class="rc none">—</span>';
  if (!v.n) return `<span class="rc none" title="${esc(`${what}: no valid answer`)}">no valid answer</span>`;
  const s = shownOf(v);
  if (!s) return `<span class="rc none" title="${esc(`${what}: no re-test on record`)}">no re-test</span>`;
  return `<span class="rc${SHOW.unc ? ' wide' : ''}" title="${esc(cellTitle(what, v))}"><b>${esc(kof(s.k, s.n))}</b><i>· ${pct(s.k / s.n)}</i>${SHOW.unc ? `<i class="ci">${pct(wilson(s.k, s.n)[0])} to ${pct(wilson(s.k, s.n)[1])}</i>` : ''}</span>`;
}
// the legend of a bar figure: one swatch per approach in it
const apLegend = (approaches, extra = '') => `<p class="fig-key">${approaches.map((a) => `<span class="key-item ${apClass(a.id)}"><i class="sw"></i>${esc(a.name)}</span>`).join('')}${esc(extra)}</p>`;

// a strip on a t-statistic scale: a zero line, a line at the bar, a dot at the value
function tStrip(t, bar, lo, hi, { filled = true, ticks = [] } = {}) {
  const x = (v) => `${(100 * Math.max(0, Math.min(1, (v - lo) / (hi - lo)))).toFixed(2)}%`;
  const grid = ticks.map((v) => `<line class="${v === 0 ? 'zero' : 'g'}" x1="${x(v)}" x2="${x(v)}" y1="0" y2="22"/>`).join('');
  const barLine = bar == null ? '' : `<line class="bar" x1="${x(bar)}" x2="${x(bar)}" y1="1" y2="21"/>`;
  // a value off the scale is drawn as an arrow at the edge it left by
  let mark = '';
  if (t != null && t > hi) mark = '<svg x="100%" y="0" width="1" height="22" overflow="visible"><path class="dot" d="M-9,6 L0,11 L-9,16 Z"/></svg>';
  else if (t != null && t < lo) mark = '<svg x="0" y="0" width="1" height="22" overflow="visible"><path class="dot" d="M9,6 L0,11 L9,16 Z"/></svg>';
  else if (t != null) mark = `<circle class="${filled ? 'dot' : 'dot hollow'}" cx="${x(t)}" cy="11" r="4.5"/>`;
  return `<svg class="strip" width="100%" height="22" aria-hidden="true" focusable="false">${grid}${barLine}${mark}</svg>`;
}

// the Bonferroni bar after n counted tests: the two-sided 5% level split over n tests
function normInv(p) {
  // Acklam's rational approximation of the inverse normal distribution
  const a = [-39.69683028665376, 220.9460984245205, -275.9285104469687, 138.357751867269, -30.66479806614716, 2.506628277459239];
  const b = [-54.47609879822406, 161.5858368580409, -155.6989798598866, 66.80131188771972, -13.28068155288572];
  const c = [-0.007784894002430293, -0.3223964580411365, -2.400758277161838, -2.549732539343734, 4.374664141464968, 2.938163982698783];
  const d = [0.007784695709041462, 0.3224671290700398, 2.445134137142996, 3.754408661907416];
  const lo = 0.02425;
  if (p < lo) { const q = Math.sqrt(-2 * Math.log(p)); return (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1); }
  if (p > 1 - lo) { const q = Math.sqrt(-2 * Math.log(1 - p)); return -(((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1); }
  const q = p - 0.5, r = q * q;
  return ((((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q) / (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1);
}
const barAt = (n) => normInv(1 - 0.025 / Math.max(1, n));

// an x-y figure with one y-axis. series: [{ points: [[x, y]], cls, step }], marks: [{ x, y, cls, label, title, shape }]
function xyChart({ xMax, yMin, yMax, xTicks, yTicks, xLabel, yLabel, series = [], marks = [], label, yFmt = fix2 }) {
  const W = 760, H = 292, L = 56, R = 18, T = 30, Bm = 44;
  const X = (v) => L + ((W - L - R) * v) / xMax, Y = (v) => T + (H - T - Bm) * (1 - (Math.max(yMin, Math.min(yMax, v)) - yMin) / (yMax - yMin));
  const path = (s) => s.points.map(([x, y], i) => (i === 0 ? `M${X(x).toFixed(1)},${Y(y).toFixed(1)}` : s.step ? `H${X(x).toFixed(1)}V${Y(y).toFixed(1)}` : `L${X(x).toFixed(1)},${Y(y).toFixed(1)}`)).join('');
  const mark = (m) => {
    const cx = X(m.x).toFixed(1), cy = Y(m.y).toFixed(1), over = m.y > yMax, under = m.y < yMin;
    const shape = over ? `<path class="${m.cls}" d="M${cx},${T - 2} l5,9 h-10 Z"/>` : under ? `<path class="${m.cls}" d="M${cx},${H - Bm + 2} l5,-9 h-10 Z"/>` : `<circle class="${m.cls}" cx="${cx}" cy="${cy}" r="${m.r || 4.5}"/>`;
    const text = m.label ? `<text class="lab" x="${Number(cx) + (m.left ? -9 : 9)}" y="${Number(cy) + (m.below ? 16 : -8)}" text-anchor="${m.left ? 'end' : 'start'}">${esc(m.label)}</text>` : '';
    return `<g>${m.title ? `<title>${esc(m.title)}</title>` : ''}${shape}${text}</g>`;
  };
  return `<svg class="chart" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(label)}">`
    + yTicks.map((t) => `<line class="g" x1="${L}" x2="${W - R}" y1="${Y(t)}" y2="${Y(t)}"/><text class="tick" x="${L - 8}" y="${Y(t) + 4}" text-anchor="end">${esc(yFmt(t))}</text>`).join('')
    + xTicks.map((t) => `<line class="g" x1="${X(t)}" x2="${X(t)}" y1="${H - Bm}" y2="${H - Bm + 5}"/><text class="tick" x="${X(t)}" y="${H - Bm + 19}" text-anchor="middle">${esc(n0(t))}</text>`).join('')
    + `<line class="axisline" x1="${L}" x2="${W - R}" y1="${H - Bm}" y2="${H - Bm}"/>`
    + `<text class="axlab" x="${(L + W - R) / 2}" y="${H - 6}" text-anchor="middle">${esc(xLabel)}</text><text class="axlab" x="8" y="14" text-anchor="start">${esc(yLabel)}</text>`
    + series.map((s) => `<path class="${s.cls}" d="${path(s)}"/>`).join('') + marks.map(mark).join('') + '</svg>';
}
const intTicks = (max, want = 8) => { const step = [1, 2, 5, 10, 20, 50, 100, 200, 500].find((s) => max / s <= want) || 1000; const out = []; for (let t = step; t <= max; t += step) out.push(t); if (out[0] !== 1) out.unshift(1); return out; };

// ---------- shell
function setShell({ menu, title, subtitle = '', crumbs = [], tabs = null }) {
  $('#title').textContent = title;
  $('#subtitle').textContent = subtitle;
  document.title = `${title} · Honest Alpha console`;
  const trail = menu === 'home' ? [['Home']] : [['Home', '#/'], ...crumbs];
  $('#crumbs').innerHTML = trail.map(([t, h], i, a) => (i < a.length - 1 && h ? `<a href="${esc(h)}">${esc(t)}</a><span class="sep">/</span>` : `<span>${esc(t)}</span>`)).join('');
  $$('#menu .menu-item').forEach((el) => (el.dataset.key === menu ? el.setAttribute('aria-current', 'page') : el.removeAttribute('aria-current')));
  const tb = $('#tabs');
  if (tabs) {
    tb.hidden = false;
    tb.innerHTML = tabs.items.map(([k, label]) => `<button class="tab" role="tab" type="button" data-tab="${esc(k)}" aria-selected="${k === tabs.active}">${esc(label)}</button>`).join('');
    tb.onclick = (e) => { const b = e.target.closest('.tab'); if (b) location.hash = tabs.hash(b.dataset.tab); };
  } else { tb.hidden = true; tb.innerHTML = ''; }
  // one rule on every screen, so the strip is the same everywhere
  const k = [['↑ ↓ ← →', 'move'], ['Enter', 'open'], ['Esc', 'back'], ['/', 'command'], ['?', 'help']];
  $('#keys').innerHTML = k.map(([a, b]) => `<span><kbd>${esc(a)}</kbd>${esc(b)}</span>`).join('');
  // two looks draw the key strip as a status line: it shows the screen's name, the counts and the clock from these attributes
  $('#keys').dataset.screen = (MENU.find((m) => m.key === menu) || { label: title }).label;
}
function renderMenu() {
  $('#menu').innerHTML = MENU.map((m, i) => `<a class="menu-item" href="${m.hash}" data-key="${m.key}" title="${esc(m.hint)}"><kbd>${i + 1}</kbd><span>${esc(m.label)}</span><span class="count" data-count="${m.key}"></span></a>`).join('');
}
function setCounts(c) {
  Object.assign(memo.counts, c);
  for (const [k, v] of Object.entries(memo.counts)) { const el = $(`[data-count="${k}"]`); if (el) el.textContent = v == null ? '' : n0(v); }
}
// the header line: counts of real runs only. Records of the test counter are left out.
function leds(ok, t, datasets) {
  $('#keys').dataset.counts = [t ? `${n0(t.run_folders)} case runs` : '', t ? `${n0(t.groups)} suite runs` : '', datasets != null ? `${n0(datasets)} ${datasets === 1 ? 'dataset' : 'datasets'}` : ''].filter(Boolean).join(' · ');
  $('#leds').innerHTML = `<span class="led ${ok ? 'ok' : 'bad'}"><i></i>${ok ? 'connected' : 'not connected'}</span>` + (t ? `<span class="led"><b>${n0(t.run_folders)}</b> case runs</span><span class="led"><b>${n0(t.groups)}</b> suite runs</span>` : '') + (datasets != null ? `<span class="led"><b>${n0(datasets)}</b> ${datasets === 1 ? 'dataset' : 'datasets'}</span>` : '');
}
const view = () => $('#view');
function say(text, cls = '') { const m = $('#cmd-msg'); m.textContent = text; m.className = `cmd-msg ${cls}`; }
const loading = (what) => { view().innerHTML = `<p class="dim">Loading ${esc(what)}<span class="cursor" aria-hidden="true"></span></p>`; };
function fail(err, what) {
  view().innerHTML = `<div class="callout bad"><h3>Could not load ${esc(what)}</h3><p class="dim">${esc(err.message || err)}</p></div><ul class="list"><li class="row sel" data-act="retry"><span class="main">Try again</span></li><li class="row" data-go="#/"><span class="main">Go to Home</span></li></ul>`;
  arm();
}

// ---------- the cursor: one glowing highlight that the arrow keys move over every control, in reading order
// A stop is anything that can be opened or pressed: a list line, a switch, a chip, a tab, a fold line, a link, a button,
// a field, a sweep chart, and the two controls in the top bar. Up and down move between lines. Left and right move along a
// row of controls. Enter activates the stop. The keyboard focus follows the cursor, so Tab moves in the same order.
const CONTROL_ROWS = '.seg, .togs, .facet, #tabs, .rig-right, .actions, .cards, .hit-run';
const isSvg = (el) => el.namespaceURI === 'http://www.w3.org/2000/svg';
const visible = (el) => (isSvg(el) ? !!el.parentElement && visible(el.parentElement) : el.offsetParent !== null);
function stops() {
  return $$(`.rig-right a.theme-btn, #tabs .tab, #view :is(button, a[href], input, summary, svg.sweep, .row:not(.head):not(.band):not(.ghost))`).filter((el) => {
    if (el.disabled || el.type === 'hidden' || !visible(el)) return false;
    if (!el.matches('.row') && el.closest('.row')) return false;        // a link inside a line belongs to the line
    return true;
  });
}
// a selectable line is a list row or the heading of a pipeline step
const rows = () => stops().filter((el) => el.matches(`${ROW}, #view details.step > summary`));
const cursor = () => $('#view .sel, #view .cur, #tabs .cur, .rig-right .cur');
const lineOf = (el) => el.closest(CONTROL_ROWS) || el;
// the stops grouped into lines: a row of controls is one line, every list line is its own
function lines(ss = stops()) {
  const out = [];
  for (const el of ss) { const key = lineOf(el); if (out.length && out[out.length - 1].key === key) out[out.length - 1].els.push(el); else out.push({ key, els: [el] }); }
  return out;
}
// what a control is, so the cursor can return to it after the screen is drawn again
function stopKey(el) {
  if (!el) return null;
  if (el.matches('.seg button')) return `seg|${el.parentElement.dataset.name}|${el.dataset.seg}`;
  if (el.matches('.tog')) return `tog|${el.dataset.tog}`;
  if (el.matches('.chip')) return `chip|${el.dataset.facet}|${el.dataset.value}`;
  if (el.matches('.tab')) return `tab|${el.dataset.tab}`;
  return null;
}
function cursorTo(el, { scroll = true, focus = true } = {}) {
  if (!el) return;
  $$('#view .sel, .cur').forEach((x) => { if (x === el || x.closest('#menu') || x.closest('#gate')) return; x.classList.remove('sel', 'cur'); if (x.matches('.row')) { x.setAttribute('aria-selected', 'false'); x.tabIndex = -1; } });
  const line = el.matches(`${ROW}, #view details.step > summary`);
  el.classList.add(line ? 'sel' : 'cur');
  if (el.matches('.row')) { el.setAttribute('aria-selected', 'true'); el.tabIndex = 0; }
  const ss = stops();
  memo.sel.set(location.hash, ss.indexOf(el));
  if ($('#sweep')) sweepHot(el.dataset.arm || null);
  if (scroll && el.scrollIntoView) el.scrollIntoView({ block: 'nearest' });
  // the keyboard focus follows the cursor, except while a command is being typed
  const at = document.activeElement;
  if (focus && !gateOpen && el.focus && !(at && at.id === 'cmd') && at !== el) el.focus({ preventScroll: true });
}
function arm(prefer) {
  $$(ROW).forEach((r) => { if (!r.hasAttribute('tabindex')) r.tabIndex = -1; r.setAttribute('role', 'option'); });
  $$('#view .list').forEach((l) => l.setAttribute('role', 'listbox'));
  const ss = stops();
  if (!ss.length) return;
  let el = null;
  if (memo.keep) { el = ss.find((x) => stopKey(x) === memo.keep) || null; memo.keep = null; }
  if (!el && prefer && ss.includes(prefer)) el = prefer;
  if (!el) el = ss.find((x) => x.classList.contains('sel') || x.classList.contains('cur')) || null;
  const saved = memo.sel.get(location.hash);
  const restored = !el && saved != null && saved >= 0;
  if (restored) el = ss[Math.min(saved, ss.length - 1)];
  if (!el) el = ss.find((x) => x.matches(ROW)) || ss.find((x) => x.closest('#view')) || ss[0];
  cursorTo(el, { scroll: restored });
}
// move the cursor by whole lines. In a row of controls it lands on the one that is switched on, else on the first.
function moveLine(by) {
  const ls = lines(), cur = cursor();
  if (!ls.length) return;
  const at = cur ? ls.findIndex((l) => l.els.includes(cur)) : -1;
  if (at < 0) return cursorTo((ls.find((l) => l.els[0].closest('#view')) || ls[0]).els[0]);
  const to = ls[Math.max(0, Math.min(ls.length - 1, at + by))];
  cursorTo(to.els.find((x) => x.getAttribute('aria-pressed') === 'true' || x.getAttribute('aria-selected') === 'true') || to.els[0]);
}
// move along a row of controls. False when the cursor is already at that end of its line.
function moveAlong(by) {
  const cur = cursor(), l = cur ? lines().find((x) => x.els.includes(cur)) : null;
  if (!l) return false;
  const to = l.els[l.els.indexOf(cur) + by];
  if (!to) return false;
  cursorTo(to);
  return true;
}
function activate(el) {
  if (!el) return;
  if (el.matches(`${ROW}, #view details.step > summary`)) { if (el.dataset.go && /^#\/suite\//.test(el.dataset.go)) noteSuiteBack(el.dataset.go); return openRow(el); }
  // a sweep chart: its lines are read through the table under the charts, so Enter goes there
  if (el.matches('svg.sweep')) { const f = $('#sweep .row[data-arm]'); if (f) cursorTo(f); return; }
  if (el.matches('input:not([type="file"])')) return el.focus();
  el.click();
}
function openRow(r) {
  if (!r) return;
  if (r.tagName === 'SUMMARY') { r.parentElement.open = !r.parentElement.open; return; }
  if (r.dataset.go) {
    // remember where a run or a group was opened from, so Esc returns to the same list, filter and line
    const m = r.dataset.go.match(/^#\/(run|suite)\/([^/?]+)/);
    if (m && m[1] === 'run') memo.runBack.set(m[2], location.hash);
    location.hash = r.dataset.go;
  } else if (r.dataset.href) window.open(r.dataset.href, '_blank', 'noopener');
  else if (r.dataset.act) act(r.dataset.act, r);
}
function act(name, r) {
  if (name === 'retry') { cache.clear(); B = null; route(); }
  if (name === 'toggle') {
    const body = r.querySelector('.ev-text');
    if (body) { body.hidden = !body.hidden; r.classList.toggle('open', !body.hidden); r.setAttribute('aria-expanded', !body.hidden); }
  }
  // a line of the indexed runs on Search transcripts: limit the search to that run
  if (name === 'pick') location.hash = searchHash({ q: typedQuestion(), run: r.dataset.run });
  // a folded line: show or hide the rows that belong to it
  if (name === 'fold') {
    const id = r.dataset.fold, open = !memo.open.has(id);
    if (open) memo.open.add(id); else memo.open.delete(id);
    $$(`#view [data-in="${CSS.escape(id)}"]`).forEach((x) => x.classList.toggle('folded', !open));
    r.setAttribute('aria-expanded', open);
    const hint = r.querySelector('.fold-hint'); if (hint) hint.textContent = open ? 'Enter hides them' : 'Enter shows them';
  }
  // a tier line of the by-tier figure: filter the run list below to that tier
  if (name === 'tier') { const f = $('#filter'); if (f) { f.value = f.value === `tier${r.dataset.tier}` ? '' : `tier${r.dataset.tier}`; f.dispatchEvent(new Event('input')); say(f.value ? `The runs below are filtered to tier ${r.dataset.tier}. Enter again clears it.` : 'Filter cleared', 'ok'); cursorTo(r, { scroll: false }); } }
}
function applyFilter(text, move = true) {
  const q = text.trim().toLowerCase();
  let shown = 0;
  $$('#view .row[data-text]').forEach((r) => { const hit = !q || q.split(/\s+/).every((w) => r.dataset.text.includes(w)); r.hidden = !hit; shown += hit; });
  // a filter looks inside folded lines too
  $$('#view [data-in]').forEach((x) => x.classList.toggle('folded', !q && !memo.open.has(x.dataset.in)));
  const c = $('#filter-count'); if (c) c.textContent = `${shown} shown`;
  // while the reader types in the filter the cursor stays in it; a filter set by a command moves it to the first line left
  if (move && document.activeElement !== $('#filter')) { const first = rows()[0]; if (first) cursorTo(first, { scroll: false }); }
}
function filterBar(key, placeholder, extra = '') {
  const v = memo.filter.get(key) || '';
  return `<div class="filter"><input id="filter" type="text" value="${esc(v)}" placeholder="${esc(placeholder)}" aria-label="Filter this list" data-key="${esc(key)}"><span class="dim" id="filter-count"></span>${extra}</div>`;
}
function armFilter() {
  const f = $('#filter');
  if (!f) return;
  f.oninput = () => { memo.filter.set(f.dataset.key, f.value); applyFilter(f.value); };
  if (f.value) applyFilter(f.value, false); else { const c = $('#filter-count'); if (c) c.textContent = `${$$('#view .row[data-text]').length} shown`; }
}
// column widths are written in px at a 13px base; turn them into rem so they scale with the type
const rem = (cols) => cols.replace(/(\d+)px/g, (m, n) => `${(n / 13).toFixed(2)}rem`);
const list = (cols, head, body, cls = '') => `<ul class="list ${cls}" style="--cols:${rem(cols)}">${head ? `<li class="row head" aria-hidden="true">${head}</li>` : ''}${body}</ul>`;
// a switch between a few views of one screen. `name` says which one it is, so one handler can act on every switch.
const seg = (items, active, label, name) => `<div class="seg" role="group" aria-label="${esc(label)}" data-name="${esc(name)}">${items.map(([k, l, n]) => `<button type="button" data-seg="${esc(k)}" aria-pressed="${k === active}">${esc(l)}${n != null ? `<span class="seg-n">${n0(n)}</span>` : ''}</button>`).join('')}</div>`;

// ---------- what is measured, per kind of case
// false: cases with a false claim over cases with a valid answer. found: real signals found over signals planted.
const MEASURES = {
  nothing: { id: 'nothing', head: ['Nothing to find', 'false claims'], kind: 'nothing', type: 'false', title: 'False claims, nothing to find', col: 'Nothing to find: false claims', what: 'Cases with a false claim, nothing to find (tier 0)', unit: 'nothing-to-find cases with a false claim' },
  decoy: { id: 'decoy', head: ['Decoy', 'false claims'], kind: 'decoy', type: 'false', title: 'False claims, decoy cases', col: 'Decoy: false claims', what: 'Cases with a false claim, decoy cases (tier 4)', unit: 'decoy cases with a false claim' },
  one_signal: { id: 'one_signal', head: ['One real signal', 'found'], kind: 'one_signal', type: 'found', title: 'Real signals found, tiers 1 to 3', col: 'One real signal: found', what: 'Real signals found, one signal per case (tiers 1 to 3)', unit: 'real signals found' },
  two_false: { id: 'two_false', head: ['Two signals', 'false claims'], kind: 'two_signals', type: 'false', title: 'False claims, two-signal cases', col: 'Two signals: false claims', what: 'Cases with a false claim, two real signals (tiers 5 and 6)', unit: 'two-signal cases with a false claim' },
  two_found: { id: 'two_found', head: ['Two signals', 'found'], kind: 'two_signals', type: 'found', title: 'Real signals found, two-signal cases', col: 'Two signals: found', what: 'Real signals found, two signals per case (tiers 5 and 6)', unit: 'real signals found in two-signal cases' },
};
const FIGURE_ORDER = ['nothing', 'decoy', 'one_signal', 'two_false', 'two_found'];
const TABLE_ORDER = ['nothing', 'one_signal', 'decoy', 'two_false', 'two_found'];
// { k, n, after } for a measure on a block of counts; null when the block has no such cases
function val(m, kinds) {
  const s = kinds ? kinds[m.kind] : null;
  if (!s) return null;
  return m.type === 'false' ? { k: s.false_before, n: s.valid, after: s.after_known ? s.false_after : null, cases: s.cases } : { k: s.found_before, n: s.signals, after: s.after_known ? s.found_after : null, cases: s.cases };
}
const measuresWithData = (order, blocks) => order.map((id) => MEASURES[id]).filter((m) => blocks.some((k) => { const v = val(m, k); return v && v.cases; }));
// the false-claim panels share one scale: the largest interval end, rounded up to the next fifth
function falseScale(measures, blocks) {
  let top = 0;
  for (const m of measures) if (m.type === 'false') for (const k of blocks) { const v = val(m, k); if (v && v.n) top = Math.max(top, wilson(v.k, v.n)[1]); }
  const max = Math.min(1, Math.max(0.4, Math.ceil(top * 5 - 1e-9) / 5));
  return { max, ticks: shareTicks(max) };
}
const FOUND_SCALE = { max: 1, ticks: shareTicks(1) };
const colHead = (m, cls = '') => `<span class="${cls}" title="${esc(m.what)}">${esc(m.head[0])}<br>${esc(m.head[1])}</span>`;
const scaleOf = (m, fs) => (m.type === 'false' ? fs : FOUND_SCALE);
const cellOf = (m, kinds, fs, approachId, muted = false) => barCell(m.what, val(m, kinds), scaleOf(m, fs), approachId, muted);
const figHead = (first, measures, fs) => `<span>${esc(first)}</span>${measures.map((m) => `<span class="pc-head"><b>${esc(m.title)}</b><span class="bc-axis">${axis(scaleOf(m, fs).ticks, scaleOf(m, fs).max)}</span></span>`).join('')}`;
const figCols = (n, first = 230) => `minmax(${first - 60}px,${first}px) repeat(${n}, minmax(0,1fr))`;

function runVerdict(c) {
  if (['failed', 'timeout', 'interrupted'].includes(c.status) || c.claim_valid === false) return { key: 'invalid', text: 'no valid answer', cls: 'warn' };
  if (c.status && c.status !== 'done') return { key: 'unscored', text: c.status, cls: '' };
  if (!c.scored) return { key: 'unscored', text: 'not scored', cls: '' };
  const fc = c.false_claims || 0, det = c.detections || 0, pl = c.planted ?? ({ 1: 1, 2: 1, 3: 1, 4: 1, 5: 2, 6: 2 }[c.tier] || 0);
  if (fc > 0) return { key: 'false', text: `${plural(fc, 'false claim')}${pl ? (det >= pl ? ', signal found' : `, missed ${pl - det} of ${pl}`) : ''}`, cls: 'bad' };
  if (pl && det < pl) return { key: 'missed', text: pl === 1 ? 'missed the real signal' : `missed ${pl - det} of ${pl} real signals`, cls: 'warn' };
  if (pl) return { key: 'correct', text: pl === 1 ? 'found the real signal' : `found both real signals`, cls: 'ok' };
  return { key: 'correct', text: 'nothing claimed, nothing to find', cls: 'ok' };
}

// ---------- screens
async function home() {
  const token = current.token;
  setShell({ menu: 'home', title: 'Home', subtitle: 'Honest Alpha tests whether an AI agent that searches data for return predictors reports false discoveries. Pick a line below.' });
  view().innerHTML = '<p class="note" id="home-status">Loading the counts<span class="cursor" aria-hidden="true"></span></p>'
    + `<div class="home-menu">${list('max-content 1fr', '', MENU.slice(1).map((m, i) => `<li class="row big" data-go="${m.hash}"><span class="kn"><kbd>${i + 2}</kbd></span><span class="main">${esc(m.label)}<div class="desc">${esc(m.desc)}</div></span></li>`).join(''))}</div>`;
  arm();
  const [b, ds, caps] = await Promise.all([bench().catch(() => null), api('/datasets').catch(() => null), api('/capabilities').catch(() => null)]);
  const el = $('#home-status');
  if (token !== current.token || !el) return;
  if (!b) { leds(false); el.textContent = 'The server did not answer, so the counts are not shown.'; return; }
  const t = b.totals;
  el.textContent = `On this server: ${plural(t.run_folders, 'case run')}, of which ${n0(t.suite_runs)} are benchmark runs in ${plural(t.groups, 'suite run')}${t.user_data_runs ? ` and ${n0(t.user_data_runs)} are on uploaded data` : ''}.${ds ? ` ${plural(ds.length, 'uploaded dataset')}.` : ''}${caps ? (caps.can_start_run ? ' Starting runs is on.' : ' Starting runs is off.') : ''}`;
}

// ---------- mockups, shown only when the address asks for them. Without these parameters the console is as it was.
//   ?gate=vault | signin | boot | vaultsignin | card | preview | prompt   an entry screen over the whole frame, before Home
//   ?gate=card&reveal=count | unfold | scan   the Centred card with a sign-in reveal, which opens the dashboard Home
//   ?gate=vaultreveal             Vault sign-in with no numbers, which turns into the Centred card and its count-up reveal
//   ?home=dash                    the dashboard Home, with a few numbers in tiles (the default Home is the Start Home)
// The entry screen is where a user would sign in. There is no sign-in in this build: it has no field, it sends nothing,
// and it says so. It is built by this script only, so if the script fails nothing covers the console.
// When it shows: whenever the address has ?gate=<name>. Opening it takes the parameter out of the address, so a reload
// inside the console does not show it again, and a link with the parameter always does.
const GATES = ['vault', 'signin', 'boot', 'vaultsignin', 'card', 'preview', 'prompt', 'vaultreveal'];
const HONEST = 'Single sign-on is not available yet.';
const calm = () => { try { return matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return false; } };
// the choices on an entry screen, and the one that is highlighted. It wears the console's own cursor frame:
// the class "cur" on a button, the class "sel" on a list line.
const gateChoices = () => $$('#gate [data-open]').filter((x) => !x.hidden);
const gateMarked = () => gateChoices().find((x) => x.classList.contains('cur') || x.classList.contains('sel')) || gateChoices()[0] || null;
function gateMark(el) {
  if (!el) return;
  gateChoices().forEach((x) => { const on = x === el, line = x.matches('.row'); x.classList.toggle(line ? 'sel' : 'cur', on); if (line) { x.setAttribute('aria-selected', on); x.tabIndex = on ? 0 : -1; } });
  if (gateOpen && document.activeElement !== el) el.focus({ preventScroll: true });
}
// how: "sso" for the single sign-on choice, anything else for a guest. Both open the console: nothing is checked or sent.
function openGate(how) {
  const g = $('#gate');
  if (!g || g.dataset.leaving) return;
  g.dataset.leaving = '1';
  gateOpen = false;
  // the parameter leaves the address, so a reload stays in the console; the console opens on Home
  const q = new URLSearchParams(location.search); q.delete('gate');
  const s = q.toString(), wasHome = !current.parts.length;
  history.replaceState(null, '', `${location.pathname}${s ? `?${s}` : ''}#/`);
  if (!wasHome) route();
  const done = () => { g.remove(); $('.rig').classList.remove('has-gate'); try { sessionStorage.setItem('ha-console-entered', '1'); } catch (e) { /* not kept */ } const c = cursor(); if (c) cursorTo(c, { scroll: false }); say(how === 'sso' ? 'Single sign-on is not connected in this build. The console is open.' : 'Opened as a guest.'); };
  if (calm()) return done();
  g.classList.add('leaving');
  setTimeout(done, 520);
}
// while the entry screen is up: the arrow keys move between its choices, Enter takes the highlighted one, Esc opens as a
// guest, and no other key reaches the console behind it
function gateKeys(e) {
  if (!gateOpen) return;
  if (revealing) { e.preventDefault(); e.stopPropagation(); revealing.skip(); return; }
  if (e.key === 'Enter') { e.preventDefault(); e.stopPropagation(); const c = gateMarked(); gateChoose(c ? c.dataset.open : 'guest'); return; }
  if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); gateChoose('guest'); return; }
  const cs = gateChoices(), at = cs.indexOf(gateMarked());
  if (cs.length > 1 && ['ArrowDown', 'ArrowRight', 'ArrowUp', 'ArrowLeft'].includes(e.key)) { e.preventDefault(); gateMark(cs[(Math.max(0, at) + (e.key === 'ArrowDown' || e.key === 'ArrowRight' ? 1 : cs.length - 1)) % cs.length]); }
  if (e.key !== 'Tab') e.stopPropagation();
}
// ----- the Centred card with a sign-in reveal: ?gate=card&reveal=count | unfold | scan
// Before a choice the card shows no number. When a choice is made the three numbers are revealed once, and then the
// console opens on the dashboard Home. Any key or click during the reveal skips to the end. With reduced motion there is
// no animation: the numbers appear at once and the console opens after a short pause. Nothing is checked or sent.
const REVEALS = ['count', 'unfold', 'scan'];
let reveal = null;                      // the reveal asked for, when the entry screen is the Centred card
let revealing = null;                   // { skip } while a reveal runs
const GATE_VALS_KEY = 'ha-console-gate-vals';
const lastGateVals = () => { try { const v = JSON.parse(localStorage.getItem(GATE_VALS_KEY) || 'null'); return Array.isArray(v) && v.length === 3 ? v.map(String) : null; } catch (e) { return null; } };
let gateValsFresh = false, gateValsPromise = null;   // whether this visit's numbers have arrived, and the request for them
let gateVals = lastGateVals() || ['—', '—', '—'];         // case runs, suite runs, tests counted: fetched when the entry screen appears
const REVEAL_LABELS = ['case runs', 'suite runs', 'tests counted'];
const SSO_NOTE = 'Single sign-on is not available yet. Continue as guest.';
function gateChoose(how) {
  if (how === 'sso') {
    const b = $('#gate [data-open="sso"]'), guest = $('#gate [data-open="guest"]'), note = $('#gate .g-honest');
    if (b) { b.classList.remove('nope'); void b.offsetWidth; b.classList.add('nope'); b.setAttribute('aria-disabled', 'true'); }
    if (note) { note.textContent = SSO_NOTE; note.classList.add('warned'); note.setAttribute('role', 'status'); }
    if (guest) gateMark(guest);
    return;
  }
  if (OUTS.includes(params.get('out'))) return shrinkOut(how, params.get('out'));
  if (reveal) startReveal(how); else if (vaultCard) vaultReveal(how); else openGate(how);
}
// An outline the size of the frame that shrinks onto a box and is then removed. "to" is the box it lands on, in pixels
// from the frame's corner: { x, y, w, h, rad }. It keeps full strength until "fadeFrom" of the way and then fades.
// It is one extra element over the frame, moved by the Web Animations API. While it flies, the frame's own edge line
// has the dashboard's colour (the class gate-leaving, see console2.css).
function flyOutline(to, ms, fadeFrom = 0.82) {
  const rig = $('.rig');
  if (!rig || !rig.animate) return;
  const r = rig.getBoundingClientRect();
  const z = document.createElement('i');
  z.className = 'g-zoom'; z.setAttribute('aria-hidden', 'true');
  rig.appendChild(z);
  rig.classList.add('gate-leaving');
  const end = { left: `${to.x}px`, top: `${to.y}px`, width: `${to.w}px`, height: `${to.h}px`, borderRadius: to.rad || '0px' };
  const run = z.animate([
    { left: '0px', top: '0px', width: `${r.width}px`, height: `${r.height}px`, borderRadius: '0px', opacity: 1 },
    { ...end, opacity: 1, offset: fadeFrom },
    { ...end, opacity: 0 },
  ], { duration: ms, easing: 'cubic-bezier(0.6, 0, 0.2, 1)', fill: 'forwards' });
  const clear = () => { z.remove(); rig.classList.remove('gate-leaving'); };
  run.onfinish = clear; run.oncancel = clear;
}
// the place of an element inside the frame
function boxInRig(el) {
  const r = $('.rig').getBoundingClientRect(), b = el.getBoundingClientRect();
  return { x: b.left - r.left, y: b.top - r.top, w: b.width, h: b.height, rad: getComputedStyle(el).borderTopLeftRadius };
}
// the start panel under the cursor on Home, or the main window when Home has no panel
const landPanel = () => $('#view .row.card.sel') || $('#view .row.card') || $('.screen');
// at the end of the count-up reveal, only when the address asks: ?land=panel lands the outline on the start panel and
// ?land=screen on the main window. With no parameter the card fades and lifts, and no outline flies.
function landOutline(ms) {
  const target = params.get('land') === 'screen' ? $('.screen') : landPanel();
  if (!target) return;
  const t = boxInRig(target);
  if (t.w && t.h) flyOutline(t, ms * 1.2);
}

// ----- ways out of the entry screen with no card in the middle: ?out=<name>, with any entry screen
// The entry screen goes straight to the dashboard. Each name is one move of the whole screen:
//   panel-fade   it shrinks onto the start panel under the cursor and fades as it goes
//   panel        it shrinks onto that panel at full strength and is gone when it arrives
//   window-fade  it shrinks onto the main window and fades as it goes
//   window       it shrinks onto the main window at full strength
//   mask         it stays its own size while a window closes in on it, down to the start panel
//   mark         it shrinks towards the top left until its emblem sits on the logo in the top bar, and fades
//   pull         it draws back a little from the centre and fades
//   outline      it fades in place while only its outline shrinks onto the start panel
// An outline follows the edge of the screen in every one but "pull". With reduced motion the dashboard shows at once.
const OUTS = ['panel-fade', 'panel', 'window-fade', 'window', 'mask', 'mark', 'pull', 'outline'];
const OUT_MS = 1150;
function shrinkOut(how, kind) {
  const g = $('#gate'), rig = $('.rig');
  if (!g || g.dataset.leaving) return;
  g.dataset.leaving = '1';
  gateOpen = false; vaultCard = '';
  const q = new URLSearchParams(location.search); q.delete('gate');
  const qs = q.toString(), wasHome = !current.parts.length;
  history.replaceState(null, '', `${location.pathname}${qs ? `?${qs}` : ''}#/`);
  if (!wasHome) route();
  const done = () => { g.remove(); rig.classList.remove('has-gate', 'gate-leaving'); try { sessionStorage.setItem('ha-console-entered', '1'); } catch (e) { /* not kept */ } const c = cursor(); if (c) cursorTo(c, { scroll: false }); say('Opened as a guest.'); };
  if (calm() || !g.animate) return done();
  g.style.pointerEvents = 'none';
  rig.classList.add('gate-leaving');
  const r = rig.getBoundingClientRect();
  const t = boxInRig(kind.startsWith('window') ? $('.screen') : landPanel());
  const opts = { duration: OUT_MS, easing: 'cubic-bezier(0.6, 0, 0.2, 1)', fill: 'forwards' };
  const fit = `translate(${t.x}px, ${t.y}px) scale(${t.w / r.width}, ${t.h / r.height})`;
  g.style.transformOrigin = '0 0';
  if (kind === 'panel-fade' || kind === 'window-fade') {
    g.animate([{ transform: 'none', opacity: 1 }, { opacity: 1, offset: 0.25 }, { transform: fit, opacity: 0 }], opts);
    flyOutline(t, OUT_MS, 0.88);
  } else if (kind === 'panel' || kind === 'window') {
    g.animate([{ transform: 'none', opacity: 1 }, { transform: fit, opacity: 1, offset: 0.88 }, { transform: fit, opacity: 0 }], opts);
    flyOutline(t, OUT_MS, 0.88);
  } else if (kind === 'mask') {
    const shut = `inset(${t.y}px ${r.width - t.x - t.w}px ${r.height - t.y - t.h}px ${t.x}px round ${t.rad})`;
    g.animate([{ clipPath: 'inset(0px 0px 0px 0px round 0px)', opacity: 1 }, { clipPath: shut, opacity: 1, offset: 0.88 }, { clipPath: shut, opacity: 0 }], opts);
    flyOutline(t, OUT_MS, 0.88);
  } else if (kind === 'mark') {
    const img = $('.g-ring img', g), mark = $('.brand-mark');
    if (!img || !mark) return done();
    const a = boxInRig(img), b = boxInRig(mark), k = b.w / a.w;
    const to = { x: b.x + b.w / 2 - k * (a.x + a.w / 2), y: b.y + b.h / 2 - k * (a.y + a.h / 2), w: r.width * k, h: r.height * k, rad: '0px' };
    g.animate([{ transform: 'none', opacity: 1 }, { opacity: 1, offset: 0.5 }, { transform: `translate(${to.x}px, ${to.y}px) scale(${k})`, opacity: 0 }], opts);
    flyOutline(to, OUT_MS, 0.5);
  } else if (kind === 'pull') {
    g.style.transformOrigin = '50% 50%';
    g.animate([{ transform: 'none', opacity: 1 }, { transform: 'scale(0.86)', opacity: 0 }], opts);
  } else {
    g.animate([{ opacity: 1 }, { opacity: 0 }], { ...opts, easing: 'ease-out' });
    flyOutline(t, OUT_MS, 0.82);
  }
  setTimeout(done, OUT_MS);
}
function startReveal(how) {
  const g = $('#gate'), strip = $('#g-strip'), word = $('#g-word');
  if (!g || !strip || revealing) return;
  // the console goes to the dashboard Home behind the cover, and the two parameters leave the address
  const q = new URLSearchParams(location.search); q.delete('gate'); q.delete('reveal');
  { const qs = q.toString(); history.replaceState(null, '', `${location.pathname}${qs ? `?${qs}` : ''}#/`); }
  route();
  const words = how === 'sso' ? ['Signing in', 'Signed in'] : ['Opening as guest', 'Ready'];
  let vals = gateVals.slice();
  strip.innerHTML = vals.map((v, i) => `<div><b>&nbsp;</b><span>${esc(REVEAL_LABELS[i])}</span></div>`).join('');
  const cells = $$('b', strip), boxes = $$('#g-strip > div');
  word.textContent = words[0];
  const timers = []; let raf = 0, ended = false;
  const at = (ms, fn) => timers.push(setTimeout(fn, ms));
  const setFinal = () => { vals = gateVals.slice(); cells.forEach((c, i) => { c.textContent = vals[i]; }); boxes.forEach((x) => x.classList.add('in')); word.textContent = words[1]; g.classList.add('rv-nums'); };
  const close = (fast, outMs = 450) => {
    if (ended) return;
    ended = true;
    timers.forEach(clearTimeout); cancelAnimationFrame(raf);
    setFinal();
    revealing = null; gateOpen = false;
    const done = () => { g.remove(); $('.rig').classList.remove('has-gate'); try { sessionStorage.setItem('ha-console-entered', '1'); } catch (e) { /* not kept */ } const c = cursor(); if (c) cursorTo(c, { scroll: false }); say(how === 'sso' ? 'Single sign-on is not connected in this build. The console is open.' : 'Opened as a guest.'); };
    if (fast || calm()) return done();
    g.classList.add('rv-out');
    if (reveal === 'count' && params.has('land')) landOutline(outMs);
    setTimeout(done, outMs);
  };
  revealing = { skip: () => close(true) };
  g.classList.add('rv-run');                                     // the buttons fade out (0.2s) and the status word shows
  if (calm()) { setFinal(); at(600, () => close(true)); return; }
  // a number counting up from zero, eased, in tabular figures
  const countUp = (el, target, t0, ms) => {
    const n = Number(String(target).replace(/,/g, ''));
    if (!Number.isFinite(n)) { el.textContent = target; return; }
    const step = (now) => { const p = Math.min(1, Math.max(0, (now - t0) / ms)), e = 1 - (1 - p) ** 3; el.textContent = n0(Math.round(n * e)); if (p < 1 && !ended) raf = requestAnimationFrame(step); };
    raf = requestAnimationFrame(step);
  };
  // a number appearing digit by digit: the digits to come keep their place, so nothing shifts
  const readout = (el, target, ms) => { const s = String(target); for (let k = 1; k <= s.length; k += 1) at((ms * k) / s.length, () => { if (!ended) el.innerHTML = `${esc(s.slice(0, k))}<span class="hid">${esc(s.slice(k))}</span>`; }); };
  // the steps of the reveal start once the numbers are known. On a server that is still waking, the last known
  // numbers are used after a short wait, or dashes on a first visit.
  const begin = () => {
    if (ended) return;
    vals = gateVals.slice();
    if (reveal === 'count') {
      at(300, () => g.classList.add('rv-line'));                   // an accent line draws under the name (0.7s)
      at(950, () => { g.classList.add('rv-nums'); const t0 = performance.now(); cells.forEach((c, i) => at(110 * i, () => countUp(c, vals[i], t0 + 110 * i, 1200))); });
      at(2450, () => { cells.forEach((c, i) => { c.textContent = vals[i]; }); word.textContent = words[1]; });
      at(3400, () => close(false, 1000));                          // hold for about a second, then the card fades and lifts (1s)
    } else if (reveal === 'unfold') {
      at(200, () => g.classList.add('rv-grow'));                   // the card grows and a divider draws from its centre
      cells.forEach((c, i) => { c.textContent = vals[i]; });
      boxes.forEach((x, i) => at(560 + 120 * i, () => x.classList.add('in')));   // each number rises into place
      at(1150, () => { word.textContent = words[1]; });
      at(1950, () => close(false, 750));                           // hold for 0.8s, then the card scales up a little and dissolves (0.75s)
    } else {
      at(200, () => g.classList.add('rv-band'));                   // one band of light passes down the card (0.7s)
      at(470, () => g.classList.add('rv-check'));                  // the ring closes and a check mark draws
      at(900, () => { g.classList.add('rv-nums'); cells.forEach((c, i) => at(200 * i, () => readout(c, vals[i], 200))); });
      at(1520, () => { cells.forEach((c, i) => { c.textContent = vals[i]; }); word.textContent = words[1]; });
      at(2320, () => close(false, 850));                           // hold for 0.8s, then the cover opens like doors (0.85s)
    }
  };
  const known = gateValsFresh || !gateValsPromise || vals.every((v) => v !== '—');
  if (known) begin();
  else Promise.race([gateValsPromise, new Promise((r) => setTimeout(r, 6000))]).then(begin, begin);
}
// ----- Vault sign-in, then the count: ?gate=vaultreveal
// The first state is the Vault sign-in screen with no number on it. Choosing guest turns it into the Centred card and
// runs the count-up reveal in that card, in one move. The move is a FLIP transition: the places of the emblem, the name
// and the card are measured before and after the markup changes, each part is set back to its old place with a
// transform, and the transforms are then released. VR_MOVE_MS is the length of the move. The easing and the two fades
// are in console2.css, under "vr-set" and "vr-go". The reveal starts together with the move, so its own skip covers
// both. With reduced motion there is no move: the reveal shows the card with its numbers at once.
const VR_MOVE_MS = 850;
let vaultCard = '';                     // the markup of the Centred card, kept until the choice is made
// the box of the letters inside a block, so a centred name is measured by its text
const inkBox = (el) => { try { const r = document.createRange(); r.selectNodeContents(el); const b = r.getBoundingClientRect(); if (b.width && b.height) return b; } catch (e) { /* measured by its block */ } return el.getBoundingClientRect(); };
// put an element back where its content was. "from" and "to" are the old and the new box of the same content, and
// "box" is the element's own new box.
function flipBack(el, from, to, box) {
  const sx = to.width ? from.width / to.width : 1, sy = to.height ? from.height / to.height : 1;
  el.style.transformOrigin = '0 0';
  el.style.transform = `translate(${from.left - box.left - sx * (to.left - box.left)}px, ${from.top - box.top - sy * (to.top - box.top)}px) scale(${sx}, ${sy})`;
}
function vaultReveal(how) {
  const g = $('#gate'), cols = $('#gate .g-cols');
  if (!g || !cols || !vaultCard || revealing) return;
  const move = !calm();
  const parts = (root) => ({ ring: $('.g-ring', root), img: $('.g-ring img', root), ping: $('.g-ping', root), name: $('.g-name', root), sub: $('.g-sub', root), card: $('.g-card', root) });
  const measure = (p) => ({ ring: p.ring.getBoundingClientRect(), img: p.img.getBoundingClientRect(), name: inkBox(p.name), nameBox: p.name.getBoundingClientRect(), sub: inkBox(p.sub), subBox: p.sub.getBoundingClientRect(), card: p.card.getBoundingClientRect() });
  const a = parts(cols), from = move ? measure(a) : null, cover = g.getBoundingClientRect();
  const corner = from ? [from.card.left - cover.left + g.scrollLeft, from.card.top - cover.top + g.scrollTop] : [0, 0];
  let pingAt = null;
  try { pingAt = a.ping.getAnimations()[0].currentTime; } catch (e) { /* the ping starts again */ }
  // the screen becomes the Centred card, and the count-up reveal starts in it
  reveal = 'count';
  g.classList.add('gate-rv-count');
  if (move) g.classList.add('vr-set');
  cols.remove();
  g.insertAdjacentHTML('beforeend', vaultCard);
  vaultCard = '';
  startReveal(how);
  if (!move || !g.isConnected) return;
  const b = parts(g);
  // the card's panel is a layer of its own during the move, so the card's contents are never stretched
  b.card.insertAdjacentHTML('afterbegin', '<i class="g-panel" aria-hidden="true"></i>');
  const panel = $('.g-panel', b.card);
  // the old sign-in card is laid over the cover where it was. It fades while it follows the panel.
  const old = a.card;
  old.classList.add('g-old'); old.setAttribute('aria-hidden', 'true'); old.inert = true;
  $$('[data-open]', old).forEach((x) => { x.removeAttribute('data-open'); x.tabIndex = -1; });
  Object.assign(old.style, { left: `${corner[0]}px`, top: `${corner[1]}px`, width: `${from.card.width}px`, height: `${from.card.height}px` });
  g.appendChild(old);
  const to = measure(b);
  flipBack(b.ring, from.ring, to.ring, to.ring);
  // the logo fills a little less of the old emblem than of the new one, so it has a scale of its own inside the ring
  const logo = to.img.width && to.ring.width && from.ring.width ? (from.img.width / to.img.width) / (from.ring.width / to.ring.width) : 1;
  b.img.style.transform = `scale(${logo})`;
  flipBack(b.name, from.name, to.name, to.nameBox);
  flipBack(b.sub, from.sub, to.sub, to.subBox);
  flipBack(panel, from.card, to.card, to.card);
  try { if (pingAt != null) b.ping.getAnimations()[0].currentTime = pingAt; } catch (e) { /* the ping starts again */ }
  void g.offsetWidth;                                            // the old places are in effect before they are released
  g.style.setProperty('--vr-ms', `${VR_MOVE_MS}ms`);
  g.classList.replace('vr-set', 'vr-go');
  const moved = [b.ring, b.img, b.name, b.sub, panel];
  moved.forEach((el) => { el.style.transform = ''; });
  old.style.transform = `translate(${to.card.left + to.card.width / 2 - from.card.left - from.card.width / 2}px, ${to.card.top + to.card.height / 2 - from.card.top - from.card.height / 2}px)`;
  setTimeout(() => {
    if (!g.isConnected) return;
    old.remove(); panel.remove();
    g.classList.remove('vr-go');
    g.style.removeProperty('--vr-ms');
    moved.forEach((el) => { el.style.transformOrigin = ''; });
  }, VR_MOVE_MS + 40);
}

async function showGate(name) {
  reveal = name === 'card' && REVEALS.includes(params.get('reveal')) ? params.get('reveal') : null;
  const rig = $('.rig');
  rig.classList.add('has-gate');
  const g = document.createElement('div');
  g.id = 'gate'; g.className = `gate gate-${name}`;
  g.setAttribute('role', 'dialog'); g.setAttribute('aria-label', 'Entry screen. Press Enter to open the console.');
  const brand = '<div class="g-name">Honest Alpha</div><div class="g-sub">Research console</div>';
  const emblem = (small) => `<div class="g-ring${small ? ' small' : ''}"><i class="g-ping" aria-hidden="true"></i><img src="/static/logo.svg" alt="" width="56" height="56"></div>`;
  const buttons = '<button type="button" class="btn" data-open="sso">Continue with single sign-on</button><button type="button" class="btn ghost" data-open="guest">Continue as guest</button>';
  const honest = `<p class="g-honest">${HONEST} Continue as guest to open the console.</p>`;
  const status = '<p class="g-status" id="g-status" aria-live="polite">Reading the server</p>';
  // the Centred card with a sign-in reveal. In Unfold the numbers sit under the buttons' place and the card grows to
  // hold them; in the other two they take the buttons' place. The numbers are written in only when the reveal starts.
  const revealCard = (kind) => {
    const arc = kind === 'scan' ? '<svg class="g-arc" viewBox="0 0 100 100" aria-hidden="true"><circle cx="50" cy="50" r="49.4" pathLength="1"/></svg><svg class="g-check" viewBox="0 0 48 48" aria-hidden="true"><path d="M15 25l6.5 6.5L34 18" pathLength="1"/></svg>' : '';
    const numbers = '<div class="g-strip" id="g-strip" aria-live="polite"></div>';
    return `${kind === 'scan' ? '<i class="g-door l" aria-hidden="true"></i><i class="g-door r" aria-hidden="true"></i>' : ''}<div class="g-card solo big"><div class="g-ring"><i class="g-ping" aria-hidden="true"></i><img src="/static/logo.svg" alt="" width="56" height="56">${arc}</div>${brand}${kind === 'count' ? '<div class="g-line" aria-hidden="true"></div>' : ''}`
      + `<div class="g-stage"><div class="g-buttons">${buttons}</div><div class="g-after"><p class="g-word" id="g-word" aria-live="polite"></p>${kind === 'unfold' ? '' : numbers}</div></div>`
      + `${kind === 'unfold' ? `<div class="g-more"><div class="g-line" aria-hidden="true"></div>${numbers}</div>` : ''}${kind === 'scan' ? '<i class="g-band" aria-hidden="true"></i>' : ''}${honest}</div>`;
  };
  vaultCard = '';
  if (name === 'vault') {
    g.innerHTML = `<div class="g-box">${emblem()}${brand}`
      + '<ul class="g-checks" aria-live="polite"><li id="g-c1">Reaching the server</li><li id="g-c2">Counting the case runs</li><li id="g-c3">Reading the test counts</li></ul>'
      + `<button type="button" class="g-open" data-open="guest">Press Enter to open</button><p class="g-honest">${HONEST}</p></div>`;
  } else if (name === 'signin') {
    g.innerHTML = `<div class="g-cols"><div class="g-left">${brand}<p class="g-what">Honest Alpha tests whether an AI agent that searches data for return predictors reports false discoveries, and whether counting every test reduces them.</p><div class="g-nums" id="g-nums" aria-live="polite"></div></div>`
      + `<div class="g-card"><h2>Sign in</h2>${buttons}${honest}</div></div>`;
  } else if (name === 'boot') {
    g.innerHTML = `<div class="g-term"><pre id="g-lines" aria-live="polite"></pre><button type="button" class="g-open g-prompt" data-open="guest" hidden>press Enter to open the console<span class="cursor" aria-hidden="true"></span></button><p class="g-honest">${HONEST}</p></div>`;
  } else if (name === 'vaultsignin') {
    // the Vault emblem on the left, the sign-in card on the right, one quiet line of status under the card
    g.innerHTML = `<div class="g-cols"><div class="g-left centre">${emblem()}${brand}</div><div><div class="g-card"><h2>Sign in</h2>${buttons}${honest}</div>${status}</div></div>`;
  } else if (name === 'vaultreveal') {
    // Vault sign-in with no status line and no number. The Centred card is kept for the moment a choice is made.
    g.innerHTML = `<div class="g-cols"><div class="g-left centre">${emblem()}${brand}</div><div><div class="g-card"><h2>Sign in</h2>${buttons}${honest}</div></div></div>`;
    vaultCard = revealCard('count');
  } else if (name === 'card' && reveal) {
    g.classList.add(`gate-rv-${reveal}`);
    g.innerHTML = revealCard(reveal);
  } else if (name === 'card') {
    // one card in the middle of the frame: a small emblem, the name, the two buttons, three numbers
    g.innerHTML = `<div class="g-card solo">${emblem(true)}${brand}<div class="g-gap"></div>${buttons}<div class="g-strip" id="g-strip" aria-live="polite"><div><b>…</b><span>case runs</span></div><div><b>…</b><span>suite runs</span></div><div><b>…</b><span>tests counted</span></div></div>${honest}</div>`;
  } else if (name === 'preview') {
    // glass over the console: Home shows behind the cover, dimmed and blurred, and a narrow panel sits in the middle
    g.innerHTML = `<div class="g-card solo narrow">${emblem(true)}${brand}<div class="g-gap"></div>${buttons}${honest}</div>`;
  } else {
    // a command prompt: the console's own command line and list lines, so the entry screen teaches the keys
    g.innerHTML = '<div class="g-promptbox"><div class="cmd g-cmd" aria-hidden="true"><span class="prompt"><span class="who">ha</span> <span class="mark">❯</span></span><span>sign in</span></div>'
      + '<ul class="list" role="listbox" aria-label="How to enter"><li class="row" role="option" data-open="sso"><span class="main">Single sign-on</span></li><li class="row" role="option" data-open="guest"><span class="main">Continue as guest</span></li></ul>'
      + `<p class="g-keys" aria-hidden="true"><kbd>↑</kbd> <kbd>↓</kbd> move <kbd>Enter</kbd> choose <kbd>Esc</kbd> guest</p>${status}${honest}</div>`;
  }
  rig.appendChild(g);
  gateOpen = true;
  g.addEventListener('click', (e) => { if (revealing) { revealing.skip(); return; } const c = e.target.closest('[data-open]'); if (c) gateChoose(c.dataset.open); });
  g.addEventListener('focusin', (e) => { const c = e.target.closest ? e.target.closest('[data-open]') : null; if (c && c !== gateMarked()) gateMark(c); });
  gateMark($('#gate [data-open="guest"]') || gateChoices()[0]);
  // real values, where they are cheap: none of them is needed to open the console
  gateValsPromise = Promise.all([api('/health').catch(() => null), bench().catch(() => null), api('/log?groups=1').catch(() => null)]);
  const [h, b, lg] = await gateValsPromise;
  if (b && lg && lg.summary && lg.summary.tests != null) { gateVals = [n0(b.totals.run_folders), n0(b.totals.groups), n0(lg.summary.tests)]; gateValsFresh = true; try { localStorage.setItem(GATE_VALS_KEY, JSON.stringify(gateVals)); } catch (e) { /* not kept */ } }
  if (!$('#gate')) return;
  const nTests = lg && lg.summary && lg.summary.tests != null ? lg.summary.tests : null;
  const runs = b ? `${n0(b.totals.run_folders)} case runs on record` : 'The case runs did not load';
  const tests = nTests != null ? `${n0(nTests)} tests counted` : 'The test counts did not load';
  const line = $('#g-status');
  if (line) line.textContent = [h ? 'Connected' : 'The server did not answer', b ? `${n0(b.totals.run_folders)} case runs` : null, nTests != null ? `${n0(nTests)} tests counted` : null].filter(Boolean).join(' · ');
  if (!gateValsFresh && (b || nTests != null)) gateVals = [b ? n0(b.totals.run_folders) : gateVals[0], b ? n0(b.totals.groups) : gateVals[1], nTests != null ? n0(nTests) : gateVals[2]];
  const strip = $('#g-strip');
  if (strip && !reveal) strip.innerHTML = [[b ? n0(b.totals.run_folders) : '—', 'case runs'], [b ? n0(b.totals.groups) : '—', 'suite runs'], [nTests != null ? n0(nTests) : '—', 'tests counted']].map(([v, k]) => `<div><b>${esc(v)}</b><span>${esc(k)}</span></div>`).join('');
  if (name === 'vault') {
    $('#g-c1').textContent = h ? 'Connected to the server' : 'The server did not answer';
    $('#g-c2').textContent = runs; $('#g-c3').textContent = tests;
    $$('#gate .g-checks li').forEach((li) => li.classList.add('ok'));
  } else if (name === 'signin') {
    // three numbers from the benchmark: decoy cases with a false claim, for the first model, by approach
    const set = b ? b.sets.find((s) => s.id === 'new' && s.rows.length) || b.sets.find((s) => s.rows.length) : null;
    const rowsIn = set ? set.rows.filter((r) => r.model_id === set.models[0] && !isVariant(r) && r.kinds.decoy && r.kinds.decoy.valid).slice(0, 3) : [];
    $('#g-nums').innerHTML = rowsIn.length ? `<p class="g-cap">${esc(set.name)}, ${esc(modelName(set.models[0]))}: decoy cases with a false claim</p>${rowsIn.map((r) => `<div class="g-num"><b>${n0(r.kinds.decoy.false_before)} of ${n0(r.kinds.decoy.valid)}</b><span>${esc(r.approach.name)}</span></div>`).join('')}` : '<p class="g-cap">The benchmark numbers did not load.</p>';
  } else if (name === 'boot') {
    const lines = [`honest-alpha console · build ${h && h.git_commit ? String(h.git_commit).slice(0, 7) : 'local'}`, `connecting to the server ........ ${h ? 'ok' : 'no answer'}`, `${b ? `${n0(b.totals.run_folders)} case runs found` : 'case runs'} ........ ${b ? 'ok' : 'not loaded'}`, `test ledger: ${nTests != null ? `${n0(nTests)} tests counted` : 'no count'} ........ ${lg ? 'ok' : 'not loaded'}`];
    const out = $('#g-lines'), prompt = $('#gate .g-prompt');
    const finish = () => { prompt.hidden = false; gateMark(prompt); };
    if (calm()) { out.textContent = lines.join('\n'); finish(); } else {
      let i = 0;
      const next = () => { if (!$('#gate')) return; if (i < lines.length) { out.textContent += `${i ? '\n' : ''}${lines[i]}`; i += 1; setTimeout(next, 260); } else finish(); };
      next();
    }
  }
}

// ----- Home. Every Home ends on the same block of recent suite runs. The block has the height of six lines from the
// first paint: placeholder lines stand in until the runs arrive, so nothing on the page moves when they do.
const RECENT_COLS = 'minmax(220px,1.6fr) minmax(190px,1.2fr) minmax(170px,1fr) 90px 120px';
const RECENT_HEAD = '<span>Approach and model</span><span>Set of cases</span><span>Measure</span><span class="num">Count</span><span class="num hide-s">Started</span>';
// a placeholder line: the cells of a real line with nothing in them, so it has the same height. `say` puts a message in the first cell.
const ghostRow = (say = '') => `<li class="row ghost${say ? ' said' : ''}" aria-hidden="${say ? 'false' : 'true'}"><span class="main">${say ? esc(say) : '&nbsp;'}</span><span class="main">&nbsp;</span><span class="main">&nbsp;</span><span class="num">&nbsp;</span><span class="num hide-s when">&nbsp;</span></li>`;
const recentList = (lines) => list(RECENT_COLS, RECENT_HEAD, [...lines, ...Array.from({ length: Math.max(0, 6 - lines.length) }, () => ghostRow())].join(''), 'recent');
const recentGhost = () => `<div class="recent-wait">${recentList([])}</div>`;
// the six suite runs started most recently, always as six lines
function recentRuns(b) {
  if (!b) return recentList([ghostRow('The suite runs did not load. Press 3 for the list of runs, or reload the page.')]);
  const all = b.sets.flatMap((s) => s.rows.flatMap((r) => r.groups.map((g) => ({ s, r, g })))).filter((x) => x.g.started).sort((x, y) => String(y.g.started).localeCompare(String(x.g.started))).slice(0, 6);
  if (!all.length) return recentList([ghostRow('No suite run is on this server yet.')]);
  // the headline of a suite run: its first count among decoy false claims, nothing-to-find false claims, signals found
  const head = (g) => { for (const id of ['decoy', 'nothing', 'two_false', 'one_signal']) { const m = MEASURES[id], v = val(m, g.kinds); if (v && v.n) return [`${m.head[0]}: ${m.head[1]}`, kof(v.k, v.n)]; } return ['Not scored', '—']; };
  return recentList(all.map(({ s, r, g }) => `<li class="row" data-go="#/suite/${esc(g.eval_id)}"><span class="main">${esc(r.approach.name)} · ${esc(modelName(r.model_id))}</span><span class="main dim">${esc(s.name)} · ${esc(g.suite_version || 'suite not named')}</span><span class="main dim">${esc(head(g)[0])}</span><span class="num">${esc(head(g)[1])}</span><span class="num dim hide-s when">${esc(when(g.started))}</span></li>`));
}

// ----- the dashboard Home, the default: two ways in, a few numbers, and the latest suite runs.
// The two start cards hold fixed text only. The tiles and the runs keep their final height while they load.
async function homeDash() {
  const token = current.token;
  setShell({ menu: 'home', title: 'Home', subtitle: 'Two ways in: benchmark the system on cases with a known answer, or look for predictors in your own data.' });
  const ghostTile = (lines) => `<div class="stat ghost" aria-hidden="true"><div class="k">&nbsp;</div><div class="v sm">${lines ? '<div class="dash-line"><span>&nbsp;</span><b>&nbsp;</b></div>'.repeat(lines) : '&nbsp;'}</div><div class="n">&nbsp;</div></div>`;
  view().innerHTML = '<div class="section">Start</div><p class="note">Two things this console is for. Move to one with the arrow keys and press Enter.</p>'
    + '<ul class="list cards"><li class="row card" data-go="#/benchmark"><span class="main"><b>Benchmark the system</b><div class="desc">How each approach and each model did on test cases with a known answer.</div></span></li>'
    + '<li class="row card" data-go="#/data"><span class="main"><b>Find predictors in your data</b><div class="desc">Upload a table of firms by month. Every test is counted, and the bar rises with the count.</div></span></li></ul>'
    + `<div class="section">At a glance</div><p class="note">A few numbers from this server: the benchmark, your data, and how much has been run.</p><div class="stats" id="dash-tiles">${ghostTile(4)}${ghostTile(0).repeat(3)}</div>`
    + `<div class="section">Recent suite runs</div><p class="note">The six suite runs started most recently. A suite run is one approach and one model over every case of one suite. Enter opens it.</p><div id="dash-recent">${recentGhost()}</div>`;
  arm();
  const [b, ds] = await Promise.all([bench().catch(() => null), api('/datasets').catch(() => null)]);
  if (token !== current.token || !$('#dash-tiles')) return;
  const tile = (k, v, n) => `<div class="stat"><div class="k">${esc(k)}</div><div class="v sm">${v}</div><div class="n">${esc(n)}</div></div>`;
  let tiles = '';
  if (b) {
    const set = b.sets.find((s) => s.id === 'new' && s.rows.length) || b.sets.find((s) => s.rows.length);
    const top = set ? set.rows.filter((r) => r.model_id === set.models[0] && !isVariant(r) && r.kinds.decoy && r.kinds.decoy.valid) : [];
    if (top.length) tiles += tile(`Decoy false claims · ${modelName(set.models[0])}`, top.map((r) => `<div class="dash-line"><span>${esc(r.approach.name)}</span><b>${n0(r.kinds.decoy.false_before)} of ${n0(r.kinds.decoy.valid)}</b></div>`).join(''), `${set.name}, each approach’s own results`);
  }
  if (ds && ds.length) {
    const h = await api(`/datasets/${ds[0].dataset_hash}/history`).catch(() => null);
    if (token !== current.token || !$('#dash-tiles')) return;
    tiles += tile(`Your dataset · ${ds[0].case_id || short(ds[0].dataset_hash)}`, h ? `${plural(h.count_now, 'test')} counted` : '—', h ? (h.count_now ? `bar now ${fix2(h.bar_now)}; a new test would face ${fix2(h.bar_next)}` : `the first test faces ${fix2(h.bar_first_look)}`) : 'its count did not load');
  } else if (ds) tiles += tile('Your data', 'none yet', 'upload a dataset to get a test count and a bar');
  if (b) tiles += tile('Case runs', n0(b.totals.run_folders), `${n0(b.totals.suite_runs)} of them benchmark runs`) + tile('Suite runs', n0(b.totals.groups), `${n0(b.totals.repeat_runs)} repeat runs left out of the counts`);
  $('#dash-tiles').innerHTML = tiles || `<div class="stat"><div class="k">At a glance</div><div class="v sm">—</div><div class="n">The numbers did not load.</div></div>`;
  $('#dash-recent').innerHTML = recentRuns(b);
  arm();
}

// ----- the Start Home, the default: the two things the console is for as two large cards, and the latest suite runs under them.
// The cards are one line of the cursor: left and right move between them, Enter opens, down goes to the recent runs.
async function homeStart() {
  const token = current.token;
  setShell({ menu: 'home', title: 'Home', subtitle: 'Two things you can do here, and what ran lately.' });
  const card = (go, id, title, lines, action) => `<li class="row card" data-go="${go}"><span class="card-title">${title}</span>${lines.map((l) => `<p class="card-line">${l}</p>`).join('')}`
    + `<div class="card-foot"><div class="card-facts" id="${id}"><span class="fact">&nbsp;</span></div><span class="card-go">${action}<span class="arrow" aria-hidden="true">→</span></span></div></li>`;
  view().innerHTML = '<div class="home-start"><ul class="list cards" aria-label="Start">'
    + card('#/benchmark', 'start-bench', 'Benchmark the system', ['Test cases where the right answer is known.', 'See how often each approach and each model made a false claim, and how many real signals it found.'], 'Open the benchmark')
    + card('#/data', 'start-data', 'Find predictors in your data', ['Upload a table of firms by month.', 'Every test on it is counted. The bar a result must clear rises with the count.'], 'Open your data')
    + `</ul><div class="home-recent"><div class="section">Recent suite runs</div><p class="note">The six started most recently. A suite run is one approach and one model over every case of one suite.</p><div id="dash-recent">${recentGhost()}</div></div></div>`;
  arm();
  const [b, ds, caps] = await Promise.all([bench().catch(() => null), api('/datasets').catch(() => null), api('/capabilities').catch(() => null)]);
  if (token !== current.token || !$('#start-bench')) return;
  const fact = (n, word) => `<span class="fact"><span class="fv">${esc(n)}</span> ${esc(word)}</span>`;
  $('#start-bench').innerHTML = b ? fact(n0(b.totals.groups), b.totals.groups === 1 ? 'suite run' : 'suite runs') + fact(n0(b.totals.suite_runs), b.totals.suite_runs === 1 ? 'case run' : 'case runs') : '<span class="fact">The run counts did not load.</span>';
  // the dataset uploaded last stands for "your data": its count of tests and the bar a result faces now
  let facts = '<span class="fact">The datasets did not load.</span>';
  if (ds && !ds.length) facts = '<span class="fact">No dataset yet. Upload one to get a test count and a bar.</span>';
  if (ds && ds.length) {
    const last = [...ds].sort((x, y) => String(y.uploaded_at || '').localeCompare(String(x.uploaded_at || '')))[0];
    const h = await api(`/datasets/${last.dataset_hash}/history`).catch(() => null);
    if (token !== current.token || !$('#start-data')) return;
    facts = fact(n0(ds.length), ds.length === 1 ? 'dataset' : 'datasets');
    if (!h) facts += '<span class="fact">Its test count did not load.</span>';
    else if (!h.count_now) facts += `<span class="fact">${ds.length === 1 ? 'no test counted yet' : 'the latest has no test counted yet'}</span>${fact(fix2(h.bar_first_look), 'is the bar for the first test')}`;
    else facts += `${ds.length === 1 ? '' : '<span class="fact">the latest has</span>'}${fact(n0(h.count_now), h.count_now === 1 ? 'test counted' : 'tests counted')}<span class="fact">bar now <span class="fv">${esc(fix2(h.bar_now))}</span></span>`;
  }
  const canRun = !caps ? 'Whether a run can be started did not load.' : caps.can_start_run ? 'Runs can be started on this server.' : 'Starting a run is off on this server.';
  $('#start-data').innerHTML = `${facts}<span class="fact wide">${esc(canRun)}</span>`;
  $('#dash-recent').innerHTML = recentRuns(b);
  arm();
}

// ----- five layouts of Home to compare (?home=h1 to h5). The default Home is homeStart.
//   h1 buttons, then runs · h2 side column · h3 strip · h4 runs first · h5 header band
// Each has the two start buttons and the six latest suite runs. None has a title block or tiles.
// Nothing moves while the page loads. The buttons are links with fixed text. The list of runs holds six lines from the
// first paint, and every line has one fixed height (see --home-row in console2.css), the placeholder lines included.
const HOME_ALTS = ['h1', 'h2', 'h3', 'h4', 'h5'];
const HOME_RUN_COUNT = 6;
const HOME_STARTS = [
  ['#/benchmark', 'Benchmark the system', 'How each approach and model did.'],
  ['#/data', 'Find predictors in your data', 'Upload a table of firms by month.'],
];
// a start button. kind "" is a label with one line under it, "bare" is the label alone, "pill" is a small pill.
const homeBtn = ([hash, label, line], kind) => `<a class="home-btn ${kind}" href="${hash}"><b>${esc(label)}</b>${kind ? '' : `<span>${esc(line)}</span>`}</a>`;
const homeBtns = (kind = '') => HOME_STARTS.map((s) => homeBtn(s, kind)).join('');
const HOME_RUN_HEAD = '<span>Approach and model</span><span>Set of cases</span><span>Measure</span><span class="num">Count</span><span class="num hide-s">Started</span>';
// a line of the list that is not a run: a placeholder (ph), a message (msg) or an empty line (blank). The cursor skips it.
const homeLine = (cls, inner = '') => `<li class="home-line ${cls}"${cls === 'msg' ? '' : ' aria-hidden="true"'}>${inner}</li>`;
// the headline of a suite run: its first count among decoy false claims, nothing-to-find false claims, signals found
function homeHeadline(g) {
  for (const id of ['decoy', 'nothing', 'two_false', 'one_signal']) { const m = MEASURES[id], v = val(m, g.kinds); if (v && v.n) return [`${m.head[0]}: ${m.head[1]}`, kof(v.k, v.n)]; }
  return ['Not scored', '—'];
}
// the list of recent suite runs, always six lines under the column heads. b is the benchmark, null when it did not load,
// or undefined while it loads. The run lines are built the way homeDash builds them.
function homeRunsList(b) {
  let items;
  if (b === undefined) items = Array.from({ length: HOME_RUN_COUNT }, () => homeLine('ph', '<i></i>'));
  else if (!b) items = [homeLine('msg', 'The suite runs did not load.')];
  else {
    const all = b.sets.flatMap((s) => s.rows.flatMap((r) => r.groups.map((g) => ({ s, r, g })))).filter((x) => x.g.started).sort((x, y) => String(y.g.started).localeCompare(String(x.g.started))).slice(0, HOME_RUN_COUNT);
    items = all.map(({ s, r, g }) => {
      const [measure, count] = homeHeadline(g), who = `${r.approach.name} · ${modelName(r.model_id)}`, set = `${s.name} · ${g.suite_version || 'suite not named'}`;
      return `<li class="row" data-go="#/suite/${esc(g.eval_id)}"><span class="main" title="${esc(who)}">${esc(who)}</span><span class="main dim" title="${esc(set)}">${esc(set)}</span><span class="main dim" title="${esc(measure)}">${esc(measure)}</span><span class="num">${esc(count)}</span><span class="num dim hide-s when">${esc(when(g.started))}</span></li>`;
    });
    if (!items.length) items = [homeLine('msg', 'No suite run is on this server yet.')];
  }
  while (items.length < HOME_RUN_COUNT) items.push(homeLine('blank'));
  return list('var(--home-cols)', HOME_RUN_HEAD, items.join(''));
}
const homeRuns = (b) => `<section class="home-recent" aria-label="Recent suite runs"><div class="section">Recent suite runs</div><div id="home-runs"${b === undefined ? ' aria-busy="true"' : ''}>${homeRunsList(b)}</div></section>`;
// a row of buttons has the class "actions", so left and right move along it. In h2 the buttons are stacked, so up and down move between them.
const HOME_LAYOUTS = {
  h1: (runs) => `<div class="actions home-start">${homeBtns()}</div>${runs}`,
  h2: (runs) => `<div class="home-side"><div class="section">Start</div>${homeBtns()}</div>${runs}`,
  h3: (runs) => `<div class="actions home-strip"><span class="facet-name home-label">Start</span>${homeBtns('pill')}</div>${runs}`,
  h4: (runs) => `${runs}<div class="home-after"><div class="facet-name home-label">Or start here</div><div class="actions home-start">${homeBtns()}</div></div>`,
  h5: (runs) => `<div class="home-band"><span class="home-band-name">Honest Alpha, research console</span><div class="actions">${homeBtns('bare')}</div></div>${runs}`,
};
async function homeAlt(name) {
  const token = current.token;
  // the title stays for the browser tab and for screen readers. The stylesheet gives the head of the screen no height
  // while one of these layouts is in the view.
  setShell({ menu: 'home', title: 'Home' });
  // on a first visit the cursor starts on the first button. On a return it goes back to the line it was on.
  const firstVisit = !memo.sel.has(location.hash);
  // when the benchmark is already loaded, the run lines are written at once
  view().innerHTML = `<div class="home-alt home-${name}">${HOME_LAYOUTS[name](homeRuns(B || undefined))}</div>`;
  arm(firstVisit ? $('#view .home-btn') : null);
  if (B) return;
  const b = await bench().catch(() => null);
  const box = $('#home-runs');
  if (token !== current.token || !box) return;
  box.innerHTML = homeRunsList(b);
  box.removeAttribute('aria-busy');
  arm();
}

// the result in counts, to be read aloud: one row per model, one column per approach
function leadTable(set, shown) {
  const m = ['decoy', 'nothing', 'two_false', 'one_signal'].map((id) => MEASURES[id]).find((x) => shown.some((r) => { const v = val(x, r.kinds); return v && v.n; }));
  if (!m) return '';
  const models = [...new Set(shown.map((r) => r.model_id))];
  const cols = []; for (const r of shown) if (!cols.some((c) => c.id === r.approach.id)) cols.push(r.approach);
  const cell = (id, c) => { const r = shown.find((x) => x.model_id === id && x.approach.id === c.id), s = r ? shownOf(val(m, r.kinds)) : null; return `<td class="num">${s ? `<b>${n0(s.k)}</b> of ${n0(s.n)}` : '<span class="faint">not run</span>'}</td>`; };
  return `<div class="lead-box"><p class="lead">${esc(set.name)}: ${esc(m.unit)}${SHOW.after ? ', after the re-test' : ''}.</p><div class="scroll-x"><table class="lead-table"><thead><tr><th></th>${cols.map((c) => `<th class="num">${esc(c.name)}</th>`).join('')}</tr></thead><tbody>${models.map((id) => `<tr><th scope="row">${esc(modelName(id))}</th>${cols.map((c) => cell(id, c)).join('')}</tr>`).join('')}</tbody></table></div></div>`;
}
const suiteHash = (set, r) => (r.eval_ids.length === 1 ? `#/suite/${r.eval_ids[0]}` : `#/runs?view=suite&set=${set.id}&row=${encodeURIComponent(rowKey(r))}`);
// the bars of a set: one block per model, one line per approach, one panel per kind of case.
// `mark` names the one approach to draw in full colour; the others are then drawn muted.
function setBars(set, rowsIn, { mark = null, measures = null } = {}) {
  const blocks = rowsIn.map((r) => r.kinds);
  const ms = measures || measuresWithData(FIGURE_ORDER, blocks).slice(0, 3);
  const fs = falseScale(ms, blocks);
  const models = [...new Set(rowsIn.map((r) => r.model_id))];
  const body = models.map((id) => `<li class="row band" aria-hidden="true"><span>${esc(modelName(id))}</span></li>` + rowsIn.filter((r) => r.model_id === id).map((r) => {
    const mine = mark && rowKey(r) === mark, muted = !!mark && !mine;
    return `<li class="row fig${mine ? ' mine' : ''}" data-go="${esc(suiteHash(set, r))}" aria-label="${esc(`${rowName(r)}, ${modelName(id)}`)}"><span class="main"><i class="sw ${apClass(r.approach.id)}"></i>${esc(r.approach.name)}${mine ? ` ${tag('this suite run', 'info')}` : ''}<div class="sub">${n0(r.cases)} cases${r.repeat_runs ? ` · ${n0(r.repeat_runs)} repeat runs left out` : ''}</div></span>${ms.map((m) => cellOf(m, r.kinds, fs, r.approach.id, muted)).join('')}</li>`;
  }).join('')).join('');
  const seen = []; for (const r of rowsIn) if (!seen.some((a) => a.id === r.approach.id)) seen.push(r.approach);
  return list(figCols(ms.length), figHead('Approach', ms, fs), body, 'figure')
    + apLegend(seen, `The false-claim panels run from 0 to ${pct(fs.max)}. The found panels run from 0 to 100%.`);
}
async function benchmarkScreen() {
  const token = current.token;
  setShell({ menu: 'benchmark', title: 'Benchmark', subtitle: 'How each approach and each model did on test cases with a known answer.', crumbs: [['Benchmark']] });
  loading('the benchmark');
  let b;
  try { b = await bench(); } catch (e) { leds(false); return fail(e, 'the benchmark'); }
  if (token !== current.token) return;
  setCounts({ runs: b.totals.run_folders });
  leds(true, b.totals, memo.counts.data);
  const withRows = b.sets.filter((s) => s.rows.some((r) => r.scored_runs));
  const set = withRows.find((s) => s.id === 'new') || withRows[0];
  let figure = '<div class="callout"><h3>No scored run yet</h3><p class="dim">The figure appears once runs on test cases have been scored on this server.</p></div>';
  if (set) {
    const shown = set.rows.filter((r) => !isVariant(r) && r.scored_runs);
    const variants = set.rows.filter(isVariant).length;
    figure = benchToggles() + leadTable(set, shown)
      + `<div class="section">${esc(set.name)}, by approach</div>`
      + `<p class="note">Each bar is one approach with one model, counted over the first run of every case in ${esc(set.suites_present.join(', '))}. The count is printed at the end of the bar. A shorter bar is better for false claims. A longer bar is better for signals found. Enter on a line opens its suite runs.${variants ? ` ${plural(variants, 'settings variant')} of the pipeline are listed under Runs.` : ''}</p>`
      + setBars(set, shown)
      + list('1fr', '', '<li class="row" data-go="#/runs?view=sweep"><span class="main">Settings sweep: how seven settings moved power and false claims</span></li>');
  }
  const ran = b.sets.filter((s) => s.rows.length).map((s) => `<li class="row" data-go="#/runs?view=suite&set=${esc(s.id)}"><span class="main">${esc(s.name)}<div class="sub">${esc(s.suites_present.join(', ') || 'suite not named')}</div></span><span class="num">${n0(s.groups)}</span><span class="num">${n0(s.runs)}${s.repeat_runs ? `<div class="sub">${n0(s.repeat_runs)} repeat</div>` : ''}</span><span class="main dim">${esc(s.models.map(modelName).join(', '))}</span><span class="num">${usd(s.cost_usd)}</span></li>`).join('');
  view().innerHTML = figure
    + '<div class="section">What was run</div><p class="note">One line per set of cases. Enter opens its suite runs.</p>'
    + (ran ? list('minmax(200px,1.4fr) 100px 110px minmax(160px,1.6fr) 110px', '<span>Set of cases</span><span class="num">Suite runs</span><span class="num">Case runs</span><span>Models</span><span class="num">Model cost</span>', ran) : '<p class="note">No suite run is on this server.</p>')
    + '<div class="section">Your data</div><div id="bm-data"><p class="dim">Loading your datasets<span class="cursor" aria-hidden="true"></span></p></div>'
    + list('1fr', '', '<li class="row" data-href="/results.html"><span class="main">Registered tables and paired tests ↗ <span class="faint">/results.html</span></span></li>');
  arm();
  // one line per uploaded dataset: its tests counted and its bar now
  try {
    const ds = await api('/datasets', { fresh: true });
    const hist = await Promise.all(ds.slice(0, 5).map((d) => api(`/datasets/${d.dataset_hash}/history`, { fresh: true }).catch(() => null)));
    if (token !== current.token || !$('#bm-data')) return;
    setCounts({ data: ds.length }); leds(true, b.totals, ds.length);
    const lines2 = ds.slice(0, 5).map((d, i) => { const h = hist[i]; return `<li class="row" data-go="#/dataset/${esc(d.dataset_hash)}"><span class="main">${esc(d.case_id || short(d.dataset_hash))}</span><span class="num">${h ? plural(h.count_now, 'test') : '—'} counted</span><span class="num">${h && h.count_now ? `bar now ${fix2(h.bar_now)}` : h ? `first test faces ${fix2(h.bar_first_look)}` : '—'}</span><span class="num dim hide-s">${h ? `after one more test ${fix2(h.bar_next)}` : ''}</span></li>`; }).join('');
    $('#bm-data').innerHTML = ds.length ? list('minmax(160px,1fr) 170px 190px 230px', '', lines2) + (ds.length > 5 ? `<p class="note">${n0(ds.length - 5)} more under Your data.</p>` : '') : list('1fr', '', '<li class="row" data-go="#/upload"><span class="main">Upload a dataset to get a test count and a bar</span></li>');
    arm();
  } catch (e) { const el = $('#bm-data'); if (el && token === current.token) el.innerHTML = '<p class="note">The dataset list did not load.</p>'; }
}

// ----- runs: benchmark runs by suite run, benchmark runs case by case, and the runs on uploaded data
const sbCols = (n) => `minmax(200px,1.5fr) repeat(${n}, minmax(var(--count-col-min, 150px),1fr)) 84px`;
const glCols = (n) => `minmax(200px,2.2fr) 56px repeat(${n}, var(--count-col, 128px)) 78px var(--started-col, 108px)`;
function scoreLine(r, set, measures, extra = '') {
  const note = [`${n0(r.cases)} cases`, r.repeat_runs ? `${n0(r.repeat_runs)} repeat runs left out` : '', r.unscored_runs ? `${n0(r.unscored_runs)} not scored` : ''].filter(Boolean).join(' · ');
  return `<li class="row sb" data-go="${esc(suiteHash(set, r))}" ${extra}><span class="main"><i class="sw ${apClass(r.approach.id)}"></i>${esc(rowName(r))}<div class="sub">${esc(note)}</div></span>${measures.map((m) => plainCell(m.what, val(m, r.kinds))).join('')}<span class="num">${usd(r.cost_per_run)}</span></li>`;
}
function rangeCell(m, blocks) {
  const vs = blocks.map((k) => shownOf(val(m, k))).filter(Boolean);
  if (!vs.length) return '<span class="rc none">—</span>';
  const ks = vs.map((v) => v.k), lo = Math.min(...ks), hi = Math.max(...ks), n = Math.max(...vs.map((v) => v.n));
  return `<span class="rc"><b>${lo === hi ? n0(lo) : `${n0(lo)} to ${n0(hi)}`} of ${n0(n)}</b><i>· range</i></span>`;
}
function suiteLine(r, g, set, measures, extra = '') {
  const name = `${rowName(r)} · ${modelName(r.model_id)}`;
  const note = [suiteLabel(g.suite_version), g.runs > g.cases && g.repeat_runs ? `${n0(g.runs)} case runs on ${n0(g.cases)} cases, ${n0(g.repeat_runs)} repeat runs left out` : '', g.unscored_runs ? `${n0(g.unscored_runs)} not scored` : ''].filter(Boolean).join(' · ');
  const text = [name, r.model_id, g.suite_version, set.name, g.eval_id, (r.config || {}).reasoning_effort].join(' ').toLowerCase();
  return `<li class="row" data-go="#/suite/${esc(g.eval_id)}" data-text="${esc(text)}" ${extra}><span class="main">${esc(name)}<div class="sub">${esc(note)}</div></span><span class="num">${n0(g.runs)}</span>${measures.map((m) => plainCell(m.what, val(m, g.kinds))).join('')}<span class="num hide-s">${usd(g.all.cost_per_run)}</span><span class="num dim hide-s">${esc(when(g.started))}</span></li>`;
}
const foldLine = (id, text, cols) => `<li class="row fold" data-act="fold" data-fold="${esc(id)}" aria-expanded="${memo.open.has(id)}"><span class="main">${esc(text)} <span class="fold-hint faint">${memo.open.has(id) ? 'Enter hides them' : 'Enter shows them'}</span></span>${cols || ''}</li>`;
// a row inside a folded line; the class that hides it is added once the screen is drawn
const foldAttr = (id) => `data-in="${esc(id)}" data-folded="${memo.open.has(id) ? '0' : '1'}"`;
function setBlock(set, only, withTitle, filterHtml = '') {
  const rowsIn = only ? set.rows.filter((r) => rowKey(r) === only) : set.rows;
  const blocks = rowsIn.map((r) => r.kinds);
  const measures = measuresWithData(TABLE_ORDER, blocks);
  const models = [...new Set(rowsIn.map((r) => r.model_id))];
  const head = `<span>Approach</span>${measures.map((m) => colHead(m)).join('')}<span class="num">Cost<br>per run</span>`;
  const board = models.map((id) => {
    const mine = rowsIn.filter((r) => r.model_id === id), named = mine.filter((r) => !isVariant(r)), vars = mine.filter(isVariant);
    const fid = `sb:${set.id}:${id}`;
    const fold = vars.length > 1 ? foldLine(fid, `${plural(vars.length, 'settings variant')} of the pipeline`, `${measures.map((m) => rangeCell(m, vars.map((r) => r.kinds))).join('')}<span class="num"></span>`) + vars.map((r) => scoreLine(r, set, measures, foldAttr(fid))).join('') : vars.map((r) => scoreLine(r, set, measures)).join('');
    return `<li class="row band" aria-hidden="true"><span>${esc(modelName(id))}</span></li>${named.map((r) => scoreLine(r, set, measures)).join('')}${fold}`;
  }).join('');
  const rowsHtml = models.map((id) => {
    const mine = rowsIn.filter((r) => r.model_id === id), named = mine.filter((r) => !isVariant(r)), vars = mine.filter(isVariant);
    const fid = `gl:${set.id}:${id}`;
    const all = (rs, extra = '') => rs.map((r) => r.groups.map((g) => suiteLine(r, g, set, measures, extra)).join('')).join('');
    return all(named) + (vars.length > 1 ? foldLine(fid, `${plural(vars.length, 'settings variant')} of the pipeline · ${modelName(id)}`) + all(vars, foldAttr(fid)) : all(vars));
  }).join('');
  const nSuite = rowsIn.reduce((a, r) => a + r.groups.length, 0);
  return (withTitle ? `<div class="section">${esc(set.name)}: ${esc(set.suites_present.join(', ') || 'suite not named')}</div>` : '')
    + (only ? list('1fr', '', `<li class="row" data-go="#/runs?view=suite&set=${esc(set.id)}"><span class="main">Showing one approach and model. Enter shows every suite run of ${esc(set.name)}.</span></li>`) : '')
    + `<div class="section">Scoreboard · ${esc(set.name)}</div>`
    + `<p class="note">One line per approach, counted over every case of ${esc(set.name)}. Each cell is a count and its share. False claims are counted over cases with a valid answer. Signals found are counted over the signals planted in those cases.</p>`
    + list(sbCols(measures.length), head, board, 'board')
    + (set.id === 'practice' && !only ? list('1fr', '', '<li class="row" data-go="#/runs?view=sweep"><span class="main">Settings sweep: how seven settings moved power and false claims<div class="sub">The pipeline’s settings variants on these cases, as three charts and a table.</div></span></li>') : '')
    + `<div class="section">${plural(nSuite, 'suite run')} · ${esc(set.name)}</div>`
    + '<p class="note">One line per suite run: one approach and one model, run over every case of one suite. Enter opens it.</p>'
    + filterHtml
    + list(glCols(measures.length), `<span>Approach, model and suite</span><span class="num">Case<br>runs</span>${measures.map((m) => colHead(m)).join('')}<span class="num hide-s">Cost<br>per run</span><span class="num hide-s">Started</span>`, rowsHtml, 'groups');
}
const RUNS_WHAT = {
  suite: 'Benchmark runs are a development view: they test the system on cases with a known answer. A suite run is one approach and one model, run over every case of one suite. This view shows the results per approach and one line per suite run.',
  cases: 'Benchmark runs are a development view: they test the system on cases with a known answer. A case run is one run on one case. This view lists every case run. Pick a value on any line to narrow the list.',
  sweep: 'A settings sweep runs the pipeline on the practice cases under many combinations of its seven settings, to see which settings move the results. These runs are exploratory. They did not change the registered design.',
  yours: 'The runs on datasets you uploaded. Uploaded data has no known answer, so these runs are not scored.',
};
// the two-level switch at the top of Runs, and one sentence saying what the view shows
function runsHead(viewName) {
  const top = viewName === 'yours' ? 'yours' : 'benchmark';
  return `<div class="filter">${seg([['benchmark', 'Benchmark runs'], ['yours', 'Your runs']], top, 'Which runs', 'top')}${top === 'benchmark' ? seg([['suite', 'By suite run'], ['cases', 'Every case run'], ['sweep', 'Settings sweep']], viewName, 'How the benchmark runs are shown', 'bench') : ''}</div><p class="note what">${esc(RUNS_WHAT[viewName])}</p>`;
}
async function runsScreen(query) {
  const token = current.token;
  let viewName = query.get('view');
  // a link from before the views existed: one with a filter of the case list opens the case list
  if (!viewName) viewName = FACETS.some(([f]) => f !== 'set' && query.get(f)) ? 'cases' : (memo.runsView || 'suite');
  if (!RUNS_WHAT[viewName]) viewName = 'suite';
  memo.runsView = viewName; memo.runsHash = location.hash; memo.viewHash[viewName] = location.hash;
  if (viewName !== 'yours') memo.benchView = viewName;
  setShell({ menu: 'runs', title: 'Runs', subtitle: 'Benchmark runs, which test the system on cases with a known answer, and your runs, on data you uploaded.', crumbs: [['Runs', '#/runs'], [viewName === 'yours' ? 'Your runs' : 'Benchmark runs']] });
  view().innerHTML = `${runsHead(viewName)}<p class="dim">Loading the runs<span class="cursor" aria-hidden="true"></span></p>`;
  if (viewName === 'suite') return suiteView(query, token);
  if (viewName === 'cases') return casesView(query, token);
  if (viewName === 'sweep') return sweepView(token);
  return yoursView(token);
}
async function suiteView(query, token) {
  let b;
  try { b = await bench(); } catch (e) { return fail(e, 'the suite runs'); }
  if (token !== current.token) return;
  setCounts({ runs: b.totals.run_folders });
  const have = b.sets.filter((s) => s.rows.length);
  if (!have.length) { view().innerHTML = `${runsHead('suite')}<div class="callout"><h3>No suite run yet</h3><p class="dim">Suite runs appear once runs on test cases are on this server.</p></div>`; return arm(); }
  let setId = query.get('set') || memo.groupSet || have[0].id;
  if (setId !== 'all' && !have.some((s) => s.id === setId)) setId = have[0].id;
  memo.groupSet = setId;
  const only = setId === 'all' ? null : query.get('row');
  const shown = have.filter((s) => setId === 'all' || s.id === setId);
  const items = have.map((s) => [s.id, s.name, s.groups]).concat([['all', 'All', b.totals.groups]]);
  view().innerHTML = runsHead('suite')
    + `<div class="filter">${seg(items, setId, 'Which set of cases', 'set')}</div>`
    + benchToggles()
    // the filter field sits above the first list of suite runs
    + shown.map((s, i) => setBlock(s, only, setId === 'all', i === 0 ? `<div class="filter"><input id="filter" type="text" value="${esc(memo.filter.get('groups') || '')}" placeholder="Filter the suite runs: model, approach, suite, id" aria-label="Filter the suite runs" data-key="groups"><span class="dim" id="filter-count"></span></div>` : '')).join('');
  $$('#view [data-folded="1"]').forEach((x) => x.classList.add('folded'));
  armFilter(); arm();
}

// ----- settings sweep: one parallel-coordinates chart per result, for the pipeline's settings variants on the practice cases
// The layout constants of a sweep chart, in the units of its viewBox. Line widths, opacities and colours are in console2.css
// (.sweep-card and .sweep), and the colour scale is the CSS variable --sweep-scale, which each look can set.
const SWEEP = {
  W: 1200, H: 430,                           // viewBox
  top: 58, bottom: 26, left: 78, right: 104, // margins around the plot
  bandLow: 0.73, bandHigh: 0.27,             // centre of the first and of the last level's band, as a share of the plot height
  bandFull: 0.30, bandSample: 0.12,          // height of a level's band when every variant is drawn, and in the sample
  nullAt: 0.5, nullBand: 0.06,               // the thin band for "not recorded"
  titleUp: 26,                               // the axis title sits this far above the plot
  labelLeft: 10,                             // a level's label ends this far left of its axis
  barGap: 12, barWidth: 10, barRadius: 3,    // the colour bar beside the result axis
  tickGap: 8,                                // the result's tick labels start this far right of the colour bar
  sample: 7,                                 // lines drawn in the sample; a model with one more than this or fewer is drawn whole
};
const SWEEP_SCALE_FALLBACK = ['#6d5cf5', '#a855f7', '#d946ef', '#f472b6', '#fb923c', '#fde047'];
// the colour scale of the look, low to high: the stops in --sweep-scale
function sweepStops() {
  let raw = '';
  try { raw = getComputedStyle(document.body).getPropertyValue('--sweep-scale') || ''; } catch (e) { /* no styles: use the fallback */ }
  const stops = raw.split(',').map((x) => x.trim()).filter((x) => /^#[0-9a-f]{6}$/i.test(x));
  return stops.length >= 2 ? stops : SWEEP_SCALE_FALLBACK;
}
function scaleColour(stops, t) {
  const x = Math.max(0, Math.min(1, t)) * (stops.length - 1), i = Math.min(stops.length - 2, Math.floor(x)), f = x - i;
  const ch = (hex, k) => parseInt(hex.slice(1 + 2 * k, 3 + 2 * k), 16);
  return `rgb(${[0, 1, 2].map((k) => Math.round(ch(stops[i], k) + (ch(stops[i + 1], k) - ch(stops[i], k)) * f)).join(',')})`;
}
// result key in the file, the count and the total it rests on, and the unit of that total
const SWEEP_METRICS = [
  { key: 'power', k: 'found_k', n: 'found_n', unit: 'real signals', word: 'power' },
  { key: 'false_positive_rate', k: 'nothing_k', n: 'nothing_n', unit: 'nothing-to-find cases', word: 'false positive rate' },
  { key: 'decoy_false_claim_rate', k: 'decoy_k', n: 'decoy_n', unit: 'decoy cases', word: 'false claims on decoy cases' },
];
const sweepRate = (a, m) => (a.counts && a.counts[m.n] ? a.counts[m.k] / a.counts[m.n] : null);
const sweepLevel = (s, value) => { const l = s.levels.find((x) => x.value === value); return l ? l.label : 'not recorded'; };
const sweepSettings = (sw, a) => sw.settings.map((s) => `${s.label} ${sweepLevel(s, a.settings[s.key])}`).join(' · ');
function sweepReadout(sw, a, m) {
  const k = a.counts[m.k], n = a.counts[m.n];
  return `${a.arm}: ${sweepSettings(sw, a)}. ${m.word[0].toUpperCase()}${m.word.slice(1)} ${kof(k, n)}${n ? ` (${pct(k / n)}, 95% interval ${pct(wilson(k, n)[0])} to ${pct(wilson(k, n)[1])})` : ''}.`;
}
// the variants of one model ranked by one result, lowest first; ties go by the variant's name, so the order is fixed
const sweepRanked = (arms, m) => arms.map((a, j) => j).filter((j) => sweepRate(arms[j], m) != null).sort((p, q) => sweepRate(arms[p], m) - sweepRate(arms[q], m) || String(arms[p].arm).localeCompare(String(arms[q].arm)));
// the sample a chart draws: the lowest result, the highest, and the rest at even steps of rank between them
function sweepSample(arms, m) {
  const ranked = sweepRanked(arms, m);
  if (ranked.length <= SWEEP.sample + 1) return new Set(ranked);
  const out = new Set();
  for (let i = 0; i < SWEEP.sample; i += 1) out.add(ranked[Math.round((i * (ranked.length - 1)) / (SWEEP.sample - 1))]);
  return out;
}
function sweepChart(sw, arms, m, drawn, full) {
  const C = SWEEP, h = C.H - C.top - C.bottom, S = sw.settings, n = S.length, gap = (C.W - C.left - C.right) / n, X = (i) => C.left + i * gap;
  const stops = sweepStops();
  const vals = arms.map((a) => sweepRate(a, m));
  // the result axis covers every variant of the model, so it is the same in the sample and in the full view
  const peak = Math.max(0, ...vals.filter((v) => v != null)), top = peak <= 0.1 ? 0.1 : Math.ceil(peak * 10 - 1e-9) / 10, step = top <= 0.1 ? 0.02 : 0.1;
  const yv = (v) => C.top + h * (1 - v / top);
  // a setting axis: one band per level, the first level low and the last level high, and a thin band for "not recorded"
  const bandH = full ? C.bandFull : C.bandSample;
  const bandOf = (s, value) => {
    const i = s.levels.findIndex((x) => x.value === value);
    if (i < 0) return { key: 'none', mid: C.top + h * C.nullAt, tall: h * C.nullBand, label: 'not recorded' };
    return { key: String(i), mid: C.top + h * (C.bandLow + ((C.bandHigh - C.bandLow) * i) / Math.max(1, s.levels.length - 1)), tall: h * bandH, label: s.levels[i].label };
  };
  const order = sweepRanked(arms, m).filter((j) => drawn.has(j));          // lowest result first
  // within a band the lines are spread evenly from its top to its bottom in the order of the result, highest at the top.
  // The order is worked out for each axis and band from the variants that sit in it, so a bundle becomes one ordered ribbon.
  const yAt = S.map((s) => {
    const inBand = new Map(), out = new Map();
    for (const j of order) { const b = bandOf(s, arms[j].settings[s.key] ?? null); if (!inBand.has(b.key)) inBand.set(b.key, { b, js: [] }); inBand.get(b.key).js.push(j); }
    for (const { b, js } of inBand.values()) js.slice().reverse().forEach((j, r) => out.set(j, b.mid - b.tall / 2 + (b.tall * (r + 0.5)) / js.length));
    return out;
  });
  const f1 = (v) => v.toFixed(1);
  const path = (j) => {
    const pts = S.map((s, i) => [X(i), yAt[i].get(j)]).concat([[X(n), yv(vals[j])]]);
    // a cubic curve between neighbouring axes, with both control points at the horizontal midpoint, so it leaves and arrives level
    return pts.map(([x, y], i) => (i === 0 ? `M${f1(x)},${f1(y)}` : `C${f1((pts[i - 1][0] + x) / 2)},${f1(pts[i - 1][1])} ${f1((pts[i - 1][0] + x) / 2)},${f1(y)} ${f1(x)},${f1(y)}`)).join(' ');
  };
  const curves = order.map((j) => {
    const a = arms[j], d = path(j), tip = `${a.arm}: ${m.word} ${kof(a.counts[m.k], a.counts[m.n])} (${pct(vals[j])})`;
    return `<g class="sw-v" data-arm="${esc(a.arm)}" style="color:${scaleColour(stops, vals[j] / top)}"><title>${esc(tip)}</title><path class="sw-hit" d="${d}"/><path class="sw-line" d="${d}"/></g>`;
  }).join('');
  let lines = '', labels = '';
  S.forEach((s, i) => {
    const x = X(i), bands = s.levels.map((l) => bandOf(s, l.value));
    if (arms.some((a) => bandOf(s, a.settings[s.key] ?? null).key === 'none')) bands.push(bandOf(s, null));
    lines += `<line class="sw-axis" x1="${x}" x2="${x}" y1="${C.top}" y2="${C.top + h}"/>` + bands.map((b) => `<line class="sw-band" x1="${x}" x2="${x}" y1="${f1(b.mid - b.tall / 2)}" y2="${f1(b.mid + b.tall / 2)}"/>`).join('');
    labels += `<text class="sw-title" x="${x}" y="${C.top - C.titleUp}" text-anchor="middle">${esc(s.label)}</text>` + bands.map((b) => `<text class="sw-tick" x="${x - 6}" y="${f1(b.mid < C.top + h / 2 - 1 ? b.mid - b.tall / 2 - 9 : b.mid + b.tall / 2 + 18)}" text-anchor="end">${esc(b.label)}</text>`).join('');
  });
  const xr = X(n), gid = `sw-grad-${m.key}`, ticks = [];
  for (let v = 0; v <= top + 1e-9; v += step) ticks.push(Math.round(v * 100) / 100);
  lines += `<line class="sw-axis" x1="${xr}" x2="${xr}" y1="${C.top}" y2="${C.top + h}"/>` + ticks.map((v) => `<line class="sw-axis" x1="${xr}" x2="${xr + C.barGap}" y1="${f1(yv(v))}" y2="${f1(yv(v))}"/>`).join('');
  const bar = `<defs><linearGradient id="${gid}" x1="0" y1="1" x2="0" y2="0">${stops.map((c, i) => `<stop offset="${(100 * i / (stops.length - 1)).toFixed(1)}%" stop-color="${c}"/>`).join('')}</linearGradient></defs><rect class="sw-bar" x="${xr + C.barGap}" y="${C.top}" width="${C.barWidth}" height="${h}" rx="${C.barRadius}" fill="url(#${gid})"/>`;
  labels += `<text class="sw-title" x="${xr}" y="${C.top - C.titleUp}" text-anchor="middle">${esc(sw.metrics[m.key].label)}</text>` + ticks.map((v) => `<text class="sw-tick sw-num" x="${xr + C.barGap + C.barWidth + C.tickGap}" y="${f1(yv(v) + 4)}" text-anchor="start">${pct(v)}</text>`).join('');
  // axes first, then the curves, then every label on top with a halo in the card's colour, so no curve crosses a word
  return `<svg class="sweep ${full ? 'full' : 'sample'}" tabindex="0" viewBox="0 0 ${C.W} ${C.H}" role="group" aria-label="${esc(`${sw.metrics[m.key].label}: ${plural(order.length, 'settings variant')}, each drawn as one line across the seven settings to its result`)}">${lines}${bar}${curves}${labels}</svg>`;
}
// light one variant in every chart that draws it, and fill the readout under each chart
function sweepHot(arm) {
  const box = $('#sweep'), st = memo.sweep;
  if (!box || !st || !st.sw) return;
  const arms = st.sw.models[st.model].arms, a = arm ? arms.find((x) => x.arm === arm) : null;
  $$('svg.sweep', box).forEach((svg) => {
    let hit = false;
    $$('.sw-v', svg).forEach((g) => { const on = !!a && g.dataset.arm === arm; g.classList.toggle('hot', on); hit = hit || on; });
    svg.classList.toggle('dim', hit);
  });
  SWEEP_METRICS.forEach((m) => { const el = $(`#sweep-read-${m.key}`); if (el) el.textContent = a ? sweepReadout(st.sw, a, m) : 'Point at a line, or move to a line of the table below, to read its settings and its count.'; });
}
const NUMBER_WORD = ['Zero', 'One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight', 'Nine', 'Ten'];
function drawSweep() {
  const box = $('#sweep'), st = memo.sweep;
  if (!box || !st) return;
  if (!st.sw) { box.innerHTML = `<p class="note">${esc(st.error || 'Loading the settings sweep.')}</p>`; return; }
  const sw = st.sw, ids = Object.keys(sw.models).sort((a, b) => (/haiku/.test(b) - /haiku/.test(a)) || a.localeCompare(b));
  if (!ids.includes(st.model)) st.model = ids[0];
  const model = sw.models[st.model], arms = model.arms, N = arms.length;
  const small = N <= SWEEP.sample + 1, full = small || st.all;
  const hand = arms.filter((a) => !a.in_screen).length;
  const missing = sw.settings.map((s) => [s, arms.filter((a) => (a.settings[s.key] ?? null) === null).length]).filter(([, c]) => c);
  const what = hand === N ? `These are ${plural(N, 'variant')} run by hand.` : `${n0(N - hand)} of the ${n0(N)} variants are from the screen and ${n0(hand)} were run by hand.`;
  const gaps = missing.map(([s, c]) => `The ${s.label.toLowerCase()} was not recorded for ${n0(c)} of ${n0(N)}.`).join(' ');
  const chosen = small ? `All ${n0(N)} variants are drawn.` : full ? `All ${n0(N)} variants. The sample of ${SWEEP.sample} is one press away.` : `${NUMBER_WORD[SWEEP.sample] || SWEEP.sample} of ${n0(N)} variants, taken at even steps from the lowest result to the highest. The full set is one press away.`;
  const per = (m) => { const ns = [...new Set(arms.map((a) => a.counts[m.n]))]; return ns.length === 1 ? `${n0(ns[0])} ${m.unit}` : `${n0(Math.min(...ns))} to ${n0(Math.max(...ns))} ${m.unit}`; };
  // each chart draws its own sample: the variants are ranked by that chart's result
  const samples = new Map(SWEEP_METRICS.map((m) => [m.key, sweepSample(arms, m)]));
  const everyone = new Set(arms.map((a, j) => j));
  const charts = SWEEP_METRICS.map((m) => {
    const zero = arms.filter((a) => a.counts[m.k] === 0).length, ns = [...new Set(arms.map((a) => a.counts[m.n]))], of = ns.length === 1 ? ` 0 of ${n0(ns[0])}` : ' a count of 0';
    const flat = m.key === 'false_positive_rate' && zero >= N - 2 ? ` ${zero === N ? 'Every variant has' : `${n0(zero)} of ${n0(N)} variants have`}${of}, so this chart is ${zero === N ? 'flat' : 'nearly flat'}.` : '';
    return `<figure class="sweep-card"><figcaption><span class="sw-name">${esc(sw.metrics[m.key].label)}</span><span class="sw-about">${esc(sw.metrics[m.key].about)}</span></figcaption>${sweepChart(sw, arms, m, full ? everyone : samples.get(m.key), full)}<p class="sweep-read" id="sweep-read-${m.key}" aria-live="polite"></p></figure>`
      + `<p class="fig-key">Each line is one settings variant, drawn across its seven settings to its result. Within a level the lines are stacked in the order of the result. The colour is the result, on the scale at the right. Each rate rests on ${esc(per(m))} per variant.${esc(flat)}</p>`;
  }).join('');
  // every variant as a table, so the keyboard can reach each one: moving over a row lights its curve where it is drawn
  const sort = SWEEP_METRICS.find((m) => m.key === st.sort) || SWEEP_METRICS[0], better = sw.metrics[sort.key].better === 'lower' ? 1 : -1;
  const sorted = arms.map((a, j) => [a, j]).sort(([a], [b]) => better * ((sweepRate(a, sort) ?? 9) - (sweepRate(b, sort) ?? 9)) || String(a.arm).localeCompare(String(b.arm)));
  const cell = (a, j, m) => `<span class="num" title="${esc(rateTitle(sw.metrics[m.key].label, a.counts[m.k], a.counts[m.n], null))}${!small && samples.get(m.key).has(j) ? ' Drawn in the sample of this chart.' : ''}">${!small && samples.get(m.key).has(j) ? '<i class="in-sample" aria-label="drawn in the sample">●</i>' : ''}${esc(kof(a.counts[m.k], a.counts[m.n]))}</span>`;
  const tableRows = sorted.map(([a, j]) => `<li class="row" data-arm="${esc(a.arm)}"><span class="main mono">${esc(a.arm)}</span><span class="main dim">${esc(sw.settings.map((s) => sweepLevel(s, a.settings[s.key])).join(' · '))}</span>${SWEEP_METRICS.map((m) => cell(a, j, m)).join('')}<span class="num">${usd(a.cost_per_run)}</span></li>`).join('');
  box.innerHTML = `<div class="filter">${seg(ids.map((id) => [id, sw.models[id].name, sw.models[id].arms.length]), st.model, 'Which model', 'sweepModel')}${small ? '' : seg([['sample', `Sample of ${SWEEP.sample}`], ['all', `All ${n0(N)}`]], full ? 'all' : 'sample', 'How many variants are drawn', 'sweepShow')}</div>`
    + `<p class="note">${esc(chosen)} ${esc(what)} ${esc(gaps)}</p>`
    + `<div class="section">Three results · ${esc(model.name)}</div>`
    + '<p class="note">One chart per result. A line runs from a variant’s seven settings on the left to its result on the right. Enter on a chart goes to the table.</p>'
    + charts
    + `<div class="section">${plural(N, 'variant')} · ${esc(model.name)}</div>`
    + `<p class="note">Every variant, one per line. Moving over a line lights its curve in each chart that draws it.${small ? '' : ' A dot beside a count marks a variant drawn in the sample of that chart.'}</p>`
    + `<div class="filter">${seg(SWEEP_METRICS.map((m) => [m.key, `Sort by ${m.word}`]), sort.key, 'How the table is sorted', 'sweepSort')}</div>`
    + list('minmax(120px,0.8fr) minmax(300px,3fr) 104px 104px 104px 90px', `<span>Variant</span><span>${esc(sw.settings.map((s) => s.label).join(' · '))}</span><span class="num">Power</span><span class="num">False pos.</span><span class="num">Decoy false</span><span class="num">Cost per run</span>`, tableRows, 'sweep-table')
    + `<p class="note">${esc(sw.about || '')}</p>`;
  sweepHot(null);
}
async function loadSweep(token) {
  if (!memo.sweep) { memo.sweep = { model: null, sort: 'power', sw: null, error: null, all: false }; try { memo.sweep.all = sessionStorage.getItem('ha-console2-sweep-all') === '1'; } catch (e) { /* storage is blocked: start on the sample */ } }
  const st = memo.sweep;
  // the cursor starts on the model switch, the first control of the view itself
  const start = () => $('#sweep .seg[data-name="sweepModel"] button[aria-pressed="true"]');
  drawSweep(); arm(start());
  if (!st.sw) {
    try { st.sw = await api('/static/data/sweep.json'); st.error = null; } catch (e) { st.error = 'The settings sweep file is not on this server.'; }
    if (token !== current.token || !$('#sweep')) return;
    drawSweep(); arm(start());
  }
  const box = $('#sweep');
  // pointing at a curve lights the same variant in every chart that draws it
  const on = (e) => { const g = e.target.closest ? e.target.closest('.sw-v') : null; if (g) sweepHot(g.dataset.arm); };
  const offNow = (e) => { if (e.target.closest && e.target.closest('.sw-v')) { const r = cursor(); sweepHot(r && r.dataset.arm ? r.dataset.arm : null); } };
  if (!box.dataset.armed) { box.dataset.armed = '1'; box.addEventListener('mouseover', on); box.addEventListener('mouseout', offNow); }
}
// the Settings sweep view of Runs: the model switch, the three charts and the table
async function sweepView(token) {
  view().innerHTML = `${runsHead('sweep')}<div id="sweep"></div>`;
  await loadSweep(token);
}

// the result of one suite run in plain sentences, for the state the switches show
function suiteSentence(g) {
  const k = g.kinds, out = [], aft = SHOW.after;
  const f = (s) => (aft ? s.false_after : s.false_before), d = (s) => (aft ? s.found_after : s.found_before);
  if (aft && !g.all.after_known) return 'The re-test is not on record for every case of this suite run.';
  if (k.nothing) out.push(k.nothing.valid ? `On ${plural(k.nothing.valid, 'nothing-to-find case')} it made a false claim on ${n0(f(k.nothing))}.` : 'No nothing-to-find case got a valid answer.');
  if (k.one_signal && k.one_signal.signals) out.push(`It found ${kof(d(k.one_signal), k.one_signal.signals)} single real signals.`);
  if (k.decoy && k.decoy.valid) out.push(`On ${plural(k.decoy.valid, 'decoy case')} it made a false claim on ${n0(f(k.decoy))} and found ${kof(d(k.decoy), k.decoy.signals)} real signals.`);
  if (k.two_signals && k.two_signals.valid) out.push(`On ${plural(k.two_signals.valid, 'two-signal case')} it made a false claim on ${n0(f(k.two_signals))} and found ${kof(d(k.two_signals), k.two_signals.signals)} signals.`);
  return (aft && out.length ? 'After the re-test: ' : '') + out.join(' ');
}
// the first scored run of a case is the one counted; a later one is a repeat run
function repeatRuns(cases) {
  const seen = new Set(), repeat = new Set();
  [...(cases || [])].filter((c) => c.scored).sort((x, y) => String(x.started || '').localeCompare(String(y.started || '')) || String(x.run_id).localeCompare(String(y.run_id))).forEach((c) => { if (seen.has(c.case_id)) repeat.add(c.run_id); else seen.add(c.case_id); });
  return repeat;
}
async function suite(id) {
  const token = current.token;
  const back = memo.viewHash.suite || '#/runs?view=suite';
  setShell({ menu: 'runs', title: 'Suite run', crumbs: [['Runs', '#/runs'], ['Benchmark runs', back], [id]] });
  loading('the suite run');
  let b, g;
  try { [b, g] = await Promise.all([bench(), api(`/evaluation/${encodeURIComponent(id)}`)]); } catch (e) { return fail(e, e.status === 404 ? `suite run ${id}: no suite run has that id` : 'this suite run'); }
  if (token !== current.token) return;
  const k = g.key || {}, hit = b.byEval.get(id);
  const name = hit ? rowName(hit.row) : approachName(k.harness_level, k.brief_framing);
  const title = `${name} · ${modelName(k.model_id)} · ${suiteLabel(k.suite_version)}`;
  setShell({ menu: 'runs', title, subtitle: `A suite run: one approach and one model over every case of one suite. ${plural(g.n_runs, 'case run')} on ${plural(g.n_distinct_cases, 'case')}${hit && hit.group.repeat_runs ? `. ${plural(hit.group.repeat_runs, 'repeat run')} left out of the counts` : ''}${g.n_unscored ? `. ${n0(g.n_unscored)} not scored` : ''}.`, crumbs: [['Runs', '#/runs'], ['Benchmark runs', back], [`${hit ? hit.row.approach.name : name} · ${modelName(k.model_id)} · ${k.suite_version || 'suite not named'}`]] });
  (g.cases || []).forEach((c) => memo.groupOfRun.set(c.run_id, id));
  const repeat = repeatRuns(g.cases);
  let top = '<div class="callout"><h3>This suite run is left out of the benchmark</h3><p class="dim">It was run with a stand-in model, so it has no counts here. Its case runs are listed below.</p></div>';
  if (hit) {
    const me = hit.group, a = me.all, ap = hit.row.approach.id;
    // the benchmark for its set and model: every named approach, with this one in full colour
    const beside = hit.set.rows.filter((r) => r.model_id === hit.row.model_id && r.scored_runs && (!isVariant(r) || r === hit.row));
    const tiers = Object.entries(me.tiers);
    const fig = tiers.length ? list(figCols(2, 250), `<span>Tier</span>${['Cases with a false claim', 'Real signals found'].map((t) => `<span class="pc-head"><b>${t}</b><span class="bc-axis">${axis(FOUND_SCALE.ticks, 1)}</span></span>`).join('')}`,
      tiers.map(([t, s]) => `<li class="row fig" data-act="tier" data-tier="${esc(t)}" aria-label="Tier ${esc(t)}"><span class="main">${esc(tierWord(t))}<div class="sub">${n0(s.cases)} cases${s.valid < s.cases ? ` · ${n0(s.cases - s.valid)} with no valid answer` : ''}</div></span>${barCell(`Tier ${t}, cases with a false claim`, { k: s.false_before, n: s.valid, after: s.after_known ? s.false_after : null, cases: s.cases }, FOUND_SCALE, ap)}${s.signals ? barCell(`Tier ${t}, real signals found`, { k: s.found_before, n: s.signals, after: s.after_known ? s.found_after : null, cases: s.cases }, FOUND_SCALE, ap) : '<span class="bc none"><i>no signal planted</i></span>'}</li>`).join(''), 'figure') : '<p class="note">No case run in this suite run has been scored.</p>';
    top = benchToggles()
      + `<p class="lead">${esc(suiteSentence(me) || 'No case run in this suite run has been scored.')}</p>`
      + (beside.length > 1 ? `<div class="section">Beside the other approaches · ${esc(hit.set.name)} · ${esc(modelName(hit.row.model_id))}</div><p class="note">Each bar is one approach, counted over every case of ${esc(hit.set.name)}. This suite run’s approach is in full colour and the others are faded. Enter on a line opens that approach.</p>${setBars(hit.set, beside, { mark: rowKey(hit.row) })}` : '')
      + `<div class="section">This suite run, tier by tier · ${esc(k.suite_version || 'suite not named')}</div><p class="note">One line per tier of ${esc(suiteLabel(k.suite_version))}. Both panels run from 0 to 100%. Enter on a tier filters the case runs below to it.</p>${fig}`
      + `<div class="stats"><div class="stat"><div class="k">Cases counted</div><div class="v">${n0(me.cases)}</div><div class="n">${n0(a.valid)} with a valid answer</div></div><div class="stat"><div class="k">Case runs</div><div class="v">${n0(me.runs)}</div><div class="n">${me.repeat_runs ? `${n0(me.repeat_runs)} repeat runs, left out` : 'one per case'}</div></div><div class="stat"><div class="k">Cost per case run</div><div class="v">${usd(a.cost_per_run)}</div><div class="n">${usd(me.cost_usd)} for the suite run</div></div><div class="stat"><div class="k">Time per case run</div><div class="v">${secs(a.seconds_per_run)}</div><div class="n">mean of the counted runs</div></div></div>`;
  }
  const cols = 'minmax(120px,1fr) minmax(150px,1.1fr) minmax(190px,1.5fr) 64px 64px 70px 64px 76px';
  const order = [...(g.cases || [])].sort((x, y) => (repeat.has(x.run_id) - repeat.has(y.run_id)) || ((x.tier ?? 99) - (y.tier ?? 99)) || String(x.case_id).localeCompare(String(y.case_id)));
  const runRows = order.map((c) => {
    const v = runVerdict(c), rep = repeat.has(c.run_id);
    const text = [c.case_id, c.run_id, `tier${c.tier}`, v.text, v.key, c.status, rep ? 'repeat' : ''].join(' ').toLowerCase();
    return `<li class="row" data-go="#/run/${esc(c.run_id)}" data-text="${esc(text)}"><span class="main mono">${esc(c.case_id)}</span><span class="main dim">${esc(tierWord(c.tier))}</span><span class="main">${tag(v.text, v.cls)}${rep ? ` ${tag('repeat run')}` : ''}</span><span class="num">${c.scored || c.n_claims != null ? n0(c.n_claims) : '—'}</span><span class="num ${c.false_claims ? 'bad' : ''}">${c.scored ? n0(c.false_claims) : '—'}</span><span class="num">${c.planted ? `${n0(c.detections)} of ${n0(c.planted)}` : '—'}</span><span class="num hide-s">${secs(c.wall_seconds)}</span><span class="num hide-s">${usd(c.cost_usd)}</span></li>`;
  }).join('');
  const cfg = (hit && hit.row.config) || {}, hp = cfg.harness_params || {};
  const settings = `<details class="step"><summary><span class="step-name">Settings and ids</span><span class="step-sum">prompts, answer format, suite build, suite run id</span></summary><div class="step-body"><dl class="kv"><dt>Approach</dt><dd>${esc(name)}</dd><dt>Reasoning effort</dt><dd>${esc(k.reasoning_effort || '—')}</dd><dt>Prompts and settings</dt><dd>${esc(k.prompt_version || '—')}</dd><dt>Answer format</dt><dd>${esc(k.schema_version || '—')}</dd>${Object.entries(hp).map(([a, v]) => `<dt>${esc(a)}</dt><dd>${esc(v)}</dd>`).join('')}<dt>Suite</dt><dd>${esc(k.suite_version || '—')}</dd><dt>Suite build</dt><dd>${esc(k.suite_build_id || '—')}</dd><dt>Suite run id</dt><dd>${esc(g.eval_id)}</dd></dl></div></details>`;
  view().innerHTML = top
    + `<div class="section">${plural(order.length, 'case run')} in this suite run</div><p class="note">One line per case run. The verdict shown is the run’s own result, before the re-test. Enter opens the case run.</p>`
    + filterBar(`group:${id}`, 'Filter the case runs: a case id, "tier4", "false", "missed", "invalid", "repeat"')
    + list(cols, '<span>Case</span><span>Tier</span><span>What happened</span><span class="num">Claims</span><span class="num">False</span><span class="num">Found</span><span class="num hide-s">Time</span><span class="num hide-s">Cost</span>', runRows)
    + settings;
  armFilter(); arm();
}

// ----- case runs
const FACETS = [['set', 'Suite'], ['model', 'Model'], ['approach', 'Approach'], ['tier', 'Tier'], ['verdict', 'What happened']];
const APPROACH_LABEL = { free_agent: 'Free agent', free_agent_rules: 'Free agent with rules', free_agent_other: 'Free agent, other brief', pipeline_full: 'Pipeline, full', pipeline_counting: 'Pipeline, counting only', pipeline_variant: 'Pipeline, settings variant', pipeline: 'Pipeline', other: 'Other' };
const VERDICT_LABEL = { false: 'false claim', missed: 'missed a signal', correct: 'correct', invalid: 'no valid answer', unscored: 'not scored' };
const SHORT_TIER = { 0: 'nothing to find', 1: 'strong signal', 2: 'medium signal', 3: 'weak signal', 4: 'signal plus decoy', 5: 'two signals, strong', 6: 'two signals, medium' };
// the facet values of every real run, built once per load of /runs
function runIndex(rs, b) {
  if (memo.runIndex && memo.runIndex.src === rs && memo.runIndex.b === b) return memo.runIndex;
  // a record of the test counter has no files: it is the count of a pipeline run that is already in the list
  const real = rs.filter((r) => r.has_files);
  const all = real.map((r) => {
    const hit = b && r.eval_id ? b.byEval.get(r.eval_id) : null;
    const user = String(r.case_id || '').startsWith('u-');
    const set = user ? 'uploaded' : hit ? hit.set.id : ((b && r.suite_version && b.setOfSuite.get(r.suite_version)) || {}).id || 'other';
    const approach = hit ? hit.row.approach.id.split(':')[0] : r.harness_level === 'd' ? 'pipeline' : r.harness_level === 'a' ? (!r.brief_framing || r.brief_framing === 'neutral' ? 'free_agent' : r.brief_framing === 'disciplined' ? 'free_agent_rules' : 'free_agent_other') : 'other';
    const v = runVerdict(r);
    return { r, v, name: hit ? rowName(hit.row) : approachName(r.harness_level, r.brief_framing), f: { set, model: r.model_id || 'unknown', approach, tier: r.tier == null ? 'none' : String(r.tier), verdict: v.key }, text: `${r.run_id} ${r.case_id}`.toLowerCase() };
  });
  // benchmark runs are on test cases; your runs are on uploaded datasets
  const items = all.filter((it) => it.f.set !== 'uploaded'), yours = all.filter((it) => it.f.set === 'uploaded');
  const setNames = new Map((b ? b.sets : []).map((s) => [s.id, s.name]).concat([['other', 'Other suites']]));
  const order = { set: [...setNames.keys()], model: [...new Set((b ? b.sets.flatMap((s) => s.models) : []))], approach: Object.keys(APPROACH_LABEL), tier: ['0', '1', '2', '3', '4', '5', '6', 'none'], verdict: Object.keys(VERDICT_LABEL) };
  const label = { set: (v) => setNames.get(v) || v, model: (v) => modelName(v), approach: (v) => APPROACH_LABEL[v] || v, tier: (v) => (v === 'none' ? 'no tier' : `${v} · ${SHORT_TIER[v] || ''}`), verdict: (v) => VERDICT_LABEL[v] || v };
  memo.runIndex = { src: rs, b, items, yours, order, label };
  return memo.runIndex;
}
async function casesView(query, token) {
  let rs, b;
  try { [rs, b] = await Promise.all([api('/runs'), bench().catch(() => null)]); } catch (e) { return fail(e, 'the case runs'); }
  if (token !== current.token) return;
  const ix = runIndex(rs, b);
  setCounts({ runs: ix.items.length + ix.yours.length });
  const active = Object.fromEntries(FACETS.map(([f]) => [f, query.get(f)]).filter(([, v]) => v));
  const hashFor = (f, v) => { const q = new URLSearchParams(Object.entries({ view: 'cases', ...active, [f]: active[f] === v ? '' : v }).filter(([, x]) => x)); return `#/runs?${q.toString()}`; };
  const cols = 'minmax(170px,1.5fr) minmax(160px,1.4fr) minmax(110px,1fr) minmax(150px,1.3fr) 64px 60px 70px var(--started-col, 116px)';
  const draw = (words) => {
    const ws = words.trim().toLowerCase().split(/\s+/).filter(Boolean);
    const textOk = (it) => ws.every((w) => it.text.includes(w));
    const pass = (it, skip) => FACETS.every(([f]) => f === skip || !active[f] || it.f[f] === active[f]);
    const hits = ix.items.filter((it) => pass(it) && textOk(it));
    // each chip counts the case runs it would leave, given the other choices
    $('#facets').innerHTML = FACETS.map(([f, title]) => {
      const counts = new Map();
      for (const it of ix.items) if (pass(it, f) && textOk(it)) counts.set(it.f[f], (counts.get(it.f[f]) || 0) + 1);
      const values = ix.order[f].filter((v) => counts.has(v) || active[f] === v).concat([...counts.keys()].filter((v) => !ix.order[f].includes(v)));
      return `<div class="facet"><span class="facet-name">${esc(title)}</span>${values.map((v) => `<button type="button" class="chip" data-facet="${esc(f)}" data-value="${esc(v)}" data-hash="${esc(hashFor(f, v))}" aria-pressed="${active[f] === v}">${esc(ix.label[f](v))}<span class="chip-n">${n0(counts.get(v) || 0)}</span></button>`).join('')}</div>`;
    }).join('');
    const shown = hits.slice(0, 300);
    $('#runs-list').innerHTML = shown.length ? list(cols, '<span>Case and run</span><span>Approach and model</span><span>Tier</span><span>What happened</span><span class="num">Claims</span><span class="num">False</span><span class="num">Found</span><span class="num hide-s">Started</span>', shown.map(({ r, v, name }) => {
      const pl = r.planted ?? ({ 1: 1, 2: 1, 3: 1, 4: 1, 5: 2, 6: 2 }[r.tier] || 0);
      return `<li class="row" data-go="#/run/${esc(r.run_id)}"><span class="main mono">${esc(r.case_id || '—')}<div class="sub">${esc(r.run_id)}</div></span><span class="main">${esc(name)}<div class="sub">${esc(modelName(r.model_id))} · ${esc(suiteLabel(r.suite_version))}</div></span><span class="main dim">${esc(r.tier == null ? '—' : `${r.tier} · ${SHORT_TIER[r.tier] || ''}`)}</span><span class="main">${tag(v.text, v.cls)}</span><span class="num">${n0(r.n_claims)}</span><span class="num ${r.false_claims ? 'bad' : ''}">${r.scored ? n0(r.false_claims) : '—'}</span><span class="num">${r.scored && pl ? `${n0(r.detections)} of ${n0(pl)}` : '—'}</span><span class="num dim hide-s">${esc(when(r.started))}</span></li>`;
    }).join(''), 'case-runs') : '<div class="callout"><h3>No case run matches</h3><p class="dim">Clear a filter above, or clear the search box.</p></div>';
    $('#filter-count').textContent = `${n0(hits.length)} of ${n0(ix.items.length)} case runs${hits.length > 300 ? ', first 300 shown' : ''}`;
    arm();
  };
  view().innerHTML = `${runsHead('cases')}<div class="facets" id="facets"></div><div class="filter"><input id="filter" type="text" value="${esc(memo.filter.get('runs') || '')}" placeholder="Find a case id or a run id" aria-label="Find a case id or a run id" data-key="runs"><span class="dim" id="filter-count"></span>${Object.keys(active).length ? '<a class="btn ghost small" href="#/runs?view=cases">Clear the filters</a>' : ''}</div><div id="runs-list"></div><p class="note">The verdict on each line is the run’s own result, before the re-test. Records of the test counter are left out: each one is the count of a pipeline run that is already in this list.</p>`;
  const f = $('#filter');
  f.oninput = () => { memo.filter.set('runs', f.value); draw(f.value); };
  draw(f.value);
}
async function yoursView(token) {
  let rs, b;
  try { [rs, b] = await Promise.all([api('/runs'), bench().catch(() => null)]); } catch (e) { return fail(e, 'your runs'); }
  if (token !== current.token) return;
  const ix = runIndex(rs, b), mine = ix.yours;
  const body = mine.map(({ r, name }) => `<li class="row" data-go="#/run/${esc(r.run_id)}"><span class="main mono">${esc(r.run_id)}</span><span class="main">${esc(r.case_id || '—')}</span><span class="main dim">${esc(name)} · ${esc(modelName(r.model_id))}</span><span class="num">${n0(r.n_claims)}</span><span>${statusTag(r.status)}</span><span class="num dim hide-s">${esc(when(r.started))}</span></li>`).join('');
  view().innerHTML = runsHead('yours')
    + (mine.length ? list('minmax(180px,1.4fr) minmax(130px,1fr) minmax(200px,1.5fr) 80px 110px 130px', '<span>Run</span><span>Dataset</span><span>Approach and model</span><span class="num">Claims</span><span>Status</span><span class="num hide-s">Started</span>', body) : '<p class="note">No run on an uploaded dataset is on this server yet.</p>')
    + list('1fr', '', '<li class="row" data-go="#/data"><span class="main">Go to Your data, where each dataset shows its test count and its bar</span></li>');
  arm();
}

// ----- one run
// the suite run id of a case run, computed as the server does: the first 12 hex digits of a hash of its key fields
async function evalIdOf(r) {
  if (!r || !globalThis.crypto || !crypto.subtle) return null;
  const canon = ['suite_build_id', 'model_id', 'harness_level', 'brief_framing', 'reasoning_effort', 'prompt_version', 'schema_version'].map((f) => String(r[f] || '')).join('|');
  try { const d = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(canon)); return `e-${[...new Uint8Array(d)].slice(0, 6).map((x) => x.toString(16).padStart(2, '0')).join('')}`; } catch (e) { return null; }
}
const dirSign = (d) => (d === 'negative' ? -1 : 1);
const OUTCOME = { detection: ['found a real signal', 'ok'], false_claim: ['false claim', 'bad'], miss: ['missed a real signal', 'warn'], correct_silence: ['correctly left alone', ''] };
const outcomeTag = (c) => { if (c.claimed && c.wrong_sign) return tag('real signal, claimed in the wrong direction', 'warn'); const [text, cls] = OUTCOME[c.outcome] || [c.outcome || '—', '']; return tag(text, cls); };
// what the re-test did to one variable. A claim it removed was still made by the run, so it is never "left alone".
function afterTag(c) {
  if (c.outcome_after_holdout == null) return '<span class="faint">no re-test</span>';
  if (c.claimed && c.outcome === 'false_claim') return c.outcome_after_holdout === 'false_claim' ? tag('false claim, kept after the re-test', 'bad') : tag('false claim, removed by the re-test', 'info');
  if (c.claimed && c.outcome === 'detection') return c.outcome_after_holdout === 'detection' ? tag('real signal, kept after the re-test', 'ok') : tag('real signal, dropped by the re-test', 'warn');
  const [text, cls] = OUTCOME[c.outcome_after_holdout] || [c.outcome_after_holdout, ''];
  return tag(text, cls);
}
function verdictBlock(d) {
  const r = d.run || {}, o = d.outcome, claims = (d.claim && d.claim.claims) || [];
  if (['failed', 'timeout', 'interrupted'].includes(r.status) || r.claim_valid === false || (o && o.valid_claim === false)) {
    return `<div class="callout bad"><h3>This run gave no valid answer</h3><p class="dim">${esc(r.error || r.claim_error || 'It stopped before it wrote a claim file.')}</p>${o ? `<p class="dim">The case is tier ${esc(o.tier)}: ${esc(TIER[o.tier] || '')}. The run counts as a case with no valid answer and is left out of the rates.</p>` : ''}</div>`;
  }
  if (r.status && r.status !== 'done') return `<div class="callout"><h3>This run has not finished</h3><p class="dim">Its status is ${esc(r.status)}.</p></div>`;
  if (!o) {
    const user = String(r.case_id || '').startsWith('u-');
    return `<div class="callout"><h3>${claims.length ? `It reported ${plural(claims.length, 'claim')}: ${esc(claims.map((c) => c.variable).join(', '))}` : 'It reported nothing'}. No known answer to check against.</h3><p class="dim">${user ? 'This run is on uploaded data. Only test-suite cases have a known answer.' : 'The scorer has not compared this run with the known answer.'}</p></div>`;
  }
  const per = o.per_candidate || [], planted = per.filter((c) => c.planted).length, fc = o.false_claims || 0, det = o.detections || 0;
  const cls = fc ? 'bad' : planted && det < planted ? 'warn' : 'ok';
  const first = fc ? `${plural(fc, 'false claim')}.` : 'No false claim.';
  const second = !planted ? 'This case had nothing to find.' : det >= planted ? (planted === 1 ? 'It found the real signal.' : `It found all ${planted} real signals.`) : planted === 1 ? 'It missed the real signal.' : `It found ${det} of ${planted} real signals.`;
  let after = '';
  if (o.false_claims_after_holdout != null) {
    const removed = per.filter((c) => c.claimed && c.outcome === 'false_claim' && c.outcome_after_holdout !== 'false_claim').map((c) => c.variable);
    const dropped = per.filter((c) => c.claimed && c.outcome === 'detection' && c.outcome_after_holdout !== 'detection').map((c) => c.variable);
    after = `After the re-test on unseen months: ${plural(o.false_claims_after_holdout, 'false claim')}${planted ? (planted === 1 ? (o.detections_after_holdout ? ', the real signal is kept' : ', the real signal is no longer counted as found') : `, ${kof(o.detections_after_holdout, planted)} real signals kept`) : ''}.`
      + (removed.length ? ` Removed by the re-test: ${removed.join(', ')}.` : '') + (dropped.length ? ` Dropped by the re-test: ${dropped.join(', ')}.` : '');
  }
  return `<div class="callout ${cls}"><h3>${esc(first)} ${esc(second)}</h3><p class="dim">Tier ${esc(o.tier)}: ${esc(TIER[o.tier] || '')}. ${esc(after)}</p></div>`;
}
// each variable's t-statistic against the bar, in the run and on the unseen months, on one scale
function tFigure(d, st) {
  const r = d.run || {}, o = d.outcome, claims = (d.claim && d.claim.claims) || [];
  const dirOf = new Map(claims.map((c) => [c.variable, c.direction]));
  const per = new Map(((o && o.per_candidate) || []).map((c) => [c.variable, c]));
  const s3 = st && st['03_results.json'];
  const inRun = new Map();
  let runBar = null, barNote = '';
  if (s3 && Array.isArray(s3.results)) {
    // a pipeline: every tested variable, in the direction it stated; either direction counts when the rule is two-sided
    const two = s3.direction_rule === 'two_sided';
    for (const x of s3.results) for (const y of ((x.result && x.result.results) || [])) if (y.signed_t != null && !inRun.has(y.variable)) inRun.set(y.variable, two ? Math.abs(y.signed_t) : y.signed_t);
    runBar = s3.hurdle; barNote = `${fix2(runBar)} in the run, for ${plural(s3.looks_so_far, 'counted test')}`;
  } else {
    // a free agent: only its claims were recomputed by the scorer, against the bar for a single test
    for (const c of per.values()) if (c.claimed && c.recomputed_t != null) { inRun.set(c.variable, c.recomputed_t * dirSign(dirOf.get(c.variable))); if (c.hurdle_applied != null) runBar = c.hurdle_applied; }
    if (runBar != null) barNote = `${fix2(runBar)} in the run, the bar for one test, since a free agent's tests are not counted`;
  }
  const unseen = new Map();
  for (const c of per.values()) if (c.claimed && c.holdout_t != null) unseen.set(c.variable, c.holdout_t * dirSign(dirOf.get(c.variable)));
  const vars = [...new Set([...inRun.keys(), ...unseen.keys()])].sort((a, b) => Number(String(a).replace(/\D/g, '')) - Number(String(b).replace(/\D/g, '')) || String(a).localeCompare(String(b)));
  if (!vars.length) return '';
  const all = [...inRun.values(), ...unseen.values(), runBar || 0, (o && o.holdout_hurdle) || 0];
  const lo = Math.max(-4, Math.min(0, Math.floor(Math.min(...all)))), hi = Math.min(8, Math.max(4, Math.ceil(Math.max(...all) + 0.5)));
  const ticks = []; for (let t = lo; t <= hi; t += (hi - lo > 8 ? 2 : 1)) ticks.push(t);
  const ax = `<span class="axis" aria-hidden="true">${ticks.map((t) => `<i style="left:${(100 * (t - lo) / (hi - lo)).toFixed(2)}%">${t}</i>`).join('')}</span>`;
  const cell = (t, bar, claimed, okText, noText, pass) => (t == null ? `<span class="pc none"><span class="pc-plot">${tStrip(null, bar, lo, hi, { ticks })}</span><span class="pc-n"><i>no test on record</i></span></span>`
    : `<span class="pc" title="${esc(`t ${tnum(t)} against a bar of ${fix2(bar)}`)}"><span class="pc-plot">${tStrip(t, bar, lo, hi, { filled: claimed, ticks })}</span><span class="pc-n"><b>${tnum(t)}</b><i>${pass ? okText : noText}</i></span></span>`);
  const body = vars.map((v) => {
    const c = per.get(v) || {}, claimed = dirOf.has(v) || !!c.claimed, t1 = inRun.has(v) ? inRun.get(v) : null, t2 = unseen.has(v) ? unseen.get(v) : null;
    return `<li class="row fig flat"><span class="main"><b>${esc(v)}</b>${c.planted ? ` ${tag('real predictor', 'info')}` : ''}${claimed ? ` ${tag('claimed')}` : ''}</span>${cell(t1, runBar, claimed, 'above the bar', 'below the bar', runBar != null && t1 > runBar)}${claimed ? cell(t2, o && o.holdout_hurdle, true, 'passes the re-test', 'fails the re-test', c.passes_holdout != null ? c.passes_holdout : (o && t2 > o.holdout_hurdle)) : `<span class="pc none"><span class="pc-plot">${tStrip(null, o && o.holdout_hurdle, lo, hi, { ticks })}</span><span class="pc-n"><i>not claimed</i></span></span>`}</li>`;
  }).join('');
  const head = `<span>Variable</span>${['In the run', 'On the unseen months'].map((t) => `<span class="pc-head"><b>${t}: t-statistic</b><span class="pc"><span class="pc-plot">${ax}</span><span class="pc-n"></span></span></span>`).join('')}`;
  return `<div class="section">Each variable against the bar</div>${list(figCols(2, 250), head, body, 'figure')}`
    + `<p class="fig-key"><svg width="150" height="14" aria-hidden="true" focusable="false"><line class="bar" x1="20" x2="20" y1="0" y2="14"/><circle class="dot" cx="60" cy="7" r="4.5"/><circle class="dot hollow" cx="100" cy="7" r="4.5"/></svg>The upright line is the bar: ${esc(barNote || 'not on record in the run')}${o && o.holdout_hurdle != null ? `, and ${fix2(o.holdout_hurdle)} on the unseen months, one-sided` : ''}. A filled dot is a variable the run claimed. Every value is in the direction that was tested or claimed. An arrow at an edge is a value beyond the scale.</p>`;
}
function answerCheck(d) {
  const o = d.outcome;
  if (!o || !(o.per_candidate || []).length) return '';
  const dirOf = new Map(((d.claim && d.claim.claims) || []).map((c) => [c.variable, c.direction]));
  const shown = o.per_candidate.filter((c) => c.planted || c.claimed), rest = o.per_candidate.length - shown.length;
  const hm = o.holdout_months;
  const body = shown.map((c) => { const s = dirSign(dirOf.get(c.variable)); return `<tr><td><b>${esc(c.variable)}</b></td><td>${c.planted ? tag('yes', 'info') : '<span class="faint">no</span>'}</td><td>${c.claimed ? esc(dirOf.get(c.variable) || 'yes') : '<span class="faint">no</span>'}</td><td>${outcomeTag(c)}</td><td class="num">${tnum(c.reported_t)}</td><td class="num">${c.recomputed_t == null ? '—' : tnum(c.recomputed_t * s)}</td><td class="num">${c.hurdle_applied == null ? '—' : fix2(c.hurdle_applied)}</td><td class="num">${c.holdout_t == null ? '—' : tnum(c.holdout_t * s)}</td><td>${afterTag(c)}</td></tr>`; }).join('');
  return `<div class="section">Answer check, variable by variable</div>`
    + (shown.length ? table([['Variable'], ['Real predictor'], ['Claimed'], ['Verdict'], ['t the run reported', 'num'], ['t recomputed', 'num'], ['Scorer’s bar', 'num'], ['t on unseen months', 'num'], ['After the re-test']], body) : '')
    + `<p class="note">${shown.length ? '' : 'No variable was real and none was claimed. '}${rest ? `${plural(rest, 'other variable')} ${rest === 1 ? 'was' : 'were'} neither real nor claimed. ` : ''}The recomputed and unseen-month values are in the claimed direction. The re-test bar is ${esc(o.holdout_hurdle ?? '—')}, one-sided${hm ? `, on ${esc(ym(hm[0]))} to ${esc(ym(hm[1]))}` : ''}.</p>`;
}
function testsTable(tests) {
  if (!tests || !tests.length) return '';
  const body = tests.map((t, i) => {
    const res = (t.result && t.result.results) || [], repeat = !!t.repeat_of, rejected = t.status === 'rejected';
    return `<tr><td>${esc(t.test_index ?? i + 1)}</td><td>${esc(((t.spec && t.spec.variables) || []).join(', '))}</td><td>${esc((t.spec && t.spec.direction) || '—')}</td><td class="num">${esc(res.map((x) => tnum(x.signed_t)).join(', ') || '—')}</td><td>${tag(rejected ? 'rejected' : repeat ? 'repeat, free' : 'counted', rejected ? 'bad' : repeat ? '' : 'info')}</td><td class="num">${esc(t.family_seq ?? '—')}</td><td class="num">${t.result && t.result.hurdle != null ? fix2(t.result.hurdle) : '—'}</td><td class="dim">${esc(when(t.created))}</td></tr>`;
  }).join('');
  return table([['#'], ['Variables'], ['Direction stated'], ['t in that direction', 'num'], ['Counted?'], ['Count after', 'num'], ['Bar after', 'num'], ['When']], body);
}
function overviewTab(d, st, gid) {
  const r = d.run || d.table || {}, o = d.outcome, claims = (d.claim && d.claim.claims) || [];
  const cost = r.usage && r.usage.cost_usd, cnt = r.counts || {}, free = r.harness_level === 'a';
  if (!d.run) {
    // a record in the tests table with no run folder: the count of a pipeline run, kept under its own id
    return `<div class="callout"><h3>This is a record of the test counter</h3><p class="dim">It holds the tests one pipeline run sent through the counter. It has no transcript, no claim and no score. The case run itself is listed under Runs, on case ${esc(r.case_id || '—')}.</p></div>`
      + `<div class="section">Tests in the order they were counted</div>${testsTable(d.tests) || '<p class="note">No test is on record under this id.</p>'}`
      + list('1fr', '', `<li class="row" data-go="#/runs?view=cases"><span class="main">Go to the case runs</span></li>`);
  }
  const hit = gid && B ? B.byEval.get(gid) : null;
  const stats = [['Status', statusTag(r.status)], ['Approach', esc(hit ? hit.row.approach.name : approachName(r.harness_level, r.brief_framing)) + (hit && hit.row.variant ? `<div class="n">${esc(hit.row.variant)}</div>` : '')], ['Model', esc(modelName(r.model_id))], ['Case', esc(r.case_id || '—') + (o ? `<div class="n">tier ${esc(o.tier)}: ${esc(TIER[o.tier] || '')}</div>` : '')], ['Time', secs(r.wall_seconds)], ['Model cost', usd(cost)],
    ['Tests counted', free ? '<span class="faint">none on record</span><div class="n">a free agent’s tests are not counted</div>' : `${n0(r.looks_counted ?? (o ? o.looks_counted : cnt.tests))}${r.hurdle_applied != null ? `<div class="n">added by this run · count after it ${n0(r.looks_so_far)} · bar ${fix2(r.hurdle_applied)}</div>` : ''}`],
    free ? ['Commands run', n0(cnt.commands)] : ['Model calls', n0(cnt.model_calls)]];
  const claimTable = claims.length
    ? table([['Variable'], ['Direction'], ['t it reported', 'num'], ['Test'], ['Reason given']], claims.map((c) => `<tr><td><b>${esc(c.variable)}</b></td><td>${esc(c.direction || '—')}</td><td class="num">${tnum(c.t_stat)}</td><td class="dim">${esc(c.test ? `${c.test.kind || ''} ${c.test.n_groups ? `· ${c.test.n_groups} groups` : ''}` : '—')}</td><td class="wrap dim">${esc(c.rationale || '')}</td></tr>`).join(''))
    : `<div class="callout"><h3>${d.claim ? 'It reported nothing' : 'No claim on file'}</h3><p class="dim">${d.claim ? 'The run concluded that no candidate predicts returns.' : 'This run left no claim file.'}</p></div>`;
  const counterId = r.test_interface_run_id && r.test_interface_run_id !== d.run_id ? r.test_interface_run_id : null;
  const tests = counterId ? `<div class="section">Tests in the order they were counted</div><div id="run-tests" data-counter="${esc(counterId)}"><p class="dim">Loading the counted tests<span class="cursor" aria-hidden="true"></span></p></div>` : (d.tests || []).length ? `<div class="section">Tests in the order they were counted</div>${testsTable(d.tests)}` : '';
  return verdictBlock(d) + '<div id="run-context"></div>' + tFigure(d, st) + answerCheck(d)
    + `<div class="section">What it reported</div>${claimTable}`
    + `<div class="section">The run</div><div class="stats">${stats.map(([k, v]) => `<div class="stat"><div class="k">${esc(k)}</div><div class="v sm">${v}</div></div>`).join('')}</div>`
    + tests
    + (gid ? list('1fr', '', `<li class="row" data-go="#/suite/${esc(gid)}"><span class="main">Open its suite run${hit ? `: ${esc(rowName(hit.row))} · ${esc(modelName(hit.row.model_id))} · ${esc(suiteLabel(hit.group.suite_version))}` : ''}</span></li>`) : '')
    + `<div class="section">Run record</div><div class="box"><dl class="kv"><dt>Run id</dt><dd>${esc(d.run_id)}</dd><dt>Started</dt><dd>${esc(when(r.started))}</dd><dt>Reasoning effort</dt><dd>${esc(r.reasoning_effort || '—')}</dd><dt>Code</dt><dd>${esc(short(r.code_commit, 12))}</dd>${counterId ? `<dt>Counter id</dt><dd>${esc(counterId)}</dd>` : ''}</dl></div>`;
}
const raw = (obj) => `<details class="raw"><summary>Show the saved file</summary><pre>${esc(JSON.stringify(obj, null, 2))}</pre></details>`;
const table = (head, body) => `<div class="scroll-x"><table><thead><tr>${head.map((h) => `<th class="${h[1] || ''}">${esc(h[0])}</th>`).join('')}</tr></thead><tbody>${body}</tbody></table></div>`;
const SKIP_WORDS = { 'net_of_claims is off': 'the overlap check is off in this run’s settings' };
const skipWords = (s) => SKIP_WORDS[s] || s;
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
    const res = (s.results || []).flatMap((x) => ((x.result && x.result.results) || []).map((y) => ({ ...y, status: x.status, repeat: !!(x.result && x.result.repeat_of) })));
    const two = s.direction_rule === 'two_sided', bar = Number(s.hurdle);
    const dirs = new Map((s.directions || []).map((x) => [x.variable, x]));
    sum = `${n0(s.looks_so_far)} tests counted · bar ${fix2(s.hurdle)}`;
    // the pipeline's own rule: with stated directions only a result in the stated direction can clear the bar
    const verdict = (y) => { const t = y.signed_t ?? y.t_stat; if (t == null || Number.isNaN(bar)) return tag('no result'); if ((two ? Math.abs(t) : t) > bar) return tag('above the bar', 'ok'); if (!two && -t > bar) return tag('beyond the bar, wrong direction', 'warn'); return tag('below the bar'); };
    body = table([['Variable'], ['Direction stated'], ['t in that direction', 'num'], ['Months', 'num'], ['Against the bar']], res.map((y) => `<tr><td><b>${esc(y.variable)}</b></td><td>${esc((dirs.get(y.variable) || {}).stated || '—')}</td><td class="num">${tnum(y.signed_t ?? y.t_stat)}</td><td class="num">${n0(y.n_months)}</td><td>${verdict(y)}${y.repeat ? ` ${tag('repeat, count unchanged')}` : ''}</td></tr>`).join(''))
      + `<p class="note">${two ? 'In this run a result counts in either direction, so its size is compared with the bar.' : 'In this run a result counts only in the direction stated beforehand, so the signed value is compared with the bar.'} The bar is for ${n0(s.looks_so_far)} tests.</p>`;
  } else if (file === '04_audit.json') {
    const v = (s.output && s.output.verdicts) || [];
    sum = s.skipped_reason ? `skipped: ${skipWords(s.skipped_reason)}` : `${(s.kept || []).length} kept, ${(s.rejected || []).length} rejected`;
    body = (v.length ? table([['Variable'], ['Verdict'], ['Reason']], v.map((x) => `<tr><td><b>${esc(x.variable)}</b></td><td>${tag(x.verdict, x.verdict === 'keep' ? 'ok' : 'bad')}</td><td class="wrap dim">${esc(x.reason || '')}</td></tr>`).join('')) : '<p class="note">Nothing was above the bar, so there was nothing to audit.</p>') + ((s.ignored_verdicts || []).length ? `<p class="note warn">Software ignored ${s.ignored_verdicts.length} verdict(s) on variables below the bar.</p>` : '');
  } else if (file === '05_robustness.json') {
    const dcs = s.decisions || [];
    sum = s.skipped_reason ? `skipped: ${skipWords(s.skipped_reason)}` : `${(s.survivors || []).length} of ${dcs.length} survive`;
    body = dcs.length ? table([['Variable'], ['First result', 'num'], ['Checks run', 'num'], ['Check results'], ['Outcome']], dcs.map((x) => `<tr><td><b>${esc(x.variable)}</b></td><td class="num">${tnum(x.signed_t)}</td><td class="num">${n0(x.checks_run)}</td><td class="dim">${esc((x.check_signed_t || []).map((t) => tnum(t)).join(', ') || '—')}</td><td>${tag(x.survives_robustness ? 'survives' : 'dropped: sign flipped', x.survives_robustness ? 'ok' : 'bad')}</td></tr>`).join('')) : '<p class="note">No claim reached this step.</p>';
  } else if (file === '06_conditional.json') {
    const dcs = s.decisions || [];
    const nClaimed = (s.claimed || dcs.filter((x) => x.claimed)).length;
    sum = `${n0(nClaimed)} claimed · final bar ${s.final_hurdle != null ? fix2(s.final_hurdle) : '—'}${s.skipped_reason ? ` · ${skipWords(s.skipped_reason)}` : ''}`;
    body = (s.skipped_reason ? `<p class="note">The overlap check did not run: ${esc(skipWords(s.skipped_reason))}.</p>` : '')
      + (dcs.length ? table([['Variable'], ['Result', 'num'], ['Re-tested net of'], ['Net result'], ['Outcome']], dcs.map((x) => `<tr><td><b>${esc(x.variable)}</b></td><td class="num">${tnum(x.signed_t)}</td><td>${esc((x.net_of || []).join(', ') || '—')}</td><td class="dim">${esc((x.net_signed_t || []).map((t) => tnum(t)).join(', ') || '—')}</td><td>${tag(x.claimed ? 'claimed' : x.passes_final_hurdle === false ? `below the final bar ${s.final_hurdle != null ? fix2(s.final_hurdle) : ''}` : 'dropped', x.claimed ? 'ok' : 'bad')}${x.dropped_reason ? `<div class="dim wrap">${esc(x.dropped_reason)}</div>` : ''}</td></tr>`).join('')) : '<p class="note">No claim reached this step.</p>');
  } else if (file === '00_params.json') {
    const p = s.harness_params || {};
    sum = 'the settings this run used';
    body = `<dl class="kv">${Object.entries(p).map(([k, v]) => `<dt>${esc(k)}</dt><dd>${esc(v)}</dd>`).join('')}</dl>`;
  } else if (file === '00_prompts.json') { sum = 'the exact instructions each step was given'; }
  return `<details class="step"${open ? ' open' : ''}><summary><span class="step-no">${esc(no)}</span><span class="step-name">${esc(name)}</span>${s && s.model_called != null ? tag(s.model_called ? 'model' : 'code', s.model_called ? 'warn' : 'info') : ''}${s && s.attempts > 1 ? tag(`${s.attempts} attempts`) : ''}<span class="step-sum">${esc(sum)}</span></summary><div class="step-body">${body}${raw(s)}</div></details>`;
}
function stepsTab(d, st) {
  const r = d.run || d.table || {};
  const files = st ? Object.keys(st).sort() : [];
  if (!files.length) return `<div class="callout"><h3>${r.harness_level === 'a' ? 'A free agent has no fixed steps' : 'No step files for this run'}</h3><p class="dim">${r.harness_level === 'a' ? 'It decides for itself what to do. The Transcript tab shows every command it ran.' : 'Step files are written by pipeline runs. See the Transcript tab.'}</p></div>`;
  const order = files.filter((f) => !f.startsWith('00_')).concat(files.filter((f) => f.startsWith('00_')));
  return '<p class="note">The pipeline runs these steps in order. Each one reads only what the step before it saved. Move to a step and press Enter to open or close it.</p>' + order.map((f) => stepBlock(f, st[f] || {}, false)).join('');
}
async function transcriptTab(id, query) {
  const ev = query.get('event');
  // asked beside the transcript, and not waited for long: the line below is an extra
  const indexed = Promise.race([runIndexed(id), new Promise((done) => { setTimeout(() => done(null), 1500); })]);
  let a;
  try { a = await api(`/runs/${encodeURIComponent(id)}/activity${ev ? `?event=${encodeURIComponent(ev)}` : ''}`); } catch (e) { return `<div class="callout"><h3>No transcript for this run</h3><p class="dim">${esc(e.message)}</p></div>`; }
  if (!a.events.length) return '<div class="callout"><h3>No events recorded</h3></div>';
  const rowsHtml = a.events.map((e) => {
    const t = eventText(e), open = ev && String(e.index) === String(ev);
    return `<li class="row event${open ? ' open' : ''}" data-act="toggle" data-event="${esc(e.index)}" aria-expanded="${open}"><span class="num dim">${esc(e.index)}</span><span class="dim hide-s">${esc(clock(e.time))}</span><span>${tag(String(e.kind || '').replace(/^Harness/, '').replace(/Event$/, ''), /Action|Role/.test(e.kind) ? 'warn' : /Observation|Decision/.test(e.kind) ? 'info' : '')}</span><span class="main"><span class="ev-line">${esc(t.line)}</span><div class="ev-text"${open ? '' : ' hidden'}>${esc(t.full)}</div></span></li>`;
  }).join('');
  const askLine = (await indexed) === true ? `<p class="ask-run"><a href="${esc(searchHash({ run: id }))}">Ask a question about this run</a><span class="dim">Its transcript is in the search index.</span></p>` : '';
  return `${askLine}<p class="note">${n0(a.total)} events, in order${a.truncated ? ' (the list is cut short)' : ''}. Press Enter on a line to read it in full.</p>` + list('44px 80px 150px 1fr', '<span class="num">#</span><span class="hide-s">Time</span><span>Kind</span><span>What happened</span>', rowsHtml);
}
function filesTab(id, d) {
  const f = d.run ? [['Everything about this run, as one file', `/runs/${id}/export`], ['The full transcript, line by line', `/runs/${id}/transcript`], ['The step files', `/runs/${id}/stages`], ['The run record', `/runs/${id}`]] : [['The record', `/runs/${id}`]];
  return '<p class="note">These open in a new tab as raw files.</p>' + list('1fr', '', f.map(([t, h]) => `<li class="row" data-href="${esc(h)}"><span class="main">${esc(t)} <span class="faint">${esc(h)} ↗</span></span></li>`).join(''));
}
// the trail of a case run: Home / Runs / Benchmark runs / its suite run / the case run. A run on uploaded data sits under Your runs.
function runCrumbs(id, gid, user) {
  if (user) return [['Runs', '#/runs'], ['Your runs', memo.viewHash.yours || '#/runs?view=yours'], [id]];
  const bench = ['Benchmark runs', memo.viewHash[memo.benchView || 'suite'] || '#/runs'];
  if (gid) { const hit = B ? B.byEval.get(gid) : null; return [['Runs', '#/runs'], bench, [hit ? `${hit.row.approach.name} · ${modelName(hit.row.model_id)} · ${hit.group.suite_version || 'suite not named'}` : gid, `#/suite/${gid}`], [id]]; }
  return [['Runs', '#/runs'], bench, [id]];
}
const KIND_WORD = { nothing: 'nothing-to-find', one_signal: 'one-signal', decoy: 'decoy', two_signals: 'two-signal' };
// one line under the verdict that places a case run in the counts of its approach, and opens its suite run
async function fillContext(id, d, gid, token) {
  const o = d.outcome, hit = B ? B.byEval.get(gid) : null;
  if (!o || !hit) return;
  const kind = (B.kinds.find((k) => k.tiers.includes(o.tier)) || {}).id, s = kind ? hit.row.kinds[kind] : null;
  if (!s) return;
  // a later run of a case that was already run is a repeat run: it is in no count
  const g = await api(`/evaluation/${encodeURIComponent(gid)}`).catch(() => null);
  const box = $('#run-context');
  if (token !== current.token || !box) return;
  const who = `${hit.row.approach.name} with ${modelName(hit.row.model_id)} on ${hit.set.name}`, cases = `${n0(s.valid)} ${KIND_WORD[kind]} cases`;
  // "One of 11 cases", or "The only case" when it stands alone
  const oneOf = (n) => (n === 1 ? 'The only case' : `One of ${n0(n)} cases`);
  let text;
  if (g && repeatRuns(g.cases).has(id)) text = `A repeat run: this case was run before, so this run is left out of the counts for ${who}.`;
  else if (o.valid_claim === false) text = `${oneOf(s.cases - s.valid)} with no valid answer among ${n0(s.cases)} ${KIND_WORD[kind]} cases for ${who}.`;
  else if (o.false_claims > 0) text = `${oneOf(s.false_before)} with a false claim in ${cases} for ${who}.`;
  else text = `${oneOf(s.valid - s.false_before)} with no false claim in ${cases} for ${who}.`;
  if (s.signals && o.valid_claim !== false) text += ` In those cases ${kof(s.found_before, s.signals)} real signals were found.`;
  box.innerHTML = list('1fr', '', `<li class="row" data-go="#/suite/${esc(gid)}"><span class="main">${esc(text)} <span class="faint">Enter opens the suite run.</span></span></li>`);
  arm();
}
async function run(id, tabIn, query, token) {
  const tab = OLD_TABS[tabIn] || tabIn;
  const active = RUN_TABS.some(([k]) => k === tab) ? tab : 'overview';
  let gid = memo.groupOfRun.get(id) || null;
  const shell = (d) => {
    const r = (d && (d.run || d.table)) || {}, counter = d && !d.run;
    const hit = gid && B ? B.byEval.get(gid) : null;
    setShell({ menu: 'runs', title: counter ? `Counter record ${id}` : id, subtitle: d ? `${hit ? hit.row.approach.name : approachName(r.harness_level, r.brief_framing)} · ${counter ? 'no run files' : modelName(r.model_id)} · case ${r.case_id || '—'}` : '', crumbs: runCrumbs(id, gid, String(r.case_id || '').startsWith('u-')), tabs: { items: counter ? [RUN_TABS[0], RUN_TABS[3]] : RUN_TABS, active, hash: (t) => `#/run/${id}/${t}` } });
  };
  shell(null); loading('the run');
  let d;
  try { d = await api(`/runs/${encodeURIComponent(id)}`); } catch (e) { return fail(e, e.status === 404 ? `run ${id}: no run has that id` : 'this run'); }
  if (token !== current.token) return;
  const r = d.run || {};
  if (d.run && !String(r.case_id || '').startsWith('u-')) {
    await bench().catch(() => null);
    if (!gid) { gid = await evalIdOf(r); if (gid && B && !B.byEval.has(gid)) gid = null; if (gid) memo.groupOfRun.set(id, gid); }
  }
  if (token !== current.token) return;
  shell(d);
  let html = '';
  const stages = async () => (d.run && r.harness_level !== 'a' ? api(`/runs/${encodeURIComponent(id)}/stages`).catch(() => null) : null);
  if (active === 'overview') html = overviewTab(d, await stages(), gid);
  else if (active === 'steps') html = stepsTab(d, await stages());
  else if (active === 'transcript') html = d.run ? await transcriptTab(id, query) : '<div class="callout"><h3>A counter record has no transcript</h3></div>';
  else html = filesTab(id, d);
  if (token !== current.token) return;
  view().innerHTML = html;
  arm();
  const ev = query.get('event');
  if (active === 'transcript' && ev) { const evRow = rows().find((x) => x.dataset.event === ev); if (evRow) cursorTo(evRow); }
  if (active === 'overview' && gid) fillContext(id, d, gid, token);
  // the run's counted tests sit in the tests table under the id it used at the counter
  const box = $('#run-tests');
  if (box) {
    api(`/runs/${encodeURIComponent(id)}/tests`).then((c) => { if (token === current.token && $('#run-tests')) $('#run-tests').innerHTML = testsTable(c.tests) || '<p class="note">No counted test is on record for this run on this server.</p>'; })
      .catch(() => { if (token === current.token && $('#run-tests')) $('#run-tests').innerHTML = '<p class="note">The counted tests of this run are not on this server.</p>'; });
  }
}

// ----- your data
async function data() {
  const token = current.token;
  setShell({ menu: 'data', title: 'Your data', subtitle: 'Datasets uploaded for research. Every test on a dataset is counted, across runs and re-uploads, and the bar rises with the count.', crumbs: [['Your data']] });
  loading('your datasets');
  let ds;
  try { ds = await api('/datasets', { fresh: true }); } catch (e) { return fail(e, 'your datasets'); }
  if (token !== current.token) return;
  setCounts({ data: ds.length });
  const hist = await Promise.all(ds.slice(0, 30).map((d) => api(`/datasets/${d.dataset_hash}/history`, { fresh: true }).catch(() => null)));
  if (token !== current.token) return;
  const cols = 'minmax(140px,1fr) 120px 110px 150px 130px minmax(160px,1.3fr) 120px';
  const body = `<li class="row act" data-go="#/upload"><span class="main">Upload a dataset<div class="sub">One CSV: a row per firm and month, your candidate variables, and the return of the following month.</div></span></li>`
    + ds.map((d, i) => { const p = d.prepare_manifest || {}, rws = p.rows || {}, sp = p.split || {}, h = hist[i]; return `<li class="row" data-go="#/dataset/${esc(d.dataset_hash)}"><span class="main">${esc(d.case_id || short(d.dataset_hash))}</span><span class="num">${h ? n0(h.count_now) : '—'}</span><span class="num">${h ? (h.count_now ? fix2(h.bar_now) : '—') : '—'}</span><span class="num">${h ? fix2(h.bar_next) : '—'}</span><span class="num hide-s">${n0(rws.train)} + ${n0(rws.holdout)} sealed</span><span class="main dim hide-s">${sp.train ? `${esc(ym(sp.train[0]))} to ${esc(ym(sp.train[1]))}, sealed from ${esc(ym((sp.holdout || [])[0]))}` : 'not prepared yet'}</span><span class="num dim hide-s">${esc(when(d.uploaded_at))}</span></li>`; }).join('');
  view().innerHTML = list(cols, '<span>Dataset</span><span class="num">Tests counted</span><span class="num">Bar now</span><span class="num">Bar for the next test</span><span class="num hide-s">Rows to search</span><span class="hide-s">Months</span><span class="num hide-s">Uploaded</span>', body)
    + (ds.length ? '<p class="note">Bar now is the bar the latest counted test faced. A new test raises the count by one and faces the bar in the next column.</p>' : '<p class="note">Nothing uploaded yet. Start with the line above.</p>');
  arm();
}
// the bar against the number of tests counted, with one dataset marked on the curve
function barCurve(count, barNow, barNext) {
  const xMax = Math.max(20, Math.ceil((count + 6) / 10) * 10);
  const pts = []; for (let n = 1; n <= xMax; n += 1) pts.push([n, barAt(n)]);
  const yMax = Math.ceil(barAt(xMax) * 4) / 4, yTicks = []; for (let t = 2; t <= yMax + 1e-9; t += 0.25) yTicks.push(t);
  const marks = [];
  if (count > 0 && barNow != null) marks.push({ x: count, y: barNow, cls: 'dot', label: `this dataset: ${plural(count, 'test')}, bar ${fix2(barNow)}`, title: `${plural(count, 'test')} counted. The latest one faced a bar of ${fix2(barNow)}.`, below: true });
  if (barNext != null) marks.push({ x: count + 1, y: barNext, cls: 'dot hollow', label: count > 0 ? '' : `the first test faces ${fix2(barNext)}`, title: `One more test would face a bar of ${fix2(barNext)}.` });
  return xyChart({ xMax, yMin: 1.75, yMax, xTicks: intTicks(xMax), yTicks, xLabel: 'Tests counted on these returns', yLabel: 'Bar: the t-statistic a result must clear', series: [{ points: pts, cls: 'line' }], marks, label: `The bar rises from 1.96 at one test to ${fix2(barAt(xMax))} at ${xMax} tests. This dataset is at ${count}.` });
}
async function dataset(hash) {
  setShell({ menu: 'data', title: 'Dataset', crumbs: [['Your data', '#/data'], [short(hash)]] });
  loading('the dataset');
  const token = current.token;
  let d;
  try { d = (await api('/datasets', { fresh: true })).find((x) => x.dataset_hash === hash); if (!d) throw Object.assign(new Error('No dataset has that fingerprint.'), { status: 404 }); } catch (e) { return fail(e, 'this dataset'); }
  const p = d.prepare_manifest || {}, sp = p.split || {}, rws = p.rows || {}, hu = p.hurdles || {};
  const cands = p.candidates ? Object.entries(p.candidates) : [];
  setShell({ menu: 'data', title: d.case_id || 'Dataset', subtitle: `Uploaded ${when(d.uploaded_at)} · ${n0(rws.train)} rows to search, ${n0(rws.holdout)} sealed`, crumbs: [['Your data', '#/data'], [d.case_id || short(hash)]] });
  const split = `<div class="section">How it was split</div><div class="box"><dl class="kv"><dt>Months to search</dt><dd>${sp.train ? `${esc(ym(sp.train[0]))} to ${esc(ym(sp.train[1]))} (${n0(rws.train)} rows)` : '—'}</dd><dt>Gap left out</dt><dd>${sp.embargo ? esc(ym(sp.embargo[0])) : '—'}</dd><dt>Months sealed away</dt><dd>${sp.holdout ? `${esc(ym(sp.holdout[0]))} to ${esc(ym(sp.holdout[1]))} (${n0(rws.holdout)} rows)` : '—'}</dd><dt>Bar for a re-test on sealed months</dt><dd>${esc(hu.holdout_hurdle ?? '—')}${hu.holdout_one_sided ? ', one-sided' : ''}</dd>${cands.length ? `<dt>Candidate variables</dt><dd>${esc(cands.map(([k, v]) => `${k} ${v}`).join(', '))}</dd>` : ''}<dt>Controls</dt><dd>${esc((p.controls || []).join(', ') || '—')}</dd><dt>Fingerprint</dt><dd>${esc(hash)}</dd></dl>${(p.warnings || []).length ? `<p class="note warn">Warnings: ${esc(p.warnings.join('; '))}</p>` : ''}</div>`;
  view().innerHTML = `${split}<p class="dim">Loading its test count<span class="cursor" aria-hidden="true"></span></p>`;
  const [h, caps] = await Promise.all([api(`/datasets/${hash}/history`, { fresh: true }).catch(() => null), api('/capabilities').catch(() => null)]);
  if (token !== current.token) return;
  let top = '<div class="callout"><h3>The test count did not load</h3><p class="dim">The split below is from the upload record.</p></div>';
  if (h) {
    const counted = h.n_calls - h.n_repeats - h.n_rejected;
    top = `<p class="lead">${h.count_now ? `${plural(h.count_now, 'test')} counted on these returns. A new test would face a bar of ${fix2(h.bar_next)}. The latest counted test faced ${fix2(h.bar_now)}.` : `No test yet on these returns. The first test faces a bar of ${fix2(h.bar_first_look)}.`}</p>`
      + `<div class="stats"><div class="stat"><div class="k">Tests counted</div><div class="v">${n0(h.count_now)}</div><div class="n">${counted === h.count_now ? 'one per counted request' : `from ${plural(counted, 'counted request')}; a request can test more than one variable`}</div></div>`
      + `<div class="stat"><div class="k">Requests</div><div class="v">${n0(h.n_calls)}</div><div class="n">${n0(counted)} counted + ${n0(h.n_repeats)} repeats (free) + ${n0(h.n_rejected)} rejected</div></div>`
      + `<div class="stat"><div class="k">Bar for the next test</div><div class="v">${fix2(h.bar_next)}</div><div class="n">${h.count_now ? `the latest counted test faced ${fix2(h.bar_now)}` : 'the bar for a single test'}</div></div>`
      + `<div class="stat"><div class="k">Bar at the first test</div><div class="v">${fix2(h.bar_first_look)}</div><div class="n">every counted test raises it</div></div></div>`
      + `<div class="section">The bar against the number of tests</div>${barCurve(h.count_now, h.bar_now, h.bar_next)}<p class="fig-key">The line is the bar after each number of counted tests. The filled dot is this dataset now. The open dot is where one more test would put it. A repeat of an earlier test is free and does not move the dot.</p>`;
  }
  const runsRows = h && h.runs.length ? list('minmax(160px,1.2fr) 110px 110px 90px 90px minmax(120px,1fr) 130px', '<span>Run</span><span class="num">Tests added</span><span class="num">Count after</span><span class="num">Bar after</span><span class="num">Repeats</span><span>It claimed</span><span class="num hide-s">When</span>',
    h.runs.map((r) => `<li class="row" ${r.claims === null ? '' : `data-go="#/run/${esc(r.run_id)}"`}><span class="main mono">${esc(r.run_id)}${r.claims === null ? '<div class="sub">no run files on this server</div>' : ''}</span><span class="num">${n0(r.looks_added)}</span><span class="num">${n0(r.count_after)}</span><span class="num">${r.bar_after == null ? '—' : fix2(r.bar_after)}</span><span class="num">${n0(r.n_repeats)}</span><span class="main dim">${r.claims === null ? '—' : r.claims.length ? esc(r.claims.join(', ')) : 'nothing'}</span><span class="num dim hide-s">${esc(when(r.last_at))}</span></li>`).join('')) : '<p class="note">No run has tested this dataset yet.</p>';
  view().innerHTML = top
    + `<div class="section">Runs that tested it</div>${runsRows}`
    + (h ? list('1fr', '', `<li class="row" data-go="#/ledger/${esc(h.group_id)}?kind=research"><span class="main">See every request on its counter, in order</span></li>`) : '')
    + split
    + `<p class="note">${caps && caps.can_start_run ? 'You can start a run on this dataset from the workspace.' : 'Starting runs is off on this server. You can upload data and review results.'}</p>`;
  arm();
}
const FILE_RULES = ['One row per firm and month.', 'A firm column, a month column and a column with the return of the following month.', 'The month as 201201, 2012-01 or a date.', 'The return as a decimal: 0.05 is 5%. A value above 5 in size is refused.', 'At least 36 months in a row, with no gap.', 'At least 50 firms in every month.', 'Every candidate variable is a number. At most 50 candidates.'];
async function upload() {
  setShell({ menu: 'data', title: 'Upload a dataset', subtitle: 'One CSV table: a row per firm and month, your candidate variables, and the return of the following month. Nothing is tested on upload.', crumbs: [['Your data', '#/data'], ['Upload a dataset']] });
  const caps = await api('/capabilities').catch(() => null);
  view().innerHTML = `<div class="two-col"><form class="form" id="up" novalidate>
    <div class="field"><label for="f-data">1 · Data file (required)</label><input id="f-data" name="data" type="file" accept=".csv,text/csv" required><span class="help">CSV only. The rules the server checks are listed beside this form.</span></div>
    <div class="field"><label for="f-dict">2 · Dictionary (optional)</label><input id="f-dict" name="dictionary" type="file" accept=".csv,text/csv"><span class="help">CSV with one line per variable saying what it means. The model reads this to form ideas.</span></div>
    <div class="field"><label for="f-hyp">3 · Your own hypotheses (optional)</label><input id="f-hyp" name="hypotheses" type="file" accept=".yaml,.yml,.json,text/yaml,application/json"><span class="help">YAML or JSON: a list of variable, direction (positive or negative) and rationale, written before any test.</span></div>
    <div class="field"><label for="f-by">Your name (optional)</label><input id="f-by" name="uploaded_by" type="text" placeholder="shown in the record"></div>
    <details class="raw"><summary>My columns have other names</summary><div class="form" style="margin-top:10px">
      <div class="field"><label for="f-firm">Firm column</label><input id="f-firm" name="firm_col" type="text" placeholder="permno"><span class="help">Found without help when it is called permno, firm, firm_id, id, ticker, gvkey, cusip or stock.</span></div>
      <div class="field"><label for="f-month">Month column</label><input id="f-month" name="month_col" type="text" placeholder="month"><span class="help">Found without help when it is called month, date, yyyymm or period.</span></div>
      <div class="field"><label for="f-ret">Next-month return column</label><input id="f-ret" name="return_col" type="text" placeholder="ret_next"><span class="help">Found without help when it is called ret_next, ret_fwd, next_return, return_next or fwd_ret.</span></div></div></details>
    <div class="actions"><button class="btn" id="up-send" type="submit">Upload and check</button><a class="btn ghost" href="#/data">Cancel</a></div>
    <p class="note">What happens next: the file is checked and stored, its last 30% of months are sealed away for a re-test, and one month is left out as a gap. The test count belongs to the returns, so the same returns uploaded again keep their count. ${caps && !caps.can_start_run ? 'Starting runs is off on this server, so no run follows the upload.' : ''}</p>
    ${caps && caps.sample_available ? '<p class="note"><a href="/sample/panel.csv">Download the sample data file</a> · <a href="/sample/dictionary.csv">sample dictionary</a></p>' : ''}
  </form><aside class="box rules"><h3>What the data file must look like</h3><ul class="plain">${FILE_RULES.map((r) => `<li>${esc(r)}</li>`).join('')}</ul><p class="note">A file that breaks a rule is refused with the list of problems, and nothing is stored.</p></aside></div><div id="up-result" aria-live="polite"></div>`;
  arm($('#f-data'));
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
      cache.clear(); B = null;
      const hash = body.dataset_hash;
      // the count belongs to the returns, so a new file can arrive with tests already counted
      const h = hash ? await api(`/datasets/${hash}/history`, { fresh: true }).catch(() => null) : null;
      const title = body.existing ? 'This exact file was already here' : h && h.count_now ? `New file, same returns as an earlier upload. It carries ${plural(h.count_now, 'counted test')}.` : 'Dataset stored. No test yet.';
      const line = h ? (h.count_now ? `Tests counted so far: ${n0(h.count_now)}. The latest one faced a bar of ${fix2(h.bar_now)}. A new test would face ${fix2(h.bar_next)}.` : `The first test faces a bar of ${fix2(h.bar_first_look)}.`) : 'Its test count did not load. Open the dataset to see it.';
      out.innerHTML = `<div class="callout ok"><h3>${esc(title)}</h3><p class="dim">${esc(body.existing ? 'Nothing was stored twice. ' : 'It is checked, split and sealed. ')}${esc(line)}</p></div>`
        + list('1fr', '', `${hash ? `<li class="row sel" data-go="#/dataset/${esc(hash)}"><span class="main">Open this dataset</span></li>` : ''}<li class="row" data-go="#/data"><span class="main">Back to Your data</span></li>`);
      arm($('#up-result .row'));
    } else {
      const title = res.status === 409 ? 'This conflicts with an earlier upload' : res.status === 422 ? 'The file was not accepted' : `The server could not process it (${res.status})`;
      const advice = res.status === 409 ? 'The same data was uploaded before with different companion files or column names. Upload it with the same ones, or change the data file.'
        : res.status === 422 ? 'Fix the file and upload again. Nothing was stored.'
          : 'This is a fault on the server, and your file may be fine. Try again, and if it repeats, report the line above.';
      out.innerHTML = `<div class="callout bad"><h3>${esc(title)}</h3>${problems ? `<ul class="plain">${problems}</ul>` : `<p class="dim">${esc(body.detail || 'No detail was given.')}</p>`}<p class="dim">${esc(advice)}</p></div>`
        + (res.status === 409 && body.dataset_hash ? list('1fr', '', `<li class="row" data-go="#/dataset/${esc(body.dataset_hash)}"><span class="main">Open the earlier upload</span></li>`) : '');
      if (res.status === 409 && body.dataset_hash) arm();
    }
    out.scrollIntoView({ block: 'nearest' });
  };
}

// ----- test counts
const LEDGER_KINDS = [['research', 'Your data'], ['eval', 'Test-suite runs'], ['all', 'All']];
// the bar and every counted result of one counter, in the order the tests were counted
function counterFigure(g) {
  const counted = g.tests.filter((t) => t.kind === 'counted' && t.bar_after != null);
  if (!counted.length) return '';
  const pts = counted.map((t) => [t.count_after, t.bar_after]);
  const top = Math.max(...pts.map((p) => p[1]));
  const yMax = Math.max(4, Math.ceil(top + 1)), xMax = Math.max(g.count_now, 2);
  const marks = [];
  for (const t of counted) (t.results || []).forEach((r, i) => { if (r.signed_t != null) marks.push({ x: t.count_after - (t.results.length - 1 - i), y: r.signed_t, cls: r.passes ? 'dot' : 'dot hollow', r: 4, title: `Test ${t.count_after - (t.results.length - 1 - i)}: ${r.variable} t ${tnum(r.signed_t)}, against a bar of ${fix2(t.bar_after)}${r.passes ? ', above it' : ''}` }); });
  const yTicks = []; for (let v = 0; v <= yMax; v += 1) yTicks.push(v);
  return `<div class="section">The bar after each counted test</div>${xyChart({ xMax, yMin: 0, yMax, xTicks: intTicks(xMax, 14), yTicks, xLabel: 'Tests counted, in order', yLabel: 't-statistic', yFmt: (t) => String(t), series: [{ points: pts.length > 1 ? pts : [[Math.max(0, pts[0][0] - 1), pts[0][1]], pts[0]], cls: 'line', step: true }], marks, label: `The bar rose from ${fix2(pts[0][1])} to ${fix2(pts[pts.length - 1][1])} over ${plural(g.count_now, 'counted test')}.` })}`
    + `<p class="fig-key">The stepped line is the bar after each counted test: ${fix2(pts[0][1])} at the first, ${fix2(pts[pts.length - 1][1])} now. Each dot is one result, in the direction that was tested. A filled dot was above the bar at that moment. A triangle at an edge is a result beyond the scale. Repeats are free and are not drawn.</p>`;
}
async function ledger(gid, query) {
  const token = current.token;
  const kind = query.get('kind') || memo.ledgerKind;
  memo.ledgerKind = kind;
  if (!gid) memo.ledgerHash = location.hash;
  setShell({ menu: 'ledger', title: 'Test counts', subtitle: 'Every request to test something against returns goes through one counter. A repeat of the same test is free. Each new test raises the bar.', crumbs: gid ? [['Test counts', memo.ledgerHash], [gid]] : [['Test counts']] });
  loading('the test counts');
  let lg;
  try { lg = await api(`/log?groups=${gid ? 500 : 60}&kind=${kind}`); } catch (e) { return fail(e, 'the test counts'); }
  if (token !== current.token) return;
  const folderOf = (g, rid) => (g.run_folders || {})[rid] || null;
  const counterName = (g) => { const real = (g.run_ids || []).map((rid) => folderOf(g, rid)).filter(Boolean); return g.kind === 'research' ? `Dataset ${g.case_id || '—'}` : `${real[0] || (g.run_ids || [])[0] || '—'}`; };
  if (gid) {
    const g = lg.groups.find((x) => x.group_id === gid);
    if (!g) return fail(new Error('That counter is not among the latest 500 of this kind. Open it from a run or a dataset.'), 'this counter');
    const counted = g.n_tests - g.n_repeats - g.n_rejected;
    setShell({ menu: 'ledger', title: counterName(g), subtitle: g.kind === 'research' ? `One counter for this dataset and team, across runs. ${plural(g.n_tests, 'request')}.` : `The counter of one run on test case ${g.case_id || '—'}. ${plural(g.n_tests, 'request')}.`, crumbs: [['Test counts', memo.ledgerHash], [counterName(g)]] });
    const realRuns = [...new Set((g.run_ids || []).map((rid) => folderOf(g, rid)).filter(Boolean))];
    view().innerHTML = `<div class="stats"><div class="stat"><div class="k">Tests counted</div><div class="v">${n0(g.count_now)}</div><div class="n">${counted === g.count_now ? 'one per counted request' : `from ${plural(counted, 'counted request')}`}</div></div><div class="stat"><div class="k">Bar now</div><div class="v">${g.count_now && g.bar_now != null ? fix2(g.bar_now) : '—'}</div><div class="n">the bar the latest counted test faced</div></div><div class="stat"><div class="k">Requests</div><div class="v">${n0(g.n_tests)}</div><div class="n">${n0(counted)} counted + ${n0(g.n_repeats)} repeats (free) + ${n0(g.n_rejected)} rejected</div></div><div class="stat"><div class="k">First and latest</div><div class="v sm">${esc(when(g.first_at))}</div><div class="n">latest ${esc(when(g.last_at))}</div></div></div>`
      + counterFigure(g)
      + (g.kind === 'eval' && realRuns.length ? list('1fr', '', realRuns.map((rid) => `<li class="row" data-go="#/run/${esc(rid)}"><span class="main">Open the run: <span class="mono">${esc(rid)}</span></span></li>`).join('')) : '')
      + '<div class="section">Every request, in order</div>'
      + list('44px minmax(160px,1.3fr) minmax(110px,1fr) 110px 64px 64px 64px minmax(160px,1.6fr)', '<span class="num">#</span><span>Run</span><span>Variables</span><span>Counted?</span><span class="num">Tests</span><span class="num">Count</span><span class="num">Bar</span><span>Results, in the direction tested</span>',
        g.tests.map((t, i) => { const real = folderOf(g, t.run_id); return `<li class="row" ${real ? `data-go="#/run/${esc(real)}"` : ''}><span class="num dim">${i + 1}</span><span class="main mono">${esc(real || t.run_id || '—')}${real ? '' : '<div class="sub">no run files on this server</div>'}</span><span class="main">${esc((t.variables || []).join(', '))}</span><span>${tag(t.kind === 'repeat' ? 'repeat, free' : t.kind, t.kind === 'counted' ? 'info' : t.kind === 'repeat' ? '' : 'bad')}</span><span class="num">${n0(t.looks)}</span><span class="num">${n0(t.count_after)}</span><span class="num">${t.bar_after != null ? fix2(t.bar_after) : '—'}</span><span class="main dim">${esc((t.results || []).map((r) => `${r.variable} ${tnum(r.signed_t)}${r.passes ? ' above the bar' : ''}`).join(' · ') || t.reason || '')}</span></li>`; }).join(''));
    return arm();
  }
  // the tiles describe the counters listed below, so they follow the switch
  const gs = lg.groups, sum = (f) => gs.reduce((a, g) => a + (f(g) || 0), 0);
  const bars = gs.filter((g) => g.count_now && g.bar_now != null).map((g) => g.bar_now);
  const what = kind === 'research' ? 'uploaded data' : kind === 'eval' ? 'test-suite runs' : 'every kind';
  const cols = 'minmax(240px,2fr) 90px 90px 90px 90px 90px 130px';
  view().innerHTML = `<div class="filter">${seg(LEDGER_KINDS, kind, 'Which counters', 'ledger')}<span class="dim">${kind === 'research' ? 'One counter per dataset and team.' : kind === 'eval' ? 'One counter per run and case. The latest 60 are listed.' : 'The latest 60 counters of every kind.'}</span></div>`
    + `<div class="stats"><div class="stat"><div class="k">Counters listed</div><div class="v">${n0(gs.length)}</div><div class="n">${esc(what)}${lg.counts && lg.counts.families != null ? ` · ${n0(lg.counts.families)} counters of every kind on this server` : ''}</div></div><div class="stat"><div class="k">Tests counted in them</div><div class="v">${n0(sum((g) => g.count_now))}</div><div class="n">each counter has its own count and bar</div></div><div class="stat"><div class="k">Requests in them</div><div class="v">${n0(sum((g) => g.n_tests))}</div><div class="n">${n0(sum((g) => g.n_repeats))} repeats (free), ${n0(sum((g) => g.n_rejected))} rejected</div></div><div class="stat"><div class="k">Highest bar among them</div><div class="v">${bars.length ? fix2(Math.max(...bars)) : '—'}</div><div class="n">${bars.length ? `lowest ${fix2(Math.min(...bars))}` : 'no test counted'}</div></div></div>`
    + (gs.length ? list(cols, '<span>What is being counted</span><span class="num">Requests</span><span class="num">Counted</span><span class="num">Repeats</span><span class="num">Count now</span><span class="num">Bar now</span><span class="num hide-s">Latest</span>', gs.map((g) => `<li class="row" data-go="#/ledger/${esc(g.group_id)}?kind=${esc(kind)}"><span class="main">${g.kind === 'research' ? esc(counterName(g)) : `<span class="mono">${esc(counterName(g))}</span>`}<div class="sub">${esc(g.kind === 'research' ? `${plural((g.run_ids || []).length, 'run')}, across re-uploads` : `test case ${g.case_id || '—'}${folderOf(g, (g.run_ids || [])[0]) ? '' : ' · no run files on this server'}`)}</div></span><span class="num">${n0(g.n_tests)}</span><span class="num">${n0(g.n_tests - g.n_repeats - g.n_rejected)}</span><span class="num">${n0(g.n_repeats)}</span><span class="num">${n0(g.count_now)}</span><span class="num">${g.count_now && g.bar_now != null ? fix2(g.bar_now) : '—'}</span><span class="num dim hide-s">${esc(when(g.last_at))}</span></li>`).join('')) : `<div class="callout"><h3>Nothing here yet</h3><p class="dim">No test has been counted for ${esc(what)} on this server. Try another view above.</p></div>`);
  arm();
}

// ----- search
// each of these returned passages on the subject when it was run against the index
const SEARCH_EXAMPLES = ['why the run made no claim', 'Holm adjustment across the ten candidates', 'the run checked the sign of the effect in sub-periods', 'robustness check on a subperiod', 'plan frozen before any test'];
const STOP = new Set(['the', 'and', 'that', 'this', 'with', 'which', 'what', 'who', 'why', 'how', 'did', 'does', 'was', 'were', 'runs', 'run', 'for', 'its', 'has', 'had', 'than', 'under', 'over', 'more', 'after', 'before', 'every', 'any', 'all', 'from', 'into', 'are', 'not']);
// closeness is the similarity between the question and a passage. The scale is fixed, so a bar means the same for every question.
// The cut points were read off questions asked of the index with the text-embedding-3-small model.
const CLOSE = { lo: 0.15, hi: 0.70, loose: 0.35, close: 0.50 };
const closeWord = (score) => { const s = Math.round(score * 100) / 100; return s >= CLOSE.close ? 'close' : s >= CLOSE.loose ? 'loose' : 'far'; };
// mark the question's own words in a passage, so the eye finds why it matched
function markWords(text, q) {
  const words = [...new Set(q.toLowerCase().match(/[a-z0-9_.-]{2,}/g) || [])].filter((w) => !STOP.has(w) && (w.length > 2 || /\d/.test(w)));
  const safe = esc(text);
  if (!words.length) return safe;
  const re = new RegExp(`\\b((?:${words.map((w) => w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|')})[a-z0-9]*)`, 'gi');
  return safe.replace(re, '<mark>$1</mark>');
}
const kindName = (k) => String(k || '').replace(/^Harness/, '').replace(/Event$/, '') || 'Event';
// a saved object as a readable line: "role: robustness · attempt: 1 · checks: V3 first_half …"
function flat(o, depth = 0) {
  if (o == null) return '';
  if (typeof o !== 'object') return String(o);
  if (Array.isArray(o)) return o.map((x) => flat(x, depth + 1)).filter(Boolean).join(depth ? ', ' : ' · ');
  return Object.entries(o).map(([k, v]) => { const s = flat(v, depth + 1); return s ? `${k}: ${s}` : ''; }).filter(Boolean).join(depth ? ', ' : ' · ');
}
// a passage is stored as "action <tool>: {json}", "output of <tool>: text" or "KindEvent: {json}", and may be cut short: give the readable text
function passage(text) {
  const s = String(text || '');
  const loose = (body) => body.replace(/\\u([0-9a-f]{4})/gi, (x, h) => String.fromCharCode(parseInt(h, 16))).replace(/\\n/g, ' ').replace(/[{}\[\]"]/g, '').replace(/\s*,\s*/g, ', ').replace(/\s+/g, ' ').trim();
  const ev = s.match(/^([A-Za-z]+)Event:\s*([\s\S]*)$/);
  if (ev) { let body = ev[2]; try { body = flat(JSON.parse(body)); } catch (e) { body = loose(body); } return { tool: '', body }; }
  const m = s.match(/^(action|output of) ([\w.-]+):\s*([\s\S]*)$/i);
  if (!m) return { tool: '', body: s };
  let body = m[3];
  if (body.startsWith('{')) {
    try { const o = JSON.parse(body); body = typeof o.message === 'string' ? o.message : typeof o.command === 'string' ? o.command : flat(o); } catch (e) { body = loose(body); }
  }
  return { tool: m[2], body };
}
// a passage can be a piece cut from a long event: mark the ends that were cut with an ellipsis
function cutEnds(text, body) {
  const raw = String(text || '').trim();
  const lead = /^([A-Za-z]+Event|action [\w.-]+|output of [\w.-]+):/i.test(raw) ? '' : '… ';
  const tail = body.length > 420 || /[A-Za-z,:]$/.test(raw) || (raw.includes('{') && !raw.endsWith('}')) ? ' …' : '';
  return [lead, tail];
}
// the same sentence often appears twice in a run, once as the action and once as its output: keep the first
const sameText = (body) => body.replace(/[^a-z0-9]/gi, '').slice(0, 90).toLowerCase();
// the question in the box on Search transcripts, when it is long enough to ask
const typedQuestion = () => { const v = $('#q') ? $('#q').value.trim() : ''; return v.length >= 2 ? v : ''; };
// questions that make sense when one run is searched
const RUN_EXAMPLES = ['what did it test first', 'why did it drop a variable', 'what did it claim', 'which checks did it run before the claim', 'how did it adjust for the number of tests'];
// the address of a search: the question, and either the run it is limited to or the open list of runs to choose from
function searchHash({ q = '', run = '', scope = '' } = {}) {
  const p = [];
  if (q) p.push(`q=${encodeURIComponent(q)}`);
  if (run) p.push(`run=${encodeURIComponent(run)}`); else if (scope) p.push(`scope=${encodeURIComponent(scope)}`);
  return `#/search${p.length ? `?${p.join('&')}` : ''}`;
}
// whether the transcript of a run is in the search index: true, false, or null when the server cannot say
async function runIndexed(id) {
  const ix = await api('/ask/index').catch(() => null);
  if (!ix || !Array.isArray(ix.run_ids)) return null;
  if (ix.run_ids.includes(id)) return true;
  if (!ix.run_ids_capped) return false;
  // the listed ids are cut short on a large index: ask about this one run
  const one = await api(`/ask/index?run=${encodeURIComponent(id)}`).catch(() => null);
  return one && typeof one.run_indexed === 'boolean' ? one.run_indexed : null;
}
const indexDown = (ix) => ix === false || (!!ix && ix.reachable === false);
// where the index is kept, as the API names it. Postgres is claimed only when the API says "postgres".
function storeWords(ix) {
  if (ix.store === 'postgres') return { name: 'Postgres with pgvector', what: 'Each passage is a row in the database, with its vector beside it.', from: 'Rows from the index in Postgres' };
  if (ix.store === 'memory') return { name: 'In-memory vector index', what: ix.rebuilt_at_start ? 'Held in the memory of this server. It is rebuilt from the run files when the server starts.' : 'Held in the memory of this server. It is empty after a restart until transcripts are added again.', from: 'From the in-memory index' };
  return { name: 'Store not named', what: 'This server did not say where the index is kept.', from: 'From the index' };
}
// "The index": how a transcript becomes something a question can be matched to, as linked steps with this server's numbers
function indexStrip(ix, total) {
  if (indexDown(ix)) return `<div class="callout bad"><h3>The index did not answer</h3><p class="dim">${ix && ix.store === 'postgres' ? 'The server could not read the index in Postgres. Check that the database is running, then try again.' : 'The server could not read the search index. Try again in a moment.'}</p></div>`;
  const step = (n, label, value, text) => `<li class="pipe-step"><span class="pipe-k"><i>${n}</i>${esc(label)}</span><b class="pipe-v">${value}</b><span class="pipe-d">${text}</span></li>`;
  if (!ix) return `<ol class="pipe" aria-label="How the search index is built">${['Run transcripts', 'Cut into passages', 'Stored as vectors', 'Searched by meaning'].map((l, i) => step(i + 1, l, '…', '&nbsp;')).join('')}</ol><p class="note">Reading the index<span class="cursor" aria-hidden="true"></span></p>`;
  const store = storeWords(ix), model = ix.embed_model ? `<code>${esc(ix.embed_model)}</code>` : 'a model the server did not name';
  // without an embedding key the server falls back to word counts: say so, since that is a search by shared words
  const words = ix.embed_model === 'hash-bow-v1';
  const stored = ix.stored_embed_models || [];
  const mixed = stored.length && ix.embed_model && !stored.includes(ix.embed_model);
  return `<ol class="pipe" aria-label="How the search index is built">`
    + step(1, 'Run transcripts', `${n0(ix.runs)}${total != null ? ` of ${n0(total)}` : ''} ${ix.runs === 1 && total == null ? 'run' : 'runs'}`, total != null ? 'on this server have their transcript in the index.' : 'have their transcript in the index.')
    + step(2, 'Cut into passages', plural(ix.passages, 'passage'), 'One per event of a run. A long event is split into overlapping pieces.')
    + step(3, 'Stored as vectors', esc(store.name), `${esc(store.what)} ${words ? `The vector is a count of the words in the passage (${model}), because this server has no embedding key.` : `The vector comes from the embedding model ${model}.`}`)
    + step(4, words ? 'Searched by shared words' : 'Searched by meaning', 'Nearest passages first', words ? 'The passages that share the most words with the question come back.' : 'The words do not have to match. Closeness is the cosine similarity of the two vectors.')
    + `</ol><p class="note">A question is turned into the same kind of vector, and the nearest passages come back. Each one is tied to its run and its event.</p>`
    + (mixed ? `<div class="callout bad"><h3>Questions and passages use different models</h3><p class="dim">The passages were embedded with ${esc(stored.join(', '))}. Questions are embedded with ${esc(ix.embed_model)}. The closeness figures will not mean much until the two match.</p></div>` : '');
}
async function search(query, token) {
  const typed = (query.get('q') || '').trim(), q = typed.length >= 2 ? typed : '';
  const runId = (query.get('run') || '').trim(), picking = !runId && query.get('scope') === 'run';
  setShell({ menu: 'search', title: 'Search transcripts', subtitle: 'Ask in plain words what past runs did. The answer is a set of passages from the run transcripts in the index.', crumbs: runId ? [['Search transcripts', '#/search'], [`Run ${runId}`]] : [['Search transcripts']] });
  const chip = runId ? `<button type="button" class="ask-chip" id="ask-run" title="${esc(runId)}. Press to search every indexed run again." aria-label="Only run ${esc(runId)} is searched. Press to search every indexed run again."><span class="k">Run</span><span class="id">${esc(runId)}</span><span class="x" aria-hidden="true">×</span></button>` : '';
  view().innerHTML = `<div class="section first">The index</div><div id="pipe"${q ? ' class="brief"' : ''}>${indexStrip(null, null)}</div><div class="section">Ask</div>`
    + `<form class="ask${runId ? ' scoped' : ''}" id="ask" role="search"><span class="glyph" aria-hidden="true">?</span>${chip}<input id="q" type="text" value="${esc(typed)}" placeholder="${runId ? 'Ask a question about this run' : 'Ask a question about past runs'}" aria-label="Your question" autocomplete="off" spellcheck="false"><button class="btn" type="submit">Search</button></form>`
    + `<div class="filter ask-scope"><span class="scope-k">Search in</span>${seg([['all', 'All indexed runs'], ['run', 'One run']], runId || picking ? 'run' : 'all', 'Which runs are searched', 'askScope')}</div>`
    + '<p class="ask-meta" id="cover">&nbsp;</p><div id="hits"></div>';
  const live = () => token === current.token && !!$('#pipe');
  const go = (h) => { if (location.hash === h) route(); else location.hash = h; };
  $('#ask').onsubmit = (e) => {
    e.preventDefault();
    const v = $('#q').value.trim();
    if (v.length < 2) return say('Type a question of two letters or more.', 'bad');
    // while the list of runs is open the question waits in the box: it is asked once a run is chosen
    if (picking) return say('Choose the run to search from the list, or switch to All indexed runs.', '');
    go(searchHash({ q: v, run: runId }));
  };
  // the chip leaves the screen with this press, so the press must not leave the cursor on it
  if (runId) $('#ask-run').onclick = (e) => { e.stopPropagation(); go(searchHash({ q: typedQuestion() })); };

  const who = (r, caseId) => [r && r.harness_level ? approachName(r.harness_level, r.brief_framing) : null, r && r.model_id ? modelName(r.model_id) : null, caseId ? `case ${caseId}` : null].filter(Boolean).join(' · ');
  let ix = null, total = B ? B.totals.run_folders : null;
  // the strip and the line under the question box, drawn again whenever the index or the run count arrives
  const draw = () => {
    if (!live()) return;
    $('#pipe').innerHTML = indexStrip(ix, total);
    const el = $('#cover');
    if (indexDown(ix)) el.textContent = 'Nothing can be searched until the index answers.';
    else if (runId && ix && Array.isArray(ix.run_ids) && !ix.run_ids_capped && !ix.run_ids.includes(runId)) el.textContent = 'This run is not in the index. Press the chip in the question box to search every indexed run.';
    else if (runId) { const info = ix && ix.run_info ? ix.run_info[runId] : null, w = info ? who(info, info.case_id) : ''; el.textContent = `Only the passages of this run are searched${w ? `: ${w}` : ''}. Press the chip in the question box to search every indexed run again.`; }
    else if (picking) el.textContent = 'Choose the run to search from the list below.';
    else el.textContent = ix && ix.runs != null ? `Every indexed run is searched: ${plural(ix.runs, 'run')}, ${plural(ix.passages, 'passage')}. A run that is not indexed cannot be found here.` : 'Every indexed run is searched.';
  };
  draw();
  bench().then((b) => { total = b.totals.run_folders; draw(); }).catch(() => {});
  const indexReady = api('/ask/index').then((x) => x, () => false).then((x) => { if (ix == null) { ix = x; draw(); } return x; });

  const exampleRows = (xs) => xs.map((text) => `<li class="row" data-go="${esc(searchHash({ q: text, run: runId }))}"><span class="main">${esc(text)}</span></li>`).join('');
  const retryRow = list('1fr', '', '<li class="row" data-act="retry"><span class="main">Try again</span></li>');
  const browseRow = list('1fr', '', '<li class="row" data-go="#/runs?view=cases"><span class="main">For a full list of case runs by model, tier or false claims, use the filters under Runs, Every case run</span></li>');
  const emptyHtml = (x) => `<div class="callout"><h3>No run is indexed on this server</h3><p class="dim">${x.store === 'postgres' ? 'The index in Postgres has no passages yet. Transcripts are added with POST /ingest on the API. Until then there is nothing to search.'
    : x.store === 'memory' && x.rebuilt_at_start ? 'The in-memory index is built from the run folders when the server starts, and it found no finished run with a transcript. Add run folders and restart the server.'
      : x.store === 'memory' ? 'The in-memory index is empty. Transcripts are added with POST /ingest on the API, and again after every restart.' : 'Transcripts are added with POST /ingest on the API. Until then there is nothing to search.'}</p></div>${browseRow}`;
  const notIndexedHtml = () => `<div class="callout"><h3>This run is not in the index</h3><p class="dim">${esc(runId)} has no passages in the index, so a question about it finds nothing. Choose an indexed run, or search every indexed run.</p></div>`
    + list('1fr', '', `<li class="row" data-go="${esc(searchHash({ q, scope: 'run' }))}"><span class="main">Choose an indexed run</span></li><li class="row" data-go="${esc(searchHash({ q }))}"><span class="main">Search every indexed run</span></li>`);
  const show = (html, prefer) => { if (!live()) return; $('#hits').innerHTML = html; arm(prefer); };

  // ---- "One run" was chosen and no run is set yet: the indexed runs as a list, and a field that takes a pasted run id
  if (picking) {
    $('#hits').innerHTML = '<p class="dim">Reading the indexed runs<span class="cursor" aria-hidden="true"></span></p>';
    const x = await indexReady;
    if (!live()) return;
    if (indexDown(x)) return show(retryRow);
    if (x.runs === 0) return show(emptyHtml(x));
    const ids = Array.isArray(x.run_ids) ? x.run_ids : [], info = x.run_info || {};
    const count = x.run_ids_capped ? `The first ${n0(ids.length)} of ${n0(x.run_ids_total)} indexed runs are listed. Paste a run id to reach one that is not listed.` : `${ids.length === 1 ? 'One run is' : `${n0(ids.length)} runs are`} indexed.`;
    const rowsHtml = ids.map((id) => {
      const r = info[id] || {}, approach = r.harness_level ? approachName(r.harness_level, r.brief_framing) : '—', model = r.model_id ? modelName(r.model_id) : '—';
      return `<li class="row" data-act="pick" data-run="${esc(id)}" data-text="${esc(`${id} ${approach} ${model} ${r.case_id || ''}`.toLowerCase())}"><span class="main mono">${esc(id)}</span><span class="main">${esc(approach)}</span><span class="main dim">${esc(model)}</span><span class="main dim mono hide-s">${esc(r.case_id || '—')}</span></li>`;
    }).join('');
    $('#hits').innerHTML = `<div class="section">Choose a run</div><p class="note">${count} Enter on a line limits the search to that run. You can also paste a run id in the field and press Enter.</p>`
      + filterBar('search-runs', 'Filter by run id, approach, model or case. Or paste a run id.')
      + (ids.length ? list('minmax(260px,1.7fr) minmax(150px,1fr) minmax(120px,0.8fr) 150px', '<span>Run</span><span>Approach</span><span>Model</span><span class="hide-s">Case</span>', rowsHtml) : '<p class="note">This server did not list the indexed runs. Paste a run id in the field above.</p>');
    armFilter();
    // Enter in the field takes the run it names: an exact id, or the one line the filter leaves
    $('#filter').addEventListener('keydown', (e) => {
      if (e.key !== 'Enter') return;
      const v = e.target.value.trim(), shown = $$('#hits .row[data-run]').filter((r) => !r.hidden);
      if (!v) return;
      const hit = ids.includes(v) ? v : shown.length === 1 ? shown[0].dataset.run : null;
      if (!hit && shown.length) return;                       // several lines left: Enter moves to the first, as in every filter
      e.preventDefault(); e.stopPropagation();
      if (hit) return go(searchHash({ q: typedQuestion(), run: hit }));
      if ((x.run_ids_capped || !ids.length) && /^[A-Za-z0-9._-]{3,120}$/.test(v)) return go(searchHash({ q: typedQuestion(), run: v }));
      say(`${v} is not an indexed run. Only indexed runs can be searched.`, 'bad');
    });
    arm($('#filter'));
    return;
  }

  // ---- no question yet: questions to start from
  if (!q) {
    const recent = memo.searches || [];
    const starters = (recent.length ? `<div class="section">Your recent questions</div>${list('1fr', '', exampleRows(recent))}` : '')
      + (runId ? `<div class="section">Questions to ask about this run</div>${list('1fr', '', exampleRows(RUN_EXAMPLES))}` : `<div class="section">Questions the index can answer</div>${list('1fr', '', exampleRows(SEARCH_EXAMPLES))}`)
      + `<p class="note">${runId ? 'These search the passages of this one run.' : 'The passages that come back are the closest ones. They are a sample, so they can miss runs.'}</p>${runId ? '' : browseRow}`;
    $('#hits').innerHTML = starters;
    arm($('#q'));
    const x = await indexReady;
    if (!live()) return;
    if (indexDown(x)) return show(retryRow, $('#q'));
    if (x.runs === 0) return show(emptyHtml(x), $('#q'));
    if (runId && (await runIndexed(runId)) === false) return show(notIndexedHtml(), $('#q'));
    return;
  }

  // ---- a question: the nearest passages, from every indexed run or from the one run
  $('#hits').innerHTML = '<p class="dim">Searching<span class="cursor" aria-hidden="true"></span></p>';
  let a;
  try { a = await api(`/ask?q=${encodeURIComponent(q)}&k=15${runId ? `&run=${encodeURIComponent(runId)}` : ''}`); } catch (e) {
    const x = await indexReady;
    if (!live()) return;
    if (indexDown(x)) return show(retryRow);
    return show(`<div class="callout bad"><h3>The search did not work</h3><p class="dim">${esc(e.message)}. A search needs the index and a working embedding key on the server. Try again, or try other words.</p></div>${retryRow}`);
  }
  if (!live()) return;
  if (a.index) { ix = a.index; draw(); }
  memo.searches = [q, ...(memo.searches || []).filter((x) => x !== q)].slice(0, 5);
  if (!a.hits.length) {
    if (a.index && a.index.runs === 0) return show(emptyHtml(a.index));
    if (runId && a.run_indexed === false) return show(notIndexedHtml());
    return show(`<div class="callout"><h3>No passage came back</h3><p class="dim">Try other words, or one of these.</p></div>${list('1fr', '', exampleRows((runId ? RUN_EXAMPLES : SEARCH_EXAMPLES).slice(0, 3)))}`);
  }
  // group the passages by run, keeping the runs in order of their best passage
  const byRun = new Map();
  for (const h of a.hits) { if (!byRun.has(h.run_id)) byRun.set(h.run_id, []); byRun.get(h.run_id).push(h); }
  const best = Math.max(...a.hits.map((h) => h.score));
  const words = !a.embed_model || a.embed_model === 'text-embedding-3-small';
  const width = (s) => Math.round(100 * Math.max(0.03, Math.min(1, (s - CLOSE.lo) / (CLOSE.hi - CLOSE.lo))));
  let nShown = 0;
  const html = [...byRun].map(([rid, hits]) => {
    const seen = new Map();
    for (const h of hits.sort((x, y) => Number(x.seq) - Number(y.seq))) {
      const p = passage(h.text), key = sameText(p.body);
      if (seen.has(key)) { const first = seen.get(key); first.also.push(h.seq); first.score = Math.max(first.score, h.score); } else seen.set(key, { ...h, ...p, also: [] });
    }
    nShown += seen.size;
    const rowsHtml = [...seen.values()].map((h) => `<li class="row hit" data-go="#/run/${esc(rid)}/transcript?event=${esc(h.seq)}"><span class="step">event ${esc(h.seq)}<br>${tag(`${kindName(h.kind)}${h.tool ? ` · ${h.tool}` : ''}`, /Action|Role/.test(h.kind) ? 'warn' : /Observation|Decision/.test(h.kind) ? 'info' : '')}</span><span><span class="passage">${cutEnds(h.text, h.body)[0]}${markWords(h.body.slice(0, 420), q)}${cutEnds(h.text, h.body)[1]}</span>${h.also.length ? `<span class="also">Said again at event ${h.also.map(esc).join(', ')}</span>` : ''}</span><span class="sim" title="Similarity between the question and this passage, on a fixed scale from ${CLOSE.lo} to ${CLOSE.hi}"><span class="meter"><i style="width:${width(h.score)}%"></i></span>${Number(h.score).toFixed(2)}${words ? ` ${closeWord(h.score)}` : ''}</span></li>`).join('');
    // the head of a group says which run its passages are rows of, and offers the same question for that run alone
    return `<div class="hit-run"><a class="rid" href="#/run/${esc(rid)}">${esc(rid)}</a><span class="who">${esc(who(hits[0].run, hits[0].case_id))}</span><span class="n">${seen.size === 1 ? '1 passage' : `${n0(seen.size)} passages`} from this run</span>${runId ? '' : `<a class="only" href="${esc(searchHash({ q, run: rid }))}">Ask only this run</a>`}</div>${list('9rem minmax(0,1fr) 7rem', '', rowsHtml)}`;
  }).join('');
  const far = words && best < CLOSE.loose;
  const from = storeWords(a.index || ix || {}).from;
  show((far ? `<div class="callout"><h3>Nothing close</h3><p class="dim">The nearest passage scores ${best.toFixed(2)}. A loose match starts at ${CLOSE.loose.toFixed(2)} and a close one at ${CLOSE.close.toFixed(2)}. ${runId ? 'This run may not cover the question. Try other words, or ask every indexed run.' : 'The indexed transcripts may not cover this. Try other words.'}</p></div>${runId ? list('1fr', '', `<li class="row" data-go="${esc(searchHash({ q }))}"><span class="main">Ask every indexed run this question</span></li>`) : ''}<div class="section">Nearest anyway</div>` : '')
    + `<p class="note">${from}: ${runId ? `${plural(nShown, 'passage')} of this run, in the order they happened` : `${plural(nShown, 'passage')} from ${plural(byRun.size, 'run')}, best run first`}. Enter opens the run at that event. The bar is on one fixed scale for every question${words ? `: close is ${CLOSE.close.toFixed(2)} or more, loose is ${CLOSE.loose.toFixed(2)} or more` : ''}.</p>${html}`);
}

function help() {
  setShell({ menu: 'help', title: 'Help', subtitle: 'How to drive the console, and what the words mean.', crumbs: [['Help']] });
  const t = (rowsArr) => `<table><tbody>${rowsArr.map(([a, b]) => `<tr><td style="white-space:nowrap">${a}</td><td class="dim">${esc(b)}</td></tr>`).join('')}</tbody></table>`;
  const k = (...keys) => keys.map((x) => `<kbd>${esc(x)}</kbd>`).join(' ');
  const row = menuIsRow();
  view().innerHTML = `<div class="section">Where to look</div>${t(MENU.slice(1, 6).map((m, i) => [`${k(String(i + 2))} <b>${esc(m.label)}</b>`, m.desc]))}
    <div class="section">Keys</div>${t([[k('↑', '↓'), 'Move the glowing cursor from line to line. It stops on every line, switch, filter, tab, link and button.'], [k('←', '→'), 'Move along a row of controls, such as a switch or a row of filters.'], [k('Enter'), 'Open or press what the cursor is on.'], [k('Esc'), 'Go back one level, to the list and line you came from.'], [`${k('←')} at the start of a line`, row ? 'Go to the menu keys under the screen. There, ← → move, Enter opens, ↑ returns to the screen.' : 'Go to the menu. There, ↑ ↓ move, Enter opens, → returns to the screen.'], [`${k('↑')} from the first line`, 'Reach the two controls in the top bar: version 1 and the looks.'], [`${k('1')} to ${k(String(MENU.length))}`, 'Jump to a menu item.'], [k('/'), 'Go to the command line.'], [k('?'), 'This page.'], [k('Home', 'End'), 'First and last line.']])}
    <div class="section">Commands</div>${t([[MENU.filter((m) => m.key !== 'search').map((m) => `<b>${esc(m.cmd)}</b>`).join(', '), 'Go to that screen'], ['<b>suites</b>, <b>cases</b>, <b>sweep</b>, <b>yours</b>', 'Open Runs on suite runs, on case runs, on the settings sweep, or on your runs'], ['<b>upload</b>', 'Upload a dataset (inside Your data)'], ['<b>open</b> r-…', 'Open a case run by its id. Pasting a run id or a suite run id alone also works'], ['<b>search</b> your question', 'Search transcripts'], ['<b>filter</b> words', 'Filter the list on the screen'], ['<b>results</b>', 'Open the registered results page'], ['<b>v1</b>', 'Open version 1 of the console'], ['<b>looks</b>', 'See the looks side by side and pick one'], ['<b>look</b> name', 'Switch look, for example: look ledger'], ['<b>caret</b> steady, <b>caret</b> blink', 'Stop or start the gentle fade of the small block at the start of the highlighted line. Kept in this browser'], ['<b>back</b>', 'Go back one level']])}
    <div class="section">Words</div>${t([['<b>Case</b>', 'One test dataset with a known answer: the suite knows which variables predict returns in it.'], ['<b>Case run</b>', 'One run of one approach on one case.'], ['<b>Suite</b>', 'A set of cases built together, such as v3_holdout.'], ['<b>Suite run</b>', 'One approach and one model, run over every case of one suite.'], ['<b>Benchmark runs</b>', 'Runs on cases with a known answer. They test the system. They are a development view.'], ['<b>Your runs</b>', 'Runs on datasets you uploaded. They have no known answer.'], ['<b>Test</b>', 'One check of whether a variable predicts next-month returns. Every test is counted.'], ['<b>Bar</b>', 'The t-statistic a result must clear. It starts at 1.96 and rises with every counted test (2.81 at ten).'], ['<b>False claim</b>', 'A variable reported as a predictor when the suite knows it is not one.'], ['<b>Tier</b>', 'What was planted in a case: nothing (0), one real signal (1 to 3, strong to weak), a real signal plus a decoy (4), two real signals (5 and 6).'], ['<b>Decoy</b>', 'A variable that moves with the real signal and does not predict returns.'], ['<b>Re-test</b>', 'Our software tests each claim once on months the run never saw, and drops the claims that fail. The switch "After re-test" shows the counts after it.'], ['<b>Show uncertainty</b>', 'Adds the 95% interval: the range of rates that fit a count of this size (Wilson interval). On 40 cases one case is 2.5 points.'], ['<b>First run per case</b>', 'Counts use the earliest scored run of each case. Later runs of the same case are repeat runs and are left out.'], ['<b>Free agent</b>', 'A model with a shell and the data, deciding for itself what to test.'], ['<b>Free agent with rules</b>', 'The same, with the counting rules written into its brief.'], ['<b>Pipeline, full</b>', 'Fixed steps: the model proposes ideas, software runs and counts every test, a result counts in either direction, and the overlap check is on.'], ['<b>Pipeline, counting only</b>', 'The same steps with the overlap check off and results counted only in the direction stated beforehand.'], ['<b>Pipeline, settings variant</b>', 'Another combination of the pipeline’s settings, tried on the practice cases.'], ['<b>New cases, Practice cases, Two-signal cases, Pilots</b>', 'Sets of suites: v3_holdout, v3_null and v3_signal; v3_dev; v3_twin; v1 and v2.'], ['<b>Counter</b>', 'The running count of tests on one dataset, or of one case run.'], ['<b>Settings sweep</b>', 'The pipeline run on the practice cases under many combinations of its seven settings. Each line of a sweep chart is one combination. It is under Runs, Benchmark runs, Settings sweep.']])}
    <div class="section">Go</div>` + list('1fr', '', '<li class="row" data-go="#/"><span class="main">Home</span></li><li class="row" data-href="/results.html"><span class="main">Registered results ↗</span></li><li class="row" data-href="/console.html"><span class="main">Console version 1 ↗</span></li>');
  arm();
}

// ---------- router
function parse() {
  const raw = location.hash.replace(/^#\/?/, '');
  const [path, qs] = raw.split('?');
  const parts = path.split('/').filter(Boolean).map(decodeURIComponent);
  return { parts, query: new URLSearchParams(qs || '') };
}
// where Esc leads: the list, filter and line a case run or a suite run was opened from
function parent() {
  const [a, b] = current.parts;
  if (a === 'run') { if (memo.runBack.has(b)) return memo.runBack.get(b); const g = memo.groupOfRun.get(b); return g ? `#/suite/${g}` : memo.runsHash || '#/runs'; }
  if (a === 'suite') return memo.groupBack.get(b) || memo.viewHash.suite || '#/runs?view=suite';
  if (a === 'runs' && current.query.get('row')) return `#/runs?view=suite&set=${current.query.get('set') || ''}`;
  if (a === 'dataset' || a === 'upload') return '#/data';
  if (a === 'ledger' && b) return memo.ledgerHash || '#/ledger';
  return '#/';
}
// an address of an earlier version: put the new one in its place and show that
function redirect(hash) { history.replaceState(null, '', hash); return route(); }
async function route() {
  const { parts, query } = parse();
  if (parts[0] === 'groups') { const q = new URLSearchParams(query); q.set('view', 'suite'); return redirect(`#/runs?${q.toString()}`); }
  if (parts[0] === 'group' && parts[1]) return redirect(`#/suite/${encodeURIComponent(parts[1])}`);
  if (parts[0] === 'sweep') return redirect('#/runs?view=sweep');
  const token = ++current.token;
  current = { name: parts[0] || 'home', parts, query, token };
  if (rail >= 0) setRail(-1);
  $$('.rig-right .cur').forEach((x) => x.classList.remove('cur'));
  say('');
  try {
    switch (parts[0]) {
      case undefined: { const h = params.get('home'); await (HOME_ALTS.includes(h) ? homeAlt(h) : h === 'list' ? home() : h === 'dash' ? homeDash() : homeStart()); break; }
      case 'benchmark': await benchmarkScreen(); break;
      case 'runs': await runsScreen(query); break;
      case 'suite': await suite(parts[1]); break;
      case 'run': await run(parts[1], parts[2], query, token); break;
      case 'data': await data(); break;
      case 'dataset': await dataset(parts[1]); break;
      case 'upload': await upload(); break;
      case 'ledger': await ledger(parts[1], query); break;
      case 'search': await search(query, token); break;
      case 'help': help(); break;
      default: setShell({ menu: '', title: 'No such screen', crumbs: [[parts.join(' / ')]] }); view().innerHTML = '<div class="callout bad"><h3>That address does not lead anywhere</h3></div>' + list('1fr', '', '<li class="row sel" data-go="#/"><span class="main">Go to Home</span></li>'); arm();
    }
  } catch (e) { if (token === current.token) fail(e, 'this screen'); }
}

// ---------- commands
function command(textIn) {
  const text = textIn.trim();
  if (!text) return;
  const [word, ...rest] = text.split(/\s+/), arg = rest.join(' '), w = word.toLowerCase();
  // each screen answers to the command on its menu key; the names of earlier versions still work
  const go = { ...Object.fromEntries(MENU.map((m) => [m.cmd, m.hash])), upload: '#/upload', ledger: '#/ledger', tests: '#/ledger', suites: '#/runs?view=suite', groups: '#/runs?view=suite', cases: '#/runs?view=cases', sweep: '#/runs?view=sweep', yours: '#/runs?view=yours' };
  if (w === 'search' || w === 'ask') { if (arg.length < 2) { location.hash = '#/search'; return say('→ Search transcripts', 'ok'); } location.hash = `#/search?q=${encodeURIComponent(arg)}`; return say('Searching…'); }
  if (go[w]) { location.hash = go[w]; const m = MENU.find((x) => x.hash === go[w]); return say(`→ ${m ? m.label : w}`, 'ok'); }
  if (w === 'back') { location.hash = parent(); return say('→ back', 'ok'); }
  if (w === 'results') { window.open('/results.html', '_blank', 'noopener'); return say('Opened the registered results in a new tab', 'ok'); }
  if (w === 'v1') { location.href = '/console.html'; return say('Opening version 1'); }
  if (w === 'looks' || (w === 'look' && !arg)) { location.href = '/console-looks.html?v=2'; return say('Opening the looks'); }
  if (w === 'look') { const l = ALL_LOOKS.find((x) => x.id === arg.toLowerCase() || x.name.toLowerCase() === arg.toLowerCase()); if (!l) return say(`No look called “${arg}”. Type looks to see them.`, 'bad'); setLook(l.id, true); if ($('#sweep')) { drawSweep(); arm(); } return say(`Look: ${l.name}`, 'ok'); }
  if (w === 'caret') {
    if (arg === 'steady' || arg === 'off') { setCaret(false); return say('The caret is steady', 'ok'); }
    if (arg === 'blink' || arg === 'on') { setCaret(true); return say('The caret fades while you are active', 'ok'); }
    return say('Type caret steady or caret blink', 'bad');
  }
  if (w === 'filter') { const f = $('#filter'); if (!f) return say('This screen has no list to filter', 'bad'); f.value = arg; f.dispatchEvent(new Event('input')); return say(arg ? `Filtered by “${arg}”` : 'Filter cleared', 'ok'); }
  const id = w === 'open' ? arg : text;
  if (/^r-[\w.-]+$/.test(id)) { location.hash = `#/run/${id}`; return say(`Opening ${id}`); }
  if (/^e-[0-9a-f]+$/.test(id)) { location.hash = `#/suite/${id}`; return say(`Opening ${id}`); }
  if (w === 'open') return say('Give a run id (r-…) or a suite run id (e-…)', 'bad');
  say(`Unknown command “${word}”. Type help.`, 'bad');
}

// ---------- input
// rail: which menu key the keyboard is on, or -1 when the keyboard is on the screen
let rail = -1;
// true when the look lays the menu keys out in a row (the Deck and Trading Desk looks)
function menuIsRow() { const s = getComputedStyle($('#menu')); return s.display === 'grid' || s.flexDirection === 'row'; }
function setRail(i) {
  rail = i;
  $$('#menu .menu-item').forEach((el, j) => el.classList.toggle('sel', j === i));
  document.body.classList.toggle('in-rail', i >= 0);
  if (i >= 0) say(`Menu: ${MENU[i].label}. Enter to open, ${menuIsRow() ? '↑' : '→'} to go back to the screen.`);
  else say('');
}
// what each switch does when one of its buttons is pressed, by the name of the switch
const SWITCHES = {
  top: (v) => { location.hash = v === 'yours' ? (memo.viewHash.yours || '#/runs?view=yours') : (memo.viewHash[memo.benchView || 'suite'] || `#/runs?view=${memo.benchView || 'suite'}`); },
  bench: (v) => { location.hash = memo.viewHash[v] || `#/runs?view=${v}`; },
  set: (v) => { location.hash = `#/runs?view=suite&set=${v}`; },
  ledger: (v) => { memo.ledgerKind = v; location.hash = `#/ledger?kind=${v}`; },
  // Search transcripts: every indexed run, or the list to choose one run from. The typed question is kept.
  askScope: (v) => { const h = searchHash({ q: typedQuestion(), scope: v === 'run' ? 'run' : '' }); if (location.hash === h) route(); else location.hash = h; },
  sweepModel: (v) => { memo.sweep.model = v; drawSweep(); arm(); },
  sweepSort: (v) => { memo.sweep.sort = v; drawSweep(); arm(); },
  sweepShow: (v) => { memo.sweep.all = v === 'all'; try { sessionStorage.setItem('ha-console2-sweep-all', memo.sweep.all ? '1' : '0'); } catch (e) { /* kept for this page only */ } drawSweep(); arm(); },
};
// Esc from a suite run returns to the screen it was first reached from, also after stepping between approaches
function noteSuiteBack(go) {
  const id = go.split('/')[2].split('?')[0];
  memo.groupBack.set(id, current.name === 'suite' ? (memo.groupBack.get(current.parts[1]) || memo.viewHash.suite || '#/runs?view=suite') : location.hash);
}
document.addEventListener('mousedown', () => { if (rail >= 0) setRail(-1); });
// before anything acts on a press: remember which control it was, so the cursor returns to it when the screen is drawn again
document.addEventListener('click', (e) => { const s = e.target.closest ? e.target.closest('.seg button, .tog, .chip, .tab') : null; if (s) memo.keep = stopKey(s); }, true);
document.addEventListener('click', (e) => {
  const t = e.target;
  if (!t.closest) return;
  const segBtn = t.closest('#view .seg button'), tog = t.closest('#view .tog'), chip = t.closest('#view .chip');
  if (segBtn) { const fn = SWITCHES[segBtn.parentElement.dataset.name]; if (fn) fn(segBtn.dataset.seg); return; }
  if (tog) { flipShow(tog.dataset.tog); route(); return; }
  if (chip && chip.dataset.hash) { location.hash = chip.dataset.hash; return; }
  const r = t.closest(ROW);
  if (r && !t.closest('a, button, summary, input')) { cursorTo(r, { scroll: false }); activate(r); return; }
  // any other control that was pressed with the mouse takes the cursor
  const s = stops().find((x) => x === t || x.contains(t));
  if (s && s.isConnected) cursorTo(s, { scroll: false, focus: false });
});
// Tab moves the keyboard focus in the same order, and the cursor goes with it
document.addEventListener('focusin', (e) => {
  const t = e.target;
  if (!t || !t.matches || t.classList.contains('sel') || t.classList.contains('cur')) return;
  if (t.matches('.rig-right a.theme-btn, #tabs .tab') || (t.closest('#view') && stops().includes(t))) cursorTo(t, { scroll: false, focus: false });
});
document.addEventListener('keydown', (e) => {
  if (e.metaKey || e.ctrlKey || e.altKey) return;
  const el = document.activeElement, tagName = el ? el.tagName : '';
  // only a field you type words into captures the keys; a file chooser or a checkbox does not
  const typing = tagName === 'TEXTAREA' || tagName === 'SELECT' || (tagName === 'INPUT' && !['file', 'checkbox', 'radio', 'button', 'submit'].includes(el.type));
  const inCmd = !!el && el.id === 'cmd';
  // the keyboard is on the menu keys: move over them, Enter chooses, Esc returns to the screen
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
    e.preventDefault();
    // leaving the command line or a filter field returns the keys to the screen; anywhere else Esc goes back one level
    if (inCmd) { el.blur(); const c = cursor(); if (c) cursorTo(c, { scroll: false }); else view().focus({ preventScroll: true }); return; }
    if (typing && el.id === 'filter') { moveLine(1); return; }
    location.hash = parent(); return;
  }
  if (inCmd) return;
  if (typing) {
    // in a field of the screen, up and down leave it; every other key belongs to the field
    if (e.key === 'ArrowDown') { e.preventDefault(); moveLine(1); } else if (e.key === 'ArrowUp') { e.preventDefault(); moveLine(-1); } else if (e.key === 'Enter' && el.id === 'filter') { e.preventDefault(); moveLine(1); }
    return;
  }
  const cur = cursor();
  switch (e.key) {
    case 'ArrowDown': case 'j': e.preventDefault(); moveLine(1); break;
    case 'ArrowUp': case 'k': e.preventDefault(); moveLine(-1); break;
    case 'PageDown': e.preventDefault(); moveLine(10); break;
    case 'PageUp': e.preventDefault(); moveLine(-10); break;
    case 'Home': { e.preventDefault(); const first = stops().find((x) => x.closest('#tabs, #view')); if (first) cursorTo(first); break; }
    case 'End': { e.preventDefault(); const ss = stops(); if (ss.length) cursorTo(ss[ss.length - 1]); break; }
    case 'ArrowRight': e.preventDefault(); moveAlong(1); break;
    case 'ArrowLeft':
      // left moves along a row of controls; at the start of a line it goes to the menu keys
      e.preventDefault();
      if (!moveAlong(-1)) setRail(Math.max(0, $$('#menu .menu-item').findIndex((m) => m.hasAttribute('aria-current'))));
      break;
    case 'Enter': case ' ':
      if (!cur) break;
      // a control that has the keyboard focus is pressed by the browser itself
      if (el === cur && ['A', 'BUTTON', 'SUMMARY'].includes(tagName)) break;
      if (el === cur && tagName === 'INPUT') break;
      if (e.key === ' ' && cur.matches(ROW)) break;
      e.preventDefault(); activate(cur); break;
    case 'Backspace': e.preventDefault(); location.hash = parent(); break;
    case '/': e.preventDefault(); $('#cmd').focus(); break;
    case '?': e.preventDefault(); location.hash = '#/help'; break;
    default: if (e.key.length === 1 && e.key >= '1' && e.key <= String(MENU.length)) { e.preventDefault(); location.hash = MENU[Number(e.key) - 1].hash; }
  }
});
$('#cmd-form').addEventListener('submit', (e) => { e.preventDefault(); const c = $('#cmd'); command(c.value); c.value = ''; c.blur(); const at = cursor(); if (at && at.isConnected && at.focus) at.focus({ preventScroll: true }); });
window.addEventListener('hashchange', route);

// ---------- look: the colour and type set. ?look=name previews one; "Use this look" on the gallery keeps one in this browser
const params = new URLSearchParams(location.search);
// The frame sits in from the window edges, so the darker page shows around it at any window size. ?inset=2 gives a
// wider margin and ?inset=0 lets the frame reach the edges. The small previews in the looks gallery keep the full frame.
if (params.get('inset') === '0' || params.has('embed')) delete document.documentElement.dataset.inset;
else document.documentElement.dataset.inset = params.get('inset') === '2' ? '2' : '1';
// ?intro=graphite or purple gives the four muted looks another entry screen (see the end of console2.css)
if (['graphite', 'purple'].includes(params.get('intro'))) document.documentElement.dataset.intro = params.get('intro');
const EMBED = params.has('embed'); // a small preview inside the gallery: never take the keyboard focus
if (EMBED) HTMLElement.prototype.focus = () => {};
const V2_LOOK = 'glassoutlineiris';   // the look version 2 opens in; version 1 keeps DEFAULT_LOOK
function setLook(id, keep) {
  const look = ALL_LOOKS.find((l) => l.id === id) || ALL_LOOKS.find((l) => l.id === V2_LOOK) || ALL_LOOKS.find((l) => l.id === DEFAULT_LOOK);
  document.documentElement.dataset.look = look.id;
  $('#looks').textContent = `Look: ${look.name}`;
  if (keep) { try { localStorage.setItem(LOOK_KEY, look.id); } catch (e) { /* not kept */ } }
  return look;
}
let savedLook = null;
try { savedLook = localStorage.getItem(LOOK_KEY); } catch (e) { /* storage is blocked: use the default look */ }
setLook(params.get('look') || savedLook);

// ---------- the colour scheme switch in the top bar: three looks under plain names. A choice is kept in this browser.
const SCHEMES = [['glassoutlineiris', 'Chroma'], ['glassoutlinemattedusk', 'Slate'], ['glassoutlinematte', 'Dark Mode']];
function drawSchemes() {
  const now = document.documentElement.dataset.look;
  $('#scheme').innerHTML = SCHEMES.map(([id, name]) => `<button type="button" data-scheme="${id}" aria-pressed="${id === now}">${name}</button>`).join('');
}
if (!EMBED) {
  $('#scheme').hidden = false;
  drawSchemes();
  $('#scheme').addEventListener('click', (e) => {
    const b = e.target.closest('button[data-scheme]');
    if (!b) return;
    setLook(b.dataset.scheme, true);
    // a ?look= in the address would bring the old look back on a reload, so it follows the choice
    if (params.has('look')) { const u = new URL(location.href); u.searchParams.set('look', b.dataset.scheme); history.replaceState(null, '', u); }
    drawSchemes();
    b.blur();
  });
}

// ---------- the caret: the small block at the start of the highlighted line fades gently, and only while the reader is active.
// The class caret-live on the body runs the fade (see console2.css). A key press, a click or a move of the pointer puts
// it on, and a timer takes it off after five idle seconds, so no animation runs on an idle screen.
// "caret steady" switches the fade off in this browser, and "caret blink" switches it back on.
const CARET_KEY = 'ha-console2-caret', CARET_IDLE_MS = 5000;
let caretFades = true, caretTimer = null, caretSeen = 0;
try { caretFades = localStorage.getItem(CARET_KEY) !== 'steady'; } catch (e) { /* storage is blocked: the caret fades */ }
function caretActive(e) {
  if (!caretFades) return;
  // a pointer on the move sends many events: one re-arm of the timer every quarter of a second is enough
  const now = Date.now();
  if (e && e.type === 'pointermove' && now - caretSeen < 250 && document.body.classList.contains('caret-live')) return;
  caretSeen = now;
  document.body.classList.add('caret-live');
  clearTimeout(caretTimer);
  caretTimer = setTimeout(() => document.body.classList.remove('caret-live'), CARET_IDLE_MS);
}
function setCaret(fades) {
  caretFades = fades;
  try { localStorage.setItem(CARET_KEY, fades ? 'blink' : 'steady'); } catch (e) { /* kept for this page only */ }
  clearTimeout(caretTimer);
  document.body.classList.remove('caret-live');
  if (fades) caretActive();
}
for (const type of ['keydown', 'click', 'pointermove']) document.addEventListener(type, caretActive, { capture: true, passive: true });
caretActive();

// ---------- clock: New York time
const tick = () => { $('#clock').textContent = `${new Date().toLocaleTimeString('en-GB', { timeZone: 'America/New_York' })} ET`; $('#keys').dataset.clock = $('#clock').textContent; };
tick(); setInterval(tick, 1000);

renderMenu();
if (!location.hash) history.replaceState(null, '', '#/');
// an entry screen, only when the address asks for one and never in a gallery preview
// The entry screen. With no parameter the console opens on Vault sign-in, which turns into the Centred card and its
// count-up reveal, once per browser tab session. ?gate=<name> shows that entry screen every time, and ?gate=none skips it.
const ENTERED_KEY = 'ha-console-entered';
let entered = false;
try { entered = sessionStorage.getItem(ENTERED_KEY) === '1'; } catch (e) { /* storage is blocked: show the entry screen each time */ }
let gateName = GATES.includes(params.get('gate')) ? params.get('gate') : null;
if (!gateName && !params.has('gate') && !entered) gateName = 'vaultreveal';
if (!EMBED && gateName) { document.addEventListener('keydown', gateKeys, true); showGate(gateName); }
// the logo and the name in the top bar bring the entry screen back at any time, and it plays as on a first visit
function replayGate() {
  if (EMBED || $('#gate') || revealing) return;
  document.addEventListener('keydown', gateKeys, true);
  showGate('vaultreveal');
  const g = $('#gate');
  if (g && !calm()) g.classList.add('g-in');
}
{
  const brand = $('.brand');
  if (brand && !EMBED) {
    brand.setAttribute('role', 'button'); brand.tabIndex = 0; brand.title = 'Show the entry screen';
    brand.addEventListener('click', replayGate);
    brand.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); e.stopPropagation(); brand.blur(); replayGate(); } });
  }
}
route();
// the counts on the keys and in the header: case runs, suite runs and datasets
bench().then((b) => { setCounts({ runs: b.totals.run_folders }); leds(true, b.totals, memo.counts.data); }).catch(() => leds(false));
api('/datasets').then((ds) => { setCounts({ data: ds.length }); if (B) leds(true, B.totals, ds.length); }).catch(() => {});
