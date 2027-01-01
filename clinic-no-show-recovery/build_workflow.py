#!/usr/bin/env python3
"""Build importable n8n workflow JSON: Clinic No-Show Recovery.
Research: goals hidden_files/automation-research-clinic-2026-12-31.md
Sample services/hours are SAMPLE ONLY - clinic's real config replaces them at go-live.
No fees are invented. Live WhatsApp sending needs clinic's WhatsApp Business API
number + approved templates (not claimed here). Bot never gives medical advice.
"""
import json, pathlib, uuid
OUT = pathlib.Path(__file__).parent

validate = r"""
// 1) Appointment intake -> validate + no-show risk score.
// Risk evidence: past no-shows concentrate (5% of patients = 21.8% of no-shows,
// Helsinki); lead time >5 days sharply raises no-show (Tufts); new patients higher.
const b = $input.first().json.body || $input.first().json;
// Sample config (labelled sample in outputs). Replace with clinic's real services/hours.
const SERVICES = { checkup:30, scaling_polishing:45, filling:45, root_canal:60, braces_consult:30 };
const HOURS = { open:[10,14], evening:[17,21], closed_day:0 }; // Sunday closed (sample)
const msg = String(b.message || b.text || '').trim();
const opt_out = /^(stop|unsubscribe|band karo|mat bhejo)[.! ]*$/i.test(msg);
let phone = String(b.phone || b.from || '').replace(/[^0-9+]/g, '');
if (phone.startsWith('00')) phone = '+' + phone.slice(2);
else if (phone.startsWith('0')) phone = '+92' + phone.slice(1);
else if (phone.startsWith('92')) phone = '+' + phone;
const phone_valid = /^\+92\d{10}$/.test(phone);
const name = String(b.name || 'Patient').trim().slice(0,60) || 'Patient';
const service = String(b.service || '').toLowerCase().replace(/[\s-]+/g,'_');
const now = b.now ? new Date(b.now) : new Date();
const appt = b.appointment_at ? new Date(b.appointment_at) : null;
const errors = [];
if (!phone_valid) errors.push('valid Pakistan mobile number missing');
if (!SERVICES[service]) errors.push('service not in clinic list: ' + (service || '(blank)'));
if (!appt || isNaN(appt)) errors.push('appointment date/time missing');
else {
  if (appt <= now) errors.push('appointment time is in the past');
  // Clinic-local time (Asia/Karachi), never server timezone.
  const parts = new Intl.DateTimeFormat('en-US', { timeZone:'Asia/Karachi',
    weekday:'short', hour:'numeric', minute:'numeric', hour12:false }).formatToParts(appt);
  const get = t => parts.find(p => p.type === t).value;
  if (get('weekday') === 'Sun' && HOURS.closed_day === 0) errors.push('clinic closed on that day (sample: Sunday)');
  const h = (parseInt(get('hour'),10) % 24) + parseInt(get('minute'),10)/60;
  const inHours = (h >= HOURS.open[0] && h < HOURS.open[1]) || (h >= HOURS.evening[0] && h < HOURS.evening[1]);
  if (!inHours) errors.push('appointment outside clinic hours (sample: 10-14, 17-21)');
}
const lead_days = appt && !isNaN(appt) ? Math.round((appt - now)/86400000*10)/10 : null;
const past_no_shows = Math.max(0, parseInt(b.past_no_shows ?? 0, 10) || 0);
const is_new_patient = b.is_new_patient === true;
let risk = 0; const risk_reasons = [];
if (past_no_shows >= 2) { risk += 40; risk_reasons.push(past_no_shows + ' past no-shows'); }
else if (past_no_shows === 1) { risk += 20; risk_reasons.push('1 past no-show'); }
if (lead_days !== null && lead_days > 5) { risk += 25; risk_reasons.push('booked ' + lead_days + ' days ahead'); }
else if (lead_days !== null && lead_days > 2) { risk += 10; risk_reasons.push('booked ' + lead_days + ' days ahead'); }
if (is_new_patient) { risk += 15; risk_reasons.push('new patient'); }
risk = Math.min(100, risk);
const risk_level = risk >= 50 ? 'HIGH' : risk >= 25 ? 'MEDIUM' : 'LOW';
return [{ json: {
  appointment_id: 'APT-' + Date.now().toString(36).toUpperCase(),
  source: b.source || 'whatsapp', name, phone, phone_valid, service,
  duration_minutes: SERVICES[service] || null,
  appointment_at: appt && !isNaN(appt) ? appt.toISOString() : null,
  lead_days, past_no_shows, is_new_patient, opt_out,
  risk_score: risk, risk_level, risk_reasons,
  valid: errors.length === 0 && !opt_out, errors,
  sample_config: true, received_at: now.toISOString(),
}}];
""".strip()

confirm_plan = r"""
// 2) Confirmation + two-way reminder plan. Dedup key includes appointment DATE so a
// rescheduled appointment gets a fresh reminder (community-reported bug fix), and the
// appointment ID so repeat patients' other bookings are never marked sent.
const j = $input.first().json;
const dateKey = j.appointment_at.slice(0,10);
const when = j.appointment_at.replace('T',' ').slice(0,16) + ' UTC';
const reminders = [
  { type:'two_way_48h', send_before_hours:48, dedup_key: j.appointment_id + ':48h:' + dateKey,
    text: `Assalamualaikum ${j.name}, reminder: your ${j.service.replace(/_/g,' ')} appointment is on ${when}. Reply 1 to confirm, 2 to reschedule, 3 to cancel. Need a person? Reply HUMAN.` },
  { type:'morning_of', send_before_hours:3, dedup_key: j.appointment_id + ':dayof:' + dateKey,
    text: `Assalamualaikum ${j.name}, today is your ${j.service.replace(/_/g,' ')} appointment at ${when}. Reply 1 if you are coming, 2 to reschedule. Need a person? Reply HUMAN.` },
];
if (j.risk_level !== 'LOW') reminders.unshift(
  { type:'extra_risk_check', send_before_hours:72, dedup_key: j.appointment_id + ':risk:' + dateKey,
    text: `Assalamualaikum ${j.name}, just checking your ${j.service.replace(/_/g,' ')} appointment on ${when} still suits you. Reply 1 to confirm, 2 to reschedule, 3 to cancel.` });
const status = j.risk_level === 'HIGH' ? 'BOOKED_NEEDS_CONFIRMATION_CALL' : 'BOOKED';
return [{ json: { ...j, status, reminders,
  patient_confirmation: `Assalamualaikum ${j.name}, your ${j.service.replace(/_/g,' ')} appointment is booked for ${when} (${j.duration_minutes} min). We will remind you before the visit - reply 1 to confirm, 2 to reschedule, 3 to cancel. Need a person? Reply HUMAN.`,
  staff_alert: j.risk_level === 'HIGH'
    ? `[HIGH NO-SHOW RISK ${j.risk_score}] Call ${j.name} ${j.phone} to confirm ${j.appointment_id} (${j.service}, ${when}). Reasons: ${j.risk_reasons.join(', ')}.`
    : `[NEW BOOKING] ${j.appointment_id} ${j.service} ${when} - risk ${j.risk_level} ${j.risk_score}.`,
} }];
""".strip()

ask_missing = r"""
const j = $input.first().json;
if (j.opt_out) return [{ json: { ...j, status:'OPTED_OUT',
  patient_reply:'You have been unsubscribed from clinic reminders. Reply START anytime to opt back in.' } }];
return [{ json: { ...j, status:'NEEDS_DETAILS', appointment_ticket:null,
  patient_reply: 'Assalamualaikum, we could not book yet: ' + j.errors.join('; ') +
    '. Please send your name, mobile number, service and preferred date/time. Need a person? Reply HUMAN.' } }];
""".strip()

handle_reply = r"""
// 3) Patient reply handling. Cancel/reschedule RELEASES the slot to the waitlist
// (reminders alone do not close schedule gaps; backfill does). Medical words go to a
// human - this bot books visits, it never gives medical advice.
const b = $input.first().json.body || $input.first().json;
const a = b.appointment || {};
const reply = String(b.reply || b.message || b.text || '').trim();
const low = reply.toLowerCase();
const waitlist = Array.isArray(b.waitlist) ? b.waitlist : [];
function waitlistOffer(released) {
  const match = waitlist.find(w => w && !w.opt_out &&
    (!w.service || w.service === a.service) && w.phone !== a.phone);
  if (!match) return { waitlist_offer:null,
    staff_note:'Slot released, waitlist empty/no match - offer to walk-ins.' };
  return { waitlist_offer: { to_name: match.name || 'Patient', to_phone: match.phone,
      service: a.service, slot: a.appointment_at, offer_expires_minutes:30,
      text:`Assalamualaikum ${match.name || ''}, a ${String(a.service||'').replace(/_/g,' ')} slot just opened on ${String(a.appointment_at||'').replace('T',' ').slice(0,16)} UTC. Reply YES within 30 minutes to take it, or ignore and stay on the waitlist.` },
    staff_note:'Slot offered to waitlist patient ' + (match.name || match.phone) + ' (30 min expiry).' };
}
let out;
if (/^(stop|unsubscribe|band karo|mat bhejo)[.! ]*$/i.test(reply)) {
  out = { status:'OPTED_OUT', patient_reply:'You have been unsubscribed from clinic reminders. Reply START anytime to opt back in.' };
} else if (/\b(emergency|severe pain|swelling|bleeding|fever|pus|trauma|accident)\b/i.test(reply)) {
  out = { status:'STAFF_HANDOFF_URGENT', urgent:true,
    patient_reply:'We are connecting you to clinic staff right away. If this is an emergency, please call the clinic or visit the nearest emergency department.',
    staff_alert:`[URGENT HANDOFF] ${a.name||'Patient'} ${a.phone||''} wrote: "${reply.slice(0,200)}" - staff to respond now, no automated medical advice sent.` };
} else if (/^(human|staff|reception|bandah|insaan)[.! ]*$/i.test(reply) || low.includes('talk to')) {
  out = { status:'STAFF_HANDOFF',
    patient_reply:'Sure, connecting you to clinic staff. Please share your question here and they will reply.',
    staff_alert:`[HANDOFF] ${a.name||'Patient'} ${a.phone||''} asked for a person.` };
} else if (/^(1|yes|confirm|confirmed|aa raha|aa rahi|theek hai)[.! ]*$/i.test(reply)) {
  out = { status:'CONFIRMED_BY_PATIENT',
    patient_reply:`Shukriya ${a.name||''}, your appointment is confirmed. Please arrive 10 minutes early. Need to change? Reply 2 to reschedule.`,
    staff_note:'Patient confirmed ' + (a.appointment_id||'') + '.' };
} else if (/^(2|reschedule|change|time change)[.! ]*$/i.test(reply)) {
  const w = waitlistOffer(a);
  out = { status:'RESCHEDULE_REQUESTED', slot_released:true, ...w,
    patient_reply:'No problem, your old slot is released. Please send your preferred new date and time and we will book the closest open slot.',
    staff_alert:`[RESCHEDULE] ${a.name||'Patient'} ${a.phone||''} wants a new time for ${a.service||''}. ${w.staff_note}` };
} else if (/^(3|cancel|cancel kar do)[.! ]*$/i.test(reply)) {
  const w = waitlistOffer(a);
  out = { status:'CANCELLED_BY_PATIENT', slot_released:true, ...w,
    patient_reply:'Your appointment is cancelled. Whenever you are ready, message us to book again.',
    staff_alert:`[CANCELLED] ${a.appointment_id||''} ${a.service||''} slot released. ${w.staff_note}` };
} else {
  out = { status:'CLARIFY',
    patient_reply:'Please reply 1 to confirm, 2 to reschedule, 3 to cancel, or HUMAN to talk to clinic staff.',
    staff_note:'Unclear reply, clarification sent (nothing guessed): "' + reply.slice(0,120) + '"' };
}
return [{ json: { appointment_id: a.appointment_id || null, reply, ...out } }];
""".strip()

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
    webhook("Appointment Intake Webhook", "clinic-appointment", 0, 0),
    code_node("Validate + No-Show Risk", validate, 220, 0),
    node("Valid Appointment?", "n8n-nodes-base.if",
         {"conditions": {"options": {"caseSensitive": True, "leftValue": "",
           "typeValidation": "strict"},
          "conditions": [{"id": str(uuid.uuid4()), "leftValue": "={{ $json.valid }}",
            "rightValue": True, "operator": {"type": "boolean", "operation": "true",
            "singleValue": True}}], "combinator": "and"}, "options": {}}, 440, 0),
    code_node("Confirmation + Reminder Plan", confirm_plan, 660, -120),
    respond("Respond Appointment", 880, -120),
    code_node("Ask For Missing Details", ask_missing, 660, 120),
    respond("Respond Needs Details", 880, 120),
    webhook("Patient Reply Webhook", "clinic-reply", 0, 320),
    code_node("Handle Patient Reply", handle_reply, 220, 320),
    respond("Respond Reply", 440, 320),
]
def conn(src, dst, idx=0):
    return {"node": dst, "type": "main", "index": idx}
connections = {
    "Appointment Intake Webhook": {"main": [[conn("", "Validate + No-Show Risk")]]},
    "Validate + No-Show Risk": {"main": [[conn("", "Valid Appointment?")]]},
    "Valid Appointment?": {"main": [[conn("", "Confirmation + Reminder Plan")],
                                    [conn("", "Ask For Missing Details")]]},
    "Confirmation + Reminder Plan": {"main": [[conn("", "Respond Appointment")]]},
    "Ask For Missing Details": {"main": [[conn("", "Respond Needs Details")]]},
    "Patient Reply Webhook": {"main": [[conn("", "Handle Patient Reply")]]},
    "Handle Patient Reply": {"main": [[conn("", "Respond Reply")]]},
}
wf = {"name": "Clinic No-Show Recovery (Ahmer Ali)",
      "nodes": nodes, "connections": connections,
      "settings": {"executionOrder": "v1"}, "pinData": {}}
(OUT / "clinic-workflow.json").write_text(json.dumps(wf, indent=2))
print("wrote clinic-workflow.json", len(nodes), "nodes")
