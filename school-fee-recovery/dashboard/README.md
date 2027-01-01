# School Fee Recovery — office dashboard

Ahmer Ali — . Zero dependencies: Node `node:sqlite` + http.

## Run
```
node seed.js --reset   # sample data, labelled Sample in the UI
node server.js         # http://localhost:4178 (PORT env to change)
node test.js           # dashboard tests against a throwaway DB
```

## Tabs
Overview / Students / Overdue / Tasks / Activity. Activity shows only in
the Activity tab. Full-width layout, collapsible sidebar, mobile hamburger.

## n8n wiring
- Voucher intake output -> `POST /api/vouchers`
- Reminder ladder output -> `POST /api/vouchers/:id/reminder`
- Parent reply output -> `POST /api/vouchers/:id/parent-reply`
- Office payment output -> `POST /api/vouchers/:id/payment`
- Complete a task -> `POST /api/tasks/:id/done`

Unknown workflow statuses are rejected, never guessed. Every amount comes
from the school; a missing amount holds the voucher and raises an office
task. A parent replying "paid" only raises a verification task — the
balance moves and a receipt goes out only after the office records the
payment. Disputes and complaints pause reminders; the D+10 reminder raises
an urgent office call task. Sample amounts in the seed are illustrative
school-set figures, labelled Sample.

Live WhatsApp sending needs the school messaging API number and approved
templates at go-live.
