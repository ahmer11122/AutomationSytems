#!/usr/bin/env python3
"""Build importable n8n workflow JSON for House Cleaning system. v1.1 2026-12-30 (hourly QA recheck fixes)."""
import json, pathlib
OUT = pathlib.Path(__file__).parent

normalize = r"""
// 1) Normalize every lead source (missed call / website form / WhatsApp / Google) into ONE shape
const b = $input.first().json.body || $input.first().json;
const rawPhone = String(b.phone || b.from || b.caller || '');
let phone = rawPhone.replace(/[^0-9+]/g, '');
if (phone.startsWith('00')) phone = '+' + phone.slice(2);
const msg = String(b.message || b.text || '').trim();
const optOut = /^(stop|unsubscribe|band karo|mat bhejo)[.! ]*$/i.test(msg); // exact STOP only: 'stop by tomorrow' is a customer, not opt-out
return [{ json: {
  lead_id: 'CLN-' + Date.now().toString(36).toUpperCase(),
  source: b.source || 'unknown',           // missed_call | form | whatsapp | google
  name: String(b.name || 'Customer').trim().slice(0, 60) || 'Customer',
  phone, phone_valid: /^\+?\d{10,15}$/.test(phone),
  message: msg, opt_out: optOut,
  bedrooms: Math.min(10, Math.max(0, parseInt(String(b.bedrooms ?? '').replace(/[^0-9]/g, ''), 10) || 0)),
  bathrooms: Math.min(8, Math.max(0, parseInt(String(b.bathrooms ?? '').replace(/[^0-9]/g, ''), 10) || 0)),
  frequency: (() => { const f = String(b.frequency || 'one_time').toLowerCase().replace(/[ -]/g, '_');
    if (['weekly','every_week','har_haftay'].includes(f)) return 'weekly';
    if (['biweekly','fortnightly','every_2_weeks','bi_weekly'].includes(f)) return 'biweekly';
    if (['monthly','every_month'].includes(f)) return 'monthly';
    return 'one_time'; })(), // whitelist: unknown frequency never inflates score or discount
  area: b.area || '', preferred_time: b.preferred_time || '',
  received_at: new Date().toISOString(),
  dedupe_key: phone + '|' + (b.source || '') + '|' + new Date().toISOString().slice(0,10)
}}];
""".strip()

classify = r"""
// 2) Intent + urgency. Rule layer first (free, instant); AI layer can be added later for free-text.
const j = $input.first().json;
const m = (j.message || '').toLowerCase();
let intent = 'quote';
if (/(reschedule|time change|kal nahi|postpone)/.test(m)) intent = 'reschedule';
else if (/(complaint|ganda|missed spot|not happy|refund|disappointed|not cleaned|not clean|dirty|poor job|bad job|unhappy|terrible|worst|never again|still dirty|not done properly)/.test(m)) intent = 'complaint';
else if (/(weekly|har haftay|regular|recurring|monthly plan)/.test(m)) intent = 'recurring';
else if (/(price|quote|rate|kitna|charge|cost)/.test(m)) intent = 'quote';
const urgent = /(today|aaj|urgent|asap|kal subah|tomorrow morning)/.test(m);
let score = 40;
if (j.source === 'missed_call') score += 25;      // they called = high intent
if (j.bedrooms > 0) score += 15;                  // gave home details
if (j.frequency !== 'one_time') score += 15;      // recurring = annual value
if (urgent) score += 5;
return [{ json: { ...j, intent, urgent, lead_score: Math.min(score, 100),
  priority: intent === 'complaint' ? 'OWNER - complaint, call now' : score >= 75 ? 'HOT - reply in 5 min' : score >= 55 ? 'WARM - reply in 1 hour' : 'NORMAL' } }];
""".strip()

quote = r"""
// 3) Instant quote estimate. AUSTRALIA market rate card (AUD), researched 2026-12-30:
// 3 bed/2 bath regular clean A$175-365/visit (HIREtrades 2026, Sydney/Melbourne/Brisbane price lists),
// fortnightly typical A$189, one-off median A$217 (Simply Maid market check, Oct 2026).
// Formula anchored to that: 3bed/2bath one-time = A$210, fortnightly = A$189. Client's own rates replace this at go-live.
const j = $input.first().json;
const RATES = { base: 70, per_bedroom: 30, per_bathroom: 25, currency: 'AUD', country: 'Australia',
  frequency_discount: { weekly: 0.15, biweekly: 0.10, monthly: 0.05, one_time: 0 } };
let estimate = null;
if (j.bedrooms > 0 && j.bathrooms > 0) {
  const subtotal = RATES.base + j.bedrooms * RATES.per_bedroom + j.bathrooms * RATES.per_bathroom;
  const disc = RATES.frequency_discount[j.frequency] ?? 0;
  estimate = { amount: Math.round(subtotal * (1 - disc)), currency: RATES.currency, country: RATES.country, rate_basis: 'Australia market average, researched 2026-12-30 (HIREtrades/Simply Maid 2026)',
    note: 'Estimate only. Final price confirmed after home details / walkthrough.' };
}
const missing = [];
if (!j.bedrooms) missing.push('bedrooms');
if (!j.bathrooms) missing.push('bathrooms');
if (!j.area) missing.push('area/address');
if (!j.preferred_time) missing.push('preferred day/time');
return [{ json: { ...j, quote_estimate: estimate, missing_details: missing } }];
""".strip()

reply = r"""
// 4) Instant reply (SMS / WhatsApp) + owner alert + follow-up plan. Stop-on-reply is enforced by CRM status.
const j = $input.first().json;
let text;
if (j.opt_out) text = 'You are unsubscribed. No more messages from us. Reply START to rejoin.';
else if (j.intent === 'reschedule') text = `Hi ${j.name}, no problem - your reschedule request is noted. The owner will confirm a new time with you shortly. Case: ${j.lead_id}`;
else if (j.intent === 'complaint') text = `Hi ${j.name}, we are sorry for the trouble. The owner has been alerted right now and will call you personally. Your case number: ${j.lead_id}`;
else if (j.quote_estimate) { const ask = j.missing_details.length ? ` To lock in your slot, just send us your ${j.missing_details.join(' and ')}.` : ' We will confirm your slot shortly.';
  text = `Hi ${j.name}, thanks for contacting us! Your ${j.bedrooms} bed / ${j.bathrooms} bath home estimate is ${j.quote_estimate.currency} ${j.quote_estimate.amount} (${j.frequency}).` + ask; }
else text = `Hi ${j.name}, thanks for getting in touch! For an instant quote, just send: how many bedrooms, how many bathrooms, your area, and which day you would like the clean. We will reply with your estimate right away.`;
const followups = (j.opt_out || j.intent === 'complaint' || j.intent === 'reschedule') ? [] : [ // no sales follow-up on a complaint/reschedule
  { day: 1, type: 'quote_check', text: 'Hi, did you get a chance to look at your cleaning quote? Any questions, just ask here.' },
  { day: 3, type: 'slot_hold',   text: 'We still have a few cleaning slots left in your area this week. Would you like us to hold one for you?' },
  { day: 7, type: 'last_check',  text: 'Last check from our side. If you would still like a clean, just reply YES and we will confirm a time.' }
];
return [{ json: { ...j, instant_reply: text, followup_plan: followups,
  owner_alert: `[${j.priority}] ${j.intent} lead ${j.lead_id} from ${j.source}, score ${j.lead_score}, phone ${j.phone}` } }];
""".strip()

completed = r"""
// Job completed -> same-day review request (no incentive, Google policy safe) + recurring offer
const b = $input.first().json.body || $input.first().json;
const name = b.name || 'Customer';
const reviewLink = String(b.google_review_link || '').trim();
const linkReady = /^https?:\/\//.test(reviewLink);
return [{ json: {
  lead_id: b.lead_id || '', phone: b.phone || '', status: 'JOB_COMPLETED',
  needs_setup: linkReady ? [] : ['google_review_link missing - review request NOT sent, placeholder never goes to a customer'],
  review_request: linkReady ? `Hi ${name}, how was your clean today? If you are happy with it, a short Google review would mean a lot to our small team: ${reviewLink}` : null,
  recurring_offer: `Hi ${name}, on a weekly or fortnightly plan you save on every visit and get the same trusted cleaner each time. Shall we send the plan details?`,
  send_after_hours: 4
}}];
""".strip()

def node(id_, name, type_, ver, pos, params):
    return {"parameters": params, "id": id_, "name": name, "type": type_, "typeVersion": ver, "position": pos}

nodes = [
 node("c1","Lead Intake Webhook","n8n-nodes-base.webhook",2,[240,300],
      {"httpMethod":"POST","path":"cleaning-lead-intake","responseMode":"responseNode","options":{}}),
 node("c2","Normalize Lead","n8n-nodes-base.code",2,[460,300],{"jsCode":normalize}),
 node("c3","Valid Phone + Not Opted Out?","n8n-nodes-base.if",2,[680,300],
      {"conditions":{"options":{"caseSensitive":False},"conditions":[
        {"leftValue":"={{ $json.phone_valid }}","rightValue":True,"operator":{"type":"boolean","operation":"true"}},
        {"leftValue":"={{ $json.opt_out }}","rightValue":False,"operator":{"type":"boolean","operation":"false"}}],
        "combinator":"and"},"options":{}}),
 node("c4","Classify Intent + Score","n8n-nodes-base.code",2,[900,220],{"jsCode":classify}),
 node("c5","Instant Quote Estimate","n8n-nodes-base.code",2,[1120,220],{"jsCode":quote}),
 node("c6","Build Reply + Follow-up Plan","n8n-nodes-base.code",2,[1340,220],{"jsCode":reply}),
 node("c7","Respond Instant Reply","n8n-nodes-base.respondToWebhook",1.1,[1560,220],
      {"respondWith":"json","responseBody":"={{ JSON.stringify($json) }}","options":{}}),
 node("c8","Log Invalid / Opt-out","n8n-nodes-base.set",3.4,[900,440],
      {"assignments":{"assignments":[{"name":"status","value":"SKIPPED_INVALID_OR_OPTOUT","type":"string"}]},"options":{}}),
 node("c12","Respond Skipped","n8n-nodes-base.respondToWebhook",1.1,[1120,440],
      {"respondWith":"json","responseBody":"={{ JSON.stringify($json) }}","options":{}}),
 node("c9","Job Completed Webhook","n8n-nodes-base.webhook",2,[240,640],
      {"httpMethod":"POST","path":"cleaning-job-completed","responseMode":"responseNode","options":{}}),
 node("c10","Review + Recurring Offer","n8n-nodes-base.code",2,[460,640],{"jsCode":completed}),
 node("c11","Respond Job Completed","n8n-nodes-base.respondToWebhook",1.1,[680,640],
      {"respondWith":"json","responseBody":"={{ JSON.stringify($json) }}","options":{}}),
]
def conn(src, dsts): return {src: {"main": [[{"node": d, "type": "main", "index": 0} for d in dsts]]}}
connections = {}
connections.update(conn("Lead Intake Webhook", ["Normalize Lead"]))
connections.update(conn("Normalize Lead", ["Valid Phone + Not Opted Out?"]))
connections["Valid Phone + Not Opted Out?"] = {"main": [
  [{"node":"Classify Intent + Score","type":"main","index":0}],
  [{"node":"Log Invalid / Opt-out","type":"main","index":0}]]}
connections.update(conn("Classify Intent + Score", ["Instant Quote Estimate"]))
connections.update(conn("Instant Quote Estimate", ["Build Reply + Follow-up Plan"]))
connections.update(conn("Build Reply + Follow-up Plan", ["Respond Instant Reply"]))
connections.update(conn("Log Invalid / Opt-out", ["Respond Skipped"]))
connections.update(conn("Job Completed Webhook", ["Review + Recurring Offer"]))
connections.update(conn("Review + Recurring Offer", ["Respond Job Completed"]))

wf = {"name": "House Cleaning Revenue Recovery - Ahmer Ali", "nodes": nodes,
      "connections": connections, "settings": {"executionOrder": "v1"}, "pinData": {}}
(OUT / "house-cleaning-workflow.json").write_text(json.dumps(wf, indent=2))
print("nodes:", len(nodes), "written:", OUT / "house-cleaning-workflow.json")
