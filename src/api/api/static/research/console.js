// Honest Alpha research console: upload a dataset, run an investigation, read the findings, run the held-back check.
(() => {
  'use strict';

  // ---------- small helpers ----------
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const esc = (v) => String(v ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const n0 = (v) => (v == null || Number.isNaN(Number(v)) ? '–' : Number(v).toLocaleString('en-US'));
  const f3 = (v) => (v == null || Number.isNaN(Number(v)) ? '–' : Number(v).toFixed(3));
  const f2 = (v) => (v == null || Number.isNaN(Number(v)) ? '–' : Number(v).toFixed(2));
  const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  const month = (m) => (m ? `${MONTHS[(Number(m) % 100) - 1] || '?'} ${Math.floor(Number(m) / 100)}` : '–');
  const when = (iso) => {
    if (!iso) return '–';
    const d = new Date(iso);
    return Number.isNaN(d.getTime()) ? '–' : d.toLocaleString('en-GB', { day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' });
  };
  const short = (id) => String(id || '').slice(0, 14);
  const plural = (n, one, many) => `${n0(n)} ${Number(n) === 1 ? one : many || one + 's'}`;
  const pretty = (s) => String(s || '').replace(/_/g, ' ').replace(/^./, (c) => c.toUpperCase());

  // the bar: a two-sided Bonferroni correction at 5% over the number of counted tests
  const S = { caps: {}, gen: 0, poll: null, names: {}, upload: null };
  try { S.names = JSON.parse(localStorage.getItem('honest-alpha-dataset-names') || '{}') || {}; } catch { S.names = {}; }
  const saveName = (hash, name) => { S.names[hash] = name; try { localStorage.setItem('honest-alpha-dataset-names', JSON.stringify(S.names)); } catch { /* kept for this page only */ } };
  const dsName = (d) => (d ? S.names[d.dataset_hash] || d.case_id || short(d.dataset_hash) : 'Dataset');
  const isResearch = (r) => String(r.case_id || '').startsWith('u-');

  // ---------- server ----------
  let token = '';
  const secure = () => location.protocol === 'https:' || ['localhost', '127.0.0.1'].includes(location.hostname);
  const fail = (message, extra = {}) => Object.assign(new Error(message), extra);
  async function api(path, opts = {}) {
    const write = !['GET', 'HEAD', 'OPTIONS'].includes((opts.method || 'GET').toUpperCase());
    if (write && S.caps.write_access_required) {
      if (!secure()) throw fail('Use the secure HTTPS address to make changes.');
      if (!(await login())) throw fail('No access code was given, so nothing was changed.');
      opts = { ...opts, headers: { ...opts.headers, Authorization: `Bearer ${token}` } };
    }
    const ctl = new AbortController();
    const timer = setTimeout(() => ctl.abort(), 90000);
    let res;
    try { res = await fetch(path, { ...opts, signal: ctl.signal }); } catch (e) { throw fail(e.name === 'AbortError' ? 'The server took too long to answer.' : 'The server could not be reached.'); } finally { clearTimeout(timer); }
    if (res.status === 401) token = '';
    const body = await res.json().catch(() => null);
    if (!res.ok) throw fail(body?.detail || (res.status === 401 ? 'That access code was not accepted.' : body?.problems ? 'The file was not accepted.' : `The request failed (${res.status}).`), { status: res.status, body });
    return body;
  }

  // ---------- overlays ----------
  const toast = (text) => { const t = $('#toast'); t.textContent = text; t.hidden = false; clearTimeout(toast.t); toast.t = setTimeout(() => { t.hidden = true; }, 5000); };
  function dialog(html, onOpen) {
    const d = $('#dialog');
    d.innerHTML = `<form method="dialog">${html}</form>`;
    return new Promise((resolve) => {
      d.addEventListener('close', () => resolve(d.returnValue), { once: true });
      d.returnValue = '';
      d.showModal();
      if (onOpen) onOpen(d);
    });
  }
  async function askToken(problem) {
    let value = '';
    const out = await dialog(`
      <h2>Log in</h2>
      <p>Enter the operator access code to upload data, start an investigation or run the held-back check. The code is kept for this page only.</p>
      ${problem ? `<p class="note bad" role="alert">${esc(problem)}</p>` : ''}
      <div class="field"><label for="tok">Access code</label><input id="tok" type="password" autocomplete="off" required></div>
      <div class="row"><button class="btn" value="" formnovalidate>Cancel</button><button class="btn primary" value="ok">Log in</button></div>`,
    (d) => { const i = $('#tok', d); i.focus(); i.addEventListener('input', () => { value = i.value.trim(); }); });
    return out === 'ok' ? value : '';
  }
  // Asks for the access code until the server accepts one or the visitor cancels. True when logged in.
  let asking = null;
  function login() {
    if (!S.caps.write_access_required || token) return Promise.resolve(true);
    if (!asking) asking = (async () => {
      let problem = secure() ? '' : 'Use the secure HTTPS address to log in.';
      for (;;) {
        const code = await askToken(problem);
        if (!code) return false;
        if (!secure()) continue;
        let res = null;
        try { res = await fetch('/access', { method: 'POST', headers: { Authorization: `Bearer ${code}` } }); } catch (e) { /* no answer */ }
        if (res && res.ok) { token = code; return true; }
        problem = !res ? 'The server could not be reached.' : res.status === 401 ? 'That access code was not accepted.' : `The request failed (${res.status}).`;
      }
    })().finally(() => { asking = null; });
    return asking;
  }

  // ---------- shared pieces ----------
  const BADGE = { good: 'good', warn: 'warn', bad: 'bad', live: 'live' };
  const badge = (text, tone) => `<span class="badge ${BADGE[tone] || ''}">${esc(text)}</span>`;
  const ICON = {
    flask: '<path d="M6 2h4M6.8 2v4L3.3 12.4A1.1 1.1 0 0 0 4.3 14h7.4a1.1 1.1 0 0 0 1-1.6L9.2 6V2M5 10h6"/>',
    data: '<ellipse cx="8" cy="4" rx="5" ry="2"/><path d="M3 4v8c0 1.1 2.2 2 5 2s5-.9 5-2V4M3 8c0 1.1 2.2 2 5 2s5-.9 5-2"/>',
    list: '<path d="M6 4h7.5M6 8h7.5M6 12h7.5M2.6 4h.8M2.6 8h.8M2.6 12h.8"/>',
    search: '<circle cx="7" cy="7" r="4.2"/><path d="m10.2 10.2 3.3 3.3"/>',
    bars: '<path d="M2.5 13.5h11M4.5 11V7.5M8 11V3.5M11.5 11V6"/>',
    book: '<path d="M3 2.5h7.5A2.5 2.5 0 0 1 13 5v8.5H5.2A2.2 2.2 0 0 1 3 11.3zM3 11.3a2.2 2.2 0 0 1 2.2-2.2H13"/>',
    plus: '<path d="M8 3.5v9M3.5 8h9"/>',
    download: '<path d="M8 2.5V10m0 0L5 7.2M8 10l3-2.8M3 13.2h10"/>',
    copy: '<rect x="5.5" y="5.5" width="8" height="8" rx="1.5"/><path d="M10.5 3.5v-.3A1.2 1.2 0 0 0 9.3 2H3.2A1.2 1.2 0 0 0 2 3.2v6.1a1.2 1.2 0 0 0 1.2 1.2h.3"/>',
    check: '<path d="m3.5 8.5 3 3 6-7"/>',
    lock: '<rect x="3.5" y="7" width="9" height="6.5" rx="1.5"/><path d="M5.5 7V5a2.5 2.5 0 0 1 5 0v2"/>',
  };
  const ic = (n) => `<svg class="ic" viewBox="0 0 16 16" aria-hidden="true">${ICON[n] || ''}</svg>`;
  const src = (path, left = '', label = path) => `<div class="card-foot"><span>${left}</span><a class="src" href="${esc(path)}" target="_blank" rel="noopener" title="Open the raw record this is read from">Source <code>${esc(label)}</code></a></div>`;
  const copyBtn = (text) => `<button class="copy" type="button" data-copy="${esc(text)}" aria-label="Copy ${esc(text)}" title="Copy">${ic('copy')}</button>`;
  // Data grid: each column is one field of the record the server returned. Nothing in a cell is computed in the page.
  const get = (o, path) => String(path).split('.').reduce((a, k) => (a == null ? undefined : a[k]), o);
  const nil = '<span class="nil" title="No value in the record">–</span>';
  const FMT = {
    text: (v) => esc(v),
    code: (v) => `<span class="num">${esc(Array.isArray(v) ? v.join(', ') : v)}</span>`,
    int: (v) => `<span class="num">${n0(v)}</span>`,
    num: (v) => `<span class="num" title="${esc(v)}">${f2(v)}</span>`,
    num3: (v) => `<span class="num" title="${esc(v)}">${f3(v)}</span>`,
    month: (v) => `<span class="nw" title="${esc(v)}">${esc(month(v))}</span>`,
    time: (v) => `<span class="num" title="${esc(v)}">${esc(when(v))}</span>`,
    clock: (v) => `<span class="num" title="${esc(v)}">${esc(new Date(v).toLocaleTimeString('en-GB'))}</span>`,
    bool: (v) => `<span class="bool ${v ? 'yes' : 'no'}">${v ? 'true' : 'false'}</span>`,
  };
  const GRIDS = {};
  const empty = (v) => v == null || v === '' || (Array.isArray(v) && !v.length);
  function gridBody(id) {
    const g = GRIDS[id], { cols, opts } = g, order = g.rows.map((r, i) => i);
    if (g.sort) {
      const c = cols[g.sort.i], dir = g.sort.dir;
      order.sort((a, b) => { const x = get(g.rows[a], c.f), y = get(g.rows[b], c.f); if (empty(x) && empty(y)) return a - b; if (empty(x)) return 1; if (empty(y)) return -1; return (typeof x === 'number' && typeof y === 'number' ? x - y : String(x).localeCompare(String(y), undefined, { numeric: true })) * dir || a - b; });
    }
    return order.map((i) => {
      const row = g.rows[i], href = opts.href?.(row);
      return `<tr data-i="${i}" ${href ? `class="link" data-href="${esc(href)}"` : ''} ${opts.attrs?.(row) || ''}>${cols.map((c) => { const v = get(row, c.f); return `<td class="${c.r ? 'r ' : ''}${c.hide ? 'hide-s ' : ''}${c.cls || ''}">${c.render ? c.render(v, row) : empty(v) ? nil : (FMT[c.fmt] || FMT.text)(v)}</td>`; }).join('')}${g.expand ? '<td class="x"><button class="rowx" type="button" aria-expanded="false" aria-label="Show the raw record for this row" title="Raw record">{ }</button></td>' : ''}</tr>`;
    }).join('');
  }
  function grid(id, rows, cols, opts = {}) {
    const g = GRIDS[id] = { rows, cols, opts, sort: GRIDS[id]?.sort || null, expand: opts.raw !== false && !opts.href };
    const th = cols.map((c, i) => `<th class="${c.r ? 'r ' : ''}${c.hide ? 'hide-s ' : ''}" ${c.sort === false ? '' : `data-sort="${i}" tabindex="0" aria-sort="${g.sort?.i === i ? (g.sort.dir > 0 ? 'ascending' : 'descending') : 'none'}"`}><span class="lab">${esc(c.label)}</span><code class="fld">${esc(c.name || String(c.f).split('.').pop())}</code></th>`).join('');
    const foot = opts.foot === false ? '' : `<div class="card-foot"><span>${plural(rows.length, opts.unit || 'row')} · ${plural(cols.length, 'field')}${opts.note ? ` · ${esc(opts.note)}` : ''}</span><span class="foot-r">${opts.csv === false || !rows.length ? '' : `<button class="linkbtn" type="button" data-csv="${esc(id)}">Download CSV</button>`}${opts.source ? `<a class="src" href="${esc(opts.source)}" target="_blank" rel="noopener" title="Open the raw record this table is read from">Source <code>${esc(opts.sourceLabel || opts.source)}</code></a>` : ''}</span></div>`;
    const top = opts.title ? `<div class="card-head ${opts.tools ? 'tools' : ''}"><h2>${esc(opts.title)}</h2>${opts.tools || (opts.sub ? `<p>${esc(opts.sub)}</p>` : '')}</div>` : '';
    return `<div class="${opts.bare ? '' : 'card '}grid" data-grid="${esc(id)}">${top}<div class="table-wrap"><table class="data"><thead><tr>${th}${g.expand ? '<th class="x"></th>' : ''}</tr></thead><tbody ${opts.tbodyId ? `id="${opts.tbodyId}"` : ''}>${gridBody(id)}</tbody></table></div>${rows.length ? '' : `<div class="empty"><p>${esc(opts.empty || 'No rows in the record.')}</p></div>`}${foot}</div>`;
  }
  function gridEvent(e) {
    const th = e.target.closest('th[data-sort]'), box = e.target.closest('[data-grid]'), g = box && GRIDS[box.dataset.grid];
    if (th && g) {
      const i = Number(th.dataset.sort); g.sort = g.sort?.i === i ? (g.sort.dir > 0 ? { i, dir: -1 } : null) : { i, dir: 1 };
      $('tbody', box).innerHTML = gridBody(box.dataset.grid);
      for (const h of $$('th[data-sort]', box)) h.setAttribute('aria-sort', g.sort?.i === Number(h.dataset.sort) ? (g.sort.dir > 0 ? 'ascending' : 'descending') : 'none');
      $('#q')?.dispatchEvent(new Event('input'));
      return true;
    }
    const x = e.target.closest('.rowx');
    if (x && g) {
      const tr = x.closest('tr'), open = tr.nextElementSibling?.classList.contains('rawrow');
      if (open) tr.nextElementSibling.remove();
      else tr.insertAdjacentHTML('afterend', `<tr class="rawrow"><td colspan="${g.cols.length + 1}"><pre>${esc(JSON.stringify(g.rows[Number(tr.dataset.i)], null, 2))}</pre></td></tr>`);
      x.setAttribute('aria-expanded', String(!open));
      return true;
    }
    const csv = e.target.closest('[data-csv]'), gc = csv && GRIDS[csv.dataset.csv];
    if (gc) {
      const cell = (v) => { const t = v == null ? '' : Array.isArray(v) ? v.join(';') : typeof v === 'object' ? JSON.stringify(v) : String(v); return /[",\n]/.test(t) ? `"${t.replace(/"/g, '""')}"` : t; };
      const text = [gc.cols.map((c) => cell(c.name || String(c.f).split('.').pop())).join(','), ...gc.rows.map((r) => gc.cols.map((c) => cell(get(r, c.f))).join(','))].join('\n');
      const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([text], { type: 'text/csv' })); a.download = `${csv.dataset.csv}.csv`; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000);
      return true;
    }
    return false;
  }
  function runStatus(run, launch) {
    if (launch?.process_error) return launch.state === 'uncertain' ? ['Interrupted', 'warn'] : ['Failed', 'bad'];
    const s = run.status;
    if (s === 'running' || s === 'queued') return [launch?.state === 'queued' || s === 'queued' ? 'Queued' : 'Investigating', 'live'];
    if (s === 'done') return run.claim_valid === false ? ['Invalid report', 'warn'] : ['Completed', 'good'];
    if (s === 'ledger_only') return ['Test record only', 'warn'];
    return [pretty(s || 'Unknown'), 'bad'];
  }
  const isLive = (run, launch) => !launch?.process_error && (['running', 'queued'].includes(run?.status) || ['running', 'queued'].includes(launch?.state));
  function checkSummary(hv) {
    if (!hv) return ['Not run', ''];
    if (hv.state === 'completed') {
      const bits = [`${n0(hv.passed)} of ${n0(hv.checked)} passed`];
      if (hv.inconclusive) bits.push(`${n0(hv.inconclusive)} inconclusive`);
      return [bits.join(', '), hv.passed ? 'good' : 'warn'];
    }
    if (hv.state === 'reserved') return ['In progress', 'live'];
    if (hv.state === 'failed') return ['Failed', 'bad'];
    if (hv.state === 'family_closed') return ['Closed by another check', ''];
    if (hv.state === 'unavailable') return ['Not available', ''];
    return ['Not run', ''];
  }
  const problems = (e) => {
    const list = e.body?.problems;
    return `<div class="note bad" role="alert"><b>${esc(e.message)}</b>${Array.isArray(list) && list.length ? `<ul>${list.map((p) => `<li>${esc(p)}</li>`).join('')}</ul>` : ''}</div>`;
  };
  const errorBox = (e, retry = true) => `<div class="card empty" role="alert"><h2>This could not be loaded</h2><p>${esc(e.message)} Nothing on the server was changed.</p>${retry ? '<div class="actions"><button class="btn" data-retry>Try again</button></div>' : ''}</div>`;
  const cand = (d, v) => { const name = d?.prepare_manifest?.candidates?.[v]; return name ? `${esc(name)} <span class="tag">${esc(v)}</span>` : `<span class="tag">${esc(v)}</span>`; };
  const candText = (d, v) => d?.prepare_manifest?.candidates?.[v] || v;

  function head({ title, sub = '', crumb = [], actions = '', tag = '', meta = [] }) {
    document.title = `${title} · Honest Alpha`;
    $('#head').innerHTML = `<div class="titles">${crumb.length ? `<nav class="crumb" aria-label="Path">${crumb.map(([t, h]) => (h ? `<a href="${h}">${esc(t)}</a><span>/</span>` : `<span>${esc(t)}</span>`)).join('')}</nav>` : ''}<div class="h1row"><h1>${esc(title)}</h1>${tag}</div>${sub ? `<p class="sub">${sub}</p>` : ''}</div><div class="actions">${actions}</div>${meta.length ? `<dl class="meta">${meta.map(([k, v]) => `<div><dt>${esc(k)}</dt><dd>${v}</dd></div>`).join('')}</dl>` : ''}`;
  }
  // An archived design keeps its own copy of the docs: its page sets data-docs on <html>.
  const DOCS = document.documentElement.dataset.docs || '/docs/';
  const fixLinks = (root) => { if (DOCS !== '/docs/') for (const l of $$('a[href^="/docs/"]', root)) l.setAttribute('href', DOCS + l.getAttribute('href').slice(6)); };
  const view = (html) => { const v = $('#view'); v.innerHTML = html; fixLinks(v); };
  const stepper = (on) => `<ol class="stepper" aria-label="Steps">${['Upload', 'Review the data', 'Investigate'].map((t, i) => `<li class="${i < on ? 'done' : i === on ? 'on' : ''}"${i === on ? ' aria-current="step"' : ''}><span class="n">${i < on ? '✓' : i + 1}</span>${t}</li>`).join('')}</ol>`;

  // the bar as the count grows: solid for tests already counted, dashed for the tests that would come next
  function barChart(tests, next) {
    const pts = (tests || []).filter((t) => t.count_after != null && t.bar_after != null && (t.kind || 'counted') === 'counted').map((t) => ({ n: Number(t.count_after), bar: Number(t.bar_after) })).sort((a, b) => a.n - b.n);
    if (!pts.length) return `<div class="empty"><p>No counted test is recorded for this dataset yet.${next != null ? ` The first test faces ${f2(next)}.` : ''}</p></div>`;
    const W = 640, H = 220, L = 40, R = 16, T = 16, B = 34;
    const last = pts[pts.length - 1], all = next != null ? [...pts, { n: last.n + 1, bar: Number(next), next: true }] : pts;
    const N = Math.max(10, Math.ceil((last.n + 2) / 5) * 5);
    const lo = Math.floor((Math.min(...all.map((q) => q.bar)) - 0.05) * 5) / 5, hi = Math.ceil((Math.max(...all.map((q) => q.bar)) + 0.05) * 5) / 5;
    const x = (n) => L + ((n - 1) / (N - 1)) * (W - L - R), y = (v) => T + (1 - (v - lo) / (hi - lo)) * (H - T - B);
    const ticks = []; for (let i = 0; i <= 4; i++) ticks.push(lo + ((hi - lo) * i) / 4);
    const xt = [1, ...Array.from({ length: N / 5 }, (_, i) => (i + 1) * 5)];
    const key = [['First test', pts[0].bar, ''], [`Now, after ${plural(last.n, 'test')}`, last.bar, 'now'], next != null ? ['Next test', Number(next), ''] : null].filter(Boolean);
    return `<div class="chartrow"><div class="chart" data-chart data-l="${L}" data-r="${R}" data-w="${W}" data-n="${N}" data-points="${esc(JSON.stringify(all))}">
      <svg viewBox="0 0 ${W} ${H}" role="img" aria-label="The recorded bar after each counted test. It was ${f2(pts[0].bar)} at the first test and is ${f2(last.bar)} after ${last.n}.">
        ${ticks.map((v) => `<line x1="${L}" x2="${W - R}" y1="${y(v)}" y2="${y(v)}" class="c-grid"/><text x="${L - 8}" y="${y(v) + 4}" text-anchor="end">${v.toFixed(2)}</text>`).join('')}
        ${xt.map((n) => `<text x="${x(n)}" y="${H - 14}" text-anchor="middle">${n}</text>`).join('')}
        <text x="${(L + W - R) / 2}" y="${H}" text-anchor="middle">Counted tests</text>
        ${next != null ? `<line x1="${x(last.n)}" y1="${y(last.bar)}" x2="${x(last.n + 1)}" y2="${y(Number(next))}" class="c-next"/><circle cx="${x(last.n + 1)}" cy="${y(Number(next))}" r="4" class="c-open"/>` : ''}
        ${pts.length > 1 ? `<path d="${pts.map((q, i) => `${i ? 'L' : 'M'}${x(q.n).toFixed(1)},${y(q.bar).toFixed(1)}`).join('')}" class="c-now"/>` : ''}
        ${pts.slice(0, -1).map((q) => `<circle cx="${x(q.n)}" cy="${y(q.bar)}" r="2.5" class="c-pt"/>`).join('')}
        <circle cx="${x(last.n)}" cy="${y(last.bar)}" r="5" class="c-dot"/>
        <line data-cross x1="0" x2="0" y1="${T}" y2="${H - B}" class="c-cross" visibility="hidden"/>
      </svg><div class="tip" hidden></div></div>
      <dl class="chartkey">${key.map(([k, v, c]) => `<div class="${c}"><dt>${esc(k)}</dt><dd class="num">${f2(v)}</dd></div>`).join('')}</dl></div>
      <p class="chart-note">Each point is the bar the ledger recorded after a counted test.${next != null ? ' The open point is the bar the server reports for the next test.' : ''}</p>`;
  }
  function armCharts() {
    for (const c of $$('[data-chart]')) {
      const svg = $('svg', c), tip = $('.tip', c), cross = $('[data-cross]', c);
      const N = Number(c.dataset.n), L = Number(c.dataset.l), R = Number(c.dataset.r), W = Number(c.dataset.w), pts = JSON.parse(c.dataset.points || '[]');
      const move = (e) => {
        const box = svg.getBoundingClientRect(), px = ((e.clientX - box.left) / box.width) * W, at = 1 + ((px - L) / (W - L - R)) * (N - 1);
        const q = pts.reduce((a, b) => (Math.abs(b.n - at) < Math.abs(a.n - at) ? b : a), pts[0]);
        const cx = L + ((q.n - 1) / (N - 1)) * (W - L - R);
        cross.setAttribute('x1', cx); cross.setAttribute('x2', cx); cross.setAttribute('visibility', 'visible');
        tip.hidden = false; tip.textContent = q.next ? `Next test: bar ${f2(q.bar)}` : `After test ${q.n}: bar ${f2(q.bar)}`;
        tip.style.left = `${(cx / W) * box.width}px`; tip.style.top = `${box.height * 0.2}px`;
      };
      svg.addEventListener('pointermove', move);
      svg.addEventListener('pointerleave', () => { tip.hidden = true; cross.setAttribute('visibility', 'hidden'); });
    }
  }

  // ---------- Investigations ----------
  async function viewHome(route, live) {
    head({ title: 'Investigations', sub: 'An investigation searches one dataset for predictors of next-month returns. Every test it runs is counted, and the bar a result must clear rises with the count.' });
    const [runsAll, datasets] = await Promise.all([api('/runs'), api('/datasets')]);
    if (!live()) return;
    const runs = runsAll.filter(isResearch).sort((a, b) => String(b.started || '').localeCompare(String(a.started || '')));
    const byCase = Object.fromEntries(datasets.map((d) => [d.case_id, d]));
    if (!runs.length && !datasets.length) {
      view(`<div class="stack">
        <ol class="steps3">
          <li><span class="n">1</span><h3>Upload a dataset</h3><p>One CSV with a row per firm and month: your candidate predictors and the next-month return. The later months are held back.</p></li>
          <li><span class="n">2</span><h3>Run an investigation</h3><p>The agent proposes ideas and the server runs each test. Every test is counted, and the bar rises with the count.</p></li>
          <li><span class="n">3</span><h3>Check on held-back data</h3><p>A finding that clears the bar gets one check on the months the search never saw.</p></li>
        </ol>
        <div class="card empty"><h2>Start with a dataset</h2><p>Nothing is tested when you upload. You review the split before any research begins.</p>
          <div class="actions"><a class="btn primary" href="#/new">Upload a dataset</a>${S.caps.sample_available ? '<a class="btn" href="#/new?sample=1">Try the sample dataset</a>' : ''}</div></div>
      </div>`);
      return;
    }
    const hist = Object.fromEntries(await Promise.all(datasets.slice(0, 40).map(async (d) => [d.case_id, await api(`/datasets/${d.dataset_hash}/history`).catch(() => null)])));
    if (!live()) return;
    const perRun = {}; for (const h of Object.values(hist)) for (const r of h?.runs || []) perRun[r.run_id] = r;
    const closed = new Set(runs.filter((r) => r.holdout_validation?.state === 'completed').map((r) => r.case_id));
    const counted = Object.values(hist).reduce((a, h) => a + (h?.count_now || 0), 0);
    const waiting = datasets.filter((d) => !runs.some((r) => r.case_id === d.case_id));
    const done = runs.filter((r) => r.status === 'done').length, checked = closed.size;
    const dsRow = (d) => { const h = hist[d.case_id], m = d.manifest?.months || {};
      return `<a href="#/dataset/${esc(d.dataset_hash)}"><b>${esc(dsName(d))}</b>${closed.has(d.case_id) ? badge('Closed', '') : badge('Open', 'good')}<span class="s">${esc(month(m.start))} to ${esc(month(m.end))} · ${plural(Object.keys(d.prepare_manifest?.candidates || {}).length, 'candidate')}</span><span class="s num">${plural(h?.count_now || 0, 'test')} counted · bar ${f2(h?.bar_now ?? h?.bar_first_look)}</span></a>`; };
    view(`<div class="stack">
      <div class="tiles">
        <div class="tile"><div class="k">Investigations</div><div class="v">${n0(runs.length)}</div><div class="n">${n0(done)} completed</div></div>
        <div class="tile"><div class="k">Datasets</div><div class="v">${n0(datasets.length)}</div><div class="n">${waiting.length ? `${n0(waiting.length)} not yet investigated` : 'all investigated'}</div></div>
        <div class="tile"><div class="k">Tests counted</div><div class="v">${n0(counted)}</div><div class="n">across all datasets</div></div>
        <div class="tile"><div class="k">Held-back checks run</div><div class="v">${n0(checked)}</div><div class="n">one per dataset</div></div>
      </div>
      ${waiting.length ? `<div class="note info">${waiting.slice(0, 3).map((d) => `<b>${esc(dsName(d))}</b> is prepared and has no investigation yet. <a href="#/dataset/${esc(d.dataset_hash)}">Review it and start one</a>.`).join('<br>')}</div>` : ''}
      <div class="cols"><div>
        ${runs.length ? grid('investigations', runs.map((r) => ({ ...r, ledger: perRun[r.run_id] || null })), [
          { f: 'run_id', label: 'Investigation', render: (v, r) => `<a class="main" href="#/run/${esc(v)}">${esc(dsName(byCase[r.case_id]))}</a><span class="sub num">${esc(v)}</span>` },
          { f: 'status', label: 'Status', render: (v, r) => { const [st, tone] = runStatus(r); return badge(st, tone); } },
          { f: 'ledger.looks_added', label: 'Tests', fmt: 'int', r: 1 },
          { f: 'ledger.bar_after', label: 'Bar after', fmt: 'num', r: 1, hide: 1 },
          { f: 'n_claims', label: 'Findings', fmt: 'int', r: 1 },
          { f: 'holdout_validation.state', label: 'Held-back check', render: (v, r) => { if (!(r.status === 'done' && r.n_claims)) return nil; const [hc, tone] = checkSummary(r.holdout_validation); return badge(hc, tone); } },
          { f: 'model_id', label: 'Model', fmt: 'code', hide: 1 },
          { f: 'started', label: 'Started', fmt: 'time', hide: 1 },
        ], { title: 'All investigations', unit: 'investigation', source: '/runs', tbodyId: 'rows', href: (r) => `#/run/${r.run_id}`,
          attrs: (r) => `data-text="${esc(`${dsName(byCase[r.case_id])} ${r.run_id} ${r.case_id} ${runStatus(r)[0]}`.toLowerCase())}" data-status="${esc(runStatus(r)[0])}"`,
          tools: `<div class="toolbar"><input type="search" id="q" placeholder="Filter by dataset or id" aria-label="Filter investigations"><select id="st" aria-label="Status"><option value="">Any status</option>${[...new Set(runs.map((r) => runStatus(r)[0]))].map((x) => `<option>${esc(x)}</option>`).join('')}</select></div>` }) : '<div class="card empty"><h2>No investigation yet</h2><p>Review a prepared dataset and start one.</p></div>'}
      </div><aside class="rail">
        <div class="card"><div class="card-head"><h2>Datasets</h2><a href="#/datasets">View all</a></div><div class="dslist">${datasets.slice(0, 6).map(dsRow).join('')}</div>${src('/datasets', plural(datasets.length, 'dataset'))}</div>
      </aside></div>
    </div>`);
    const filter = () => {
      const q = ($('#q')?.value || '').trim().toLowerCase(), st = $('#st')?.value || '';
      let shown = 0;
      for (const tr of $$('#rows tr')) { const ok = (!q || tr.dataset.text.includes(q)) && (!st || tr.dataset.status === st); tr.hidden = !ok; shown += ok; }
      if ($('#none')) $('#none').hidden = shown > 0;
      if ($('#shown')) $('#shown').textContent = shown === runs.length ? plural(runs.length, 'investigation') : `${n0(shown)} of ${plural(runs.length, 'investigation')}`;
    };
    $('#q')?.addEventListener('input', filter); $('#st')?.addEventListener('change', filter);
  }

  // ---------- New investigation: upload ----------
  async function viewNew(route, live) {
    head({ title: 'New investigation', sub: 'Start with the data. Nothing is tested when you upload: you review the split first.', crumb: [['Investigations', '#/']] });
    const datasets = await api('/datasets').catch(() => []);
    if (!live()) return;
    const up = (S.upload = { data: null, dictionary: null, hypotheses: null });
    view(`${stepper(0)}<div class="cols">
      <form class="stack" id="form" novalidate>
        <label class="drop" id="drop" for="data"><b id="drop-title">Drop your CSV here</b><span id="drop-sub">or choose a file. A zip with panel.csv, dictionary.csv and hypotheses.yaml also works.</span>
          <input id="data" type="file" accept=".csv,.zip,text/csv,application/zip" hidden></label>
        <div class="field"><label for="name">Name <span class="hint">optional, kept in this browser</span></label><input id="name" type="text" maxlength="120" placeholder="e.g. US equities, 2012 to 2019"></div>
        <details class="more"><summary>Dictionary and hypotheses <span>optional</span></summary><div class="in">
          <div class="field"><label for="dictionary">Dictionary <span class="hint">CSV: variable, definition, role (candidate or control)</span></label><input id="dictionary" type="file" accept=".csv,text/csv"></div>
          <div class="field"><label for="hypotheses">Hypotheses <span class="hint">YAML or JSON: variable, direction, rationale</span></label><input id="hypotheses" type="file" accept=".yaml,.yml,.json"></div>
        </div></details>
        <details class="more"><summary>Column names <span>only if yours differ from firm, month and ret_next</span></summary><div class="in"><div class="grid3">
          <div class="field"><label for="firm_col">Firm column</label><input id="firm_col" type="text" placeholder="firm"></div>
          <div class="field"><label for="month_col">Month column</label><input id="month_col" type="text" placeholder="month"></div>
          <div class="field"><label for="return_col">Return column</label><input id="return_col" type="text" placeholder="ret_next"></div>
        </div></div></details>
        <div id="feedback" aria-live="polite"></div>
        <div class="formrow"><button class="btn primary" id="go" type="submit">Prepare dataset</button>
          ${S.caps.sample_available ? '<button class="btn" id="sample" type="button">Use the sample dataset</button>' : ''}</div>
        ${datasets.length ? `<div class="card"><div class="card-head"><h2>Or continue with a prepared dataset</h2></div><div class="table-wrap"><table><tbody>${datasets.slice(0, 6).map((d) => `<tr class="link" data-href="#/dataset/${esc(d.dataset_hash)}"><td><a class="main" href="#/dataset/${esc(d.dataset_hash)}">${esc(dsName(d))}</a><span class="sub num">${esc(d.case_id)}</span></td><td class="r num">${n0(d.manifest?.rows)} rows</td><td class="hide-s">${esc(month(d.manifest?.months?.start))} to ${esc(month(d.manifest?.months?.end))}</td></tr>`).join('')}</tbody></table></div></div>` : ''}
      </form>
      <aside class="rail">
        <div class="card pad"><h2 style="margin-bottom:14px">What the file needs</h2><ul class="rules">
          <li><span>Rows</span><span>One per firm and month</span></li>
          <li><span>Month</span><span>201201, 2012-01 or a date</span></li>
          <li><span>Return</span><span>Next-month return as a decimal: 0.05 is 5%</span></li>
          <li><span>Predictors</span><span>Numeric columns, up to 50</span></li>
          <li><span>Length</span><span>At least 36 consecutive months</span></li>
          <li><span>Breadth</span><span>At least 50 firms in each month</span></li></ul></div>
        <div class="note">Preparation checks the structure and reserves the later months for the held-back check. <a href="/docs/data.html" target="_blank" rel="noopener">File format in the docs</a></div>
      </aside></div>`);
    const drop = $('#drop'), input = $('#data');
    const show = () => {
      drop.classList.toggle('has', !!up.data);
      $('#drop-title').textContent = up.data ? up.data.name : 'Drop your CSV here';
      $('#drop-sub').textContent = up.data ? `${(up.data.size / 1024).toFixed(0)} KB${up.dictionary ? ', with a dictionary' : ''}${up.hypotheses ? ' and hypotheses' : ''}. Choose another file to replace it.` : 'or choose a file. A zip with panel.csv, dictionary.csv and hypotheses.yaml also works.';
    };
    const setData = (file) => { up.data = file || null; up.dictionary = up.hypotheses = null; $('#dictionary').value = ''; $('#hypotheses').value = ''; if (file && !$('#name').value) $('#name').value = file.name.replace(/\.(csv|zip)$/i, ''); show(); };
    input.addEventListener('change', () => setData(input.files[0]));
    $('#dictionary').addEventListener('change', (e) => { up.dictionary = e.target.files[0] || null; show(); });
    $('#hypotheses').addEventListener('change', (e) => { up.hypotheses = e.target.files[0] || null; show(); });
    for (const ev of ['dragenter', 'dragover']) drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.add('over'); });
    for (const ev of ['dragleave', 'drop']) drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.remove('over'); });
    drop.addEventListener('drop', (e) => { const f = e.dataTransfer?.files?.[0]; if (f) setData(f); });
    let busy = false;
    const setBusy = (b, text) => { busy = b; $('#go').disabled = b; if ($('#sample')) $('#sample').disabled = b; $('#go').textContent = b ? text : 'Prepare dataset'; };
    const useSample = async () => {
      if (busy) return;
      setBusy(true, 'Loading the sample…');
      try {
        const files = await Promise.all(['panel.csv', 'dictionary.csv', 'hypotheses.yaml'].map(async (name) => { const r = await fetch(`/sample/${name}`); if (!r.ok) throw fail('The sample could not be loaded. Your selection is unchanged.'); return new File([await r.blob()], name); }));
        if (!live()) return;
        [up.data, up.dictionary, up.hypotheses] = files;
        for (const id of ['firm_col', 'month_col', 'return_col']) $(`#${id}`).value = '';
        $('#name').value = 'Sample stock panel'; show();
        $('#feedback').innerHTML = '<div class="note info">The sample is selected with its dictionary and hypotheses. Choose Prepare dataset to continue.</div>';
      } catch (e) { if (live()) $('#feedback').innerHTML = problems(e); } finally { if (live()) setBusy(false); }
    };
    $('#sample')?.addEventListener('click', useSample);
    $('#form').addEventListener('submit', async (e) => {
      e.preventDefault();
      if (busy) return;
      if (!up.data) { $('#feedback').innerHTML = '<div class="note bad" role="alert"><b>Choose a data file first.</b></div>'; return; }
      const body = new FormData();
      body.append('data', up.data, up.data.name);
      if (up.dictionary) body.append('dictionary', up.dictionary, up.dictionary.name);
      if (up.hypotheses) body.append('hypotheses', up.hypotheses, up.hypotheses.name);
      for (const id of ['firm_col', 'month_col', 'return_col']) { const v = $(`#${id}`).value.trim(); if (v) body.append(id, v); }
      const name = $('#name').value.trim() || up.data.name.replace(/\.(csv|zip)$/i, '');
      setBusy(true, 'Preparing the dataset…'); $('#feedback').innerHTML = '';
      try {
        const out = await api('/datasets', { method: 'POST', body });
        saveName(out.dataset_hash, name);
        toast(out.existing ? 'This file was already prepared. Opened the existing dataset.' : 'Dataset prepared.');
        if (live()) location.hash = `#/dataset/${out.dataset_hash}?new=1`;
      } catch (err) {
        if (!live()) return;
        const earlier = err.status === 409 && err.body?.dataset_hash ? `<div class="note">The same data was prepared before with different details. <a href="#/dataset/${esc(err.body.dataset_hash)}">Open the earlier dataset</a>.</div>` : '';
        $('#feedback').innerHTML = problems(err) + earlier; setBusy(false);
      }
    });
    if (route.query.sample && S.caps.sample_available) useSample();
  }

  // ---------- Datasets ----------
  async function viewDatasets(route, live) {
    head({ title: 'Datasets', sub: 'Every test on a dataset is counted, across investigations and re-uploads of the same returns.', actions: `<a class="btn primary" href="#/new">${ic('plus')}Upload a dataset</a>` });
    const [datasets, log] = await Promise.all([api('/datasets'), api('/log?kind=research&groups=200').catch(() => null)]);
    if (!live()) return;
    if (!datasets.length) { view(`<div class="card empty"><h2>No dataset yet</h2><p>Upload one CSV with a row per firm and month.</p><div class="actions"><a class="btn primary" href="#/new">Upload a dataset</a></div></div>`); return; }
    const groups = Object.fromEntries((log?.groups || []).map((g) => [g.case_id, g]));
    view(grid('datasets', datasets.map((d) => ({ ...d, ledger: groups[d.case_id] || null })), [
      { f: 'case_id', label: 'Dataset', render: (v, d) => `<a class="main" href="#/dataset/${esc(d.dataset_hash)}">${esc(dsName(d))}</a><span class="sub num">${esc(v)}</span>` },
      { f: 'manifest.rows', label: 'Rows', fmt: 'int', r: 1 },
      { f: 'manifest.months.start', label: 'First month', name: 'months.start', fmt: 'month', hide: 1 },
      { f: 'manifest.months.end', label: 'Last month', name: 'months.end', fmt: 'month', hide: 1 },
      { f: 'prepare_manifest.split.holdout.2', label: 'Held-back months', name: 'split.holdout', fmt: 'int', r: 1, hide: 1 },
      { f: 'ledger.count_now', label: 'Tests counted', fmt: 'int', r: 1 },
      { f: 'ledger.bar_now', label: 'Bar now', fmt: 'num', r: 1 },
      { f: 'uploaded_at', label: 'Uploaded', fmt: 'time', hide: 1 },
    ], { unit: 'dataset', source: '/datasets', href: (d) => `#/dataset/${d.dataset_hash}`, note: 'the bar rises with each counted test' }));
  }

  async function viewDataset(route, live) {
    const hash = route.parts[1];
    head({ title: 'Dataset', crumb: [['Datasets', '#/datasets']] });
    const [datasets, runsAll] = await Promise.all([api('/datasets'), api('/runs')]);
    if (!live()) return;
    const d = datasets.find((x) => x.dataset_hash === hash);
    if (!d) { view(`<div class="card empty"><h2>Dataset not found</h2><p>It may have been uploaded to another server.</p><div class="actions"><a class="btn" href="#/datasets">All datasets</a></div></div>`); return; }
    const [hist, log] = await Promise.all([api(`/datasets/${hash}/history`).catch(() => null), api('/log?kind=research&groups=200').catch(() => null)]);
    if (!live()) return;
    const ledger = (log?.groups || []).find((g) => g.case_id === d.case_id);
    const pm = d.prepare_manifest || {}, split = pm.split || {}, tr = split.train || [], ho = split.holdout || [], gap = (split.embargo || []).length;
    const cands = Object.entries(pm.candidates || {}), runs = runsAll.filter((r) => r.case_id === d.case_id).sort((a, b) => String(b.started || '').localeCompare(String(a.started || '')));
    const count = hist?.count_now || 0;
    const closed = runs.find((r) => ['completed', 'failed', 'reserved'].includes(r.holdout_validation?.state));
    const running = runs.find((r) => isLive(r));
    head({ title: dsName(d), crumb: [['Datasets', '#/datasets']], sub: `<span class="num">${esc(d.case_id)}</span> · uploaded ${esc(when(d.uploaded_at))}`, actions: '<button class="btn sm quiet" id="rename">Rename</button>' });
    const total = (tr[2] || 0) + gap + (ho[2] || 0) || 1;
    let start;
    if (closed) start = `<div class="note warn"><b>Research on this data is closed.</b> The held-back months were opened by <a href="#/run/${esc(closed.run_id)}">an earlier investigation</a>, so no new test can be counted on these returns.</div>`;
    else if (running) start = `<div class="note info">An investigation is running on this dataset. <a href="#/run/${esc(running.run_id)}">Open it</a>.</div>`;
    else if (!S.caps.can_start_run) start = `<div class="note warn">${esc(S.caps.start_message || 'New investigations are not enabled on this server.')}</div>`;
    else start = `<p>The agent proposes up to ten ideas from your ${plural(cands.length, 'candidate')}. Code runs each test, counts it and raises the bar.</p>
        <dl class="kv" style="margin-top:14px"><dt>Method</dt><dd>${S.caps.analysis_mode === 'controlled' ? 'Controlled pipeline, seven stages' : 'Exploratory agent'}</dd><dt>Model</dt><dd>${esc(S.caps.model || 'Not stated')}</dd><dt>${count ? 'Next test faces' : 'First test faces'}</dt><dd class="num">${f2(count ? hist?.bar_next : hist?.bar_first_look)}</dd></dl>
        ${S.caps.demo_mode ? `<div class="note" style="margin-top:14px">${esc(S.caps.start_message || 'Demo mode.')}</div>` : ''}
        <div id="launch" aria-live="polite" style="margin-top:12px"></div>
        <button class="btn primary" id="start">Start investigation</button>`;
    view(`${route.query.new ? stepper(1) : ''}<div class="cols"><div class="stack">
      <div class="tiles">
        <div class="tile"><div class="k">Rows</div><div class="v">${n0(d.manifest?.rows)}</div><div class="n">firm-months</div></div>
        <div class="tile"><div class="k">Months</div><div class="v">${n0(total)}</div><div class="n">${esc(month(d.manifest?.months?.start))} to ${esc(month(d.manifest?.months?.end))}</div></div>
        <div class="tile"><div class="k">Candidates</div><div class="v">${n0(cands.length)}</div><div class="n">${pm.n_hypotheses ? `${plural(pm.n_hypotheses, 'hypothesis', 'hypotheses')} supplied` : 'no hypotheses supplied'}</div></div>
        <div class="tile"><div class="k">Tests counted</div><div class="v">${n0(count)}</div><div class="n">${count ? `bar now ${f2(hist.bar_now)}` : 'none yet'}</div></div>
      </div>
      ${(pm.warnings || []).length ? `<div class="note warn"><b>Preparation warnings</b><ul>${pm.warnings.map((w) => `<li>${esc(w)}</li>`).join('')}</ul></div>` : ''}
      <div class="card"><div class="card-head"><h2>How the months are split</h2><p>The search sees only the research months.</p></div><div class="card-body">
        <div class="split" role="img" aria-label="${n0(tr[2])} research months, ${n0(gap)} gap, ${n0(ho[2])} held back"><div class="research" style="flex:${tr[2] || 0}">Research</div><div class="gap" style="flex:${gap}"></div><div class="held" style="flex:${ho[2] || 0}">Held back</div></div>
        <div class="legend"><div><b><i class="research"></i>Research: ${plural(tr[2] || 0, 'month')}</b><span>${esc(month(tr[0]))} to ${esc(month(tr[1]))}, ${n0(pm.rows?.train)} rows. Every test runs here.</span></div>
          <div><b><i class="gap"></i>Gap: ${plural(gap, 'month')}</b><span>Left out so the two parts do not overlap.</span></div>
          <div><b><i style="background:var(--ink)"></i>Held back: ${plural(ho[2] || 0, 'month')}</b><span>${esc(month(ho[0]))} to ${esc(month(ho[1]))}, ${n0(pm.rows?.holdout)} rows. Opened once, by the held-back check.</span></div></div>
      </div></div>
      ${grid('columns', [...cands.map(([label, column]) => ({ label, column, role: 'candidate' })), ...(pm.controls || []).map((column) => ({ label: null, column, role: 'control' }))], [
        { f: 'label', label: 'Label', render: (v) => (v ? `<span class="tag">${esc(v)}</span>` : nil) },
        { f: 'column', label: 'Your column', fmt: 'code' },
        { f: 'role', label: 'Role', fmt: 'code' },
      ], { title: 'Candidate predictors', sub: 'The agent sees the labels and your column names.', unit: 'column', source: '/datasets', raw: false })}
      <div class="card"><div class="card-head"><h2>The bar on this dataset</h2><p>${count ? `${plural(count, 'test')} counted so far. The next test faces ${f2(hist.bar_next)}.` : `No test has been counted.${hist?.bar_first_look != null ? ` The first faces ${f2(hist.bar_first_look)}.` : ''}`}</p></div><div class="card-body">${barChart(ledger?.tests, count ? hist?.bar_next : hist?.bar_first_look)}</div></div>
      ${hist?.runs?.length ? grid('history', hist.runs, [
        { f: 'run_id', label: 'Investigation', render: (v) => `<a class="main num" href="#/run/${esc(v)}">${esc(v)}</a>` },
        { f: 'first_at', label: 'First test', fmt: 'time', hide: 1 },
        { f: 'looks_added', label: 'Tests added', fmt: 'int', r: 1 },
        { f: 'count_after', label: 'Count after', fmt: 'int', r: 1 },
        { f: 'bar_after', label: 'Bar after', fmt: 'num', r: 1 },
        { f: 'claims', label: 'Claimed', render: (v) => (Array.isArray(v) && v.length ? v.map((x) => cand(d, x)).join(' ') : nil) },
      ], { title: 'Investigations on this dataset', unit: 'investigation', source: `/datasets/${d.dataset_hash}/history`, sourceLabel: `/datasets/${String(d.dataset_hash).slice(0, 8)}…/history`, href: (h) => `#/run/${h.run_id}` }) : ''}
    </div><aside class="rail">
      <div class="card pad accent check"><h2>Start an investigation</h2><div style="margin-top:10px">${start}</div></div>
      ${hist?.group_id && count ? `<a class="btn" href="#/ledger/${esc(hist.group_id)}">Open the test ledger for this data</a>` : ''}
    </aside></div>`);
    armCharts();
    $('#rename').addEventListener('click', async () => {
      let value = dsName(d);
      const out = await dialog(`<h2>Rename dataset</h2><p>The name is kept in this browser. The server knows the dataset by its id.</p><div class="field"><label for="nm">Name</label><input id="nm" type="text" maxlength="120" value="${esc(value)}"></div><div class="row"><button class="btn" value="">Cancel</button><button class="btn primary" value="ok">Save</button></div>`, (dl) => { const i = $('#nm', dl); i.select(); i.addEventListener('input', () => { value = i.value.trim(); }); });
      if (out === 'ok' && value) { saveName(hash, value); render(); }
    });
    $('#start')?.addEventListener('click', async (e) => {
      const button = e.currentTarget, key = `honest-alpha-launch-${hash}`;
      button.disabled = true; button.textContent = 'Starting…';
      let id; try { id = sessionStorage.getItem(key); } catch { /* not kept */ }
      id ||= crypto.randomUUID();
      try { sessionStorage.setItem(key, id); } catch { /* not kept */ }
      try {
        const out = await api('/runs', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ dataset_hash: hash, request_id: id }) });
        try { sessionStorage.removeItem(key); } catch { /* not kept */ }
        if (live()) location.hash = `#/run/${out.run_id}`; else toast('The investigation started. Open it from Investigations.');
      } catch (err) {
        if (live()) { $('#launch').innerHTML = problems(err); button.disabled = false; button.textContent = 'Start investigation'; } else toast('The investigation could not be started.');
      }
    });
  }

  // ---------- one investigation ----------
  const STAGES = [['01_hypotheses.json', 'Hypotheses'], ['02_design.json', 'Design'], ['03_results.json', 'Tests'], ['04_audit.json', 'Audit'], ['05_robustness.json', 'Robustness'], ['06_conditional.json', 'Conditional'], ['07_evidence.json', 'Evidence']];
  const STAGE_NAME = { hypothesis: 'Hypotheses', design: 'Design', execution: 'Tests', audit: 'Audit', robustness: 'Robustness', conditional: 'Conditional', claim: 'Kept' };
  const FILE_NAME = { '00_params.json': 'Settings', '00_prompts.json': 'Prompts', ...Object.fromEntries(STAGES) };
  const TABS = [['findings', 'Findings'], ['tests', 'Counted tests'], ['stages', 'Stages'], ['activity', 'Activity'], ['record', 'Record']];

  function scale(t, bar, pass, fmt = f2) {
    if (t == null) return '<div class="scale none"><div class="axis"></div></div>';
    const lo = Math.min(0, t) - 0.4, hi = Math.max(t, bar, 3) * 1.18, x = (v) => (((v - lo) / (hi - lo)) * 100).toFixed(2);
    return `<div class="scale" role="img" aria-label="t-statistic ${f2(t)} against a bar of ${f2(bar)}"><div class="axis"></div><div class="zone" style="left:${x(bar)}%" data-bar="bar ${fmt(bar)}"></div><div class="zero" style="left:${x(0)}%"></div><div class="dot ${pass ? 'pass' : ''}" style="left:${x(t)}%"></div></div>`;
  }

  function findingsTab(ctx) {
    const { run, claim, d, hold, stages, live: running } = ctx, claims = claim?.claims || [];
    const ev = stages['07_evidence.json']?.candidates || [], res = stages['03_results.json'];
    if (running) return `<div class="card empty"><h2>The investigation is running</h2><p>Findings appear when the last stage finishes. You can leave this page and come back.</p></div>`;
    let out = '';
    if (run.status !== 'done') out += `<div class="note bad"><b>This investigation did not finish.</b> ${esc(run.error || ctx.launch?.process_error || '')} Tests it ran stay counted.</div>`;
    else if (run.claim_valid === false) out += `<div class="note warn"><b>The report was not valid.</b> ${esc(run.claim_error || '')}</div>`;
    else if (!claims.length) out += `<div class="card empty"><h2>No predictor was claimed</h2><p>Nothing cleared the bar after ${plural(run.looks_counted ?? run.counts?.tests ?? 0, 'counted test')}. This is a result. It does not prove the dataset holds no signal.</p></div>`;
    const pm = d?.prepare_manifest || {};
    if (claims.length) out += grid('findings', claims.map((c) => ({ ...c, research: { hurdle_applied: run.hurdle_applied, looks_so_far: run.looks_so_far }, holdout: hold?.per_candidate?.find((q) => q.variable === c.variable) || null, holdout_hurdle: hold?.hurdle ?? pm.hurdles?.holdout_hurdle ?? null })), [
      { f: 'variable', label: 'Predictor', render: (v, c) => `<b class="pred">${esc(candText(d, v))}</b> <span class="tag">${esc(v)}</span>${c.rationale ? `<span class="sub">${esc(c.rationale)}</span>` : ''}` },
      { f: 'direction', label: 'Direction', fmt: 'code' },
      { f: 't_stat', label: 'Research t', fmt: 'num', r: 1, cls: 'big' },
      { f: 'research.hurdle_applied', label: 'Bar', fmt: 'num', r: 1 },
      { f: 't_stat', label: 'Against the bar', name: 't_stat, hurdle_applied', sort: false, hide: 1, cls: 'where', render: (v, c) => (v == null || c.research.hurdle_applied == null ? nil : scale(Math.abs(v), c.research.hurdle_applied, Math.abs(v) >= c.research.hurdle_applied)) },
      { f: 'holdout.holdout_t', label: 'Held-back t', fmt: 'num', r: 1, cls: 'big' },
      { f: 'holdout_hurdle', label: 'Bar', name: 'holdout.hurdle', fmt: 'num3', r: 1 },
      { f: 'holdout.passes_holdout', label: 'Result', render: (v, c) => (!c.holdout ? badge(hold?.state === 'completed' ? 'Not checked' : 'Not run', '') : v === true ? badge('Passed', 'good') : v === false ? badge('Did not pass', 'bad') : badge('Inconclusive', 'warn')) },
    ], { title: 'Findings', sub: 'Predictors that cleared the bar and the checks. A t-statistic measures statistical evidence. It is not a return.', unit: 'finding', source: `/runs/${run.run_id}`, note: 'held-back fields come from the receipt' });
    for (const q of hold?.per_candidate || []) if (q.reason) out += `<div class="note warn"><b>${esc(candText(d, q.variable))}:</b> ${esc(q.reason)}</div>`;
    if (ev.length) out += grid('candidates', ev, [
      { f: 'variable', label: 'Candidate', render: (v) => cand(d, v) },
      { f: 'claimed', label: 'Outcome', render: (v) => (v ? badge('Kept', 'good') : badge('Dropped', '')) },
      { f: 'disposition_stage', label: 'Decided at', fmt: 'code' },
      { f: 'reason', label: 'Reason', cls: 'dim', render: (v, e) => `${esc(v || '')}${e.attribution_warning ? `<span class="sub">${esc(e.attribution_warning)}</span>` : ''}` || nil },
      { f: 'conditional_check.state', label: 'Conditional check', name: 'conditional_check.state', fmt: 'code', hide: 1 },
      { f: 'conditional_check.signed_t', label: 't', fmt: 'num', r: 1, hide: 1 },
      { f: 'conditional_check.hurdle', label: 'Bar', fmt: 'num', r: 1, hide: 1 },
    ], { title: 'What happened to each candidate', sub: stages['07_evidence.json']?.interpretation || 'A candidate that was not kept is not proof of no effect.', unit: 'candidate', source: `/runs/${run.run_id}/stages`, sourceLabel: `/runs/${run.run_id}/stages · 07_evidence.json` });
    return `<div class="stack">${out}</div>`;
  }

  function stageLine(file, s) {
    try {
      if (file === '01_hypotheses.json') return `${plural(s.output?.hypotheses?.length || 0, 'idea')} proposed`;
      if (file === '02_design.json') return `${plural(s.specs?.length || 0, 'test')} planned and frozen`;
      if (file === '03_results.json') return `${plural(s.results?.length || 0, 'test')} run, bar ${f2(s.hurdle)} after ${plural(s.looks_so_far || 0, 'test')}`;
      if (file === '04_audit.json') return `${n0(s.kept?.length || 0)} kept, ${n0(s.rejected?.length || 0)} rejected`;
      if (file === '05_robustness.json') return `${plural(s.specs?.length || 0, 'check')} run, ${n0(s.survivors?.length || 0)} survived`;
      if (file === '06_conditional.json') return s.skipped_reason ? `Skipped: ${s.skipped_reason}` : `${plural(s.rounds?.length || 0, 'round')}, ${n0(Object.keys(s.dropped || {}).length)} dropped`;
      if (file === '07_evidence.json') return `${n0(s.candidates?.filter((c) => c.claimed).length || 0)} of ${plural(s.candidates?.length || 0, 'candidate')} kept`;
      if (file === '00_params.json') return 'Limits and versions for this run';
      if (file === '00_prompts.json') return 'The instructions each role was given';
    } catch { /* fall through */ }
    return '';
  }
  function stageShort(file, s) {
    try {
      if (file === '01_hypotheses.json') return plural(s.output?.hypotheses?.length || 0, 'idea');
      if (file === '02_design.json') return `${n0(s.specs?.length || 0)} planned`;
      if (file === '03_results.json') return `${n0(s.results?.length || 0)} run`;
      if (file === '04_audit.json') return `${n0(s.kept?.length || 0)} kept`;
      if (file === '05_robustness.json') return `${n0(s.survivors?.length || 0)} survived`;
      if (file === '06_conditional.json') return s.skipped_reason ? 'skipped' : `${n0(Object.keys(s.dropped || {}).length)} dropped`;
      if (file === '07_evidence.json') return plural(s.candidates?.filter((c) => c.claimed).length || 0, 'finding');
    } catch { /* fall through */ }
    return 'done';
  }
  function stagesTab({ stages, live: running, run }) {
    const files = Object.keys(stages).sort();
    if (!files.length) return `<div class="card empty"><h2>${running ? 'No stage has finished yet' : 'No stage files'}</h2><p>${running ? 'Each stage writes a file when it ends.' : 'This investigation did not save stage files.'}</p></div>`;
    return `<div class="card">${files.map((f) => { const s = stages[f] || {}; return `<details class="raw"><summary><b>${esc(FILE_NAME[f] || f)}</b><span>${s._error ? 'This file is damaged' : esc(stageLine(f, s))}</span></summary><pre>${esc(JSON.stringify(s, null, 2))}</pre></details>`; }).join('')}${src(`/runs/${run.run_id}/stages`, `${plural(files.length, 'file')}, written as each stage ended`)}</div>`;
  }
  function testsTab({ run, tests, d }) {
    if (!tests.length) return `<div class="card empty"><h2>No test has been counted</h2><p>Tests appear here as the server runs them.</p></div>`;
    return grid('tests', tests, [
      { f: 'test_index', label: '#', fmt: 'int', r: 1 },
      { f: 'spec.variables', label: 'Predictor', render: (v) => (v || []).map((x) => cand(d, x)).join(' ') || nil },
      { f: 'spec.test.kind', label: 'Test', name: 'test.kind', fmt: 'code', hide: 1 },
      { f: 'spec.test.start', label: 'From', fmt: 'month', hide: 1 },
      { f: 'spec.test.end', label: 'To', fmt: 'month', hide: 1 },
      { f: 'spec.test.net_of', label: 'Net of', fmt: 'code', hide: 1 },
      { f: 'result.results.0.signed_t', label: 't-statistic', fmt: 'num', r: 1, cls: 'big' },
      { f: 'result.hurdle', label: 'Bar faced', fmt: 'num', r: 1 },
      { f: 'result.results.0.passes_hurdle', label: 'Result', render: (v, t) => (t.status !== 'ok' ? badge(pretty(t.status), 'bad') : t.repeat_of != null ? badge('Repeat, free', '') : v ? badge('Clears', 'good') : badge('Below the bar', '')) },
      { f: 'result.looks_so_far', label: 'Count after', fmt: 'int', r: 1, hide: 1 },
    ], { unit: 'counted test', source: `/runs/${run.run_id}/tests`, note: 'a repeat of the same test is free' });
  }
  function activityTab({ activity, run, route, d }) {
    if (!activity) return '<div class="skel"><div class="s3"></div></div>';
    const hit = Number(route.query.event) || 0;
    if (!activity.events.length) return `<div class="card empty"><h2>No event yet</h2><p>Model calls, tests and code decisions appear here as they happen.</p></div>`;
    const rows = activity.events.map((e) => { const raw = String(e.text || '').replace(/^[A-Za-z]+:\s*/, ''); let data; try { data = JSON.parse(raw); } catch { data = { text: raw.slice(0, 600) }; } return { index: e.index, time: e.time, kind: e.kind, data }; });
    return grid('activity', rows, [
      { f: 'index', label: '#', fmt: 'int', r: 1 },
      { f: 'time', label: 'Time', fmt: 'clock' },
      { f: 'kind', label: 'Event', fmt: 'code' },
      { f: 'data.stage', label: 'Stage', name: 'stage | role', render: (v, r) => (v || r.data.role ? FMT.code(v || r.data.role) : nil) },
      { f: 'data.variable', label: 'Predictor', render: (v) => (v ? cand(d, v) : nil) },
      { f: 'data.signed_t', label: 't', fmt: 'num', r: 1 },
      { f: 'data.hurdle', label: 'Bar', fmt: 'num', r: 1, hide: 1 },
      { f: 'data.looks_so_far', label: 'Count', fmt: 'int', r: 1, hide: 1 },
      { f: 'data.status', label: 'Outcome', name: 'status | decision | valid', hide: 1, render: (v, r) => { const x = v ?? r.data.decision ?? (r.data.valid != null ? `valid: ${r.data.valid}` : r.data.text); return x == null ? nil : FMT.code(x); } },
    ], { title: 'Activity', unit: 'event', source: `/runs/${run.run_id}/activity`, note: activity.truncated ? `showing ${n0(activity.events.length)} of ${n0(activity.total)}` : '', attrs: (r) => `id="ev-${r.index}"${r.index === hit ? ' data-hit' : ''}`,
      tools: `<div class="toolbar"><a class="btn sm quiet" href="#/search?run=${esc(run.run_id)}">${ic('search')}Search this investigation</a><a class="btn sm quiet" href="/runs/${esc(run.run_id)}/transcript">${ic('download')}Download the transcript</a></div>` });
  }
  function recordTab({ run, launch, full }) {
    const rows = [['Investigation', run.run_id], ['Dataset', run.case_id], ['Model', run.model_id === 'stub' ? 'Deterministic demo (no LLM)' : run.model_id], ['Started', when(run.started)], ['Duration', run.wall_seconds != null ? `${run.wall_seconds} s` : '–'], ['Cost', run.usage?.cost_usd != null ? `$${Number(run.usage.cost_usd).toFixed(2)}` : 'Not recorded'], ['Model calls', n0(run.counts?.model_calls)], ['Tests requested', n0(run.counts?.tests)], ['Code revision', run.code_commit], ['Prompt version', run.prompt_version], ['Test interface', run.test_interface ? `${run.test_interface.version}, at most ${n0(run.test_interface.max_looks_per_run)} tests per run` : '–'], ['Launch', launch?.state]];
    return `<div class="stack"><div class="card pad"><dl class="kv">${rows.map(([k, v]) => `<dt>${esc(k)}</dt><dd class="${/^[rue]-|^[0-9a-f]{12,}/.test(String(v)) ? 'num' : ''}">${esc(v ?? '–')}</dd>`).join('')}</dl></div>
      <div class="formrow"><a class="btn" href="/runs/${esc(run.run_id)}/export">Export the record (JSON)</a><a class="btn quiet" href="/runs/${esc(run.run_id)}/transcript">Download the transcript</a></div>
      <div class="card"><details class="raw"><summary><b>Full record</b><span>as the server returns it</span></summary><pre>${esc(JSON.stringify(full, null, 2))}</pre></details></div></div>`;
  }

  function checkCard({ run, claim, hold, live: running, d }) {
    const st = hold?.state, n = claim?.claims?.length || 0;
    let tag, text, act = '';
    if (running) { tag = badge('Not yet', ''); text = 'It becomes available when the investigation completes with at least one finding.'; }
    else if (st === 'available') { tag = badge('Ready', 'live'); text = `${plural(n, 'finding')} can be checked against the months the search never saw. This runs once. It freezes the findings and closes this dataset to new tests.`; act = '<button class="btn primary" id="check">Run the held-back check</button>'; }
    else if (st === 'reserved') { tag = badge('In progress', 'live'); text = 'The held-back months are open and the check is running.'; }
    else if (st === 'completed') { const pc = hold.per_candidate || [], ok = pc.filter((q) => q.passes_holdout === true).length; tag = badge('Complete', 'good'); text = `${n0(ok)} of ${plural(pc.length, 'finding')} passed on the held-back months.${ok ? ' That supports persistence. It does not show cause.' : ''} Opened ${esc(when(hold.opened_at))}. Research on this dataset is closed.`; }
    else if (st === 'failed') { tag = badge('Failed', 'bad'); text = 'The check could not finish. It used the one access to the held-back months, and no partial figure is shown.'; }
    else if (st === 'family_closed') { tag = badge('Closed', ''); text = `The held-back months for this data were opened by <a href="#/run/${esc(hold.run_id)}">another investigation</a>. They can be opened once.`; }
    else { tag = badge('Not available', ''); text = `${esc(hold?.reason || (run.status === 'done' && !n ? 'There is no finding to check.' : 'This investigation cannot be checked.'))} This is not a failed check.`; }
    return `<div class="card check ${st === 'available' ? 'accent' : ''}"><div class="card-body"><div class="txt"><h2>${ic('lock')}Held-back check ${tag}</h2><p>${text}</p><div id="check-msg" aria-live="polite"></div></div>${act ? `<div class="act">${act}</div>` : ''}</div>${hold && run.run_id ? src(`/runs/${run.run_id}/holdout`, st === 'completed' ? 'Frozen receipt' : `state: <code>${esc(st || 'none')}</code>`) : ''}</div>`;
  }

  async function viewRun(route, live) {
    const id = route.parts[1], tab = TABS.some(([k]) => k === route.parts[2]) ? route.parts[2] : 'findings';
    head({ title: 'Investigation', crumb: [['Investigations', '#/']] });
    let sig = null, first = true;
    const load = async () => {
      const [full, stages, hold, datasets] = await Promise.all([api(`/runs/${encodeURIComponent(id)}`), api(`/runs/${encodeURIComponent(id)}/stages`).catch(() => ({})), api(`/runs/${encodeURIComponent(id)}/holdout`).catch(() => null), first ? api('/datasets').catch(() => []) : Promise.resolve(viewRun.datasets || [])]);
      viewRun.datasets = datasets;
      const activity = tab === 'activity' ? await api(`/runs/${encodeURIComponent(id)}/activity${route.query.event ? `?event=${encodeURIComponent(route.query.event)}` : ''}`).catch(() => ({ events: [], total: 0 })) : null;
      return { full, stages: stages || {}, hold, datasets, activity };
    };
    const draw = ({ full, stages, hold, datasets, activity }) => {
      const run = full.run || {}, launch = full.launch, claim = full.claim, tests = full.tests || [];
      const d = datasets.find((x) => x.case_id === run.case_id), running = isLive(run, launch), [st, tone] = runStatus(run, launch);
      const ctx = { run, launch, claim, tests, d, hold, stages, live: running, activity, route, full };
      const dur = run.wall_seconds != null ? `${Number(run.wall_seconds).toFixed(Number(run.wall_seconds) < 10 ? 1 : 0)} s` : running ? 'Running' : '–';
      head({ title: dsName(d), crumb: [['Investigations', '#/']], tag: badge(st, tone),
        meta: [['Investigation', `<span class="num">${esc(run.run_id || id)}</span>${copyBtn(run.run_id || id)}`], ['Dataset', d ? `<a class="num" href="#/dataset/${esc(d.dataset_hash)}">${esc(run.case_id)}</a>` : `<span class="num">${esc(run.case_id || '–')}</span>`], ['Model', esc(run.model_id === 'stub' ? 'Demo model' : run.model_id || '–')], ['Started', esc(when(run.started))], ['Duration', esc(dur)]],
        actions: `<a class="btn sm" href="/runs/${esc(id)}/export">${ic('download')}Export the record</a>${d ? `<a class="btn sm quiet" href="#/dataset/${esc(d.dataset_hash)}">${ic('data')}Dataset</a>` : ''}` });
      const doneFiles = STAGES.map(([f]) => f in stages), firstOpen = doneFiles.indexOf(false);
      const hs = hold?.state, n = claim?.claims?.length || 0, tcount = run.looks_counted ?? run.counts?.tests ?? tests.length;
      const [hc0] = checkSummary(hs === 'completed' ? { state: 'completed', checked: hold.per_candidate?.length, passed: hold.per_candidate?.filter((p) => p.passes_holdout === true).length, inconclusive: hold.per_candidate?.filter((p) => p.passes_holdout == null).length } : { state: hs });
      const hc = running ? 'Not yet' : hc0;
      const body = tab === 'findings' ? findingsTab(ctx) : tab === 'stages' ? stagesTab(ctx) : tab === 'tests' ? testsTab(ctx) : tab === 'activity' ? activityTab(ctx) : recordTab(ctx);
      const keep = { y: scrollY, open: $$('#view details[open] > summary b').map((b) => b.textContent) };
      const pm = d?.prepare_manifest || {};
      const pipe = STAGES.map(([f, name], i) => { const cls = doneFiles[i] ? 'done' : running && i === firstOpen ? 'on' : '';
        return `<li class="${cls}"><span class="node">${doneFiles[i] ? ic('check') : i + 1}</span><b>${name}</b><span class="r">${doneFiles[i] ? esc(stageShort(f, stages[f] || {})) : cls === 'on' ? 'running' : running ? 'waiting' : 'not reached'}</span></li>`; }).join('')
        + `<li class="gate ${hs === 'completed' ? 'done' : hs === 'available' ? 'ready' : ''}"><span class="node">${hs === 'completed' ? ic('check') : ic('lock')}</span><b>Held-back check</b><span class="r">${esc(hs === 'completed' ? hc.toLowerCase() : hs === 'available' ? 'ready to run' : running ? 'waiting' : hc.toLowerCase())}</span></li>`;
      const count = { findings: running ? null : n, tests: tests.length, stages: Object.keys(stages).length || null };
      view(`<div class="stack">
        ${launch?.demo_mode || run.model_id === 'stub' ? '<div class="note"><b>Demo model.</b> The model answers are fixed, so the ideas and reasons are placeholders. The tests, the count and the bar are computed from this dataset.</div>' : ''}
        <section class="card summary" aria-label="Summary">
          <div class="tiles flat">
            <div class="tile"><div class="k">Tests counted</div><div class="v">${n0(tcount)}</div><div class="n">in this investigation</div></div>
            <div class="tile"><div class="k">Bar to clear</div><div class="v">${run.hurdle_applied != null ? f2(run.hurdle_applied) : '–'}</div><div class="n">t-statistic, after ${plural(run.looks_so_far ?? tcount, 'test')} on this data</div></div>
            <div class="tile"><div class="k">Findings</div><div class="v">${running ? '–' : n0(n)}</div><div class="n">${running ? 'still running' : n ? 'cleared the bar and the checks' : 'none claimed'}</div></div>
            <div class="tile"><div class="k">Held-back check</div><div class="v text">${esc(hc)}</div><div class="n">${hs === 'completed' ? `bar ${f3(hold.hurdle)}, one-sided` : 'runs once per dataset'}</div></div>
          </div>
          <div class="pipe-head"><h3>Progress</h3><span>${n0(doneFiles.filter(Boolean).length)} of ${STAGES.length} stages complete${running ? ' · updating every 3 seconds' : ''}</span></div>
          <ol class="pipe" aria-label="Stages">${pipe}</ol>
        </section>
        <div class="tabs" role="tablist" aria-label="Investigation">${TABS.map(([k, t]) => `<button role="tab" aria-selected="${k === tab}" data-tab="${k}" tabindex="${k === tab ? 0 : -1}">${t}${count[k] != null ? `<span class="count">${n0(count[k])}</span>` : ''}</button>`).join('')}</div>
        <div role="tabpanel" class="stack">${tab === 'findings' ? checkCard(ctx) : ''}${body}</div></div>`);
      for (const b of $$('#view details > summary b')) if (keep.open.includes(b.textContent)) b.closest('details').open = true;
      if (!first) scrollTo(0, keep.y);
      const tabs = $$('.tabs button');
      tabs.forEach((b, i) => { b.addEventListener('click', () => { location.hash = `#/run/${id}/${b.dataset.tab}`; }); b.addEventListener('keydown', (e) => { if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') { e.preventDefault(); tabs[(i + (e.key === 'ArrowRight' ? 1 : tabs.length - 1)) % tabs.length].click(); } }); });
      if (first && route.query.event) $(`#ev-${Number(route.query.event)}`)?.scrollIntoView({ block: 'center' });
      $('#check')?.addEventListener('click', async (e) => {
        const button = e.currentTarget;
        const ok = await dialog(`<h2>Run the held-back check</h2><p>This opens the months that were kept out of the search.</p><ul><li>The ${n === 1 ? 'finding is' : `${n0(n)} findings are`} frozen as they stand and tested once.</li><li>It can be run one time for this dataset, including re-uploads of the same returns.</li><li>After it, no new test or investigation can be counted on this data.</li></ul>
          <label class="ack"><input type="checkbox" id="ack"><span>I understand that this cannot be undone or repeated.</span></label>
          <div class="row"><button class="btn" value="">Cancel</button><button class="btn primary" id="confirm" value="ok" disabled>Run the check</button></div>`, (dl) => { $('#ack', dl).addEventListener('change', (ev) => { $('#confirm', dl).disabled = !ev.target.checked; }); });
        if (ok !== 'ok') return;
        button.disabled = true; button.textContent = 'Running the check…';
        try { await api(`/runs/${encodeURIComponent(id)}/holdout`, { method: 'POST' }); toast('The held-back check is complete.'); if (live()) tick(true); } catch (err) {
          if (live()) { $('#check-msg').innerHTML = problems(err); button.textContent = 'Reload to see the status'; button.disabled = false; button.addEventListener('click', () => render(), { once: true }); }
        }
      });
      return running;
    };
    const tick = async (force) => {
      let data;
      try { data = await load(); } catch (e) {
        if (!live()) return;
        if (first) { view(e.status === 404 ? `<div class="card empty"><h2>Investigation not found</h2><p>The id <span class="num">${esc(id)}</span> is not on this server.</p><div class="actions"><a class="btn" href="#/">All investigations</a></div></div>` : errorBox(e)); return; }
        toast(`Updates stopped: ${e.message} Reload to reconnect.`); return;
      }
      if (!live()) return;
      const r = data.full.run || {};
      const next = JSON.stringify([r.status, data.full.launch?.state, Object.keys(data.stages), data.hold?.state, data.full.tests?.length, data.activity?.total]);
      let running = isLive(r, data.full.launch);
      if (force || next !== sig) { sig = next; running = draw(data); }
      stamp();
      first = false;
      if (running) S.poll = setTimeout(tick, 3000);
    };
    await tick(true);
  }

  // ---------- Test ledger ----------
  async function viewLedger(route, live) {
    const gid = route.parts[1];
    head({ title: 'Test ledger', sub: 'Every request to test something against returns goes through one counter per dataset. A new test raises the bar. A repeat of the same test is free.' });
    const [log, datasets, runs] = await Promise.all([api('/log?kind=research&groups=200'), api('/datasets').catch(() => []), api('/runs').catch(() => [])]);
    if (!live()) return;
    const groups = log.groups || [], byCase = Object.fromEntries(datasets.map((d) => [d.case_id, d]));
    if (!groups.length) { view(`<div class="card empty"><h2>No test has been counted on your data</h2><p>The ledger fills when an investigation runs. An empty ledger here does not describe the benchmark runs, which keep their own counters.</p><div class="actions"><a class="btn primary" href="#/new">Upload a dataset</a></div></div>`); return; }
    if (gid) {
      const g = groups.find((x) => x.group_id === gid);
      if (!g) { view(`<div class="card empty"><h2>Counter not found</h2><div class="actions"><a class="btn" href="#/ledger">All counters</a></div></div>`); return; }
      const d = byCase[g.case_id], folder = (cid) => runs.find((r) => r.counter_id === cid)?.run_id || g.run_folders?.[cid];
      head({ title: dsName(d) || g.case_id, crumb: [['Test ledger', '#/ledger']], sub: `One counter for this dataset. ${plural(g.count_now, 'test')} counted, bar now ${f2(g.bar_now)}.`, actions: d ? `<a class="btn sm" href="#/dataset/${esc(d.dataset_hash)}">Dataset</a>` : '' });
      view(`<div class="stack"><div class="tiles">
          <div class="tile"><div class="k">Requests</div><div class="v">${n0(g.n_tests)}</div></div><div class="tile"><div class="k">Counted</div><div class="v">${n0(g.n_counted ?? g.count_now)}</div></div>
          <div class="tile"><div class="k">Repeats, free</div><div class="v">${n0(g.n_repeats)}</div></div><div class="tile"><div class="k">Rejected</div><div class="v">${n0(g.n_rejected)}</div></div>
          <div class="tile"><div class="k">Bar now</div><div class="v">${f2(g.bar_now)}</div><div class="n">after ${plural(g.count_now, 'counted test')}</div></div></div>
        <div class="card"><div class="card-head"><h2>The bar as the count grew</h2></div><div class="card-body">${barChart(g.tests, g.bar_next)}</div></div>
        ${grid('ledger', g.tests || [], [
          { f: 'count_after', label: 'Count after', fmt: 'int', r: 1 },
          { f: 'variables', label: 'Predictor', render: (v) => (v || []).map((x) => cand(d, x)).join(' ') || nil },
          { f: 'kind', label: 'Entry', render: (v) => (v === 'counted' ? badge('Counted', 'good') : v === 'repeat' ? badge('Repeat, free', '') : badge(pretty(v), 'warn')) },
          { f: 'results.0.signed_t', label: 't-statistic', fmt: 'num', r: 1, cls: 'big' },
          { f: 'results.0.passes', label: 'Clears', fmt: 'bool' },
          { f: 'bar_after', label: 'Bar after', fmt: 'num', r: 1 },
          { f: 'reason', label: 'Reason', hide: 1 },
          { f: 'run_id', label: 'Investigation', hide: 1, render: (v) => { const rf = folder(v); return rf ? `<a class="num" href="#/run/${esc(rf)}/tests">${esc(rf)}</a>` : nil; } },
          { f: 'created', label: 'Time', fmt: 'time', hide: 1 },
        ], { title: 'Every request on this dataset', unit: 'request', source: '/log?kind=research' })}</div>`);
      armCharts();
      return;
    }
    const total = groups.reduce((a, g) => a + (g.count_now || 0), 0);
    view(`<div class="stack"><div class="tiles"><div class="tile"><div class="k">Datasets with tests</div><div class="v">${n0(groups.length)}</div></div><div class="tile"><div class="k">Tests counted</div><div class="v">${n0(total)}</div><div class="n">each dataset has its own count</div></div><div class="tile"><div class="k">Highest bar</div><div class="v">${f2(Math.max(...groups.map((g) => g.bar_now || 0)))}</div></div></div>
      ${grid('counters', groups, [
        { f: 'case_id', label: 'Dataset', render: (v, g) => `<a class="main" href="#/ledger/${esc(g.group_id)}">${esc(dsName(byCase[v]) || v)}</a><span class="sub num">${esc(v)}</span>` },
        { f: 'n_tests', label: 'Requests', fmt: 'int', r: 1 },
        { f: 'count_now', label: 'Counted', fmt: 'int', r: 1 },
        { f: 'n_repeats', label: 'Repeats', fmt: 'int', r: 1, hide: 1 },
        { f: 'n_rejected', label: 'Rejected', fmt: 'int', r: 1, hide: 1 },
        { f: 'bar_now', label: 'Bar now', fmt: 'num', r: 1 },
        { f: 'last_at', label: 'Latest', fmt: 'time', hide: 1 },
      ], { unit: 'counter', source: '/log?kind=research', href: (g) => `#/ledger/${g.group_id}` })}</div>`);
  }

  // ---------- Search ----------
  async function viewSearch(route, live) {
    const q = (route.query.q || '').trim(), only = /^[re]-[\w-]+$/.test(route.query.run || '') ? route.query.run : '';
    head({ title: 'Search', sub: 'Ask what past investigations did. The search reads the transcripts: every model call, test and code decision.' });
    view(`<form class="toolbar" id="ask" role="search"><input type="search" id="sq" value="${esc(q)}" placeholder="e.g. which runs tested earnings yield" aria-label="Question" style="max-width:520px"><button class="btn primary">Search</button></form>${only ? `<p class="scope">Searching within <a class="num" href="#/run/${esc(only)}">${esc(only)}</a> · <a href="#/search${q ? `?q=${encodeURIComponent(q)}` : ''}">search every investigation</a></p>` : ''}<div id="hits" aria-live="polite"></div>`);
    $('#ask').addEventListener('submit', (e) => { e.preventDefault(); const v = $('#sq').value.trim(); if (v.length >= 2) location.hash = `#/search?q=${encodeURIComponent(v)}${only ? `&run=${encodeURIComponent(only)}` : ''}`; });
    if (!q) $('#sq').focus();
    const index = await api('/ask/index').catch(() => null);
    if (!live()) return;
    if (index && !index.runs) { $('#hits').innerHTML = `<div class="card empty"><h2>No transcript is searchable yet</h2><p>Transcripts become searchable after the operator adds them to the search index. <a href="/docs/search.html" target="_blank" rel="noopener">How search works</a></p></div>`; return; }
    if (!q) { $('#hits').innerHTML = index ? `<p class="faint">${plural(index.runs, 'investigation')} searchable, ${n0(index.passages)} passages.</p>` : ''; return; }
    $('#hits').innerHTML = '<div class="loading">Searching…</div>';
    try {
      const out = await api(`/ask?q=${encodeURIComponent(q)}&k=12${only ? `&run=${encodeURIComponent(only)}` : ''}`);
      if (!live()) return;
      const hits = (out.hits || []).filter((h) => h.score == null || h.score >= 0.15);
      $('#hits').innerHTML = hits.length ? `<div class="hits">${hits.map((h) => `<div class="card hit-card"><div class="top"><a class="num" href="#/run/${esc(h.run_id)}/activity?event=${esc(h.seq)}">${esc(h.run_id)}</a><span class="faint">step ${n0(h.seq)}</span>${h.score != null ? badge(h.score >= 0.5 ? 'Close match' : h.score >= 0.35 ? 'Loose match' : 'Weak match', h.score >= 0.5 ? 'good' : '') : ''}</div><p>${esc(String(h.text || '').slice(0, 420))}${String(h.text || '').length > 420 ? '…' : ''}</p></div>`).join('')}</div>` : `<div class="card empty"><h2>Nothing close</h2><p>No passage in the searchable transcripts matches that question.</p></div>`;
    } catch (e) { if (live()) $('#hits').innerHTML = errorBox(e, false); }
  }

  // ---------- Benchmark (system) ----------
  async function viewBenchmark(route, live) {
    head({ title: 'Benchmark', sub: 'How the system was tested: runs on prepared datasets where the right answer is known. This is separate from research on your data and says nothing about your datasets.' });
    const b = await api('/benchmark').catch(() => null);
    if (!live()) return;
    const t = b?.totals || {};
    const card = (href, title, text, ext = '') => `<a class="card" href="${href}" ${ext}><b>${title} <span aria-hidden="true">↗</span></b><span>${text}</span></a>`;
    view(`<div class="stack"><div class="note">The benchmark is a system view for the team. It has its own counters, one per test case, and its own console.</div>
      <div class="tiles">
        <div class="tile"><div class="k">Suite runs</div><div class="v">${n0(t.suite_runs)}</div><div class="n">on this server</div></div>
        <div class="tile"><div class="k">Run folders</div><div class="v">${n0(t.run_folders)}</div><div class="n">every run, benchmark and research</div></div>
        <div class="tile"><div class="k">Runs on uploaded data</div><div class="v">${n0(t.user_data_runs)}</div><div class="n">shown under Investigations</div></div>
        <div class="tile"><div class="k">Counters</div><div class="v">${n0(t.groups)}</div><div class="n">one per dataset or case</div></div>
      </div>
      <div class="card"><div class="card-head"><h2>Benchmark console</h2><p>These open the keyboard-driven console, which holds the benchmark views.</p></div><div class="card-body"><div class="linkcards">
        ${card('/console2.html#/benchmark', 'Results', 'False claims and detections by approach and model.')}
        ${card('/console2.html#/runs?view=suite', 'Suite runs', 'One row per run of a whole suite, with the scoreboard.')}
        ${card('/console2.html#/runs?view=cases', 'Case runs', 'Every run on one benchmark case, with filters.')}
        ${card('/console2.html#/runs?view=sweep', 'Settings sweep', 'How the results move with each setting.')}
        ${card('/console2.html#/ledger?kind=eval', 'Benchmark ledger', 'The counters for the benchmark cases.')}
        ${card('/results.html', 'Registered results', 'The registered tables and paired tests from the study.')}
        ${card('/docs/benchmark.html', 'Method', 'How the datasets with known answers were built and scored.', 'target="_blank" rel="noopener"')}
      </div></div>${src('/benchmark', 'Totals as the server reports them')}</div></div>`);
  }

  // ---------- router ----------
  const ROUTES = { '': ['home', viewHome], new: ['home', viewNew], run: ['home', viewRun], datasets: ['datasets', viewDatasets], dataset: ['datasets', viewDataset], ledger: ['ledger', viewLedger], search: ['search', viewSearch], benchmark: ['benchmark', viewBenchmark] };
  function parse() {
    const raw = location.hash.replace(/^#\/?/, ''), [path, qs = ''] = raw.split('?');
    return { parts: path.split('/').filter(Boolean).map(decodeURIComponent), query: Object.fromEntries(new URLSearchParams(qs)) };
  }
  let lastPath = null;
  const stamp = () => { const f = $('#fetched'); if (f) f.textContent = ` · read ${new Date().toLocaleTimeString('en-GB')}`; };
  async function render() {
    const route = parse(), [nav, fn] = ROUTES[route.parts[0] || ''] || [null, null];
    if (route.parts[0] === 'new') {
      const ok = await login();
      if (parse().parts[0] !== 'new') return; // the visitor left while the box was open
      // cancelled: back to the page the visitor was on, or to the list when the address was opened directly
      if (!ok) { if (lastPath === null) location.replace('#/'); else history.back(); return; }
    }
    const gen = ++S.gen, live = () => gen === S.gen;
    clearTimeout(S.poll);
    for (const a of $$('[data-nav]')) { if (a.dataset.nav === nav) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current'); }
    const path = route.parts.slice(0, 2).join('/');
    if (!fn) { head({ title: 'Page not found' }); view(`<div class="card empty"><h2>There is no page at this address</h2><div class="actions"><a class="btn" href="#/">Investigations</a></div></div>`); return; }
    if (path !== lastPath) { view('<div class="skel" aria-label="Loading"><div class="s1"></div><div class="s2"></div><div class="s3"></div></div>'); scrollTo(0, 0); }
    try { await fn(route, live); stamp(); } catch (e) { if (live()) { view(errorBox(e)); } }
    if (live() && path !== lastPath) { lastPath = path; $('#main').focus({ preventScroll: true }); }
  }
  document.addEventListener('click', (e) => {
    if (e.target.closest('[data-retry]')) { render(); return; }
    if (gridEvent(e)) return;
    const cp = e.target.closest('[data-copy]');
    if (cp) { navigator.clipboard?.writeText(cp.dataset.copy).then(() => toast('Copied'), () => {}); return; }
    const tr = e.target.closest('tr[data-href]');
    if (tr && !e.target.closest('a, button, input')) location.hash = tr.dataset.href;
  });
  addEventListener('hashchange', render);

  const NAV_IC = { home: 'flask', datasets: 'data', ledger: 'list', search: 'search', benchmark: 'bars' };
  for (const a of $$('.menu a')) a.insertAdjacentHTML('afterbegin', ic(NAV_IC[a.dataset.nav] || 'book'));
  $('.side .new')?.insertAdjacentHTML('afterbegin', ic('plus'));
  $('#main').insertAdjacentHTML('beforeend', `<footer class="foot"><span><span class="led"></span>Live data from <code>${esc(location.host)}</code><span id="fetched"></span></span><span><a href="/docs/" target="_blank" rel="noopener">Docs</a><a href="/docs/api.html" target="_blank" rel="noopener">API reference</a></span></footer>`);
  fixLinks(document);
  if (DOCS !== '/docs/') new MutationObserver(() => fixLinks(document)).observe(document.body, { childList: true, subtree: true });
  (async () => {
    const st = $('#status');
    try {
      S.caps = await api('/capabilities');
      st.className = 'status ok';
      st.innerHTML = `<span class="led"></span><span>Connected${S.caps.demo_mode ? '<br>Demo model, no LLM' : S.caps.model ? `<br>${esc(S.caps.model)}` : ''}${S.caps.write_access_required ? '<br>Changes need an access code' : ''}</span>`;
    } catch (e) { st.className = 'status down'; st.innerHTML = `<span class="led"></span><span>Not connected<br>${esc(e.message)}</span>`; }
    render();
  })();
})();
