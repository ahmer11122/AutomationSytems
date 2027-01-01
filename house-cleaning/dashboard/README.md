# House Cleaning Revenue Recovery — Owner Dashboard

**Ahmer Ali — ** · Companion dashboard for the n8n
House Cleaning Revenue Recovery automation (`../house-cleaning-workflow.json`).

The owner sees every enquiry in one place: leads scored HOT / WARM / OWNER,
instant quotes from the rate card, Day 1 / 3 / 7 follow-ups, and Google
reviews requested after each completed job.

## Run it

Requires Node.js 22.5+ (uses the built-in `node:sqlite`). **Zero dependencies —
nothing to install.**

```bash
cd dashboard
node server.js          # → http://localhost:4173
```

First run seeds clearly-labelled **Sample data** (sample leads, not real
customers — every sample lead carries a Sample tag in the UI). Reset any time:

```bash
node seed.js --reset
npm test                # 19 API checks on a scratch DB
```

Environment: `PORT` (default 4173), `DB_PATH` (default `./data.db`).

## What it does

| View | Purpose |
|---|---|
| Overview | Stats, one chart (leads by status), leads needing attention |
| Leads | HOT-first list with quotes and status actions (booking stops the follow-up sequence; completing a job schedules the review request) |
| Jobs | Booked/completed jobs, follow-ups due, reviews |
| Activity | Event trail — shown only in this tab |

**Simulate missed call** (top bar) posts a Sample enquiry through the same
intake logic as the n8n webhook — watch it score HOT, quote instantly and
schedule follow-ups.

Full-width fluid layout with a collapsible sidebar on desktop and a hamburger
menu on mobile. English short labels, flat colours, lime as a small accent,
hairline rows, one simple chart, quiet motion.

## API

```
GET    /api/stats                 totals for the stat cards
GET    /api/leads?status=&priority=&source=&q=
POST   /api/leads                 create lead (+ quote + follow-up plan)
POST   /api/intake                same shape as the n8n webhook payload
PATCH  /api/leads/:id             { status, priority }
GET    /api/quotes   PATCH /api/quotes/:id
GET    /api/followups             POST /api/followups/:id/complete
GET    /api/reviews  GET /api/chart  GET /api/events
```

## How it connects to the automation

The n8n workflow stays the engine (intake webhook → score → quote → reply →
follow-ups → review request). This dashboard is the owner's window on the same
data model (`leads`, `quotes`, `followups`, `reviews`, `events` in SQLite).
At go-live, point the workflow's log/CRM step at this API (or swap SQLite for
the client's CRM) and load the client's own rate card in `db.js` (`RATES`) —
the shipped rates are the Australia market average in AUD, researched
2026-12-30 (3 bed / 2 bath fortnightly = A$189).

Rules enforced in code, same as the workflow: no price is invented without
bedroom/bathroom details, `STOP` opts out, complaints go to the owner with no
sales follow-up, and a booking stops the Day 1/3/7 sequence.

## Design & licences

- Single-file UI (`public/index.html`), zero dependencies. Motion follows
  Emil Kowalski's design-engineering principles: transform/opacity only,
  strong ease-out `cubic-bezier(0.23,1,0.32,1)`, press feedback `scale(.97)`,
  `prefers-reduced-motion` variant.
- Brand: Ahmer Ali S-mark, ink `#15301D`, lime `#C8F53A` as a small
  accent, light mode. Logo colours only.
