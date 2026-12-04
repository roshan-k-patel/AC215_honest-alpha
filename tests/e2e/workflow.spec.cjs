const { test, expect } = require('@playwright/test');
const fs = require('node:fs');
const token = process.env.OPERATOR_TOKEN_FILE ? fs.readFileSync(process.env.OPERATOR_TOKEN_FILE,'utf8').trim() : '';
const kube = process.env.KUBE_CONTEXT;
const namespace = process.env.KUBE_NAMESPACE || 'honest-alpha';
test.describe.configure({mode:'serial'});
test.beforeEach(async ({page}) => {
  page.on('dialog', dialog => dialog.accept(token));
});

test('upload → counted pipeline → evidence → history survives reload', async ({ page, request }) => {
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.goto('/');
  await expect(page.getByRole('heading', {name: 'Investigations', exact:true})).toBeVisible();
  await page.getByRole('link', {name:'Start with a dataset'}).click();
  await page.getByRole('button', {name:'Use the synthetic sample dataset'}).click();
  await expect(page.getByText('Synthetic sample selected', {exact:false})).toBeVisible();
  await page.getByRole('button', {name:'Prepare dataset',exact:true}).click();
  await expect(page.getByRole('heading', {name:'Data preparation'})).toBeVisible();
  await expect(page.getByText('Deterministic demo: no model API calls or charges.',{exact:false})).toBeVisible();
  const datasetHash = page.url().split('/').pop();
  await page.getByRole('button', {name:'Start investigation',exact:true}).click();
  await expect(page).toHaveURL(/#run\/r-/);
  const runId = page.url().split('/').pop();
  await expect.poll(async () => {
    const r = await request.get(`/runs/${runId}`);
    const body = await r.json();
    if (body.launch?.process_error) throw new Error(body.launch.process_error);
    return body.run?.status === 'done' && body.launch?.state === 'finished' ? 'done' : body.run?.status === 'done' ? 'finalizing' : body.run?.status;
  }, {timeout:90000}).toBe('done');
  await page.reload();
  await expect(page.getByText('Completed',{exact:true}).first()).toBeVisible();
  const result = await (await request.get(`/runs/${runId}/export`)).json();
  expect(result.run.claim_valid).toBe(true);
  expect(result.tests.length).toBeGreaterThan(0);
  expect(result.outcome).toBeNull(); // reserving holdout does not mean it was evaluated
  const counted = await (await request.get(`/runs/${runId}/tests`)).json();
  expect(counted.tests).toEqual(result.tests);
  const stages = await (await request.get(`/runs/${runId}/stages`)).json();
  expect(JSON.stringify(stages)).toContain('hypoth');
  expect(result.run.test_interface.transport).toBe('mcp');
  await page.locator('#tab-pipeline').click();
  await expect(page.getByRole('heading', {name:'What happened to each candidate'})).toBeVisible();
  await expect(page.getByText('Conditional check:',{exact:false}).first()).toBeVisible();
  await page.locator('[data-stage="06_conditional.json"] summary').click();
  await expect(page.locator('[data-stage="06_conditional.json"]')).toContainText('final_hurdle');
  await page.locator('#tab-activity').click();
  await expect(page.locator('[data-activity-run]')).toBeVisible();
  await page.locator('#tab-details').click();
  await expect(page.getByRole('heading',{name:'Investigation record'})).toBeVisible();
  await page.locator('#tab-pipeline').click();
  const runs = await (await request.get('/runs')).json();
  expect(runs.filter(r => r.run_id === runId)).toHaveLength(1);
  expect(runs.some(r => r.run_id === result.run.test_interface_run_id)).toBe(false);
  await page.screenshot({path:'test-results/ms4-investigation.png',fullPage:true});
  const history = await (await request.get(`/datasets/${datasetHash}/history`)).json();
  expect(history.family_id).toBe(result.run.family_id);
  expect(history.count_now).toBe(result.run.looks_so_far);
  expect(history.count_now).toBeGreaterThan(0);
  expect(history.n_calls).toBeGreaterThanOrEqual(result.tests.length);
  await page.getByRole('button',{name:'Freeze findings and evaluate holdout'}).click();
  await expect(page.locator('#holdout-panel')).toContainText('Validation complete');
  const validation = await (await request.get(`/runs/${runId}/holdout`)).json();
  expect(validation.state).toBe('completed');
  expect(validation.frozen_claim).toEqual(result.claim);
  expect(await (await request.post(`/runs/${runId}/holdout`)).json()).toEqual(validation);
  const denied = await request.post('/runs',{data:{dataset_hash:datasetHash,request_id:'f'.repeat(32)}});
  expect(denied.status()).toBe(409);
  await page.screenshot({path:'test-results/holdout-validation.png',fullPage:true});
  fs.writeFileSync('test-results/system-run.json', JSON.stringify({runId, datasetHash, result, history, validation},null,2));
  expect(errors).toEqual([]);
});

test('invalid upload and missing run produce visible, recoverable states', async ({page}) => {
  await page.goto('/#new');
  await page.locator('#data-file').setInputFiles({name:'bad.csv',mimeType:'text/csv',buffer:Buffer.from('wrong,column\n1,2\n')});
  await page.getByRole('button',{name:'Prepare dataset',exact:true}).click();
  await expect(page.getByRole('alert')).toBeVisible();
  await expect(page.getByRole('button',{name:'Prepare dataset',exact:true})).toBeEnabled();
  await page.goto('/#run/r-doesnotexist');
  await expect(page.locator('#content')).toContainText(/not found/i);
});

test('service restart preserves the completed investigation and counted tests', async ({request}) => {
  const {execFile} = require('node:child_process');
  const {promisify} = require('node:util');
  const saved = JSON.parse(fs.readFileSync('test-results/system-run.json','utf8'));
  if (kube) {
    const {stdout} = await promisify(execFile)('kubectl',['--context',kube,'-n',namespace,'get','pods','-l','app=api','-o','name']);
    const oldPods = stdout.trim().split(/\s+/).filter(Boolean);
    await promisify(execFile)('kubectl',['--context',kube,'-n',namespace,'rollout','restart','deployment/api','deployment/worker']);
    await promisify(execFile)('kubectl',['--context',kube,'-n',namespace,'rollout','status','deployment/api','--timeout=90s']);
    await promisify(execFile)('kubectl',['--context',kube,'-n',namespace,'rollout','status','deployment/worker','--timeout=90s']);
    // Rollout readiness can precede old-pod deletion. Wait for deletion so the
    // reconnecting local tunnel cannot briefly report the retiring pod healthy.
    if (oldPods.length) await promisify(execFile)('kubectl',['--context',kube,'-n',namespace,'wait','--for=delete',...oldPods,'--timeout=90s']);
  } else {
    await promisify(execFile)('docker',['compose','-f','compose.ms4.yaml','restart','api','worker']);
  }
  await expect.poll(async () => {
    try { return (await request.get('/ready')).status(); } catch { return 0; }
  },{timeout:45000}).toBe(200);
  const restored = await (await request.get(`/runs/${saved.runId}/export`)).json();
  expect(restored.run).toEqual(saved.result.run);
  expect(restored.tests).toEqual(saved.result.tests);
  expect(restored.launch.state).toBe('finished');
  expect(restored.holdout_validation).toEqual(saved.validation);
});

test('saved validation is distinct from the historical research evidence', async ({page}) => {
  const saved=JSON.parse(fs.readFileSync('test-results/system-run.json','utf8'));
  await page.goto(`/#run/${saved.runId}`);
  await expect(page.locator('#holdout-panel')).toContainText('Validation complete');
  await page.locator('#tab-pipeline').click();
  await expect(page.locator('#run-content')).toContainText('These are the research-stage decisions');
  await expect(page.getByRole('button',{name:'Freeze findings and evaluate holdout'})).toHaveCount(0);
  await page.screenshot({path:'test-results/holdout-validation.png',fullPage:true});
  await page.goto('/#overview');
  const row = page.getByRole('row').filter({hasText:saved.runId});
  const passed = saved.validation.per_candidate.filter(c=>c.passes_holdout===true).length;
  await expect(row).toContainText(`${passed} / ${saved.validation.per_candidate.length} passed holdout`);
  await expect(row).not.toContainText('Holdout not evaluated');
});

test('direct statistical requests cannot bypass the opened holdout', async ({request}) => {
  const {execFile} = require('node:child_process');
  const {promisify} = require('node:util');
  const saved=JSON.parse(fs.readFileSync('test-results/system-run.json','utf8'));
  const before = await (await request.get(`/runs/${saved.runId}/export`)).json();
  expect(saved.validation.accounting).toBe('postgres-append-only');
  const code = `import json,sys,urllib.request,urllib.error
req=urllib.request.Request('http://test-interface:8001/tests',data=sys.argv[1].encode(),headers={'Content-Type':'application/json'})
try:
 r=urllib.request.urlopen(req,timeout=10);print(json.dumps({'status':r.status,'body':json.load(r)}))
except urllib.error.HTTPError as e:
 print(json.dumps({'status':e.code,'body':json.load(e)}))`;
  const spec={...saved.result.tests[0].spec,run_id:saved.result.run.test_interface_run_id};
  for(const body of [spec,{...spec,test:{...spec.test,n_groups:5}}]) {
    const command = kube ? ['kubectl',['--context',kube,'-n',namespace,'exec','deployment/api','--','python','-c',code,JSON.stringify(body)]] : ['docker',['compose','-f','compose.ms4.yaml','exec','-T','api','python','-c',code,JSON.stringify(body)]];
    const {stdout}=await promisify(execFile)(...command);
    const reply=JSON.parse(stdout);
    expect(reply.status).toBe(422);
    expect(reply.body.errors.join(' ')).toContain('closed');
    expect(reply.body.results).toBeUndefined();
  }
  const history=await (await request.get(`/datasets/${saved.datasetHash}/history`)).json();
  expect(history.count_now).toBe(saved.history.count_now);
  expect(await (await request.get(`/runs/${saved.runId}/holdout`)).json()).toEqual(saved.validation);
  const after = await (await request.get(`/runs/${saved.runId}/export`)).json();
  expect(after.tests.slice(0,before.tests.length)).toEqual(before.tests);
  const refusals = after.tests.slice(before.tests.length);
  expect(refusals).toHaveLength(2);
  for (const refusal of refusals) {
    expect(refusal.status).toBe('rejected');
    expect(refusal.looks).toBe(0);
    expect(refusal.result).toBeNull();
  }
  // Refused attempts are appended to the audit trail without changing research.
  saved.afterAdversarial = after;
  fs.writeFileSync('test-results/system-run.json',JSON.stringify(saved,null,2));
});
