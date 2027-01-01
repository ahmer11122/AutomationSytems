# School Fee Recovery — Ahmer Ali

Fee voucher, reminder and reconciliation system for Pakistani private
schools and academies. Built from the 2027-01-01 research file
(`automation-research-school-fee-2027-01-01.md`): vendor-reported 12–22%
of fees unpaid past the challan due date, manual challans, fragmented
cash / bank / JazzCash / Easypaisa channels, Excel tracking
(TaleemSuite, DIGIS — vendor figures, not our results).

## Pieces
- `build_workflow.py` — builds `school-fee-workflow.json` (importable n8n
  workflow, 16 nodes). Webhooks: `school-voucher`, `school-reminder`,
  `school-parent-reply`, `school-payment`.
- `test_workflow.js` — runs the actual code nodes from the workflow JSON.
- `dashboard/` — office dashboard (zero dependencies, Node `node:sqlite`),
  seed, tests. See `dashboard/README.md`.

## Rules the system enforces
- Amounts only from the school payload. A missing fee amount blocks
  sending and creates an office task; nothing is invented.
- Reminder ladder D-3 / due day / D+3 / D+10, suppressed when paid, opted
  out, already sent at that step, or paused by a dispute. Copy never
  threatens the child.
- Parent replies: 1 paid / 2 installment request / 3 wrong amount /
  HUMAN / STOP. "Paid" never auto-confirms money — office verification
  task first, receipt only after the office records the payment.
- Payment recorded by the office only (full or partial, channel recorded
  for reconciliation). Arrears carry forward to the next voucher. Late
  fine only if the school configured it, and the office can waive it.
- Payment options (JazzCash / Easypaisa / bank / cash) are listed only
  when the school provides them. Pakistani parent numbers validated in
  +92 / 03xx formats; amounts in PKR (Rs).

Live WhatsApp sending needs the school messaging API number and approved
templates at go-live; that step is not claimed here.
