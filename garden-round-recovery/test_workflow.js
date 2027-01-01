// Tests run the ACTUAL jsCode from garden-workflow.json (not a copy).
const fs = require('fs'), path = require('path');
const wf = JSON.parse(fs.readFileSync(path.join(__dirname, 'garden-workflow.json'), 'utf8'));
const code = name => wf.nodes.find(n => n.name === name).parameters.jsCode;
function run(name, json) {
  const $input = { first: () => ({ json }) };
  return new Function('$input', code(name))($input)[0].json;
}
let pass = 0, fail = 0;
const check = (label, cond) => { cond ? pass++ : fail++; console.log((cond ? 'PASS' : 'FAIL') + ' ' + label); };
const base = { name: 'Sarah', phone: '0412 345 678', suburb: 'Parramatta',
  lawn_size: 'medium', service: 'maintenance', frequency: 'fortnightly', has_photos: true };

// 1 medium fortnightly with photos -> sourced A$75 typical, range 60-120, HOT
let v = run('Validate + Sourced Quote', { body: { ...base } });
check('AU phone normalized +61', v.phone === '+61412345678' && v.phone_valid);
check('medium fortnightly quote A$75 range 60-120', v.valid && v.quote_aud === 75 &&
  v.quote_range_aud[0] === 60 && v.quote_range_aud[1] === 120);
check('recurring+photos scored HOT', v.priority === 'HOT' && v.priority_score >= 70);
let q = run('Instant Quote Reply', v);
check('quote reply sent with price + owner alert', q.status === 'QUOTE_SENT' &&
  q.customer_reply.includes('A$75') && q.owner_alert.includes('HOT'));
check('round confirmation template has skip-keeps-round', q.round_confirmation_template.includes('skip this visit'));

// 2 one-off medium -> A$100 typical; small -> range only, no invented typical
v = run('Validate + Sourced Quote', { body: { ...base, frequency: 'one_off', service: 'mow' } });
check('one-off medium A$100 range 65-150', v.quote_aud === 100 && v.quote_range_aud[1] === 150);
v = run('Validate + Sourced Quote', { body: { ...base, lawn_size: 'small' } });
check('small range only 45-100, no typical invented', v.quote_aud === null &&
  v.quote_range_aud[0] === 45 && v.quote_range_aud[1] === 100);

// 3 large block -> NO invented price, owner prices from photos
v = run('Validate + Sourced Quote', { body: { ...base, lawn_size: 'large' } });
q = run('Instant Quote Reply', v);
check('large block no auto price', v.quote_aud === null && v.quote_range_aud === null &&
  q.customer_reply.includes('confirm the exact price from photos'));

// 4 invalid + STOP
v = run('Validate + Sourced Quote', { body: { phone: '123', lawn_size: 'huge' } });
let r = run('Ask For Missing Details', v);
check('invalid rejected with reasons', !v.valid && v.errors.length >= 3 && r.status === 'NEEDS_DETAILS');
v = run('Validate + Sourced Quote', { body: { ...base, message: 'STOP' } });
r = run('Ask For Missing Details', v);
check('STOP opt-out', v.opt_out && r.status === 'OPTED_OUT');

// 5 round replies
const visit = { visit_id: 'VST-1', name: 'Sarah', phone: '+61412345678', next_visit_at: '2027-01-14' };
let p = run('Handle Round Reply', { body: { visit, reply: '1' } });
check('reply 1 confirms visit', p.status === 'VISIT_CONFIRMED');
p = run('Handle Round Reply', { body: { visit, reply: '2' } });
check('skip keeps round, no charge', p.status === 'VISIT_SKIPPED_ROUND_KEPT' &&
  p.round_cancelled === false && p.customer_reply.includes('No charge'));
p = run('Handle Round Reply', { body: { visit, reply: '3' } });
check('reschedule asks day + owner alert', p.status === 'RESCHEDULE_REQUESTED' && !!p.owner_alert);
const bumped = { ...visit, bump_offered: true, bump_new_date: 'Friday' };
p = run('Handle Round Reply', { body: { visit: bumped, reply: '1' } });
check('weather bump accepted to Friday', p.status === 'BUMP_ACCEPTED' && p.visit_date === 'Friday');
p = run('Handle Round Reply', { body: { visit: bumped, reply: '2' } });
check('weather bump alternative requested', p.status === 'BUMP_ALTERNATIVE_REQUESTED');
p = run('Handle Round Reply', { body: { visit, reply: 'You charged me and never came' } });
check('complaint -> urgent owner alert', p.status === 'OWNER_ALERT_COMPLAINT' && p.urgent);
p = run('Handle Round Reply', { body: { visit, reply: 'HUMAN' } });
check('HUMAN handoff', p.status === 'OWNER_HANDOFF');
p = run('Handle Round Reply', { body: { visit, reply: 'ok thanks' } });
check('unclear reply clarified not guessed', p.status === 'CLARIFY');

// 6 billing guard
let c = run('Billing Guard + Review', { body: { visit, completed: false, photo_proof: false } });
check('not completed -> invoice blocked, customer told no charge',
  c.status === 'VISIT_NOT_COMPLETED' && c.invoice_allowed === false &&
  c.customer_message.includes('not been charged'));
c = run('Billing Guard + Review', { body: { visit, completed: true, photo_proof: false, amount_aud: 75 } });
check('completed without photo -> invoice held', c.status === 'COMPLETED_PHOTO_MISSING' && c.invoice_allowed === false);
c = run('Billing Guard + Review', { body: { visit, completed: true, photo_proof: true, amount_aud: 75 } });
check('completed + photo -> invoice A$75 + review request', c.status === 'VISIT_COMPLETED' &&
  c.invoice_allowed === true && c.invoice_amount_aud === 75 && c.review_request === true);

console.log(`\n${pass}/${pass + fail} passed`);
process.exit(fail ? 1 : 0);
