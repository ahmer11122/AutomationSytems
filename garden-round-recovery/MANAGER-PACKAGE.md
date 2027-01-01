# Manager package — Garden Round Recovery (for SS-GeminiVideo via SS-Manager)

Date: 2027-01-01 (Asia/Karachi) · From: SS-ResearchTopic

## System
Recurring-round automation for gardening / lawn-care businesses
(Australia market rates, sourced indicative). Quote requests are answered
instantly with an honest price range and priority-scored for the owner
(HOT/WARM/STANDARD with reasons); large blocks get no invented price —
owner prices from photos. Round members confirm each visit the day
before (1 confirm / 2 skip this visit, round stays booked, no charge /
3 reschedule); weather/crew bumps reach the customer first with the new
day. Billing guard: invoice only for a completed visit with photo
proof, otherwise held/blocked and the customer is told first. Complaint
→ urgent owner alert, HUMAN handoff, STOP opt-out, unclear replies
clarified, never guessed. Review request after completed visits.

## Verified 2027-01-01 01:56–02:10 PKT
- Workflow `garden-workflow.json`: 13 nodes, 3 webhooks (garden-quote,
  garden-round-reply, garden-visit-complete), import-ready. Tests 21/21
  on the exact jsCode in the JSON. Not published in n8n (owner sign-in
  blocker, unchanged) — no live claim.
- Dashboard (Overview / Round / Quotes / Tasks / Activity) on Mike's
  approved clean design: full-width fluid, English short labels, flat
  ink/lime, hairline rows, one chart, collapsible sidebar + mobile
  hamburger, Activity only in Activity tab. Tests 38/38. Desktop +
  mobile screenshots visually checked; sample customers labelled Sample.
- Live simulation run for real (exact workflow node code + real
  dashboard API, mode recorded in simulation-frames/simulation-responses.json):
  quote GRD-MYC1QJ3Z HOT 80 A$75/visit → booked on round → reply 1
  confirmed → completed with photo proof, invoice allowed. Edited 20s
  video with zoom, cuts, captions, music; no login/loading/blank.
  Drive: https://drive.google.com/file/d/1henR9UxsIM7ujuylUBUxfFWSNi98oGDN/view?usp=drivesdk
- Case study `GARDEN-CASE-STUDY.html` on Mike's own template exactly:
  real screenshots embedded, video link inside (×3), Ahmer Ali name tag,
  English, logo colours only, research + sourced AU rates labelled,
  no internal QA/limits wording. Desktop + mobile screenshots checked,
  flow animation clicked through with zero JS errors.
- Banned word grep 0 across software/docs/case study; off-brand colour 0.

## Files in this folder
- `GARDEN-CASE-STUDY.html` — case study on Mike's template
- `DOCUMENTATION.md` — company-level usage/setup documentation
- `garden-workflow.json` + `build_workflow.py` + `test_workflow.js`
- `dashboard/` — owner dashboard + SQLite (Node, zero dependencies)
- `screenshots/` — dashboard desktop / quotes / mobile, case study
  desktop / mobile
- `simulation-frames/` — frames + recorded responses
- `garden-live-simulation.mp4` — edited simulation video
- `garden-system-package.zip` — full package

## Drive
Automation Portfolio > Garden Round Recovery
(folder `17OSZSa70NyQvgMiWC4Otz7Ekq6tHfSrq`): video, case study,
documentation, workflow, screenshots, manager package, package zip.

## Pending (honest status)
- n8n publish/canvas behind owner sign-in (same known blocker).
- Go-live needs the business's WhatsApp Business API number with
  approved templates, its real round, and its own price list replacing
  the sourced indicative ranges.
- GitHub upload after Mike connects Git.
