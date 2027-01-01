'use strict';
/** Owner dashboard server — zero dependencies (Node http + node:sqlite).
 * n8n intake output -> POST /api/appointments
 * n8n reply output  -> POST /api/appointments/:id/reply
 * staff moves       -> POST /api/appointments/:id/status
 * Run: node server.js  (PORT env, default 4175) */
const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');
const store = require('./db');
const PORT = process.env.PORT || 4175;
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
    if (req.method === 'GET' && url.pathname === '/api/appointments')
      return send(res, 200, { appointments: store.listAppointments(), stats: store.stats(),
        waitlist: store.listWaitlist(), tasks: store.listTasks() });
    if (req.method === 'GET' && url.pathname === '/api/stats')
      return send(res, 200, store.stats());
    if (req.method === 'GET' && url.pathname === '/api/events')
      return send(res, 200, { events: store.listEvents() });
    if (req.method === 'POST' && url.pathname === '/api/appointments') {
      const payload = await readJson(req);
      return send(res, 201, { appointment: store.upsertAppointment(payload) });
    }
    let m = url.pathname.match(/^\/api\/appointments\/([^/]+)\/reply$/);
    if (req.method === 'POST' && m) {
      const payload = await readJson(req);
      const appointment = store.applyReply(decodeURIComponent(m[1]), payload);
      if (!appointment) return send(res, 404, { error: 'appointment not found' });
      return send(res, 200, { appointment });
    }
    m = url.pathname.match(/^\/api\/appointments\/([^/]+)\/status$/);
    if (req.method === 'POST' && m) {
      const { status } = await readJson(req);
      const appointment = store.setStatus(decodeURIComponent(m[1]), status);
      if (!appointment) return send(res, 404, { error: 'appointment not found' });
      return send(res, 200, { appointment });
    }
    if (req.method === 'POST' && url.pathname === '/api/waitlist') {
      const payload = await readJson(req);
      return send(res, 201, { waitlist: store.addWaitlist(payload) });
    }
    m = url.pathname.match(/^\/api\/waitlist\/(\d+)\/accept$/);
    if (req.method === 'POST' && m) {
      const result = store.acceptWaitlistOffer(Number(m[1]));
      if (!result) return send(res, 404, { error: 'waitlist entry not found' });
      return send(res, 200, result);
    }
    if (req.method === 'POST' && url.pathname === '/api/waitlist/expire-offers')
      return send(res, 200, { expired: store.expireOffers() });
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
  server.listen(PORT, () => console.log('Clinic dashboard: http://localhost:' + PORT));
module.exports = server;
