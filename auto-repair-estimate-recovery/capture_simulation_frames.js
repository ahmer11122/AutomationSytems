// Live simulation: real dashboard + auto-repair workflow. Sample customers labelled.
// Tries published n8n webhooks first; if n8n unreachable, runs exact jsCode
// from auto-repair-workflow.json against real dashboard API; mode recorded.
const { chromium } = require('../n8n-app/node_modules/playwright');
const fs = require('fs'); const path = require('path');
const FR = path.join(__dirname, 'simulation-frames'); fs.mkdirSync(FR, { recursive: true });
const wf = JSON.parse(fs.readFileSync(path.join(__dirname, 'auto-repair-workflow.json'), 'utf8'));
const code = name => wf.nodes.find(n => n.name === name).parameters.jsCode;
function runNode(name, json) {
  const $input = { first: () => ({ json }) };
  return new Function('$input', code(name))($input)[0].json;
}
async function req(method, url, body, timeoutMs) {
  const r = await fetch(url, { method, headers: { 'Content-Type': 'application/json' },
    body: body ? JSON.stringify(body) : undefined,
    signal: timeoutMs ? AbortSignal.timeout(timeoutMs) : undefined });
  const j = await r.json(); if (!r.ok) throw new Error(url + ' ' + JSON.stringify(j)); return j;
}
const DASH = 'http://localhost:4177';
(async () => {
  const browser = await chromium.launch({ executablePath:
    process.env.HOME + '/.cache/ms-playwright/chromium-1260/chrome-linux64/chrome', args: ['--no-sandbox'] });
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  async function shot(name, view) {
    await page.goto(DASH + '/', { waitUntil: 'networkidle' });
    await page.waitForTimeout(700);
    if (view) { await page.getByRole('button', { name: new RegExp(view) }).first().click(); await page.waitForTimeout(500); }
    await page.screenshot({ path: path.join(FR, name) }); console.log('shot', name);
  }
  await shot('01-dashboard-before.png');
  // 1) Inspection done: tiered estimate with photo evidence (Sample customer,
  //    sourced ARI 2026 US median prices, labelled Sample)
  const estBody = { name: 'Sample Dana', phone: '415 555 0132', vehicle: '2019 Toyota Camry',
    photo_evidence: true,
    items: [
      { name: 'Front brake pads and rotors', tier: 'safety', price_usd: 378 },
      { name: 'Battery replacement', tier: 'soon', price_usd: 295 },
      { name: 'Oil change', tier: 'watch', price_usd: 85 },
    ] };
  let mode = 'live-n8n-webhook', est;
  try {
    est = await req('POST', 'http://localhost:5678/webhook/auto-estimate', estBody, 6000);
    if (!est || !est.estimate_id) throw new Error('webhook returned no estimate');
  } catch (e) {
    console.log('n8n webhook unavailable (' + e.message + ') - running exact node code');
    mode = 'exact-workflow-node-code';
    const v = runNode('Validate + Tier Estimate', { body: estBody });
    if (!v.valid) throw new Error('estimate invalid: ' + JSON.stringify(v.errors));
    est = runNode('Send Tiered Estimate', v);
  }
  console.log(mode, 'estimate', est.estimate_id, est.status, est.priority, '$' + est.total_usd);
  if (est.status !== 'ESTIMATE_SENT' || est.total_usd !== 758) throw new Error('expected ESTIMATE_SENT $758');
  await req('POST', DASH + '/api/estimates', { ...est, is_sample: 1 });
  await shot('02-estimate-sent.png', 'Estimates');
  // 2) Customer replies 2: safety only today, rest deferred with follow-up plan
  const estRef = { estimate_id: est.estimate_id, name: est.name, phone: est.phone,
    vehicle: est.vehicle, items: est.items || estBody.items };
  let approval;
  if (mode === 'live-n8n-webhook')
    approval = await req('POST', 'http://localhost:5678/webhook/auto-approval-reply',
      { estimate: estRef, reply: '2' }, 6000);
  else approval = runNode('Handle Approval Reply', { body: { estimate: estRef, reply: '2' } });
  console.log(mode, 'approval', approval.status, 'approved $' + approval.approved_total_usd,
    'deferred $' + approval.deferred_total_usd);
  if (approval.status !== 'APPROVED_SAFETY_ONLY' || approval.approved_total_usd !== 378)
    throw new Error('expected APPROVED_SAFETY_ONLY $378');
  await req('POST', `${DASH}/api/estimates/${est.estimate_id}/approval`, approval);
  await shot('03-safety-only-deferred.png', 'Deferred');
  // 3) Billing guard: unapproved oil change added to final bill is blocked
  let blocked;
  const blockedBody = { estimate: estRef, completed: true,
    approved_total_usd: 378, final_total_usd: 463 };
  if (mode === 'live-n8n-webhook')
    blocked = await req('POST', 'http://localhost:5678/webhook/auto-job-complete', blockedBody, 6000);
  else blocked = runNode('Billing Guard + Pickup', { body: blockedBody });
  console.log(mode, 'billing guard', blocked.status, 'over $' + blocked.over_by_usd);
  if (blocked.status !== 'UNAPPROVED_EXTRA_BLOCKED' || blocked.invoice_allowed !== false)
    throw new Error('expected UNAPPROVED_EXTRA_BLOCKED');
  await req('POST', `${DASH}/api/estimates/${est.estimate_id}/complete`, blocked);
  await shot('04-billing-guard.png', 'Tasks');
  // 4) Corrected bill within approved total: pickup, invoice, review, reminder
  let done;
  const doneBody = { estimate: estRef, completed: true,
    approved_total_usd: 378, final_total_usd: 378, next_service_months: 6 };
  if (mode === 'live-n8n-webhook')
    done = await req('POST', 'http://localhost:5678/webhook/auto-job-complete', doneBody, 6000);
  else done = runNode('Billing Guard + Pickup', { body: doneBody });
  console.log(mode, 'complete', done.status, 'invoice $' + done.invoice_amount_usd);
  if (done.status !== 'READY_FOR_PICKUP' || done.invoice_allowed !== true)
    throw new Error('expected READY_FOR_PICKUP + invoice allowed');
  await req('POST', `${DASH}/api/estimates/${est.estimate_id}/complete`, done);
  await shot('05-ready-for-pickup.png');
  const stats = await req('GET', DASH + '/api/stats');
  console.log('stats', JSON.stringify(stats));
  fs.writeFileSync(path.join(FR, 'simulation-responses.json'),
    JSON.stringify({ mode, est, approval, blocked, done, stats }, null, 2));
  await browser.close(); console.log('DONE mode=' + mode);
})().catch(e => { console.error(e); process.exit(1); });
