# COD RTO Recovery — owner dashboard

Zero-dependency Node dashboard (built-in `node:sqlite`). It mirrors the n8n
COD RTO Recovery workflow: a COD order is held until the customer confirms
on WhatsApp, so fake and impulse orders never reach the courier.

## Run

```bash
node seed.js     # sample orders, once
node server.js   # http://localhost:4176  (PORT env to change)
```

## Connect the workflow

- Workflow intake result → `POST /api/orders` (full workflow JSON)
- Customer reply / courier event result → `POST /api/orders/:order_id/update`
- Staff moves from the screen → `POST /api/orders/:order_id/status`

Unknown workflow statuses are rejected, never guessed. Order totals come
from the store's own order payload; the dashboard prices nothing.

## Views

- **Overview** — orders today, awaiting confirmation, high-risk held,
  confirmed value, return rate, open tasks, orders-by-stage chart, and the
  orders that need attention first.
- **Orders** — every order with risk score and the next staff action.
- **Tasks** — confirmation calls, call-before-return, restock.
- **Activity** — audit trail (only here, not duplicated elsewhere).

## Tests

```bash
node test.js
```
