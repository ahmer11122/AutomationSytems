'use strict';
/** SQLite layer — Node built-in node:sqlite, zero dependencies.
 * Mirrors the n8n Auto Repair Estimate Recovery workflow output exactly:
 * estimate intake  ESTIMATE_SENT | NEEDS_DETAILS | OPTED_OUT
 * approval reply   APPROVED_ALL | APPROVED_SAFETY_ONLY | DECLINED |
 *                  OWNER_ALERT_COMPLAINT | OWNER_HANDOFF | CLARIFY | OPTED_OUT
 * follow-up        FOLLOWUP_SENT | FOLLOWUP_TASK | FOLLOWUP_SUPPRESSED
 * job complete     READY_FOR_PICKUP | UNAPPROVED_EXTRA_BLOCKED |
 *                  JOB_NOT_COMPLETED | TOTALS_MISSING
 * Unknown statuses are rejected, never guessed. Every price comes from the
 * shop; the dashboard never invents one. Invoice is allowed only up to the
 * approved total (billing guard). Deferred work carries dated 14/42-day
 * follow-up steps with suppression when booked or opted out. */
const { DatabaseSync } = require('node:sqlite');
const path = require('node:path');
const DB_PATH = process.env.DB_PATH || path.join(__dirname, 'data.db');
const db = new DatabaseSync(DB_PATH);
db.exec(`
  PRAGMA journal_mode = WAL;
  CREATE TABLE IF NOT EXISTS estimates (
    estimate_id TEXT PRIMARY KEY,
    name TEXT, phone TEXT, vehicle TEXT, source TEXT,
    photo_evidence INTEGER NOT NULL DEFAULT 0,
    items_json TEXT NOT NULL DEFAULT '[]',
    safety_total_usd INTEGER NOT NULL DEFAULT 0,
    soon_total_usd INTEGER NOT NULL DEFAULT 0,
    watch_total_usd INTEGER NOT NULL DEFAULT 0,
    total_usd INTEGER NOT NULL DEFAULT 0,
    safety_count INTEGER NOT NULL DEFAULT 0,
    approved_total_usd INTEGER, deferred_total_usd INTEGER,
    invoice_allowed INTEGER NOT NULL DEFAULT 0,
    invoice_amount_usd INTEGER, next_service_reminder TEXT,
    priority TEXT, priority_score INTEGER NOT NULL DEFAULT 0,
    priority_reasons_json TEXT NOT NULL DEFAULT '[]',
    status TEXT NOT NULL,
    workflow_status TEXT,
    customer_reply TEXT, owner_alert TEXT, owner_note TEXT,
    errors_json TEXT NOT NULL DEFAULT '[]',
    is_sample INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
  );
  CREATE TABLE IF NOT EXISTS deferred (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    estimate_id TEXT NOT NULL UNIQUE, name TEXT, phone TEXT, vehicle TEXT,
    items_json TEXT NOT NULL DEFAULT '[]', total_usd INTEGER NOT NULL DEFAULT 0,
    safety_declined INTEGER NOT NULL DEFAULT 0,
    photo_text_due TEXT, final_call_due TEXT,
    followups_sent_json TEXT NOT NULL DEFAULT '[]',
    status TEXT NOT NULL DEFAULT 'open',  -- open | booked | opted_out | done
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
const INTAKE_MAP = { ESTIMATE_SENT: 'estimate_sent', NEEDS_DETAILS: 'needs_details', OPTED_OUT: 'opted_out' };
const APPROVAL_MAP = {
  APPROVED_ALL: 'approved_all', APPROVED_SAFETY_ONLY: 'approved_safety_only',
  DECLINED: 'declined', OWNER_ALERT_COMPLAINT: 'complaint',
  OWNER_HANDOFF: 'owner_handoff', CLARIFY: 'clarify', OPTED_OUT: 'opted_out',
};
const JOB_MAP = {
  READY_FOR_PICKUP: 'ready_for_pickup', UNAPPROVED_EXTRA_BLOCKED: 'billing_blocked',
  JOB_NOT_COMPLETED: 'job_not_completed', TOTALS_MISSING: 'totals_missing',
};
const FINAL_ESTIMATE = ['ready_for_pickup', 'opted_out'];
const dayPlus = n => new Date(Date.now() + n * 86400000).toISOString().slice(0, 10);
function logEvent(id, event, detail) {
  db.prepare('INSERT INTO events (ref_id,event,detail) VALUES (?,?,?)').run(id, event, detail || null);
}
function shapeEstimate(r) {
  if (!r) return null;
  return { ...r, items: JSON.parse(r.items_json),
    priority_reasons: JSON.parse(r.priority_reasons_json), errors: JSON.parse(r.errors_json),
    items_json: undefined, priority_reasons_json: undefined, errors_json: undefined,
    photo_evidence: !!r.photo_evidence, invoice_allowed: !!r.invoice_allowed,
    is_sample: !!r.is_sample };
}
function shapeDeferred(r) {
  if (!r) return null;
  return { ...r, items: JSON.parse(r.items_json),
    followups_sent: JSON.parse(r.followups_sent_json),
    items_json: undefined, followups_sent_json: undefined,
    safety_declined: !!r.safety_declined, is_sample: !!r.is_sample };
}
const getEstimate = id => shapeEstimate(db.prepare('SELECT * FROM estimates WHERE estimate_id=?').get(id));
const getDeferred = id => shapeDeferred(db.prepare('SELECT * FROM deferred WHERE estimate_id=?').get(id));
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
/** n8n estimate output -> upsert. Held estimates and hot waiting estimates raise a task. */
function upsertEstimate(p) {
  if (!p || !p.estimate_id) throw new Error('estimate_id required');
  const status = INTAKE_MAP[p.status];
  if (!status) throw new Error('unknown estimate workflow status: ' + p.status);
  const existing = getEstimate(p.estimate_id);
  if (existing && FINAL_ESTIMATE.includes(existing.status))
    throw new Error('estimate already ' + existing.status + ' — intake re-post refused');
  const row = {
    estimate_id: p.estimate_id, name: p.name || null, phone: p.phone || null,
    vehicle: p.vehicle || null, source: p.source || 'shop',
    photo_evidence: p.photo_evidence ? 1 : 0,
    items_json: JSON.stringify(p.items || []),
    safety_total_usd: p.safety_total ?? p.safety_total_usd ?? 0,
    soon_total_usd: p.soon_total ?? p.soon_total_usd ?? 0,
    watch_total_usd: p.watch_total ?? p.watch_total_usd ?? 0,
    total_usd: p.total_usd ?? 0, safety_count: p.safety_count ?? 0,
    priority: p.priority || null, priority_score: p.priority_score | 0,
    priority_reasons_json: JSON.stringify(p.priority_reasons || []),
    status, workflow_status: p.status,
    customer_reply: p.customer_reply || null, owner_alert: p.owner_alert || null,
    errors_json: JSON.stringify(p.errors || []), is_sample: p.is_sample ? 1 : 0,
  };
  const cols = Object.keys(row);
  if (existing) {
    db.prepare(`UPDATE estimates SET ${cols.filter(c => c !== 'estimate_id')
      .map(c => c + '=@' + c).join(',')}, updated_at=datetime('now') WHERE estimate_id=@estimate_id`).run(row);
    logEvent(p.estimate_id, 'estimate_updated', p.status);
  } else {
    db.prepare(`INSERT INTO estimates (${cols.join(',')}) VALUES (${cols.map(c => '@' + c).join(',')})`).run(row);
    logEvent(p.estimate_id, 'estimate_received', p.status);
  }
  const e = getEstimate(p.estimate_id);
  if (status === 'needs_details')
    ensureTask(e.estimate_id, 'fix_estimate', `Fix held estimate for ${e.name || 'customer'}`,
      e.owner_alert || (e.errors || []).join('; '), 'normal', e.phone, e.is_sample);
  if (status === 'estimate_sent' && e.priority === 'HOT')
    ensureTask(e.estimate_id, 'hot_estimate', `Watch for approval — ${e.name || 'customer'}, $${e.total_usd}`,
      e.owner_alert, 'normal', e.phone, e.is_sample);
  return e;
}
/** Deferred record from a safety-only approval or a decline: dated follow-up plan. */
function recordDeferred(est, deferredItems, safetyDeclined) {
  if (!deferredItems || !deferredItems.length) return null;
  const total = deferredItems.reduce((a, i) => a + (i.price_usd || 0), 0);
  const existing = getDeferred(est.estimate_id);
  if (existing) {
    db.prepare(`UPDATE deferred SET items_json=?, total_usd=?, safety_declined=?,
      updated_at=datetime('now') WHERE estimate_id=?`)
      .run(JSON.stringify(deferredItems), total, safetyDeclined ? 1 : 0, est.estimate_id);
  } else {
    db.prepare(`INSERT INTO deferred (estimate_id,name,phone,vehicle,items_json,total_usd,
      safety_declined,photo_text_due,final_call_due,is_sample) VALUES (?,?,?,?,?,?,?,?,?,?)`)
      .run(est.estimate_id, est.name, est.phone, est.vehicle, JSON.stringify(deferredItems),
        total, safetyDeclined ? 1 : 0, dayPlus(14), dayPlus(42), est.is_sample ? 1 : 0);
  }
  logEvent(est.estimate_id, 'deferred_recorded',
    deferredItems.map(i => i.name).join(', ') + ' $' + total);
  return getDeferred(est.estimate_id);
}
/** n8n approval reply -> apply. Work may start only on an approval status. */
function applyApproval(id, p) {
  if (!p || !p.status) throw new Error('approval status required');
  const status = APPROVAL_MAP[p.status];
  if (!status) throw new Error('unknown approval workflow status: ' + p.status);
  const cur = getEstimate(id);
  if (!cur) return null;
  if (FINAL_ESTIMATE.includes(cur.status))
    throw new Error('estimate already ' + cur.status + ' — approval refused');
  db.prepare(`UPDATE estimates SET status=?, workflow_status=?,
      approved_total_usd=COALESCE(?,approved_total_usd),
      deferred_total_usd=COALESCE(?,deferred_total_usd),
      customer_reply=COALESCE(?,customer_reply), owner_alert=COALESCE(?,owner_alert),
      owner_note=COALESCE(?,owner_note), updated_at=datetime('now') WHERE estimate_id=?`)
    .run(status, p.status, p.approved_total_usd ?? null, p.deferred_total_usd ?? null,
      p.customer_reply || null, p.owner_alert || null, p.owner_note || null, id);
  logEvent(id, 'approval_reply', p.status);
  const e = getEstimate(id);
  if (p.deferred_items && p.deferred_items.length)
    recordDeferred(e, p.deferred_items, status === 'declined' && e.safety_count > 0);
  if (status === 'complaint')
    ensureTask(id, 'complaint', 'URGENT: call customer about complaint', p.owner_alert, 'urgent', e.phone, e.is_sample);
  if (status === 'owner_handoff')
    ensureTask(id, 'handoff', 'Customer asked for an advisor', p.owner_alert, 'normal', e.phone, e.is_sample);
  if (p.advisor_call_task)
    ensureTask(id, 'safety_declined_call', `Safety work declined — call ${e.name || 'customer'} within 3 days`,
      p.advisor_call_task, 'urgent', e.phone, e.is_sample);
  if (status === 'opted_out')
    db.prepare("UPDATE deferred SET status='opted_out', updated_at=datetime('now') WHERE estimate_id=?").run(id);
  return getEstimate(id);
}
/** n8n follow-up output -> mark step sent, or raise the final-call task. */
function applyFollowup(id, p) {
  if (!p || !p.status) throw new Error('follow-up status required');
  if (!['FOLLOWUP_SENT', 'FOLLOWUP_TASK', 'FOLLOWUP_SUPPRESSED'].includes(p.status))
    throw new Error('unknown follow-up workflow status: ' + p.status);
  const d = getDeferred(id);
  if (!d) return null;
  if (p.status === 'FOLLOWUP_SENT' && p.step) {
    const sent = [...new Set([...d.followups_sent, p.step])];
    db.prepare(`UPDATE deferred SET followups_sent_json=?, updated_at=datetime('now')
      WHERE estimate_id=?`).run(JSON.stringify(sent), id);
  }
  if (p.status === 'FOLLOWUP_TASK')
    ensureTask(id, 'final_followup_call', `Final follow-up call — ${d.name || 'customer'}, $${d.total_usd} deferred`,
      p.owner_alert, 'normal', d.phone, d.is_sample);
  logEvent(id, 'followup', p.status + (p.step ? ' ' + p.step : '') + (p.reason ? ': ' + p.reason : ''));
  return getDeferred(id);
}
/** Owner books deferred work in: follow-ups stop. */
function bookDeferred(id) {
  const d = getDeferred(id);
  if (!d) return null;
  if (d.status !== 'open') throw new Error('deferred work already ' + d.status);
  db.prepare("UPDATE deferred SET status='booked', updated_at=datetime('now') WHERE estimate_id=?").run(id);
  logEvent(id, 'deferred_booked', '$' + d.total_usd);
  return getDeferred(id);
}
/** n8n job-complete output -> billing guard. Invoice only when the workflow
 * says invoice_allowed (completed, within approved total). */
function applyJobComplete(id, p) {
  if (!p || !p.status) throw new Error('job status required');
  const status = JOB_MAP[p.status];
  if (!status) throw new Error('unknown job workflow status: ' + p.status);
  const cur = getEstimate(id);
  if (!cur) return null;
  if (cur.status === 'ready_for_pickup')
    throw new Error('estimate already ready_for_pickup — completion refused');
  if (!['approved_all', 'approved_safety_only', 'billing_blocked', 'job_not_completed', 'totals_missing'].includes(cur.status))
    throw new Error('no approved work on estimate (' + cur.status + ') — completion refused');
  const invoiceAllowed = status === 'ready_for_pickup' && p.invoice_allowed === true;
  db.prepare(`UPDATE estimates SET status=?, workflow_status=?, invoice_allowed=?,
      invoice_amount_usd=COALESCE(?,invoice_amount_usd),
      next_service_reminder=COALESCE(?,next_service_reminder),
      customer_reply=COALESCE(?,customer_reply), owner_alert=COALESCE(?,owner_alert),
      owner_note=COALESCE(?,owner_note), updated_at=datetime('now') WHERE estimate_id=?`)
    .run(status, p.status, invoiceAllowed ? 1 : 0, p.invoice_amount_usd ?? null,
      p.next_service_reminder || null, p.customer_message || null,
      p.owner_alert || null, p.owner_note || null, id);
  logEvent(id, 'job_complete', p.status + (invoiceAllowed ? ' invoice_allowed' : ' invoice_held'));
  const e = getEstimate(id);
  if (status === 'billing_blocked')
    ensureTask(id, 'billing_guard', 'Invoice blocked — extra work needs written approval',
      p.owner_alert, 'urgent', e.phone, e.is_sample);
  if (status === 'totals_missing' || status === 'job_not_completed')
    ensureTask(id, 'billing_guard', 'Invoice held — record totals / completion',
      p.owner_alert, 'normal', e.phone, e.is_sample);
  return e;
}
function listEstimates(limit = 100) {
  return db.prepare(`SELECT * FROM estimates ORDER BY
    CASE status WHEN 'estimate_sent' THEN 0 WHEN 'needs_details' THEN 1
      WHEN 'complaint' THEN 2 WHEN 'billing_blocked' THEN 3 ELSE 4 END,
    priority_score DESC, created_at DESC LIMIT ?`).all(limit).map(shapeEstimate);
}
function listDeferred(limit = 100) {
  return db.prepare(`SELECT * FROM deferred ORDER BY
    CASE status WHEN 'open' THEN 0 ELSE 1 END, safety_declined DESC,
    photo_text_due ASC LIMIT ?`).all(limit).map(shapeDeferred);
}
function stats(now = new Date()) {
  const by = {};
  for (const r of db.prepare('SELECT status, COUNT(*) c FROM estimates GROUP BY status').all()) by[r.status] = r.c;
  const one = (sql, ...args) => db.prepare(sql).get(...args).c;
  const today = now.toISOString().slice(0, 10);
  return {
    by_status: by,
    waiting_approval: by.estimate_sent || 0,
    waiting_value_usd: one("SELECT COALESCE(SUM(total_usd),0) c FROM estimates WHERE status='estimate_sent'"),
    approved_value_usd: one(`SELECT COALESCE(SUM(approved_total_usd),0) c FROM estimates
      WHERE status IN ('approved_all','approved_safety_only','ready_for_pickup','billing_blocked')`),
    deferred_open: one("SELECT COUNT(*) c FROM deferred WHERE status='open'"),
    deferred_value_usd: one("SELECT COALESCE(SUM(total_usd),0) c FROM deferred WHERE status='open'"),
    safety_declined: one("SELECT COUNT(*) c FROM deferred WHERE status='open' AND safety_declined=1"),
    followups_due: one(`SELECT COUNT(*) c FROM deferred WHERE status='open'
      AND ((photo_text_due<=? AND followups_sent_json NOT LIKE '%photo_text%')
        OR (final_call_due<=? AND followups_sent_json NOT LIKE '%final_call%'))`, today, today),
    invoice_ready_usd: one('SELECT COALESCE(SUM(invoice_amount_usd),0) c FROM estimates WHERE invoice_allowed=1'),
    invoice_held: one(`SELECT COUNT(*) c FROM estimates
      WHERE status IN ('billing_blocked','totals_missing','job_not_completed') AND invoice_allowed=0`),
    ready_for_pickup: by.ready_for_pickup || 0,
    open_tasks: one("SELECT COUNT(*) c FROM owner_tasks WHERE status='open'"),
    urgent_tasks: one("SELECT COUNT(*) c FROM owner_tasks WHERE status='open' AND priority='urgent'"),
  };
}
const listEvents = (limit = 50) =>
  db.prepare('SELECT * FROM events ORDER BY id DESC LIMIT ?').all(limit);
module.exports = { db, upsertEstimate, applyApproval, applyFollowup, bookDeferred,
  applyJobComplete, getEstimate, getDeferred, listEstimates, listDeferred, stats,
  listEvents, listTasks, completeTask, INTAKE_MAP, APPROVAL_MAP, JOB_MAP };
