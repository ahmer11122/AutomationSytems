// Tests run the ACTUAL jsCode from cod-rto-workflow.json (not a copy).
const fs = require('fs'), path = require('path');
const wf = JSON.parse(fs.readFileSync(path.join(__dirname, 'cod-rto-workflow.json'), 'utf8'));
const code = name => wf.nodes.find(n => n.name === name).parameters.jsCode;
function run(name, json) {
  const $input = { first: () => ({ json }) };
  return new Function('$input', code(name))($input)[0].json;
}
let pass = 0, fail = 0;
const check = (label, cond) => { cond ? pass++ : fail++; console.log((cond ? 'PASS' : 'FAIL') + ' ' + label); };
const base = { order_id: 'ORD-1001', name: 'Ayesha', phone: '0300-1234567',
  items: [{ title: 'Kurti', qty: 1 }], total_pkr: 3499, payment: 'cod',
  address: 'House 12, Street 4, Block C, near Jamia Masjid', city: 'Lahore' };

// 1 normal COD order -> held, confirmation with 1/2/3, dispatch not allowed
let v = run('Validate + RTO Risk', { body: { ...base } });
check('phone normalized +92', v.phone === '+923001234567' && v.phone_valid);
check('valid low risk', v.valid && v.risk_level === 'LOW');
let c = run('Confirmation Plan + Dispatch Gate', v);
check('held awaiting confirmation, no dispatch', c.status === 'HELD_AWAITING_CONFIRMATION' && c.dispatch_allowed === false);
check('confirm + 2h reminder, dedup keys', c.confirmation_messages.length === 2 &&
  c.confirmation_messages[0].dedup_key === 'ORD-1001:confirm' &&
  c.confirmation_messages[1].send_after_minutes === 120);
check('message has amount, address, 1/2/3', c.confirmation_messages[0].text.includes('PKR 3499') &&
  c.confirmation_messages[0].text.includes('Reply 1') && c.confirmation_messages[0].text.includes('Lahore'));

// 2 high risk: repeat refuser + burst + short address -> held + call alert
v = run('Validate + RTO Risk', { body: { ...base, address: 'near bazar road side',
  past_refusals: 2, orders_last_2h_same_phone: 3 } });
check('high risk score', v.valid && v.risk_level === 'HIGH' && v.risk_score >= 50 && v.risk_reasons.length >= 3);
c = run('Confirmation Plan + Dispatch Gate', v);
check('high risk held + staff call alert', c.status === 'HELD_HIGH_RISK_CONFIRM_AND_CALL' &&
  c.dispatch_allowed === false && c.staff_alert.includes('HIGH RTO RISK'));

// 3 loyal customer risk reduced
v = run('Validate + RTO Risk', { body: { ...base, past_delivered: 4 } });
check('loyal customer stays low', v.risk_level === 'LOW' && v.risk_reasons.some(r => r.includes('delivered')));

// 4 prepaid order released without confirmation gate
v = run('Validate + RTO Risk', { body: { ...base, payment: 'prepaid' } });
c = run('Confirmation Plan + Dispatch Gate', v);
check('prepaid released', c.status === 'PREPAID_RELEASED' && c.dispatch_allowed === true &&
  c.confirmation_messages.length === 0);

// 5 invalid order held with reasons, never dispatched
v = run('Validate + RTO Risk', { body: { phone: '123', items: [], total_pkr: 0, address: 'x', city: '' } });
let r = run('Ask For Missing Details', v);
check('invalid rejected with reasons', !v.valid && v.errors.length >= 4 &&
  r.status === 'NEEDS_DETAILS' && r.dispatch_allowed === false);

// 6 STOP exact only
v = run('Validate + RTO Risk', { body: { ...base, message: 'STOP' } });
r = run('Ask For Missing Details', v);
check('STOP opt-out', v.opt_out && r.status === 'OPTED_OUT');

// 7 replies: confirm releases, cancel restocks, address flow re-confirms
const order = { order_id: 'ORD-1001', name: 'Ayesha', phone: '+923001234567', total_pkr: 3499 };
let p = run('Handle Customer Reply', { body: { order, reply: '1' } });
check('reply 1 releases dispatch', p.status === 'CONFIRMED_RELEASED_TO_DISPATCH' && p.dispatch_allowed === true);
p = run('Handle Customer Reply', { body: { order, reply: '2' } });
check('reply 2 cancels before dispatch + restock', p.status === 'CANCELLED_BEFORE_DISPATCH' &&
  p.dispatch_allowed === false && p.restock === true);
p = run('Handle Customer Reply', { body: { order, reply: '3' } });
check('reply 3 asks correct address', p.status === 'ADDRESS_FIX_REQUESTED' && p.dispatch_allowed === false);
p = run('Handle Customer Reply', { body: { order, reply: 'House 9, Street 2, Model Town, near park gate' } });
check('new address re-confirm, still held', p.status === 'ADDRESS_UPDATED_RECONFIRM' &&
  p.dispatch_allowed === false && p.new_address.includes('Model Town'));
p = run('Handle Customer Reply', { body: { order, reply: 'HUMAN' } });
check('HUMAN handoff', p.status === 'STAFF_HANDOFF' && p.dispatch_allowed === false);
p = run('Handle Customer Reply', { body: { order, reply: 'ok bhai' } });
check('unclear reply clarifies, nothing guessed', p.status === 'CLARIFY' && p.dispatch_allowed === false);

// 8 courier events: NDR recovery, second fail staff call, delivered, RTO history
let e = run('Handle Courier Event', { body: { order, event: 'out_for_delivery' } });
check('out for delivery cash-ready message', e.status === 'OUT_FOR_DELIVERY' && e.customer_reply.includes('PKR 3499'));
e = run('Handle Courier Event', { body: { order, event: 'failed_attempt', attempt: 1 } });
check('first fail -> same-day recovery options', e.status === 'NDR_RECOVERY_SENT' && e.customer_reply.includes('Reply 1'));
e = run('Handle Courier Event', { body: { order, event: 'failed_attempt', attempt: 2 } });
check('second fail -> staff call before RTO', e.status === 'STAFF_CALL_BEFORE_RTO' && e.staff_alert.includes('CALL BEFORE RTO'));
e = run('Handle Courier Event', { body: { order, event: 'delivered' } });
check('delivered records history + review ask', e.status === 'DELIVERED' && e.record_delivered === true);
e = run('Handle Courier Event', { body: { order, event: 'returned_rto' } });
check('RTO records refusal + restock', e.status === 'RETURNED_RTO' && e.record_refusal === true && e.restock === true);
e = run('Handle Courier Event', { body: { order, event: 'something_else' } });
check('unknown event sends nothing', e.status === 'UNKNOWN_EVENT' && !e.customer_reply);

console.log(`\n${pass}/${pass + fail} passed`);
process.exit(fail ? 1 : 0);
