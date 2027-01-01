# Auto Repair Estimate Recovery — owner dashboard

Ahmer Ali. Zero dependencies: Node `node:sqlite` + http.

## Run
```
node seed.js --reset   # sample data, labelled Sample in the UI
node server.js         # http://localhost:4177 (PORT env to change)
node test.js           # 34 tests against a throwaway DB
```

## Tabs
Overview / Estimates / Deferred / Tasks / Activity. Activity shows only in
the Activity tab. Full-width layout, collapsible sidebar, mobile hamburger.

## n8n wiring
- Estimate intake output -> `POST /api/estimates`
- Approval reply output -> `POST /api/estimates/:id/approval`
- Follow-up output -> `POST /api/estimates/:id/followup`
- Job completion output -> `POST /api/estimates/:id/complete`
- Owner books deferred work in -> `POST /api/estimates/:id/book-deferred`
- Complete a task -> `POST /api/tasks/:id/done`

Unknown workflow statuses are rejected, never guessed. Every price comes
from the shop; a missing price holds the estimate. The billing guard allows
an invoice only up to the approved total. Deferred work carries dated
14-day photo-text and 42-day final-call follow-ups, suppressed once booked
or opted out. Sample line prices use sourced US invoice medians (ARI 2026);
live prices are always the shop's own.

Live WhatsApp/SMS sending needs the business messaging API number and
approved templates at go-live.
