# Manager package — Salon Chair Recovery (for SS-GeminiVideo via SS-Manager)

Internal handover. Not for clients. Case study carries no QA or limits
section; the truthful limits live here and in DOCUMENTATION.md.

## System
9th automation system. Salons / parlours (Pakistan first). Booking intake
with price only from the salon's own menu, reminders T-24h and T-2h with
CONFIRM / CANCEL / RESCHEDULE / STOP incl. Roman Urdu replies, late cancel
offered to matching waitlist clients in join order (30-minute offer, first
claim locks the chair, double-claim rejected), rebook nudges per service
interval, lapsed win-back capped at 2 touches, 2+ no-shows flag a staff
deposit decision (never auto-charged), complaint/allergy/bridal/party
replies hand to staff urgent, STOP opt-out, quiet hours 21:00-09:00.

## Verified 2027-01-01 PKT
- Workflow: build_workflow.py -> salon-chair-workflow.json (27 nodes,
  webhooks salon-booking / salon-reminder / salon-client-reply /
  salon-claim / salon-rebook-winback; reminder check every 15 min,
  rebook/win-back daily 10:00).
- Tests: engine 31/31, workflow 108/108 (exact jsCode from workflow JSON),
  dashboard 34/34. Dashboard zero-dep Node + node:sqlite, port 4219,
  approved clean design, Activity only in Activity tab, mobile checked.
- Simulation: real dashboard API run — booking SAL-201 Rs 3,000 salon menu
  price, deposit_charged false -> T-24h reminder -> "Nahi aa sakti" cancel
  -> waitlist offer WL-1 -> claim locks chair, double claim HTTP 409 ->
  allergy reply urgent staff handoff. Mode exact-workflow-node-code
  recorded in simulation-frames/simulation-responses.json (n8n webhook
  unreachable). No live n8n or WhatsApp claim.
- Video: salon-chair-live-simulation.mp4, 24s, 1920x1080, zoom, music,
  real dashboard frames, no login/blank/loading.
- Case study: SALON-CHAIR-CASE-STUDY.html exactly on Mike's template,
  real screenshots, Ahmer Ali tag, logo colours only, research labelled
  with sources (Zenoti/Fresha/Boulevard/Phorest, Pakistan menu prices as
  labelled examples), Drive video link inside x4. Desktop+mobile
  screenshots checked, overflow 0px.
- Grep gates: banned word 0, purple 0, pharmacy leftovers 0.
- Research: ~/workspace/goals/ss-researchtopic-topic-bank/hidden_files/automation-research-salon-2027-01-01.md

## Files
salon-chair-system-package.zip holds the whole system. Dashboard data.db /
test.db runtime state excluded; reseed with node dashboard/seed.js --reset.

## Drive
Drive Automation Portfolio > Salon Chair Recovery
(1of0nKkXpaMOK7Oxip5J7gPqhwuk9YcCW): video
1_cZ8UkcLCmKbAbPaBmBnx52rBOZfHfOn, case study, documentation, manager
package, workflow JSON, package zip, screenshots.

## Pending / truthful limits
- Real WhatsApp Business API number + Meta templates before live sending.
- Workflow not published in n8n (owner sign-in, no password reset).
- Salon real menu prices must be loaded; missing menu row = staff quote.
- Deposit policy is staff decision; system only flags.
- Mike's verdict pending.
