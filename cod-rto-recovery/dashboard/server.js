'use strict';
/** Owner dashboard server — zero dependencies (Node http + node:sqlite).
 * n8n intake output  -> POST /api/orders
 * n8n reply/courier  -> POST /api/orders/:id/update
 * staff moves        -> POST /api/orders/:id/status
 * Run: node server.js  (PORT env, default 4176) */
const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');
const store = require('./db');
const PORT = process.env.PORT || 4176;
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
    if (req.method === 'GET' && url.pathname === '/api/orders')
      return send(res, 200, { orders: store.listOrders(), stats: store.stats(),
        tasks: store.listTasks(), events: store.listEvents() });
    if (req.method === 'GET' && url.pathname === '/api/stats')
      return send(res, 200, store.stats());
    if (req.method === 'POST' && url.pathname === '/api/orders') {
      const payload = await readJson(req);
      return send(res, 201, { order: store.upsertOrder(payload) });
    }
    let m = url.pathname.match(/^\/api\/orders\/([^/]+)\/update$/);
    if (req.method === 'POST' && m) {
      const payload = await readJson(req);
      const order = store.applyUpdate(decodeURIComponent(m[1]), payload);
      if (!order) return send(res, 404, { error: 'order not found' });
      return send(res, 200, { order });
    }
    m = url.pathname.match(/^\/api\/orders\/([^/]+)\/status$/);
    if (req.method === 'POST' && m) {
      const { status } = await readJson(req);
      const order = store.setStatus(decodeURIComponent(m[1]), status);
      if (!order) return send(res, 404, { error: 'order not found' });
      return send(res, 200, { order });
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
  server.listen(PORT, () => console.log('COD RTO dashboard: http://localhost:' + PORT));
module.exports = server;
