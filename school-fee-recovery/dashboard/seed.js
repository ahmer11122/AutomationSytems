'use strict';
/** Sample seed — labelled Sample in the UI. Real vouchers arrive from n8n.
 * Sample amounts below are illustrative school-set figures for the seed
 * only; in live use every amount comes from the school payload and a
 * missing amount holds the voucher. Usage: node seed.js [--reset] */
const store = require('./db');
if (process.argv.includes('--reset')) {
  store.db.exec('DELETE FROM events; DELETE FROM office_tasks; DELETE FROM vouchers;');
}
const day = n => new Date(Date.now() + n * 86400000).toISOString().slice(0, 10);
const month = new Date().toLocaleString('en-US', { month: 'long', year: 'numeric' });
const opts = [
  { type: 'jazzcash', label: 'JazzCash', detail: '0300-1234567' },
  { type: 'easypaisa', label: 'Easypaisa', detail: '0345-7654321' },
  { type: 'cash', label: 'Cash at school office', detail: '' },
];
const v = (id, extra) => ({
  voucher_id: id, school_name: 'Sample City School', fee_month: month,
  payment_options: opts, status: 'VOUCHER_SENT', is_sample: 1, ...extra });
const vouchers = [
  v('FEE-101', { student_name: 'Ahmed Raza', class_name: 'Class 6-A',
    parent_name: 'Muhammad Raza', phone: '+923001234567', due_date: day(4),
    fee_lines: [{ name: 'Tuition fee', amount_pkr: 6500 }, { name: 'Transport', amount_pkr: 2000 }],
    subtotal_pkr: 8500, sibling_discount_pkr: 500, arrears_pkr: 3000,
    total_pkr: 11000, balance_pkr: 11000, priority: 'HOT', priority_score: 80,
    priority_reasons: ['arrears carried Rs 3,000', 'voucher Rs 11,000'],
    office_alert: '[HOT 80] Voucher FEE-101 sent: Ahmed Raza (Class 6-A), total Rs 11,000 with arrears Rs 3,000.' }),
  v('FEE-102', { student_name: 'Fatima Noor', class_name: 'Class 4-B',
    parent_name: 'Shazia Noor', phone: '+923457654321', due_date: day(-6),
    fee_lines: [{ name: 'Tuition fee', amount_pkr: 5500 }],
    subtotal_pkr: 5500, total_pkr: 5500, balance_pkr: 5500,
    priority: 'WARM', priority_score: 50, priority_reasons: ['voucher Rs 5,500'] }),
  v('FEE-103', { student_name: 'Ali Hassan', class_name: 'Class 8-A',
    parent_name: 'Hassan Javed', phone: '+923214567890', due_date: day(-12),
    fee_lines: [{ name: 'Tuition fee', amount_pkr: 7500 }, { name: 'Exam fee', amount_pkr: 1000 }],
    subtotal_pkr: 8500, arrears_pkr: 4000, total_pkr: 12500, balance_pkr: 12500,
    late_fine_configured: true, late_fine_pkr: 500,
    priority: 'HOT', priority_score: 90,
    priority_reasons: ['arrears carried Rs 4,000', 'voucher Rs 12,500'] }),
  v('FEE-104', { student_name: 'Ayesha Khan', class_name: 'Class 2-C',
    parent_name: 'Imran Khan', phone: '+923339876543', due_date: day(2),
    fee_lines: [{ name: 'Tuition fee', amount_pkr: 4500 }],
    subtotal_pkr: 4500, total_pkr: 4500, balance_pkr: 4500,
    priority: 'STANDARD', priority_score: 30, priority_reasons: [] }),
  v('FEE-105', { student_name: 'Usman Tariq', class_name: 'Class 9-B',
    parent_name: 'Tariq Mehmood', phone: '+923125554433', due_date: day(5),
    fee_lines: [{ name: 'Tuition fee', amount_pkr: null }],
    subtotal_pkr: 0, total_pkr: 0, balance_pkr: 0, status: 'NEEDS_DETAILS',
    priority: 'STANDARD', priority_score: 0, priority_reasons: [],
    errors: ['school amount missing for: Tuition fee'],
    office_alert: '[VOUCHER HELD] FEE-105 not sent: school amount missing for: Tuition fee. Fix and resend - no amount was guessed.' }),
  v('FEE-106', { student_name: 'Zainab Ali', class_name: 'Class 5-A',
    parent_name: 'Ali Nawaz', phone: '+923017778899', due_date: day(-2),
    fee_lines: [{ name: 'Tuition fee', amount_pkr: 6000 }],
    subtotal_pkr: 6000, total_pkr: 6000, balance_pkr: 6000,
    priority: 'WARM', priority_score: 45, priority_reasons: ['voucher Rs 6,000'] }),
];
for (const x of vouchers) store.upsertVoucher(x);
// States across the office's day: reminder sent, paid claim to verify,
// installment request, dispute paused, partial and full office payments.
store.applyReminder('FEE-102', { status: 'REMINDER_SENT', step: 'd_plus_3',
  parent_message: 'Fee reminder sent (Sample).' });
store.applyReminder('FEE-103', { status: 'REMINDER_SENT', step: 'd_plus_10',
  office_call_task: 'Fee 10 days overdue for Ali Hassan (Class 8-A): office to call the parent (Sample).',
  parent_message: 'Fee reminder sent (Sample).' });
store.applyParentReply('FEE-104', { status: 'PAID_CLAIM_PENDING_VERIFICATION',
  office_alert: '[VERIFY PAYMENT] Parent of Ayesha Khan says fee is paid via JazzCash (Sample). Receipt goes out only after office verification.' });
store.applyParentReply('FEE-106', { status: 'INSTALLMENT_REQUESTED',
  office_alert: '[INSTALLMENT REQUEST] Parent of Zainab Ali asked for time (Sample). Proposed split for office approval: Rs 3,000 + Rs 3,000.' });
store.applyParentReply('FEE-102', { status: 'DISPUTE_PAUSED',
  office_alert: '[AMOUNT DISPUTE] Parent of Fatima Noor says the amount is wrong (Sample). Reminders paused.' });
store.applyPayment('FEE-101', { status: 'PARTIAL_PAYMENT_RECORDED', money_confirmed: true,
  amount_pkr: 5000, channel: 'Cash at school office', receipt_id: 'RCPT-SAMPLE-1',
  balance_after_pkr: 6000, arrears_carry_forward_pkr: 6000,
  parent_message: 'Receipt RCPT-SAMPLE-1 (Sample): Rs 5,000 received, balance left Rs 6,000.' });
store.applyPayment('FEE-103', { status: 'PAID_IN_FULL', money_confirmed: true,
  amount_pkr: 13000, channel: 'Bank transfer', receipt_id: 'RCPT-SAMPLE-2',
  balance_after_pkr: 0, arrears_carry_forward_pkr: 0, fine_applied_pkr: 500,
  parent_message: 'Receipt RCPT-SAMPLE-2 (Sample): Rs 13,000 received including late fine Rs 500. Fee is paid in full.' });
console.log('seeded', store.listVouchers().length, 'vouchers,',
  store.listOverdue().length, 'overdue,', store.listTasks().length, 'tasks');
