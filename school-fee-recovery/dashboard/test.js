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
const vou = (id, extra = {}) => ({
  voucher_id: id, student_name: 'Test Student', class_name: 'Class 6-A',
  parent_name: 'Test Parent', school_name: 'Sample City School',
  phone: '+923001234567', fee_month: 'January 2027', due_date: day(5),
  fee_lines: [{ name: 'Tuition fee', amount_pkr: 6500 }, { name: 'Transport', amount_pkr: 2000 }],
  subtotal_pkr: 8500, sibling_discount_pkr: 500, arrears_pkr: 3000,
  total_pkr: 11000, balance_pkr: 11000,
  payment_options: [{ type: 'jazzcash', label: 'JazzCash', detail: '0300-1234567' }],
  priority: 'HOT', priority_score: 80, priority_reasons: ['arrears carried Rs 3,000'],
  status: 'VOUCHER_SENT', is_sample: 1, ...extra });

// Intake
const v1 = store.upsertVoucher(vou('FEE-T1'));
check('voucher sent stored', v1.status === 'voucher_sent' && v1.balance_pkr === 11000);
check('hot arrears voucher raises watch task',
  store.listTasks().some(t => t.type === 'watch_arrears' && t.status === 'open'));
throws('unknown intake status rejected', () => store.upsertVoucher(vou('FEE-TX', { status: 'WHATEVER' })));
throws('missing voucher_id rejected', () => store.upsertVoucher({ status: 'VOUCHER_SENT' }));
const held = store.upsertVoucher(vou('FEE-T2', { status: 'NEEDS_DETAILS',
  errors: ['school amount missing for: Tuition fee'] }));
check('held voucher stored with errors', held.status === 'needs_details' && held.errors.length === 1);
check('held voucher raises fix task', store.listTasks().some(t => t.type === 'fix_voucher'));

// Reminder ladder bookkeeping + guards
const r1 = store.applyReminder('FEE-T1', { status: 'REMINDER_SENT', step: 'd_minus_3' });
check('reminder step recorded', r1.reminders_sent.includes('d_minus_3'));
throws('same reminder step refused twice',
  () => store.applyReminder('FEE-T1', { status: 'REMINDER_SENT', step: 'd_minus_3' }));
throws('unknown reminder step refused',
  () => store.applyReminder('FEE-T1', { status: 'REMINDER_SENT', step: 'd_plus_30' }));
throws('unknown reminder status rejected',
  () => store.applyReminder('FEE-T1', { status: 'SPAM', step: 'due_day' }));
check('reminder for missing voucher returns null',
  store.applyReminder('FEE-NOPE', { status: 'REMINDER_SENT', step: 'due_day' }) === null);
const sup = store.applyReminder('FEE-T1', { status: 'REMINDER_SUPPRESSED', step: 'due_day', reason: 'test' });
check('suppressed reminder logged, step not marked sent', !sup.reminders_sent.includes('due_day'));
store.applyReminder('FEE-T1', { status: 'REMINDER_SENT', step: 'd_plus_10',
  office_call_task: 'Call the parent.' });
check('D+10 raises urgent office call task', store.listTasks().some(t =>
  t.type === 'overdue_call' && t.priority === 'urgent' && t.status === 'open'));

// Parent replies: paid claim never moves the balance
const claim = store.applyParentReply('FEE-T1', { status: 'PAID_CLAIM_PENDING_VERIFICATION',
  office_alert: '[VERIFY PAYMENT] test' });
check('paid claim pending, balance unchanged, money not confirmed',
  claim.status === 'paid_claim_pending' && claim.balance_pkr === 11000 &&
  claim.money_confirmed === false);
check('verification task raised', store.listTasks().some(t => t.type === 'verify_payment'));
throws('unknown parent reply status rejected',
  () => store.applyParentReply('FEE-T1', { status: 'MAYBE' }));
check('parent reply for missing voucher returns null',
  store.applyParentReply('FEE-NOPE', { status: 'CLARIFY' }) === null);
store.upsertVoucher(vou('FEE-T3', { due_date: day(-6), priority: 'WARM' }));
const dispute = store.applyParentReply('FEE-T3', { status: 'DISPUTE_PAUSED',
  office_alert: '[AMOUNT DISPUTE] test' });
check('dispute pauses reminders', dispute.status === 'dispute_paused' && dispute.reminders_paused === true);
check('urgent dispute task raised', store.listTasks().some(t =>
  t.type === 'amount_dispute' && t.priority === 'urgent'));
throws('reminder refused while dispute paused',
  () => store.applyReminder('FEE-T3', { status: 'REMINDER_SENT', step: 'd_plus_3' }));
store.upsertVoucher(vou('FEE-T4'));
store.applyParentReply('FEE-T4', { status: 'INSTALLMENT_REQUESTED', office_alert: '[INSTALLMENT] test' });
check('installment task raised', store.listTasks().some(t => t.type === 'installment_review'));
store.upsertVoucher(vou('FEE-T5'));
store.applyParentReply('FEE-T5', { status: 'OWNER_ALERT_COMPLAINT', office_alert: '[COMPLAINT] test' });
check('complaint urgent task + reminders paused',
  store.listTasks().some(t => t.type === 'complaint' && t.priority === 'urgent') &&
  store.getVoucher('FEE-T5').reminders_paused === true);
store.upsertVoucher(vou('FEE-T6'));
const clar = store.applyParentReply('FEE-T6', { status: 'CLARIFY' });
check('clarify keeps voucher open', clar.status === 'clarify' && clar.balance_pkr === 11000);

// Office payment: only confirmed money moves the balance
const notRec = store.applyPayment('FEE-T1', { status: 'PAYMENT_NOT_RECORDED',
  office_alert: '[PAYMENT HELD] test' });
check('payment not recorded changes nothing, raises task',
  notRec.balance_pkr === 11000 && store.listTasks().some(t => t.type === 'payment_held'));
throws('unconfirmed payment refused', () => store.applyPayment('FEE-T1',
  { status: 'PAID_IN_FULL', money_confirmed: false, amount_pkr: 11000, balance_after_pkr: 0 }));
throws('unknown payment status rejected', () => store.applyPayment('FEE-T1', { status: 'FREE' }));
const partial = store.applyPayment('FEE-T1', { status: 'PARTIAL_PAYMENT_RECORDED',
  money_confirmed: true, amount_pkr: 5000, channel: 'Cash at school office',
  receipt_id: 'RCPT-T1', balance_after_pkr: 6000, arrears_carry_forward_pkr: 6000 });
check('partial payment stored with arrears carry-forward',
  partial.status === 'partial_payment' && partial.balance_pkr === 6000 &&
  partial.paid_pkr === 5000 && partial.arrears_carry_forward_pkr === 6000 &&
  partial.money_confirmed === true);
const full = store.applyPayment('FEE-T1', { status: 'PAID_IN_FULL', money_confirmed: true,
  amount_pkr: 6000, channel: 'JazzCash', receipt_id: 'RCPT-T2',
  balance_after_pkr: 0, arrears_carry_forward_pkr: 0 });
check('second payment completes voucher, paid total accumulates',
  full.status === 'paid_in_full' && full.paid_pkr === 11000 && full.balance_pkr === 0);
throws('double payment after paid in full refused', () => store.applyPayment('FEE-T1',
  { status: 'PAID_IN_FULL', money_confirmed: true, amount_pkr: 100, balance_after_pkr: 0 }));
throws('reminder refused after paid in full',
  () => store.applyReminder('FEE-T1', { status: 'REMINDER_SENT', step: 'due_day' }));
throws('intake re-post after paid in full refused', () => store.upsertVoucher(vou('FEE-T1')));

// Overdue list + opt-out
check('overdue list has dispute voucher 6 days overdue',
  store.listOverdue().some(v => v.voucher_id === 'FEE-T3' && v.days_overdue === 6));
check('paid voucher not overdue', !store.listOverdue().some(v => v.voucher_id === 'FEE-T1'));
store.upsertVoucher(vou('FEE-T7', { due_date: day(-3) }));
store.applyParentReply('FEE-T7', { status: 'OPTED_OUT' });
check('opt-out stored and excluded from overdue',
  store.getVoucher('FEE-T7').opted_out === true &&
  !store.listOverdue().some(v => v.voucher_id === 'FEE-T7'));
throws('reminder refused for opted-out parent',
  () => store.applyReminder('FEE-T7', { status: 'REMINDER_SENT', step: 'd_plus_3' }));

// Tasks + stats + events
const task = store.listTasks().find(t => t.status === 'open');
store.completeTask(task.id);
check('task completed', store.listTasks().find(t => t.id === task.id).status === 'done');
throws('double task completion refused', () => store.completeTask(task.id));
const s = store.stats();
check('stats collected', s.collected_pkr === 11000);
check('stats paid in full count', s.paid_in_full === 1);
check('stats overdue value', s.overdue_pkr >= 11000 && s.overdue_count >= 1);
check('stats reminders sent counted', s.reminders_sent === 2);
check('stats collection rate sane', s.collection_rate_percent > 0 && s.collection_rate_percent < 100);
check('events logged', store.listEvents().length > 10);
check('sample flag preserved', store.getVoucher('FEE-T1').is_sample === true);

console.log(`\n${passed} passed, ${failed} failed`);
process.exit(failed ? 1 : 0);
