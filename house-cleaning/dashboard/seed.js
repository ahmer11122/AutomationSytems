'use strict';
/**
 * Sample seed data — clearly labelled Sample in the UI.
 * These are NOT real customers. Dates are relative to seed time so
 * "follow-ups due" always has something realistic to show.
 * Usage: node seed.js          (only if empty)
 *        node seed.js --reset  (wipe + reseed)
 */
const { db, quoteAmount, logEvent } = require('./db');

function daysAgo(n, hours = 0) {
  const d = new Date(Date.now() - n * 864e5 - hours * 36e5);
  return d.toISOString().slice(0, 19).replace('T', ' ');
}
function daysFromNow(n) { return daysAgo(-n); }

// [name, phone, source, intent, priority, status, bed, bath, freq, area, message, createdDaysAgo]
const LEADS = [
  ['Sarah Mitchell', '+61 412 555 018', 'missed_call', 'recurring', 'HOT', 'quoted', 3, 2, 'biweekly', 'Surry Hills', 'Missed call — wants fortnightly clean, 3 bed 2 bath', 0.1],
  ['James O\'Connor', '+61 423 555 044', 'whatsapp', 'quote', 'HOT', 'quoted', 4, 3, 'one_time', 'Bondi', 'Hi, need an end-of-lease clean this week, 4 bed 3 bath', 0.3],
  ['Priya Nair', '+61 401 555 077', 'form', 'recurring', 'HOT', 'booked', 2, 1, 'weekly', 'Brunswick', 'Weekly clean please, 2 bed apartment', 1],
  ['Tom Becker', '+61 488 555 012', 'google', 'quote', 'WARM', 'quoted', 3, 2, 'monthly', 'Fremantle', 'Quote for monthly house clean', 2],
  ['Emma Wilson', '+61 414 555 096', 'missed_call', 'quote', 'HOT', 'new', null, null, null, 'Newtown', 'Missed call, no details yet', 0.05],
  ['Liam Chen', '+61 430 555 031', 'form', 'quote', 'WARM', 'quoted', 5, 3, 'one_time', 'Chatswood', 'Deep clean before guests arrive, 5 bed 3 bath', 3],
  ['Olivia Brown', '+61 402 555 058', 'whatsapp', 'complaint', 'OWNER', 'new', 3, 2, 'biweekly', 'Richmond', 'Unhappy — kitchen was not cleaned properly last visit', 0.5],
  ['Noah Taylor', '+61 497 555 020', 'form', 'recurring', 'HOT', 'completed', 3, 2, 'biweekly', 'Subiaco', 'Fortnightly regular clean', 9],
  ['Ava Johnson', '+61 411 555 083', 'google', 'quote', 'WARM', 'lost', 2, 2, 'one_time', 'Manly', 'One-off spring clean', 6],
  ['Mia Anderson', '+61 426 555 065', 'missed_call', 'recurring', 'HOT', 'booked', 4, 2, 'weekly', 'Toorak', 'Missed call — weekly clean for family home', 4],
  ['Lucas Smith', '+61 439 555 049', 'form', 'quote', 'WARM', 'quoted', 3, 1, 'monthly', 'Hobart CBD', 'Monthly clean, 3 bed 1 bath', 5],
  ['Isabella Rossi', '+61 404 555 027', 'whatsapp', 'reschedule', 'WARM', 'booked', 2, 1, 'biweekly', 'Fitzroy', 'Can we move my clean from Friday to Monday?', 1.5],
  ['Ethan Wright', '+61 481 555 071', 'form', 'quote', 'WARM', 'new', 3, 2, 'one_time', 'Geelong', 'Bond clean quote please', 0.8],
  ['Charlotte Lee', '+61 415 555 039', 'google', 'recurring', 'HOT', 'completed', 4, 3, 'weekly', 'Mosman', 'Weekly housekeeping, 4 bed 3 bath', 12],
];

function seed(reset = false) {
  const count = db.prepare('SELECT COUNT(*) AS c FROM leads').get().c;
  if (count > 0 && !reset) return { seeded: false, leads: count };
  db.exec('DELETE FROM events; DELETE FROM reviews; DELETE FROM followups; DELETE FROM quotes; DELETE FROM leads;');

  const insLead = db.prepare(`INSERT INTO leads
    (name, phone, source, intent, priority, status, bedrooms, bathrooms, frequency, area, message, is_sample, created_at)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?)`);
  const insQuote = db.prepare(`INSERT INTO quotes (lead_id, amount, bedrooms, bathrooms, frequency, status, created_at)
    VALUES (?, ?, ?, ?, ?, ?, ?)`);
  const insFollow = db.prepare('INSERT INTO followups (lead_id, step, due_at, done_at, created_at) VALUES (?, ?, ?, ?, ?)');
  const insReview = db.prepare('INSERT INTO reviews (lead_id, customer, rating, text, status, created_at) VALUES (?, ?, ?, ?, ?, ?)');

  const ids = LEADS.map(([name, phone, source, intent, priority, status, bed, bath, freq, area, message, ago]) => {
    const id = Number(insLead.run(name, phone, source, intent, priority, status, bed, bath, freq, area, message, daysAgo(ago)).lastInsertRowid);
    logEvent(id, 'lead_created', `${source} · ${intent} · ${priority}`);
    const amount = quoteAmount({ bedrooms: bed, bathrooms: bath, frequency: freq });
    if (amount && ['quoted', 'booked', 'completed', 'lost'].includes(status)) {
      const qStatus = status === 'lost' ? 'declined' : ['booked', 'completed'].includes(status) ? 'accepted' : 'sent';
      insQuote.run(id, amount, bed, bath, freq, qStatus, daysAgo(ago));
      logEvent(id, 'quote_sent', `A$${amount} ${freq || ''}`.trim());
    }
    // Day 1 / 3 / 7 follow-up plan for quoted leads (stops on reply — status change)
    if (status === 'quoted') {
      insFollow.run(id, 'day1', daysFromNow(1 - ago), ago > 1 ? daysAgo(ago - 1) : null, daysAgo(ago));
      insFollow.run(id, 'day3', daysFromNow(3 - ago), null, daysAgo(ago));
      insFollow.run(id, 'day7', daysFromNow(7 - ago), null, daysAgo(ago));
    }
    if (status === 'completed') {
      insFollow.run(id, 'review', daysAgo(ago - 0.2), daysAgo(ago - 0.2), daysAgo(ago));
      insFollow.run(id, 'recurring_offer', daysFromNow(2), null, daysAgo(ago));
    }
    return id;
  });

  // Reviews: two received (sample), one requested awaiting reply
  insReview.run(ids[7], 'Noah Taylor', 5, 'Spotless every fortnight. Booking and reminders just happen.', 'received', daysAgo(8));
  insReview.run(ids[13], 'Charlotte Lee', 5, 'They replied within minutes and the house has never looked better.', 'received', daysAgo(10));
  insReview.run(ids[2], 'Priya Nair', null, null, 'requested', daysAgo(0.4));

  return { seeded: true, leads: LEADS.length };
}

if (require.main === module) {
  console.log(seed(process.argv.includes('--reset')));
}
module.exports = { seed };
