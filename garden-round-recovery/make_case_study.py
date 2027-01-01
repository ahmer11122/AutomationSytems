#!/usr/bin/env python3
"""Build GARDEN-CASE-STUDY.html on Mike's template.

Keeps the template's head/CSS/fonts/logo/JS and section structure exactly;
replaces all content with Garden Round Recovery and embeds real screenshots.
Facts as supplied from the garden research/system build; sample customers
labelled Sample; Australia rates labelled indicative with sources.
"""
import base64, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent
TPL = pathlib.Path.home() / "workspace/case-study-template/ahmer-ali-case-study-template.html"
if not TPL.exists():
    TPL = pathlib.Path.home() / "workspace/case-study-template/ahmer-ali-case-study-template.html"
OUT = ROOT / "GARDEN-CASE-STUDY.html"
VIDEO = "https://drive.google.com/file/d/1henR9UxsIM7ujuylUBUxfFWSNi98oGDN/view?usp=drivesdk"

tpl = TPL.read_text()
head = tpl[: tpl.index("</style>")]
head = head.replace(
    'content="House Cleaning Revenue Recovery: a UX and automation case study by Ahmer Ali."',
    'content="Garden Round Recovery: an instant-quote, round-confirmation and billing-guard automation case study for lawn and garden maintenance businesses in Australia, by Ahmer Ali."')
head = head.replace("<title>House Cleaning Revenue Recovery</title>",
                    "<title>Garden Round Recovery — Ahmer Ali</title>")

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
            'var order = ["quote","e1","score","e2","instant","e3","alert","e4","book","e5","confirm","e6","reply","e7","visit","e8","photo","e9","billing","e10","review","e11","db","e12","dash"];', js, flags=re.S)
js = re.sub(r'var says = \{.*?\};',
            'var says = { quote: "Quote request arrived", score: "Validating and scoring priority", instant: "Instant quote sent", alert: "Owner alerted: hot quote", book: "Booked onto the round", confirm: "Day-before confirmation sent", reply: "Reply handled: confirm, skip or reschedule", visit: "Visit completed", photo: "Photo proof checked", billing: "Billing guard: invoice allowed or held", review: "Review requested", db: "Saved to the database", dash: "Dashboard updated" };', js, flags=re.S)
js = re.sub(r'/\* Dashboard: simulate an enquiry \*/.*?/\* Data model', '/* Data model', js, flags=re.S)
js = js.replace('"Run an enquiry"', '"Run a quote"')
js = js.replace('/* Workflow: run one enquiry through */', '/* Workflow: run one quote through */')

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
 "home": '<path d="m3 10 9-7 9 7v10a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2Z"/>',
 "leaf": '<path d="M11 20A7 7 0 0 1 9.8 6.1C15.5 5 17 4.48 19 2c1 2 2 4.18 2 8 0 5.5-4.78 10-10 10Z"/><path d="M2 21c0-3 1.85-5.36 5.08-6C9.5 14.52 12 13 13 12"/>',
 "camera": '<path d="M14.5 4h-5L7 7H4a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2h-3l-2.5-3z"/><circle cx="12" cy="13" r="3"/>',
 "cloud": '<path d="M17.5 19H9a7 7 0 1 1 6.71-9h1.79a4.5 4.5 0 1 1 0 9Z"/>',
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
<h1 class="c-title"><span>Garden Round</span> <span>Recovery</span></h1>
<p class="c-sub">Quotes answered. Rounds kept.</p>
<svg class="c-scribble" viewBox="0 0 392 26" fill="none" aria-hidden="true"><path d="M4 19C92 10 232 6 386 14M70 9c70-5 140-6 205-2M128 22c70-6 150-8 232-2" stroke="currentColor" stroke-width="4" stroke-linecap="round"/></svg>
<dl class="c-meta"><div class="lead"><dt>Designed and built by</dt><dd>Ahmer Ali</dd></div>
<div><dt>Industry</dt><dd>Garden maintenance</dd></div>
<div><dt>Market</dt><dd>Australia</dd></div>
<div><dt>Platform</dt><dd>n8n automation</dd></div></dl>
<div class="c-dots"></div>
<div class="c-stage"><div class="shot">{img("screenshots/dashboard-desktop.png","Garden Round Recovery owner dashboard, overview")}</div></div>
<div class="cursor c-cursor"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 3.5 20.5 10l-7.2 2.3L11 19.5z" stroke-linejoin="round"/></svg><b>Ahmer Ali</b></div>
<div class="c-alert alert">{ico("flame",20,"ico ico-ink")}<div><b>Hot quote — call first</b><span>Fortnightly medium block, photos and suburb given. A$75 a visit, score 80.</span></div></div>
</div></section>''')

# ---------- 02 overview ----------
pipe = [("msg","Quote arrives","While the owner is on the mower",0),("shield","Priority scored","Round, block, photos, suburb",1),
        ("zap","Instant reply","Sourced range, or details asked",1),("cal","Booked on round","Owner books or declines",1),
        ("bell","Day-before check","Reply 1, 2 or 3",1),("camera","Visit + photo","Proof before billing",0),
        ("cash","Invoice guarded","Only completed visits bill",1)]
pipe_html = "".join(f'<li>{ico(i,28,"ico sys" if s else "ico human")}<b>{b}</b><span>{t}</span></li>' for i,b,t,s in pipe)
S.append(f'''<section class="board" id="overview"><div class="wrap">
{head_block("A recovery system for the garden round",
 "A lawn business runs on a round: the same streets, the same customers, every fortnight. It leaks at both ends — new quotes ring out while the owner is on the mower, and regulars quietly drop off when a visit is skipped, bumped by weather, or billed without proof. This system answers every quote instantly with a sourced range, scores which ones to call first, confirms each visit the day before, and only lets an invoice out for a completed visit with a photo.")}
<ul class="pipe">{pipe_html}</ul>
<div class="legend"><span><i style="background:var(--lime)"></i>Handled by the system</span><span><i style="background:var(--white);border:1px solid var(--line-2)"></i>Owner or customer moment</span></div>
<div class="cols3">
<div><h3 class="h3">Project</h3><dl class="facts">
<div><dt>Client type</dt><dd>Lawn and garden maintenance business</dd></div>
<div><dt>Works on</dt><dd>A recurring round, suburb by suburb</dd></div>
<div><dt>Market</dt><dd>Australia</dd></div>
<div><dt>Goal</dt><dd>Stop losing quotes, regulars and invoice trust</dd></div></dl></div>
<div><h3 class="h3">Responsibilities</h3>
<div class="person"><span class="mono-av">AA</span><b>Ahmer Ali</b></div>
{ticks(["Business research and workflow mapping","System build in n8n (13 nodes, 3 webhooks)","Priority scoring and message copy","Owner dashboard and UI design","Connection, launch and owner handover"])}</div>
<div><h3 class="h3">Tools</h3><ul class="tools">
<li>{ic("zap",17)}n8n</li><li>{ic("msg",17)}WhatsApp Business API</li>
<li>{ic("cal",17)}Round schedule</li><li>{ic("camera",17)}Photo proof</li>
<li>{ic("db",17)}Database</li><li>{ic("chart",17)}Owner dashboard</li></ul></div>
</div></div>{foot("Overview","02")}</section>''')

# ---------- 03 problem ----------
moments = [
 ("Tue 10:15","A new customer asks for a fortnightly quote. The owner is on the mower and hears nothing.",
  "Hi, can I get a quote for a medium block, fortnightly?","in","Quote unanswered"),
 ("Tue 19:00","The callback finally goes out after a full day on the tools.",
  "Sorry, we booked somebody else this afternoon.","in","Customer gone"),
 ("Thu","A regular wants to skip this visit, but there is no easy way to say so. The crew still turns up.",
  "I meant to message, we are away this week.","in","Wasted trip, awkward bill"),
 ("Fri","Rain bumps the round. Customers hear about it last, or not at all — then an invoice arrives for a visit nobody can prove happened.",
  "Was anyone here? The gate was locked.","in","Trust leaking"),
]
mom_html = ""
for time, where, bubble, side, status in moments:
    mom_html += (f'<div class="moment"><time>{time}</time><i></i><div class="box">'
                 f'<p class="where">{where}</p><p class="bubble{" out" if side=="out" else ""}">{bubble}</p>'
                 f'<p class="status">{ic("x",15)}{status}</p></div></div>')
goals = [("Answer instantly","A sourced range while the mower is still running"),("Call the right quote first","Recurring round work ahead of one-offs"),
         ("Reply in one tap","1 confirm, 2 skip, 3 reschedule"),("Reach them first","Weather or crew changes, with a new day attached"),
         ("Bill only with proof","Completed visit plus photo, or the invoice waits")]
goals_html = "".join(f"<li>{ico(i,18)}<span><b>{b}</b>{t}</span></li>" for i,(b,t) in zip(
    ["zap","flame","check","cloud","shield"], goals))
S.append(f'''<section class="board mist" id="problem"><div class="wrap">
{head_block("The round was not short of work. It was losing it at both ends.",
 "The owner is the office. Quotes arrive while the mower is running, regulars need a simple way to skip or move a visit, weather rewrites the week, and billing rests on memory. Every leak looks small — one unanswered quote, one skipped visit, one disputed invoice — until it is the reason a regular quietly finds somebody else.")}
<div class="day">{mom_html}</div>
<p class="note" style="margin-top:16px">An illustrative week, used to frame the problem. The pattern is what the research below measures.</p>
<div class="goals"><h3 class="h3">Goals, without taking the owner off the tools</h3><ul>{goals_html}</ul></div>
</div>{foot("The problem","03")}</section>''')

# ---------- 04 research ----------
def visits(pct):
    on = round(52 * pct / 100)
    return '<div class="visits" aria-hidden="true">' + "".join(
        f'<i class="{"on" if k < on else ""}"></i>' for k in range(52)) + "</div>"
insights = [
 ("phone","Half the anger is about showing up and answering",
  "Okason analysed 81 one- and two-star Yelp reviews across 33 Dallas-area landscaping companies (2012–2026): 51% were about showing up or answering at all. Not showing up, late or skipped work was 23%, going silent 11%, quality 25% and billing 12% — and 10 quote requests in the sample never received a quote. The work itself is rarely the complaint; the silence around it is."),
 ("leaf","Nobody can hear the phone over the mower",
  "Turf Magazine (October 2026), in “Nobody Can Hear The Phone Over The Mower”, describes the owner-operator who misses calls all day and calls back at 7pm to find at least one prospect has already booked somebody else. As reported there, King Green’s founder estimated about $300 to land each new customer — an unanswered quote is not a small leak."),
 ("cloud","Reach the customer first and they forgive the change",
  "Lawnager (July 2026) puts a day when the crew does not show up at roughly $300–350 of revenue at risk in their example ($45 mows, $80 cleanups), and makes the operational point this system is built on: customers forgive a bumped visit if they are reached first, with a new day, instead of finding out by waiting."),
]
ins_html = "".join(f"<li>{ico(i,20)}<div><h3 class=\"h3\">{b}</h3><p>{t}</p></div></li>" for i,b,t in insights)
S.append(f'''<section class="board" id="research"><div class="wrap">
{head_block("Quotes anchored to what Australians already pay",
 "Before building, we studied why garden rounds lose customers and what the work actually costs in Australia. Every rate below is sourced, labelled indicative, and given as a range — the system never invents a price, and a large block is never auto-priced: the owner prices it from photos.")}
<div class="research"><div class="rates">
<article class="rate main"><h3>Fortnightly maintenance, medium block</h3>
<p>Typically A$75 a visit in Australia, within a sourced range of A$60–120. A second Australian guide puts garden maintenance at A$70–75 a service, which is where the instant quote anchors.</p>
<div class="amount">A$75</div>{visits(25)}
<p class="vcap">Per visit, indicative. Dots show where A$75 sits in the A$60–120 range. Sources below.</p></article>
<article class="rate"><h3>One-off mow, medium block</h3>
<p>Typically A$100 for a one-off medium mow in Australia, within a sourced range of A$65–150. A small lawn is quoted as a range only, A$45–100, until the owner sees it.</p>
<div class="amount">A$100</div>{visits(41)}
<p class="vcap">One-off, indicative. Dots show where A$100 sits in the A$65–150 range. Sources below.</p></article>
</div><div><ul class="insights">{ins_html}</ul>
<p class="sources src">Rate sources (Australia, AUD, indicative — not a price list): whatsthedamage.com.au gardener cost guide; jimsmowing.com.au garden maintenance cost Australia; tradeheroes.com.au (A$70–75 a service). Research sources: Turf Magazine, October 2026; Okason analysis of Yelp reviews, 33 Dallas-area landscaping companies, 2012–2026; Lawnager, July 2026.</p>
</div></div></div>{foot("Market research","04")}</section>''')

# ---------- 05 persona ----------
S.append(f'''<section class="board mist" id="persona"><div class="wrap">
{head_block("Designed for the owner who is the whole office",
 "They quote, mow, drive the round, answer the phone and send the invoices. The phone rings while the mower runs, so the office work happens at night — if it happens at all.")}
<div class="persona">
<div class="panel who"><span class="avatar">{ic("leaf",44)}</span><h3>The owner-operator</h3><dl>
<div><dt>Business</dt><dd>Lawn and garden maintenance</dd></div>
<div><dt>Team</dt><dd>Owner, sometimes a small crew</dd></div>
<div><dt>Works from</dt><dd>The ute, the mower, a phone</dd></div>
<div><dt>Income from</dt><dd>A fortnightly round of regulars</dd></div>
<div><dt>Pain</dt><dd>Missed quotes, silent skips, disputed bills</dd></div></dl>
<p class="note" style="margin-top:16px">A proto-persona built from research, not a real individual.</p></div>
<div class="panel story"><h3 class="h3">Their week</h3>
<p>The round is full enough, but it is held together by memory: who is fortnightly, who asked to skip, whose gate sticks, who still owes for last visit. New quotes arrive as missed calls and messages read hours later.</p>
<p>By the time the callback goes out in the evening, the customer who wanted a fortnightly spot has often booked the business that answered at lunch. The regulars leak more quietly — a visit bumped by rain with no word, an invoice for a day they were away.</p>
<p>Answering everything by hand would mean stopping the mower for every message. That is the one thing the round cannot afford.</p>
<blockquote>“Nobody can hear the phone over the mower.”</blockquote></div>
<div class="wants"><div class="panel"><h3 class="h3">Goals</h3>
{ticks(["Every quote answered at once","Hot round work called first","Skips that keep the customer","Invoices nobody can dispute"])}</div>
<div class="panel"><h3 class="h3">Frustrations</h3>
{ticks(["Quotes lost to a faster reply","Regulars who go quiet","Weather rewriting the week","Billing from memory"], off=True)}</div></div>
</div></div>{foot("Persona","05")}</section>''')

# ---------- 06 journey ----------
stages = [
 ("Quote","Rings out on the mower","A quote request read at 7pm is a customer who booked somebody else at lunch.",
  "“A price, straight away.”","Instant sourced-range quote, or the missing details asked for — never guessed. Priority scored for the owner."),
 ("Booking","Booked from memory","Which suburb, which cadence, photos or not — scattered across chats and missed calls.",
  "“Booked on the round.”","The owner books the quote onto the round or declines it from the dashboard, with score and reasons on the row."),
 ("Day-before","Nobody checks","The crew turns up to a locked gate, or a regular who wanted to skip says nothing and drifts away.",
  "“Reply 2, skip this one.”","Day-before confirmation: 1 confirm, 2 skip this visit (round stays booked, no charge), 3 reschedule."),
 ("Visit day","Weather decides, silently","Rain or a crew absence bumps the visit and the customer finds out by waiting.",
  "“Thanks for letting me know.”","The customer is reached first with a new day, and can accept it or ask for an alternative."),
 ("Billing","Invoiced from memory","An invoice for a skipped or unproven visit is the fastest way to lose a regular.",
  "“Photo attached, all good.”","Billing guard: invoice only for a completed visit with photo proof. Otherwise it is held and the customer is told first."),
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
 "The journey map puts each pain point next to the moment it happens, then gives the system a single job at that moment: answer at once, keep the round, reach them first, bill with proof.")}
{j}
<div class="j-foot"><span><b>Across every stage:</b> the owner was the office, and the office was on a mower.</span>
<span>Curve is qualitative. Solid: with the system. Dashed: before.</span></div>
</div>{foot("Journey map","06")}</section>''')

# ---------- 07 process ----------
phases = [
 ("Research","Studied why rounds lose customers — unanswered quotes, silent skips, disputed bills — and what the work costs in Australia.",
  ["Review evidence","Missed-call research","Australian rate guides"]),
 ("Map","Traced every path a quote and a visit can take, and marked where customers and money leaked.",
  ["Quote journey","Reply paths 1 / 2 / 3","Billing guard rule"]),
 ("Build","Turned the map into one n8n workflow across three webhooks: quote, round reply and visit completion.",
  ["n8n workflow, 13 nodes","Priority scoring","Photo-proof billing guard"]),
 ("Connect","Wired it to the business WhatsApp number and the round the owner already runs.",
  ["Quote intake","WhatsApp Business API","Owner dashboard"]),
 ("Launch","Handed over with one rule: call what the dashboard flags, price what it holds, let the rest run.",
  ["Owner handover","Hot-quote tasks","Dashboard running"]),
]
ph_html = "".join(f'<li><div class="dot">{ico(i,20)}</div><h3 class="h3">{b}</h3><p>{t}</p><ul>'
                  + "".join(f"<li>{x}</li>" for x in xs) + "</ul></li>"
                  for i,(b,t,xs) in zip(["search","pin","zap","msg","check"], phases))
rail = [("Instant","Quote answered","Sourced range, or details asked"),
        ("Same minute","Owner alerted","Hot, warm or standard, with reasons"),
        ("Owner taps","Booked on round","Or declined, from the dashboard"),
        ("Day before","Visit confirmed","Reply 1, 2 skip, or 3 reschedule"),
        ("Bumped","Customer reached first","New day offered, accept or alternative"),
        ("Visit done","Photo proof checked","Invoice allowed, or held with a task"),
        ("After visit","Review requested","Only after a completed visit")]
rail_html = "".join(f"<li><time>{t}</time><i></i><b>{b}</b><span>{s}</span></li>" for t,b,s in rail)
S.append(f'''<section class="board mist" id="process"><div class="wrap">
{head_block("Built inside the business first, then in software",
 "Five phases took the project from research notes to a running system with a clear handover rule for the owner.")}
<ol class="phases" style="list-style:none">{ph_html}</ol>
<div class="timing"><div class="timing-head"><h3 class="h3">What happens to a quote and a visit, every single time</h3>
<span class="note">Missing details are asked for, never guessed. A large block carries no automatic price — the owner prices it from photos.</span></div>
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
for label, top in [("Quote",172),("Round",310),("Visit",452),("Store",584)]:
    flow += f'<span class="lane" style="top:{top}px">{label}</span>'
for top in (246,394,530):
    flow += f'<div class="rule" style="top:{top}px"></div>'
flow += node("quote",144,148,"msg","Quote request","WhatsApp, any hour")
flow += node("score",368,148,"shield","Validate + score","Round, block, photos, suburb")
flow += node("instant",592,148,"zap","Instant quote","Sourced range, details asked")
flow += node("alert",816,148,"flame","Owner alert","Hot, warm or standard",hot=True)
flow += node("book",1040,148,"cal","Book on round","Owner books or declines")
flow += node("confirm",1040,272,"bell","Day-before check","Sent before every visit")
flow += ('<div class="group" data-step="reply" style="left:144px;top:272px;width:632px;height:96px">'
         '<div><b>Reply 1</b><span>Confirmed for tomorrow</span></div>'
         '<div><b>Reply 2</b><span>Skip this visit, round kept, no charge</span></div>'
         '<div><b>Reply 3</b><span>Reschedule requested</span></div></div>')
flow += node("visit",144,428,"leaf","Visit completed","Crew marks it done")
flow += node("photo",368,428,"camera","Photo proof","After photo attached")
flow += node("billing",592,428,"cash","Billing guard","Invoice allowed or held")
flow += node("review",816,428,"star","Review request","After a completed visit")
flow += '<span class="elabel" style="left:1142px;top:236px">On the round</span>'
flow += '<span class="elabel" style="left:790px;top:296px">Reply</span>'
flow += '<span class="elabel" style="left:256px;top:403px">Visit day</span>'
flow += (f'<div class="dbar" data-step="db" style="left:144px;top:560px;width:856px;height:68px">{ic("db",18)}<b>Database</b>'
         '<code>quotes</code><code>round_visits</code><code>owner_tasks</code><code>events</code></div>')
flow += node("dash",1040,560,"chart","Owner dashboard","Reads from it")
S.append(f'''<section class="board" id="workflow"><div class="wrap">
{head_block("One workflow, from quote to kept round",
 "Four lanes keep it readable: quote, round, visit, and store everything the dashboard needs. Thirteen n8n nodes across three webhooks — garden-quote, garden-round-reply and garden-visit-complete — hold the rules, so no step depends on memory.")}
<div class="canvas-shell"><div class="canvas-bar"><b>Garden Round Recovery workflow</b>
<div style="display:flex;align-items:center;gap:14px"><span class="note" id="flowStatus" aria-live="polite"></span>
<button type="button" class="btn btn-primary btn-sm no-print" id="runFlow">{ic("play",14)}<span>Run a quote</span></button></div></div>
<div class="scroller" data-fit="1246" data-min=".62"><div class="fit-inner" style="--pz:1;width:1246px"><div class="flow">{flow}</div></div></div></div>
<p class="note" style="margin-top:14px">Workflow diagram of the built system. A complaint raises an urgent owner alert and hands the chat to a person; an unclear reply gets a clarification question, never a guess; exact STOP opts the customer out. Weather or crew changes reach the customer first with a new day.</p>
</div>{foot("Workflow","08")}</section>''')

# ---------- 09 customer screens ----------
def phone(time, title, sub, chat, cap_b, cap_s):
    return (f'<figure class="phone-col"><div class="phone"><div class="screen">'
            f'<div class="status-bar"><span>{time}</span><span class="island"></span>'
            f'<span class="sig">{ic("chart",13)}{ic("zap",13)}</span></div>'
            f'<div class="chat-head">{ico("leaf",17)}<div><b>{title}</b><span>{sub}</span></div></div>'
            f'<div class="chat anim">{chat}</div>'
            f'<div class="composer"><span>Message</span><i>{ic("msg",14)}</i></div>'
            f'</div></div><figcaption><b>{cap_b}</b><span>{cap_s}</span></figcaption></figure>')
def msg(side, text, time, d):
    return f'<p class="msg {side}" data-d style="--d:{d}s">{text}<time>{time}</time></p>'
def stamp(text, d):
    return f'<span class="stamp" data-d style="--d:{d}s">{text}</span>'

chat1 = ( msg("in","Hi, can I get a quote? Medium block in Ryde, fortnightly. Sending photos now.", "10:15", .1)
 + msg("sys","Thanks Mia. For a medium block on a fortnightly round, the indicative rate is <b>A$75 a visit</b> (sourced Australian range A$60–120). The owner will confirm your spot on the round.", "10:15", .3)
 + msg("sys","Need a person instead? Reply HUMAN. Reply STOP to opt out.", "10:15", .45)
 + stamp("Owner alerted at the same minute",.6)
 + msg("sys","You are booked on the round. We will message the day before each visit to confirm.", "10:32", .75))
chat2 = ( msg("sys","Hi Sarah, your garden visit is tomorrow. Reply <b>1</b> to confirm, <b>2</b> to skip this visit, or <b>3</b> to reschedule.", "16:00", .1)
 + f'<div class="quick" data-d style="--d:.25s"><i class="p">1 · Confirm</i><i>2 · Skip</i><i>3 · Reschedule</i></div>'
 + msg("in","2", "16:04", .45)
 + msg("sys","No problem — this visit is skipped, no charge, and your place on the round stays booked. See you next visit.", "16:04", .6)
 + stamp("Next visit",.75)
 + msg("sys","Hi Sarah, your garden visit is tomorrow. Reply <b>1</b> to confirm, <b>2</b> to skip this visit, or <b>3</b> to reschedule.", "16:00", .9)
 + msg("in","1", "16:02", 1.05)
 + msg("sys","Confirmed. See you tomorrow.", "16:02", 1.2))
chat3 = ( msg("sys","Hi Noah, rain has bumped tomorrow’s visit. We can come <b>Thursday</b> instead — reply <b>1</b> to accept Thursday, or tell us a day that suits better.", "15:40", .1)
 + msg("in","1", "15:52", .3)
 + msg("sys","Thursday it is. Thanks for bearing with the weather.", "15:52", .45)
 + stamp("After the visit",.6)
 + msg("sys","All done today — after photo attached. Your invoice is ready, and if the garden is looking good, a quick review would mean a lot.", "11:20", .75))
S.append(f'''<section class="board mist" id="customer"><div class="wrap">
{head_block("The customer answers in one tap",
 "One WhatsApp thread carries the customer from quote to review. Every message explains its own reply options, and there is always a HUMAN door. Message copy below follows the built workflow, on sample customers.")}
<div class="phones">
{phone("10:32","Your Garden Round","Instant quote",chat1,"Quoted while the mower runs","Sourced range at once; the owner is alerted in the same minute.")}
{phone("16:02","Your Garden Round","Day-before check",chat2,"Skip without losing the round","Reply 2 skips one visit, no charge, and the round stays booked.")}
{phone("11:20","Your Garden Round","Bumped visit, then proof",chat3,"Reached first, billed with proof","A new day offered up front; photo proof before the invoice.")}
</div></div>{foot("Customer screens","09")}</section>''')

# ---------- 10 owner ----------
lock_alerts = "".join(
    f'<div class="alert">{ico(i,17,"ico ico-ink")}<div><b>{b}</b><span>{s}</span>'
    f'<span class="acts"><span class="btn btn-primary btn-sm">{a}</span></span></div></div>'
    for i,b,s,a in [("flame","Hot quote — call first","Fortnightly, medium block, photos and suburb given. Score 80.","Call"),
                    ("bell","Complaint — reply now","Customer handed to you. The system has stepped back.","Reply now")])
intent = [
 ("flame","Hot","A recurring round customer with the details that make a quote bookable: block size, photos and suburb. These are called first, while the customer is still deciding — the dashboard puts them at the top with a task.","Call first"),
 ("bell","Warm","Real interest with something still open: a one-off job, a large block the owner must price from photos, or a detail still to confirm. Quoted where a sourced range exists, tasked where the owner must decide.","Quote or price from photos"),
 ("check","Standard","Early or incomplete interest. Missing details are asked for automatically and never guessed, so the owner only sees the quote once it can actually be priced or booked.","System gathers details"),
]
intent_html = "".join(f'<li>{ico(i,18)}<div><b>{b}</b><p>{t}</p><span class="badge badge-lime">{badge}</span></div></li>'
                      for i,b,t,badge in intent)
S.append(f'''<section class="board" id="owner"><div class="wrap">
{head_block("The owner is interrupted only when it matters",
 "Routine quotes, confirmations and skips run quietly. A hot quote or a complaint arrives as one clear task with the next action attached.")}
<div class="owner">
<figure class="phone-col"><div class="phone"><div class="screen lock">
<div class="status-bar"><span>10:15</span><span class="island"></span><span class="sig">{ic("chart",13)}{ic("zap",13)}</span></div>
<div class="clock">10:15</div><p class="date">Tuesday</p>
<div class="stack">{lock_alerts}</div></div></div>
<figcaption><b>Only real tasks alert</b><span>Hot quotes and complaints, nothing routine.</span></figcaption></figure>
<figure class="phone-col"><div class="phone-shot">{img("screenshots/dashboard-mobile.png","Owner dashboard on mobile")}</div>
<figcaption><b>The dashboard, on a phone</b><span>Real screenshot: visits today, hot quotes to call first, confirmed, skipped with round kept, invoices held, open tasks.</span></figcaption></figure>
<div class="intent"><h3>How priority decides what happens</h3>
<p>Every quote is scored from signals the business can actually observe: whether it is recurring round work, the block size, whether photos were sent, and whether the suburb is given. The score and its reasons travel with the quote, so the owner sees why, not just a number.</p>
<ul>{intent_html}</ul>
<p class="note">Design rule: if everything is urgent, the owner learns to ignore alerts. Only hot quotes and complaints reach a person at once; the rest wait as tasks.</p></div>
</div></div>{foot("Owner screens","10")}</section>''')

# ---------- 11 dashboard ----------
S.append(f'''<section class="board mist" id="dashboard"><div class="wrap">
{head_block("Every quote, every visit, one screen",
 "Built to be read in seconds between jobs: visits today, hot quotes to call first, confirmed visits, skips that kept the round, invoices held by the billing guard, and open tasks. Screenshots below are the real dashboard, seeded with sample customers so every stage is visible.")}
<div class="dash-actions"><a class="video-cta" href="{VIDEO}" target="_blank" rel="noopener">{ic("play",16)}Watch the system run</a></div>
<div class="shot">{img("screenshots/dashboard-desktop.png","Owner dashboard overview with visits by status")}</div>
<div class="shot-cap"><span><b>Overview.</b> Visits today, hot quotes to call first, confirmed, skipped with the round kept, invoices held by the billing guard, open tasks — then visits by status and what needs attention.</span><span>Real screenshot</span></div>
<ol class="pin-legend">
<li><i>1</i><span><b>Needs attention</b>Hot quotes, price-from-photos jobs, photo-missing invoices and reschedules first, with the next action on the row.</span></li>
<li><i>2</i><span><b>Priority with reasons</b>Score, band and why — recurring round, block size, photos, suburb — before the owner calls.</span></li>
<li><i>3</i><span><b>Book or decline</b>The owner books a quote onto the round or declines it in one tap; tasks carry the rest.</span></li>
</ol>
<div class="shot-grid"><div>
<div class="shot">{img("screenshots/dashboard-quotes.png","Quotes list with priority bands and indicative rates")}</div>
<div class="shot-cap"><span><b>Quotes.</b> Hot, warm and standard in one list: A$75 a visit for the fortnightly medium block, “Owner to price” for the large block, A$45–100 range for the small lawn, and missing details named instead of guessed.</span><span>Real screenshot</span></div>
</div><div>
<div class="shot">{img("simulation-frames/02-instant-quote.png","Instant quote arriving as a hot quote on the dashboard")}</div>
<div class="shot-cap"><span><b>Instant quote.</b> A new fortnightly quote lands as hot, score 80, A$75 a visit, ready to book on the round.</span><span>From the recorded run</span></div>
</div></div>
<div class="shot-grid"><div>
<div class="shot">{img("simulation-frames/05-completed-invoice-ready.png","Completed visit with photo proof and invoice ready")}</div>
<div class="shot-cap"><span><b>Completed, invoice ready.</b> After the visit is completed with photo proof, the billing guard allows the invoice and a review request follows.</span><span>From the recorded run</span></div>
</div><div>
<div class="shot">{img("screenshots/dashboard-mobile.png","Owner dashboard overview on mobile")}</div>
<div class="shot-cap"><span><b>On the phone.</b> The same overview in the ute: what is on today, what to call first, what is held.</span><span>Real screenshot</span></div>
</div></div>
</div>{foot("Dashboard","11")}</section>''')

# ---------- 12 data ----------
def tbl(name, sub, x, y, fields):
    lis = "".join(f'<li class="{"fk" if fk else ""}">{n}<em>{t}</em></li>' for n,t,fk in fields)
    return (f'<div class="tbl" data-t="{name}" style="left:{x}px;top:{y}px" tabindex="0">'
            f'<header><b>{name}</b><span>{sub}</span></header><ul>{lis}</ul></div>')
model = ('<svg viewBox="0 0 1248 660" aria-hidden="true">'
 '<path class="rel" data-rel="quotes round_visits" d="M272 120H488"/>'
 '<path class="rel" data-rel="quotes owner_tasks" d="M760 120H976"/>'
 '<path class="rel" data-rel="quotes events" d="M136 244V380"/></svg>')
model += tbl("quotes","Every quote, scored and staged",0,0,
 [("id","uuid",0),("customer_phone","text",0),("service","enum",0),("block_size","enum",0),("suburb","text",0),("priority_score","int",0),("status","enum",0)])
model += tbl("round_visits","The recurring round",488,0,
 [("id","uuid",0),("quote_id","fk",1),("customer_phone","text",0),("visit_date","date",0),("cadence","enum",0),("status","enum",0),("photo_proof","bool",0)])
model += tbl("owner_tasks","What the owner must do",976,0,
 [("id","uuid",0),("quote_id","fk",1),("type","enum",0),("priority","enum",0),("status","enum",0),("created_at","timestamp",0)])
model += tbl("events","Audit trail, Activity tab only",0,380,
 [("id","uuid",0),("quote_id","fk",1),("action","text",0),("actor","enum",0),("detail","text",0),("created_at","timestamp",0)])
model += tbl("invoices","Guarded by photo proof",488,380,
 [("id","uuid",0),("visit_id","fk",1),("amount_aud","numeric",0),("status","enum",0),("held_reason","text",0),("created_at","timestamp",0)])
model += tbl("customers","Round members per phone",976,380,
 [("id","uuid",0),("phone","text",0),("suburb","text",0),("cadence","enum",0),("opted_out","bool",0),("since","date",0)])
for text,x,y in [("booked onto",380,96),("creates",868,96),("logged in",136,312)]:
    model += f'<span class="rel-l" style="left:{x}px;top:{y}px">{text}</span>'
S.append(f'''<section class="board" id="data"><div class="wrap">
{head_block("Designed to write down every quote as it happens",
 "Linked tables sit under the workflow and feed the owner dashboard, so no quote or visit lives only in a chat thread — and the billing guard can check completion and photo proof before any invoice moves.")}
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
<div class="row-w"><span class="btn btn-primary btn-sm">Book on round</span><span class="btn btn-line btn-sm">Decline</span><span class="btn btn-ghost btn-sm">Price from photos</span></div>
<div class="row-w"><span class="badge badge-hot">{ic("flame",12)}Hot quote</span><span class="badge badge-lime">Confirmed</span><span class="badge">Sample</span></div>
<div class="input">{ic("search",15)}Search customers, suburbs, phone numbers</div>
<div class="ds-duo"><div class="kpi"><span>Hot quotes {ic("flame",14)}</span><b>1</b><small>Call first</small></div>
<div class="alert">{ico("flame",17,"ico ico-ink")}<div><b>Hot quote — call first</b><span>Fortnightly, photos and suburb given.</span></div></div></div>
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
 ("New quotes","Ring out while the mower runs, answered at night","Answered instantly with a sourced range, owner alerted"),
 ("Which quote first","Callback order is whoever rang last","Priority-scored: round work, block, photos, suburb"),
 ("Skipping a visit","No easy way to say it, crew turns up anyway","Reply 2 skips one visit, no charge, round stays booked"),
 ("Weather and crew changes","Customer finds out by waiting","Reached first with a new day, accept or alternative"),
 ("Complaints","Buried in a thread until the evening","Urgent owner alert, chat handed to a person at once"),
 ("Invoices","Sent from memory, disputed from memory","Only completed visits with photo proof can bill"),
 ("Round visibility","Memory, chats and missed calls","One dashboard: today, hot quotes, confirmed, held, tasks"),
]
ba = '<div class="ba"><div class="ba-row"><div>Where it leaked</div><div class="b">Before: memory and missed calls</div><div class="a">With Garden Round Recovery</div></div>'
for a,b,c in rows:
    ba += (f'<div class="ba-row"><div>{a}</div><div class="b">{ic("x",16)}{b}</div>'
           f'<div class="a">{ic("check",16)}{c}</div></div>')
ba += "</div>"
S.append(f'''<section class="board" id="results"><div class="wrap">
{head_block("Same round, same mower, fewer lost customers",
 "What changes for the owner and the customer once the system runs underneath the work. The recorded run below shows a quote answered instantly as a hot quote at A$75 a visit, booked onto the round, confirmed with a reply of 1, then completed with photo proof and the invoice ready — with the dashboard updating at each step.")}
{ba}
<p style="margin-top:28px"><a class="video-cta" href="{VIDEO}" target="_blank" rel="noopener">{ic("play",16)}Watch the full run</a></p>
</div>{foot("Before and after","14")}</section>''')

# ---------- 15 takeaways ----------
take = [
 ("Answer while they are still deciding","A sourced range in the same minute beats a perfect quote at 7pm. Speed is what keeps the customer, and the score tells the owner which call to make first."),
 ("A skip is not a cancellation","Reply 2 lets a regular miss one visit without charge and without leaving the round. The customers most likely to drift are the ones given no easy way to pause."),
 ("Reach them first","Weather and crew changes are forgiven when the customer hears first, with a new day attached. Silence is what turns a bumped visit into a lost regular."),
 ("Bill with proof, or not yet","The billing guard holds any invoice without a completed visit and photo proof, and tells the customer first. Trust stops depending on memory."),
]
take_html = "".join(f"<li><h3>{b}</h3><p>{t}</p></li>" for b,t in take)
metrics = [("zap","Quotes answered instantly","Share of quote requests that get a range or a details question at once"),
 ("flame","Hot quotes booked","Hot quotes that become round members"),
 ("undo","Skips that keep the round","Skipped visits where the customer stays on the round"),
 ("bell","Visits confirmed day-before","Visits confirmed with a reply of 1 before the day"),
 ("camera","Invoices with photo proof","Invoices sent with a completed visit and photo attached")]
met_html = "".join(f"<li>{ico(i,18)}<div><b>{b}</b><span>{t}</span></div></li>" for i,b,t in metrics)
S.append(f'''<section class="board mist" id="takeaways"><div class="wrap">
{head_block("What this changes, and what to measure next",
 "Five numbers will show whether recovery is working once the system has run on a real round for a few weeks.")}
<div class="take"><ul>{take_html}</ul>
<div><div class="measure"><h3 class="h3">Success metrics to track</h3><ul>{met_html}</ul></div>
<div class="next"><h3>Next</h3><p>Connect the business WhatsApp Business number with approved message templates, load the real round — customers, cadence and suburbs — and confirm the owner’s own rates against the sourced ranges. Then the system runs on live quotes and visits. The same answer-and-keep pattern fits any business that sells a recurring round.</p></div>
</div></div></div>{foot("Takeaways","15")}</section>''')

# ---------- 16 thanks ----------
S.append(f'''<section class="board thanks" id="thanks"><div class="wrap">
<div class="brand"><div><b>Ahmer Ali</b></div></div>
<h2>Thank you for viewing</h2>
<p>Losing quotes to the mower and regulars to silence? If your business runs on a round, this system was built for you.</p>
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
