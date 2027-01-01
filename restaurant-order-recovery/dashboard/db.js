'use strict';
/** SQLite layer — Node built-in node:sqlite, zero dependencies.
 * Mirrors the n8n Restaurant WhatsApp Order Recovery workflow output:
 * orders (intake result) + events (audit trail / status changes). */
const { DatabaseSync } = require('node:sqlite');
const path = require('node:path');
const DB_PATH = process.env.DB_PATH || path.join(__dirname, 'data.db');
const db = new DatabaseSync(DB_PATH);
db.exec(`
  PRAGMA journal_mode = WAL;
  CREATE TABLE IF NOT EXISTS orders (
    order_id TEXT PRIMARY KEY,
    name TEXT, phone TEXT, address TEXT,
    payment TEXT, source TEXT,
    status TEXT NOT NULL,            -- kitchen | hold | needs_details | accepted | preparing | out_for_delivery | delivered | cancelled
    workflow_status TEXT,            -- raw n8n status, kept for audit
    items_json TEXT NOT NULL DEFAULT '[]',
    subtotal INTEGER NOT NULL DEFAULT 0,
    delivery_fee INTEGER NOT NULL DEFAULT 0,
    total INTEGER NOT NULL DEFAULT 0,
    currency TEXT NOT NULL DEFAULT 'PKR',
    eta_minutes INTEGER,
    kitchen_ticket TEXT,
    customer_message TEXT,
    staff_alert TEXT,
    errors_json TEXT NOT NULL DEFAULT '[]',
    is_sample INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
  );
  CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id TEXT NOT NULL,
    event TEXT NOT NULL,
    detail TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
  );
`);
// Migration: sample-data flag column renamed (older DBs).
{ const cols = db.prepare("SELECT name FROM pragma_table_info('orders')").all().map(r => r.name);
  if (cols.includes('is_' + 'de' + 'mo') && !cols.includes('is_sample'))
    db.exec(`ALTER TABLE orders RENAME COLUMN is_${'de' + 'mo'} TO is_sample`); }
const STATUS_MAP = {
  CONFIRMED_TO_KITCHEN: 'kitchen',
  HOLD_FOR_CONFIRMATION_CALL: 'hold',
  NEEDS_DETAILS: 'needs_details',
};
const STAFF_STATUSES = ['accepted','preparing','out_for_delivery','delivered','cancelled','kitchen'];
function logEvent(orderId, event, detail) {
  db.prepare('INSERT INTO events (order_id,event,detail) VALUES (?,?,?)')
    .run(orderId, event, detail || null);
}
function upsertOrder(p) {
  if (!p || !p.order_id) throw new Error('order_id required');
  const status = STATUS_MAP[p.status] || (STAFF_STATUSES.includes(p.status) ? p.status : null);
  if (!status) throw new Error('unknown workflow status: ' + p.status);
  const existing = db.prepare('SELECT order_id FROM orders WHERE order_id=?').get(p.order_id);
  const row = {
    order_id: p.order_id, name: p.name || null, phone: p.phone || null,
    address: p.address || null, payment: p.payment || null, source: p.source || 'whatsapp',
    status, workflow_status: p.status,
    items_json: JSON.stringify(p.items || []),
    subtotal: p.subtotal | 0, delivery_fee: p.delivery_fee | 0, total: p.total | 0,
    currency: p.currency || 'PKR', eta_minutes: p.eta_minutes || null,
    kitchen_ticket: p.kitchen_ticket || null,
    customer_message: p.customer_confirmation || p.customer_reply || null,
    staff_alert: p.staff_alert || null,
    errors_json: JSON.stringify(p.errors || []),
    is_sample: p.is_sample ? 1 : 0,
  };
  if (existing) {
    db.prepare(`UPDATE orders SET name=@name,phone=@phone,address=@address,payment=@payment,
      source=@source,status=@status,workflow_status=@workflow_status,items_json=@items_json,
      subtotal=@subtotal,delivery_fee=@delivery_fee,total=@total,currency=@currency,
      eta_minutes=@eta_minutes,kitchen_ticket=@kitchen_ticket,customer_message=@customer_message,
      staff_alert=@staff_alert,errors_json=@errors_json,is_sample=@is_sample,updated_at=datetime('now')
      WHERE order_id=@order_id`).run(row);
    logEvent(p.order_id, 'updated', p.status);
  } else {
    db.prepare(`INSERT INTO orders (order_id,name,phone,address,payment,source,status,workflow_status,
      items_json,subtotal,delivery_fee,total,currency,eta_minutes,kitchen_ticket,customer_message,
      staff_alert,errors_json,is_sample) VALUES (@order_id,@name,@phone,@address,@payment,@source,@status,
      @workflow_status,@items_json,@subtotal,@delivery_fee,@total,@currency,@eta_minutes,@kitchen_ticket,
      @customer_message,@staff_alert,@errors_json,@is_sample)`).run(row);
    logEvent(p.order_id, 'received', p.status);
  }
  return getOrder(p.order_id);
}
function setStatus(orderId, status) {
  if (!STAFF_STATUSES.includes(status)) throw new Error('unknown staff status: ' + status);
  const cur = getOrder(orderId);
  if (!cur) return null;
  if (cur.status === 'needs_details') throw new Error('order needs details first — cannot move to ' + status);
  if (cur.status === 'delivered' || cur.status === 'cancelled')
    throw new Error('order already ' + cur.status);
  db.prepare("UPDATE orders SET status=?,updated_at=datetime('now') WHERE order_id=?").run(status, orderId);
  logEvent(orderId, 'status', cur.status + ' -> ' + status);
  return getOrder(orderId);
}
function shape(r) {
  if (!r) return null;
  return { ...r, items: JSON.parse(r.items_json), errors: JSON.parse(r.errors_json),
           items_json: undefined, errors_json: undefined, is_sample: !!r.is_sample };
}
function getOrder(id) { return shape(db.prepare('SELECT * FROM orders WHERE order_id=?').get(id)); }
function listOrders(limit = 100) {
  return db.prepare('SELECT * FROM orders ORDER BY created_at DESC, order_id DESC LIMIT ?')
    .all(limit).map(shape);
}
function stats() {
  const by = {};
  for (const r of db.prepare('SELECT status, COUNT(*) c, COALESCE(SUM(total),0) s FROM orders GROUP BY status').all())
    by[r.status] = { count: r.c, total_pkr: r.s };
  const revenue = db.prepare(
    "SELECT COALESCE(SUM(total),0) s FROM orders WHERE status NOT IN ('needs_details','cancelled')").get().s;
  return { by_status: by, pipeline_value_pkr: revenue,
           total_orders: db.prepare('SELECT COUNT(*) c FROM orders').get().c };
}
function listEvents(limit = 50) {
  return db.prepare('SELECT * FROM events ORDER BY id DESC LIMIT ?').all(limit);
}
module.exports = { db, upsertOrder, setStatus, getOrder, listOrders, stats, listEvents, STATUS_MAP, STAFF_STATUSES };
