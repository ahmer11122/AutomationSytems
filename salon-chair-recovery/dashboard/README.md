# Salon Chair Recovery — dashboard

Ahmer Ali — . Owner dashboard for the Salon Chair
Recovery system: bookings, freed slots recovered from the waitlist,
reminders, staff tasks and activity. Zero dependencies — Node built-in
`node:sqlite` + `http` (Node >= 22.5).

## Run

```sh
node seed.js --reset   # sample data, labelled Sample in the UI
node server.js         # http://localhost:4219  (PORT env to change)
node test.js           # dashboard tests (throwaway test.db)
```

## How it connects

The n8n workflow posts each step here; the dashboard applies the same
rules engine (`../engine.js`) the workflow uses, so both agree:

| Event | Endpoint |
|---|---|
| New booking | `POST /api/appointments` |
| Reminder sent | `POST /api/appointments/:id/reminder` `{kind:"T-24h"\|"T-2h"}` |
| Client reply | `POST /api/appointments/:id/reply` `{text}` |
| No-show | `POST /api/appointments/:id/no-show` |
| Visit completed | `POST /api/appointments/:id/complete` |
| Waitlist join | `POST /api/waitlist` |
| Waitlist claim | `POST /api/appointments/:id/claim` `{waitlist_id}` |
| Menu row | `POST /api/menu` |
| Task done | `POST /api/tasks/:id/done` |

## Rules the dashboard enforces

- Prices come only from the salon's menu table; a missing row shows
  "Staff quote", never a guessed price.
- A cancel or no-show frees the slot and offers it to matching waitlist
  clients (same service family, stylist preference, time window).
  First YES locks the slot inside a transaction — no double-booking.
- Complaints, allergy reports and party bookings go to staff as urgent
  tasks; no automated reply is sent.
- STOP opts the client out everywhere, including the waitlist.
- Repeat no-shows (2+) raise a deposit-decision task for staff.
  The system never charges anything.
- Activity appears only in the Activity tab, never duplicated in Tasks.
