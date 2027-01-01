'use strict';
// Salon Chair Recovery — core rules engine.
// Prices always come from the salon's own menu. The system never charges
// a deposit, never double-books a slot, and honours STOP everywhere.

const SERVICE_INTERVAL_DAYS = { haircut: 28, colour: 42, facial: 30, beard: 14, manicure: 21, keratin: 90 };
const QUIET_START = 21; // 9pm local
const QUIET_END = 9;    // 9am local

function inQuietHours(hour) { return hour >= QUIET_START || hour < QUIET_END; }

function reminderDue(appt, nowMs) {
  if (!['booked', 'confirmed'].includes(appt.status)) return null;
  const mins = (appt.startMs - nowMs) / 60000;
  if (mins <= 120 && mins > 0 && !appt.reminded2h) return 'T-2h';
  if (mins <= 1440 && mins > 120 && !appt.reminded24h) return 'T-24h';
  return null;
}

function parseReply(text) {
  const t = String(text || '').trim().toUpperCase();
  if (t === 'STOP') return 'stop';
  if (['CONFIRM', 'YES', 'OK', 'AA JAUNGA', 'AA JAUNGI'].includes(t)) return 'confirm';
  if (['CANCEL', 'NAHI', 'NAHI AA SAKTA', 'NAHI AA SAKTI'].includes(t)) return 'cancel';
  if (['RESCHEDULE', 'TIME CHANGE', 'KAL'].includes(t)) return 'reschedule';
  if (/(allergy|rash|burn|complaint|shikayat|bridal|dulhan|party booking)/i.test(t)) return 'handoff';
  return 'unknown';
}

// A freed slot is offered to matching waitlist clients. First YES locks it.
function matchWaitlist(slot, waitlist) {
  return waitlist.filter(w =>
    w.status === 'waiting' && !w.optedOut &&
    w.serviceFamily === slot.serviceFamily &&
    (!w.stylistId || w.stylistId === slot.stylistId) &&
    slot.startMs >= w.earliestMs && slot.startMs <= w.latestMs
  ).sort((a, b) => a.joinedMs - b.joinedMs);
}

function claimSlot(slot, clientId, nowMs) {
  if (slot.status !== 'open') return { ok: false, reason: 'slot_' + slot.status };
  if (nowMs > slot.offerExpiresMs) return { ok: false, reason: 'offer_expired' };
  slot.status = 'locked';
  slot.lockedBy = clientId;
  return { ok: true };
}

function rebookDue(visit, nowMs) {
  if (visit.rebooked || visit.optedOut) return false;
  const interval = SERVICE_INTERVAL_DAYS[visit.serviceFamily];
  if (!interval) return false;
  const dueMs = visit.completedMs + (interval - 5) * 86400000;
  return nowMs >= dueMs && nowMs <= visit.completedMs + (interval + 14) * 86400000;
}

function winbackDue(client, nowMs) {
  if (client.optedOut || client.winbackTouches >= 2) return false;
  const days = (nowMs - client.lastVisitMs) / 86400000;
  if (client.winbackTouches === 0) return days >= 60 && days < 90;
  return days >= 90;
}

function depositFlag(client) {
  // Staff decide; the system only flags. Never auto-charges.
  return client.noShowCount >= 2 ? 'deposit_recommended' : null;
}

function priceFor(menu, serviceId, stylistLevel) {
  const row = menu.find(m => m.serviceId === serviceId && m.stylistLevel === stylistLevel);
  return row ? row.pricePkr : null; // null => staff quote, never invent
}

function canMessage(client, hour) {
  return !client.optedOut && !inQuietHours(hour);
}

module.exports = { SERVICE_INTERVAL_DAYS, inQuietHours, reminderDue, parseReply, matchWaitlist, claimSlot, rebookDue, winbackDue, depositFlag, priceFor, canMessage };
