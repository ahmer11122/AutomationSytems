// Tests run the ACTUAL jsCode from salon-chair-workflow.json (not a copy),
// and cross-check the embedded rules against engine.js (single source of
// truth). Sample menu prices below are labelled Sample wherever shown; in
// live use every price comes from the salon's own menu payload.
const fs = require('fs'), path = require('path');
const engine = require('./engine');
const wf = JSON.parse(fs.readFileSync(path.join(__dirname, 'salon-chair-workflow.json'), 'utf8'));
const code = name => wf.nodes.find(n => n.name === name).parameters.jsCode;
function run(name, json) {
  const $input = { first: () => ({ json }) };
  return new Function('$input', code(name))($input)[0].json;
}
let pass = 0, fail = 0;
const check = (label, cond) => { cond ? pass++ : fail++; console.log((cond ? 'PASS' : 'FAIL') + ' ' + label); };
const H = 3600000, D = 86400000;
const now = Date.parse('2027-01-01T12:00:00+05:00'); // noon PKT, outside quiet hours
const sampleMenu = [
  { service_id: 'haircut', stylist_level: 'senior', price_pkr: 3000 },
  { service_id: 'haircut', stylist_level: 'standard', price_pkr: 1500 },
];
const base = { appointment_id: 'SAL-1', salon_name: 'Sample Salon',
  client_name: 'Ayesha Khan', phone: '0300 1234567', service_id: 'haircut',
  service_family: 'haircut', stylist_id: 'sana', stylist_level: 'senior',
  start_ms: now + 20 * H, menu: sampleMenu, no_show_count: 0,
  now_ms: now, local_hour: 12 };

// 1 booking intake: PK phone, menu-only price, confirmation copy
let v = run('Validate Booking', { body: { ...base } });
check('03xx phone normalized to +92', v.phone === '+923001234567' && v.phone_valid);
check('valid booking, price from salon menu row', v.valid && v.price_pkr === 3000 &&
  v.price_source === 'salon_menu' && v.deposit_flag === null && v.deposit_charged === false);
let s = run('Booking Confirmation', v);
check('confirmation: first name, salon, menu price, reply keywords, STOP',
  s.status === 'BOOKED' && s.client_message.includes('Assalamualaikum Ayesha') &&
  !s.client_message.includes('Khan') && s.client_message.includes('Sample Salon') &&
  s.client_message.includes('Rs 3,000') && s.client_message.includes('CONFIRM') &&
  s.client_message.includes('STOP to opt out') && s.staff_tasks.length === 0);
let w = run('WhatsApp Send Booking', s);
check('whatsapp placeholder queues payload, holds no credentials',
  w.whatsapp.send_status === 'queued_for_whatsapp_api' &&
  w.whatsapp.credentials_included === false && w.whatsapp.to === '+923001234567' &&
  w.whatsapp.requires_at_go_live.includes('WhatsApp Business API'));
v = run('Validate Booking', { body: { ...base, stylist_level: 'junior' } });
s = run('Booking Confirmation', v);
check('missing menu row -> price null, staff quote, no amount invented',
  v.valid && v.price_pkr === null && v.price_source === 'staff_quote_needed' &&
  !s.client_message.includes('Rs ') && s.client_message.includes('Staff will confirm the price') &&
  s.staff_tasks.some(t => t.type === 'price_quote'));
v = run('Validate Booking', { body: { ...base, menu: [] } });
check('empty menu -> no price guessed', v.price_pkr === null);
v = run('Validate Booking', { body: { ...base, menu: [{ service_id: 'haircut', stylist_level: 'senior', price_pkr: -5 }] } });
check('invalid menu price row ignored, staff quote instead', v.price_pkr === null);

// 2 deposit: flag only, staff decide, never auto-charged or demanded
v = run('Validate Booking', { body: { ...base, no_show_count: 2 } });
s = run('Booking Confirmation', v);
check('2 no-shows flag deposit for staff, nothing charged',
  v.deposit_flag === 'deposit_recommended' && v.deposit_charged === false &&
  s.deposit_charged === false &&
  s.staff_tasks.some(t => t.type === 'deposit_decision' && t.title.includes('never charges')));
check('deposit not demanded in client message', !/deposit/i.test(s.client_message));
v = run('Validate Booking', { body: { ...base, no_show_count: 1 } });
check('1 no-show, no deposit flag', v.deposit_flag === null);

// 3 held booking + STOP at intake + quiet-hours confirmation deferral
v = run('Validate Booking', { body: { phone: '123' } });
let r = run('Hold Booking', v);
check('invalid intake held with reasons and staff task, nothing guessed',
  !v.valid && v.errors.length >= 3 && r.status === 'NEEDS_DETAILS' &&
  r.staff_tasks.some(t => t.type === 'fix_details') && r.client_message === null);
v = run('Validate Booking', { body: { ...base, service_family: 'massage' } });
check('unknown service family rejected', !v.valid &&
  v.errors.some(e => e.includes('service family')));
v = run('Validate Booking', { body: { ...base, start_ms: now - H } });
check('past start time rejected', !v.valid && v.errors.some(e => e.includes('past')));
v = run('Validate Booking', { body: { ...base, message: 'STOP' } });
r = run('Hold Booking', v);
w = run('WhatsApp Send Held Booking', r);
check('STOP at intake opts out instantly, acknowledgement still queued',
  r.status === 'OPTED_OUT' && r.client_message.includes('unsubscribed') &&
  w.whatsapp.send_status === 'queued_for_whatsapp_api');
v = run('Validate Booking', { body: { ...base, local_hour: 23 } });
s = run('Booking Confirmation', v);
w = run('WhatsApp Send Booking', s);
check('quiet hours defer booking confirmation, nothing sent at night',
  s.status === 'BOOKED' && s.client_message === null && s.message_deferred === true &&
  w.whatsapp.send_status === 'not_sent');
v = run('Validate Booking', { body: { ...base, opted_out: true } });
s = run('Booking Confirmation', v);
check('opted-out client gets no proactive confirmation',
  s.client_message === null && s.defer_reason.includes('opted out'));

// 4 reminder due check: T-24h / T-2h windows, suppression, quiet, STOP
const appt = { appointment_id: 'SAL-1', client_name: 'Ayesha Khan',
  phone: '+923001234567', salon_name: 'Sample Salon', service_id: 'haircut',
  service_family: 'haircut', stylist_id: 'sana', stylist_level: 'senior', status: 'booked',
  start_ms: now + 20 * H, price_pkr: 3000 };
r = run('Reminder Due Check', { body: { appointment: appt, now_ms: now, local_hour: 12 } });
check('T-24h reminder due with menu price and reply keywords',
  r.status === 'REMINDER_DUE' && r.reminder_due === 'T-24h' &&
  r.client_message.includes('Ayesha') && r.client_message.includes('Rs 3,000') &&
  r.client_message.includes('CONFIRM') && r.client_message.includes('STOP'));
r = run('Reminder Due Check', { body: { appointment: { ...appt, start_ms: now + H, status: 'confirmed' }, now_ms: now, local_hour: 12 } });
check('T-2h reminder due inside 2 hours', r.status === 'REMINDER_DUE' &&
  r.reminder_due === 'T-2h' && r.client_message.includes('today'));
r = run('Reminder Due Check', { body: { appointment: { ...appt, reminded_24h: true }, now_ms: now, local_hour: 12 } });
check('already reminded T-24h not due again', r.status === 'REMINDER_NOT_DUE' && !r.client_message);
r = run('Reminder Due Check', { body: { appointment: { ...appt, start_ms: now + 50 * H }, now_ms: now, local_hour: 12 } });
check('outside reminder windows not due', r.status === 'REMINDER_NOT_DUE');
r = run('Reminder Due Check', { body: { appointment: { ...appt, status: 'cancelled' }, now_ms: now, local_hour: 12 } });
check('cancelled appointment gets no reminder', r.status === 'REMINDER_NOT_DUE');
r = run('Reminder Due Check', { body: { appointment: { ...appt, opted_out: true }, now_ms: now, local_hour: 12 } });
check('STOP suppresses reminder', r.status === 'REMINDER_SUPPRESSED' &&
  r.reason.includes('STOP') && !r.client_message);
r = run('Reminder Due Check', { body: { appointment: appt, now_ms: now, local_hour: 22 } });
w = run('WhatsApp Send Reminder', r);
check('quiet hours defer reminder, placeholder sends nothing',
  r.status === 'REMINDER_DEFERRED_QUIET_HOURS' && r.reminder_due === 'T-24h' &&
  w.whatsapp.send_status === 'not_sent');
r = run('Reminder Due Check', { body: { appointment: { ...appt, price_pkr: null }, now_ms: now, local_hour: 12 } });
check('reminder without menu price invents no amount',
  r.status === 'REMINDER_DUE' && !r.client_message.includes('Rs ') &&
  r.client_message.includes('Staff will confirm the price'));
r = run('Reminder Due Check', { body: { now_ms: now, local_hour: 12 } });
check('schedule tick with no appointment data is explicit, not a crash',
  r.status === 'NO_APPOINTMENT_DATA' && !r.client_message);

// 5 reply routing: confirm / cancel / reschedule / handoff / stop / unknown
const replyRun = (text, extra) => {
  const p = run('Parse Client Reply', { body: { appointment: appt, reply: text,
    now_ms: now, local_hour: 12, ...(extra || {}) } });
  const o = run('Offer Freed Slot to Waitlist', p);
  return run('Staff Task Handoff', o);
};
r = replyRun('AA JAUNGI');
check('Roman Urdu confirm routes to CONFIRMED, no staff task',
  r.route === 'confirm' && r.status === 'CONFIRMED' && r.staff_tasks.length === 0);
r = replyRun('RESCHEDULE');
check('reschedule raises staff task, no new time guessed',
  r.route === 'reschedule' && r.status === 'RESCHEDULE_REQUESTED' &&
  r.staff_handoff === true && r.staff_tasks.some(t => t.type === 'reschedule'));
r = replyRun('mujhe allergy ho gayi, shikayat hai');
check('allergy / complaint hands to staff urgently, no automated answer',
  r.route === 'handoff' && r.status === 'HANDOFF' && r.urgent === true &&
  r.staff_tasks.some(t => t.type === 'staff_handoff' && t.priority === 'urgent'));
r = replyRun('bridal party booking chahiye');
check('bridal party booking hands to staff', r.route === 'handoff' && r.staff_handoff === true);
r = replyRun('STOP');
w = run('WhatsApp Send Reply', r);
check('STOP opts out, acknowledgement queued, no staff task',
  r.route === 'stop' && r.status === 'OPTED_OUT' && r.opted_out === true &&
  w.whatsapp.send_status === 'queued_for_whatsapp_api' && r.staff_tasks.length === 0);
r = replyRun('hello there');
check('unclear reply clarified and tasked, nothing guessed',
  r.route === 'unknown' && r.status === 'CLARIFY' &&
  r.client_message.includes('CONFIRM') &&
  r.staff_tasks.some(t => t.type === 'clarify'));

// 6 freed slot: waitlist match order, exclusions, quiet deferral, no match
const waitlist = [
  { waitlist_id: 'W-2', client_name: 'Mahnoor', phone: '+923002222222', status: 'waiting',
    service_family: 'haircut', stylist_id: null, earliest_ms: now, latest_ms: now + D, joined_ms: now - H },
  { waitlist_id: 'W-1', client_name: 'Zainab', phone: '+923003333333', status: 'waiting',
    service_family: 'haircut', stylist_id: 'sana', earliest_ms: now, latest_ms: now + D, joined_ms: now - 2 * H },
  { waitlist_id: 'W-3', client_name: 'Fatima', phone: '+923004444444', status: 'waiting',
    service_family: 'facial', stylist_id: null, earliest_ms: now, latest_ms: now + D, joined_ms: now - 3 * H },
  { waitlist_id: 'W-4', client_name: 'Hira', phone: '+923005555555', status: 'waiting', opted_out: true,
    service_family: 'haircut', stylist_id: null, earliest_ms: now, latest_ms: now + D, joined_ms: now - 4 * H },
  { waitlist_id: 'W-5', client_name: 'Noor', phone: '+923006666666', status: 'waiting',
    service_family: 'haircut', stylist_id: 'other-stylist', earliest_ms: now, latest_ms: now + D, joined_ms: now - 5 * H },
];
r = replyRun('Nahi aa sakti', { waitlist });
check('cancel frees slot and offers matching waitlist in join order',
  r.route === 'cancel' && r.slot_status === 'open' &&
  r.status === 'SLOT_OFFERED_TO_WAITLIST' &&
  JSON.stringify(r.offered_client_ids) === JSON.stringify(['W-1', 'W-2']));
check('offers carry 30 minute window, YES claim and STOP wording',
  r.offers.length === 2 && r.offers[0].offer_expires_ms === now + 30 * 60000 &&
  r.offers[0].client_message.includes('YES within 30 minutes') &&
  r.offers[0].client_message.includes('STOP') &&
  r.offers[0].whatsapp_status === 'queued_for_whatsapp_api');
const pQuiet = run('Parse Client Reply', { body: { appointment: appt, reply: 'CANCEL',
  waitlist, now_ms: now, local_hour: 23 } });
r = run('Offer Freed Slot to Waitlist', pQuiet);
check('quiet hours defer waitlist offers, match still recorded',
  r.offers.length === 2 && r.offers.every(o => o.client_message === null &&
  o.whatsapp_status === 'deferred_quiet_hours'));
r = replyRun('CANCEL', { waitlist: [] });
check('cancel with no matching waitlist raises fill-slot staff task',
  r.offers.length === 0 && r.staff_tasks.some(t => t.type === 'fill_open_slot'));

// 7 claim: first YES locks, double claim / expired / not offered rejected
const openSlot = { appointment_id: 'SAL-1', service_family: 'haircut', stylist_id: 'sana',
  start_ms: now + 20 * H, status: 'open', offer_expires_ms: now + 30 * 60000 };
r = run('Claim Freed Slot', { body: { slot: openSlot, client_id: 'W-1', client_name: 'Zainab',
  phone: '+923003333333', salon_name: 'Sample Salon', offered_client_ids: ['W-1', 'W-2'],
  now_ms: now, local_hour: 12 } });
check('first claim locks the slot atomically',
  r.ok === true && r.status === 'SLOT_LOCKED' && r.slot.status === 'locked' &&
  r.locked_by === 'W-1' && r.lock_method.includes('atomic') &&
  r.client_message.includes('now booked for you'));
const lockedSlot = { ...openSlot, status: 'locked', locked_by: 'W-1' };
r = run('Claim Freed Slot', { body: { slot: lockedSlot, client_id: 'W-2',
  offered_client_ids: ['W-1', 'W-2'], now_ms: now, local_hour: 12 } });
check('second claim on locked slot rejected, no double booking',
  r.ok === false && r.reason === 'slot_locked' && r.status === 'CLAIM_REJECTED');
r = run('Claim Freed Slot', { body: { slot: { ...openSlot, offer_expires_ms: now - 1 },
  client_id: 'W-1', offered_client_ids: ['W-1'], now_ms: now, local_hour: 12 } });
check('expired offer claim rejected with re-offer staff task',
  r.ok === false && r.reason === 'offer_expired' &&
  r.staff_tasks.some(t => t.type === 're_offer_slot'));
r = run('Claim Freed Slot', { body: { slot: openSlot, client_id: 'W-9',
  offered_client_ids: ['W-1', 'W-2'], now_ms: now, local_hour: 12 } });
check('client not offered the slot cannot claim it',
  r.ok === false && r.reason === 'not_offered');
r = run('Claim Freed Slot', { body: { slot: openSlot, now_ms: now, local_hour: 12 } });
check('claim without client id rejected and tasked',
  r.ok === false && r.reason === 'client_id_missing' && r.staff_tasks.length === 1);

// 8 rebook intervals + win-back cap, STOP and quiet suppression
const nudge = (client, hour) => run('Check Rebook and Winback',
  { body: { client, menu: sampleMenu, now_ms: now, local_hour: hour === undefined ? 12 : hour } });
r = nudge({ client_id: 'C-1', client_name: 'Ayesha', phone: '+923001234567',
  salon_name: 'Sample Salon', service_id: 'haircut', service_family: 'haircut',
  stylist_level: 'senior', completed_ms: now - 23 * D, last_visit_ms: now - 23 * D,
  winback_touches: 0 });
check('haircut rebook due at day 23 (28 day interval, from day 23)',
  r.status === 'REBOOK_DUE' && r.interval_days === 28 &&
  r.client_message.includes('Rs 3,000') && r.client_message.includes('STOP'));
r = nudge({ service_family: 'haircut', completed_ms: now - 10 * D,
  last_visit_ms: now - 10 * D, winback_touches: 0 });
check('no nudge before rebook window', r.status === 'NO_NUDGE_DUE' && !r.client_message);
r = nudge({ service_family: 'beard', completed_ms: now - 9 * D,
  last_visit_ms: now - 9 * D, winback_touches: 0 });
check('beard rebook due at day 9 (14 day interval), no menu price invented',
  r.status === 'REBOOK_DUE' && r.interval_days === 14 &&
  !r.client_message.includes('Rs '));
r = nudge({ service_family: 'haircut', completed_ms: now - 23 * D, rebooked: true,
  last_visit_ms: now - 23 * D, winback_touches: 0 });
check('already rebooked client not nudged', r.status === 'NO_NUDGE_DUE');
r = nudge({ client_name: 'Mahnoor', salon_name: 'Sample Salon',
  service_family: 'colour', completed_ms: now - 65 * D, last_visit_ms: now - 65 * D,
  winback_touches: 0 });
check('win-back first touch at 65 days lapsed',
  r.status === 'WINBACK_DUE' && r.winback_touch === 1 &&
  r.winback_touches_after === 1 && !r.client_message.includes('Rs '));
r = nudge({ service_family: 'colour', completed_ms: now - 95 * D,
  last_visit_ms: now - 95 * D, winback_touches: 1 });
check('win-back second touch from 90 days', r.status === 'WINBACK_DUE' &&
  r.winback_touch === 2);
r = nudge({ service_family: 'colour', completed_ms: now - 120 * D,
  last_visit_ms: now - 120 * D, winback_touches: 2 });
check('win-back capped at 2 touches, never a third',
  r.status === 'NO_NUDGE_DUE' && r.reason.includes('max 2') && !r.client_message);
r = nudge({ service_family: 'haircut', completed_ms: now - 23 * D,
  last_visit_ms: now - 23 * D, winback_touches: 0, opted_out: true });
check('STOP suppresses rebook nudge', r.status === 'NUDGE_SUPPRESSED' && !r.client_message);
r = nudge({ service_family: 'haircut', completed_ms: now - 23 * D,
  last_visit_ms: now - 23 * D, winback_touches: 0 }, 8);
w = run('WhatsApp Send Rebook Winback', r);
check('quiet hours defer rebook nudge, placeholder sends nothing',
  r.status === 'NUDGE_DEFERRED_QUIET_HOURS' && w.whatsapp.send_status === 'not_sent');

// 9 whatsapp placeholder second guard
w = run('WhatsApp Send Reminder', { phone: '+923001234567', local_hour: 23,
  message_kind: 'proactive', client_message: 'hello' });
check('placeholder blocks proactive message in quiet hours',
  w.whatsapp.send_status === 'not_sent' && w.whatsapp.reason.includes('quiet'));
w = run('WhatsApp Send Reply', { phone: '+923001234567', local_hour: 12,
  message_kind: 'proactive', opted_out: true, client_message: 'hello' });
check('placeholder blocks proactive message after STOP',
  w.whatsapp.send_status === 'not_sent' && w.whatsapp.reason.includes('STOP'));

// 10 engine parity: embedded constants and parser match engine.js exactly
const anyCode = code('Validate Booking');
for (const [family, days] of Object.entries(engine.SERVICE_INTERVAL_DAYS)) {
  check('interval matches engine: ' + family,
    anyCode.includes(family + ': ' + days));
}
check('quiet hours match engine (21 to 09)',
  anyCode.includes('QUIET_START = 21') && anyCode.includes('QUIET_END = 9'));
for (const text of ['STOP', 'CONFIRM', 'AA JAUNGA', 'NAHI AA SAKTA', 'KAL',
                    'TIME CHANGE', 'allergy hai', 'dulhan booking', 'hello']) {
  const p = run('Parse Client Reply', { body: { appointment: appt, reply: text,
    now_ms: now, local_hour: 12 } });
  check('parse parity with engine: "' + text + '"', p.route === engine.parseReply(text));
}

// 11 workflow shape: nodes, triggers, connections integrity
const names = wf.nodes.map(n => n.name);
check('workflow name', wf.name === 'Salon Chair Recovery (Ahmer Ali)');
check('27 nodes, unique names and ids', wf.nodes.length === 27 &&
  new Set(names).size === 27 && new Set(wf.nodes.map(n => n.id)).size === 27);
check('webhook paths present', ['salon-booking', 'salon-reminder',
  'salon-client-reply', 'salon-claim', 'salon-rebook-winback'].every(p =>
  wf.nodes.some(n => n.webhookId === p)));
const crons = wf.nodes.filter(n => n.type === 'n8n-nodes-base.scheduleTrigger')
  .map(n => n.parameters.rule.interval[0].expression);
check('schedule triggers: reminders every 15 min, rebook/win-back daily 10:00',
  crons.includes('*/15 * * * *') && crons.includes('0 10 * * *'));
check('every code node carries jsCode', wf.nodes
  .filter(n => n.type === 'n8n-nodes-base.code')
  .every(n => typeof n.parameters.jsCode === 'string' && n.parameters.jsCode.length > 100));
const targets = [];
for (const [src, c] of Object.entries(wf.connections)) {
  check('connection source exists: ' + src, names.includes(src));
  for (const branch of c.main) for (const t of branch) targets.push(t.node);
}
check('every connection target exists', targets.every(t => names.includes(t)));
const triggers = wf.nodes.filter(n => /webhook|scheduleTrigger/.test(n.type)).map(n => n.name);
check('every non-trigger node has an incoming connection',
  names.filter(n => !triggers.includes(n)).every(n => targets.includes(n)));
check('valid booking branch splits to confirmation and hold',
  wf.connections['Valid Booking?'].main.length === 2 &&
  wf.connections['Valid Booking?'].main[0][0].node === 'Booking Confirmation' &&
  wf.connections['Valid Booking?'].main[1][0].node === 'Hold Booking');

// 12 banned word, purple, invented prices, credentials, deposit charging
const banned = 'de' + 'mo';
const purpleWord = 'pur' + 'ple';
const purpleHexes = ['#800080', '#8b00ff', '#9400d3', '#9932cc', '#a020f0',
  '#840faf', '#7c3aed', '#8b5cf6', '#a855f7', '#9333ea', '#6d28d9'];
const filesToScan = ['salon-chair-workflow.json', 'build_workflow.py', 'README.md'];
for (const f of filesToScan) {
  const p = path.join(__dirname, f);
  if (!fs.existsSync(p)) { check('file exists for scan: ' + f, false); continue; }
  const text = fs.readFileSync(p, 'utf8');
  check('no banned word in ' + f, !new RegExp('\\b' + banned + '\\b', 'i').test(text));
  check('no purple in ' + f, !text.toLowerCase().includes(purpleWord) &&
    !purpleHexes.some(h => text.toLowerCase().includes(h)));
  check('no invented rupee amount in ' + f, !/Rs\s*\d/.test(text));
}
const wfText = JSON.stringify(wf);
check('no credential fields anywhere in workflow',
  !/api[_-]?key|access[_-]?token|password|secret/i.test(wfText));
check('deposit never charged anywhere in workflow code',
  wfText.includes('deposit_charged') && !/deposit_charged":\s*true/.test(wfText) &&
  !/chargeDeposit|deposit_charged\s*=\s*true/i.test(wfText));
check('no hard-coded price_pkr number in workflow code',
  !/price_pkr:\s*\d/.test(wfText) && !/pricePkr:\s*\d/.test(wfText));

console.log(`\n${pass}/${pass + fail} passed`);
process.exit(fail ? 1 : 0);
