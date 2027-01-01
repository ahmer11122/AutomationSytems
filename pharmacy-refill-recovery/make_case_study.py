#!/usr/bin/env python3
"""Build PHARMACY-REFILL-CASE-STUDY.html on Mike's template.

Keeps the template's head/CSS/fonts/logo/JS and section structure exactly;
replaces all content with Pharmacy Refill Recovery and embeds real screenshots.
Research figures are published study findings, labelled with sources,
never our results. Sample patients labelled Sample; amounts come from
the pharmacy only, consent is required, and no medicine is ever named
in a message. Video link is the VIDEO_LINK token for the Drive link.
"""
import base64, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent
TPL = pathlib.Path.home() / "workspace/case-study-template/ahmer-ali-case-study-template.html"
OUT = ROOT / "PHARMACY-REFILL-CASE-STUDY.html"
VIDEO = "VIDEO_LINK"

tpl = TPL.read_text()
head = tpl[: tpl.index("</style>")]
head = head.replace(
    'content="House Cleaning Revenue Recovery: a UX and automation case study by Ahmer Ali."',
    'content="Pharmacy Refill Recovery: a refill reminder, reorder and pharmacist handoff automation case study for Pakistani independent pharmacies and medical stores, by Ahmer Ali."')
head = head.replace("<title>House Cleaning Revenue Recovery</title>",
                    "<title>Pharmacy Refill Recovery — Ahmer Ali</title>")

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

defs = re.search(r'<svg width="0".*?</svg>', tpl, re.S).group(0)
js = tpl[tpl.rindex("<script>"):]
js = re.sub(r'var order = \[.*?\];',
            'var order = ["enrol","e1","validate","e2","consent","e3","welcome","e4","alert","e5","waiting","e6","reply","e7","ladder","e8","prepare","e9","dispense","e10","message","e11","db","e12","dash"];', js, flags=re.S)
js = re.sub(r'var says = \{.*?\};',
            'var says = { enrol: "Patient enrolled by the pharmacy", validate: "Validating number, course and run-out date", consent: "Consent check: written consent required", welcome: "Welcome sent, first name only", alert: "Pharmacy alerted: refill due soon", waiting: "Waiting, reminder ladder scheduled", reply: "Reply handled: 1, 2, 3 or HUMAN", ladder: "Reminder ladder: D-4, D-1, run-out, D+3", prepare: "Reorder task for the pharmacist", dispense: "Pharmacist records the dispense", message: "Pickup or delivery message sent", db: "Saved to the database", dash: "Dashboard updated" };', js, flags=re.S)
js = re.sub(r'/\* Dashboard: simulate an enquiry \*/.*?/\* Data model', '/* Data model', js, flags=re.S)
js = js.replace('"Run an enquiry"', '"Run a refill"')
js = js.replace('/* Workflow: run one refill through */', '/* Workflow: run one voucher through */')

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
 "book": '<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/>',
 "receipt": '<path d="M4 2v20l2-1 2 1 2-1 2 1 2-1 2 1 2-1 2 1V2l-2 1-2-1-2 1-2-1-2 1-2-1-2 1z"/><path d="M8 7h8M8 11h8M8 15h5"/>',
 "users": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75"/>',
 "pause": '<circle cx="12" cy="12" r="10"/><path d="M10 8v8M14 8v8"/>',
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
<h1 class="c-title"><span>Pharmacy Refill</span> <span>Recovery</span></h1>
<p class="c-sub">Reminded before run-out. Refilled without a gap.</p>
<svg class="c-scribble" viewBox="0 0 392 26" fill="none" aria-hidden="true"><path d="M4 19C92 10 232 6 386 14M70 9c70-5 140-6 205-2M128 22c70-6 150-8 232-2" stroke="currentColor" stroke-width="4" stroke-linecap="round"/></svg>
<a class="video-cta c-video" href="{VIDEO}" target="_blank" rel="noopener">{ic("play",15)}Watch the system run</a>
<dl class="c-meta"><div class="lead"><dt>Designed and built by</dt><dd>Ahmer Ali</dd></div>
<div><dt>Industry</dt><dd>Independent pharmacies and medical stores</dd></div>
<div><dt>Market</dt><dd>Pakistan</dd></div>
<div><dt>Platform</dt><dd>n8n automation</dd></div></dl>
<div class="c-dots"></div>
<div class="c-stage"><div class="shot">{img("screenshots/dashboard-desktop.png","Pharmacy Refill Recovery dashboard, overview")}</div></div>
<div class="cursor c-cursor"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 3.5 20.5 10l-7.2 2.3L11 19.5z" stroke-linejoin="round"/></svg><b>Ahmer Ali</b></div>
<div class="c-alert alert">{ico("flame",20,"ico ico-ink")}<div><b>Refill lapsed — call the patient</b><span>Fatima (Sample), supply ran out 3 days ago, prescription needed, score 80.</span></div></div>
</div></section>''')

# ---------- 02 overview ----------
pipe = [("book","Patient enrolled","Course length sets the run-out date",0),("shield","Consent checked","Written consent before any reminder",1),
        ("bell","Reminder ladder","D-4, D-1, run-out day, D+3 lapse",1),("msg","Reply 1, 2 or 3","Pickup, delivery, or not now",1),
        ("list","Pharmacist prepares","Reorder task, prescription gate",1),("check","Dispense recorded","Next refill date resets itself",1),
        ("phone","Clinical question","Straight to the pharmacist, no advice",1)]
pipe_html = "".join(f'<li>{ico(i,28,"ico sys" if s else "ico human")}<b>{b}</b><span>{t}</span></li>' for i,b,t,s in pipe)
S.append(f'''<section class="board" id="overview"><div class="wrap">
{head_block("A refill system for the patient who quietly runs out",
 "A long-term patient leaves the counter with a month of supply and every intention of coming back. Then life happens: the strip finishes on a busy day, nobody reminds them, and the pharmacy only notices when — if — they return weeks later with a gap in treatment and a smaller basket. This system enrols the patient at the counter with written consent, works out the run-out date from the course length, and reminds them on WhatsApp before the supply ends: 4 days before, the day before, on run-out day, and once more 3 days after if they have lapsed. One reply reorders for pickup or delivery. The pharmacist prepares and records the dispense, the next refill date resets itself, and any clinical question goes straight to the pharmacist — the system never gives dosage or medical advice, and never names a medicine in a message.")}
<ul class="pipe">{pipe_html}</ul>
<div class="legend"><span><i style="background:var(--lime)"></i>Handled by the system</span><span><i style="background:var(--white);border:1px solid var(--line-2)"></i>Pharmacy or patient moment</span></div>
<div class="cols3">
<div><h3 class="h3">Project</h3><dl class="facts">
<div><dt>Client type</dt><dd>Pakistani independent pharmacy or medical store</dd></div>
<div><dt>Works on</dt><dd>Refill enrolment, reminders, reorders, dispensing, handoffs</dd></div>
<div><dt>Market</dt><dd>Pakistan</dd></div>
<div><dt>Goal</dt><dd>Stop losing refills to forgetting and silence</dd></div></dl></div>
<div><h3 class="h3">Responsibilities</h3>
<div class="person"><span class="mono-av">AA</span><b>Ahmer Ali</b></div>
{ticks(["Business research and workflow mapping","System build in n8n (16 nodes, 4 webhooks)","Privacy and clinical safety rules in code","Pharmacy dashboard and UI design","Connection, launch and counter handover"])}</div>
<div><h3 class="h3">Tools</h3><ul class="tools">
<li>{ic("zap",17)}n8n</li><li>{ic("msg",17)}WhatsApp Business API</li>
<li>{ic("shield",17)}Consent and prescription gates</li><li>{ic("bell",17)}Reminder ladder</li>
<li>{ic("db",17)}Database</li><li>{ic("chart",17)}Pharmacy dashboard</li></ul></div>
</div></div>{foot("Overview","02")}</section>''')

# ---------- 03 problem ----------
moments = [
 ("Day 1, at the counter","The patient is dispensed a short supply — research in Punjab found patients often given only about 3 days — and nobody explains that a refill visit is needed, or when.",
  "Take these, come back if needed.","out","Refill never explained"),
 ("Day 26 of 30","The strip is nearly finished. The pharmacy has no list of who runs out this week; the record, if any, is a notebook or the owner's memory.",
  "I will go tomorrow, inshaAllah.","in","Run-out invisible to the pharmacy"),
 ("Day 34","Supply ended 4 days ago. The patient has missed doses, feels no immediate difference, and quietly decides the medicine was not doing much anyway.",
  "It finished last week. I feel fine.","in","Gap becomes a stopped course"),
 ("Month 2","The patient returns — to this pharmacy or another one — or does not return at all. The refill, and the trust behind it, has leaked away without a single phone call being possible.",
  "The other store had it ready.","in","Refill lost, patient lost"),
]
mom_html = ""
for time, where, bubble, side, status in moments:
    mom_html += (f'<div class="moment"><time>{time}</time><i></i><div class="box">'
                 f'<p class="where">{where}</p><p class="bubble{" out" if side=="out" else ""}">{bubble}</p>'
                 f'<p class="status">{ic("x",15)}{status}</p></div></div>')
goals = [("Know every run-out date","Course length recorded once, refill date worked out by the system"),
         ("Remind before the gap, not after","D-4, D-1, run-out day, then one lapse message and a call task"),
         ("Reorder in one reply","1 for pickup, 2 for delivery, 3 to snooze, HUMAN for the pharmacist"),
         ("Private by design","First name only, no medicine or condition named, written consent, STOP works"),
         ("Clinical questions stay clinical","Dosage, side-effect and pregnancy questions hand to the pharmacist")]
goals_html = "".join(f"<li>{ico(i,18)}<span><b>{b}</b>{t}</span></li>" for i,(b,t) in zip(
    ["cal","bell","msg","shield","phone"], goals))
S.append(f'''<section class="board mist" id="problem"><div class="wrap">
{head_block("The pharmacy was not short of patients. It was short of refills that came back.",
 "Long-term refills leak at every step: the refill is never explained at dispensing, the run-out date lives in nobody's diary, the patient forgets, and the gap quietly becomes a stopped course. Each leak looks small — one unexplained course, one forgotten week — until the regulars a medical store depends on have drifted to whoever reminded them, or to nobody at all.")}
<div class="day">{mom_html}</div>
<p class="note" style="margin-top:16px">An illustrative month, used to frame the problem. The pattern is what the research below measures.</p>
<div class="goals"><h3 class="h3">Goals, without adding counter staff</h3><ul>{goals_html}</ul></div>
</div>{foot("The problem","03")}</section>''')

# ---------- 04 research ----------
def visits(pct):
    on = round(52 * pct / 100)
    return '<div class="visits" aria-hidden="true">' + "".join(
        f'<i class="{"on" if k < on else ""}"></i>' for k in range(52)) + "</div>"
insights = [
 ("bell","Forgetting is the leak, and reminders are the studied fix",
  "In the northwest Pakistan cardiac study, forgetting was reported by 83.5% of patients and lack of reminder support by 39.3%, with reminder support significantly associated with better adherence; the authors recommend SMS or WhatsApp reminders plus pharmacy refill follow-up. That is exactly the loop built here: a run-out date from course length, reminders before it, and a pharmacist call task when a refill lapses."),
 ("book","Patients are often never told to refill",
  "Qualitative research in Punjab found patients commonly dispensed only about 3 days of medicine, not told to refill, and unaware a second visit was needed. Enrolment in this system happens at the counter with the run-out date stated in writing, so the refill expectation is set on day one — and a missing course length holds the enrolment instead of guessing a date."),
 ("shield","Privacy and clinical safety are part of the design, not settings",
  "Published refill-reminder practice is clear on the guardrails: first name only in messages, no medicine or condition names in reminder text, written opt-in, STOP that works instantly, official WhatsApp Business messaging, and a bot that never gives dosage or medical advice. This system enforces each of those in code, and adds a prescription gate: a prescription-required refill without one on file is never auto-dispensed."),
]
ins_html = "".join(f"<li>{ico(i,20)}<div><h3 class=\"h3\">{b}</h3><p>{t}</p></div></li>" for i,b,t in insights)
S.append(f'''<section class="board" id="research"><div class="wrap">
{head_block("Published Pakistani research, labelled with its sources",
 "Before building, we studied why long-term patients in Pakistan stop refilling and what actually helps. The figures below are findings from the published studies named, with links — they are not Ahmer Ali results, and no adherence or revenue claim is made for this system from them. In the live system the pharmacy sets any refill amount itself, consent is recorded in writing, and no medicine is ever named in a message.")}
<div class="research"><div class="rates">
<article class="rate main"><h3>Low adherence, Karachi chronic patients</h3>
<p>A Karachi study of 283 chronic patients and 208 physicians found actual low adherence of 85%, while physicians perceived only 40% — cost was the main barrier patients reported, forgetfulness the one physicians perceived. Published study finding, not our result.</p>
<div class="amount">85%</div>{visits(85)}
<p class="vcap">Actual low adherence vs 40% perceived (Karachi study). Source below.</p></article>
<article class="rate"><h3>Low adherence, northwest cardiac patients</h3>
<p>A study of 600 cardiac patients across public and private hospitals in northwest Pakistan found 85.5% low adherence, with forgetting at 83.5% and lack of reminder support at 39.3%. The authors recommend SMS or WhatsApp reminders and pharmacy refill follow-up. Published study finding, not our claim.</p>
<div class="amount">85.5%</div>{visits(86)}
<p class="vcap">Low adherence in that study population (ISPOR Europe 2026 poster). Source below.</p></article>
</div><div><ul class="insights">{ins_html}</ul>
<p class="sources src">Research sources (published findings labelled as such): Karachi adherence study, 283 patients and 208 physicians (<a href="https://pmc.ncbi.nlm.nih.gov/articles/PMC5788401/" target="_blank" rel="noopener">pmc.ncbi.nlm.nih.gov/articles/PMC5788401</a>); northwest Pakistan cardiac adherence study, 600 patients, ISPOR Europe 2026 (<a href="https://www.ispor.org/heor-resources/presentations-database/presentation-cti/ispor-europe-2026/poster-session-5-4/value-relevant-determinants-of-medication-adherence-in-cardiac-patients-across-public-and-private-hospitals-in-northwest-pakistan" target="_blank" rel="noopener">ispor.org</a>); Punjab dispensing study (<a href="https://pmc.ncbi.nlm.nih.gov/articles/PMC5983558/" target="_blank" rel="noopener">pmc.ncbi.nlm.nih.gov/articles/PMC5983558</a>); refill-loop practice (<a href="https://convo360.ai/blog/pharmacy-refill-reminders-whatsapp/" target="_blank" rel="noopener">convo360.ai</a>); privacy practice (<a href="https://www.linkedin.com/pulse/refill-reminder-runs-itself-pharmacist-ai-episode-3-muhammad-aqeel--39y3f" target="_blank" rel="noopener">linkedin.com</a>). Open-source reference: Bahmni, OpenMRS-based with pharmacy and dispensing through Odoo (<a href="https://github.com/bahmni/bahmni-core" target="_blank" rel="noopener">github.com/bahmni/bahmni-core</a>), a possible upstream record system beside this refill layer.</p>
</div></div></div>{foot("Market research","04")}</section>''')

# ---------- 05 persona ----------
S.append(f'''<section class="board mist" id="persona"><div class="wrap">
{head_block("Designed for the owner whose regulars are the business",
 "They know their chronic patients by face, but not by run-out date. The counter is busy, the notebook is incomplete, and follow-up depends on whoever remembers — which, in a working medical store, is nobody reliably.")}
<div class="persona">
<div class="panel who"><span class="avatar">{ic("book",44)}</span><h3>The pharmacy owner</h3><dl>
<div><dt>Business</dt><dd>Independent pharmacy or medical store</dd></div>
<div><dt>Team</dt><dd>Owner, pharmacist, counter staff</dd></div>
<div><dt>Works from</dt><dd>The counter, between walk-in customers</dd></div>
<div><dt>Income from</dt><dd>Repeat refills from regular patients</dd></div>
<div><dt>Pain</dt><dd>Patients who run out and never return</dd></div></dl>
<p class="note" style="margin-top:16px">A proto-persona built from research, not a real individual.</p></div>
<div class="panel story"><h3 class="h3">Their month</h3>
<p>Regulars come in for their monthly supply, chat at the counter, and leave. Nobody writes down when each course ends, because the queue is waiting and the patient says they will be back in a month.</p>
<p>Some return on time. Others drift: a busy week, a trip to the village, a strip that finished unnoticed. By the time the owner notices a familiar face missing, weeks have passed and the patient may be buying elsewhere — or not taking anything at all.</p>
<p>The clinical questions that do arrive — a side effect, a missed dose, a pregnancy — need the pharmacist personally, not a chatbot. Any system that touches this counter has to know where automation stops.</p>
<blockquote>“It finished last week. I feel fine.”</blockquote></div>
<div class="wants"><div class="panel"><h3 class="h3">Goals</h3>
{ticks(["Regulars refilled before they run out","One true list of who is due this week","Reorders ready before the patient arrives","Clinical questions reaching the pharmacist fast"])}</div>
<div class="panel"><h3 class="h3">Frustrations</h3>
{ticks(["Run-out dates in nobody's diary","Patients lost without a word","Refills never explained at dispensing","Notebooks nobody can search"], off=True)}</div></div>
</div></div>{foot("Persona","05")}</section>''')

# ---------- 06 journey ----------
stages = [
 ("Enrolment","Refill never explained","The patient leaves with a short supply and no date, no expectation and no consent recorded for any follow-up.",
  "“So I come back before this date.”","Enrolled at the counter: course length, run-out date in writing, written consent, pickup or delivery preference."),
 ("Reminder","Silence until they return","Nothing until the patient happens to walk in. Forgetting — the biggest reported barrier — has no counterweight.",
  "“Thanks, I had forgotten.”","D-4, D-1, run-out day and D+3 lapse reminders, suppressed when refilled, opted out, snoozed or paused."),
 ("Patient reply","Every reorder is a visit or a call","Reordering means travelling in or phoning the counter and explaining from scratch, so it waits for a free day that may not come.",
  "“Reply 2, delivery please.”","Reply 1 pickup, 2 delivery, 3 not now, HUMAN for the pharmacist, STOP to opt out. Unclear replies are clarified, never guessed."),
 ("Prescription gate","Paperwork discovered at the counter","A prescription-required refill is requested, no prescription is on file, and the patient is turned away after travelling in.",
  "“Sending the photo now.”","The system asks for a prescription photo or a visit before anything is prepared, and raises a pharmacy task. Nothing is auto-dispensed."),
 ("Dispense","Next date back in the notebook","The refill is handed over and the cycle restarts from memory, so the same forgetting risk begins again immediately.",
  "“Next refill date noted, shukriya.”","The pharmacist records the dispense; the next refill date resets to dispense date plus course days, with a pickup or delivery message."),
]
labels = ["Stage","Before: the leak","Patient, with the system","The system does","Experience"]
j = '<div class="journey"><div class="j-col j-labels" style="grid-column:1">' + "".join(f"<div>{l}</div>" for l in labels) + "</div>"
for col, (name, leak_b, leak, feels, does) in enumerate(stages, start=2):
    j += (f'<div class="j-col" style="grid-column:{col}"><div class="j-stage">{ic("check",17)}{name}</div>'
          f'<div class="j-before"><span class="k">Before</span><b>{leak_b}</b>{leak}</div>'
          f'<div class="j-feels"><span class="k">Patient feels</span>{feels}</div>'
          f'<div class="j-after"><span class="k">The system does</span>{does}</div>'
          f'<div class="j-curve"></div></div>')
curve = ('<div class="curve"><svg viewBox="0 0 1000 124" preserveAspectRatio="none" role="img" '
 'aria-label="Qualitative experience curve: low and falling before, higher with the system">'
 '<polyline points="100,62 300,76 500,100 700,88 900,94" fill="none" stroke="#9AA59C" stroke-width="2" stroke-dasharray="6 6" vector-effect="non-scaling-stroke"/>'
 '<polyline points="100,34 300,24 500,40 700,28 900,12" fill="none" stroke="#A5D300" stroke-width="4" stroke-linejoin="round" vector-effect="non-scaling-stroke"/></svg></div>')
j += curve + "</div>"
S.append(f'''<section class="board" id="journey"><div class="wrap">
{head_block("Five stages, and a leak in every one",
 "The journey map puts each pain point next to the moment it happens, then gives the system a single job at that moment: set the date, remind before the gap, make reordering one reply, check the prescription early, and restart the cycle automatically.")}
{j}
<div class="j-foot"><span><b>Across every stage:</b> the run-out date lived in nobody's diary, so forgetting won.</span>
<span>Curve is qualitative. Solid: with the system. Dashed: before.</span></div>
</div>{foot("Journey map","06")}</section>''')

# ---------- 07 process ----------
phases = [
 ("Research","Studied why refills stop in Pakistan — forgetting, unexplained refills, no reminder support — from published studies, labelled with sources.",
  ["Adherence research","Refill-loop practice","Privacy and safety rules"]),
 ("Map","Traced every path a refill can take, and marked where patients, prescriptions and trust leaked.",
  ["Refill journey","Reply paths 1 / 2 / 3","Clinical handoff rule"]),
 ("Build","Turned the map into one n8n workflow across four webhooks: enrol, reminder, patient reply and dispense.",
  ["n8n workflow, 16 nodes","Priority scoring","Suppression rules"]),
 ("Connect","Wired it to the pharmacy messaging number and the counter flow the team already runs.",
  ["Counter enrolment","WhatsApp Business API","Pharmacy dashboard"]),
 ("Launch","Handed over with one rule: prepare what the dashboard flags, answer what it hands over, let the rest run.",
  ["Counter handover","Pharmacist tasks","Dashboard running"]),
]
ph_html = "".join(f'<li><div class="dot">{ico(i,20)}</div><h3 class="h3">{b}</h3><p>{t}</p><ul>'
                  + "".join(f"<li>{x}</li>" for x in xs) + "</ul></li>"
                  for i,(b,t,xs) in zip(["search","pin","zap","msg","check"], phases))
rail = [("At the counter","Patient enrolled","Consent, course, run-out date"),
        ("Same minute","Pharmacy alerted","Hot, warm or standard, with reasons"),
        ("D-4 to D+3","Reminder ladder","Each step suppressed when it should be"),
        ("Patient replies","Reorder filed","Pickup, delivery, snooze or HUMAN"),
        ("Prescription missing","Photo requested","Nothing prepared until it arrives"),
        ("Pharmacist dispenses","Dispense recorded","Amount only if the pharmacy sets it"),
        ("Next cycle","Refill date reset","Reminders re-armed for the new course")]
rail_html = "".join(f"<li><time>{t}</time><i></i><b>{b}</b><span>{s}</span></li>" for t,b,s in rail)
S.append(f'''<section class="board mist" id="process"><div class="wrap">
{head_block("Built inside the business first, then in software",
 "Five phases took the project from research notes to a running system with a clear handover rule for the counter.")}
<ol class="phases" style="list-style:none">{ph_html}</ol>
<div class="timing"><div class="timing-head"><h3 class="h3">What happens to a refill, every single time</h3>
<span class="note">A missing course length or missing consent holds the enrolment and raises a pharmacy task — no date is guessed and no reminder is sent. A clinical question is never answered by the system; it becomes an urgent pharmacist task.</span></div>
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
for label, top in [("Enrol",172),("Reply",310),("Dispense",452),("Store",584)]:
    flow += f'<span class="lane" style="top:{top}px">{label}</span>'
for top in (246,394,530):
    flow += f'<div class="rule" style="top:{top}px"></div>'
flow += node("enrol",144,148,"book","Enrolment intake","Course length sets run-out")
flow += node("validate",368,148,"zap","Validate + score","Number, course, due date")
flow += node("consent",592,148,"shield","Consent check","No consent, no reminders")
flow += node("welcome",816,148,"msg","Welcome message","First name only, STOP line")
flow += node("alert",1040,148,"flame","Pharmacy alert","Hot, warm or standard",hot=True)
flow += node("waiting",1040,272,"clock","Waiting refill","Reminder ladder scheduled")
flow += ('<div class="group" data-step="reply" style="left:144px;top:272px;width:632px;height:96px">'
         '<div><b>Reply 1</b><span>Reorder for pickup</span></div>'
         '<div><b>Reply 2</b><span>Reorder for delivery</span></div>'
         '<div><b>Reply 3</b><span>Not now, snooze reminders</span></div></div>')
flow += node("ladder",144,428,"bell","Reminder ladder","D-4, D-1, run-out, D+3")
flow += node("prepare",368,428,"list","Prepare refill","Prescription gate first")
flow += node("dispense",592,428,"check","Record dispense","Pharmacist only")
flow += node("message",816,428,"msg","Pickup / delivery","Next refill date stated")
flow += '<span class="elabel" style="left:1142px;top:236px">Sent</span>'
flow += '<span class="elabel" style="left:790px;top:296px">Reply</span>'
flow += '<span class="elabel" style="left:256px;top:403px">After reply</span>'
flow += (f'<div class="dbar" data-step="db" style="left:144px;top:560px;width:856px;height:68px">{ic("db",18)}<b>Database</b>'
         '<code>patients</code><code>pharmacy_tasks</code><code>dispenses</code><code>events</code><code>prescriptions</code><code>reminders</code></div>')
flow += node("dash",1040,560,"chart","Pharmacy dashboard","Reads from it")
S.append(f'''<section class="board" id="workflow"><div class="wrap">
{head_block("One workflow, from enrolment to next refill",
 "Four lanes keep it readable: enrol, reply, dispense, and store everything the dashboard needs. Sixteen n8n nodes across four webhooks — pharmacy-enrol, pharmacy-reminder, pharmacy-patient-reply and pharmacy-dispense — hold the rules, so no reminder, reorder or dispense depends on memory.")}
<div class="canvas-shell"><div class="canvas-bar"><b>Pharmacy Refill Recovery workflow</b>
<div style="display:flex;align-items:center;gap:14px"><span class="note" id="flowStatus" aria-live="polite"></span>
<button type="button" class="btn btn-primary btn-sm no-print" id="runFlow">{ic("play",14)}<span>Run a refill</span></button></div></div>
<div class="scroller" data-fit="1246" data-min=".62"><div class="fit-inner" style="--pz:1;width:1246px"><div class="flow">{flow}</div></div></div></div>
<p class="note" style="margin-top:14px">Workflow diagram of the built system. HUMAN hands the chat to the pharmacist; a clinical question — dosage, side effects, pregnancy — becomes an urgent pharmacist task with no advice given; a complaint alerts the owner and pauses reminders; exact STOP opts the patient out instantly; an unclear reply gets a clarification question, never a guessed reorder.</p>
</div>{foot("Workflow","08")}</section>''')

# ---------- 09 customer screens ----------
def phone(time, title, sub, chat, cap_b, cap_s):
    return (f'<figure class="phone-col"><div class="phone"><div class="screen">'
            f'<div class="status-bar"><span>{time}</span><span class="island"></span>'
            f'<span class="sig">{ic("chart",13)}{ic("zap",13)}</span></div>'
            f'<div class="chat-head">{ico("book",17)}<div><b>{title}</b><span>{sub}</span></div></div>'
            f'<div class="chat anim">{chat}</div>'
            f'<div class="composer"><span>Message</span><i>{ic("msg",14)}</i></div>'
            f'</div></div><figcaption><b>{cap_b}</b><span>{cap_s}</span></figcaption></figure>')
def msg(side, text, time, d):
    return f'<p class="msg {side}" data-d style="--d:{d}s">{text}<time>{time}</time></p>'
def stamp(text, d):
    return f'<span class="stamp" data-d style="--d:{d}s">{text}</span>'

chat1 = ( msg("sys","Assalamualaikum Ayesha, Sample City Pharmacy has set your refill reminder. Your current supply is due to run out on 2027-01-05, and we will remind you before then so you do not miss a day. Refill amount set by the pharmacy: Rs 2,450.", "09:12", .1)
 + f'<div class="quick" data-d style="--d:.3s"><i class="p">1 · Pickup</i><i>2 · Delivery</i><i>3 · Not now</i></div>'
 + msg("sys","Reply <b>1</b> to reorder for pickup, <b>2</b> to reorder for delivery, <b>3</b> if not now, HUMAN to talk to the pharmacist, or STOP to opt out.", "09:12", .45))
chat2 = ( stamp("4 days before run-out",.1)
 + msg("sys","Assalamualaikum Ayesha, a refill reminder from Sample City Pharmacy: your current supply runs out on 2027-01-05, in 4 days. Refill amount set by the pharmacy: Rs 2,450.", "10:00", .3)
 + msg("in","2", "10:24", .45)
 + msg("sys","Shukriya Ayesha. Your reorder for delivery is with Sample City Pharmacy. Refill amount set by the pharmacy: Rs 2,450. The pharmacist will confirm once it is out for delivery.", "10:24", .6))
chat3 = ( msg("sys","Assalamualaikum Ayesha, your refill from Sample City Pharmacy is out for delivery. Refill amount set by the pharmacy: Rs 2,450. Your next refill is due around 2027-01-31; we will remind you before then. Reply HUMAN for the pharmacist, or STOP to opt out.", "11:05", .1)
 + msg("in","I feel dizzy, should I reduce my dose?", "11:20", .3)
 + msg("sys","Assalamualaikum Ayesha, that is a question for the pharmacist personally, so it has been passed to Sample City Pharmacy and the pharmacist will reply to you directly. If you feel unwell, please contact the pharmacy or a doctor straight away.", "11:20", .45))
S.append(f'''<section class="board mist" id="customer"><div class="wrap">
{head_block("The patient answers in one reply",
 "One message thread carries the patient from enrolment to the next refill date. Every message explains its own reply options, names no medicine, and there is always a HUMAN door. Message copy below follows the built workflow and the recorded run, on a sample patient.")}
<div class="phones">
{phone("09:12","Sample City Pharmacy","Refill reminder set",chat1,"Run-out date in writing","First name only, pharmacy name, run-out date, amount the pharmacy set, STOP line.")}
{phone("10:00","Sample City Pharmacy","Reminder, then reorder",chat2,"Reorder in one reply","Reply 2 files a delivery reorder and a prepare task. Nothing is dispensed by the reply itself.")}
{phone("11:05","Sample City Pharmacy","Delivery, then a clinical question",chat3,"No advice from the system","A dosage question hands straight to the pharmacist. The system gives no medical advice, ever.")}
</div></div>{foot("Patient screens","09")}</section>''')

# ---------- 10 owner ----------
lock_alerts = "".join(
    f'<div class="alert">{ico(i,17,"ico ico-ink")}<div><b>{b}</b><span>{s}</span>'
    f'<span class="acts"><span class="btn btn-primary btn-sm">{a}</span></span></div></div>'
    for i,b,s,a in [("shield","Clinical question for the pharmacist","Hassan (Sample) asked about a side effect. Reply personally today; no advice was given by the system.","Reply"),
                    ("list","Prescription needed","Fatima (Sample) reordered, but no prescription is on file. Photo requested; nothing dispensed.","Review")])
intent = [
 ("flame","Hot","Supply already lapsed, or a prescription-required refill with nothing on file. These are called first, because every lapsed day is a gap in treatment and a regular drifting away — the dashboard puts them at the top with a task.","Call, then prepare"),
 ("bell","Warm","Run-out within days, or a delivery preference to plan around. The reminder ladder runs as normal, and the counter sees the score and its reasons on the row.","Reminded, monitored"),
 ("check","Standard","Early in the course, nothing missing — and any enrolment the pharmacy has not completed. A missing course length or consent holds the enrolment instead of sending a reminder nobody agreed to.","Held until complete"),
]
intent_html = "".join(f'<li>{ico(i,18)}<div><b>{b}</b><p>{t}</p><span class="badge badge-lime">{badge}</span></div></li>'
                      for i,b,t,badge in intent)
S.append(f'''<section class="board" id="owner"><div class="wrap">
{head_block("The counter is interrupted only when it matters",
 "Routine enrolments, reminders and reorders run quietly. A clinical question, a missing prescription or a lapsed refill arrives as one clear task with the next action attached.")}
<div class="owner">
<figure class="phone-col"><div class="phone"><div class="screen lock">
<div class="status-bar"><span>10:24</span><span class="island"></span><span class="sig">{ic("chart",13)}{ic("zap",13)}</span></div>
<div class="clock">10:24</div><p class="date">Thursday</p>
<div class="stack">{lock_alerts}</div></div></div>
<figcaption><b>Only real tasks alert</b><span>Handoffs and prescriptions, nothing routine.</span></figcaption></figure>
<figure class="phone-col"><div class="phone-shot">{img("screenshots/dashboard-mobile.png","Pharmacy dashboard on mobile")}</div>
<figcaption><b>The dashboard, on a phone</b><span>Real screenshot: active patients, due in 4 days, lapsed refills, reorders, handoffs, open tasks.</span></figcaption></figure>
<div class="intent"><h3>How priority decides what happens</h3>
<p>Every enrolment is scored from signals the pharmacy can actually observe: how close or past the run-out date is, whether a required prescription is missing, and whether the patient prefers delivery. The score and its reasons travel with the patient, so the counter sees why, not just a number.</p>
<ul>{intent_html}</ul>
<p class="note">Design rule: if everything is urgent, the counter learns to ignore alerts. Only clinical questions, complaints and lapsed refills reach a person at once; the rest wait as tasks.</p></div>
</div></div>{foot("Pharmacy screens","10")}</section>''')

# ---------- 11 dashboard ----------
S.append(f'''<section class="board mist" id="dashboard"><div class="wrap">
{head_block("Every patient, every run-out date, one screen",
 "Built to be read in seconds between customers at the counter: active patients, due in 4 days, lapsed refills, reorders to prepare, pharmacist handoffs, and open tasks. Screenshots below are the real dashboard, seeded with sample patients so every stage is visible.")}
<div class="dash-actions"><a class="video-cta" href="{VIDEO}" target="_blank" rel="noopener">{ic("play",16)}Watch the system run</a></div>
<div class="shot">{img("screenshots/dashboard-desktop.png","Pharmacy dashboard overview with patients by status")}</div>
<div class="shot-cap"><span><b>Overview.</b> Active patients, due in 4 days, lapsed refills, reorders, handoffs and open tasks — then patients by status and what needs attention, including a held enrolment whose course length is missing.</span><span>Real screenshot</span></div>
<ol class="pin-legend">
<li><i>1</i><span><b>Needs attention</b>Clinical handoffs, prescription requests and held enrolments first, with the next action on the row.</span></li>
<li><i>2</i><span><b>Priority with reasons</b>Score, band and why — lapsed supply, missing prescription, delivery — before the counter calls.</span></li>
<li><i>3</i><span><b>Next refill always dated</b>Every dispense resets the date, so the Due list is always this week's real work.</span></li>
</ol>
<div class="shot-grid"><div>
<div class="shot">{img("screenshots/dashboard-patients.png","Patients list with priorities, course lengths and statuses")}</div>
<div class="shot-cap"><span><b>Patients.</b> Hot, warm and standard in one list: course length, consent, prescription state and reminders sent on every row, and “Held — fix first” where a course length is missing and nothing was guessed.</span><span>Real screenshot</span></div>
</div><div>
<div class="shot">{img("screenshots/dashboard-due.png","Patients due or lapsed, soonest first")}</div>
<div class="shot-cap"><span><b>Due.</b> Patients running out within 4 days and lapsed refills, soonest first, with days to run-out on every row.</span><span>Real screenshot</span></div>
</div></div>
<div class="shot-grid"><div>
<div class="shot">{img("simulation-frames/02-enrolled.png","Ayesha (Sample) enrolled, 30-day course, runs out in 4 days")}</div>
<div class="shot-cap"><span><b>Enrolled.</b> In the recorded run, Ayesha (Sample) is enrolled as RX-201 on a 30-day course with consent recorded, prescription on file, delivery preferred, running out in 4 days.</span><span>From the recorded run</span></div>
</div><div>
<div class="shot">{img("simulation-frames/04-reorder-delivery.png","Prepare task after the patient replies 2 for delivery")}</div>
<div class="shot-cap"><span><b>Reorder filed.</b> Reply 2 raises a prepare task in Tasks. The reply itself dispenses nothing; the pharmacist prepares and records the dispense.</span><span>From the recorded run</span></div>
</div></div>
<div class="shot-grid"><div>
<div class="shot">{img("simulation-frames/05-dispensed-next-refill.png","Pharmacist-recorded dispense with next refill date reset")}</div>
<div class="shot-cap"><span><b>Dispensed, date reset.</b> The pharmacist records the delivery dispense at Rs 2,450, the amount the pharmacy set; the next refill date moves 30 days out and reminders re-arm.</span><span>From the recorded run</span></div>
</div><div>
<div class="shot">{img("simulation-frames/06-pharmacist-handoff.png","Clinical question handed to the pharmacist on the dashboard")}</div>
<div class="shot-cap"><span><b>Clinical handoff.</b> “I feel dizzy, should I reduce my dose?” becomes an urgent pharmacist task. No advice was given by the system.</span><span>From the recorded run</span></div>
</div></div>
</div>{foot("Dashboard","11")}</section>''')

# ---------- 12 data ----------
def tbl(name, sub, x, y, fields):
    lis = "".join(f'<li class="{"fk" if fk else ""}">{n}<em>{t}</em></li>' for n,t,fk in fields)
    return (f'<div class="tbl" data-t="{name}" style="left:{x}px;top:{y}px" tabindex="0">'
            f'<header><b>{name}</b><span>{sub}</span></header><ul>{lis}</ul></div>')
model = ('<svg viewBox="0 0 1248 660" aria-hidden="true">'
 '<path class="rel" data-rel="patients pharmacy_tasks" d="M272 120H488"/>'
 '<path class="rel" data-rel="patients dispenses" d="M760 120H976"/>'
 '<path class="rel" data-rel="patients events" d="M136 244V380"/></svg>')
model += tbl("patients","Every enrolled refill patient",0,0,
 [("id","uuid",0),("first_name","text",0),("phone","text",0),("course_days","int",0),("next_refill_date","date",0),("consent","bool",0),("status","enum",0)])
model += tbl("pharmacy_tasks","What the counter must do",488,0,
 [("id","uuid",0),("patient_id","fk",1),("type","enum",0),("priority","enum",0),("status","enum",0),("created_at","timestamp",0)])
model += tbl("dispenses","Recorded by the pharmacist",976,0,
 [("id","uuid",0),("patient_id","fk",1),("amount_pkr","numeric",0),("fulfilment","enum",0),("next_refill_date","date",0),("dispensed_at","timestamp",0)])
model += tbl("events","Audit trail, Activity tab only",0,380,
 [("id","uuid",0),("patient_id","fk",1),("action","text",0),("actor","enum",0),("detail","text",0),("created_at","timestamp",0)])
model += tbl("prescriptions","On file, or requested",488,380,
 [("id","uuid",0),("patient_id","fk",1),("required","bool",0),("on_file","bool",0),("verified_at","timestamp",0),("source","enum",0)])
model += tbl("reminders","Ladder steps, sent or suppressed",976,380,
 [("id","uuid",0),("patient_id","fk",1),("step","enum",0),("sent_at","timestamp",0),("suppressed_reason","text",0),("opted_out","bool",0)])
for text,x,y in [("creates",380,96),("dispensed in",868,96),("logged in",136,312)]:
    model += f'<span class="rel-l" style="left:{x}px;top:{y}px">{text}</span>'
S.append(f'''<section class="board" id="data"><div class="wrap">
{head_block("Designed to write down every refill as it moves",
 "Linked tables sit under the workflow and feed the pharmacy dashboard, so no enrolment, reorder or dispense lives only in a chat thread — and the next refill date can only move against a pharmacist-recorded dispense, never against a patient's reply.")}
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
 "The lime from the Ahmer Ali means one of two things: the system did this, or you should do this next. Everything else stays neutral, on the dashboard and in this case study alike.")}
<div class="ds">
<div class="panel"><h3>Colour</h3>
<div class="sw-main"><b>Action lime</b><span>#A5D300, taken from the logo</span></div>
<div class="sw">{sw_html}</div></div>
<div class="panel"><h3>Type</h3><div class="aa">Aa</div><p class="fontname">Plus Jakarta Sans</p>
<ul class="scale">{scale_html}</ul></div>
<div class="panel"><h3>Components</h3>
<div class="row-w"><span class="btn btn-primary btn-sm">Prepare refill</span><span class="btn btn-line btn-sm">Call patient</span><span class="btn btn-ghost btn-sm">Fix enrolment first</span></div>
<div class="row-w"><span class="badge badge-hot">{ic("flame",12)}Refill lapsed</span><span class="badge badge-lime">Out for delivery</span><span class="badge">Sample</span></div>
<div class="input">{ic("search",15)}Search patients, phone numbers, dates</div>
<div class="ds-duo"><div class="kpi"><span>Lapsed {ic("clock",14)}</span><b>1</b><small>Supply ran out 3 days ago (Sample)</small></div>
<div class="alert">{ico("shield",17,"ico ico-ink")}<div><b>Clinical question</b><span>Pharmacist to reply personally.</span></div></div></div>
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
 ("Setting the refill date","A short supply and “come back if needed”","Course length recorded at enrolment; run-out date stated in writing"),
 ("Reminding","Silence until the patient happens to return","D-4, D-1, run-out day, D+3 ladder, suppressed when it should stop"),
 ("Reordering","A trip in, or a phone call explaining from scratch","Reply 1 pickup, 2 delivery, 3 snooze — prepare task filed at once"),
 ("Prescription paperwork","Discovered missing at the counter, patient turned away","Photo or visit requested before preparing; nothing auto-dispensed"),
 ("Clinical questions","Answered ad hoc, or not at all","Dosage and side-effect questions become urgent pharmacist tasks, no advice given"),
 ("Privacy","Full details in open messages, no opt-out discipline","First name only, no medicine named, written consent, STOP works instantly"),
 ("Next cycle","Date back in the notebook, forgetting restarts","Dispense resets the next refill date and re-arms the ladder"),
]
ba = '<div class="ba"><div class="ba-row"><div>Where it leaked</div><div class="b">Before: notebook, memory and walk-ins</div><div class="a">With Pharmacy Refill Recovery</div></div>'
for a,b,c in rows:
    ba += (f'<div class="ba-row"><div>{a}</div><div class="b">{ic("x",16)}{b}</div>'
           f'<div class="a">{ic("check",16)}{c}</div></div>')
ba += "</div>"
S.append(f'''<section class="board" id="results"><div class="wrap">
{head_block("Same patients, same courses, fewer silent gaps",
 "What changes for the pharmacy and the patient once the system runs underneath the month. In the recorded run, Ayesha (Sample) is enrolled as RX-201 on a 30-day course with written consent and a prescription on file, running out in 4 days; the D-4 reminder follows, first name only; a reply of 2 files a delivery reorder and a prepare task; the pharmacist records the dispense at Rs 2,450, the amount the pharmacy set, and the next refill date resets 30 days out with an out-for-delivery message; a follow-up dosage question then becomes an urgent pharmacist handoff with no advice given — the dashboard updating at each step.")}
{ba}
<p style="margin-top:28px"><a class="video-cta" href="{VIDEO}" target="_blank" rel="noopener">{ic("play",16)}Watch the full run</a></p>
</div>{foot("Before and after","14")}</section>''')

# ---------- 15 takeaways ----------
take = [
 ("The run-out date is the whole system","Everything follows from recording course length once and letting the date drive reminders, priority and the Due list. A missing course length holds the enrolment, because a guessed date is worse than none."),
 ("Remind before the gap, then know when to stop","D-4, D-1, run-out day and one lapse message keep the refill present while recovery is easy, and suppression on dispense, opt-out, snooze or a repeated step keeps that pressure welcome."),
 ("Automation must know where clinical work starts","Reorders, dates and delivery messages are safe to automate. Dosage, side effects and pregnancy are not: those hand to the pharmacist personally, every time, with no advice from the system."),
 ("Privacy is what makes reminders acceptable","First name only, no medicine or condition named, written consent before the first message and STOP that works instantly — the guardrails are what let a pharmacy remind without exposing anyone."),
]
take_html = "".join(f"<li><h3>{b}</h3><p>{t}</p></li>" for b,t in take)
metrics = [("clock","Refills before run-out","Share of refills dispensed on or before the run-out date"),
 ("check","Lapsed refills recovered","Patients brought back after the D+3 lapse message and call"),
 ("undo","Reorder-to-dispense time","From reply 1 or 2 to pharmacist-recorded dispense"),
 ("shield","Handoffs answered same day","Clinical questions replied to by the pharmacist without a chase"),
 ("bell","Reminders that stopped correctly","Suppressed on dispense, snooze and opt-out, every time")]
met_html = "".join(f"<li>{ico(i,18)}<div><b>{b}</b><span>{t}</span></div></li>" for i,b,t in metrics)
S.append(f'''<section class="board mist" id="takeaways"><div class="wrap">
{head_block("What this changes, and what to measure next",
 "Five numbers will show whether refill recovery is working once the system has run in a real pharmacy for a few months.")}
<div class="take"><ul>{take_html}</ul>
<div><div class="measure"><h3 class="h3">Success metrics to track</h3><ul>{met_html}</ul></div>
<div class="next"><h3>Next</h3><p>Connect the pharmacy WhatsApp Business API number with approved enrolment, reminder and delivery templates, record written consent at the counter for existing regulars, and point the counter flow at the four webhooks. The system sits beside the pharmacy record system — including open-source options such as Bahmni (<a href="https://github.com/bahmni/bahmni-core" target="_blank" rel="noopener">github.com/bahmni/bahmni-core</a>) — as its refill reminder, reorder and handoff layer.</p></div>
</div></div></div>{foot("Takeaways","15")}</section>''')

# ---------- 16 thanks ----------
S.append(f'''<section class="board thanks" id="thanks"><div class="wrap">
<div class="brand"><div><b>Ahmer Ali</b></div></div>
<h2>Thank you for viewing</h2>
<p>Losing regulars to forgotten refills and silent gaps? If your pharmacy dispenses the same courses every month, this system was built for you.</p>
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
