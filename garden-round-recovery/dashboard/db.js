'use strict';
/** SQLite layer — Node built-in node:sqlite, zero dependencies.
 * Mirrors the n8n Garden Round Recovery workflow output exactly:
 * quote intake  QUOTE_SENT | NEEDS_DETAILS | OPTED_OUT
 * round reply   VISIT_CONFIRMED | VISIT_SKIPPED_ROUND_KEPT | RESCHEDULE_REQUESTED |
 *               BUMP_ACCEPTED | BUMP_ALTERNATIVE_REQUESTED | OWNER_ALERT_COMPLAINT |
 *               OWNER_HANDOFF | CLARIFY | OPTED_OUT
 * completion    VISIT_COMPLETED | VISIT_NOT_COMPLETED | COMPLETED_PHOTO_MISSING
 * Unknown statuses are rejected, never guessed. Prices are the workflow's
 * sourced indicative Australia ranges only; large blocks have no price until
 * the owner quotes from photos. Invoice is allowed only for a completed visit
 * with photo proof (billing guard). */
const { DatabaseSync } = require('node:sqlite');
const path = require('node:path');
const DB_PATH = process.env.DB_PATH || path.join(__dirname, 'data.db');
const db = new DatabaseSync(DB_PATH);
db.exec(`
  PRAGMA journal_mode = WAL;
  CREATE TABLE IF NOT EXISTS quotes (
    quote_id TEXT PRIMARY KEY,
    name TEXT, phone TEXT, suburb TEXT, source TEXT,
    lawn_size TEXT, service TEXT, frequency TEXT,
    has_photos INTEGER NOT NULL DEFAULT 0,
    quote_aud INTEGER, quote_low_aud INTEGER, quote_high_aud INTEGER,
    quote_label TEXT, quote_basis TEXT,
    priority TEXT, priority_score INTEGER NOT NULL DEFAULT 0,
    priority_reasons_json TEXT NOT NULL DEFAULT '[]',
    status TEXT NOT NULL,           -- quote_sent | needs_details | booked_round | declined | opted_out
    workflow_status TEXT,
    customer_reply TEXT, owner_alert TEXT,
    errors_json TEXT NOT NULL DEFAULT '[]',
    is_sample INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
  );
  CREATE TABLE IF NOT EXISTS visits (
    visit_id TEXT PRIMARY KEY,
    quote_id TEXT, name TEXT, phone TEXT, suburb TEXT,
    service TEXT, frequency TEXT, visit_date TEXT, next_visit_at TEXT,
    amount_aud INTEGER,
    status TEXT NOT NULL,           -- scheduled | confirmed | skipped_round_kept |
                                    -- reschedule_requested | bump_accepted |
                                    -- bump_alternative | complaint | owner_handoff |
                                    -- clarify | completed | not_completed |
                                    -- photo_missing | opted_out
    workflow_status TEXT,
    customer_reply TEXT, owner_alert TEXT, owner_note TEXT,
    photo_proof INTEGER NOT NULL DEFAULT 0,
    invoice_allowed INTEGER NOT NULL DEFAULT 0,
    review_requested INTEGER NOT NULL DEFAULT 0,
    urgent INTEGER NOT NULL DEFAULT 0,
    is_sample INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
  );
  CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ref_id TEXT NOT NULL, event TEXT NOT NULL, detail TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
  );
  CREATE TABLE IF NOT EXISTS owner_tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ref_id TEXT, type TEXT NOT NULL, priority TEXT NOT NULL DEFAULT 'normal',
    title TEXT NOT NULL, detail TEXT, phone TEXT,
    status TEXT NOT NULL DEFAULT 'open',
    is_sample INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now')), done_at TEXT
  );
`);
const QUOTE_MAP = { QUOTE_SENT: 'quote_sent', NEEDS_DETAILS: 'needs_details', OPTED_OUT: 'opted_out' };
const REPLY_MAP = {
  VISIT_CONFIRMED: 'confirmed', VISIT_SKIPPED_ROUND_KEPT: 'skipped_round_kept',
  RESCHEDULE_REQUESTED: 'reschedule_requested', BUMP_ACCEPTED: 'bump_accepted',
  BUMP_ALTERNATIVE_REQUESTED: 'bump_alternative', OWNER_ALERT_COMPLAINT: 'complaint',
  OWNER_HANDOFF: 'owner_handoff', CLARIFY: 'clarify', OPTED_OUT: 'opted_out',
};
const COMPLETE_MAP = {
  VISIT_COMPLETED: 'completed', VISIT_NOT_COMPLETED: 'not_completed',
  COMPLETED_PHOTO_MISSING: 'photo_missing',
};
const FINAL_VISIT = ['completed', 'skipped_round_kept', 'opted_out'];
function logEvent(id, event, detail) {
  db.prepare('INSERT INTO events (ref_id,event,detail) VALUES (?,?,?)').run(id, event, detail || null);
}
function shapeQuote(r) {
  if (!r) return null;
  return { ...r, priority_reasons: JSON.parse(r.priority_reasons_json),
    errors: JSON.parse(r.errors_json),
    priority_reasons_json: undefined, errors_json: undefined,
    has_photos: !!r.has_photos, is_sample: !!r.is_sample,
    owner_to_price: r.status === 'quote_sent' && r.quote_aud == null && r.quote_low_aud == null };
}
function shapeVisit(r) {
  if (!r) return null;
  return { ...r, photo_proof: !!r.photo_proof, invoice_allowed: !!r.invoice_allowed,
    review_requested: !!r.review_requested, urgent: !!r.urgent, is_sample: !!r.is_sample };
}
const getQuote = id => shapeQuote(db.prepare('SELECT * FROM quotes WHERE quote_id=?').get(id));
const getVisit = id => shapeVisit(db.prepare('SELECT * FROM visits WHERE visit_id=?').get(id));
function listTasks() {
  return db.prepare(`SELECT * FROM owner_tasks
    ORDER BY CASE WHEN status='open' THEN 0 ELSE 1 END,
             CASE WHEN priority='urgent' THEN 0 ELSE 1 END, id DESC`).all()
    .map(r => ({ ...r, is_sample: !!r.is_sample }));
}
function createTask(t) {
  const info = db.prepare(`INSERT INTO owner_tasks (ref_id,type,priority,title,detail,phone,is_sample)
    VALUES (?,?,?,?,?,?,?)`).run(t.ref_id || null, t.type, t.priority || 'normal', t.title,
      t.detail || null, t.phone || null, t.is_sample ? 1 : 0);
  if (t.ref_id) logEvent(t.ref_id, 'task_created', t.type + ': ' + t.title);
  return db.prepare('SELECT * FROM owner_tasks WHERE id=?').get(info.lastInsertRowid);
}
function ensureTask(ref, type, title, detail, priority, phone, isSample) {
  if (db.prepare(`SELECT id FROM owner_tasks WHERE ref_id=? AND type=? AND status='open'`).get(ref, type))
    return null;
  return createTask({ ref_id: ref, type, title, detail, priority, phone, is_sample: isSample });
}
function completeTask(id) {
  const task = db.prepare('SELECT * FROM owner_tasks WHERE id=?').get(id);
  if (!task) return null;
  if (task.status === 'done') throw new Error('task already done');
  db.prepare("UPDATE owner_tasks SET status='done', done_at=datetime('now') WHERE id=?").run(id);
  if (task.ref_id) logEvent(task.ref_id, 'task_done', task.type);
  return db.prepare('SELECT * FROM owner_tasks WHERE id=?').get(id);
}
/** n8n quote output -> upsert. HOT quotes and owner-to-price quotes raise a task. */
function upsertQuote(p) {
  if (!p || !p.quote_id) throw new Error('quote_id required');
  const status = QUOTE_MAP[p.status];
  if (!status) throw new Error('unknown quote workflow status: ' + p.status);
  const existing = getQuote(p.quote_id);
  if (existing && ['booked_round', 'declined'].includes(existing.status))
    throw new Error('quote already ' + existing.status + ' — intake re-post refused');
  const range = Array.isArray(p.quote_range_aud) ? p.quote_range_aud : [];
  const row = {
    quote_id: p.quote_id, name: p.name || null, phone: p.phone || null,
    suburb: p.suburb || null, source: p.source || 'whatsapp',
    lawn_size: p.lawn_size || null, service: p.service || null,
    frequency: p.frequency || null, has_photos: p.has_photos ? 1 : 0,
    quote_aud: p.quote_aud ?? null, quote_low_aud: range[0] ?? null,
    quote_high_aud: range[1] ?? null, quote_label: p.quote_label || null,
    quote_basis: p.quote_basis || null, priority: p.priority || null,
    priority_score: p.priority_score | 0,
    priority_reasons_json: JSON.stringify(p.priority_reasons || []),
    status, workflow_status: p.status,
    customer_reply: p.customer_reply || null, owner_alert: p.owner_alert || null,
    errors_json: JSON.stringify(p.errors || []), is_sample: p.is_sample ? 1 : 0,
  };
  const cols = Object.keys(row);
  if (existing) {
    db.prepare(`UPDATE quotes SET ${cols.filter(c => c !== 'quote_id')
      .map(c => c + '=@' + c).join(',')}, updated_at=datetime('now') WHERE quote_id=@quote_id`).run(row);
    logEvent(p.quote_id, 'quote_updated', p.status);
  } else {
    db.prepare(`INSERT INTO quotes (${cols.join(',')}) VALUES (${cols.map(c => '@' + c).join(',')})`).run(row);
    logEvent(p.quote_id, 'quote_received', p.status);
  }
  const q = getQuote(p.quote_id);
  if (status === 'quote_sent' && q.priority === 'HOT')
    ensureTask(q.quote_id, 'hot_quote', `Call ${q.name || 'customer'} — hot quote, ${q.suburb || ''}`,
      q.owner_alert, 'normal', q.phone, q.is_sample);
  if (q.owner_to_price)
    ensureTask(q.quote_id, 'price_from_photos', `Price ${q.name || 'customer'} from photos — large block`,
      q.owner_alert, 'normal', q.phone, q.is_sample);
  return q;
}
/** Owner books a quote onto the round: creates the first scheduled visit. */
function bookQuote(id, opts = {}) {
  const q = getQuote(id);
  if (!q) return null;
  if (q.status !== 'quote_sent') throw new Error('only a sent quote can be booked, not ' + q.status);
  const visitId = opts.visit_id || ('VIS-' + id.replace(/^GRD-/, ''));
  if (getVisit(visitId)) throw new Error('visit already exists: ' + visitId);
  db.prepare("UPDATE quotes SET status='booked_round', updated_at=datetime('now') WHERE quote_id=?").run(id);
  db.prepare(`INSERT INTO visits (visit_id,quote_id,name,phone,suburb,service,frequency,
    visit_date,next_visit_at,amount_aud,status,is_sample) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)`)
    .run(visitId, id, q.name, q.phone, q.suburb, q.service, q.frequency,
      opts.visit_date || null, opts.next_visit_at || null,
      opts.amount_aud ?? q.quote_aud ?? null, 'scheduled', q.is_sample ? 1 : 0);
  logEvent(id, 'quote_booked', 'visit ' + visitId + (opts.visit_date ? ' on ' + opts.visit_date : ''));
  logEvent(visitId, 'visit_scheduled', q.service + ' ' + q.frequency);
  return { quote: getQuote(id), visit: getVisit(visitId) };
}
function declineQuote(id) {
  const q = getQuote(id);
  if (!q) return null;
  if (['booked_round', 'declined'].includes(q.status)) throw new Error('quote already ' + q.status);
  db.prepare("UPDATE quotes SET status='declined', updated_at=datetime('now') WHERE quote_id=?").run(id);
  logEvent(id, 'quote_declined', null);
  return getQuote(id);
}
/** Create a round visit directly (existing round members). */
function addVisit(p) {
  if (!p || !p.visit_id) throw new Error('visit_id required');
  if (getVisit(p.visit_id)) throw new Error('visit already exists: ' + p.visit_id);
  db.prepare(`INSERT INTO visits (visit_id,quote_id,name,phone,suburb,service,frequency,
    visit_date,next_visit_at,amount_aud,status,is_sample) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)`)
    .run(p.visit_id, p.quote_id || null, p.name || null, p.phone || null, p.suburb || null,
      p.service || 'mow', p.frequency || 'fortnightly', p.visit_date || null,
      p.next_visit_at || null, p.amount_aud ?? null, 'scheduled', p.is_sample ? 1 : 0);
  logEvent(p.visit_id, 'visit_scheduled', (p.service || 'mow') + ' ' + (p.frequency || 'fortnightly'));
  return getVisit(p.visit_id);
}
/** n8n round-reply output -> apply. Skipping keeps the round; complaint is urgent. */
function applyReply(id, p) {
  if (!p || !p.status) throw new Error('reply status required');
  const status = REPLY_MAP[p.status];
  if (!status) throw new Error('unknown round reply workflow status: ' + p.status);
  const cur = getVisit(id);
  if (!cur) return null;
  if (FINAL_VISIT.includes(cur.status)) throw new Error('visit already ' + cur.status + ' — reply refused');
  db.prepare(`UPDATE visits SET status=?, workflow_status=?,
      visit_date=COALESCE(?,visit_date), next_visit_at=COALESCE(?,next_visit_at),
      customer_reply=COALESCE(?,customer_reply), owner_alert=COALESCE(?,owner_alert),
      owner_note=COALESCE(?,owner_note), urgent=?, updated_at=datetime('now') WHERE visit_id=?`)
    .run(status, p.status, p.visit_date || null, p.next_visit_at || null,
      p.customer_reply || null, p.owner_alert || null, p.owner_note || null,
      (p.urgent || p.status === 'OWNER_ALERT_COMPLAINT') ? 1 : (cur.urgent ? 1 : 0), id);
  logEvent(id, 'round_reply', p.status);
  const v = getVisit(id);
  if (status === 'complaint')
    ensureTask(id, 'complaint', 'URGENT: call customer about complaint', p.owner_alert, 'urgent', v.phone, v.is_sample);
  if (status === 'owner_handoff')
    ensureTask(id, 'handoff', 'Customer asked for the owner', p.owner_alert, 'normal', v.phone, v.is_sample);
  if (status === 'reschedule_requested' || status === 'bump_alternative')
    ensureTask(id, 'reschedule', `Find a new day for ${v.name || 'customer'}`, p.owner_alert, 'normal', v.phone, v.is_sample);
  return v;
}
/** n8n visit-complete output -> billing guard. Invoice only when the workflow
 * says invoice_allowed (completed + photo proof); anything else holds it. */
function applyCompletion(id, p) {
  if (!p || !p.status) throw new Error('completion status required');
  const status = COMPLETE_MAP[p.status];
  if (!status) throw new Error('unknown completion workflow status: ' + p.status);
  const cur = getVisit(id);
  if (!cur) return null;
  if (cur.status === 'completed') throw new Error('visit already completed — completion refused');
  if (cur.status === 'skipped_round_kept' || cur.status === 'opted_out')
    throw new Error('visit already ' + cur.status + ' — completion refused');
  const invoiceAllowed = status === 'completed' && p.invoice_allowed === true;
  db.prepare(`UPDATE visits SET status=?, workflow_status=?, photo_proof=?,
      invoice_allowed=?, review_requested=?, amount_aud=COALESCE(?,amount_aud),
      customer_reply=COALESCE(?,customer_reply), owner_alert=COALESCE(?,owner_alert),
      owner_note=COALESCE(?,owner_note), updated_at=datetime('now') WHERE visit_id=?`)
    .run(status, p.status, p.photo_proof ? 1 : 0, invoiceAllowed ? 1 : 0,
      p.review_request ? 1 : 0, p.invoice_amount_aud ?? null,
      p.customer_message || null, p.owner_alert || null, p.owner_note || null, id);
  logEvent(id, 'visit_completion', p.status + (invoiceAllowed ? ' invoice_allowed' : ' invoice_held'));
  const v = getVisit(id);
  if (status === 'photo_missing')
    ensureTask(id, 'photo_proof', 'Add after photo — invoice held', p.owner_alert, 'normal', v.phone, v.is_sample);
  if (status === 'not_completed')
    ensureTask(id, 'rebook_visit', `Rebook missed visit for ${v.name || 'customer'} — not charged`,
      p.owner_alert, 'normal', v.phone, v.is_sample);
  return v;
}
function listQuotes(limit = 100) {
  return db.prepare(`SELECT * FROM quotes ORDER BY
    CASE status WHEN 'quote_sent' THEN 0 WHEN 'needs_details' THEN 1 ELSE 2 END,
    priority_score DESC, created_at DESC LIMIT ?`).all(limit).map(shapeQuote);
}
function listVisits(limit = 100) {
  return db.prepare(`SELECT * FROM visits ORDER BY (visit_date IS NULL), visit_date ASC,
    created_at DESC LIMIT ?`).all(limit).map(shapeVisit);
}
function stats(now = new Date()) {
  const by = {}, byQuote = {};
  for (const r of db.prepare('SELECT status, COUNT(*) c FROM visits GROUP BY status').all()) by[r.status] = r.c;
  for (const r of db.prepare('SELECT status, COUNT(*) c FROM quotes GROUP BY status').all()) byQuote[r.status] = r.c;
  const one = (sql, ...args) => db.prepare(sql).get(...args).c;
  const today = now.toISOString().slice(0, 10);
  return {
    by_status: by, by_quote_status: byQuote,
    visits_today: one(`SELECT COUNT(*) c FROM visits WHERE substr(visit_date,1,10)=?
      AND status NOT IN ('skipped_round_kept','opted_out')`, today),
    confirmed: (by.confirmed || 0) + (by.bump_accepted || 0),
    scheduled: by.scheduled || 0,
    skipped_round_kept: by.skipped_round_kept || 0,
    completed: by.completed || 0,
    invoice_held: one(`SELECT COUNT(*) c FROM visits
      WHERE status IN ('photo_missing','not_completed') AND invoice_allowed=0`),
    invoice_ready_aud: one(`SELECT COALESCE(SUM(amount_aud),0) c FROM visits
      WHERE invoice_allowed=1 AND amount_aud IS NOT NULL`),
    hot_quotes: one(`SELECT COUNT(*) c FROM quotes WHERE priority='HOT' AND status='quote_sent'`),
    quotes_waiting: byQuote.quote_sent || 0,
    owner_to_price: one(`SELECT COUNT(*) c FROM quotes WHERE status='quote_sent'
      AND quote_aud IS NULL AND quote_low_aud IS NULL`),
    round_members: one(`SELECT COUNT(DISTINCT phone) c FROM visits
      WHERE frequency IN ('weekly','fortnightly') AND status NOT IN ('opted_out')`),
    open_tasks: one("SELECT COUNT(*) c FROM owner_tasks WHERE status='open'"),
    urgent_tasks: one("SELECT COUNT(*) c FROM owner_tasks WHERE status='open' AND priority='urgent'"),
  };
}
const listEvents = (limit = 50) =>
  db.prepare('SELECT * FROM events ORDER BY id DESC LIMIT ?').all(limit);
module.exports = { db, upsertQuote, bookQuote, declineQuote, addVisit, applyReply,
  applyCompletion, getQuote, getVisit, listQuotes, listVisits, stats, listEvents,
  listTasks, completeTask, QUOTE_MAP, REPLY_MAP, COMPLETE_MAP };
