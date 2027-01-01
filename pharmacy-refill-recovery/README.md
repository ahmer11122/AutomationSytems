# Pharmacy Refill Recovery — Ahmer Ali

Refill reminder, reorder and pharmacist handoff system for Pakistani
independent pharmacies and medical stores. Built from the 2027-01-01
research file (`automation-research-pharmacy-2027-01-01.md`): published
Pakistani studies report 85% actual low adherence in Karachi chronic
patients vs 40% perceived by physicians, and 85.5% low adherence in
northwest Pakistan cardiac patients with forgetting at 83.5% and lack of
reminder support at 39.3% (study findings, not our results).

## Pieces
- `build_workflow.py` — builds `pharmacy-refill-workflow.json` (importable
  n8n workflow, 16 nodes). Webhooks: `pharmacy-enrol`,
  `pharmacy-reminder`, `pharmacy-patient-reply`, `pharmacy-dispense`.
- `test_workflow.js` — runs the actual code nodes from the workflow JSON
  (52 tests).
- `dashboard/` — pharmacy dashboard (zero dependencies, Node
  `node:sqlite`, port 4180), seed, tests (51). See `dashboard/README.md`.
- `PHARMACY-REFILL-CASE-STUDY.html` — portfolio case study on the Smart
  Solutions template, real screenshots inside.
- `pharmacy-refill-live-simulation.mp4` — recorded run: enrolment, D-4
  reminder, delivery reorder, pharmacist dispense with next refill date
  reset, clinical question handed to the pharmacist.

## Rules the system enforces
- First name only in patient messages; no medicine or condition name is
  ever named or invented. Written consent is required before any
  reminder; STOP works instantly.
- Run-out date comes from course length. A missing course length or
  missing consent blocks enrolment messaging and creates a pharmacy task.
- Reminder ladder D-4 / D-1 / run-out day / D+3 lapse, suppressed when
  refilled, opted out, no consent, already sent that step, paused or
  snoozed.
- Patient replies: 1 reorder pickup / 2 reorder delivery / 3 not now /
  HUMAN / STOP. Any medical, dosage, side-effect or pregnancy question
  hands to the pharmacist — the system gives no medical advice, ever.
- A prescription-required refill without a prescription on file is never
  auto-dispensed; the patient is asked for a prescription photo or a
  visit. Dispensing is recorded by the pharmacist only and resets the
  next refill date to dispense date + course days. Refill amounts appear
  only when the pharmacy itself provides them.

Live WhatsApp sending needs the pharmacy WhatsApp Business API number
and approved Meta templates at go-live; that step is not claimed here.
