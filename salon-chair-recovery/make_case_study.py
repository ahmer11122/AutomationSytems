#!/usr/bin/env python3
"""Build SALON-CHAIR-CASE-STUDY.html on Mike's template.

Keeps the template's head/CSS/fonts/logo/JS and section structure exactly;
replaces all content with Salon Chair Recovery and embeds real screenshots.
Research figures are published benchmark findings, labelled with sources,
never our results. Sample clients labelled Sample; prices come only from
the salon's own menu, and a deposit is only ever flagged for staff, never
charged. Video link is the VIDEO_LINK token for the Drive link.
"""
import base64, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent
TPL = pathlib.Path.home() / "workspace/case-study-template/ahmer-ali-case-study-template.html"
OUT = ROOT / "SALON-CHAIR-CASE-STUDY.html"
VIDEO = "https://drive.google.com/file/d/1_cZ8UkcLCmKbAbPaBmBnx52rBOZfHfOn/view?usp=drivesdk"

tpl = TPL.read_text()
head = tpl[: tpl.index("</style>")]
head = head.replace(
    'content="House Cleaning Revenue Recovery: a UX and automation case study by Ahmer Ali."',
    'content="Salon Chair Recovery: an appointment reminder, cancellation backfill and rebook automation case study for salons and parlours, by Ahmer Ali."')
head = head.replace("<title>House Cleaning Revenue Recovery</title>",
                    "<title>Salon Chair Recovery — Ahmer Ali</title>")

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
            'var order = ["booking","e1","validate","e2","price","e3","confirmmsg","e4","alert","e5","waiting","e6","reply","e7","reminders","e8","offer","e9","claim","e10","rebook","e11","db","e12","dash"];', js, flags=re.S)
js = re.sub(r'var says = \{.*?\};',
            'var says = { booking: "Booking received", validate: "Validating number and stylist", price: "Price checked against the salon menu", confirmmsg: "Confirmation sent with reply keywords", alert: "Staff alerted: chair booked", waiting: "Chair held, reminders scheduled", reply: "Reply handled: CONFIRM, CANCEL or RESCHEDULE", reminders: "Reminders at T-24h and T-2h", offer: "Freed slot offered to the waitlist", claim: "First YES locks the chair", rebook: "Rebook and win-back nudges", db: "Saved to the database", dash: "Dashboard updated" };', js, flags=re.S)
js = re.sub(r'/\* Dashboard: simulate an enquiry \*/.*?/\* Data model', '/* Data model', js, flags=re.S)
js = js.replace('"Run an enquiry"', '"Run a booking"')

def img(rel, alt):
    data = base64.b64encode((ROOT / rel).read_bytes()).decode()
    return f'<img src="data:image/png;base64,{data}" alt="{alt}">'

ICONS = {
 "check": '<path d="M20 6 9 17l-5-5"/>',
 "x": '<path d="M18 6 6 18M6 6l12 12"/>',
 "phone": '<path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6A19.79 19.79 0 0 1 2.12 4.18 2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72c.13.96.37 1.9.72 2.81a2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45c.91.35 1.85.59 2.81.72A2 2 0 0 1 22 16.92z"/>',
 "msg": '<path d="M7.9 20A9 9 0 1 0 4 16.1L2 22Z"/>',
 "shield": '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1  0 0 1 1 1z"/><path d="m9 12 2 2 4-4"/>',
 "chart": '<path d="M3 3v16a2 2 0 0 0 2 2h16"/><path d="M7 15v3M12 10v8M17 6v12"/>',
 "db": '<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5v14a9 3 0 0 0 18 0V5"/><path d="M3 12a9 3 0 0 0 18 0"/>',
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
 "users": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75"/>',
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
<h1 class="c-title"><span>Salon Chair</span> <span>Recovery</span></h1>
<p class="c-sub">A cancelled chair, filled again before it goes cold.</p>
<svg class="c-scribble" viewBox="0 0 392 26" fill="none" aria-hidden="true"><path d="M4 19C92 10 232 6 386 14M70 9c70-5 140-6 205-2M128 22c70-6 150-8 232-2" stroke="currentColor" stroke-width="4" stroke-linecap="round"/></svg>
<a class="video-cta c-video" href="{VIDEO}" target="_blank" rel="noopener">{ic("play",15)}Watch the system run</a>
<dl class="c-meta"><div class="lead"><dt>Designed and built by</dt><dd>Ahmer Ali</dd></div>
<div><dt>Industry</dt><dd>Salons and parlours</dd></div>
<div><dt>Market</dt><dd>Pakistan</dd></div>
<div><dt>Platform</dt><dd>n8n automation</dd></div></dl>
<div class="c-dots"></div>
<div class="c-stage"><div class="shot">{img("screenshots/dashboard-desktop.png","Salon Chair Recovery dashboard, overview")}</div></div>
<div class="cursor c-cursor"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 3.5 20.5 10l-7.2 2.3L11 19.5z" stroke-linejoin="round"/></svg><b>Ahmer Ali</b></div>
<div class="c-alert alert">{ico("flame",20,"ico ico-ink")}<div><b>Slot recovered — chair filled again</b><span>Mahnoor (Sample) claimed the Sat 3:57 pm haircut slot. First YES locked it.</span></div></div>
</div></section>''')

# ---------- 02 overview ----------
pipe = [("cal","Booking received","Service, stylist and time recorded",0),("cash","Menu price quoted","Only from the salon's own menu",1),
        ("bell","Reminders T-24h, T-2h","CONFIRM, CANCEL, RESCHEDULE, STOP",1),("users","Cancel frees the chair","Offered to matching waitlist clients",1),
        ("check","First YES locks it","30-minute window, no double-booking",1),("undo","Rebook at the right interval","Haircut 28 days, colour 42, beard 14",1),
        ("phone","Complaint or allergy","Straight to staff, no automated answer",1)]
pipe_html = "".join(f'<li>{ico(i,28,"ico sys" if s else "ico human")}<b>{b}</b><span>{t}</span></li>' for i,b,t,s in pipe)
S.append(f'''<section class="board" id="overview"><div class="wrap">
{head_block("A chair-filling system for the salon that runs on WhatsApp",
 "A salon's day is won or lost on its chairs. A client cancels late, nobody is called in time, and a senior stylist sits idle through the best hour of the day — while another client who wanted that exact slot was turned away yesterday. This system confirms every booking on WhatsApp with the price from the salon's own menu, reminds the client 24 hours and 2 hours before, and the moment a cancellation or no-show frees a chair, offers that slot to matching waitlist clients in join order. The first YES locks the chair, so it can never be double-booked. After the visit, rebook nudges go out at the right interval for the service, lapsed clients get at most two win-back touches, and anything sensitive — a complaint, an allergy, a bridal or party booking — goes straight to staff.")}
<ul class="pipe">{pipe_html}</ul>
<div class="legend"><span><i style="background:var(--lime)"></i>Handled by the system</span><span><i style="background:var(--white);border:1px solid var(--line-2)"></i>Salon or client moment</span></div>
<div class="cols3">
<div><h3 class="h3">Project</h3><dl class="facts">
<div><dt>Client type</dt><dd>Salon or parlour taking bookings on WhatsApp</dd></div>
<div><dt>Works on</dt><dd>Bookings, reminders, waitlist backfill, rebook, win-back</dd></div>
<div><dt>Market</dt><dd>Pakistan</dd></div>
<div><dt>Goal</dt><dd>Stop losing chairs to late cancellations and silence</dd></div></dl></div>
<div><h3 class="h3">Responsibilities</h3>
<div class="person"><span class="mono-av">AA</span><b>Ahmer Ali</b></div>
{ticks(["Business research and workflow mapping","System build in n8n (27 nodes, 5 webhooks)","Waitlist matching and slot-lock rules in code","Salon dashboard and UI design","Connection, launch and front-desk handover"])}</div>
<div><h3 class="h3">Tools</h3><ul class="tools">
<li>{ic("zap",17)}n8n</li><li>{ic("msg",17)}WhatsApp Business API</li>
<li>{ic("users",17)}Waitlist backfill</li><li>{ic("bell",17)}T-24h and T-2h reminders</li>
<li>{ic("db",17)}Database</li><li>{ic("chart",17)}Salon dashboard</li></ul></div>
</div></div>{foot("Overview","02")}</section>''')

# ---------- 03 problem ----------
moments = [
 ("Yesterday, on WhatsApp","A client asks for Saturday afternoon with the senior stylist. The book is full, so she is told to try next week. Nobody writes her name anywhere she can be reached again.",
  "Saturday full hai, sorry.","out","Waitlist never recorded"),
 ("Saturday, 11:40 am","A booked client cancels by message, a few hours before her slot. The front desk is with walk-ins; by the time anyone thinks of calling around, the hour is too close to fill.",
  "Nahi aa sakti, sorry.","in","Late cancel, chair empty"),
 ("Saturday, 3:57 pm","The senior stylist's chair sits empty in peak time. The client who wanted this slot yesterday is at another salon, and the salon has paid rent and wages for an hour that earned nothing.",
  "Chair khaali hai, next booking 5 baje.","out","Peak hour wasted"),
 ("Four weeks later","The haircut client who loved the result never rebooked, because nobody asked at the right time. She drifts to whichever salon is convenient, and the regular the salon earned is quietly lost.",
  "Bas ghar ke paas se karwa liya.","in","No rebook, regular lost"),
]
mom_html = ""
for time, where, bubble, side, status in moments:
    mom_html += (f'<div class="moment"><time>{time}</time><i></i><div class="box">'
                 f'<p class="where">{where}</p><p class="bubble{" out" if side=="out" else ""}">{bubble}</p>'
                 f'<p class="status">{ic("x",15)}{status}</p></div></div>')
goals = [("Confirm every booking with its real price","Price only from the salon's menu by service and stylist level"),
         ("Know who is actually coming","T-24h and T-2h reminders with CONFIRM, CANCEL, RESCHEDULE, STOP"),
         ("Fill a freed chair in minutes","Matching waitlist clients offered the slot, first YES locks it"),
         ("Rebook before the client drifts","Nudges at the service interval, same stylist named"),
         ("Keep sensitive replies human","Complaint, allergy, bridal and party requests go to staff at once")]
goals_html = "".join(f"<li>{ico(i,18)}<span><b>{b}</b>{t}</span></li>" for i,(b,t) in zip(
    ["cash","bell","users","undo","phone"], goals))
S.append(f'''<section class="board mist" id="problem"><div class="wrap">
{head_block("The salon was not short of clients. It was short of chairs that stayed filled.",
 "Bookings leak at every step: the waitlist lives in nobody's notebook, cancellations arrive hours before the slot with no one to call, and happy clients are never asked to rebook at the moment they would say yes. Each leak looks small — one empty chair, one drifted regular — until peak hours sit idle while turned-away clients spend elsewhere.")}
<div class="day">{mom_html}</div>
<p class="note" style="margin-top:16px">An illustrative Saturday, used to frame the problem. The pattern is what the research below measures.</p>
<div class="goals"><h3 class="h3">Goals, without adding front-desk staff</h3><ul>{goals_html}</ul></div>
</div>{foot("The problem","03")}</section>''')

# ---------- 04 research ----------
def visits(pct):
    on = round(52 * pct / 100)
    return '<div class="visits" aria-hidden="true">' + "".join(
        f'<i class="{"on" if k < on else ""}"></i>' for k in range(52)) + "</div>"
insights = [
 ("users","Cancellations are the bigger leak, not no-shows",
  "Platform benchmark data puts no-shows at 1–4% by trade while cancellation rates run 4–18% (Zenoti 2026 benchmark, 30,000+ North American businesses in 2025); Fresha UK data over 3M+ appointments (May–Aug 2024) measured hair no-shows at 3.2%, beauty and nails at 3.6% and brow/lash at 6.6%, in salons where reminders were already on. That is why this system is built around the cancellation moment: the freed chair is offered to the waitlist within minutes, not written off."),
 ("bell","Most cancellations arrive too late for phone calls",
  "62% of clients give less than 24 hours' notice when cancelling (Fresha UK survey, Dec 2025, 500 clients), and 56% of businesses report losing significant revenue to cancellations. A front desk cannot ring round a notebook in that window; an automatic waitlist offer with a 30-minute claim window can. The T-24h reminder also pulls the cancellation earlier, while the slot is still easy to fill."),
 ("shield","Deposits help, but the decision belongs to staff",
  "Deposit-taking was associated with no-shows falling from 5.4% to 1.9% in Phorest's own software data (May 2021). This system uses that finding carefully: two or more no-shows flag a deposit decision for staff on the dashboard. The system never charges a deposit and never demands one in a client message — staff decide, staff collect."),
]
ins_html = "".join(f"<li>{ico(i,20)}<div><h3 class=\"h3\">{b}</h3><p>{t}</p></div></li>" for i,b,t in insights)
S.append(f'''<section class="board" id="research"><div class="wrap">
{head_block("Published salon benchmarks, labelled with their sources",
 "Before building, we studied where salon chairs actually leak and what fills them again. The figures below are findings from the benchmark sources named, with links — vendor platform data measured where reminders were already running, not Ahmer Ali results, and no revenue claim is made for this system from them. In the live system every price comes from the salon's own menu; the Pakistan price examples in the sources are labelled examples only.")}
<div class="research"><div class="rates">
<article class="rate main"><h3>Cancel with under 24 hours' notice</h3>
<p>In a Fresha UK survey (Dec 2025, 500 clients), 62% of clients give less than 24 hours' notice when cancelling — too late for a front desk to fill the chair by phone. Published survey finding, not our result.</p>
<div class="amount">62%</div>{visits(62)}
<p class="vcap">Clients cancelling inside 24 hours (Fresha UK survey). Source below.</p></article>
<article class="rate"><h3>Clients rebooked within 24 hours of a visit</h3>
<p>Zenoti platform data (2025, US/CA 2024) puts the average salon rebooking just 10% of clients within 24 hours of a visit, against 30% for top earners; first-to-second visit return averages 45% against 70% for the top decile (Boulevard 2022–2023). Published benchmark, not our claim.</p>
<div class="amount">10%</div>{visits(10)}
<p class="vcap">Average salon rebooking within 24h, vs 30% top earners (Zenoti). Source below.</p></article>
</div><div><ul class="insights">{ins_html}</ul>
<p class="sources src">Research sources (published findings labelled as such): no-show and cancellation benchmarks, Zenoti 2026 and Fresha UK (<a href="https://www.saloncierge.com/no-show-calculator" target="_blank" rel="noopener">saloncierge.com/no-show-calculator</a>); cancellation notice, revenue loss and deposit figures, Fresha UK survey and Phorest (<a href="https://www.fiinq.com/guides/salon-no-show-statistics" target="_blank" rel="noopener">fiinq.com/guides/salon-no-show-statistics</a>); rebooking benchmarks, Zenoti and Boulevard (<a href="https://www.sagenta.ai/blog/salon-rebooking-rate-benchmarks" target="_blank" rel="noopener">sagenta.ai/blog/salon-rebooking-rate-benchmarks</a>). Pakistan menu price examples, labelled examples only — the salon sets its own menu in the system: Johnny &amp; Guy Bahria Town Lahore, men's cut and blow dry PKR 1,000 / 2,000 / 3,000 by stylist level, women's haircut PKR 2,500–3,500 (<a href="https://johnnyandguy.pk/pricing" target="_blank" rel="noopener">johnnyandguy.pk/pricing</a>); BARBERO by NISAR, hair cut PKR 500, fade PKR 600, beard PKR 400 (<a href="http://barbero.pk/" target="_blank" rel="noopener">barbero.pk</a>); Lahore/Karachi comparison, basic cut PKR 400–1,500 by tier (<a href="https://itmenaan.pk/blog/mens-salon-prices-lahore-karachi-comparison-2026" target="_blank" rel="noopener">itmenaan.pk</a>).</p>
</div></div></div>{foot("Market research","04")}</section>''')

# ---------- 05 persona ----------
S.append(f'''<section class="board mist" id="persona"><div class="wrap">
{head_block("Designed for the owner whose chairs are the business",
 "They know their regulars by face and their stylists by strength, but bookings live across WhatsApp threads, a diary and whoever is at the desk. Follow-up depends on memory, and memory is busy with the client in the chair.")}
<div class="persona">
<div class="panel who"><span class="avatar">{ic("users",44)}</span><h3>The salon owner</h3><dl>
<div><dt>Business</dt><dd>Salon or parlour, a few chairs and stylists</dd></div>
<div><dt>Team</dt><dd>Owner, stylists, front desk</dd></div>
<div><dt>Works from</dt><dd>The salon floor, between clients</dd></div>
<div><dt>Income from</dt><dd>Filled chairs, regulars who rebook</dd></div>
<div><dt>Pain</dt><dd>Peak chairs empty after late cancellations</dd></div></dl>
<p class="note" style="margin-top:16px">A proto-persona built from research, not a real individual.</p></div>
<div class="panel story"><h3 class="h3">Their Saturday</h3>
<p>Saturday is fully booked by Thursday. Two clients asked for slots that were gone and were told to try next week; nobody kept their numbers anywhere useful.</p>
<p>At 11:40 a client cancels her 3:57 appointment. The desk is mid-rush, walk-ins are waiting, and by the time anyone could ring round, the slot is too close to offer with a straight face. The senior stylist's best hour earns nothing.</p>
<p>Meanwhile the regulars who left happy last month were never asked to rebook. Some return, some drift. The complaints and allergy messages that do arrive need a person, not a bot — any system on this phone has to know where automation stops.</p>
<blockquote>“Nahi aa sakti, sorry.”</blockquote></div>
<div class="wants"><div class="panel"><h3 class="h3">Goals</h3>
{ticks(["Peak chairs filled, even after a cancel","One true list of who is coming today","Regulars rebooked before they drift","Complaints reaching staff fast"])}</div>
<div class="panel"><h3 class="h3">Frustrations</h3>
{ticks(["Waitlist in nobody's notebook","Late cancels with no one to call","Prices quoted differently every time","Repeat no-shows with no record"], off=True)}</div></div>
</div></div>{foot("Persona","05")}</section>''')

# ---------- 06 journey ----------
stages = [
 ("Booking","Price quoted from memory","The same haircut is quoted differently by whoever answers, and the client arrives expecting the lower number.",
  "“Price clear hai, confirm kar dein.”","Confirmation carries the price from the salon's own menu for that service and stylist level. A missing menu row means staff quote — never a guessed amount."),
 ("Reminder","Silence until the slot","Nobody knows who is actually coming, so a cancellation lands an hour before the chair time, too late to fill.",
  "“Kal 3:57, pakka aa rahi hoon.”","T-24h and T-2h reminders with CONFIRM, CANCEL, RESCHEDULE and STOP — including Roman Urdu replies like AA JAUNGI and NAHI AA SAKTI."),
 ("Cancellation","Chair written off","The freed slot is announced to the room and forgotten. Clients who wanted it yesterday were never recorded.",
  "“Slot mil gaya, shukriya!”","The slot is offered at once to matching waitlist clients in join order — same service family, stylist match or any stylist, inside their window — with 30 minutes to claim."),
 ("Waitlist claim","Double-booked by enthusiasm","Two people are told to come for one chair, and the salon apologises to one of them at the door.",
  "“Meri booking confirm ho gayi.”","The first YES locks the chair atomically; everyone else offered is released back to waiting. The slot cannot be double-booked."),
 ("Rebook","Happy client, no next visit","The client leaves pleased and unbooked, and the salon hopes she remembers in four weeks. Often she does not.",
  "“28 din ho gaye, same stylist?”","Rebook nudges at the service interval — haircut 28 days, colour 42, facial 30, beard 14 — with lapsed win-back capped at two touches, then silence."),
]
labels = ["Stage","Before: the leak","Client, with the system","The system does","Experience"]
j = '<div class="journey"><div class="j-col j-labels" style="grid-column:1">' + "".join(f"<div>{l}</div>" for l in labels) + "</div>"
for col, (name, leak_b, leak, feels, does) in enumerate(stages, start=2):
    j += (f'<div class="j-col" style="grid-column:{col}"><div class="j-stage">{ic("check",17)}{name}</div>'
          f'<div class="j-before"><span class="k">Before</span><b>{leak_b}</b>{leak}</div>'
          f'<div class="j-feels"><span class="k">Client feels</span>{feels}</div>'
          f'<div class="j-after"><span class="k">The system does</span>{does}</div>'
          f'<div class="j-curve"></div></div>')
curve = ('<div class="curve"><svg viewBox="0 0 1000 124" preserveAspectRatio="none" role="img" '
 'aria-label="Qualitative experience curve: low and falling before, higher with the system">'
 '<polyline points="100,62 300,76 500,100 700,88 900,94" fill="none" stroke="#9AA59C" stroke-width="2" stroke-dasharray="6 6" vector-effect="non-scaling-stroke"/>'
 '<polyline points="100,34 300,24 500,40 700,28 900,12" fill="none" stroke="#A5D300" stroke-width="4" stroke-linejoin="round" vector-effect="non-scaling-stroke"/></svg></div>')
j += curve + "</div>"
S.append(f'''<section class="board" id="journey"><div class="wrap">
{head_block("Five stages, and a leak in every one",
 "The journey map puts each pain point next to the moment it happens, then gives the system a single job at that moment: quote the menu price, ask who is coming, offer the freed chair, lock it for the first YES, and ask for the next visit on time.")}
{j}
<div class="j-foot"><span><b>Across every stage:</b> the waitlist lived in nobody's notebook, so a freed chair had nowhere to go.</span>
<span>Curve is qualitative. Solid: with the system. Dashed: before.</span></div>
</div>{foot("Journey map","06")}</section>''')

# ---------- 07 process ----------
phases = [
 ("Research","Studied where chairs leak — late cancellations, unrecorded waitlists, un-rebooked regulars — from published salon benchmarks, labelled with sources.",
  ["Cancellation benchmarks","Rebooking benchmarks","Pakistan menu price examples"]),
 ("Map","Traced every path a booking can take, and marked where chairs, clients and trust leaked.",
  ["Booking journey","Reply paths and Roman Urdu","Staff handoff rule"]),
 ("Build","Turned the map into one n8n workflow across five webhooks: booking, reminder, client reply, claim, and rebook/win-back.",
  ["n8n workflow, 27 nodes","Waitlist matching","Atomic slot lock"]),
 ("Connect","Wired it to the salon messaging number and the front-desk flow the team already runs.",
  ["Menu prices loaded","WhatsApp Business API","Salon dashboard"]),
 ("Launch","Handed over with one rule: work what the dashboard flags, answer what it hands over, let the rest run.",
  ["Front-desk handover","Staff tasks","Dashboard running"]),
]
ph_html = "".join(f'<li><div class="dot">{ico(i,20)}</div><h3 class="h3">{b}</h3><p>{t}</p><ul>'
                  + "".join(f"<li>{x}</li>" for x in xs) + "</ul></li>"
                  for i,(b,t,xs) in zip(["search","pin","zap","msg","check"], phases))
rail = [("Booking taken","Confirmation sent","Menu price, reply keywords"),
        ("T-24h","Reminder sent","CONFIRM, CANCEL, RESCHEDULE"),
        ("T-2h","Final reminder","Quiet hours respected"),
        ("Client cancels","Slot freed","Even in Roman Urdu"),
        ("Same minute","Waitlist offered","Matching clients, join order"),
        ("First YES","Chair locked","Others released to waiting"),
        ("After the visit","Rebook nudge","At the service interval")]
rail_html = "".join(f"<li><time>{t}</time><i></i><b>{b}</b><span>{s}</span></li>" for t,b,s in rail)
S.append(f'''<section class="board mist" id="process"><div class="wrap">
{head_block("Built inside the business first, then in software",
 "Five phases took the project from research notes to a running system with a clear handover rule for the front desk.")}
<ol class="phases" style="list-style:none">{ph_html}</ol>
<div class="timing"><div class="timing-head"><h3 class="h3">What happens to a chair, every single time</h3>
<span class="note">A price missing from the salon menu is never guessed — staff quote it. A complaint, allergy, bridal or party-booking reply is never answered by the system; it becomes an urgent staff task. An unclear reply is clarified, never assumed.</span></div>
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
for label, top in [("Book",172),("Reply",310),("Recover",452),("Store",584)]:
    flow += f'<span class="lane" style="top:{top}px">{label}</span>'
for top in (246,394,530):
    flow += f'<div class="rule" style="top:{top}px"></div>'
flow += node("booking",144,148,"cal","Booking intake","Service, stylist, time")
flow += node("validate",368,148,"zap","Validate + check","Pakistani mobile, no-show history")
flow += node("price",592,148,"cash","Menu price check","Salon menu only, never guessed")
flow += node("confirmmsg",816,148,"msg","Confirmation message","Price plus reply keywords")
flow += node("alert",1040,148,"flame","Staff alert","Booked, with menu price",hot=True)
flow += node("waiting",1040,272,"clock","Chair held","T-24h and T-2h reminders set")
flow += ('<div class="group" data-step="reply" style="left:144px;top:272px;width:632px;height:96px">'
         '<div><b>CONFIRM</b><span>Chair stays held</span></div>'
         '<div><b>CANCEL</b><span>Slot freed for the waitlist</span></div>'
         '<div><b>RESCHEDULE</b><span>New time offered</span></div></div>')
flow += node("reminders",144,428,"bell","Reminders T-24h, T-2h","Quiet hours 21:00–09:00")
flow += node("offer",368,428,"users","Waitlist offer","Matching clients, join order, 30 min")
flow += node("claim",592,428,"check","First YES locks","Atomic lock, no double-booking")
flow += node("rebook",816,428,"undo","Rebook + win-back","Per-service interval, max 2 touches")
flow += '<span class="elabel" style="left:1142px;top:236px">Sent</span>'
flow += '<span class="elabel" style="left:790px;top:296px">Reply</span>'
flow += '<span class="elabel" style="left:256px;top:403px">After reply</span>'
flow += (f'<div class="dbar" data-step="db" style="left:144px;top:560px;width:856px;height:68px">{ic("db",18)}<b>Database</b>'
         '<code>appointments</code><code>waitlist</code><code>clients</code><code>menu</code><code>salon_tasks</code><code>events</code></div>')
flow += node("dash",1040,560,"chart","Salon dashboard","Reads from it")
S.append(f'''<section class="board" id="workflow"><div class="wrap">
{head_block("One workflow, from booking to rebook",
 "Four lanes keep it readable: book, reply, recover, and store everything the dashboard needs. Twenty-seven n8n nodes across five webhooks — salon-booking, salon-reminder, salon-client-reply, salon-claim and salon-rebook-winback — hold the rules, with a reminder check every 15 minutes and a daily rebook/win-back check, so no chair depends on memory.")}
<div class="canvas-shell"><div class="canvas-bar"><b>Salon Chair Recovery workflow</b>
<div style="display:flex;align-items:center;gap:14px"><span class="note" id="flowStatus" aria-live="polite"></span>
<button type="button" class="btn btn-primary btn-sm no-print" id="runFlow">{ic("play",14)}<span>Run a booking</span></button></div></div>
<div class="scroller" data-fit="1246" data-min=".62"><div class="fit-inner" style="--pz:1;width:1246px"><div class="flow">{flow}</div></div></div></div>
<p class="note" style="margin-top:14px">Workflow diagram of the built system. Roman Urdu replies such as AA JAUNGI and NAHI AA SAKTI are understood; a complaint, allergy, bridal or party-booking reply becomes an urgent staff task with no automated answer; exact STOP opts the client out instantly, including from the waitlist; proactive messages are suppressed in quiet hours, 21:00–09:00; an unclear reply gets a clarification question, never a guessed booking.</p>
</div>{foot("Workflow","08")}</section>''')

# ---------- 09 customer screens ----------
def phone(time, title, sub, chat, cap_b, cap_s):
    return (f'<figure class="phone-col"><div class="phone"><div class="screen">'
            f'<div class="status-bar"><span>{time}</span><span class="island"></span>'
            f'<span class="sig">{ic("chart",13)}{ic("zap",13)}</span></div>'
            f'<div class="chat-head">{ico("users",17)}<div><b>{title}</b><span>{sub}</span></div></div>'
            f'<div class="chat anim">{chat}</div>'
            f'<div class="composer"><span>Message</span><i>{ic("msg",14)}</i></div>'
            f'</div></div><figcaption><b>{cap_b}</b><span>{cap_s}</span></figcaption></figure>')
def msg(side, text, time, d):
    return f'<p class="msg {side}" data-d style="--d:{d}s">{text}<time>{time}</time></p>'
def stamp(text, d):
    return f'<span class="stamp" data-d style="--d:{d}s">{text}</span>'

chat1 = ( msg("sys","Assalamualaikum Ayesha, your haircut appointment at Sample Salon is booked for Sat 2 Jan, 3:57 pm. Price from the salon menu: Rs 3,000.", "07:57", .1)
 + f'<div class="quick" data-d style="--d:.3s"><i class="p">CONFIRM</i><i>CANCEL</i><i>RESCHEDULE</i></div>'
 + msg("sys","Reply <b>CONFIRM</b> to confirm, <b>CANCEL</b> if you cannot come, <b>RESCHEDULE</b> for a new time, or STOP to opt out.", "07:57", .45))
chat2 = ( stamp("T-24h reminder, then a late cancel",.1)
 + msg("sys","Assalamualaikum Ayesha, a reminder from Sample Salon: your haircut appointment is on Sat 2 Jan, 3:57 pm. Price from the salon menu: Rs 3,000. Reply CONFIRM to confirm, CANCEL if you cannot come, RESCHEDULE for a new time, or STOP to opt out.", "07:57", .3)
 + msg("in","Nahi aa sakti", "08:15", .45)
 + msg("sys","No problem Ayesha, your appointment on Sat 2 Jan, 3:57 pm is cancelled. Reply RESCHEDULE anytime to book a new time.", "08:15", .6))
chat3 = ( stamp("Same minute, to the waitlist",.1)
 + msg("sys","Assalamualaikum Mahnoor, a haircut slot has just opened on Sat 2 Jan, 3:57 pm. Reply YES within 30 minutes to book it - first reply locks the chair. Reply STOP to opt out.", "08:15", .3)
 + msg("in","YES", "08:19", .45)
 + msg("sys","Shukriya Mahnoor, the haircut slot on Sat 2 Jan, 3:57 pm is now booked for you at Sample Salon. Reply CANCEL if you cannot come, or STOP to opt out.", "08:19", .6))
S.append(f'''<section class="board mist" id="customer"><div class="wrap">
{head_block("The client answers in one word",
 "One message thread carries a chair from booking to recovery. Every message explains its own reply options, quotes only the salon's menu price, and there is always a human door for anything sensitive. Message copy below follows the built workflow and the recorded run, on sample clients; Rs 3,000 is the salon menu price for a senior-stylist haircut in that run.")}
<div class="phones">
{phone("07:57","Sample Salon","Booking confirmed",chat1,"Menu price in writing","Service, time and the salon's own menu price, with CONFIRM, CANCEL, RESCHEDULE and STOP.")}
{phone("08:15","Sample Salon","Reminder, then a cancel",chat2,"Roman Urdu understood","“Nahi aa sakti” cancels cleanly and frees the chair for the waitlist in the same minute.")}
{phone("08:19","Sample Salon","Waitlist offer, then claim",chat3,"First YES locks the chair","The matching waitlist client claims inside the 30-minute window; the chair is hers, and cannot be sold twice.")}
</div></div>{foot("Client screens","09")}</section>''')

# ---------- 10 owner ----------
lock_alerts = "".join(
    f'<div class="alert">{ico(i,17,"ico ico-ink")}<div><b>{b}</b><span>{s}</span>'
    f'<span class="acts"><span class="btn btn-primary btn-sm">{a}</span></span></div></div>'
    for i,b,s,a in [("shield","Allergy complaint — staff handle personally","Ayesha (Sample) reported an allergy. No automated answer was given; reply personally today.","Reply"),
                    ("cash","Deposit decision flagged","A repeat no-show client (2+) is booking again. The system charged nothing; staff decide.","Review")])
intent = [
 ("flame","Needs staff now","A complaint, allergy, bridal or party-booking reply, or a freed peak chair still unclaimed inside its offer window. These reach a person at once, because minutes decide whether the chair — or the client — is kept.","Handle personally"),
 ("bell","Watch today","Appointments inside 24 hours not yet confirmed, and waitlist clients whose window covers today's freed slots. The reminders and offers run as normal, and the dashboard shows who has confirmed and who has not.","Reminded, monitored"),
 ("check","Running quietly","Confirmed bookings, rebook nudges not yet due, win-back touches under the two-touch cap. A missing menu price shows as “Staff quote” instead of an invented amount, and STOP removes a client everywhere, including the waitlist.","No action needed"),
]
intent_html = "".join(f'<li>{ico(i,18)}<div><b>{b}</b><p>{t}</p><span class="badge badge-lime">{badge}</span></div></li>'
                      for i,b,t,badge in intent)
S.append(f'''<section class="board" id="owner"><div class="wrap">
{head_block("The front desk is interrupted only when it matters",
 "Routine bookings, reminders and waitlist offers run quietly. A complaint, an allergy, a deposit decision or an unclaimed peak chair arrives as one clear task with the next action attached.")}
<div class="owner">
<figure class="phone-col"><div class="phone"><div class="screen lock">
<div class="status-bar"><span>08:19</span><span class="island"></span><span class="sig">{ic("chart",13)}{ic("zap",13)}</span></div>
<div class="clock">08:19</div><p class="date">Saturday</p>
<div class="stack">{lock_alerts}</div></div></div>
<figcaption><b>Only real tasks alert</b><span>Handoffs and decisions, nothing routine.</span></figcaption></figure>
<figure class="phone-col"><div class="phone-shot">{img("screenshots/dashboard-mobile.png","Salon dashboard on mobile")}</div>
<figcaption><b>The dashboard, on a phone</b><span>Real screenshot: upcoming appointments, recovered slots, waitlist, handoffs, open tasks.</span></figcaption></figure>
<div class="intent"><h3>How the dashboard decides what needs attention</h3>
<p>Every appointment carries its state — booked, confirmed, cancelled, slot offered, slot locked, handoff — and every waitlist client their service family, stylist preference and time window. The counter sees why something is flagged, not just that it is.</p>
<ul>{intent_html}</ul>
<p class="note">Design rule: if everything is urgent, the front desk learns to ignore alerts. Only sensitive replies and time-critical chairs reach a person at once; the rest wait as tasks.</p></div>
</div></div>{foot("Salon screens","10")}</section>''')

# ---------- 11 dashboard ----------
S.append(f'''<section class="board mist" id="dashboard"><div class="wrap">
{head_block("Every chair, every client, one screen",
 "Built to be read in seconds between clients: upcoming appointments, today, open slots, recovered slots, waitlist, handoffs and open tasks. Screenshots below are the real dashboard, seeded with sample clients so every stage is visible.")}
<div class="dash-actions"><a class="video-cta" href="{VIDEO}" target="_blank" rel="noopener">{ic("play",16)}Watch the system run</a></div>
<div class="shot">{img("screenshots/dashboard-desktop.png","Salon dashboard overview with appointments by status")}</div>
<div class="shot-cap"><span><b>Overview.</b> Upcoming, today, open slots, recovered slots, waitlist, handoffs and open tasks — then appointments by status and what needs attention first.</span><span>Real screenshot</span></div>
<ol class="pin-legend">
<li><i>1</i><span><b>Needs attention</b>Handoffs, deposit decisions and unclaimed slots first, with the next action on the row.</span></li>
<li><i>2</i><span><b>Menu price or staff quote</b>Every row shows the salon's menu price, or “Staff quote” where no menu row exists — never a guessed amount.</span></li>
<li><i>3</i><span><b>Recovered, counted</b>Every freed chair that the waitlist fills is locked, recorded and counted on the overview.</span></li>
</ol>
<div class="shot-grid"><div>
<div class="shot">{img("screenshots/dashboard-appointments.png","Appointments list with services, stylists, prices and statuses")}</div>
<div class="shot-cap"><span><b>Appointments.</b> Booked, confirmed and handoff states in one list: service, stylist, menu price and reminder state on every row.</span><span>Real screenshot</span></div>
</div><div>
<div class="shot">{img("screenshots/dashboard-waitlist.png","Waitlist with service families, stylist preferences and windows")}</div>
<div class="shot-cap"><span><b>Waitlist.</b> Who is waiting, for which service family and stylist, inside which time window — the list a freed chair is offered to, in join order.</span><span>Real screenshot</span></div>
</div></div>
<div class="shot-grid"><div>
<div class="shot">{img("simulation-frames/02-booked.png","Ayesha (Sample) booked for a senior-stylist haircut at the menu price")}</div>
<div class="shot-cap"><span><b>Booked.</b> In the recorded run, Ayesha (Sample) is booked as SAL-201 for a senior-stylist haircut at Rs 3,000, the salon menu price, with the confirmation message sent.</span><span>From the recorded run</span></div>
</div><div>
<div class="shot">{img("simulation-frames/04-cancel-waitlist-offer.png","Roman Urdu cancel frees the slot and the waitlist offer goes out")}</div>
<div class="shot-cap"><span><b>Cancelled, offered.</b> “Nahi aa sakti” frees the chair and the slot is offered to Mahnoor (Sample), the matching waitlist client, inside a 30-minute window.</span><span>From the recorded run</span></div>
</div></div>
<div class="shot-grid"><div>
<div class="shot">{img("simulation-frames/05-slot-recovered.png","First YES locks the chair and the recovered slot is counted")}</div>
<div class="shot-cap"><span><b>Chair recovered.</b> Mahnoor's YES locks the slot atomically; a second claim is refused, other offered clients return to waiting, and the recovered count moves.</span><span>From the recorded run</span></div>
</div><div>
<div class="shot">{img("simulation-frames/06-staff-handoff.png","Allergy complaint handed to staff on the dashboard")}</div>
<div class="shot-cap"><span><b>Staff handoff.</b> An allergy complaint becomes an urgent staff task with the client's exact words. No automated answer was given.</span><span>From the recorded run</span></div>
</div></div>
</div>{foot("Dashboard","11")}</section>''')

# ---------- 12 data ----------
def tbl(name, sub, x, y, fields):
    lis = "".join(f'<li class="{"fk" if fk else ""}">{n}<em>{t}</em></li>' for n,t,fk in fields)
    return (f'<div class="tbl" data-t="{name}" style="left:{x}px;top:{y}px" tabindex="0">'
            f'<header><b>{name}</b><span>{sub}</span></header><ul>{lis}</ul></div>')
model = ('<svg viewBox="0 0 1248 660" aria-hidden="true">'
 '<path class="rel" data-rel="appointments waitlist" d="M272 120H488"/>'
 '<path class="rel" data-rel="appointments salon_tasks" d="M760 120H976"/>'
 '<path class="rel" data-rel="appointments events" d="M136 244V380"/></svg>')
model += tbl("appointments","Every booking and freed slot",0,0,
 [("appointment_id","text",0),("client_name","text",0),("phone","text",0),("service_family","text",0),("stylist_id","text",0),("start_ms","int",0),("status","enum",0)])
model += tbl("waitlist","Who wants a freed chair",488,0,
 [("waitlist_id","text",0),("client_name","text",0),("phone","text",0),("service_family","text",0),("stylist_id","text",0),("earliest_ms / latest_ms","int",0),("status","enum",0)])
model += tbl("salon_tasks","What staff must do",976,0,
 [("id","int",0),("ref_id","fk",1),("type","enum",0),("priority","enum",0),("title","text",0),("status","enum",0),("created_at","timestamp",0)])
model += tbl("events","Audit trail, Activity tab only",0,380,
 [("id","int",0),("ref_id","fk",1),("event","text",0),("detail","text",0),("created_at","timestamp",0)])
model += tbl("clients","History, opt-out, win-back",488,380,
 [("phone","text",0),("name","text",0),("no_show_count","int",0),("opted_out","bool",0),("last_visit_ms","int",0),("winback_touches","int",0)])
model += tbl("menu","The salon's own prices",976,380,
 [("service_id","text",0),("stylist_level","text",0),("service_family","text",0),("label","text",0),("price_pkr","int",0)])
for text,x,y in [("offered to",380,96),("creates",868,96),("logged in",136,312)]:
    model += f'<span class="rel-l" style="left:{x}px;top:{y}px">{text}</span>'
S.append(f'''<section class="board" id="data"><div class="wrap">
{head_block("Designed to write down every chair as it moves",
 "Linked tables sit under the workflow and feed the salon dashboard, so no booking, offer or claim lives only in a chat thread — and a freed slot can only move from offered to locked once, for the first claim, never twice.")}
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
<div class="row-w"><span class="btn btn-primary btn-sm">Offer slot</span><span class="btn btn-line btn-sm">Call client</span><span class="btn btn-ghost btn-sm">Staff quote</span></div>
<div class="row-w"><span class="badge badge-hot">{ic("flame",12)}Slot recovered</span><span class="badge badge-lime">Chair locked</span><span class="badge">Sample</span></div>
<div class="input">{ic("search",15)}Search clients, phone numbers, services</div>
<div class="ds-duo"><div class="kpi"><span>Recovered {ic("check",14)}</span><b>1</b><small>Sat 3:57 pm haircut (Sample)</small></div>
<div class="alert">{ico("shield",17,"ico ico-ink")}<div><b>Allergy complaint</b><span>Staff to reply personally.</span></div></div></div>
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
 ("Quoting the price","Different number from whoever answers","Price only from the salon's menu, by service and stylist level"),
 ("Knowing who is coming","Silence until the slot, cancels land late","T-24h and T-2h reminders, CONFIRM / CANCEL / RESCHEDULE / STOP"),
 ("A late cancellation","Peak chair written off, waitlist unrecorded","Freed slot offered to matching waitlist clients in join order"),
 ("Filling the chair","Two clients told to come for one chair","First YES locks atomically in 30 minutes; no double-booking"),
 ("Sensitive replies","Complaints and allergy messages answered ad hoc","Urgent staff handoff with exact words, no automated answer"),
 ("Repeat no-shows","No record, same loss every month","Deposit decision flagged for staff; system never charges"),
 ("The next visit","Happy client never asked to rebook","Rebook at the service interval, win-back capped at two touches"),
]
ba = '<div class="ba"><div class="ba-row"><div>Where it leaked</div><div class="b">Before: diary, memory and walk-ins</div><div class="a">With Salon Chair Recovery</div></div>'
for a,b,c in rows:
    ba += (f'<div class="ba-row"><div>{a}</div><div class="b">{ic("x",16)}{b}</div>'
           f'<div class="a">{ic("check",16)}{c}</div></div>')
ba += "</div>"
S.append(f'''<section class="board" id="results"><div class="wrap">
{head_block("Same chairs, same stylists, fewer empty peak hours",
 "What changes for the salon and the client once the system runs underneath the day. In the recorded run, Ayesha (Sample) is booked as SAL-201 for a senior-stylist haircut at Rs 3,000, the salon menu price, and the confirmation goes out with reply keywords; the T-24h reminder follows; her Roman Urdu cancel — “Nahi aa sakti” — frees the chair and the slot is offered to Mahnoor (Sample) from the waitlist; Mahnoor's YES locks the chair and a second claim is refused; an allergy complaint then becomes an urgent staff handoff with no automated answer — the dashboard updating at each step.")}
{ba}
<p style="margin-top:28px"><a class="video-cta" href="{VIDEO}" target="_blank" rel="noopener">{ic("play",16)}Watch the full run</a></p>
</div>{foot("Before and after","14")}</section>''')

# ---------- 15 takeaways ----------
take = [
 ("The waitlist is the whole system","Everything follows from recording who wanted a chair they could not get — service family, stylist preference, time window — so a freed slot has somewhere to go within minutes. An unrecorded waitlist is just turned-away revenue."),
 ("Ask early, so cancels arrive early","T-24h and T-2h reminders pull the cancellation forward while the slot is still easy to fill, and the 30-minute claim window with an atomic first-YES lock keeps the backfill fast without ever double-booking a chair."),
 ("Automation must know where service recovery starts","Bookings, reminders and offers are safe to automate. Complaints, allergies and bridal parties are not: those hand to staff personally, every time, with the client's exact words and no automated answer."),
 ("Prices and deposits stay the salon's decisions","Every quoted price comes from the salon's own menu or staff quote it; repeat no-shows only flag a deposit decision for staff. The system never invents a price and never charges a client."),
]
take_html = "".join(f"<li><h3>{b}</h3><p>{t}</p></li>" for b,t in take)
metrics = [("check","Freed chairs recovered","Share of cancelled and no-show slots filled again from the waitlist"),
 ("clock","Cancel-to-claim time","From the cancellation message to the first YES locking the chair"),
 ("undo","Rebook rate by service","Clients rebooked inside their service interval, by stylist"),
 ("shield","Handoffs answered same day","Complaints and allergy replies handled by staff without a chase"),
 ("bell","Reminders that stopped correctly","Suppressed on opt-out and in quiet hours, every time")]
met_html = "".join(f"<li>{ico(i,18)}<div><b>{b}</b><span>{t}</span></div></li>" for i,b,t in metrics)
S.append(f'''<section class="board mist" id="takeaways"><div class="wrap">
{head_block("What this changes, and what to measure next",
 "Five numbers will show whether chair recovery is working once the system has run in a real salon for a few months.")}
<div class="take"><ul>{take_html}</ul>
<div><div class="measure"><h3 class="h3">Success metrics to track</h3><ul>{met_html}</ul></div>
<div class="next"><h3>Next</h3><p>Connect the salon WhatsApp Business API number with approved confirmation, reminder, waitlist-offer and rebook templates, load the salon's real menu prices by service and stylist level, agree the deposit policy for repeat no-shows, and point the booking flow at the five webhooks. The system sits beside the salon's diary as its reminder, backfill and rebook layer.</p></div>
</div></div></div>{foot("Takeaways","15")}</section>''')

# ---------- 16 thanks ----------
S.append(f'''<section class="board thanks" id="thanks"><div class="wrap">
<div class="brand"><div><b>Ahmer Ali</b></div></div>
<h2>Thank you for viewing</h2>
<p>Losing peak chairs to late cancellations and un-rebooked regulars? If your salon books on WhatsApp, this system was built for you.</p>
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
