# Manager package — Clinic No-Show Recovery (for SS-GeminiVideo via SS-Manager)

Date: 2026-12-31 (Asia/Karachi) · From: SS-ResearchTopic

## System
Clinic appointment no-show recovery for Pakistani clinics. Every booking is
checked (valid Pakistan mobile, a service the clinic offers, future time inside
clinic hours), risk-scored for no-show likelihood, and given two-way WhatsApp
reminders the patient answers with one digit: 1 confirm, 2 reschedule,
3 cancel. A cancelled or rescheduled slot is offered automatically to the next
suitable waitlist patient with a 30-minute expiry. High-risk bookings create a
staff confirmation-call task. Anything medical, or any request for a person,
goes straight to clinic staff — the system books visits, never gives medical
advice, and never quotes a fee.

## Verified 2026-12-31 22:56 PKT (locked design rules check + cleanup)
- Dashboard on the approved clean design: full-width fluid, collapsible
  sidebar + mobile hamburger, English short labels, flat ink #15301D / lime
  logo colours, hairline rows, one chart (appointments by status), Activity
  only in the Activity tab. Views: Overview / Appointments / Waitlist /
  Tasks / Activity. Desktop and mobile screenshots visually checked.
- Old draft case study removed locally (it was never on Drive); the final
  `CLINIC-CASE-STUDY.html` is the only case study. Documentation reference
  updated to the final file.
- Banned word: 0 hits across software, scripts, docs, case study and the
  dashboard database (database reseeded fresh; sample rows labelled Sample).
  Off-brand colour: none.
- Case study `CLINIC-CASE-STUDY.html` on Mike's template: real dashboard
  screenshots embedded, Ahmer Ali name tag, English, ink/lime, video link
  inside, no internal wording, no invented prices or results.
- Video `clinic-live-simulation.mp4` (16s): booking risk-scored, cancel to
  waitlist offer to slot recovered, dashboard updating. No login/loading/
  blank frames.
- Tests re-run this hour: workflow 16/16, dashboard 50/50.

## Files in this folder
- `CLINIC-CASE-STUDY.html` — case study on Mike's template
- `DOCUMENTATION.md` — company-level usage/setup documentation
- `clinic-workflow.json` — n8n workflow, 10 nodes, import-ready
  (live in local n8n as `WPJiVTFiNJS2b4fk`; live webhook evidence in
  `live-evidence/live-webhook-tests.txt`)
- `dashboard/` — staff dashboard + SQLite DB (Node, zero dependencies)
- `screenshots/` — dashboard desktop / appointments / mobile
- `simulation-frames/` — simulation frames + responses
- `clinic-live-simulation.mp4` — edited simulation video
- `clinic-system-package.zip` — full package

## Drive
Automation Portfolio > Clinic No-Show Recovery
(folder `1IzrvoGPZ6Gwt_HjnO3q7ZFdu5kfFNY8-`): case study, documentation,
workflow, dashboard screenshots, video, manager package, package zip,
live webhook evidence.

## Pending (honest status)
- Go-live needs the clinic's WhatsApp Business API number with Meta-approved
  templates, and the clinic's real services/hours replacing the labelled
  sample configuration.
- GitHub upload after Mike connects Git (git-ready package prepared locally).
