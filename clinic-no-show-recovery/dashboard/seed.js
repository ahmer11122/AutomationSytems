'use strict';
/** Sample seed — labelled Sample in the UI. Real appointments arrive from n8n.
 * Shapes mirror the live workflow output (see ../live-evidence/). No fees:
 * the clinic system has no fee fields. Usage: node seed.js [--reset] */
const store = require('./db');
if (process.argv.includes('--reset')) {
  store.db.exec('DELETE FROM events; DELETE FROM staff_tasks; DELETE FROM waitlist; DELETE FROM appointments;');
}
const day = n => { const d = new Date(Date.now() + n * 86400000); d.setUTCHours(6, 0, 0, 0); return d.toISOString(); };
const reminders = (id, at, extra) => [
  ...(extra ? [{ type: 'extra_risk_check', send_before_hours: 72,
    dedup_key: id + ':risk:' + at.slice(0, 10),
    text: 'Extra risk check — reply 1 to confirm, 2 to reschedule, 3 to cancel.' }] : []),
  { type: 'two_way_48h', send_before_hours: 48, dedup_key: id + ':48h:' + at.slice(0, 10),
    text: 'Reminder — reply 1 to confirm, 2 to reschedule, 3 to cancel. Need a person? Reply HUMAN.' },
  { type: 'morning_of', send_before_hours: 3, dedup_key: id + ':dayof:' + at.slice(0, 10),
    text: 'Today is your appointment — reply 1 if you are coming, 2 to reschedule.' },
];
const sample = [
  { appointment_id: 'APT-101', name: 'Ayesha', phone: '+923001234567', source: 'whatsapp',
    service: 'scaling_polishing', duration_minutes: 45, appointment_at: day(1),
    risk_score: 0, risk_level: 'LOW', risk_reasons: [], status: 'BOOKED', is_sample: 1,
    reminders: reminders('APT-101', day(1), false),
    patient_confirmation: 'Your scaling polishing appointment is booked. Reply 1 to confirm, 2 to reschedule, 3 to cancel.',
    staff_alert: '[NEW BOOKING] APT-101 scaling_polishing - risk LOW 0.' },
  { appointment_id: 'APT-102', name: 'Usman', phone: '+923211234567', source: 'whatsapp',
    service: 'root_canal', duration_minutes: 60, appointment_at: day(8),
    risk_score: 80, risk_level: 'HIGH',
    risk_reasons: ['2 past no-shows', 'booked 8 days ahead', 'new patient'],
    status: 'BOOKED_NEEDS_CONFIRMATION_CALL', is_sample: 1,
    reminders: reminders('APT-102', day(8), true),
    patient_confirmation: 'Your root canal appointment is booked. Reply 1 to confirm, 2 to reschedule, 3 to cancel.',
    staff_alert: '[HIGH NO-SHOW RISK 80] Call Usman +923211234567 to confirm APT-102. Reasons: 2 past no-shows, booked 8 days ahead, new patient.' },
  { appointment_id: 'APT-103', name: 'Fatima', phone: '+923331234567', source: 'whatsapp',
    service: 'filling', duration_minutes: 45, appointment_at: day(2),
    risk_score: 20, risk_level: 'MEDIUM', risk_reasons: ['1 past no-show'],
    status: 'BOOKED', is_sample: 1, reminders: reminders('APT-103', day(2), true),
    patient_confirmation: 'Your filling appointment is booked. Reply 1 to confirm, 2 to reschedule, 3 to cancel.',
    staff_alert: '[NEW BOOKING] APT-103 filling - risk MEDIUM 20.' },
  { appointment_id: 'APT-104', name: 'Patient', phone: '123', source: 'whatsapp',
    service: '', duration_minutes: null, appointment_at: null,
    risk_score: 0, risk_level: 'LOW', risk_reasons: [], status: 'NEEDS_DETAILS', is_sample: 1,
    reminders: [], errors: ['valid Pakistan mobile number missing', 'service not in clinic list: (blank)'],
    patient_reply: 'We could not book yet — please send your name, mobile number, service and preferred date/time.' },
  { appointment_id: 'APT-105', name: 'Hassan', phone: '+923451234567', source: 'whatsapp',
    service: 'checkup', duration_minutes: 30, appointment_at: day(1),
    risk_score: 0, risk_level: 'LOW', risk_reasons: [], status: 'BOOKED', is_sample: 1,
    reminders: reminders('APT-105', day(1), false),
    patient_confirmation: 'Your checkup appointment is booked. Reply 1 to confirm, 2 to reschedule, 3 to cancel.',
    staff_alert: '[NEW BOOKING] APT-105 checkup - risk LOW 0.' },
];
for (const a of sample) store.upsertAppointment(a);
// Show the reply path in sample data too: one patient-confirmed, one cancelled
// with the freed slot offered to the waitlist (sample people, labelled Sample).
store.applyReply('APT-103', { status: 'CONFIRMED_BY_PATIENT', reply: '1',
  patient_reply: 'Shukriya, your appointment is confirmed. Please arrive 10 minutes early.',
  staff_note: 'Patient confirmed APT-103.' });
store.applyReply('APT-105', { status: 'CANCELLED_BY_PATIENT', reply: '3', slot_released: true,
  waitlist_offer: { to_name: 'Bilal', to_phone: '+923219999999', service: 'checkup',
    slot: day(1), offer_expires_minutes: 30,
    text: 'A checkup slot just opened. Reply YES within 30 minutes to take it.' },
  staff_note: 'Slot offered to waitlist patient Bilal (30 min expiry).',
  patient_reply: 'Your appointment is cancelled. Message us to book again.',
  staff_alert: '[CANCELLED] APT-105 checkup slot released. Slot offered to waitlist patient Bilal (30 min expiry).' });
// Today + urgent handoff + recorded outcomes so every stat has real
// recorded sample data behind it — no-show rate is computed, never invented.
const extra = [
  { appointment_id: 'APT-106', name: 'Mahnoor', phone: '+923001111111', source: 'whatsapp',
    service: 'checkup', duration_minutes: 30, appointment_at: day(0),
    risk_score: 0, risk_level: 'LOW', risk_reasons: [], status: 'BOOKED', is_sample: 1,
    reminders: reminders('APT-106', day(0), false),
    staff_alert: '[NEW BOOKING] APT-106 checkup today - risk LOW 0.' },
  { appointment_id: 'APT-107', name: 'Imran', phone: '+923002222222', source: 'whatsapp',
    service: 'root_canal', duration_minutes: 60, appointment_at: day(0),
    risk_score: 35, risk_level: 'MEDIUM', risk_reasons: ['1 past no-show'], status: 'BOOKED', is_sample: 1,
    reminders: reminders('APT-107', day(0), false),
    staff_alert: '[NEW BOOKING] APT-107 root_canal today - risk MEDIUM 35.' },
  { appointment_id: 'APT-108', name: 'Zainab', phone: '+923003333333', source: 'whatsapp',
    service: 'filling', duration_minutes: 45, appointment_at: day(3),
    risk_score: 0, risk_level: 'LOW', risk_reasons: [], status: 'BOOKED', is_sample: 1,
    reminders: reminders('APT-108', day(3), false),
    staff_alert: '[NEW BOOKING] APT-108 filling - risk LOW 0.' },
  { appointment_id: 'APT-109', name: 'Ali Raza', phone: '+923004444444', source: 'whatsapp',
    service: 'scaling_polishing', duration_minutes: 45, appointment_at: day(-1),
    risk_score: 0, risk_level: 'LOW', risk_reasons: [], status: 'BOOKED', is_sample: 1, reminders: [] },
  { appointment_id: 'APT-110', name: 'Hira', phone: '+923005555555', source: 'whatsapp',
    service: 'checkup', duration_minutes: 30, appointment_at: day(-1),
    risk_score: 0, risk_level: 'LOW', risk_reasons: [], status: 'BOOKED', is_sample: 1, reminders: [] },
  { appointment_id: 'APT-111', name: 'Omar', phone: '+923006666666', source: 'whatsapp',
    service: 'filling', duration_minutes: 45, appointment_at: day(-2),
    risk_score: 55, risk_level: 'HIGH', risk_reasons: ['2 past no-shows'], status: 'BOOKED', is_sample: 1, reminders: [] },
];
for (const a of extra) store.upsertAppointment(a);
store.applyReply('APT-107', { status: 'STAFF_HANDOFF_URGENT', urgent: true,
  reply: 'I have severe pain and swelling',
  patient_reply: 'We are connecting you to clinic staff right away.',
  staff_alert: '[URGENT HANDOFF] Imran wrote severe pain - staff to respond now, no automated medical advice sent.' });
store.setStatus('APT-109', 'checked_in'); store.setStatus('APT-109', 'completed');
store.setStatus('APT-110', 'checked_in'); store.setStatus('APT-110', 'completed');
store.setStatus('APT-111', 'no_show');
// Waitlist: Bilal's timed offer gets accepted -> slot recovered;
// two more patients keep waiting, one gets the next released slot offered.
store.addWaitlist({ name: 'Sana', phone: '+923007777777', service: 'filling',
  preferred_window: 'evenings', is_sample: 1 });
store.addWaitlist({ name: 'Danish', phone: '+923008888888', service: 'checkup',
  preferred_window: 'any time', is_sample: 1 });
const bilal = store.listWaitlist().find(w => w.phone === '+923219999999' && w.status === 'offered');
if (bilal) store.acceptWaitlistOffer(bilal.id);
store.applyReply('APT-108', { status: 'CANCELLED_BY_PATIENT', reply: '3', slot_released: true,
  patient_reply: 'Your appointment is cancelled. Message us to book again.',
  staff_alert: '[CANCELLED] APT-108 filling slot released to waitlist.' });
console.log('Seeded', sample.length + extra.length, 'sample appointments + waitlist/tasks (labelled Sample).');
