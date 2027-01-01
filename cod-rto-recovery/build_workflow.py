#!/usr/bin/env python3
"""Build importable n8n workflow JSON: COD RTO Recovery (Pakistan Shopify/WooCommerce).

Research: goals hidden_files/automation-research-cod-rto-2026-12-31.md
Core idea: a COD order is not a sale until the customer confirms it.
Nothing is packed or handed to a courier before confirmation, so fake,
prank and impulse orders die in chat instead of on the road.
Live WhatsApp sending needs the store's WhatsApp Business API number +
approved utility templates; courier booking needs the store's courier
account/API. Neither is claimed here. No prices or fees are invented;
order totals come from the store's own order payload.
"""
import json, pathlib, uuid
OUT = pathlib.Path(__file__).parent

validate = r"""
// 1) Order intake -> validate + RTO risk score.
// Evidence: unconfirmed orders are the largest fixable RTO driver; repeat
// refusers, incomplete addresses and burst/fake patterns concentrate loss.
const b = $input.first().json.body || $input.first().json;
const msg = String(b.message || b.text || '').trim();
const opt_out = /^(stop|unsubscribe|band karo|mat bhejo)[.! ]*$/i.test(msg);
let phone = String(b.phone || b.from || '').replace(/[^0-9+]/g, '');
if (phone.startsWith('00')) phone = '+' + phone.slice(2);
else if (phone.startsWith('0')) phone = '+92' + phone.slice(1);
else if (phone.startsWith('92')) phone = '+' + phone;
const phone_valid = /^\+92\d{10}$/.test(phone);
const name = String(b.name || 'Customer').trim().slice(0, 60) || 'Customer';
const order_id = String(b.order_id || ('ORD-' + Date.now().toString(36).toUpperCase()));
const items = Array.isArray(b.items) ? b.items : [];
const item_count = items.reduce((s, i) => s + Math.max(1, parseInt(i && i.qty, 10) || 1), 0);
const total_pkr = Number(b.total_pkr);
const payment = String(b.payment || 'cod').toLowerCase();
const address = String(b.address || '').trim();
const city = String(b.city || '').trim();
const errors = [];
if (!phone_valid) errors.push('valid Pakistan mobile number missing');
if (!items.length) errors.push('order items missing');
if (!isFinite(total_pkr) || total_pkr <= 0) errors.push('order total missing');
if (address.length < 15) errors.push('delivery address too short/incomplete');
if (!city) errors.push('city missing');
const past_refusals = Math.max(0, parseInt(b.past_refusals ?? 0, 10) || 0);
const past_delivered = Math.max(0, parseInt(b.past_delivered ?? 0, 10) || 0);
const orders_last_2h_same_phone = Math.max(0, parseInt(b.orders_last_2h_same_phone ?? 0, 10) || 0);
const avg_order_value_pkr = Number(b.avg_order_value_pkr) || null;
let risk = 0; const risk_reasons = [];
if (past_refusals >= 2) { risk += 45; risk_reasons.push(past_refusals + ' past refused deliveries'); }
else if (past_refusals === 1) { risk += 25; risk_reasons.push('1 past refused delivery'); }
if (address.length < 25) { risk += 20; risk_reasons.push('short/incomplete address'); }
if (!/\d/.test(address)) { risk += 10; risk_reasons.push('address has no house/street number'); }
if (orders_last_2h_same_phone >= 3) { risk += 25; risk_reasons.push(orders_last_2h_same_phone + ' orders from this number in 2 hours'); }
if (avg_order_value_pkr && isFinite(total_pkr) && total_pkr >= avg_order_value_pkr * 2) {
  risk += 15; risk_reasons.push('order value at least 2x store average');
}
if (past_delivered >= 2 && past_refusals === 0) { risk -= 20; risk_reasons.push(past_delivered + ' past delivered orders'); }
risk = Math.max(0, Math.min(100, risk));
const risk_level = risk >= 50 ? 'HIGH' : risk >= 25 ? 'MEDIUM' : 'LOW';
return [{ json: {
  order_id, source: b.source || 'shopify', name, phone, phone_valid,
  items, item_count, total_pkr: isFinite(total_pkr) ? total_pkr : null,
  payment, address, city, past_refusals, past_delivered,
  orders_last_2h_same_phone, opt_out,
  risk_score: risk, risk_level, risk_reasons,
  valid: errors.length === 0 && !opt_out, errors,
  received_at: new Date().toISOString(),
}}];
""".strip()

confirm_plan = r"""
// 2) Confirmation plan. Dispatch gate: parcel is packed/shipped ONLY after
// the customer confirms. Follow-ups at T+2h and before the dispatch cut-off;
// still silent after that -> staff call list, never auto-shipped.
const j = $input.first().json;
const itemsText = j.items.map(i => (i.qty || 1) + ' x ' + (i.title || 'item')).join(', ');
const base = `Assalamualaikum ${j.name}, your order ${j.order_id} (${itemsText}) total PKR ${j.total_pkr} cash on delivery. Deliver to: ${j.address}, ${j.city}.`;
const messages = [
  { type: 'confirm_now', send_after_minutes: 0, dedup_key: j.order_id + ':confirm',
    text: base + ' Reply 1 to confirm, 2 to cancel, 3 to fix the address. We dispatch only confirmed orders.' },
  { type: 'confirm_reminder_2h', send_after_minutes: 120, dedup_key: j.order_id + ':confirm2h',
    text: `Assalamualaikum ${j.name}, your order ${j.order_id} (PKR ${j.total_pkr} COD) is held until you confirm. Reply 1 to confirm, 2 to cancel, 3 to fix the address.` },
];
const status = j.payment !== 'cod' ? 'PREPAID_RELEASED'
  : j.risk_level === 'HIGH' ? 'HELD_HIGH_RISK_CONFIRM_AND_CALL'
  : 'HELD_AWAITING_CONFIRMATION';
return [{ json: { ...j, status,
  dispatch_allowed: j.payment !== 'cod',
  confirmation_messages: j.payment === 'cod' ? messages : [],
  staff_alert: j.risk_level === 'HIGH'
    ? `[HIGH RTO RISK ${j.risk_score}] ${j.order_id} PKR ${j.total_pkr} ${j.name} ${j.phone} ${j.city}. Reasons: ${j.risk_reasons.join(', ')}. Do not pack until confirmed; call if no reply in 2 hours.`
    : `[NEW COD ORDER] ${j.order_id} PKR ${j.total_pkr} ${j.city} - risk ${j.risk_level} ${j.risk_score}, confirmation sent, dispatch held.`,
} }];
""".strip()

ask_missing = r"""
const j = $input.first().json;
if (j.opt_out) return [{ json: { ...j, status: 'OPTED_OUT', dispatch_allowed: false,
  customer_reply: 'You have been unsubscribed from order messages. Reply START anytime to opt back in.' } }];
return [{ json: { ...j, status: 'NEEDS_DETAILS', dispatch_allowed: false,
  customer_reply: 'Assalamualaikum, we could not process your order yet: ' + j.errors.join('; ') +
    '. Please send your full address with house/street number, area and city, and a mobile number that stays on. Need a person? Reply HUMAN.',
  staff_alert: `[INCOMPLETE ORDER] ${j.order_id} held before packing: ${j.errors.join('; ')}.` } }];
""".strip()

handle_reply = r"""
// 3) Customer reply. Confirm releases dispatch; cancel stops the order
// before any courier cost exists; address fix re-opens confirmation.
const b = $input.first().json.body || $input.first().json;
const o = b.order || {};
const reply = String(b.reply || b.message || b.text || '').trim();
let out;
if (/^(stop|unsubscribe|band karo|mat bhejo)[.! ]*$/i.test(reply)) {
  out = { status: 'OPTED_OUT', dispatch_allowed: false,
    customer_reply: 'You have been unsubscribed from order messages. Reply START anytime to opt back in.' };
} else if (/^(human|staff|agent|bandah|insaan)[.! ]*$/i.test(reply) || /talk to/i.test(reply)) {
  out = { status: 'STAFF_HANDOFF', dispatch_allowed: false,
    customer_reply: 'Sure, connecting you to our team. Please share your question here and they will reply.',
    staff_alert: `[HANDOFF] ${o.name || 'Customer'} ${o.phone || ''} order ${o.order_id || ''} asked for a person.` };
} else if (/^(1|yes|confirm|confirmed|theek hai|bhej dein|bhej den)[.! ]*$/i.test(reply)) {
  out = { status: 'CONFIRMED_RELEASED_TO_DISPATCH', dispatch_allowed: true,
    customer_reply: `Shukriya ${o.name || ''}, order ${o.order_id || ''} is confirmed and going to dispatch. Please keep PKR ${o.total_pkr || ''} ready and your phone on when the rider comes.`,
    staff_note: 'Confirmed by customer, release to packing/courier booking: ' + (o.order_id || '') + '.' };
} else if (/^(2|cancel|cancel kar do|nahi chahiye)[.! ]*$/i.test(reply)) {
  out = { status: 'CANCELLED_BEFORE_DISPATCH', dispatch_allowed: false, restock: true,
    customer_reply: 'No problem, your order is cancelled before dispatch. Whenever you are ready, order again.',
    staff_note: 'Cancelled in chat before dispatch, no courier cost spent: ' + (o.order_id || '') + '. Restock items.' };
} else if (/^(3|address|address change|ghalat address)[.! ]*$/i.test(reply)) {
  out = { status: 'ADDRESS_FIX_REQUESTED', dispatch_allowed: false,
    customer_reply: 'Please send the correct full address: house number, street, area/block, nearest landmark and city. We will confirm the order again on the new address before dispatch.',
    staff_note: 'Address fix requested, dispatch stays held: ' + (o.order_id || '') + '.' };
} else if (reply.length >= 25 && /\d/.test(reply)) {
  out = { status: 'ADDRESS_UPDATED_RECONFIRM', dispatch_allowed: false,
    new_address: reply.slice(0, 300),
    customer_reply: `Address updated to: ${reply.slice(0, 300)}. Reply 1 to confirm order ${o.order_id || ''} (PKR ${o.total_pkr || ''} COD) on this address, or 2 to cancel.`,
    staff_note: 'New address received, waiting re-confirmation: ' + (o.order_id || '') + '.' };
} else {
  out = { status: 'CLARIFY', dispatch_allowed: false,
    customer_reply: 'Please reply 1 to confirm your order, 2 to cancel, 3 to fix the address, or HUMAN to talk to our team.',
    staff_note: 'Unclear reply, clarification sent (nothing guessed): "' + reply.slice(0, 120) + '"' };
}
return [{ json: { order_id: o.order_id || null, reply, ...out } }];
""".strip()

handle_courier = r"""
// 4) Courier events. A failed attempt is recovered in chat the same day
// (retry / new address / cancel) instead of silently becoming an RTO.
// Delivered closes the loop with a review request; returned parcels feed
// the refusal history that powers the risk score on the next order.
const b = $input.first().json.body || $input.first().json;
const o = b.order || {};
const event = String(b.event || '').toLowerCase();
const attempt = Math.max(1, parseInt(b.attempt ?? 1, 10) || 1);
let out;
if (event === 'out_for_delivery') {
  out = { status: 'OUT_FOR_DELIVERY',
    customer_reply: `Assalamualaikum ${o.name || ''}, your order ${o.order_id || ''} is out for delivery today. Please keep PKR ${o.total_pkr || ''} ready and your phone on.` };
} else if (event === 'failed_attempt' && attempt < 2) {
  out = { status: 'NDR_RECOVERY_SENT',
    customer_reply: `Assalamualaikum ${o.name || ''}, the rider could not deliver order ${o.order_id || ''} today. Reply 1 for delivery tomorrow, 2 to give a better address/landmark, or 3 to cancel.`,
    staff_note: 'First failed attempt, recovery message sent same day: ' + (o.order_id || '') + '.' };
} else if (event === 'failed_attempt') {
  out = { status: 'STAFF_CALL_BEFORE_RTO',
    customer_reply: `Assalamualaikum ${o.name || ''}, delivery of order ${o.order_id || ''} failed again. Our team will call you to fix a time, or reply HUMAN here.`,
    staff_alert: `[CALL BEFORE RTO] ${o.order_id || ''} ${o.name || ''} ${o.phone || ''} failed ${attempt} attempts. Call now; parcel returns to origin if this attempt window closes.` };
} else if (event === 'delivered') {
  out = { status: 'DELIVERED', record_delivered: true,
    customer_reply: `Shukriya ${o.name || ''}, order ${o.order_id || ''} delivered. If anything is wrong, reply HUMAN and our team will fix it. A short review helps us a lot.` };
} else if (event === 'returned_rto') {
  out = { status: 'RETURNED_RTO', record_refusal: true, restock: true,
    staff_alert: `[RTO] ${o.order_id || ''} returned undelivered. Restock after QC, add refusal to ${o.phone || 'customer'} history so the next order is risk-scored.` };
} else {
  out = { status: 'UNKNOWN_EVENT',
    staff_note: 'Courier event not recognised, nothing sent: "' + event.slice(0, 60) + '"' };
}
return [{ json: { order_id: o.order_id || null, event, attempt, ...out } }];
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
    webhook("Order Intake Webhook", "cod-order", 0, 0),
    code_node("Validate + RTO Risk", validate, 220, 0),
    node("Valid Order?", "n8n-nodes-base.if",
         {"conditions": {"options": {"caseSensitive": True, "leftValue": "",
           "typeValidation": "strict"},
          "conditions": [{"id": str(uuid.uuid4()), "leftValue": "={{ $json.valid }}",
            "rightValue": True, "operator": {"type": "boolean", "operation": "true",
            "singleValue": True}}], "combinator": "and"}, "options": {}}, 440, 0),
    code_node("Confirmation Plan + Dispatch Gate", confirm_plan, 660, -120),
    respond("Respond Order", 880, -120),
    code_node("Ask For Missing Details", ask_missing, 660, 120),
    respond("Respond Needs Details", 880, 120),
    webhook("Customer Reply Webhook", "cod-reply", 0, 320),
    code_node("Handle Customer Reply", handle_reply, 220, 320),
    respond("Respond Reply", 440, 320),
    webhook("Courier Event Webhook", "cod-courier", 0, 560),
    code_node("Handle Courier Event", handle_courier, 220, 560),
    respond("Respond Courier", 440, 560),
]
def conn(dst):
    return {"node": dst, "type": "main", "index": 0}
connections = {
    "Order Intake Webhook": {"main": [[conn("Validate + RTO Risk")]]},
    "Validate + RTO Risk": {"main": [[conn("Valid Order?")]]},
    "Valid Order?": {"main": [[conn("Confirmation Plan + Dispatch Gate")],
                              [conn("Ask For Missing Details")]]},
    "Confirmation Plan + Dispatch Gate": {"main": [[conn("Respond Order")]]},
    "Ask For Missing Details": {"main": [[conn("Respond Needs Details")]]},
    "Customer Reply Webhook": {"main": [[conn("Handle Customer Reply")]]},
    "Handle Customer Reply": {"main": [[conn("Respond Reply")]]},
    "Courier Event Webhook": {"main": [[conn("Handle Courier Event")]]},
    "Handle Courier Event": {"main": [[conn("Respond Courier")]]},
}
wf = {"name": "COD RTO Recovery (Ahmer Ali)", "active": True,
      "nodes": nodes, "connections": connections,
      "settings": {"executionOrder": "v1"}, "pinData": {}}
(OUT / "cod-rto-workflow.json").write_text(json.dumps(wf, indent=2))
print("wrote cod-rto-workflow.json", len(nodes), "nodes")
