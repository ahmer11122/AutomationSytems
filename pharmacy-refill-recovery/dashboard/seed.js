'use strict';
/** Sample seed — labelled Sample in the UI. Real patients arrive from n8n.
 * Sample amounts below are illustrative pharmacy-set figures for the seed
 * only; in live use every amount comes from the pharmacy payload, consent
 * is recorded in writing, and no medicine name is ever messaged.
 * Usage: node seed.js [--reset] */
const store = require('./db');
if (process.argv.includes('--reset')) {
  store.db.exec('DELETE FROM events; DELETE FROM pharmacy_tasks; DELETE FROM patients;');
}
const day = n => new Date(Date.now() + n * 86400000).toISOString().slice(0, 10);
const p = (id, extra) => ({
  enrolment_id: id, pharmacy_name: 'Sample City Pharmacy',
  status: 'ENROLLED', consent: true, is_sample: 1, ...extra });
const patients = [
  p('RX-101', { patient_first_name: 'Ayesha', phone: '+923001234567',
    course_days: 30, last_fill_date: day(-28), run_out_date: day(2),
    next_refill_date: day(2), refill_amount_pkr: 2450, preference: 'delivery',
    prescription_required: true, prescription_on_file: true,
    priority: 'WARM', priority_score: 50,
    priority_reasons: ['runs out in 2 day(s)', 'delivery preferred'],
    pharmacy_alert: '[WARM 50] Refill enrolment RX-101: Ayesha, runs out soon, prefers delivery (Sample).' }),
  p('RX-102', { patient_first_name: 'Fatima', phone: '+923457654321',
    course_days: 30, last_fill_date: day(-33), run_out_date: day(-3),
    next_refill_date: day(-3), preference: 'pickup',
    prescription_required: true, prescription_on_file: false,
    priority: 'HOT', priority_score: 80,
    priority_reasons: ['supply ran out 3 day(s) ago', 'prescription required, none on file'],
    pharmacy_alert: '[HOT 80] Refill enrolment RX-102: Fatima, supply lapsed, prescription needed (Sample).' }),
  p('RX-103', { patient_first_name: 'Ali', phone: '+923214567890',
    course_days: 90, last_fill_date: day(-86), run_out_date: day(4),
    next_refill_date: day(4), refill_amount_pkr: 6800, preference: 'pickup',
    priority: 'WARM', priority_score: 40, priority_reasons: ['runs out in 4 day(s)'] }),
  p('RX-104', { patient_first_name: 'Zainab', phone: '+923339876543',
    course_days: 30, last_fill_date: day(-10), run_out_date: day(20),
    next_refill_date: day(20), refill_amount_pkr: 1800, preference: 'delivery',
    prescription_required: true, prescription_on_file: true,
    priority: 'STANDARD', priority_score: 10, priority_reasons: ['delivery preferred'] }),
  p('RX-105', { patient_first_name: 'Usman', phone: '+923125554433',
    course_days: null, last_fill_date: day(-5), status: 'NEEDS_DETAILS',
    priority: 'STANDARD', priority_score: 0, priority_reasons: [],
    errors: ['course length in days missing or invalid - refill date cannot be worked out'],
    pharmacy_alert: '[ENROLMENT HELD] RX-105 not started: course length missing (Sample). Nothing was guessed.' }),
  p('RX-106', { patient_first_name: 'Hassan', phone: '+923017778899',
    course_days: 30, last_fill_date: day(-29), run_out_date: day(1),
    next_refill_date: day(1), preference: 'pickup',
    priority: 'WARM', priority_score: 40, priority_reasons: ['runs out in 1 day(s)'] }),
  p('RX-107', { patient_first_name: 'Maryam', phone: '+923219998877',
    course_days: 60, last_fill_date: day(-45), run_out_date: day(15),
    next_refill_date: day(15), refill_amount_pkr: 3200, preference: 'delivery',
    prescription_required: true, prescription_on_file: true,
    priority: 'STANDARD', priority_score: 10, priority_reasons: ['delivery preferred'] }),
];
for (const x of patients) store.upsertPatient(x);
// States across the pharmacy day: reminder sent, lapse call, prescription
// gate, clinical handoff, snooze, and a pharmacist-recorded dispense.
store.applyReminder('RX-101', { status: 'REMINDER_SENT', step: 'd_minus_4',
  patient_message: 'Refill reminder sent (Sample).' });
store.applyReminder('RX-102', { status: 'REMINDER_SENT', step: 'd_plus_3',
  pharmacy_call_task: 'Refill lapsed 3 days for Fatima: pharmacist to call and check the patient is well (Sample).',
  patient_message: 'Lapse reminder sent (Sample).' });
store.applyPatientReply('RX-102', { status: 'PRESCRIPTION_NEEDED',
  pharmacy_alert: '[PRESCRIPTION NEEDED] Fatima asked to reorder, but this refill needs a prescription and none is on file. Patient asked for a prescription photo or a visit. Nothing was dispensed (Sample).' });
store.applyPatientReply('RX-106', { status: 'PHARMACIST_HANDOFF',
  pharmacy_alert: '[PHARMACIST HANDOFF] Hassan asked a clinical question. Pharmacist to reply personally today. No advice was given by the system (Sample).' });
store.applyPatientReply('RX-103', { status: 'SNOOZED', snoozed_until: day(7),
  pharmacy_note: 'Ali snoozed refill reminders for 7 days (Sample).' });
store.applyDispense('RX-107', { status: 'DISPENSED_DELIVERY', dispensed: true,
  dispense_date: day(0), course_days: 60, fulfilment: 'delivery', amount_pkr: 3200,
  next_refill_date: day(60), run_out_date: day(60),
  patient_message: 'Refill out for delivery (Sample). Next refill due in 60 days.',
  pharmacy_note: 'Dispensed RX-107 (delivery), amount recorded Rs 3,200 (Sample).' });
console.log('seeded', store.listPatients().length, 'patients,',
  store.listDue().length, 'due,', store.listTasks().length, 'tasks');
