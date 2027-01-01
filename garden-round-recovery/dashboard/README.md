# Garden Round Recovery — owner dashboard

Ahmer Ali. Zero dependencies: Node `node:sqlite` + `http`
(Node >= 22.5). Stores every quote and round visit the n8n workflow produces,
so the owner sees hot quotes, the round, held invoices and tasks in one place.

## Run

```bash
node seed.js --reset   # sample data, labelled Sample in the UI
node server.js         # http://localhost:4176
node test.js           # dashboard tests (throwaway test.db)
```

## How it connects

| n8n output | Endpoint |
|---|---|
| Quote request result (`QUOTE_SENT` / `NEEDS_DETAILS` / `OPTED_OUT`) | `POST /api/quotes` |
| Round reply result (`VISIT_CONFIRMED`, `VISIT_SKIPPED_ROUND_KEPT`, …) | `POST /api/visits/:id/reply` |
| Visit completion result (`VISIT_COMPLETED`, `COMPLETED_PHOTO_MISSING`, …) | `POST /api/visits/:id/complete` |
| Owner books a quote onto the round | `POST /api/quotes/:id/book` |
| Existing round member visit | `POST /api/visits` |

## Rules the dashboard enforces

- Unknown workflow statuses are rejected, never guessed.
- Large blocks carry no price until the owner quotes from photos — the
  dashboard shows "Owner to price" and raises a task. Indicative Australia
  ranges come from the workflow (sourced price guides), never invented here.
- Billing guard: an invoice is allowed only for a completed visit with photo
  proof. Photo-missing and not-completed visits hold the invoice and raise a
  task, even if a payload claims otherwise.
- Skipping one visit keeps the recurring round and its next date; a skipped
  visit can never be billed.
- Complaints raise an urgent owner task; hot quotes and reschedule requests
  raise normal tasks.
