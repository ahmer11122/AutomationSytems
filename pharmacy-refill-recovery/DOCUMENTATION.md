# Pharmacy Refill Recovery — Documentation

Ahmer Ali — . Refill reminder, reorder and pharmacist
handoff automation for Pakistani independent pharmacies and medical
stores: patients are enrolled at the counter with written consent, the
run-out date is worked out from the course length, reminders go out
before the supply ends, one reply reorders for pickup or delivery, and
clinical questions go straight to the pharmacist. Sample patients in
this package are labelled **Sample** everywhere they appear. Sample
amounts are illustrative pharmacy-set figures for the seed and the
recorded run only; in live use every amount comes from the pharmacy.

![Pharmacy dashboard](screenshots/dashboard-desktop.png)
![Patients view](screenshots/dashboard-patients.png)
![Due view](screenshots/dashboard-due.png)
![Mobile dashboard](screenshots/dashboard-mobile.png)

Watch the system run: `pharmacy-refill-live-simulation.mp4` in this
package — Ayesha (Sample) enrolled on a 30-day course with consent
recorded, running out in 4 days; D-4 reminder sent (first name only, no
medicine named); she replies **2** for delivery and a prepare task is
filed; the pharmacist records the dispense at Rs 2,450 (the amount the
pharmacy set) and the next refill date resets 30 days out with an
out-for-delivery message; her follow-up dosage question then becomes an
urgent pharmacist handoff with no advice given by the system. The
dashboard updates at every step.

## 1. What this system does, in one paragraph

Long-term patients run out and quietly stop coming back: the refill is
never explained at dispensing, the run-out date lives in nobody's diary,
and forgetting does the rest. This system enrols the patient at the
counter — first name, Pakistani mobile number, course length in days,
last fill date, written consent, pickup or delivery preference, and
whether a prescription is required and on file — then works out the
run-out date and sends WhatsApp reminders 4 days before run-out, the
day before, on run-out day, and once more 3 days after if the refill
has lapsed. The patient replies **1** for pickup, **2** for delivery,
**3** if not now, **HUMAN** for the pharmacist, or **STOP** to opt out.
A reorder files a prepare task; the pharmacist prepares and records the
dispense, which resets the next refill date and sends a ready-for-pickup
or out-for-delivery message. Any medical, dosage, side-effect or
pregnancy question is handed to the pharmacist personally — the system
never gives medical advice, and never names a medicine or condition in
a message.

## 2. The parts, and what each one is

| Part | File | What it is |
|---|---|---|
| n8n workflow | `pharmacy-refill-workflow.json` (16 nodes, 4 webhooks) | The brain: enrolment validation, reminder ladder, patient replies, pharmacist dispense. Import into n8n. |
| Workflow builder | `build_workflow.py` | Regenerates `pharmacy-refill-workflow.json` from readable source. Edit logic or wording here, re-run, re-import. |
| Pharmacy dashboard | `dashboard/` (Node + SQLite, zero dependencies, port 4180) | Overview, Patients, Due, Tasks, Activity. |
| Workflow tests | `test_workflow.js` | Runs the exact code inside the workflow JSON (52 tests). |
| Dashboard tests | `dashboard/test.js` | Statuses, reminder rules, prescription gate, handoffs, dispensing, due list, stats (51 tests). |
| Screenshots | `capture_screenshots.js`, `screenshots/` | Real dashboard captures, desktop and mobile. |
| Simulation | `capture_simulation_frames.js`, `make_simulation_video.py` | Real dashboard + exact workflow code, frame by frame, edited to video. |
| Case study | `make_case_study.py`, `PHARMACY-REFILL-CASE-STUDY.html` | Portfolio case study on the Ahmer Ali template, real screenshots inside. |

The four webhooks (POST, JSON in, JSON out):

- `pharmacy-enrol` — a patient is enrolled at the counter: first name,
  phone (Pakistani number, `+92` or `03xx`), course days, last fill
  date, `consent: true` (written consent recorded), optional
  `refill_amount_pkr` (only if the pharmacy sets it), `preference`
  (`pickup` or `delivery`), `prescription_required`,
  `prescription_on_file`.
- `pharmacy-reminder` — a scheduled reminder step comes due for a
  patient (`D-4`, `D-1`, run-out day, `D+3`), with the patient's current
  state.
- `pharmacy-patient-reply` — the patient's reply (1 / 2 / 3 / HUMAN /
  STOP / free text), with the patient it belongs to.
- `pharmacy-dispense` — the pharmacist records a dispense:
  `recorded_by_pharmacist: true`, fulfilment (pickup or delivery),
  optional amount charged, optional dispense date, and
  `prescription_verified: true` if a required prescription was checked
  at the counter.

Every webhook returns the patient message text and any pharmacy alert or
task. Sending those messages happens through the pharmacy's own WhatsApp
Business API number with approved templates (§9); the workflow decides
*what* to say and *what state* everything is in.

## 3. Requirements

- n8n (self-hosted or cloud) to import `pharmacy-refill-workflow.json`.
  Importing and publishing the workflow in n8n needs the n8n owner's
  sign-in.
- Node 22.5 or newer for the dashboard (it uses the built-in
  `node:sqlite`; there is nothing to install).
- A WhatsApp Business API number for the pharmacy, with Meta-approved
  message templates, before any live message is sent (§9).
- A written consent process at the counter: patients agree in writing to
  refill reminders before enrolment, and STOP is honoured instantly.
- The pharmacy's own refill amounts, if amounts are to be shown at all.
  The system never invents an amount, a medicine name or a dosage.

## 4. Configuration and dashboard wiring

1. Import `pharmacy-refill-workflow.json` into n8n and publish it. The
   four webhook paths above become live endpoints.
2. Start the dashboard: `node dashboard/seed.js --reset` for the sample
   data, then `node dashboard/server.js` (http://localhost:4180). For a
   clean live start, delete `dashboard/data.db` and skip the seed.
3. Point each n8n webhook's output at the matching dashboard endpoint:
   enrolment → `POST /api/patients`, reminder →
   `POST /api/patients/:id/reminder`, reply →
   `POST /api/patients/:id/reply`, dispense →
   `POST /api/patients/:id/dispense`.
4. Schedule the reminder ladder: each day, for every enrolled patient,
   fire `pharmacy-reminder` with the step that matches their run-out
   date (D-4, D-1, run-out day, D+3). Suppression rules inside the
   workflow stop anything that should not go out, so firing a step
   twice is safe — the second one is suppressed and logged.
5. Connect the WhatsApp sending step to the pharmacy's WhatsApp Business
   API number (§9). Until then, message text is produced and recorded
   but not sent, and nothing should be claimed as live.

## 5. Research behind the system (published findings, labelled)

- Karachi study (283 chronic patients, 208 physicians): actual low
  adherence 85% vs 40% perceived by physicians; cost was the main
  barrier patients reported, forgetfulness the perceived one.
  https://pmc.ncbi.nlm.nih.gov/articles/PMC5788401/
- Northwest Pakistan cardiac study (600 patients): low adherence 85.5%,
  forgetting 83.5%, lack of reminder support 39.3%, with reminder
  support significantly associated with adherence; the authors
  recommend SMS/WhatsApp reminders plus pharmacy refill follow-up.
  https://www.ispor.org/heor-resources/presentations-database/presentation-cti/ispor-europe-2026/poster-session-5-4/value-relevant-determinants-of-medication-adherence-in-cardiac-patients-across-public-and-private-hospitals-in-northwest-pakistan
- Punjab qualitative study: patients often dispensed only about 3 days,
  not told to refill, and unaware a second visit was needed.
  https://pmc.ncbi.nlm.nih.gov/articles/PMC5983558/
- Refill-loop practice: store the refill date from course length, remind
  before run-out (for a 30-day course, refill around day 28, remind
  around day 24–25), offer reorder by pickup or delivery, and never give
  dosage or medical advice in the bot — clinical questions hand to the
  pharmacist. https://convo360.ai/blog/pharmacy-refill-reminders-whatsapp/
- Privacy practice: first name only in messages, no medicine or
  condition names in reminder text, written opt-in, STOP works
  instantly, official WhatsApp Business messaging only.
  https://www.linkedin.com/pulse/refill-reminder-runs-itself-pharmacist-ai-episode-3-muhammad-aqeel--39y3f
- Open-source reference: Bahmni (https://github.com/bahmni/bahmni-core),
  OpenMRS-based with pharmacy and dispensing through Odoo — a possible
  upstream record system beside this refill layer.

These are published study findings and practice write-ups, not Smart
Solutions results. No adherence or revenue outcome is claimed for this
system from them.

## 6. How a refill flows, step by step

1. **Enrol at the counter.** Staff send the enrolment payload. The
   workflow validates the number, course length, last fill date and
   consent, works out the run-out date (last fill + course days), scores
   priority (lapsed or soon run-out, missing prescription, delivery),
   and sends a welcome message: first name, pharmacy name, run-out date,
   reply options, STOP line. A missing course length or missing consent
   holds the enrolment, creates a pharmacy task, and — without consent —
   sends the patient nothing.
2. **Reminders run themselves.** D-4, D-1, run-out day and D+3 lapse
   steps fire on schedule. Each is suppressed if the refill was already
   dispensed, the patient opted out, consent is missing, that step
   already went out, reminders are paused, or the patient snoozed. The
   D+3 step also raises a pharmacist call task.
3. **The patient replies.** 1 files a pickup reorder, 2 a delivery
   reorder, 3 snoozes reminders (7 days unless told otherwise), HUMAN
   hands the chat to the pharmacist, STOP opts out instantly. A
   prescription-required refill with no prescription on file gets a
   request for a prescription photo or a visit instead of a prepare
   task, and nothing is dispensed.
4. **Clinical questions hand over.** Dosage, side-effect, pregnancy,
   allergy, symptom and similar keywords become an urgent pharmacist
   task with the patient's exact words. The patient is told the
   pharmacist will reply personally. No advice is given by the system,
   ever.
5. **The pharmacist dispenses.** Recording the dispense resets the next
   refill date to dispense date + course days, clears the reminder
   steps for the new cycle, records the amount only if the pharmacy
   provides it, and sends ready-for-pickup or out-for-delivery with the
   next refill date. A dispense not recorded by the pharmacist, without
   a course length, or blocked by a missing prescription is held with a
   task and changes nothing.

## 7. Safety rules the system enforces

- **No medical advice, ever.** Clinical keywords route to the pharmacist;
  every workflow output carries `medical_advice_given: false`.
- **Privacy in every message.** First name only; no medicine or
  condition name is stored for messaging or invented; amounts appear
  only when the pharmacy set them.
- **Consent before contact.** No written consent, no enrolment message
  and no reminders. STOP opts out instantly and pauses reminders.
- **Prescription gate.** Prescription-required refills need a
  prescription on file, or verified at the counter, before dispensing.
  The system never auto-dispenses.
- **Pharmacist-only dispensing.** Reorder replies file tasks; only a
  pharmacist-recorded dispense moves the next refill date.
- **Nothing guessed.** Missing course length, consent, run-out date or
  amount holds the step and raises a task with the exact reason.
- **Complaints pause reminders** and alert the owner the same day.

## 8. Dashboard guide

- **Overview** — active patients, due in 4 days, lapsed refills,
  reorders to prepare, pharmacist handoffs, open tasks; one chart of
  patients by status; a needs-attention list (handoffs, prescription
  requests, held enrolments, reorders).
- **Patients** — everyone enrolled, with course length, consent,
  prescription state, priority and its reasons, reminders sent, dispense
  history and next refill date.
- **Due** — running out within 4 days plus lapsed refills, soonest
  first. This is the counter's daily work list.
- **Tasks** — prepare refill, prescription needed, pharmacist handoff,
  lapse call, held enrolment or dispense. Mark Done when handled.
  Activity never appears here.
- **Activity** — the audit trail of enrolments, reminders, replies,
  dispenses and tasks, only in this tab.

The dashboard is full-width on desktop, collapses to a hamburger menu
on mobile, and refreshes itself every few seconds.

## 9. Going live, honestly

What is built and verified here: the n8n workflow logic (52 tests
against the exact code in the workflow JSON), the dashboard (51 tests),
real screenshots, and a recorded run using the exact workflow code
against the real dashboard API.

What still needs the pharmacy before live sending:

- The pharmacy's own **WhatsApp Business API number**, connected through
  an official provider, with **Meta-approved templates** for the
  welcome, reminder, reorder, pickup/delivery and handoff messages.
  Until templates are approved, messages cannot be sent outside the
  24-hour customer-service window, and nothing here should be described
  as live.
- **Written consent** collected at the counter for each enrolled
  patient, and a staff habit of honouring STOP immediately (the system
  does this automatically once wired).
- The workflow **imported and published in n8n** by the n8n owner, with
  the daily reminder schedule switched on.
- Real patient records loaded through the enrolment webhook; sample
  patients in this package are labelled Sample and must be cleared
  before live use.

## 10. Day-to-day use for the counter

- Enrol every long-term patient at dispensing: consent first, then
  course length and last fill date. The run-out date takes care of
  itself.
- Work the **Due** tab each morning; lapsed patients get the call task
  on D+3 — call, check the patient is well, agree pickup or delivery.
- Prepare reorders from **Tasks**; record every dispense so the next
  date resets. If a prescription is missing, the task says so — ask for
  the photo or a visit, never dispense around it.
- Answer **pharmacist handoff** tasks personally and the same day. The
  system deliberately gives no clinical answers.
- If a patient replies STOP, they are out. Do not re-enrol without fresh
  written consent.

## 11. Troubleshooting

- **Enrolment held** — open the fix task: it names the exact missing
  piece (course length, consent, valid number, valid date, amount or
  preference). Fix and resend; nothing was sent meanwhile.
- **Reminder suppressed** — check Activity for the reason: already
  dispensed, opted out, no consent, step already sent, paused, or
  snoozed. Each is the system working as designed.
- **Patient not in Due** — they may be snoozed, without consent, opted
  out, or due in more than 4 days. Check their row in Patients.
- **Dispense held** — the task says why: not recorded by the pharmacist,
  course length missing, amount invalid, or prescription missing.
- **Dashboard shows old data** — it refreshes every 5 seconds; check the
  server is running on port 4180 and n8n outputs point at the right
  endpoints (§4).
- **Messages not arriving** — live sending needs the WhatsApp Business
  API number and approved templates (§9). Message text being produced
  in n8n is not the same as a message being delivered.

## 12. Testing

- `python3 build_workflow.py` regenerates the workflow JSON.
- `node test_workflow.js` — 52 tests running the actual code nodes from
  `pharmacy-refill-workflow.json`: enrolment validation and consent
  gate, run-out maths, reminder ladder and every suppression rule,
  reorder and prescription gate, snooze, HUMAN, STOP, five clinical
  questions handed over with no advice, dispense reset and holds.
- `node dashboard/test.js` — 51 tests: enrolment and held states,
  reminder bookkeeping and guards, reorder and prescription tasks,
  handoffs, complaint pause, snooze and due-list exclusion, dispense
  reset and accumulation, opt-out, re-enrolment, tasks, stats, events.
- Screenshots and the simulation video are captured from the running
  dashboard; the simulation records its mode honestly in
  `simulation-frames/simulation-responses.json`.

## 13. File list

- `README.md` — summary and enforced rules.
- `DOCUMENTATION.md` — this file.
- `MANAGER-PACKAGE.md` — internal handover note.
- `build_workflow.py`, `pharmacy-refill-workflow.json`,
  `test_workflow.js` — workflow and its tests.
- `dashboard/` — `server.js`, `db.js`, `seed.js`, `test.js`,
  `public/index.html`, `package.json`, `README.md`.
- `capture_screenshots.js`, `screenshots/` — dashboard captures.
- `capture_simulation_frames.js`, `simulation-frames/`,
  `make_simulation_video.py`, `pharmacy-refill-live-simulation.mp4` —
  recorded run and edited video.
- `make_case_study.py`, `PHARMACY-REFILL-CASE-STUDY.html` — portfolio
  case study (Drive video link inside:
  https://drive.google.com/file/d/1UGgrkGwsDNeUTH0ZCDJ0DSpyyE97jdqO/view?usp=sharing).
- `pharmacy-refill-system-package.zip` — the whole package.
