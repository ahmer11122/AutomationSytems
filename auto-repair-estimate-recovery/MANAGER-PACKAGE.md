# Manager package — Auto Repair Estimate Recovery (for SS-GeminiVideo via SS-Manager)

Date: 2027-01-01 (Asia/Karachi) · From: SS-ResearchTopic

## System
Estimate-approval recovery for independent auto repair shops (US market,
sourced indicative prices). Shop sends an estimate; system validates and
tiers it (safety / soon / watch), sends one clear message with photo note
and shop-set prices — reply 1 approve all, 2 safety only, 3 not now,
HUMAN, STOP. A line with no price blocks sending (no invented price).
Deferred work gets a 14-day photo text and 42-day final call, suppressed
if booked/opted out. Billing guard: invoice only up to the approved
total; unapproved extras block the invoice and alert the owner before
the customer is billed. Pickup message, review request, next-service
reminder. Complaint → urgent owner alert, unclear replies clarified.

## Verified 2027-01-01 04:56–06:02 PKT
- Workflow `auto-repair-workflow.json`: 16 nodes, 4 webhooks (estimate,
  approval reply, follow-up, job complete), import-ready. Tests 23/23
  on exact jsCode. Not published in n8n (owner sign-in blocker) — no
  live claim.
- Dashboard (Overview / Estimates / Deferred / Tasks / Activity) on
  Mike's approved clean design. Tests 34/34. Sample customers labelled.
- Simulation run for real (exact workflow node code + real dashboard
  API): EST-MYC846J3 $758 HOT → reply 2 safety-only $378, deferred $380
  → billing guard blocked $463 ($85 over) → corrected $378 ready for
  pickup. Edited 20s video, zoom/cuts/captions/music, no login/blank.
  Drive: https://drive.google.com/file/d/1noVB_dZMrKE7XNg9rOh4N2FEhtPoc_2T/view?usp=drivesdk
- Case study `AUTO-REPAIR-CASE-STUDY.html` on Mike's template exactly:
  real screenshots, video link inside (×4), Ahmer Ali tag, English,
  logo colours only, sourced US research/prices labelled indicative,
  no internal QA wording. Headless check: 0 JS errors, 0 overflow.
- Banned-word grep 0; banned-colour grep 0.

## Files
Case study, DOCUMENTATION.md, workflow JSON + builder + tests,
dashboard/ (Node + SQLite), screenshots/, simulation-frames/,
auto-repair-live-simulation.mp4, auto-repair-system-package.zip.

## Drive
Automation Portfolio > Auto Repair Estimate Recovery
(folder 1JB7ENJJrohpCYiw0wj3PgdxstgJ6ZK8s): video, case study,
documentation, workflow, manager package, package zip.

## Pending
n8n publish/canvas owner sign-in; go-live needs shop's WhatsApp/SMS
API + templates and its own price list; GitHub after Mike connects Git.
