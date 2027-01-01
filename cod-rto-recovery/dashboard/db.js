'use strict';
/** SQLite layer — Node built-in node:sqlite, zero dependencies.
 * Mirrors the n8n COD RTO Recovery workflow (tsnVyHweZhpKYp7Q) output.
 * Workflow statuses copied exactly from cod-rto-workflow.json:
 * intake  HELD_AWAITING_CONFIRMATION | HELD_HIGH_RISK_CONFIRM_AND_CALL |
 *         PREPAID_RELEASED | NEEDS_DETAILS | OPTED_OUT
 * reply   CONFIRMED_RELEASED_TO_DISPATCH | CANCELLED_BEFORE_DISPATCH |
 *         ADDRESS_FIX_REQUESTED | ADDRESS_UPDATED_RECONFIRM |
 *         STAFF_HANDOFF | CLARIFY | OPTED_OUT
 * courier OUT_FOR_DELIVERY | NDR_RECOVERY_SENT | STAFF_CALL_BEFORE_RTO |
 *         DELIVERED | RETURNED_RTO | UNKNOWN_EVENT
 * Unknown statuses are rejected, never guessed. Order totals come from the
 * store's own order payload; nothing is priced here. */
const { DatabaseSync } = require('node:sqlite');
const path = require('node:path');
const DB_PATH = process.env.DB_PATH || path.join(__dirname, 'data.db');
const db = new DatabaseSync(DB_PATH);
db.exec(`
  PRAGMA journal_mode = WAL;
  CREATE TABLE IF NOT EXISTS orders (
    order_id TEXT PRIMARY KEY,
    name TEXT, phone TEXT, source TEXT, city TEXT, address TEXT,
    items_json TEXT NOT NULL DEFAULT '[]',
    item_count INTEGER NOT NULL DEFAULT 0,
    total_pkr REAL, payment TEXT NOT NULL DEFAULT 'cod',
    risk_score INTEGER NOT NULL DEFAULT 0,
    risk_level TEXT,
    risk_reasons_json TEXT NOT NULL DEFAULT '[]',
    status TEXT NOT NULL,
    workflow_status TEXT,
    dispatch_allowed INTEGER NOT NULL DEFAULT 0,
    restock INTEGER NOT NULL DEFAULT 0,
    confirmation_json TEXT NOT NULL DEFAULT '[]',
    customer_reply TEXT, staff_alert TEXT, staff_note TEXT,
    errors_json TEXT NOT NULL DEFAULT '[]',
    past_refusals INTEGER NOT NULL DEFAULT 0,
    past_delivered INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
  );
  CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id TEXT NOT NULL, event TEXT NOT NULL, detail TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
  );
  CREATE TABLE IF NOT EXISTS staff_tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id TEXT, type TEXT NOT NULL, title TEXT NOT NULL, detail TEXT,
    phone TEXT, priority TEXT NOT NULL DEFAULT 'normal',
    status TEXT NOT NULL DEFAULT 'open',
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    done_at TEXT
  );
`);

const WF_TO_INTERNAL = {
  HELD_AWAITING_CONFIRMATION: 'held',
  HELD_HIGH_RISK_CONFIRM_AND_CALL: 'held_high',
  PREPAID_RELEASED: 'prepaid',
  NEEDS_DETAILS: 'needs_details',
  OPTED_OUT: 'opted_out',
  CONFIRMED_RELEASED_TO_DISPATCH: 'confirmed',
  CANCELLED_BEFORE_DISPATCH: 'cancelled',
  ADDRESS_FIX_REQUESTED: 'address_fix',
  ADDRESS_UPDATED_RECONFIRM: 'reconfirm',
  STAFF_HANDOFF: 'handoff',
  CLARIFY: 'clarify',
  OUT_FOR_DELIVERY: 'out_for_delivery',
  NDR_RECOVERY_SENT: 'ndr',
  STAFF_CALL_BEFORE_RTO: 'staff_call',
  DELIVERED: 'delivered',
  RETURNED_RTO: 'returned',
};
const STAFF_MOVES = {
  held: ['confirmed', 'cancelled'],
  held_high: ['confirmed', 'cancelled'],
  prepaid: ['out_for_delivery', 'cancelled'],
  needs_details: ['cancelled'],
  confirmed: ['out_for_delivery', 'cancelled'],
  address_fix: ['reconfirm', 'cancelled'],
  reconfirm: ['confirmed', 'cancelled'],
  handoff: ['confirmed', 'cancelled'],
  clarify: ['confirmed', 'cancelled'],
  out_for_delivery: ['delivered', 'ndr', 'returned'],
  ndr: ['out_for_delivery', 'staff_call', 'returned'],
  staff_call: ['out_for_delivery', 'returned'],
  delivered: [], returned: [], cancelled: [], opted_out: [],
};
const DISPATCH_OK = new Set(['prepaid', 'confirmed', 'out_for_delivery', 'ndr', 'staff_call', 'delivered']);

function logEvent(orderId, event, detail) {
  db.prepare('INSERT INTO events (order_id, event, detail) VALUES (?, ?, ?)')
    .run(orderId, event, detail || null);
}
function addTask(orderId, type, title, detail, phone, priority) {
  const open = db.prepare(
    "SELECT id FROM staff_tasks WHERE order_id = ? AND type = ? AND status = 'open'")
    .get(orderId, type);
  if (open) return open.id;
  const r = db.prepare(
    'INSERT INTO staff_tasks (order_id, type, title, detail, phone, priority) VALUES (?, ?, ?, ?, ?, ?)')
    .run(orderId, type, title, detail || null, phone || null, priority || 'normal');
  return Number(r.lastInsertRowid);
}
function rowToOrder(r) {
  if (!r) return null;
  return { ...r,
    items: JSON.parse(r.items_json || '[]'),
    risk_reasons: JSON.parse(r.risk_reasons_json || '[]'),
    confirmation_messages: JSON.parse(r.confirmation_json || '[]'),
    errors: JSON.parse(r.errors_json || '[]'),
    dispatch_allowed: !!r.dispatch_allowed, restock: !!r.restock };
}
function getOrder(orderId) {
  return rowToOrder(db.prepare('SELECT * FROM orders WHERE order_id = ?').get(orderId));
}

function upsertOrder(p) {
  if (!p || !p.order_id) throw new Error('order_id required');
  const internal = WF_TO_INTERNAL[p.status];
  if (!internal) throw new Error('unknown workflow status: ' + p.status);
  const existing = getOrder(p.order_id);
  db.prepare(`INSERT INTO orders (order_id, name, phone, source, city, address, items_json,
      item_count, total_pkr, payment, risk_score, risk_level, risk_reasons_json, status,
      workflow_status, dispatch_allowed, restock, confirmation_json, customer_reply,
      staff_alert, staff_note, errors_json, past_refusals, past_delivered, updated_at)
    VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,datetime('now'))
    ON CONFLICT(order_id) DO UPDATE SET
      name=excluded.name, phone=excluded.phone, source=excluded.source, city=excluded.city,
      address=excluded.address, items_json=excluded.items_json, item_count=excluded.item_count,
      total_pkr=excluded.total_pkr, payment=excluded.payment, risk_score=excluded.risk_score,
      risk_level=excluded.risk_level, risk_reasons_json=excluded.risk_reasons_json,
      status=excluded.status, workflow_status=excluded.workflow_status,
      dispatch_allowed=excluded.dispatch_allowed, restock=excluded.restock,
      confirmation_json=excluded.confirmation_json, customer_reply=excluded.customer_reply,
      staff_alert=excluded.staff_alert, staff_note=excluded.staff_note,
      errors_json=excluded.errors_json, past_refusals=excluded.past_refusals,
      past_delivered=excluded.past_delivered, updated_at=datetime('now')`)
    .run(p.order_id, p.name || null, p.phone || null, p.source || null, p.city || null,
      p.address || null, JSON.stringify(p.items || []), p.item_count || 0,
      p.total_pkr ?? null, p.payment || 'cod', p.risk_score || 0, p.risk_level || null,
      JSON.stringify(p.risk_reasons || []), internal, p.status,
      DISPATCH_OK.has(internal) ? 1 : 0, p.restock ? 1 : 0,
      JSON.stringify(p.confirmation_messages || []), p.customer_reply || null,
      p.staff_alert || null, p.staff_note || null, JSON.stringify(p.errors || []),
      p.past_refusals || 0, p.past_delivered || 0);
  logEvent(p.order_id, existing ? 'updated' : 'received', p.status);
  if (internal === 'held_high')
    addTask(p.order_id, 'call_confirm', 'Call to confirm high-risk order',
      (p.risk_reasons || []).join(', '), p.phone, 'urgent');
  if (internal === 'needs_details')
    addTask(p.order_id, 'fix_details', 'Fix incomplete order details',
      (p.errors || []).join('; '), p.phone, 'normal');
  return getOrder(p.order_id);
}

function applyUpdate(orderId, p) {
  const existing = getOrder(orderId);
  if (!existing) return null;
  if (!p || p.status === 'UNKNOWN_EVENT') {
    logEvent(orderId, 'unknown_event', (p && p.staff_note) || 'unrecognised courier event');
    return existing;
  }
  const internal = WF_TO_INTERNAL[p.status];
  if (!internal) throw new Error('unknown workflow status: ' + p.status);
  db.prepare(`UPDATE orders SET status = ?, workflow_status = ?, dispatch_allowed = ?,
      restock = ?, customer_reply = COALESCE(?, customer_reply),
      staff_alert = COALESCE(?, staff_alert), staff_note = COALESCE(?, staff_note),
      updated_at = datetime('now') WHERE order_id = ?`)
    .run(internal, p.status, DISPATCH_OK.has(internal) ? 1 : 0,
      p.restock ? 1 : existing.restock ? 1 : 0,
      p.customer_reply || null, p.staff_alert || null, p.staff_note || null, orderId);
  logEvent(orderId, 'status', p.status);
  if (internal === 'staff_call')
    addTask(orderId, 'call_before_rto', 'Call before parcel returns',
      'Two delivery attempts failed. Call the customer now.', existing.phone, 'urgent');
  if (internal === 'handoff')
    addTask(orderId, 'handoff', 'Customer asked for a person',
      p.staff_alert || null, existing.phone, 'normal');
  if (internal === 'cancelled' || internal === 'returned')
    addTask(orderId, 'restock', 'Restock returned items', orderId, existing.phone, 'normal');
  return getOrder(orderId);
}

function setStatus(orderId, status) {
  const existing = getOrder(orderId);
  if (!existing) return null;
  if (!(STAFF_MOVES[existing.status] || []).includes(status))
    throw new Error('cannot move ' + existing.status + ' to ' + status);
  db.prepare(`UPDATE orders SET status = ?, dispatch_allowed = ?,
      restock = CASE WHEN ? IN ('cancelled','returned') THEN 1 ELSE restock END,
      updated_at = datetime('now') WHERE order_id = ?`)
    .run(status, DISPATCH_OK.has(status) ? 1 : 0, status, orderId);
  logEvent(orderId, 'staff_move', existing.status + ' -> ' + status);
  return getOrder(orderId);
}

function listOrders() {
  return db.prepare('SELECT * FROM orders ORDER BY created_at DESC, order_id DESC')
    .all().map(rowToOrder);
}
function listTasks() {
  return db.prepare("SELECT * FROM staff_tasks ORDER BY status = 'done', priority = 'normal', id DESC").all();
}
function completeTask(id) {
  const r = db.prepare(
    "UPDATE staff_tasks SET status = 'done', done_at = datetime('now') WHERE id = ?").run(id);
  if (!r.changes) return null;
  return db.prepare('SELECT * FROM staff_tasks WHERE id = ?').get(id);
}
function listEvents(limit = 80) {
  return db.prepare('SELECT * FROM events ORDER BY id DESC LIMIT ?').all(limit);
}
function stats() {
  const one = (sql) => db.prepare(sql).get();
  const delivered = one("SELECT COUNT(*) n FROM orders WHERE status = 'delivered'").n;
  const returned = one("SELECT COUNT(*) n FROM orders WHERE status = 'returned'").n;
  const closed = delivered + returned;
  return {
    orders_today: one("SELECT COUNT(*) n FROM orders WHERE date(created_at) = date('now')").n,
    awaiting_confirmation: one(
      "SELECT COUNT(*) n FROM orders WHERE status IN ('held','held_high','reconfirm')").n,
    high_risk_held: one("SELECT COUNT(*) n FROM orders WHERE status = 'held_high'").n,
    confirmed_value_pkr: one(
      `SELECT COALESCE(SUM(total_pkr),0) n FROM orders
       WHERE status IN ('confirmed','prepaid','out_for_delivery','ndr','staff_call','delivered')`).n,
    delivered, returned,
    rto_rate_percent: closed ? Math.round((returned / closed) * 1000) / 10 : null,
    cancelled_before_dispatch: one(
      "SELECT COUNT(*) n FROM orders WHERE status = 'cancelled'").n,
    open_tasks: one("SELECT COUNT(*) n FROM staff_tasks WHERE status = 'open'").n,
    urgent_tasks: one(
      "SELECT COUNT(*) n FROM staff_tasks WHERE status = 'open' AND priority = 'urgent'").n,
    by_stage: db.prepare(
      'SELECT status, COUNT(*) n FROM orders GROUP BY status ORDER BY n DESC').all(),
  };
}
module.exports = { upsertOrder, applyUpdate, setStatus, getOrder, listOrders,
  listTasks, completeTask, listEvents, stats, STAFF_MOVES };
