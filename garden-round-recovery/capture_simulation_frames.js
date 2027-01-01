// Live simulation: real dashboard + garden workflow. Sample customers labelled.
// Tries published n8n webhooks first; if n8n unreachable, runs exact jsCode
// from garden-workflow.json against real dashboard API; mode recorded.
const { chromium } = require('../n8n-app/node_modules/playwright');
const fs = require('fs'); const path = require('path');
const FR = path.join(__dirname, 'simulation-frames'); fs.mkdirSync(FR, { recursive: true });
const wf = JSON.parse(fs.readFileSync(path.join(__dirname, 'garden-workflow.json'), 'utf8'));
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
const day = n => new Date(Date.now() + n * 86400000).toISOString().slice(0, 10);
(async () => {
  const browser = await chromium.launch({ executablePath:
    process.env.HOME + '/.cache/ms-playwright/chromium-1260/chrome-linux64/chrome', args: ['--no-sandbox'] });
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  async function shot(name, view) {
    await page.goto('http://localhost:4176/', { waitUntil: 'networkidle' });
    await page.waitForTimeout(700);
    if (view) { await page.getByRole('button', { name: new RegExp(view) }).first().click(); await page.waitForTimeout(500); }
    await page.screenshot({ path: path.join(FR, name) }); console.log('shot', name);
  }
  await shot('01-dashboard-before.png');
  // 1) Quote request arrives while owner is on the mower (Sample customer)
  const quoteBody = { source: 'whatsapp', name: 'Mia Thompson', phone: '0412 555 019',
    suburb: 'Ryde', lawn_size: 'medium', service: 'mow', frequency: 'fortnightly', has_photos: true };
  let mode = 'live-n8n-webhook', quote;
  try {
    quote = await req('POST', 'http://localhost:5678/webhook/garden-quote', quoteBody, 6000);
    if (!quote || !quote.quote_id) throw new Error('webhook returned no quote');
  } catch (e) {
    console.log('n8n webhook unavailable (' + e.message + ') — running exact node code');
    mode = 'exact-workflow-node-code';
    const v = runNode('Validate + Sourced Quote', { body: quoteBody });
    if (!v.valid) throw new Error('quote invalid: ' + JSON.stringify(v.errors));
    quote = runNode('Instant Quote Reply', v);
  }
  console.log(mode, 'quote', quote.quote_id, quote.status, quote.priority, quote.priority_score, 'A$' + quote.quote_aud);
  if (quote.status !== 'QUOTE_SENT' || quote.quote_aud !== 75) throw new Error('expected QUOTE_SENT A$75');
  await req('POST', 'http://localhost:4176/api/quotes', { ...quote, is_sample: 1 });
  await shot('02-instant-quote.png', 'Quotes');
  // 2) Owner books her onto the fortnightly round
  const booked = await req('POST', `http://localhost:4176/api/quotes/${quote.quote_id}/book`,
    { visit_date: day(1), next_visit_at: day(15), amount_aud: 75 });
  const visitId = booked.visit.visit_id;
  console.log('booked', visitId, booked.visit.status, booked.visit.visit_date);
  await shot('03-booked-on-round.png', 'Round');
  // 3) Day-before confirmation: customer replies 1
  const replyBody = { visit: { visit_id: visitId, name: 'Mia Thompson', phone: quote.phone,
      next_visit_at: day(15) }, reply: '1' };
  let reply;
  if (mode === 'live-n8n-webhook') reply = await req('POST', 'http://localhost:5678/webhook/garden-round-reply', replyBody, 6000);
  else reply = runNode('Handle Round Reply', { body: replyBody });
  console.log(mode, 'reply', reply.status);
  if (reply.status !== 'VISIT_CONFIRMED') throw new Error('expected VISIT_CONFIRMED');
  await req('POST', `http://localhost:4176/api/visits/${visitId}/reply`, reply);
  await shot('04-visit-confirmed.png', 'Round');
  // 4) Crew completes with photo proof -> billing guard allows invoice + review
  const doneBody = { visit: { visit_id: visitId, name: 'Mia Thompson' },
    completed: true, photo_proof: true, amount_aud: 75 };
  let done;
  if (mode === 'live-n8n-webhook') done = await req('POST', 'http://localhost:5678/webhook/garden-visit-complete', doneBody, 6000);
  else done = runNode('Billing Guard + Review', { body: doneBody });
  console.log(mode, 'complete', done.status, 'invoice_allowed', done.invoice_allowed);
  if (done.status !== 'VISIT_COMPLETED' || done.invoice_allowed !== true) throw new Error('expected completed + invoice allowed');
  await req('POST', `http://localhost:4176/api/visits/${visitId}/complete`, done);
  await shot('05-completed-invoice-ready.png');
  const stats = await req('GET', 'http://localhost:4176/api/stats');
  console.log('stats', JSON.stringify(stats));
  fs.writeFileSync(path.join(FR, 'simulation-responses.json'),
    JSON.stringify({ mode, quote, booked, reply, done, stats }, null, 2));
  await browser.close(); console.log('DONE mode=' + mode);
})().catch(e => { console.error(e); process.exit(1); });
