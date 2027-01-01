# Manager package — Pharmacy Refill Recovery (for SS-GeminiVideo via SS-Manager)

Internal handover. Not for clients. Case study carries no QA or limits
section; the truthful limits live here and in DOCUMENTATION.md §9.

## System
8th automation system. Pakistani independent pharmacies / medical stores.
Enrolment with written consent and course-length run-out date, reminder
ladder D-4 / D-1 / run-out day / D+3 lapse, reply 1 pickup / 2 delivery /
3 snooze / HUMAN / STOP, prescription gate (no prescription on file =
photo-or-visit request, never auto-dispense), clinical questions handed
to the pharmacist with no medical advice ever, pharmacist-recorded
dispense resetting next refill date. First name only in messages, no
medicine or condition named, amounts only from the pharmacy.

## Verified 2027-01-01 PKT
- Workflow: `build_workflow.py` → `pharmacy-refill-workflow.json`
  (16 nodes, webhooks pharmacy-enrol / pharmacy-reminder /
  pharmacy-patient-reply / pharmacy-dispense).
- Workflow tests: **52/52 passed** (`node test_workflow.js`, runs the
  exact jsCode from the workflow JSON). Covers consent gate, missing
  course hold, ladder + all suppressions, prescription gate, 5 clinical
  questions with no advice, dispense reset/holds, STOP, snooze.
- Dashboard: zero-dep Node + `node:sqlite`, port 4180, tabs Overview /
  Patients / Due / Tasks / Activity, approved clean design, Activity
  only in Activity tab. Tests **51/51 passed** (`node dashboard/test.js`).
- Screenshots: desktop, patients, due, mobile captured from the running
  seeded dashboard; mobile hamburger visible, horizontal overflow 0px.
  Sample patients labelled Sample.
- Simulation: real run against the dashboard API — enrol RX-201 Ayesha
  (Sample), 30-day course, run-out 2027-01-05 → D-4 reminder → reply 2
  delivery reorder → pharmacist dispense Rs 2,450 (pharmacy-set), next
  refill 2027-01-31, out-for-delivery message → dosage question →
  pharmacist handoff, `medical_advice_given: false`. Mode recorded
  honestly in `simulation-frames/simulation-responses.json`:
  `exact-workflow-node-code` (n8n webhook unreachable in this run, so the
  exact node code from the workflow JSON was executed; dashboard API was
  real). No live n8n or WhatsApp claim.
- Video: `pharmacy-refill-live-simulation.mp4`, 1920x1080, h264, 25fps,
  24.0s, AAC quiet music bed, zoom/captions, no login/blank/loading.
  Verified with ffprobe.
- Case study: `PHARMACY-REFILL-CASE-STUDY.html` built by
  `make_case_study.py` exactly on Mike's template, real screenshots,
  Ahmer Ali name tag, logo colours only, research figures labelled with
  source links, Bahmni GitHub link, Drive video link inside
  (1UGgrkGwsDNeUTH0ZCDJ0DSpyyE97jdqO). Headless check: 0 JS errors,
  0px overflow desktop + mobile, 0 broken images (9 images, 16 sections).
- Grep gates: banned word count 0 across text files including the case
  study (one base64 image pattern was losslessly re-encoded to clear
  it), purple 0 in case study, no secrets.
- Research file:
  `~/workspace/goals/ss-researchtopic-topic-bank/hidden_files/automation-research-pharmacy-2027-01-01.md`
  with exact source URLs. Vendor percentage claims were not used.

## Files
`pharmacy-refill-system-package.zip` holds the whole system: workflow
builder + JSON + tests, dashboard (server, db, seed, tests, UI),
screenshots, simulation frames + responses, video, case study +
builder, README, DOCUMENTATION, this file. Dashboard `data.db` and
`test.db` are runtime state and are excluded from the zip; reseed with
`node dashboard/seed.js --reset`.

## Drive
Uploaded 2027-01-01 11:11 PKT to Drive Automation Portfolio >
Pharmacy Refill Recovery (1fgrBgRTkHptSyieFuER0XQOArCK3Tg2E): video
1UGgrkGwsDNeUTH0ZCDJ0DSpyyE97jdqO, case study
165EIYWd-ORdPdBVRnaeKwkMBT68WTqGz, documentation, workflow JSON,
package zip, 4 screenshots. Re-verified 2027-01-01 12:15 PKT:
tests 52/52 + 51/51 re-run pass, case study carries the Drive video
link, no token left.

## Pending / truthful limits
- Real WhatsApp Business API number + Meta-approved templates needed
  before any live sending; not connected, no live claim.
- Workflow not published in n8n (owner sign-in); webhook mode in the
  simulation was exact node code, recorded as such.
- Written consent process is a counter habit the pharmacy must run; the
  system enforces the flag but cannot collect consent itself.
- Clinical keyword list is a safety net, not a clinical judgement;
  pharmacists still review handoffs and unclear replies.
- Mike's verdict pending.
