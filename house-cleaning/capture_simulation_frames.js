// Live simulation: missed call -> instant A$189 quote (HOT) -> dashboard
// quoted -> booked -> completed -> review request. Sample customer labelled.
// Tries the published n8n webhook first; if n8n is not reachable, runs the
// exact jsCode from house-cleaning-workflow.json against the real dashboard
// API and records which path was used in webhook-response.json (mode field).
process.env.TZ = 'Asia/Karachi';
const { chromium } = require('../n8n-app/node_modules/playwright');
const fs = require('fs'); const path = require('path');
const FR = path.join(__dirname, 'simulation-frames'); fs.mkdirSync(FR, { recursive: true });
const wf = JSON.parse(fs.readFileSync(path.join(__dirname, 'house-cleaning-workflow.json'), 'utf8'));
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
(async () => {
  const payload = { source: 'missed_call', name: 'Ava', phone: '+61412345077',
    message: 'Hi, I need a regular clean please', bedrooms: 3, bathrooms: 2,
    frequency: 'biweekly', area: 'Sydney', preferred_time: 'Friday' };
  const browser = await chromium.launch({ executablePath:
    process.env.HOME + '/.cache/ms-playwright/chromium-1260/chrome-linux64/chrome',
    args: ['--no-sandbox'] });
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  async function leadsShot(name) {
    await page.goto('http://localhost:4173/', { waitUntil: 'networkidle' });
    await page.getByRole('button', { name: /Leads/ }).first().click();
    await page.waitForTimeout(700);
    await page.screenshot({ path: path.join(FR, name) });
    console.log('shot', name);
  }
  await leadsShot('01-dashboard-before.png');
  let mode = 'live-n8n-webhook', n8n;
  try {
    n8n = await req('POST', 'http://localhost:5678/webhook/cleaning-lead-intake', payload, 8000);
    if (!n8n || !n8n.quote_estimate) throw new Error('webhook returned no quote');
  } catch (e) {
    console.log('n8n webhook unavailable (' + e.message + ') — running exact node code');
    mode = 'exact-workflow-node-code';
    let j = runNode('Normalize Lead', { body: payload });
    if (!(j.phone_valid && !j.opt_out)) throw new Error('lead invalid/opt-out');
    j = runNode('Classify Intent + Score', j);
    j = runNode('Instant Quote Estimate', j);
    n8n = runNode('Build Reply + Follow-up Plan', j);
  }
  console.log(mode, n8n.lead_id, n8n.priority, n8n.lead_score, n8n.quote_estimate.amount);
  if (n8n.quote_estimate.amount !== 189) throw new Error('quote mismatch');
  const dash = await req('POST', 'http://localhost:4173/api/intake', { ...payload, is_sample: 1 });
  const id = dash.lead.id; console.log('dashboard lead', id, dash.lead.priority, dash.quote);
  if (dash.quote.amount !== 189) throw new Error('dashboard quote mismatch');
  await leadsShot('03-dashboard-after.png');
  console.log('booked', (await req('PATCH', `http://localhost:4173/api/leads/${id}`, { status: 'booked' })).lead.status);
  await leadsShot('04-dashboard-booked.png');
  console.log('completed', (await req('PATCH', `http://localhost:4173/api/leads/${id}`, { status: 'completed' })).lead.status);
  let review;
  const reviewBody = { name: 'Ava', phone: payload.phone, lead_id: n8n.lead_id,
    google_review_link: 'https://g.page/r/example/review' };
  if (mode === 'live-n8n-webhook') {
    review = await req('POST', 'http://localhost:5678/webhook/cleaning-job-completed', reviewBody, 8000);
  } else {
    review = runNode('Review + Recurring Offer', { body: reviewBody });
  }
  console.log(mode, 'review', JSON.stringify(review).slice(0, 200));
  await leadsShot('05-dashboard-completed.png');
  const evidence = { mode, payload_sample_customer: payload, workflow_response: n8n,
    dashboard_intake: dash, job_completed: review,
    stats_after: await req('GET', 'http://localhost:4173/api/stats') };
  fs.writeFileSync(path.join(FR, 'webhook-response.json'), JSON.stringify(evidence, null, 2));
  const chat = `<html><body style="margin:0;font-family:sans-serif;background:#0b141a;color:#fff">
<div style="max-width:820px;margin:36px auto;background:#111b21;border-radius:18px;padding:30px">
<div style="color:#C8F53A;font-weight:700;font-size:24px">Missed call recovered (Sample customer)</div>
<div style="color:#aebac1;margin-top:6px">Customer called, nobody picked up. System replied instantly:</div>
<div style="background:#202c33;border-radius:12px;padding:18px;margin:20px 90px 0 0;font-size:19px;line-height:1.5">${n8n.instant_reply}</div>
<div style="background:#005c4b;border-radius:12px;padding:18px;margin:18px 0 0 160px;font-size:19px">Perfect, Friday works. Please book it.</div>
<div style="color:#aebac1;margin-top:20px;font-size:16px">Lead ${n8n.lead_id} &middot; ${n8n.priority} &middot; score ${n8n.lead_score} &middot; follow-ups Day 1 / 3 / 7 stop once booked</div>
<div style="background:#202c33;border-radius:12px;padding:18px;margin:20px 90px 0 0;font-size:19px;line-height:1.5">After the job: ${review.review_request}</div>
</div></body></html>`;
  fs.writeFileSync(path.join(FR, 'chat.html'), chat);
  await page.goto('file://' + path.join(FR, 'chat.html'));
  await page.waitForTimeout(400);
  await page.screenshot({ path: path.join(FR, '02-whatsapp-reply.png') });
  console.log('shot 02-whatsapp-reply.png');
  await browser.close();
  console.log('SIMULATION OK mode=' + mode, n8n.lead_id, 'dashboard lead', id);
})().catch(e => { console.error(e); process.exit(1); });
