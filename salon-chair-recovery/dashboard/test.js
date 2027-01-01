'use strict';
/** Dashboard tests — run against a throwaway DB. node test.js */
process.env.DB_PATH = require('node:path').join(__dirname, 'test.db');
const fs = require('node:fs');
for (const f of ['test.db', 'test.db-shm', 'test.db-wal'])
  try { fs.unlinkSync(require('node:path').join(__dirname, f)); } catch {}
const store = require('./db');
let pass = 0, fail = 0;
function check(name, cond) { if (cond) pass++; else { fail++; console.log('FAIL', name); } }
const H = 3600000, now = Date.now();

store.upsertMenu({ service_id: 'haircut', stylist_level: 'senior', service_family: 'haircut', label: 'Haircut senior', price_pkr: 3000 });
store.upsertMenu({ service_id: 'haircut', stylist_level: 'standard', service_family: 'haircut', label: 'Haircut', price_pkr: 500 });
check('menu rows', store.menuRows().length === 2);

let a = store.upsertAppointment({ appointment_id: 'T-1', client_name: 'Ayesha', phone: '+923001',
  service_id: 'haircut', service_family: 'haircut', stylist_id: 'sana', stylist_level: 'senior', start_ms: now + 20 * H });
check('booked', a.status === 'booked');
check('menu price senior', a.price_pkr === 3000);
check('reminder T-24h due', a.reminder_due === 'T-24h');

a = store.upsertAppointment({ appointment_id: 'T-2', client_name: 'Zainab', phone: '+923002',
  service_id: 'colour', service_family: 'colour', stylist_id: 'sana', stylist_level: 'senior', start_ms: now + 50 * H });
check('missing menu price null, never invented', a.price_pkr === null);

a = store.upsertAppointment({ appointment_id: 'T-3', service_family: 'haircut' });
check('incomplete held', a.status === 'needs_details' && a.errors.length >= 2);
check('fix task raised', store.listTasks().some(t => t.ref_id === 'T-3' && t.type === 'fix_details'));

store.markReminder('T-1', 'T-24h');
check('reminder marked, no longer due', store.getAppt('T-1').reminder_due === null);

let out = store.applyReply('T-1', { text: 'AA JAUNGI' });
check('roman urdu confirm', out.reply === 'confirm' && out.appointment.status === 'confirmed');

store.addWaitlist({ waitlist_id: 'W-1', client_name: 'Mahnoor', phone: '+923003',
  service_family: 'haircut', earliest_ms: now, latest_ms: now + 48 * H, joined_ms: now - 2 * H });
store.addWaitlist({ waitlist_id: 'W-2', client_name: 'Hassan', phone: '+923004',
  service_family: 'beard', earliest_ms: now, latest_ms: now + 48 * H, joined_ms: now - H });
out = store.applyReply('T-1', { text: 'Nahi aa sakti' });
check('cancel frees slot', out.appointment.status === 'cancelled' && out.appointment.slot_status === 'open');
check('only matching waitlist offered', out.offers.length === 1 && out.offers[0] === 'W-1');
check('waitlist marked offered', store.listWaitlist().find(w => w.waitlist_id === 'W-1').status === 'offered');

let claim = store.claimSlot('T-1', 'W-2', now);
check('non-offered claim rejected', !claim.ok);
claim = store.claimSlot('T-1', 'W-1', now);
check('first YES locks slot', claim.ok && claim.appointment.slot_status === 'locked');
check('slot now booked by waitlist client', claim.appointment.client_name === 'Mahnoor' && claim.appointment.status === 'booked');
claim = store.claimSlot('T-1', 'W-1', now);
check('double claim blocked', !claim.ok);

out = store.markNoShow('T-2', now);
check('no-show recorded', out.appointment.status === 'no_show');
check('no-show slot offered to nobody matching colour', out.offers.length === 0);

store.upsertAppointment({ appointment_id: 'T-4', client_name: 'Bilal', phone: '+923005',
  service_id: 'haircut', service_family: 'haircut', stylist_id: 'ali', stylist_level: 'standard', start_ms: now + 3 * H });
out = store.applyReply('T-4', { text: 'mujhe allergy ho gayi' });
check('allergy handoff urgent task', out.appointment.status === 'handoff' &&
  store.listTasks().some(t => t.ref_id === 'T-4' && t.priority === 'urgent'));
out = store.applyReply('T-4', { text: 'STOP' });
check('stop opts out', out.appointment.status === 'opted_out');
const wl = store.addWaitlist({ waitlist_id: 'W-3', client_name: 'Bilal', phone: '+923005',
  service_family: 'haircut', earliest_ms: now, latest_ms: now + 48 * H });
check('opted-out client not waitlisted as waiting', wl.status === 'opted_out');

store.upsertAppointment({ appointment_id: 'T-5', client_name: 'Usman', phone: '+923006',
  service_id: 'haircut', service_family: 'haircut', stylist_id: 'ali', stylist_level: 'standard', start_ms: now + 4 * H });
out = store.applyReply('T-5', { text: 'KAL' });
check('reschedule task', out.appointment.status === 'reschedule_requested' &&
  store.listTasks().some(t => t.ref_id === 'T-5' && t.type === 'reschedule'));
out = store.applyReply('T-5', { text: 'hello bhai' });
check('unknown reply clarify, nothing guessed', out.reply === 'unknown' &&
  store.listTasks().some(t => t.ref_id === 'T-5' && t.type === 'clarify'));

a = store.completeAppointment('T-5', now);
check('completed', a.status === 'completed');
check('completion event has rebook timing', store.listEvents().some(e => e.ref_id === 'T-5' && /rebook nudge due in 23 days/.test(e.detail || '')));

// repeat no-show deposit flag
store.upsertAppointment({ appointment_id: 'T-6', client_name: 'Repeat', phone: '+923007',
  service_id: 'haircut', service_family: 'haircut', stylist_id: 'ali', stylist_level: 'standard', start_ms: now + 6 * H });
store.markNoShow('T-6', now);
store.upsertAppointment({ appointment_id: 'T-7', client_name: 'Repeat', phone: '+923007',
  service_id: 'haircut', service_family: 'haircut', stylist_id: 'ali', stylist_level: 'standard', start_ms: now + 30 * H });
store.markNoShow('T-7', now);
a = store.upsertAppointment({ appointment_id: 'T-8', client_name: 'Repeat', phone: '+923007',
  service_id: 'haircut', service_family: 'haircut', stylist_id: 'ali', stylist_level: 'standard', start_ms: now + 54 * H });
check('deposit flag after 2 no-shows, staff decide', a.deposit_flag === 'deposit_recommended' &&
  store.listTasks().some(t => t.ref_id === 'T-8' && t.type === 'deposit_decision'));

const s = store.stats(now);
check('stats recovered slot', s.recovered_slots === 1);
check('stats waiting counts offered/waiting only', s.waiting === 1);
check('stats open tasks', s.open_tasks > 0);
check('events logged', store.listEvents().length > 10);
check('activity slot recovered event', store.listEvents().some(e => e.event === 'slot_recovered'));

const t = store.listTasks().find(x => x.status === 'open');
check('complete task', store.completeTask(t.id).status === 'done');
check('complete missing task null', store.completeTask(999999) === null);
check('reply missing appointment null', store.applyReply('NOPE', { text: 'YES' }) === null);

console.log(`Salon dashboard tests: ${pass}/${pass + fail} pass`);
process.exit(fail ? 1 : 0);
