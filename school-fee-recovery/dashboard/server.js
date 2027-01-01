'use strict';
/** Office dashboard server — zero dependencies (Node http + node:sqlite).
 * n8n voucher output    -> POST /api/vouchers
 * n8n reminder output   -> POST /api/vouchers/:id/reminder
 * n8n parent reply      -> POST /api/vouchers/:id/parent-reply
 * n8n office payment    -> POST /api/vouchers/:id/payment
 * Run: node server.js  (PORT env, default 4178) */
const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');
const store = require('./db');
const PORT = process.env.PORT || 4178;
function send(res, code, body, type = 'application/json') {
  const data = type === 'application/json' ? JSON.stringify(body) : body;
  res.writeHead(code, { 'Content-Type': type + '; charset=utf-8', 'Cache-Control': 'no-store' });
  res.end(data);
}
function readJson(req) {
  return new Promise((resolve, reject) => {
    let buf = '';
    req.on('data', c => { buf += c; if (buf.length > 1e6) req.destroy(); });
    req.on('end', () => { try { resolve(buf ? JSON.parse(buf) : {}); } catch (e) { reject(e); } });
    req.on('error', reject);
  });
}
const server = http.createServer(async (req, res) => {
  const url = new URL(req.url, 'http://localhost');
  try {
    if (req.method === 'GET' && (url.pathname === '/' || url.pathname === '/index.html'))
      return send(res, 200, fs.readFileSync(path.join(__dirname, 'public', 'index.html'), 'utf8'), 'text/html');
    if (req.method === 'GET' && url.pathname === '/api/overview')
      return send(res, 200, { vouchers: store.listVouchers(), overdue: store.listOverdue(),
        stats: store.stats(), tasks: store.listTasks() });
    if (req.method === 'GET' && url.pathname === '/api/stats')
      return send(res, 200, store.stats());
    if (req.method === 'GET' && url.pathname === '/api/events')
      return send(res, 200, { events: store.listEvents() });
    if (req.method === 'POST' && url.pathname === '/api/vouchers')
      return send(res, 201, { voucher: store.upsertVoucher(await readJson(req)) });
    let m = url.pathname.match(/^\/api\/vouchers\/([^/]+)\/reminder$/);
    if (req.method === 'POST' && m) {
      const voucher = store.applyReminder(decodeURIComponent(m[1]), await readJson(req));
      if (!voucher) return send(res, 404, { error: 'voucher not found' });
      return send(res, 200, { voucher });
    }
    m = url.pathname.match(/^\/api\/vouchers\/([^/]+)\/parent-reply$/);
    if (req.method === 'POST' && m) {
      const voucher = store.applyParentReply(decodeURIComponent(m[1]), await readJson(req));
      if (!voucher) return send(res, 404, { error: 'voucher not found' });
      return send(res, 200, { voucher });
    }
    m = url.pathname.match(/^\/api\/vouchers\/([^/]+)\/payment$/);
    if (req.method === 'POST' && m) {
      const voucher = store.applyPayment(decodeURIComponent(m[1]), await readJson(req));
      if (!voucher) return send(res, 404, { error: 'voucher not found' });
      return send(res, 200, { voucher });
    }
    m = url.pathname.match(/^\/api\/tasks\/(\d+)\/done$/);
    if (req.method === 'POST' && m) {
      const task = store.completeTask(Number(m[1]));
      if (!task) return send(res, 404, { error: 'task not found' });
      return send(res, 200, { task });
    }
    return send(res, 404, { error: 'not found' });
  } catch (e) {
    return send(res, 400, { error: String(e.message || e) });
  }
});
if (require.main === module)
  server.listen(PORT, () => console.log('School fee dashboard: http://localhost:' + PORT));
module.exports = server;
