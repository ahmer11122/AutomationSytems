// Tests run the ACTUAL jsCode from restaurant-workflow.json (not a copy).
const fs = require('fs'), path = require('path');
const wf = JSON.parse(fs.readFileSync(path.join(__dirname, 'restaurant-workflow.json'), 'utf8'));
const code = name => wf.nodes.find(n => n.name === name).parameters.jsCode;
function run(name, json) {
  const $input = { first: () => ({ json }) };
  return new Function('$input', code(name))($input)[0].json;
}
let pass = 0, fail = 0;
const check = (label, cond) => { cond ? pass++ : fail++; console.log((cond ? 'PASS' : 'FAIL') + ' ' + label); };

// 1 normal returning COD order -> kitchen, totals correct (2x450+120=1020, +150 delivery=1170)
let v = run('Validate Order vs Menu', { body: { name:'Ali', phone:'0300-1234567', address:'House 12, Street 3, Sargodha', payment:'cod', is_first_order:false,
  items:[{id:'chicken_burger',qty:2},{id:'cold_drink',qty:1}] } });
check('phone normalized +92', v.phone === '+923001234567' && v.phone_valid);
check('sample menu labelled Sample + sample_config', v.sample_config === true && v.items[0].name.includes('(Sample)'));
check('valid + totals 1020/150/1170', v.valid && v.subtotal===1020 && v.delivery_fee===150 && v.total===1170);
let g = run('Fake-Order Guard + KOT + Confirmation', v);
check('returning order confirmed to kitchen', g.status==='CONFIRMED_TO_KITCHEN' && g.kitchen_ticket.includes(g.order_id) && g.customer_confirmation.includes('Reply HUMAN'));

// 2 first-time COD -> HOLD, not cooked
v = run('Validate Order vs Menu', { body: { name:'Sara', phone:'03211234567', address:'Flat 4, Block B, Lahore', payment:'cod', is_first_order:true, items:[{id:'zinger_burger',qty:1}] } });
g = run('Fake-Order Guard + KOT + Confirmation', v);
check('first-time COD held for call', g.status==='HOLD_FOR_CONFIRMATION_CALL' && g.staff_alert.includes('before cooking'));

// 3 large COD >3000 returning -> HOLD; free delivery above 2000 (6x550=3300)
v = run('Validate Order vs Menu', { body: { name:'Usman', phone:'03331234567', address:'Shop 9, Main Bazaar, Faisalabad', payment:'cod', is_first_order:false, items:[{id:'zinger_burger',qty:6}] } });
g = run('Fake-Order Guard + KOT + Confirmation', v);
check('large COD held + free delivery', g.status==='HOLD_FOR_CONFIRMATION_CALL' && v.delivery_fee===0 && v.total===3300);

// 4 online payment large -> not held (already paid)
v = run('Validate Order vs Menu', { body: { name:'Usman', phone:'03331234567', address:'Shop 9, Main Bazaar, Faisalabad', payment:'online', is_first_order:true, items:[{id:'zinger_burger',qty:6}] } });
g = run('Fake-Order Guard + KOT + Confirmation', v);
check('online paid order not held', g.status==='CONFIRMED_TO_KITCHEN');

// 5 unknown item + missing address -> invalid, exact errors, no KOT
v = run('Validate Order vs Menu', { body: { name:'Bilal', phone:'03001234567', address:'', items:[{id:'pizza',qty:1}] } });
let r = run('Ask For Missing Details', v);
check('invalid rejected with reasons, no KOT', !v.valid && r.status==='NEEDS_DETAILS' && r.kitchen_ticket===null && r.customer_reply.includes('not on menu'));

// 6 bad phone, bad qty, below minimum
v = run('Validate Order vs Menu', { body: { phone:'123', address:'House 1 Street 2 City', items:[{id:'fries',qty:0}] } });
check('bad phone+qty invalid', !v.valid && v.errors.length>=2);
v = run('Validate Order vs Menu', { body: { phone:'03001234567', address:'House 1 Street 2 City', items:[{id:'cold_drink',qty:1}] } });
check('below minimum invalid', !v.valid && v.errors.some(e=>e.includes('minimum')));

// 7 STOP exact only; "stop by" is not opt-out
v = run('Validate Order vs Menu', { body: { phone:'03001234567', message:'STOP', address:'House 1 Street 2 City', items:[{id:'fries',qty:2}] } });
r = run('Ask For Missing Details', v);
check('STOP opt-out', v.opt_out && r.status==='OPTED_OUT');
v = run('Validate Order vs Menu', { body: { phone:'03001234567', message:'stop by our shop please', address:'House 1 Street 2 City', items:[{id:'fries',qty:2}] } });
check('"stop by" not opt-out, valid', !v.opt_out && v.valid);

// 8 status updates: known ok, unknown rejected not guessed
let s = run('Build Status Message', { body: { order_id:'ORD-TEST1', status:'out for delivery' } });
check('status out_for_delivery', s.status==='OUT_FOR_DELIVERY' && s.customer_message.includes('ORD-TEST1'));
s = run('Build Status Message', { body: { order_id:'ORD-TEST1', status:'flying' } });
check('unknown status rejected', s.status==='REJECTED_UNKNOWN_STATUS' && s.customer_message===null);

console.log(`\n${pass}/${pass+fail} passed`);
process.exit(fail ? 1 : 0);
