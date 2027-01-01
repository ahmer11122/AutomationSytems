# Auto Repair Estimate Recovery — Documentation

Ahmer Ali. Automation for independent auto repair
shops: digital estimate approval, deferred-work follow-up, and a billing
guard so the final bill never exceeds what the customer approved.
Sample customers in this package are labelled **Sample** everywhere they
appear. Sample line prices are sourced US invoice medians (see §5); live
prices always come from the shop.

![Owner dashboard](screenshots/dashboard-desktop.png)
![Estimates view](screenshots/dashboard-estimates.png)
![Deferred view](screenshots/dashboard-deferred.png)
![Mobile dashboard](screenshots/dashboard-mobile.png)

Watch the system run: `auto-repair-live-simulation.mp4` in this package —
tiered estimate sent ($758, safety/soon/watch with photo evidence),
customer approves safety only ($378), $380 deferred with dated follow-ups,
billing guard blocks an unapproved $85 extra, corrected bill matches the
approval and the car is ready for pickup.

## 1. What this system does, in one paragraph

A car is on the lift, the technician has found the work, and then everything
waits on a phone call the customer does not answer. Approval delays are the
top communication problem in repair shops, and declined work is usually
never followed up. This system sends one clear tiered estimate — **fix
today (safety) / soon / watch** — with photo evidence noted, priced line by
line by the shop, and three easy replies: **1** approve all, **2** safety
only, **3** not now. Nothing starts until an approval is recorded. Work the
customer defers is not lost: it gets a dated follow-up plan (a photo text
at 14 days, a final advisor call at 42 days), suppressed the moment it is
booked or the customer opts out. At the end, a billing guard allows an
invoice only up to the approved total — an unapproved extra blocks the
invoice and alerts the owner before the customer ever sees it.

## 2. The parts, and what each one is

| Part | File | What it is |
|---|---|---|
| n8n workflow | `auto-repair-workflow.json` (16 nodes, 4 webhooks) | The brain: estimate intake + tiering, approval replies, declined follow-up, billing guard. Import into n8n. |
| Workflow builder | `build_workflow.py` | Regenerates `auto-repair-workflow.json` from readable source. Edit logic here, re-run, re-import. |
| Owner dashboard | `dashboard/` (Node + SQLite, zero dependencies) | Overview, estimates, deferred work, tasks, activity. |
| Workflow tests | `test_workflow.js` | Runs the exact code inside the workflow JSON (23 tests). |
| Dashboard tests | `dashboard/test.js` | Statuses, deferred dates, billing guard, tasks, stats (34 tests). |
| Simulation | `capture_simulation_frames.js`, `make_simulation_video.py` | Real dashboard + exact workflow code, frame by frame, edited to video. |

The four webhooks (POST, JSON in, JSON out):

- `auto-estimate` — inspection finished: customer, vehicle, line items with
  shop-set prices and tiers, photo-evidence flag.
- `auto-approval-reply` — the customer's reply (1 / 2 / 3 / HUMAN / STOP /
  free text).
- `auto-followup` — a scheduled deferred-work follow-up step comes due.
- `auto-job-complete` — job finished, with approved and final totals.

Every webhook returns the customer message text and any owner alert/task.
Sending those messages happens through the shop's own WhatsApp Business API
or SMS number with approved templates (§8); the workflow decides *what* to
say and *what state* everything is in.

## 3. Requirements

- n8n (self-hosted or cloud) to import `auto-repair-workflow.json`.
- Node.js ≥ 22.5 for the dashboard (uses built-in `node:sqlite`; nothing
  to install).
- At go-live: the shop's messaging number (WhatsApp Business API or SMS)
  with approved templates for the estimate, follow-up and pickup messages,
  plus the shop's real price book — every estimate line price is set by the
  shop, never by this system.

## 4. Configuration

Logic and message wording live in `build_workflow.py`. After any change:
`python3 build_workflow.py`, re-import the JSON into n8n, and run
`node test_workflow.js`.

Dashboard: `cd dashboard && node seed.js --reset` loads labelled Sample
data; `node server.js` serves http://localhost:4177 (`PORT` env to change).
Dashboard wiring for n8n output nodes:

- Estimate intake output → `POST /api/estimates`
- Approval reply output → `POST /api/estimates/:id/approval`
- Follow-up output → `POST /api/estimates/:id/followup`
- Owner books deferred work in → `POST /api/estimates/:id/book-deferred`
- Job completion output → `POST /api/estimates/:id/complete`
- Complete a task → `POST /api/tasks/:id/done`

Unknown workflow statuses are rejected by the dashboard, never guessed.

## 5. Prices — sourced sample medians, never invented

The system never invents a price. Every estimate line carries a price set
by the shop; a line with no price **holds the whole estimate** and creates
an owner task ("no price was guessed"). Sample data uses real US invoice
medians so the package reads true to the market: ARI, 556,458 invoices from
3,622 independent shops (Nov 2025–Oct 2026), parts + labor before tax —
https://ari.app/2026/10/car-repair-costs/

| Job | Sample price | Middle half of invoices |
|---|---|---|
| Front brake pads + rotors | $378 | $261–490 |
| Battery replacement | $295 | $201–405 |
| Alternator replacement | $464 | $288–640 |
| Brake fluid flush | $150 | — |
| Oil change | $85 | $67–115 |

## 6. How a job flows, step by step

1. **Inspection done.** The shop system (or advisor) posts the estimate:
   customer, US phone, vehicle, tiered line items with prices, and whether
   technician photos are attached. The workflow validates the phone,
   totals each tier, and scores priority — safety work, value and photo
   evidence make an estimate HOT so advisors chase it first.
2. **Estimate sent.** One message: photo note, the three tiers with prices,
   the total, and "Reply 1 approve all / 2 safety only / 3 not now.
   Nothing starts until you approve." A missing price or bad phone holds
   the estimate with an owner task instead of sending something wrong.
3. **Approval.** Reply 1 approves everything; work may start. Reply 2
   approves safety only — the rest becomes a deferred record with follow-up
   dates. Reply 3 declines; if safety work was declined, an advisor-call
   task is raised, because that customer needs a human conversation, not a
   text. Complaints go to the owner urgent; HUMAN hands off; STOP opts out;
   anything unclear gets a clarifying reply — approval is never guessed.
4. **Deferred follow-up.** At 14 days a photo text names the exact deferred
   item and its price, with an easy no. At 42 days the final step is an
   advisor-call task, not another text. Follow-ups are suppressed if the
   work is already booked, the customer opted out, or that step already
   went out.
5. **Billing guard + pickup.** When the job is complete, the invoice is
   allowed only up to the approved total. An unapproved extra (say an $85
   oil change nobody approved) blocks the invoice and raises an urgent
   owner task. Within the approved total: ready-for-pickup message, invoice
   amount, review request, and a next-service reminder set from the
   shop-given interval.

## 7. Dashboard guide

- **Overview** — waiting approvals and their value, approved work, deferred
  value, follow-ups due, invoices held by the billing guard, open tasks,
  one chart of estimates by status, and what needs attention first.
- **Estimates** — every estimate with tiers, totals, priority and status.
- **Deferred** — deferred work with its follow-up dates; **Booked in**
  stops all further follow-ups for that record.
- **Tasks** — advisor calls, held estimates, billing-guard alerts,
  complaints. Urgent tasks are marked.
- **Activity** — the full event log. Activity appears only here, never
  duplicated in Tasks.

Full-width layout, collapsible sidebar, mobile hamburger. English short
labels. Sample records carry a Sample tag.

## 8. Going live, honestly

- Import `auto-repair-workflow.json` into the shop's n8n and publish it;
  point the shop system / advisor form at the four webhooks.
- Connect the shop's WhatsApp Business API or SMS number and get the
  estimate, follow-up and pickup templates approved. Until then the
  workflow returns message text but sends nothing itself.
- Load the shop's real price book. Sample medians must not be quoted to
  real customers.
- Photo evidence: attach technician photos through the messaging channel;
  the workflow records that photos exist and says so in the estimate.
- Scheduling: fire `auto-followup` from n8n's schedule trigger (or cron)
  for records whose 14/42-day dates are due; the dashboard's Deferred tab
  shows what is due.
- Keep the billing guard on. It only works if `approved_total_usd` sent at
  job completion is the recorded approval, not a re-typed number.

## 9. Open-source shop systems this can sit beside

- ARK Core — self-hosted shop management (repair orders, inspections,
  estimates/approvals), AGPL-3.0: https://github.com/EdwardSoaresJr/ark-core
- CarCare — workshop system, AGPL-3.0: https://github.com/rene98c/carcareco
- Garage Management System — job cards, estimates, invoicing, MIT:
  https://github.com/jamalnasir/garage-management-system

This system does not replace the shop's management software; it is the
approval, follow-up and billing-guard layer on top of it.

## 10. Testing

```
node test_workflow.js        # 23/23 — exact workflow code
cd dashboard && node test.js # 34/34 — dashboard logic, throwaway DB
```

Tests cover tier totals, HOT scoring, missing-price hold, STOP, all three
approval replies, complaint/HUMAN/clarify, follow-up suppression (booked,
opted out, already sent), the 42-day advisor-call task, and the billing
guard (not completed, unapproved extra, within approval, missing totals).
