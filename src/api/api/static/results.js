// Results dashboard. Reads one file of tier-level counts (static/data/ms3_results.json, built by
// scripts/build_dashboard_data.py) and lets the reader filter and combine them. It never runs a
// statistical test: the paired comparisons are shown as the registered analysis wrote them. The only
// arithmetic here is adding counts together and a Wilson interval for a displayed rate.

const $ = (sel, root = document) => root.querySelector(sel);
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const ARM_ORDER = ['free_agent', 'free_agent_disciplined', 'counting_only', 'kept', 'frozen'];
const GROUP_ORDER = ['no_signal', 'planted_1_to_3', 'padding', 'twin'];
const CHECK = { off: 'Off: the agent’s own picks', on: 'On: after our re-test' };
const SCREEN = { detection: 'Real signals found', false_claim_all: 'False claims, all cases', false_claim_padding: 'False claims, decoy cases', false_claim_no_signal: 'False claims, nothing to find' };
const COMBINED = '__combined__';

let D = null;
const S = { exp: 'confirmation', models: new Set(), combine: false, group: 'all', arms: new Set(), check: 'off', screen: 'detection', sort: { key: null, dir: 1 } };

// ---------- small helpers
const pct = (v, d = 1) => (v == null || Number.isNaN(v) ? 'n/a' : `${(100 * v).toFixed(d)}%`);
const pts = (v) => (v == null ? 'n/a' : `${v > 0 ? '+' : v < 0 ? '−' : ''}${Math.abs(100 * v).toFixed(1)}`);
const usd = (v) => (v == null ? 'n/a' : `$${v < 0.01 ? v.toFixed(4) : v.toFixed(3)}`);
const fmtP = (p) => (p == null ? 'n/a' : p < 0.001 ? '<0.001' : p.toFixed(3));
const modelName = (m) => (m === COMBINED ? 'Combined' : D.models[m] || m);
const armColor = (a) => `var(--c-${a})`;

function wilson(k, n) {
  if (!n) return [0, 0];
  const z = 1.96, p = k / n, d = 1 + (z * z) / n;
  const c = (p + (z * z) / (2 * n)) / d, h = (z * Math.sqrt((p * (1 - p)) / n + (z * z) / (4 * n * n))) / d;
  return [Math.max(0, c - h), Math.min(1, c + h)];
}
function niceMax(v, steps) { return steps.find((s) => s >= v) ?? steps[steps.length - 1]; }
// number of equal steps from 0 to top that gives round tick values
function tickCount(top) {
  for (const n of [5, 4, 3, 6]) { const step = top / n, mant = step / 10 ** Math.floor(Math.log10(step)); if ([1, 2, 2.5, 5].some((x) => Math.abs(mant - x) < 1e-6)) return n; }
  return 4;
}

function available(exp) {
  const rows = D.rows.filter((r) => r.experiment === exp);
  const inOrder = (order, key) => order.filter((x) => rows.some((r) => r[key] === x));
  return { models: inOrder(Object.keys(D.models), 'model'), arms: inOrder(ARM_ORDER, 'arm'), groups: inOrder(GROUP_ORDER, 'group') };
}

// one cell per (model or combined) x approach [x kind of case], with counts added together
function cells(byGroup = false) {
  const rows = D.rows.filter((r) => r.experiment === S.exp && S.models.has(r.model) && S.arms.has(r.arm) && (S.group === 'all' || r.group === S.group));
  const map = new Map();
  for (const r of rows) {
    const model = S.combine ? COMBINED : r.model;
    const key = [model, r.arm, byGroup ? r.group : ''].join('|');
    let c = map.get(key);
    if (!c) map.set(key, (c = { model, arm: r.arm, group: byGroup ? r.group : null, n: 0, false_k: 0, after_k: 0, afterKnown: true, found_k: 0, found_n: 0, found_after_k: 0, foundAfterKnown: true, cost: 0, costN: 0, sec: 0, secN: 0, found_one: null }));
    c.n += r.valid; c.false_k += r.false_k;
    if (r.false_after_k == null) c.afterKnown = false; else c.after_k += r.false_after_k;
    if (r.found_k != null) { c.found_k += r.found_k; c.found_n += r.valid; if (r.found_after_k == null) c.foundAfterKnown = false; else c.found_after_k += r.found_after_k; }
    if (r.found_one != null) c.found_one = (c.found_one || 0) + r.found_one;
    if (r.cost_per_case != null) { c.cost += r.cost_per_case * r.cases; c.costN += r.cases; }
    if (r.seconds_per_case != null) { c.sec += r.seconds_per_case * r.cases; c.secN += r.cases; }
  }
  const out = [...map.values()];
  const mi = (m) => (m === COMBINED ? -1 : Object.keys(D.models).indexOf(m));
  out.sort((a, b) => mi(a.model) - mi(b.model) || ARM_ORDER.indexOf(a.arm) - ARM_ORDER.indexOf(b.arm) || GROUP_ORDER.indexOf(a.group) - GROUP_ORDER.indexOf(b.group));
  return out;
}
// with the re-test switched on, both measures count only the picks that passed it
const falseK = (c) => (S.check === 'on' ? (c.afterKnown ? c.after_k : null) : c.false_k);
const foundK = (c) => (S.check === 'on' ? (c.foundAfterKnown ? c.found_after_k : null) : c.found_k);

// ---------- controls
function buttons(el, items, isOn, onClick, opts = {}) {
  el.innerHTML = items.map(([value, label, disabled]) => `<button type="button" data-v="${esc(value)}" aria-pressed="${isOn(value)}"${disabled ? ' disabled' : ''}${opts.tip && opts.tip(value) ? ` data-tip="${esc(opts.tip(value))}" aria-description="${esc(opts.plain(value))}"` : ''}>${opts.swatch ? `<span class="swatch" style="background:${armColor(value)}"></span>` : ''}${esc(label)}</button>`).join('');
  el.onclick = (e) => { const b = e.target.closest('button'); if (b && !b.disabled) { onClick(b.dataset.v); render(); } };
}
function toggle(set, v) { if (set.has(v)) { if (set.size > 1) set.delete(v); } else set.add(v); }

function setExperiment(exp) {
  S.exp = exp;
  const a = available(exp);
  S.models = new Set(a.models); S.arms = new Set(a.arms);
  S.group = a.groups.length === 1 ? a.groups[0] : 'all';
}

function renderControls() {
  const a = available(S.exp);
  buttons($('#ctl-exp'), Object.entries(D.experiments), (v) => v === S.exp, (v) => setExperiment(v));
  buttons($('#ctl-models'), a.models.map((m) => [m, D.models[m]]), (v) => S.models.has(v), (v) => toggle(S.models, v));
  const groups = (a.groups.length > 1 ? [['all', 'All cases']] : []).concat(a.groups.map((g) => [g, D.groups[g]]));
  const groupTip = (g) => (D.group_help?.[g] ? `<b>${esc(D.groups[g])}</b>${esc(D.group_help[g])}` : g === 'all' ? '<b>All cases</b>Every tier of this experiment added together.' : '');
  buttons($('#ctl-group'), groups, (v) => v === S.group, (v) => { S.group = v; }, { tip: groupTip, plain: (g) => D.group_help?.[g] || 'Every tier of this experiment added together.' });
  buttons($('#ctl-arms'), a.arms.map((x) => [x, D.arms[x]]), (v) => S.arms.has(v), (v) => toggle(S.arms, v), { swatch: true });
  buttons($('#ctl-check'), Object.entries(CHECK), (v) => v === S.check, (v) => { S.check = v; });
  buttons($('#ctl-screen'), Object.entries(SCREEN), (v) => v === S.screen, (v) => { S.screen = v; });
  const cb = $('#ctl-combine');
  cb.checked = S.combine; cb.disabled = S.models.size < 2;
  cb.onchange = () => { S.combine = cb.checked; render(); };
}

// ---------- charts
function svgEl(w, h, label, body) { return `<svg viewBox="0 0 ${w} ${h}" role="img" aria-label="${esc(label)}">${body}</svg>`; }

function groupedBars(el, cs, { value, lo, hi, label, tip, yFmt, steps, aria }) {
  const data = cs.filter((c) => value(c) != null);
  if (!data.length) { el.innerHTML = '<p class="empty">Nothing to show for this selection.</p>'; return; }
  const W = 640, H = 340, m = { l: 46, r: 10, t: 34, b: 40 }, iw = W - m.l - m.r, ih = H - m.t - m.b;
  const groups = [...new Set(data.map((c) => c.model))];
  const top = niceMax(Math.max(...data.map((c) => (hi ? hi(c) : value(c)))) * 1.08, steps);
  const y = (v) => m.t + ih - (Math.min(v, top) / top) * ih;
  let s = '';
  const nt = tickCount(top);
  for (let i = 0; i <= nt; i++) { const v = (top * i) / nt; s += `<line class="${i ? 'gridline' : 'base'}" x1="${m.l}" x2="${W - m.r}" y1="${y(v)}" y2="${y(v)}"/><text class="axis" x="${m.l - 8}" y="${y(v) + 4}" text-anchor="end">${esc(yFmt(v))}</text>`; }
  const gw = iw / groups.length;
  groups.forEach((g, gi) => {
    const bars = data.filter((c) => c.model === g);
    const bw = Math.min(54, (gw * 0.84) / bars.length), gap = Math.min(8, bw * 0.14), x0 = m.l + gi * gw + (gw - bars.length * bw) / 2;
    bars.forEach((c, bi) => {
      const v = value(c), x = x0 + bi * bw + gap / 2, w = bw - gap, yy = y(v), hh = Math.max(m.t + ih - yy, 1.5), cx = x + w / 2;
      s += `<rect class="mark" x="${x}" y="${m.t + ih - hh}" width="${w}" height="${hh}" rx="3" style="fill:${armColor(c.arm)}" data-tip="${esc(tip(c))}"/>`;
      let labelY = yy - 6;
      if (lo && hi) { s += `<line class="err" x1="${cx}" x2="${cx}" y1="${y(lo(c))}" y2="${y(hi(c))}"/>`; labelY = y(hi(c)) - 5; }
      s += `<text class="vlabel" x="${cx}" y="${Math.max(labelY, 10)}" text-anchor="middle">${esc(label(c))}</text>`;
    });
    s += `<text class="glabel" x="${m.l + gi * gw + gw / 2}" y="${H - 14}" text-anchor="middle">${esc(modelName(g))}</text>`;
  });
  el.innerHTML = svgEl(W, H, aria, s);
}

function tradeChart(el, cs) {
  const data = cs.filter((c) => c.found_n > 0 && falseK(c) != null && foundK(c) != null);
  if (!data.length) { el.innerHTML = '<p class="empty">These cases have no real signal to find, so there is no trade to plot.</p>'; return; }
  const W = 640, H = 330, m = { l: 52, r: 18, t: 16, b: 46 }, iw = W - m.l - m.r, ih = H - m.t - m.b;
  const xs = data.map((c) => falseK(c) / c.n), ys = data.map((c) => foundK(c) / c.found_n);
  const xTop = niceMax(Math.max(...xs) * 115, [5, 10, 15, 20, 30, 40, 50, 60, 80, 100]) / 100;
  const yBot = Math.max(0, Math.floor((Math.min(...ys) * 100 - 8) / 10) * 10) / 100;
  const x = (v) => m.l + (v / xTop) * iw, y = (v) => m.t + ih - ((v - yBot) / (1 - yBot)) * ih;
  let s = '';
  const nx = tickCount(xTop), ny = tickCount(1 - yBot);
  for (let i = 0; i <= ny; i++) { const yv = yBot + ((1 - yBot) * i) / ny; s += `<line class="${i ? 'gridline' : 'base'}" x1="${m.l}" x2="${W - m.r}" y1="${y(yv)}" y2="${y(yv)}"/><text class="axis" x="${m.l - 8}" y="${y(yv) + 4}" text-anchor="end">${pct(yv, 0)}</text>`; }
  for (let i = 0; i <= nx; i++) { const xv = (xTop * i) / nx; s += `<line class="${i ? 'gridline' : 'base'}" y1="${m.t}" y2="${m.t + ih}" x1="${x(xv)}" x2="${x(xv)}"/><text class="axis" x="${x(xv)}" y="${m.t + ih + 16}" text-anchor="middle">${pct(xv, 0)}</text>`; }
  s += `<text class="axis" x="${m.l + iw / 2}" y="${H - 6}" text-anchor="middle">Cases with a false claim (lower is better)</text>`;
  s += `<text class="axis" transform="translate(13 ${m.t + ih / 2}) rotate(-90)" text-anchor="middle">Real signals found (higher is better)</text>`;
  data.forEach((c) => {
    const px = x(falseK(c) / c.n), py = y(foundK(c) / c.found_n);
    const tip = `<b>${esc(D.arms[c.arm])} · ${esc(modelName(c.model))}</b>False claims ${falseK(c)} of ${c.n} (${pct(falseK(c) / c.n)})<br>Signals found ${foundK(c)} of ${c.found_n} (${pct(foundK(c) / c.found_n)})`;
    s += `<circle class="mark" cx="${px}" cy="${py}" r="8" style="fill:${armColor(c.arm)};stroke:var(--surface);stroke-width:2" data-tip="${esc(tip)}"/>`;
    const crowded = data.some((o) => o !== c && x(falseK(o) / o.n) > px && x(falseK(o) / o.n) - px < 70 && Math.abs(y(foundK(o) / o.found_n) - py) < 13);
    s += `<text class="vlabel" x="${crowded ? px - 12 : px + 12}" y="${py + 4}" text-anchor="${crowded ? 'end' : 'start'}">${esc(modelName(c.model))}</text>`;
  });
  el.innerHTML = svgEl(W, H, 'False claims against real signals found, one point per approach and model', s);
}

function screenChart(el) {
  if (!D.screen) { el.innerHTML = '<p class="empty">No screen data.</p>'; return; }
  const rows = D.screen.factors.map((f) => ({ f, o: f[S.screen] })).sort((a, b) => b.o.effect - a.o.effect);
  const W = 900, rowH = 38, m = { l: 300, r: 190, t: 8, b: 26 }, H = m.t + m.b + rows.length * rowH, iw = W - m.l - m.r;
  const lo = Math.min(0, ...rows.map((r) => r.o.ci95[0])), hi = Math.max(0, ...rows.map((r) => r.o.ci95[1])), pad = (hi - lo) * 0.04 || 0.01;
  const x = (v) => m.l + ((v - (lo - pad)) / (hi - lo + 2 * pad)) * iw;
  let s = `<line class="base" x1="${x(0)}" x2="${x(0)}" y1="${m.t}" y2="${H - m.b}"/><text class="axis" x="${x(0)}" y="${H - 8}" text-anchor="middle">0</text>`;
  rows.forEach((r, i) => {
    const cy = m.t + i * rowH + rowH / 2, e = r.o.effect, clear = r.o.p_holm != null && r.o.p_holm < 0.05;
    const tip = `<b>${esc(r.f.label)}</b>${esc(r.f.name)}: ${esc(r.f.plus)} against ${esc(r.f.minus)}<br>Effect ${pts(e)} points (95% interval ${pts(r.o.ci95[0])} to ${pts(r.o.ci95[1])})<br>Adjusted p ${fmtP(r.o.p_holm)}`;
    s += `<text class="glabel" x="${m.l - 12}" y="${cy + 4}" text-anchor="end">${esc(r.f.label)}</text>`;
    s += `<rect class="mark" x="${Math.min(x(0), x(e))}" y="${cy - 9}" width="${Math.max(Math.abs(x(e) - x(0)), 1.5)}" height="18" rx="3" style="fill:${clear ? 'var(--c-frozen)' : 'var(--muted)'};opacity:${clear ? 1 : 0.55}" data-tip="${esc(tip)}"/>`;
    s += `<line class="err" x1="${x(r.o.ci95[0])}" x2="${x(r.o.ci95[1])}" y1="${cy}" y2="${cy}"/>`;
    s += `<text class="vlabel" x="${W - m.r + 12}" y="${cy + 4}">${pts(e)} points · ${clear ? 'clear' : 'not clear'}</text>`;
  });
  el.innerHTML = svgEl(W, H, `Effect of each setting on ${SCREEN[S.screen]}`, s);
}

// ---------- tiles, verdict, notes
function renderTiles(all) {
  const el = $('#tiles');
  const pipeArm = S.arms.has('frozen') ? 'frozen' : S.arms.has('kept') ? 'kept' : null;
  const zero = { n: 0, false_k: 0, after_k: 0, afterKnown: true, found_k: 0, found_n: 0, found_after_k: 0, foundAfterKnown: true, cost: 0, costN: 0 };
  const sum = (arm) => all.filter((c) => c.arm === arm).reduce((t, c) => ({ n: t.n + c.n, false_k: t.false_k + c.false_k, after_k: t.after_k + c.after_k, afterKnown: t.afterKnown && c.afterKnown, found_k: t.found_k + c.found_k, found_n: t.found_n + c.found_n, found_after_k: t.found_after_k + c.found_after_k, foundAfterKnown: t.foundAfterKnown && c.foundAfterKnown, cost: t.cost + c.cost, costN: t.costN + c.costN }), zero);
  if (!pipeArm || !S.arms.has('free_agent')) { $('#tiles-caption').textContent = ''; el.innerHTML = '<div class="tile"><h3>Pipeline against free agent</h3><p class="vs">Select both the free agent and the pipeline to see the headline comparison.</p></div>'; return; }
  $('#tiles-caption').textContent = `Headline: ${D.arms[pipeArm]} against ${D.arms.free_agent}, over ${[...S.models].map((x) => D.models[x]).join(' and ')}${S.models.size > 1 ? ' together' : ''}, ${S.group === 'all' ? 'all kinds of case' : D.groups[S.group].toLowerCase()}. Our re-test is ${S.check === 'on' ? 'on' : 'off'}.`;
  const p = sum(pipeArm), f = sum('free_agent');
  const tile = (title, pv, fv, show, lowerIsBetter, diffFmt) => {
    if (pv == null || fv == null) return `<div class="tile"><h3>${esc(title)}</h3><div class="big">n/a</div><div class="vs">Not measured for this selection.</div></div>`;
    const d = pv - fv, good = lowerIsBetter ? d < 0 : d > 0;
    return `<div class="tile"><h3>${esc(title)}</h3><div class="big">${esc(show(pv))}</div><div class="vs">pipeline, against ${esc(show(fv))} for the free agent</div><div class="delta ${d === 0 ? '' : good ? 'good' : 'bad'}">${d === 0 ? 'No difference' : `${esc(diffFmt(d))} · ${good ? 'better' : 'worse'}`}</div></div>`;
  };
  const ptsFmt = (d) => `${pts(d)} points`;
  const rate = (k, n) => (k == null || !n ? null : k / n);
  const retest = f.afterKnown && f.n
    ? `<div class="tile"><h3>Our re-test, on the free agent</h3><div class="big">${f.false_k}<span class="arrow">→</span>${f.after_k}</div><div class="vs">cases with a false claim, before and after</div><div class="delta">${f.foundAfterKnown && f.found_n ? `Real signals found: ${f.found_k} → ${f.found_after_k} of ${f.found_n}` : 'No real signal in these cases'}</div></div>`
    : '<div class="tile"><h3>Our re-test, on the free agent</h3><div class="big">n/a</div><div class="vs">Not measured for this selection.</div></div>';
  el.innerHTML = [
    tile('Cases with a false claim', rate(falseK(p), p.n), rate(falseK(f), f.n), pct, true, ptsFmt),
    tile('Real signals found', rate(foundK(p), p.found_n), rate(foundK(f), f.found_n), pct, false, ptsFmt),
    retest,
    tile('Cost per case', p.costN ? p.cost / p.costN : null, f.costN ? f.cost / f.costN : null, usd, true, (d) => `${d > 0 ? '+' : '−'}${usd(Math.abs(d))}`),
  ].join('');
}

function renderVerdict() {
  const el = $('#verdict');
  if (S.exp !== 'confirmation') { el.innerHTML = `<strong>Exploratory</strong><span>${S.exp === 'practice' ? 'These 60 cases were used to choose the pipeline’s settings, so they flatter it.' : 'A first look at 20 cases. No registered test.'}</span>`; return; }
  el.innerHTML = [...S.models].map((m) => { const v = D.verdicts[m]; return v ? `<strong>${esc(D.models[m])}: main test ${esc(v.H2)}</strong>` : ''; }).join('') + '<span>Main test: fewer false claims than the free agent on decoy cases, fixed before the runs.</span>';
}

function renderNote(all) {
  const notes = [D.experiment_notes?.[S.exp] || ''];
  if (S.combine) notes.push('Models are combined by adding their counts. The registered analysis never pools models, so read combined figures as a description.');
  const byModel = new Map();
  all.forEach((c) => byModel.set(c.model, Math.max(byModel.get(c.model) || 0, c.n)));
  const short = [...new Set(all.filter((c) => c.n < byModel.get(c.model)).map((c) => D.arms[c.arm]))];
  if (short.length) notes.push(`${short.join(' and ')} ran on fewer cases than the other approaches in this selection. Compare it within one kind of case.`);
  if (S.check === 'on') notes.push('Re-test on: every chart counts only the picks that passed our software’s test on unseen data. The agents did not run this test and did not know about it.');
  else notes.push('Re-test off: every chart shows what each approach picked on its own.');
  $('#scope-note').textContent = notes.filter(Boolean).join(' ');
}

// ---------- tables
function sortable(table, head, rows, key) {
  const st = S.sort[key] || (S.sort[key] = { col: null, dir: 1 });
  if (st.col != null) rows = [...rows].sort((a, b) => { const x = a[st.col].s, y = b[st.col].s; return (typeof x === 'number' && typeof y === 'number' ? x - y : String(x).localeCompare(String(y))) * st.dir; });
  table.innerHTML = `<thead><tr>${head.map((h, i) => `<th scope="col" tabindex="0" data-sort="${i}" class="${h.num ? 'num' : ''}"${st.col === i ? ` aria-sort="${st.dir > 0 ? 'ascending' : 'descending'}"` : ''}>${esc(h.t)}</th>`).join('')}</tr></thead><tbody>${rows.map((r) => `<tr>${r.map((c, i) => `<td class="${head[i].num ? 'num' : ''}${head[i].wrap ? ' wrap' : ''}">${c.h ?? esc(c.t)}</td>`).join('')}</tr>`).join('')}</tbody>`;
  const act = (e) => { const th = e.target.closest('th[data-sort]'); if (!th || (e.type === 'keydown' && e.key !== 'Enter' && e.key !== ' ')) return; const i = Number(th.dataset.sort); st.dir = st.col === i ? -st.dir : 1; st.col = i; render(); };
  table.onclick = act; table.onkeydown = act;
}
const cell = (t, s) => ({ t: String(t), s: s === undefined ? String(t) : s });

function mainTable() {
  const rows = cells(true);
  const head = [{ t: 'Model' }, { t: 'Approach' }, { t: 'Tier and kind of case' }, { t: 'Cases', num: 1 }, { t: 'False claims', num: 1 }, { t: 'Rate', num: 1 }, { t: '95% interval', num: 1 }, { t: 'False claims after re-test', num: 1 }, { t: 'Signals found', num: 1 }, { t: 'Rate', num: 1 }, { t: 'Signals found after re-test', num: 1 }, { t: 'Cost per case', num: 1 }, { t: 'Seconds per case', num: 1 }];
  const body = rows.map((c) => {
    const [lo, hi] = wilson(c.false_k, c.n);
    return [cell(modelName(c.model)), cell(D.arms[c.arm]), { t: `${D.group_tiers?.[c.group] || ''}: ${D.groups[c.group]}`, s: GROUP_ORDER.indexOf(c.group), h: `<span data-tip="${esc(`<b>${esc(D.groups[c.group])}</b>${esc(D.group_help?.[c.group] || '')}`)}"><span class="tierno">${esc(D.group_tiers?.[c.group] || '')}</span> · ${esc(D.groups[c.group])}</span>` }, cell(c.n, c.n), cell(c.false_k, c.false_k), cell(pct(c.false_k / c.n), c.false_k / c.n), cell(`${pct(lo)} to ${pct(hi)}`, lo),
      cell(c.afterKnown ? c.after_k : 'n/a', c.afterKnown ? c.after_k : -1), cell(c.found_n ? `${c.found_k} of ${c.found_n}` : 'n/a', c.found_n ? c.found_k : -1), cell(c.found_n ? pct(c.found_k / c.found_n) : 'n/a', c.found_n ? c.found_k / c.found_n : -1), cell(c.found_n && c.foundAfterKnown ? `${c.found_after_k} of ${c.found_n}` : 'n/a', c.found_n && c.foundAfterKnown ? c.found_after_k : -1),
      cell(c.costN ? usd(c.cost / c.costN) : 'n/a', c.costN ? c.cost / c.costN : -1), cell(c.secN ? (c.sec / c.secN).toFixed(1) : 'n/a', c.secN ? c.sec / c.secN : -1)];
  });
  sortable($('#tbl'), head, body, 'main');
  $('#csv').onclick = () => {
    const csv = [head.map((h) => h.t), ...body.map((r) => r.map((c) => c.t))].map((r) => r.map((v) => `"${String(v).replace(/"/g, '""')}"`).join(',')).join('\n');
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([csv], { type: 'text/csv' })); a.download = `honest-alpha-${S.exp}.csv`; a.click(); URL.revokeObjectURL(a.href);
  };
}

function retestTable(all) {
  const head = [{ t: 'Model' }, { t: 'Approach' }, { t: 'Cases', num: 1 }, { t: 'False claims: own picks', num: 1 }, { t: 'False claims: after re-test', num: 1 }, { t: 'Signals found: own picks', num: 1 }, { t: 'Signals found: after re-test', num: 1 }, { t: 'Real signals the re-test removed', num: 1 }];
  const kn = (k, n) => `${k} of ${n} (${pct(k / n)})`;
  const body = all.map((c) => [cell(modelName(c.model)), cell(D.arms[c.arm]), cell(c.n, c.n), cell(kn(c.false_k, c.n), c.false_k / c.n), cell(c.afterKnown ? kn(c.after_k, c.n) : 'n/a', c.afterKnown ? c.after_k / c.n : -1),
    cell(c.found_n ? kn(c.found_k, c.found_n) : 'n/a', c.found_n ? c.found_k / c.found_n : -1), cell(c.found_n && c.foundAfterKnown ? kn(c.found_after_k, c.found_n) : 'n/a', c.found_n && c.foundAfterKnown ? c.found_after_k / c.found_n : -1),
    cell(c.found_n && c.foundAfterKnown ? c.found_k - c.found_after_k : 'n/a', c.found_n && c.foundAfterKnown ? c.found_k - c.found_after_k : -1)]);
  sortable($('#retest'), head, body, 'retest');
}

function comparisonTable() {
  const groupsOk = (g) => S.group === 'all' || g === S.group;
  const list = D.comparisons.filter((c) => c.experiment === S.exp && S.models.has(c.model) && groupsOk(c.group) && (c.baseline == null || S.arms.has(c.baseline) || c.role === 'cross-model'));
  const table = $('#cmp');
  if (!list.length) { table.innerHTML = '<tbody><tr><td>No paired test in the registered analysis for this selection.</td></tr></tbody>'; return; }
  const head = [{ t: 'Model' }, { t: 'Measure', wrap: 1 }, { t: 'Pipeline against' }, { t: 'Cases', num: 1 }, { t: 'Pipeline', num: 1 }, { t: 'Other', num: 1 }, { t: 'Difference', num: 1 }, { t: '95% interval', num: 1 }, { t: 'Cases that changed: pipeline only / other only', num: 1 }, { t: 'p', num: 1 }, { t: 'Reading' }];
  const body = list.map((c) => {
    const other = c.baseline_model !== c.model ? `${D.arms[c.baseline] || 'Free agent'} on ${D.models[c.baseline_model]}` : D.arms[c.baseline] || 'Free agent';
    const clear = c.p != null && c.p < 0.05;
    const reading = c.not_computed ? 'Not computed' : clear ? `Clear: pipeline ${c.difference < 0 ? 'lower' : 'higher'}` : 'Not clear';
    return [cell(D.models[c.model]), cell(c.label + (c.role === 'primary' ? ' (the main test)' : '')), cell(other), cell(c.n_pairs, c.n_pairs), cell(pct(c.variant_rate), c.variant_rate), cell(pct(c.baseline_rate), c.baseline_rate),
      cell(`${pts(c.difference)} points`, c.difference), cell(c.ci95 ? `${pts(c.ci95[0])} to ${pts(c.ci95[1])}` : 'n/a', c.ci95 ? c.ci95[0] : 0), cell(`${c.variant_only} / ${c.baseline_only}`, c.variant_only - c.baseline_only), cell(fmtP(c.p), c.p ?? 2),
      { t: reading, s: reading, h: `<span class="tagc${clear ? ' clear' : ''}">${esc(reading)}</span>` }];
  });
  sortable(table, head, body, 'cmp');
}

function replayTable() {
  const table = $('#replay');
  if (!D.replay) { table.innerHTML = '<tbody><tr><td>No replay data.</td></tr></tbody>'; return; }
  const names = { as_run: 'As run, with the rising bar', flat_later_kept: 'Fixed bar, later steps kept', flat_only: 'Fixed bar, nothing else' };
  const head = ['Model', 'Rule', 'False claims, nothing to find', 'Signals found, one real signal', 'False claims, decoy cases'];
  const rows = D.replay.flatMap((r) => Object.entries(r.rules).map(([rule, g]) => [D.models[r.model] || r.model, names[rule] || rule,
    `${g.no_signal.false_claim} of ${g.no_signal.cases} (${pct(g.no_signal.false_claim / g.no_signal.cases)})`,
    `${g.planted_1_to_3.found} of ${g.planted_1_to_3.cases} (${pct(g.planted_1_to_3.found / g.planted_1_to_3.cases)})`,
    `${g.padding.false_claim} of ${g.padding.cases} (${pct(g.padding.false_claim / g.padding.cases)})`]));
  table.innerHTML = `<thead><tr>${head.map((h, i) => `<th scope="col" class="${i > 1 ? 'num' : ''}">${esc(h)}</th>`).join('')}</tr></thead><tbody>${rows.map((r) => `<tr>${r.map((v, i) => `<td class="${i > 1 ? 'num' : ''}">${esc(v)}</td>`).join('')}</tr>`).join('')}</tbody>`;
}

function auditTable() {
  const table = $('#audit');
  if (!D.audit) { table.innerHTML = '<tbody><tr><td>No audit data.</td></tr></tbody>'; return; }
  const cols = [['runs', 'Runs'], ['share_more_than_one_stat_command', 'More than one round of tests', pct], ['median_result_lines', 'Results seen per run (median)'], ['runs_stating_a_test_count', 'Runs that stated a test count'],
    ['runs_with_far_more_results_than_stated', 'Saw far more results than stated'], ['runs_reaching_outside_workspace', 'Read outside their folder'], ['claims', 'Claims made'], ['claims_below_2_81', 'Claims under the bar of 2.81']];
  table.innerHTML = `<thead><tr><th scope="col">Approach</th>${cols.map((c) => `<th scope="col" class="num">${esc(c[1])}</th>`).join('')}</tr></thead><tbody>${Object.entries(D.audit).map(([label, a]) => `<tr><td>${esc(label)}</td>${cols.map((c) => `<td class="num">${esc(c[2] ? c[2](a[c[0]], 0) : a[c[0]])}</td>`).join('')}</tr>`).join('')}</tbody>`;
}

// ---------- render
function render() {
  renderControls();
  const all = cells(false);
  renderVerdict(); renderNote(all); renderTiles(all);
  const on = S.check === 'on';
  $('#t-false').textContent = on ? 'Cases with a false claim, after our re-test' : 'Cases with a false claim';
  $('#t-found').textContent = on ? 'Cases with every real signal found, after our re-test' : 'Cases with every real signal found';
  $('#s-false').textContent = `Share of cases where the approach reported a variable that is not a real predictor${on ? ' and that pick also passed our re-test' : ''}. Lower is better. Lines are 95% intervals.`;
  $('#s-found').textContent = `Share of cases with a planted signal where every real signal was reported${on ? ' and passed our re-test' : ''}. Higher is better. Lines are 95% intervals.`;
  const tipRate = (name, k, n, c) => `<b>${esc(D.arms[c.arm])} · ${esc(modelName(c.model))}</b>${name}: ${k} of ${n} (${pct(k / n)})<br>95% interval ${pct(wilson(k, n)[0])} to ${pct(wilson(k, n)[1])}${on ? '<br>After our re-test on unseen data' : '<br>The approach’s own picks'}`;
  const pctSteps = [5, 10, 20, 30, 40, 50, 60, 80, 100].map((v) => v / 100);
  groupedBars($('#chart-false'), all, { value: (c) => (falseK(c) == null ? null : falseK(c) / c.n), lo: (c) => wilson(falseK(c), c.n)[0], hi: (c) => wilson(falseK(c), c.n)[1], label: (c) => `${falseK(c)}/${c.n}`, tip: (c) => tipRate('Cases with a false claim', falseK(c), c.n, c), yFmt: (v) => pct(v, 0), steps: pctSteps, aria: 'Cases with a false claim, by model and approach' });
  if (all.some((c) => c.found_n > 0)) {
    groupedBars($('#chart-found'), all, { value: (c) => (c.found_n && foundK(c) != null ? foundK(c) / c.found_n : null), lo: (c) => wilson(foundK(c), c.found_n)[0], hi: (c) => wilson(foundK(c), c.found_n)[1], label: (c) => `${foundK(c)}/${c.found_n}`, tip: (c) => tipRate('Every real signal found', foundK(c), c.found_n, c) + (c.found_one != null && !on ? `<br>Found one of the two: ${c.found_one}` : ''), yFmt: (v) => pct(v, 0), steps: [1], aria: 'Cases with every real signal found, by model and approach' });
  } else $('#chart-found').innerHTML = '<p class="empty">These cases have no real signal to find.</p>';
  tradeChart($('#chart-trade'), all);
  const costTop = Math.max(0, ...all.filter((c) => c.costN).map((c) => c.cost / c.costN));
  groupedBars($('#chart-cost'), all, { value: (c) => (c.costN ? c.cost / c.costN : null), label: (c) => usd(c.cost / c.costN), tip: (c) => `<b>${esc(D.arms[c.arm])} · ${esc(modelName(c.model))}</b>${usd(c.cost / c.costN)} per case${c.secN ? `<br>${(c.sec / c.secN).toFixed(1)} seconds per case` : ''}`, yFmt: (v) => `$${v.toFixed(v < 0.02 ? 3 : 2)}`, steps: [0.002, 0.005, 0.01, 0.02, 0.05, 0.1, 0.15, 0.2, 0.5, 1].filter((s) => s >= costTop * 1.08).concat([1]), aria: 'Model cost per case, by model and approach' });
  $('#legend').innerHTML = ARM_ORDER.filter((a) => S.arms.has(a) && all.some((c) => c.arm === a)).map((a) => `<span><i class="swatch" style="background:${armColor(a)}"></i>${esc(D.arms[a])}</span>`).join('');
  retestTable(all); mainTable(); comparisonTable(); screenChart($('#chart-screen')); replayTable(); auditTable();
  $('#foot').textContent = `Built from commit ${D.built_from_commit || 'unknown'}. Sources: ${Object.values(D.sources).join(', ')}. Tier-level counts only; no case-level result is served.`;
}

// ---------- tooltip (pointer and keyboard users also have the tables)
const tipEl = $('#tip');
document.addEventListener('mousemove', (e) => {
  const t = e.target.closest ? e.target.closest('[data-tip]') : null;
  if (!t) { tipEl.hidden = true; return; }
  tipEl.innerHTML = t.dataset.tip; tipEl.hidden = false;   // data-tip is built from escaped values in this file
  const pad = 14, r = tipEl.getBoundingClientRect();
  tipEl.style.left = `${Math.min(e.clientX + pad, window.innerWidth - r.width - 8)}px`;
  tipEl.style.top = `${Math.min(e.clientY + pad, window.innerHeight - r.height - 8)}px`;
});

function tiersDialog() {
  const dlg = $('#tiers-dialog');
  const head = ['Tier', 'Kind of case', 'What is planted', 'Signal strength', 'An ideal single test finds it', 'What it measures', 'New cases', 'Practice cases'];
  $('#tiers-table').innerHTML = `<thead><tr>${head.map((h) => `<th scope="col">${esc(h)}</th>`).join('')}</tr></thead><tbody>${(D.tiers || []).map((t) => `<tr><td class="nowrap tierno">Tier ${t.tier}</td><td>${esc(t.name)}</td><td>${esc(t.planted)}</td><td class="nowrap">${esc(t.strength)}</td><td class="nowrap">${esc(t.ideal || 'n/a')}</td><td>${esc(t.measures)}</td><td class="num">${t.new_cases}</td><td class="num">${t.practice_cases}</td></tr>`).join('')}</tbody>`;
  $('#tiers-foot').textContent = 'The dashboard groups tiers 1, 2 and 3 as “One real signal” because the registered analysis reports them together. “Target t” is the planted signal’s intended t-statistic on the held-back months. Tiers 5 and 6 are exploratory and ran on Opus only.';
  $('#tiers-open').onclick = () => dlg.showModal();
  $('#tiers-close').onclick = () => dlg.close();
  dlg.onclick = (e) => { if (e.target === dlg) dlg.close(); };
}

async function main() {
  try {
    const res = await fetch('/static/data/ms3_results.json');
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    D = await res.json();
  } catch (err) {
    $('#tiles').innerHTML = `<div class="tile"><h3>Could not load the results</h3><p class="vs">${esc(err.message)}. Build the data file with scripts/build_dashboard_data.py.</p></div>`;
    return;
  }
  setExperiment('confirmation');
  tiersDialog();
  render();
}
main();
