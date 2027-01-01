#!/usr/bin/env python3
"""Build importable n8n workflow JSON: School Fee Recovery (Ahmer Ali).
Research: goals hidden_files/automation-research-school-fee-2027-01-01.md
Pain (vendor-reported, labelled as such): Pakistani private schools see
12-22% of fees unpaid past the challan due date and 15.4% arrears past the
10th (TaleemSuite 2026); manual challans, fragmented cash/bank/JazzCash/
Easypaisa channels and Excel tracking make reconciliation the daily pain
(DIGIS). Reminder ladder D-3 / due day / D+3 / D+10 follows published
WhatsApp fee-reminder practice (WA.Expert, Kliovo Edu).
Amounts are NEVER invented here: every fee line, discount, arrears figure
and late fine comes from the school payload. A missing amount blocks
sending and creates an office task. A parent replying "paid" never
confirms money: it creates an office verification task, and a receipt is
sent only after the office records the payment. Late fine applies only
when the school configured it, and the office can waive it. Message copy
never threatens the child. Sample amounts in tests/seed are labelled
Sample. Live WhatsApp sending needs the school messaging API number and
approved templates (not claimed here).
"""
import json, pathlib, uuid
OUT = pathlib.Path(__file__).parent

HELPERS = r"""
const fmt = n => 'Rs ' + Number(n).toLocaleString('en-US');
const isPkr = n => typeof n === 'number' && Number.isInteger(n) && n >= 0;
function normPhone(raw) {
  let p = String(raw || '').replace(/[\s\-()]/g, '');
  if (p.startsWith('+92')) p = p.slice(3);
  else if (p.startsWith('92') && p.length === 12) p = p.slice(2);
  else if (p.startsWith('0')) p = p.slice(1);
  const valid = /^3\d{9}$/.test(p);
  return { phone: valid ? '+92' + p : String(raw || '').trim(), valid };
}
function normOptions(raw) {
  const labels = { jazzcash: 'JazzCash', easypaisa: 'Easypaisa',
    bank: 'Bank transfer', cash: 'Cash at school office' };
  const out = [];
  const push = (type, detail) => {
    const t = String(type || '').toLowerCase().replace(/[^a-z]/g, '');
    if (!labels[t] && t !== 'other') return;
    if (detail === true) detail = '';
    if (typeof detail !== 'string' && typeof detail !== 'number') return;
    out.push({ type: t, label: labels[t] || 'Other', detail: String(detail).trim().slice(0, 120) });
  };
  if (Array.isArray(raw)) raw.forEach(o => o && push(o.type, o.detail ?? o.label ?? true));
  else if (raw && typeof raw === 'object')
    Object.entries(raw).forEach(([k, v]) => { if (v) push(k, v); });
  return out;
}
const optionsLine = opts => opts.length
  ? 'Pay by: ' + opts.map(o => o.label + (o.detail ? ' ' + o.detail : '')).join(' | ') + '.'
  : '';
const replyLine = 'Reply 1 if paid, 2 if you need time (installment request), ' +
  '3 if the amount looks wrong, HUMAN to talk to the school office, or STOP to opt out.';
""".strip()

voucher = (HELPERS + r"""
// 1) Voucher intake -> one clear fee message. School sends student, class,
// parent phone (PK), fee lines with ITS amounts, sibling discount, arrears
// carried forward, due date and the payment options it accepts.
const b = $input.first().json.body || $input.first().json;
const msg = String(b.message || b.text || '').trim();
const opt_out = /^(stop|unsubscribe)[.! ]*$/i.test(msg);
const { phone, valid: phone_valid } = normPhone(b.parent_phone || b.phone || b.from);
const student_name = String(b.student_name || '').trim().slice(0, 60);
const class_name = String(b.class_name || b.class || '').trim().slice(0, 40);
const parent_name = String(b.parent_name || '').trim().slice(0, 60);
const school_name = String(b.school_name || 'School').trim().slice(0, 80) || 'School';
const fee_month = String(b.fee_month || '').trim().slice(0, 40);
const due_date = String(b.due_date || '').trim();
const due_ok = /^\d{4}-\d{2}-\d{2}$/.test(due_date) &&
  !Number.isNaN(Date.parse(due_date + 'T00:00:00Z')) &&
  new Date(due_date + 'T00:00:00Z').toISOString().slice(0, 10) === due_date;
const raw_lines = Array.isArray(b.fee_lines) ? b.fee_lines : [];
const errors = [];
if (!phone_valid) errors.push('valid Pakistani parent mobile number missing (+92 / 03xx)');
if (!student_name) errors.push('student name missing');
if (!class_name) errors.push('class missing');
if (!due_ok) errors.push('valid due date missing (YYYY-MM-DD)');
if (!raw_lines.length) errors.push('at least one fee line needed');
const fee_lines = raw_lines.map((l, i) => ({
  name: String((l && l.name) || ('Fee ' + (i + 1))).trim().slice(0, 80),
  amount_pkr: (l && isPkr(l.amount_pkr) && l.amount_pkr > 0) ? l.amount_pkr : null,
}));
fee_lines.forEach(l => {
  if (l.amount_pkr === null) errors.push('school amount missing for: ' + l.name);
});
const subtotal_pkr = fee_lines.reduce((a, l) => a + (l.amount_pkr || 0), 0);
let sibling_discount_pkr = 0;
const has_disc_amt = b.sibling_discount_pkr !== undefined && b.sibling_discount_pkr !== null;
const has_disc_pct = b.sibling_discount_percent !== undefined && b.sibling_discount_percent !== null;
if (has_disc_amt && has_disc_pct) errors.push('give sibling discount as amount or percent, not both');
else if (has_disc_amt) {
  if (isPkr(b.sibling_discount_pkr)) sibling_discount_pkr = b.sibling_discount_pkr;
  else errors.push('sibling discount amount invalid');
} else if (has_disc_pct) {
  if (typeof b.sibling_discount_percent === 'number' &&
      b.sibling_discount_percent >= 0 && b.sibling_discount_percent <= 100)
    sibling_discount_pkr = Math.round(subtotal_pkr * b.sibling_discount_percent / 100);
  else errors.push('sibling discount percent invalid (0-100)');
}
if (sibling_discount_pkr > subtotal_pkr) errors.push('sibling discount is more than the fee subtotal');
let arrears_pkr = 0;
if (b.arrears_pkr !== undefined && b.arrears_pkr !== null) {
  if (isPkr(b.arrears_pkr)) arrears_pkr = b.arrears_pkr;
  else errors.push('arrears amount invalid');
}
const late_fine_configured = b.late_fine_configured === true;
let late_fine_pkr = null;
if (late_fine_configured) {
  if (isPkr(b.late_fine_pkr) && b.late_fine_pkr > 0) late_fine_pkr = b.late_fine_pkr;
  else errors.push('late fine is switched on but the school fine amount is missing');
}
const total_pkr = subtotal_pkr - sibling_discount_pkr + arrears_pkr;
if (fee_lines.length && total_pkr <= 0) errors.push('voucher total is not above zero');
const payment_options = normOptions(b.payment_options);
// Office priority: arrears carried in and larger balances need watching.
let score = 0; const reasons = [];
if (arrears_pkr > 0) { score += 40; reasons.push('arrears carried ' + fmt(arrears_pkr)); }
if (total_pkr >= 15000) { score += 30; reasons.push('voucher ' + fmt(total_pkr)); }
else if (total_pkr >= 8000) { score += 20; reasons.push('voucher ' + fmt(total_pkr)); }
else if (total_pkr > 0) { score += 10; reasons.push('voucher ' + fmt(total_pkr)); }
if (due_ok) {
  const days = Math.round((Date.parse(due_date + 'T00:00:00Z') - Date.now()) / 86400000);
  if (days <= 3) { score += 20; reasons.push('due in ' + days + ' day(s)'); }
}
score = Math.min(100, score);
const priority = score >= 70 ? 'HOT' : score >= 45 ? 'WARM' : 'STANDARD';
return [{ json: {
  voucher_id: String(b.voucher_id || ('FEE-' + Date.now().toString(36).toUpperCase())),
  student_id: b.student_id ? String(b.student_id).slice(0, 40) : null,
  student_name, class_name, parent_name, school_name, fee_month,
  phone, phone_valid, fee_lines, subtotal_pkr, sibling_discount_pkr, arrears_pkr,
  total_pkr, balance_pkr: total_pkr, due_date: due_ok ? due_date : null,
  payment_options, late_fine_configured, late_fine_pkr,
  opt_out, priority_score: score, priority, priority_reasons: reasons,
  valid: errors.length === 0 && !opt_out, errors,
  received_at: new Date().toISOString(),
} }];
""").strip()

voucher_plan = (HELPERS + r"""
// 2) Voucher message: breakdown, discount, arrears, total, due date, the
// payment options the school configured, one-tap reply options.
const j = $input.first().json;
const lines = j.fee_lines.map(l => `- ${l.name}: ${fmt(l.amount_pkr)}`);
if (j.sibling_discount_pkr > 0) lines.push(`- Sibling discount: -${fmt(j.sibling_discount_pkr)}`);
if (j.arrears_pkr > 0) lines.push(`- Previous balance carried forward: ${fmt(j.arrears_pkr)}`);
const opts = optionsLine(j.payment_options);
const fine = j.late_fine_configured
  ? ` A late fine of ${fmt(j.late_fine_pkr)} applies after the due date, as set by the school.`
  : '';
return [{ json: { ...j, status: 'VOUCHER_SENT', money_confirmed: false,
  parent_reply: `Assalamualaikum${j.parent_name ? ' ' + j.parent_name : ''}, ${j.school_name} fee voucher for ${j.student_name} (${j.class_name})${j.fee_month ? ', ' + j.fee_month : ''}:\n${lines.join('\n')}\nTotal payable: ${fmt(j.total_pkr)}. Due date: ${j.due_date}.${fine}${opts ? '\n' + opts : ''}\n${replyLine}`,
  office_alert: `[${j.priority} ${j.priority_score}] Voucher ${j.voucher_id} sent: ${j.student_name} (${j.class_name}), ${j.phone}, total ${fmt(j.total_pkr)} due ${j.due_date}${j.arrears_pkr ? ', arrears ' + fmt(j.arrears_pkr) : ''}. Reasons: ${j.priority_reasons.join(', ')}.`,
} }];
""").strip()

hold_voucher = r"""
const j = $input.first().json;
if (j.opt_out) return [{ json: { ...j, status: 'OPTED_OUT', money_confirmed: false,
  parent_reply: 'You have been unsubscribed from school fee messages. Reply START anytime to opt back in, or contact the school office.' } }];
return [{ json: { ...j, status: 'NEEDS_DETAILS', money_confirmed: false,
  office_alert: `[VOUCHER HELD] ${j.voucher_id} not sent: ${j.errors.join('; ')}. Fix and resend - no amount was guessed.`,
  parent_reply: 'Assalamualaikum, the school office is preparing the fee voucher and will send it shortly with the full breakdown. Need a person? Reply HUMAN.' } }];
""".strip()

reminder = (HELPERS + r"""
// 3) Reminder ladder fired by schedule: D-3, due day, D+3, D+10. Suppressed
// if paid, opted out, that step already sent, or reminders paused by a
// dispute. Tone firms up; amount and payment options every time; the copy
// never threatens the child.
const b = $input.first().json.body || $input.first().json;
const v = b.voucher || {};
const stepMap = { 'd-3': 'd_minus_3', 'd_minus_3': 'd_minus_3',
  'due': 'due_day', 'due_day': 'due_day', 'd0': 'due_day',
  'd+3': 'd_plus_3', 'd_plus_3': 'd_plus_3',
  'd+10': 'd_plus_10', 'd_plus_10': 'd_plus_10' };
const step = stepMap[String(b.step || '').trim().toLowerCase()] || null;
const balance = isPkr(v.balance_pkr) ? v.balance_pkr
  : (isPkr(v.total_pkr) ? v.total_pkr : null);
const opts = normOptions(v.payment_options);
const who = `${v.student_name || 'your child'}${v.class_name ? ' (' + v.class_name + ')' : ''}`;
const open = balance !== null ? ` Balance payable: ${fmt(balance)}${v.due_date ? ', due date ' + v.due_date : ''}.` : '';
const pay = optionsLine(opts) ? '\n' + optionsLine(opts) : '';
let out;
if (!step) {
  out = { status: 'REMINDER_SUPPRESSED', reason: 'unknown reminder step: ' + String(b.step || '') };
} else if (v.opted_out === true || v.status === 'OPTED_OUT' || v.status === 'opted_out') {
  out = { status: 'REMINDER_SUPPRESSED', step, reason: 'parent opted out' };
} else if (v.paid === true || v.status === 'PAID_IN_FULL' || v.status === 'paid_in_full' || balance === 0) {
  out = { status: 'REMINDER_SUPPRESSED', step, reason: 'fee already paid' };
} else if (v.reminders_paused === true || v.dispute_paused === true ||
           v.status === 'DISPUTE_PAUSED' || v.status === 'dispute_paused') {
  out = { status: 'REMINDER_SUPPRESSED', step, reason: 'reminders paused (dispute with office)' };
} else if (Array.isArray(v.reminders_sent) && v.reminders_sent.includes(step)) {
  out = { status: 'REMINDER_SUPPRESSED', step, reason: 'step already sent: ' + step };
} else if (balance === null) {
  out = { status: 'REMINDER_SUPPRESSED', step, reason: 'balance amount missing - office to fix, no amount guessed',
    office_alert: `[REMINDER HELD] Voucher ${v.voucher_id || ''} ${step} not sent: balance amount missing.` };
} else if (step === 'd_minus_3') {
  out = { status: 'REMINDER_SENT', step,
    parent_message: `Assalamualaikum, a gentle reminder from ${v.school_name || 'the school'}: fee for ${who} is due in 3 days.${open}${pay}\n${replyLine}` };
} else if (step === 'due_day') {
  out = { status: 'REMINDER_SENT', step,
    parent_message: `Assalamualaikum, fee for ${who} is due today.${open}${pay}\nIf you have already paid, reply 1 and the office will verify it. ${replyLine}` };
} else if (step === 'd_plus_3') {
  out = { status: 'REMINDER_SENT', step,
    parent_message: `Assalamualaikum, fee for ${who} is now 3 days past the due date.${open}${pay}\nIf paying in full is difficult right now, reply 2 and the office will look at an installment plan with you. ${replyLine}` };
} else {
  out = { status: 'REMINDER_SENT', step, office_call_task:
      `Fee 10 days overdue for ${who}: office to call the parent, agree a payment date or installment plan, and note the outcome.`,
    parent_message: `Assalamualaikum, fee for ${who} is now 10 days past the due date and still unpaid.${open}${pay}\nPlease contact the school office today so we can agree a way forward together. ${replyLine}` };
}
return [{ json: { voucher_id: v.voucher_id || null, ...out } }];
""").strip()

parent_reply = (HELPERS + r"""
// 4) Parent reply: 1 paid / 2 installment / 3 wrong amount / HUMAN / STOP.
// "Paid" NEVER confirms money: office verification task, receipt only after
// the office records the payment. Dispute pauses reminders. Unclear replies
// are clarified, never guessed.
const b = $input.first().json.body || $input.first().json;
const v = b.voucher || {};
const reply = String(b.reply || b.message || b.text || '').trim();
const balance = isPkr(v.balance_pkr) ? v.balance_pkr
  : (isPkr(v.total_pkr) ? v.total_pkr : null);
const who = `${v.student_name || 'student'}${v.class_name ? ' (' + v.class_name + ')' : ''}`;
const claimed = [
  b.claimed_amount_pkr ? 'claimed ' + fmt(b.claimed_amount_pkr) : '',
  b.claimed_channel ? 'via ' + String(b.claimed_channel).slice(0, 40) : '',
].filter(Boolean).join(' ');
let out;
if (/^(stop|unsubscribe)[.! ]*$/i.test(reply)) {
  out = { status: 'OPTED_OUT', money_confirmed: false, reminders_paused: true,
    parent_reply: 'You have been unsubscribed from school fee messages. Reply START anytime to opt back in, or contact the school office.' };
} else if (/^(1|paid|payment done|fee paid|jama kar di|ada kar di)[.! ]*$/i.test(reply) ||
           /\b(i have paid|already paid|payment sent|paid via|paid through)\b/i.test(reply)) {
  out = { status: 'PAID_CLAIM_PENDING_VERIFICATION', money_confirmed: false,
    receipt_sent: false,
    office_alert: `[VERIFY PAYMENT] Parent of ${who} ${v.phone || ''} says fee is paid${claimed ? ' (' + claimed + ')' : ''} on voucher ${v.voucher_id || ''}. Check cash/bank/JazzCash/Easypaisa record, then record the payment in the office system. Receipt goes out only after that.`,
    parent_reply: 'Shukriya. The school office will verify your payment against its records and send your receipt once it is confirmed. If you paid by JazzCash, Easypaisa or bank, please share the transaction ID here to help the office match it.' };
} else if (/^(2|installment|instalment|need time|qist|qistain)[.! ]*$/i.test(reply) ||
           /\b(installment|instalment|need (more )?time|pay in parts|qist)\b/i.test(reply)) {
  const nRaw = Number(b.proposed_installments);
  const n = Number.isInteger(nRaw) && nRaw >= 2 && nRaw <= 4 ? nRaw : 2;
  let proposed_split_pkr = null;
  if (balance !== null && balance > 0) {
    const each = Math.ceil(balance / n);
    proposed_split_pkr = Array.from({ length: n }, (_, i) =>
      i < n - 1 ? each : balance - each * (n - 1));
  }
  out = { status: 'INSTALLMENT_REQUESTED', money_confirmed: false,
    proposed_installments: n, proposed_split_pkr,
    office_alert: `[INSTALLMENT REQUEST] Parent of ${who} ${v.phone || ''} asked for time on voucher ${v.voucher_id || ''}${balance !== null ? ' (balance ' + fmt(balance) + ')' : ''}. Proposed split for office approval: ${proposed_split_pkr ? proposed_split_pkr.map(fmt).join(' + ') : 'balance missing - office to confirm amount first'}. Nothing is approved until the office agrees dates with the parent.`,
    parent_reply: `No problem, the school office has your installment request${proposed_split_pkr ? ' (' + proposed_split_pkr.map(fmt).join(' + ') + ')' : ''} and will confirm the plan and dates with you. Please wait for office confirmation before paying the first part.` };
} else if (/^(3|wrong amount|amount wrong|galat amount)[.! ]*$/i.test(reply) ||
           /\b(wrong amount|amount is wrong|incorrect amount|galat)\b/i.test(reply)) {
  out = { status: 'DISPUTE_PAUSED', money_confirmed: false, reminders_paused: true, urgent: true,
    office_alert: `[AMOUNT DISPUTE] Parent of ${who} ${v.phone || ''} says the amount on voucher ${v.voucher_id || ''} is wrong: "${reply.slice(0, 200)}". Reminders paused. Office to recheck the voucher lines and reply today.`,
    parent_reply: 'Sorry about that. Fee reminders are paused while the school office rechecks this voucher, and the office will reply to you today with the corrected breakdown if anything is wrong.' };
} else if (/\b(complaint|complain|not happy|unhappy|rude|misbehav|harass|threaten)\b/i.test(reply)) {
  out = { status: 'OWNER_ALERT_COMPLAINT', money_confirmed: false, reminders_paused: true, urgent: true,
    office_alert: `[COMPLAINT] Parent of ${who} ${v.phone || ''} wrote: "${reply.slice(0, 200)}" - school owner/principal to contact the parent today. Reminders paused.`,
    parent_reply: 'Sorry about that. The school owner has been alerted and will contact you directly today. Fee reminders are paused until this is sorted out.' };
} else if (/^(human|person|call me|office|principal)[.! ]*$/i.test(reply) || reply.toLowerCase().includes('talk to')) {
  out = { status: 'OFFICE_HANDOFF', money_confirmed: false,
    office_alert: `[HANDOFF] Parent of ${who} ${v.phone || ''} asked for a person about voucher ${v.voucher_id || ''}.`,
    parent_reply: 'Sure, the school office will contact you directly. Please share your question here.' };
} else {
  out = { status: 'CLARIFY', money_confirmed: false,
    parent_reply: 'Just so we record this correctly: ' + replyLine,
    office_note: 'Unclear parent reply, clarification sent (nothing guessed): "' + reply.slice(0, 120) + '"' };
}
return [{ json: { voucher_id: v.voucher_id || null, reply, ...out } }];
""").strip()

payment = (HELPERS + r"""
// 5) Payment recorded by the OFFICE only (after verifying cash / bank /
// JazzCash / Easypaisa). Full or partial; receipt with balance left goes
// out only from here. Arrears carry forward automatically. Late fine only
// if the school configured it and the office did not waive it.
const b = $input.first().json.body || $input.first().json;
const v = b.voucher || {};
const amount = isPkr(b.amount_pkr) && b.amount_pkr > 0 ? b.amount_pkr : null;
const balance_before = isPkr(v.balance_pkr) ? v.balance_pkr
  : (isPkr(v.total_pkr) ? v.total_pkr : null);
const channels = { jazzcash: 'JazzCash', easypaisa: 'Easypaisa',
  bank: 'Bank transfer', cash: 'Cash at school office', other: 'Other' };
const channel = channels[String(b.channel || '').toLowerCase().replace(/[^a-z]/g, '')] || null;
const fine_configured = v.late_fine_configured === true;
const fine_waived = b.fine_waived === true || v.fine_waived === true;
const fine_already = v.fine_already_applied === true;
let out;
if (b.recorded_by_office !== true) {
  out = { status: 'PAYMENT_NOT_RECORDED', money_confirmed: false, receipt_sent: false,
    office_alert: `[PAYMENT HELD] Payment for voucher ${v.voucher_id || ''} was not recorded by the office, so nothing was confirmed and no receipt was sent. Office to verify and record it.` };
} else if (amount === null) {
  out = { status: 'PAYMENT_NOT_RECORDED', money_confirmed: false, receipt_sent: false,
    office_alert: `[PAYMENT HELD] Voucher ${v.voucher_id || ''}: received amount missing or invalid. Record the exact amount received - nothing was guessed.` };
} else if (balance_before === null) {
  out = { status: 'PAYMENT_NOT_RECORDED', money_confirmed: false, receipt_sent: false,
    office_alert: `[PAYMENT HELD] Voucher ${v.voucher_id || ''}: balance on record is missing, so the receipt cannot be issued. Office to fix the voucher record first.` };
} else if (!channel) {
  out = { status: 'PAYMENT_NOT_RECORDED', money_confirmed: false, receipt_sent: false,
    office_alert: `[PAYMENT HELD] Voucher ${v.voucher_id || ''}: payment channel missing (jazzcash, easypaisa, bank, cash). Record the channel for reconciliation.` };
} else if (fine_configured && !fine_waived && !fine_already &&
           !(isPkr(v.late_fine_pkr) && v.late_fine_pkr > 0)) {
  out = { status: 'PAYMENT_NOT_RECORDED', money_confirmed: false, receipt_sent: false,
    office_alert: `[PAYMENT HELD] Voucher ${v.voucher_id || ''}: late fine is switched on but the school fine amount is missing. Office to set the fine or waive it - no fine was guessed.` };
} else {
  const fine_applied_pkr = (fine_configured && !fine_waived && !fine_already)
    ? v.late_fine_pkr : 0;
  const due_pkr = balance_before + fine_applied_pkr;
  const balance_after_pkr = Math.max(0, due_pkr - amount);
  const credit_pkr = Math.max(0, amount - due_pkr);
  const paid_full = balance_after_pkr === 0;
  const receipt_id = String(b.receipt_id || ('RCPT-' + Date.now().toString(36).toUpperCase()));
  const fine_note = fine_applied_pkr > 0
    ? ` Late fine ${fmt(fine_applied_pkr)} (as set by the school) is included.`
    : (fine_configured && fine_waived ? ' The late fine was waived by the school office.' : '');
  const opted = v.opted_out === true || v.status === 'OPTED_OUT' || v.status === 'opted_out';
  out = { status: paid_full ? 'PAID_IN_FULL' : 'PARTIAL_PAYMENT_RECORDED',
    money_confirmed: true, receipt_sent: !opted, receipt_id,
    amount_pkr: amount, channel, balance_before_pkr: balance_before,
    fine_applied_pkr, fine_waived: fine_configured && fine_waived,
    balance_after_pkr, arrears_carry_forward_pkr: balance_after_pkr, credit_pkr,
    parent_message: opted ? null :
      `Receipt ${receipt_id}: ${v.school_name || 'School'} received ${fmt(amount)} by ${channel} for ${v.student_name || 'student'}${v.class_name ? ' (' + v.class_name + ')' : ''}.${fine_note} ${paid_full
        ? 'Fee is paid in full. Shukriya.' + (credit_pkr ? ` Extra ${fmt(credit_pkr)} will be adjusted in the next voucher.` : '')
        : 'Balance left: ' + fmt(balance_after_pkr) + '. This balance will carry forward to the next voucher if it is not paid before then.'}`,
    office_note: `Payment recorded on ${v.voucher_id || ''}: ${fmt(amount)} by ${channel}, receipt ${receipt_id}, balance left ${fmt(balance_after_pkr)}${credit_pkr ? ', credit ' + fmt(credit_pkr) : ''}${opted ? '. Parent opted out, receipt message not sent.' : ''}` };
}
return [{ json: { voucher_id: v.voucher_id || null, ...out } }];
""").strip()

def node(name, typ, params, x, y, webhook_id=None):
    n = {"parameters": params, "id": str(uuid.uuid4()), "name": name,
         "type": typ, "typeVersion": 2, "position": [x, y]}
    if webhook_id: n["webhookId"] = webhook_id
    return n

def code_node(name, js, x, y):
    return node(name, "n8n-nodes-base.code", {"jsCode": js}, x, y)

def webhook(name, path, x, y):
    return node(name, "n8n-nodes-base.webhook",
                {"httpMethod": "POST", "path": path, "responseMode": "responseNode",
                 "options": {}}, x, y, webhook_id=path)

def respond(name, x, y):
    return node(name, "n8n-nodes-base.respondToWebhook",
                {"respondWith": "json", "responseBody": "={{ JSON.stringify($json) }}",
                 "options": {}}, x, y)

nodes = [
    webhook("Voucher Webhook", "school-voucher", 0, 0),
    code_node("Validate Voucher", voucher, 220, 0),
    node("Valid Voucher?", "n8n-nodes-base.if",
         {"conditions": {"options": {"caseSensitive": True, "leftValue": "",
           "typeValidation": "strict"},
          "conditions": [{"id": str(uuid.uuid4()), "leftValue": "={{ $json.valid }}",
            "rightValue": True, "operator": {"type": "boolean", "operation": "true",
            "singleValue": True}}], "combinator": "and"}, "options": {}}, 440, 0),
    code_node("Send Voucher", voucher_plan, 660, -120),
    respond("Respond Voucher", 880, -120),
    code_node("Hold Voucher", hold_voucher, 660, 120),
    respond("Respond Held", 880, 120),
    webhook("Reminder Webhook", "school-reminder", 0, 320),
    code_node("Reminder Ladder", reminder, 220, 320),
    respond("Respond Reminder", 440, 320),
    webhook("Parent Reply Webhook", "school-parent-reply", 0, 560),
    code_node("Handle Parent Reply", parent_reply, 220, 560),
    respond("Respond Parent Reply", 440, 560),
    webhook("Payment Webhook", "school-payment", 0, 800),
    code_node("Record Payment + Receipt", payment, 220, 800),
    respond("Respond Payment", 440, 800),
]
def conn(dst):
    return {"node": dst, "type": "main", "index": 0}
connections = {
    "Voucher Webhook": {"main": [[conn("Validate Voucher")]]},
    "Validate Voucher": {"main": [[conn("Valid Voucher?")]]},
    "Valid Voucher?": {"main": [[conn("Send Voucher")],
                                [conn("Hold Voucher")]]},
    "Send Voucher": {"main": [[conn("Respond Voucher")]]},
    "Hold Voucher": {"main": [[conn("Respond Held")]]},
    "Reminder Webhook": {"main": [[conn("Reminder Ladder")]]},
    "Reminder Ladder": {"main": [[conn("Respond Reminder")]]},
    "Parent Reply Webhook": {"main": [[conn("Handle Parent Reply")]]},
    "Handle Parent Reply": {"main": [[conn("Respond Parent Reply")]]},
    "Payment Webhook": {"main": [[conn("Record Payment + Receipt")]]},
    "Record Payment + Receipt": {"main": [[conn("Respond Payment")]]},
}
wf = {"name": "School Fee Recovery (Ahmer Ali)",
      "nodes": nodes, "connections": connections,
      "settings": {"executionOrder": "v1"}, "pinData": {}}
(OUT / "school-fee-workflow.json").write_text(json.dumps(wf, indent=2))
print("wrote school-fee-workflow.json", len(nodes), "nodes")
