'use strict';
/** SQLite layer — Node built-in node:sqlite, zero dependencies.
 * Mirrors the n8n School Fee Recovery workflow output exactly:
 * voucher intake   VOUCHER_SENT | NEEDS_DETAILS | OPTED_OUT
 * reminder ladder  REMINDER_SENT | REMINDER_SUPPRESSED
 * parent reply     PAID_CLAIM_PENDING_VERIFICATION | INSTALLMENT_REQUESTED |
 *                  DISPUTE_PAUSED | OWNER_ALERT_COMPLAINT | OFFICE_HANDOFF |
 *                  CLARIFY | OPTED_OUT
 * office payment   PAID_IN_FULL | PARTIAL_PAYMENT_RECORDED |
 *                  PAYMENT_NOT_RECORDED
 * Unknown statuses are rejected, never guessed. Every amount comes from
 * the school; the dashboard never invents one. A parent "paid" claim never
 * confirms money here either: it raises an office verification task, and
 * the balance only moves when the office records a payment. Disputes and
 * complaints pause reminders. */
const { DatabaseSync } = require('node:sqlite');
const path = require('node:path');
const DB_PATH = process.env.DB_PATH || path.join(__dirname, 'data.db');
const db = new DatabaseSync(DB_PATH);
db.exec(`
  PRAGMA journal_mode = WAL;
  CREATE TABLE IF NOT EXISTS vouchers (
    voucher_id TEXT PRIMARY KEY,
    student_id TEXT, student_name TEXT, class_name TEXT, parent_name TEXT,
    school_name TEXT, fee_month TEXT, phone TEXT, source TEXT,
    fee_lines_json TEXT NOT NULL DEFAULT '[]',
    subtotal_pkr INTEGER NOT NULL DEFAULT 0,
    sibling_discount_pkr INTEGER NOT NULL DEFAULT 0,
    arrears_pkr INTEGER NOT NULL DEFAULT 0,
    total_pkr INTEGER NOT NULL DEFAULT 0,
    balance_pkr INTEGER NOT NULL DEFAULT 0,
    paid_pkr INTEGER NOT NULL DEFAULT 0,
    arrears_carry_forward_pkr INTEGER NOT NULL DEFAULT 0,
    credit_pkr INTEGER NOT NULL DEFAULT 0,
    due_date TEXT,
    payment_options_json TEXT NOT NULL DEFAULT '[]',
    late_fine_configured INTEGER NOT NULL DEFAULT 0,
    late_fine_pkr INTEGER,
    fine_applied_pkr INTEGER NOT NULL DEFAULT 0,
    fine_waived INTEGER NOT NULL DEFAULT 0,
    reminders_sent_json TEXT NOT NULL DEFAULT '[]',
    reminders_paused INTEGER NOT NULL DEFAULT 0,
    opted_out INTEGER NOT NULL DEFAULT 0,
    money_confirmed INTEGER NOT NULL DEFAULT 0,
    receipt_id TEXT, last_channel TEXT,
    priority TEXT, priority_score INTEGER NOT NULL DEFAULT 0,
    priority_reasons_json TEXT NOT NULL DEFAULT '[]',
    status TEXT NOT NULL,
    workflow_status TEXT,
    parent_reply TEXT, office_alert TEXT, office_note TEXT,
    errors_json TEXT NOT NULL DEFAULT '[]',
    is_sample INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
  );
  CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ref_id TEXT NOT NULL, event TEXT NOT NULL, detail TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
  );
  CREATE TABLE IF NOT EXISTS office_tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ref_id TEXT, type TEXT NOT NULL, priority TEXT NOT NULL DEFAULT 'normal',
    title TEXT NOT NULL, detail TEXT, phone TEXT,
    status TEXT NOT NULL DEFAULT 'open',
    is_sample INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now')), done_at TEXT
  );
`);
const INTAKE_MAP = { VOUCHER_SENT: 'voucher_sent', NEEDS_DETAILS: 'needs_details', OPTED_OUT: 'opted_out' };
const REPLY_MAP = {
  PAID_CLAIM_PENDING_VERIFICATION: 'paid_claim_pending',
  INSTALLMENT_REQUESTED: 'installment_requested',
  DISPUTE_PAUSED: 'dispute_paused', OWNER_ALERT_COMPLAINT: 'complaint',
  OFFICE_HANDOFF: 'office_handoff', CLARIFY: 'clarify', OPTED_OUT: 'opted_out',
};
const PAYMENT_MAP = {
  PAID_IN_FULL: 'paid_in_full', PARTIAL_PAYMENT_RECORDED: 'partial_payment',
  PAYMENT_NOT_RECORDED: 'payment_not_recorded',
};
const REMINDER_STEPS = ['d_minus_3', 'due_day', 'd_plus_3', 'd_plus_10'];
const OPEN_BALANCE = ['voucher_sent', 'paid_claim_pending', 'installment_requested',
  'dispute_paused', 'complaint', 'office_handoff', 'clarify', 'partial_payment'];
function logEvent(id, event, detail) {
  db.prepare('INSERT INTO events (ref_id,event,detail) VALUES (?,?,?)').run(id, event, detail || null);
}
function shapeVoucher(r, now = new Date()) {
  if (!r) return null;
  const today = now.toISOString().slice(0, 10);
  const daysOverdue = r.due_date && r.balance_pkr > 0 && OPEN_BALANCE.includes(r.status)
    ? Math.round((Date.parse(today + 'T00:00:00Z') - Date.parse(r.due_date + 'T00:00:00Z')) / 86400000)
    : null;
  return { ...r, fee_lines: JSON.parse(r.fee_lines_json),
    payment_options: JSON.parse(r.payment_options_json),
    reminders_sent: JSON.parse(r.reminders_sent_json),
    priority_reasons: JSON.parse(r.priority_reasons_json), errors: JSON.parse(r.errors_json),
    fee_lines_json: undefined, payment_options_json: undefined,
    reminders_sent_json: undefined, priority_reasons_json: undefined, errors_json: undefined,
    late_fine_configured: !!r.late_fine_configured, fine_waived: !!r.fine_waived,
    reminders_paused: !!r.reminders_paused, opted_out: !!r.opted_out,
    money_confirmed: !!r.money_confirmed, is_sample: !!r.is_sample,
    days_overdue: daysOverdue !== null && daysOverdue > 0 ? daysOverdue : 0,
    is_overdue: daysOverdue !== null && daysOverdue > 0 };
}
const getVoucher = id => shapeVoucher(db.prepare('SELECT * FROM vouchers WHERE voucher_id=?').get(id));
function listTasks() {
  return db.prepare(`SELECT * FROM office_tasks
    ORDER BY CASE WHEN status='open' THEN 0 ELSE 1 END,
             CASE WHEN priority='urgent' THEN 0 ELSE 1 END, id DESC`).all()
    .map(r => ({ ...r, is_sample: !!r.is_sample }));
}
function createTask(t) {
  const info = db.prepare(`INSERT INTO office_tasks (ref_id,type,priority,title,detail,phone,is_sample)
    VALUES (?,?,?,?,?,?,?)`).run(t.ref_id || null, t.type, t.priority || 'normal', t.title,
      t.detail || null, t.phone || null, t.is_sample ? 1 : 0);
  if (t.ref_id) logEvent(t.ref_id, 'task_created', t.type + ': ' + t.title);
  return db.prepare('SELECT * FROM office_tasks WHERE id=?').get(info.lastInsertRowid);
}
function ensureTask(ref, type, title, detail, priority, phone, isSample) {
  if (db.prepare(`SELECT id FROM office_tasks WHERE ref_id=? AND type=? AND status='open'`).get(ref, type))
    return null;
  return createTask({ ref_id: ref, type, title, detail, priority, phone, is_sample: isSample });
}
function completeTask(id) {
  const task = db.prepare('SELECT * FROM office_tasks WHERE id=?').get(id);
  if (!task) return null;
  if (task.status === 'done') throw new Error('task already done');
  db.prepare("UPDATE office_tasks SET status='done', done_at=datetime('now') WHERE id=?").run(id);
  if (task.ref_id) logEvent(task.ref_id, 'task_done', task.type);
  return db.prepare('SELECT * FROM office_tasks WHERE id=?').get(id);
}
/** n8n voucher output -> upsert. Held vouchers and hot arrears vouchers raise a task. */
function upsertVoucher(p) {
  if (!p || !p.voucher_id) throw new Error('voucher_id required');
  const status = INTAKE_MAP[p.status];
  if (!status) throw new Error('unknown voucher workflow status: ' + p.status);
  const existing = getVoucher(p.voucher_id);
  if (existing && existing.status === 'paid_in_full')
    throw new Error('voucher already paid_in_full — intake re-post refused');
  const row = {
    voucher_id: p.voucher_id, student_id: p.student_id || null,
    student_name: p.student_name || null, class_name: p.class_name || null,
    parent_name: p.parent_name || null, school_name: p.school_name || null,
    fee_month: p.fee_month || null, phone: p.phone || null, source: p.source || 'school',
    fee_lines_json: JSON.stringify(p.fee_lines || []),
    subtotal_pkr: p.subtotal_pkr ?? 0,
    sibling_discount_pkr: p.sibling_discount_pkr ?? 0,
    arrears_pkr: p.arrears_pkr ?? 0, total_pkr: p.total_pkr ?? 0,
    balance_pkr: p.balance_pkr ?? p.total_pkr ?? 0,
    due_date: p.due_date || null,
    payment_options_json: JSON.stringify(p.payment_options || []),
    late_fine_configured: p.late_fine_configured ? 1 : 0,
    late_fine_pkr: p.late_fine_pkr ?? null,
    opted_out: status === 'opted_out' ? 1 : 0,
    priority: p.priority || null, priority_score: p.priority_score | 0,
    priority_reasons_json: JSON.stringify(p.priority_reasons || []),
    status, workflow_status: p.status,
    parent_reply: p.parent_reply || null, office_alert: p.office_alert || null,
    errors_json: JSON.stringify(p.errors || []), is_sample: p.is_sample ? 1 : 0,
  };
  const cols = Object.keys(row);
  if (existing) {
    db.prepare(`UPDATE vouchers SET ${cols.filter(c => c !== 'voucher_id')
      .map(c => c + '=@' + c).join(',')}, updated_at=datetime('now') WHERE voucher_id=@voucher_id`).run(row);
    logEvent(p.voucher_id, 'voucher_updated', p.status);
  } else {
    db.prepare(`INSERT INTO vouchers (${cols.join(',')}) VALUES (${cols.map(c => '@' + c).join(',')})`).run(row);
    logEvent(p.voucher_id, 'voucher_received', p.status);
  }
  const v = getVoucher(p.voucher_id);
  if (status === 'needs_details')
    ensureTask(v.voucher_id, 'fix_voucher', `Fix held voucher for ${v.student_name || 'student'}`,
      v.office_alert || (v.errors || []).join('; '), 'normal', v.phone, v.is_sample);
  if (status === 'voucher_sent' && v.priority === 'HOT')
    ensureTask(v.voucher_id, 'watch_arrears',
      `Watch arrears — ${v.student_name || 'student'}, Rs ${v.balance_pkr.toLocaleString('en-US')} due`,
      v.office_alert, 'normal', v.phone, v.is_sample);
  return v;
}
/** n8n reminder output -> record step sent, or log the suppression reason. */
function applyReminder(id, p) {
  if (!p || !p.status) throw new Error('reminder status required');
  if (!['REMINDER_SENT', 'REMINDER_SUPPRESSED'].includes(p.status))
    throw new Error('unknown reminder workflow status: ' + p.status);
  const cur = getVoucher(id);
  if (!cur) return null;
  if (p.status === 'REMINDER_SENT') {
    if (!REMINDER_STEPS.includes(p.step))
      throw new Error('unknown reminder step: ' + p.step);
    if (cur.status === 'paid_in_full' || cur.balance_pkr <= 0)
      throw new Error('voucher already paid — reminder refused');
    if (cur.opted_out) throw new Error('parent opted out — reminder refused');
    if (cur.reminders_paused) throw new Error('reminders paused — reminder refused');
    if (cur.reminders_sent.includes(p.step))
      throw new Error('reminder step already sent: ' + p.step);
    const sent = [...cur.reminders_sent, p.step];
    db.prepare(`UPDATE vouchers SET reminders_sent_json=?,
        parent_reply=COALESCE(?,parent_reply), updated_at=datetime('now')
        WHERE voucher_id=?`).run(JSON.stringify(sent), p.parent_message || null, id);
    if (p.office_call_task)
      ensureTask(id, 'overdue_call', `Call parent — fee 10 days overdue, ${cur.student_name || 'student'}`,
        p.office_call_task, 'urgent', cur.phone, cur.is_sample);
  }
  logEvent(id, 'reminder', p.status + (p.step ? ' ' + p.step : '') + (p.reason ? ': ' + p.reason : ''));
  return getVoucher(id);
}
/** n8n parent reply -> apply. A paid claim raises verification only; the
 * balance never moves here. Dispute/complaint pause reminders. */
function applyParentReply(id, p) {
  if (!p || !p.status) throw new Error('parent reply status required');
  const status = REPLY_MAP[p.status];
  if (!status) throw new Error('unknown parent reply workflow status: ' + p.status);
  const cur = getVoucher(id);
  if (!cur) return null;
  if (cur.status === 'paid_in_full' && !['opted_out', 'complaint'].includes(status))
    throw new Error('voucher already paid_in_full — parent reply refused');
  const paused = ['dispute_paused', 'complaint', 'opted_out'].includes(status) ? 1 : 0;
  db.prepare(`UPDATE vouchers SET status=?, workflow_status=?,
      reminders_paused=CASE WHEN ?=1 THEN 1 ELSE reminders_paused END,
      opted_out=CASE WHEN ?='opted_out' THEN 1 ELSE opted_out END,
      parent_reply=COALESCE(?,parent_reply), office_alert=COALESCE(?,office_alert),
      office_note=COALESCE(?,office_note), updated_at=datetime('now') WHERE voucher_id=?`)
    .run(status, p.status, paused, status,
      p.parent_reply || null, p.office_alert || null, p.office_note || null, id);
  logEvent(id, 'parent_reply', p.status);
  const v = getVoucher(id);
  if (status === 'paid_claim_pending')
    ensureTask(id, 'verify_payment', `Verify payment claim — ${v.student_name || 'student'}`,
      p.office_alert, 'normal', v.phone, v.is_sample);
  if (status === 'installment_requested')
    ensureTask(id, 'installment_review', `Installment request — ${v.student_name || 'student'}`,
      p.office_alert, 'normal', v.phone, v.is_sample);
  if (status === 'dispute_paused')
    ensureTask(id, 'amount_dispute', `URGENT: amount dispute — ${v.student_name || 'student'}`,
      p.office_alert, 'urgent', v.phone, v.is_sample);
  if (status === 'complaint')
    ensureTask(id, 'complaint', 'URGENT: call parent about complaint', p.office_alert, 'urgent', v.phone, v.is_sample);
  if (status === 'office_handoff')
    ensureTask(id, 'handoff', 'Parent asked for the office', p.office_alert, 'normal', v.phone, v.is_sample);
  return v;
}
/** n8n office payment output -> move the balance only when the workflow
 * confirmed money. PAYMENT_NOT_RECORDED raises a task and changes nothing. */
function applyPayment(id, p) {
  if (!p || !p.status) throw new Error('payment status required');
  const status = PAYMENT_MAP[p.status];
  if (!status) throw new Error('unknown payment workflow status: ' + p.status);
  const cur = getVoucher(id);
  if (!cur) return null;
  if (status === 'payment_not_recorded') {
    logEvent(id, 'payment', p.status);
    ensureTask(id, 'payment_held', `Payment held — ${cur.student_name || 'student'}`,
      p.office_alert, 'normal', cur.phone, cur.is_sample);
    return cur;
  }
  if (cur.status === 'paid_in_full')
    throw new Error('voucher already paid_in_full — payment refused');
  if (p.money_confirmed !== true)
    throw new Error('payment not confirmed by office — balance refused');
  if (typeof p.amount_pkr !== 'number' || p.amount_pkr <= 0 ||
      typeof p.balance_after_pkr !== 'number' || p.balance_after_pkr < 0)
    throw new Error('payment amount / balance missing — balance refused');
  db.prepare(`UPDATE vouchers SET status=?, workflow_status=?,
      balance_pkr=?, paid_pkr=paid_pkr+?, arrears_carry_forward_pkr=?,
      credit_pkr=COALESCE(?,credit_pkr), fine_applied_pkr=fine_applied_pkr+?,
      fine_waived=CASE WHEN ?=1 THEN 1 ELSE fine_waived END,
      money_confirmed=1, receipt_id=COALESCE(?,receipt_id),
      last_channel=COALESCE(?,last_channel),
      parent_reply=COALESCE(?,parent_reply), office_note=COALESCE(?,office_note),
      updated_at=datetime('now') WHERE voucher_id=?`)
    .run(status, p.status, p.balance_after_pkr, p.amount_pkr,
      p.arrears_carry_forward_pkr ?? p.balance_after_pkr, p.credit_pkr ?? null,
      p.fine_applied_pkr ?? 0, p.fine_waived ? 1 : 0,
      p.receipt_id || null, p.channel || null,
      p.parent_message || null, p.office_note || null, id);
  logEvent(id, 'payment', p.status + ' Rs ' + p.amount_pkr +
    ' balance Rs ' + p.balance_after_pkr);
  return getVoucher(id);
}
function listVouchers(limit = 100, now = new Date()) {
  return db.prepare(`SELECT * FROM vouchers ORDER BY
    CASE status WHEN 'dispute_paused' THEN 0 WHEN 'complaint' THEN 1
      WHEN 'paid_claim_pending' THEN 2 WHEN 'needs_details' THEN 3
      WHEN 'installment_requested' THEN 4 ELSE 5 END,
    due_date ASC, created_at DESC LIMIT ?`).all(limit).map(r => shapeVoucher(r, now));
}
function listOverdue(limit = 100, now = new Date()) {
  return listVouchers(1000, now).filter(v => v.is_overdue)
    .sort((a, b) => b.days_overdue - a.days_overdue || b.balance_pkr - a.balance_pkr)
    .slice(0, limit);
}
function stats(now = new Date()) {
  const by = {};
  for (const r of db.prepare('SELECT status, COUNT(*) c FROM vouchers GROUP BY status').all()) by[r.status] = r.c;
  const one = (sql, ...args) => db.prepare(sql).get(...args).c;
  const today = now.toISOString().slice(0, 10);
  const openList = OPEN_BALANCE.map(s => `'${s}'`).join(',');
  const outstanding = one(`SELECT COALESCE(SUM(balance_pkr),0) c FROM vouchers
    WHERE status IN (${openList}) AND balance_pkr>0`);
  const collected = one('SELECT COALESCE(SUM(paid_pkr),0) c FROM vouchers');
  const overdue = listOverdue(1000, now);
  return {
    by_status: by,
    total_vouchers: one('SELECT COUNT(*) c FROM vouchers'),
    awaiting_payment: one(`SELECT COUNT(*) c FROM vouchers
      WHERE status IN (${openList}) AND balance_pkr>0`),
    outstanding_pkr: outstanding,
    collected_pkr: collected,
    collection_rate_percent: (collected + outstanding) > 0
      ? Math.round(collected / (collected + outstanding) * 100) : 0,
    paid_in_full: by.paid_in_full || 0,
    partial_payment: by.partial_payment || 0,
    overdue_count: overdue.length,
    overdue_pkr: overdue.reduce((a, v) => a + v.balance_pkr, 0),
    paid_claims_pending: by.paid_claim_pending || 0,
    installment_requests: by.installment_requested || 0,
    disputes_paused: by.dispute_paused || 0,
    held_vouchers: by.needs_details || 0,
    reminders_sent: listVouchers(1000).reduce((a, v) => a + v.reminders_sent.length, 0),
    arrears_carry_forward_pkr: one(
      'SELECT COALESCE(SUM(arrears_carry_forward_pkr),0) c FROM vouchers WHERE balance_pkr>0'),
    open_tasks: one("SELECT COUNT(*) c FROM office_tasks WHERE status='open'"),
    urgent_tasks: one("SELECT COUNT(*) c FROM office_tasks WHERE status='open' AND priority='urgent'"),
    today,
  };
}
const listEvents = (limit = 50) =>
  db.prepare('SELECT * FROM events ORDER BY id DESC LIMIT ?').all(limit);
module.exports = { db, upsertVoucher, applyReminder, applyParentReply, applyPayment,
  getVoucher, listVouchers, listOverdue, stats, listEvents, listTasks, completeTask,
  INTAKE_MAP, REPLY_MAP, PAYMENT_MAP, REMINDER_STEPS };
