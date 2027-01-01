// Tests run the ACTUAL jsCode from school-fee-workflow.json (not a copy).
// Sample amounts below are labelled Sample wherever shown to a parent; in
// live use every amount comes from the school payload.
const fs = require('fs'), path = require('path');
const wf = JSON.parse(fs.readFileSync(path.join(__dirname, 'school-fee-workflow.json'), 'utf8'));
const code = name => wf.nodes.find(n => n.name === name).parameters.jsCode;
function run(name, json) {
  const $input = { first: () => ({ json }) };
  return new Function('$input', code(name))($input)[0].json;
}
let pass = 0, fail = 0;
const check = (label, cond) => { cond ? pass++ : fail++; console.log((cond ? 'PASS' : 'FAIL') + ' ' + label); };
const dueSoon = new Date(Date.now() + 10 * 86400000).toISOString().slice(0, 10);
const base = { school_name: 'Sample City School', student_name: 'Sample Ahmed Raza',
  class_name: 'Class 6-A', parent_name: 'Muhammad Raza', parent_phone: '0300 1234567',
  fee_month: 'January 2027', due_date: dueSoon,
  fee_lines: [{ name: 'Tuition fee', amount_pkr: 6500 }, { name: 'Transport', amount_pkr: 2000 }],
  sibling_discount_pkr: 500, arrears_pkr: 3000,
  payment_options: { jazzcash: '0300-1234567', easypaisa: '0345-7654321', cash: true } };

// 1 voucher intake: PK phone, totals with discount + arrears, message
let v = run('Validate Voucher', { body: { ...base } });
check('03xx phone normalized to +92', v.phone === '+923001234567' && v.phone_valid);
check('subtotal 8500, total 11000 after discount + arrears', v.valid &&
  v.subtotal_pkr === 8500 && v.total_pkr === 11000 && v.balance_pkr === 11000);
check('arrears + value scored WARM or HOT', ['WARM', 'HOT'].includes(v.priority) &&
  v.priority_reasons.some(r => r.includes('arrears')));
let s = run('Send Voucher', v);
check('voucher sent, money not confirmed', s.status === 'VOUCHER_SENT' && s.money_confirmed === false);
check('message has breakdown, total, due date, options, replies',
  s.parent_reply.includes('Tuition fee: Rs 6,500') &&
  s.parent_reply.includes('Sibling discount: -Rs 500') &&
  s.parent_reply.includes('Previous balance carried forward: Rs 3,000') &&
  s.parent_reply.includes('Total payable: Rs 11,000') &&
  s.parent_reply.includes(dueSoon) && s.parent_reply.includes('JazzCash 0300-1234567') &&
  s.parent_reply.includes('Easypaisa') && s.parent_reply.includes('Cash at school office') &&
  s.parent_reply.includes('Reply 1 if paid') && !s.parent_reply.includes('Bank'));
v = run('Validate Voucher', { body: { ...base, parent_phone: '+92 345 7654321',
  sibling_discount_pkr: undefined, sibling_discount_percent: 10, arrears_pkr: 0 } });
check('+92 phone + percent discount 850', v.phone === '+923457654321' &&
  v.sibling_discount_pkr === 850 && v.total_pkr === 7650);
v = run('Validate Voucher', { body: { ...base, payment_options: undefined } });
s = run('Send Voucher', v);
check('no payment options configured -> none invented', v.valid &&
  !s.parent_reply.includes('Pay by') && !s.parent_reply.includes('JazzCash'));

// 2 missing amount / invalid intake -> held, never invented
v = run('Validate Voucher', { body: { ...base, fee_lines: [{ name: 'Tuition fee' }] } });
let r = run('Hold Voucher', v);
check('missing fee amount held with office alert', !v.valid && r.status === 'NEEDS_DETAILS' &&
  r.office_alert.includes('no amount was guessed') && r.money_confirmed === false);
v = run('Validate Voucher', { body: { parent_phone: '123', fee_lines: [] } });
check('invalid intake rejected with reasons', !v.valid && v.errors.length >= 4);
v = run('Validate Voucher', { body: { ...base, due_date: '2027-02-30' } });
check('impossible due date rejected', !v.valid && v.errors.some(e => e.includes('due date')));
v = run('Validate Voucher', { body: { ...base, late_fine_configured: true } });
check('fine switched on without amount held', !v.valid &&
  v.errors.some(e => e.includes('fine amount is missing')));
v = run('Validate Voucher', { body: { ...base, sibling_discount_pkr: 99999 } });
check('discount above subtotal rejected', !v.valid);
v = run('Validate Voucher', { body: { ...base, message: 'STOP' } });
r = run('Hold Voucher', v);
check('STOP opt-out on intake', v.opt_out && r.status === 'OPTED_OUT');

// 3 reminder ladder + suppression
const rec = { voucher_id: 'FEE-1', school_name: 'Sample City School',
  student_name: 'Sample Ahmed Raza', class_name: 'Class 6-A', phone: '+923001234567',
  balance_pkr: 11000, total_pkr: 11000, due_date: dueSoon, reminders_sent: [],
  payment_options: { jazzcash: '0300-1234567', cash: true } };
let m = run('Reminder Ladder', { body: { voucher: rec, step: 'D-3' } });
check('D-3 reminder sent with amount + options', m.status === 'REMINDER_SENT' &&
  m.step === 'd_minus_3' && m.parent_message.includes('Rs 11,000') &&
  m.parent_message.includes('JazzCash'));
m = run('Reminder Ladder', { body: { voucher: rec, step: 'due_day' } });
check('due-day reminder sent', m.status === 'REMINDER_SENT' && m.parent_message.includes('due today'));
m = run('Reminder Ladder', { body: { voucher: rec, step: 'd_plus_3' } });
check('D+3 reminder offers installment reply', m.status === 'REMINDER_SENT' &&
  m.parent_message.includes('installment'));
m = run('Reminder Ladder', { body: { voucher: rec, step: 'D+10' } });
check('D+10 reminder + office call task, no threat to child', m.status === 'REMINDER_SENT' &&
  !!m.office_call_task && !/expel|remove.*child|not allowed|sit outside/i.test(m.parent_message));
m = run('Reminder Ladder', { body: { voucher: { ...rec, balance_pkr: 0 }, step: 'd_plus_3' } });
check('reminder suppressed when paid', m.status === 'REMINDER_SUPPRESSED' && m.reason.includes('paid'));
m = run('Reminder Ladder', { body: { voucher: { ...rec, opted_out: true }, step: 'd_minus_3' } });
check('reminder suppressed when opted out', m.status === 'REMINDER_SUPPRESSED');
m = run('Reminder Ladder', { body: { voucher: { ...rec, reminders_sent: ['d_minus_3'] }, step: 'd_minus_3' } });
check('reminder step not sent twice', m.status === 'REMINDER_SUPPRESSED' &&
  m.reason.includes('already sent'));
m = run('Reminder Ladder', { body: { voucher: { ...rec, reminders_paused: true }, step: 'd_plus_10' } });
check('reminder suppressed while dispute paused', m.status === 'REMINDER_SUPPRESSED' &&
  m.reason.includes('paused'));
m = run('Reminder Ladder', { body: { voucher: { ...rec, balance_pkr: null, total_pkr: null }, step: 'due_day' } });
check('reminder held when amount missing', m.status === 'REMINDER_SUPPRESSED' && !!m.office_alert);
m = run('Reminder Ladder', { body: { voucher: rec, step: 'd_plus_30' } });
check('unknown reminder step suppressed', m.status === 'REMINDER_SUPPRESSED');

// 4 parent replies
let a = run('Handle Parent Reply', { body: { voucher: rec, reply: '1',
  claimed_amount_pkr: 11000, claimed_channel: 'JazzCash' } });
check('reply 1 paid claim -> verification, money NOT confirmed, no receipt',
  a.status === 'PAID_CLAIM_PENDING_VERIFICATION' && a.money_confirmed === false &&
  a.receipt_sent === false && a.office_alert.includes('VERIFY PAYMENT'));
a = run('Handle Parent Reply', { body: { voucher: rec, reply: 'I have paid via Easypaisa' } });
check('paid in words also only a claim', a.status === 'PAID_CLAIM_PENDING_VERIFICATION' &&
  a.money_confirmed === false);
a = run('Handle Parent Reply', { body: { voucher: rec, reply: '2' } });
check('reply 2 installment split 5500+5500 for office approval',
  a.status === 'INSTALLMENT_REQUESTED' && a.proposed_split_pkr.join(',') === '5500,5500' &&
  a.office_alert.includes('office approval'));
a = run('Handle Parent Reply', { body: { voucher: { ...rec, balance_pkr: 10001 }, reply: 'qist chahiye',
  proposed_installments: 3 } });
check('installment split sums to balance', a.status === 'INSTALLMENT_REQUESTED' &&
  a.proposed_split_pkr.reduce((x, y) => x + y, 0) === 10001);
a = run('Handle Parent Reply', { body: { voucher: rec, reply: '3' } });
check('reply 3 dispute pauses reminders, urgent', a.status === 'DISPUTE_PAUSED' &&
  a.reminders_paused === true && a.urgent === true);
a = run('Handle Parent Reply', { body: { voucher: rec, reply: 'Staff was rude to me' } });
check('complaint -> owner alert, reminders paused', a.status === 'OWNER_ALERT_COMPLAINT' &&
  a.urgent === true && a.reminders_paused === true);
a = run('Handle Parent Reply', { body: { voucher: rec, reply: 'HUMAN' } });
check('HUMAN handoff', a.status === 'OFFICE_HANDOFF');
a = run('Handle Parent Reply', { body: { voucher: rec, reply: 'STOP' } });
check('STOP opt-out', a.status === 'OPTED_OUT' && a.reminders_paused === true);
a = run('Handle Parent Reply', { body: { voucher: rec, reply: 'ok thanks' } });
check('unclear reply clarified, nothing guessed', a.status === 'CLARIFY' && a.money_confirmed === false);

// 5 payment recorded by office only
let p = run('Record Payment + Receipt', { body: { voucher: rec, amount_pkr: 11000,
  channel: 'jazzcash', recorded_by_office: false } });
check('non-office payment never confirms money', p.status === 'PAYMENT_NOT_RECORDED' &&
  p.money_confirmed === false && p.receipt_sent === false);
p = run('Record Payment + Receipt', { body: { voucher: rec, amount_pkr: 11000,
  channel: 'jazzcash', recorded_by_office: true } });
check('full payment -> paid in full + receipt', p.status === 'PAID_IN_FULL' &&
  p.money_confirmed === true && p.receipt_sent === true && p.balance_after_pkr === 0 &&
  p.parent_message.includes('paid in full') && p.parent_message.includes('JazzCash'));
p = run('Record Payment + Receipt', { body: { voucher: rec, amount_pkr: 4000,
  channel: 'cash', recorded_by_office: true } });
check('partial payment -> balance 7000 carries forward',
  p.status === 'PARTIAL_PAYMENT_RECORDED' && p.balance_after_pkr === 7000 &&
  p.arrears_carry_forward_pkr === 7000 && p.parent_message.includes('Balance left: Rs 7,000'));
const fineRec = { ...rec, late_fine_configured: true, late_fine_pkr: 500 };
p = run('Record Payment + Receipt', { body: { voucher: fineRec, amount_pkr: 11500,
  channel: 'bank', recorded_by_office: true } });
check('configured late fine included', p.status === 'PAID_IN_FULL' &&
  p.fine_applied_pkr === 500 && p.parent_message.includes('Late fine Rs 500'));
p = run('Record Payment + Receipt', { body: { voucher: fineRec, amount_pkr: 11000,
  channel: 'bank', recorded_by_office: true, fine_waived: true } });
check('office can waive the fine', p.status === 'PAID_IN_FULL' && p.fine_applied_pkr === 0 &&
  p.parent_message.includes('waived'));
p = run('Record Payment + Receipt', { body: { voucher: { ...rec, late_fine_pkr: 500 },
  amount_pkr: 11000, channel: 'cash', recorded_by_office: true } });
check('fine not applied when school did not configure it', p.fine_applied_pkr === 0);
p = run('Record Payment + Receipt', { body: { voucher: rec, amount_pkr: 12000,
  channel: 'easypaisa', recorded_by_office: true } });
check('overpayment becomes next-voucher credit', p.status === 'PAID_IN_FULL' &&
  p.credit_pkr === 1000 && p.parent_message.includes('adjusted'));
p = run('Record Payment + Receipt', { body: { voucher: rec, channel: 'cash',
  recorded_by_office: true } });
check('missing received amount held', p.status === 'PAYMENT_NOT_RECORDED' && p.receipt_sent === false);
p = run('Record Payment + Receipt', { body: { voucher: rec, amount_pkr: 11000,
  recorded_by_office: true } });
check('missing channel held for reconciliation', p.status === 'PAYMENT_NOT_RECORDED');
p = run('Record Payment + Receipt', { body: { voucher: { ...rec, opted_out: true },
  amount_pkr: 11000, channel: 'cash', recorded_by_office: true } });
check('opted-out parent: payment recorded, receipt message not sent',
  p.status === 'PAID_IN_FULL' && p.receipt_sent === false && p.parent_message === null);

// 6 workflow shape
check('webhook paths present', ['school-voucher', 'school-reminder',
  'school-parent-reply', 'school-payment'].every(path =>
  wf.nodes.some(n => n.webhookId === path)));

console.log(`\n${pass}/${pass + fail} passed`);
process.exit(fail ? 1 : 0);
