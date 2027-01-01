#!/usr/bin/env python3
"""Build importable n8n workflow JSON: Salon Chair Recovery (Ahmer Ali).

Rules come from engine.js in this folder (single source of truth): T-24h /
T-2h reminders, reply parsing incl. Roman Urdu, freed-slot waitlist match
with first-YES slot lock, rebook intervals per service family, lapsed
win-back capped at 2 touches, deposit flag decided by staff only, prices
only from the salon's own menu (missing row = staff quote, never a guessed
price), STOP honoured everywhere, quiet hours 21:00-09:00 local.

Safety rules enforced in code:
- The system never charges a deposit. Two or more no-shows only raise a
  staff task; staff decide whether to ask for a deposit at all.
- A price appears in a client message only when it comes from a menu row
  the salon supplied (service + stylist level). Otherwise the message
  says staff will confirm the price.
- A freed slot is offered to matching waitlist clients in join order;
  the first claim inside the offer window locks it. The claim must run
  inside the dashboard transaction at go-live so two claims cannot both
  lock the same chair.
- Complaint, allergy, bridal and party-booking replies hand straight to
  staff. Unclear replies are clarified, never guessed.
- Proactive messages (reminders, waitlist offers, rebook / win-back
  nudges) are suppressed for opted-out clients and during quiet hours.
Live WhatsApp sending needs the salon WhatsApp Business API number and
approved Meta templates at go-live (not claimed here). The WhatsApp nodes
in this workflow only shape and queue the payload; they hold no
credentials and make no external call.
"""
import json, pathlib, uuid
OUT = pathlib.Path(__file__).parent

# Engine rules, embedded verbatim in logic from engine.js so the workflow
# and the dashboard can never drift apart.
HELPERS = r"""
const SERVICE_INTERVAL_DAYS = { haircut: 28, colour: 42, facial: 30, beard: 14, manicure: 21, keratin: 90 };
const QUIET_START = 21; // 9pm local
const QUIET_END = 9;    // 9am local
const OFFER_WINDOW_MINUTES = 30;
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
const fmt = n => 'Rs ' + Number(n).toLocaleString('en-US');
const isPkr = n => typeof n === 'number' && Number.isInteger(n) && n >= 0;
function normPhone(raw) {
  let p = String(raw || '').replace(/[\s\-()]/g, '');
  if (p.startsWith('+92')) p = p.slice(3);
  else if (p.startsWith('92') && p.length === 12) p = p.slice(2);
  else if (p.startsWith('0')) p = p.slice(1);
  const valid = /^3\d{9}$/.test(p);
  return { phone: valid ? '+92' + p : String(raw || '').trim(), valid };
}
const firstName = raw => String(raw || '').trim().split(/\s+/)[0].slice(0, 40);
function localHour(b, nowMs) {
  if (Number.isInteger(b.local_hour) && b.local_hour >= 0 && b.local_hour <= 23) return b.local_hour;
  try {
    return Number(new Intl.DateTimeFormat('en-GB',
      { timeZone: 'Asia/Karachi', hour: 'numeric', hour12: false })
      .format(new Date(nowMs))) % 24;
  } catch (e) { return new Date(nowMs).getHours(); }
}
function whenText(startMs) {
  try {
    return new Intl.DateTimeFormat('en-GB', { timeZone: 'Asia/Karachi',
      weekday: 'short', day: 'numeric', month: 'short',
      hour: 'numeric', minute: '2-digit', hour12: true }).format(new Date(startMs));
  } catch (e) { return new Date(startMs).toISOString(); }
}
function normMenu(raw) {
  if (!Array.isArray(raw)) return [];
  return raw.map(m => ({
    serviceId: m.serviceId || m.service_id || null,
    stylistLevel: m.stylistLevel || m.stylist_level || null,
    pricePkr: (m.pricePkr !== undefined ? m.pricePkr : m.price_pkr),
  })).filter(m => m.serviceId && m.stylistLevel && isPkr(m.pricePkr) && m.pricePkr > 0);
}
function menuPrice(menu, serviceId, stylistLevel) {
  if (!serviceId || !stylistLevel) return null;
  const p = priceFor(menu, serviceId, stylistLevel);
  return (isPkr(p) && p > 0) ? p : null;
}
const priceLine = p => (p !== null && p !== undefined)
  ? ' Price from the salon menu: ' + fmt(p) + '.'
  : ' Staff will confirm the price with you.';
const replyLine = 'Reply CONFIRM to confirm, CANCEL if you cannot come, ' +
  'RESCHEDULE for a new time, or STOP to opt out.';
""".strip()

validate_booking = (HELPERS + r"""
// 1) Booking intake. The salon / dashboard sends: client name, PK phone,
// service id + family, stylist id + level, start time, the salon menu
// rows, and the client's no-show count. Price is looked up in that menu
// only; a missing row means staff quote. Deposit is flagged for staff,
// never charged by the system.
const b = $input.first().json.body || $input.first().json;
const nowMs = Number.isFinite(b.now_ms) ? b.now_ms : Date.now();
const msg = String(b.message || b.text || '').trim();
const opt_out = parseReply(msg) === 'stop';
const { phone, valid: phone_valid } = normPhone(b.phone || b.client_phone || b.from);
const client_name = String(b.client_name || b.name || '').trim().slice(0, 80);
const salon_name = String(b.salon_name || 'the salon').trim().slice(0, 80) || 'the salon';
const service_id = b.service_id || b.serviceId || null;
const service_family = String(b.service_family || b.serviceFamily || '').trim().toLowerCase() || null;
const stylist_id = b.stylist_id || b.stylistId || null;
const stylist_level = b.stylist_level || b.stylistLevel || null;
let start_ms = Number.isFinite(b.start_ms) ? b.start_ms
  : (Number.isFinite(b.startMs) ? b.startMs : null);
if (start_ms === null && b.start_at) {
  const t = Date.parse(b.start_at);
  start_ms = Number.isNaN(t) ? null : t;
}
const menu = normMenu(b.menu);
const price_pkr = menuPrice(menu, service_id, stylist_level);
const no_show_count = Number.isInteger(b.no_show_count) && b.no_show_count >= 0
  ? b.no_show_count : 0;
const deposit_flag = depositFlag({ noShowCount: no_show_count });
const opted_out = b.opted_out === true || b.optedOut === true || opt_out;
const errors = [];
if (!phone_valid) errors.push('valid Pakistani client mobile number missing (+92 / 03xx)');
if (!client_name) errors.push('client name missing');
if (!service_family || !SERVICE_INTERVAL_DAYS[service_family]) errors.push('unknown service family');
if (start_ms === null) errors.push('appointment start time missing');
else if (start_ms <= nowMs) errors.push('appointment start time is in the past');
return [{ json: {
  appointment_id: String(b.appointment_id || b.id ||
    ('SAL-' + Date.now().toString(36).toUpperCase())),
  client_name, client_first_name: firstName(client_name), salon_name,
  phone, phone_valid, service_id, service_family, stylist_id, stylist_level,
  start_ms, price_pkr,
  price_source: price_pkr !== null ? 'salon_menu' : 'staff_quote_needed',
  no_show_count, deposit_flag, deposit_charged: false,
  opted_out, opt_out, local_hour: localHour(b, nowMs), now_ms: nowMs,
  valid: errors.length === 0 && !opt_out, errors,
  received_at: new Date(nowMs).toISOString(),
} }];""").strip()

booking_confirmation = (HELPERS + r"""
// 2) Booking confirmation. Price line only from the salon menu; missing
// menu row = staff quote line and a staff task. A deposit flag raises a
// staff decision task and is never mentioned as a charge to the client.
const j = $input.first().json;
const staff_tasks = [];
if (j.price_pkr === null) staff_tasks.push({ type: 'price_quote', priority: 'normal',
  ref_id: j.appointment_id, phone: j.phone,
  title: 'No menu price for this service and stylist level - staff to quote the client' });
if (j.deposit_flag) staff_tasks.push({ type: 'deposit_decision', priority: 'normal',
  ref_id: j.appointment_id, phone: j.phone,
  title: 'Repeat no-show - staff decide on deposit (system never charges)' });
const quiet = inQuietHours(j.local_hour);
const maySend = canMessage({ optedOut: j.opted_out }, j.local_hour);
return [{ json: { ...j, status: 'BOOKED', staff_tasks,
  message_kind: 'proactive',
  message_deferred: !maySend,
  defer_reason: j.opted_out ? 'client opted out' : (quiet ? 'quiet hours 21:00-09:00' : null),
  client_message: maySend
    ? `Assalamualaikum ${j.client_first_name}, your ${j.service_family} appointment at ${j.salon_name} is booked for ${whenText(j.start_ms)}.${priceLine(j.price_pkr)}\n${replyLine}`
    : null,
  staff_alert: `[BOOKED] ${j.appointment_id}: ${j.client_name}, ${j.phone}, ${j.service_family} on ${whenText(j.start_ms)}${j.price_pkr !== null ? ', menu price ' + fmt(j.price_pkr) : ', no menu price - staff quote needed'}${j.deposit_flag ? '. Deposit flagged for staff decision, nothing charged' : ''}.`,
} }];""").strip()

hold_booking = (HELPERS + r"""
// 2b) Held booking: nothing guessed, staff task raised. STOP at intake
// opts the client out instantly.
const j = $input.first().json;
if (j.opt_out) return [{ json: { ...j, status: 'OPTED_OUT', message_kind: 'stop_ack',
  staff_tasks: [],
  client_message: 'You have been unsubscribed from salon messages. Reply START anytime to opt back in, or contact the salon directly.' } }];
const mayMessage = j.phone_valid && !j.opted_out && !inQuietHours(j.local_hour);
return [{ json: { ...j, status: 'NEEDS_DETAILS', message_kind: 'proactive',
  staff_tasks: [{ type: 'fix_details', priority: 'normal', ref_id: j.appointment_id,
    phone: j.phone,
    title: 'Fix booking details: ' + j.errors.join('; ') }],
  staff_alert: `[BOOKING HELD] ${j.appointment_id} not confirmed: ${j.errors.join('; ')}. Fix and resend - nothing was guessed.`,
  client_message: mayMessage
    ? 'Assalamualaikum, the salon is setting up your appointment and will confirm shortly.'
    : null } }];""").strip()

reminder_check = (HELPERS + r"""
// 3) Reminder due check, fired by schedule (every 15 minutes) or the
// reminder webhook with one appointment record from the dashboard.
// T-24h window: over 2h and up to 24h before start, not yet reminded.
// T-2h window: within 2h of start, not yet reminded. Suppressed when
// the appointment is not booked/confirmed, already reminded, the client
// opted out, or it is quiet hours (deferred, never sent at night).
const b = $input.first().json.body || $input.first().json;
const a = b.appointment || b;
const nowMs = Number.isFinite(b.now_ms) ? b.now_ms : Date.now();
const hour = localHour(b, nowMs);
const startMs = Number.isFinite(a.start_ms) ? a.start_ms
  : (Number.isFinite(a.startMs) ? a.startMs : null);
const appt = { status: a.status, startMs,
  reminded24h: a.reminded24h === true || a.reminded_24h === true,
  reminded2h: a.reminded2h === true || a.reminded_2h === true };
const optedOut = a.opted_out === true || a.optedOut === true || a.status === 'opted_out';
const name = firstName(a.client_first_name || a.client_name || a.name) || 'there';
const salon = String(a.salon_name || b.salon_name || 'the salon').trim() || 'the salon';
const service = String(a.service_family || a.serviceFamily || 'appointment').replace(/_/g, ' ');
const menu = normMenu(b.menu || a.menu);
let price = menuPrice(menu, a.service_id || a.serviceId, a.stylist_level || a.stylistLevel);
if (price === null && isPkr(a.price_pkr) && a.price_pkr > 0) price = a.price_pkr;
const base = { appointment_id: a.appointment_id || a.id || null,
  phone: a.phone || null, local_hour: hour, now_ms: nowMs,
  message_kind: 'proactive', deposit_charged: false };
let out;
if (!a.appointment_id && !a.id && startMs === null) {
  out = { status: 'NO_APPOINTMENT_DATA', reminder_due: null, client_message: null,
    reason: 'schedule tick carried no appointment record - connect the dashboard appointment feed before this node at go-live' };
} else if (optedOut) {
  out = { status: 'REMINDER_SUPPRESSED', reminder_due: null, client_message: null,
    reason: 'client opted out (STOP)' };
} else {
  const due = startMs === null ? null : reminderDue(appt, nowMs);
  if (!due) {
    out = { status: 'REMINDER_NOT_DUE', reminder_due: null, client_message: null,
      reason: 'outside the T-24h / T-2h windows, already reminded, or appointment not booked/confirmed' };
  } else if (inQuietHours(hour)) {
    out = { status: 'REMINDER_DEFERRED_QUIET_HOURS', reminder_due: due,
      client_message: null, reason: 'quiet hours 21:00-09:00 - deferred, not sent at night' };
  } else {
    out = { status: 'REMINDER_DUE', reminder_due: due, price_pkr: price,
      price_source: price !== null ? 'salon_menu' : 'staff_quote_needed',
      client_message: due === 'T-24h'
        ? `Assalamualaikum ${name}, a reminder from ${salon}: your ${service} appointment is on ${whenText(startMs)}.${priceLine(price)}\n${replyLine}`
        : `Assalamualaikum ${name}, your ${service} appointment at ${salon} is today at ${whenText(startMs)}. Please arrive a few minutes early.${priceLine(price)}\n${replyLine}` };
  }
}
return [{ json: { ...base, ...out } }];""").strip()

parse_client_reply = (HELPERS + r"""
// 4) Client reply routing, same parser as engine.js incl. Roman Urdu:
// CONFIRM / YES / OK / AA JAUNGA / AA JAUNGI, CANCEL / NAHI ...,
// RESCHEDULE / TIME CHANGE / KAL, allergy / complaint / bridal / party
// booking to staff, STOP opts out, anything else clarified.
const b = $input.first().json.body || $input.first().json;
const a = b.appointment || {};
const nowMs = Number.isFinite(b.now_ms) ? b.now_ms : Date.now();
const reply = String(b.reply || b.message || b.text || '').trim();
const route = parseReply(reply);
const name = firstName(a.client_first_name || a.client_name || a.name) || 'there';
const salon = String(a.salon_name || b.salon_name || 'the salon').trim() || 'the salon';
const startMs = Number.isFinite(a.start_ms) ? a.start_ms
  : (Number.isFinite(a.startMs) ? a.startMs : null);
const base = { appointment_id: a.appointment_id || a.id || null,
  phone: a.phone || b.phone || b.from || null, reply, route,
  local_hour: localHour(b, nowMs), now_ms: nowMs,
  deposit_charged: false, appointment: a,
  waitlist: Array.isArray(b.waitlist) ? b.waitlist : [] };
let out;
if (route === 'stop') {
  out = { status: 'OPTED_OUT', opted_out: true, message_kind: 'stop_ack',
    client_message: 'You have been unsubscribed from salon messages. Reply START anytime to opt back in, or contact the salon directly.' };
} else if (route === 'confirm') {
  out = { status: 'CONFIRMED', message_kind: 'direct_reply',
    client_message: `Shukriya ${name}, your appointment${startMs ? ' on ' + whenText(startMs) : ''} is confirmed. See you at ${salon}. Need a new time? Reply RESCHEDULE.` };
} else if (route === 'cancel') {
  const offerExpiresMs = nowMs + OFFER_WINDOW_MINUTES * 60000;
  out = { status: 'CANCELLED', message_kind: 'direct_reply',
    slot: { appointment_id: base.appointment_id,
      serviceFamily: a.service_family || a.serviceFamily || null,
      stylistId: a.stylist_id || a.stylistId || null,
      startMs, status: 'open', offerExpiresMs },
    slot_status: 'open', offer_expires_ms: offerExpiresMs,
    client_message: `No problem ${name}, your appointment${startMs ? ' on ' + whenText(startMs) : ''} is cancelled. Reply RESCHEDULE anytime to book a new time.` };
} else if (route === 'reschedule') {
  out = { status: 'RESCHEDULE_REQUESTED', message_kind: 'direct_reply',
    client_message: `Sure ${name}, your reschedule request is noted. Staff at ${salon} will confirm a new time with you shortly.` };
} else if (route === 'handoff') {
  out = { status: 'HANDOFF', message_kind: 'direct_reply', urgent: true,
    client_message: `Assalamualaikum ${name}, this has been passed to the staff at ${salon} personally and they will contact you directly. No automated answer was given.` };
} else {
  out = { status: 'CLARIFY', message_kind: 'direct_reply',
    client_message: 'Just so we record this correctly: ' + replyLine };
}
return [{ json: { ...base, ...out } }];""").strip()

waitlist_offer = (HELPERS + r"""
// 5) Freed-slot waitlist offer. Only on a cancellation: matching waiting
// clients (same service family, stylist match or any stylist, slot inside
// their window, not opted out) are offered the slot in join order. The
// offer window is 30 minutes; first claim locks the chair. Offers are
// proactive messages, so quiet hours defer them.
const j = $input.first().json;
if (j.route !== 'cancel' || !j.slot) {
  return [{ json: { ...j, offers: [], waitlist_offered: false } }];
}
const waitlist = (j.waitlist || []).map(w => ({
  clientId: w.clientId || w.client_id || w.waitlist_id || null,
  client_name: w.client_name || w.name || null,
  phone: w.phone || null,
  status: w.status || 'waiting',
  optedOut: w.optedOut === true || w.opted_out === true,
  serviceFamily: w.serviceFamily || w.service_family || null,
  stylistId: w.stylistId || w.stylist_id || null,
  earliestMs: Number.isFinite(w.earliestMs) ? w.earliestMs : w.earliest_ms,
  latestMs: Number.isFinite(w.latestMs) ? w.latestMs : w.latest_ms,
  joinedMs: Number.isFinite(w.joinedMs) ? w.joinedMs : (w.joined_ms || 0),
}));
const matched = matchWaitlist(j.slot, waitlist);
const quiet = inQuietHours(j.local_hour);
const offers = matched.map(w => ({
  waitlist_id: w.clientId, client_name: w.client_name, phone: w.phone,
  offer_expires_ms: j.slot.offerExpiresMs,
  message_kind: 'proactive',
  whatsapp_status: quiet ? 'deferred_quiet_hours' : 'queued_for_whatsapp_api',
  client_message: quiet ? null
    : `Assalamualaikum ${firstName(w.client_name) || 'there'}, a ${String(j.slot.serviceFamily || 'appointment').replace(/_/g, ' ')} slot has just opened on ${whenText(j.slot.startMs)}. Reply YES within ${OFFER_WINDOW_MINUTES} minutes to book it - first reply locks the chair. Reply STOP to opt out.`,
}));
const staff_tasks = [...(j.staff_tasks || [])];
if (!matched.length) staff_tasks.push({ type: 'fill_open_slot', priority: 'normal',
  ref_id: j.appointment_id, phone: j.phone,
  title: 'Slot freed by cancellation, no matching waitlist client - staff to fill or close the chair' });
return [{ json: { ...j, offers, staff_tasks,
  waitlist_offered: matched.length > 0,
  offered_client_ids: matched.map(w => w.clientId),
  status: matched.length ? 'SLOT_OFFERED_TO_WAITLIST' : j.status,
  staff_alert: matched.length
    ? `[WAITLIST OFFER] ${j.appointment_id} slot offered to ${matched.length} matching client(s) in join order${quiet ? ' (deferred: quiet hours)' : ''}. Offer window ${OFFER_WINDOW_MINUTES} minutes.`
    : `[OPEN SLOT] ${j.appointment_id} freed, no matching waitlist client.` } }];""").strip()

staff_handoff = (HELPERS + r"""
// 6) Staff task handoff. Complaint / allergy / bridal / party requests
// are urgent; reschedule and unclear replies raise normal tasks. Tasks
// are deduplicated by type so the reply pipeline never double-raises.
const j = $input.first().json;
const staff_tasks = [...(j.staff_tasks || [])];
const add = (type, priority, title) => {
  if (!staff_tasks.some(t => t.type === type)) {
    staff_tasks.push({ type, priority, ref_id: j.appointment_id, phone: j.phone, title });
  }
};
let staff_handoff = false;
if (j.route === 'handoff') {
  staff_handoff = true;
  add('staff_handoff', 'urgent',
    'Complaint / allergy / bridal / party request - staff handle personally: "' +
    String(j.reply || '').slice(0, 200) + '"');
} else if (j.route === 'reschedule') {
  staff_handoff = true;
  add('reschedule', 'normal', 'Client wants a new time - staff confirm the new slot');
} else if (j.route === 'unknown') {
  staff_handoff = true;
  add('clarify', 'normal',
    'Unclear client reply - staff read and respond: "' + String(j.reply || '').slice(0, 200) + '"');
}
return [{ json: { ...j, staff_tasks, staff_handoff,
  staff_alert: j.staff_alert || (staff_handoff
    ? `[STAFF TASK] ${j.appointment_id || ''} ${j.status}: ${staff_tasks.map(t => t.title).join(' | ')}`
    : null) } }];""").strip()

claim_freed_slot = (HELPERS + r"""
// 7) Claim a freed slot. First YES inside the offer window locks the
// chair; a locked, closed or expired slot rejects every later claim, and
// a client who was not offered the slot cannot claim it. At go-live this
// check-and-set runs inside the dashboard transaction so the lock is
// atomic across simultaneous claims.
const b = $input.first().json.body || $input.first().json;
const s = b.slot || {};
const nowMs = Number.isFinite(b.now_ms) ? b.now_ms : Date.now();
const clientId = b.client_id || b.waitlist_id || b.clientId || null;
const slot = { appointment_id: s.appointment_id || b.appointment_id || null,
  serviceFamily: s.serviceFamily || s.service_family || null,
  stylistId: s.stylistId || s.stylist_id || null,
  startMs: Number.isFinite(s.startMs) ? s.startMs : s.start_ms,
  status: s.status || s.slot_status || 'closed',
  offerExpiresMs: Number.isFinite(s.offerExpiresMs) ? s.offerExpiresMs
    : (Number.isFinite(s.offer_expires_ms) ? s.offer_expires_ms : 0),
  lockedBy: s.lockedBy || s.locked_by || null };
const offered = Array.isArray(b.offered_client_ids) ? b.offered_client_ids : null;
const name = firstName(b.client_name || b.name) || 'there';
const salon = String(b.salon_name || 'the salon').trim() || 'the salon';
const base = { appointment_id: slot.appointment_id, client_id: clientId,
  phone: b.phone || null, local_hour: localHour(b, nowMs), now_ms: nowMs,
  message_kind: 'direct_reply', deposit_charged: false,
  lock_method: 'atomic check-and-set; run inside the dashboard transaction at go-live' };
let out;
if (!clientId) {
  out = { status: 'CLAIM_REJECTED', ok: false, reason: 'client_id_missing', slot,
    client_message: null,
    staff_tasks: [{ type: 'claim_fix', priority: 'normal', ref_id: slot.appointment_id,
      phone: base.phone, title: 'Slot claim arrived without a client id - staff to check' }] };
} else if (offered && !offered.includes(clientId)) {
  out = { status: 'CLAIM_REJECTED', ok: false, reason: 'not_offered', slot,
    client_message: `Sorry ${name}, that slot was offered to waitlist clients first. Staff at ${salon} can add you to the waitlist for the next opening.`,
    staff_tasks: [] };
} else {
  const res = claimSlot(slot, clientId, nowMs);
  if (res.ok) {
    out = { status: 'SLOT_LOCKED', ok: true, slot, slot_status: 'locked',
      locked_by: clientId, staff_tasks: [],
      client_message: `Shukriya ${name}, the ${String(slot.serviceFamily || 'appointment').replace(/_/g, ' ')} slot on ${whenText(slot.startMs)} is now booked for you at ${salon}. Reply CANCEL if you cannot come, or STOP to opt out.`,
      staff_alert: `[SLOT RECOVERED] ${slot.appointment_id || ''} locked by waitlist client ${clientId}. Other offered clients are released back to waiting.` };
  } else {
    out = { status: 'CLAIM_REJECTED', ok: false, reason: res.reason, slot,
      client_message: res.reason === 'offer_expired'
        ? `Sorry ${name}, that offer window has closed. Staff at ${salon} will let you know about the next opening.`
        : `Sorry ${name}, that slot has just been taken. Staff at ${salon} will let you know about the next opening.`,
      staff_tasks: res.reason === 'offer_expired'
        ? [{ type: 're_offer_slot', priority: 'normal', ref_id: slot.appointment_id,
            phone: base.phone,
            title: 'Waitlist offer expired unclaimed - staff to re-offer or close the chair' }]
        : [] };
  }
}
return [{ json: { ...base, ...out } }];""").strip()

rebook_winback = (HELPERS + r"""
// 8) Rebook and win-back check, fired daily by schedule or the webhook
// with one client / visit record. Rebook windows come from the service
// interval (due from interval-5 days to interval+14 days after the visit,
// skipped when already rebooked). Win-back: first touch at 60-90 days
// since the last visit, second from 90 days, never more than 2 touches.
// Both are proactive: opted-out clients and quiet hours suppress them.
// Price only from a supplied menu row, otherwise staff quote.
const b = $input.first().json.body || $input.first().json;
const c = b.client || b.visit || b;
const nowMs = Number.isFinite(b.now_ms) ? b.now_ms : Date.now();
const hour = localHour(b, nowMs);
const serviceFamily = String(c.service_family || c.serviceFamily || '').trim().toLowerCase() || null;
const completedMs = Number.isFinite(c.completed_ms) ? c.completed_ms : c.completedMs;
const lastVisitMs = Number.isFinite(c.last_visit_ms) ? c.last_visit_ms
  : (Number.isFinite(c.lastVisitMs) ? c.lastVisitMs : completedMs);
const optedOut = c.opted_out === true || c.optedOut === true;
const winbackTouches = Number.isInteger(c.winback_touches) ? c.winback_touches
  : (Number.isInteger(c.winbackTouches) ? c.winbackTouches : 0);
const name = firstName(c.client_first_name || c.client_name || c.name) || 'there';
const salon = String(c.salon_name || b.salon_name || 'the salon').trim() || 'the salon';
const service = String(serviceFamily || 'appointment').replace(/_/g, ' ');
const menu = normMenu(b.menu || c.menu);
const price = menuPrice(menu, c.service_id || c.serviceId, c.stylist_level || c.stylistLevel);
const rebook = Number.isFinite(completedMs) && rebookDue(
  { serviceFamily, completedMs, rebooked: c.rebooked === true, optedOut }, nowMs);
const winback = Number.isFinite(lastVisitMs) && winbackDue(
  { lastVisitMs, winbackTouches, optedOut }, nowMs);
const base = { client_id: c.client_id || c.id || null, phone: c.phone || null,
  service_family: serviceFamily, local_hour: hour, now_ms: nowMs,
  message_kind: 'proactive', deposit_charged: false,
  rebook_due: !!rebook, winback_due: !!winback };
let out;
if (optedOut) {
  out = { status: 'NUDGE_SUPPRESSED', client_message: null, reason: 'client opted out (STOP)' };
} else if (!rebook && !winback) {
  out = { status: 'NO_NUDGE_DUE', client_message: null,
    reason: winbackTouches >= 2
      ? 'win-back cap reached (max 2 touches) and no rebook window open'
      : 'outside the rebook window and not yet lapsed enough for win-back' };
} else if (inQuietHours(hour)) {
  out = { status: 'NUDGE_DEFERRED_QUIET_HOURS', client_message: null,
    reason: 'quiet hours 21:00-09:00 - deferred, not sent at night' };
} else if (rebook) {
  out = { status: 'REBOOK_DUE', price_pkr: price,
    price_source: price !== null ? 'salon_menu' : 'staff_quote_needed',
    interval_days: SERVICE_INTERVAL_DAYS[serviceFamily],
    client_message: `Assalamualaikum ${name}, it is about time for your next ${service} at ${salon}. Reply RESCHEDULE to book a time that suits you, or STOP to opt out.${priceLine(price)}` };
} else {
  out = { status: 'WINBACK_DUE', price_pkr: price,
    price_source: price !== null ? 'salon_menu' : 'staff_quote_needed',
    winback_touch: winbackTouches + 1, winback_touches_after: winbackTouches + 1,
    client_message: `Assalamualaikum ${name}, we have missed you at ${salon}. Whenever you are ready for your next ${service}, reply RESCHEDULE and staff will book you in. Reply STOP to opt out.${priceLine(price)}` };
}
return [{ json: { ...base, ...out } }];""").strip()

whatsapp_send = (HELPERS + r"""
// WhatsApp send placeholder. Shapes and queues the outbound payload only:
// no credentials are held here and no external call is made. At go-live,
// replace this node with the WhatsApp Business API send using the salon
// number and approved templates. Proactive messages are re-checked
// against STOP and quiet hours here as a second guard; a STOP
// acknowledgement and direct replies to an inbound message still go out.
const j = $input.first().json;
const text = j.client_message || null;
const kind = j.message_kind || 'proactive';
const hour = Number.isInteger(j.local_hour) ? j.local_hour : localHour(j, Date.now());
let send_status, reason = null;
if (!text) { send_status = 'not_sent'; reason = j.reason || j.defer_reason || 'no message to send'; }
else if (j.opted_out === true && kind !== 'stop_ack') {
  send_status = 'not_sent'; reason = 'client opted out (STOP)';
} else if (kind === 'proactive' && inQuietHours(hour)) {
  send_status = 'not_sent'; reason = 'quiet hours 21:00-09:00';
} else { send_status = 'queued_for_whatsapp_api'; }
return [{ json: { ...j, whatsapp: {
  channel: 'whatsapp', to: j.phone || null, text,
  message_kind: kind, send_status, reason,
  credentials_included: false,
  requires_at_go_live: 'salon WhatsApp Business API number and approved Meta templates',
} } }];""").strip()

def node(name, typ, params, x, y, webhook_id=None, type_version=2):
    n = {"parameters": params, "id": str(uuid.uuid4()), "name": name,
         "type": typ, "typeVersion": type_version, "position": [x, y]}
    if webhook_id: n["webhookId"] = webhook_id
    return n

def code_node(name, js, x, y):
    return node(name, "n8n-nodes-base.code", {"jsCode": js}, x, y)

def webhook(name, path, x, y, response_mode="responseNode"):
    return node(name, "n8n-nodes-base.webhook",
                {"httpMethod": "POST", "path": path, "responseMode": response_mode,
                 "options": {}}, x, y, webhook_id=path)

def schedule(name, cron, x, y):
    return node(name, "n8n-nodes-base.scheduleTrigger",
                {"rule": {"interval": [{"field": "cronExpression",
                                        "expression": cron}]}},
                x, y, type_version=1.2)

def respond(name, x, y):
    return node(name, "n8n-nodes-base.respondToWebhook",
                {"respondWith": "json", "responseBody": "={{ JSON.stringify($json) }}",
                 "options": {}}, x, y)

nodes = [
    webhook("Booking Webhook", "salon-booking", 0, 0),
    code_node("Validate Booking", validate_booking, 220, 0),
    node("Valid Booking?", "n8n-nodes-base.if",
         {"conditions": {"options": {"caseSensitive": True, "leftValue": "",
           "typeValidation": "strict"},
          "conditions": [{"id": str(uuid.uuid4()), "leftValue": "={{ $json.valid }}",
            "rightValue": True, "operator": {"type": "boolean", "operation": "true",
            "singleValue": True}}], "combinator": "and"}, "options": {}}, 440, 0),
    code_node("Booking Confirmation", booking_confirmation, 660, -120),
    code_node("WhatsApp Send Booking", whatsapp_send, 880, -120),
    respond("Respond Booking", 1100, -120),
    code_node("Hold Booking", hold_booking, 660, 120),
    code_node("WhatsApp Send Held Booking", whatsapp_send, 880, 120),
    respond("Respond Held Booking", 1100, 120),
    schedule("Reminder Schedule", "*/15 * * * *", 0, 360),
    webhook("Reminder Webhook", "salon-reminder", 0, 480, response_mode="lastNode"),
    code_node("Reminder Due Check", reminder_check, 220, 420),
    code_node("WhatsApp Send Reminder", whatsapp_send, 440, 420),
    webhook("Client Reply Webhook", "salon-client-reply", 0, 660),
    code_node("Parse Client Reply", parse_client_reply, 220, 660),
    code_node("Offer Freed Slot to Waitlist", waitlist_offer, 440, 660),
    code_node("Staff Task Handoff", staff_handoff, 660, 660),
    code_node("WhatsApp Send Reply", whatsapp_send, 880, 660),
    respond("Respond Client Reply", 1100, 660),
    webhook("Claim Webhook", "salon-claim", 0, 900),
    code_node("Claim Freed Slot", claim_freed_slot, 220, 900),
    code_node("WhatsApp Send Claim", whatsapp_send, 440, 900),
    respond("Respond Claim", 660, 900),
    schedule("Rebook Winback Schedule", "0 10 * * *", 0, 1140),
    webhook("Rebook Winback Webhook", "salon-rebook-winback", 0, 1260,
            response_mode="lastNode"),
    code_node("Check Rebook and Winback", rebook_winback, 220, 1200),
    code_node("WhatsApp Send Rebook Winback", whatsapp_send, 440, 1200),
]
def conn(dst):
    return {"node": dst, "type": "main", "index": 0}
connections = {
    "Booking Webhook": {"main": [[conn("Validate Booking")]]},
    "Validate Booking": {"main": [[conn("Valid Booking?")]]},
    "Valid Booking?": {"main": [[conn("Booking Confirmation")],
                                [conn("Hold Booking")]]},
    "Booking Confirmation": {"main": [[conn("WhatsApp Send Booking")]]},
    "WhatsApp Send Booking": {"main": [[conn("Respond Booking")]]},
    "Hold Booking": {"main": [[conn("WhatsApp Send Held Booking")]]},
    "WhatsApp Send Held Booking": {"main": [[conn("Respond Held Booking")]]},
    "Reminder Schedule": {"main": [[conn("Reminder Due Check")]]},
    "Reminder Webhook": {"main": [[conn("Reminder Due Check")]]},
    "Reminder Due Check": {"main": [[conn("WhatsApp Send Reminder")]]},
    "Client Reply Webhook": {"main": [[conn("Parse Client Reply")]]},
    "Parse Client Reply": {"main": [[conn("Offer Freed Slot to Waitlist")]]},
    "Offer Freed Slot to Waitlist": {"main": [[conn("Staff Task Handoff")]]},
    "Staff Task Handoff": {"main": [[conn("WhatsApp Send Reply")]]},
    "WhatsApp Send Reply": {"main": [[conn("Respond Client Reply")]]},
    "Claim Webhook": {"main": [[conn("Claim Freed Slot")]]},
    "Claim Freed Slot": {"main": [[conn("WhatsApp Send Claim")]]},
    "WhatsApp Send Claim": {"main": [[conn("Respond Claim")]]},
    "Rebook Winback Schedule": {"main": [[conn("Check Rebook and Winback")]]},
    "Rebook Winback Webhook": {"main": [[conn("Check Rebook and Winback")]]},
    "Check Rebook and Winback": {"main": [[conn("WhatsApp Send Rebook Winback")]]},
}
wf = {"name": "Salon Chair Recovery (Ahmer Ali)",
      "nodes": nodes, "connections": connections,
      "settings": {"executionOrder": "v1"}, "pinData": {}}
(OUT / "salon-chair-workflow.json").write_text(json.dumps(wf, indent=2))
print("wrote salon-chair-workflow.json", len(nodes), "nodes")
