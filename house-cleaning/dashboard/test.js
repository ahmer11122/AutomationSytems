'use strict';
/** API smoke test — boots the server on a scratch DB and exercises every route.
 *  Run: npm test   (uses a temp DB, never touches data.db) */
process.env.DB_PATH = require('node:path').join(__dirname, 'test-data.db');
process.env.PORT = '4199';
const fs = require('node:fs');
for (const f of ['test-data.db', 'test-data.db-wal', 'test-data.db-shm']) {
  try { fs.unlinkSync(require('node:path').join(__dirname, f)); } catch {}
}
const { server } = require('./server');
const BASE = 'http://localhost:4199';
let pass = 0, fail = 0;
const check = (name, cond) => { console.log(`${cond ? 'PASS' : 'FAIL'}  ${name}`); cond ? pass++ : fail++; };
const call = async (method, path, body) => {
  const res = await fetch(BASE + path, { method, headers: { 'Content-Type': 'application/json' },
    body: body ? JSON.stringify(body) : undefined });
  return { status: res.status, data: await res.json().catch(() => ({})) };
};

server.listen(4199, async () => {
  try {
    const home = await fetch(BASE + '/');
    check('GET / serves dashboard HTML', home.status === 200 && (await home.text()).includes('House cleaning'));

    const stats = await call('GET', '/api/stats');
    check('stats seeded with sample leads', stats.data.leads_total >= 14 && stats.data.hot >= 1);

    // Intake: missed call + recurring + details => HOT + A$189 fortnightly quote (3/2)
    const intake = await call('POST', '/api/intake', { source: 'missed_call', name: 'Test Caller',
      phone: '+61 400 000 001', bedrooms: 3, bathrooms: 2, frequency: 'biweekly',
      message: 'Missed call, regular fortnightly clean please' });
    check('intake scores HOT', intake.data.lead?.priority === 'HOT');
    check('quote math 3bed/2bath fortnightly = A$189', intake.data.quote?.amount === 189);
    check('owner alert raised', /reply/.test(intake.data.owner_alert || ''));

    const follow = await call('GET', '/api/followups');
    check('Day1/3/7 follow-ups created', ['day1', 'day3', 'day7'].every((s) =>
      follow.data.followups.some((f) => f.lead_id === intake.data.lead.id && f.step === s)));

    // No details => no invented price
    const bare = await call('POST', '/api/intake', { source: 'form', name: 'No Details', phone: '+61 400 000 002' });
    check('no details = no quote invented', bare.data.quote === null && bare.data.lead.status === 'new');

    // STOP opt-out + complaint escalation
    const stop = await call('POST', '/api/intake', { source: 'whatsapp', name: 'Stopper', phone: '+61 400 000 003', message: 'STOP' });
    check('STOP opt-out skipped', stop.data.skipped === 'opted_out');
    const complaint = await call('POST', '/api/intake', { source: 'whatsapp', name: 'Unhappy', phone: '+61 400 000 004', message: 'Terrible clean, I want a refund' });
    check('complaint => OWNER priority, no quote', complaint.data.lead?.priority === 'OWNER' && complaint.data.quote === null);

    // Status flow: booked stops follow-ups; completed schedules review
    const booked = await call('PATCH', `/api/leads/${intake.data.lead.id}`, { status: 'booked' });
    check('PATCH status booked', booked.data.lead?.status === 'booked');
    const after = await call('GET', '/api/followups');
    check('booking stops Day1/3/7 sequence', !after.data.followups.some((f) => f.lead_id === intake.data.lead.id && f.step.startsWith('day')));
    await call('PATCH', `/api/leads/${intake.data.lead.id}`, { status: 'completed' });
    const afterDone = await call('GET', '/api/followups');
    check('completed schedules review request', afterDone.data.followups.some((f) => f.lead_id === intake.data.lead.id && f.step === 'review'));

    const leads = await call('GET', '/api/leads?priority=HOT');
    check('filter leads by priority', leads.data.leads.every((l) => l.priority === 'HOT') && leads.data.leads.length > 0);
    const quotes = await call('GET', '/api/quotes');
    check('quotes list with customer names', quotes.data.quotes.length > 0 && !!quotes.data.quotes[0].customer);
    const chart = await call('GET', '/api/chart');
    check('chart data by day/source/status', Array.isArray(chart.data.by_day) && chart.data.by_source.length > 0);
    const reviews = await call('GET', '/api/reviews');
    check('reviews list', reviews.data.reviews.length >= 3);
    const events = await call('GET', '/api/events');
    check('activity events list', Array.isArray(events.data.events) && events.data.events.length > 0);
    const bad = await call('PATCH', '/api/leads/999999', { status: 'booked' });
    check('unknown lead => 404', bad.status === 404);
    const noPhone = await call('POST', '/api/leads', { name: 'X' });
    check('missing phone => 400', noPhone.status === 400);
  } catch (err) { console.error(err); fail++; }
  console.log(`\n${pass} passed, ${fail} failed`);
  server.close();
  process.exit(fail ? 1 : 0);
});
