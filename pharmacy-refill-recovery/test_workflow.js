// Tests run the ACTUAL jsCode from pharmacy-refill-workflow.json (not a copy).
// Sample amounts below are labelled Sample wherever shown; in live use every
// amount comes from the pharmacy payload, and no medicine name ever appears.
const fs = require('fs'), path = require('path');
const wf = JSON.parse(fs.readFileSync(path.join(__dirname, 'pharmacy-refill-workflow.json'), 'utf8'));
const code = name => wf.nodes.find(n => n.name === name).parameters.jsCode;
function run(name, json) {
  const $input = { first: () => ({ json }) };
  return new Function('$input', code(name))($input)[0].json;
}
let pass = 0, fail = 0;
const check = (label, cond) => { cond ? pass++ : fail++; console.log((cond ? 'PASS' : 'FAIL') + ' ' + label); };
const day = n => new Date(Date.now() + n * 86400000).toISOString().slice(0, 10);
const base = { pharmacy_name: 'Sample City Pharmacy', patient_first_name: 'Ayesha',
  patient_phone: '0300 1234567', course_days: 30, last_fill_date: day(-26),
  consent: true, refill_amount_pkr: 2450, preference: 'delivery',
  prescription_required: true, prescription_on_file: true };

// 1 enrolment: PK phone, run-out from course length, welcome copy rules
let v = run('Validate Enrolment', { body: { ...base } });
check('03xx phone normalized to +92', v.phone === '+923001234567' && v.phone_valid);
check('run-out = last fill + 30 days (4 days away)', v.valid && v.run_out_date === day(4) &&
  v.next_refill_date === day(4));
check('run-out soon + delivery scored WARM or HOT', ['WARM', 'HOT'].includes(v.priority) &&
  v.priority_reasons.some(r => r.includes('runs out')));
let s = run('Send Welcome', v);
check('enrolled, no medical advice flag', s.status === 'ENROLLED' && s.medical_advice_given === false);
check('welcome: first name, pharmacy, run-out, amount, replies, STOP',
  s.patient_reply.includes('Assalamualaikum Ayesha') &&
  s.patient_reply.includes('Sample City Pharmacy') &&
  s.patient_reply.includes(day(4)) && s.patient_reply.includes('Rs 2,450') &&
  s.patient_reply.includes('Reply 1 to reorder for pickup') &&
  s.patient_reply.includes('STOP to opt out'));
v = run('Validate Enrolment', { body: { ...base, patient_phone: '+92 345 7654321',
  patient_first_name: 'Fatima Noor', refill_amount_pkr: undefined } });
s = run('Send Welcome', v);
check('+92 phone; full name reduced to first name only',
  v.phone === '+923457654321' && v.patient_first_name === 'Fatima' &&
  s.patient_reply.includes('Assalamualaikum Fatima') && !s.patient_reply.includes('Noor'));
check('no pharmacy amount -> no amount invented in welcome',
  v.valid && !s.patient_reply.includes('Rs '));

// 2 blocked enrolment: consent, course, phone, amount, preference, STOP
v = run('Validate Enrolment', { body: { ...base, consent: false } });
let r = run('Hold Enrolment', v);
check('consent=false blocks enrolment, pharmacy task, patient not messaged',
  !v.valid && r.status === 'NEEDS_DETAILS' && r.patient_reply === null &&
  r.pharmacy_alert.includes('ENROLMENT HELD') && r.pharmacy_alert.includes('consent'));
v = run('Validate Enrolment', { body: { ...base, course_days: undefined } });
r = run('Hold Enrolment', v);
check('missing course days held, run-out not guessed',
  !v.valid && v.run_out_date === null && r.status === 'NEEDS_DETAILS' &&
  r.pharmacy_alert.includes('course length'));
check('consent given + held -> short holding message only',
  typeof r.patient_reply === 'string' && r.patient_reply.includes('setting up'));
v = run('Validate Enrolment', { body: { patient_phone: '123' } });
check('invalid intake rejected with reasons', !v.valid && v.errors.length >= 4);
v = run('Validate Enrolment', { body: { ...base, last_fill_date: '2027-02-30' } });
check('impossible last fill date rejected', !v.valid && v.errors.some(e => e.includes('last fill')));
v = run('Validate Enrolment', { body: { ...base, refill_amount_pkr: -50 } });
check('invalid refill amount rejected', !v.valid && v.errors.some(e => e.includes('amount')));
v = run('Validate Enrolment', { body: { ...base, preference: 'courier' } });
check('invalid preference rejected', !v.valid && v.errors.some(e => e.includes('preference')));
v = run('Validate Enrolment', { body: { ...base, message: 'STOP' } });
r = run('Hold Enrolment', v);
check('STOP at intake opts out instantly', r.status === 'OPTED_OUT' &&
  r.patient_reply.includes('unsubscribed'));
v = run('Validate Enrolment', { body: { ...base, prescription_on_file: false } });
check('prescription required, none on file scores HOT with reason',
  v.priority === 'HOT' && v.priority_reasons.some(x => x.includes('prescription')));

// 3 reminder ladder D-4 / D-1 / run-out / D+3 + suppression rules
const ref = { enrolment_id: 'RX-1', patient_first_name: 'Ayesha',
  pharmacy_name: 'Sample City Pharmacy', phone: '+923001234567',
  course_days: 30, run_out_date: day(4), next_refill_date: day(4),
  consent: true, refill_amount_pkr: 2450, preference: 'delivery',
  prescription_required: true, prescription_on_file: true, reminders_sent: [] };
r = run('Reminder Ladder', { body: { patient: ref, step: 'D-4' } });
check('D-4 reminder sent with run-out, amount, replies, STOP',
  r.status === 'REMINDER_SENT' && r.step === 'd_minus_4' &&
  r.patient_message.includes('Ayesha') && r.patient_message.includes(day(4)) &&
  r.patient_message.includes('Rs 2,450') && r.patient_message.includes('STOP'));
r = run('Reminder Ladder', { body: { patient: { ...ref, refill_amount_pkr: null }, step: 'd_minus_1' } });
check('D-1 reminder, no amount when pharmacy set none',
  r.status === 'REMINDER_SENT' && r.step === 'd_minus_1' &&
  r.patient_message.includes('tomorrow') && !r.patient_message.includes('Rs '));
r = run('Reminder Ladder', { body: { patient: ref, step: 'run_out_day' } });
check('run-out day reminder sent', r.status === 'REMINDER_SENT' &&
  r.step === 'run_out_day' && r.patient_message.includes('runs out today'));
r = run('Reminder Ladder', { body: { patient: ref, step: 'D+3' } });
check('D+3 lapse reminder + pharmacist call task',
  r.status === 'REMINDER_SENT' && r.step === 'd_plus_3' &&
  typeof r.pharmacy_call_task === 'string' && r.pharmacy_call_task.includes('call'));
const suppressed = (label, patient, step, reasonPart) => {
  const x = run('Reminder Ladder', { body: { patient, step: step || 'D-4' } });
  check(label, x.status === 'REMINDER_SUPPRESSED' && x.reason.includes(reasonPart) &&
    !x.patient_message);
};
suppressed('reminder suppressed when refilled', { ...ref, refilled: true }, 'D-4', 'already dispensed');
suppressed('reminder suppressed when opted out', { ...ref, opted_out: true }, 'D-4', 'opted out');
suppressed('reminder suppressed without consent', { ...ref, consent: false }, 'D-4', 'consent');
suppressed('reminder suppressed when step already sent',
  { ...ref, reminders_sent: ['d_minus_4'] }, 'D-4', 'already sent');
suppressed('reminder suppressed when paused', { ...ref, reminders_paused: true }, 'D-4', 'paused');
suppressed('reminder suppressed while snoozed', { ...ref, snoozed_until: day(7) }, 'D-4', 'snoozed');
suppressed('reminder suppressed when run-out missing', { ...ref, run_out_date: null, next_refill_date: null }, 'D-4', 'run-out date missing');
suppressed('unknown reminder step suppressed', ref, 'D-9', 'unknown reminder step');

// 4 patient replies: reorder, prescription gate, snooze, HUMAN, STOP, clarify
r = run('Handle Patient Reply', { body: { patient: ref, reply: '1' } });
check('reply 1 reorder pickup, pharmacy task, not auto-dispensed',
  r.status === 'REORDER_PICKUP' && r.fulfilment === 'pickup' &&
  r.dispense_ready === false && r.pharmacy_alert.includes('REORDER PICKUP') &&
  r.patient_reply.includes('ready to collect'));
r = run('Handle Patient Reply', { body: { patient: ref, reply: '2' } });
check('reply 2 reorder delivery with pharmacy amount',
  r.status === 'REORDER_DELIVERY' && r.fulfilment === 'delivery' &&
  r.patient_reply.includes('Rs 2,450') && r.patient_reply.includes('out for delivery'));
r = run('Handle Patient Reply', { body: { patient: { ...ref, prescription_on_file: false }, reply: '2' } });
check('prescription-required without prescription on file: photo/visit, never dispensed',
  r.status === 'PRESCRIPTION_NEEDED' && r.dispense_ready === false &&
  r.patient_reply.includes('photo of your prescription') &&
  r.pharmacy_alert.includes('Nothing was dispensed'));
r = run('Handle Patient Reply', { body: { patient: ref, reply: '3', today: day(0) } });
check('reply 3 snoozes 7 days by default',
  r.status === 'SNOOZED' && r.snooze_days === 7 && r.snoozed_until === day(7));
r = run('Handle Patient Reply', { body: { patient: ref, reply: 'not now', snooze_days: 3, today: day(0) } });
check('snooze length honoured when given', r.status === 'SNOOZED' && r.snoozed_until === day(3));
r = run('Handle Patient Reply', { body: { patient: ref, reply: 'HUMAN' } });
check('HUMAN hands to pharmacist', r.status === 'HUMAN_HANDOFF' &&
  r.pharmacy_alert.includes('HANDOFF'));
r = run('Handle Patient Reply', { body: { patient: ref, reply: 'STOP' } });
check('STOP opts out and pauses reminders', r.status === 'OPTED_OUT' && r.reminders_paused === true);
r = run('Handle Patient Reply', { body: { patient: ref, reply: 'ok thanks' } });
check('unclear reply clarified, nothing guessed', r.status === 'CLARIFY' &&
  r.patient_reply.includes('Reply 1'));

// 5 clinical questions: pharmacist handoff, NO medical advice ever
for (const q of ['I feel dizzy, should I reduce my dose?',
                 'Can I take this while pregnant?',
                 'How many tablets should I take in a day?',
                 'I have a rash and vomiting since yesterday',
                 'Is it safe to stop taking it for a week?']) {
  r = run('Handle Patient Reply', { body: { patient: ref, reply: q } });
  check('clinical question handed to pharmacist: "' + q.slice(0, 32) + '..."',
    r.status === 'PHARMACIST_HANDOFF' && r.urgent === true &&
    r.medical_advice_given === false &&
    r.pharmacy_alert.includes('No advice was given') &&
    !/\b(take|reduce|increase|stop|continue)\b.*\b(tablet|dose|mg)\b/i.test(r.patient_reply) &&
    r.patient_reply.includes('pharmacist will reply'));
}
r = run('Handle Patient Reply', { body: { patient: ref, reply: 'You charged wrong, this is a complaint' } });
check('complaint urgent + reminders paused', r.status === 'COMPLAINT' &&
  r.urgent === true && r.reminders_paused === true);

// 6 dispense: pharmacist only, next refill reset, amount pharmacy-only
r = run('Record Dispense', { body: { patient: ref, amount_pkr: 2450,
  fulfilment: 'delivery', recorded_by_pharmacist: true, dispense_date: day(0) } });
check('delivery dispense resets next refill to +30 days',
  r.status === 'DISPENSED_DELIVERY' && r.dispensed === true &&
  r.next_refill_date === day(30) && r.run_out_date === day(30) &&
  r.reminders_sent.length === 0);
check('out-for-delivery message with amount + next refill + STOP',
  r.patient_message.includes('out for delivery') &&
  r.patient_message.includes('Rs 2,450') && r.patient_message.includes(day(30)) &&
  r.patient_message.includes('STOP'));
r = run('Record Dispense', { body: { patient: ref, fulfilment: 'pickup',
  recorded_by_pharmacist: true, dispense_date: day(0) } });
check('pickup dispense, no amount recorded -> none in message',
  r.status === 'DISPENSED_PICKUP' && r.amount_pkr === null &&
  r.patient_message.includes('ready for pickup') && !r.patient_message.includes('Rs '));
r = run('Record Dispense', { body: { patient: ref, amount_pkr: 2450, fulfilment: 'delivery' } });
check('dispense not recorded by pharmacist held', r.status === 'DISPENSE_HELD' &&
  r.dispensed === false && !r.patient_message);
r = run('Record Dispense', { body: { patient: { ...ref, course_days: null },
  recorded_by_pharmacist: true } });
check('dispense without course length held', r.status === 'DISPENSE_HELD' &&
  r.pharmacy_alert.includes('course length'));
r = run('Record Dispense', { body: { patient: { ...ref, prescription_on_file: false },
  recorded_by_pharmacist: true } });
check('dispense blocked without prescription on file', r.status === 'DISPENSE_HELD' &&
  r.pharmacy_alert.includes('prescription'));
r = run('Record Dispense', { body: { patient: { ...ref, prescription_on_file: false },
  recorded_by_pharmacist: true, prescription_verified: true, dispense_date: day(0) } });
check('prescription verified at counter allows dispense',
  r.dispensed === true && r.next_refill_date === day(30));
r = run('Record Dispense', { body: { patient: { ...ref, opted_out: true },
  recorded_by_pharmacist: true, dispense_date: day(0) } });
check('opted-out patient: dispense recorded, message not sent',
  r.dispensed === true && r.message_sent === false && r.patient_message === null);

// 7 workflow shape
check('webhook paths present', ['pharmacy-enrol', 'pharmacy-reminder',
  'pharmacy-patient-reply', 'pharmacy-dispense'].every(p =>
  wf.nodes.some(n => n.webhookId === p)));
check('no medicine-name field anywhere in workflow code',
  !/medicine_name|drug_name|condition_name/.test(JSON.stringify(wf)));

console.log(`\n${pass}/${pass + fail} passed`);
process.exit(fail ? 1 : 0);
