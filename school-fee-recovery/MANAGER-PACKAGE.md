# Manager package — School Fee Recovery (for SS-GeminiVideo via SS-Manager)

Date: 2027-01-01 (Asia/Karachi) · From: SS-ResearchTopic

## System
Fee voucher, reminder and reconciliation automation for Pakistani
private schools and academies. School sends a voucher; system validates
the parent number and every school-set amount, then sends one clear
WhatsApp message — fee-line breakdown, sibling discount, arrears carried
forward, total, due date, and only the payment options the school
configured (JazzCash / Easypaisa / bank / cash) — reply 1 paid, 2 need
time (installment request), 3 wrong amount, HUMAN, STOP. A missing fee
amount blocks sending and raises an office task (no invented amount).
Reminder ladder D-3 / due day / D+3 / D+10, suppressed when paid, opted
out, already sent at that step, or paused by a dispute; copy never
threatens the child, and D+10 raises an urgent office call task. Parent
replying "paid" never confirms money: office verification task first,
receipt only after the office records the payment (full or partial,
channel recorded for reconciliation). Balance left carries forward to
the next voucher; overpayment becomes next-voucher credit. Late fine
only if the school configured it, waivable by the office. Research
figures used in the package are vendor-reported and labelled as such
(TaleemSuite, DIGIS, WA.Expert, Kliovo Edu, RollCall) — not our results.

## Verified 2027-01-01 PKT
- Workflow `school-fee-workflow.json`: 16 nodes, 4 webhooks
  (school-voucher, school-reminder, school-parent-reply, school-payment),
  import-ready. Tests 43/43 on exact jsCode. Not published in n8n
  (owner sign-in blocker) — no live claim.
- Dashboard (Overview / Students / Overdue / Tasks / Activity) on
  Mike's approved clean design. Tests 44/44. Sample students labelled.
  Mobile hamburger visible, 0 horizontal overflow; Activity only in the
  Activity tab.
- Simulation run for real (exact workflow node code + real dashboard
  API; n8n webhook unreachable, mode recorded in
  `simulation-frames/simulation-responses.json`): FEE-201 Rs 11,000 HOT
  (tuition Rs 6,500 + transport Rs 2,000 − sibling discount Rs 500 +
  arrears Rs 3,000, Sample) → D-3 reminder → parent replies 1, paid
  claim pending verification, money not confirmed, no receipt → office
  records Rs 5,000 cash, receipt RCPT-201 with balance left Rs 6,000 →
  parent replies 2, installment Rs 3,000 + Rs 3,000 for office approval.
  Edited 24s video (1920×1080, h264 + quiet music), zoom/cuts/captions,
  no login/blank/loading frames.
  Drive: https://drive.google.com/file/d/11AqReZcoBaZsScjCZSNbttxayy6t2EcW/view?usp=sharing
- Case study `SCHOOL-FEE-CASE-STUDY.html` on Mike's template exactly:
  real screenshots, Ahmer Ali tag, English, logo colours only,
  vendor-reported research labelled, no internal QA wording. Video link
  inside as `VIDEO_LINK` token (×4) for the Drive link to replace.
  Headless check: 0 JS errors, 0 overflow desktop + mobile, 16 sections,
  0 broken images.
- Banned-word grep 0 (case-insensitive, all text files incl. case
  study); purple 0 in case study.

## Files
Case study, DOCUMENTATION.md, README.md, workflow JSON + builder +
tests, dashboard/ (Node + SQLite), screenshots/ (desktop, students,
overdue, mobile), simulation-frames/ (6 frames + slides + responses),
school-fee-live-simulation.mp4, school-fee-system-package.zip.

## Drive
Automation Portfolio > School Fee Recovery: https://drive.google.com/drive/folders/1BhU66gAMJ7n0BGLnknifOdA4b1BImXjE
(video link inserted in case study; package uploaded 2027-01-01).

## Pending
n8n publish/canvas owner sign-in; go-live needs the school's WhatsApp
Business API number + approved templates and its own fee structure /
payment options configured; GitHub after Mike connects Git.
