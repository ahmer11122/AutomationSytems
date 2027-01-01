'use strict';
/** Salon dashboard server — zero dependencies (Node http + node:sqlite).
 * n8n booking output -> POST /api/appointments
 * n8n reminder sent  -> POST /api/appointments/:id/reminder
 * client reply       -> POST /api/appointments/:id/reply
 * no-show / complete -> POST /api/appointments/:id/no-show | /complete
 * waitlist join/claim-> POST /api/waitlist, POST /api/appointments/:id/claim
 * Run: node server.js  (PORT env, default 4219) */
const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');
const store = require('./db');
const PORT = process.env.PORT || 4219;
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
      return send(res, 200, { appointments: store.listAppointments(),
        waitlist: store.listWaitlist(), stats: store.stats(), tasks: store.listTasks() });
    if (req.method === 'GET' && url.pathname === '/api/stats')
      return send(res, 200, store.stats());
    if (req.method === 'GET' && url.pathname === '/api/events')
      return send(res, 200, { events: store.listEvents() });
    if (req.method === 'POST' && url.pathname === '/api/appointments')
      return send(res, 201, { appointment: store.upsertAppointment(await readJson(req)) });
    if (req.method === 'POST' && url.pathname === '/api/waitlist')
      return send(res, 201, { waitlist: store.addWaitlist(await readJson(req)) });
    if (req.method === 'POST' && url.pathname === '/api/menu')
      return send(res, 201, { menu: store.upsertMenu(await readJson(req)) });
    let m = url.pathname.match(/^\/api\/appointments\/([^/]+)\/(reminder|reply|no-show|complete|claim)$/);
    if (req.method === 'POST' && m) {
      const id = decodeURIComponent(m[1]), body = await readJson(req);
      if (m[2] === 'reminder') {
        const appointment = store.markReminder(id, body.kind);
        return appointment ? send(res, 200, { appointment }) : send(res, 404, { error: 'appointment not found' });
      }
      if (m[2] === 'reply') {
        const out = store.applyReply(id, body);
        return out ? send(res, 200, out) : send(res, 404, { error: 'appointment not found' });
      }
      if (m[2] === 'no-show') {
        const out = store.markNoShow(id);
        return out ? send(res, 200, out) : send(res, 404, { error: 'appointment not found' });
      }
      if (m[2] === 'complete') {
        const appointment = store.completeAppointment(id);
        return appointment ? send(res, 200, { appointment }) : send(res, 404, { error: 'appointment not found' });
      }
      const out = store.claimSlot(id, body.waitlist_id);
      return send(res, out.ok ? 200 : 409, out);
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
  server.listen(PORT, () => console.log('Salon chair dashboard: http://localhost:' + PORT));
module.exports = server;
