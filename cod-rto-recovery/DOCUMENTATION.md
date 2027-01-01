# COD RTO Recovery — Documentation

**Ahmer Ali**

System: n8n workflow "COD RTO Recovery (Ahmer Ali)" (13 nodes, imported
into local n8n as `tsnVyHweZhpKYp7Q`) plus an owner dashboard with its own
database. This document is the setup and usage guide for whoever installs and
runs the system. It is separate from the client-facing case study.

> **Status, stated plainly:** the workflow logic and dashboard are complete and
> tested. The workflow is imported into local n8n but not yet published —
> publishing needs the n8n owner sign-in. It does not send real WhatsApp
> messages until it is connected to the store's own **WhatsApp Business API
> number** with **Meta-approved message templates**, and it does not book or
> track parcels until connected to the store's **courier account/API**. Order
> totals always come from the store's own order payload; the system prices
> nothing and invents no fee.

---

## 1. What this system does, in one paragraph

Most Pakistani online orders are cash on delivery, and a parcel that comes
back undelivered (RTO) costs the store courier charges both ways plus tied-up
stock. The biggest fixable cause is orders that were never confirmed:
impulse, fake, or unreachable buyers. This system holds every COD order at a
**dispatch gate**: the moment an order arrives, the customer gets a WhatsApp
message showing the exact amount and address and asking them to reply **1**
confirm, **2** cancel, or **3** fix the address. Only a confirmed order is
released for packing and dispatch. A cancel at this stage costs nothing —
no courier fee, stock goes straight back. Each order is also risk-scored
(past refusals, weak address, burst orders from one number, unusually high
value), and high-risk orders create a staff call task instead of relying on
messages alone. After dispatch, a failed delivery attempt triggers a same-day
recovery message instead of silently becoming a return, and a second failed
attempt creates a staff call before the parcel is sent back. Delivered and
refused outcomes are recorded, so the next order from the same number is
scored with real history.

## 2. The parts, and what each one is

| Part | What it is | What it does |
|---|---|---|
| Order Intake Webhook | `POST /webhook/cod-order` in n8n | Receives one store order and starts the check. |
| Validate + RTO Risk | Code node | Normalises the phone to `+92…`, checks items/total/address/city, computes the RTO risk score (Section 5). |
| Valid Order? | IF node | Valid orders go to the dispatch gate; anything incomplete goes to "Ask For Missing Details" — nothing half-written is dispatched. |
| Confirmation Plan + Dispatch Gate | Code node | Holds COD orders until confirmed; builds the confirmation message plan (immediate + T+2h reminder, with dedup keys). High risk adds a staff call alert. Prepaid orders are released without the gate. |
| Ask For Missing Details | Code node | Tells the customer exactly what is missing. Handles exact STOP opt-outs. |
| Customer Reply Webhook | `POST /webhook/cod-reply` in n8n | Receives the customer's reply (1/2/3/HUMAN/STOP, a corrected address, or free text) with the order record. |
| Handle Customer Reply | Code node | 1 releases dispatch, 2 cancels before dispatch and restocks, 3 asks for the correct address, a new address re-opens confirmation before dispatch, HUMAN hands to staff, unclear replies get a clarification question. It never guesses. |
| Courier Event Webhook | `POST /webhook/cod-courier` in n8n | Receives courier status events for a dispatched order. |
| Handle Courier Event | Code node | Out-for-delivery cash-ready message; first failed attempt → same-day recovery options; second failed attempt → staff call before return; delivered → record history + review ask; returned → record refusal + restock. Unknown events send nothing. |
| Dashboard | Owner web board with its own SQLite database (port 4176) | Shows orders by stage, risk, value awaiting confirmation, return rate, and the staff tasks (confirmation calls, call before return, restock). Screenshots: `screenshots/dashboard-desktop.png`, `screenshots/dashboard-orders.png`, `screenshots/dashboard-mobile.png`. |
| WhatsApp Business API | Store's registered number + Meta templates | The sending channel once connected (Section 8). |
| Courier account/API | Store's own courier (per store) | Booking and delivery-status events once connected (Section 8). |

Every webhook answers with JSON describing exactly what should be sent to the
customer, what staff should see, the order status, and whether dispatch is
allowed. The dashboard and the WhatsApp sender consume that JSON; the
workflow is the single source of truth for the rules.

## 3. Requirements

- **n8n** running and reachable (local install is fine for setup; a small
  server or n8n Cloud for production), with the workflow imported and
  **published** — publishing while n8n is running is what registers the
  webhooks.
- **WhatsApp Business API access** for the store: a Meta business portfolio, a
  registered WhatsApp number for the store, and approved message templates
  for the confirmation, reminder, and delivery-recovery messages. This is
  the one external dependency that cannot be skipped or faked.
- **The store's order source**: a Shopify/WooCommerce order webhook (or
  equivalent) that sends each new order to the intake webhook, including
  order id, customer name and phone, items, total in PKR, payment method
  (`cod` or `prepaid`), address, and city.
- **Customer history for risk scoring**: past refused deliveries, past
  delivered orders, and recent order count per phone number. The dashboard
  database records delivered/refused outcomes as they happen; until history
  is connected, those flags default to zero and orders score lower risk, so
  connect the history for the scoring to mean anything.
- **The store's courier account** with status callbacks, so out-for-delivery,
  failed-attempt, delivered, and returned events reach the courier webhook.

## 4. Order flow, step by step

1. **Order arrives** at the intake webhook. The system validates it and
   scores RTO risk.
2. **Dispatch gate.** A COD order is `HELD_AWAITING_CONFIRMATION` (or
   `HELD_HIGH_RISK_CONFIRM_AND_CALL` when risk is high). Dispatch is not
   allowed. The confirmation message goes out immediately, with a reminder
   planned at T+2h and dedup keys so a customer is never messaged twice for
   the same step. Prepaid orders are `PREPAID_RELEASED` straight away.
3. **Customer replies.** `1` → `CONFIRMED_RELEASED_TO_DISPATCH`, packing and
   courier booking can proceed. `2` → `CANCELLED_BEFORE_DISPATCH` with a
   restock task; no courier cost exists yet. `3` → `ADDRESS_FIX_REQUESTED`;
   when the customer sends a corrected address the order becomes
   `ADDRESS_UPDATED_RECONFIRM` and is held again until they confirm the new
   address. `HUMAN` → `STAFF_HANDOFF`. An unclear reply → `CLARIFY`, nothing
   is guessed. Exact `STOP` → `OPTED_OUT`.
4. **Courier events.** `out_for_delivery` sends a cash-ready message with the
   exact amount. First `failed_attempt` → `NDR_RECOVERY_SENT`: same-day
   options to retry, fix the address, or cancel. Second `failed_attempt` →
   `STAFF_CALL_BEFORE_RTO`: a person calls before the parcel starts its
   journey back. `delivered` → `DELIVERED`, history recorded, review asked.
   `returned_rto` → `RETURNED_RTO`, refusal recorded against the number,
   restock task created. Any other event → `UNKNOWN_EVENT`, nothing sent.
5. **Dashboard** mirrors every stage. Staff work from Tasks: confirmation
   calls for high-risk held orders, call-before-return, and restock. Activity
   (the audit trail) lives only in the Activity tab.

## 5. Risk scoring, explained

Each order is scored 0–100 from signals the store can actually observe:

| Signal | Effect | Why |
|---|---|---|
| Past refused deliveries on this number | Raises risk strongly | Repeat refusers are the clearest predictor of another return. |
| Short or incomplete address (no house/street number) | Raises risk | The rider cannot find the door; the parcel comes back. |
| Several orders from the same number in a short window | Raises risk | Burst ordering is a classic fake/impulse pattern. |
| Order value well above the store's average | Raises risk | High-value COD parcels are refused more often. |
| Past delivered orders on this number | Lowers risk | A customer who has paid before usually pays again. |

Levels: **HIGH**, **MEDIUM**, **LOW**. The score and its reasons travel with
the order (`risk_score`, `risk_level`, `risk_reasons`), so staff always see
*why*, not just a number. HIGH orders are still confirmable — they simply
also get a staff call, and staff are told not to pack until confirmed.

## 6. Dashboard

Run it with:

```bash
cd dashboard
node seed.js     # sample orders, once, so every stage is visible
node server.js   # http://localhost:4176  (PORT env to change)
```

Zero dependencies (Node built-in HTTP + SQLite). Views: **Overview** (orders
today, awaiting confirmation, high-risk held, confirmed value in PKR, return
rate, open tasks, orders-by-stage chart, needs-attention list), **Orders**
(every order with risk score and next staff action), **Tasks** (confirmation
calls, call before return, restock), **Activity** (audit trail). It is
full-width on desktop and works on mobile with a hamburger menu.

Connect the workflow to it:

- Workflow intake result → `POST /api/orders` (full workflow JSON)
- Customer reply / courier event result → `POST /api/orders/:order_id/update`
- Staff moves from the screen → `POST /api/orders/:order_id/status`

Unknown workflow statuses are rejected, never guessed. Sample orders from
`seed.js` are labelled sample values in the seed file and are replaced by
real orders once the store webhook is connected.

## 7. Testing

```bash
node test_workflow.js   # workflow logic, run against the actual node code
cd dashboard && node test.js
```

The workflow tests cover: phone normalisation, held-until-confirmed gate,
confirmation message content and dedup keys, high-risk staff alert, loyal
customer risk reduction, prepaid release, invalid orders, STOP, every reply
path (1/2/3/new address/HUMAN/unclear), and every courier event (including
unknown events sending nothing). Dashboard tests cover intake, the dispatch
gate, NDR → staff call → return, restock tasks, terminal states, unknown
status rejection, and stats.

## 8. Making it live for a real store

1. Publish the workflow in n8n (owner sign-in) so the three webhooks are
   registered, and note the production webhook URLs.
2. Point the store's order webhook (Shopify/WooCommerce) at
   `POST /webhook/cod-order`, mapping order id, name, phone, items, total,
   payment method, address, and city.
3. Connect the store's WhatsApp Business API number; get the confirmation,
   reminder, and delivery-recovery templates approved by Meta; wire the
   workflow's message output to the sender and inbound replies to
   `POST /webhook/cod-reply`. Keep the reply codes (1/2/3/HUMAN) unchanged —
   the reply handler and the templates both depend on them.
4. Connect the courier account: booking on confirmed orders, and status
   callbacks to `POST /webhook/cod-courier` (`out_for_delivery`,
   `failed_attempt` with attempt number, `delivered`, `returned_rto`).
5. Run the dashboard somewhere staff can reach it, connect the workflow
   outputs to its API (Section 6), and clear the sample orders.
6. Before launch, place one real test order end to end: confirm it, cancel
   one, fix an address on one, and simulate a failed attempt. Check the
   dashboard at each step.

## 9. What the system never does

- It never dispatches an unconfirmed COD order, and never packs a high-risk
  order before confirmation.
- It never invents a price, fee, or delivery promise; amounts come from the
  store's order, and delivery timing comes from the courier.
- It never guesses at an unclear reply or an unknown courier event.
- It never messages a customer who replied STOP.
- It does not replace staff judgement: HUMAN replies, high-risk orders, and
  second failed attempts all go to a person.

## 10. Files in this package

| File | What it is |
|---|---|
| `cod-rto-workflow.json` | The n8n workflow, ready to import. |
| `build_workflow.py` | Rebuilds the workflow JSON from source. |
| `test_workflow.js` | Workflow logic tests (actual node code). |
| `dashboard/` | Owner dashboard: `server.js`, `db.js`, `public/index.html`, `seed.js`, `test.js`, `README.md`. |
| `screenshots/` | Real dashboard screenshots, desktop and mobile. |
| `DOCUMENTATION.md` | This document. |

Research behind the design (Pakistan COD behaviour, RTO ranges, and why
confirmation before dispatch is the highest-impact fix) is recorded with
sources in the project research note; no figure in this document is invented.
