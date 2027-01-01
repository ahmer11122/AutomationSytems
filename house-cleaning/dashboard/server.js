'use strict';
/**
 * House Cleaning Revenue Recovery — owner dashboard server.
 * Zero-dependency Node http server + node:sqlite (see db.js).
 * Run: node server.js   →   http://localhost:4173
 */
const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');
const { db, quoteAmount, classify, logEvent } = require('./db');
const { seed } = require('./seed');

seed(); // sample data on first run only (labelled Sample in UI)
const PORT = process.env.PORT || 4173;
const PUBLIC = path.join(__dirname, 'public');
const MIME = { '.html': 'text/html', '.css': 'text/css', '.js': 'text/javascript', '.svg': 'image/svg+xml', '.png': 'image/png' };

function json(res, code, body) {
  res.writeHead(code, { 'Content-Type': 'application/json' });
  res.end(JSON.stringify(body));
}
function readBody(req) {
  return new Promise((resolve) => {
    let data = '';
    req.on('data', (c) => { data += c; if (data.length > 1e6) req.destroy(); });
    req.on('end', () => { try { resolve(JSON.parse(data || '{}')); } catch { resolve({}); } });
  });
}
const clean = (v, max = 200) => (typeof v === 'string' ? v.trim().slice(0, max) : v);
const intOrNull = (v) => { const n = parseInt(v, 10); return Number.isFinite(n) && n > 0 && n <= 20 ? n : null; };

/** Create lead + instant quote + Day1/3/7 plan — mirrors the n8n workflow output. */
function createLead(input) {
  const name = clean(input.name || 'New enquiry', 80);
  const phone = clean(input.phone || '', 30);
  if (!phone) return { error: 'phone is required' };
  if (/^\s*stop\s*$/i.test(input.message || '')) return { skipped: 'opted_out' };
  const bedrooms = intOrNull(input.bedrooms), bathrooms = intOrNull(input.bathrooms);
  const frequency = ['weekly', 'biweekly', 'monthly', 'one_time'].includes(input.frequency) ? input.frequency : null;
  const source = ['missed_call', 'form', 'whatsapp', 'google'].includes(input.source) ? input.source : 'form';
  const { intent, priority } = classify({ source, message: input.message || '', frequency });
  const amount = quoteAmount({ bedrooms, bathrooms, frequency });

  const id = Number(db.prepare(`INSERT INTO leads
    (name, phone, source, intent, priority, status, bedrooms, bathrooms, frequency, area, message, is_sample)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`)
    .run(name, phone, source, intent, priority, amount ? 'quoted' : 'new',
      bedrooms, bathrooms, frequency, clean(input.area || '', 60) || null, clean(input.message || '', 500) || null,
      input.is_sample ? 1 : 0)
    .lastInsertRowid);
  logEvent(id, 'lead_created', `${source} · ${intent} · ${priority}`);

  let quote = null;
  if (amount && intent !== 'complaint' && intent !== 'reschedule') {
    const qid = Number(db.prepare('INSERT INTO quotes (lead_id, amount, bedrooms, bathrooms, frequency) VALUES (?, ?, ?, ?, ?)')
      .run(id, amount, bedrooms, bathrooms, frequency).lastInsertRowid);
    quote = { id: qid, amount, currency: 'AUD' };
    logEvent(id, 'quote_sent', `A$${amount}`);
    for (const [step, days] of [['day1', 1], ['day3', 3], ['day7', 7]]) {
      db.prepare("INSERT INTO followups (lead_id, step, due_at) VALUES (?, ?, datetime('now', ?))")
        .run(id, step, `+${days} days`);
    }
  }
  const lead = db.prepare('SELECT * FROM leads WHERE id = ?').get(id);
  return { lead, quote, owner_alert: priority !== 'WARM' ? `${priority}: reply to ${name} (${phone}) within 5 minutes` : null };
}

const routes = [
  ['GET', /^\/api\/stats$/, () => {
    const one = (sql) => db.prepare(sql).get().c;
    return {
      leads_total: one('SELECT COUNT(*) c FROM leads'),
      leads_new: one("SELECT COUNT(*) c FROM leads WHERE status='new'"),
      hot: one("SELECT COUNT(*) c FROM leads WHERE priority='HOT' AND status IN ('new','quoted')"),
      owner_alerts: one("SELECT COUNT(*) c FROM leads WHERE priority='OWNER' AND status='new'"),
      quotes_sent: one('SELECT COUNT(*) c FROM quotes'),
      quotes_accepted: one("SELECT COUNT(*) c FROM quotes WHERE status='accepted'"),
      pipeline_value: db.prepare("SELECT COALESCE(SUM(amount),0) c FROM quotes WHERE status='sent'").get().c,
      followups_due: one("SELECT COUNT(*) c FROM followups WHERE done_at IS NULL AND due_at <= datetime('now','+1 day')"),
      reviews_received: one("SELECT COUNT(*) c FROM reviews WHERE status='received'"),
      avg_rating: db.prepare("SELECT ROUND(AVG(rating),1) c FROM reviews WHERE rating IS NOT NULL").get().c,
    };
  }],
  ['GET', /^\/api\/leads$/, (req, url) => {
    const where = [], args = [];
    for (const k of ['status', 'priority', 'source']) {
      if (url.searchParams.get(k)) { where.push(`${k} = ?`); args.push(url.searchParams.get(k)); }
    }
    if (url.searchParams.get('q')) { where.push('(name LIKE ? OR area LIKE ? OR phone LIKE ?)'); const q = `%${url.searchParams.get('q')}%`; args.push(q, q, q); }
    const sql = `SELECT l.*, (SELECT amount FROM quotes q WHERE q.lead_id=l.id ORDER BY q.id DESC LIMIT 1) AS quote_amount
      FROM leads l ${where.length ? 'WHERE ' + where.join(' AND ') : ''}
      ORDER BY CASE l.priority WHEN 'OWNER' THEN 0 WHEN 'HOT' THEN 1 ELSE 2 END, l.created_at DESC`;
    return { leads: db.prepare(sql).all(...args) };
  }],
  ['POST', /^\/api\/leads$/, async (req) => createLead(await readBody(req))],
  // Same shape the n8n webhook receives — lets the dashboard simulate/test intake.
  ['POST', /^\/api\/intake$/, async (req) => createLead(await readBody(req))],
  ['PATCH', /^\/api\/leads\/(\d+)$/, async (req, url, m) => {
    const body = await readBody(req);
    const lead = db.prepare('SELECT * FROM leads WHERE id = ?').get(m[1]);
    if (!lead) return { __code: 404, error: 'lead not found' };
    const status = ['new', 'quoted', 'booked', 'completed', 'lost', 'opted_out'].includes(body.status) ? body.status : lead.status;
    const priority = ['HOT', 'WARM', 'OWNER'].includes(body.priority) ? body.priority : lead.priority;
    db.prepare('UPDATE leads SET status = ?, priority = ? WHERE id = ?').run(status, priority, m[1]);
    if (status !== lead.status) {
      logEvent(m[1], 'status_change', `${lead.status} → ${status}`);
      // A reply/booking stops the sales follow-up sequence.
      if (['booked', 'completed', 'lost', 'opted_out'].includes(status)) {
        db.prepare("UPDATE followups SET done_at = datetime('now') WHERE lead_id = ? AND done_at IS NULL AND step IN ('day1','day3','day7')").run(m[1]);
      }
      if (status === 'completed') {
        db.prepare("INSERT INTO followups (lead_id, step, due_at) VALUES (?, 'review', datetime('now','+4 hours'))").run(m[1]);
        db.prepare("INSERT INTO followups (lead_id, step, due_at) VALUES (?, 'recurring_offer', datetime('now','+2 days'))").run(m[1]);
        db.prepare("INSERT INTO reviews (lead_id, customer) VALUES (?, ?)").run(m[1], lead.name);
      }
    }
    return { lead: db.prepare('SELECT * FROM leads WHERE id = ?').get(m[1]) };
  }],
  ['GET', /^\/api\/quotes$/, () => ({
    quotes: db.prepare(`SELECT q.*, l.name AS customer, l.area FROM quotes q JOIN leads l ON l.id=q.lead_id ORDER BY q.created_at DESC`).all(),
  })],
  ['PATCH', /^\/api\/quotes\/(\d+)$/, async (req, url, m) => {
    const { status } = await readBody(req);
    if (!['sent', 'accepted', 'declined', 'expired'].includes(status)) return { __code: 400, error: 'bad status' };
    db.prepare('UPDATE quotes SET status = ? WHERE id = ?').run(status, m[1]);
    return { quote: db.prepare('SELECT * FROM quotes WHERE id = ?').get(m[1]) };
  }],
  ['GET', /^\/api\/followups$/, () => ({
    followups: db.prepare(`SELECT f.*, l.name AS customer, l.phone, l.priority,
        CASE WHEN f.due_at < datetime('now') THEN 'overdue' WHEN f.due_at <= datetime('now','+1 day') THEN 'due_soon' ELSE 'scheduled' END AS urgency
      FROM followups f JOIN leads l ON l.id=f.lead_id
      WHERE f.done_at IS NULL ORDER BY f.due_at ASC`).all(),
  })],
  ['POST', /^\/api\/followups\/(\d+)\/complete$/, (req, url, m) => {
    db.prepare("UPDATE followups SET done_at = datetime('now') WHERE id = ?").run(m[1]);
    return { ok: true };
  }],
  ['GET', /^\/api\/reviews$/, () => ({
    reviews: db.prepare('SELECT * FROM reviews ORDER BY created_at DESC').all(),
  })],
  ['GET', /^\/api\/events$/, () => ({
    events: db.prepare(`SELECT e.*, l.name AS customer FROM events e
      LEFT JOIN leads l ON l.id=e.lead_id ORDER BY e.id DESC LIMIT 100`).all(),
  })],
  ['GET', /^\/api\/chart$/, () => ({
    by_day: db.prepare(`SELECT date(created_at) AS day, COUNT(*) AS leads FROM leads
      WHERE created_at >= datetime('now','-13 days') GROUP BY day ORDER BY day`).all(),
    by_source: db.prepare('SELECT source, COUNT(*) AS leads FROM leads GROUP BY source ORDER BY leads DESC').all(),
    by_status: db.prepare('SELECT status, COUNT(*) AS leads FROM leads GROUP BY status').all(),
  })],
];

const server = http.createServer(async (req, res) => {
  const url = new URL(req.url, 'http://localhost');
  for (const [method, pattern, handler] of routes) {
    const m = url.pathname.match(pattern);
    if (req.method === method && m) {
      try {
        const out = await handler(req, url, m);
        return json(res, out.__code || (out.error ? 400 : 200), out);
      } catch (err) { console.error(err); return json(res, 500, { error: 'server error' }); }
    }
  }
  if (url.pathname.startsWith('/api/')) return json(res, 404, { error: 'not found' });
  const file = url.pathname === '/' ? 'index.html' : url.pathname.slice(1);
  const full = path.join(PUBLIC, path.normalize(file));
  if (!full.startsWith(PUBLIC) || !fs.existsSync(full) || fs.statSync(full).isDirectory()) {
    res.writeHead(404); return res.end('Not found');
  }
  res.writeHead(200, { 'Content-Type': MIME[path.extname(full)] || 'application/octet-stream' });
  fs.createReadStream(full).pipe(res);
});

if (require.main === module) {
  server.listen(PORT, () => console.log(`House Cleaning dashboard → http://localhost:${PORT}`));
}
module.exports = { server, createLead };
