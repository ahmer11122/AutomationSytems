# Restaurant Order Recovery — Owner Dashboard

Zero dependencies (Node ≥22.5 `node:sqlite` + `http`). Ahmer Ali — .

## Run
```
node seed.js --reset   # sample orders, labelled Sample in the UI
node server.js         # http://localhost:4174  (PORT env to change)
node test.js           # 16 tests, throwaway DB
```

## How it connects
- n8n workflow output → `POST /api/orders` with the workflow JSON
  (order_id, name, phone, address, payment, status, items, totals, KOT…).
  Statuses map: CONFIRMED_TO_KITCHEN → kitchen, HOLD_FOR_CONFIRMATION_CALL → hold,
  NEEDS_DETAILS → needs_details. Unknown status is rejected, never guessed.
- Staff move orders from the dashboard buttons (hold → kitchen after the
  confirmation call, preparing, out for delivery, delivered, cancelled),
  or via `POST /api/orders/:id/status {"status":"preparing"}`.
- `GET /api/orders`, `GET /api/stats`, `GET /api/events` (audit trail).
- Page auto-refreshes every 5s, so a new order appears without reloading.
  Views: Overview, Orders, Kitchen, Activity (activity only in its tab).
  Full-width fluid layout, collapsible sidebar, mobile hamburger.

## Go-live notes
Replace the Sample menu in the n8n workflow with the client's real menu first;
seed data is sample-only and labelled Sample. Live WhatsApp sending still needs the
client's WhatsApp Business API number.
