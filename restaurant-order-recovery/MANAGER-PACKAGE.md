# Manager package — Restaurant WhatsApp Order Recovery (for SS-GeminiVideo via SS-Manager)

Date: 2027-01-01 (Asia/Karachi) · From: SS-ResearchTopic

## System
WhatsApp order recovery for restaurants. Order intake validates phone,
address, items against the menu config, quantity and minimum order, and
totals the order with delivery fee. First-time or large COD orders are
HELD for a staff confirmation call before cooking (fake-order guard);
confirmed orders go to the kitchen with a KOT and order number, and the
customer gets confirmation plus status messages (accepted / preparing /
out for delivery / delivered / cancelled). Invalid orders get the exact
missing-details list; nothing half-written reaches the kitchen. HUMAN
handoff and exact STOP opt-out included. Sample menu/prices are labelled
Sample; the client's real menu replaces them at go-live.

## Verified (rechecked 2027-01-01 06:56 PKT)
- Workflow `restaurant-workflow.json`: 10 nodes, tests 14/14 on exact
  jsCode. Live webhook tests passed 2026-12-31 (workflow
  SrrP1mWGXhVku0fA): normal COD CONFIRMED_TO_KITCHEN PKR 1,170 Sample,
  first-time COD HOLD_FOR_CONFIRMATION_CALL, invalid NEEDS_DETAILS,
  status OUT_FOR_DELIVERY. Canvas screenshot blocked on n8n owner
  sign-in — no live-canvas claim.
- Dashboard (Overview / Orders / Kitchen / Activity) on Mike's approved
  clean design, Activity only in Activity tab, mobile checked.
  Tests 16/16.
- Simulation: first-time COD order PKR 1,170 held → confirmation call →
  released/preparing → out for delivery, exact workflow node code
  against real dashboard API. Edited video with zoom/cuts/music, no
  login/blank frames.
  Drive: https://drive.google.com/file/d/1Q43r7TJfDclh3dBiW3j1ocrDO0oiisla/view?usp=drivesdk
- Case study `RESTAURANT-CASE-STUDY.html` on Mike's template exactly:
  real screenshots, video link inside, Ahmer Ali tag, English, logo
  colours only, no internal QA wording.
  Drive: https://drive.google.com/file/d/1xnvuKTrJtdLGsBn0-YrdPXzT3fvyD1vp/view?usp=drivesdk
- Banned-word grep 0; purple 0 (outside historical live-evidence).

## Files
Case study, DOCUMENTATION.md, workflow JSON + builder + tests,
dashboard/ (Node + SQLite), screenshots/, simulation-frames/,
restaurant-live-simulation.mp4, restaurant-system-package.zip.

## Drive
Automation Portfolio > Restaurant (folder 14ppfAJYCRi5E_eahWaejkv_iYsplLNxS):
case study, documentation, video, workflow, package zip, screenshots.

## Pending
n8n canvas owner sign-in; go-live needs client's WhatsApp Business API
number + real menu/prices; GitHub after Mike connects Git.
