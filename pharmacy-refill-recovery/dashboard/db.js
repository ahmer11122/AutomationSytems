'use strict';
/** SQLite layer — Node built-in node:sqlite, zero dependencies.
 * Mirrors the n8n Pharmacy Refill Recovery workflow output exactly:
 * enrolment        ENROLLED | NEEDS_DETAILS | OPTED_OUT
 * reminder ladder  REMINDER_SENT | REMINDER_SUPPRESSED
 * patient reply    REORDER_PICKUP | REORDER_DELIVERY | PRESCRIPTION_NEEDED |
 *                  SNOOZED | PHARMACIST_HANDOFF | HUMAN_HANDOFF |
 *                  COMPLAINT | CLARIFY | OPTED_OUT
 * dispense         DISPENSED_PICKUP | DISPENSED_DELIVERY | DISPENSE_HELD
 * Unknown statuses are rejected, never guessed. No medicine or condition
 * name is stored for messaging; patients are first-name only. Amounts
 * come from the pharmacy only. A reorder never dispenses anything here:
 * it raises a pharmacy task, and the next refill date only moves when
 * the pharmacist records a dispense. Clinical questions raise an urgent
 * pharmacist task; no advice is stored or sent by the system. */
const { DatabaseSync } = require('node:sqlite');
const path = require('node:path');
const DB_PATH = process.env.DB_PATH || path.join(__dirname, 'data.db');
const db = new DatabaseSync(DB_PATH);
db.exec(`
  PRAGMA journal_mode = WAL;
  CREATE TABLE IF NOT EXISTS patients (
    enrolment_id TEXT PRIMARY KEY,
    patient_first_name TEXT, pharmacy_name TEXT, phone TEXT, source TEXT,
    course_days INTEGER,
    last_fill_date TEXT, run_out_date TEXT, next_refill_date TEXT,
    consent INTEGER NOT NULL DEFAULT 0,
    refill_amount_pkr INTEGER,
    preference TEXT,
    prescription_required INTEGER NOT NULL DEFAULT 0,
    prescription_on_file INTEGER NOT NULL DEFAULT 0,
    reminders_sent_json TEXT NOT NULL DEFAULT '[]',
    reminders_paused INTEGER NOT NULL DEFAULT 0,
    snoozed_until TEXT,
    opted_out INTEGER NOT NULL DEFAULT 0,
    priority TEXT, priority_score INTEGER NOT NULL DEFAULT 0,
    priority_reasons_json TEXT NOT NULL DEFAULT '[]',
    status TEXT NOT NULL,
    workflow_status TEXT,
    patient_reply TEXT, pharmacy_alert TEXT, pharmacy_note TEXT,
    errors_json TEXT NOT NULL DEFAULT '[]',
    dispense_count INTEGER NOT NULL DEFAULT 0,
    last_dispense_date TEXT, last_dispense_amount_pkr INTEGER,
    last_fulfilment TEXT,
    dispensed_value_pkr INTEGER NOT NULL DEFAULT 0,
    is_sample INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
  );
  CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ref_id TEXT NOT NULL, event TEXT NOT NULL, detail TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
  );
  CREATE TABLE IF NOT EXISTS pharmacy_tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ref_id TEXT, type TEXT NOT NULL, priority TEXT NOT NULL DEFAULT 'normal',
    title TEXT NOT NULL, detail TEXT, phone TEXT,
    status TEXT NOT NULL DEFAULT 'open',
    is_sample INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now')), done_at TEXT
  );
`);
const INTAKE_MAP = { ENROLLED: 'enrolled', NEEDS_DETAILS: 'needs_details', OPTED_OUT: 'opted_out' };
const REPLY_MAP = {
  REORDER_PICKUP: 'reorder_pickup', REORDER_DELIVERY: 'reorder_delivery',
  PRESCRIPTION_NEEDED: 'prescription_needed', SNOOZED: 'snoozed',
  PHARMACIST_HANDOFF: 'pharmacist_handoff', HUMAN_HANDOFF: 'human_handoff',
  COMPLAINT: 'complaint', CLARIFY: 'clarify', OPTED_OUT: 'opted_out',
};
const DISPENSE_MAP = {
  DISPENSED_PICKUP: 'refilled', DISPENSED_DELIVERY: 'refilled',
  DISPENSE_HELD: 'dispense_held',
};
const REMINDER_STEPS = ['d_minus_4', 'd_minus_1', 'run_out_day', 'd_plus_3'];
const ACTIVE = ['enrolled', 'reorder_pickup', 'reorder_delivery',
  'prescription_needed', 'snoozed', 'pharmacist_handoff', 'human_handoff',
  'complaint', 'clarify', 'refilled'];
function logEvent(id, event, detail) {
  db.prepare('INSERT INTO events (ref_id,event,detail) VALUES (?,?,?)').run(id, event, detail || null);
}
function shapePatient(r, now = new Date()) {
  if (!r) return null;
  const today = now.toISOString().slice(0, 10);
  const due = r.next_refill_date || r.run_out_date;
  const daysToRunOut = due && ACTIVE.includes(r.status) && !r.opted_out
    ? Math.round((Date.parse(due + 'T00:00:00Z') - Date.parse(today + 'T00:00:00Z')) / 86400000)
    : null;
  return { ...r, reminders_sent: JSON.parse(r.reminders_sent_json),
    priority_reasons: JSON.parse(r.priority_reasons_json), errors: JSON.parse(r.errors_json),
    reminders_sent_json: undefined, priority_reasons_json: undefined, errors_json: undefined,
    consent: !!r.consent, prescription_required: !!r.prescription_required,
    prescription_on_file: !!r.prescription_on_file,
    reminders_paused: !!r.reminders_paused, opted_out: !!r.opted_out,
    is_sample: !!r.is_sample,
    days_to_run_out: daysToRunOut,
    is_due: daysToRunOut !== null && daysToRunOut <= 4 && !!r.consent &&
      !(r.snoozed_until && r.snoozed_until >= today),
    is_lapsed: daysToRunOut !== null && daysToRunOut < 0 };
}
const getPatient = id => shapePatient(db.prepare('SELECT * FROM patients WHERE enrolment_id=?').get(id));
function listTasks() {
  return db.prepare(`SELECT * FROM pharmacy_tasks
    ORDER BY CASE WHEN status='open' THEN 0 ELSE 1 END,
             CASE WHEN priority='urgent' THEN 0 ELSE 1 END, id DESC`).all()
    .map(r => ({ ...r, is_sample: !!r.is_sample }));
}
function createTask(t) {
  const info = db.prepare(`INSERT INTO pharmacy_tasks (ref_id,type,priority,title,detail,phone,is_sample)
    VALUES (?,?,?,?,?,?,?)`).run(t.ref_id || null, t.type, t.priority || 'normal', t.title,
      t.detail || null, t.phone || null, t.is_sample ? 1 : 0);
  if (t.ref_id) logEvent(t.ref_id, 'task_created', t.type + ': ' + t.title);
  return db.prepare('SELECT * FROM pharmacy_tasks WHERE id=?').get(info.lastInsertRowid);
}
function ensureTask(ref, type, title, detail, priority, phone, isSample) {
  if (db.prepare(`SELECT id FROM pharmacy_tasks WHERE ref_id=? AND type=? AND status='open'`).get(ref, type))
    return null;
  return createTask({ ref_id: ref, type, title, detail, priority, phone, is_sample: isSample });
}
function completeTask(id) {
  const task = db.prepare('SELECT * FROM pharmacy_tasks WHERE id=?').get(id);
  if (!task) return null;
  if (task.status === 'done') throw new Error('task already done');
  db.prepare("UPDATE pharmacy_tasks SET status='done', done_at=datetime('now') WHERE id=?").run(id);
  if (task.ref_id) logEvent(task.ref_id, 'task_done', task.type);
  return db.prepare('SELECT * FROM pharmacy_tasks WHERE id=?').get(id);
}
/** n8n enrolment output -> upsert. Held enrolments and hot patients raise a task.
 * Re-enrolling resets the reminder cycle for the new course. */
function upsertPatient(p) {
  if (!p || !p.enrolment_id) throw new Error('enrolment_id required');
  const status = INTAKE_MAP[p.status];
  if (!status) throw new Error('unknown enrolment workflow status: ' + p.status);
  const existing = getPatient(p.enrolment_id);
  const row = {
    enrolment_id: p.enrolment_id,
    patient_first_name: p.patient_first_name || null,
    pharmacy_name: p.pharmacy_name || null, phone: p.phone || null,
    source: p.source || 'pharmacy',
    course_days: p.course_days ?? null,
    last_fill_date: p.last_fill_date || null,
    run_out_date: p.run_out_date || null,
    next_refill_date: p.next_refill_date || p.run_out_date || null,
    consent: p.consent ? 1 : 0,
    refill_amount_pkr: p.refill_amount_pkr ?? null,
    preference: p.preference || null,
    prescription_required: p.prescription_required ? 1 : 0,
    prescription_on_file: p.prescription_on_file ? 1 : 0,
    reminders_sent_json: '[]', reminders_paused: 0, snoozed_until: null,
    opted_out: status === 'opted_out' ? 1 : 0,
    priority: p.priority || null, priority_score: p.priority_score | 0,
    priority_reasons_json: JSON.stringify(p.priority_reasons || []),
    status, workflow_status: p.status,
    patient_reply: p.patient_reply || null, pharmacy_alert: p.pharmacy_alert || null,
    errors_json: JSON.stringify(p.errors || []), is_sample: p.is_sample ? 1 : 0,
  };
  const cols = Object.keys(row);
  if (existing) {
    db.prepare(`UPDATE patients SET ${cols.filter(c => c !== 'enrolment_id')
      .map(c => c + '=@' + c).join(',')}, updated_at=datetime('now') WHERE enrolment_id=@enrolment_id`).run(row);
    logEvent(p.enrolment_id, 'enrolment_updated', p.status);
  } else {
    db.prepare(`INSERT INTO patients (${cols.join(',')}) VALUES (${cols.map(c => '@' + c).join(',')})`).run(row);
    logEvent(p.enrolment_id, 'enrolment_received', p.status);
  }
  const v = getPatient(p.enrolment_id);
  if (status === 'needs_details')
    ensureTask(v.enrolment_id, 'fix_enrolment', `Fix held enrolment for ${v.patient_first_name || 'patient'}`,
      v.pharmacy_alert || (v.errors || []).join('; '), 'normal', v.phone, v.is_sample);
  if (status === 'enrolled' && v.priority === 'HOT')
    ensureTask(v.enrolment_id, 'watch_refill',
      `Watch refill — ${v.patient_first_name || 'patient'}, runs out ${v.run_out_date || 'soon'}`,
      v.pharmacy_alert, 'normal', v.phone, v.is_sample);
  return v;
}
/** n8n reminder output -> record step sent, or log the suppression reason. */
function applyReminder(id, p) {
  if (!p || !p.status) throw new Error('reminder status required');
  if (!['REMINDER_SENT', 'REMINDER_SUPPRESSED'].includes(p.status))
    throw new Error('unknown reminder workflow status: ' + p.status);
  const cur = getPatient(id);
  if (!cur) return null;
  if (p.status === 'REMINDER_SENT') {
    if (!REMINDER_STEPS.includes(p.step))
      throw new Error('unknown reminder step: ' + p.step);
    if (cur.opted_out) throw new Error('patient opted out — reminder refused');
    if (!cur.consent) throw new Error('no written consent — reminder refused');
    if (cur.reminders_paused) throw new Error('reminders paused — reminder refused');
    if (cur.reminders_sent.includes(p.step))
      throw new Error('reminder step already sent: ' + p.step);
    const sent = [...cur.reminders_sent, p.step];
    db.prepare(`UPDATE patients SET reminders_sent_json=?,
        patient_reply=COALESCE(?,patient_reply), updated_at=datetime('now')
        WHERE enrolment_id=?`).run(JSON.stringify(sent), p.patient_message || null, id);
    if (p.pharmacy_call_task)
      ensureTask(id, 'lapse_call', `Call patient — refill lapsed, ${cur.patient_first_name || 'patient'}`,
        p.pharmacy_call_task, 'urgent', cur.phone, cur.is_sample);
  }
  logEvent(id, 'reminder', p.status + (p.step ? ' ' + p.step : '') + (p.reason ? ': ' + p.reason : ''));
  return getPatient(id);
}
/** n8n patient reply -> apply. A reorder raises a prepare task only; the
 * next refill date never moves here. Clinical questions raise an urgent
 * pharmacist task. Complaints and opt-outs pause reminders. */
function applyPatientReply(id, p) {
  if (!p || !p.status) throw new Error('patient reply status required');
  const status = REPLY_MAP[p.status];
  if (!status) throw new Error('unknown patient reply workflow status: ' + p.status);
  const cur = getPatient(id);
  if (!cur) return null;
  const paused = ['complaint', 'opted_out'].includes(status) ? 1 : 0;
  db.prepare(`UPDATE patients SET status=?, workflow_status=?,
      reminders_paused=CASE WHEN ?=1 THEN 1 ELSE reminders_paused END,
      opted_out=CASE WHEN ?='opted_out' THEN 1 ELSE opted_out END,
      snoozed_until=COALESCE(?,snoozed_until),
      patient_reply=COALESCE(?,patient_reply), pharmacy_alert=COALESCE(?,pharmacy_alert),
      pharmacy_note=COALESCE(?,pharmacy_note), updated_at=datetime('now') WHERE enrolment_id=?`)
    .run(status, p.status, paused, status, p.snoozed_until || null,
      p.patient_reply || null, p.pharmacy_alert || null, p.pharmacy_note || null, id);
  logEvent(id, 'patient_reply', p.status);
  const v = getPatient(id);
  if (status === 'reorder_pickup' || status === 'reorder_delivery')
    ensureTask(id, 'prepare_refill',
      `Prepare refill (${status === 'reorder_delivery' ? 'delivery' : 'pickup'}) — ${v.patient_first_name || 'patient'}`,
      p.pharmacy_alert, 'normal', v.phone, v.is_sample);
  if (status === 'prescription_needed')
    ensureTask(id, 'prescription_needed', `Prescription needed — ${v.patient_first_name || 'patient'}`,
      p.pharmacy_alert, 'normal', v.phone, v.is_sample);
  if (status === 'pharmacist_handoff')
    ensureTask(id, 'pharmacist_handoff', 'URGENT: clinical question for the pharmacist',
      p.pharmacy_alert, 'urgent', v.phone, v.is_sample);
  if (status === 'human_handoff')
    ensureTask(id, 'handoff', 'Patient asked for the pharmacist', p.pharmacy_alert, 'normal', v.phone, v.is_sample);
  if (status === 'complaint')
    ensureTask(id, 'complaint', 'URGENT: call patient about complaint', p.pharmacy_alert, 'urgent', v.phone, v.is_sample);
  return v;
}
/** n8n dispense output -> move the next refill date only when the
 * pharmacist recorded a dispense. DISPENSE_HELD raises a task and
 * changes nothing. */
function applyDispense(id, p) {
  if (!p || !p.status) throw new Error('dispense status required');
  const status = DISPENSE_MAP[p.status];
  if (!status) throw new Error('unknown dispense workflow status: ' + p.status);
  const cur = getPatient(id);
  if (!cur) return null;
  if (status === 'dispense_held') {
    logEvent(id, 'dispense', p.status);
    ensureTask(id, 'dispense_held', `Dispense held — ${cur.patient_first_name || 'patient'}`,
      p.pharmacy_alert, 'normal', cur.phone, cur.is_sample);
    return cur;
  }
  if (p.dispensed !== true)
    throw new Error('dispense not recorded by pharmacist — refill date refused');
  if (!p.next_refill_date)
    throw new Error('next refill date missing — refill date refused');
  db.prepare(`UPDATE patients SET status='refilled', workflow_status=?,
      next_refill_date=?, run_out_date=?, reminders_sent_json='[]',
      snoozed_until=NULL, reminders_paused=0,
      dispense_count=dispense_count+1, last_dispense_date=?,
      last_dispense_amount_pkr=?, last_fulfilment=?,
      dispensed_value_pkr=dispensed_value_pkr+?,
      patient_reply=COALESCE(?,patient_reply), pharmacy_note=COALESCE(?,pharmacy_note),
      updated_at=datetime('now') WHERE enrolment_id=?`)
    .run(p.status, p.next_refill_date, p.run_out_date || p.next_refill_date,
      p.dispense_date || null, p.amount_pkr ?? null, p.fulfilment || null,
      p.amount_pkr ?? 0, p.patient_message || null, p.pharmacy_note || null, id);
  logEvent(id, 'dispense', p.status + ' next refill ' + p.next_refill_date);
  return getPatient(id);
}
function listPatients(limit = 100, now = new Date()) {
  return db.prepare(`SELECT * FROM patients ORDER BY
    CASE status WHEN 'pharmacist_handoff' THEN 0 WHEN 'complaint' THEN 1
      WHEN 'prescription_needed' THEN 2 WHEN 'needs_details' THEN 3
      WHEN 'reorder_pickup' THEN 4 WHEN 'reorder_delivery' THEN 4 ELSE 5 END,
    next_refill_date ASC, created_at DESC LIMIT ?`).all(limit).map(r => shapePatient(r, now));
}
function listDue(limit = 100, now = new Date()) {
  return listPatients(1000, now).filter(v => v.is_due)
    .sort((a, b) => a.days_to_run_out - b.days_to_run_out)
    .slice(0, limit);
}
function stats(now = new Date()) {
  const by = {};
  for (const r of db.prepare('SELECT status, COUNT(*) c FROM patients GROUP BY status').all()) by[r.status] = r.c;
  const one = (sql, ...args) => db.prepare(sql).get(...args).c;
  const today = now.toISOString().slice(0, 10);
  const due = listDue(1000, now);
  return {
    by_status: by,
    total_patients: one('SELECT COUNT(*) c FROM patients'),
    active_patients: one(`SELECT COUNT(*) c FROM patients WHERE status IN (${ACTIVE.map(s => `'${s}'`).join(',')}) AND opted_out=0`),
    due_next_4_days: due.filter(v => v.days_to_run_out >= 0).length,
    lapsed: due.filter(v => v.days_to_run_out < 0).length,
    reorder_requests: (by.reorder_pickup || 0) + (by.reorder_delivery || 0),
    prescription_needed: by.prescription_needed || 0,
    pharmacist_handoffs: by.pharmacist_handoff || 0,
    held_enrolments: by.needs_details || 0,
    snoozed: by.snoozed || 0,
    opted_out: by.opted_out || 0,
    refills_dispensed: one('SELECT COALESCE(SUM(dispense_count),0) c FROM patients'),
    dispensed_value_pkr: one('SELECT COALESCE(SUM(dispensed_value_pkr),0) c FROM patients'),
    reminders_sent: listPatients(1000, now).reduce((a, v) => a + v.reminders_sent.length, 0),
    open_tasks: one("SELECT COUNT(*) c FROM pharmacy_tasks WHERE status='open'"),
    urgent_tasks: one("SELECT COUNT(*) c FROM pharmacy_tasks WHERE status='open' AND priority='urgent'"),
    today,
  };
}
const listEvents = (limit = 50) =>
  db.prepare('SELECT * FROM events ORDER BY id DESC LIMIT ?').all(limit);
module.exports = { db, upsertPatient, applyReminder, applyPatientReply, applyDispense,
  getPatient, listPatients, listDue, stats, listEvents, listTasks, completeTask,
  INTAKE_MAP, REPLY_MAP, DISPENSE_MAP, REMINDER_STEPS };
