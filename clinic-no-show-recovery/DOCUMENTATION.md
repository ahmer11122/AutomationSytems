# Clinic No-Show Recovery — Documentation

**Ahmer Ali / **
System: n8n workflow `WPJiVTFiNJS2b4fk` ("Clinic No-Show Recovery (Ahmer Ali)")
+ owner/staff dashboard. Status: workflow built and live in local n8n; live webhook
evidence in `live-evidence/live-webhook-tests.txt`. This document is the setup and
usage guide for whoever installs and runs the system. It is separate from the
client-facing case study (`CLINIC-CASE-STUDY.html`).

> **Truthful limit, stated once and plainly:** the workflow logic is complete and
> tested, but it does not send real WhatsApp messages until it is connected to the
> clinic's own **WhatsApp Business API number** with **Meta-approved message
> templates**. Until that connection is made, this is a ready system waiting for
> its sending channel — not a live messaging service. Sample services and hours
> (below) are labelled sample in every output and must be replaced with the clinic's
> real configuration at go-live. No fees are built into the system; it never
> quotes a price to a patient.

---

## 1. What this system does, in one paragraph

When a patient books, the system checks the booking (valid Pakistan mobile
number, a service the clinic actually offers, a future time inside clinic hours),
scores how likely that patient is to not show up, and plans two-way WhatsApp
reminders the patient can answer with a single digit: **1** confirm, **2**
reschedule, **3** cancel. If a patient cancels or reschedules, the freed slot is
offered automatically to the next suitable patient on the waitlist, with a
30-minute expiry. High-risk bookings create a staff confirmation-call task
instead of relying on messages alone. Anything medical, or any request for a
person, goes straight to clinic staff — the system books visits, it never gives
medical advice.

## 2. The parts, and what each one is

| Part | What it is | What it does |
|---|---|---|
| Appointment Intake Webhook | `POST /webhook/clinic-appointment` in n8n | Receives one booking (name, phone, service, date/time, plus history flags) and starts the check. |
| Validate + No-Show Risk | Code node | Normalises the phone to `+92…`, checks service/hours/future time (clinic-local, Asia/Karachi), and computes the no-show risk score (Section 5). |
| Valid Appointment? | IF node | Valid bookings go to confirmation; anything incomplete or opted-out goes to "Ask For Missing Details" — nothing half-written is ever booked. |
| Confirmation + Reminder Plan | Code node | Builds the patient confirmation, the staff alert, and the reminder plan (Section 6). High-risk bookings get status `BOOKED_NEEDS_CONFIRMATION_CALL`. |
| Ask For Missing Details | Code node | Tells the patient exactly what is missing and asks for it, with a HUMAN option. Handles STOP opt-outs. |
| Patient Reply Webhook | `POST /webhook/clinic-reply` in n8n | Receives the patient's reply (1/2/3/HUMAN/STOP, or free text) together with the appointment record and current waitlist. |
| Handle Patient Reply | Code node | Acts on the reply: confirm, reschedule, cancel + waitlist backfill, staff handoff, urgent medical handoff, opt-out, or a clarification question. It never guesses. |
| Dashboard | Staff web board with its own database | Shows appointments, risk levels, confirmation-call tasks, cancellations and waitlist offers so reception works from one screen. Screenshots: `screenshots/dashboard-desktop.png`, `screenshots/dashboard-mobile.png`. |
| WhatsApp Business API | Clinic's registered number + Meta templates | The sending channel for confirmations, reminders and waitlist offers once connected (Section 8). |

Every webhook answers with JSON describing exactly what should be sent to the
patient (`patient_confirmation` / `patient_reply`), what staff should see
(`staff_alert` / `staff_note`), the appointment status, and — on a cancellation —
the `waitlist_offer` to send. The dashboard and the WhatsApp sender consume that
JSON; the workflow itself is the single source of truth for the rules.

## 3. Requirements

- **n8n** running and reachable (local install is fine for setup; a small server
  or n8n Cloud for production), with workflow `WPJiVTFiNJS2b4fk` imported and
  **published** — publishing while n8n is running is what registers the webhooks.
- **WhatsApp Business API access** for the clinic: a Meta business portfolio, a
  registered WhatsApp number for the clinic, and approved message templates for
  the confirmation, reminder and waitlist-offer messages. This is the one
  external dependency that cannot be skipped or faked.
- **The clinic's real configuration**: service list with durations, opening
  hours (including closed day), and the staff number/channel that receives
  alerts and handoffs.
- **A source of booking history** for risk scoring: each patient's past no-show
  count and whether they are a new patient. This can come from the clinic's
  register/CRM; until it is connected, staff supply the two flags at booking
  time (defaulting to 0 / false scores the booking as lower risk, so connect
  the history for the scoring to mean anything).
- **A waitlist**: patients waiting for an earlier slot, with name, phone,
  preferred service and opt-out flag. The reply webhook expects the current
  waitlist in its payload; the dashboard/database is where it is maintained.

## 4. Configuration (sample values — replace at go-live)

The workflow ships with sample configuration, labelled `sample_config: true` in
every output so it can never be mistaken for a real clinic setup:

| Setting | Sample value |
|---|---|
| Services (minutes) | checkup 30, scaling_polishing 45, filling 45, root_canal 60, braces_consult 30 |
| Hours (Asia/Karachi) | 10:00–14:00 and 17:00–21:00 |
| Closed day | Sunday |
| Reminder plan | 48h two-way + morning-of (3h before); extra 72h check when risk is not LOW |
| Waitlist offer expiry | 30 minutes |

To configure for a real clinic, edit the `SERVICES` and `HOURS` constants in the
**Validate + No-Show Risk** node (or rebuild with `build_workflow.py` after
changing them there), republish the workflow, and run one test booking inside
and one outside the new hours before going live. Message wording lives in the
**Confirmation + Reminder Plan** and **Handle Patient Reply** nodes — keep the
reply codes (1/2/3/HUMAN) unchanged, because the reply handler and the Meta
templates both depend on them.

## 5. Risk scoring, explained

Reminders alone barely move no-show rates; what works is treating likely
no-shows differently. Each booking is scored 0–100 from three evidence-based
signals:

| Signal | Points | Why |
|---|---|---|
| 2 or more past no-shows | +40 | No-shows concentrate: in a 2.5M-appointment Helsinki dataset, 5% of patients accounted for 21.8% of all no-shows. |
| Exactly 1 past no-show | +20 | One miss is a warning, not a pattern. |
| Booked more than 5 days ahead | +25 | Long lead time sharply raises no-show (Tufts: 49.79% for new-patient exams booked >5 days out). |
| Booked more than 2 days ahead | +10 | Moderate lead time, moderate risk. |
| New patient | +15 | First visits miss more often than established patients. |

Levels: **HIGH** ≥ 50, **MEDIUM** ≥ 25, **LOW** below 25. The score and its
reasons travel with the booking (`risk_score`, `risk_level`, `risk_reasons`), so
staff always see *why*, not just a number.

What each level triggers:

- **HIGH** → status `BOOKED_NEEDS_CONFIRMATION_CALL` and a staff alert naming
  the patient, number and reasons. A person calls to confirm; messages alone
  are not trusted for these bookings. An extra reminder check goes out 72 hours
  before.
- **MEDIUM** → booked normally, plus the extra 72-hour reminder check.
- **LOW** → booked normally with the standard reminder plan.

## 6. The reminder plan

Every valid booking gets a confirmation message immediately, then:

1. **Extra risk check** (MEDIUM/HIGH only) — 72 hours before: "just checking
   this still suits you — reply 1/2/3."
2. **Two-way reminder** — 48 hours before: reply 1 confirm, 2 reschedule,
   3 cancel, HUMAN for a person.
3. **Morning-of reminder** — 3 hours before: reply 1 if coming, 2 to reschedule.

Each reminder carries a **dedup key** built from the appointment ID *and the
appointment date* (e.g. `APT-XXXX:48h:2027-01-08`). This is deliberate: it
stops double-sends, it means a rescheduled appointment correctly gets a fresh
reminder for its new date, and it means one patient's second booking is never
marked "already reminded" because of their first. Any scheduler that sends the
reminders must check the dedup key before sending and record it after.

## 7. Patient replies — the codes

Patients reply on WhatsApp; the reply webhook receives the text plus the
appointment record and waitlist. Recognised replies (case-insensitive, common
Roman Urdu variants included):

| Reply | Status set | What happens |
|---|---|---|
| `1` (or yes / confirm / theek hai) | `CONFIRMED_BY_PATIENT` | Patient thanked, asked to arrive 10 minutes early; staff note recorded. |
| `2` (or reschedule / change) | `RESCHEDULE_REQUESTED` | Old slot released and offered to the waitlist; patient asked for preferred new date/time. |
| `3` (or cancel) | `CANCELLED_BY_PATIENT` | Slot released and offered to the waitlist; patient told they can rebook anytime. |
| `HUMAN` (or staff / reception / "talk to…") | `STAFF_HANDOFF` | Patient told staff are being connected; staff alert with name and number. |
| Medical words (emergency, severe pain, swelling, bleeding, fever, pus, trauma, accident) | `STAFF_HANDOFF_URGENT` | Urgent staff alert with the patient's exact words; patient told staff are coming and to seek emergency care if needed. **No automated medical advice is ever sent.** |
| `STOP` (or unsubscribe / band karo / mat bhejo) | `OPTED_OUT` | Unsubscribed from reminders immediately; reply START opts back in. |
| Anything else | `CLARIFY` | Patient is asked to reply 1, 2, 3 or HUMAN. The system never guesses what a patient meant. |

### Waitlist backfill

On a cancel or reschedule, the system picks the first waitlist patient who has
not opted out, whose preferred service matches the freed slot (or who has no
preference), and who is not the patient who just cancelled. That patient gets a
timed offer: "a slot just opened — reply YES within 30 minutes to take it, or
ignore and stay on the waitlist." If nobody matches, staff get a note to offer
the slot to walk-ins instead. An expired or ignored offer leaves the patient on
the waitlist — nobody is punished for missing one message.

## 8. How to make it live for a clinic

1. **Replace the sample configuration** (Section 4) with the clinic's real
   services, durations, hours and closed day. Republish the workflow.
2. **Connect WhatsApp.** Register the clinic's number on the WhatsApp Business
   API under the clinic's Meta business portfolio. Submit the confirmation,
   72h/48h/morning-of reminder and waitlist-offer texts as message templates
   and wait for Meta approval — template approval is Meta's timeline, not
   ours, so start this first. Wire the approved templates to send the
   `patient_confirmation`, reminder `text`, `patient_reply` and
   `waitlist_offer.text` values the workflow returns.
3. **Route incoming WhatsApp replies** to `POST /webhook/clinic-reply`,
   including the patient's current appointment record and the waitlist, and
   route new bookings (from the clinic's booking form, front desk entry, or a
   WhatsApp booking flow) to `POST /webhook/clinic-appointment` with
   `name`, `phone`, `service`, `appointment_at`, `past_no_shows` and
   `is_new_patient`.
4. **Connect booking history** so `past_no_shows` and `is_new_patient` are real
   (Section 3). Without this, risk scoring still works but sees every patient
   as a clean record.
5. **Put the dashboard where reception can see it**, and decide who owns the
   two human queues: HIGH-risk confirmation calls and HUMAN/urgent handoffs.
   The system creates these tasks; a named person must clear them.
6. **Test before announcing**: one low-risk booking, one high-risk booking
   (past no-shows + far-ahead date), one cancel with a waitlist patient
   waiting, one HUMAN reply, one STOP, and one medical-word message. Confirm
   the patient messages, staff alerts and dashboard all match. The expected
   shapes are in `live-evidence/live-webhook-tests.txt`.
7. **Brief the front desk** on the reply codes and the two queues. Patients
   need no training — every message explains its own reply options.

## 9. Day-to-day usage

- **Reception** works from the dashboard: new bookings appear with their risk
  level; `BOOKED_NEEDS_CONFIRMATION_CALL` items get a call; handoffs get a
  human reply; cancellations show whether the slot was offered to the waitlist
  or is free for walk-ins.
- **Patients** only ever see simple messages with digit replies and a HUMAN
  door. Nobody is trapped talking to a machine.
- **The owner** can see, at a glance, how many chairs are confirmed, how many
  are at risk, and how many freed slots were refilled instead of sitting empty.

## 10. Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| Booking rejected: "service not in clinic list" | Service name doesn't match the configured list (spaces/hyphens are normalised to underscores). | Use the exact configured service key, or add the service to `SERVICES`. |
| Booking rejected: "outside clinic hours" / "closed on that day" | Time is checked in Asia/Karachi clinic-local time against configured hours. | Check the configured hours and that `appointment_at` carries the correct timezone offset. |
| Booking rejected: "valid Pakistan mobile number missing" | Number isn't a `+92` mobile after normalisation. | Send the patient's real mobile; landlines and short codes are rejected on purpose. |
| Patient got no reminder after rescheduling | The sending scheduler deduplicated on appointment ID alone. | Dedup must use the full key including the date (Section 6). |
| High-risk patient not flagged | `past_no_shows` / `is_new_patient` not supplied, so they default to a clean record. | Connect booking history (Section 8, step 4). |
| Cancelled slot not offered to anyone | Waitlist empty, all opted out, service mismatch, or the only match was the cancelling patient. | Staff note says so explicitly — offer to walk-ins; keep the waitlist fed. |
| Webhook returns 404 | Workflow not published, or published while n8n was stopped. | Publish the workflow while n8n is running; webhook nodes need their `webhookId` (already set in the shipped JSON). |
| Messages not reaching patients | WhatsApp number/templates not yet connected or not approved. | This is the go-live step in Section 8.2 — the workflow output is ready; the channel is the blocker. |

## 11. Files in this package

- `clinic-workflow.json` — importable n8n workflow (10 nodes).
- `build_workflow.py` — regenerates the workflow JSON; edit config here.
- `test_workflow.js` — logic tests against the workflow's actual code nodes.
- `live-evidence/live-webhook-tests.txt` — real responses from the live
  workflow: low-risk booking, high-risk booking with confirmation-call alert,
  cancel → waitlist offer, medical message → urgent handoff.
- `screenshots/dashboard-desktop.png`, `screenshots/dashboard-mobile.png` —
  dashboard on desktop and mobile.
- `CLINIC-CASE-STUDY.html` — client-facing case study (draft; see its
  banner for what is still pending).
- `DOCUMENTATION.md` — this file.
