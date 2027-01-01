'use strict';
/** Dashboard tests — run: DB_PATH=/tmp/cod-test.db node test.js (fresh file). */
process.env.DB_PATH = process.env.DB_PATH || '/tmp/cod-rto-dashboard-test.db';
const fs = require('node:fs');
for (const f of [process.env.DB_PATH, process.env.DB_PATH + '-wal', process.env.DB_PATH + '-shm'])
  try { fs.unlinkSync(f); } catch {}
const store = require('./db');
let pass = 0, fail = 0;
const ok = (name, cond) => { cond ? pass++ : fail++; console.log((cond ? 'PASS' : 'FAIL') + ' ' + name); };
const throws = (name, fn) => { try { fn(); ok(name, false); } catch { ok(name, true); } };

const base = { order_id: 'T-1', name: 'Test Buyer', phone: '+923001112233', city: 'Lahore',
  address: 'House 1, Street 2, Model Town', payment: 'cod',
  items: [{ title: 'Item', qty: 1 }], item_count: 1, total_pkr: 3000,
  risk_score: 0, risk_level: 'LOW', risk_reasons: [], status: 'HELD_AWAITING_CONFIRMATION' };

let o = store.upsertOrder(base);
ok('intake held', o.status === 'held' && !o.dispatch_allowed);
o = store.applyUpdate('T-1', { status: 'CONFIRMED_RELEASED_TO_DISPATCH' });
ok('confirm releases dispatch', o.status === 'confirmed' && o.dispatch_allowed);
o = store.setStatus('T-1', 'out_for_delivery');
ok('staff hand to courier', o.status === 'out_for_delivery');
o = store.applyUpdate('T-1', { status: 'DELIVERED' });
ok('delivered', o.status === 'delivered');
throws('delivered is terminal', () => store.setStatus('T-1', 'cancelled'));

store.upsertOrder({ ...base, order_id: 'T-2', risk_score: 70, risk_level: 'HIGH',
  risk_reasons: ['2 past refused deliveries'], status: 'HELD_HIGH_RISK_CONFIRM_AND_CALL' });
ok('high risk held', store.getOrder('T-2').status === 'held_high');
ok('high risk call task', store.listTasks().some(t => t.order_id === 'T-2' && t.type === 'call_confirm' && t.priority === 'urgent'));
o = store.applyUpdate('T-2', { status: 'CANCELLED_BEFORE_DISPATCH', restock: true });
ok('cancel before dispatch + restock', o.status === 'cancelled' && o.restock && !o.dispatch_allowed);
ok('restock task', store.listTasks().some(t => t.order_id === 'T-2' && t.type === 'restock'));

store.upsertOrder({ ...base, order_id: 'T-3', status: 'NEEDS_DETAILS', errors: ['city missing'] });
ok('needs details task', store.listTasks().some(t => t.order_id === 'T-3' && t.type === 'fix_details'));

store.upsertOrder({ ...base, order_id: 'T-4' });
store.applyUpdate('T-4', { status: 'CONFIRMED_RELEASED_TO_DISPATCH' });
store.applyUpdate('T-4', { status: 'OUT_FOR_DELIVERY' });
o = store.applyUpdate('T-4', { status: 'NDR_RECOVERY_SENT' });
ok('failed attempt -> recovery', o.status === 'ndr');
o = store.applyUpdate('T-4', { status: 'STAFF_CALL_BEFORE_RTO' });
ok('second fail -> staff call', o.status === 'staff_call');
ok('call-before-return task', store.listTasks().some(t => t.order_id === 'T-4' && t.type === 'call_before_rto' && t.priority === 'urgent'));
o = store.applyUpdate('T-4', { status: 'RETURNED_RTO', restock: true });
ok('returned RTO', o.status === 'returned' && o.restock);

store.upsertOrder({ ...base, order_id: 'T-5', payment: 'prepaid', status: 'PREPAID_RELEASED' });
ok('prepaid released', store.getOrder('T-5').dispatch_allowed === true);

store.upsertOrder({ ...base, order_id: 'T-6' });
o = store.applyUpdate('T-6', { status: 'ADDRESS_FIX_REQUESTED' });
ok('address fix', o.status === 'address_fix' && !o.dispatch_allowed);
o = store.applyUpdate('T-6', { status: 'ADDRESS_UPDATED_RECONFIRM' });
ok('address updated re-confirm', o.status === 'reconfirm');
throws('held cannot jump to delivered', () => store.setStatus('T-6', 'delivered'));

throws('unknown intake status rejected', () => store.upsertOrder({ ...base, order_id: 'T-7', status: 'WHATEVER' }));
throws('unknown update status rejected', () => store.applyUpdate('T-6', { status: 'WHATEVER' }));
o = store.applyUpdate('T-6', { status: 'UNKNOWN_EVENT', staff_note: 'unrecognised' });
ok('unknown courier event keeps status', o.status === 'reconfirm');
ok('missing order returns null', store.applyUpdate('NOPE', { status: 'DELIVERED' }) === null);

const s = store.stats();
ok('stats delivered/returned', s.delivered === 1 && s.returned === 1);
ok('rto rate 50%', s.rto_rate_percent === 50);
ok('confirmed value counts delivered+prepaid', s.confirmed_value_pkr === 6000);
ok('events logged', store.listEvents().length >= 10);
const t = store.listTasks().find(x => x.status === 'open');
ok('complete task', store.completeTask(t.id).status === 'done');

console.log(`\n${pass}/${pass + fail} passed`);
process.exit(fail ? 1 : 0);
