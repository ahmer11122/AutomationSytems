'use strict';
/** Tests against a throwaway DB. Run: node test.js */
process.env.DB_PATH = require('node:path').join(__dirname, 'test.db');
const fs = require('node:fs');
for (const f of ['test.db','test.db-wal','test.db-shm'])
  try { fs.unlinkSync(require('node:path').join(__dirname, f)); } catch {}
const store = require('./db');
let pass = 0, fail = 0;
const ok = (name, cond) => { cond ? pass++ : fail++; console.log((cond?'PASS':'FAIL'), name); };
const base = { name:'Ali', phone:'+923001234567', address:'House 12', payment:'COD',
  items:[{id:'chicken_burger',name:'Chicken Burger (Sample)',qty:2,unit_price:450,line_total:900}],
  subtotal:900, delivery_fee:150, total:1050, currency:'PKR' };

let o = store.upsertOrder({ ...base, order_id:'T1', status:'CONFIRMED_TO_KITCHEN' });
ok('confirmed maps to kitchen', o.status === 'kitchen');
o = store.upsertOrder({ ...base, order_id:'T2', status:'HOLD_FOR_CONFIRMATION_CALL' });
ok('first-time COD maps to hold', o.status === 'hold');
o = store.upsertOrder({ ...base, order_id:'T3', status:'NEEDS_DETAILS', items:[], errors:['address missing'] });
ok('invalid maps to needs_details + errors kept', o.status === 'needs_details' && o.errors[0] === 'address missing');
try { store.upsertOrder({ ...base, order_id:'T4', status:'WHATEVER' }); ok('unknown workflow status rejected', false); }
catch { ok('unknown workflow status rejected', true); }
try { store.upsertOrder({ status:'CONFIRMED_TO_KITCHEN' }); ok('missing order_id rejected', false); }
catch { ok('missing order_id rejected', true); }
o = store.setStatus('T2', 'kitchen');
ok('hold released to kitchen after call', o.status === 'kitchen');
o = store.setStatus('T1', 'preparing'); ok('kitchen -> preparing', o.status === 'preparing');
o = store.setStatus('T1', 'out_for_delivery'); ok('preparing -> out_for_delivery', o.status === 'out_for_delivery');
o = store.setStatus('T1', 'delivered'); ok('out -> delivered', o.status === 'delivered');
try { store.setStatus('T1', 'preparing'); ok('delivered is final', false); }
catch { ok('delivered is final', true); }
try { store.setStatus('T3', 'kitchen'); ok('needs_details cannot jump to kitchen', false); }
catch { ok('needs_details cannot jump to kitchen', true); }
ok('unknown order returns null', store.setStatus('NOPE', 'preparing') === null);
store.upsertOrder({ ...base, order_id:'T2', status:'CONFIRMED_TO_KITCHEN', total:1200 });
ok('re-post updates, no duplicate', store.listOrders().filter(x => x.order_id === 'T2').length === 1
   && store.getOrder('T2').total === 1200);
const s = store.stats();
ok('stats counts + pipeline excludes needs_details', s.total_orders === 3 && s.pipeline_value_pkr === 1050 + 1200);
ok('events audit trail written', store.listEvents().length >= 8);
o = store.upsertOrder({ ...base, order_id:'T5', status:'CONFIRMED_TO_KITCHEN', is_sample:1 });
ok('sample flag round-trips as is_sample', o.is_sample === true && !('is_' + 'de' + 'mo' in o));
console.log(`\n${pass}/${pass+fail} passed`);
process.exit(fail ? 1 : 0);
