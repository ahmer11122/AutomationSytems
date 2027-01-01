'use strict';
/** Dashboard tests — run against a throwaway DB. Usage: node test.js */
process.env.DB_PATH = require('node:path').join(__dirname, 'test.db');
const fs = require('node:fs');
for (const suffix of ['', '-wal', '-shm']) {
  try { fs.unlinkSync(process.env.DB_PATH + suffix); } catch {}
}
const store = require('./db');
let passed = 0, failed = 0;
function check(name, cond) {
  if (cond) { passed++; console.log('PASS', name); }
  else { failed++; console.log('FAIL', name); }
}
function throws(name, fn) {
  try { fn(); check(name, false); } catch { check(name, true); }
}
const est = (id, extra = {}) => ({
  estimate_id: id, name: 'Test Customer', phone: '+12125550141',
  vehicle: '2019 Ford F-150', photo_evidence: true, priority: 'HOT', priority_score: 90,
  priority_reasons: ['1 safety item(s) waiting'],
  items: [{ name: 'Front brake pads + rotors', tier: 'safety', price_usd: 378 },
          { name: 'Battery replacement', tier: 'soon', price_usd: 295 }],
  safety_total: 378, soon_total: 295, watch_total: 0, total_usd: 673, safety_count: 1,
  status: 'ESTIMATE_SENT', is_sample: 1, ...extra });

// Intake
const e1 = store.upsertEstimate(est('EST-T1'));
check('estimate sent stored', e1.status === 'estimate_sent' && e1.total_usd === 673);
check('hot estimate raises task', store.listTasks().some(t => t.type === 'hot_estimate' && t.status === 'open'));
throws('unknown intake status rejected', () => store.upsertEstimate(est('EST-TX', { status: 'WHATEVER' })));
throws('missing estimate_id rejected', () => store.upsertEstimate({ status: 'ESTIMATE_SENT' }));
const held = store.upsertEstimate(est('EST-T2', { status: 'NEEDS_DETAILS',
  errors: ['shop price missing for: Front brake pads + rotors'] }));
check('held estimate stored with errors', held.status === 'needs_details' && held.errors.length === 1);
check('held estimate raises fix task', store.listTasks().some(t => t.type === 'fix_estimate'));

// Approval: safety only -> deferred record with dated plan
const a1 = store.applyApproval('EST-T1', { status: 'APPROVED_SAFETY_ONLY',
  approved_total_usd: 378, deferred_total_usd: 295,
  deferred_items: [{ name: 'Battery replacement', tier: 'soon', price_usd: 295 }] });
check('safety-only approval stored', a1.status === 'approved_safety_only' && a1.approved_total_usd === 378);
const d1 = store.getDeferred('EST-T1');
check('deferred record created', !!d1 && d1.total_usd === 295 && d1.status === 'open');
check('follow-up dates set 14/42', !!d1.photo_text_due && !!d1.final_call_due && d1.photo_text_due < d1.final_call_due);
throws('unknown approval status rejected', () => store.applyApproval('EST-T1', { status: 'MAYBE' }));
check('approval for missing estimate returns null', store.applyApproval('EST-NOPE', { status: 'APPROVED_ALL' }) === null);

// Declined safety work -> urgent advisor task + safety_declined flag
store.upsertEstimate(est('EST-T3'));
store.applyApproval('EST-T3', { status: 'DECLINED', approved_total_usd: 0, deferred_total_usd: 673,
  deferred_items: est('x').items,
  advisor_call_task: 'Safety item(s) declined: advisor to call within 3 days.' });
check('declined safety flagged', store.getDeferred('EST-T3').safety_declined === true);
check('urgent advisor task raised', store.listTasks().some(t =>
  t.type === 'safety_declined_call' && t.priority === 'urgent' && t.status === 'open'));

// Complaint / handoff / clarify
store.upsertEstimate(est('EST-T4'));
store.applyApproval('EST-T4', { status: 'OWNER_ALERT_COMPLAINT', owner_alert: '[COMPLAINT] test' });
check('complaint urgent task', store.listTasks().some(t => t.type === 'complaint' && t.priority === 'urgent'));
store.upsertEstimate(est('EST-T5'));
const clar = store.applyApproval('EST-T5', { status: 'CLARIFY' });
check('clarify keeps estimate open', clar.status === 'clarify');

// Follow-up steps + suppression bookkeeping
const f1 = store.applyFollowup('EST-T1', { status: 'FOLLOWUP_SENT', step: 'photo_text' });
check('photo text marked sent', f1.followups_sent.includes('photo_text'));
store.applyFollowup('EST-T1', { status: 'FOLLOWUP_TASK', step: 'final_call', owner_alert: '[FINAL] call' });
check('final call task raised', store.listTasks().some(t => t.type === 'final_followup_call'));
throws('unknown follow-up status rejected', () => store.applyFollowup('EST-T1', { status: 'SPAM' }));
const booked = store.bookDeferred('EST-T1');
check('deferred booked stops follow-ups', booked.status === 'booked');
throws('double book refused', () => store.bookDeferred('EST-T1'));

// Billing guard
throws('completion without approval refused', () =>
  store.applyJobComplete('EST-T5', { status: 'READY_FOR_PICKUP', invoice_allowed: true, invoice_amount_usd: 673 }));
const blocked = store.applyJobComplete('EST-T1', { status: 'UNAPPROVED_EXTRA_BLOCKED',
  invoice_allowed: false, approved_total_usd: 378, final_total_usd: 450,
  owner_alert: '[BILLING GUARD] test' });
check('unapproved extra blocks invoice', blocked.status === 'billing_blocked' && blocked.invoice_allowed === false);
check('billing guard urgent task', store.listTasks().some(t => t.type === 'billing_guard' && t.priority === 'urgent'));
const ready = store.applyJobComplete('EST-T1', { status: 'READY_FOR_PICKUP', invoice_allowed: true,
  invoice_amount_usd: 378, approved_total_usd: 378, next_service_reminder: '2027-07-01' });
check('ready for pickup with invoice allowed', ready.status === 'ready_for_pickup' && ready.invoice_allowed === true && ready.invoice_amount_usd === 378);
throws('double completion refused', () =>
  store.applyJobComplete('EST-T1', { status: 'READY_FOR_PICKUP', invoice_allowed: true, invoice_amount_usd: 378 }));
throws('intake re-post after final refused', () => store.upsertEstimate(est('EST-T1')));

// Opt-out closes deferred
store.upsertEstimate(est('EST-T6'));
store.applyApproval('EST-T6', { status: 'DECLINED', deferred_items: [{ name: 'Oil change', tier: 'watch', price_usd: 85 }], deferred_total_usd: 85 });
store.applyApproval('EST-T6', { status: 'OPTED_OUT' });
check('opt-out closes deferred', store.getDeferred('EST-T6').status === 'opted_out');

// Tasks + stats + events
const task = store.listTasks().find(t => t.status === 'open');
store.completeTask(task.id);
check('task completed', store.listTasks().find(t => t.id === task.id).status === 'done');
throws('double task completion refused', () => store.completeTask(task.id));
const s = store.stats();
check('stats waiting value', typeof s.waiting_value_usd === 'number');
check('stats deferred value excludes booked/opted-out', s.deferred_value_usd === 673);
check('stats invoice ready', s.invoice_ready_usd === 378);
check('events logged', store.listEvents().length > 10);
check('sample flag preserved', store.getEstimate('EST-T1').is_sample === true);

console.log(`\n${passed} passed, ${failed} failed`);
process.exit(failed ? 1 : 0);
