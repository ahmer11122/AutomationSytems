# Clinic No-Show Recovery — Owner Dashboard

Zero dependencies (Node ≥22.5 `node:sqlite` + `http`). Ahmer Ali — .
Mirrors the restaurant dashboard pattern; colours ink `#15301D` / lime `#C8F53A`.
Companion to the live n8n workflow `WPJiVTFiNJS2b4fk` (output shapes in
`../live-evidence/live-webhook-tests.txt`).

## Run
```
node seed.js --reset   # sample appointments, labelled Sample in the UI
node server.js         # http://localhost:4175  (PORT env to change)
node test.js           # throwaway DB, real assertions
```
If system Node lacks `node:sqlite`, use the bundled Node 22 binary:
`../../node22 server.js` (same for `seed.js` / `test.js`).

## How it connects
- n8n intake output → `POST /api/appointments` with the workflow JSON
  (`appointment_id`, name, phone, service, `appointment_at`, `duration_minutes`,
  `risk_score`/`risk_level`/`risk_reasons`, `status`, `reminders`,
  `patient_confirmation`, `staff_alert`). Intake statuses map:
  `BOOKED` → booked, `BOOKED_NEEDS_CONFIRMATION_CALL` → needs_confirmation_call (high-risk,
  call first), `NEEDS_DETAILS` → needs_details, `OPTED_OUT` → opted_out.
  Re-posting the same `appointment_id` updates it (upsert); a final-state
  appointment (completed / no-show / cancelled / opted out) refuses re-posts.
  Unknown status is rejected, never guessed.
- n8n patient-reply output → `POST /api/appointments/:id/reply`.
  Reply statuses map: `CONFIRMED_BY_PATIENT` → confirmed,
  `CANCELLED_BY_PATIENT` → cancelled (records `slot_released` +
  `waitlist_offer` backfill), `RESCHEDULE_REQUESTED` → rescheduled,
  `STAFF_HANDOFF_URGENT` → urgent_handoff (urgent flag set),
  `STAFF_HANDOFF` → staff_handoff, `CLARIFY` → clarify, `OPTED_OUT` → opted_out.
  Replies to final-state appointments are refused.
- Staff move appointments from the dashboard buttons, or via
  `POST /api/appointments/:id/status {"status":"checked_in"}`.
  Staff statuses: `confirmed`, `checked_in`, `completed`, `no_show`, `cancelled`,
  with guards — e.g. a cancelled appointment cannot be completed, completion
  requires check-in first, `needs_details` cannot be confirmed/checked in,
  and completed / no-show / cancelled / opted-out are final.
- `GET /api/appointments` (list + stats), `GET /api/stats`, `GET /api/events`
  (audit trail). Stats show booked, high-risk needing call, confirmed,
  cancelled, waitlist offers sent, and no-shows.
- Page auto-refreshes every 5s, so a new booking or patient reply appears
  without reloading — this is the top/bottom simulation surface for the
  system video. Times display in Asia/Karachi (PKT).
- No fees anywhere: the clinic system has no fee/price fields, so the
  dashboard invents none.

## Storage
SQLite `data.db` (override with `DB_PATH`): `appointments` table (patient,
service, time, duration, risk score/level/reasons, workflow + internal status,
reminder plan, patient confirmation/reply, staff alert/note, slot-released +
waitlist offer, urgent/opt-out flags, `is_sample`, timestamps) and an `events`
audit table (intake, patient replies, staff moves).

## Go-live notes
Replace the sample clinic config in the n8n workflow (services/hours) with the
client's real services and hours first; seed data is sample-only and labelled.
Live WhatsApp sending and reminder scheduling still need the client's
WhatsApp Business API number and a scheduler that posts intake/reply output
to this dashboard.

## Waitlist, staff tasks, stats (added)
- `waitlist` table: patients waiting for a slot. A cancelled/rescheduled slot is
  offered to the earliest waiting patient for that service as a **timed offer
  (30 min, matching the workflow)**; workflow-made offers (`waitlist_offer` in
  the reply payload) are recorded the same way. `POST /api/waitlist` adds a
  patient, `POST /api/waitlist/:id/accept` books the recovered slot as a
  confirmed appointment (`recovered_from_waitlist`), and
  `POST /api/waitlist/expire-offers` expires stale offers and passes the slot
  to the next waiting patient.
- `staff_tasks` table: high-risk intake auto-creates a confirmation-call task;
  `STAFF_HANDOFF_URGENT` / `STAFF_HANDOFF` replies auto-create urgent/normal
  handoff tasks. `POST /api/tasks/:id/done` completes one.
- Stats now also include today's appointments, active high-risk count, slots
  recovered via waitlist, open/urgent tasks, waitlist waiting/active offers,
  and no-show rate computed from recorded outcomes only
  (no-shows / (completed + no-shows); `null` until outcomes exist).
- Internal status names: booked, needs_confirmation_call, confirmed,
  rescheduled, cancelled, completed, no_show (plus checked_in, needs_details,
  staff_handoff, urgent_handoff, clarify, opted_out).
- Desktop shows appointments + staff-tasks/waitlist sidebar; mobile stacks.
