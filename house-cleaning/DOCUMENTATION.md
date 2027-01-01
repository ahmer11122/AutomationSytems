# Documentation — House Cleaning Revenue Recovery System
**Ahmer Ali — ** | v1, 2026-12-30 | Easy wording, company-level

## Ye system kya karta hai
1. Customer call miss kare, form bhare ya WhatsApp kare — system foran jawab bhejta hai.
2. Ghar ki details (bedroom/bathroom) hon to usi waqt price estimate milta hai.
3. Jawab na aaye to Day 1, Day 3, Day 7 par polite follow-up jata hai. Customer reply kare to follow-up ruk jata hai.
4. Job complete ho to review request aur regular plan ki offer jati hai.
5. Complaint aaye to system khud jawab nahi ghumata — owner ko alert jata hai.

## Files
- `house-cleaning-workflow.json` — n8n mein import karne wali file (12 nodes)
- `CASE-STUDY.md` — problem, research, solution, limits
- `house-cleaning-diagram.png` — system diagram (device frame)
- `test_workflow.js` — QA test, `node test_workflow.js` se chalta hai (20 checks)

## Requirements (live karne ke liye)
- n8n (self-hosted ya cloud) — workflow import karne ke liye
- Ek messaging channel: WhatsApp Business API **ya** SMS provider (US numbers ke liye A2P 10DLC registration zaroori hai; sirf un logon ko message jaye jinhon ne rabta kiya / consent diya)
- Client ka real rate card (base price, per bedroom, per bathroom, weekly/biweekly/monthly discount)
- Google review link (Google Business Profile se)
- Optional next step: calendar/CRM (Jobber, Housecall Pro, Google Calendar) reminders aur slot locking ke liye

## Setup steps
1. n8n kholein → Workflows → Import from File → `house-cleaning-workflow.json` select karein.
2. **Instant Quote Estimate** node kholein. `RATES` mein Australia market-average rates (AUD, researched 2026-12-30 — HIREtrades/Simply Maid 2026) pehle se set hain; client ke apne rates hon to woh likhein.
3. Apna messaging channel connect karein: workflow ka `instant_reply` text us channel se bhejein (WhatsApp/SMS node ya HTTP request). Owner alert ke liye `owner_alert` text owner ke number/email par bhejein.
4. Lead sources ko webhook se jodein: `POST /webhook/cleaning-lead-intake` par ye fields bhejein — `source` (missed_call/form/whatsapp/google), `name`, `phone`, `message`, `bedrooms`, `bathrooms`, `frequency` (weekly/biweekly/monthly/one_time), `area`, `preferred_time`.
5. Job complete hone par `POST /webhook/cleaning-job-completed` par `name`, `phone`, `lead_id`, `google_review_link` bhejein. Review request 4 ghante baad bhejna recommended hai.
6. Workflow ko **Active** karein. Pehle apne number par test karein: ek missed-call wala test lead, ek STOP, ek complaint.

## Har node kya karta hai
| Node | Kaam |
|---|---|
| Lead Intake Webhook | Har lead yahan aata hai |
| Normalize Lead | Phone saaf/check, STOP pehchan, ek hi format |
| Valid Phone + Not Opted Out? | Galat number / STOP wale aage nahi jate |
| Classify Intent + Score | Quote/reschedule/complaint/recurring + HOT/WARM priority |
| Instant Quote Estimate | Rate card se estimate; details na hon to sawal list |
| Build Reply + Follow-up Plan | Foran jawab, Day 1/3/7 plan, owner alert text |
| Respond Instant Reply | Jawab wapas bhejta hai |
| Log Invalid / Opt-out | Skipped leads ka record |
| Respond Skipped | Invalid/STOP lead ko jawab — webhook hang nahi hota |
| Job Completed Webhook | Job khatam hone ki khabar |
| Review + Recurring Offer | Review request + regular plan offer |
| Respond Job Completed | Jawab wapas |

## Rules jo system follow karta hai
- **STOP** likhne wale ko dobara message nahi jata.
- Details ke baghair price invent nahi hota.
- Review ke badle discount/gift offer nahi hota (Google policy).
- Complaint par owner ko alert jata hai, bot customer ko ghumata nahi.
- Follow-up sirf un ko jata hai jinhon ne quote manga tha; reply aate hi ruk jata hai (CRM status se enforce karein).

## QA status
- Code-node test harness: **20/20 PASS** (2026-12-30). Chalane ke liye: `node test_workflow.js`
- n8n canvas live test: **DONE 2026-12-31 01:08 PKT**. Local n8n 2.50.22 live, workflow import + Published, real webhook tests: missed-call lead HOT 95 quote AUD 189, complaint OWNER alert (keyword fix ke baad), STOP skipped, job-completed review request. Real screenshots: n8n-canvas.png, n8n-canvas-zoom.png, workflow-execution.png. Live recording: house-cleaning-workflow-live.mp4 (Drive: https://drive.google.com/file/d/1A-r7Etydz_mh1ICN-Ks_XJSkk5-kWOeH/view?usp=drivesdk). Evidence: live-evidence/live-webhook-tests.txt.

## Common mistakes
- Client ke rates Australia average se alag hon aur `RATES` na badla jaye → quote market se hatt kar jayega. Go-live se pehle `RATES` client rates se confirm karein.
- Bina consent ke marketing SMS bhejna → number block ho sakta hai. Sirf inbound leads ko reply/follow-up karein.
- Jobber/Housecall Pro pehle se use ho raha ho to un ke reminders duplicate na banayein — pehle woh ON karein, ye system sirf gaps bhare.

## v1.1 hourly QA recheck (2026-12-30, 20:17 PKT run)
- Fixed: invalid/STOP lead webhook ab respond karta hai (Respond Skipped node) — pehle hang ho sakta tha.
- Fixed: complaint/reschedule par sales follow-up (Day 1/3/7) nahi jata; complaint priority OWNER.
- Fixed: bathrooms missing hon to quote assume nahi hota; 'stop by tomorrow' opt-out nahi; fortnightly=biweekly; absurd home size clamp.
- Fixed: Google review link missing ho to placeholder customer ko nahi jata — needs_setup flag aata hai.
- QA ab 20/20 PASS (8 naye edge-case checks).

## Owner Dashboard (saath mein milta hai)
- Folder: `dashboard/` — Node.js 22.5+ chahiye, koi install nahi (zero dependencies, SQLite built-in).
- Chalayein: `cd dashboard && node server.js` → http://localhost:4173
- Pehli dafa Sample data aata hai (har sample lead par Sample tag hai, real customer nahi). Reset: `node seed.js --reset`. Test: `npm test` (19 API checks).
- Views: Overview (stats, ek chart), Leads (HOT pehle, status change), Jobs (booked/completed, follow-ups due, reviews), Activity (sirf Activity tab mein). Desktop par collapsible sidebar, mobile par hamburger menu. English short labels, ink/lime logo colours.
- "Simulate missed call" button se Sample enquiry daal kar pura flow dekha ja sakta hai: score → quote → follow-up plan.
- Go-live par: client ke apne rates `dashboard/db.js` ke `RATES` mein likhein (abhi Australia market average AUD hain), aur n8n workflow ka log step is dashboard ki API se jodein. Detail: `dashboard/README.md`.

## Case study + walkthrough video
- Case study: `HOUSE-CLEANING-CASE-STUDY.html` — Mike ke template par, real n8n canvas + dashboard screenshots, video links andar.
- Walkthrough v2 (edited, section-by-section zoom + captions + music): `house-cleaning-walkthrough-v2.mp4`.
- Purani raw recording (`house-cleaning-workflow-live.mp4`) final nahi hai — v2 us ki jagah hai.

## Live simulation (2026-12-31 08:56 PKT hourly run)
- Full live run done: missed-call Sample lead CLN-MYB1CJXK -> n8n instant reply
  AUD 189 (3 bed / 2 bath fortnightly), HOT score 95 -> dashboard lead 30
  quoted -> booked (Day 1/3/7 follow-ups stop) -> completed -> job-completed
  webhook review request (send after 4 hours). Evidence:
  `live-evidence/live-simulation-2026-12-31.txt`, frames `simulation-frames/`.
- Edited video: `house-cleaning-live-simulation.mp4` (20s, cuts, slow zoom,
  captions, quiet music, no login/loading; Sample customer labelled).
  Drive: https://drive.google.com/file/d/1Grp4SbVLN-aUWnJop_CilBJYAAUUSoKl/view?usp=drivesdk
  Link added inside the case study next to the walkthrough video.
- Tests re-run this run: workflow QA 20/20, dashboard 18/18.
- Still pending: GitHub upload (Mike connects Git), real WhatsApp/SMS channel
  + client rate card for a real client go-live.

## Cleanup run (2026-12-31 20:56 PKT, locked design rules)
- Dashboard rebuilt on the approved clean design: full-width fluid,
  collapsible sidebar + mobile hamburger, English short labels, flat
  ink/lime logo colours, hairline rows, one chart, Activity only in the
  Activity tab. Views: Overview / Leads / Jobs / Activity. Sample leads
  labelled Sample (`is_sample` field). Mobile overflow 0px on every tab.
- Case study rebuilt as `HOUSE-CLEANING-CASE-STUDY.html` on Mike's template
  with real n8n canvas + dashboard screenshots and video links inside.
  Old V2/portfolio HTML files removed from the package.
- Fresh simulation run: missed call (Sample customer Ava) -> HOT 95 ->
  A$189 fortnightly quote -> dashboard quoted -> booked -> completed ->
  review request. Honest mode: n8n webhook was not reachable in this
  instance (fetch failed, owner sign-in pending, no reset attempted), so
  the exact workflow node code ran against the real dashboard API.
  Video rebuilt: `house-cleaning-live-simulation.mp4` (20s, zoompan,
  music bed, ink/lime), updated in place on Drive (same file ID).
- Tests: workflow 20/20, dashboard 19/19.
- Go-live still needs: WhatsApp Business API / SMS channel + message
  templates connected, client's own rate card, Google review link.
