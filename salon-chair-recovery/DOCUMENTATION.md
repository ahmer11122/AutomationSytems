# Salon Chair Recovery — Documentation

Ahmer Ali — . Appointment reminder, cancellation
backfill and rebook automation for salons and parlours: every booking is
confirmed on WhatsApp with the price from the salon's own menu, clients
are reminded 24 hours and 2 hours before, a cancelled or no-show chair
is offered to matching waitlist clients and locked for the first YES,
and past clients are nudged back at the right interval for their
service. Sample clients in this package are labelled **Sample**
everywhere they appear. Sample menu prices are sourced Pakistan examples
for the seed and the recorded run only (§5); in live use every price
comes from the salon's own menu.

![Salon dashboard](screenshots/dashboard-desktop.png)
![Appointments view](screenshots/dashboard-appointments.png)
![Waitlist view](screenshots/dashboard-waitlist.png)
![Mobile dashboard](screenshots/dashboard-mobile.png)

Watch the system run: `salon-chair-live-simulation.mp4` in this package
— Ayesha (Sample) booked as SAL-201 for a senior-stylist haircut at
Rs 3,000, the salon menu price, confirmation sent with reply keywords;
T-24h reminder sent; her Roman Urdu cancel ("Nahi aa sakti") frees the
chair and the slot is offered to Mahnoor (Sample) from the waitlist;
Mahnoor's YES locks the chair and a second claim is refused; an allergy
complaint then becomes an urgent staff handoff with no automated
answer. The dashboard updates at every step.

## 1. What this system does, in one paragraph

Salon chairs leak at every step: prices quoted from memory, a waitlist
that lives in nobody's notebook, cancellations landing hours before
the slot with no one to call, and happy clients never asked to rebook.
This system records each booking (client, Pakistani mobile number,
service, stylist and level, time), quotes the price only from the
salon's own menu table, and sends a WhatsApp confirmation plus
reminders at T-24h and T-2h with **CONFIRM / CANCEL / RESCHEDULE /
STOP** reply keywords — Roman Urdu replies such as AA JAUNGI and NAHI
AA SAKTI are understood. A cancellation or no-show frees the slot and
offers it to matching waitlist clients in join order (same service
family, stylist match or any stylist, slot inside their window) with a
30-minute claim window; the first YES locks the chair atomically, so
it can never be double-booked. Rebook nudges go out per service
interval (haircut 28 days, colour 42, facial 30, beard 14, manicure
21, keratin 90), lapsed-client win-back is capped at 2 touches, and
two or more no-shows flag a deposit decision for staff — the system
never charges or demands a deposit. Complaint, allergy, bridal and
party-booking replies hand straight to staff as urgent tasks, STOP
opts a client out instantly, and proactive messages are suppressed in
quiet hours, 21:00–09:00 local.

## 2. The parts, and what each one is

| Part | File | What it is |
|---|---|---|
| Rules engine | `engine.js` | Core rules, single source of truth: reply parsing, waitlist matching, slot claim, rebook/win-back timing, deposit flag, menu pricing, quiet hours, STOP. |
| n8n workflow | `salon-chair-workflow.json` (27 nodes, 5 webhooks, 2 schedule triggers) | The brain: booking intake, reminders, client replies, waitlist claim, rebook/win-back. Import into n8n. |
| Workflow builder | `build_workflow.py` | Regenerates `salon-chair-workflow.json` from readable source, embedding the same rules as `engine.js`. Edit logic or wording here, re-run, re-import. |
| Salon dashboard | `dashboard/` (Node + SQLite, zero dependencies, port 4219) | Overview, Appointments, Waitlist, Tasks, Activity. |
| Engine tests | `test_engine.js` | Rules engine tests (31). |
| Workflow tests | `test_workflow.js` | Runs the exact code nodes inside the workflow JSON and cross-checks the embedded rules against `engine.js` (108). |
| Dashboard tests | `dashboard/test.js` | Booking, reminder, cancel/offer/claim, handoff, deposit flag, stats (34). |
| Screenshots | `capture_screenshots.js`, `screenshots/` | Real dashboard captures, desktop and mobile. |
| Simulation | `capture_simulation_frames.js`, `make_simulation_video.py` | Real dashboard + exact workflow code, frame by frame, edited to video. |
| Case study | `make_case_study.py`, `SALON-CHAIR-CASE-STUDY.html` | Portfolio case study on the Ahmer Ali template, real screenshots inside. |

The five webhooks (POST, JSON in, JSON out):

- `salon-booking` — a booking is taken: client name, phone (Pakistani
  number, `+92` or `03xx`), service, stylist and level, start time,
  salon name. The price is looked up from the salon menu; a missing
  menu row returns a staff-quote state, never a guessed amount.
- `salon-reminder` — a reminder step comes due for an appointment
  (`T-24h` or `T-2h`), fired by the schedule trigger every 15 minutes
  with the appointment records to check.
- `salon-client-reply` — the client's reply (CONFIRM / CANCEL /
  RESCHEDULE / STOP / Roman Urdu / free text), with the appointment
  and current waitlist. A cancel returns the waitlist offers to send.
- `salon-claim` — a waitlist client claims an offered slot (YES). The
  first claim locks the chair; later claims are refused.
- `salon-rebook-winback` — the daily 10:00 check: rebook nudges due by
  service interval and win-back touches due for lapsed clients, with
  the client records to check.

Every webhook returns the client message text and any staff alert or
task. The WhatsApp nodes in the workflow shape and queue the outbound
payload only — they hold no credentials and make no external call.
Sending happens through the salon's own WhatsApp Business API number
with approved templates (§9); the workflow decides *what* to say and
*what state* everything is in.

## 3. Requirements

- n8n (self-hosted or cloud) to import `salon-chair-workflow.json`.
  Importing, connecting credentials and activating the workflow needs
  the n8n owner's sign-in.
- Node 22.5 or newer for the dashboard (it uses the built-in
  `node:sqlite`; there is nothing to install).
- A WhatsApp Business API number for the salon, with Meta-approved
  message templates, before any live message is sent (§9).
- The salon's real menu prices per service and stylist level, loaded
  into the dashboard menu (§4). The system never invents a price.
- Staff agreement on the deposit policy for repeat no-shows. The
  system only flags the decision; staff decide and collect.

## 4. Configuration and dashboard wiring

1. Import `salon-chair-workflow.json` into n8n (Import from File),
   review the five webhook paths and the two schedule triggers
   (reminder check every 15 minutes, rebook/win-back check daily at
   10:00), and activate it. Activating needs the n8n owner sign-in.
2. Start the dashboard: `node dashboard/seed.js --reset` for the
   sample data, then `node dashboard/server.js`
   (http://localhost:4219; `PORT` env to change). For a clean live
   start, delete `dashboard/data.db` and skip the seed.
3. Load the salon's menu prices: one row per service and stylist
   level via `POST /api/menu` (`service_id`, `stylist_level`,
   `service_family`, `label`, `price_pkr`). Until a row exists,
   messages and the dashboard show staff-quote for that combination —
   no price is guessed. Keep the menu current when prices change;
   every confirmation and reminder quotes from it.
4. Point each n8n webhook's output at the matching dashboard endpoint:
   booking → `POST /api/appointments`, reminder →
   `POST /api/appointments/:id/reminder` (`{kind:"T-24h"|"T-2h"}`),
   client reply → `POST /api/appointments/:id/reply` (`{text}`),
   claim → `POST /api/appointments/:id/claim` (`{waitlist_id}`),
   waitlist join → `POST /api/waitlist`, no-show →
   `POST /api/appointments/:id/no-show`, visit completed →
   `POST /api/appointments/:id/complete`, task done →
   `POST /api/tasks/:id/done`.
5. Connect the dashboard appointment feed before the Reminder Due
   Check and Check Rebook and Winback nodes, so each schedule run
   carries the appointment and client records to check.
6. Replace each WhatsApp Send placeholder node with the live WhatsApp
   send step once the salon number is ready (§9), keeping the STOP
   and quiet-hours guard in front of it. Until then, message text is
   produced and recorded but not sent, and nothing should be claimed
   as live.

## 5. Research behind the system (published findings, labelled)

- Cancellations are the bigger leak than pure no-shows: Zenoti 2026
  benchmark (30,000+ North American businesses, 2025) no-show 1–4% by
  trade, cancellation rates 4–18%. Fresha UK May–Aug 2024, 3M+
  appointments: hair no-show 3.2%, beauty/nails 3.6%, brow/lash 6.6%.
  Both measured where reminders were already on.
  https://www.saloncierge.com/no-show-calculator
- 62% of clients give less than 24 hours' notice when cancelling
  (Fresha UK survey Dec 2025, 500 clients); 56% of businesses lose
  significant revenue to cancellations.
  https://www.fiinq.com/guides/salon-no-show-statistics
- Rebooking gap: Zenoti 2025 (2024 US/CA platform data) average salon
  rebooks 10% of clients within 24h of a visit, top earners 30%.
  First-to-second visit 45% average vs 70% top decile (Boulevard
  2022–2023). https://www.sagenta.ai/blog/salon-rebooking-rate-benchmarks
- Deposits cut no-shows (Phorest 5.4% → 1.9%, May 2021, own software)
  — used here only as a staff-decided flag for repeat no-shows, never
  auto-charged. https://www.fiinq.com/guides/salon-no-show-statistics
- Pakistan menu price examples (examples only; the salon sets its own
  menu in the system): Johnny & Guy Bahria Town Lahore men's cut and
  blow dry PKR 1,000 / 2,000 / 3,000 by stylist level, women's haircut
  PKR 2,500–3,500 (https://johnnyandguy.pk/pricing); BARBERO by NISAR
  hair cut PKR 500, fade PKR 600, beard PKR 400 (http://barbero.pk/);
  Lahore/Karachi comparison basic cut PKR 400–1,500 by tier
  (https://itmenaan.pk/blog/mens-salon-prices-lahore-karachi-comparison-2026).

These are published benchmark findings and vendor platform data, not
Ahmer Ali results. No revenue or occupancy outcome is claimed
for this system from them.

## 6. How a chair flows, step by step

1. **Booking taken.** Staff (or the booking flow) send the booking
   payload. The workflow validates the Pakistani mobile number, looks
   up the price in the salon menu for that service and stylist level,
   checks the client's no-show history for a deposit flag, and sends a
   confirmation: service, time, menu price, reply keywords. A missing
   menu row holds the price as staff-quote; nothing is invented.
2. **Reminders run themselves.** The schedule checks every 15 minutes;
   T-24h and T-2h reminders go out with CONFIRM / CANCEL / RESCHEDULE
   / STOP. Proactive messages are suppressed in quiet hours
   (21:00–09:00 local) and for opted-out clients.
3. **The client replies.** CONFIRM (or AA JAUNGI) holds the chair.
   CANCEL (or NAHI AA SAKTI) frees the slot. RESCHEDULE starts a new
   time. STOP opts the client out instantly, including from the
   waitlist. An unclear reply gets a clarification question, never a
   guessed booking change.
4. **The freed chair is offered.** Matching waitlist clients — same
   service family, stylist match or any stylist, slot inside their
   window — are offered the slot in join order with a 30-minute claim
   window. The first YES locks the chair inside a transaction; other
   offered clients are released back to waiting. A second claim is
   refused: no double-booking.
5. **Sensitive replies hand over.** Complaint, allergy, bridal and
   party-booking replies become urgent staff tasks with the client's
   exact words. The client is told staff will contact them personally;
   no automated answer is given.
6. **After the visit.** Marking the visit completed starts the rebook
   clock: a nudge before the service interval ends (haircut 28 days,
   colour 42, facial 30, beard 14, manicure 21, keratin 90), same
   stylist named. Lapsed clients get win-back touches at 60–90 days
   and from 90 days, maximum 2, then silence. A no-show is recorded
   against the client; at 2 or more, the next booking flags a deposit
   decision for staff.

## 7. Safety rules the system enforces

- **Prices only from the salon menu.** Service plus stylist level, or
  staff quote. The system never invents or rounds a price.
- **No double-booking.** A freed slot locks atomically for the first
  claim; later claims are refused and released back to waiting.
- **Deposit flag only.** Two or more no-shows flag a staff decision.
  The system never charges a deposit and never demands one in a
  client message.
- **STOP works instantly**, everywhere, including the waitlist. An
  opted-out client receives no proactive message.
- **Quiet hours 21:00–09:00.** Reminders, waitlist offers, rebook and
  win-back nudges are suppressed overnight; direct replies to a
  client's own message still go through.
- **Sensitive replies go to staff.** Complaint, allergy, bridal and
  party bookings are urgent tasks; no automated answer, no skin-treatment
  claims.
- **Nothing guessed.** Unclear replies are clarified; missing menu
  rows are staff-quoted; invalid numbers are rejected with the reason.

## 8. Dashboard guide

- **Overview** — upcoming appointments, today, open slots, recovered
  slots, waitlist, handoffs, open tasks; one chart of appointments by
  status; a needs-attention list (handoffs, deposit decisions,
  unclaimed slots).
- **Appointments** — every booking with service, stylist, menu price
  (or staff quote), status and reminder state.
- **Waitlist** — who is waiting, service family, stylist preference
  and time window, in join order.
- **Tasks** — staff handoffs, deposit decisions and follow-ups. Mark
  Done when handled. Activity never appears here.
- **Activity** — the audit trail of bookings, reminders, replies,
  offers, claims and tasks, only in this tab.

The dashboard is full-width on desktop, collapses to a hamburger menu
on mobile, and refreshes itself every few seconds.

## 9. Going live, honestly

What is built and verified here: the rules engine (31 tests), the n8n
workflow logic (108 tests against the exact code in the workflow
JSON), the dashboard (34 tests), real screenshots, and a recorded run
using the exact workflow code against the real dashboard API.

What still needs the salon owner before live sending:

- The salon's own **WhatsApp Business API number**, connected through
  an official provider, with **Meta-approved templates** for the
  confirmation, reminder, waitlist-offer, rebook and win-back
  messages. Until templates are approved, messages cannot be sent
  outside the 24-hour customer-service window, and nothing here
  should be described as live.
- The salon's **real menu prices** loaded per service and stylist
  level (§4), and kept current.
- The workflow **imported and activated in n8n** by the n8n owner,
  with the dashboard feed connected to the schedule checks (§4).
- **Staff agreement on the deposit policy** for repeat no-shows: who
  decides, how much, how it is collected. The system only flags.
- Real bookings and waitlist entries flowing in; sample clients in
  this package are labelled Sample and must be cleared before live
  use.

## 10. Day-to-day use for the front desk

- Take every booking through the system so the confirmation, menu
  price and reminders are automatic. Add turned-away clients to the
  waitlist with their service, stylist preference and window — that
  list is what fills cancelled chairs.
- Work the **Overview** needs-attention list each morning; answer
  handoff tasks personally and the same day.
- Mark visits completed and no-shows honestly; the rebook clock and
  the deposit flag depend on it.
- When a deposit decision is flagged, staff decide and collect per
  salon policy. The system will not ask the client for money.
- If a client replies STOP, they are out. Do not re-add them to the
  waitlist or message them proactively again.

## 11. Troubleshooting

- **Booking shows staff quote** — no menu row exists for that service
  and stylist level. Load the row via `POST /api/menu` (§4); the
  system will not guess a price meanwhile.
- **Reminder not sent** — check Activity for the reason: quiet hours
  (21:00–09:00), client opted out, appointment already cancelled or
  confirmed past that step, or the dashboard feed not connected to
  the schedule check (§4).
- **Freed slot not offered** — no waitlist client matched (service
  family, stylist, window) or matching clients had opted out. Widen
  waitlist windows when adding clients.
- **Claim refused** — another client claimed first and the chair is
  locked, or the 30-minute offer window expired. The client stays on
  the waitlist for the next slot.
- **Deposit flag on a booking** — the client has 2 or more recorded
  no-shows. Staff decide per salon policy; nothing was charged.
- **Dashboard shows old data** — it refreshes every few seconds; check
  the server is running on port 4219 and n8n outputs point at the
  right endpoints (§4).
- **Messages not arriving** — live sending needs the WhatsApp Business
  API number and approved templates (§9). Message text being produced
  in n8n is not the same as a message being delivered.

## 12. Testing

- `node test_engine.js` — 31 tests: reply parsing including Roman
  Urdu, waitlist matching order, atomic claim, rebook and win-back
  timing, deposit flag, menu pricing, quiet hours, STOP.
- `python3 build_workflow.py` regenerates the workflow JSON, then
  `node test_workflow.js` — 108 tests running the actual code nodes
  from `salon-chair-workflow.json` and cross-checking the embedded
  rules against `engine.js`.
- `node dashboard/test.js` — 34 tests: booking and menu pricing,
  reminders, cancel → offer → first-YES lock, double-claim refusal,
  handoffs, deposit flag, opt-out, tasks, stats, events.
- Screenshots and the simulation video are captured from the running
  dashboard; the simulation records its mode honestly in
  `simulation-frames/simulation-responses.json`.

## 13. File list

- `README.md` — summary and enforced rules.
- `DOCUMENTATION.md` — this file.
- `engine.js`, `test_engine.js` — rules engine and its tests.
- `build_workflow.py`, `salon-chair-workflow.json`,
  `test_workflow.js` — workflow and its tests.
- `dashboard/` — `server.js`, `db.js`, `seed.js`, `test.js`,
  `public/index.html`, `package.json`, `README.md`.
- `capture_screenshots.js`, `screenshots/` — dashboard captures.
- `capture_simulation_frames.js`, `simulation-frames/`,
  `make_simulation_video.py`, `salon-chair-live-simulation.mp4` —
  recorded run and edited video.
- `make_case_study.py`, `SALON-CHAIR-CASE-STUDY.html` — portfolio case
  study.
