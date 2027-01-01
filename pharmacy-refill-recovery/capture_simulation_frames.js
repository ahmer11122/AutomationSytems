// Live simulation: real dashboard + pharmacy refill workflow. Sample patients
// labelled. Tries published n8n webhooks first; if n8n unreachable, runs the
// exact jsCode from pharmacy-refill-workflow.json against the real dashboard
// API; the mode is recorded honestly in simulation-responses.json.
const { chromium } = require('../n8n-app/node_modules/playwright');
const fs = require('fs'); const path = require('path');
const FR = path.join(__dirname, 'simulation-frames'); fs.mkdirSync(FR, { recursive: true });
const wf = JSON.parse(fs.readFileSync(path.join(__dirname, 'pharmacy-refill-workflow.json'), 'utf8'));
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
const DASH = 'http://localhost:4180';
const day = n => new Date(Date.now() + n * 86400000).toISOString().slice(0, 10);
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
  // 1) Enrolment: 30-day course filled 26 days ago, written consent,
  //    pharmacy-set amount, delivery preferred, prescription on file.
  const enrolBody = { enrolment_id: 'RX-201', pharmacy_name: 'Sample City Pharmacy',
    patient_first_name: 'Ayesha', patient_phone: '0300 1234567',
    course_days: 30, last_fill_date: day(-26), consent: true,
    refill_amount_pkr: 2450, preference: 'delivery',
    prescription_required: true, prescription_on_file: true };
  let mode = 'live-n8n-webhook', enrol;
  try {
    enrol = await req('POST', 'http://localhost:5678/webhook/pharmacy-enrol', enrolBody, 6000);
    if (!enrol || !enrol.enrolment_id) throw new Error('webhook returned no enrolment');
  } catch (e) {
    console.log('n8n webhook unavailable (' + e.message + ') - running exact node code');
    mode = 'exact-workflow-node-code';
    const v = runNode('Validate Enrolment', { body: enrolBody });
    if (!v.valid) throw new Error('enrolment invalid: ' + JSON.stringify(v.errors));
    enrol = runNode('Send Welcome', v);
  }
  console.log(mode, 'enrol', enrol.enrolment_id, enrol.status, enrol.priority,
    'runs out', enrol.run_out_date);
  if (enrol.status !== 'ENROLLED' || enrol.run_out_date !== day(4) ||
      enrol.medical_advice_given !== false)
    throw new Error('expected ENROLLED, run-out in 4 days, no medical advice');
  await req('POST', DASH + '/api/patients', { ...enrol, is_sample: 1 });
  await shot('02-enrolled.png', 'Patients');
  const ref = { enrolment_id: enrol.enrolment_id,
    patient_first_name: enrol.patient_first_name, pharmacy_name: enrol.pharmacy_name,
    phone: enrol.phone, course_days: enrol.course_days,
    run_out_date: enrol.run_out_date, next_refill_date: enrol.next_refill_date,
    consent: true, refill_amount_pkr: enrol.refill_amount_pkr,
    preference: enrol.preference, prescription_required: true,
    prescription_on_file: true, reminders_sent: [] };
  async function step(webhook, node, body) {
    if (mode === 'live-n8n-webhook')
      return req('POST', 'http://localhost:5678/webhook/' + webhook, body, 6000);
    return runNode(node, { body });
  }
  // 2) Reminder ladder D-4 (supply runs out in 4 days)
  const reminder = await step('pharmacy-reminder', 'Reminder Ladder',
    { patient: ref, step: 'D-4' });
  console.log(mode, 'reminder', reminder.status, reminder.step);
  if (reminder.status !== 'REMINDER_SENT' || reminder.step !== 'd_minus_4')
    throw new Error('expected REMINDER_SENT d_minus_4');
  await req('POST', `${DASH}/api/patients/${enrol.enrolment_id}/reminder`, reminder);
  await shot('03-reminder-sent.png', 'Due');
  // 3) Patient replies 2: reorder for delivery (prepare task, no dispense yet)
  const reorder = await step('pharmacy-patient-reply', 'Handle Patient Reply',
    { patient: ref, reply: '2' });
  console.log(mode, 'reorder', reorder.status);
  if (reorder.status !== 'REORDER_DELIVERY' || reorder.dispense_ready !== false)
    throw new Error('expected REORDER_DELIVERY, not auto-dispensed');
  await req('POST', `${DASH}/api/patients/${enrol.enrolment_id}/reply`, reorder);
  await shot('04-reorder-delivery.png', 'Tasks');
  // 4) Pharmacist dispenses: amount recorded by the pharmacy, next refill
  //    date resets to today + 30 days, out-for-delivery message.
  const dispense = await step('pharmacy-dispense', 'Record Dispense',
    { patient: ref, amount_pkr: 2450, fulfilment: 'delivery',
      recorded_by_pharmacist: true, dispense_date: day(0) });
  console.log(mode, 'dispense', dispense.status, 'next refill', dispense.next_refill_date);
  if (dispense.status !== 'DISPENSED_DELIVERY' || dispense.next_refill_date !== day(30))
    throw new Error('expected DISPENSED_DELIVERY, next refill in 30 days');
  await req('POST', `${DASH}/api/patients/${enrol.enrolment_id}/dispense`, dispense);
  await shot('05-dispensed-next-refill.png', 'Patients');
  // 5) Clinical question: pharmacist handoff, no advice from the system.
  const handoff = await step('pharmacy-patient-reply', 'Handle Patient Reply',
    { patient: { ...ref, next_refill_date: dispense.next_refill_date },
      reply: 'I feel dizzy, should I reduce my dose?' });
  console.log(mode, 'handoff', handoff.status, 'advice_given=' + handoff.medical_advice_given);
  if (handoff.status !== 'PHARMACIST_HANDOFF' || handoff.medical_advice_given !== false)
    throw new Error('expected PHARMACIST_HANDOFF with no medical advice');
  await req('POST', `${DASH}/api/patients/${enrol.enrolment_id}/reply`, handoff);
  await shot('06-pharmacist-handoff.png');
  const stats = await req('GET', DASH + '/api/stats');
  console.log('stats', JSON.stringify(stats));
  fs.writeFileSync(path.join(FR, 'simulation-responses.json'),
    JSON.stringify({ mode, enrol, reminder, reorder, dispense, handoff, stats }, null, 2));
  await browser.close(); console.log('DONE mode=' + mode);
})().catch(e => { console.error(e); process.exit(1); });
