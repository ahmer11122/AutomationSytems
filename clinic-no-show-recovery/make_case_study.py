#!/usr/bin/env python3
"""Build CLINIC-CASE-STUDY.html on Mike's template.

Keeps the template's head/CSS/fonts/logo/JS and section structure exactly;
replaces all content with Clinic No-Show Recovery and embeds real screenshots.
Sources: automation-research-clinic-2026-12-31.md + DOCUMENTATION.md.
Nothing invented; sample patients labelled Sample.
"""
import base64, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent
TPL = pathlib.Path.home() / "workspace/case-study-template/ahmer-ali-case-study-template.html"
OUT = ROOT / "CLINIC-CASE-STUDY.html"
VIDEO = "https://drive.google.com/file/d/1mtxra3gkcAGcG1I4Sdn_A-D7UwCM_s7L/view?usp=drivesdk"

tpl = TPL.read_text()
head = tpl[: tpl.index("</style>")]
head = head.replace(
    'content="House Cleaning Revenue Recovery: a UX and automation case study by Ahmer Ali."',
    'content="Clinic No-Show Recovery: a WhatsApp reminder, risk-scoring and waitlist-backfill automation case study for clinics, by Ahmer Ali."')
head = head.replace("<title>House Cleaning Revenue Recovery</title>",
                    "<title>Clinic No-Show Recovery — Ahmer Ali</title>")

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
.rate.main .visits i{background:rgba(21,48,29,.22)}
.rate.main .visits i.on{background:var(--ink)}
.src{font-size:12.5px;color:var(--muted);line-height:1.6}
@media screen and (max-width:960px){.shot-grid{grid-template-columns:1fr}.phone-shot{margin:0 auto}}
"""
head += EXTRA_CSS + "</style>"

# logo symbol defs + JS from template (JS adapted below)
defs = re.search(r'<svg width="0".*?</svg>', tpl, re.S).group(0)
js = tpl[tpl.rindex("<script>"):]
js = re.sub(r'var order = \[.*?\];',
            'var order = ["book","e1","validate","e2","plan","e3","confirm","e4","wait","e5","hot","e6","reply","e7","backfill","e8","visit","e9","outcome","e10","db","e11","dash"];', js, flags=re.S)
js = re.sub(r'var says = \{.*?\};',
            'var says = { book: "Booking arrived", validate: "Validating and scoring no-show risk", plan: "Reminder plan built", confirm: "Confirmation sent on WhatsApp", wait: "Waiting for reply 1, 2 or 3", hot: "High risk: staff call created", reply: "Reply handled", backfill: "Freed slot offered to the waitlist", visit: "Visit day: morning reminder", outcome: "Outcome recorded", db: "Saved to the database", dash: "Dashboard updated" };', js, flags=re.S)
js = re.sub(r'/\* Dashboard: simulate an enquiry \*/.*?/\* Data model', '/* Data model', js, flags=re.S)
js = js.replace('"Run an enquiry"', '"Run a booking"')

def img(rel, alt):
    data = base64.b64encode((ROOT / rel).read_bytes()).decode()
    return f'<img src="data:image/png;base64,{data}" alt="{alt}">'

ICONS = {
 "check": '<path d="M20 6 9 17l-5-5"/>',
 "x": '<path d="M18 6 6 18M6 6l12 12"/>',
 "phone": '<path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6A19.79 19.79 0 0 1 2.12 4.18 2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72c.13.96.37 1.9.72 2.81a2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45c.91.35 1.85.59 2.81.72A2 2 0 0 1 22 16.92z"/>',
 "package": '<path d="M21 8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16Z"/><path d="m3.3 7 8.7 5 8.7-5"/><path d="M12 22V12"/>',
 "msg": '<path d="M7.9 20A9 9 0 1 0 4 16.1L2 22Z"/>',
 "shield": '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/><path d="m9 12 2 2 4-4"/>',
 "truck": '<path d="M14 18V6a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2v11a1 1 0 0 0 1 1h2"/><path d="M15 18h-5"/><path d="M14 9h4l4 4v4a1 1 0 0 1-1 1h-2"/><circle cx="7" cy="18" r="2"/><circle cx="17" cy="18" r="2"/>',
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
 "store": '<path d="m2 7 4.41-4.41A2 2 0 0 1 7.83 2h8.34a2 2 0 0 1 1.42.59L22 7"/><path d="M4 12v8a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-8"/><path d="M15 22v-4a2 2 0 0 0-2-2h-2a2 2 0 0 0-2 2v4"/><path d="M2 7h20"/><path d="M22 7v3a2 2 0 0 1-2 2 2.7 2.7 0 0 1-1.59-.63.7.7 0 0 0-.82 0A2.7 2.7 0 0 1 16 12a2.7 2.7 0 0 1-1.59-.63.7.7 0 0 0-.82 0A2.7 2.7 0 0 1 12 12a2.7 2.7 0 0 1-1.59-.63.7.7 0 0 0-.82 0A2.7 2.7 0 0 1 8 12a2.7 2.7 0 0 1-1.59-.63.7.7 0 0 0-.82 0A2.7 2.7 0 0 1 4 12a2 2 0 0 1-2-2V7"/>',
 "undo": '<path d="M9 14 4 9l5-5"/><path d="M4 9h10.5a5.5 5.5 0 0 1 0 11H11"/>',
 "user": '<circle cx="12" cy="8" r="5"/><path d="M20 21a8 8 0 0 0-16 0"/>',
 "cal": '<rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/>',
 "mail": '<rect x="2" y="4" width="20" height="16" rx="2"/><path d="m22 7-10 6L2 7"/>',
 "zap": '<path d="M13 2 3 14h9l-1 8 10-12h-9l1-8z"/>',
 "eye": '<path d="M2.06 12.35a1 1 0 0 1 0-.7 10.75 10.75 0 0 1 19.88 0 1 1 0 0 1 0 .7 10.75 10.75 0 0 1-19.88 0"/><circle cx="12" cy="12" r="3"/>',
 "list": '<path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"/>',
 "home": '<path d="m3 10 9-7 9 7v10a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2Z"/>',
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
<h1 class="c-title"><span>Clinic No-Show</span> <span>Recovery</span></h1>
<p class="c-sub">Empty chairs, refilled.</p>
<svg class="c-scribble" viewBox="0 0 392 26" fill="none" aria-hidden="true"><path d="M4 19C92 10 232 6 386 14M70 9c70-5 140-6 205-2M128 22c70-6 150-8 232-2" stroke="currentColor" stroke-width="4" stroke-linecap="round"/></svg>
<dl class="c-meta"><div class="lead"><dt>Designed and built by</dt><dd>Ahmer Ali</dd></div>
<div><dt>Industry</dt><dd>Clinics and dental practices</dd></div>
<div><dt>Market</dt><dd>Pakistan</dd></div>
<div><dt>Platform</dt><dd>n8n automation</dd></div></dl>
<div class="c-dots"></div>
<div class="c-stage"><div class="shot">{img("screenshots/dashboard-desktop.png","Clinic No-Show Recovery staff dashboard, overview")}</div></div>
<div class="cursor c-cursor"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 3.5 20.5 10l-7.2 2.3L11 19.5z" stroke-linejoin="round"/></svg><b>Ahmer Ali</b></div>
<div class="c-alert alert">{ico("flame",20,"ico ico-ink")}<div><b>High risk — call to confirm</b><span>2 past no-shows, booked 8 days ahead. Staff call task created.</span></div></div>
</div></section>''')

# ---------- 02 overview ----------
pipe = [("cal","Booking arrives","WhatsApp or front desk",0),("shield","Risk scored","History, lead time, new patient",1),
        ("bell","Reminders planned","72h, 48h, morning-of",1),("msg","Patient replies","1, 2 or 3 on WhatsApp",1),
        ("undo","Slot backfilled","Waitlist offered in minutes",1),("phone","Staff called in","Only high risk or urgent",1),
        ("check","Visit completed","Outcome recorded",0)]
pipe_html = "".join(f'<li>{ico(i,28,"ico sys" if s else "ico human")}<b>{b}</b><span>{t}</span></li>' for i,b,t,s in pipe)
S.append(f'''<section class="board" id="overview"><div class="wrap">
{head_block("A recovery system for the clinic diary",
 "A booked chair that stays empty still costs the clinic: the doctor's time, the room, and the patient who would have taken that slot. This system scores every booking for no-show risk, confirms it on WhatsApp with one-tap replies, and the moment a patient cancels, offers the freed slot to the waitlist — so a cancellation becomes a filled chair, not a gap.")}
<ul class="pipe">{pipe_html}</ul>
<div class="legend"><span><i style="background:var(--lime)"></i>Handled by the system</span><span><i style="background:var(--white);border:1px solid var(--line-2)"></i>Clinic or patient moment</span></div>
<div class="cols3">
<div><h3 class="h3">Project</h3><dl class="facts">
<div><dt>Client type</dt><dd>Clinic or dental practice</dd></div>
<div><dt>Books on</dt><dd>WhatsApp, phone, front desk</dd></div>
<div><dt>Market</dt><dd>Pakistan</dd></div>
<div><dt>Goal</dt><dd>Stop losing booked time to no-shows and late cancels</dd></div></dl></div>
<div><h3 class="h3">Responsibilities</h3>
<div class="person"><span class="mono-av">AA</span><b>Ahmer Ali</b></div>
{ticks(["Business research and workflow mapping","System build in n8n (10 nodes)","Risk scoring and message copy","Staff dashboard and UI design","Connection, launch and staff handover"])}</div>
<div><h3 class="h3">Tools</h3><ul class="tools">
<li>{ic("zap",17)}n8n</li><li>{ic("msg",17)}WhatsApp Business API</li>
<li>{ic("cal",17)}Clinic diary</li><li>{ic("list",17)}Waitlist</li>
<li>{ic("db",17)}Database</li><li>{ic("chart",17)}Staff dashboard</li></ul></div>
</div></div>{foot("Overview","02")}</section>''')

# ---------- 03 problem ----------
moments = [
 ("Mon 21:40","A patient books on WhatsApp for next week. Nobody confirms it.",
  "Root canal, next Friday please.","in","Booked 8 days ahead"),
 ("Wed","The chat is buried under new messages. No reminder goes out.",
  "Any slots tomorrow?","in","Booking forgotten"),
 ("Fri 11:00","The chair is ready. The patient is not there, and never cancelled.",
  "No reply.","in","Empty chair, doctor waiting"),
 ("Fri 11:20","Reception calls around. The waitlist patient wanted this slot yesterday.",
  "Sorry, we already went elsewhere.","in","Slot lost twice"),
]
mom_html = ""
for time, where, bubble, side, status in moments:
    mom_html += (f'<div class="moment"><time>{time}</time><i></i><div class="box">'
                 f'<p class="where">{where}</p><p class="bubble{" out" if side=="out" else ""}">{bubble}</p>'
                 f'<p class="status">{ic("x",15)}{status}</p></div></div>')
goals = [("Confirm early","While there is still time to refill"),("Score risk","Repeat no-shows get a call"),
         ("Reply in one tap","1 confirm, 2 reschedule, 3 cancel"),("Backfill fast","Waitlist offered the freed slot"),
         ("Protect staff time","Only high risk and urgent reach a person")]
goals_html = "".join(f"<li>{ico(i,18)}<span><b>{b}</b>{t}</span></li>" for i,(b,t) in zip(
    ["msg","shield","check","undo","phone"], goals))
S.append(f'''<section class="board mist" id="problem"><div class="wrap">
{head_block("The clinic was not short of patients. It was losing booked time.",
 "In Pakistan, WhatsApp is already where patients book — late at night, between other chats, often a week ahead. Then the booking sits in a buried thread with no confirmation, no reminder a patient can answer, and no plan when they cancel late or simply do not arrive. The chair, the doctor and the slot are all paid for. Nobody is in them.")}
<div class="day">{mom_html}</div>
<p class="note" style="margin-top:16px">An illustrative week, used to frame the problem. The pattern is what the research below measures.</p>
<div class="goals"><h3 class="h3">Goals, without adding admin to reception's day</h3><ul>{goals_html}</ul></div>
</div>{foot("The problem","03")}</section>''')

# ---------- 04 research ----------
def visits(pct):
    on = round(52 * pct / 100)
    return '<div class="visits" aria-hidden="true">' + "".join(
        f'<i class="{"on" if k < on else ""}"></i>' for k in range(52)) + "</div>"
insights = [
 ("shield","No-shows concentrate in a few patients",
  "In a Helsinki dataset of 2.5 million appointments, 5% of patients accounted for 21.8% of all no-shows (Flowramo). One reminder policy for everyone is the wrong shape: the patients most likely to miss are knowable in advance, from their own history."),
 ("search","Long lead time quietly raises the risk",
  "Published dental no-show rates range from about 9% to over 40% by setting. At Tufts, 38.97% of new-patient exams were no-shows — and 49.79% when the appointment was booked more than 5 days out (Praktivo summary). The further ahead the booking, the more it needs confirming."),
 ("msg","Reminders alone barely move it. Backfill closes the gap",
  "A VA study found a phone reminder moved no-shows only from 16.3% to 15.8%. What closes schedule gaps is the combination: two-way confirmation the patient can answer, real self-service rescheduling, and a working waitlist that refills freed slots (Automateline). That combination is exactly what this system builds."),
]
ins_html = "".join(f"<li>{ico(i,20)}<div><h3 class=\"h3\">{b}</h3><p>{t}</p></div></li>" for i,b,t in insights)
S.append(f'''<section class="board" id="research"><div class="wrap">
{head_block("A quarter of the diary never becomes care",
 "Before building, we studied why booked appointments go empty and which fixes actually work. Every figure below is sourced and labelled; the system itself quotes no fees — it books visits, it never prices treatment.")}
<div class="research"><div class="rates">
<article class="rate"><h3>Never arrived</h3>
<p>No-shows in a 2025 outlook covering about 3,400 dental practices — before counting the appointments cancelled in advance.</p>
<div class="amount">7.4%</div>{visits(7.4)}
<p class="vcap">Planet DDS 2025 outlook, via Automateline</p></article>
<article class="rate main"><h3>Cancelled in advance</h3>
<p>Cancelled ahead of time in the same outlook. Together with no-shows, close to a quarter of scheduled time never delivers care.</p>
<div class="amount">15.5%</div>{visits(15.5)}
<p class="vcap">Planet DDS 2025 outlook, via Automateline</p></article>
</div><div><ul class="insights">{ins_html}</ul>
<p class="sources src">Sources: Planet DDS 2025 outlook via automateline.com; dental no-show statistics via getpraktivo.com (Tufts figures); Helsinki 2.5M-appointment analysis via flowramo.com; VA reminder study via Automateline; WhatsApp booking in Pakistani clinics via lixber.com and digilistan.com.</p>
</div></div></div>{foot("Market research","04")}</section>''')

# ---------- 05 persona ----------
S.append(f'''<section class="board mist" id="persona"><div class="wrap">
{head_block("Designed for the receptionist who is the whole system",
 "They answer the WhatsApp, keep the diary, greet walk-ins and call tomorrow's patients when there is a spare minute. There is rarely a spare minute.")}
<div class="persona">
<div class="panel who"><span class="avatar">{ic("phone",44)}</span><h3>The front desk</h3><dl>
<div><dt>Business</dt><dd>Clinic or dental practice</dd></div>
<div><dt>Team</dt><dd>Doctor plus a small front desk</dd></div>
<div><dt>Works from</dt><dd>WhatsApp and a paper diary</dd></div>
<div><dt>Bookings from</dt><dd>WhatsApp, calls, walk-ins</dd></div>
<div><dt>Pain</dt><dd>Empty chairs, buried chats</dd></div></dl>
<p class="note" style="margin-top:16px">A proto-persona built from research, not a real individual.</p></div>
<div class="panel story"><h3 class="h3">Their week</h3>
<p>Bookings arrive all day and late into the evening, mostly on WhatsApp. Each one is written into the diary, and the chat moves on. Confirming tomorrow's list means scrolling back through threads and calling patients one by one.</p>
<p>Then Friday's 11 o'clock does not arrive. The doctor waits, the next patient is at noon, and the waitlist patient who begged for an earlier slot was never offered it — because nobody knew it would be free until it already was.</p>
<p>Calling every patient by hand would help, but that is hours of dialling for bookings that mostly confirm in one tap.</p>
<blockquote>“The chair was ready. The patient never came.”</blockquote></div>
<div class="wants"><div class="panel"><h3 class="h3">Goals</h3>
{ticks(["Know who is actually coming","Refill a cancelled slot in minutes","Call only the risky bookings","See the whole diary at a glance"])}</div>
<div class="panel"><h3 class="h3">Frustrations</h3>
{ticks(["Bookings buried in chat threads","Week-ahead bookings forgotten","Late cancels with no backfill","Urgent messages seen too late"], off=True)}</div></div>
</div></div>{foot("Persona","05")}</section>''')

# ---------- 06 journey ----------
stages = [
 ("Booking","Written down, unchecked","A wrong number or a time outside clinic hours is only discovered when the patient does not arrive.",
  "“Booked, thank you.”","Validates number, service and clinic hours, then scores no-show risk from history and lead time."),
 ("Confirmation","Nobody asks","The first check of intent is the empty chair itself, days later.",
  "“One tap and it is confirmed.”","Confirmation on WhatsApp at once, then reminders at 72h for risky bookings, 48h two-way, and morning-of."),
 ("Reply","Cancels arrive too late","A cancel in a buried chat is seen after the slot is already wasted.",
  "“Reply 3 and it is cancelled.”","Reply 1 confirms, 2 reschedules, 3 cancels. HUMAN reaches staff; medical words escalate urgently."),
 ("Backfill","Freed slot sits empty","The waitlist exists in someone's memory, so the slot is offered to nobody.",
  "“A slot just opened for you.”","The freed slot is offered to the next matching waitlist patient, with 30 minutes to accept."),
 ("Visit day","Nothing is learned","No-shows are forgotten, so the same patient books again with a clean record.",
  "“See you at 11.”","Morning reminder, check-in and outcome recorded — feeding the next booking's risk score."),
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
 "The journey map puts each pain point next to the moment it happens, then gives the system a single job at that moment: confirm early, score the risk, refill the gap, remember for next time.")}
{j}
<div class="j-foot"><span><b>Across every stage:</b> reception was the reminder department, and there was no time.</span>
<span>Curve is qualitative. Solid: with the system. Dashed: before.</span></div>
</div>{foot("Journey map","06")}</section>''')

# ---------- 07 process ----------
phases = [
 ("Research","Studied why booked appointments go empty, who no-shows concentrate in, and which fixes the evidence supports.",
  ["No-show figures","Risk signals","Reminder evidence"]),
 ("Map","Traced every path a booking can take — confirm, reschedule, cancel, backfill, urgent — and marked where time leaked.",
  ["Booking journey","Leak points","Reply paths 1 / 2 / 3"]),
 ("Build","Turned the map into one n8n workflow: intake, risk score, reminder plan, reply handling, waitlist backfill.",
  ["n8n workflow, 10 nodes","Risk scoring","Waitlist backfill"]),
 ("Connect","Wired it to the clinic's WhatsApp number and the diary the front desk already keeps.",
  ["Booking intake","WhatsApp Business API","Staff dashboard"]),
 ("Launch","Handed over with one rule: call what the dashboard flags, answer what it escalates, let the rest run.",
  ["Staff handover","Call tasks","Dashboard running"]),
]
ph_html = "".join(f'<li><div class="dot">{ico(i,20)}</div><h3 class="h3">{b}</h3><p>{t}</p><ul>'
                  + "".join(f"<li>{x}</li>" for x in xs) + "</ul></li>"
                  for i,(b,t,xs) in zip(["search","pin","zap","msg","check"], phases))
rail = [("0 min","Confirmation sent","The moment the booking lands"),("72h before","Risk check","Medium and high risk only"),
        ("48h before","Two-way reminder","Reply 1, 2 or 3"),("Reply 3","Slot backfilled","Waitlist offered, 30 min to accept"),
        ("Morning-of","Final reminder","Reply 1 if coming"),
        ("Any time","HUMAN or urgent","Straight to clinic staff"),
        ("After visit","Outcome recorded","Feeds the next risk score")]
rail_html = "".join(f"<li><time>{t}</time><i></i><b>{b}</b><span>{s}</span></li>" for t,b,s in rail)
S.append(f'''<section class="board mist" id="process"><div class="wrap">
{head_block("Built inside the business first, then in software",
 "Five phases took the project from research notes to a running system with a clear handover rule for the front desk.")}
<ol class="phases" style="list-style:none">{ph_html}</ol>
<div class="timing"><div class="timing-head"><h3 class="h3">What happens to a booking, every single time</h3>
<span class="note">Each reminder carries a dedup key with the appointment date, so a rescheduled visit is reminded afresh and never double-sent.</span></div>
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
 '<path class="edge" data-step="e5" d="M684 148V104" marker-end="url(#ar)"/>'
 '<path class="edge" data-step="e6" d="M1132 216V272" marker-end="url(#ar)"/>'
 '<path class="edge" data-step="e7" d="M592 320H250Q236 320 236 334V428" marker-end="url(#ar)"/>'
 '<path class="edge" data-step="e8" d="M328 462H368" marker-end="url(#ar)"/>'
 '<path class="edge" data-step="e9" d="M552 462H592" marker-end="url(#ar)"/>'
 '<path class="edge dash-e" data-step="e10" d="M236 496V560"/><path class="edge dash-e" data-step="e10" d="M460 496V560"/>'
 '<path class="edge dash-e" data-step="e10" d="M684 496V560"/>'
 '<path class="edge" data-step="e11" d="M1000 594H1040" marker-end="url(#ar)"/></svg>')
flow = edges
for label, top in [("Book",172),("Reply",310),("Visit",452),("Store",584)]:
    flow += f'<span class="lane" style="top:{top}px">{label}</span>'
for top in (246,394,530):
    flow += f'<div class="rule" style="top:{top}px"></div>'
flow += node("book",144,148,"cal","Booking arrives","WhatsApp or front desk")
flow += node("validate",368,148,"shield","Validate + risk","Number, hours, history")
flow += node("plan",592,148,"bell","Reminder plan","72h, 48h, morning-of")
flow += node("confirm",816,148,"msg","WhatsApp confirm","Reply 1, 2 or 3")
flow += node("wait",1040,148,"clock","Wait for reply","Reminders on schedule")
flow += node("hot",592,36,"phone","Staff call task","High risk only",hot=True)
flow += ('<div class="group" data-step="reply" style="left:592px;top:272px;width:632px;height:96px">'
         '<div><b>Reply 1</b><span>Confirmed for the visit</span></div>'
         '<div><b>Reply 2</b><span>Reschedule, slot released</span></div>'
         '<div><b>Reply 3</b><span>Cancel, slot released</span></div></div>')
flow += node("backfill",144,428,"undo","Waitlist backfill","Freed slot offered, 30 min")
flow += node("visit",368,428,"check","Visit day","Morning reminder, check-in")
flow += node("outcome",592,428,"star","Outcome recorded","Completed or no-show")
flow += '<span class="elabel" style="left:694px;top:118px">High risk</span>'
flow += '<span class="elabel" style="left:1142px;top:236px">Reply</span>'
flow += '<span class="elabel" style="left:256px;top:311px">Released, so backfill opens</span>'
flow += (f'<div class="dbar" data-step="db" style="left:144px;top:560px;width:856px;height:68px">{ic("db",18)}<b>Database</b>'
         '<code>appointments</code><code>waitlist</code><code>staff_tasks</code><code>events</code></div>')
flow += node("dash",1040,560,"chart","Staff dashboard","Reads from it")
S.append(f'''<section class="board" id="workflow"><div class="wrap">
{head_block("One workflow, from booking to filled chair",
 "Four lanes keep it readable: book, reply, visit, and store everything the dashboard needs. Ten n8n nodes hold the rules — validation, the risk score, replies 1 / 2 / 3, and waitlist backfill — so no step depends on memory.")}
<div class="canvas-shell"><div class="canvas-bar"><b>Clinic No-Show Recovery workflow</b>
<div style="display:flex;align-items:center;gap:14px"><span class="note" id="flowStatus" aria-live="polite"></span>
<button type="button" class="btn btn-primary btn-sm no-print" id="runFlow">{ic("play",14)}<span>Run a booking</span></button></div></div>
<div class="scroller" data-fit="1246" data-min=".62"><div class="fit-inner" style="--pz:1;width:1246px"><div class="flow">{flow}</div></div></div></div>
<p class="note" style="margin-top:14px">Workflow diagram of the built system. Unclear replies get a clarification question, never a guess; exact STOP opts the patient out; HUMAN and medical words hand the chat to staff — the system books visits, it never gives medical advice.</p>
</div>{foot("Workflow","08")}</section>''')

# ---------- 09 patient screens ----------
def phone(time, title, sub, chat, cap_b, cap_s):
    return (f'<figure class="phone-col"><div class="phone"><div class="screen">'
            f'<div class="status-bar"><span>{time}</span><span class="island"></span>'
            f'<span class="sig">{ic("chart",13)}{ic("zap",13)}</span></div>'
            f'<div class="chat-head">{ico("cal",17)}<div><b>{title}</b><span>{sub}</span></div></div>'
            f'<div class="chat anim">{chat}</div>'
            f'<div class="composer"><span>Message</span><i>{ic("msg",14)}</i></div>'
            f'</div></div><figcaption><b>{cap_b}</b><span>{cap_s}</span></figcaption></figure>')
def msg(side, text, time, d):
    return f'<p class="msg {side}" data-d style="--d:{d}s">{text}<time>{time}</time></p>'
def stamp(text, d):
    return f'<span class="stamp" data-d style="--d:{d}s">{text}</span>'

chat1 = ( msg("sys","Assalamualaikum Ayesha, your root canal appointment is booked for Friday 11:00. We will remind you before the visit.", "21:40", .1)
 + msg("sys","Reply <b>1</b> to confirm, <b>2</b> to reschedule, <b>3</b> to cancel. Need a person? Reply HUMAN.", "21:40", .25)
 + f'<div class="quick" data-d style="--d:.4s"><i class="p">1 · Confirm</i><i>2 · Reschedule</i><i>3 · Cancel</i></div>'
 + stamp("48 hours before",.55)
 + msg("sys","Reminder: your root canal appointment is on Friday 11:00. Reply <b>1</b> to confirm, <b>2</b> to reschedule, <b>3</b> to cancel.", "11:00", .7)
 + msg("in","1", "11:04", .9)
 + msg("sys","Thank you, your appointment is confirmed. Please arrive 10 minutes early.", "11:04", 1.05))
chat2 = ( msg("sys","Reminder: your root canal appointment is on Friday 11:00. Reply <b>1</b> to confirm, <b>2</b> to reschedule, <b>3</b> to cancel.", "11:00", .1)
 + msg("in","3", "11:20", .3)
 + msg("sys","Your appointment is cancelled. Message us anytime to book again.", "11:20", .45)
 + stamp("Same minute, to the waitlist",.6)
 + msg("sys","Assalamualaikum Bilal, a root canal slot just opened on Friday 11:00. Reply <b>YES</b> within 30 minutes to take it, or ignore and stay on the waitlist.", "11:20", .75)
 + msg("in","YES", "11:26", .95)
 + msg("sys","Booked. Your root canal appointment is Friday 11:00. Please arrive 10 minutes early.", "11:26", 1.1))
chat3 = (stamp("Visit morning",0)
 + msg("sys","Today is your root canal appointment at 11:00. Reply <b>1</b> if you are coming, <b>2</b> to reschedule. Need a person? Reply HUMAN.", "8:00", .1)
 + msg("in","I have severe pain and swelling", "8:12", .3)
 + msg("sys","We are connecting you to clinic staff right away. If this is an emergency, please seek emergency care now.", "8:12", .45)
 + stamp("Staff alerted at once",.6)
 + msg("sys","A staff member is replying here now. Please keep your phone nearby.", "8:14", .75))
S.append(f'''<section class="board mist" id="customer"><div class="wrap">
{head_block("The patient answers in one tap",
 "One WhatsApp thread carries the booking from confirmation to visit day. Every message explains its own reply options, and there is always a HUMAN door. Message copy below follows the built workflow, on sample patients.")}
<div class="phones">
{phone("21:40","Your Clinic","Appointment confirmation",chat1,"Confirm before the visit","Booked at night, reminded in time, confirmed in one tap.")}
{phone("11:26","Your Clinic","Cancel and backfill",chat2,"A cancel refills itself","Reply 3 frees the slot; the waitlist takes it within minutes.")}
{phone("8:14","Your Clinic","Urgent handoff",chat3,"Medical words reach a person","No automated medical advice, ever. Staff are alerted at once.")}
</div></div>{foot("Patient screens","09")}</section>''')

# ---------- 10 owner ----------
lock_alerts = "".join(
    f'<div class="alert">{ico(i,17,"ico ico-ink")}<div><b>{b}</b><span>{s}</span>'
    f'<span class="acts"><span class="btn btn-primary btn-sm">{a}</span></span></div></div>'
    for i,b,s,a in [("phone","High risk — call to confirm","2 past no-shows, booked 8 days ahead","Call"),
                    ("flame","Urgent handoff","Patient wrote: severe pain and swelling","Reply now")])
intent = [
 ("flame","High risk","Score 50 or more: repeat no-shows, a booking more than 5 days out, a new patient. A staff confirmation-call task is created; messages alone are not trusted for these bookings.","Staff call + extra check"),
 ("shield","Medium risk","Score 25 or more: one past no-show, or a moderate lead time. The booking runs normally, with an extra reminder check 72 hours before, and the reasons stay visible.","Extra 72h reminder"),
 ("check","Low risk","Established patient, near date, clean history. The confirmation and standard reminders carry it, and a reply of 1 settles it.","System handles it"),
]
intent_html = "".join(f'<li>{ico(i,18)}<div><b>{b}</b><p>{t}</p><span class="badge badge-lime">{badge}</span></div></li>'
                      for i,b,t,badge in intent)
S.append(f'''<section class="board" id="owner"><div class="wrap">
{head_block("Staff are interrupted only when it matters",
 "Routine confirmations run quietly. A high-risk booking or an urgent message arrives as one clear task with the next action attached.")}
<div class="owner">
<figure class="phone-col"><div class="phone"><div class="screen lock">
<div class="status-bar"><span>11:04</span><span class="island"></span><span class="sig">{ic("chart",13)}{ic("zap",13)}</span></div>
<div class="clock">11:04</div><p class="date">Friday</p>
<div class="stack">{lock_alerts}</div></div></div>
<figcaption><b>Only real tasks alert</b><span>High risk and urgent handoffs, nothing routine.</span></figcaption></figure>
<figure class="phone-col"><div class="phone-shot">{img("screenshots/dashboard-mobile.png","Staff dashboard on mobile")}</div>
<figcaption><b>The dashboard, on a phone</b><span>Real screenshot: today, high risk to call, confirmed, slots recovered, open tasks.</span></figcaption></figure>
<div class="intent"><h3>How risk decides what happens</h3>
<p>Every booking is scored 0–100 from signals the clinic can actually observe: past no-shows (+40 for two or more, +20 for one), lead time (+25 beyond 5 days, +10 beyond 2), and a new patient (+15). The score and its reasons travel with the booking, so staff see why, not just a number.</p>
<ul>{intent_html}</ul>
<p class="note">Design rule: if everything is urgent, staff learn to ignore alerts. Only high risk and urgent messages reach a person.</p></div>
</div></div>{foot("Staff screens","10")}</section>''')

# ---------- 11 dashboard ----------
S.append(f'''<section class="board mist" id="dashboard"><div class="wrap">
{head_block("Every booking, every stage, one screen",
 "Built to be read in seconds at the front desk: who is coming today, who needs a confirmation call, what is confirmed, and which freed slots were recovered. Screenshots below are the real dashboard, seeded with sample patients so every stage is visible.")}
<div class="dash-actions"><a class="video-cta" href="{VIDEO}" target="_blank" rel="noopener">{ic("play",16)}Watch the system run</a></div>
<div class="shot">{img("screenshots/dashboard-desktop.png","Staff dashboard overview with appointments by status")}</div>
<div class="shot-cap"><span><b>Overview.</b> Appointments today, high risk to call first, confirmed, slots recovered, no-show rate from recorded outcomes, open tasks.</span><span>Real screenshot</span></div>
<ol class="pin-legend">
<li><i>1</i><span><b>Appointments by status</b>Every booking has a visible stage, from booked and high-risk-call to cancelled, completed or no-show.</span></li>
<li><i>2</i><span><b>Needs attention</b>Urgent handoffs and high-risk bookings first, with the reason and the next action on the row.</span></li>
<li><i>3</i><span><b>Risk with reasons</b>Score, level and why — past no-shows, lead time, new patient — before the visit day arrives.</span></li>
</ol>
<div class="shot-grid"><div>
<div class="shot">{img("screenshots/dashboard-appointments.png","Appointments list with risk levels and statuses")}</div>
<div class="shot-cap"><span><b>Appointments.</b> The full diary with risk, status and sample labels, one hairline row per booking.</span><span>Real screenshot</span></div>
</div><div>
<div class="shot">{img("simulation-frames/04-slot-recovered.png","Overview after a cancelled slot is recovered from the waitlist")}</div>
<div class="shot-cap"><span><b>Slot recovered.</b> After the cancel and waitlist acceptance, recovered slots and confirmed counts update on the overview.</span><span>From the recorded run</span></div>
</div></div>
<div class="shot-grid"><div>
<div class="shot">{img("simulation-frames/02-high-risk-booking.png","High-risk booking flagged with a staff confirmation-call task")}</div>
<div class="shot-cap"><span><b>High risk flagged.</b> A booking 8 days out with 2 past no-shows scores 80 and lands in Needs attention with a call task.</span><span>From the recorded run</span></div>
</div><div>
<div class="shot">{img("simulation-frames/03-cancel-waitlist-offer.png","Cancelled booking with the slot offered to the waitlist")}</div>
<div class="shot-cap"><span><b>Cancel and backfill.</b> The patient replies 3; the freed slot is offered to the waitlist for 30 minutes.</span><span>From the recorded run</span></div>
</div></div>
</div>{foot("Dashboard","11")}</section>''')

# ---------- 12 data ----------
def tbl(name, sub, x, y, fields):
    lis = "".join(f'<li class="{"fk" if fk else ""}">{n}<em>{t}</em></li>' for n,t,fk in fields)
    return (f'<div class="tbl" data-t="{name}" style="left:{x}px;top:{y}px" tabindex="0">'
            f'<header><b>{name}</b><span>{sub}</span></header><ul>{lis}</ul></div>')
model = ('<svg viewBox="0 0 1248 660" aria-hidden="true">'
 '<path class="rel" data-rel="appointments waitlist" d="M272 120H488"/>'
 '<path class="rel" data-rel="appointments staff_tasks" d="M760 120H976"/>'
 '<path class="rel" data-rel="appointments events" d="M136 244V380"/></svg>')
model += tbl("appointments","Every booking, scored and staged",0,0,
 [("id","uuid",0),("patient_phone","text",0),("service","enum",0),("appointment_at","timestamp",0),("risk_score","int",0),("status","enum",0)])
model += tbl("waitlist","Patients waiting for a slot",488,0,
 [("id","uuid",0),("patient_phone","text",0),("service","enum",0),("offered_slot","timestamp",0),("offer_expires_at","timestamp",0),("status","enum",0)])
model += tbl("staff_tasks","What staff must do",976,0,
 [("id","uuid",0),("appointment_id","fk",1),("type","enum",0),("priority","enum",0),("status","enum",0),("created_at","timestamp",0)])
model += tbl("events","Audit trail, Activity tab only",0,380,
 [("id","uuid",0),("appointment_id","fk",1),("action","text",0),("actor","enum",0),("detail","text",0),("created_at","timestamp",0)])
model += tbl("reminders","Planned per booking",488,380,
 [("id","uuid",0),("appointment_id","fk",1),("type","enum",0),("send_before_hours","int",0),("dedup_key","text",0),("sent_at","timestamp",0)])
model += tbl("patients","History per phone number",976,380,
 [("id","uuid",0),("phone","text",0),("past_no_shows","int",0),("is_new_patient","bool",0),("opted_out","bool",0),("since","date",0)])
for text,x,y in [("backfilled from",380,96),("creates",868,96),("logged in",136,312)]:
    model += f'<span class="rel-l" style="left:{x}px;top:{y}px">{text}</span>'
S.append(f'''<section class="board" id="data"><div class="wrap">
{head_block("Designed to write down every booking as it happens",
 "Linked tables sit under the workflow and feed the staff dashboard, so no booking lives only in a chat thread — and completed or no-show history is ready to score the next booking from the same patient.")}
<div class="scroller" data-fit="1248" data-min=".62"><div class="fit-inner" style="--pz:1;width:1248px">
<div class="model">{model}</div></div></div>
<p class="note" style="margin-top:14px">Database schema design. Highlighted fields are links between tables. Hover or focus a table to trace its links. Activity lives only in the Activity tab, never duplicated in Tasks.</p>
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
<div class="row-w"><span class="btn btn-primary btn-sm">Confirmed on call</span><span class="btn btn-line btn-sm">Check in</span><span class="btn btn-ghost btn-sm">Cancel</span></div>
<div class="row-w"><span class="badge badge-hot">{ic("flame",12)}High risk</span><span class="badge badge-lime">Confirmed</span><span class="badge">Sample</span></div>
<div class="input">{ic("search",15)}Search patients, services, phone numbers</div>
<div class="ds-duo"><div class="kpi"><span>Slots recovered {ic("undo",14)}</span><b>2</b><small>From the waitlist</small></div>
<div class="alert">{ico("phone",17,"ico ico-ink")}<div><b>High risk — call</b><span>2 past no-shows. Confirm by voice.</span></div></div></div>
</div></div>
<div class="foundations">
<div class="panel"><h3>Spacing</h3><div class="spacing">{"".join(f'<div><i style="width:{v}px;height:{v}px"></i>{v}</div>' for v in (4,8,12,16,24,32,48,64))}</div></div>
<div class="panel"><h3>Corner radius</h3><div class="radii">{"".join(f'<div><i style="border-radius:{v}px"></i>{v}</div>' for v in (8,12,20))}</div></div>
<div class="panel"><h3>Rules</h3><ul class="rules">
<li>{ic("check",15)}High risk is inverted ink, not a second accent</li>
<li>{ic("check",15)}Hairline borders first, soft depth only to lift</li>
<li>{ic("check",15)}Lime is a fill; text on white uses deep lime</li></ul></div>
</div></div>{foot("Design system","13")}</section>''')

# ---------- 14 results ----------
rows = [
 ("Week-ahead bookings","Forgotten in a buried chat thread","Confirmed at once, reminded at 72h, 48h and morning-of"),
 ("Repeat no-shows","Same clean record every time","Risk-scored from history; high risk gets a staff call"),
 ("Late cancels","Seen after the slot is already wasted","Reply 3 frees the slot and the waitlist is offered it at once"),
 ("Waitlist patients","Kept in someone's memory","Offered the freed slot automatically, 30 minutes to accept"),
 ("Urgent messages","Buried until reception scrolls back","Medical words escalate to staff immediately, no automated advice"),
 ("Diary visibility","Paper diary plus chat threads","One dashboard: today, risk, confirmed, recovered, tasks"),
 ("Staff time","Calling everyone, or calling no one","Only high risk and urgent reach a person"),
]
ba = '<div class="ba"><div class="ba-row"><div>Where it leaked</div><div class="b">Before: diary and memory</div><div class="a">With Clinic No-Show Recovery</div></div>'
for a,b,c in rows:
    ba += (f'<div class="ba-row"><div>{a}</div><div class="b">{ic("x",16)}{b}</div>'
           f'<div class="a">{ic("check",16)}{c}</div></div>')
ba += "</div>"
S.append(f'''<section class="board" id="results"><div class="wrap">
{head_block("Same clinic, same diary, fewer empty chairs",
 "What changes for the owner, the front desk and the patient once the system runs underneath the work. The recorded run below shows a high-risk booking flagged for a staff call, the patient cancelling with reply 3, the slot offered to the waitlist, and the chair refilled — with the dashboard updating at each step.")}
{ba}
<p style="margin-top:28px"><a class="video-cta" href="{VIDEO}" target="_blank" rel="noopener">{ic("play",16)}Watch the full run</a></p>
</div>{foot("Before and after","14")}</section>''')

# ---------- 15 takeaways ----------
take = [
 ("Confirm while refilling is still possible","A yes two days ahead is worth more than an apology at the appointment time. Early confirmation is what makes backfill possible."),
 ("Treat risky bookings differently","No-shows concentrate in a few patients and in long lead times. Scoring that risk means staff calls go where they change the outcome."),
 ("A cancel became a filled chair","Reply 3 no longer ends the story. The freed slot is offered to the waitlist in the same minute, while another patient still wants it."),
 ("The clinic remembers","Completed and no-show outcomes feed the next booking's risk score, so the system gets sharper with every visit it handles."),
]
take_html = "".join(f"<li><h3>{b}</h3><p>{t}</p></li>" for b,t in take)
metrics = [("msg","Confirmation rate","Bookings confirmed before the visit, of all bookings"),
 ("undo","Slots recovered","Freed slots refilled from the waitlist"),
 ("cal","No-show rate","Missed appointments, of all recorded outcomes"),
 ("phone","High-risk calls cleared","Flagged bookings confirmed by voice before the visit"),
 ("chart","Diary utilisation","Booked time that becomes delivered care")]
met_html = "".join(f"<li>{ico(i,18)}<div><b>{b}</b><span>{t}</span></div></li>" for i,b,t in metrics)
S.append(f'''<section class="board mist" id="takeaways"><div class="wrap">
{head_block("What this changes, and what to measure next",
 "Five numbers will show whether recovery is working once the system has run on a clinic's real diary for a few weeks.")}
<div class="take"><ul>{take_html}</ul>
<div><div class="measure"><h3 class="h3">Success metrics to track</h3><ul>{met_html}</ul></div>
<div class="next"><h3>Next</h3><p>Connect the clinic's WhatsApp Business number with approved message templates, load its real services and hours, and run the system on the live diary. The same confirm-and-backfill pattern fits any business that sells booked time.</p></div>
</div></div></div>{foot("Takeaways","15")}</section>''')

# ---------- 16 thanks ----------
S.append(f'''<section class="board thanks" id="thanks"><div class="wrap">
<div class="brand"><div><b>Ahmer Ali</b></div></div>
<h2>Thank you for viewing</h2>
<p>Losing booked time to empty chairs? If your clinic books on WhatsApp, this system was built for you.</p>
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
