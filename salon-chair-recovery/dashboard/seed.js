'use strict';
/** Sample seed — labelled Sample in the UI. Real bookings arrive from n8n.
 * Menu prices below are sourced Pakistan examples for the seed only
 * (BARBERO hair cut PKR 500 / beard 400; Johnny & Guy Lahore senior men's
 * cut PKR 3,000, women's haircut PKR 2,500–3,500 — see research file).
 * In live use the salon sets its own menu; the system never invents a price.
 * Usage: node seed.js [--reset] */
const store = require('./db');
if (process.argv.includes('--reset')) {
  store.db.exec('DELETE FROM events; DELETE FROM salon_tasks; DELETE FROM waitlist; DELETE FROM appointments; DELETE FROM clients; DELETE FROM menu;');
}
const H = 3600000, now = Date.now();
[
  { service_id: 'haircut', stylist_level: 'standard', service_family: 'haircut', label: 'Haircut', price_pkr: 500 },
  { service_id: 'haircut', stylist_level: 'senior', service_family: 'haircut', label: 'Haircut — senior stylist', price_pkr: 3000 },
  { service_id: 'beard', stylist_level: 'standard', service_family: 'beard', label: 'Beard trim', price_pkr: 400 },
  { service_id: 'facial', stylist_level: 'standard', service_family: 'facial', label: 'Facial', price_pkr: 2500 },
].forEach(m => store.upsertMenu(m));

const appt = (id, extra) => store.upsertAppointment({ appointment_id: id, is_sample: 1, ...extra });
appt('SAL-101', { client_name: 'Ayesha', phone: '+923001234567', service_id: 'haircut',
  service_family: 'haircut', stylist_id: 'sana', stylist_level: 'senior', start_ms: now + 3 * H, status: 'confirmed' });
appt('SAL-102', { client_name: 'Bilal', phone: '+923457654321', service_id: 'haircut',
  service_family: 'haircut', stylist_id: 'ali', stylist_level: 'standard', start_ms: now + 5 * H });
appt('SAL-103', { client_name: 'Fatima', phone: '+923214567890', service_id: 'facial',
  service_family: 'facial', stylist_id: 'sana', stylist_level: 'standard', start_ms: now + 26 * H });
appt('SAL-104', { client_name: 'Usman', phone: '+923125554433', service_id: 'beard',
  service_family: 'beard', stylist_id: 'ali', stylist_level: 'standard', start_ms: now + 30 * H });
appt('SAL-105', { client_name: 'Zainab', phone: '+923339876543', service_id: 'colour',
  service_family: 'colour', stylist_id: 'sana', stylist_level: 'senior', start_ms: now + 50 * H });
store.markReminder('SAL-101', 'T-24h');

store.addWaitlist({ waitlist_id: 'WL-1', client_name: 'Mahnoor', phone: '+923001112223',
  service_family: 'haircut', stylist_id: null, earliest_ms: now, latest_ms: now + 48 * H,
  joined_ms: now - 2 * H, is_sample: 1 });
store.addWaitlist({ waitlist_id: 'WL-2', client_name: 'Hassan', phone: '+923004445556',
  service_family: 'beard', stylist_id: 'ali', earliest_ms: now, latest_ms: now + 48 * H,
  joined_ms: now - H, is_sample: 1 });

console.log('Seeded salon dashboard:', JSON.stringify(store.stats()));
