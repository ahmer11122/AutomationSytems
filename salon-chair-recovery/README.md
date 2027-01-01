# Salon Chair Recovery — Ahmer Ali

Appointment reminder, cancellation backfill and rebook system for salons.
Empty chairs from late cancellations and no-shows are recovered by offering
the freed slot to matching waitlist clients, and past clients are nudged
back at the right interval for their service.

## What it does

- Booking intake with Pakistani mobile validation. The price in every
  client message comes only from the salon's own menu (service + stylist
  level); a missing menu row means staff quote the price, never a guessed
  amount.
- Reminders at T-24h and T-2h before the appointment, with CONFIRM /
  CANCEL / RESCHEDULE / STOP reply keywords, including Roman Urdu replies
  such as AA JAUNGI and NAHI AA SAKTI.
- A cancellation frees the slot and offers it to matching waitlist clients
  in join order (same service family, stylist match or any stylist, slot
  inside their window). The offer window is 30 minutes and the first
  claim locks the chair, so the slot can never be double-booked.
- Rebook nudges per service interval: haircut 28 days, colour 42, facial
  30, beard 14, manicure 21, keratin 90. Lapsed-client win-back is capped
  at 2 touches (first at 60-90 days, second from 90 days).
- Two or more no-shows flag a deposit decision for staff. The system
  never charges a deposit and never demands one in a client message;
  staff decide.
- Complaint, allergy, bridal and party-booking replies hand straight to
  staff as urgent tasks. Unclear replies are clarified, never guessed.
- STOP opts a client out instantly, and proactive messages (reminders,
  waitlist offers, rebook and win-back nudges) are suppressed during
  quiet hours, 21:00-09:00 local.

## Files

- `engine.js` — core rules, single source of truth (`test_engine.js`,
  31 tests).
- `build_workflow.py` — builds `salon-chair-workflow.json`, the importable
  n8n workflow (27 nodes). Webhooks: `salon-booking`, `salon-reminder`,
  `salon-client-reply`, `salon-claim`, `salon-rebook-winback`. Schedule
  triggers: reminder check every 15 minutes, rebook / win-back check
  daily at 10:00.
- `test_workflow.js` — runs the actual code nodes from the workflow JSON
  and cross-checks the embedded rules against `engine.js`.
- `dashboard/` — salon dashboard (zero dependencies, Node `node:sqlite`),
  seed and tests (34). See `dashboard/README.md`.
- `screenshots/` — dashboard screenshots, desktop and mobile.
- `capture_simulation_frames.js` + `make_simulation_video.py` — live
  simulation (booking, T-24h reminder, Roman Urdu cancel, waitlist offer,
  first-YES claim locks the chair, allergy handoff) producing
  `salon-chair-live-simulation.mp4` (24s, zoom, music) from real captured
  dashboard frames in `simulation-frames/`. Dashboard default port 4219.

The WhatsApp nodes in the workflow shape and queue the outbound payload
only. They hold no credentials and make no external call.

## Import into n8n

1. In n8n, choose Import from File and select `salon-chair-workflow.json`.
2. Review the five webhook paths and the two schedule triggers.
3. Connect the dashboard appointment feed before the Reminder Due Check
   and Check Rebook and Winback nodes, so each schedule run carries the
   appointment and client records to check.
4. Replace each WhatsApp Send placeholder node with the live WhatsApp
   send step once the salon number is ready (below), keeping the STOP
   and quiet-hours guard in front of it.
5. Activate the workflow and send a test booking to the `salon-booking`
   webhook.

## Go-live steps needing the owner

- WhatsApp Business API number for the salon, plus approved Meta message
  templates for reminders, waitlist offers and rebook nudges.
- The salon's real menu prices per service and stylist level, loaded
  into the dashboard menu so messages can quote exact prices.
- n8n owner sign-in to import, connect credentials and activate the
  workflow.
- Staff agreement on the deposit policy for repeat no-shows (the system
  only flags; staff decide and collect).

## Tests

- Engine: `node test_engine.js` — 31/31.
- Workflow: `python3 build_workflow.py && node test_workflow.js`.
- Dashboard: `node dashboard/test.js` — 34/34.
