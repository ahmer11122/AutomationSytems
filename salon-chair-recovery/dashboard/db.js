'use strict';
/** SQLite layer — Node built-in node:sqlite, zero dependencies.
 * Rules come from ../engine.js (single source of truth): reminder windows,
 * reply parsing incl. Roman Urdu, waitlist matching with atomic slot lock,
 * rebook intervals, lapsed win-back max 2, deposit flag staff-decided,
 * menu-only pricing, STOP + quiet hours. Prices always come from the
 * salon's own menu table; a missing menu row means staff quote, never a
 * guessed price. The system never charges a deposit and never
 * double-books: a freed slot is claimed inside a transaction. */
const { DatabaseSync } = require('node:sqlite');
const path = require('node:path');
const engine = require('../engine');

const DB_PATH = process.env.DB_PATH || path.join(__dirname, 'data.db');
const db = new DatabaseSync(DB_PATH);
db.exec(`
  PRAGMA journal_mode = WAL;
  CREATE TABLE IF NOT EXISTS menu (
    service_id TEXT NOT NULL, stylist_level TEXT NOT NULL,
    service_family TEXT NOT NULL, label TEXT NOT NULL,
    price_pkr INTEGER NOT NULL,
    PRIMARY KEY (service_id, stylist_level)
  );
  CREATE TABLE IF NOT EXISTS clients (
    phone TEXT PRIMARY KEY, name TEXT,
    no_show_count INTEGER NOT NULL DEFAULT 0,
    opted_out INTEGER NOT NULL DEFAULT 0,
    last_visit_ms INTEGER, winback_touches INTEGER NOT NULL DEFAULT 0,
    is_sample INTEGER NOT NULL DEFAULT 0
  );
  CREATE TABLE IF NOT EXISTS appointments (
    appointment_id TEXT PRIMARY KEY,
    client_name TEXT, phone TEXT, service_id TEXT, service_family TEXT,
    stylist_id TEXT, stylist_level TEXT, start_ms INTEGER,
    price_pkr INTEGER, status TEXT NOT NULL,
    reminded24h INTEGER NOT NULL DEFAULT 0,
    reminded2h INTEGER NOT NULL DEFAULT 0,
    slot_status TEXT, offer_expires_ms INTEGER, locked_by TEXT,
    deposit_flag TEXT, errors_json TEXT NOT NULL DEFAULT '[]',
    is_sample INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
  );
  CREATE TABLE IF NOT EXISTS waitlist (
    waitlist_id TEXT PRIMARY KEY,
    client_name TEXT, phone TEXT, service_family TEXT, stylist_id TEXT,
    earliest_ms INTEGER, latest_ms INTEGER, joined_ms INTEGER,
    status TEXT NOT NULL DEFAULT 'waiting',
    offered_appointment_id TEXT,
    is_sample INTEGER NOT NULL DEFAULT 0
  );
  CREATE TABLE IF NOT EXISTS salon_tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ref_id TEXT, type TEXT NOT NULL, priority TEXT NOT NULL DEFAULT 'normal',
    title TEXT NOT NULL, detail TEXT, phone TEXT,
    status TEXT NOT NULL DEFAULT 'open',
    is_sample INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
  );
  CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ref_id TEXT NOT NULL, event TEXT NOT NULL, detail TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
  );
`);

function logEvent(ref, event, detail) {
  db.prepare('INSERT INTO events (ref_id,event,detail) VALUES (?,?,?)')
    .run(ref, event, detail || null);
}
function createTask(t) {
  const r = db.prepare(`INSERT INTO salon_tasks (ref_id,type,priority,title,detail,phone,is_sample)
    VALUES (?,?,?,?,?,?,?)`).run(t.ref_id || null, t.type, t.priority || 'normal',
    t.title, t.detail || null, t.phone || null, t.is_sample ? 1 : 0);
  return Number(r.lastInsertRowid);
}
function ensureTask(ref, type, title, priority, phone, isSample) {
  const open = db.prepare("SELECT id FROM salon_tasks WHERE ref_id=? AND type=? AND status='open'")
    .get(ref, type);
  if (open) return open.id;
  return createTask({ ref_id: ref, type, title, priority, phone, is_sample: isSample });
}
function listTasks(limit = 100) {
  return db.prepare('SELECT * FROM salon_tasks ORDER BY status, id DESC LIMIT ?').all(limit);
}
function completeTask(id) {
  const t = db.prepare('SELECT * FROM salon_tasks WHERE id=?').get(id);
  if (!t) return null;
  db.prepare("UPDATE salon_tasks SET status='done' WHERE id=?").run(id);
  logEvent(t.ref_id || ('task-' + id), 'task_done', t.title);
  return db.prepare('SELECT * FROM salon_tasks WHERE id=?').get(id);
}
function listEvents(limit = 100) {
  return db.prepare('SELECT * FROM events ORDER BY id DESC LIMIT ?').all(limit);
}
function menuRows() { return db.prepare('SELECT * FROM menu ORDER BY service_id, stylist_level').all(); }
function upsertMenu(m) {
  if (!m.service_id || !m.stylist_level || !Number.isInteger(m.price_pkr))
    throw new Error('menu row needs service_id, stylist_level, integer price_pkr');
  db.prepare(`INSERT INTO menu (service_id,stylist_level,service_family,label,price_pkr)
    VALUES (?,?,?,?,?) ON CONFLICT(service_id,stylist_level) DO UPDATE SET
    service_family=excluded.service_family,label=excluded.label,price_pkr=excluded.price_pkr`)
    .run(m.service_id, m.stylist_level, m.service_family || m.service_id,
      m.label || m.service_id, m.price_pkr);
  return menuRows();
}
function shapeAppt(r, nowMs = Date.now()) {
  if (!r) return null;
  const a = { ...r, errors: JSON.parse(r.errors_json || '[]') };
  a.reminder_due = engine.reminderDue(
    { status: r.status, startMs: r.start_ms, reminded24h: !!r.reminded24h, reminded2h: !!r.reminded2h },
    nowMs);
  return a;
}
function getAppt(id) {
  return shapeAppt(db.prepare('SELECT * FROM appointments WHERE appointment_id=?').get(id));
}
function upsertClient(phone, name, isSample) {
  if (!phone) return null;
  db.prepare(`INSERT INTO clients (phone,name,is_sample) VALUES (?,?,?)
    ON CONFLICT(phone) DO UPDATE SET name=COALESCE(excluded.name,clients.name)`)
    .run(phone, name || null, isSample ? 1 : 0);
  return db.prepare('SELECT * FROM clients WHERE phone=?').get(phone);
}

const STATUSES = ['booked', 'confirmed', 'reschedule_requested', 'cancelled',
  'no_show', 'completed', 'handoff', 'opted_out', 'needs_details'];

function upsertAppointment(p) {
  if (!p.appointment_id) throw new Error('appointment_id required');
  const errors = [];
  if (!p.client_name) errors.push('client name missing');
  if (!p.phone) errors.push('phone missing');
  if (!p.service_family || !engine.SERVICE_INTERVAL_DAYS[p.service_family])
    errors.push('unknown service family');
  if (!Number.isFinite(p.start_ms)) errors.push('start time missing');
  const menu = menuRows().map(m => ({ serviceId: m.service_id, stylistLevel: m.stylist_level, pricePkr: m.price_pkr }));
  const price = (p.service_id && p.stylist_level)
    ? engine.priceFor(menu, p.service_id, p.stylist_level) : null;
  const client = upsertClient(p.phone, p.client_name, p.is_sample);
  const deposit = client ? engine.depositFlag({ noShowCount: client.no_show_count }) : null;
  const status = errors.length ? 'needs_details'
    : (STATUSES.includes(p.status) ? p.status : 'booked');
  db.prepare(`INSERT INTO appointments (appointment_id,client_name,phone,service_id,
      service_family,stylist_id,stylist_level,start_ms,price_pkr,status,deposit_flag,errors_json,is_sample)
    VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
    ON CONFLICT(appointment_id) DO UPDATE SET client_name=excluded.client_name,
      phone=excluded.phone,service_id=excluded.service_id,service_family=excluded.service_family,
      stylist_id=excluded.stylist_id,stylist_level=excluded.stylist_level,start_ms=excluded.start_ms,
      price_pkr=excluded.price_pkr,status=excluded.status,deposit_flag=excluded.deposit_flag,
      errors_json=excluded.errors_json,updated_at=datetime('now')`)
    .run(p.appointment_id, p.client_name || null, p.phone || null, p.service_id || null,
      p.service_family || null, p.stylist_id || null, p.stylist_level || null,
      Number.isFinite(p.start_ms) ? p.start_ms : null, price, status, deposit,
      JSON.stringify(errors), p.is_sample ? 1 : 0);
  logEvent(p.appointment_id, 'appointment_' + status,
    errors.length ? 'Held: ' + errors.join('; ') : (price == null ? 'No menu price — staff quote' : 'Menu price Rs ' + price));
  if (errors.length) ensureTask(p.appointment_id, 'fix_details',
    'Fix booking details: ' + errors.join('; '), 'normal', p.phone, p.is_sample);
  if (deposit) ensureTask(p.appointment_id, 'deposit_decision',
    'Repeat no-show — staff decide on deposit (system never charges)', 'normal', p.phone, p.is_sample);
  return getAppt(p.appointment_id);
}

function markReminder(id, kind) {
  const a = getAppt(id);
  if (!a) return null;
  const col = kind === 'T-2h' ? 'reminded2h' : 'reminded24h';
  db.prepare(`UPDATE appointments SET ${col}=1, updated_at=datetime('now') WHERE appointment_id=?`).run(id);
  logEvent(id, 'reminder_sent', kind + ' reminder sent');
  return getAppt(id);
}

/** Cancel/no-show frees the slot and offers it to matching waitlist clients. */
function freeSlotAndOffer(a, nowMs) {
  const offerExpiresMs = nowMs + 30 * 60000;
  db.prepare(`UPDATE appointments SET slot_status='open', offer_expires_ms=?, locked_by=NULL,
    updated_at=datetime('now') WHERE appointment_id=?`).run(offerExpiresMs, a.appointment_id);
  const waiting = db.prepare("SELECT * FROM waitlist WHERE status='waiting'").all()
    .map(w => ({ ...w, clientId: w.waitlist_id, serviceFamily: w.service_family,
      stylistId: w.stylist_id, earliestMs: w.earliest_ms, latestMs: w.latest_ms,
      joinedMs: w.joined_ms, optedOut: false }));
  const slot = { serviceFamily: a.service_family, stylistId: a.stylist_id,
    startMs: a.start_ms, status: 'open', offerExpiresMs };
  const matched = engine.matchWaitlist(slot, waiting);
  for (const w of matched) {
    db.prepare("UPDATE waitlist SET status='offered', offered_appointment_id=? WHERE waitlist_id=?")
      .run(a.appointment_id, w.waitlist_id);
    logEvent(a.appointment_id, 'waitlist_offered',
      'Freed slot offered to ' + (w.client_name || w.waitlist_id));
  }
  if (!matched.length) logEvent(a.appointment_id, 'slot_open_no_waitlist',
    'Slot freed, no matching waitlist client');
  return matched.map(w => w.waitlist_id);
}

function applyReply(id, p, nowMs = Date.now()) {
  const a = getAppt(id);
  if (!a) return null;
  const kind = engine.parseReply(p.text);
  let offers = [];
  if (kind === 'confirm') {
    db.prepare("UPDATE appointments SET status='confirmed',updated_at=datetime('now') WHERE appointment_id=?").run(id);
    logEvent(id, 'client_confirmed', 'Client confirmed');
  } else if (kind === 'cancel') {
    db.prepare("UPDATE appointments SET status='cancelled',updated_at=datetime('now') WHERE appointment_id=?").run(id);
    logEvent(id, 'client_cancelled', 'Client cancelled');
    offers = freeSlotAndOffer(getAppt(id), nowMs);
  } else if (kind === 'reschedule') {
    db.prepare("UPDATE appointments SET status='reschedule_requested',updated_at=datetime('now') WHERE appointment_id=?").run(id);
    ensureTask(id, 'reschedule', 'Client wants a new time — staff confirm the new slot', 'normal', a.phone, a.is_sample);
    logEvent(id, 'reschedule_requested', 'Client asked to reschedule');
  } else if (kind === 'handoff') {
    db.prepare("UPDATE appointments SET status='handoff',updated_at=datetime('now') WHERE appointment_id=?").run(id);
    ensureTask(id, 'staff_handoff', 'Complaint / allergy / party request — staff handle personally', 'urgent', a.phone, a.is_sample);
    logEvent(id, 'staff_handoff', 'Sent to staff, no automated reply');
  } else if (kind === 'stop') {
    db.prepare("UPDATE appointments SET status='opted_out',updated_at=datetime('now') WHERE appointment_id=?").run(id);
    if (a.phone) db.prepare('UPDATE clients SET opted_out=1 WHERE phone=?').run(a.phone);
    logEvent(id, 'opted_out', 'STOP received — no more messages');
  } else {
    ensureTask(id, 'clarify', 'Unclear client reply — staff read and respond', 'normal', a.phone, a.is_sample);
    logEvent(id, 'clarify_reply', 'Reply not recognised, nothing guessed');
  }
  return { appointment: getAppt(id), reply: kind, offers };
}

function markNoShow(id, nowMs = Date.now()) {
  const a = getAppt(id);
  if (!a) return null;
  db.prepare("UPDATE appointments SET status='no_show',updated_at=datetime('now') WHERE appointment_id=?").run(id);
  if (a.phone) db.prepare('UPDATE clients SET no_show_count=no_show_count+1 WHERE phone=?').run(a.phone);
  logEvent(id, 'no_show', 'Client did not arrive');
  const offers = freeSlotAndOffer(getAppt(id), nowMs);
  return { appointment: getAppt(id), offers };
}

function completeAppointment(id, nowMs = Date.now()) {
  const a = getAppt(id);
  if (!a) return null;
  db.prepare("UPDATE appointments SET status='completed',updated_at=datetime('now') WHERE appointment_id=?").run(id);
  if (a.phone) db.prepare('UPDATE clients SET last_visit_ms=?, winback_touches=0 WHERE phone=?')
    .run(nowMs, a.phone);
  const interval = engine.SERVICE_INTERVAL_DAYS[a.service_family];
  logEvent(id, 'completed', interval
    ? 'Visit completed — rebook nudge due in ' + (interval - 5) + ' days if not rebooked'
    : 'Visit completed');
  return getAppt(id);
}

function addWaitlist(p) {
  if (!p.waitlist_id) throw new Error('waitlist_id required');
  upsertClient(p.phone, p.client_name, p.is_sample);
  const client = p.phone ? db.prepare('SELECT * FROM clients WHERE phone=?').get(p.phone) : null;
  const status = client && client.opted_out ? 'opted_out' : 'waiting';
  db.prepare(`INSERT INTO waitlist (waitlist_id,client_name,phone,service_family,stylist_id,
      earliest_ms,latest_ms,joined_ms,status,is_sample) VALUES (?,?,?,?,?,?,?,?,?,?)
    ON CONFLICT(waitlist_id) DO UPDATE SET client_name=excluded.client_name,phone=excluded.phone,
      service_family=excluded.service_family,stylist_id=excluded.stylist_id,
      earliest_ms=excluded.earliest_ms,latest_ms=excluded.latest_ms,status=excluded.status`)
    .run(p.waitlist_id, p.client_name || null, p.phone || null, p.service_family || null,
      p.stylist_id || null, p.earliest_ms ?? null, p.latest_ms ?? null,
      p.joined_ms ?? Date.now(), status, p.is_sample ? 1 : 0);
  logEvent(p.waitlist_id, 'waitlist_' + status, 'Joined waitlist for ' + (p.service_family || 'service'));
  return db.prepare('SELECT * FROM waitlist WHERE waitlist_id=?').get(p.waitlist_id);
}

/** First YES locks the freed slot. Transactional: no double-booking. */
function claimSlot(appointmentId, waitlistId, nowMs = Date.now()) {
  db.exec('BEGIN IMMEDIATE');
  try {
    const a = db.prepare('SELECT * FROM appointments WHERE appointment_id=?').get(appointmentId);
    if (!a) { db.exec('ROLLBACK'); return { ok: false, reason: 'appointment_not_found' }; }
    const slot = { status: a.slot_status || 'closed', offerExpiresMs: a.offer_expires_ms || 0 };
    const res = engine.claimSlot(slot, waitlistId, nowMs);
    if (!res.ok) { db.exec('ROLLBACK'); return res; }
    const w = db.prepare('SELECT * FROM waitlist WHERE waitlist_id=?').get(waitlistId);
    if (!w || w.offered_appointment_id !== appointmentId) {
      db.exec('ROLLBACK'); return { ok: false, reason: 'not_offered' };
    }
    db.prepare(`UPDATE appointments SET slot_status='locked', locked_by=?, status='booked',
      client_name=?, phone=?, updated_at=datetime('now') WHERE appointment_id=?`)
      .run(waitlistId, w.client_name, w.phone, appointmentId);
    db.prepare("UPDATE waitlist SET status='booked' WHERE waitlist_id=?").run(waitlistId);
    db.prepare(`UPDATE waitlist SET status='waiting', offered_appointment_id=NULL
      WHERE offered_appointment_id=? AND status='offered'`).run(appointmentId);
    logEvent(appointmentId, 'slot_recovered',
      'Freed slot booked by ' + (w.client_name || waitlistId) + ' from waitlist');
    db.exec('COMMIT');
    return { ok: true, appointment: getAppt(appointmentId) };
  } catch (e) { db.exec('ROLLBACK'); throw e; }
}

function listAppointments(limit = 100) {
  return db.prepare('SELECT * FROM appointments ORDER BY start_ms IS NULL, start_ms LIMIT ?')
    .all(limit).map(r => shapeAppt(r));
}
function listWaitlist(limit = 100) {
  return db.prepare('SELECT * FROM waitlist ORDER BY joined_ms LIMIT ?').all(limit);
}
function stats(nowMs = Date.now()) {
  const rows = db.prepare('SELECT status, COUNT(*) n FROM appointments GROUP BY status').all();
  const byStatus = {}; rows.forEach(r => { byStatus[r.status] = r.n; });
  const one = sql => db.prepare(sql).get().n;
  const today = listAppointments(500).filter(a =>
    a.start_ms && Math.abs(a.start_ms - nowMs) < 86400000 &&
    ['booked', 'confirmed'].includes(a.status)).length;
  return {
    by_status: byStatus,
    upcoming: (byStatus.booked || 0) + (byStatus.confirmed || 0),
    today,
    open_slots: one("SELECT COUNT(*) n FROM appointments WHERE slot_status='open'"),
    recovered_slots: one("SELECT COUNT(*) n FROM appointments WHERE slot_status='locked'"),
    waiting: one("SELECT COUNT(*) n FROM waitlist WHERE status IN ('waiting','offered')"),
    handoffs: byStatus.handoff || 0,
    open_tasks: one("SELECT COUNT(*) n FROM salon_tasks WHERE status='open'"),
    urgent_tasks: one("SELECT COUNT(*) n FROM salon_tasks WHERE status='open' AND priority='urgent'"),
  };
}

module.exports = { db, upsertMenu, menuRows, upsertAppointment, getAppt, markReminder,
  applyReply, markNoShow, completeAppointment, addWaitlist, claimSlot,
  listAppointments, listWaitlist, listTasks, completeTask, listEvents, stats };
