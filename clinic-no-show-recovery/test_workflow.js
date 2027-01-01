// Tests run the ACTUAL jsCode from clinic-workflow.json (not a copy).
const fs = require('fs'), path = require('path');
const wf = JSON.parse(fs.readFileSync(path.join(__dirname, 'clinic-workflow.json'), 'utf8'));
const code = name => wf.nodes.find(n => n.name === name).parameters.jsCode;
function run(name, json) {
  const $input = { first: () => ({ json }) };
  return new Function('$input', code(name))($input)[0].json;
}
let pass = 0, fail = 0;
const check = (label, cond) => { cond ? pass++ : fail++; console.log((cond ? 'PASS' : 'FAIL') + ' ' + label); };
const NOW = '2026-12-31T05:00:00.000Z'; // Wed
const base = { name:'Ayesha', phone:'0300-1234567', service:'scaling polishing',
  appointment_at:'2027-01-01T06:00:00.000Z', now:NOW }; // Thu 11:00 PKT-ish hour check uses server TZ hour=6 UTC -> outside sample hours in UTC!
// NOTE: hour check uses local time; tests use times valid in Asia/Karachi when TZ set.
process.env.TZ = 'Asia/Karachi';

// 1 normal low-risk booking -> BOOKED, 2 reminders, dedup keys carry date+id
let v = run('Validate + No-Show Risk', { body: { ...base } });
check('phone normalized +92', v.phone === '+923001234567' && v.phone_valid);
check('valid low risk', v.valid && v.risk_level === 'LOW');
let c = run('Confirmation + Reminder Plan', v);
check('booked + 2 reminders', c.status === 'BOOKED' && c.reminders.length === 2);
check('dedup key has id+date', c.reminders[0].dedup_key.includes(v.appointment_id) && c.reminders[0].dedup_key.includes('2027-01-01'));
check('two-way reply options in reminder', c.reminders[0].text.includes('Reply 1') && c.reminders[0].text.includes('HUMAN'));

// 2 high risk: 2 past no-shows + booked >5 days + new patient -> call task + extra reminder
v = run('Validate + No-Show Risk', { body: { ...base, appointment_at:'2027-01-08T06:00:00.000Z',
  past_no_shows:2, is_new_patient:true } });
check('high risk score', v.valid && v.risk_level === 'HIGH' && v.risk_score >= 50 && v.risk_reasons.length === 3);
c = run('Confirmation + Reminder Plan', v);
check('high risk needs confirmation call + extra reminder',
  c.status === 'BOOKED_NEEDS_CONFIRMATION_CALL' && c.reminders.length === 3 && c.staff_alert.includes('HIGH NO-SHOW RISK'));

// 3 invalid: past time, unknown service, bad phone
v = run('Validate + No-Show Risk', { body: { phone:'123', service:'pizza',
  appointment_at:'2026-12-01T06:00:00.000Z', now:NOW } });
let r = run('Ask For Missing Details', v);
check('invalid rejected with reasons', !v.valid && v.errors.length >= 3 && r.status === 'NEEDS_DETAILS');

// 4 STOP exact only
v = run('Validate + No-Show Risk', { body: { ...base, message:'STOP' } });
r = run('Ask For Missing Details', v);
check('STOP opt-out', v.opt_out && r.status === 'OPTED_OUT');

// 5 patient replies
const appt = { appointment_id:'APT-TEST1', name:'Ayesha', phone:'+923001234567',
  service:'scaling_polishing', appointment_at:'2027-01-01T06:00:00.000Z' };
const waitlist = [{ name:'Bilal', phone:'+923219999999', service:'scaling_polishing' },
                  { name:'Opted', phone:'+923210000000', service:'scaling_polishing', opt_out:true }];
let p = run('Handle Patient Reply', { body:{ appointment:appt, reply:'1', waitlist } });
check('reply 1 confirms', p.status === 'CONFIRMED_BY_PATIENT');
p = run('Handle Patient Reply', { body:{ appointment:appt, reply:'3', waitlist } });
check('cancel releases slot to waitlist match', p.status === 'CANCELLED_BY_PATIENT' && p.slot_released &&
  p.waitlist_offer && p.waitlist_offer.to_phone === '+923219999999' && p.waitlist_offer.offer_expires_minutes === 30);
p = run('Handle Patient Reply', { body:{ appointment:appt, reply:'2', waitlist:[] } });
check('reschedule releases, empty waitlist noted', p.status === 'RESCHEDULE_REQUESTED' && p.waitlist_offer === null);
p = run('Handle Patient Reply', { body:{ appointment:appt, reply:'I have severe pain and swelling', waitlist } });
check('medical -> urgent human handoff, no advice', p.status === 'STAFF_HANDOFF_URGENT' && p.urgent && p.staff_alert.includes('no automated medical advice'));
p = run('Handle Patient Reply', { body:{ appointment:appt, reply:'HUMAN', waitlist } });
check('HUMAN handoff', p.status === 'STAFF_HANDOFF');
p = run('Handle Patient Reply', { body:{ appointment:appt, reply:'ok thanks', waitlist } });
check('unclear reply clarified not guessed', p.status === 'CLARIFY');
p = run('Handle Patient Reply', { body:{ appointment:appt, reply:'STOP', waitlist } });
check('reply STOP opt-out', p.status === 'OPTED_OUT');

console.log(`\n${pass}/${pass+fail} passed`);
process.exit(fail ? 1 : 0);
