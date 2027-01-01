'use strict';
/** Dashboard tests — run against a throwaway DB. Usage: node test.js */
process.env.DB_PATH = require('node:path').join(__dirname, 'test.db');
const fs = require('node:fs');
for (const f of ['test.db', 'test.db-wal', 'test.db-shm'])
  try { fs.unlinkSync(require('node:path').join(__dirname, f)); } catch {}
const store = require('./db');
let pass = 0, fail = 0;
function ok(cond, name) { if (cond) { pass++; } else { fail++; console.log('FAIL', name); } }
function throws(fn, name) { try { fn(); ok(false, name); } catch { ok(true, name); } }

// Quote intake: sourced range, hot task, owner-to-price, needs details.
const hot = store.upsertQuote({ quote_id: 'GRD-T1', name: 'Sarah', phone: '+61412345678',
  suburb: 'Parramatta', lawn_size: 'medium', service: 'mow', frequency: 'fortnightly',
  has_photos: true, quote_aud: 75, quote_range_aud: [60, 120], priority: 'HOT',
  priority_score: 80, priority_reasons: ['recurring round customer'], status: 'QUOTE_SENT' });
ok(hot.status === 'quote_sent' && hot.quote_aud === 75 && hot.quote_low_aud === 60, 'hot quote stored with sourced range');
ok(store.listTasks().some(t => t.type === 'hot_quote' && t.status === 'open'), 'hot quote raises owner task');
const large = store.upsertQuote({ quote_id: 'GRD-T2', name: 'David', phone: '+61423456789',
  suburb: 'Chatswood', lawn_size: 'large', service: 'cleanup', frequency: 'one_off',
  quote_aud: null, quote_range_aud: null, priority: 'WARM', priority_score: 60, status: 'QUOTE_SENT' });
ok(large.owner_to_price === true && large.quote_aud === null, 'large block has no invented price');
ok(store.listTasks().some(t => t.type === 'price_from_photos'), 'owner-to-price task created');
const nd = store.upsertQuote({ quote_id: 'GRD-T3', name: 'Liam', status: 'NEEDS_DETAILS',
  errors: ['suburb missing'] });
ok(nd.status === 'needs_details' && nd.errors.length === 1, 'needs-details quote stored');
throws(() => store.upsertQuote({ quote_id: 'GRD-T4', status: 'WHATEVER' }), 'unknown quote status rejected');
throws(() => store.upsertQuote({ status: 'QUOTE_SENT' }), 'quote_id required');

// Booking a quote onto the round.
const booked = store.bookQuote('GRD-T1', { visit_date: '2027-01-03', amount_aud: 75 });
ok(booked.quote.status === 'booked_round' && booked.visit.status === 'scheduled', 'quote booked onto round');
ok(booked.visit.visit_id === 'VIS-T1', 'visit id derived from quote');
throws(() => store.bookQuote('GRD-T1', {}), 'double booking refused');
throws(() => store.upsertQuote({ quote_id: 'GRD-T1', status: 'QUOTE_SENT' }), 'booked quote re-post refused');
ok(store.declineQuote('GRD-T3').status === 'declined', 'quote declined');

// Round replies.
store.addVisit({ visit_id: 'VIS-T2', name: 'James', phone: '+61467890123', suburb: 'Auburn',
  service: 'mow', frequency: 'fortnightly', visit_date: '2027-01-02', amount_aud: 75 });
ok(store.applyReply('VIS-T2', { status: 'VISIT_CONFIRMED' }).status === 'confirmed', 'visit confirmed');
store.addVisit({ visit_id: 'VIS-T3', name: 'Olivia', phone: '+61478901234',
  service: 'mow', frequency: 'weekly', visit_date: '2027-01-02', amount_aud: 75 });
const skipped = store.applyReply('VIS-T3', { status: 'VISIT_SKIPPED_ROUND_KEPT', next_visit_at: '2027-01-09' });
ok(skipped.status === 'skipped_round_kept' && skipped.next_visit_at === '2027-01-09', 'skip keeps round, next visit kept');
throws(() => store.applyReply('VIS-T3', { status: 'VISIT_CONFIRMED' }), 'reply after skip refused');
throws(() => store.applyCompletion('VIS-T3', { status: 'VISIT_COMPLETED', invoice_allowed: true }),
  'skipped visit cannot be billed');
store.addVisit({ visit_id: 'VIS-T4', name: 'Noah', phone: '+61489012345', visit_date: '2027-01-04' });
ok(store.applyReply('VIS-T4', { status: 'RESCHEDULE_REQUESTED', owner_alert: '[RESCHEDULE] Noah' })
  .status === 'reschedule_requested', 'reschedule requested');
ok(store.listTasks().some(t => t.type === 'reschedule' && t.ref_id === 'VIS-T4'), 'reschedule task created');
store.addVisit({ visit_id: 'VIS-T5', name: 'Ava', phone: '+61490123456', visit_date: '2027-01-04' });
const bump = store.applyReply('VIS-T5', { status: 'BUMP_ACCEPTED', visit_date: '2027-01-06' });
ok(bump.status === 'bump_accepted' && bump.visit_date === '2027-01-06', 'weather bump accepted, date moved');
store.addVisit({ visit_id: 'VIS-T6', name: 'Lucas', phone: '+61401234567', visit_date: '2027-01-04' });
const complaint = store.applyReply('VIS-T6', { status: 'OWNER_ALERT_COMPLAINT', urgent: true,
  owner_alert: '[COMPLAINT] Lucas' });
ok(complaint.status === 'complaint' && complaint.urgent === true, 'complaint urgent');
ok(store.listTasks().some(t => t.type === 'complaint' && t.priority === 'urgent'), 'urgent complaint task');
throws(() => store.applyReply('VIS-T6', { status: 'NOPE' }), 'unknown reply status rejected');
ok(store.applyReply('VIS-MISSING', { status: 'VISIT_CONFIRMED' }) === null, 'missing visit returns null');

// Billing guard: invoice only with completed + photo proof.
const done = store.applyCompletion('VIS-T2', { status: 'VISIT_COMPLETED', completed: true,
  photo_proof: true, invoice_allowed: true, invoice_amount_aud: 75, review_request: true });
ok(done.status === 'completed' && done.invoice_allowed === true && done.review_requested === true,
  'completed with photo proof allows invoice + review');
throws(() => store.applyCompletion('VIS-T2', { status: 'VISIT_COMPLETED', invoice_allowed: true }),
  'double completion refused');
store.addVisit({ visit_id: 'VIS-T7', name: 'Mia', phone: '+61411111111', visit_date: '2027-01-01', amount_aud: 75 });
const noPhoto = store.applyCompletion('VIS-T7', { status: 'COMPLETED_PHOTO_MISSING',
  completed: true, photo_proof: false, invoice_allowed: false, owner_alert: '[PHOTO MISSING]' });
ok(noPhoto.status === 'photo_missing' && noPhoto.invoice_allowed === false, 'no photo proof holds invoice');
ok(store.listTasks().some(t => t.type === 'photo_proof' && t.ref_id === 'VIS-T7'), 'photo task created');
store.addVisit({ visit_id: 'VIS-T8', name: 'Ben', phone: '+61422222222', visit_date: '2027-01-01', amount_aud: 75 });
const missed = store.applyCompletion('VIS-T8', { status: 'VISIT_NOT_COMPLETED',
  completed: false, invoice_allowed: false, owner_alert: '[BILLING GUARD]' });
ok(missed.status === 'not_completed' && missed.invoice_allowed === false, 'not completed blocks invoice');
ok(store.listTasks().some(t => t.type === 'rebook_visit' && t.ref_id === 'VIS-T8'), 'rebook task created');
// Even if a payload wrongly claims invoice_allowed on a held status, guard holds.
store.addVisit({ visit_id: 'VIS-T9', name: 'Eve', phone: '+61433333333', visit_date: '2027-01-01' });
ok(store.applyCompletion('VIS-T9', { status: 'COMPLETED_PHOTO_MISSING', invoice_allowed: true })
  .invoice_allowed === false, 'billing guard cannot be bypassed by payload');

// Tasks + stats + events.
const task = store.listTasks().find(t => t.status === 'open');
ok(store.completeTask(task.id).status === 'done', 'task completed');
throws(() => store.completeTask(task.id), 'double task completion refused');
const s = store.stats(new Date('2027-01-02T00:00:00Z'));
ok(s.completed === 1 && s.skipped_round_kept === 1, 'stats counts');
ok(s.invoice_held === 3, 'invoice held count');
ok(s.invoice_ready_aud === 75, 'invoice ready total');
ok(s.hot_quotes === 0 && s.owner_to_price === 1, 'quote stats after booking');
ok(store.listEvents().length > 10, 'events logged');
ok(store.listVisits().length === 9 && store.listQuotes().length === 3, 'lists complete');

console.log(`dashboard tests: ${pass} passed, ${fail} failed`);
process.exit(fail ? 1 : 0);
