'use strict';
/** Owner dashboard server — zero dependencies (Node http + node:sqlite).
 * n8n estimate output   -> POST /api/estimates
 * n8n approval reply    -> POST /api/estimates/:id/approval
 * n8n follow-up output  -> POST /api/estimates/:id/followup
 * owner books deferred  -> POST /api/estimates/:id/book-deferred
 * n8n job completion    -> POST /api/estimates/:id/complete
 * Run: node server.js  (PORT env, default 4177) */
const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');
const store = require('./db');
const PORT = process.env.PORT || 4177;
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
      return send(res, 200, { estimates: store.listEstimates(), deferred: store.listDeferred(),
        stats: store.stats(), tasks: store.listTasks() });
    if (req.method === 'GET' && url.pathname === '/api/stats')
      return send(res, 200, store.stats());
    if (req.method === 'GET' && url.pathname === '/api/events')
      return send(res, 200, { events: store.listEvents() });
    if (req.method === 'POST' && url.pathname === '/api/estimates')
      return send(res, 201, { estimate: store.upsertEstimate(await readJson(req)) });
    let m = url.pathname.match(/^\/api\/estimates\/([^/]+)\/approval$/);
    if (req.method === 'POST' && m) {
      const estimate = store.applyApproval(decodeURIComponent(m[1]), await readJson(req));
      if (!estimate) return send(res, 404, { error: 'estimate not found' });
      return send(res, 200, { estimate, deferred: store.getDeferred(estimate.estimate_id) });
    }
    m = url.pathname.match(/^\/api\/estimates\/([^/]+)\/followup$/);
    if (req.method === 'POST' && m) {
      const deferred = store.applyFollowup(decodeURIComponent(m[1]), await readJson(req));
      if (!deferred) return send(res, 404, { error: 'deferred record not found' });
      return send(res, 200, { deferred });
    }
    m = url.pathname.match(/^\/api\/estimates\/([^/]+)\/book-deferred$/);
    if (req.method === 'POST' && m) {
      const deferred = store.bookDeferred(decodeURIComponent(m[1]));
      if (!deferred) return send(res, 404, { error: 'deferred record not found' });
      return send(res, 200, { deferred });
    }
    m = url.pathname.match(/^\/api\/estimates\/([^/]+)\/complete$/);
    if (req.method === 'POST' && m) {
      const estimate = store.applyJobComplete(decodeURIComponent(m[1]), await readJson(req));
      if (!estimate) return send(res, 404, { error: 'estimate not found' });
      return send(res, 200, { estimate });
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
  server.listen(PORT, () => console.log('Auto repair dashboard: http://localhost:' + PORT));
module.exports = server;
