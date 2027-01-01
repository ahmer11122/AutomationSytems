'use strict';
/** Sample seed — labelled Sample in the UI. Real orders arrive from n8n.
 * Usage: node seed.js [--reset] */
const store = require('./db');
if (process.argv.includes('--reset')) {
  store.db.exec('DELETE FROM events; DELETE FROM orders;');
}
const item = (id, name, qty, unit_price) =>
  ({ id, name: name + ' (Sample)', qty, unit_price, line_total: qty * unit_price });
const sample = [
  { order_id:'ORD-101', name:'Ali', phone:'+923001234567', address:'House 12, Street 3',
    payment:'COD', source:'whatsapp', status:'CONFIRMED_TO_KITCHEN', is_sample:1,
    items:[item('chicken_burger','Chicken Burger',2,450), item('cold_drink','Cold Drink 345ml',1,120)],
    subtotal:1020, delivery_fee:150, total:1170, currency:'PKR', eta_minutes:45,
    kitchen_ticket:'KOT ORD-101\n2 x Chicken Burger (Sample)\n1 x Cold Drink 345ml (Sample)\nTOTAL: PKR 1170',
    staff_alert:'[NEW ORDER] ORD-101 PKR 1170 COD - sent to kitchen.' },
  { order_id:'ORD-102', name:'Sara', phone:'+923211234567', address:'Flat 4, Block B',
    payment:'COD', source:'whatsapp', status:'HOLD_FOR_CONFIRMATION_CALL', is_sample:1,
    items:[item('zinger_burger','Zinger Burger',1,550)],
    subtotal:550, delivery_fee:150, total:700, currency:'PKR', eta_minutes:45,
    staff_alert:'[HOLD] Call Sara to confirm ORD-102 (PKR 700 COD) before cooking.' },
  { order_id:'ORD-103', name:'Bilal', phone:'+923001234567', address:'',
    payment:'COD', source:'whatsapp', status:'NEEDS_DETAILS', is_sample:1, items:[],
    subtotal:0, delivery_fee:0, total:0, currency:'PKR',
    errors:['full delivery address missing'] },
  { order_id:'ORD-104', name:'Usman', phone:'+923331234567', address:'Shop 9, Main Bazaar',
    payment:'COD', source:'whatsapp', status:'CONFIRMED_TO_KITCHEN', is_sample:1,
    items:[item('chicken_tikka','Chicken Tikka',2,380)],
    subtotal:760, delivery_fee:150, total:910, currency:'PKR', eta_minutes:45, then:['preparing'] },
  { order_id:'ORD-105', name:'Fatima', phone:'+923451234567', address:'House 7, Canal Road',
    payment:'ONLINE', source:'whatsapp', status:'CONFIRMED_TO_KITCHEN', is_sample:1,
    items:[item('fries','Fries',2,250), item('cold_drink','Cold Drink 345ml',1,120)],
    subtotal:620, delivery_fee:150, total:770, currency:'PKR', eta_minutes:45,
    then:['preparing','out_for_delivery'] },
  { order_id:'ORD-106', name:'Ahmed', phone:'+923121234567', address:'House 21, Model Town',
    payment:'COD', source:'whatsapp', status:'CONFIRMED_TO_KITCHEN', is_sample:1,
    items:[item('chicken_burger','Chicken Burger',1,450), item('fries','Fries',1,250)],
    subtotal:700, delivery_fee:150, total:850, currency:'PKR', eta_minutes:45,
    then:['preparing','out_for_delivery','delivered'] },
  { order_id:'ORD-107', name:'Ayesha', phone:'+923321234567', address:'Flat 2, Gulberg',
    payment:'ONLINE', source:'whatsapp', status:'CONFIRMED_TO_KITCHEN', is_sample:1,
    items:[item('zinger_burger','Zinger Burger',1,550), item('fries','Fries',1,250)],
    subtotal:800, delivery_fee:150, total:950, currency:'PKR', eta_minutes:45 },
  { order_id:'ORD-108', name:'Hassan', phone:'+923131234567', address:'House 5, DHA Phase 2',
    payment:'COD', source:'whatsapp', status:'HOLD_FOR_CONFIRMATION_CALL', is_sample:1,
    items:[item('zinger_burger','Zinger Burger',2,550)],
    subtotal:1100, delivery_fee:150, total:1250, currency:'PKR', eta_minutes:45,
    staff_alert:'[HOLD] Call Hassan to confirm ORD-108 (PKR 1250 COD) before cooking.' },
];
for (const o of sample) {
  const { then, ...order } = o;
  store.upsertOrder(order);
  for (const status of then || []) store.setStatus(o.order_id, status);
}
console.log('Seeded', sample.length, 'sample orders (labelled Sample).');
