# Manager package — House Cleaning Revenue Recovery (for SS-GeminiVideo via SS-Manager)

Date: 2026-12-31 (Asia/Karachi) · From: SS-ResearchTopic

## System
House-cleaning missed-call / enquiry recovery: instant reply, intent scoring
(HOT/WARM/OWNER), instant rate-card quote, Day 1/3/7 follow-up (stops on reply),
job-completed Google review + recurring-plan offer, complaints to owner only,
STOP respected. Rates: Australia market average AUD, researched 2026-12-30
(HIREtrades / Simply Maid 2026); 3 bed / 2 bath = A$210 one-time,
A$189 fortnightly. Client's own rates replace these at go-live.

## Cleanup done 2026-12-31 20:56 PKT (locked design rules)
- Dashboard rebuilt on the approved clean design: full-width fluid,
  collapsible sidebar + mobile hamburger, English short labels, flat
  ink #15301D / lime logo colours, hairline rows, one chart, Activity only
  in the Activity tab. Views: Overview / Leads / Jobs / Activity.
  Sample leads labelled Sample (`is_sample`). Mobile overflow 0px every tab.
- Banned word and off-brand colour removed from all software/scripts/docs
  (historical live-evidence untouched). Grep outside live-evidence: 0.
- Case study rebuilt on Mike's template: `HOUSE-CLEANING-CASE-STUDY.html`
  (real n8n canvas + dashboard screenshots embedded, owner avatar,
  Ahmer Ali name tag, video links inside). Old V2/portfolio HTML removed.
- Fresh simulation: missed call (Sample customer Ava) -> HOT 95 ->
  A$189 fortnightly quote -> dashboard quoted -> booked -> completed ->
  review request. Honest mode: n8n webhook not reachable in this instance
  (fetch failed; owner sign-in pending, no reset attempted), so the exact
  workflow node code ran against the real dashboard API.
- Video rebuilt: `house-cleaning-live-simulation.mp4` (20s, section cuts,
  zoompan, music bed, ink/lime, no login/loading/blank frames), updated in
  place on Drive keeping the same file ID.
- Tests: workflow 20/20, dashboard 19/19.

## Files in this folder
- `HOUSE-CLEANING-CASE-STUDY.html` — case study on Mike's template
- `DOCUMENTATION.md` — company-level usage/setup documentation
- `house-cleaning-workflow.json` — n8n workflow, 12 nodes, import-ready
- `dashboard/` — owner dashboard + SQLite DB (Node 22.5+, zero dependencies)
- `screenshots/` — dashboard desktop / leads / mobile + case study renders
- `n8n-canvas.png` — real n8n canvas
- `house-cleaning-live-simulation.mp4` — 20s simulation, Drive
  1Grp4SbVLN-aUWnJop_CilBJYAAUUSoKl, linked inside the case study
- `house-cleaning-walkthrough-v2.mp4` — walkthrough, Drive
  1TC_ffqpCZz1PbEcZ85lQgjuax4waxJrN, linked inside the case study
- `house-cleaning-system-package.zip` — full package

## Verified
- Local n8n was live and workflow published in an earlier run; real webhook
  tests passed then (evidence in live-evidence/). This run's simulation used
  exact node code because n8n was unreachable — stated plainly above.
- Dashboard, case study and video visually checked this run.

## Pending
- n8n owner sign-in (re-publish / fresh canvas if needed).
- WhatsApp Business API / SMS channel + templates at go-live, client's own
  rate card, Google review link.
- GitHub upload: Mike connects Git.
- Old raw recording `house-cleaning-workflow-live.mp4` was rejected by Mike —
  do not present as final.
