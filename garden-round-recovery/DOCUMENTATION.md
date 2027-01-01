# Garden Round Recovery — Documentation

Ahmer Ali. Automation for gardening / lawn-care
businesses that run a recurring round (weekly or fortnightly visits).
Sample customers in this package are labelled **Sample** everywhere they
appear. Prices are sourced indicative Australia ranges (see §5), never a
fixed price list.

![Owner dashboard](screenshots/dashboard-desktop.png)
![Quotes view](screenshots/dashboard-quotes.png)
![Mobile dashboard](screenshots/dashboard-mobile.png)

Watch the system run: [garden-live-simulation.mp4](https://drive.google.com/file/d/1henR9UxsIM7ujuylUBUxfFWSNi98oGDN/view?usp=drivesdk)
— quote request answered instantly (A$75/visit, HOT 80), booked onto the
round, customer confirms, visit completed with photo proof, invoice ready.

## 1. What this system does, in one paragraph

A gardener is on the mower when quote requests arrive, so they go
unanswered and the customer books somebody else. This system answers a
quote request instantly with an honest sourced price range, scores how
valuable the job is, and alerts the owner with a call-first order. Once a
customer is on the round, it confirms every visit the day before (reply
**1** confirm, **2** skip this visit — the round stays booked, **3**
reschedule), tells customers first when weather or crew problems move
their day, and only allows an invoice for a visit that was actually
completed with photo proof — so nobody is ever charged for a visit that
never happened. Complaints go straight to the owner, urgent.

## 2. The parts, and what each one is

| Part | File | What it is |
|---|---|---|
| n8n workflow | `garden-workflow.json` (13 nodes, 3 webhooks) | The brain: quote intake + scoring, round replies, billing guard. Import into n8n. |
| Workflow builder | `build_workflow.py` | Regenerates `garden-workflow.json` from readable source. Edit rates/logic here, re-run, re-import. |
| Owner dashboard | `dashboard/` (Node + SQLite, zero dependencies) | Quotes, the round, tasks, activity. Owner books quotes onto the round here. |
| Workflow tests | `test_workflow.js` | Runs the exact code inside the workflow JSON. |
| Dashboard tests | `dashboard/test.js` | Billing guard, statuses, tasks, stats. |
| Case study | `GARDEN-CASE-STUDY.html` | Client-facing portfolio piece with real screenshots + video link. |

The three webhooks (POST, JSON in, JSON out):

- `garden-quote` — a new quote request (WhatsApp or web form).
- `garden-round-reply` — a round customer's reply to the day-before
  message or a weather-bump offer.
- `garden-visit-complete` — crew marks a visit done (or not done).

Every webhook returns the customer reply text and the owner alert/note.
Sending those messages on WhatsApp happens through the business's own
WhatsApp Business API number with approved templates (§8); the workflow
decides *what* to say and *what state* everything is in.

## 3. Requirements

- n8n (self-hosted or cloud) to import `garden-workflow.json`.
- Node.js ≥ 22.5 for the dashboard (uses built-in `node:sqlite`; nothing
  to install).
- At go-live: a WhatsApp Business API number for the gardening business
  and approved message templates for the day-before confirmation and
  weather-bump messages, plus the business's real round (customers,
  suburbs, visit days, agreed prices).

## 4. Configuration (sample values — replace at go-live)

Rates and scoring live in `build_workflow.py` (the `RATES` table and the
priority-score block). After any change: `python3 build_workflow.py`,
then re-import the JSON into n8n and run `node test_workflow.js`.

Dashboard: `cd dashboard && node seed.js --reset` loads labelled Sample
data; `node server.js` serves http://localhost:4176 (`PORT` env to
change, `DB_PATH` env for the SQLite file location).

## 5. Prices — sourced, indicative, never invented

| Job | What the customer is told |
|---|---|
| Fortnightly/weekly, medium block | Around **A$75 a visit** (typical range A$60–120) |
| One-off mow, medium block | Around **A$100** (typical range A$65–150) |
| Small lawn | Range only, **A$45–100**; exact price from photos |
| Large block | **No automatic price** — owner prices from photos |

Basis, labelled in every quote: indicative Australia ranges from
published 2026 price guides (whatsthedamage.com.au gardener cost guide;
jimsmowing.com.au garden maintenance cost Australia; tradeheroes.com.au
reports A$70–75/service for ongoing lawn service). Final price is always
confirmed after photos or a first visit. Replace the `RATES` table with
the business's own price list at go-live.

## 6. Quote priority scoring, explained

Score out of 100, reasons shown to the owner with every alert:

- Recurring round customer (weekly/fortnightly): **+40** — the round is
  where the money is.
- Large block **+25**, medium block **+20**.
- Cleanup job **+15**. Photos sent **+15**. Suburb given **+5**.

**HOT** ≥ 70 (call first — dashboard raises a task), **WARM** ≥ 45,
**STANDARD** below that. A quote request missing phone, suburb, lawn
size, service or frequency is never guessed: the customer is asked for
exactly what is missing (`NEEDS_DETAILS`).

## 7. Round replies — the codes

Day-before message: *"Reply 1 to confirm, 2 to skip this visit (your
round stays booked), 3 to reschedule. Need a person? Reply HUMAN."*

| Reply | Result |
|---|---|
| `1` / yes / confirm | `VISIT_CONFIRMED` — gates/pets reminder sent |
| `2` / skip | `VISIT_SKIPPED_ROUND_KEPT` — no charge, round and next date kept |
| `3` / reschedule | `RESCHEDULE_REQUESTED` — owner task to find a new day |
| Weather bump offered, `1` | `BUMP_ACCEPTED` — visit moved, same round, same price |
| Weather bump offered, `2` | `BUMP_ALTERNATIVE_REQUESTED` — owner task |
| Complaint words (charged, never came, damaged…) | `OWNER_ALERT_COMPLAINT` — urgent owner task, no automated reply beyond acknowledgement |
| `HUMAN` | `OWNER_HANDOFF` — owner task |
| `STOP` | `OPTED_OUT` — no more visit messages |
| Anything unclear | `CLARIFY` — options repeated, nothing guessed |

### Billing guard

`garden-visit-complete` decides if an invoice may be raised:

- Completed **with** photo proof → `VISIT_COMPLETED`, invoice allowed,
  customer gets the done message, invoice amount and a review request.
- Completed **without** photo → `COMPLETED_PHOTO_MISSING`, invoice held
  until the crew adds the after photo (dashboard task).
- **Not** completed → `VISIT_NOT_COMPLETED`, invoice blocked, customer
  told first that they have not been charged, owner task to rebook.
- A skipped visit can never be billed, whatever a payload claims.

## 8. How to make it live for a gardening business

1. Import `garden-workflow.json` into n8n and publish it. Note the three
   production webhook URLs.
2. Connect the business's WhatsApp Business API number; get the
   day-before confirmation and weather-bump templates approved; point
   inbound WhatsApp messages at `garden-quote` (new enquiries) and
   `garden-round-reply` (round members), and send the returned
   `customer_reply` / `owner_alert` texts out.
3. Replace the `RATES` table in `build_workflow.py` with the business's
   real prices, rebuild, re-import, re-run tests.
4. Run the dashboard on a small server; load the real round as visits
   (`POST /api/visits` per existing round member); clear Sample data
   (`seed.js --reset` only re-adds samples — delete `dashboard/data.db`
   for a clean live database).
5. Crew habit to train: mark every visit complete with an after photo,
   same day. That one habit powers the billing guard and review asks.

## 9. Day-to-day usage

- **Overview** — visits today, hot quotes to call first, confirmed,
  skipped (round kept), invoices held by the billing guard, open tasks.
- **Round** — every visit and its state; skipped visits keep their next
  date visible.
- **Quotes** — new quote requests in priority order; *Book on round*
  creates the first visit, *Decline* closes the quote. Large blocks show
  "Owner to price".
- **Tasks** — hot-quote calls, price-from-photos, complaints (urgent),
  reschedules, photo proof, rebooks. Tick off when done.
- **Activity** — audit trail of every quote, reply and completion.

## 10. Troubleshooting

- *Quote stuck on "Needs details"* — the customer has not sent suburb /
  lawn size yet; the missing items are listed on the quote.
- *Invoice held* — visit completed without photo proof, or not marked
  completed. Add the photo / mark it properly; never override the guard.
- *Dashboard rejects a status* — unknown workflow statuses are refused
  on purpose. Check the workflow version matches this package.
- *Customer replied something odd* — they were sent the clarify message;
  nothing was booked, skipped or charged on a guess.

## 11. Files in this package

`garden-workflow.json`, `build_workflow.py`, `test_workflow.js`,
`dashboard/` (server, db, seed, tests, UI), `screenshots/`,
`simulation-frames/` + `garden-live-simulation.mp4`,
`capture_screenshots.js`, `capture_simulation_frames.js`,
`make_simulation_video.py`, `make_case_study.py`,
`GARDEN-CASE-STUDY.html`, `DOCUMENTATION.md`, `MANAGER-PACKAGE.md`.
