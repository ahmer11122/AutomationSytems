#!/usr/bin/env python3
"""Build importable n8n workflow JSON: Pharmacy Refill Recovery (Ahmer Ali).

Research: goals hidden_files/automation-research-pharmacy-2027-01-01.md
Pakistani studies report very low long-term medicine adherence (Karachi:
actual low adherence 85% vs 40% perceived by physicians, PMC5788401;
northwest Pakistan cardiac patients: 85.5% low adherence, forgetting
83.5%, lack of reminder support 39.3%, ISPOR Europe 2026 poster), and
patients often dispensed only a few days without being told to refill
(PMC5983558). The refill loop here follows published practice: store the
refill date from course length, remind before run-out, offer reorder by
pickup or delivery, and never give dosage or medical advice in the bot —
clinical questions hand to the pharmacist.

Safety rules enforced in code:
- First name only in patient messages; no medicine or condition name is
  ever stored in a message or invented by the system.
- Written consent is required before any reminder can be sent; STOP
  works instantly.
- A missing course length or missing consent blocks enrolment messaging
  and creates a pharmacy task.
- Refill amounts appear only when the pharmacy itself provides them.
- A prescription-required refill without a prescription on file is never
  auto-dispensed; the patient is asked to send a prescription photo or
  visit, and a pharmacy task is raised.
- Dispensing is recorded by the pharmacist only, and resets the next
  refill date to dispense date + course days.
Live WhatsApp sending needs the pharmacy WhatsApp Business API number
and approved Meta templates at go-live (not claimed here).
"""
import json, pathlib, uuid
OUT = pathlib.Path(__file__).parent

HELPERS = r"""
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
function parseDate(s) {
  const v = String(s || '').trim();
  if (!/^\d{4}-\d{2}-\d{2}$/.test(v)) return null;
  const d = new Date(v + 'T00:00:00Z');
  return (!Number.isNaN(d.getTime()) && d.toISOString().slice(0, 10) === v) ? v : null;
}
function addDays(dateStr, days) {
  const d = new Date(dateStr + 'T00:00:00Z');
  d.setUTCDate(d.getUTCDate() + days);
  return d.toISOString().slice(0, 10);
}
const todayUtc = () => new Date().toISOString().slice(0, 10);
const firstName = raw => String(raw || '').trim().split(/\s+/)[0].slice(0, 40);
const replyLine = 'Reply 1 to reorder for pickup, 2 to reorder for delivery, ' +
  '3 if not now, HUMAN to talk to the pharmacist, or STOP to opt out.';
const amountLine = amt => (isPkr(amt) && amt > 0)
  ? ' Refill amount set by the pharmacy: ' + fmt(amt) + '.' : '';
""".strip()

enrol = (HELPERS + r"""
// 1) Enrolment intake. The pharmacy sends: patient first name, PK phone,
// course length in days, last fill date, written consent flag, optional
// refill amount (only if the pharmacy sets it), pickup/delivery
// preference, and whether a prescription is on file / required.
// No medicine name, condition or dosage is accepted into any message.
const b = $input.first().json.body || $input.first().json;
const msg = String(b.message || b.text || '').trim();
const opt_out = /^(stop|unsubscribe)[.! ]*$/i.test(msg);
const { phone, valid: phone_valid } = normPhone(b.patient_phone || b.phone || b.from);
const patient_first_name = firstName(b.patient_first_name || b.first_name || b.patient_name);
const pharmacy_name = String(b.pharmacy_name || 'Your pharmacy').trim().slice(0, 80) || 'Your pharmacy';
const course_days = (Number.isInteger(b.course_days) && b.course_days >= 1 && b.course_days <= 365)
  ? b.course_days : null;
const last_fill_date = parseDate(b.last_fill_date);
const consent = b.consent === true;
const has_amount = b.refill_amount_pkr !== undefined && b.refill_amount_pkr !== null;
const refill_amount_pkr = (has_amount && isPkr(b.refill_amount_pkr) && b.refill_amount_pkr > 0)
  ? b.refill_amount_pkr : null;
const prefRaw = String(b.preference || b.fulfilment_preference || '').trim().toLowerCase();
const preference = ['pickup', 'delivery'].includes(prefRaw) ? prefRaw : null;
const prescription_required = b.prescription_required === true;
const prescription_on_file = b.prescription_on_file === true;
const errors = [];
if (!phone_valid) errors.push('valid Pakistani patient mobile number missing (+92 / 03xx)');
if (!patient_first_name) errors.push('patient first name missing');
if (course_days === null) errors.push('course length in days missing or invalid - refill date cannot be worked out');
if (!last_fill_date) errors.push('valid last fill date missing (YYYY-MM-DD)');
if (!consent) errors.push('written patient consent not recorded - no reminder may be sent');
if (has_amount && refill_amount_pkr === null) errors.push('refill amount invalid - pharmacy to set a whole rupee amount or leave it out');
if (prefRaw && !preference) errors.push('preference must be pickup or delivery');
const run_out_date = (course_days !== null && last_fill_date)
  ? addDays(last_fill_date, course_days) : null;
// Pharmacy priority: run-out close or passed, prescription paperwork, delivery.
let score = 0; const reasons = [];
if (run_out_date) {
  const days = Math.round((Date.parse(run_out_date + 'T00:00:00Z') -
    Date.parse(todayUtc() + 'T00:00:00Z')) / 86400000);
  if (days < 0) { score += 50; reasons.push('supply ran out ' + Math.abs(days) + ' day(s) ago'); }
  else if (days <= 4) { score += 40; reasons.push('runs out in ' + days + ' day(s)'); }
  else if (days <= 7) { score += 20; reasons.push('runs out in ' + days + ' day(s)'); }
}
if (prescription_required && !prescription_on_file) {
  score += 30; reasons.push('prescription required, none on file');
}
if (preference === 'delivery') { score += 10; reasons.push('delivery preferred'); }
score = Math.min(100, score);
const priority = score >= 70 ? 'HOT' : score >= 45 ? 'WARM' : 'STANDARD';
return [{ json: {
  enrolment_id: String(b.enrolment_id || b.patient_id ||
    ('RX-' + Date.now().toString(36).toUpperCase())),
  patient_first_name, pharmacy_name, phone, phone_valid,
  course_days, last_fill_date, run_out_date, next_refill_date: run_out_date,
  consent, refill_amount_pkr, preference,
  prescription_required, prescription_on_file,
  opt_out, priority_score: score, priority, priority_reasons: reasons,
  valid: errors.length === 0 && !opt_out, errors,
  received_at: new Date().toISOString(),
} }];""").strip()

enrol_plan = (HELPERS + r"""
// 2) Welcome message: first name only, pharmacy name, run-out date, reply
// options, STOP line. No medicine or condition name, ever.
const j = $input.first().json;
return [{ json: { ...j, status: 'ENROLLED', medical_advice_given: false,
  patient_reply: `Assalamualaikum ${j.patient_first_name}, ${j.pharmacy_name} has set your refill reminder. Your current supply is due to run out on ${j.run_out_date}, and we will remind you before then so you do not miss a day.${amountLine(j.refill_amount_pkr)}\n${replyLine}`,
  pharmacy_alert: `[${j.priority} ${j.priority_score}] Refill enrolment ${j.enrolment_id}: ${j.patient_first_name}, ${j.phone}, ${j.course_days}-day course, runs out ${j.run_out_date}${j.preference ? ', prefers ' + j.preference : ''}${j.prescription_required ? (j.prescription_on_file ? ', prescription on file' : ', prescription required - none on file') : ''}. Reasons: ${j.priority_reasons.join(', ') || 'standard refill cycle'}.`,
} }];""").strip()

hold_enrol = r"""
const j = $input.first().json;
if (j.opt_out) return [{ json: { ...j, status: 'OPTED_OUT', medical_advice_given: false,
  patient_reply: 'You have been unsubscribed from refill reminders. Reply START anytime to opt back in, or contact the pharmacy directly.' } }];
const mayMessage = j.consent === true && j.phone_valid;
return [{ json: { ...j, status: 'NEEDS_DETAILS', medical_advice_given: false,
  pharmacy_alert: `[ENROLMENT HELD] ${j.enrolment_id} not started: ${j.errors.join('; ')}. Fix and resend - nothing was guessed and no reminder was sent.`,
  patient_reply: mayMessage
    ? 'Assalamualaikum, the pharmacy is setting up your refill reminder and will confirm shortly. Need a person? Reply HUMAN.'
    : null } }];""".strip()

reminder = (HELPERS + r"""
// 3) Reminder ladder fired by schedule against the run-out date:
// D-4, D-1, run-out day, D+3 lapse. Suppressed if refilled, opted out,
// no consent, that step already sent, paused, or snoozed. Copy carries
// first name, pharmacy, run-out date, reply options and the STOP line —
// never a medicine or condition name.
const b = $input.first().json.body || $input.first().json;
const p = b.patient || {};
const stepMap = { 'd-4': 'd_minus_4', 'd_minus_4': 'd_minus_4',
  'd-1': 'd_minus_1', 'd_minus_1': 'd_minus_1',
  'run-out': 'run_out_day', 'run_out': 'run_out_day', 'run_out_day': 'run_out_day', 'd0': 'run_out_day',
  'd+3': 'd_plus_3', 'd_plus_3': 'd_plus_3' };
const step = stepMap[String(b.step || '').trim().toLowerCase()] || null;
const name = firstName(p.patient_first_name) || 'there';
const pharmacy = String(p.pharmacy_name || 'your pharmacy').trim() || 'your pharmacy';
const runOut = parseDate(p.run_out_date || p.next_refill_date);
const amount = (isPkr(p.refill_amount_pkr) && p.refill_amount_pkr > 0) ? p.refill_amount_pkr : null;
const today = parseDate(b.today) || todayUtc();
const snoozed = p.snoozed_until && parseDate(p.snoozed_until) && p.snoozed_until >= today;
let out;
if (!step) {
  out = { status: 'REMINDER_SUPPRESSED', reason: 'unknown reminder step: ' + String(b.step || '') };
} else if (p.opted_out === true || p.status === 'OPTED_OUT' || p.status === 'opted_out') {
  out = { status: 'REMINDER_SUPPRESSED', step, reason: 'patient opted out' };
} else if (p.consent !== true) {
  out = { status: 'REMINDER_SUPPRESSED', step, reason: 'no written consent on record',
    pharmacy_alert: `[REMINDER HELD] ${p.enrolment_id || ''} ${step} not sent: no written consent on record.` };
} else if (p.refilled === true || p.status === 'REFILLED' || p.status === 'refilled_cycle') {
  out = { status: 'REMINDER_SUPPRESSED', step, reason: 'refill already dispensed for this cycle' };
} else if (p.reminders_paused === true || p.paused === true || p.status === 'complaint') {
  out = { status: 'REMINDER_SUPPRESSED', step, reason: 'reminders paused by the pharmacy' };
} else if (snoozed) {
  out = { status: 'REMINDER_SUPPRESSED', step, reason: 'patient snoozed reminders until ' + p.snoozed_until };
} else if (Array.isArray(p.reminders_sent) && p.reminders_sent.includes(step)) {
  out = { status: 'REMINDER_SUPPRESSED', step, reason: 'step already sent: ' + step };
} else if (!runOut) {
  out = { status: 'REMINDER_SUPPRESSED', step, reason: 'run-out date missing - pharmacy to fix the course record',
    pharmacy_alert: `[REMINDER HELD] ${p.enrolment_id || ''} ${step} not sent: run-out date missing.` };
} else if (step === 'd_minus_4') {
  out = { status: 'REMINDER_SENT', step,
    patient_message: `Assalamualaikum ${name}, a refill reminder from ${pharmacy}: your current supply runs out on ${runOut}, in 4 days.${amountLine(amount)}\n${replyLine}` };
} else if (step === 'd_minus_1') {
  out = { status: 'REMINDER_SENT', step,
    patient_message: `Assalamualaikum ${name}, your supply from ${pharmacy} runs out tomorrow, ${runOut}. Reorder today so there is no gap.${amountLine(amount)}\n${replyLine}` };
} else if (step === 'run_out_day') {
  out = { status: 'REMINDER_SENT', step,
    patient_message: `Assalamualaikum ${name}, your supply from ${pharmacy} runs out today, ${runOut}. Reply now and the pharmacy will prepare your refill.${amountLine(amount)}\n${replyLine}` };
} else {
  out = { status: 'REMINDER_SENT', step,
    pharmacy_call_task: `Refill lapsed 3 days for ${name} (${p.phone || ''}): pharmacist to call, check the patient is well, agree pickup or delivery, and note the outcome.`,
    patient_message: `Assalamualaikum ${name}, your supply from ${pharmacy} ran out on ${runOut} and we have not heard from you. Please reply so we can help you restart without a longer gap.${amountLine(amount)}\n${replyLine}` };
}
return [{ json: { enrolment_id: p.enrolment_id || null, medical_advice_given: false, ...out } }];""").strip()

patient_reply = (HELPERS + r"""
// 4) Patient reply: 1 reorder pickup / 2 reorder delivery / 3 not now /
// HUMAN / STOP. Any medical, dosage, side-effect or pregnancy question
// hands straight to the pharmacist — the bot gives NO medical advice,
// ever. A prescription-required refill with no prescription on file is
// never auto-dispensed: the patient is asked for a prescription photo or
// a visit, and a pharmacy task is raised.
const b = $input.first().json.body || $input.first().json;
const p = b.patient || {};
const reply = String(b.reply || b.message || b.text || '').trim();
const name = firstName(p.patient_first_name) || 'there';
const pharmacy = String(p.pharmacy_name || 'the pharmacy').trim() || 'the pharmacy';
const amount = (isPkr(p.refill_amount_pkr) && p.refill_amount_pkr > 0) ? p.refill_amount_pkr : null;
const rxBlocked = p.prescription_required === true && p.prescription_on_file !== true;
const MEDICAL = /\b(dose|dosage|side ?effects?|pregnan\w*|allergic|allergy|rash|vomit\w*|dizz\w*|bleeding|fever|pain|symptoms?|how many (tablets?|capsules?|pills?)|tablets?|capsules?|mg\b|increase|decrease|reduce|double|skip(ped)? (a |the )?dose|stop taking|start taking|substitute|alternative medicine|expired|blood pressure|sugar level|breath\w*|swelling|infection|can i take|should i take|is it safe)\b/i;
let out;
if (/^(stop|unsubscribe)[.! ]*$/i.test(reply)) {
  out = { status: 'OPTED_OUT', reminders_paused: true,
    patient_reply: 'You have been unsubscribed from refill reminders. Reply START anytime to opt back in, or contact the pharmacy directly.' };
} else if (MEDICAL.test(reply)) {
  out = { status: 'PHARMACIST_HANDOFF', urgent: true, reminders_paused: false,
    pharmacy_alert: `[PHARMACIST HANDOFF] ${name} ${p.phone || ''} asked a clinical question on ${p.enrolment_id || ''}: "${reply.slice(0, 200)}". Pharmacist to reply personally today. No advice was given by the system.`,
    patient_reply: `Assalamualaikum ${name}, that is a question for the pharmacist personally, so it has been passed to ${pharmacy} and the pharmacist will reply to you directly. If you feel unwell, please contact the pharmacy or a doctor straight away.` };
} else if (/^(1|pickup|pick up|collect)[.! ]*$/i.test(reply) ||
           /^(2|delivery|deliver|home delivery)[.! ]*$/i.test(reply)) {
  const delivery = /^(2|delivery|deliver|home delivery)[.! ]*$/i.test(reply);
  if (rxBlocked) {
    out = { status: 'PRESCRIPTION_NEEDED', fulfilment: delivery ? 'delivery' : 'pickup',
      dispense_ready: false, urgent: false,
      pharmacy_alert: `[PRESCRIPTION NEEDED] ${name} ${p.phone || ''} asked to reorder (${delivery ? 'delivery' : 'pickup'}) on ${p.enrolment_id || ''}, but this refill needs a prescription and none is on file. Patient asked to send a prescription photo or visit. Nothing was dispensed.`,
      patient_reply: `Assalamualaikum ${name}, before ${pharmacy} can prepare this refill we need a current prescription on file. Please send a clear photo of your prescription here, or visit the pharmacy with it, and the pharmacist will take it from there.` };
  } else {
    out = { status: delivery ? 'REORDER_DELIVERY' : 'REORDER_PICKUP',
      fulfilment: delivery ? 'delivery' : 'pickup', dispense_ready: false,
      pharmacy_alert: `[REORDER ${delivery ? 'DELIVERY' : 'PICKUP'}] ${name} ${p.phone || ''} reordered on ${p.enrolment_id || ''}. Pharmacist to prepare, record the dispense, and confirm ${delivery ? 'delivery' : 'ready for pickup'}${amount ? '. Amount set by pharmacy: ' + fmt(amount) : ''}.`,
      patient_reply: `Shukriya ${name}. Your reorder for ${delivery ? 'delivery' : 'pickup'} is with ${pharmacy}.${amountLine(amount)} The pharmacist will confirm once it is ${delivery ? 'out for delivery' : 'ready to collect'}.` };
  }
} else if (/^(3|not now|later|snooze)[.! ]*$/i.test(reply) ||
           /\b(not now|remind me later|still have (some|enough)|have enough)\b/i.test(reply)) {
  const daysRaw = Number(b.snooze_days);
  const snooze_days = Number.isInteger(daysRaw) && daysRaw >= 1 && daysRaw <= 30 ? daysRaw : 7;
  const snoozed_until = addDays(parseDate(b.today) || todayUtc(), snooze_days);
  out = { status: 'SNOOZED', snooze_days, snoozed_until,
    pharmacy_note: `${name} snoozed refill reminders for ${snooze_days} day(s), until ${snoozed_until}.`,
    patient_reply: `No problem ${name}. We will remind you again after ${snoozed_until}. Reply 1 for pickup or 2 for delivery anytime before then, HUMAN for the pharmacist, or STOP to opt out.` };
} else if (/\b(complaint|complain|not happy|unhappy|rude|wrong (medicine|item|order)|charged wrong|overcharged)\b/i.test(reply)) {
  out = { status: 'COMPLAINT', urgent: true, reminders_paused: true,
    pharmacy_alert: `[COMPLAINT] ${name} ${p.phone || ''} wrote: "${reply.slice(0, 200)}" - pharmacy owner to contact the patient today. Reminders paused.`,
    patient_reply: 'Sorry about that. The pharmacy owner has been alerted and will contact you directly today. Refill reminders are paused until this is sorted out.' };
} else if (/^(human|pharmacist|person|call me)[.! ]*$/i.test(reply) || reply.toLowerCase().includes('talk to')) {
  out = { status: 'HUMAN_HANDOFF',
    pharmacy_alert: `[HANDOFF] ${name} ${p.phone || ''} asked for a person about ${p.enrolment_id || ''}.`,
    patient_reply: `Sure ${name}, the pharmacist at ${pharmacy} will contact you directly. Please share your question here.` };
} else {
  out = { status: 'CLARIFY',
    patient_reply: 'Just so we record this correctly: ' + replyLine,
    pharmacy_note: 'Unclear patient reply, clarification sent (nothing guessed): "' + reply.slice(0, 120) + '"' };
}
return [{ json: { enrolment_id: p.enrolment_id || null, reply,
  medical_advice_given: false, ...out } }];""").strip()

dispense = (HELPERS + r"""
// 5) Dispense recorded by the PHARMACIST only. Resets the next refill
// date to dispense date + course days, records the amount only when the
// pharmacy provides it, and sends ready-for-pickup / out-for-delivery.
// A prescription-required refill still needs a prescription on file (or
// verified at the counter) before anything is dispensed.
const b = $input.first().json.body || $input.first().json;
const p = b.patient || {};
const name = firstName(p.patient_first_name) || 'there';
const pharmacy = String(p.pharmacy_name || 'the pharmacy').trim() || 'the pharmacy';
const course_days = (Number.isInteger(b.course_days) && b.course_days >= 1 && b.course_days <= 365)
  ? b.course_days
  : ((Number.isInteger(p.course_days) && p.course_days >= 1 && p.course_days <= 365)
    ? p.course_days : null);
const dispense_date = parseDate(b.dispense_date) || todayUtc();
const fulfilRaw = String(b.fulfilment || p.preference || 'pickup').trim().toLowerCase();
const fulfilment = fulfilRaw === 'delivery' ? 'delivery' : 'pickup';
const has_amount = b.amount_pkr !== undefined && b.amount_pkr !== null;
const amount_pkr = (has_amount && isPkr(b.amount_pkr) && b.amount_pkr > 0) ? b.amount_pkr : null;
const rxBlocked = p.prescription_required === true &&
  p.prescription_on_file !== true && b.prescription_verified !== true;
let out;
if (b.recorded_by_pharmacist !== true) {
  out = { status: 'DISPENSE_HELD', dispensed: false,
    pharmacy_alert: `[DISPENSE HELD] ${p.enrolment_id || ''} was not recorded by the pharmacist, so nothing was dispensed in the system and no message was sent.` };
} else if (course_days === null) {
  out = { status: 'DISPENSE_HELD', dispensed: false,
    pharmacy_alert: `[DISPENSE HELD] ${p.enrolment_id || ''}: course length missing, so the next refill date cannot be set. Pharmacist to record the course days - nothing was guessed.` };
} else if (has_amount && amount_pkr === null) {
  out = { status: 'DISPENSE_HELD', dispensed: false,
    pharmacy_alert: `[DISPENSE HELD] ${p.enrolment_id || ''}: amount invalid. Record the exact amount charged, or leave it out - no amount was guessed.` };
} else if (rxBlocked) {
  out = { status: 'DISPENSE_HELD', dispensed: false,
    pharmacy_alert: `[DISPENSE HELD] ${p.enrolment_id || ''}: this refill needs a prescription and none is on file or verified. Ask the patient for a prescription photo or a visit first.` };
} else {
  const next_refill_date = addDays(dispense_date, course_days);
  const opted = p.opted_out === true || p.status === 'OPTED_OUT' || p.status === 'opted_out';
  const delivery = fulfilment === 'delivery';
  out = { status: delivery ? 'DISPENSED_DELIVERY' : 'DISPENSED_PICKUP',
    dispensed: true, dispense_date, course_days, fulfilment,
    amount_pkr, next_refill_date, run_out_date: next_refill_date,
    reminders_sent: [], message_sent: !opted,
    patient_message: opted ? null :
      (delivery
        ? `Assalamualaikum ${name}, your refill from ${pharmacy} is out for delivery.${amountLine(amount_pkr)} Your next refill is due around ${next_refill_date}; we will remind you before then. Reply HUMAN for the pharmacist, or STOP to opt out.`
        : `Assalamualaikum ${name}, your refill from ${pharmacy} is ready for pickup.${amountLine(amount_pkr)} Your next refill is due around ${next_refill_date}; we will remind you before then. Reply HUMAN for the pharmacist, or STOP to opt out.`),
    pharmacy_note: `Dispensed ${p.enrolment_id || ''} (${fulfilment}) on ${dispense_date}${amount_pkr ? ', amount recorded ' + fmt(amount_pkr) : ', no amount recorded'}. Next refill ${next_refill_date}.${opted ? ' Patient opted out, message not sent.' : ''}` };
}
return [{ json: { enrolment_id: p.enrolment_id || null,
  medical_advice_given: false, ...out } }];""").strip()

def node(name, typ, params, x, y, webhook_id=None):
    n = {"parameters": params, "id": str(uuid.uuid4()), "name": name,
         "type": typ, "typeVersion": 2, "position": [x, y]}
    if webhook_id: n["webhookId"] = webhook_id
    return n

def code_node(name, js, x, y):
    return node(name, "n8n-nodes-base.code", {"jsCode": js}, x, y)

def webhook(name, path, x, y):
    return node(name, "n8n-nodes-base.webhook",
                {"httpMethod": "POST", "path": path, "responseMode": "responseNode",
                 "options": {}}, x, y, webhook_id=path)

def respond(name, x, y):
    return node(name, "n8n-nodes-base.respondToWebhook",
                {"respondWith": "json", "responseBody": "={{ JSON.stringify($json) }}",
                 "options": {}}, x, y)

nodes = [
    webhook("Enrol Webhook", "pharmacy-enrol", 0, 0),
    code_node("Validate Enrolment", enrol, 220, 0),
    node("Valid Enrolment?", "n8n-nodes-base.if",
         {"conditions": {"options": {"caseSensitive": True, "leftValue": "",
           "typeValidation": "strict"},
          "conditions": [{"id": str(uuid.uuid4()), "leftValue": "={{ $json.valid }}",
            "rightValue": True, "operator": {"type": "boolean", "operation": "true",
            "singleValue": True}}], "combinator": "and"}, "options": {}}, 440, 0),
    code_node("Send Welcome", enrol_plan, 660, -120),
    respond("Respond Enrol", 880, -120),
    code_node("Hold Enrolment", hold_enrol, 660, 120),
    respond("Respond Held", 880, 120),
    webhook("Reminder Webhook", "pharmacy-reminder", 0, 320),
    code_node("Reminder Ladder", reminder, 220, 320),
    respond("Respond Reminder", 440, 320),
    webhook("Patient Reply Webhook", "pharmacy-patient-reply", 0, 560),
    code_node("Handle Patient Reply", patient_reply, 220, 560),
    respond("Respond Patient Reply", 440, 560),
    webhook("Dispense Webhook", "pharmacy-dispense", 0, 800),
    code_node("Record Dispense", dispense, 220, 800),
    respond("Respond Dispense", 440, 800),
]
def conn(dst):
    return {"node": dst, "type": "main", "index": 0}
connections = {
    "Enrol Webhook": {"main": [[conn("Validate Enrolment")]]},
    "Validate Enrolment": {"main": [[conn("Valid Enrolment?")]]},
    "Valid Enrolment?": {"main": [[conn("Send Welcome")],
                                  [conn("Hold Enrolment")]]},
    "Send Welcome": {"main": [[conn("Respond Enrol")]]},
    "Hold Enrolment": {"main": [[conn("Respond Held")]]},
    "Reminder Webhook": {"main": [[conn("Reminder Ladder")]]},
    "Reminder Ladder": {"main": [[conn("Respond Reminder")]]},
    "Patient Reply Webhook": {"main": [[conn("Handle Patient Reply")]]},
    "Handle Patient Reply": {"main": [[conn("Respond Patient Reply")]]},
    "Dispense Webhook": {"main": [[conn("Record Dispense")]]},
    "Record Dispense": {"main": [[conn("Respond Dispense")]]},
}
wf = {"name": "Pharmacy Refill Recovery (Ahmer Ali)",
      "nodes": nodes, "connections": connections,
      "settings": {"executionOrder": "v1"}, "pinData": {}}
(OUT / "pharmacy-refill-workflow.json").write_text(json.dumps(wf, indent=2))
print("wrote pharmacy-refill-workflow.json", len(nodes), "nodes")
