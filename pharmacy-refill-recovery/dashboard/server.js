'use strict';
/** Pharmacy dashboard server — zero dependencies (Node http + node:sqlite).
 * n8n enrolment output  -> POST /api/patients
 * n8n reminder output   -> POST /api/patients/:id/reminder
 * n8n patient reply     -> POST /api/patients/:id/reply
 * n8n dispense output   -> POST /api/patients/:id/dispense
 * Run: node server.js  (PORT env, default 4180) */
const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');
const store = require('./db');
const PORT = process.env.PORT || 4180;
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
      return send(res, 200, { patients: store.listPatients(), due: store.listDue(),
        stats: store.stats(), tasks: store.listTasks() });
    if (req.method === 'GET' && url.pathname === '/api/stats')
      return send(res, 200, store.stats());
    if (req.method === 'GET' && url.pathname === '/api/events')
      return send(res, 200, { events: store.listEvents() });
    if (req.method === 'POST' && url.pathname === '/api/patients')
      return send(res, 201, { patient: store.upsertPatient(await readJson(req)) });
    let m = url.pathname.match(/^\/api\/patients\/([^/]+)\/reminder$/);
    if (req.method === 'POST' && m) {
      const patient = store.applyReminder(decodeURIComponent(m[1]), await readJson(req));
      if (!patient) return send(res, 404, { error: 'patient not found' });
      return send(res, 200, { patient });
    }
    m = url.pathname.match(/^\/api\/patients\/([^/]+)\/reply$/);
    if (req.method === 'POST' && m) {
      const patient = store.applyPatientReply(decodeURIComponent(m[1]), await readJson(req));
      if (!patient) return send(res, 404, { error: 'patient not found' });
      return send(res, 200, { patient });
    }
    m = url.pathname.match(/^\/api\/patients\/([^/]+)\/dispense$/);
    if (req.method === 'POST' && m) {
      const patient = store.applyDispense(decodeURIComponent(m[1]), await readJson(req));
      if (!patient) return send(res, 404, { error: 'patient not found' });
      return send(res, 200, { patient });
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
  server.listen(PORT, () => console.log('Pharmacy refill dashboard: http://localhost:' + PORT));
module.exports = server;
