# Pharmacy Refill Recovery — pharmacy dashboard

Ahmer Ali — . Zero dependencies: Node `node:sqlite`
plus the built-in HTTP server. Sample patients are labelled **Sample** in
the UI; real patients arrive from the n8n workflow.

## Run
```
node seed.js --reset   # sample patients, labelled Sample
node server.js         # http://localhost:4180  (PORT env to change)
node test.js           # 51 tests against a throwaway database
```

## Tabs
- **Overview** — active patients, due in 4 days, lapsed refills, reorders
  to prepare, pharmacist handoffs, open tasks; patients by status (one
  chart); needs-attention list.
- **Patients** — every enrolled patient: course length, consent,
  prescription state, priority with reasons, reminders sent, next refill.
- **Due** — patients running out within 4 days and lapsed refills,
  soonest first. Snoozed and no-consent patients are excluded.
- **Tasks** — prepare refill, prescription needed, pharmacist handoff,
  lapse call, held enrolment. Activity never appears here.
- **Activity** — the audit trail, only here.

## n8n wiring
- Enrolment output → `POST /api/patients`
- Reminder output → `POST /api/patients/:id/reminder`
- Patient reply output → `POST /api/patients/:id/reply`
- Dispense output → `POST /api/patients/:id/dispense`
- `GET /api/overview`, `GET /api/stats`, `GET /api/events`,
  `POST /api/tasks/:id/done`

Unknown workflow statuses are rejected. A reorder never moves the next
refill date; only a pharmacist-recorded dispense does. No medicine or
condition name is stored for messaging, and amounts come from the
pharmacy only.
