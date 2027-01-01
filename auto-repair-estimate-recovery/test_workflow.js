// Tests run the ACTUAL jsCode from auto-repair-workflow.json (not a copy).
// Sample prices are sourced US medians (ARI 2026): brake pads+rotors $378,
// battery $295, oil change $85. Labelled Sample wherever shown to a customer.
const fs = require('fs'), path = require('path');
const wf = JSON.parse(fs.readFileSync(path.join(__dirname, 'auto-repair-workflow.json'), 'utf8'));
const code = name => wf.nodes.find(n => n.name === name).parameters.jsCode;
function run(name, json) {
  const $input = { first: () => ({ json }) };
  return new Function('$input', code(name))($input)[0].json;
}
let pass = 0, fail = 0;
const check = (label, cond) => { cond ? pass++ : fail++; console.log((cond ? 'PASS' : 'FAIL') + ' ' + label); };
const base = { name: 'Sample Dana', phone: '415 555 0132', vehicle: '2019 Toyota Camry',
  photo_evidence: true,
  items: [
    { name: 'Front brake pads and rotors', tier: 'safety', price_usd: 378 },
    { name: 'Battery replacement', tier: 'soon', price_usd: 295 },
    { name: 'Oil change', tier: 'watch', price_usd: 85 },
  ] };

// 1 intake: totals per tier, HOT (safety + value + photo), message tiered
let v = run('Validate + Tier Estimate', { body: { ...base } });
check('US phone normalized +1', v.phone === '+14155550132' && v.phone_valid);
check('tier totals 378/295/85 total 758', v.valid && v.safety_total === 378 &&
  v.soon_total === 295 && v.watch_total === 85 && v.total_usd === 758);
check('safety+value+photo scored HOT', v.priority === 'HOT' && v.priority_score >= 70);
let s = run('Send Tiered Estimate', v);
check('estimate sent, work may not start yet', s.status === 'ESTIMATE_SENT' && s.work_may_start === false);
check('message has tiers, total, reply options', s.customer_reply.includes('Fix today (safety)') &&
  s.customer_reply.includes('$758') && s.customer_reply.includes('Reply 2') &&
  s.customer_reply.includes('Nothing starts until you approve'));

// 2 missing shop price -> held, never invented
v = run('Validate + Tier Estimate', { body: { ...base,
  items: [{ name: 'Alternator replacement', tier: 'soon' }] } });
let r = run('Hold Estimate', v);
check('missing price held with owner alert', !v.valid && r.status === 'NEEDS_DETAILS' &&
  r.owner_alert.includes('no price was guessed') && r.work_may_start === false);
v = run('Validate + Tier Estimate', { body: { phone: '123', items: [] } });
check('invalid intake rejected with reasons', !v.valid && v.errors.length >= 3);
v = run('Validate + Tier Estimate', { body: { ...base, message: 'STOP' } });
r = run('Hold Estimate', v);
check('STOP opt-out', v.opt_out && r.status === 'OPTED_OUT');

// 3 approval replies
const est = { estimate_id: 'EST-1', name: 'Sample Dana', phone: '+14155550132',
  vehicle: '2019 Toyota Camry', items: base.items };
let a = run('Handle Approval Reply', { body: { estimate: est, reply: '1' } });
check('reply 1 approves all $758, work may start', a.status === 'APPROVED_ALL' &&
  a.approved_total_usd === 758 && a.work_may_start === true && a.deferred_items.length === 0);
a = run('Handle Approval Reply', { body: { estimate: est, reply: '2' } });
check('reply 2 safety only $378, deferred $380 + plan', a.status === 'APPROVED_SAFETY_ONLY' &&
  a.approved_total_usd === 378 && a.deferred_total_usd === 380 &&
  a.followup_plan.length === 2 && a.followup_plan[0].after_days === 14 &&
  a.followup_plan[1].after_days === 42);
a = run('Handle Approval Reply', { body: { estimate: est, reply: '3' } });
check('reply 3 declined, safety advisor-call task, no work', a.status === 'DECLINED' &&
  a.work_may_start === false && !!a.advisor_call_task && a.approved_total_usd === 0);
a = run('Handle Approval Reply', { body: { estimate: est, reply: 'You overcharged me' } });
check('complaint -> urgent owner alert, no work', a.status === 'OWNER_ALERT_COMPLAINT' &&
  a.urgent && a.work_may_start === false);
a = run('Handle Approval Reply', { body: { estimate: est, reply: 'HUMAN' } });
check('HUMAN handoff', a.status === 'OWNER_HANDOFF' && a.work_may_start === false);
a = run('Handle Approval Reply', { body: { estimate: est, reply: 'ok thanks' } });
check('unclear reply clarified, nothing guessed', a.status === 'CLARIFY' && a.work_may_start === false);

// 4 declined follow-up suppression + send
const deferred = { estimate_id: 'EST-1', name: 'Sample Dana', phone: '+14155550132',
  vehicle: '2019 Toyota Camry', deferred_items: [base.items[1]], followups_sent: [] };
let f = run('Declined Follow-up', { body: { deferred, step: 'photo_text' } });
check('14-day photo text names item + price', f.status === 'FOLLOWUP_SENT' &&
  f.customer_message.includes('Battery replacement') && f.customer_message.includes('$295'));
f = run('Declined Follow-up', { body: { deferred: { ...deferred, booked: true }, step: 'photo_text' } });
check('follow-up suppressed when booked', f.status === 'FOLLOWUP_SUPPRESSED');
f = run('Declined Follow-up', { body: { deferred: { ...deferred, opted_out: true }, step: 'photo_text' } });
check('follow-up suppressed when opted out', f.status === 'FOLLOWUP_SUPPRESSED');
f = run('Declined Follow-up', { body: { deferred: { ...deferred, followups_sent: ['photo_text'] }, step: 'photo_text' } });
check('follow-up step not sent twice', f.status === 'FOLLOWUP_SUPPRESSED');
f = run('Declined Follow-up', { body: { deferred, step: 'final_call' } });
check('42-day final is advisor-call task', f.status === 'FOLLOWUP_TASK' && f.customer_message === null);

// 5 billing guard
let c = run('Billing Guard + Pickup', { body: { estimate: est, completed: false,
  approved_total_usd: 378, final_total_usd: 378 } });
check('not completed -> invoice blocked', c.status === 'JOB_NOT_COMPLETED' && c.invoice_allowed === false);
c = run('Billing Guard + Pickup', { body: { estimate: est, completed: true,
  approved_total_usd: 378, final_total_usd: 463 } });
check('unapproved extra $85 blocked', c.status === 'UNAPPROVED_EXTRA_BLOCKED' &&
  c.invoice_allowed === false && c.over_by_usd === 85);
c = run('Billing Guard + Pickup', { body: { estimate: est, completed: true,
  approved_total_usd: 378, final_total_usd: 378, next_service_months: 6 } });
check('within approved -> pickup, invoice, reminder, review', c.status === 'READY_FOR_PICKUP' &&
  c.invoice_allowed === true && c.invoice_amount_usd === 378 &&
  !!c.next_service_reminder && c.review_request === true);
c = run('Billing Guard + Pickup', { body: { estimate: est, completed: true, final_total_usd: 378 } });
check('missing approved total -> invoice held', c.status === 'TOTALS_MISSING' && c.invoice_allowed === false);

console.log(`\n${pass}/${pass + fail} passed`);
process.exit(fail ? 1 : 0);
