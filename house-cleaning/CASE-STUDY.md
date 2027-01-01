# Case Study — House Cleaning Revenue Recovery System
**Ahmer Ali — ** | System #5 | Built 2026-12-30 (SS-ResearchTopic hourly work)

## Mini story
Ek house-cleaning owner ka din aisa hota hai: crew kisi ke ghar ke andar hai, phone baj raha hai, koi utha nahi sakta. Website form raat ko bhara gaya, jawab subah mila — tab tak customer doosri company ko book kar chuka. Quote bheja, phir follow-up bhool gaye. Job acha hua, lekin review kisi ne manga hi nahi. Demand hai, kaam acha hai — paisa handoff mein leak ho raha hai: inquiry → quote → schedule → job → review.

Research mein yehi pattern baar baar mila. Cleaning companies calls is liye miss karti hain kyun ke kaam dono haathon wala hai; jo pehle reply kare, job usi ko milta hai. Recurring client ek dafa ki cleaning nahi hota — weekly/biweekly plan saal bhar ki income hai, is liye ek missed call ek khoya hua annual contract ban sakta hai. Quote follow-up bhi waisa hi hai: pehle message par jawab na dene walon ka bara hissa doosre/teese touch par haan kehta hai, lekin owner ke paas yaad rakhne ka system nahi hota.

## Problem (research se)
1. **Missed calls** — crew job par, phone unanswered, koi text-back nahi, lead competitor ke paas.
2. **Slow quote reply** — form/WhatsApp ka jawab ghanton baad; customer pehle reply wale ko book karta hai.
3. **Quote follow-up missing** — quote bheja aur bhool gaye; Day 2/3 aur Day 7 ka check-in kabhi gaya hi nahi.
4. **No-shows / cancellations** — reminder na ho to customer bhool jata hai, crew ka time zaya.
5. **Zero review velocity** — khush customer se review manga hi nahi gaya, Google par competitor aage.
6. **Owner admin overload** — scheduling, confirmations, payment chase mein haftay ke ghante zaya.

Sources (checked 2026-12-30):
- https://www.recepta.ai/blog/cleaning-service-booking
- https://godigitalapps.com/blog/ai-for-cleaning-companies
- https://smbautomation.io/blog/cleaning-business-automation-playbook
- http://dael.ai/blog/cleaning-quote-requests
- https://howtogetcommercialcleaningcontracts.com/how-to-automate-a-cleaning-business/
- https://humanai.news/ai-for/cleaning-and-landscaping

Note: upar wale sources vendor/agency content hain, in ke numbers (revenue recovery, percentages) un ke apne claims hain — hum inhein apna result nahi kehte. Hum sirf workflow problem le rahe hain jo sab mein common hai.

## Solution — jo system banaya
n8n workflow (12 nodes), do entry points:
- **Lead intake webhook** (`cleaning-lead-intake`): missed call, form, WhatsApp, Google — sab ek shape mein normalize, phone validate, STOP opt-out check.
- **Intent + score**: quote / reschedule / complaint / recurring pehchanta hai; missed-call + recurring + details wale lead ko HOT score, owner ko "reply in 5 min" alert.
- **Instant quote estimate**: rate card se bedrooms/bathrooms/frequency par estimate. Details na hon to quote invent nahi karta — sawal poochta hai.
- **Instant reply + follow-up plan**: SMS/WhatsApp jawab foran; Day 1 quote check, Day 3 slot hold, Day 7 last check — reply aate hi sequence rukna CRM status se enforce hoga.
- **Job completed webhook** (`cleaning-job-completed`): 4 ghante baad Google review request (koi incentive nahi — Google policy safe) + weekly/biweekly recurring plan offer.
- **Complaint handling**: auto-reply games nahi — owner ko alert, case number customer ko.

## QA (actual test, 2026-12-30)
Workflow ke asal Code nodes ko test harness se chalaya gaya — **20/20 PASS**:
missed-call HOT scoring, quote math (3 bed/2 bath fortnightly = AUD 189, Australia market rates par), details na hon to quote invent na karna, STOP opt-out, invalid phone skip, complaint escalation, reschedule intent, review link bina incentive ke.

## Truthful limits
- Rate card **Australia market average (AUD)** hai, researched 2026-12-30: 3 bed/2 bath regular clean A$175–365/visit (HIREtrades 2026, Sydney/Melbourne/Brisbane price lists https://www.hiretrades.com.au/cost-guides/cleaning/how-much-does-house-cleaning-service-cost), fortnightly typical A$189, one-off median A$217 (Simply Maid market check Oct 2026 https://simplymaid.com.au/pricing). System formula isi par anchored hai: 3bed/2bath one-time A$210, fortnightly A$189. Client ke apne rates go-live par is ki jagah aayenge; estimate final price nahi.
- Live SMS/WhatsApp bhejne ke liye client ka number/API (WhatsApp Business API ya SMS provider, US mein A2P 10DLC registration) connect karna hoga. Workflow reply text + follow-up plan banata hai; bhejna connected channel se hoga.
- Reminder/no-show sequence aur payment reminders is v1 mein design/follow-up plan tak hain; calendar (Jobber/Housecall Pro/Google Calendar) connect kar ke next version mein live honge — agar client pehle se Jobber use karta hai to us ke built-in reminders pehle ON karne chahiye, duplicate nahi banana.
- n8n canvas screenshot abhi pending hai: local n8n ka SQLite driver is environment mein load nahi ho raha (exact error documentation mein). Diagram attached hai, canvas shot n8n fix ke baad add hoga — fake screenshot nahi lagaya.

## Sell angle
Ye fancy AI nahi hai. Ye owner ke roz ke leak band karta hai: har missed call ka foran jawab, har quote ka follow-up, har job ke baad review aur recurring offer. System client ke maujooda number aur calendar ke saath lagta hai, staff ko kuch naya seekhna nahi padta.

## v1.1 hourly QA recheck (2026-12-30, 20:17 PKT run)
- Fixed: invalid/STOP lead webhook ab respond karta hai (Respond Skipped node) — pehle hang ho sakta tha.
- Fixed: complaint/reschedule par sales follow-up (Day 1/3/7) nahi jata; complaint priority OWNER.
- Fixed: bathrooms missing hon to quote assume nahi hota; 'stop by tomorrow' opt-out nahi; fortnightly=biweekly; absurd home size clamp.
- Fixed: Google review link missing ho to placeholder customer ko nahi jata — needs_setup flag aata hai.
- QA ab 20/20 PASS (8 naye edge-case checks).
