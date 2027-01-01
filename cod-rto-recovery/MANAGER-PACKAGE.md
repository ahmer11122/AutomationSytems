# Manager package — COD RTO Recovery (for SS-GeminiVideo via SS-Manager)

Date: 2026-12-31 (Asia/Karachi) · From: SS-ResearchTopic

## System
Pakistan Shopify/WooCommerce cash-on-delivery return (RTO) recovery. Every COD
order is held at a dispatch gate: the customer gets a WhatsApp message with
the exact amount and address and replies 1 confirm, 2 cancel, 3 fix address.
Only confirmed orders are released for packing/dispatch. Orders are risk-scored
(past refusals, weak address, burst orders from one number, high value);
high-risk orders create a staff call task. After dispatch, a failed delivery
attempt triggers a same-day recovery message; a second failed attempt creates
a staff call before the parcel returns. Delivered/refused outcomes are recorded
so the next order from the same number is scored with real history. Order
totals always come from the store's own order payload — the system prices
nothing and invents no fee.

## Verified 2026-12-31 21:56 PKT (locked design rules check)
- Dashboard on the approved clean design: full-width fluid, collapsible
  sidebar + mobile hamburger, English short labels, flat ink #15301D / lime
  logo colours, hairline rows, one chart (orders by stage), Activity only in
  the Activity tab. Views: Overview / Orders / Tasks / Activity. Desktop and
  mobile screenshots visually checked; mobile hamburger present, no overflow.
- Banned word: 0 hits across software, scripts, docs and case study.
  Off-brand colour: none in software (one doc comment in the video script
  states the rule; no such colour is used).
- Case study `COD-RTO-CASE-STUDY.html` on Mike's template: real dashboard
  screenshots embedded, Ahmer Ali name tag, English, ink/lime, video link
  inside, no internal/QA wording, no invented prices or results.
- Video `cod-rto-live-simulation.mp4` (24s): order held at gate -> confirmed
  -> out for delivery -> failed-attempt recovery -> delivered, dashboard
  updating. No login/loading/blank frames.
- Tests re-run this hour: workflow 23/23, dashboard 27/27.

## Files in this folder
- `COD-RTO-CASE-STUDY.html` — case study on Mike's template
- `DOCUMENTATION.md` — company-level usage/setup documentation
- `cod-rto-workflow.json` — n8n workflow, 13 nodes, import-ready
  (imported locally as `tsnVyHweZhpKYp7Q`, publish pending owner sign-in)
- `dashboard/` — owner dashboard + SQLite DB (Node, zero dependencies)
- `screenshots/` — dashboard desktop / orders / mobile + case study renders
- `simulation-frames/` — simulation frames + responses
- `cod-rto-live-simulation.mp4` — edited simulation video
- `cod-rto-system-package.zip` — full package

## Drive
Automation Portfolio > COD RTO Recovery
(folder `1QBkCg7U7w80CBqWE-ZNUvbPeJ_Eo3pKB`): case study, documentation,
workflow, dashboard screenshots, video, manager package, package zip.

## Pending (honest status)
- n8n owner sign-in: publish workflow + canvas screenshot. No reset attempted.
- Go-live needs the store's WhatsApp Business API number with Meta-approved
  templates, and the store's courier account/API for booking/tracking.
- GitHub upload after Mike connects Git (git-ready package prepared locally).
