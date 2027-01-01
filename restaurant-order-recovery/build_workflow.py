#!/usr/bin/env python3
"""Build importable n8n workflow JSON: Restaurant WhatsApp Order Recovery.
Research: hidden_files/automation-research-restaurant-2026-12-30.md
Sample menu/prices are SAMPLE ONLY - client's real menu replaces them at go-live.
Live WhatsApp sending needs client's WhatsApp Business API number (not claimed here).
"""
import json, pathlib
OUT = pathlib.Path(__file__).parent

normalize_validate = r"""
// 1) Structured order intake -> validate against menu config. Nothing unvalidated reaches kitchen.
const b = $input.first().json.body || $input.first().json;
// SAMPLE menu (labelled Sample in every output). Replace with client's real menu + prices at go-live.
const MENU = {
  chicken_burger: { name: 'Chicken Burger (Sample)', price: 450 },
  zinger_burger:  { name: 'Zinger Burger (Sample)',  price: 550 },
  chicken_tikka:  { name: 'Chicken Tikka (Sample)',  price: 380 },
  fries:          { name: 'Fries (Sample)',          price: 250 },
  cold_drink:     { name: 'Cold Drink 345ml (Sample)', price: 120 },
};
const CONFIG = { currency: 'PKR', delivery_fee: 150, free_delivery_above: 2000,
  min_order: 300, cod_hold_above: 3000, eta_minutes: 45 };
const msg = String(b.message || b.text || '').trim();
const optOut = /^(stop|unsubscribe|band karo|mat bhejo)[.! ]*$/i.test(msg);
// Pakistan phone normalize: 03xx..., 92..., +92... -> +92...
let phone = String(b.phone || b.from || '').replace(/[^0-9+]/g, '');
if (phone.startsWith('00')) phone = '+' + phone.slice(2);
else if (phone.startsWith('0')) phone = '+92' + phone.slice(1);
else if (phone.startsWith('92')) phone = '+' + phone;
const phone_valid = /^\+92\d{10}$/.test(phone);
const name = String(b.name || 'Customer').trim().slice(0, 60) || 'Customer';
const address = String(b.address || '').trim().slice(0, 300);
const payment = ['cod','cash','cash_on_delivery'].includes(String(b.payment||'cod').toLowerCase()) ? 'COD' : 'ONLINE';
const rawItems = Array.isArray(b.items) ? b.items : [];
const errors = [], lines = [];
if (!phone_valid) errors.push('valid Pakistan mobile number missing');
if (address.length < 10) errors.push('full delivery address missing');
if (!rawItems.length) errors.push('no items in order');
for (const it of rawItems) {
  const id = String(it.id || it.item || '').toLowerCase().replace(/[\s-]+/g,'_');
  const qty = parseInt(it.qty ?? it.quantity ?? 1, 10);
  if (!MENU[id]) { errors.push('item not on menu: ' + (id || '(blank)')); continue; }
  if (!Number.isInteger(qty) || qty < 1 || qty > 20) { errors.push('bad quantity for ' + id); continue; }
  lines.push({ id, name: MENU[id].name, qty, unit_price: MENU[id].price, line_total: MENU[id].price * qty });
}
const subtotal = lines.reduce((s,l)=>s+l.line_total,0);
if (lines.length && subtotal < CONFIG.min_order) errors.push('order below minimum ' + CONFIG.currency + ' ' + CONFIG.min_order);
const delivery_fee = subtotal >= CONFIG.free_delivery_above ? 0 : CONFIG.delivery_fee;
return [{ json: {
  order_id: 'ORD-' + Date.now().toString(36).toUpperCase(),
  source: b.source || 'whatsapp', name, phone, phone_valid, address, payment,
  notes: String(b.notes || '').slice(0,200), opt_out: optOut,
  is_first_order: b.is_first_order === true,
  items: lines, subtotal, delivery_fee, total: subtotal + delivery_fee,
  currency: CONFIG.currency, eta_minutes: CONFIG.eta_minutes,
  valid: errors.length === 0 && !optOut, errors, sample_config: true,
  received_at: new Date().toISOString(),
}}];
""".strip()

guard_ticket = r"""
// 2) Fake-order guard + kitchen ticket (KOT) + customer confirmation.
// First-time or large COD order is HELD for a staff confirmation call BEFORE cooking.
const j = $input.first().json;
const hold = j.payment === 'COD' && (j.is_first_order || j.total > 3000);
const status = hold ? 'HOLD_FOR_CONFIRMATION_CALL' : 'CONFIRMED_TO_KITCHEN';
const itemLines = j.items.map(l => `${l.qty} x ${l.name} = ${j.currency} ${l.line_total}`).join('\n');
const kot = [
  `KOT ${j.order_id}  [${status}]`, itemLines,
  `Subtotal: ${j.currency} ${j.subtotal}  Delivery: ${j.currency} ${j.delivery_fee}  TOTAL: ${j.currency} ${j.total}`,
  `Payment: ${j.payment}`, `Customer: ${j.name} ${j.phone}`, `Address: ${j.address}`,
  j.notes ? `Notes: ${j.notes}` : '',
].filter(Boolean).join('\n');
const confirmation = hold
  ? `Hi ${j.name}, your order ${j.order_id} (${j.currency} ${j.total}, ${j.payment}) is received. For first/large cash orders we make one quick confirmation call before cooking - please keep your phone nearby. Need a person? Reply HUMAN.`
  : `Hi ${j.name}, order confirmed! ${j.order_id}\n${itemLines}\nTotal: ${j.currency} ${j.total} (${j.payment}). Estimated delivery: about ${j.eta_minutes} minutes. Need a person? Reply HUMAN.`;
return [{ json: { ...j, status, kitchen_ticket: kot, customer_confirmation: confirmation,
  staff_alert: hold ? `[HOLD] Call ${j.name} ${j.phone} to confirm ${j.order_id} (${j.currency} ${j.total} COD) before cooking.` : `[NEW ORDER] ${j.order_id} ${j.currency} ${j.total} ${j.payment} - sent to kitchen.` } }];
""".strip()

rejected = r"""
// Invalid / opt-out: tell customer exactly what is missing. Never confirm, never send to kitchen.
const j = $input.first().json;
const text = j.opt_out
  ? 'You are unsubscribed. No more messages from us. Reply START to rejoin.'
  : `Hi ${j.name}, we could not confirm your order yet. Please send: ${j.errors.join('; ')}. Or reply HUMAN and our team will help.`;
return [{ json: { ...j, status: j.opt_out ? 'OPTED_OUT' : 'NEEDS_DETAILS', customer_reply: text, kitchen_ticket: null } }];
""".strip()

status_update = r"""
// Order status webhook: staff/rider updates -> one clear customer message. Unknown status is rejected, not guessed.
const b = $input.first().json.body || $input.first().json;
const order_id = String(b.order_id || '').trim();
const s = String(b.status || '').toLowerCase().replace(/[\s-]+/g,'_');
const MAP = {
  accepted: 'accepted by the kitchen', preparing: 'being prepared',
  out_for_delivery: 'out for delivery - please keep your phone nearby',
  delivered: 'delivered. Thank you for ordering with us!',
  cancelled: 'cancelled. If this is a mistake, reply HUMAN.',
};
const ok = !!order_id && !!MAP[s];
return [{ json: { order_id, status: ok ? s.toUpperCase() : 'REJECTED_UNKNOWN_STATUS',
  customer_message: ok ? `Order ${order_id} is ${MAP[s]}` : null,
  error: ok ? null : 'order_id and a known status (accepted/preparing/out_for_delivery/delivered/cancelled) are required' } }];
""".strip()

def node(id_, name, type_, ver, pos, params, webhook_id=None):
    n = {"parameters": params, "id": id_, "name": name, "type": type_, "typeVersion": ver, "position": pos}
    if webhook_id: n["webhookId"] = webhook_id  # without this n8n prefixes the webhook path
    return n

nodes = [
 node("r1","Order Intake Webhook","n8n-nodes-base.webhook",2,[240,300],
      {"httpMethod":"POST","path":"restaurant-order-intake","responseMode":"responseNode","options":{}},
      webhook_id="a58df012-b04e-5d15-a097-216c76145c83"),
 node("r2","Validate Order vs Menu","n8n-nodes-base.code",2,[460,300],{"jsCode":normalize_validate}),
 node("r3","Valid Order?","n8n-nodes-base.if",2,[680,300],
      {"conditions":{"options":{"caseSensitive":False},"conditions":[
        {"leftValue":"={{ $json.valid }}","rightValue":True,"operator":{"type":"boolean","operation":"true"}}],
        "combinator":"and"},"options":{}}),
 node("r4","Fake-Order Guard + KOT + Confirmation","n8n-nodes-base.code",2,[900,220],{"jsCode":guard_ticket}),
 node("r5","Respond Order Result","n8n-nodes-base.respondToWebhook",1.1,[1120,220],
      {"respondWith":"json","responseBody":"={{ JSON.stringify($json) }}","options":{}}),
 node("r6","Ask For Missing Details","n8n-nodes-base.code",2,[900,440],{"jsCode":rejected}),
 node("r7","Respond Needs Details","n8n-nodes-base.respondToWebhook",1.1,[1120,440],
      {"respondWith":"json","responseBody":"={{ JSON.stringify($json) }}","options":{}}),
 node("r8","Order Status Webhook","n8n-nodes-base.webhook",2,[240,640],
      {"httpMethod":"POST","path":"restaurant-order-status","responseMode":"responseNode","options":{}},
      webhook_id="08cc1941-7fd1-5f04-8c4c-ce749843390d"),
 node("r9","Build Status Message","n8n-nodes-base.code",2,[460,640],{"jsCode":status_update}),
 node("r10","Respond Status","n8n-nodes-base.respondToWebhook",1.1,[680,640],
      {"respondWith":"json","responseBody":"={{ JSON.stringify($json) }}","options":{}}),
]
def conn(src, dsts): return {src: {"main": [[{"node": d, "type": "main", "index": 0} for d in dsts]]}}
connections = {}
connections.update(conn("Order Intake Webhook", ["Validate Order vs Menu"]))
connections.update(conn("Validate Order vs Menu", ["Valid Order?"]))
connections["Valid Order?"] = {"main": [
  [{"node":"Fake-Order Guard + KOT + Confirmation","type":"main","index":0}],
  [{"node":"Ask For Missing Details","type":"main","index":0}]]}
connections.update(conn("Fake-Order Guard + KOT + Confirmation", ["Respond Order Result"]))
connections.update(conn("Ask For Missing Details", ["Respond Needs Details"]))
connections.update(conn("Order Status Webhook", ["Build Status Message"]))
connections.update(conn("Build Status Message", ["Respond Status"]))

wf = {"name": "Restaurant WhatsApp Order Recovery - Ahmer Ali", "nodes": nodes,
      "connections": connections, "settings": {"executionOrder": "v1"}, "pinData": {}}
(OUT / "restaurant-workflow.json").write_text(json.dumps(wf, indent=2))
print("nodes:", len(nodes), "written:", OUT / "restaurant-workflow.json")
