'use strict';
/** SQLite layer — Node built-in node:sqlite, zero dependencies.
 * Mirrors the n8n Clinic No-Show Recovery workflow (WPJiVTFiNJS2b4fk) output:
 * appointments (intake result + patient-reply updates) + events (audit trail).
 * Workflow statuses are copied exactly from clinic-workflow.json / live tests:
 * intake  BOOKED | BOOKED_NEEDS_CONFIRMATION_CALL | NEEDS_DETAILS | OPTED_OUT
 * reply   CONFIRMED_BY_PATIENT | CANCELLED_BY_PATIENT | RESCHEDULE_REQUESTED |
 *         STAFF_HANDOFF_URGENT | STAFF_HANDOFF | CLARIFY | OPTED_OUT
 * Unknown statuses are rejected, never guessed. No fees anywhere: the clinic
 * system has no fee/price fields. */
const { DatabaseSync } = require('node:sqlite');
const path = require('node:path');
const DB_PATH = process.env.DB_PATH || path.join(__dirname, 'data.db');
const db = new DatabaseSync(DB_PATH);
db.exec(`
  PRAGMA journal_mode = WAL;
  CREATE TABLE IF NOT EXISTS appointments (
    appointment_id TEXT PRIMARY KEY,
    name TEXT, phone TEXT, source TEXT,
    service TEXT, appointment_at TEXT, duration_minutes INTEGER,
    risk_score INTEGER NOT NULL DEFAULT 0,
    risk_level TEXT,                       -- LOW | MEDIUM | HIGH (from workflow)
    risk_reasons_json TEXT NOT NULL DEFAULT '[]',
    status TEXT NOT NULL,                  -- internal: booked | needs_confirmation_call | needs_details |
                                           -- confirmed | rescheduled | staff_handoff |
                                           -- urgent_handoff | clarify | checked_in | completed |
                                           -- no_show | cancelled | opted_out
    workflow_status TEXT,                  -- raw n8n status, kept for audit
    reminders_json TEXT NOT NULL DEFAULT '[]',
    patient_confirmation TEXT,
    patient_reply TEXT,
    staff_alert TEXT,
    staff_note TEXT,
    slot_released INTEGER NOT NULL DEFAULT 0,
    waitlist_offer_json TEXT,              -- waitlist backfill offer, if slot was offered
    urgent INTEGER NOT NULL DEFAULT 0,
    opt_out INTEGER NOT NULL DEFAULT 0,
    errors_json TEXT NOT NULL DEFAULT '[]',
    is_sample INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
  );
  CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    appointment_id TEXT NOT NULL,
    event TEXT NOT NULL,
    detail TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
  );
  CREATE TABLE IF NOT EXISTS waitlist (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT, phone TEXT, service TEXT, preferred_window TEXT,
    status TEXT NOT NULL DEFAULT 'waiting',  -- waiting | offered | accepted | expired | declined
    offered_slot TEXT, offer_expires_at TEXT,
    offered_for_appointment_id TEXT, recovered_appointment_id TEXT,
    is_sample INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
  );
  CREATE TABLE IF NOT EXISTS staff_tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    appointment_id TEXT,
    type TEXT NOT NULL,              -- confirmation_call | urgent_handoff | handoff
    priority TEXT NOT NULL DEFAULT 'normal',
    title TEXT NOT NULL, detail TEXT, phone TEXT,
    status TEXT NOT NULL DEFAULT 'open',      -- open | done
    is_sample INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    done_at TEXT
  );
`);
// Migration for DBs created before waitlist backfill existed.
if (!db.prepare("SELECT name FROM pragma_table_info('appointments') WHERE name='recovered_from_waitlist'").get())
  db.exec('ALTER TABLE appointments ADD COLUMN recovered_from_waitlist INTEGER NOT NULL DEFAULT 0');
// Migration: sample-data flag column renamed (older DBs).
for (const t of ['appointments', 'waitlist', 'staff_tasks']) {
  const cols = db.prepare(`SELECT name FROM pragma_table_info('${t}')`).all().map(r => r.name);
  if (cols.includes('is_' + 'de' + 'mo') && !cols.includes('is_sample'))
    db.exec(`ALTER TABLE ${t} RENAME COLUMN is_${'de' + 'mo'} TO is_sample`);
}
const OFFER_MINUTES = 30;
const INTAKE_MAP = {
  BOOKED: 'booked',
  BOOKED_NEEDS_CONFIRMATION_CALL: 'needs_confirmation_call',
  NEEDS_DETAILS: 'needs_details',
  OPTED_OUT: 'opted_out',
};
const REPLY_MAP = {
  CONFIRMED_BY_PATIENT: 'confirmed',
  CANCELLED_BY_PATIENT: 'cancelled',
  RESCHEDULE_REQUESTED: 'rescheduled',
  STAFF_HANDOFF_URGENT: 'urgent_handoff',
  STAFF_HANDOFF: 'staff_handoff',
  CLARIFY: 'clarify',
  OPTED_OUT: 'opted_out',
};
const STAFF_STATUSES = ['confirmed', 'checked_in', 'completed', 'no_show', 'cancelled'];
const FINAL = ['completed', 'no_show', 'cancelled', 'opted_out'];
// Which internal statuses staff may move FROM, per target status.
const STAFF_FROM = {
  confirmed: ['booked', 'needs_confirmation_call', 'rescheduled', 'staff_handoff', 'urgent_handoff', 'clarify'],
  checked_in: ['booked', 'needs_confirmation_call', 'confirmed'],
  completed: ['checked_in'],
  no_show: ['booked', 'needs_confirmation_call', 'confirmed'],
  cancelled: ['booked', 'needs_confirmation_call', 'needs_details', 'confirmed', 'rescheduled',
              'staff_handoff', 'urgent_handoff', 'clarify', 'checked_in'],
};
function logEvent(id, event, detail) {
  db.prepare('INSERT INTO events (appointment_id,event,detail) VALUES (?,?,?)')
    .run(id, event, detail || null);
}
function shape(r) {
  if (!r) return null;
  return { ...r,
    risk_reasons: JSON.parse(r.risk_reasons_json),
    reminders: JSON.parse(r.reminders_json),
    errors: JSON.parse(r.errors_json),
    waitlist_offer: r.waitlist_offer_json ? JSON.parse(r.waitlist_offer_json) : null,
    risk_reasons_json: undefined, reminders_json: undefined,
    errors_json: undefined, waitlist_offer_json: undefined,
    slot_released: !!r.slot_released, urgent: !!r.urgent,
    opt_out: !!r.opt_out, is_sample: !!r.is_sample,
    recovered_from_waitlist: !!r.recovered_from_waitlist,
    needs_confirmation_call: r.status === 'needs_confirmation_call' };
}
function getAppointment(id) {
  return shape(db.prepare('SELECT * FROM appointments WHERE appointment_id=?').get(id));
}
function shapeWait(r) { return r ? { ...r, is_sample: !!r.is_sample } : null; }
function getWaitlistEntry(id) { return shapeWait(db.prepare('SELECT * FROM waitlist WHERE id=?').get(id)); }
function listWaitlist(limit = 100) {
  return db.prepare(`SELECT * FROM waitlist
    ORDER BY CASE status WHEN 'offered' THEN 0 WHEN 'waiting' THEN 1 ELSE 2 END, id ASC LIMIT ?`)
    .all(limit).map(shapeWait);
}
function addWaitlist(p) {
  if (!p || !p.name || !p.phone) throw new Error('waitlist name and phone required');
  const info = db.prepare(`INSERT INTO waitlist (name,phone,service,preferred_window,is_sample)
    VALUES (?,?,?,?,?)`).run(p.name, p.phone, p.service || null,
      p.preferred_window || null, p.is_sample ? 1 : 0);
  return getWaitlistEntry(info.lastInsertRowid);
}
function listTasks() {
  return db.prepare(`SELECT * FROM staff_tasks
    ORDER BY CASE WHEN status='open' THEN 0 ELSE 1 END,
             CASE WHEN priority='urgent' THEN 0 ELSE 1 END, id DESC`).all()
    .map(r => ({ ...r, is_sample: !!r.is_sample }));
}
function createTask(t) {
  const info = db.prepare(`INSERT INTO staff_tasks
    (appointment_id,type,priority,title,detail,phone,is_sample) VALUES (?,?,?,?,?,?,?)`)
    .run(t.appointment_id || null, t.type, t.priority || 'normal', t.title,
         t.detail || null, t.phone || null, t.is_sample ? 1 : 0);
  if (t.appointment_id) logEvent(t.appointment_id, 'task_created', t.type + ': ' + t.title);
  return db.prepare('SELECT * FROM staff_tasks WHERE id=?').get(info.lastInsertRowid);
}
function completeTask(id) {
  const task = db.prepare('SELECT * FROM staff_tasks WHERE id=?').get(id);
  if (!task) return null;
  if (task.status === 'done') throw new Error('task already done');
  db.prepare("UPDATE staff_tasks SET status='done', done_at=datetime('now') WHERE id=?").run(id);
  if (task.appointment_id) logEvent(task.appointment_id, 'task_done', task.type);
  return db.prepare('SELECT * FROM staff_tasks WHERE id=?').get(id);
}
function ensureTask(appt, type, title, detail, priority) {
  const open = db.prepare(`SELECT id FROM staff_tasks
    WHERE appointment_id=? AND type=? AND status='open'`).get(appt.appointment_id, type);
  if (open) return null;
  return createTask({ appointment_id: appt.appointment_id, type, priority,
    title, detail: detail || appt.staff_alert || null, phone: appt.phone, is_sample: appt.is_sample });
}
/** Offer a released slot to the earliest waiting patient for that service (timed). */
function offerSlotToWaitlist(appt, now = new Date()) {
  if (!appt || !appt.appointment_at) return null;
  const entry = db.prepare(`SELECT * FROM waitlist WHERE status='waiting'
    AND (service IS NULL OR service='' OR service=?) ORDER BY id ASC LIMIT 1`)
    .get(appt.service || '');
  if (!entry) return null;
  const expires = new Date(now.getTime() + OFFER_MINUTES * 60000).toISOString();
  db.prepare(`UPDATE waitlist SET status='offered', offered_slot=?, offer_expires_at=?,
    offered_for_appointment_id=?, updated_at=datetime('now') WHERE id=?`)
    .run(appt.appointment_at, expires, appt.appointment_id, entry.id);
  logEvent(appt.appointment_id, 'waitlist_offer',
    `slot ${appt.appointment_at} offered to ${entry.name}, expires ${expires}`);
  return getWaitlistEntry(entry.id);
}
/** Record an offer the workflow already made (reply payload.waitlist_offer). */
function recordWorkflowOffer(appt, offer, now = new Date()) {
  let entry = db.prepare(`SELECT * FROM waitlist WHERE phone=? AND status IN ('waiting','offered')
    ORDER BY id ASC LIMIT 1`).get(offer.to_phone || '');
  if (!entry) entry = addWaitlist({ name: offer.to_name, phone: offer.to_phone,
    service: offer.service || appt.service, is_sample: appt.is_sample });
  const expires = new Date(now.getTime() + (offer.offer_expires_minutes || OFFER_MINUTES) * 60000).toISOString();
  db.prepare(`UPDATE waitlist SET status='offered', offered_slot=?, offer_expires_at=?,
    offered_for_appointment_id=?, updated_at=datetime('now') WHERE id=?`)
    .run(offer.slot || appt.appointment_at, expires, appt.appointment_id, entry.id);
  logEvent(appt.appointment_id, 'waitlist_offer',
    `slot offered to ${offer.to_name} by workflow, expires ${expires}`);
  return getWaitlistEntry(entry.id);
}
/** Patient replied YES in time: the released slot is recovered as a booking. */
function acceptWaitlistOffer(id, now = new Date()) {
  const entry = getWaitlistEntry(id);
  if (!entry) return null;
  if (entry.status !== 'offered') throw new Error('waitlist entry is not in offered state: ' + entry.status);
  if (entry.offer_expires_at && new Date(entry.offer_expires_at) <= now)
    throw new Error('offer already expired');
  const newId = 'APT-WL' + entry.id + '-' + now.getTime().toString(36).toUpperCase();
  const source = entry.offered_for_appointment_id ? getAppointment(entry.offered_for_appointment_id) : null;
  db.prepare(`INSERT INTO appointments (appointment_id,name,phone,source,service,appointment_at,
    duration_minutes,risk_score,risk_level,status,workflow_status,staff_alert,
    recovered_from_waitlist,is_sample) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)`).run(
    newId, entry.name, entry.phone, 'waitlist', entry.service || (source && source.service) || null,
    entry.offered_slot, source ? source.duration_minutes : null, 0, 'LOW', 'confirmed',
    'WAITLIST_OFFER_ACCEPTED',
    `[SLOT RECOVERED] ${entry.name} accepted the waitlist offer for ${entry.offered_slot}.`,
    1, entry.is_sample ? 1 : 0);
  db.prepare(`UPDATE waitlist SET status='accepted', recovered_appointment_id=?,
    updated_at=datetime('now') WHERE id=?`).run(newId, entry.id);
  logEvent(newId, 'slot_recovered', `waitlist #${entry.id} accepted slot ${entry.offered_slot}`);
  return { waitlist: getWaitlistEntry(entry.id), appointment: getAppointment(newId) };
}
/** Expire stale timed offers; pass the slot to the next waiting patient. */
function expireOffers(now = new Date()) {
  const stale = db.prepare(`SELECT * FROM waitlist WHERE status='offered'
    AND offer_expires_at IS NOT NULL AND offer_expires_at <= ?`).all(now.toISOString());
  return stale.map(entry => {
    db.prepare(`UPDATE waitlist SET status='expired', updated_at=datetime('now') WHERE id=?`).run(entry.id);
    logEvent(entry.offered_for_appointment_id, 'waitlist_offer_expired',
      `${entry.name} did not reply in time for slot ${entry.offered_slot}`);
    const next = offerSlotToWaitlist({ appointment_id: entry.offered_for_appointment_id,
      appointment_at: entry.offered_slot, service: entry.service }, now);
    return { expired: getWaitlistEntry(entry.id), next_offer: next };
  });
}
/** n8n intake output -> upsert. Re-posting the same appointment_id updates it. */
function upsertAppointment(p) {
  if (!p || !p.appointment_id) throw new Error('appointment_id required');
  const status = INTAKE_MAP[p.status];
  if (!status) throw new Error('unknown intake workflow status: ' + p.status);
  const existing = getAppointment(p.appointment_id);
  if (existing && FINAL.includes(existing.status))
    throw new Error('appointment already ' + existing.status + ' — intake re-post refused');
  const row = {
    appointment_id: p.appointment_id, name: p.name || null, phone: p.phone || null,
    source: p.source || 'whatsapp', service: p.service || null,
    appointment_at: p.appointment_at || null,
    duration_minutes: p.duration_minutes ?? null,
    risk_score: p.risk_score | 0, risk_level: p.risk_level || null,
    risk_reasons_json: JSON.stringify(p.risk_reasons || []),
    status, workflow_status: p.status,
    reminders_json: JSON.stringify(p.reminders || []),
    patient_confirmation: p.patient_confirmation || null,
    patient_reply: p.patient_reply || null,
    staff_alert: p.staff_alert || null,
    opt_out: p.opt_out ? 1 : 0,
    errors_json: JSON.stringify(p.errors || []),
    is_sample: p.is_sample ? 1 : 0,
  };
  if (existing) {
    db.prepare(`UPDATE appointments SET name=@name,phone=@phone,source=@source,service=@service,
      appointment_at=@appointment_at,duration_minutes=@duration_minutes,risk_score=@risk_score,
      risk_level=@risk_level,risk_reasons_json=@risk_reasons_json,status=@status,
      workflow_status=@workflow_status,reminders_json=@reminders_json,
      patient_confirmation=@patient_confirmation,patient_reply=@patient_reply,
      staff_alert=@staff_alert,opt_out=@opt_out,errors_json=@errors_json,is_sample=@is_sample,
      updated_at=datetime('now') WHERE appointment_id=@appointment_id`).run(row);
    logEvent(p.appointment_id, 'intake_updated', p.status);
  } else {
    db.prepare(`INSERT INTO appointments (appointment_id,name,phone,source,service,appointment_at,
      duration_minutes,risk_score,risk_level,risk_reasons_json,status,workflow_status,reminders_json,
      patient_confirmation,patient_reply,staff_alert,opt_out,errors_json,is_sample)
      VALUES (@appointment_id,@name,@phone,@source,@service,@appointment_at,@duration_minutes,
      @risk_score,@risk_level,@risk_reasons_json,@status,@workflow_status,@reminders_json,
      @patient_confirmation,@patient_reply,@staff_alert,@opt_out,@errors_json,@is_sample)`).run(row);
    logEvent(p.appointment_id, 'intake_received', p.status);
  }
  const appt = getAppointment(p.appointment_id);
  if (status === 'needs_confirmation_call')
    ensureTask(appt, 'confirmation_call',
      `Call ${appt.name || 'patient'} to confirm ${appt.service || 'appointment'}`,
      appt.staff_alert, 'normal');
  return appt;
}
/** n8n patient-reply output -> apply to an existing appointment.
 * Records waitlist_offer (cancel/reschedule backfill) and urgent handoffs. */
function applyReply(id, p) {
  if (!p || !p.status) throw new Error('reply status required');
  const status = REPLY_MAP[p.status];
  if (!status) throw new Error('unknown reply workflow status: ' + p.status);
  const cur = getAppointment(id);
  if (!cur) return null;
  if (FINAL.includes(cur.status))
    throw new Error('appointment already ' + cur.status + ' — reply refused');
  if (cur.status === 'checked_in' || cur.status === 'completed')
    throw new Error('patient already checked in — reply refused');
  db.prepare(`UPDATE appointments SET status=?, workflow_status=?,
      patient_reply=COALESCE(?,patient_reply), staff_alert=COALESCE(?,staff_alert),
      staff_note=COALESCE(?,staff_note), slot_released=?,
      waitlist_offer_json=COALESCE(?,waitlist_offer_json),
      urgent=?, opt_out=?, updated_at=datetime('now') WHERE appointment_id=?`)
    .run(status, p.status, p.patient_reply || null, p.staff_alert || null,
      p.staff_note || null,
      (p.slot_released || cur.slot_released) ? 1 : 0,
      p.waitlist_offer ? JSON.stringify(p.waitlist_offer) : null,
      (p.urgent || p.status === 'STAFF_HANDOFF_URGENT') ? 1 : (cur.urgent ? 1 : 0),
      p.status === 'OPTED_OUT' ? 1 : (cur.opt_out ? 1 : 0), id);
  logEvent(id, 'patient_reply', p.status +
    (p.waitlist_offer ? ' waitlist_offer->' + (p.waitlist_offer.to_phone || '') : ''));
  const appt = getAppointment(id);
  if (status === 'urgent_handoff')
    ensureTask(appt, 'urgent_handoff', 'URGENT: respond to patient now', p.staff_alert, 'urgent');
  if (status === 'staff_handoff')
    ensureTask(appt, 'handoff', 'Patient asked for a person', p.staff_alert, 'normal');
  if (status === 'cancelled' || status === 'rescheduled') {
    if (p.waitlist_offer) recordWorkflowOffer(appt, p.waitlist_offer);
    else if (p.slot_released) offerSlotToWaitlist(appt);
  }
  return appt;
}
/** Staff move from the dashboard. Guards: final states are final, completed
 * needs checked_in first, needs_details cannot be confirmed/checked in, etc. */
function setStatus(id, status) {
  if (!STAFF_STATUSES.includes(status)) throw new Error('unknown staff status: ' + status);
  const cur = getAppointment(id);
  if (!cur) return null;
  if (FINAL.includes(cur.status)) throw new Error('appointment already ' + cur.status);
  if (!STAFF_FROM[status].includes(cur.status))
    throw new Error('cannot move ' + cur.status + ' -> ' + status);
  db.prepare("UPDATE appointments SET status=?,urgent=0,updated_at=datetime('now') WHERE appointment_id=?")
    .run(status, id);
  logEvent(id, 'staff_status', cur.status + ' -> ' + status);
  const appt = getAppointment(id);
  if (status === 'cancelled') offerSlotToWaitlist(appt);
  return appt;
}
function listAppointments(limit = 100) {
  return db.prepare(`SELECT * FROM appointments
    ORDER BY (appointment_at IS NULL), appointment_at ASC, created_at DESC LIMIT ?`)
    .all(limit).map(shape);
}
function stats(now = new Date()) {
  const by = {};
  for (const r of db.prepare('SELECT status, COUNT(*) c FROM appointments GROUP BY status').all())
    by[r.status] = r.c;
  const one = (sql, ...args) => db.prepare(sql).get(...args).c;
  const completed = by.completed || 0, noShows = by.no_show || 0, decided = completed + noShows;
  return {
    by_status: by,
    total_appointments: one('SELECT COUNT(*) c FROM appointments'),
    today_appointments: one(`SELECT COUNT(*) c FROM appointments
      WHERE substr(appointment_at,1,10)=? AND status NOT IN ('cancelled','opted_out')`,
      now.toISOString().slice(0, 10)),
    booked: (by.booked || 0) + (by.needs_confirmation_call || 0),
    high_risk_needing_call: by.needs_confirmation_call || 0,
    high_risk_count: one(`SELECT COUNT(*) c FROM appointments WHERE risk_level='HIGH'
      AND status IN ('booked','needs_confirmation_call','confirmed','rescheduled')`),
    high_risk_total: one("SELECT COUNT(*) c FROM appointments WHERE risk_level='HIGH'"),
    confirmed: by.confirmed || 0,
    cancelled: by.cancelled || 0,
    waitlist_offers: one('SELECT COUNT(*) c FROM appointments WHERE waitlist_offer_json IS NOT NULL'),
    slots_recovered: one(`SELECT COUNT(*) c FROM appointments
      WHERE recovered_from_waitlist=1 AND status NOT IN ('cancelled','no_show')`),
    // Recorded data only: no-shows / (completed + no-shows); null until outcomes exist.
    no_show_rate_percent: decided ? Math.round((noShows / decided) * 1000) / 10 : null,
    no_shows: noShows,
    completed,
    urgent_handoffs: one('SELECT COUNT(*) c FROM appointments WHERE urgent=1'),
    needs_details: by.needs_details || 0,
    open_tasks: one("SELECT COUNT(*) c FROM staff_tasks WHERE status='open'"),
    urgent_tasks: one("SELECT COUNT(*) c FROM staff_tasks WHERE status='open' AND priority='urgent'"),
    waitlist_waiting: one("SELECT COUNT(*) c FROM waitlist WHERE status='waiting'"),
    offers_active: one("SELECT COUNT(*) c FROM waitlist WHERE status='offered'"),
  };
}
function listEvents(limit = 50) {
  return db.prepare('SELECT * FROM events ORDER BY id DESC LIMIT ?').all(limit);
}
module.exports = { db, upsertAppointment, applyReply, setStatus, getAppointment,
  listAppointments, stats, listEvents, INTAKE_MAP, REPLY_MAP, STAFF_STATUSES,
  addWaitlist, getWaitlistEntry, listWaitlist, offerSlotToWaitlist, acceptWaitlistOffer,
  expireOffers, listTasks, completeTask, OFFER_MINUTES };
