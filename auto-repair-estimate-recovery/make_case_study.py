#!/usr/bin/env python3
"""Build AUTO-REPAIR-CASE-STUDY.html on Mike's template.

Keeps the template's head/CSS/fonts/logo/JS and section structure exactly;
replaces all content with Auto Repair Estimate Recovery and embeds real
screenshots. Facts as supplied from the auto repair research/system build;
sample customers labelled Sample; US sample prices labelled indicative
with sources. The shop sets every price; the system never invents one.
"""
import base64, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent
TPL = pathlib.Path.home() / "workspace/case-study-template/ahmer-ali-case-study-template.html"
if not TPL.exists():
    TPL = pathlib.Path.home() / "workspace/case-study-template/ahmer-ali-case-study-template.html"
OUT = ROOT / "AUTO-REPAIR-CASE-STUDY.html"
VIDEO = "https://drive.google.com/file/d/1noVB_dZMrKE7XNg9rOh4N2FEhtPoc_2T/view?usp=drivesdk"

tpl = TPL.read_text()
head = tpl[: tpl.index("</style>")]
head = head.replace(
    'content="House Cleaning Revenue Recovery: a UX and automation case study by Ahmer Ali."',
    'content="Auto Repair Estimate Recovery: a tiered-estimate approval, deferred-work follow-up and billing-guard automation case study for independent auto repair shops in the United States, by Ahmer Ali."')
head = head.replace("<title>House Cleaning Revenue Recovery</title>",
                    "<title>Auto Repair Estimate Recovery — Ahmer Ali</title>")

EXTRA_CSS = """
/* real screenshots + video (same tokens as template) */
.shot{border:1px solid var(--line-2);border-radius:18px;overflow:hidden;background:var(--white);box-shadow:var(--shadow)}
.shot img{display:block;width:100%;height:auto}
.c-stage .shot{box-shadow:0 4px 14px rgba(21,48,29,.07),0 50px 100px -30px rgba(21,48,29,.34),0 0 0 8px rgba(255,255,255,.55)}
.shot-cap{display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap;margin-top:14px;font-size:13px;color:var(--muted)}
.shot-cap b{color:var(--ink)}
.shot-grid{display:grid;grid-template-columns:minmax(0,3fr) minmax(0,2fr);gap:28px;align-items:start;margin-top:28px}
.phone-shot{width:306px;border-radius:48px;background:var(--white);border:1px solid var(--line-2);padding:9px;box-shadow:var(--float)}
.phone-shot img{display:block;width:100%;height:auto;border-radius:39px;border:1px solid var(--line)}
.video-cta{display:inline-flex;align-items:center;gap:10px;background:var(--ink);color:#fff;font-weight:700;font-size:15px;padding:14px 22px;border-radius:12px;text-decoration:none;transition:transform .12s var(--ease)}
.video-cta:active{transform:scale(.97)}
.video-cta svg{color:var(--lime)}
.c-video{position:absolute;left:96px;top:490px;z-index:4;padding:10px 16px;font-size:14px}
.rate.main .visits i{background:rgba(21,48,29,.22)}
.rate.main .visits i.on{background:var(--ink)}
.src{font-size:12.5px;color:var(--muted);line-height:1.6}
@media screen and (max-width:960px){.shot-grid{grid-template-columns:1fr}.phone-shot{margin:0 auto}}
@media screen and (max-width:899px){.c-video{position:static;margin-top:22px;align-self:flex-start}}
"""
head += EXTRA_CSS + "</style>"

# logo symbol defs + JS from template (JS adapted below)
defs = re.search(r'<svg width="0".*?</svg>', tpl, re.S).group(0)
js = tpl[tpl.rindex("<script>"):]
js = re.sub(r'var order = \[.*?\];',
            'var order = ["estimate","e1","score","e2","price","e3","message","e4","alert","e5","waiting","e6","reply","e7","deferred","e8","job","e9","billing","e10","pickup","e11","db","e12","dash"];', js, flags=re.S)
js = re.sub(r'var says = \{.*?\};',
            'var says = { estimate: "Estimate arrived from the shop", score: "Validating and scoring priority", price: "Price check: every line priced by the shop", message: "Tiered estimate sent with photo note", alert: "Owner alerted: hot estimate", waiting: "Waiting on approval, bay held", reply: "Reply handled: 1, 2, 3 or HUMAN", deferred: "Deferred work gets dated follow-ups", job: "Job completed", billing: "Billing guard: invoice allowed or held", pickup: "Ready for pickup, review requested", db: "Saved to the database", dash: "Dashboard updated" };', js, flags=re.S)
js = re.sub(r'/\* Dashboard: simulate an enquiry \*/.*?/\* Data model', '/* Data model', js, flags=re.S)
js = js.replace('"Run an enquiry"', '"Run an estimate"')
js = js.replace('/* Workflow: run one enquiry through */', '/* Workflow: run one estimate through */')

def img(rel, alt):
    data = base64.b64encode((ROOT / rel).read_bytes()).decode()
    return f'<img src="data:image/png;base64,{data}" alt="{alt}">'

ICONS = {
 "check": '<path d="M20 6 9 17l-5-5"/>',
 "x": '<path d="M18 6 6 18M6 6l12 12"/>',
 "phone": '<path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6A19.79 19.79 0 0 1 2.12 4.18 2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72c.13.96.37 1.9.72 2.81a2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45c.91.35 1.85.59 2.81.72A2 2 0 0 1 22 16.92z"/>',
 "msg": '<path d="M7.9 20A9 9 0 1 0 4 16.1L2 22Z"/>',
 "shield": '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/><path d="m9 12 2 2 4-4"/>',
 "chart": '<path d="M3 3v16a2 2 0 0 0 2 2h16"/><path d="M7 15v3M12 10v8M17 6v12"/>',
 "db": '<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5v14a9 3 0 0 0 18 0V5"/><path d="M3 12a9 3 0 0 0 18 0"/>',
 "star": '<path d="M11.5 2.3a.5.5 0 0 1 1 0l2.6 5.6 6 .7a.5.5 0 0 1 .3.9l-4.4 4.1 1.2 5.9a.5.5 0 0 1-.8.5L12 17l-5.4 3a.5.5 0 0 1-.8-.5l1.2-5.9L2.6 9.5a.5.5 0 0 1 .3-.9l6-.7z"/>',
 "clock": '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
 "pin": '<path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z"/><circle cx="12" cy="10" r="3"/>',
 "cash": '<rect x="2" y="6" width="20" height="12" rx="2"/><circle cx="12" cy="12" r="2"/><path d="M6 12h.01M18 12h.01"/>',
 "search": '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
 "bell": '<path d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9"/><path d="M10.3 21a1.94 1.94 0 0 0 3.4 0"/>',
 "play": '<path d="m6 4 14 8-14 8Z"/>',
 "flame": '<path d="M12 3q1 4 4 6.5t3 5.5a1 1 0 0 1-14 0 5 5 0 0 1 1-3 1 1 0 0 0 5 0c0-2-1.5-3-1.5-5q0-2 2.5-4"/>',
 "undo": '<path d="M9 14 4 9l5-5"/><path d="M4 9h10.5a5.5 5.5 0 0 1 0 11H11"/>',
 "cal": '<rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/>',
 "zap": '<path d="M13 2 3 14h9l-1 8 10-12h-9l1-8z"/>',
 "list": '<path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"/>',
 "wrench": '<path d="M14.7 6.3a4.5 4.5 0 0 0-6 6L3 18l3 3 5.7-5.7a4.5 4.5 0 0 0 6-6L14 13l-3-3 3.7-3.7z"/>',
 "camera": '<path d="M14.5 4h-5L7 7H4a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2h-3l-2.5-3z"/><circle cx="12" cy="13" r="3"/>',
 "gauge": '<path d="m12 14 4-4"/><path d="M3.34 19a10 10 0 1 1 17.32 0"/>',
}
def ico(name, size=20, cls="ico"):
    return (f'<span class="{cls}"><svg aria-hidden="true" xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
            f'viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
            f'stroke-linejoin="round">{ICONS[name]}</svg></span>')
def ic(name, size=16):
    return (f'<svg aria-hidden="true" xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
            f'viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
            f'stroke-linejoin="round">{ICONS[name]}</svg>')
def foot(label, num):
    return (f'<div class="board-foot"><div>Ahmer Ali</div><span>{label}</span><span>{num}</span></div>')
def head_block(h2, lede):
    return f'<header class="head"><h2 class="h2">{h2}</h2><p class="lede">{lede}</p></header>'
def ticks(items, off=False):
    icon = "x" if off else "check"
    lis = "".join(f"<li>{ic(icon,17)}<span>{t}</span></li>" for t in items)
    return f'<ul class="ticks{" off" if off else ""}">{lis}</ul>'

S = []  # sections

# ---------- 01 cover ----------
S.append(f'''<section class="board cover" id="cover"><div class="cover-art">
<div class="brand c-brand"><div><b>Ahmer Ali</b></div></div>
<div class="c-kind">Automation case study, 2026</div>
<h1 class="c-title"><span>Auto Repair Estimate</span> <span>Recovery</span></h1>
<p class="c-sub">Approvals in minutes. Deferred work kept.</p>
<svg class="c-scribble" viewBox="0 0 392 26" fill="none" aria-hidden="true"><path d="M4 19C92 10 232 6 386 14M70 9c70-5 140-6 205-2M128 22c70-6 150-8 232-2" stroke="currentColor" stroke-width="4" stroke-linecap="round"/></svg>
<a class="video-cta c-video" href="{VIDEO}" target="_blank" rel="noopener">{ic("play",15)}Watch the system run</a>
<dl class="c-meta"><div class="lead"><dt>Designed and built by</dt><dd>Ahmer Ali</dd></div>
<div><dt>Industry</dt><dd>Independent auto repair</dd></div>
<div><dt>Market</dt><dd>United States</dd></div>
<div><dt>Platform</dt><dd>n8n automation</dd></div></dl>
<div class="c-dots"></div>
<div class="c-stage"><div class="shot">{img("screenshots/dashboard-desktop.png","Auto Repair Estimate Recovery owner dashboard, overview")}</div></div>
<div class="cursor c-cursor"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 3.5 20.5 10l-7.2 2.3L11 19.5z" stroke-linejoin="round"/></svg><b>Ahmer Ali</b></div>
<div class="c-alert alert">{ico("flame",20,"ico ico-ink")}<div><b>Hot estimate — watch for approval</b><span>Mike Alvarez (Sample), 2019 Ford F-150. $758 total, safety $378, score 90.</span></div></div>
</div></section>''')

# ---------- 02 overview ----------
pipe = [("wrench","Inspection done","Car on the lift, work found",0),("gauge","Priority scored","Safety, value, photo evidence",1),
        ("msg","Tiered estimate sent","Safety / soon / watch, with photos",1),("check","Reply 1, 2 or 3","Approve all, safety only, not now",1),
        ("cal","Deferred follow-up","Photo text at 14 days, call at 42",1),("shield","Billing guard","Invoice never above the approval",1),
        ("star","Pickup + review","Ready message, next-service reminder",1)]
pipe_html = "".join(f'<li>{ico(i,28,"ico sys" if s else "ico human")}<b>{b}</b><span>{t}</span></li>' for i,b,t,s in pipe)
S.append(f'''<section class="board" id="overview"><div class="wrap">
{head_block("A recovery system for the estimate that never gets answered",
 "The car is on the lift, the technician has found the work, and then everything waits on a phone call the customer does not answer. This system sends one clear tiered estimate — fix today (safety), fix soon, watch for now — with photo evidence noted and every line priced by the shop, and three easy replies: 1 approve all, 2 safety only, 3 not now. Nothing starts until an approval is recorded. Work the customer defers is not lost: it gets a dated follow-up plan. And at the end, a billing guard lets an invoice out only up to the approved total.")}
<ul class="pipe">{pipe_html}</ul>
<div class="legend"><span><i style="background:var(--lime)"></i>Handled by the system</span><span><i style="background:var(--white);border:1px solid var(--line-2)"></i>Shop or customer moment</span></div>
<div class="cols3">
<div><h3 class="h3">Project</h3><dl class="facts">
<div><dt>Client type</dt><dd>Independent auto repair shop</dd></div>
<div><dt>Works on</dt><dd>Estimates, approvals, deferred work, billing</dd></div>
<div><dt>Market</dt><dd>United States</dd></div>
<div><dt>Goal</dt><dd>Stop losing approvals, deferred work and invoice trust</dd></div></dl></div>
<div><h3 class="h3">Responsibilities</h3>
<div class="person"><span class="mono-av">AA</span><b>Ahmer Ali</b></div>
{ticks(["Business research and workflow mapping","System build in n8n (16 nodes, 4 webhooks)","Priority scoring and message copy","Owner dashboard and UI design","Connection, launch and owner handover"])}</div>
<div><h3 class="h3">Tools</h3><ul class="tools">
<li>{ic("zap",17)}n8n</li><li>{ic("msg",17)}WhatsApp Business API or SMS</li>
<li>{ic("camera",17)}Technician photo evidence</li><li>{ic("shield",17)}Billing guard</li>
<li>{ic("db",17)}Database</li><li>{ic("chart",17)}Owner dashboard</li></ul></div>
</div></div>{foot("Overview","02")}</section>''')

# ---------- 03 problem ----------
moments = [
 ("Mon 09:10","The inspection is done and the brakes are worn. The advisor calls for approval. No answer — the customer is at work.",
  "Hi, this is the shop calling about your car…","out","Approval unanswered"),
 ("Mon 13:40","Two more calls, a voicemail. The bay sits occupied, the technician waits, and the next job cannot start.",
  "Sorry, I was in meetings all morning. What did you find again?","in","Bay held, day slipping"),
 ("Mon 16:20","The customer finally hears a list of work read over the phone, with no photos and no prices in writing. They approve the brakes and put the rest off.",
  "Just do the brakes for now. The rest can wait.","in","Deferred work, no follow-up set"),
 ("Fri","The car is collected. The deferred battery is never mentioned again — until it fails somewhere else, or the bill holds a line nobody remembers approving.",
  "Wait, I do not remember agreeing to this charge.","in","Trust leaking"),
]
mom_html = ""
for time, where, bubble, side, status in moments:
    mom_html += (f'<div class="moment"><time>{time}</time><i></i><div class="box">'
                 f'<p class="where">{where}</p><p class="bubble{" out" if side=="out" else ""}">{bubble}</p>'
                 f'<p class="status">{ic("x",15)}{status}</p></div></div>')
goals = [("Approve in one reply","1, 2 or 3 — no phone tag, no bay held hostage"),("See the worn part","Photo evidence noted on every estimate"),
         ("Safety first, honestly tiered","Fix today, fix soon, watch — priced line by line"),("Deferred is not forgotten","A dated follow-up plan, with an easy no"),
         ("Bill only what was approved","Anything extra blocks the invoice, not the customer")]
goals_html = "".join(f"<li>{ico(i,18)}<span><b>{b}</b>{t}</span></li>" for i,(b,t) in zip(
    ["zap","camera","shield","cal","cash"], goals))
S.append(f'''<section class="board mist" id="problem"><div class="wrap">
{head_block("The shop was not short of work. It was waiting to be allowed to start it.",
 "Approval is the bottleneck of the service lane: the customer does not answer, the explanation happens from memory over the phone, and the work they put off is never followed up. Every leak looks small — one unanswered call, one deferred battery, one disputed line on the bill — until it is the reason a customer drives past next time.")}
<div class="day">{mom_html}</div>
<p class="note" style="margin-top:16px">An illustrative week, used to frame the problem. The pattern is what the research below measures.</p>
<div class="goals"><h3 class="h3">Goals, without slowing the service lane</h3><ul>{goals_html}</ul></div>
</div>{foot("The problem","03")}</section>''')

# ---------- 04 research ----------
def visits(pct):
    on = round(52 * pct / 100)
    return '<div class="visits" aria-hidden="true">' + "".join(
        f'<i class="{"on" if k < on else ""}"></i>' for k in range(52)) + "</div>"
insights = [
 ("phone","Approval by phone is where the day goes",
  "MOTOR surveyed 14 top-performing Philadelphia-area service shops in August 2026: 85% named customers not answering calls or messages, and 71% named delays in getting approval — yet only 42% send digital estimates with approval links. Kimoby’s benchmarks across 871 dealerships and 16.8 million repair orders show why it matters: digital estimates were approved in a median 6 minutes, against 22–23 hours for phone approvals, and repair orders with a digital conversation averaged $455.08 in customer pay against $291.12 without. Still, 76.3% of repair orders close with no digital conversation at all."),
 ("camera","Trust is the real approval problem",
  "AAA found two of three drivers distrust repair shops, led by unnecessary services being recommended (76%) and overcharging (73%). J.D. Power reported in 2026 that 64% of service customers want photo or video with the inspection, while only 26% of mass-market customers receive it. A tiered estimate with photo evidence answers both fears at once: here is the worn part, here is what can wait, here is the price of each line."),
 ("msg","Customers would rather text, and deferred work needs a date",
  "DriveSure found 68% of dealership customers prefer text updates during a service visit, against 18% who prefer a phone call. For work the customer puts off, the established follow-up pattern is a text naming the exact item with the technician photo at about two weeks, then an advisor call at about six weeks, always with an easy no. That is the plan this system sets the moment work is deferred: 14 days, then 42."),
]
ins_html = "".join(f"<li>{ico(i,20)}<div><h3 class=\"h3\">{b}</h3><p>{t}</p></div></li>" for i,b,t in insights)
S.append(f'''<section class="board" id="research"><div class="wrap">
{head_block("Sample prices anchored to what US drivers already pay",
 "Before building, we studied why approvals stall and what common jobs actually cost at independent US shops. The sample prices below are real invoice medians, labelled indicative. In the live system the shop sets every line price itself — a line with no price holds the whole estimate, and no price is ever invented.")}
<div class="research"><div class="rates">
<article class="rate main"><h3>Front brake pads + rotors</h3>
<p>The safety line in the recorded run. Across 556,458 US invoices from 3,622 independent shops (November 2025 – October 2026), front pads and rotors came to a median $378, parts and labor before tax, with the middle half of invoices between $261 and $490.</p>
<div class="amount">$378</div>{visits(51)}
<p class="vcap">Median, indicative. Dots show where $378 sits in the $261–490 middle half. Source below.</p></article>
<article class="rate"><h3>Battery replacement</h3>
<p>The fix-soon line in the recorded run: a median $295 on the same invoices, middle half $201–405. An oil change, the watch line, is a median $85 (middle half $67–115). Indicative sample medians only — never quoted to a real customer.</p>
<div class="amount">$295</div>{visits(46)}
<p class="vcap">Median, indicative. Dots show where $295 sits in the $201–405 middle half. Source below.</p></article>
</div><div><ul class="insights">{ins_html}</ul>
<p class="sources src">Price source (United States, USD, parts + labor before tax, indicative — not a price list): ARI, 556,458 invoices from 3,622 independent shops, November 2025 – October 2026, ari.app. Research sources: MOTOR service shop communication survey, August 2026 (14 Philadelphia-area shops); Kimoby service-lane benchmarks (871 dealerships, 16.8M repair orders, 12 months to February 2026); AAA driver trust findings; J.D. Power, 2026; DriveSure, 2023.</p>
</div></div></div>{foot("Market research","04")}</section>''')

# ---------- 05 persona ----------
S.append(f'''<section class="board mist" id="persona"><div class="wrap">
{head_block("Designed for the owner who is also the service advisor",
 "They write the estimate, call for approval, order the parts, calm the customer and send the bill — while the bays wait on answers. The phone work is not a side task; it is what decides whether the day’s work can start at all.")}
<div class="persona">
<div class="panel who"><span class="avatar">{ic("wrench",44)}</span><h3>The owner-advisor</h3><dl>
<div><dt>Business</dt><dd>Independent auto repair shop</dd></div>
<div><dt>Team</dt><dd>Owner, technicians, maybe one advisor</dd></div>
<div><dt>Works from</dt><dd>The service desk, between the bays</dd></div>
<div><dt>Income from</dt><dd>Approved work, done the same day</dd></div>
<div><dt>Pain</dt><dd>Unanswered approvals, forgotten deferred work</dd></div></dl>
<p class="note" style="margin-top:16px">A proto-persona built from research, not a real individual.</p></div>
<div class="panel story"><h3 class="h3">Their day</h3>
<p>The morning drop-offs are inspected by mid-morning, and then the day hinges on callbacks. Each estimate is explained from memory, line by line, to a customer who cannot see the worn part and is quietly wondering whether all of it is really needed.</p>
<p>When approval finally comes it is often partial — brakes yes, battery later — and “later” lives on a sticky note, if anywhere. Nobody has a dated plan to bring that work back, and the final bill has to match a conversation nobody wrote down.</p>
<p>Chasing every approval by phone would mean an advisor doing nothing else. That is the one hire the shop cannot justify.</p>
<blockquote>“Just do the brakes for now. The rest can wait.”</blockquote></div>
<div class="wants"><div class="panel"><h3 class="h3">Goals</h3>
{ticks(["Approvals answered in minutes","Safety work approved first","Deferred work brought back","Bills nobody can dispute"])}</div>
<div class="panel"><h3 class="h3">Frustrations</h3>
{ticks(["Bays held by unanswered calls","Explaining wear without photos","Deferred work never followed up","Billing from memory"], off=True)}</div></div>
</div></div>{foot("Persona","05")}</section>''')

# ---------- 06 journey ----------
stages = [
 ("Estimate","Explained from memory","A list read over the phone, no photos, no prices in writing — easy to distrust, easy to put off.",
  "“I can see the worn brakes.”","One tiered message: safety / soon / watch, photo evidence noted, every line priced by the shop."),
 ("Approval","Phone tag for hours","The bay waits while calls go unanswered, and the approval, when it comes, is not written down anywhere.",
  "“Reply 2, safety only.”","Reply 1 approve all, 2 safety only, 3 not now, HUMAN for a person. Nothing starts before an approval is recorded."),
 ("Deferred","Put off and forgotten","The battery, the alternator, the oil change — noted nowhere, followed up never, done somewhere else eventually.",
  "“Thanks, book me in Thursday.”","Deferred work gets a dated plan: photo text at 14 days, final advisor call at 42, suppressed once booked or opted out."),
 ("Billing","A line nobody approved","Extra work slips onto the invoice and the customer meets it at the counter, where it becomes an argument.",
  "“Exactly what I approved.”","Billing guard: an invoice above the approved total is blocked and the owner is alerted before the customer sees it."),
 ("Pickup","Collected and gone","No review asked, no next service booked, and the relationship restarts from zero at the next breakdown.",
  "“Ready when you are.”","Ready-for-pickup message with the approved total, a review request, and a next-service reminder date."),
]
labels = ["Stage","Before: the leak","Customer, with the system","The system does","Experience"]
j = '<div class="journey"><div class="j-col j-labels" style="grid-column:1">' + "".join(f"<div>{l}</div>" for l in labels) + "</div>"
for col, (name, leak_b, leak, feels, does) in enumerate(stages, start=2):
    j += (f'<div class="j-col" style="grid-column:{col}"><div class="j-stage">{ic("check",17)}{name}</div>'
          f'<div class="j-before"><span class="k">Before</span><b>{leak_b}</b>{leak}</div>'
          f'<div class="j-feels"><span class="k">Customer feels</span>{feels}</div>'
          f'<div class="j-after"><span class="k">The system does</span>{does}</div>'
          f'<div class="j-curve"></div></div>')
curve = ('<div class="curve"><svg viewBox="0 0 1000 124" preserveAspectRatio="none" role="img" '
 'aria-label="Qualitative experience curve: low and falling before, higher with the system">'
 '<polyline points="100,62 300,76 500,100 700,88 900,94" fill="none" stroke="#9AA59C" stroke-width="2" stroke-dasharray="6 6" vector-effect="non-scaling-stroke"/>'
 '<polyline points="100,34 300,24 500,40 700,28 900,12" fill="none" stroke="#A5D300" stroke-width="4" stroke-linejoin="round" vector-effect="non-scaling-stroke"/></svg></div>')
j += curve + "</div>"
S.append(f'''<section class="board" id="journey"><div class="wrap">
{head_block("Five stages, and a leak in every one",
 "The journey map puts each pain point next to the moment it happens, then gives the system a single job at that moment: make approval easy, keep deferred work alive, and never bill beyond the approval.")}
{j}
<div class="j-foot"><span><b>Across every stage:</b> the approval lived in a phone call nobody wrote down.</span>
<span>Curve is qualitative. Solid: with the system. Dashed: before.</span></div>
</div>{foot("Journey map","06")}</section>''')

# ---------- 07 process ----------
phases = [
 ("Research","Studied why approvals stall — unanswered calls, distrust, no photo evidence — and what common jobs cost at independent US shops.",
  ["Approval-delay research","Trust and photo evidence","US invoice medians"]),
 ("Map","Traced every path an estimate can take, and marked where approvals, deferred work and billing trust leaked.",
  ["Estimate journey","Reply paths 1 / 2 / 3","Billing guard rule"]),
 ("Build","Turned the map into one n8n workflow across four webhooks: estimate, approval reply, follow-up and job complete.",
  ["n8n workflow, 16 nodes","Priority scoring","Deferred follow-up plan"]),
 ("Connect","Wired it to the shop’s messaging number and the estimate flow the advisors already run.",
  ["Estimate intake","WhatsApp Business API or SMS","Owner dashboard"]),
 ("Launch","Handed over with one rule: chase what the dashboard flags, price what it holds, let the rest run.",
  ["Owner handover","Hot-estimate tasks","Dashboard running"]),
]
ph_html = "".join(f'<li><div class="dot">{ico(i,20)}</div><h3 class="h3">{b}</h3><p>{t}</p><ul>'
                  + "".join(f"<li>{x}</li>" for x in xs) + "</ul></li>"
                  for i,(b,t,xs) in zip(["search","pin","zap","msg","check"], phases))
rail = [("Inspection done","Estimate sent","Tiered, priced, photo note attached"),
        ("Same minute","Owner alerted","Hot, warm or standard, with reasons"),
        ("Customer replies","Approval recorded","1 all, 2 safety only, 3 not now"),
        ("Work deferred","Follow-up plan set","Photo text at 14 days, call at 42"),
        ("Safety declined","Advisor call raised","A person, not another text"),
        ("Job complete","Billing guard checks","Invoice allowed, or held with a task"),
        ("Ready","Pickup + review","Approved total, next-service reminder")]
rail_html = "".join(f"<li><time>{t}</time><i></i><b>{b}</b><span>{s}</span></li>" for t,b,s in rail)
S.append(f'''<section class="board mist" id="process"><div class="wrap">
{head_block("Built inside the business first, then in software",
 "Five phases took the project from research notes to a running system with a clear handover rule for the owner.")}
<ol class="phases" style="list-style:none">{ph_html}</ol>
<div class="timing"><div class="timing-head"><h3 class="h3">What happens to an estimate, every single time</h3>
<span class="note">A missing price holds the estimate and raises an owner task — no price is guessed. An unclear reply gets a clarifying question, never a guessed approval.</span></div>
<ol class="rail7" style="list-style:none">{rail_html}</ol></div>
</div>{foot("Process","07")}</section>''')

# ---------- 08 workflow ----------
def node(step, left, top, icon, b, s, hot=False):
    return (f'<div class="node{" hot" if hot else ""}" data-step="{step}" style="left:{left}px;top:{top}px">'
            f'{ico(icon,18)}<div><b>{b}</b><span>{s}</span></div></div>')
edges = ('<svg viewBox="0 0 1246 652" aria-hidden="true"><defs><marker id="ar" viewBox="0 0 8 8" refX="7" refY="4" '
 'markerWidth="8" markerHeight="8" markerUnits="userSpaceOnUse" orient="auto"><path d="M0 0L8 4L0 8Z" fill="#8FA086"/></marker></defs>'
 '<path class="edge" data-step="e1" d="M328 182H368" marker-end="url(#ar)"/>'
 '<path class="edge" data-step="e2" d="M552 182H592" marker-end="url(#ar)"/>'
 '<path class="edge" data-step="e3" d="M776 182H816" marker-end="url(#ar)"/>'
 '<path class="edge" data-step="e4" d="M1000 182H1040" marker-end="url(#ar)"/>'
 '<path class="edge" data-step="e5" d="M1132 216V272" marker-end="url(#ar)"/>'
 '<path class="edge" data-step="e6" d="M1040 320H780" marker-end="url(#ar)"/>'
 '<path class="edge" data-step="e7" d="M236 368V428" marker-end="url(#ar)"/>'
 '<path class="edge" data-step="e8" d="M328 462H368" marker-end="url(#ar)"/>'
 '<path class="edge" data-step="e9" d="M552 462H592" marker-end="url(#ar)"/>'
 '<path class="edge" data-step="e10" d="M776 462H816" marker-end="url(#ar)"/>'
 '<path class="edge dash-e" data-step="e11" d="M236 496V560"/><path class="edge dash-e" data-step="e11" d="M460 496V560"/>'
 '<path class="edge dash-e" data-step="e11" d="M684 496V560"/><path class="edge dash-e" data-step="e11" d="M908 496V560"/>'
 '<path class="edge" data-step="e12" d="M1000 594H1040" marker-end="url(#ar)"/></svg>')
flow = edges
for label, top in [("Estimate",172),("Approval",310),("Follow-up",452),("Store",584)]:
    flow += f'<span class="lane" style="top:{top}px">{label}</span>'
for top in (246,394,530):
    flow += f'<div class="rule" style="top:{top}px"></div>'
flow += node("estimate",144,148,"wrench","Estimate intake","Inspection done, tiers priced")
flow += node("score",368,148,"gauge","Validate + score","Safety, value, photo evidence")
flow += node("price",592,148,"cash","Price check","Missing price holds the estimate")
flow += node("message",816,148,"msg","Tiered message","Safety / soon / watch, photo note")
flow += node("alert",1040,148,"flame","Owner alert","Hot, warm or standard",hot=True)
flow += node("waiting",1040,272,"clock","Waiting approval","Bay held until the reply")
flow += ('<div class="group" data-step="reply" style="left:144px;top:272px;width:632px;height:96px">'
         '<div><b>Reply 1</b><span>Approve all, work may start</span></div>'
         '<div><b>Reply 2</b><span>Safety only, rest deferred with dates</span></div>'
         '<div><b>Reply 3</b><span>Not now, follow-up plan set</span></div></div>')
flow += node("deferred",144,428,"cal","Deferred follow-up","Photo text 14d, final call 42d")
flow += node("job",368,428,"check","Job complete","Approved work finished")
flow += node("billing",592,428,"shield","Billing guard","Invoice allowed or held")
flow += node("pickup",816,428,"star","Pickup + review","Approved total, next-service date")
flow += '<span class="elabel" style="left:1142px;top:236px">Sent</span>'
flow += '<span class="elabel" style="left:790px;top:296px">Reply</span>'
flow += '<span class="elabel" style="left:256px;top:403px">After reply</span>'
flow += (f'<div class="dbar" data-step="db" style="left:144px;top:560px;width:856px;height:68px">{ic("db",18)}<b>Database</b>'
         '<code>estimates</code><code>deferred_items</code><code>owner_tasks</code><code>events</code><code>invoices</code><code>customers</code></div>')
flow += node("dash",1040,560,"chart","Owner dashboard","Reads from it")
S.append(f'''<section class="board" id="workflow"><div class="wrap">
{head_block("One workflow, from inspection to approved bill",
 "Four lanes keep it readable: estimate, approval, follow-up, and store everything the dashboard needs. Sixteen n8n nodes across four webhooks — auto-estimate, auto-approval-reply, auto-followup and auto-job-complete — hold the rules, so no approval, follow-up or invoice depends on memory.")}
<div class="canvas-shell"><div class="canvas-bar"><b>Auto Repair Estimate Recovery workflow</b>
<div style="display:flex;align-items:center;gap:14px"><span class="note" id="flowStatus" aria-live="polite"></span>
<button type="button" class="btn btn-primary btn-sm no-print" id="runFlow">{ic("play",14)}<span>Run an estimate</span></button></div></div>
<div class="scroller" data-fit="1246" data-min=".62"><div class="fit-inner" style="--pz:1;width:1246px"><div class="flow">{flow}</div></div></div></div>
<p class="note" style="margin-top:14px">Workflow diagram of the built system. HUMAN hands the chat to a person; a complaint raises an urgent owner alert; exact STOP opts the customer out; an unclear reply gets a clarification question, never a guessed approval. Declined safety work raises an advisor-call task, because that customer needs a conversation, not a text.</p>
</div>{foot("Workflow","08")}</section>''')

# ---------- 09 customer screens ----------
def phone(time, title, sub, chat, cap_b, cap_s):
    return (f'<figure class="phone-col"><div class="phone"><div class="screen">'
            f'<div class="status-bar"><span>{time}</span><span class="island"></span>'
            f'<span class="sig">{ic("chart",13)}{ic("zap",13)}</span></div>'
            f'<div class="chat-head">{ico("wrench",17)}<div><b>{title}</b><span>{sub}</span></div></div>'
            f'<div class="chat anim">{chat}</div>'
            f'<div class="composer"><span>Message</span><i>{ic("msg",14)}</i></div>'
            f'</div></div><figcaption><b>{cap_b}</b><span>{cap_s}</span></figcaption></figure>')
def msg(side, text, time, d):
    return f'<p class="msg {side}" data-d style="--d:{d}s">{text}<time>{time}</time></p>'
def stamp(text, d):
    return f'<span class="stamp" data-d style="--d:{d}s">{text}</span>'

chat1 = ( msg("sys","Hi Sample Dana, your 2019 Toyota Camry inspection is done. We have attached photos of the worn parts so you can see exactly what we found.", "09:12", .1)
 + msg("sys","<b>Fix today (safety):</b> Front brake pads and rotors: $378<br><b>Fix soon:</b> Battery replacement: $295<br><b>Watch for now:</b> Oil change: $85<br>Total if we do everything: $758 (parts and labor, before tax). Nothing starts until you approve.", "09:12", .3)
 + f'<div class="quick" data-d style="--d:.45s"><i class="p">1 · Approve all</i><i>2 · Safety only</i><i>3 · Not now</i></div>'
 + msg("sys","Reply <b>1</b> to approve all ($758), <b>2</b> for safety only ($378), <b>3</b> if not now, or HUMAN to talk to us.", "09:12", .6))
chat2 = ( msg("in","2", "09:18", .1)
 + msg("sys","Thanks Sample Dana, approved: safety work only, $378 (before tax). We are starting now. The rest ($380) is noted on your file — we will check in later, no pressure.", "09:18", .3)
 + stamp("14 days later",.45)
 + msg("sys","Hi Sample Dana, checking in on the battery replacement we noted on your Camry ($295, photo attached). Want us to book it in this week? Reply with a day that suits, or NO and we will leave it there.", "10:00", .6)
 + stamp("42 days: final advisor call",.75))
chat3 = ( msg("sys","Hi Sample Dana, your 2019 Toyota Camry is ready. Your approved total was $378; anything beyond that needs your approval first, so please talk to us at pickup before paying anything extra.", "15:40", .1)
 + stamp("Bill corrected to the approval",.3)
 + msg("sys","Hi Sample Dana, your 2019 Toyota Camry is ready for pickup. Total: $378 (before tax), exactly as approved. We will remind you when the next service is due. If everything feels right, a quick Google review helps us a lot.", "16:05", .45))
S.append(f'''<section class="board mist" id="customer"><div class="wrap">
{head_block("The customer approves in one reply",
 "One message thread carries the customer from estimate to pickup. Every message explains its own reply options, and there is always a HUMAN door. Message copy below follows the built workflow and the recorded run, on a sample customer.")}
<div class="phones">
{phone("09:12","Your Repair Shop","Tiered estimate",chat1,"Safety, soon, watch — priced","Photo evidence noted, total in writing, nothing starts without approval.")}
{phone("09:18","Your Repair Shop","Safety only, rest deferred",chat2,"Deferred is not forgotten","$380 noted with a 14-day photo text and a 42-day final call, easy no.")}
{phone("16:05","Your Repair Shop","Billing guard, then pickup",chat3,"Never billed beyond approval","An unapproved extra is stopped first; pickup total matches the approval.")}
</div></div>{foot("Customer screens","09")}</section>''')

# ---------- 10 owner ----------
lock_alerts = "".join(
    f'<div class="alert">{ico(i,17,"ico ico-ink")}<div><b>{b}</b><span>{s}</span>'
    f'<span class="acts"><span class="btn btn-primary btn-sm">{a}</span></span></div></div>'
    for i,b,s,a in [("flame","Hot estimate — watch for approval","Sample Dana, 2019 Toyota Camry. $758, safety $378, photos attached. Score 90.","Call"),
                    ("shield","Invoice blocked by billing guard","$463 is $85 above the approved $378. Get written approval or remove the extra.","Review")])
intent = [
 ("flame","Hot","Safety work waiting, a high-value estimate, photo evidence attached. These are watched first and called if the reply does not come, while the bay is still held — the dashboard puts them at the top with a task.","Watch, then call"),
 ("bell","Warm","Real work with something still open: no safety item, a lower total, or no photos yet. The tiered estimate still goes out at once, and the owner sees the score and its reasons on the row.","Estimate sent, monitored"),
 ("check","Standard","Early or incomplete estimates, including any line the shop has not priced. A missing price holds the estimate and raises a task instead of sending a number nobody set.","Held until priced"),
]
intent_html = "".join(f'<li>{ico(i,18)}<div><b>{b}</b><p>{t}</p><span class="badge badge-lime">{badge}</span></div></li>'
                      for i,b,t,badge in intent)
S.append(f'''<section class="board" id="owner"><div class="wrap">
{head_block("The owner is interrupted only when it matters",
 "Routine estimates, approvals and follow-ups run quietly. A hot estimate, a declined safety item or a blocked invoice arrives as one clear task with the next action attached.")}
<div class="owner">
<figure class="phone-col"><div class="phone"><div class="screen lock">
<div class="status-bar"><span>09:12</span><span class="island"></span><span class="sig">{ic("chart",13)}{ic("zap",13)}</span></div>
<div class="clock">09:12</div><p class="date">Monday</p>
<div class="stack">{lock_alerts}</div></div></div>
<figcaption><b>Only real tasks alert</b><span>Hot estimates and blocked invoices, nothing routine.</span></figcaption></figure>
<figure class="phone-col"><div class="phone-shot">{img("screenshots/dashboard-mobile.png","Owner dashboard on mobile")}</div>
<figcaption><b>The dashboard, on a phone</b><span>Real screenshot: waiting approvals, approved and deferred value, follow-ups due, invoices held, open tasks.</span></figcaption></figure>
<div class="intent"><h3>How priority decides what happens</h3>
<p>Every estimate is scored from signals the shop can actually observe: safety items waiting, the estimate value, whether photo evidence is attached, and whether the vehicle is given. The score and its reasons travel with the estimate, so the owner sees why, not just a number.</p>
<ul>{intent_html}</ul>
<p class="note">Design rule: if everything is urgent, the owner learns to ignore alerts. Only hot estimates, safety declines, complaints and blocked invoices reach a person at once; the rest wait as tasks.</p></div>
</div></div>{foot("Owner screens","10")}</section>''')

# ---------- 11 dashboard ----------
S.append(f'''<section class="board mist" id="dashboard"><div class="wrap">
{head_block("Every estimate, every deferred job, one screen",
 "Built to be read in seconds between jobs: waiting approvals and their value, approved work, deferred value, follow-ups due, invoices held by the billing guard, and open tasks. Screenshots below are the real dashboard, seeded with sample customers so every stage is visible.")}
<div class="dash-actions"><a class="video-cta" href="{VIDEO}" target="_blank" rel="noopener">{ic("play",16)}Watch the system run</a></div>
<div class="shot">{img("screenshots/dashboard-desktop.png","Owner dashboard overview with estimates by status")}</div>
<div class="shot-cap"><span><b>Overview.</b> Waiting approvals, approved work, deferred work, follow-ups due, invoices held by the billing guard, open tasks — then estimates by status and what needs attention, including a held estimate whose shop price is missing.</span><span>Real screenshot</span></div>
<ol class="pin-legend">
<li><i>1</i><span><b>Needs attention</b>Hot estimates waiting on approval and held estimates first, with the next action on the row.</span></li>
<li><i>2</i><span><b>Priority with reasons</b>Score, band and why — safety items, value, photo evidence — before the owner calls.</span></li>
<li><i>3</i><span><b>Deferred with dates</b>Every deferred item carries its 14-day photo text and 42-day final call; “Booked in” stops the follow-ups.</span></li>
</ol>
<div class="shot-grid"><div>
<div class="shot">{img("screenshots/dashboard-estimates.png","Estimates list with priority bands, tiers and statuses")}</div>
<div class="shot-cap"><span><b>Estimates.</b> Hot, warm and standard in one list: safety / soon / watch totals on every row, photos noted, and “Held — fix first” where a shop price is missing and no price was guessed.</span><span>Real screenshot</span></div>
</div><div>
<div class="shot">{img("screenshots/dashboard-deferred.png","Deferred work with follow-up dates")}</div>
<div class="shot-cap"><span><b>Deferred.</b> Each deferred item with its follow-up dates and a “Booked in” action that stops further follow-ups.</span><span>Real screenshot</span></div>
</div></div>
<div class="shot-grid"><div>
<div class="shot">{img("simulation-frames/02-estimate-sent.png","Tiered estimate sent for Sample Dana, hot, $758")}</div>
<div class="shot-cap"><span><b>Estimate sent.</b> In the recorded run, Sample Dana’s 2019 Toyota Camry estimate lands at the top: EST-MYC846J3, hot, score 90, $758 — safety $378, soon $295, watch $85, photos attached.</span><span>From the recorded run</span></div>
</div><div>
<div class="shot">{img("simulation-frames/03-safety-only-deferred.png","Safety-only approval with deferred work and follow-up dates")}</div>
<div class="shot-cap"><span><b>Safety only.</b> Reply 2 approves the $378 safety work; the remaining $380 is deferred with dated follow-ups.</span><span>From the recorded run</span></div>
</div></div>
<div class="shot-grid"><div>
<div class="shot">{img("simulation-frames/04-billing-guard.png","Billing guard task: invoice blocked, extra work needs written approval")}</div>
<div class="shot-cap"><span><b>Billing guard.</b> A $463 final total — $85 above the approved $378 — blocks the invoice and raises an urgent owner task: get written approval, or remove the extra.</span><span>From the recorded run</span></div>
</div><div>
<div class="shot">{img("simulation-frames/05-ready-for-pickup.png","Corrected invoice within approval, ready for pickup")}</div>
<div class="shot-cap"><span><b>Ready for pickup.</b> Corrected to the approved $378, the invoice is allowed, pickup and review go out, and the next-service reminder is set.</span><span>From the recorded run</span></div>
</div></div>
</div>{foot("Dashboard","11")}</section>''')

# ---------- 12 data ----------
def tbl(name, sub, x, y, fields):
    lis = "".join(f'<li class="{"fk" if fk else ""}">{n}<em>{t}</em></li>' for n,t,fk in fields)
    return (f'<div class="tbl" data-t="{name}" style="left:{x}px;top:{y}px" tabindex="0">'
            f'<header><b>{name}</b><span>{sub}</span></header><ul>{lis}</ul></div>')
model = ('<svg viewBox="0 0 1248 660" aria-hidden="true">'
 '<path class="rel" data-rel="estimates deferred_items" d="M272 120H488"/>'
 '<path class="rel" data-rel="estimates owner_tasks" d="M760 120H976"/>'
 '<path class="rel" data-rel="estimates events" d="M136 244V380"/></svg>')
model += tbl("estimates","Every estimate, tiered and staged",0,0,
 [("id","uuid",0),("customer_phone","text",0),("vehicle","text",0),("total_usd","numeric",0),("priority_score","int",0),("photo_evidence","bool",0),("status","enum",0)])
model += tbl("deferred_items","Work put off, with dates",488,0,
 [("id","uuid",0),("estimate_id","fk",1),("item","text",0),("amount_usd","numeric",0),("followup_14d","date",0),("followup_42d","date",0),("status","enum",0)])
model += tbl("owner_tasks","What the owner must do",976,0,
 [("id","uuid",0),("estimate_id","fk",1),("type","enum",0),("priority","enum",0),("status","enum",0),("created_at","timestamp",0)])
model += tbl("events","Audit trail, Activity tab only",0,380,
 [("id","uuid",0),("estimate_id","fk",1),("action","text",0),("actor","enum",0),("detail","text",0),("created_at","timestamp",0)])
model += tbl("invoices","Guarded by the approval",488,380,
 [("id","uuid",0),("estimate_id","fk",1),("approved_total_usd","numeric",0),("final_total_usd","numeric",0),("status","enum",0),("held_reason","text",0)])
model += tbl("customers","One record per phone",976,380,
 [("id","uuid",0),("phone","text",0),("vehicle","text",0),("opted_out","bool",0),("next_service_due","date",0),("since","date",0)])
for text,x,y in [("defers into",380,96),("creates",868,96),("logged in",136,312)]:
    model += f'<span class="rel-l" style="left:{x}px;top:{y}px">{text}</span>'
S.append(f'''<section class="board" id="data"><div class="wrap">
{head_block("Designed to write down every approval as it happens",
 "Linked tables sit under the workflow and feed the owner dashboard, so no estimate, approval or deferred item lives only in a chat thread — and the billing guard can check the final total against the recorded approval before any invoice moves.")}
<div class="scroller" data-fit="1248" data-min=".62"><div class="fit-inner" style="--pz:1;width:1248px">
<div class="model">{model}</div></div></div>
<p class="note" style="margin-top:14px">Database schema design, stored in SQLite behind the dashboard. Highlighted fields are links between tables. Hover or focus a table to trace its links. Activity lives only in the Activity tab, never duplicated in Tasks.</p>
</div>{foot("Data model","12")}</section>''')

# ---------- 13 design ----------
swatches = [("Deep lime","#4C6400"),("Ink","#15301D"),("Slate","#4B5A50"),("Muted","#66736A"),("Line","#E3E8DD"),("Mist","#F6F8F1")]
sw_html = "".join(f'<button type="button" data-hex="{h}"><i style="background:{h}"></i><span>{n}<span>{h}</span></span></button>' for n,h in swatches)
scale = [("Display","106 / 780"),("Headline","50 / 700"),("Title","19 / 700"),("Body","15.5 / 500"),("Caption","12.5 / 600")]
scale_html = "".join(f"<li>{n}<span>{v}</span></li>" for n,v in scale)
S.append(f'''<section class="board mist" id="design"><div class="wrap">
{head_block("One action colour, so the next step is never a question",
 "The lime means one of two things: the system did this, or you should do this next. Everything else stays neutral, on the dashboard and in this case study alike.")}
<div class="ds">
<div class="panel"><h3>Colour</h3>
<div class="sw-main"><b>Action lime</b><span>#A5D300, taken from the logo</span></div>
<div class="sw">{sw_html}</div></div>
<div class="panel"><h3>Type</h3><div class="aa">Aa</div><p class="fontname">Plus Jakarta Sans</p>
<ul class="scale">{scale_html}</ul></div>
<div class="panel"><h3>Components</h3>
<div class="row-w"><span class="btn btn-primary btn-sm">Booked in</span><span class="btn btn-line btn-sm">Call customer</span><span class="btn btn-ghost btn-sm">Price line first</span></div>
<div class="row-w"><span class="badge badge-hot">{ic("flame",12)}Hot estimate</span><span class="badge badge-lime">Safety approved</span><span class="badge">Sample</span></div>
<div class="input">{ic("search",15)}Search customers, vehicles, phone numbers</div>
<div class="ds-duo"><div class="kpi"><span>Waiting approval {ic("clock",14)}</span><b>2</b><small>$993 waiting</small></div>
<div class="alert">{ico("flame",17,"ico ico-ink")}<div><b>Hot estimate — watch for approval</b><span>Safety $378, photos attached.</span></div></div></div>
</div></div>
<div class="foundations">
<div class="panel"><h3>Spacing</h3><div class="spacing">{"".join(f'<div><i style="width:{v}px;height:{v}px"></i>{v}</div>' for v in (4,8,12,16,24,32,48,64))}</div></div>
<div class="panel"><h3>Corner radius</h3><div class="radii">{"".join(f'<div><i style="border-radius:{v}px"></i>{v}</div>' for v in (8,12,20))}</div></div>
<div class="panel"><h3>Rules</h3><ul class="rules">
<li>{ic("check",15)}Hot is inverted ink, not a second accent</li>
<li>{ic("check",15)}Hairline borders first, soft depth only to lift</li>
<li>{ic("check",15)}Lime is a fill; text on white uses deep lime</li></ul></div>
</div></div>{foot("Design system","13")}</section>''')

# ---------- 14 results ----------
rows = [
 ("Getting approval","Phone tag while the bay waits, approval not written down","One tiered message, reply 1 / 2 / 3, approval recorded"),
 ("Explaining the work","A list read from memory, no photos, easy to distrust","Safety / soon / watch with photo evidence and line prices"),
 ("Which estimate first","Whoever the advisor remembers to chase","Priority-scored: safety, value, photo evidence, vehicle"),
 ("Deferred work","Put off, noted nowhere, followed up never","Dated plan: 14-day photo text, 42-day final call, easy no"),
 ("Safety declined","A shrug and a set of keys handed back","Advisor-call task raised at once, a person not a text"),
 ("Invoices","Extra lines meet the customer at the counter","Billing guard blocks anything above the approved total"),
 ("Pickup and after","Collected and gone, no review, no next service","Pickup message, review request, next-service reminder"),
]
ba = '<div class="ba"><div class="ba-row"><div>Where it leaked</div><div class="b">Before: phone calls and memory</div><div class="a">With Auto Repair Estimate Recovery</div></div>'
for a,b,c in rows:
    ba += (f'<div class="ba-row"><div>{a}</div><div class="b">{ic("x",16)}{b}</div>'
           f'<div class="a">{ic("check",16)}{c}</div></div>')
ba += "</div>"
S.append(f'''<section class="board" id="results"><div class="wrap">
{head_block("Same bays, same technicians, fewer lost approvals",
 "What changes for the shop and the customer once the system runs underneath the work. In the recorded run, Sample Dana’s 2019 Toyota Camry estimate (EST-MYC846J3) goes out tiered at $758 with photo evidence, scored hot at 90; a reply of 2 approves the $378 safety work and defers $380 with dated follow-ups; the billing guard then blocks a $463 invoice that sits $85 above the approval; corrected to $378, the car is ready for pickup with a review request and next-service reminder — the dashboard updating at each step.")}
{ba}
<p style="margin-top:28px"><a class="video-cta" href="{VIDEO}" target="_blank" rel="noopener">{ic("play",16)}Watch the full run</a></p>
</div>{foot("Before and after","14")}</section>''')

# ---------- 15 takeaways ----------
take = [
 ("Approval is a message, not a phone call","A tiered estimate with photos and three replies turns hours of phone tag into one recorded decision — and the score tells the owner which estimate to watch first."),
 ("Tier honestly, and safety sells itself","Fix today, fix soon, watch: naming what can wait is what makes the safety line believable. Trust, not pressure, is what gets brakes approved."),
 ("Deferred work needs a date, not a sticky note","The moment work is put off, it gets a 14-day photo text and a 42-day final call, suppressed the moment it is booked. An easy no keeps the door open."),
 ("Bill only what was approved","The billing guard holds any invoice above the approved total and alerts the owner first. The argument at the counter never happens, because the extra never reaches the customer."),
]
take_html = "".join(f"<li><h3>{b}</h3><p>{t}</p></li>" for b,t in take)
metrics = [("clock","Time to approval","From estimate sent to approval recorded"),
 ("check","Safety work approved","Share of safety lines approved on the first reply"),
 ("undo","Deferred work booked back","Deferred items that return through the follow-up plan"),
 ("shield","Invoices held by the guard","Unapproved extras stopped before the customer saw them"),
 ("star","Reviews after pickup","Review requests sent, and reviews received")]
met_html = "".join(f"<li>{ico(i,18)}<div><b>{b}</b><span>{t}</span></div></li>" for i,b,t in metrics)
S.append(f'''<section class="board mist" id="takeaways"><div class="wrap">
{head_block("What this changes, and what to measure next",
 "Five numbers will show whether recovery is working once the system has run in a real shop for a few weeks.")}
<div class="take"><ul>{take_html}</ul>
<div><div class="measure"><h3 class="h3">Success metrics to track</h3><ul>{met_html}</ul></div>
<div class="next"><h3>Next</h3><p>Connect the shop’s WhatsApp Business API or SMS number with approved message templates, load the shop’s real price book so every line is priced by the shop, and point the estimate flow at the four webhooks. The system sits beside the shop’s management software as its approval, follow-up and billing-guard layer — the same answer-and-keep pattern fits any business that waits on a customer’s yes.</p></div>
</div></div></div>{foot("Takeaways","15")}</section>''')

# ---------- 16 thanks ----------
S.append(f'''<section class="board thanks" id="thanks"><div class="wrap">
<div class="brand"><div><b>Ahmer Ali</b></div></div>
<h2>Thank you for viewing</h2>
<p>Losing approvals to unanswered calls and deferred work to silence? If your shop waits on a customer’s yes, this system was built for you.</p>
<p style="margin-top:28px"><a class="video-cta" href="{VIDEO}" target="_blank" rel="noopener">{ic("play",16)}Watch the system run</a></p>
<div class="by"><span class="mono-av">AA</span><div><b>Ahmer Ali</b></div></div>
</div></section>''')

nav_links = [("overview","Overview"),("problem","Problem"),("research","Research"),("persona","Persona"),
             ("journey","Journey"),("process","Process"),("workflow","Workflow"),("customer","Screens"),
             ("dashboard","Dashboard"),("data","Data"),("design","Design"),("results","Results")]
nav = (f'<nav class="nav" aria-label="Case study sections">'
       f'<a class="brand" href="#cover" aria-label="Back to cover"></a>'
       f'<div class="nav-links">' + "".join(f'<a href="#{i}">{t}</a>' for i,t in nav_links) + '</div>'
       f'<button type="button" class="btn btn-line btn-sm" data-print aria-label="Save as PDF">{ic("check",14)}<span>Save as PDF</span></button>'
       f'<div class="progress"></div></nav>')

html = (head + "\n<body>\n" + defs + "\n" + nav + "\n<main>\n" + "\n".join(S) +
        "\n</main>\n" + js)
OUT.write_text(html)
print("wrote", OUT, len(html))
