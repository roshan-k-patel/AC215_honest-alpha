const $ = (s, root = document) => root.querySelector(s);
const esc = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const number = (v, digits = 0) => v === null || v === undefined ? '—' : Number(v).toLocaleString(undefined, {maximumFractionDigits: digits});
const date = s => s && Number.isFinite(Date.parse(s)) ? new Date(s).toLocaleDateString(undefined, {month:'short',day:'numeric',year:'numeric'}) : 'Date unavailable';
const duration = s => s == null ? '—' : s < 60 ? `${number(s, 1)} sec` : `${number(s / 60, 1)} min`;
const pretty = s => String(s ?? '').replaceAll('_', ' ').replace(/^./, c => c.toUpperCase());
const badge = (text, type = '') => `<span class="badge ${type}">${esc(text)}</span>`;
const state = {datasets: [], runs: [], caps: {}, generation: 0, poll: null, runTab: 'findings', tabRequest: 0, eventFocus: null, ledgerKind: 'research'};
let names = {};
let operatorToken = ''; // kept in this page's memory, never a URL or persistent browser storage
try { const saved = JSON.parse(localStorage.getItem('honest-alpha-dataset-names') || '{}');
  if (saved && typeof saved === 'object' && !Array.isArray(saved)) names = saved;
} catch {}
const datasetName = d => names[d.dataset_hash] || `Dataset ${d.case_id || d.dataset_hash?.slice(0, 8) || ''}`;
const runName = r => {
  const dataset = state.datasets.find(d => d.case_id === r.case_id);
  if (dataset) return datasetName(dataset);
  if (r.recorded_example) {
    if (r.tier === 0) return 'Benchmark: no planted signal';
    if (Number.isInteger(r.tier) && r.tier > 0) return `Benchmark: signal tier ${r.tier}`;
    return `Recorded investigation ${r.run_id?.slice(-6) || ''}`;
  }
  return `Investigation ${r.run_id?.slice(-6) || ''}`;
};
const statusBadge = r => r.status === 'ledger_only' ? badge('Test record only', 'warn') : r.status === 'running' ? badge('Investigating', 'active') : r.status === 'done' && r.claim_valid === false ? badge('Invalid report', 'warn') : r.status === 'done' ? badge('Completed', 'good') : badge(pretty(r.status || 'Unknown'), 'bad');

async function request(path, options = {}) {
  if (state.caps.write_access_required && !['GET','HEAD','OPTIONS'].includes((options.method || 'GET').toUpperCase())) {
    if (location.protocol !== 'https:' && !['localhost','127.0.0.1'].includes(location.hostname)) {
      throw new Error('Use the secure HTTPS address to enable research access.');
    }
    if (!operatorToken) operatorToken = window.prompt('Enter the operator access code to change this workspace.') || '';
    if (!operatorToken) throw new Error('Operator access was not provided.');
    options = {...options, headers: {...options.headers, Authorization: `Bearer ${operatorToken}`}};
  }
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 90000);
  try {
    const response = await fetch(path, {...options, signal: controller.signal});
    if (response.status === 401) operatorToken = '';
    const body = await response.json().catch(() => null);
    if (!response.ok) {
      const detail = body?.problems || body?.detail || body?.errors || (response.status === 404 ? 'The requested record was not found.' : `Request failed (${response.status}).`);
      const error = new Error(Array.isArray(detail) ? detail.map(x => typeof x === 'string' ? x : x.msg || JSON.stringify(x)).join('\n') : String(detail));
      error.status = response.status; error.datasetHash = body?.dataset_hash; throw error;
    }
    if (body === null) throw new Error('The server returned an unreadable response.');
    return body;
  } catch (e) {
    if (e.name === 'AbortError') throw new Error('The request timed out. Check your connection and try again.');
    throw e;
  } finally { clearTimeout(timer); }
}
function message(e) { return `<div class="notice error" role="alert">${esc(e.message).replaceAll('\n','<br>')}</div>`; }
function empty(title, copy, action = '') { return `<div class="empty"><span class="empty-symbol" aria-hidden="true">◇</span><h3>${esc(title)}</h3><p>${esc(copy)}</p>${action}</div>`; }
function head(title, copy, actions = '') { return `<div class="page-head"><div><h1>${esc(title)}</h1><p>${esc(copy)}</p></div>${actions}</div>`; }
function toast(text) { const t = $('#toast'); t.textContent = text; t.hidden = false; setTimeout(() => t.hidden = true, 5000); }
function storeName(hash, name) { names[hash] = name; try { localStorage.setItem('honest-alpha-dataset-names', JSON.stringify(names)); } catch {} }
async function refreshData() {
  const [datasets, runs] = await Promise.all([request('/datasets'), request('/runs')]);
  state.datasets = datasets; state.runs = runs;
}
function validationSummary(r) {
  const v = r.holdout_validation;
  if (v?.state === 'completed') return `${number(v.passed)} / ${number(v.checked)} passed holdout${v.inconclusive ? ` · ${number(v.inconclusive)} inconclusive` : ''}`;
  if (v?.state === 'failed') return 'Holdout evaluation failed';
  if (v?.state === 'reserved') return 'Holdout reserved; result unavailable';
  if (v?.state === 'family_closed') return 'Family closed; another claim was frozen';
  if (v?.state === 'unavailable') return 'Holdout status unavailable';
  return r.scored ? 'Scorer results available' : r.status === 'done' ? 'Holdout not evaluated' : 'Awaiting results';
}
function runTable(runs) {
  if (!runs.length) return empty('No investigations to show', 'Upload a dataset to start an investigation, or change your filters.', '<a class="button" href="#new">Upload a dataset</a>');
  return `<div class="table-wrap"><table><thead><tr><th>Investigation</th><th>Status</th><th>Agent-proposed findings</th><th>Started</th><th></th></tr></thead><tbody>${runs.map(r => `<tr><td><a href="#run/${encodeURIComponent(r.run_id)}">${esc(runName(r))}</a><span class="subline">${r.recorded_example ? 'Recorded example' : esc(r.model_id || 'Model pending')} · ${esc(r.run_id)}</span></td><td>${statusBadge(r)}</td><td>${r.claim_valid === true ? number(r.n_claims) : '—'}<span class="subline">${esc(validationSummary(r))}</span></td><td class="nowrap">${date(r.started)}</td><td><a href="#run/${encodeURIComponent(r.run_id)}" aria-label="Open ${esc(runName(r))}">View</a></td></tr>`).join('')}</tbody></table></div>`;
}
function overview() {
  $('#content').innerHTML = head('Investigations', 'Explore your data. Understand what the evidence supports.') + `
    <section class="intro"><div class="intro-copy"><h2>Which return predictors deserve further research?</h2><p>For quantitative researchers reviewing potential signals: upload a panel, inspect the agent’s findings, and see which claims have independent validation. Keep the evidence for your next research decision.</p><div class="actions"><a class="button primary" href="#new">Start with a dataset</a>${state.runs.some(r => r.recorded_example) ? '<button class="button quiet" id="view-example">Explore an example</button>' : ''}</div></div><div class="process" aria-label="Research workflow"><div class="process-step"><span class="step-number">1</span><div><strong>Prepare your data</strong><p>Check the dataset and reserve holdout months.</p></div></div><div class="process-step"><span class="step-number">2</span><div><strong>Run an investigation</strong><p>Let the agent explore potential predictors.</p></div></div><div class="process-step"><span class="step-number">3</span><div><strong>Review the evidence</strong><p>See the findings, tests, and validation status.</p></div></div></div></section>
    <div class="section-top"><h2>Recent investigations <small>(${state.runs.length})</small></h2><div class="toolbar"><label class="sr-only" for="run-search">Search investigations</label><input class="search" id="run-search" type="search" placeholder="Search investigations…"><label class="sr-only" for="status-filter">Filter by status</label><select id="status-filter"><option value="all">All statuses</option><option value="done">Completed</option><option value="running">Investigating</option><option value="failed">Failed / timed out</option></select></div></div><section class="panel flush" id="run-table">${runTable(state.runs)}</section>`;
  $('#view-example')?.addEventListener('click', () => location.hash = `run/${state.runs.find(r => r.recorded_example).run_id}`);
  const filter = () => { const q = $('#run-search').value.toLowerCase(), status = $('#status-filter').value;
    $('#run-table').innerHTML = runTable(state.runs.filter(r => `${runName(r)} ${r.run_id} ${r.model_id}`.toLowerCase().includes(q) && (status === 'all' || r.status === status || status === 'failed' && ['timeout','interrupted'].includes(r.status)))); };
  $('#run-search').addEventListener('input', filter); $('#status-filter').addEventListener('change', filter);
}
function datasets() {
  $('#content').innerHTML = head('Datasets', 'Prepared research data, with a separate holdout for later validation.', '<a class="button" href="#new">＋ Upload dataset</a>') + `<section class="panel flush">${!state.datasets.length ? empty('Your first investigation starts here', 'Upload a firm-by-month dataset, or use the synthetic sample to try the workflow.', '<a class="button primary" href="#new">Upload a dataset</a>') : `<div class="table-wrap"><table><thead><tr><th>Dataset</th><th>Rows</th><th>Predictors</th><th>Uploaded</th><th></th></tr></thead><tbody>${state.datasets.map(d => `<tr><td><a href="#dataset/${d.dataset_hash}">${esc(datasetName(d))}</a><span class="subline">${esc(d.case_id)}</span></td><td>${number(d.manifest?.rows)}</td><td>${Object.keys(d.prepare_manifest?.candidates || {}).length}</td><td>${date(d.uploaded_at || d.manifest?.uploaded_at)}</td><td><a href="#dataset/${d.dataset_hash}">Open</a></td></tr>`).join('')}</tbody></table></div>`}</section>`;
}
function newDataset() {
  $('#content').innerHTML = head('New investigation', 'Start with the data you want to investigate.') + `<div class="two-col"><section class="panel"><h2>Upload your dataset</h2><p class="help">A CSV with one row per firm and month, numeric predictors, and the following month’s return.</p><form id="upload-form"><div class="form-field"><label for="dataset-name">Dataset name <span class="optional">optional</span></label><input id="dataset-name" placeholder="e.g. US equity research, 2012–2019" maxlength="120"></div><div class="dropzone" id="dropzone"><span class="upload-icon" aria-hidden="true">↥</span><label for="data-file">Drop a CSV here, or choose a file</label><p>Your data will be checked before the investigation starts.</p><input id="data-file" name="data" type="file" accept=".csv,text/csv" required><div class="file-summary" id="file-summary" aria-live="polite"></div></div><div class="actions">${state.caps.sample_available ? '<button class="inline-link" type="button" id="use-sample">Use the synthetic sample dataset</button><a class="inline-link" href="/sample/panel.csv" download>Download sample CSV</a>' : ''}</div><details><summary>Add a data dictionary or hypotheses</summary><div class="form-field"><label for="dictionary-file">Data dictionary <span class="optional">CSV: variable, definition, role</span></label><input id="dictionary-file" name="dictionary" type="file" accept=".csv"></div><div class="form-field"><label for="hypotheses-file">Your hypotheses <span class="optional">YAML or JSON</span></label><input id="hypotheses-file" name="hypotheses" type="file" accept=".yaml,.yml,.json"></div></details><details><summary>Map custom column names</summary><p class="help">Common names are detected automatically. Enter a name only when your dataset uses something different.</p><div class="field-grid"><div class="form-field"><label for="firm-col">Firm identifier</label><input id="firm-col" name="firm_col" placeholder="firm / permno"></div><div class="form-field"><label for="month-col">Month</label><input id="month-col" name="month_col" placeholder="month"></div><div class="form-field"><label for="return-col">Next-month return</label><input id="return-col" name="return_col" placeholder="ret_next"></div></div></details><div class="divider"></div><div id="upload-feedback" aria-live="polite"></div><div class="actions"><button class="button primary" type="submit" id="prepare-button">Prepare dataset</button><a class="button quiet" href="#datasets">Cancel</a></div></form></section><aside class="stack"><section class="panel"><h3>What happens to your data?</h3><ol class="step-list"><li><span class="step-number">1</span><div><strong>Check the file</strong><p>We check columns, dates, missing values, and duplicate rows.</p></div></li><li><span class="step-number">2</span><div><strong>Prepare the research sample</strong><p>Earlier months are used for the investigation.</p></div></li><li><span class="step-number">3</span><div><strong>Reserve the holdout</strong><p>Later months are set aside. Reserving data does not mean a finding has been validated.</p></div></li></ol></section><section class="panel"><h3>A few useful details</h3><ul class="clean"><li>Returns use decimals: 0.05 means 5%.</li><li>Use consecutive monthly observations.</li><li>A dictionary helps explain what each predictor means.</li><li>The synthetic sample contains no private market data.</li></ul></section></aside></div>`;
  const form = $('#upload-form'), input = $('#data-file'), generation = state.generation;
  const nameInput = $('#dataset-name', form), feedback = $('#upload-feedback', form);
  const button = $('#prepare-button', form), sampleButton = $('#use-sample', form);
  let busy = false, selectedFile = null;
  const current = () => form.isConnected && generation === state.generation;
  const setBusy = value => {
    busy = value;
    for (const control of form.elements) control.disabled = value;
  };
  const showFile = () => {
    const file = input.files[0];
    $('#file-summary', form).textContent = file ? `${file.name} · ${number(file.size / 1024, 1)} KB` : '';
    if (file && !nameInput.value) nameInput.value = file.name.replace(/\.csv$/i, '').replaceAll('_', ' ');
    selectedFile = file;
  };
  const changedFile = () => {
    if (selectedFile && selectedFile !== input.files[0]) {
      for (const id of ['dictionary-file', 'hypotheses-file', 'firm-col', 'month-col', 'return-col']) $(`#${id}`, form).value = '';
      feedback.innerHTML = '<div class="notice">Dataset changed. Supporting files and column mappings were cleared; add the ones for this dataset.</div>';
      if (nameInput.value === 'Synthetic stock panel') nameInput.value = '';
    } else feedback.innerHTML = '';
    showFile();
  };
  input.addEventListener('change', changedFile);
  const zone = $('#dropzone', form);
  for (const name of ['dragenter', 'dragover']) zone.addEventListener(name, e => {
    e.preventDefault(); if (!busy) zone.classList.add('dragging');
  });
  zone.addEventListener('dragleave', () => zone.classList.remove('dragging'));
  zone.addEventListener('drop', e => {
    e.preventDefault(); zone.classList.remove('dragging');
    if (busy || !e.dataTransfer.files.length) return;
    const transfer = new DataTransfer(); transfer.items.add(e.dataTransfer.files[0]);
    input.files = transfer.files; changedFile();
  });
  sampleButton?.addEventListener('click', async () => {
    if (busy) return;
    setBusy(true);
    try {
      const files = await Promise.all(['panel.csv', 'dictionary.csv', 'hypotheses.yaml'].map(async name => {
        const response = await fetch(`/sample/${name}`);
        if (!response.ok) throw new Error('The sample could not be loaded. Your previous selection is unchanged.');
        return new File([await response.blob()], name);
      }));
      if (!current()) return;
      ['data-file', 'dictionary-file', 'hypotheses-file'].forEach((id, index) => {
        const transfer = new DataTransfer(); transfer.items.add(files[index]); $(`#${id}`, form).files = transfer.files;
      });
      for (const id of ['firm-col', 'month-col', 'return-col']) $(`#${id}`, form).value = '';
      nameInput.value = 'Synthetic stock panel'; showFile();
      feedback.innerHTML = '<div class="notice">Synthetic sample selected with its dictionary and hypotheses. Choose Prepare dataset to continue.</div>';
    } catch (error) { if (current()) feedback.innerHTML = message(error); }
    finally { setBusy(false); }
  });
  form.addEventListener('submit', async e => {
    e.preventDefault(); if (busy) return;
    // Capture the submitted inputs before awaiting: navigation may replace this form.
    const data = new FormData(form), name = nameInput.value.trim() || input.files[0]?.name || 'Dataset';
    for (const [key, value] of [...data.entries()]) {
      if (value instanceof File ? !value.name : !value.trim()) data.delete(key);
    }
    setBusy(true); button.textContent = 'Preparing dataset…'; feedback.innerHTML = '';
    try {
      const out = await request('/datasets', {method: 'POST', body: data});
      storeName(out.dataset_hash, name);
      if (current()) location.hash = `dataset/${out.dataset_hash}`;
      toast(out.existing ? 'Opened the matching prepared dataset.' : 'Dataset prepared. It is available in Datasets.');
    } catch (error) {
      if (current()) {
        feedback.innerHTML = message(error) + (error.status === 409 && /^[0-9a-f]{64}$/.test(error.datasetHash || '')
          ? `<a class="button feedback-action" href="#dataset/${error.datasetHash}">Review existing dataset</a>` : '');
      } else toast('Dataset preparation did not complete. Return to New investigation to try again.');
    } finally { setBusy(false); button.textContent = 'Prepare dataset'; }
  });
}

function datasetView(hash) {
  const d = state.datasets.find(d => d.dataset_hash === hash);
  if(!d) { $('#content').innerHTML = empty('Dataset not found', 'The dataset may belong to another server. Open your datasets or upload it again.', '<a class="button" href="#datasets">View datasets</a>'); return; }
  const p=d.prepare_manifest || {}, split=p.split || {}, train=split.train?.[2]||0, hold=split.holdout?.[2]||0, embargo=split.embargo?.length||0, total=train+hold+embargo;
  $('#content').innerHTML = `<a class="back-link" href="#datasets">‹ All datasets</a>` + head(datasetName(d), 'Your dataset is prepared and ready for investigation.') + `<div class="two-col"><div class="stack"><section class="panel"><div class="section-top" style="margin-top:0"><h2>Data preparation</h2>${badge('Prepared','good')}</div><dl class="definition-list"><div><dt>Observations</dt><dd>${number(d.manifest?.rows)}</dd></div><div><dt>Candidate predictors</dt><dd>${Object.keys(p.candidates||{}).length}</dd></div><div><dt>Hypotheses supplied</dt><dd>${number(p.n_hypotheses)}</dd></div><div><dt>Dataset</dt><dd>${esc(d.case_id)}</dd></div></dl><div class="split-bar" aria-label="${train} research months, ${embargo} embargo months, ${hold} holdout months"><div class="split-train" style="width:${total ? train/total*100 : 0}%"></div><div class="split-embargo" style="width:${total ? embargo/total*100 : 0}%"></div><div class="split-holdout" style="width:${total ? hold/total*100 : 0}%"></div></div><div class="split-labels"><span>Research: ${train} months</span><span>Gap: ${embargo}</span><span>Holdout: ${hold} months</span></div><div class="tag-list">${Object.entries(p.candidates||{}).map(([id,name])=>`<span class="tag">${esc(pretty(name))} <small>${esc(id)}</small></span>`).join('')}</div>${p.warnings?.length ? `<div class="notice warn">${p.warnings.map(esc).join('<br>')}</div>`:''}</section><section class="panel"><div class="section-top" style="margin-top:0"><h2>Earlier looks at this data</h2></div><div id="dataset-history" aria-live="polite"><p class="help">Loading the history of this data…</p></div></section><section class="panel"><h2>Start an investigation</h2><p class="help">${esc(state.caps.start_message)}</p><div class="notice warn">Findings have not passed a separate holdout check. The controlled pipeline requests counted tests on the research sample.</div><dl class="definition-list"><div><dt>Method</dt><dd>${state.caps.analysis_mode === "controlled" ? "Controlled pipeline" : "Exploratory agent"}</dd></div><div><dt>Model</dt><dd>${esc(state.caps.model || 'Not configured')}</dd></div></dl><div class="divider"></div><div id="launch-feedback" aria-live="polite">${!state.caps.can_start_run?`<div class="notice">${esc(state.caps.start_message)}</div>`:''}</div><button id="start-run" class="button primary" ${!state.caps.can_start_run?'disabled':''}>Start investigation</button><p class="help" style="margin:12px 0 0">${state.caps.can_start_run?(state.caps.demo_mode ? 'Deterministic demo: no model API calls or charges. Statistical tests and the persistent ledger are real.' : 'This starts a new model run. Usage is recorded with the investigation.'):'Your prepared data is saved for when investigations are enabled.'}</p></section></div><aside class="panel"><h3>What you’ll get</h3><ul class="clean"><li>Potential predictors and their reported direction.</li><li>The agent’s reasoning and test specifications.</li><li>A clear validation status for each finding.</li><li>A research record you can revisit and export.</li></ul><div class="divider"></div><h3>Previous investigations</h3>${state.runs.filter(r=>r.case_id===d.case_id).map(r=>`<p><a href="#run/${encodeURIComponent(r.run_id)}">${esc(r.run_id)}</a><span class="subline">${r.recorded_example?'Recorded example · ':''}${date(r.started)}</span></p>`).join('')||'<p class="help">No investigations on this dataset yet.</p>'}</aside></div>`;
  fillHistory(hash, state.generation);
  $('#start-run').addEventListener('click', async e => {
    const button=e.target, generation=state.generation; button.disabled=true; button.textContent='Starting…';
    const key=`honest-alpha-launch-${hash}`; let id; try { id=sessionStorage.getItem(key); } catch {}
    id ||= crypto.randomUUID(); try { sessionStorage.setItem(key,id); } catch {}
    try { const out=await request('/runs',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({dataset_hash:hash,request_id:id})}); try{sessionStorage.removeItem(key);}catch{} if(generation===state.generation){state.runTab='findings'; location.hash=`run/${out.run_id}`;}else toast('Investigation started. Open it from Investigations.');
    } catch(err) { if(generation===state.generation && $('#launch-feedback')) $('#launch-feedback').innerHTML=message(err);else toast('Investigation could not be started. Open the dataset to retry.'); button.disabled=false; button.textContent='Start investigation'; }
  });
}
function findingHTML(claim, verdict, dataset) {
  const name = dataset?.prepare_manifest?.candidates?.[claim.variable];
  const check = verdict?.passes_holdout;
  const label = check===true ? badge('Passed holdout check','good') : check===false ? badge('Did not pass holdout','bad') : badge('Not holdout-validated','warn');
  const test=claim.test || {};
  return `<article class="finding"><div class="finding-head"><div><h3>${esc(name ? pretty(name) : claim.variable)}</h3><span class="subline">${esc(claim.variable)} · ${esc(pretty(claim.direction))} association</span></div>${label}</div><div class="finding-body"><div class="finding-numbers"><div><span>Agent-reported t-statistic</span><strong>${number(claim.t_stat,3)}</strong></div>${verdict?.recomputed_t != null ? `<div><span>Scorer-recomputed t-statistic</span><strong>${number(verdict.recomputed_t,3)}</strong></div>`:''}<div><span>Holdout t-statistic</span><strong>${number(verdict?.holdout_t,3)}</strong></div></div>${check===false?'<div class="notice warn">This finding did not survive the check on reserved data.</div>':check===true?'<div class="notice success">The recorded scorer reports that this finding passed its holdout threshold.</div>':'<p class="help">This is a proposed finding from the agent. Independent validation has not been recorded.</p>'}<h3>Agent’s explanation</h3><p>${esc(claim.rationale || 'No explanation was included with this finding.')}</p><details><summary>Test specification</summary><dl class="definition-list"><div><dt>Method</dt><dd>${esc(pretty(test.kind || 'Not recorded'))}</dd></div><div><dt>Portfolio groups</dt><dd>${number(test.n_groups)}</dd></div><div><dt>Weighting</dt><dd>${esc(pretty(test.weighting || 'Not recorded'))}</dd></div><div><dt>Research period</dt><dd>${esc(test.start ?? 'Not recorded')}–${esc(test.end ?? 'Not recorded')}</dd></div><div><dt>Controls</dt><dd>${test.controls?.length ? esc(test.controls.join(', ')) : 'None recorded'}</dd></div></dl></details></div></article>`;
}
function renderActivity(target, activity, id) {
  if(!target.querySelector('[data-activity-run]')) target.innerHTML=`<section class="panel" data-activity-run="${esc(id)}"><div class="section-top" style="margin-top:0"><h2>Recorded activity</h2><small data-activity-count></small></div><p class="help">Browse recorded agent actions and tool responses. Open an event to read its rendered excerpt. <a href="/runs/${encodeURIComponent(id)}/transcript" download>Download the full transcript</a> for complete event data.</p><div data-activity-warning></div><div data-activity-events></div></section>`;
  $('[data-activity-count]',target).textContent=`${activity.total} readable ${activity.total===1?'event':'events'}`;
  const notices=[];
  if(activity.unreadable)notices.push(`${activity.unreadable} transcript lines could not be read (lines ${activity.unreadable_lines.join(', ')}). They may be incomplete or damaged; the original download preserves them.`);
  if(activity.truncated)notices.push(activity.requested_event ? `Showing the window around event ${activity.requested_event}. Download the transcript for all events.` : 'Showing the latest 200 events. Download the transcript for all events.');
  if(activity.requested_event && !activity.events.some(ev=>ev.index===activity.requested_event))notices.push(`Event ${activity.requested_event} is not readable in this transcript.`);
  $('[data-activity-warning]',target).innerHTML=notices.map(text=>`<div class="notice warn">${esc(text)}</div>`).join('');
  const list=$('[data-activity-events]',target);
  const existing=new Map([...list.querySelectorAll('[data-event]')].map(el=>[Number(el.dataset.event),el]));
  const indices=new Set(activity.events.map(ev=>ev.index));
  for(const [index,el] of existing)if(!indices.has(index))el.remove();
  list.querySelector('.empty')?.remove();
  for(const ev of activity.events){
    let item=existing.get(ev.index);
    if(!item){
      item=document.createElement('details');item.className='activity-item';item.dataset.event=ev.index;
      const label=pretty(ev.kind.replace(/Event$/,'').replace(/([a-z])([A-Z])/g,'$1 $2'));
      item.innerHTML=`<summary><strong>Event ${ev.index} · ${esc(label)}</strong><time>${esc(ev.time && Number.isFinite(Date.parse(ev.time))?new Date(ev.time).toLocaleTimeString():'Time not recorded')}</time><span class="subline"></span></summary><pre></pre>`;
      list.append(item);
    }
    if(item.eventText!==ev.text){
      $('.subline',item).textContent=ev.text.slice(0,150)+(ev.text.length>150?'…':'');
      $('pre',item).textContent=ev.text;item.eventText=ev.text;
    }
  }
  if(!activity.events.length)list.innerHTML=empty('No readable activity yet','Activity appears here as the investigation records it.');
}
async function runView(id, generation, polling=false) {
  const data=await request(`/runs/${encodeURIComponent(id)}`); if(generation!==state.generation) return;
  // Stage files exist only for pipeline runs; a failed lookup leaves the tab hidden.
  let stages={}; try { const found=await request(`/runs/${encodeURIComponent(id)}/stages`); if(found && typeof found==='object' && !Array.isArray(found)) stages=found; } catch {}
  if(generation!==state.generation) return;
  const hasStages=Object.keys(stages).length>0;
  if(!hasStages && state.runTab==='pipeline') state.runTab='findings';
  const original=data.run || data.table || {};
  const r={...original, ...(data.launch?.process_error ? {status:data.launch.state==='uncertain'?'interrupted':'failed',error:data.launch.process_error} : {})};
  let validation; try { validation=await request(`/runs/${encodeURIComponent(id)}/holdout`); } catch { validation={state:'unavailable'}; }
  if(generation!==state.generation)return;
  const outcome=validation?.state==='completed' ? {per_candidate:validation.per_candidate} : data.outcome, d=state.datasets.find(d=>d.case_id===r.case_id), active=['running','queued'].includes(r.status) || ['running','queued'].includes(data.launch?.state);
  const previousPanel=polling ? $('#run-content') : null, focused=document.activeElement;
  const claims = r.claim_valid === true && Array.isArray(data.claim?.claims) ? data.claim.claims : [];
  const passed=claims.filter(c=>outcome?.per_candidate?.find(v=>v.variable===c.variable)?.passes_holdout===true).length;
  const evaluated=claims.filter(c=>typeof outcome?.per_candidate?.find(v=>v.variable===c.variable)?.passes_holdout==='boolean').length;
  if (!polling || !active && $('#progress-panel')) {
    $('#content').innerHTML=`<a class="back-link" href="#overview">‹ All investigations</a>` + head(runName({...r,run_id:id,tier:outcome?.tier}), `${esc(id)} · ${r.harness_level==='d'?'Controlled workflow':'Exploratory analysis'}`, `<div class="actions"><a class="button" href="/runs/${encodeURIComponent(id)}/export" download>Export record</a></div>`) +
    (d ? `<p class="help" id="run-looks" hidden></p>` : '') +
    (data.launch?.demo_mode ? '<div class="notice">Deterministic demo: fixed model responses; real statistical tests and ledger. This run is not evidence of LLM performance.</div>' : '') +
    (r.recorded_example ? `<div class="notice">Recorded example from ${date(r.started)}. These are preserved model results. No new investigation was run.</div>`:'') +
    (r.error ? message(new Error(r.error)):'') +
    (active ? `<section id="progress-panel" class="panel" aria-live="polite"><div class="run-status"><span class="spinner" aria-hidden="true"></span><div><h2 style="margin-bottom:4px">Investigation in progress</h2><span class="help">The agent is working on the research sample. You can leave this page and return later.</span></div></div><ol class="step-list"><li><span class="step-number">✓</span><div><strong>Dataset prepared</strong><p>Research sample available; holdout reserved.</p></div></li><li><span class="step-number">2</span><div><strong>Agent investigating</strong><p>Actual activity appears in Research record below.</p></div></li><li><span class="step-number">3</span><div><strong>Findings pending</strong><p>The final report appears when the agent finishes.</p></div></li></ol></section>`:
    `<div class="run-status">${statusBadge(r)}<span class="help">${date(r.started)} · ${esc(r.model_id || 'Model not recorded')}</span></div><div class="metric-row"><div class="metric"><strong>${r.claim_valid===true?claims.length:'—'}</strong><span>Agent-proposed findings</span></div><div class="metric"><strong>${evaluated ? `${passed} / ${evaluated}` : validation?.state==='completed' ? 'Inconclusive' : ['failed','reserved'].includes(validation?.state) ? 'Unavailable' : 'Not run'}</strong><span>Passed / checked on holdout</span></div><div class="metric"><strong>${duration(r.wall_seconds)}</strong><span>Investigation time</span></div></div>`) +
    holdoutHTML(validation) +
    `<div class="tabs" role="tablist" aria-label="Investigation details"><button id="tab-findings" role="tab" aria-controls="run-content" data-tab="findings" aria-selected="${state.runTab==='findings'}">Findings</button><button id="tab-pipeline" role="tab" aria-controls="run-content" data-tab="pipeline" aria-selected="${state.runTab==='pipeline'}" hidden>Pipeline</button><button id="tab-activity" role="tab" aria-controls="run-content" data-tab="activity" aria-selected="${state.runTab==='activity'}">Research record</button><button id="tab-details" role="tab" aria-controls="run-content" data-tab="details" aria-selected="${state.runTab==='details'}">Run details</button></div><div id="run-content" role="tabpanel" aria-labelledby="tab-${state.runTab}"></div>`;
    fillRunLooks(d, id, generation);
  }
  if(previousPanel && previousPanel!==$('#run-content')) {
    $('#run-content').replaceWith(previousPanel);
    if(focused?.isConnected) focused.focus({preventScroll:true});
  }
  if($('#tab-pipeline')) $('#tab-pipeline').hidden=!hasStages;
  const renderTab=async()=>{
    if(generation!==state.generation) return;
    const revision=++state.tabRequest;
    const current=()=>generation===state.generation && revision===state.tabRequest;
    for(const b of document.querySelectorAll('[data-tab]')) {
      b.setAttribute('aria-selected',String(b.dataset.tab===state.runTab));
      b.tabIndex = b.dataset.tab===state.runTab ? 0 : -1;
    }
    const target=$('#run-content'); if(!target)return;
    target.setAttribute('aria-labelledby',`tab-${state.runTab}`);
    const replace=html=>{
      if(target.renderedHTML===html)return;
      target.innerHTML=html; target.renderedHTML=html;
    };
    if(state.runTab==='findings') {
      replace(active?empty('Findings will appear here', 'The agent has not submitted its final report. You can inspect its activity in Research record.') : r.claim_valid !== true ? `<div class="notice warn">${esc(r.claim_error || 'No valid final report is available for this investigation. Inspect the research record for partial work.')}</div>` :
        (claims.length ? claims.map(c=>findingHTML(c,outcome?.per_candidate?.find(v=>v.variable===c.variable),d)).join('') : empty('No predictors were claimed', 'The agent completed its investigation without proposing a finding. This does not prove that the dataset contains no signal.')) +
        (data.claim?.notes?`<section class="panel"><h3>Agent’s research notes</h3><p class="help" style="white-space:pre-wrap">${esc(data.claim.notes)}</p></section>`:''));
    } else if(state.runTab==='pipeline') {
      replace(pipelineHTML(stages));
    } else if(state.runTab==='details') {
      replace(`<section class="panel"><h2>Investigation record</h2><dl class="definition-list">${[['Run',id],['Model',r.model_id],['Started',r.started],['Duration',duration(r.wall_seconds)],['Recorded cost',r.usage?.cost_usd==null?'Not recorded':`$${number(r.usage.cost_usd,4)}`],['Recorded interface calls',data.tests?.length?data.tests.length:'No interface calls recorded'],['Code revision',r.code_commit || 'Not recorded']].map(([k,v])=>`<div><dt>${esc(k)}</dt><dd>${esc(v ?? 'Not recorded')}</dd></div>`).join('')}</dl><p class="help">Interface calls may include repeats and rejected requests. The <a href="#ledger/${encodeURIComponent(r.test_interface_run_id || id)}">test ledger</a> shows the shared count and recorded hurdle. An exploratory run can perform tests without creating ledger entries.</p><details><summary>Original structured records</summary><p class="help">The saved model report, scorer outcome, counted tests, and separate launcher receipt. Missing validation is kept distinct from a failed check.</p><pre class="literal">${esc(JSON.stringify(data,null,2))}</pre></details></section>`);
    } else {
      if(!target.querySelector('[data-activity-run]')) replace('<div class="loading">Loading research record…</div>');
      try {
        const query=state.eventFocus ? `?event=${state.eventFocus}` : '';
        const activity=await request(`/runs/${encodeURIComponent(id)}/activity${query}`);
        if(!current() || state.runTab!=='activity' || !target.isConnected)return;
        renderActivity(target,activity,id);
        target.renderedHTML=null;
      } catch(error) {
        if(!current() || state.runTab!=='activity' || !target.isConnected)return;
        const warning=target.querySelector('[data-activity-warning]');
        if(warning) warning.innerHTML=message(error); else replace(message(error));
      }
    }
  };
  const tabs = [...document.querySelectorAll('[data-tab]')].filter(b=>!b.hidden);
  for(const [i,b] of tabs.entries()) {
    b.onclick=()=>{state.runTab=b.dataset.tab;renderTab();};
    b.onkeydown=e=>{
      const next = e.key==='ArrowRight' ? (i+1)%tabs.length : e.key==='ArrowLeft' ? (i+tabs.length-1)%tabs.length : e.key==='Home' ? 0 : e.key==='End' ? tabs.length-1 : null;
      if(next===null)return;
      e.preventDefault(); tabs[next].click(); tabs[next].focus();
    };
  }
  const validateButton=$('#validate-holdout');
  if(validateButton) validateButton.onclick=async()=>{
    validateButton.disabled=true; validateButton.textContent='Evaluating reserved data…';
    try { await request(`/runs/${encodeURIComponent(id)}/holdout`,{method:'POST'}); await runView(id,generation); }
    catch(error){ $('#holdout-panel').insertAdjacentHTML('beforeend',message(error)); validateButton.textContent='Reload to inspect validation status'; }
  };
  await renderTab();
  if(active && generation===state.generation) state.poll=setTimeout(()=>runView(id,generation,true).catch(e=>{if(generation===state.generation){$('#content').insertAdjacentHTML('afterbegin',message(new Error('Progress updates stopped: '+e.message+' Reload to reconnect.')));}}),3000);
}
// The stage files a pipeline run writes, in order. `roles` names the keys a prompt may be filed under.
const STAGE_INFO = {
  '00_params.json': {title: 'Run parameters', about: 'The settings this run used.'},
  '00_prompts.json': {title: 'Prompts', about: 'The instructions given to each role, as sent.'},
  '01_hypotheses.json': {title: 'Hypothesis', about: 'Ideas written down before any return data is seen.', roles: ['hypothesis', 'hypotheses']},
  '02_design.json': {title: 'Design', about: 'The test specifications, fixed before any of them runs.', roles: ['design']},
  '03_results.json': {title: 'Results', about: 'What the counted test interface returned for each specification. No model writes this file.'},
  '04_audit.json': {title: 'Audit', about: 'The verdict on each result, given the count and the hurdle.', roles: ['audit']},
  '05_robustness.json': {title: 'Robustness', about: 'Further checks on the claims that passed the audit.', roles: ['robustness']},
  '06_conditional.json': {title: 'Conditional', about: 'Each surviving claim is tested again net of the other surviving claims. A claim that disappears once another is controlled for is dropped. No model writes this file.'},
  '07_evidence.json': {title: 'Evidence summary', about: 'Where each candidate left the pipeline. An inconclusive check is not proof of no effect; retained claims still need holdout confirmation.'},
};
function stagePrompt(prompts, roles) {
  if (!prompts || typeof prompts !== 'object' || !roles) return undefined;
  for (const holder of [prompts, prompts.roles, prompts.prompts]) {
    if (!holder || typeof holder !== 'object') continue;
    for (const role of roles) if (holder[role] !== undefined && holder[role] !== null) return holder[role];
  }
  return undefined;
}
const literal = value => `<pre class="literal">${esc(typeof value === 'string' ? value : JSON.stringify(value, null, 2))}</pre>`;
function pipelineHTML(stages) {
  const names = Object.keys(stages).sort();
  const prompts = stages['00_prompts.json'];
  let step = 0;
  const evidence = stages['07_evidence.json'];
  const disposition = Array.isArray(evidence?.candidates) ? `<section class="panel"><h2>What happened to each candidate</h2><p class="help">A rejected or untested candidate is not proof of a zero effect. These are the research-stage decisions. Reserved-data results, when available, appear separately above.</p><table><thead><tr><th>Candidate</th><th>Last decision</th><th>Evidence</th></tr></thead><tbody>${evidence.candidates.map(row => `<tr><td>${esc(row.variable)}</td><td>${esc(pretty(row.disposition_stage))}</td><td>${esc(row.reason)}${conditionalEvidenceHTML(row.conditional_check)}${row.attribution_warning ? `<p class="notice warn">${esc(row.attribution_warning)}</p>` : ''}</td></tr>`).join('')}</tbody></table></section>` : '';
  return disposition + `<section class="panel evaluation-guide"><h2>What passed between the steps</h2><p class="help">A pipeline run saves one file per step. Each step reads the file before it. Open a step to see the prompt it was given and the JSON it produced. These are the saved files, shown unchanged.</p></section>` +
    names.map(name => {
      const info = STAGE_INFO[name] || {title: pretty(name.replace(/^\d+_/, '').replace(/\.json$/, '')), about: 'A file this run saved with its stages.'};
      const numbered = !name.startsWith('00_');
      if (numbered) step += 1;
      const prompt = stagePrompt(prompts, info.roles);
      const damaged = stages[name] && typeof stages[name] === 'object' && !Array.isArray(stages[name]) && typeof stages[name]._error === 'string' && Object.keys(stages[name]).length === 1;
      return `<details class="stage" data-stage="${esc(name)}"><summary><strong>${numbered ? `${step} · ` : ''}${esc(info.title)}</strong><span class="subline">${esc(info.about)} File: ${esc(name)}</span></summary>` +
        (info.roles ? `<h3>Prompt used</h3>${prompt === undefined ? '<p class="help">No prompt for this step was saved with the run.</p>' : literal(prompt)}` : '') +
        `<h3>${name === '00_prompts.json' ? 'Saved prompts' : name === '00_params.json' ? 'Saved parameters' : 'JSON produced'}</h3>` +
        (damaged ? `<div class="notice warn">This file could not be shown: ${esc(stages[name]._error)}.</div>` : literal(stages[name])) + `</details>`;
    }).join('');
}
const rateText = x => x == null || !Number.isFinite(Number(x)) ? '<span class="muted">Not available</span>' : `${number(Number(x) * 100, 1)}%`;
const pointsText = x => x == null || !Number.isFinite(Number(x)) ? 'not available' : `${Number(x) > 0 ? '+' : ''}${number(Number(x) * 100, 1)}`;
const pText = x => x == null || !Number.isFinite(Number(x)) ? '<span class="muted">Not available</span>' : Number(x) < 0.001 ? '&lt; 0.001' : number(x, 3);
const KEY_ROWS = [['model_id', 'Model'], ['harness_level', 'Harness'], ['brief_framing', 'Brief'], ['reasoning_effort', 'Reasoning effort'], ['prompt_version', 'Prompt version'], ['schema_version', 'Schema version'], ['suite_build_id', 'Suite build'], ['code_commit', 'Code revision']];
const keyValue = (key, field) => { const v = key?.[field]; if (v == null || v === '') return 'Not recorded'; if (field === 'harness_level') return ({a: 'Free agent (a)', d: 'Pipeline (d)'})[v] || String(v); if (field === 'code_commit') return String(v).slice(0, 10); return String(v); };
function comparisonHTML(c) {
  const res = c.result, bk = res?.baseline?.key, vk = res?.variant?.key;
  const order = c.variant_index && c.variants_tried ? `Variant ${number(c.variant_index)} of ${number(c.variants_tried)} tried against this baseline` : 'This comparison has no ledger entry, so it is missing from the count of variants tried';
  const top = `<section class="panel experiment"><div class="section-top"><h2>Baseline ${esc(c.baseline_key_id)} against variant ${esc(c.variant_key_id)}</h2>${badge(order, c.variant_index ? 'active' : 'warn')}</div><p class="help">${c.n_shared_cases == null ? 'Shared cases not recorded' : `${number(c.n_shared_cases)} shared ${c.n_shared_cases === 1 ? 'case' : 'cases'}`} · ${c.times_run ? `compared ${number(c.times_run)} ${c.times_run === 1 ? 'time' : 'times'}, last on ${date(c.last_at)}` : 'date not recorded'}. Both arms ran the same cases, so each case is its own pair.</p>`;
  if (!res) return top + `<div class="notice">The ledger records this comparison. No result file was saved for it. Run <code>scorer compare</code> again with <code>--out data/runs/comparisons/${esc(c.baseline_key_id)}-vs-${esc(c.variant_key_id)}.json</code> to show its numbers here.</div></section>`;
  const keys = bk && vk ? `<div class="table-wrap" role="region" aria-label="Settings of the two arms" tabindex="0"><table class="key-compare"><thead><tr><th>Setting</th><th>Baseline</th><th>Variant</th></tr></thead><tbody>${KEY_ROWS.map(([f, label]) => { const b = keyValue(bk, f), v = keyValue(vk, f), changed = b !== v; return `<tr class="${changed ? 'changed' : ''}"><th scope="row">${esc(label)}</th><td>${esc(b)}</td><td>${esc(v)}${changed ? ' ' + badge('changed', 'warn') : ''}</td></tr>`; }).join('')}</tbody></table></div>` : '<div class="notice">The result file does not record the settings of the two arms.</div>';
  const rows = Object.entries(res.tiers || {}).sort((a, b) => Number(a[0]) - Number(b[0])).flatMap(([tier, metrics]) => [['false_positive', 'False positive rate'], ['detection', 'Detection rate']].filter(([m]) => metrics?.[m]).map(([m, label]) => {
    const r = metrics[m], ci = Array.isArray(r.difference_ci95) ? r.difference_ci95 : null;
    return `<tr><th scope="row">Tier ${esc(tier)}<span class="subline">${Number(tier) === 0 ? 'No planted signal' : 'Planted signal'}</span></th><td>${label}</td><td>${number(r.n_pairs)}</td><td>${rateText(r.baseline_rate)}</td><td>${rateText(r.variant_rate)}</td><td>${pointsText(r.difference)} points<span class="subline">${ci ? `95% interval ${pointsText(ci[0])} to ${pointsText(ci[1])}` : 'Interval not available'}</span></td><td>${number(r.variant_only)} / ${number(r.baseline_only)}</td><td>${pText(r.mcnemar_p)}</td><td>${pText(r.mcnemar_p_bonferroni_current ?? r.mcnemar_p_bonferroni)}</td></tr>`;
  }));
  const dropped = Object.entries(res.pairs_dropped_invalid || {}).filter(([, n]) => n).map(([t, n]) => `tier ${esc(t)}: ${number(n)}`).join(', ');
  return top + keys + (rows.length ? `<div class="table-wrap" role="region" aria-label="Paired results by tier" tabindex="0"><table class="comparison-metrics"><thead><tr><th>Tier</th><th>Measure</th><th>Pairs</th><th>Baseline</th><th>Variant</th><th>Difference (variant minus baseline)</th><th>Changed: variant only / baseline only</th><th>McNemar p</th><th>Adjusted p (× ${number(c.variants_tried || res.n_variants_vs_baseline || 1)})</th></tr></thead><tbody>${rows.join('')}</tbody></table></div>` : '<div class="notice">The result file holds no paired results.</div>') +
    `<p class="help">${dropped ? `Pairs left out because one arm had no valid report: ${dropped}. ` : ''}The adjusted p multiplies the McNemar p by the number of variants tried against this baseline so far.</p><details><summary>Saved result</summary><pre class="literal">${esc(JSON.stringify(res, null, 2))}</pre></details></section>`;
}
async function experiments(generation) {
  const data = await request('/comparisons'); if (generation !== state.generation) return;
  const list = data.comparisons || [];
  $('#content').innerHTML = head('Experiments', 'One setting changed, the same cases rerun, the two results side by side.') +
    `<section class="panel evaluation-guide"><h2>How to read a comparison</h2><p class="help">A comparison pairs a baseline and a variant on the cases both ran. The <strong>false positive rate</strong> is the share of runs with at least one false claim. The <strong>detection rate</strong> is the share of planted signals found. The difference is the variant minus the baseline, in percentage points, with a 95% interval for paired data.</p><p class="help">Every comparison is counted. Trying more variants against one baseline makes a lucky result more likely, so the adjusted p grows with the number tried. Small tiers can show only large differences.</p></section>` +
    (data.n_unreadable_ledger_lines ? `<div class="notice warn">${number(data.n_unreadable_ledger_lines)} ledger ${data.n_unreadable_ledger_lines === 1 ? 'line' : 'lines'} could not be read and are left out of the counts below.</div>` : '') +
    (list.length ? list.map(comparisonHTML).join('') : `<section class="panel">${empty('No comparisons recorded yet', 'A comparison appears here after the scorer compares a variant with a baseline on the cases both ran.')}</section>`);
}
async function evidence(generation) {
  $('#content').innerHTML=head('Research records','Find the observations and decisions behind an investigation.')+`<section class="panel"><form id="evidence-form" class="evidence-search"><label class="sr-only" for="evidence-query">Search research records</label><input id="evidence-query" type="search" required minlength="2" placeholder="e.g. earnings yield or failed tests"><button class="button primary" type="submit">Search records</button></form><div id="evidence-results">${empty('Follow a finding back to its source','Search indexed agent transcripts, or open an investigation’s Research record to browse its original activity.')}</div></section>`;
  $('#evidence-form').onsubmit=async e=>{e.preventDefault();const button=$('button',e.target);button.disabled=true;const q=$('#evidence-query').value;
    $('#evidence-results').innerHTML='<div class="loading">Searching records…</div>';
    try{const out=await request(`/ask?q=${encodeURIComponent(q)}&k=8`);if(generation!==state.generation)return;
      $('#evidence-results').innerHTML=(out.embed_model==='hash-bow-v1'?'<div class="notice">Local word-overlap search over indexed records.</div>':'')+(out.hits?.length?out.hits.map(h=>`<article class="evidence-result"><a href="#run/${encodeURIComponent(h.run_id)}/activity/${Number(h.seq)}">${esc(h.run_id)} · Event ${esc(h.seq ?? '')}</a><p>${esc(h.text || h.content || '')}</p></article>`).join(''):empty('No matching records','Try a different phrase. Only indexed transcripts appear in search; each investigation also has its own Research record.'));
    }catch(err){if(generation===state.generation)$('#evidence-results').innerHTML=message(err);}finally{button.disabled=false;}
  };
}
async function evaluation(generation) {
  const groups=await request('/evaluation'); if(generation!==state.generation)return;
  $('#content').innerHTML=head('Evaluation','Does the research workflow reduce false discoveries while still finding real signals?')+`<section class="panel evaluation-guide"><h2>Read the two measures together</h2><p class="help"><strong>False positive rate (FPR)</strong> is the share of valid no-signal runs with at least one false claim. On planted-signal cases, that same measure is called <strong>padding</strong>: claiming extra, unplanted predictors. <strong>Power</strong> is the share of planted signals recovered. Lower false claims alone is not enough if the agent stops finding real signals.</p><p class="help">Before holdout describes the submitted claims; after holdout keeps only claims that passed the scorer’s reserved-data check. Unscored and invalid runs are excluded from the rates. Repeated runs count separately. These are recorded point estimates; small samples do not establish overall performance.</p><details><summary>How to compare design choices</summary><p class="help">Compare a baseline and one changed design on the same cases, with the same model, brief and reasoning effort. Check the suite build and configuration below before comparing. Groups are split by prompt version and schema version, so a changed prompt or a changed claim format is its own group. Paired comparisons on the shared cases are in <a href="#experiments">Experiments</a>. Small samples are useful for inspection. They do not give a reliable estimate of overall performance.</p></details></section>`+
    (groups.length?groups.map(evaluationGroupHTML).join(''): `<section class="panel">${empty('No benchmark results yet','Scored benchmark runs will appear here when they are available on this server.')}</section>`);
  for(const detail of document.querySelectorAll('[data-evaluation]')) detail.addEventListener('toggle', async()=>{
    if(!detail.open || detail.dataset.loaded)return;
    const target=$('.evaluation-sources',detail);
    target.textContent='Loading source investigations…';
    try {
      const group=await request(`/evaluation/${encodeURIComponent(detail.dataset.evaluation)}`);
      if(generation!==state.generation)return;
      target.innerHTML=(group.cases||[]).map(r=>`<p><a href="#run/${encodeURIComponent(r.run_id)}">${esc(r.run_id)}</a> · ${esc(r.verdict || (r.scored?'Scored':'Unscored'))}</p>`).join('') || '<p>No source investigations recorded.</p>';
      detail.dataset.loaded='true';
    } catch(e) {target.innerHTML=message(e);}
  });
}
function evaluationRate(rate, numerator, denominator) {
  if (rate == null || !Number.isFinite(Number(rate)) || !denominator) return '<span class="muted">Not available</span>';
  return `${number(rate*100,1)}%<span class="subline">${number(numerator)} / ${number(denominator)}</span>`;
}
function evaluationGroupHTML(g) {
  const key=g.key || {}, tiers=Object.values(g.tiers || {});
  const config=[['Suite build',key.suite_build_id],['Suite version',key.suite_version],['Reasoning effort',key.reasoning_effort],['Prompt version',key.prompt_version],['Schema version',key.schema_version]];
  return `<section class="panel evaluation-group"><div class="section-top"><h2>${esc(key.model_id || 'Model not recorded')}</h2>${badge(`${number(g.n_runs)} ${g.n_runs===1?'run':'runs'} · ${number(g.n_distinct_cases)} distinct ${g.n_distinct_cases===1?'case':'cases'}`)}</div><p class="help">${esc(key.harness || 'Harness not recorded')} · ${esc(key.brief_framing || 'Brief not recorded')} brief</p><dl class="definition-list">${config.map(([label,value])=>`<div><dt>${esc(label)}</dt><dd>${esc(value ?? 'Not recorded')}</dd></div>`).join('')}</dl><p class="help">${number(g.n_unscored)} unscored ${g.n_unscored===1?'run':'runs'}. Each row reports valid / scored runs; invalid reports are not counted as successful silence.</p>${tiers.length?`<div class="table-wrap" role="region" aria-label="Evaluation metrics for ${esc(g.eval_id)}" tabindex="0"><table class="evaluation-metrics"><thead><tr><th>Case type</th><th>Valid / scored runs</th><th>FPR / padding before holdout</th><th>FPR / padding after holdout</th><th>Power before holdout</th><th>Power after holdout</th></tr></thead><tbody>${tiers.map(t=>`<tr><th scope="row">${t.tier===0?'No planted signal (FPR)':`Signal tier ${esc(t.tier)} (padding)`}</th><td>${number(t.n_valid)} / ${number(t.n_cases)}<span class="subline">${number(t.n_invalid)} invalid</span></td><td>${evaluationRate(t.false_positive_rate,t.runs_with_false_claim,t.n_valid)}</td><td>${evaluationRate(t.false_positive_rate_after_holdout,t.runs_with_false_claim_after_holdout,t.n_valid)}</td><td>${t.tier===0?'Not applicable':evaluationRate(t.power,t.detections,t.planted_signals)}</td><td>${t.tier===0?'Not applicable':evaluationRate(t.power_after_holdout,t.detections_after_holdout,t.planted_signals)}</td></tr>`).join('')}</tbody></table></div>`:'<div class="notice">No scored results in this group yet.</div>'}<details data-evaluation="${esc(g.eval_id)}"><summary>Inspect the source investigations</summary><div class="evaluation-sources">Open to load the original cases.</div></details><details><summary>Grouping key and recorded metrics</summary><pre class="literal">${esc(JSON.stringify({key:g.key,tiers:g.tiers,summary:g.summary},null,2))}</pre></details></section>`;
}
function ledgerGroupHTML(g) {
  const source={'upload':'Uploaded data','suite':'Benchmark case','self-test':'Interface self-test'}[g.source] || g.source;
  return `<section class="panel ledger-group"><div class="section-top"><h2>${esc(g.case_id || g.group_id)}</h2>${badge(source)}</div><p class="help">${esc(g.scope)}</p><div class="metric-row"><div class="metric"><strong>${number(g.count_now)}</strong><span>Counted tests</span></div><div class="metric"><strong>${number(g.bar_now,3)}</strong><span>Current t-statistic hurdle</span></div><div class="metric"><strong>${number(g.n_repeats)} / ${number(g.n_rejected)}</strong><span>Repeated / rejected calls</span></div></div><details><summary>Inspect ${number(g.n_tests)} recorded ${g.n_tests===1?'call':'calls'}</summary><div class="table-wrap" role="region" aria-label="Test calls in ${esc(g.group_id)}" tabindex="0"><table><thead><tr><th>Call</th><th>Investigation / predictors</th><th>What happened</th><th>Count after</th><th>Hurdle after</th><th>Recorded results</th></tr></thead><tbody>${(g.tests || []).map(t=>`<tr><td>${esc(t.id)}</td><td>${state.runs.some(r=>r.run_id===t.run_id)?`<a href="#run/${encodeURIComponent(t.run_id)}">${esc(t.run_id)}</a>`:esc(t.run_id || 'Run not recorded')}<span class="subline">${esc((t.variables || []).join(', ') || 'No predictors')}</span></td><td>${t.kind==='repeat'?`Repeat of call ${esc(t.repeat_of)}; nothing added`:t.kind==='rejected'?`Rejected; nothing added<span class="subline">${esc(t.reason || 'Reason not recorded')}</span>`:`${number(t.looks)} ${t.looks===1?'test':'tests'} counted`}</td><td>${number(t.count_after)}</td><td>${number(t.bar_after,3)}</td><td>${(t.results || []).map(r=>`<div>${esc(r.variable)}: ${number(r.signed_t,2)}<span class="subline">${r.signed_t==null || t.bar_after==null?'Hurdle check unavailable':r.passes?'Above recorded hurdle':'Did not exceed recorded hurdle'}</span></div>`).join('') || 'No result returned'}</td></tr>`).join('')}</tbody></table></div></details><details><summary>Counting group record</summary><pre class="literal">${esc(JSON.stringify(g,null,2))}</pre></details></section>`;
}
const bar = v => v === null || v === undefined ? '—' : Number(v).toFixed(2);
const looks = n => `${number(n)} counted ${n === 1 ? 'look' : 'looks'}`;
async function ledgerGroups(kind, keep) {
  const data = await request(`/log?groups=${kind === 'research' ? 50 : 200}&kind=${kind}`);
  return (data.groups || []).filter(keep);
}
async function ledger(generation, runId, groupId) {
  const filtered = Boolean(runId || groupId), keep = g => (!runId || g.run_ids?.includes(runId)) && (!groupId || g.group_id === groupId);
  // A filtered view looks in the data groups first and in the benchmark runs only if nothing matched.
  let kind = filtered ? 'research' : state.ledgerKind, groups = await ledgerGroups(kind, keep);
  if (generation !== state.generation) return;
  if (filtered && !groups.length) { kind = 'eval'; groups = await ledgerGroups(kind, keep); if (generation !== state.generation) return; }
  const real = groups.filter(g => g.source !== 'self-test'), checks = groups.filter(g => g.source === 'self-test');
  const tabs = filtered ? '' : `<div class="segmented" role="group" aria-label="Which counts to show"><button type="button" data-kind="research" aria-pressed="${kind === 'research'}">Your data</button><button type="button" data-kind="eval" aria-pressed="${kind === 'eval'}">Benchmark runs</button></div>`;
  const about = kind === 'research'
    ? 'Every test on a dataset is counted here, across runs and re-uploads of the same returns. Repeated calls and rejected requests add nothing. A result above this bar still needs a check on the holdout months.'
    : 'Each benchmark run counts its own tests on its own case. Showing up to 200 recent runs.';
  const none = filtered ? 'No counting group matches this link.' : kind === 'research' ? 'No test has been run on your data yet. The first one will be counted.' : 'No benchmark run has sent a test through the counted interface yet.';
  $('#content').innerHTML = head('Test ledger', 'Inspect the tests recorded by the counted-test interface.', filtered ? '<a class="button" href="#ledger">All counting groups</a>' : '') +
    `<div class="notice">The exploratory agent does not use the counted-test interface. An empty ledger does not mean it performed zero tests. Its analysis remains in <a href="#evidence">Research records</a>.</div>` + tabs +
    `<p class="help">${about} Benchmark runs each count on their own. Runs on one dataset share one count.${runId ? ` Filtered to groups containing ${esc(runId)}; their full shared history is shown.` : ''}</p>` +
    (real.length ? real.map(ledgerGroupHTML).join('') : `<section class="panel">${empty('No counted tests to show', none)}</section>`) +
    (checks.length ? `<details class="ledger-checks"><summary>Interface self-test groups (${checks.length})</summary><p class="help">These exercise the interface on fixture data. They are not evidence of research performance.</p>${checks.map(ledgerGroupHTML).join('')}</details>` : '');
  for (const b of document.querySelectorAll('.segmented [data-kind]')) b.addEventListener('click', () => { if (state.ledgerKind !== b.dataset.kind) { state.ledgerKind = b.dataset.kind; route(); } });
}
// --- a dataset's history: every counted look at its returns, run by run
function historyHTML(h) {
  if (!h.count_now && !h.runs.length) return `<p class="help">No test has been run on this data yet. The first one will be counted.</p>`;
  const known = new Set(state.runs.map(r => r.run_id));
  const rows = h.runs.map(r => {
    const name = known.has(r.run_id) ? `<a href="#run/${encodeURIComponent(r.run_id)}">${esc(r.run_id)}</a>` : esc(r.run_id);
    const where = r.on_this_upload ? '' : ` · on another upload of the same returns${r.other_uploads?.length ? ` (${esc(r.other_uploads.join(', '))})` : ''}`;
    const added = r.looks_added ? `${number(r.looks_added)} new` : 'None';
    const extra = [r.n_repeats ? `${number(r.n_repeats)} repeated` : '', r.n_rejected ? `${number(r.n_rejected)} refused` : ''].filter(Boolean).join(', ');
    const claims = r.claims === null || r.claims === undefined ? 'No claim file' : r.claims.length ? esc(r.claims.join(', ')) : 'Claimed nothing';
    return `<tr><td>${name}<span class="subline">${date(r.first_at)}${where}</span></td><td>${added}${extra ? `<span class="subline">${extra}, nothing added</span>` : ''}</td><td>${number(r.count_before)} → ${number(r.count_after)}</td><td>${bar(r.bar_after)}</td><td>${claims}</td></tr>`;
  }).join('');
  return `<div class="metric-row"><div class="metric"><strong>${number(h.count_now)}</strong><span>Counted looks so far</span></div><div class="metric"><strong>${bar(h.bar_now)}</strong><span>The bar now</span></div><div class="metric"><strong>${bar(h.bar_first_look)}</strong><span>The bar at a first look</span></div></div>` +
    `<p class="help">A new result on this data must beat ${bar(h.bar_next ?? h.bar_now)}. A first look would have needed ${bar(h.bar_first_look)}. Repeated and refused requests add nothing${h.n_repeats || h.n_rejected ? ` (${number(h.n_repeats)} repeated, ${number(h.n_rejected)} refused so far)` : ''}.</p>` +
    `<div class="table-wrap" role="region" aria-label="Runs that tested this data" tabindex="0"><table><thead><tr><th>Run</th><th>Looks added</th><th>Count before → after</th><th>Bar after</th><th>Claimed</th></tr></thead><tbody>${rows}</tbody></table></div>` +
    `<p class="help" style="margin:14px 0 0"><a href="#ledger/group/${encodeURIComponent(h.group_id)}">Every recorded call on this data</a></p>`;
}
async function fillHistory(hash, generation) {
  const target = $('#dataset-history'); if (!target) return;
  try { const h = await request(`/datasets/${encodeURIComponent(hash)}/history`); if (generation === state.generation && target.isConnected) target.innerHTML = historyHTML(h); }
  catch (e) { if (generation === state.generation && target.isConnected) target.innerHTML = `<p class="help">The history of this data could not be loaded. ${esc(e.message)}</p>`; }
}
async function fillRunLooks(dataset, runId, generation) {
  const target = $('#run-looks'); if (!target || !dataset) return;
  try {
    const h = await request(`/datasets/${encodeURIComponent(dataset.dataset_hash)}/history`), r = h.runs.find(x => x.run_id === runId);
    if (generation !== state.generation || !target.isConnected) return;
    const link = `<a href="#dataset/${encodeURIComponent(dataset.dataset_hash)}">${esc(datasetName(dataset))}</a>`;
    target.innerHTML = r ? `This data had ${looks(r.count_before)} before this run and ${number(r.count_after)} after it. Dataset: ${link}.`
      : `This run sent no test through the counted interface. The data has ${looks(h.count_now)} so far. Dataset: ${link}.`;
    target.hidden = false;
  } catch {}
}
async function route() {
  clearTimeout(state.poll); const generation=++state.generation;
  const [view='overview', id, section, event] = location.hash.replace(/^#/,'').split('/');
  state.eventFocus=section==='activity' && /^[1-9][0-9]*$/.test(event || '') ? Number(event) : null;
  if(view==='run')state.runTab=section==='activity'?'activity':section==='pipeline'?'pipeline':'findings';
  ++state.tabRequest;
  const nav = ['dataset','new'].includes(view)?'datasets':view==='run'?'overview':view;
  for(const link of document.querySelectorAll('[data-nav]')) { if(link.dataset.nav===nav)link.setAttribute('aria-current','page');else link.removeAttribute('aria-current'); }
  $('#breadcrumb').textContent=`Workspace / ${{overview:'Investigations',new:'New investigation',dataset:'Dataset',datasets:'Datasets',run:'Investigation',evidence:'Research records',ledger:'Test ledger',evaluation:'Evaluation',experiments:'Experiments'}[view]||'Investigations'}`;
  document.title=`${$('#breadcrumb').textContent.split(' / ')[1]} · Honest Alpha`;
  $('#content').innerHTML='<div class="loading">Loading your workspace…</div>';
  try {
    await refreshData(); if(generation!==state.generation)return;
    if(view==='new')newDataset(); else if(view==='datasets')datasets(); else if(view==='dataset')datasetView(id); else if(view==='run')await runView(decodeURIComponent(id || ''),generation); else if(view==='evidence')await evidence(generation); else if(view==='ledger')await (id==='group'?ledger(generation,null,decodeURIComponent(section||'')):ledger(generation,id?decodeURIComponent(id):null)); else if(view==='evaluation')await evaluation(generation); else if(view==='experiments')await experiments(generation); else overview();
    if(generation===state.generation){
      window.scrollTo(0,0);$('#content').focus({preventScroll:true});
      const eventNode=state.eventFocus && document.querySelector(`[data-event="${state.eventFocus}"]`);
      if(eventNode){eventNode.open=true;eventNode.scrollIntoView({block:'center'});$('summary',eventNode).focus({preventScroll:true});}
    }
  }catch(e){if(generation===state.generation)$('#content').innerHTML=head('Unable to load this view','Your saved data has not been changed.')+message(e)+'<button class="button" id="retry">Try again</button>';$('#retry')?.addEventListener('click',route);}
}
async function boot() {
  $('.skip-link').addEventListener('click',e=>{e.preventDefault();$('#content').focus();});
  try { state.caps=await request('/capabilities');$('#connection').innerHTML='<span class="small-dot"></span>Workspace connected'; }
  catch { state.caps={can_start_run:false,start_message:'New investigations are not enabled on this server.'};$('#connection').textContent='Run connection unavailable'; }
  window.addEventListener('hashchange',route);await route();
}
boot();

function conditionalEvidenceHTML(check) {
  if (!check) return ''; // Historical records may not include this summary.
  const labels={passed:'Passed',did_not_pass:'Did not pass',not_tested:'Not tested'};
  const label=labels[check.state];
  if (!label) return '';
  const detail=check.state==='not_tested'?'':` Signed t ${number(check.signed_t,3)}; hurdle ${number(check.hurdle,3)}; accounting for ${esc((check.net_of || []).join(', '))}.`;
  return `<p class="help">Conditional check: <strong>${label}</strong>.${detail}</p>`;
}

function holdoutHTML(v) {
  if(!v || v.state==='unavailable')return '';
  const rows=(v.per_candidate || []).map(c=>`<tr><td>${esc(c.variable)}</td><td>${number(c.holdout_t,3)}</td><td>${c.passes_holdout===null?'Inconclusive':c.passes_holdout?'Passed':'Did not pass'}</td></tr>`).join('');
  return `<section class="panel" id="holdout-panel"><h2>Reserved-data validation</h2>${v.state==='available' ?
    '<p class="help">Freeze these findings and evaluate them once on reserved months. This permanently closes new queued research in this family, including reuploads. No model calls are made. This checks persistence of an association, not causality.</p><button class="button primary" id="validate-holdout">Freeze findings and evaluate holdout</button>' :
    `<p class="notice">${esc(v.reason || v.error || (v.state==='completed'?'Validation complete. Research in this family is closed.':'Validation reserved; automatic retry is disabled.'))}</p>${rows?`<table><thead><tr><th>Predictor</th><th>Holdout t</th><th>Result</th></tr></thead><tbody>${rows}</tbody></table><p class="help">One-sided hurdle ${number(v.hurdle,3)}, corrected across the frozen claims. Passing supports marginal persistence, not a separately identified effect.</p>`:''}<details><summary>Frozen validation receipt</summary><pre class="literal">${esc(JSON.stringify(v,null,2))}</pre></details>`}</section>`;
}
