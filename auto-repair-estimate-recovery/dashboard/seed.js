'use strict';
/** Sample seed — labelled Sample in the UI. Real estimates arrive from n8n.
 * Sample line prices use sourced US invoice medians (ARI 2026, 556,458
 * invoices from 3,622 independent shops): front pads+rotors $378, battery
 * $295, oil change $85, brake fluid flush $150, alternator $464. In live
 * use every price comes from the shop; a missing price holds the estimate.
 * Usage: node seed.js [--reset] */
const store = require('./db');
if (process.argv.includes('--reset')) {
  store.db.exec('DELETE FROM events; DELETE FROM owner_tasks; DELETE FROM deferred; DELETE FROM estimates;');
}
const estimates = [
  { estimate_id: 'EST-101', name: 'Mike Alvarez', phone: '+12125550141', vehicle: '2019 Ford F-150',
    photo_evidence: true, priority: 'HOT', priority_score: 90,
    priority_reasons: ['1 safety item(s) waiting', 'estimate $758', 'photo evidence attached'],
    items: [
      { name: 'Front brake pads + rotors', tier: 'safety', price_usd: 378 },
      { name: 'Battery replacement', tier: 'soon', price_usd: 295 },
      { name: 'Oil change', tier: 'watch', price_usd: 85 }],
    safety_total: 378, soon_total: 295, watch_total: 85, total_usd: 758, safety_count: 1,
    status: 'ESTIMATE_SENT', is_sample: 1,
    owner_alert: '[HOT 90] Estimate EST-101 sent: Mike Alvarez, 2019 Ford F-150, total $758 (safety $378). Waiting on customer approval.' },
  { estimate_id: 'EST-102', name: 'Sarah Johnson', phone: '+13125550187', vehicle: '2021 Honda CR-V',
    photo_evidence: true, priority: 'WARM', priority_score: 60,
    priority_reasons: ['estimate $235', 'photo evidence attached'],
    items: [
      { name: 'Oil change', tier: 'soon', price_usd: 85 },
      { name: 'Brake fluid flush', tier: 'watch', price_usd: 150 }],
    safety_total: 0, soon_total: 85, watch_total: 150, total_usd: 235, safety_count: 0,
    status: 'ESTIMATE_SENT', is_sample: 1 },
  { estimate_id: 'EST-103', name: 'David Kim', phone: '+14155550163', vehicle: '2018 Toyota Camry',
    photo_evidence: true, priority: 'HOT', priority_score: 85,
    priority_reasons: ['1 safety item(s) waiting', 'estimate $842', 'photo evidence attached'],
    items: [
      { name: 'Front brake pads + rotors', tier: 'safety', price_usd: 378 },
      { name: 'Alternator', tier: 'soon', price_usd: 464 }],
    safety_total: 378, soon_total: 464, watch_total: 0, total_usd: 842, safety_count: 1,
    status: 'ESTIMATE_SENT', is_sample: 1 },
  { estimate_id: 'EST-104', name: 'Emma Wilson', phone: '+16175550129', vehicle: '2020 Jeep Wrangler',
    photo_evidence: false, priority: 'STANDARD', priority_score: 30,
    priority_reasons: ['estimate $295'],
    items: [{ name: 'Battery replacement', tier: 'soon', price_usd: 295 }],
    safety_total: 0, soon_total: 295, watch_total: 0, total_usd: 295, safety_count: 0,
    status: 'ESTIMATE_SENT', is_sample: 1 },
  { estimate_id: 'EST-105', name: 'James Carter', phone: '+17135550174', vehicle: '2017 Chevy Silverado',
    photo_evidence: false, priority: 'STANDARD', priority_score: 20, priority_reasons: [],
    items: [{ name: 'Front brake pads + rotors', tier: 'safety', price_usd: null }],
    safety_total: 0, soon_total: 0, watch_total: 0, total_usd: 0, safety_count: 1,
    status: 'NEEDS_DETAILS', is_sample: 1,
    errors: ['shop price missing for: Front brake pads + rotors'],
    owner_alert: '[ESTIMATE HELD] EST-105 not sent: shop price missing for: Front brake pads + rotors. Fix and resend - no price was guessed.' },
];
for (const e of estimates) store.upsertEstimate(e);
// Replies across every state the owner needs to see.
store.applyApproval('EST-103', { status: 'APPROVED_SAFETY_ONLY', approved_total_usd: 378,
  deferred_total_usd: 464,
  deferred_items: [{ name: 'Alternator', tier: 'soon', price_usd: 464 }],
  customer_reply: 'Thanks David Kim, approved: safety work only, $378 (before tax). We are starting now.',
  owner_note: 'Estimate EST-103 safety-only approved $378; deferred $464 with 14/42-day follow-up plan.' });
store.applyApproval('EST-104', { status: 'DECLINED', approved_total_usd: 0, deferred_total_usd: 295,
  deferred_items: [{ name: 'Battery replacement', tier: 'soon', price_usd: 295 }],
  customer_reply: 'No problem Emma Wilson, nothing will be done and there is no charge for the estimate.',
  owner_alert: '[DECLINED] Estimate EST-104 $295 declined. 14/42-day follow-up plan set.' });
store.applyJobComplete('EST-103', { status: 'READY_FOR_PICKUP', invoice_allowed: true,
  invoice_amount_usd: 378, approved_total_usd: 378,
  next_service_reminder: new Date(Date.now() + 180 * 86400000).toISOString().slice(0, 10),
  customer_message: 'Hi David Kim, your 2018 Toyota Camry is ready for pickup. Total: $378 (before tax), exactly as approved.',
  owner_note: 'Job EST-103 completed, invoice $378 within approved $378; pickup + review sent.' });
console.log('seeded', store.listEstimates().length, 'estimates,',
  store.listDeferred().length, 'deferred,', store.listTasks().length, 'tasks');
