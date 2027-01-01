'use strict';
/** Owner dashboard server — zero dependencies (Node http + node:sqlite).
 * n8n quote output      -> POST /api/quotes
 * owner books quote     -> POST /api/quotes/:id/book   {visit_date, amount_aud}
 * owner declines quote  -> POST /api/quotes/:id/decline
 * existing round visit  -> POST /api/visits
 * n8n round reply       -> POST /api/visits/:id/reply
 * n8n visit completion  -> POST /api/visits/:id/complete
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
    if (req.method === 'GET' && url.pathname === '/api/overview')
      return send(res, 200, { quotes: store.listQuotes(), visits: store.listVisits(),
        stats: store.stats(), tasks: store.listTasks() });
    if (req.method === 'GET' && url.pathname === '/api/stats')
      return send(res, 200, store.stats());
    if (req.method === 'GET' && url.pathname === '/api/events')
      return send(res, 200, { events: store.listEvents() });
    if (req.method === 'POST' && url.pathname === '/api/quotes')
      return send(res, 201, { quote: store.upsertQuote(await readJson(req)) });
    let m = url.pathname.match(/^\/api\/quotes\/([^/]+)\/book$/);
    if (req.method === 'POST' && m) {
      const result = store.bookQuote(decodeURIComponent(m[1]), await readJson(req));
      if (!result) return send(res, 404, { error: 'quote not found' });
      return send(res, 200, result);
    }
    m = url.pathname.match(/^\/api\/quotes\/([^/]+)\/decline$/);
    if (req.method === 'POST' && m) {
      const quote = store.declineQuote(decodeURIComponent(m[1]));
      if (!quote) return send(res, 404, { error: 'quote not found' });
      return send(res, 200, { quote });
    }
    if (req.method === 'POST' && url.pathname === '/api/visits')
      return send(res, 201, { visit: store.addVisit(await readJson(req)) });
    m = url.pathname.match(/^\/api\/visits\/([^/]+)\/reply$/);
    if (req.method === 'POST' && m) {
      const visit = store.applyReply(decodeURIComponent(m[1]), await readJson(req));
      if (!visit) return send(res, 404, { error: 'visit not found' });
      return send(res, 200, { visit });
    }
    m = url.pathname.match(/^\/api\/visits\/([^/]+)\/complete$/);
    if (req.method === 'POST' && m) {
      const visit = store.applyCompletion(decodeURIComponent(m[1]), await readJson(req));
      if (!visit) return send(res, 404, { error: 'visit not found' });
      return send(res, 200, { visit });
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
  server.listen(PORT, () => console.log('Garden dashboard: http://localhost:' + PORT));
module.exports = server;
