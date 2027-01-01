'use strict';
/** Dashboard tests — run against a throwaway DB. Usage: node test.js */
process.env.DB_PATH = require('node:path').join(__dirname, 'test.db');
const fs = require('node:fs');
for (const suffix of ['', '-wal', '-shm']) {
  try { fs.unlinkSync(process.env.DB_PATH + suffix); } catch {}
}
const store = require('./db');
let passed = 0, failed = 0;
function check(name, cond) {
  if (cond) { passed++; console.log('PASS', name); }
  else { failed++; console.log('FAIL', name); }
}
function throws(name, fn) {
  try { fn(); check(name, false); } catch { check(name, true); }
}
const day = n => new Date(Date.now() + n * 86400000).toISOString().slice(0, 10);
const pat = (id, extra = {}) => ({
  enrolment_id: id, patient_first_name: 'Ayesha',
  pharmacy_name: 'Sample City Pharmacy', phone: '+923001234567',
  course_days: 30, last_fill_date: day(-26), run_out_date: day(4),
  next_refill_date: day(4), consent: true, refill_amount_pkr: 2450,
  preference: 'delivery', prescription_required: true,
  prescription_on_file: true, priority: 'WARM', priority_score: 50,
  priority_reasons: ['runs out in 4 day(s)'], status: 'ENROLLED',
  is_sample: 1, ...extra });

// Enrolment
const v1 = store.upsertPatient(pat('RX-T1'));
check('enrolled patient stored with run-out date',
  v1.status === 'enrolled' && v1.next_refill_date === day(4) && v1.consent === true);
check('due within 4 days flagged', v1.is_due === true && v1.days_to_run_out === 4);
throws('unknown enrolment status rejected', () => store.upsertPatient(pat('RX-TX', { status: 'WHATEVER' })));
throws('missing enrolment_id rejected', () => store.upsertPatient({ status: 'ENROLLED' }));
const held = store.upsertPatient(pat('RX-T2', { status: 'NEEDS_DETAILS', course_days: null,
  run_out_date: null, next_refill_date: null,
  errors: ['course length in days missing'] }));
check('held enrolment stored with errors', held.status === 'needs_details' && held.errors.length === 1);
check('held enrolment raises fix task', store.listTasks().some(t => t.type === 'fix_enrolment'));
const hot = store.upsertPatient(pat('RX-T3', { priority: 'HOT', priority_score: 80,
  run_out_date: day(-3), next_refill_date: day(-3), prescription_on_file: false }));
check('hot lapsed patient raises watch task',
  store.listTasks().some(t => t.type === 'watch_refill' && t.ref_id === 'RX-T3'));
check('lapsed flagged with negative days', hot.is_lapsed === true && hot.days_to_run_out === -3);

// Reminder bookkeeping + guards
const r1 = store.applyReminder('RX-T1', { status: 'REMINDER_SENT', step: 'd_minus_4' });
check('reminder step recorded', r1.reminders_sent.includes('d_minus_4'));
throws('same reminder step refused twice',
  () => store.applyReminder('RX-T1', { status: 'REMINDER_SENT', step: 'd_minus_4' }));
throws('unknown reminder step refused',
  () => store.applyReminder('RX-T1', { status: 'REMINDER_SENT', step: 'd_minus_9' }));
throws('unknown reminder status rejected',
  () => store.applyReminder('RX-T1', { status: 'SPAM', step: 'd_minus_1' }));
check('reminder for missing patient returns null',
  store.applyReminder('RX-NOPE', { status: 'REMINDER_SENT', step: 'd_minus_1' }) === null);
const sup = store.applyReminder('RX-T1', { status: 'REMINDER_SUPPRESSED', step: 'd_minus_1', reason: 'test' });
check('suppressed reminder logged, step not marked sent', !sup.reminders_sent.includes('d_minus_1'));
store.applyReminder('RX-T3', { status: 'REMINDER_SENT', step: 'd_plus_3',
  pharmacy_call_task: 'Call the patient.' });
check('D+3 lapse raises urgent call task', store.listTasks().some(t =>
  t.type === 'lapse_call' && t.priority === 'urgent' && t.status === 'open'));
store.upsertPatient(pat('RX-T4', { consent: false }));
throws('reminder refused without consent',
  () => store.applyReminder('RX-T4', { status: 'REMINDER_SENT', step: 'd_minus_4' }));
check('no-consent patient excluded from due list',
  !store.listDue().some(v => v.enrolment_id === 'RX-T4'));

// Patient replies: reorder never moves the refill date
const reorder = store.applyPatientReply('RX-T1', { status: 'REORDER_DELIVERY',
  pharmacy_alert: '[REORDER DELIVERY] test' });
check('reorder delivery stored, refill date unchanged',
  reorder.status === 'reorder_delivery' && reorder.next_refill_date === day(4));
check('prepare refill task raised', store.listTasks().some(t => t.type === 'prepare_refill'));
throws('unknown patient reply status rejected',
  () => store.applyPatientReply('RX-T1', { status: 'MAYBE' }));
check('reply for missing patient returns null',
  store.applyPatientReply('RX-NOPE', { status: 'CLARIFY' }) === null);
const rx = store.applyPatientReply('RX-T3', { status: 'PRESCRIPTION_NEEDED',
  pharmacy_alert: '[PRESCRIPTION NEEDED] test' });
check('prescription needed stored', rx.status === 'prescription_needed');
check('prescription task raised', store.listTasks().some(t => t.type === 'prescription_needed'));
store.upsertPatient(pat('RX-T5'));
const handoff = store.applyPatientReply('RX-T5', { status: 'PHARMACIST_HANDOFF',
  pharmacy_alert: '[PHARMACIST HANDOFF] test' });
check('clinical handoff stored', handoff.status === 'pharmacist_handoff');
check('urgent handoff task raised', store.listTasks().some(t =>
  t.type === 'pharmacist_handoff' && t.priority === 'urgent'));
store.upsertPatient(pat('RX-T6'));
store.applyPatientReply('RX-T6', { status: 'COMPLAINT', pharmacy_alert: '[COMPLAINT] test' });
check('complaint urgent task + reminders paused',
  store.listTasks().some(t => t.type === 'complaint' && t.priority === 'urgent') &&
  store.getPatient('RX-T6').reminders_paused === true);
throws('reminder refused while complaint paused',
  () => store.applyReminder('RX-T6', { status: 'REMINDER_SENT', step: 'd_minus_1' }));
store.upsertPatient(pat('RX-T7'));
const snoozed = store.applyPatientReply('RX-T7', { status: 'SNOOZED', snoozed_until: day(7) });
check('snooze stored and excluded from due list',
  snoozed.status === 'snoozed' && snoozed.snoozed_until === day(7) &&
  !store.listDue().some(v => v.enrolment_id === 'RX-T7'));
store.upsertPatient(pat('RX-T8'));
const human = store.applyPatientReply('RX-T8', { status: 'HUMAN_HANDOFF',
  pharmacy_alert: '[HANDOFF] test' });
check('human handoff task raised', human.status === 'human_handoff' &&
  store.listTasks().some(t => t.type === 'handoff'));

// Dispense: only pharmacist-recorded dispenses move the date
const heldDisp = store.applyDispense('RX-T1', { status: 'DISPENSE_HELD',
  pharmacy_alert: '[DISPENSE HELD] test' });
check('held dispense changes nothing, raises task',
  heldDisp.next_refill_date === day(4) && heldDisp.dispense_count === 0 &&
  store.listTasks().some(t => t.type === 'dispense_held'));
throws('unrecorded dispense refused', () => store.applyDispense('RX-T1',
  { status: 'DISPENSED_DELIVERY', dispensed: false, next_refill_date: day(30) }));
throws('unknown dispense status rejected', () => store.applyDispense('RX-T1', { status: 'FREE' }));
throws('dispense without next refill date refused', () => store.applyDispense('RX-T1',
  { status: 'DISPENSED_DELIVERY', dispensed: true }));
check('dispense for missing patient returns null',
  store.applyDispense('RX-NOPE', { status: 'DISPENSED_PICKUP', dispensed: true, next_refill_date: day(30) }) === null);
const disp = store.applyDispense('RX-T1', { status: 'DISPENSED_DELIVERY', dispensed: true,
  dispense_date: day(0), course_days: 30, fulfilment: 'delivery', amount_pkr: 2450,
  next_refill_date: day(30), run_out_date: day(30) });
check('dispense resets next refill, clears reminder steps',
  disp.status === 'refilled' && disp.next_refill_date === day(30) &&
  disp.reminders_sent.length === 0 && disp.dispense_count === 1 &&
  disp.last_dispense_amount_pkr === 2450 && disp.dispensed_value_pkr === 2450);
check('refilled patient no longer due', !store.listDue().some(v => v.enrolment_id === 'RX-T1'));
const disp2 = store.applyDispense('RX-T1', { status: 'DISPENSED_PICKUP', dispensed: true,
  dispense_date: day(30), course_days: 30, fulfilment: 'pickup', amount_pkr: null,
  next_refill_date: day(60), run_out_date: day(60) });
check('second dispense accumulates count, no amount invented',
  disp2.dispense_count === 2 && disp2.dispensed_value_pkr === 2450 &&
  disp2.last_dispense_amount_pkr === null);

// Due list + opt-out
check('due list has lapsed patient first',
  store.listDue().length > 0 && store.listDue()[0].enrolment_id === 'RX-T3');
store.upsertPatient(pat('RX-T9', { run_out_date: day(1), next_refill_date: day(1) }));
store.applyPatientReply('RX-T9', { status: 'OPTED_OUT' });
check('opt-out stored and excluded from due list',
  store.getPatient('RX-T9').opted_out === true &&
  !store.listDue().some(v => v.enrolment_id === 'RX-T9'));
throws('reminder refused for opted-out patient',
  () => store.applyReminder('RX-T9', { status: 'REMINDER_SENT', step: 'd_minus_1' }));

// Re-enrolment resets the cycle
store.upsertPatient(pat('RX-T3', { run_out_date: day(25), next_refill_date: day(25),
  prescription_on_file: true, priority: 'STANDARD', priority_score: 0 }));
const re = store.getPatient('RX-T3');
check('re-enrolment resets status, steps and date',
  re.status === 'enrolled' && re.reminders_sent.length === 0 &&
  re.next_refill_date === day(25));

// Tasks + stats + events
const task = store.listTasks().find(t => t.status === 'open');
store.completeTask(task.id);
check('task completed', store.listTasks().find(t => t.id === task.id).status === 'done');
throws('double task completion refused', () => store.completeTask(task.id));
const s = store.stats();
check('stats refills dispensed', s.refills_dispensed === 2);
check('stats dispensed value pharmacy-recorded only', s.dispensed_value_pkr === 2450);
check('stats held enrolments', s.held_enrolments === 1);
check('stats pharmacist handoffs', s.pharmacist_handoffs === 1);
check('stats reminders sent counted (cleared on dispense + re-enrolment)', s.reminders_sent === 0);
check('stats open tasks sane', s.open_tasks > 0 && s.urgent_tasks >= 1);
check('events logged', store.listEvents().length > 10);
check('sample flag preserved', store.getPatient('RX-T1').is_sample === true);

console.log(`\n${passed} passed, ${failed} failed`);
process.exit(failed ? 1 : 0);
