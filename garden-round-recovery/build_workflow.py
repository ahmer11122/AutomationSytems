#!/usr/bin/env python3
"""Build importable n8n workflow JSON: Garden Round Recovery (Ahmer Ali).
Research: goals hidden_files/automation-research-gardening-2026-12-31.md
Australia rates are sourced indicative ranges (labelled in outputs), never a
fixed price list: fortnightly medium typically A$75 (range A$60-120), one-off
medium mow typically A$100 (A$65-150), small lawn A$45-100.
Sources: whatsthedamage.com.au gardener cost guide; jimsmowing.com.au garden
maintenance cost Australia; tradeheroes.com.au gardener cost (A$70-75/service).
Large/unknown jobs get NO invented price - owner quotes after photos.
Live WhatsApp sending needs the business WhatsApp Business API number +
approved templates (not claimed here). Sample customers are labelled Sample.
"""
import json, pathlib, uuid
OUT = pathlib.Path(__file__).parent

quote = r"""
// 1) Quote-request intake -> instant sourced-range quote + owner alert.
// Pain: owner on the mower misses quote calls; unanswered quote requests are a
// top complaint (Okason 81-review analysis: 10 quote requests never got a quote).
const b = $input.first().json.body || $input.first().json;
const msg = String(b.message || b.text || '').trim();
const opt_out = /^(stop|unsubscribe)[.! ]*$/i.test(msg);
let phone = String(b.phone || b.from || '').replace(/[^0-9+]/g, '');
if (phone.startsWith('0061')) phone = '+' + phone.slice(2);
else if (phone.startsWith('61') && phone.length === 11) phone = '+' + phone;
else if (phone.startsWith('0')) phone = '+61' + phone.slice(1);
const phone_valid = /^\+61[2-478]\d{8}$/.test(phone);
const name = String(b.name || 'Customer').trim().slice(0, 60) || 'Customer';
const suburb = String(b.suburb || '').trim().slice(0, 60);
const lawn_size = String(b.lawn_size || '').toLowerCase().trim();
const service = String(b.service || 'mow').toLowerCase().replace(/[\s-]+/g, '_');
const frequency = String(b.frequency || 'fortnightly').toLowerCase().replace(/[\s-]+/g, '_');
const has_photos = b.has_photos === true;
const errors = [];
if (!phone_valid) errors.push('valid Australian phone number missing');
if (!['small', 'medium', 'large'].includes(lawn_size)) errors.push('lawn size missing (small, medium or large)');
if (!suburb) errors.push('suburb missing');
if (!['mow', 'maintenance', 'cleanup', 'hedge_trim'].includes(service)) errors.push('service not in list: ' + service);
if (!['weekly', 'fortnightly', 'one_off'].includes(frequency)) errors.push('frequency not in list: ' + frequency);
// Sourced indicative AU ranges only. Large lawns: no sourced typical -> owner quote.
const RATES = {
  medium_fortnightly: { typical: 75, low: 60, high: 120, label: 'fortnightly maintenance, medium block' },
  medium_weekly:      { typical: 75, low: 60, high: 120, label: 'regular maintenance, medium block' },
  medium_one_off:     { typical: 100, low: 65, high: 150, label: 'one-off mow, medium block' },
  small_fortnightly:  { typical: null, low: 45, high: 100, label: 'regular service, small lawn' },
  small_weekly:       { typical: null, low: 45, high: 100, label: 'regular service, small lawn' },
  small_one_off:      { typical: null, low: 45, high: 100, label: 'one-off service, small lawn' },
};
const rate = RATES[lawn_size + '_' + frequency] || null;
const quote_aud = rate ? rate.typical : null;
const quote_range_aud = rate ? [rate.low, rate.high] : null;
// Owner priority score: recurring round value first, then size, photos, cleanup value.
let score = 0; const reasons = [];
if (frequency === 'fortnightly' || frequency === 'weekly') { score += 40; reasons.push('recurring round customer'); }
if (lawn_size === 'large') { score += 25; reasons.push('large block'); }
else if (lawn_size === 'medium') { score += 20; reasons.push('medium block'); }
if (service === 'cleanup') { score += 15; reasons.push('cleanup job'); }
if (has_photos) { score += 15; reasons.push('photos sent'); }
if (suburb) { score += 5; reasons.push('suburb given'); }
score = Math.min(100, score);
const priority = score >= 70 ? 'HOT' : score >= 45 ? 'WARM' : 'STANDARD';
return [{ json: {
  quote_id: 'GRD-' + Date.now().toString(36).toUpperCase(),
  source: b.source || 'whatsapp', name, phone, phone_valid, suburb,
  lawn_size, service, frequency, has_photos, opt_out,
  quote_aud, quote_range_aud, quote_label: rate ? rate.label : null,
  quote_basis: rate
    ? 'Indicative Australia range from published 2026 price guides (whatsthedamage.com.au, jimsmowing.com.au); final price confirmed after photos/visit.'
    : 'Large block: no fixed price quoted automatically; owner confirms after photos.',
  priority_score: score, priority, priority_reasons: reasons,
  valid: errors.length === 0 && !opt_out, errors,
  received_at: new Date().toISOString(),
} }];
""".strip()

quote_plan = r"""
// 2) Instant quote reply + day-before round confirmation plan for new round members.
const j = $input.first().json;
const priceLine = j.quote_aud
  ? `For a ${j.lawn_size} block on a ${j.frequency.replace('_', '-')} round, most customers pay around A$${j.quote_aud} a visit (typical range A$${j.quote_range_aud[0]}-A$${j.quote_range_aud[1]}). Final price is confirmed once we see photos of the yard.`
  : j.quote_range_aud
  ? `For a ${j.lawn_size} lawn, visits usually fall between A$${j.quote_range_aud[0]} and A$${j.quote_range_aud[1]}. Send a couple of photos and we will confirm your exact price.`
  : 'For a large block we confirm the exact price from photos, so there are no surprises later.';
const photoAsk = j.has_photos ? '' : ' Please send 2-3 photos of the front and back yard.';
return [{ json: { ...j, status: 'QUOTE_SENT',
  customer_reply: `Hi ${j.name}, thanks for getting in touch - you do not need to wait for a callback. ${priceLine}${photoAsk} Reply YES to book your first visit, or HUMAN to talk to us.`,
  owner_alert: `[${j.priority} ${j.priority_score}] New quote ${j.quote_id}: ${j.name} ${j.phone}, ${j.suburb}, ${j.lawn_size} ${j.service} ${j.frequency}${j.quote_aud ? ', around A$' + j.quote_aud + '/visit' : ', owner to price from photos'}. Reasons: ${j.priority_reasons.join(', ')}.`,
  round_confirmation_template: 'Hi {name}, your garden visit is tomorrow {date}. Reply 1 to confirm, 2 to skip this visit (your round stays booked), 3 to reschedule. Need a person? Reply HUMAN.',
} }];
""".strip()

ask_missing = r"""
const j = $input.first().json;
if (j.opt_out) return [{ json: { ...j, status: 'OPTED_OUT',
  customer_reply: 'You have been unsubscribed from garden visit messages. Reply START anytime to opt back in.' } }];
return [{ json: { ...j, status: 'NEEDS_DETAILS',
  customer_reply: 'Hi, we can quote you straight away - we just need: ' + j.errors.join('; ') +
    '. Please send your suburb, lawn size (small, medium or large) and a couple of yard photos. Need a person? Reply HUMAN.' } }];
""".strip()

round_reply = r"""
// 3) Round reply handling: confirm / skip-one-visit / reschedule / weather bump.
// Skipping one visit never cancels the recurring round. A weather/crew bump
// reaches the customer first, with the new day, before they notice a no-show.
const b = $input.first().json.body || $input.first().json;
const v = b.visit || {};
const reply = String(b.reply || b.message || b.text || '').trim();
const low = reply.toLowerCase();
const nextVisit = v.next_visit_at || null;
let out;
if (/^(stop|unsubscribe)[.! ]*$/i.test(reply)) {
  out = { status: 'OPTED_OUT', customer_reply: 'You have been unsubscribed from garden visit messages. Reply START anytime to opt back in.' };
} else if (/\b(complaint|complain|not happy|unhappy|damaged|broken|charged|never came|did not show|didn't show)\b/i.test(reply)) {
  out = { status: 'OWNER_ALERT_COMPLAINT', urgent: true,
    customer_reply: 'Sorry about that - the owner has been alerted and will contact you directly today.',
    owner_alert: `[COMPLAINT] ${v.name || 'Customer'} ${v.phone || ''} wrote: "${reply.slice(0, 200)}" - owner to call today, no automated reply beyond acknowledgement.` };
} else if (/^(human|person|call me|owner)[.! ]*$/i.test(reply) || low.includes('talk to')) {
  out = { status: 'OWNER_HANDOFF',
    customer_reply: 'Sure, the owner will contact you directly. Please share your question here.',
    owner_alert: `[HANDOFF] ${v.name || 'Customer'} ${v.phone || ''} asked for a person.` };
} else if (v.bump_offered && /^(1|yes|ok|okay|accept|fine|works)[.! ]*$/i.test(reply)) {
  out = { status: 'BUMP_ACCEPTED', visit_date: v.bump_new_date || null,
    customer_reply: `Thanks ${v.name || ''}, your visit is moved to ${v.bump_new_date || 'the new day'}. Same round, same price.`,
    owner_note: 'Customer accepted weather/crew bump to ' + (v.bump_new_date || 'new day') + '.' };
} else if (v.bump_offered && /^(2|no|alternative|another day|other day)[.! ]*$/i.test(reply)) {
  out = { status: 'BUMP_ALTERNATIVE_REQUESTED',
    customer_reply: 'No problem - tell us which day suits you this week and we will fit you in.',
    owner_alert: `[BUMP] ${v.name || 'Customer'} ${v.phone || ''} cannot do ${v.bump_new_date || 'the offered day'}; asked for an alternative day.` };
} else if (/^(1|yes|confirm|confirmed)[.! ]*$/i.test(reply)) {
  out = { status: 'VISIT_CONFIRMED',
    customer_reply: `Thanks ${v.name || ''}, your garden visit is confirmed. Please make sure gates are unlocked and pets are inside.`,
    owner_note: 'Visit confirmed ' + (v.visit_id || '') + '.' };
} else if (/^(2|skip|skip this one|not this week)[.! ]*$/i.test(reply)) {
  out = { status: 'VISIT_SKIPPED_ROUND_KEPT', round_cancelled: false, next_visit_at: nextVisit,
    customer_reply: `No worries ${v.name || ''}, we will skip this visit. Your regular round stays booked${nextVisit ? ' - next visit ' + nextVisit : ''}. No charge for the skipped visit.`,
    owner_note: 'Skipped one visit, round kept' + (nextVisit ? ', next ' + nextVisit : '') + '. No invoice for skipped visit.' };
} else if (/^(3|reschedule|change|another day)[.! ]*$/i.test(reply)) {
  out = { status: 'RESCHEDULE_REQUESTED',
    customer_reply: 'No problem - which day this week suits you better? Reply with the day and we will move this visit.',
    owner_alert: `[RESCHEDULE] ${v.name || 'Customer'} ${v.phone || ''} wants a different day for this visit.` };
} else {
  out = { status: 'CLARIFY',
    customer_reply: v.bump_offered
      ? 'Please reply 1 to accept the new day, 2 for a different day, or HUMAN to talk to the owner.'
      : 'Please reply 1 to confirm tomorrow, 2 to skip this visit, 3 to reschedule, or HUMAN to talk to the owner.',
    owner_note: 'Unclear reply, clarification sent (nothing guessed): "' + reply.slice(0, 120) + '"' };
}
return [{ json: { visit_id: v.visit_id || null, reply, ...out } }];
""".strip()

visit_complete = r"""
// 4) Visit completion + billing guard + review request.
// Invoice is allowed ONLY for a completed visit with photo proof recorded.
// This kills the "charged for a visit that never happened" dispute.
const b = $input.first().json.body || $input.first().json;
const v = b.visit || {};
const completed = b.completed === true;
const photo_proof = b.photo_proof === true;
const amount = typeof b.amount_aud === 'number' ? b.amount_aud : null;
let out;
if (!completed) {
  out = { status: 'VISIT_NOT_COMPLETED', invoice_allowed: false,
    owner_alert: `[BILLING GUARD] Visit ${v.visit_id || ''} for ${v.name || 'customer'} was not marked completed - invoice blocked. Customer is told first with a new day.`,
    customer_message: `Hi ${v.name || ''}, we could not complete your garden visit today. You have not been charged. We will message you the new day shortly - sorry for the change.` };
} else if (!photo_proof) {
  out = { status: 'COMPLETED_PHOTO_MISSING', invoice_allowed: false,
    owner_alert: `[PHOTO MISSING] Visit ${v.visit_id || ''} marked completed without photo proof - invoice held until the crew adds the after photo.`,
    customer_message: `Hi ${v.name || ''}, your garden visit is done. Thanks for being on the round.` };
} else {
  out = { status: 'VISIT_COMPLETED', invoice_allowed: true, invoice_amount_aud: amount,
    customer_message: `Hi ${v.name || ''}, your garden visit is done and the after photo is saved to your job.${amount ? ' Invoice: A$' + amount + '.' : ''} If everything looks good, a quick Google review helps us a lot. Anything not right? Reply here and the owner will fix it.`,
    review_request: true,
    owner_note: 'Visit completed with photo proof; invoice allowed' + (amount ? ' A$' + amount : '') + '; review request sent.' };
}
return [{ json: { visit_id: v.visit_id || null, completed, photo_proof, ...out } }];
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
    webhook("Quote Request Webhook", "garden-quote", 0, 0),
    code_node("Validate + Sourced Quote", quote, 220, 0),
    node("Valid Quote Request?", "n8n-nodes-base.if",
         {"conditions": {"options": {"caseSensitive": True, "leftValue": "",
           "typeValidation": "strict"},
          "conditions": [{"id": str(uuid.uuid4()), "leftValue": "={{ $json.valid }}",
            "rightValue": True, "operator": {"type": "boolean", "operation": "true",
            "singleValue": True}}], "combinator": "and"}, "options": {}}, 440, 0),
    code_node("Instant Quote Reply", quote_plan, 660, -120),
    respond("Respond Quote", 880, -120),
    code_node("Ask For Missing Details", ask_missing, 660, 120),
    respond("Respond Needs Details", 880, 120),
    webhook("Round Reply Webhook", "garden-round-reply", 0, 320),
    code_node("Handle Round Reply", round_reply, 220, 320),
    respond("Respond Round Reply", 440, 320),
    webhook("Visit Complete Webhook", "garden-visit-complete", 0, 560),
    code_node("Billing Guard + Review", visit_complete, 220, 560),
    respond("Respond Visit", 440, 560),
]
def conn(dst):
    return {"node": dst, "type": "main", "index": 0}
connections = {
    "Quote Request Webhook": {"main": [[conn("Validate + Sourced Quote")]]},
    "Validate + Sourced Quote": {"main": [[conn("Valid Quote Request?")]]},
    "Valid Quote Request?": {"main": [[conn("Instant Quote Reply")],
                                       [conn("Ask For Missing Details")]]},
    "Instant Quote Reply": {"main": [[conn("Respond Quote")]]},
    "Ask For Missing Details": {"main": [[conn("Respond Needs Details")]]},
    "Round Reply Webhook": {"main": [[conn("Handle Round Reply")]]},
    "Handle Round Reply": {"main": [[conn("Respond Round Reply")]]},
    "Visit Complete Webhook": {"main": [[conn("Billing Guard + Review")]]},
    "Billing Guard + Review": {"main": [[conn("Respond Visit")]]},
}
wf = {"name": "Garden Round Recovery (Ahmer Ali)",
      "nodes": nodes, "connections": connections,
      "settings": {"executionOrder": "v1"}, "pinData": {}}
(OUT / "garden-workflow.json").write_text(json.dumps(wf, indent=2))
print("wrote garden-workflow.json", len(nodes), "nodes")
