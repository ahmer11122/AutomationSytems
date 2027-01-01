// Live simulation: real dashboard + clinic workflow. Sample patients labelled.
// Tries the published n8n webhooks first; if n8n is not reachable, runs the
// exact jsCode from clinic-workflow.json against the real dashboard API and
// records which path was used in webhook-responses.json (mode field).
process.env.TZ = 'Asia/Karachi';
const { chromium } = require('../n8n-app/node_modules/playwright');
const fs = require('fs'); const path = require('path');
const FR = path.join(__dirname, 'simulation-frames'); fs.mkdirSync(FR, { recursive: true });
const wf = JSON.parse(fs.readFileSync(path.join(__dirname, 'clinic-workflow.json'), 'utf8'));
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
  // Appointment 8 days out at 11:00 PKT (06:00 UTC), never a Sunday (closed).
  const d = new Date(Date.now() + 8 * 86400000); d.setUTCHours(6, 0, 0, 0);
  while (d.getUTCDay() === 0) d.setUTCDate(d.getUTCDate() + 1);
  const appointmentAt = d.toISOString();
  const leadDays = Math.round((d - Date.now()) / 86400000);
  console.log('appointment_at', appointmentAt, 'lead_days~', leadDays);

  const browser = await chromium.launch({ executablePath:
    process.env.HOME + '/.cache/ms-playwright/chromium-1260/chrome-linux64/chrome', args: ['--no-sandbox'] });
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  async function shot(name) {
    await page.goto('http://localhost:4175/', { waitUntil: 'networkidle' });
    await page.waitForTimeout(800);
    await page.screenshot({ path: path.join(FR, name) }); console.log('shot', name);
  }
  await shot('01-dashboard-before.png');
  // waitlist patient first so cancel can backfill (Sample, labelled in UI)
  const wl = await req('POST', 'http://localhost:4175/api/waitlist',
    { name: 'Bilal', phone: '+923219999999', service: 'root_canal', is_sample: 1 });
  console.log('waitlist', JSON.stringify(wl).slice(0, 200));
  // high-risk booking: live n8n webhook if up, else exact workflow node code
  const intakeBody = { source: 'whatsapp', name: 'Ayesha', phone: '03001234567',
    service: 'root_canal', appointment_at: appointmentAt, past_no_shows: 2, is_new_patient: true };
  let mode = 'live-n8n-webhook', intake, reply;
  try {
    intake = await req('POST', 'http://localhost:5678/webhook/clinic-appointment', intakeBody, 8000);
    if (!intake || !intake.appointment_id) throw new Error('webhook returned no appointment');
  } catch (e) {
    console.log('n8n webhook unavailable (' + e.message + ') — running exact node code');
    mode = 'exact-workflow-node-code';
    const v = runNode('Validate + No-Show Risk', { body: intakeBody });
    if (!v.valid) throw new Error('intake invalid: ' + JSON.stringify(v.errors));
    intake = runNode('Confirmation + Reminder Plan', v);
  }
  console.log(mode, 'intake', intake.appointment_id, intake.status, intake.risk_level, intake.risk_score);
  if (intake.status !== 'BOOKED_NEEDS_CONFIRMATION_CALL') throw new Error('expected high-risk status');
  await req('POST', 'http://localhost:4175/api/appointments', { ...intake, is_sample: 1 });
  await shot('02-high-risk-booking.png');
  // patient cancels (reply 3)
  const replyBody = { appointment: { appointment_id: intake.appointment_id, name: 'Ayesha',
      phone: '+923001234567', service: 'root_canal', appointment_at: intake.appointment_at },
    reply: '3',
    waitlist: [{ name: 'Bilal', phone: '+923219999999', service: 'root_canal' }] };
  if (mode === 'live-n8n-webhook') {
    reply = await req('POST', 'http://localhost:5678/webhook/clinic-reply', replyBody, 8000);
  } else {
    reply = runNode('Handle Patient Reply', { body: replyBody });
  }
  console.log(mode, 'reply', reply.status, 'slot_released', reply.slot_released,
    'offer', reply.waitlist_offer && reply.waitlist_offer.to_name);
  if (reply.status !== 'CANCELLED_BY_PATIENT' || !reply.waitlist_offer)
    throw new Error('expected cancel + waitlist offer');
  await req('POST', `http://localhost:4175/api/appointments/${intake.appointment_id}/reply`, reply);
  await shot('03-cancel-waitlist-offer.png');
  // waitlist patient accepts -> slot recovered
  const wlId = (wl.id || (wl.waitlist && wl.waitlist.id) || (wl.entry && wl.entry.id));
  const acc = await req('POST', `http://localhost:4175/api/waitlist/${wlId}/accept`, {});
  console.log('accept', JSON.stringify(acc).slice(0, 300));
  await shot('04-slot-recovered.png');
  const stats = await req('GET', 'http://localhost:4175/api/stats');
  console.log('stats', JSON.stringify(stats));
  fs.writeFileSync(path.join(FR, 'webhook-responses.json'),
    JSON.stringify({ mode, appointment_at: appointmentAt, intake, reply, accept: acc, stats }, null, 2));
  await browser.close(); console.log('DONE mode=' + mode);
})().catch(e => { console.error(e); process.exit(1); });
