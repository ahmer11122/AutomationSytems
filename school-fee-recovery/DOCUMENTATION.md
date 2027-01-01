# School Fee Recovery — Documentation

Ahmer Ali — . Fee voucher, reminder and reconciliation
automation for Pakistani private schools and academies: one clear WhatsApp
fee voucher with the full breakdown, a reminder ladder that stops the
moment it should, parent replies handled safely, and a receipt that only
goes out after the office has verified and recorded the money. Sample
students in this package are labelled **Sample** everywhere they appear.
Sample amounts are illustrative school-set figures for the seed and the
recorded run only; in live use every amount comes from the school.

![Office dashboard](screenshots/dashboard-desktop.png)
![Students view](screenshots/dashboard-students.png)
![Overdue view](screenshots/dashboard-overdue.png)
![Mobile dashboard](screenshots/dashboard-mobile.png)

Watch the system run: `school-fee-live-simulation.mp4` in this package —
voucher FEE-201 sent with breakdown (tuition Rs 6,500 + transport
Rs 2,000 − sibling discount Rs 500 + arrears carried Rs 3,000 = total
Rs 11,000, Sample), D-3 reminder, parent replies **1** (paid) and gets an
office verification task — money is **not** auto-confirmed — the office
records Rs 5,000 cash, a receipt goes out with balance left Rs 6,000, and
the parent then replies **2** for an installment plan (Rs 3,000 +
Rs 3,000) for office approval. The dashboard updates at every step.

## 1. What this system does, in one paragraph

Fee collection in most private schools still runs on paper challans,
Excel sheets and phone calls, while parents pay through cash, bank,
JazzCash and Easypaisa — so nobody has one true picture of who has paid.
This system sends one clear fee voucher per student on WhatsApp: every
fee line the school set, sibling discount, previous balance carried
forward, total, due date, and the payment options the school itself
configured, with five easy replies: **1** paid, **2** need time
(installment request), **3** amount looks wrong, **HUMAN**, **STOP**. A
reminder ladder (3 days before due, due day, 3 days after, 10 days after)
keeps gentle pressure on unpaid fees and is suppressed the moment a fee
is paid, a parent opts out, a step has already gone out, or a dispute
pauses it. Money is never confirmed by a parent's reply: "paid" raises an
office verification task, and the receipt is sent only after the office
records the actual payment, full or partial, with the channel noted for
reconciliation. Whatever balance remains carries forward to the next
voucher automatically.

## 2. The parts, and what each one is

| Part | File | What it is |
|---|---|---|
| n8n workflow | `school-fee-workflow.json` (16 nodes, 4 webhooks) | The brain: voucher intake + validation, reminder ladder, parent replies, office payment + receipt. Import into n8n. |
| Workflow builder | `build_workflow.py` | Regenerates `school-fee-workflow.json` from readable source. Edit logic or wording here, re-run, re-import. |
| Office dashboard | `dashboard/` (Node + SQLite, zero dependencies) | Overview, Students, Overdue, Tasks, Activity. |
| Workflow tests | `test_workflow.js` | Runs the exact code inside the workflow JSON (43 tests). |
| Dashboard tests | `dashboard/test.js` | Statuses, reminder rules, verification, payments, overdue, stats (44 tests). |
| Screenshots | `capture_screenshots.js`, `screenshots/` | Real dashboard captures, desktop and mobile. |
| Simulation | `capture_simulation_frames.js`, `make_simulation_video.py` | Real dashboard + exact workflow code, frame by frame, edited to video. |
| Case study | `make_case_study.py`, `SCHOOL-FEE-CASE-STUDY.html` | Portfolio case study on the Ahmer Ali template, real screenshots inside. |

The four webhooks (POST, JSON in, JSON out):

- `school-voucher` — a fee voucher is ready: student, class, parent
  phone (Pakistani number, `+92` or `03xx`), fee lines with the school's
  own amounts, sibling discount (amount or percent), arrears carried
  forward, due date, and the payment options the school accepts.
- `school-reminder` — a scheduled reminder step comes due for a voucher
  (`D-3`, due day, `D+3`, `D+10`), with the voucher's current state.
- `school-parent-reply` — the parent's reply (1 / 2 / 3 / HUMAN / STOP /
  free text), with the voucher it belongs to.
- `school-payment` — the office records a verified payment: amount
  received, channel (JazzCash / Easypaisa / bank / cash), and
  `recorded_by_office: true`.

Every webhook returns the parent message text and any office alert or
task. Sending those messages happens through the school's own WhatsApp
Business API number with approved templates (§8); the workflow decides
*what* to say and *what state* everything is in.

## 3. Requirements

- n8n (self-hosted or cloud) to import `school-fee-workflow.json`.
  Importing and publishing the workflow in n8n needs the n8n owner's
  sign-in — that step is done by the owner at go-live, and no live
  sending is claimed before it.
- Node.js ≥ 22.5 for the dashboard (uses built-in `node:sqlite`; nothing
  to install).
- At go-live: the school's WhatsApp Business API number with approved
  message templates for the voucher, reminders and receipt, plus the
  school's own fee structure and payment details — every fee amount is
  set by the school, never by this system.

## 4. Configuration and dashboard wiring

Logic and message wording live in `build_workflow.py`. After any change:
`python3 build_workflow.py`, re-import the JSON into n8n, and run
`node test_workflow.js`.

Dashboard: `cd dashboard && node seed.js --reset` loads labelled Sample
data; `node server.js` serves http://localhost:4178 (`PORT` env to
change). Dashboard wiring for n8n output nodes (routes in
`dashboard/server.js`):

- Voucher intake output → `POST /api/vouchers`
- Reminder ladder output → `POST /api/vouchers/:id/reminder`
- Parent reply output → `POST /api/vouchers/:id/parent-reply`
- Office payment output → `POST /api/vouchers/:id/payment`
- Complete a task → `POST /api/tasks/:id/done`
- Read state → `GET /api/overview`, `GET /api/stats`, `GET /api/events`

Unknown workflow statuses are rejected by the dashboard, never guessed.
A reminder for a paid, opted-out or dispute-paused voucher is refused,
and a payment the workflow has not confirmed by the office cannot move
a balance.

School configuration, supplied in each voucher payload:

- **Fee lines** — name and amount per line, set by the school. A line
  with no amount holds the whole voucher (§7).
- **Sibling discount** — as a fixed amount or a percent, not both.
- **Arrears** — previous balance carried into this voucher.
- **Payment options** — only what the school provides is listed to the
  parent (JazzCash / Easypaisa number, bank transfer, cash at office).
  If the school provides none, none are shown; nothing is invented.
- **Late fine** — off unless the school switches it on with its own fine
  amount. The office can waive it on any payment.

## 5. Research behind the system (vendor-reported figures)

These figures are **vendor-reported** by the companies named, from their
own published material. They are not Ahmer Ali results, and no
reduction or recovery claim is made for this system from them.

- TaleemSuite (2026 guide) reports an average private school / coaching
  academy default rate of 12–22% of fees unpaid past the challan due
  date, 15.4% average arrears past the 10th, over Rs 180,000 trapped
  monthly for a 400-student school at Rs 3,000 tuition, a 42-day average
  recovery cycle, recovery chance dropping by more than half beyond 60
  days, over 60% of late payments coming from operational friction in
  their Punjab/Sindh interviews, and schools spending Rs 10,000–18,000 a
  month on SMS packages parents skim:
  https://taleemsuite.com/blog/reduce-fee-defaulters
- DIGIS claims a roughly 25% quarterly defaulter rate and describes the
  daily pain this system is built for: manual challans, fragmented
  payment channels (cash / bank / JazzCash / Easypaisa) and Excel
  tracking. Their reduction claims are vendor claims only:
  https://www.digis.pk/blog/pakistani-schools-fee-defaulters-quarterly-fix
- WA.Expert (India) publishes a WhatsApp fee-reminder sequence before
  and after the due date, with vendor-reported on-time payment rising
  from 38–42% to 78–84% and overdue accounts down 44%. Vendor
  benchmarks, not our claim: https://wa.expert/pages/whatsapp-fee-reminders
- Kliovo Edu (Pakistan) documents voucher auto-generation, WhatsApp
  reminders around the due date, JazzCash/Easypaisa reconciliation,
  partial payments with outstanding balance per student, and a
  configurable late fee that is off by default:
  https://kliovo.com/edu/features/fees
- RollCall (Pakistan) documents arrears carrying into the next voucher,
  sibling discount, a fixed late fine the owner can waive, and WhatsApp
  sending: https://rollcall.danixsoft.com/school-fee-management-software
- Open-source reference: Fedena, open-source school management
  (Apache 2.0) with a finance/fee collection module:
  https://github.com/projectfedena/fedena

The reminder ladder in this system (D-3 / due day / D+3 / D+10) follows
the published WhatsApp fee-reminder practice above.

## 6. How a fee flows, step by step

1. **Voucher ready.** The school system (or office) posts the voucher:
   student, class, parent phone, fee lines with the school's amounts,
   sibling discount, arrears carried forward, due date, payment options.
   The workflow validates the Pakistani number, totals the voucher, and
   scores office priority — arrears carried in, a larger balance and a
   near due date make a voucher HOT so the office watches it first.
2. **Voucher sent.** One message: the breakdown line by line, discount,
   previous balance, total payable, due date, late-fine note only if the
   school configured one, payment options only if the school provided
   them, and the reply options. A missing fee amount, an invalid number
   or a bad due date holds the voucher with an office task instead of
   sending something wrong — no amount is ever guessed.
3. **Reminders.** Three days before due, on the due day, 3 days after
   and 10 days after, the ladder sends a reminder with the balance and
   payment options every time; the tone firms up but the copy never
   threatens the child. The D+10 step also raises an urgent office call
   task. Reminders are suppressed if the fee is paid, the parent opted
   out, that step already went out, reminders are paused by a dispute,
   or the balance amount is missing (office task instead).
4. **Parent replies.** **1** paid: an office verification task is
   raised and the parent is told the office will verify and send the
   receipt once confirmed — money is never auto-confirmed, and no
   receipt goes out from a reply. **2** need time: an installment
   request with a proposed split (2–4 parts summing to the balance) goes
   to the office for approval; nothing is approved until the office
   agrees dates with the parent. **3** wrong amount: reminders pause at
   once and an urgent office task is raised to recheck the voucher the
   same day. A complaint alerts the school owner/principal and pauses
   reminders. **HUMAN** hands off to the office. **STOP** opts the
   parent out. Anything unclear gets a clarifying reply — a reply is
   never guessed into a payment, a plan or a dispute.
5. **Office records the payment.** Only after checking the cash, bank,
   JazzCash or Easypaisa record does the office post the payment: exact
   amount received and channel. Full payment closes the voucher; a
   partial payment leaves a balance that carries forward to the next
   voucher; an overpayment becomes credit adjusted in the next voucher.
   The receipt message goes out from this step only, showing the amount,
   channel and balance left. A configured late fine is included unless
   the office waives it; a fine the school never configured is never
   applied. If the amount, balance or channel is missing — or the
   payment was not recorded by the office — nothing is confirmed, no
   receipt is sent, and an office task explains what to fix.

## 7. Safety rules the system enforces

- **Parent "1 paid" is a claim, not money.** It creates a verification
  task only. The balance moves and a receipt is sent only after the
  office records the payment.
- **Money is never auto-confirmed.** A payment not recorded by the
  office, or missing its amount, balance or channel, is held with an
  office task.
- **Missing amount holds the voucher.** Every fee amount comes from the
  school payload; a missing amount blocks sending. Payment options and
  late fines are likewise only ever what the school configured.
- **Disputes and complaints pause reminders** immediately, with an
  urgent office task, until the office resolves them.
- **STOP means stop.** Opted-out parents get no reminders and no receipt
  message (a payment is still recorded in the office records).
- **Reminder copy never threatens the child.** The D+10 step asks the
  office to call and agree a way forward.
- **Unknown statuses are rejected** by the dashboard, never guessed into
  a state.

## 8. Dashboard guide

- **Overview** — awaiting payment and outstanding amount, collected and
  collection rate, overdue count and amount, paid claims to verify,
  disputes paused, open and urgent tasks, one chart of vouchers by
  status, and what needs attention first.
- **Students** — every voucher with fee lines, discount, arrears,
  priority, status, balance, reminders sent and receipt details.
- **Overdue** — unpaid vouchers past their due date, longest overdue
  first.
- **Tasks** — payment verifications, installment requests, amount
  disputes, complaints, held vouchers, overdue calls. Urgent tasks are
  marked; **Done** completes a task.
- **Activity** — the full event log. Activity appears only here, never
  duplicated in Tasks.

Full-width layout, collapsible sidebar, mobile hamburger. English short
labels. Sample records carry a Sample tag.

## 9. Going live, honestly

- Import `school-fee-workflow.json` into the school's n8n and publish
  it. Publishing needs the n8n owner's sign-in; until the owner does
  that step, the workflow is import-ready but not live, and no live
  sending is claimed.
- Connect the school's WhatsApp Business API number and get the voucher,
  reminder and receipt templates approved. Until then the workflow
  returns message text but sends nothing itself.
- The school configures its real fee structure, sibling-discount rule,
  late-fine setting (or leaves it off) and its own payment options
  (JazzCash / Easypaisa / bank / cash). Sample amounts must not be
  quoted to real parents.
- Point the school system / office form at the four webhooks, and wire
  each workflow output to the dashboard routes in §4.
- Scheduling: fire `school-reminder` from n8n's schedule trigger (or
  cron) for vouchers whose D-3 / due-day / D+3 / D+10 dates fall today,
  passing each voucher's current state so suppression rules can apply.
  The dashboard's Overdue tab shows what is past due.
- Keep the verification rule: office staff check the money record first,
  then record the payment. The receipt parents trust depends on it.

## 10. Day-to-day use for the office

- Morning: open **Overview**. Clear urgent tasks first (disputes,
  complaints, 10-days-overdue calls), then paid claims to verify.
- A parent says paid: check cash / bank / JazzCash / Easypaisa, record
  the exact amount and channel, mark the verification task done. The
  receipt goes out from that recording.
- Installment request: agree the split and dates with the parent, then
  record each part as it is paid; the balance on the dashboard is the
  single source of truth.
- Amount dispute: recheck the voucher lines, reply to the parent the
  same day, and only resume reminders once it is resolved.
- Held voucher: fix the missing school amount or detail and resend —
  the system will not fill it in.
- Month end: balances left carry forward into the next voucher's arrears
  line; overpayments sit as credit for the next voucher.

## 11. Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| Voucher not sent, "Held — fix first" | A fee line has no school amount, the parent number is not a valid Pakistani mobile, or the due date is invalid | Read the office task detail, fix the payload, resend. No amount is guessed. |
| Reminder did not go out | Fee already paid, parent opted out, that step already sent, reminders paused by a dispute, or balance missing | Check the voucher status and reminders-sent line in Students; resolve the dispute or fix the balance first. |
| Parent replied paid but no receipt | By design: a reply never confirms money | Verify against the money record, record the payment as the office, receipt follows. |
| Payment held, nothing recorded | Not recorded by the office, or amount / balance / channel missing, or a configured late fine has no school amount | Record with `recorded_by_office: true`, exact amount and channel; set or waive the fine. |
| Dashboard rejects a workflow output | Unknown status string | Send the exact workflow status; unknown statuses are refused, never guessed. |
| Parent got no payment options | The school did not configure any in the payload | Add the school's JazzCash / Easypaisa / bank / cash details to the voucher payload. |
| Fine appeared / did not appear | Fine applies only when the school switched it on with an amount, and the office did not waive it | Check `late_fine_configured` / `late_fine_pkr` on the voucher and the waiver on the payment. |

## 12. Testing

```
node test_workflow.js        # 43/43 — exact workflow code
cd dashboard && node test.js # 44/44 — dashboard logic, throwaway DB
```

Tests cover voucher totals with discount and arrears, phone formats,
missing-amount hold, the full reminder ladder and every suppression,
all parent replies (paid claim without confirmation, installment split,
dispute pause, complaint, HUMAN, STOP, clarify), office-only payment
recording (full, partial, fine, waiver, overpayment credit, held
payments), overdue listing, stats and task handling.

## 13. File list

- `README.md` — package summary and rules.
- `DOCUMENTATION.md` — this file.
- `school-fee-workflow.json` — importable n8n workflow (16 nodes,
  4 webhooks).
- `build_workflow.py` — workflow builder (logic + message wording).
- `test_workflow.js` — workflow tests on the exact workflow code.
- `dashboard/` — office dashboard (`server.js`, `db.js`, `seed.js`,
  `test.js`, `public/index.html`, `README.md`).
- `capture_screenshots.js`, `screenshots/` — real dashboard captures.
- `capture_simulation_frames.js`, `simulation-frames/` — recorded run
  frames and `simulation-responses.json`.
- `make_simulation_video.py`, `school-fee-live-simulation.mp4` — edited
  simulation video.
- `make_case_study.py`, `SCHOOL-FEE-CASE-STUDY.html` — portfolio case
  study with real screenshots.
- `MANAGER-PACKAGE.md` — handover summary for the manager / video team.
- `school-fee-system-package.zip` — the whole package, zipped (database
  files and dependencies excluded).
