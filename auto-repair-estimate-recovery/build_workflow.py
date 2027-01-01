#!/usr/bin/env python3
"""Build importable n8n workflow JSON: Auto Repair Estimate Recovery (Ahmer Ali).
Research: goals hidden_files/automation-research-auto-repair-2027-01-01.md
Pain: 71% of surveyed shops report approval delays, 85% customers not answering
(MOTOR 2026); digital estimates approve in a median 6 minutes vs 22-23 hours by
phone (Kimoby, 16.8M repair orders); half of ~700 shops see customers declining
or delaying work (OEC 2025 via MOTOR).
Prices are NEVER invented here: every line price comes from the shop. A line
with no price blocks sending and creates an owner task. Sample/seed prices in
tests use sourced US medians (ARI 2026 invoice data) and are labelled Sample.
Live WhatsApp/SMS sending needs the business messaging API number + approved
templates (not claimed here).
"""
import json, pathlib, uuid
OUT = pathlib.Path(__file__).parent

estimate = r"""
// 1) Estimate intake -> tiered digital estimate message + owner alert.
// Shop sends line items with ITS prices and tier (safety / soon / watch).
// No price is invented: a missing price blocks sending, owner task created.
const b = $input.first().json.body || $input.first().json;
const msg = String(b.message || b.text || '').trim();
const opt_out = /^(stop|unsubscribe)[.! ]*$/i.test(msg);
let phone = String(b.phone || b.from || '').replace(/[^0-9+]/g, '');
if (phone.startsWith('+1')) phone = phone.slice(2);
else if (phone.startsWith('1') && phone.length === 11) phone = phone.slice(1);
const phone_valid = /^[2-9]\d{9}$/.test(phone);
if (phone_valid) phone = '+1' + phone;
const name = String(b.name || 'Customer').trim().slice(0, 60) || 'Customer';
const vehicle = String(b.vehicle || '').trim().slice(0, 80);
const photo_evidence = b.photo_evidence === true;
const raw_items = Array.isArray(b.items) ? b.items : [];
const errors = [];
if (!phone_valid) errors.push('valid US phone number missing');
if (!vehicle) errors.push('vehicle missing');
if (!raw_items.length) errors.push('at least one estimate line needed');
const items = raw_items.map((it, i) => ({
  name: String((it && it.name) || ('Item ' + (i + 1))).trim().slice(0, 80),
  tier: ['safety', 'soon', 'watch'].includes(String(it && it.tier).toLowerCase())
    ? String(it.tier).toLowerCase() : null,
  price_usd: (it && typeof it.price_usd === 'number' && it.price_usd > 0) ? it.price_usd : null,
}));
items.forEach(it => {
  if (!it.tier) errors.push('tier missing (safety, soon or watch) for: ' + it.name);
  if (it.price_usd === null) errors.push('shop price missing for: ' + it.name);
});
const sum = tier => items.filter(i => i.tier === tier)
  .reduce((a, i) => a + (i.price_usd || 0), 0);
const safety_total = sum('safety'), soon_total = sum('soon'), watch_total = sum('watch');
const total = safety_total + soon_total + watch_total;
const safety_count = items.filter(i => i.tier === 'safety').length;
// Owner priority: safety work waiting + value + photo evidence attached.
let score = 0; const reasons = [];
if (safety_count) { score += 35; reasons.push(safety_count + ' safety item(s) waiting'); }
if (total >= 750) { score += 30; reasons.push('estimate $' + total); }
else if (total >= 350) { score += 20; reasons.push('estimate $' + total); }
else if (total > 0) { score += 10; reasons.push('estimate $' + total); }
if (photo_evidence) { score += 20; reasons.push('photo evidence attached'); }
if (vehicle) { score += 5; reasons.push('vehicle given'); }
score = Math.min(100, score);
const priority = score >= 70 ? 'HOT' : score >= 45 ? 'WARM' : 'STANDARD';
return [{ json: {
  estimate_id: 'EST-' + Date.now().toString(36).toUpperCase(),
  source: b.source || 'shop', name, phone, phone_valid, vehicle, photo_evidence,
  items, safety_total, soon_total, watch_total, total_usd: total, safety_count,
  opt_out, priority_score: score, priority, priority_reasons: reasons,
  valid: errors.length === 0 && !opt_out, errors,
  received_at: new Date().toISOString(),
} }];
""".strip()

estimate_plan = r"""
// 2) Tiered estimate message: proof first, fix-today vs can-wait, every price
// in writing, one-tap reply options. Work does not start before approval.
const j = $input.first().json;
const line = i => `- ${i.name}: $${i.price_usd}`;
const block = (tier, label) => {
  const rows = j.items.filter(i => i.tier === tier);
  return rows.length ? label + '\n' + rows.map(line).join('\n') : '';
};
const parts = [
  block('safety', 'Fix today (safety):'),
  block('soon', 'Fix soon:'),
  block('watch', 'Watch for now:'),
].filter(Boolean).join('\n');
const photoLine = j.photo_evidence
  ? ' We have attached photos of the worn parts so you can see exactly what we found.'
  : '';
const safetyOnly = j.safety_count && (j.soon_total || j.watch_total)
  ? ` Reply 2 to approve only the safety work ($${j.safety_total}) and leave the rest for later.`
  : '';
return [{ json: { ...j, status: 'ESTIMATE_SENT', work_may_start: false,
  customer_reply: `Hi ${j.name}, your ${j.vehicle} inspection is done.${photoLine}\n${parts}\nTotal if we do everything: $${j.total_usd} (parts and labor, before tax). Nothing starts until you approve. Reply 1 to approve all ($${j.total_usd}).${safetyOnly} Reply 3 if not now, or HUMAN to talk to us.`,
  owner_alert: `[${j.priority} ${j.priority_score}] Estimate ${j.estimate_id} sent: ${j.name} ${j.phone}, ${j.vehicle}, total $${j.total_usd} (safety $${j.safety_total}). Reasons: ${j.priority_reasons.join(', ')}. Waiting on customer approval - bay held until reply or advisor call.`,
} }];
""".strip()

ask_missing = r"""
const j = $input.first().json;
if (j.opt_out) return [{ json: { ...j, status: 'OPTED_OUT',
  customer_reply: 'You have been unsubscribed from service messages. Reply START anytime to opt back in.' } }];
return [{ json: { ...j, status: 'NEEDS_DETAILS', work_may_start: false,
  owner_alert: `[ESTIMATE HELD] ${j.estimate_id} not sent: ${j.errors.join('; ')}. Fix and resend - no price was guessed.`,
  customer_reply: 'Hi, we are finishing your estimate and will send it shortly with every price in writing. Need a person? Reply HUMAN.' } }];
""".strip()

approval_reply = r"""
// 3) Approval reply: 1 all / 2 safety only / 3 not now. Deferred work gets a
// dated follow-up plan (14-day photo text, 42-day final). Declined SAFETY work
// gets an advisor-call task sooner. Nothing is guessed from an unclear reply.
const b = $input.first().json.body || $input.first().json;
const e = b.estimate || {};
const reply = String(b.reply || b.message || b.text || '').trim();
const items = Array.isArray(e.items) ? e.items : [];
const sum = list => list.reduce((a, i) => a + (i.price_usd || 0), 0);
const safety = items.filter(i => i.tier === 'safety');
const rest = items.filter(i => i.tier !== 'safety');
const followup_plan = deferred => deferred.length ? [
  { step: 'photo_text', after_days: 14,
    note: 'Text naming the exact deferred item(s) with the technician photo and a time offer; easy no.' },
  { step: 'final_call', after_days: 42,
    note: 'Advisor call naming the exact item(s); stop after this if declined again.' },
] : [];
let out;
if (/^(stop|unsubscribe)[.! ]*$/i.test(reply)) {
  out = { status: 'OPTED_OUT', work_may_start: false,
    customer_reply: 'You have been unsubscribed from service messages. Reply START anytime to opt back in.' };
} else if (/\b(complaint|complain|not happy|unhappy|ripped off|overcharged|damaged|scratched|never approved)\b/i.test(reply)) {
  out = { status: 'OWNER_ALERT_COMPLAINT', urgent: true, work_may_start: false,
    customer_reply: 'Sorry about that - the owner has been alerted and will contact you directly today. No work will start without your approval.',
    owner_alert: `[COMPLAINT] ${e.name || 'Customer'} ${e.phone || ''} wrote: "${reply.slice(0, 200)}" - owner to call today.` };
} else if (/^(human|person|call me|owner|advisor)[.! ]*$/i.test(reply) || reply.toLowerCase().includes('talk to')) {
  out = { status: 'OWNER_HANDOFF', work_may_start: false,
    customer_reply: 'Sure, a service advisor will contact you directly. Please share your question here.',
    owner_alert: `[HANDOFF] ${e.name || 'Customer'} ${e.phone || ''} asked for a person about estimate ${e.estimate_id || ''}.` };
} else if (/^(1|approve all|approve|yes|approved|go ahead)[.! ]*$/i.test(reply)) {
  out = { status: 'APPROVED_ALL', work_may_start: true,
    approved_items: items, approved_total_usd: sum(items), deferred_items: [],
    customer_reply: `Thanks ${e.name || ''}, approved: $${sum(items)} total (before tax). We are starting now and will message you when your ${e.vehicle || 'car'} is ready. The final bill will not go above the approved total without asking you first.`,
    owner_note: `Estimate ${e.estimate_id || ''} approved in full $${sum(items)}; work may start.` };
} else if (/^(2|safety only|just the safety|only safety)[.! ]*$/i.test(reply) && safety.length && rest.length) {
  out = { status: 'APPROVED_SAFETY_ONLY', work_may_start: true,
    approved_items: safety, approved_total_usd: sum(safety),
    deferred_items: rest, deferred_total_usd: sum(rest),
    followup_plan: followup_plan(rest),
    customer_reply: `Thanks ${e.name || ''}, approved: safety work only, $${sum(safety)} (before tax). We are starting now. The rest ($${sum(rest)}) is noted on your file - we will check in later, no pressure.`,
    owner_note: `Estimate ${e.estimate_id || ''} safety-only approved $${sum(safety)}; deferred $${sum(rest)} with 14/42-day follow-up plan.` };
} else if (/^(3|not now|no|decline|declined|later)[.! ]*$/i.test(reply)) {
  const safety_declined = safety.length > 0;
  out = { status: 'DECLINED', work_may_start: false,
    approved_items: [], approved_total_usd: 0,
    deferred_items: items, deferred_total_usd: sum(items),
    followup_plan: followup_plan(items),
    advisor_call_task: safety_declined
      ? 'Safety item(s) declined: advisor to call within 3 days, explain the risk plainly, offer a time. Do not pressure.'
      : null,
    customer_reply: `No problem ${e.name || ''}, nothing will be done and there is no charge for the estimate. The findings stay on your file with the photos, so whenever you are ready the price in writing still stands. Reply HUMAN anytime.`,
    owner_alert: `[DECLINED] Estimate ${e.estimate_id || ''} $${sum(items)} declined${safety_declined ? ' INCLUDING SAFETY ITEMS - advisor call within 3 days' : ''}. 14/42-day follow-up plan set.` };
} else {
  out = { status: 'CLARIFY', work_may_start: false,
    customer_reply: 'Just to be sure nothing starts without your say-so: reply 1 to approve all, 2 for safety work only, 3 if not now, or HUMAN to talk to an advisor.',
    owner_note: 'Unclear approval reply, clarification sent (nothing guessed): "' + reply.slice(0, 120) + '"' };
}
return [{ json: { estimate_id: e.estimate_id || null, reply, ...out } }];
""".strip()

followup = r"""
// 4) Declined-work follow-up, fired by schedule with the deferred record.
// Suppressed if already booked, opted out, or that step already sent.
const b = $input.first().json.body || $input.first().json;
const d = b.deferred || {};
const step = String(b.step || '').trim();
const items = Array.isArray(d.deferred_items) ? d.deferred_items : [];
const names = items.map(i => i.name).join(', ');
const total = items.reduce((a, i) => a + (i.price_usd || 0), 0);
let out;
if (d.opted_out === true) {
  out = { status: 'FOLLOWUP_SUPPRESSED', reason: 'customer opted out' };
} else if (d.booked === true) {
  out = { status: 'FOLLOWUP_SUPPRESSED', reason: 'deferred work already booked' };
} else if (Array.isArray(d.followups_sent) && d.followups_sent.includes(step)) {
  out = { status: 'FOLLOWUP_SUPPRESSED', reason: 'step already sent: ' + step };
} else if (!items.length) {
  out = { status: 'FOLLOWUP_SUPPRESSED', reason: 'no deferred items on record' };
} else if (step === 'photo_text') {
  out = { status: 'FOLLOWUP_SENT', step,
    customer_message: `Hi ${d.name || ''}, checking in on your ${d.vehicle || 'car'}: ${names} ($${total} in writing from your estimate, photos attached). We have openings this week if you want it done - reply YES for a time, or NO and we will leave it.`,
    owner_note: '14-day declined-work photo text sent for: ' + names };
} else if (step === 'final_call') {
  out = { status: 'FOLLOWUP_TASK', step,
    owner_alert: `[FINAL FOLLOW-UP] Call ${d.name || 'customer'} ${d.phone || ''} about deferred ${names} ($${total}). Name the exact item, offer a time, easy no. If declined again, stop follow-ups.`,
    customer_message: null };
} else {
  out = { status: 'FOLLOWUP_SUPPRESSED', reason: 'unknown step: ' + step };
}
return [{ json: { estimate_id: d.estimate_id || null, ...out } }];
""".strip()

job_complete = r"""
// 5) Job complete + billing guard. Invoice allowed ONLY up to the approved
// total; unapproved extra work blocks the invoice and alerts the owner.
// Ready-for-pickup message, review request, next-service reminder date.
const b = $input.first().json.body || $input.first().json;
const e = b.estimate || {};
const approved_total = typeof b.approved_total_usd === 'number' ? b.approved_total_usd : null;
const final_total = typeof b.final_total_usd === 'number' ? b.final_total_usd : null;
const completed = b.completed === true;
const months = typeof b.next_service_months === 'number' && b.next_service_months > 0
  ? b.next_service_months : null;
let reminder = null;
if (months) {
  const d = new Date(); d.setMonth(d.getMonth() + months);
  reminder = d.toISOString().slice(0, 10);
}
let out;
if (!completed) {
  out = { status: 'JOB_NOT_COMPLETED', invoice_allowed: false,
    owner_alert: `[BILLING GUARD] Job ${e.estimate_id || ''} not marked completed - invoice blocked, no pickup message sent.` };
} else if (approved_total === null || final_total === null) {
  out = { status: 'TOTALS_MISSING', invoice_allowed: false,
    owner_alert: `[BILLING GUARD] Job ${e.estimate_id || ''} missing approved or final total - invoice held until both are recorded.` };
} else if (final_total > approved_total) {
  out = { status: 'UNAPPROVED_EXTRA_BLOCKED', invoice_allowed: false,
    approved_total_usd: approved_total, final_total_usd: final_total,
    over_by_usd: final_total - approved_total,
    owner_alert: `[BILLING GUARD] Final $${final_total} is $${final_total - approved_total} above approved $${approved_total} on ${e.estimate_id || ''}. Invoice blocked: get customer approval for the extra work in writing, or remove it. Customer has NOT been billed the extra.`,
    customer_message: `Hi ${e.name || ''}, your ${e.vehicle || 'car'} is ready. Your approved total was $${approved_total}; anything beyond that needs your approval first, so please talk to us at pickup before paying anything extra.` };
} else {
  out = { status: 'READY_FOR_PICKUP', invoice_allowed: true,
    invoice_amount_usd: final_total, approved_total_usd: approved_total,
    next_service_reminder: reminder, review_request: true,
    customer_message: `Hi ${e.name || ''}, your ${e.vehicle || 'car'} is ready for pickup. Total: $${final_total} (before tax), exactly as approved.${reminder ? ' We will remind you when the next service is due around ' + reminder + '.' : ''} If everything feels right, a quick Google review helps us a lot. Anything not right? Reply here and the owner will fix it.`,
    owner_note: `Job ${e.estimate_id || ''} completed, invoice $${final_total} within approved $${approved_total}; pickup + review sent${reminder ? '; next-service reminder ' + reminder : ''}.` };
}
return [{ json: { estimate_id: e.estimate_id || null, completed, ...out } }];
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
    webhook("Estimate Webhook", "auto-estimate", 0, 0),
    code_node("Validate + Tier Estimate", estimate, 220, 0),
    node("Valid Estimate?", "n8n-nodes-base.if",
         {"conditions": {"options": {"caseSensitive": True, "leftValue": "",
           "typeValidation": "strict"},
          "conditions": [{"id": str(uuid.uuid4()), "leftValue": "={{ $json.valid }}",
            "rightValue": True, "operator": {"type": "boolean", "operation": "true",
            "singleValue": True}}], "combinator": "and"}, "options": {}}, 440, 0),
    code_node("Send Tiered Estimate", estimate_plan, 660, -120),
    respond("Respond Estimate", 880, -120),
    code_node("Hold Estimate", ask_missing, 660, 120),
    respond("Respond Held", 880, 120),
    webhook("Approval Reply Webhook", "auto-approval-reply", 0, 320),
    code_node("Handle Approval Reply", approval_reply, 220, 320),
    respond("Respond Approval", 440, 320),
    webhook("Follow-up Webhook", "auto-followup", 0, 560),
    code_node("Declined Follow-up", followup, 220, 560),
    respond("Respond Follow-up", 440, 560),
    webhook("Job Complete Webhook", "auto-job-complete", 0, 800),
    code_node("Billing Guard + Pickup", job_complete, 220, 800),
    respond("Respond Job", 440, 800),
]
def conn(dst):
    return {"node": dst, "type": "main", "index": 0}
connections = {
    "Estimate Webhook": {"main": [[conn("Validate + Tier Estimate")]]},
    "Validate + Tier Estimate": {"main": [[conn("Valid Estimate?")]]},
    "Valid Estimate?": {"main": [[conn("Send Tiered Estimate")],
                                 [conn("Hold Estimate")]]},
    "Send Tiered Estimate": {"main": [[conn("Respond Estimate")]]},
    "Hold Estimate": {"main": [[conn("Respond Held")]]},
    "Approval Reply Webhook": {"main": [[conn("Handle Approval Reply")]]},
    "Handle Approval Reply": {"main": [[conn("Respond Approval")]]},
    "Follow-up Webhook": {"main": [[conn("Declined Follow-up")]]},
    "Declined Follow-up": {"main": [[conn("Respond Follow-up")]]},
    "Job Complete Webhook": {"main": [[conn("Billing Guard + Pickup")]]},
    "Billing Guard + Pickup": {"main": [[conn("Respond Job")]]},
}
wf = {"name": "Auto Repair Estimate Recovery (Ahmer Ali)",
      "nodes": nodes, "connections": connections,
      "settings": {"executionOrder": "v1"}, "pinData": {}}
(OUT / "auto-repair-workflow.json").write_text(json.dumps(wf, indent=2))
print("wrote auto-repair-workflow.json", len(nodes), "nodes")
