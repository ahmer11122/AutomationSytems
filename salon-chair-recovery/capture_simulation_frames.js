// Live simulation: real dashboard + salon chair workflow. Sample clients
// labelled. Tries published n8n webhooks first; if n8n unreachable, runs the
// exact jsCode from salon-chair-workflow.json against the real dashboard
// API; the mode is recorded honestly in simulation-responses.json.
const { chromium } = require('../n8n-app/node_modules/playwright');
const fs = require('fs'); const path = require('path');
const FR = path.join(__dirname, 'simulation-frames'); fs.mkdirSync(FR, { recursive: true });
const wf = JSON.parse(fs.readFileSync(path.join(__dirname, 'salon-chair-workflow.json'), 'utf8'));
const code = name => wf.nodes.find(n => n.name === name).parameters.jsCode;
function runNode(name, json) {
  const $input = { first: () => ({ json }) };
  return new Function('$input', code(name))($input)[0].json;
}
async function req(method, url, body, timeoutMs) {
  const r = await fetch(url, { method, headers: { 'Content-Type': 'application/json' },
    body: body ? JSON.stringify(body) : undefined,
    signal: timeoutMs ? AbortSignal.timeout(timeoutMs) : undefined });
  const j = await r.json(); if (!r.ok) throw new Error(url + ' ' + r.status + ' ' + JSON.stringify(j)); return j;
}
const DASH = 'http://localhost:4219';
const H = 3600000, now = Date.now();
// SIM_LOCAL_HOUR sets the simulated scenario hour (PKT) for capture runs
// outside salon hours; unset = real PKT hour. Recorded in responses JSON.
const localHour = process.env.SIM_LOCAL_HOUR !== undefined
  ? Number(process.env.SIM_LOCAL_HOUR)
  : Number(new Intl.DateTimeFormat('en-GB',
      { timeZone: 'Asia/Karachi', hour: '2-digit', hour12: false }).format(new Date(now))) % 24;
if (localHour >= 21 || localHour < 9)
  throw new Error('quiet hours in PKT (' + localHour + ') - proactive messages would defer; run outside 21-09');
const menu = [
  { service_id: 'haircut', stylist_level: 'senior', price_pkr: 3000 },
  { service_id: 'haircut', stylist_level: 'standard', price_pkr: 500 },
];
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

  // 1) Booking: senior haircut tomorrow, price only from the salon menu.
  const bookingBody = { appointment_id: 'SAL-201', salon_name: 'Sample Salon',
    client_name: 'Ayesha Khan', phone: '0300 1234567', service_id: 'haircut',
    service_family: 'haircut', stylist_id: 'sana', stylist_level: 'senior',
    start_ms: now + 20 * H, menu, no_show_count: 0, now_ms: now, local_hour: localHour };
  let mode = 'live-n8n-webhook', booking;
  try {
    booking = await req('POST', 'http://localhost:5678/webhook/salon-booking', bookingBody, 6000);
    if (!booking || booking.status !== 'BOOKED') throw new Error('webhook returned no booking');
  } catch (e) {
    console.log('n8n webhook unavailable (' + e.message + ') - running exact node code');
    mode = 'exact-workflow-node-code';
    const v = runNode('Validate Booking', { body: bookingBody });
    if (!v.valid) throw new Error('booking invalid: ' + JSON.stringify(v.errors));
    booking = runNode('Booking Confirmation', v);
  }
  console.log(mode, 'booking', booking.appointment_id, booking.status, 'Rs', booking.price_pkr);
  if (booking.status !== 'BOOKED' || booking.price_pkr !== 3000 ||
      booking.price_source !== 'salon_menu' || booking.deposit_charged !== false)
    throw new Error('expected BOOKED at menu price Rs 3,000, nothing charged');
  await req('POST', DASH + '/api/appointments', { ...bookingBody, phone: booking.phone,
    status: 'booked', is_sample: 1 });
  await shot('02-booked.png', 'Appointments');

  const appt = { appointment_id: 'SAL-201', client_name: 'Ayesha Khan',
    phone: booking.phone, salon_name: 'Sample Salon', service_id: 'haircut',
    service_family: 'haircut', stylist_id: 'sana', stylist_level: 'senior',
    status: 'booked', start_ms: bookingBody.start_ms, price_pkr: 3000 };
  async function step(webhook, node, body) {
    if (mode === 'live-n8n-webhook')
      return req('POST', 'http://localhost:5678/webhook/' + webhook, body, 6000);
    return runNode(node, { body });
  }

  // 2) T-24h reminder (appointment is 20h away).
  const reminder = await step('salon-reminder', 'Reminder Due Check',
    { appointment: appt, now_ms: now, local_hour: localHour });
  console.log(mode, 'reminder', reminder.status, reminder.reminder_due);
  if (reminder.status !== 'REMINDER_DUE' || reminder.reminder_due !== 'T-24h')
    throw new Error('expected REMINDER_DUE T-24h');
  await req('POST', DASH + '/api/appointments/SAL-201/reminder', { kind: 'T-24h' });
  await shot('03-reminder-sent.png', 'Activity');

  // 3) Client cancels in Roman Urdu; freed chair offered to matching waitlist.
  const overview = await req('GET', DASH + '/api/overview');
  const waitlist = overview.waitlist.filter(w => w.status === 'waiting').map(w => ({
    waitlist_id: w.waitlist_id, client_name: w.client_name, phone: w.phone,
    status: w.status, service_family: w.service_family, stylist_id: w.stylist_id,
    earliest_ms: w.earliest_ms, latest_ms: w.latest_ms, joined_ms: w.joined_ms }));
  let cancel;
  if (mode === 'live-n8n-webhook') {
    cancel = await step('salon-client-reply', null,
      { appointment: appt, reply: 'Nahi aa sakti', waitlist, now_ms: now, local_hour: localHour });
  } else {
    const p = runNode('Parse Client Reply', { body: { appointment: appt,
      reply: 'Nahi aa sakti', waitlist, now_ms: now, local_hour: localHour } });
    cancel = runNode('Staff Task Handoff', runNode('Offer Freed Slot to Waitlist', p));
  }
  console.log(mode, 'cancel', cancel.status, 'offered', JSON.stringify(cancel.offered_client_ids));
  if (cancel.status !== 'SLOT_OFFERED_TO_WAITLIST' || !cancel.offered_client_ids.includes('WL-1'))
    throw new Error('expected slot offered to WL-1 Mahnoor');
  const dashReply = await req('POST', DASH + '/api/appointments/SAL-201/reply',
    { text: 'Nahi aa sakti' });
  if (!dashReply.offers.includes('WL-1')) throw new Error('dashboard did not offer WL-1');
  await shot('04-cancel-waitlist-offer.png', 'Waitlist');

  // 4) First YES claims and locks the chair; a second claim is rejected.
  const claim = await step('salon-claim', 'Claim Freed Slot', {
    slot: { appointment_id: 'SAL-201', service_family: 'haircut', stylist_id: 'sana',
      start_ms: appt.start_ms, status: 'open', offer_expires_ms: now + 30 * 60000 },
    client_id: 'WL-1', client_name: 'Mahnoor', phone: '+923001112223',
    salon_name: 'Sample Salon', offered_client_ids: cancel.offered_client_ids,
    now_ms: now, local_hour: localHour });
  console.log(mode, 'claim', claim.status, 'locked_by', claim.locked_by);
  if (!claim.ok || claim.status !== 'SLOT_LOCKED') throw new Error('expected SLOT_LOCKED');
  const dashClaim = await req('POST', DASH + '/api/appointments/SAL-201/claim',
    { waitlist_id: 'WL-1' });
  if (!dashClaim.ok || dashClaim.appointment.client_name !== 'Mahnoor')
    throw new Error('dashboard claim did not book Mahnoor into the freed chair');
  let doubleClaimStatus = 0;
  try {
    await req('POST', DASH + '/api/appointments/SAL-201/claim', { waitlist_id: 'WL-1' });
  } catch (e) { doubleClaimStatus = / 409 /.test(e.message) ? 409 : -1; }
  console.log('double claim rejected with', doubleClaimStatus);
  if (doubleClaimStatus !== 409) throw new Error('double claim was not rejected with 409');
  await shot('05-slot-recovered.png', 'Appointments');

  // 5) Allergy complaint hands to staff urgently; no automated answer.
  let handoff;
  if (mode === 'live-n8n-webhook') {
    handoff = await step('salon-client-reply', null,
      { appointment: { ...appt, appointment_id: 'SAL-102' },
        reply: 'mujhe allergy ho gayi, shikayat hai', now_ms: now, local_hour: localHour });
  } else {
    const p = runNode('Parse Client Reply', { body: {
      appointment: { ...appt, appointment_id: 'SAL-102' },
      reply: 'mujhe allergy ho gayi, shikayat hai', now_ms: now, local_hour: localHour } });
    handoff = runNode('Staff Task Handoff', runNode('Offer Freed Slot to Waitlist', p));
  }
  console.log(mode, 'handoff', handoff.status, 'urgent=' + handoff.urgent);
  if (handoff.status !== 'HANDOFF' || handoff.urgent !== true)
    throw new Error('expected urgent HANDOFF');
  await req('POST', DASH + '/api/appointments/SAL-102/reply',
    { text: 'mujhe allergy ho gayi, shikayat hai' });
  await shot('06-staff-handoff.png', 'Tasks');

  const stats = await req('GET', DASH + '/api/stats');
  console.log('stats', JSON.stringify(stats));
  fs.writeFileSync(path.join(FR, 'simulation-responses.json'),
    JSON.stringify({ mode, local_hour_pkt: localHour,
      simulated_scenario_hour: process.env.SIM_LOCAL_HOUR !== undefined, booking, reminder, cancel,
      claim, double_claim_http: doubleClaimStatus, handoff, stats }, null, 2));
  await browser.close(); console.log('DONE mode=' + mode);
})().catch(e => { console.error(e); process.exit(1); });
