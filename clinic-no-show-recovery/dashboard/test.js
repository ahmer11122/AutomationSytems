'use strict';
/** Tests against a throwaway DB. Run: node test.js
 * Payload shapes copy the live workflow output (../live-evidence/). */
process.env.DB_PATH = require('node:path').join(__dirname, 'test.db');
const fs = require('node:fs');
for (const f of ['test.db', 'test.db-wal', 'test.db-shm'])
  try { fs.unlinkSync(require('node:path').join(__dirname, f)); } catch {}
const store = require('./db');
let pass = 0, fail = 0;
const ok = (name, cond) => { cond ? pass++ : fail++; console.log((cond ? 'PASS' : 'FAIL'), name); };
const throws = (name, fn) => { try { fn(); ok(name, false); } catch { ok(name, true); } };
const low = { appointment_id: 'T1', source: 'whatsapp', name: 'Ayesha', phone: '+923001234567',
  service: 'scaling_polishing', duration_minutes: 45, appointment_at: '2027-01-01T06:00:00.000Z',
  risk_score: 0, risk_level: 'LOW', risk_reasons: [], status: 'BOOKED',
  reminders: [{ type: 'two_way_48h', send_before_hours: 48, dedup_key: 'T1:48h:2027-01-01', text: 'Reply 1' },
              { type: 'morning_of', send_before_hours: 3, dedup_key: 'T1:dayof:2027-01-01', text: 'Reply 1' }],
  patient_confirmation: 'booked', staff_alert: '[NEW BOOKING] T1' };
const high = { ...low, appointment_id: 'T2', service: 'root_canal', duration_minutes: 60,
  appointment_at: '2027-01-08T06:00:00.000Z', risk_score: 80, risk_level: 'HIGH',
  risk_reasons: ['2 past no-shows', 'booked 8 days ahead', 'new patient'],
  status: 'BOOKED_NEEDS_CONFIRMATION_CALL',
  reminders: [{ type: 'extra_risk_check', send_before_hours: 72, dedup_key: 'T2:risk:2027-01-08', text: 'check' },
              ...low.reminders],
  staff_alert: '[HIGH NO-SHOW RISK 80] Call Ayesha' };

// intake
let a = store.upsertAppointment(low);
ok('BOOKED maps to booked + reminders kept', a.status === 'booked' && a.reminders.length === 2);
a = store.upsertAppointment(high);
ok('high-risk maps to needs_confirmation_call, flagged for call', a.status === 'needs_confirmation_call' &&
   a.needs_confirmation_call === true && a.risk_level === 'HIGH' && a.risk_reasons.length === 3);
a = store.upsertAppointment({ ...low, appointment_id: 'T3', status: 'NEEDS_DETAILS', service: '',
  appointment_at: null, reminders: [], errors: ['valid Pakistan mobile number missing'] });
ok('NEEDS_DETAILS kept with errors', a.status === 'needs_details' && a.errors.length === 1);
throws('unknown intake status rejected', () => store.upsertAppointment({ ...low, appointment_id: 'T4', status: 'WHATEVER' }));
throws('missing appointment_id rejected', () => store.upsertAppointment({ status: 'BOOKED' }));
store.upsertAppointment({ ...low, risk_score: 10, risk_level: 'MEDIUM' });
ok('intake re-post upserts, no duplicate', store.listAppointments().filter(x => x.appointment_id === 'T1').length === 1 &&
   store.getAppointment('T1').risk_score === 10);
ok('no fee fields invented', !('total' in store.getAppointment('T1')) && !('fee' in store.getAppointment('T1')));

// patient replies
a = store.applyReply('T1', { status: 'CONFIRMED_BY_PATIENT', reply: '1', staff_note: 'Patient confirmed T1.' });
ok('reply 1 confirms', a.status === 'confirmed' && a.workflow_status === 'CONFIRMED_BY_PATIENT');
a = store.applyReply('T2', { status: 'CANCELLED_BY_PATIENT', reply: '3', slot_released: true,
  waitlist_offer: { to_name: 'Bilal', to_phone: '+923219999999', service: 'root_canal',
    slot: '2027-01-08T06:00:00.000Z', offer_expires_minutes: 30, text: 'slot opened' },
  staff_note: 'Slot offered to waitlist patient Bilal (30 min expiry).',
  patient_reply: 'Your appointment is cancelled.' });
ok('cancel releases slot + waitlist offer recorded', a.status === 'cancelled' && a.slot_released &&
   a.waitlist_offer.to_phone === '+923219999999' && a.waitlist_offer.offer_expires_minutes === 30);
throws('reply to cancelled appointment refused', () =>
  store.applyReply('T2', { status: 'CONFIRMED_BY_PATIENT', reply: '1' }));
throws('unknown reply status rejected', () => store.applyReply('T1', { status: 'MAYBE' }));
ok('reply to unknown appointment returns null', store.applyReply('NOPE', { status: 'CLARIFY' }) === null);

store.upsertAppointment({ ...low, appointment_id: 'T5' });
a = store.applyReply('T5', { status: 'STAFF_HANDOFF_URGENT', urgent: true,
  reply: 'I have severe pain and swelling',
  patient_reply: 'We are connecting you to clinic staff right away.',
  staff_alert: '[URGENT HANDOFF] Ayesha wrote severe pain - no automated medical advice sent.' });
ok('medical reply -> urgent handoff flagged', a.status === 'urgent_handoff' && a.urgent === true);
a = store.setStatus('T5', 'confirmed');
ok('staff can confirm after urgent handoff, urgent cleared', a.status === 'confirmed' && a.urgent === false);

store.upsertAppointment({ ...low, appointment_id: 'T6' });
a = store.applyReply('T6', { status: 'RESCHEDULE_REQUESTED', reply: '2', slot_released: true,
  waitlist_offer: null, staff_note: 'Slot released, waitlist empty/no match - offer to walk-ins.' });
ok('reschedule recorded, empty waitlist stays null', a.status === 'rescheduled' && a.waitlist_offer === null);
store.upsertAppointment({ ...low, appointment_id: 'T7' });
a = store.applyReply('T7', { status: 'OPTED_OUT', reply: 'STOP' });
ok('STOP reply opts out', a.status === 'opted_out' && a.opt_out === true);
store.upsertAppointment({ ...low, appointment_id: 'T8' });
a = store.applyReply('T8', { status: 'CLARIFY', reply: 'ok thanks' });
ok('unclear reply -> clarify, not guessed', a.status === 'clarify');

// staff transitions + guards
a = store.setStatus('T1', 'checked_in'); ok('confirmed -> checked_in', a.status === 'checked_in');
a = store.setStatus('T1', 'completed'); ok('checked_in -> completed', a.status === 'completed');
throws('completed is final', () => store.setStatus('T1', 'cancelled'));
throws('cannot complete a cancelled appointment', () => store.setStatus('T2', 'completed'));
throws('needs_details cannot be confirmed', () => store.setStatus('T3', 'confirmed'));
throws('needs_details cannot check in', () => store.setStatus('T3', 'checked_in'));
store.upsertAppointment({ ...high, appointment_id: 'T9' });
throws('cannot complete before check-in', () => store.setStatus('T9', 'completed'));
a = store.setStatus('T9', 'no_show'); ok('needs_confirmation_call -> no_show recorded', a.status === 'no_show');
throws('no_show is final', () => store.setStatus('T9', 'confirmed'));
throws('unknown staff status rejected', () => store.setStatus('T8', 'preparing'));
ok('unknown appointment staff move returns null', store.setStatus('NOPE', 'confirmed') === null);
throws('intake re-post cannot resurrect cancelled', () => store.upsertAppointment({ ...high, appointment_id: 'T2' }));

// stats + audit
const s = store.stats();
ok('stats: booked/high-risk/confirmed counts', s.high_risk_needing_call === 0 && s.confirmed === 1 && s.booked === 0);
ok('stats: cancelled + waitlist offers', s.cancelled === 1 && s.waitlist_offers === 1);
ok('stats: no-shows + completed + total', s.no_shows === 1 && s.completed === 1 && s.total_appointments === 8);
ok('events audit trail written', store.listEvents(100).length >= 15 &&
   store.listEvents(100).some(e => e.event === 'patient_reply' && /waitlist_offer/.test(e.detail || '')));
// staff tasks auto-created from workflow output
ok('high-risk intake created confirmation-call task',
   store.listTasks().some(t => t.type === 'confirmation_call' && t.appointment_id === 'T2' && t.status === 'open'));
ok('urgent handoff created urgent task',
   store.listTasks().some(t => t.type === 'urgent_handoff' && t.appointment_id === 'T5' && t.priority === 'urgent'));
const task = store.listTasks().find(t => t.type === 'confirmation_call');
ok('task can be completed', store.completeTask(task.id).status === 'done');
throws('done task cannot be completed again', () => store.completeTask(task.id));
ok('unknown task returns null', store.completeTask(99999) === null);

// waitlist backfill: staff cancel offers slot, YES recovers it
const sana = store.addWaitlist({ name: 'Sana', phone: '+923007777777', service: 'filling' });
store.upsertAppointment({ ...low, appointment_id: 'T10', service: 'filling' });
store.setStatus('T10', 'cancelled');
let entry = store.getWaitlistEntry(sana.id);
ok('cancel offers released slot to waitlist with 30-min expiry',
   entry.status === 'offered' && entry.offered_slot === low.appointment_at &&
   Math.abs(new Date(entry.offer_expires_at) - Date.now() - 30 * 60000) < 60000);
const recovered = store.acceptWaitlistOffer(sana.id);
ok('accepting offer recovers slot as confirmed booking',
   recovered.appointment.status === 'confirmed' && recovered.appointment.recovered_from_waitlist === true &&
   recovered.waitlist.status === 'accepted');
throws('accepted offer cannot be accepted again', () => store.acceptWaitlistOffer(sana.id));
throws('waitlist needs name+phone', () => store.addWaitlist({ name: 'X' }));

// timed offer expiry passes slot to next waiting patient
const w1 = store.addWaitlist({ name: 'W1', phone: '+923010000001', service: 'checkup' });
const w2 = store.addWaitlist({ name: 'W2', phone: '+923010000002', service: 'checkup' });
store.upsertAppointment({ ...low, appointment_id: 'T11', service: 'checkup' });
store.setStatus('T11', 'cancelled');
ok('first waiting patient gets the offer', store.getWaitlistEntry(w1.id).status === 'offered');
const later = new Date(Date.now() + 31 * 60000);
const expired = store.expireOffers(later);
ok('stale offer expires and next patient is offered',
   expired.some(e => e.expired.id === w1.id && e.next_offer && e.next_offer.id === w2.id) &&
   store.getWaitlistEntry(w2.id).status === 'offered');
throws('expired offer cannot be accepted', () => store.acceptWaitlistOffer(w1.id, later));
ok('second patient can still recover the slot',
   store.acceptWaitlistOffer(w2.id, later).appointment.recovered_from_waitlist === true);

// extended stats from recorded data only
store.upsertAppointment({ ...low, appointment_id: 'T12',
  appointment_at: new Date().toISOString() });
const s2 = store.stats();
ok('stats: today + slots recovered', s2.today_appointments >= 1 && s2.slots_recovered === 2);
ok('stats: no-show rate from recorded outcomes (1 of 2)', s2.no_show_rate_percent === 50);
ok('stats: high-risk count excludes final states', s2.high_risk_count === 0);
ok('stats: open tasks + waitlist counts', s2.open_tasks >= 1 && s2.waitlist_waiting === 0);
console.log(`\n${pass}/${pass + fail} passed`);
process.exit(fail ? 1 : 0);
