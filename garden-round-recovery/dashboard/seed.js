'use strict';
/** Sample seed — labelled Sample in the UI. Real quotes/visits arrive from n8n.
 * Prices are the workflow's sourced indicative Australia ranges only
 * (fortnightly medium typically A$75, range A$60-120; one-off medium A$100,
 * A$65-150; small A$45-100). Large blocks carry no price until the owner
 * quotes from photos. Usage: node seed.js [--reset] */
const store = require('./db');
if (process.argv.includes('--reset')) {
  store.db.exec('DELETE FROM events; DELETE FROM owner_tasks; DELETE FROM visits; DELETE FROM quotes;');
}
const day = n => { const d = new Date(Date.now() + n * 86400000); return d.toISOString().slice(0, 10); };
const basis = 'Indicative Australia range from published 2026 price guides (whatsthedamage.com.au, jimsmowing.com.au); final price confirmed after photos/visit.';
const quotes = [
  { quote_id: 'GRD-101', name: 'Sarah Mitchell', phone: '+61412345678', suburb: 'Parramatta',
    lawn_size: 'medium', service: 'mow', frequency: 'fortnightly', has_photos: true,
    quote_aud: 75, quote_range_aud: [60, 120], quote_label: 'fortnightly maintenance, medium block',
    quote_basis: basis, priority: 'HOT', priority_score: 80,
    priority_reasons: ['recurring round customer', 'medium block', 'photos sent', 'suburb given'],
    status: 'QUOTE_SENT', is_sample: 1,
    owner_alert: '[HOT 80] New quote GRD-101: Sarah Mitchell, Parramatta, medium mow fortnightly, around A$75/visit.' },
  { quote_id: 'GRD-102', name: 'David Chen', phone: '+61423456789', suburb: 'Chatswood',
    lawn_size: 'large', service: 'cleanup', frequency: 'one_off', has_photos: true,
    quote_aud: null, quote_range_aud: null, quote_label: null,
    quote_basis: 'Large block: no fixed price quoted automatically; owner confirms after photos.',
    priority: 'WARM', priority_score: 60,
    priority_reasons: ['large block', 'cleanup job', 'photos sent', 'suburb given'],
    status: 'QUOTE_SENT', is_sample: 1,
    owner_alert: '[WARM 60] New quote GRD-102: David Chen, Chatswood, large cleanup one_off, owner to price from photos.' },
  { quote_id: 'GRD-103', name: 'Emma Wilson', phone: '+61434567890', suburb: 'Bondi',
    lawn_size: 'small', service: 'maintenance', frequency: 'fortnightly', has_photos: false,
    quote_aud: null, quote_range_aud: [45, 100], quote_label: 'regular service, small lawn',
    quote_basis: basis, priority: 'WARM', priority_score: 45,
    priority_reasons: ['recurring round customer', 'suburb given'],
    status: 'QUOTE_SENT', is_sample: 1,
    owner_alert: '[WARM 45] New quote GRD-103: Emma Wilson, Bondi, small maintenance fortnightly.' },
  { quote_id: 'GRD-104', name: 'Liam O\'Brien', phone: '+61445678901', suburb: '',
    lawn_size: '', service: 'mow', frequency: 'fortnightly', has_photos: false,
    quote_aud: null, quote_range_aud: null, priority: 'STANDARD', priority_score: 40,
    priority_reasons: ['recurring round customer'], status: 'NEEDS_DETAILS', is_sample: 1,
    errors: ['lawn size missing (small, medium or large)', 'suburb missing'] },
];
for (const q of quotes) store.upsertQuote(q);
// Round visits: existing members across every state the owner needs to see.
const visits = [
  { visit_id: 'VIS-201', name: 'Margaret Taylor', phone: '+61456789012', suburb: 'Ryde',
    service: 'mow', frequency: 'fortnightly', visit_date: day(0), next_visit_at: day(14),
    amount_aud: 75, is_sample: 1 },
  { visit_id: 'VIS-202', name: 'James Nguyen', phone: '+61467890123', suburb: 'Auburn',
    service: 'maintenance', frequency: 'fortnightly', visit_date: day(1), next_visit_at: day(15),
    amount_aud: 75, is_sample: 1 },
  { visit_id: 'VIS-203', name: 'Olivia Brown', phone: '+61478901234', suburb: 'Hornsby',
    service: 'mow', frequency: 'weekly', visit_date: day(1), next_visit_at: day(8),
    amount_aud: 75, is_sample: 1 },
  { visit_id: 'VIS-204', name: 'Noah Smith', phone: '+61489012345', suburb: 'Blacktown',
    service: 'hedge_trim', frequency: 'fortnightly', visit_date: day(2), next_visit_at: day(16),
    amount_aud: null, is_sample: 1 },
  { visit_id: 'VIS-205', name: 'Ava Johnson', phone: '+61490123456', suburb: 'Manly',
    service: 'mow', frequency: 'fortnightly', visit_date: day(-1), next_visit_at: day(13),
    amount_aud: 75, is_sample: 1 },
  { visit_id: 'VIS-206', name: 'Lucas White', phone: '+61401234567', suburb: 'Cronulla',
    service: 'mow', frequency: 'fortnightly', visit_date: day(-2), next_visit_at: day(12),
    amount_aud: 75, is_sample: 1 },
];
for (const v of visits) store.addVisit(v);
store.applyReply('VIS-201', { status: 'VISIT_CONFIRMED',
  customer_reply: 'Thanks Margaret Taylor, your garden visit is confirmed.' });
store.applyReply('VIS-203', { status: 'VISIT_SKIPPED_ROUND_KEPT', next_visit_at: day(8),
  customer_reply: 'No worries Olivia Brown, we will skip this visit. Your regular round stays booked.' });
store.applyReply('VIS-204', { status: 'RESCHEDULE_REQUESTED',
  owner_alert: '[RESCHEDULE] Noah Smith +61489012345 wants a different day for this visit.' });
store.applyCompletion('VIS-205', { status: 'VISIT_COMPLETED', completed: true, photo_proof: true,
  invoice_allowed: true, invoice_amount_aud: 75, review_request: true,
  owner_note: 'Visit completed with photo proof; invoice allowed A$75; review request sent.' });
store.applyCompletion('VIS-206', { status: 'COMPLETED_PHOTO_MISSING', completed: true,
  photo_proof: false, invoice_allowed: false,
  owner_alert: '[PHOTO MISSING] Visit VIS-206 marked completed without photo proof - invoice held until the crew adds the after photo.' });
console.log('seeded', store.listQuotes().length, 'quotes,', store.listVisits().length, 'visits');
