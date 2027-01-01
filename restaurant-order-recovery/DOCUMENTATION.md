# Restaurant WhatsApp Order Recovery — Documentation

Status: workflow built and tested; published in local n8n on 2026-12-31
(workflow SrrP1mWGXhVku0fA). Live webhook tests passed then: normal COD ->
CONFIRMED_TO_KITCHEN (total PKR 1,170 on the Sample menu), first-time COD ->
HOLD_FOR_CONFIRMATION_CALL, invalid -> NEEDS_DETAILS, status ->
OUT_FOR_DELIVERY. Evidence: live-evidence/live-webhook-tests.txt (historical,
kept as recorded). Note for future imports: webhook nodes need webhookId, and
publishing while n8n is running registers the webhook. The n8n canvas
screenshot is still blocked on owner sign-in; the workflow diagram in the case
study shows the built structure. Sample menu/prices are Sample only; the
client's real menu replaces them at go-live. Live WhatsApp sending needs the
client's WhatsApp Business API number, connected at go-live.

## Problem it solves
Peak-hour phone/WhatsApp orders get lost, mis-written, or faked: missed calls
leave no record, orders split across chat messages, wrong item/qty/address,
COD refused at the door after cooking. Research sources: kliovo.com,
tezzu.in and mohammadburhanuddin.com (Karachi pizza restaurant build) — vendor
claims there are theirs, not our results; we took only the workflow problem.

## How it works (10 nodes)
1. Order Intake Webhook `POST /webhook/restaurant-order-intake`
   Body: name, phone, address, payment (cod/online), is_first_order,
   items: [{id, qty}], notes, source.
2. Validate Order vs Menu — Pakistan phone normalized to +92…, address,
   items checked against menu config, qty 1–20, minimum order, totals,
   delivery fee (free above threshold), exact STOP opt-out only. Output
   carries `sample_config: true` while the Sample menu is in place.
3. Valid Order? — invalid goes to "Ask For Missing Details": customer gets
   the exact missing list + HUMAN option; nothing reaches the kitchen.
4. Fake-Order Guard + KOT + Confirmation — first-time or large (> PKR 3,000
   Sample threshold) COD orders are HELD for a staff confirmation call before
   cooking; others go straight to kitchen. Output: kitchen ticket (KOT) with
   order number on everything, customer confirmation with order number,
   total, ETA and HUMAN option, staff alert.
5. Order Status Webhook `POST /webhook/restaurant-order-status`
   {order_id, status: accepted|preparing|out_for_delivery|delivered|cancelled}
   → one clear customer message. Unknown status is rejected, never guessed.

## To make it live for a client
- Replace the Sample menu/prices/thresholds with the client's real menu and
  rules, and remove the Sample labels/`sample_config` flag.
- Connect the client's WhatsApp Business API number (Meta business portfolio
  + registered number) to send confirmations/status; keep the HUMAN option.
- Point the order form / WhatsApp flow at the intake webhook; give staff the
  status webhook (or a simple button page) for accepted/preparing/delivery.
- Decide first-order detection source (customer list/CRM) — until then staff
  set is_first_order, or default new numbers to HOLD.

## Tests
`node test_workflow.js` runs the actual jsCode from the workflow JSON
(totals, hold rules, invalid, STOP, status, Sample labelling).
`cd dashboard && node test.js` covers status mapping, guard rails, stats and
the `is_sample` flag. Counts from the latest run are in the hourly run log.

## Owner dashboard
`dashboard/` — zero-dependency Node + SQLite. n8n output posts to
`POST /api/orders`; staff release held orders to the kitchen after the
confirmation call and move preparing → out_for_delivery → delivered from the
dashboard (or the status API). Views: Overview (orders, holds, kitchen,
delivery, order value, orders-by-status chart, needs attention), Orders,
Kitchen, Activity (activity only in its tab). Full-width fluid layout,
collapsible sidebar, mobile hamburger, English short labels, flat colours
with a small lime accent. Sample orders are labelled Sample.
Screenshots: screenshots/dashboard-desktop.png, dashboard-orders.png,
dashboard-mobile.png. Run: `cd dashboard && node seed.js --reset && node
server.js` → http://localhost:4174. See dashboard/README.md.

## Case study and video
`RESTAURANT-CASE-STUDY.html` (built by make_case_study.py on Mike's template,
real screenshots embedded, video link inside) and
`restaurant-live-simulation.mp4` (fresh simulation on the current dashboard;
sample customer/menu labelled Sample). Simulation mode and Drive file IDs are
recorded in the hourly run log.
