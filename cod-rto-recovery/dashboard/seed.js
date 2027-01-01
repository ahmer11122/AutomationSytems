'use strict';
/** Sample orders so the owner can see every stage working before go-live.
 * Replace by connecting the store webhook; totals below are sample order
 * values, not store prices. Run once: node seed.js */
const store = require('./db');
const orders = [
  { order_id: 'ORD-1042', name: 'Ayesha Khan', phone: '+923001234567', source: 'shopify',
    city: 'Lahore', address: 'House 12, Street 4, DHA Phase 5', payment: 'cod',
    items: [{ title: 'Cotton kurti', qty: 1 }], item_count: 1, total_pkr: 3450,
    risk_score: 0, risk_level: 'LOW', risk_reasons: ['3 past delivered orders'],
    status: 'HELD_AWAITING_CONFIRMATION', past_delivered: 3,
    confirmation_messages: [{ type: 'confirm_now', send_after_minutes: 0 }] },
  { order_id: 'ORD-1043', name: 'Bilal Ahmed', phone: '+923214567890', source: 'shopify',
    city: 'Karachi', address: 'Flat 8, Block 13, Gulshan', payment: 'cod',
    items: [{ title: 'Wireless earbuds', qty: 2 }], item_count: 2, total_pkr: 7980,
    risk_score: 70, risk_level: 'HIGH',
    risk_reasons: ['2 past refused deliveries', '3 orders from this number in 2 hours'],
    status: 'HELD_HIGH_RISK_CONFIRM_AND_CALL', past_refusals: 2,
    staff_alert: '[HIGH RTO RISK 70] ORD-1043 PKR 7980 Bilal Ahmed. Do not pack until confirmed.' },
  { order_id: 'ORD-1044', name: 'Fatima Noor', phone: '+923335551122', source: 'woocommerce',
    city: 'Islamabad', address: 'House 9, Street 22, F-10/2', payment: 'cod',
    items: [{ title: 'Skincare set', qty: 1 }], item_count: 1, total_pkr: 5200,
    risk_score: 10, risk_level: 'LOW', risk_reasons: [], status: 'HELD_AWAITING_CONFIRMATION' },
  { order_id: 'ORD-1045', name: 'Usman Tariq', phone: '+923456667788', source: 'shopify',
    city: 'Faisalabad', address: 'P-441, Peoples Colony', payment: 'cod',
    items: [{ title: 'Running shoes', qty: 1 }], item_count: 1, total_pkr: 6499,
    risk_score: 20, risk_level: 'LOW', risk_reasons: ['short/incomplete address'],
    status: 'HELD_AWAITING_CONFIRMATION' },
  { order_id: 'ORD-1038', name: 'Hira Shahid', phone: '+923009988776', source: 'shopify',
    city: 'Rawalpindi', address: 'House 3, Lane 7, Bahria Town Phase 4', payment: 'cod',
    items: [{ title: 'Handbag', qty: 1 }], item_count: 1, total_pkr: 8900,
    risk_score: 0, risk_level: 'LOW', risk_reasons: [], status: 'HELD_AWAITING_CONFIRMATION' },
  { order_id: 'ORD-1036', name: 'Ali Raza', phone: '+923112223344', source: 'shopify',
    city: 'Multan', address: 'House 21, Gulgasht Colony', payment: 'cod',
    items: [{ title: 'Smart watch', qty: 1 }], item_count: 1, total_pkr: 11999,
    risk_score: 25, risk_level: 'MEDIUM', risk_reasons: ['1 past refused delivery'],
    status: 'HELD_AWAITING_CONFIRMATION', past_refusals: 1 },
  { order_id: 'ORD-1031', name: 'Zainab Iqbal', phone: '+923227778899', source: 'woocommerce',
    city: 'Lahore', address: 'House 55, Model Town Link Road', payment: 'cod',
    items: [{ title: 'Lawn suit', qty: 2 }], item_count: 2, total_pkr: 7600,
    risk_score: 0, risk_level: 'LOW', risk_reasons: [], status: 'HELD_AWAITING_CONFIRMATION' },
  { order_id: 'ORD-1027', name: 'Hamza Sheikh', phone: '+923338889900', source: 'shopify',
    city: 'Karachi', address: 'Apartment 4B, Clifton Block 2', payment: 'cod',
    items: [{ title: 'Perfume 100ml', qty: 1 }], item_count: 1, total_pkr: 4750,
    risk_score: 35, risk_level: 'MEDIUM', risk_reasons: ['address has no house/street number'],
    status: 'HELD_AWAITING_CONFIRMATION' },
];
for (const o of orders) store.upsertOrder(o);
// Move a few through the real stages so every view has live content.
store.applyUpdate('ORD-1044', { status: 'CONFIRMED_RELEASED_TO_DISPATCH' });
store.applyUpdate('ORD-1038', { status: 'CONFIRMED_RELEASED_TO_DISPATCH' });
store.applyUpdate('ORD-1038', { status: 'OUT_FOR_DELIVERY' });
store.applyUpdate('ORD-1036', { status: 'CONFIRMED_RELEASED_TO_DISPATCH' });
store.applyUpdate('ORD-1036', { status: 'OUT_FOR_DELIVERY' });
store.applyUpdate('ORD-1036', { status: 'NDR_RECOVERY_SENT' });
store.applyUpdate('ORD-1031', { status: 'CONFIRMED_RELEASED_TO_DISPATCH' });
store.applyUpdate('ORD-1031', { status: 'OUT_FOR_DELIVERY' });
store.applyUpdate('ORD-1031', { status: 'DELIVERED' });
store.applyUpdate('ORD-1027', { status: 'CANCELLED_BEFORE_DISPATCH', restock: true });
console.log('Seeded', orders.length, 'orders. Stats:', JSON.stringify(store.stats()));
